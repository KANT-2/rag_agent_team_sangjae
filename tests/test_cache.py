"""#28 정확 일치 답변 캐시: python -m pytest -q"""
import pytest

from app import cache, config, pipeline
from app.rewrite import rewrite


@pytest.fixture
def fake_pipeline(monkeypatch):
    """검색·생성을 흉내 내고 호출 횟수를 센다."""
    seen = {"generate": 0}

    def retrieve(query, products, mode, k, *, calls, stages, original_question):
        calls.append({"kind": "embedding", "input_tokens": 9})
        return [{"chunk_id": "a"}]

    def generate(question, products, chunks, model, *, calls, timeout, scope, verify_specs):
        seen["generate"] += 1
        calls.append({"kind": "generation", "input_tokens": 100, "output_tokens": 10})
        if "오류" in question:
            return {"response": {"answer": "x", "evidence": [], "abstained": True}, "status": "GENERATION_ERROR",
                    "calls": calls, "error": {"stage": "generation"}}
        return {"response": {"answer": f"답 {question}", "evidence": [], "abstained": False}, "status": "OK",
                "calls": calls, "error": None}

    monkeypatch.setitem(config.PIPELINE_CONFIG, "mode", "vector")
    monkeypatch.setattr(pipeline, "retrieve", retrieve)
    monkeypatch.setattr(pipeline, "generate", generate)
    return seen


def use(monkeypatch, mode):
    monkeypatch.setattr(config, "ANSWER_CACHE", mode)
    cache.backend.cache_clear()


def test_off_by_default_never_hits(fake_pipeline, monkeypatch):
    use(monkeypatch, "off")
    for _ in range(2):
        r = pipeline.answer("DCP-T830DW 용지 몇 장?", "t")
        assert "cache_hit" not in r and r["calls"]
    assert fake_pipeline["generate"] == 2


def test_memory_cache_hit_has_no_calls(fake_pipeline, monkeypatch):
    use(monkeypatch, "memory")
    first = pipeline.answer("DCP-T830DW 용지 몇 장?", "t")
    again = pipeline.answer("  DCP-T830DW   용지 몇 장? ", "t")  # 앞뒤·연속 공백만 다르면 같은 질문
    assert first["cache_hit"] is False and again["cache_hit"] is True
    assert again["calls"] == [] and again["response"] == first["response"] and again["status"] == "OK"
    assert fake_pipeline["generate"] == 1


def test_t830_and_t835_do_not_share(fake_pipeline, monkeypatch):
    """#28 오적중 점검: 모델만 다른 질문 쌍은 서로 다른 키."""
    use(monkeypatch, "memory")
    a = pipeline.answer("DCP-T830DW 용지함에 몇 장 들어가요?", "t")
    b = pipeline.answer("DCP-T835DW 용지함에 몇 장 들어가요?", "t")
    assert a["cache_hit"] is False and b["cache_hit"] is False and a["response"] != b["response"]
    assert cache.cache_key("DCP-T830DW 용지", ["DCP-T830DW"]) != cache.cache_key("DCP-T830DW 용지", ["DCP-T835DW"])


def test_errors_are_not_cached(fake_pipeline, monkeypatch):
    use(monkeypatch, "memory")
    pipeline.answer("오류 나는 질문", "t")
    assert pipeline.answer("오류 나는 질문", "t")["cache_hit"] is False
    assert fake_pipeline["generate"] == 2


def test_key_changes_with_settings(monkeypatch):
    base, commit = cache.cache_key("질문", ["DCP-T830DW"]), config.COMMIT
    monkeypatch.setitem(config.PIPELINE_CONFIG, "index_version", "other-index")
    assert cache.cache_key("질문", ["DCP-T830DW"]) != base
    monkeypatch.setitem(config.PIPELINE_CONFIG, "index_version", config.INDEX_VERSION)
    monkeypatch.setitem(config.PIPELINE_CONFIG, "rewrite", not config.PIPELINE_CONFIG["rewrite"])
    assert cache.cache_key("질문", ["DCP-T830DW"]) != base
    monkeypatch.setitem(config.PIPELINE_CONFIG, "rewrite", config.REWRITE)
    monkeypatch.setattr(config, "COMMIT", "different-commit")
    assert cache.cache_key("질문", ["DCP-T830DW"]) != base
    # answer_cache 설정 자체는 키에 넣지 않는다 (memory↔db가 같은 키를 쓰게)
    monkeypatch.setattr(config, "COMMIT", commit)
    monkeypatch.setitem(config.PIPELINE_CONFIG, "answer_cache", "db")
    assert cache.cache_key("질문", ["DCP-T830DW"]) == base


def test_rewrite_switch(monkeypatch):
    q = "와이파이 비번 어떻게 바꿔요"
    if not rewrite(q).added:
        pytest.skip("동의어 규칙이 이 질문에 걸리지 않음")
    monkeypatch.setitem(config.PIPELINE_CONFIG, "rewrite", False)
    assert rewrite(q).added == [] and rewrite(q).query == q


def test_invalid_cache_mode_rejected(monkeypatch):
    import importlib
    monkeypatch.setenv("ANSWER_CACHE", "always")
    with pytest.raises(ValueError, match="ANSWER_CACHE"):
        importlib.reload(config)
    monkeypatch.delenv("ANSWER_CACHE")
    importlib.reload(config)

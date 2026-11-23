"""#41 모든 /agent/invoke 응답에 usage (API 규격 v2)."""
import pytest
from fastapi.testclient import TestClient

from app import config, main, pipeline
from eval.run_eval import check_usage

Q = {"question": "MFC-L2805DW 피크 소비 전력?", "request_id": "r1"}
ZERO = {"model": "gpt-6-luna", "input_tokens": 0, "output_tokens": 0, "total_tokens": 0,
        "embedding_model": "text-embedding-3-small", "cache_hit": False}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", str(tmp_path))
    monkeypatch.setattr(config, "RUN_ID", "test")
    return TestClient(main.app)


def ok(answer="약 920 W", **extra):
    resp = {"answer": answer, "evidence": [{"document_id": "MAN-LASER-CVL2508", "pdf_page": 622}],
            "abstained": False, "retrieved_chunk_ids": ["MAN-LASER-CVL2508#p622#08"], **extra}
    return resp


def test_stub_and_bad_request_have_zero_usage(client, monkeypatch):
    monkeypatch.setitem(config.PIPELINE_CONFIG, "mode", "stub")
    assert client.post("/agent/invoke", json=Q).json()["usage"] == ZERO
    r = client.post("/agent/invoke", json={"request_id": "x"})  # question 없음
    assert r.status_code == 200 and r.json()["usage"] == ZERO


def test_usage_summed_from_all_llm_calls(client, monkeypatch):
    calls = [
        {"model": "gpt-6-luna", "kind": "rewrite", "input_tokens": 300, "output_tokens": 30},
        {"model": "text-embedding-3-small", "kind": "embedding", "input_tokens": 12, "output_tokens": 0},
        {"model": "gpt-6-luna", "kind": "generation", "input_tokens": 1200, "output_tokens": 200},
    ]
    monkeypatch.setattr(pipeline, "answer", lambda q, rid: {"response": ok(), "status": "OK", "calls": calls})
    u = client.post("/agent/invoke", json=Q).json()["usage"]
    assert u == {"model": "gpt-6-luna", "input_tokens": 1500, "output_tokens": 230, "total_tokens": 1730,
                 "embedding_model": "text-embedding-3-small", "cache_hit": False}  # 공지 12절 예시와 같은 합산, 임베딩 토큰 제외


def test_pipeline_usage_is_kept_and_total_recomputed(client, monkeypatch):
    given = {"model": "gpt-6-luna", "input_tokens": 100, "output_tokens": 20, "total_tokens": 999}
    monkeypatch.setattr(pipeline, "answer", lambda q, rid: {"response": ok(usage=given), "status": "OK", "calls": []})
    u = client.post("/agent/invoke", json=Q).json()["usage"]
    assert (u["input_tokens"], u["output_tokens"], u["total_tokens"]) == (100, 20, 120)
    assert u["embedding_model"] == "text-embedding-3-small"


def test_error_after_llm_call_reports_spent_tokens(client, monkeypatch):
    def boom(q, rid):
        e = pipeline.GenerationError("응답 JSON 깨짐")
        e.calls = [{"model": "gpt-6-luna", "input_tokens": 800, "output_tokens": 50}]
        raise e
    monkeypatch.setattr(pipeline, "answer", boom)
    data = client.post("/agent/invoke", json=Q).json()
    assert data["abstained"] is True and data["evidence"] == []
    assert data["usage"]["total_tokens"] == 850


def test_retrieval_error_has_usage(client, monkeypatch):
    def boom(q, rid):
        raise pipeline.RetrievalError("색인 없음")
    monkeypatch.setattr(pipeline, "answer", boom)
    assert client.post("/agent/invoke", json=Q).json()["usage"] == ZERO


def test_check_usage_matches_preflight_rules():
    assert check_usage(ZERO) == []
    assert check_usage(None) == ["usage 없음"]
    assert check_usage({**ZERO, "model": "gpt-4o"})
    assert check_usage({**ZERO, "embedding_model": "bge-m3"})
    assert check_usage({**ZERO, "input_tokens": -1})
    assert check_usage({**ZERO, "input_tokens": 1.5})
    assert check_usage({**ZERO, "input_tokens": 3, "output_tokens": 2, "total_tokens": 4})


def test_cache_hit_is_boolean_and_follows_pipeline(client, monkeypatch):
    # 11/24 09:00부터 usage.cache_hit 불리언 필수 (공지 #621)
    monkeypatch.setattr(pipeline, "answer", lambda q, rid: {"response": ok(), "status": "OK", "calls": [], "cache_hit": True})
    u = client.post("/agent/invoke", json=Q).json()["usage"]
    assert u["cache_hit"] is True and check_usage(u) == []
    monkeypatch.setattr(pipeline, "answer", lambda q, rid: {"response": ok(), "status": "OK", "calls": []})
    assert client.post("/agent/invoke", json=Q).json()["usage"]["cache_hit"] is False


def test_check_usage_requires_cache_hit():
    u = {k: v for k, v in ZERO.items() if k != "cache_hit"}
    assert any("cache_hit" in p for p in check_usage(u))
    assert any("cache_hit" in p for p in check_usage({**u, "cache_hit": None}))

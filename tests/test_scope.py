from contextlib import contextmanager

from app import retrieval
from app.scope import requested_rows


def row(cid, title, product="TEST"):
    return {"chunk_id": cid, "applicable_models": [product], "content_type": "spec_row", "title": title}


def test_narrow_reuses_candidate_outside_generation_window(monkeypatch):
    monkeypatch.setattr(retrieval.psycopg, "connect", lambda *a, **k: (_ for _ in ()).throw(AssertionError()))
    target = row("target", "소음 레벨 > 음압 5 / 인쇄 (저소음 모드)")
    pool = [row(str(i), "음압 측정 안내") for i in range(7)] + [target]
    stages = []
    result, scope = retrieval.complete_scope("저소음 모드 음압은?", ["TEST"], pool, stages, seconds_left=40)
    assert result[0] == target
    assert scope["conditions"] == ["음압 저소음 인쇄"]
    assert stages[0]["missing_before"] == 0


def test_queries_only_missing_conditions_and_keeps_model_filter(monkeypatch):
    regular = row("ordinary", "소음 레벨 > 음압 5 / 인쇄")
    quiet = row("quiet", "소음 레벨 > 음압 5 / 인쇄 (저소음 모드)")
    other = row("other", quiet["title"], "OTHER")
    class DB:
        def execute(self, sql, params=None):
            if params:
                _, products, patterns = params
                assert products == ["TEST"] and len(patterns) == 1 and "저소음" in patterns[0]
                return [(quiet,)]
    @contextmanager
    def connect(*args, **kwargs):
        yield DB()
    monkeypatch.setenv("DATABASE_URL", "unused")
    monkeypatch.setattr(retrieval.psycopg, "connect", connect)
    stages = []
    chunks, _ = retrieval.complete_scope("저소음 모드에서 얼마나 조용해져?", ["TEST"],
                                         [regular, other], stages, seconds_left=40)
    assert chunks[:2] == [regular, quiet]
    assert stages[0]["added"] == 1 and not stages[0]["unresolved"]


def test_broad_question_and_procedure_and_deadline():
    assert len(requested_rows("소음은 얼마나 나나요?")) == 6
    assert not requested_rows("저소음 모드를 켜는 방법은?")
    stages = []
    base = [row("manual", "일반 설명")]
    chunks, scope = retrieval.complete_scope("온도는?", ["TEST"], base, stages, seconds_left=3)
    assert chunks == base and scope is None and stages[0]["fallback"] == "deadline"


def test_single_power_row_with_multiple_modes_needs_no_lookup():
    combined = row("power", "일반 사양 > 소비 전력 2")
    combined["quote_text"] = "항목: 소비 전력 2\n값: 복사 3: 약 16W\n대기 4: 약 3W"
    stages = []
    _, plan = retrieval.complete_scope("복사 소비 전력은?", ["TEST"], [combined], stages, seconds_left=0)
    assert plan["conditions"] == ["복사"]
    assert stages[0]["missing_before"] == 0

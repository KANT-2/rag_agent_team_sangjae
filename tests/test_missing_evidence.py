import httpx
from app import rerank


def test_extra_evidence_keeps_the_original_ranking_and_model_scope(monkeypatch):
    rows = [dict(chunk_id=str(i), applicable_models=["M1"], text=f"text {i}") for i in range(9)]
    rows[6]["applicable_models"] = ["M2"]
    rows[7]["not_applicable_models"] = ["M1"]
    rows[8]["text"] = "x" * 3000
    monkeypatch.setattr(rerank, "structured_response", lambda *a, **kw: {"refs": [1, 6, 7, 8, 9, 6]})
    assert rerank.missing_evidence("두 모드의 차이는?", ["M1"], rows, calls=[], timeout=30) == [rows[5]]
    assert [r["chunk_id"] for r in rows] == list(map(str, range(9)))


def test_supplement_timeout_keeps_base_context(monkeypatch):
    def timeout(*args, **kwargs):
        raise httpx.ReadTimeout("selector")
    monkeypatch.setattr(rerank, "structured_response", timeout)
    rows = [dict(applicable_models=["M1"], text="확인")]*6
    assert rerank.missing_evidence("두 모드의 차이는?", ["M1"], rows, calls=[], timeout=30) == []

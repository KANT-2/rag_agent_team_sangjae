import json
from contextlib import nullcontext

import httpx
import pytest

from app import retrieval
from app.main import build_usage


@pytest.mark.parametrize("refs,expected", [
    ([6, 3, 2, 1, 5], ["6", "3"]),
    ([6, 6, 2, 1, 5], ["1", "2"]),
    ([7, 3, 2, 1, 5], ["1", "2"]),
])
def test_rerank_before_top_k_preserves_candidates_and_usage(monkeypatch, refs, expected):
    chunks = {str(i): {"chunk_id": str(i), "title": "", "text": f"원문 {i}",
                       "applicable_models": ["printer"]} for i in range(1, 7)}
    hits = [{"chunk_id": key, "score": 1 / i} for i, key in enumerate(chunks, 1)]

    class Index:
        def search(self, *args, **kwargs):
            return hits

    class Database:
        def execute(self, sql, params=None):
            self.rows = (chunks.items() if "SELECT c.chunk_id, c.payload" in sql
                         else [(h["chunk_id"], h["score"]) for h in hits])
            return self

        def fetchall(self):
            return list(self.rows)

    def post(url, **kwargs):
        inputs = json.loads(kwargs["json"]["input"])
        assert inputs["question"] == "원질문" and len(inputs["excerpts"]) == 6
        return httpx.Response(200, request=httpx.Request("POST", url), json={
            "status": "completed", "usage": {"input_tokens": 75, "output_tokens": 12},
            "output": [{"type": "message", "content": [{"type": "output_text",
                        "text": json.dumps({"refs": refs})}]}]})

    monkeypatch.setenv("DATABASE_URL", "test")
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setattr(retrieval, "_bm25", Index)
    monkeypatch.setattr(retrieval, "embed_texts", lambda *args, **kwargs: [[0]])
    monkeypatch.setattr(retrieval.psycopg, "connect", lambda *args, **kwargs: nullcontext(Database()))
    monkeypatch.setattr(httpx, "post", post)
    calls, stages = [], []
    result = retrieval.retrieve("검색어", ["printer"], "rerank", k=2, original_question="원질문",
                                calls=calls, stages=stages)
    assert [c["chunk_id"] for c in result] == expected
    assert [s["stage"] for s in stages] == ["bm25", "vector", "rrf", "rerank"]
    after = stages[-1]
    assert {h["chunk_id"] for h in after["candidates"]} == set(chunks)
    assert [h["rank"] for h in after["candidates"]] == list(range(1, 7))
    assert bool(after.get("fallback")) == (expected == ["1", "2"])
    assert calls == [{"kind": "rerank", "model": "gpt-6-luna", "input_tokens": 75, "output_tokens": 12}]
    assert build_usage({}, calls)[0]["total_tokens"] == 87

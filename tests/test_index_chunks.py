import json
import os
from uuid import uuid4

import psycopg
import pytest
import httpx

from app.embeddings import DIMENSIONS
from scripts import index_chunks as indexer


def test_duplicate_chunk_id_reports_line(tmp_path):
    chunk = {"chunk_id": "c1", "document_id": "doc", "pdf_page": 1,
             "text": "공통 사양", "applicable_models": ["A"]}
    path = tmp_path / "chunks.jsonl"
    path.write_text((json.dumps(chunk) + "\n") * 2, encoding="utf-8")
    with pytest.raises(ValueError, match=r":2: 중복 chunk_id"):
        indexer.read_chunks(path)


@pytest.mark.skipif(not os.getenv("TEST_PGVECTOR_URL"), reason="로컬 테스트 DB 연결 정보 필요")
def test_reindex_reuses_vectors_and_updates_metadata(monkeypatch):
    def encode(texts):
        assert len(texts) == 1
        return [[1.0] * DIMENSIONS]

    monkeypatch.setattr(indexer, "embed_texts", encode)
    text = f"테스트용 공통 사양 {uuid4()}"
    chunks = {cid: {"chunk_id": cid, "document_id": "doc", "pdf_page": 1,
                    "applicable_models": ["A"], "text": text} for cid in ("a", "b")}
    version = str(uuid4())
    with psycopg.connect(os.environ["TEST_PGVECTOR_URL"], autocommit=True) as conn:
        with conn.transaction(force_rollback=True):
            conn.execute(indexer.SCHEMA.read_text(encoding="utf-8"))
            assert indexer.index_chunks(conn, chunks, version) == 1
            chunks["a"].update(applicable_models=["B"], page_span=[1, 2])
            monkeypatch.setattr(indexer, "embed_texts", lambda _: pytest.fail("이미 적재된 본문"))
            assert indexer.index_chunks(conn, chunks, version) == 0
            rows = conn.execute(
                """SELECT chunk_id, payload, vector_dims(embedding)
                   FROM rag.chunks JOIN rag.embeddings USING (embedding_key)
                   WHERE index_version = %s AND applicable_models @> ARRAY['B']""",
                (version,),
            ).fetchall()
            assert rows == [("a", chunks["a"], 1024)]


def test_embeddings_match_request_order(monkeypatch):
    def post(url, *, headers, json, timeout):
        assert json == {"model": "text-embedding-3-small", "input": ["가", "나"],
                        "dimensions": 1024, "encoding_format": "float"}
        assert headers["Authorization"] == "Bearer test"
        return httpx.Response(200, request=httpx.Request("POST", url), json={
            "model": json["model"], "data": [
                {"index": i, "embedding": [float(i)] * 1024} for i in (1, 0)]})

    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setattr(httpx, "post", post)
    assert [v[0] for v in indexer.embed_texts(["가", "나"])] == [0.0, 1.0]

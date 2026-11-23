"""pgvector에서 모델별 후보를 검색하고 청크와 순위를 반환한다."""
import json
import os
from time import monotonic

import psycopg

from app import config
from app.embeddings import MODEL, REVISION, embed_texts

def ranked(scores, limit):
    ids = sorted(scores, key=lambda cid: (-scores[cid], cid))[:limit]
    return [{"chunk_id": cid, "rank": i, "score": scores[cid]} for i, cid in enumerate(ids, 1)]


def retrieve(question, products, mode="vector", k=20, *, calls=None, stages=None):
    if mode != "vector":
        raise ValueError(f"지원하지 않는 검색 방식: {mode}")
    pools = products or [None]
    stages = stages if stages is not None else []

    def record(stage, candidates, started):
        stages.append({"stage": stage, "products": products, "candidates": candidates,
                       "latency_ms": round((monotonic() - started) * 1000, 1)})

    started = monotonic()
    if config.OPENAI_EMBEDDING_MODEL != MODEL:
        raise ValueError("질문 임베딩 모델과 벡터 색인의 모델이 다릅니다")
    vector = json.dumps(embed_texts([question], calls=calls, timeout=10)[0])
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=4) as db:
        db.execute("SET LOCAL search_path TO pg_catalog, extensions, public")
        db.execute("SET LOCAL statement_timeout = '4s'")
        dense = {}
        for product in pools:
            rows = db.execute("""
                SELECT c.chunk_id, 1 - (e.embedding <=> %s::vector) AS similarity
                FROM rag.chunks c JOIN rag.embeddings e USING (embedding_key)
                WHERE c.index_version=%s AND e.model_name=%s AND e.model_revision=%s
                  AND (%s::text IS NULL OR c.applicable_models @> ARRAY[%s]::text[])
                ORDER BY similarity DESC, c.chunk_id LIMIT 20
            """, (vector, config.INDEX_VERSION, MODEL, REVISION, product, product))
            dense.update(rows.fetchall())
        candidates = ranked(dense, 20)
        record("vector", candidates, started)
        if not candidates and not db.execute("""
            SELECT 1 FROM rag.chunks c JOIN rag.embeddings e USING (embedding_key)
            WHERE c.index_version=%s AND e.model_name=%s AND e.model_revision=%s LIMIT 1
        """, (config.INDEX_VERSION, MODEL, REVISION)).fetchone():
            raise ValueError("선택한 버전의 벡터 색인이 없습니다")
        candidates = candidates[:k]
        rows = db.execute("""
            SELECT c.chunk_id, c.payload FROM rag.chunks c JOIN rag.embeddings e USING (embedding_key)
            WHERE c.index_version=%s AND c.chunk_id=ANY(%s) AND e.model_name=%s AND e.model_revision=%s
        """, (config.INDEX_VERSION, [h["chunk_id"] for h in candidates], MODEL, REVISION))
        payloads = dict(rows.fetchall())
        if len(payloads) != len(candidates):
            raise ValueError("검색 후보와 pgvector 청크가 일치하지 않습니다")
    return [{**payloads[h["chunk_id"]], **h} for h in candidates]

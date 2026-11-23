"""모델별 후보를 모아 BM25와 pgvector 순위를 결합한다."""
import json
import os
from collections import Counter
from functools import lru_cache
from time import monotonic

import httpx
import psycopg

from app import config
from app.bm25 import BM25Index
from app.embeddings import MODEL, REVISION, embed_texts
from app.rerank import rerank

_bm25 = lru_cache(maxsize=1)(BM25Index.load)


def ranked(scores, limit):
    ids = sorted(scores, key=lambda cid: (-scores[cid], cid))[:limit]
    return [{"chunk_id": cid, "rank": i, "score": scores[cid]} for i, cid in enumerate(ids, 1)]


def retrieve(question, products, mode="hybrid", k=20, *, calls=None, stages=None, original_question=None):
    if mode not in ("vector", "hybrid", "rerank"):
        raise ValueError(f"지원하지 않는 검색 방식: {mode}")
    pools = products or [None]
    stages = stages if stages is not None else []
    scores = Counter()
    start_search = monotonic()

    def record(stage, candidates, started):
        stages.append({"stage": stage, "products": products, "candidates": candidates,
                       "latency_ms": round((monotonic() - started) * 1000, 1)})

    if mode in ("hybrid", "rerank"):
        started = monotonic()
        bm25 = {}
        index = _bm25()
        for product in pools:
            for hit in index.search(question, products=[product] if product else None, k=20):
                bm25[hit["chunk_id"]] = hit["score"]
        lexical = ranked(bm25, 20)
        record("bm25", lexical, started)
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
                  AND (%s::text IS NULL OR c.applicable_models @> ARRAY[%s]::text[]
                       OR c.payload->'not_applicable_models' ? %s)
                ORDER BY similarity DESC, c.chunk_id LIMIT 20
            """, (vector, config.INDEX_VERSION, MODEL, REVISION, product, product, product))
            dense.update(rows.fetchall())
        candidates = ranked(dense, 20)
        record("vector", candidates, started)
        if not candidates and not db.execute("""
            SELECT 1 FROM rag.chunks c JOIN rag.embeddings e USING (embedding_key)
            WHERE c.index_version=%s AND e.model_name=%s AND e.model_revision=%s LIMIT 1
        """, (config.INDEX_VERSION, MODEL, REVISION)).fetchone():
            raise ValueError("선택한 버전의 벡터 색인이 없습니다")
        if mode in ("hybrid", "rerank"):
            started = monotonic()
            for hit in lexical + candidates:
                scores[hit["chunk_id"]] += 1 / (config.PIPELINE_CONFIG["rrf_k"] + hit["rank"])
            candidates = ranked(scores, 20)
            record("rrf", candidates, started)
        if mode != "rerank":
            candidates = candidates[:k]
        rows = db.execute("""
            SELECT c.chunk_id, c.payload FROM rag.chunks c JOIN rag.embeddings e USING (embedding_key)
            WHERE c.index_version=%s AND c.chunk_id=ANY(%s) AND e.model_name=%s AND e.model_revision=%s
        """, (config.INDEX_VERSION, [h["chunk_id"] for h in candidates], MODEL, REVISION))
        payloads = dict(rows.fetchall())
        if len(payloads) != len(candidates):
            raise ValueError("BM25와 pgvector 색인의 청크가 일치하지 않습니다")
    chunks = [{**payloads[h["chunk_id"]], **h} for h in candidates]
    if mode == "rerank" and len(chunks) > 1 and k > 0:
        started = monotonic()
        # 답변 생성 시간을 남기고, 선택 단계 실패 시 이미 확보한 RRF 순위를 쓴다.
        timeout = min(10, config.DEADLINE_S - (started - start_search) - 15)
        fallback = None
        if timeout > 0:
            try:
                chunks = rerank(original_question or question, products, chunks, calls=calls, timeout=timeout)
            except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
                fallback = type(exc).__name__
        else:
            fallback = "deadline"
        record("rerank", [{key: c[key] for key in ("chunk_id", "rank", "score")} for c in chunks], started)
        if fallback:
            stages[-1]["fallback"] = fallback
    return chunks[:k] if mode == "rerank" else chunks

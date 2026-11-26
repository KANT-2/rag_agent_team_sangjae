"""항목 빈칸 채우기 (TOK_ITEM_DIR, 11/26 상재님 인계 handoff-items-1126 · LLM 없음).

색인 시점에 v5.4 청크 1,614개를 답 항목 8,192개(주제·종류·모델·원문 인용·예상 질문)로 쪼개 둔 자료(items-v1)를 쓴다.
질문을 조각으로 나누고 질문 모델마다 항목 BM25로 찾아, 가장 맞는 항목이 이미 문맥에 있으면 '채워진 칸',
없으면 그 항목의 원문 인용 구간만 짧은 발췌로 더한다. 인용은 원 청크(chunk_id)·쪽으로 나간다.

자료(items-v1.jsonl · items-v1-bm25.pkl)는 PDF 파생물이라 Git에 넣지 않는다.
- TOK_ITEM_DIR=<폴더>: 그 폴더의 두 파일을 쓴다 (로컬)
- TOK_ITEM_DIR=db: DB_SCHEMA.bm25_index의 'items-v1-jsonl@<INDEX_VERSION>' · 'items-v1-bm25@<INDEX_VERSION>' 행을
  처음 한 번 /tmp로 받아 쓴다 (Vercel). 적재: python -m scripts.upload_items <폴더>
"""
import json
import os
import pickle
import re
import tempfile
import threading
from functools import lru_cache
from pathlib import Path

SPLIT = re.compile(r"\s*(?:그리고|또한|및|,|와\s|과\s|하고\s|이랑\s|랑\s|\?|[.!]\s+|(?<=인지)\s|(?<=는지)\s|(?<=[가-힣]고),?\s|(?<=[가-힣]며),?\s|①|②|③|④|⑤)\s*")
MODEL = re.compile(r"\b(?:DCP|MFC|HL)-[A-Z0-9]+\b")
if os.getenv("TOK_ITEM_FIX") == "1":
    # 모델명 뒤에 '와·에' 같은 한글 조사가 붙으면 \b가 안 맞아 모델명이 조각으로 남던 문제의 수정판.
    # 추론 100에서 오거부가 3→5로 늘어 기본은 끈다 (상재님 11/26).
    MODEL = re.compile(r"(?<![A-Za-z0-9])(?:DCP|MFC|HL)-[A-Z0-9]+(?![A-Za-z0-9])")

JSONL, PKL = "items-v1.jsonl", "items-v1-bm25.pkl"
_LOCK = threading.Lock()


def db_keys(index_version: str) -> dict:
    return {JSONL: f"items-v1-jsonl@{index_version}", PKL: f"items-v1-bm25@{index_version}"}


def items_dir() -> str:
    """TOK_ITEM_DIR 값에 맞는 자료 폴더. 'db'면 /tmp로 받아 둔 폴더."""
    value = os.environ["TOK_ITEM_DIR"]
    if value != "db":
        return value
    from app import config
    d = Path(tempfile.gettempdir()) / f"items-{config.DB_SCHEMA}-{config.INDEX_VERSION}"
    if (d / JSONL).exists() and (d / PKL).exists():
        return str(d)
    with _LOCK:
        if not ((d / JSONL).exists() and (d / PKL).exists()):
            import psycopg
            d.mkdir(parents=True, exist_ok=True)
            with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5) as db:
                for name, key in db_keys(config.INDEX_VERSION).items():   # jsonl 먼저 → pkl이 더 새 파일
                    row = db.execute(config.sql("SELECT payload FROM rag.bm25_index WHERE index_version=%s"),
                                     (key,)).fetchone()
                    if row is None:
                        raise FileNotFoundError(f"{config.DB_SCHEMA}.bm25_index에 {key}가 없어요 (scripts.upload_items)")
                    tmp = d / f"{name}.{os.getpid()}.{threading.get_ident()}.part"
                    tmp.write_bytes(bytes(row[0]))
                    os.replace(tmp, d / name)
    return str(d)


@lru_cache(maxsize=2)
def load(directory: str):
    d = Path(directory)
    recs = [json.loads(l) for l in open(d / JSONL, encoding="utf-8")]
    items = {it["item_id"]: dict(it, chunk_id=r["chunk_id"], document_id=r["document_id"], pdf_page=r["pdf_page"])
             for r in recs for it in r["items"]}
    pk = d / PKL
    if pk.exists() and pk.stat().st_mtime >= (d / JSONL).stat().st_mtime:
        with open(pk, "rb") as f:
            idx = pickle.load(f)
    else:
        from app.bm25 import BM25Index, tokenize
        ids = list(items)
        idx = BM25Index(ids, [items[i]["models"] for i in ids], [items[i]["document_id"] for i in ids],
                        [tokenize(items[i]["topic"] + " " + items[i]["topic"] + " " + " ".join(items[i]["asks"]) + " " + items[i]["quote"])
                         for i in ids], {"variant": "items-v1"})
        with open(pk, "wb") as f:
            pickle.dump(idx, f)
    return items, idx


def segments(question):
    q = MODEL.sub(" ", question)
    parts = [p.strip() for p in SPLIT.split(q) if p and len(p.strip()) >= 6]
    return parts if len(parts) >= 2 else []


def select(question, products, context_ids, *, directory, cap=4, min_score=6.0):
    """반환: [(item_id, chunk_id, quote)] — 문맥에 없는 칸만, 중요도 순."""
    segs = segments(question)
    if not segs:
        return []
    items, idx = load(directory)
    have = set(context_ids); out, seen_chunks = [], set()
    for seg in segs:
        for p in (products or [None]):
            hits = idx.search(seg, products=[p] if p else None, k=3)
            if not hits or hits[0]["score"] < min_score:
                continue
            top = items[hits[0]["chunk_id"]]
            if top["chunk_id"] in have or top["chunk_id"] in seen_chunks:
                continue                      # 이미 채워진 칸
            out.append((top["item_id"], top["chunk_id"], f'{top["topic"]}: {top["quote"]}')); seen_chunks.add(top["chunk_id"])
            if len(out) >= cap:
                return out
    return out

"""항목 빈칸 채우기 자료(items-v1.jsonl · items-v1-bm25.pkl)를 DB_SCHEMA.bm25_index에 올린다 (TOK_ITEM_DIR=db용).

자료는 PDF 파생물이라 Git에 넣지 않는다. 같은 INDEX_VERSION의 청크로 만든 자료여야 한다 (청크 번호 1:1).

    python -m scripts.upload_items <items-v1.jsonl과 items-v1-bm25.pkl이 있는 폴더> [--index-version v5.4-openai-1024]
"""
import argparse
import json
import os
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from app import config
from app.item_select import JSONL, PKL, db_keys


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--index-version", default=config.INDEX_VERSION)
    a = ap.parse_args()
    jsonl, pkl = a.folder / JSONL, a.folder / PKL
    recs = [json.loads(l) for l in open(jsonl, encoding="utf-8")]
    chunk_ids = {r["chunk_id"] for r in recs}
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=10) as conn:
        have = {r[0] for r in conn.execute(config.sql("SELECT chunk_id FROM rag.chunks WHERE index_version=%s"),
                                           (a.index_version,)).fetchall()}
        missing = chunk_ids - have
        if not have or missing:
            raise SystemExit(f"{a.index_version}에 없는 청크 {len(missing)}개 (예: {sorted(missing)[:3]}) — 다른 색인의 자료예요.")
        keys = db_keys(a.index_version)
        meta = {"source": "handoff-items-1126 (상재님)", "records": len(recs),
                "items": sum(len(r["items"]) for r in recs), "index_version": a.index_version}
        with conn.transaction():
            for name, path in ((JSONL, jsonl), (PKL, pkl)):
                conn.execute(config.sql("""INSERT INTO rag.bm25_index (index_version, meta, payload) VALUES (%s, %s, %s)
                    ON CONFLICT (index_version) DO UPDATE SET meta=EXCLUDED.meta, payload=EXCLUDED.payload, created_at=now()"""),
                             (keys[name], Jsonb(dict(meta, file=name)), path.read_bytes()))
    print("올림:", keys, meta)


if __name__ == "__main__":
    main()

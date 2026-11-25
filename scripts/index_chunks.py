"""#16 · 공식 OpenAI 임베딩으로 청크를 pgvector에 적재한다."""
import argparse
import hashlib
import json
import os
from itertools import batched
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

from app import config
from app.bm25 import search_input
from app.embeddings import MODEL, REVISION, embed_texts

SCHEMA = Path(__file__).resolve().parents[1] / "sql" / "016_chunks.sql"


def read_chunks(path):
    chunks = {}
    with path.open(encoding="utf-8-sig") as source:
        for line_no, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                chunk = json.loads(line)
                for field in ("chunk_id", "document_id", "text"):
                    if not isinstance(chunk[field], str) or not chunk[field].strip():
                        raise ValueError(f"{field} 값이 비어 있거나 문자열이 아닙니다")
                if type(chunk["pdf_page"]) is not int or chunk["pdf_page"] < 1:
                    raise ValueError("pdf_page는 1 이상의 정수여야 합니다")
                models = chunk["applicable_models"]
                if not isinstance(models, list) or not all(isinstance(m, str) and m.strip() for m in models):
                    raise ValueError("applicable_models는 제품 코드 목록이어야 합니다")
                if chunk["chunk_id"] in chunks:
                    raise ValueError(f"중복 chunk_id: {chunk['chunk_id']}")
                chunks[chunk["chunk_id"]] = chunk
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"{path}:{line_no}: {exc}") from exc
    if not chunks:
        raise ValueError(f"{path}: 청크가 없습니다")
    return chunks


def index_chunks(conn, chunks, index_version):
    """완료된 임베딩 배치는 재사용하고 청크 변경은 한 번에 커밋한다."""
    if not index_version.strip():
        raise ValueError("index_version을 지정하세요")
    keys = {}
    texts = {}
    for chunk_id, chunk in chunks.items():
        text = search_input(chunk)  # v5.2: 본문 + 검색용 말 (없으면 본문 그대로)
        key = hashlib.sha256(f"{MODEL}\0{REVISION}\0{text}".encode()).hexdigest()
        keys[chunk_id] = key
        texts[key] = text

    encoded = 0
    for batch in batched(sorted(texts), 32):
        cached = conn.execute(
            config.sql("SELECT embedding_key FROM rag.embeddings WHERE embedding_key = ANY(%s)"),
            (list(batch),),
        ).fetchall()
        existing = {row[0] for row in cached}
        missing = [key for key in batch if key not in existing]
        if missing:
            vectors = embed_texts([texts[key] for key in missing])
            with conn.transaction(), conn.cursor() as cur:
                cur.executemany(
                    config.sql("""INSERT INTO rag.embeddings (embedding_key, model_name, model_revision, embedding)
                       VALUES (%s, %s, %s, %s) ON CONFLICT (embedding_key) DO NOTHING"""),
                    [(key, MODEL, REVISION, json.dumps(vec, allow_nan=False))
                     for key, vec in zip(missing, vectors, strict=True)],
                )
            encoded += len(missing)

    with conn.transaction(), conn.cursor() as cur:
        cur.executemany(
            config.sql("""INSERT INTO rag.chunks (index_version, chunk_id, applicable_models, payload, embedding_key)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (index_version, chunk_id) DO UPDATE
               SET applicable_models = EXCLUDED.applicable_models, payload = EXCLUDED.payload,
                   embedding_key = EXCLUDED.embedding_key"""),
            [(index_version, cid, chunks[cid]["applicable_models"], Jsonb(chunks[cid]), keys[cid])
             for cid in sorted(chunks)],
        )
    return encoded


def init_statements(conn):
    """016_chunks.sql을 DB_SCHEMA에 맞춰 문장 단위로 돌려준다. 이미 있는 스키마·확장은 만들지 않는다.
    Supabase 팀 계정은 DB 수준 CREATE 권한이 없어 IF NOT EXISTS여도 CREATE SCHEMA가 거부되기 때문이다."""
    text = SCHEMA.read_text(encoding="utf-8").replace("CREATE SCHEMA IF NOT EXISTS rag;",
                                                      f"CREATE SCHEMA IF NOT EXISTS {config.DB_SCHEMA};")
    out = []
    for stmt in (s.strip() for s in config.sql(text).split(";")):
        body = chr(10).join(l for l in stmt.splitlines() if not l.lstrip().startswith("--")).strip()
        if not body:
            continue
        words = body.split()
        if body.startswith("CREATE SCHEMA IF NOT EXISTS") and conn.execute(
                "SELECT 1 FROM pg_namespace WHERE nspname = %s", (words[5],)).fetchone():
            continue
        if body.startswith("CREATE EXTENSION IF NOT EXISTS") and conn.execute(
                "SELECT 1 FROM pg_extension WHERE extname = %s", (words[5],)).fetchone():
            continue
        out.append(body)
    return out


def upload_bm25(conn, path: Path, index_version: str) -> dict:
    """BM25 색인 파일과 메타(청크 sha)를 DB_SCHEMA.bm25_index에 덮어쓴다. 같은 청크로 만든 벡터 색인이 있어야 한다."""
    meta_path = path.with_suffix(".meta.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    n = conn.execute(config.sql("SELECT count(*) FROM rag.chunks WHERE index_version=%s"), (index_version,)).fetchone()[0]
    if meta.get("n_chunks") is not None and n != meta["n_chunks"]:
        raise SystemExit(f"벡터 색인 {index_version}은 {n}청크인데 BM25는 {meta['n_chunks']}청크예요. 같은 청크로 다시 만드세요.")
    with conn.transaction():
        conn.execute(config.sql("""INSERT INTO rag.bm25_index (index_version, meta, payload) VALUES (%s, %s, %s)
            ON CONFLICT (index_version) DO UPDATE SET meta=EXCLUDED.meta, payload=EXCLUDED.payload, created_at=now()"""),
                     (index_version, Jsonb(meta), path.read_bytes()))
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="테이블과 모델 필터 인덱스 생성")
    load = commands.add_parser("load", help="청크 JSONL 적재")
    load.add_argument("jsonl", type=Path)
    load.add_argument("--index-version", required=True)
    bm25 = commands.add_parser("bm25", help="index/bm25.pkl을 DB에 올림 (Git 연결 배포용, app/bm25_store.py가 받음)")
    bm25.add_argument("--index-version", required=True, help="벡터 색인과 같은 이름 (서버 INDEX_VERSION)")
    bm25.add_argument("--path", type=Path, default=Path(__file__).resolve().parents[1] / "index" / "bm25.pkl")
    args = parser.parse_args()
    load_dotenv()
    if not os.getenv("DATABASE_URL"):
        parser.exit(2, "환경 변수 또는 .env에 DATABASE_URL을 설정하세요.\n")
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conn:
        if args.command == "init":
            with conn.transaction():
                for stmt in init_statements(conn):
                    conn.execute(stmt)
            print(f"{config.DB_SCHEMA}.embeddings, {config.DB_SCHEMA}.chunks 준비 완료")
        elif args.command == "bm25":
            meta = upload_bm25(conn, args.path, args.index_version)
            print(f"{args.index_version}: BM25 {meta.get('n_chunks')}청크 · sha {str(meta.get('chunks_sha256'))[:12]}… 올림")
        else:
            chunks = read_chunks(args.jsonl)
            encoded = index_chunks(conn, chunks, args.index_version)
            print(f"{args.index_version}: 청크 {len(chunks)}개 적재, 새로 임베딩한 본문 {encoded}개")


if __name__ == "__main__":
    main()

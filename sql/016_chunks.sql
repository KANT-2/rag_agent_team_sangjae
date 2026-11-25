-- Supabase와 로컬 PostgreSQL에서 같은 스키마를 사용한다.
CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;
SET LOCAL search_path TO pg_catalog, extensions, public;
CREATE SCHEMA IF NOT EXISTS rag;

CREATE TABLE IF NOT EXISTS rag.embeddings (
    embedding_key text PRIMARY KEY,
    model_name text NOT NULL,
    model_revision text NOT NULL,
    embedding vector(1024) NOT NULL
);

CREATE TABLE IF NOT EXISTS rag.chunks (
    index_version text NOT NULL,
    chunk_id text NOT NULL,
    applicable_models text[] NOT NULL,
    payload jsonb NOT NULL,
    embedding_key text NOT NULL REFERENCES rag.embeddings (embedding_key),
    PRIMARY KEY (index_version, chunk_id)
);

CREATE INDEX IF NOT EXISTS chunks_applicable_models_gin
    ON rag.chunks USING gin (applicable_models);

-- BM25 색인 파일(index/bm25.pkl)을 DB에 보관한다. 색인은 Git에 넣지 않으므로, Git 연결 배포(Vercel)에서는
-- 서버가 처음 켜질 때 여기서 받아 온다 (app/bm25_store.py, 적재: python -m scripts.index_chunks bm25)
CREATE TABLE IF NOT EXISTS rag.bm25_index (
    index_version text PRIMARY KEY,
    meta jsonb NOT NULL,
    payload bytea NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

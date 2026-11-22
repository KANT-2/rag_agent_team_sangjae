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

"""DB_SCHEMA 설정 (Supabase 팀 계정 스키마): python -m pytest -q"""
import importlib

import pytest

from app import config
from scripts import index_chunks as indexer


class FakeConn:
    """pg_namespace·pg_extension 조회만 흉내 낸다."""

    def __init__(self, schemas=(), extensions=()):
        self.schemas, self.extensions = set(schemas), set(extensions)

    def execute(self, query, params):
        pool = self.schemas if "pg_namespace" in query else self.extensions
        return type("R", (), {"fetchone": lambda _: (1,) if params[0] in pool else None})()


def test_default_schema_is_rag_and_sql_unchanged():
    assert config.DB_SCHEMA == "rag"
    q = "SELECT * FROM rag.chunks c JOIN rag.embeddings e USING (embedding_key)"
    assert config.sql(q) == q


def test_sql_uses_configured_schema(monkeypatch):
    monkeypatch.setattr(config, "DB_SCHEMA", "p3_sangjae_rag")
    assert config.sql("FROM rag.chunks JOIN rag.embeddings") == "FROM p3_sangjae_rag.chunks JOIN p3_sangjae_rag.embeddings"


def test_invalid_schema_name_is_rejected(monkeypatch):
    monkeypatch.setenv("DB_SCHEMA", "rag; DROP TABLE x")
    with pytest.raises(ValueError, match="DB_SCHEMA"):
        importlib.reload(config)
    monkeypatch.delenv("DB_SCHEMA")
    importlib.reload(config)


def test_init_skips_existing_schema_and_extension(monkeypatch):
    """Supabase 팀 계정: 스키마·vector 확장이 이미 있으면 CREATE SCHEMA/EXTENSION을 보내지 않는다."""
    monkeypatch.setattr(config, "DB_SCHEMA", "p3_sangjae_rag")
    stmts = indexer.init_statements(FakeConn({"extensions", "p3_sangjae_rag"}, {"vector"}))
    assert not any(s.startswith(("CREATE SCHEMA", "CREATE EXTENSION")) for s in stmts)
    assert any("CREATE TABLE IF NOT EXISTS p3_sangjae_rag.chunks" in s for s in stmts)
    assert all("rag.chunks" not in s.replace("p3_sangjae_rag.", "") for s in stmts)


def test_init_creates_missing_schema_and_extension():
    stmts = indexer.init_statements(FakeConn())
    assert "CREATE SCHEMA IF NOT EXISTS rag" in stmts
    assert "CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions" in stmts
    assert any(x.startswith("CREATE INDEX IF NOT EXISTS chunks_applicable_models_gin") for x in stmts)
    assert stmts[-1].startswith("CREATE TABLE IF NOT EXISTS rag.bm25_index")  # Git 배포용 BM25 보관

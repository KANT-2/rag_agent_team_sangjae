"""요청 기록을 DB(DB_SCHEMA.run_log)에 남긴다 — 공식 평가 응답 보관용.

Vercel 서버는 디스크가 임시(/tmp)라 runs/ 파일이 인스턴스와 함께 사라지고, 함수 로그는 한 줄을 500자에서 자른다.
11/25 22:00 제출(#55)은 그래서 답변 원문을 하나도 남기지 못했다. RUN_LOG_DB=1이면 응답 전체를 이 표에 쓴다.

- 응답에는 영향을 주지 않는다: 연결·쓰기 실패는 경고 로그만 남기고 넘어간다.
- 표는 처음 쓸 때 만든다 (IF NOT EXISTS). 연결은 프로세스 안에서 재사용한다.
- 꺼내기: python -m scripts.export_run_log --since "2026-11-26 09:00" --until "2026-11-26 10:00"
"""
from __future__ import annotations

import logging
import os
import threading

from app import config

log = logging.getLogger("app.run_store")
ENABLED = os.getenv("RUN_LOG_DB") == "1"
TIMEOUT_S = float(os.getenv("RUN_LOG_DB_TIMEOUT_S", "3"))

DDL = """CREATE TABLE IF NOT EXISTS rag.run_log (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    request_id TEXT,
    question TEXT,
    answer TEXT,
    abstained BOOLEAN,
    status TEXT,
    commit TEXT,
    index_version TEXT,
    total_tokens INTEGER,
    latency_ms REAL,
    record JSONB NOT NULL,
    stages JSONB
);
CREATE INDEX IF NOT EXISTS run_log_created_at ON rag.run_log (created_at)"""

INSERT = """INSERT INTO rag.run_log (request_id, question, answer, abstained, status, commit, index_version,
    total_tokens, latency_ms, record, stages) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""

_lock = threading.Lock()
_conn = None
_ready = False


def _connect():
    import psycopg
    return psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, connect_timeout=max(1, int(TIMEOUT_S)),
                           options=f"-c statement_timeout={int(TIMEOUT_S * 1000)}")


def row(record: dict) -> tuple:
    resp = record.get("response") or {}
    usage = resp.get("usage") or {}
    cfg = record.get("config") or {}
    return (record.get("request_id"), record.get("question"), resp.get("answer"), resp.get("abstained"),
            record.get("status"), record.get("commit"), cfg.get("index_version"), usage.get("total_tokens"),
            (record.get("latency_ms") or {}).get("total"))


def save(record: dict, stages: list | None = None) -> bool:
    """기록 한 건을 쓴다. 성공하면 True. 꺼져 있거나 실패하면 False (응답은 그대로 나간다)."""
    global _conn, _ready
    if not ENABLED or not os.getenv("DATABASE_URL"):
        return False
    from psycopg.types.json import Jsonb
    with _lock:
        for attempt in (1, 2):  # 끊긴 연결을 한 번만 다시 잇는다
            try:
                if _conn is None or _conn.closed:
                    _conn = _connect()
                if not _ready:
                    for stmt in config.sql(DDL).split(";"):
                        _conn.execute(stmt)
                    _ready = True
                _conn.execute(config.sql(INSERT), (*row(record), Jsonb(record), Jsonb(stages or [])))
                return True
            except Exception as e:  # noqa: BLE001 — 기록 실패가 응답을 막으면 안 된다
                log.warning("run_store 기록 실패 (%s/2): %s: %s", attempt, type(e).__name__, str(e)[:200])
                try:
                    if _conn is not None:
                        _conn.close()
                except Exception:  # noqa: BLE001
                    pass
                _conn = None
    return False

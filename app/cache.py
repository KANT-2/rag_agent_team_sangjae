"""정확 일치 답변 캐시 (#28). 기본은 꺼짐 — 공식 제출 서버에서는 켜지 않는다.

ANSWER_CACHE=off(기본) | memory(서버 프로세스 안, 재시작하면 비워짐) | db(DATABASE_URL의 DB_SCHEMA.answer_cache 표)

키는 아래가 모두 같을 때만 같다 (하나라도 바뀌면 다른 답으로 본다):
- 원질문 (NFKC·앞뒤 공백 제거·연속 공백 1칸. 띄어쓰기 외 표현 차이는 다른 질문)
- 질문에서 뽑은 제품 코드 (T830DW와 T835DW는 다른 키)
- 색인 버전·검색/생성 설정(PIPELINE_CONFIG: 모드·k·모델·임베딩 모델·프롬프트 버전 등)
- 리라이트 켜짐 여부와 동의어 규칙 파일 내용, 제품 별칭 파일 내용
- 서버 코드 커밋
성공 응답(OK·NO_EVIDENCE)만 저장한다. 오류·시간 초과는 저장하지 않는다.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import unicodedata
from functools import lru_cache

import psycopg
from psycopg.types.json import Jsonb

from app import config

log = logging.getLogger(__name__)
CACHEABLE = ("OK", "NO_EVIDENCE")


def normalize_question(question: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", question)).strip()


@lru_cache(maxsize=1)
def _rules_digest() -> str:
    from app.products import ALIASES_PATH
    from app.rewrite import SYNONYMS_PATH
    h = hashlib.sha256()
    for path in (SYNONYMS_PATH, ALIASES_PATH):
        h.update(path.read_bytes())
    return h.hexdigest()[:16]


def cache_key(question: str, products: list[str]) -> str:
    settings = {k: v for k, v in config.PIPELINE_CONFIG.items() if k != "answer_cache"}
    material = {
        "question": normalize_question(question),
        "products": sorted(products),
        "config": settings,
        "rules": _rules_digest(),
        "commit": config.COMMIT,
    }
    return hashlib.sha256(json.dumps(material, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class MemoryCache:
    def __init__(self):
        self.data: dict[str, dict] = {}

    def get(self, key: str) -> dict | None:
        return self.data.get(key)

    def set(self, key: str, question: str, value: dict) -> None:
        self.data[key] = value


class DbCache:
    """DB_SCHEMA.answer_cache 표. DB 오류는 미적중으로 보고 답변은 그대로 진행한다."""

    def __init__(self):
        self.ready = False

    def _connect(self):
        return psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2)

    def _ensure(self, db) -> None:
        if not self.ready:
            db.execute(config.sql("""CREATE TABLE IF NOT EXISTS rag.answer_cache (
                cache_key text PRIMARY KEY, question text NOT NULL, value jsonb NOT NULL,
                created_at timestamptz NOT NULL DEFAULT now())"""))
            self.ready = True

    def get(self, key: str) -> dict | None:
        try:
            with self._connect() as db:
                db.execute("SET LOCAL statement_timeout = '1000ms'")
                self._ensure(db)
                row = db.execute(config.sql("SELECT value FROM rag.answer_cache WHERE cache_key=%s"), (key,)).fetchone()
                return row[0] if row else None
        except psycopg.Error as exc:
            log.warning("answer cache get failed: %s", type(exc).__name__)
            return None

    def set(self, key: str, question: str, value: dict) -> None:
        try:
            with self._connect() as db:
                db.execute("SET LOCAL statement_timeout = '1000ms'")
                self._ensure(db)
                db.execute(config.sql("""INSERT INTO rag.answer_cache (cache_key, question, value) VALUES (%s, %s, %s)
                    ON CONFLICT (cache_key) DO UPDATE SET value=EXCLUDED.value, created_at=now()"""),
                           (key, question, Jsonb(value)))
        except psycopg.Error as exc:
            log.warning("answer cache set failed: %s", type(exc).__name__)


@lru_cache(maxsize=1)
def backend() -> MemoryCache | DbCache | None:
    mode = config.ANSWER_CACHE
    return {"off": None, "memory": MemoryCache(), "db": DbCache()}[mode]


def lookup(question: str, products: list[str]) -> tuple[str | None, dict | None]:
    """(키, 저장된 값). 캐시가 꺼져 있으면 (None, None)."""
    store = backend()
    if store is None:
        return None, None
    key = cache_key(question, products)
    return key, store.get(key)


def save(key: str | None, question: str, result: dict) -> None:
    store = backend()
    if store is None or key is None or result.get("status") not in CACHEABLE or result.get("error"):
        return
    store.set(key, question, {"response": result["response"], "status": result["status"]})

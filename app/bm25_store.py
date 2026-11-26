"""BM25 색인 불러오기: 로컬 index/bm25.pkl이 있으면 그것을, 없으면 DB(DB_SCHEMA.bm25_index)에서 받는다.

색인은 PDF에서 나온 자료라 Git에 넣지 않는다. Git 연결 배포(Vercel)에는 파일이 없으므로 서버가 처음 켜질 때
INDEX_VERSION과 같은 이름의 색인을 DB에서 한 번 받아 /tmp에 두고 쓴다 (적재: python -m scripts.index_chunks bm25).
"""
from __future__ import annotations

import os
import pickle
import tempfile
import threading
from pathlib import Path

import psycopg

from app import config
from app.bm25 import INDEX_PATH, BM25Index


def _cache_path() -> Path:
    return Path(tempfile.gettempdir()) / f"bm25-{config.DB_SCHEMA}-{config.INDEX_VERSION}.pkl"


def fetch(index_version: str) -> bytes:
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5) as db:
        row = db.execute(config.sql("SELECT payload FROM rag.bm25_index WHERE index_version=%s"),
                         (index_version,)).fetchone()
    if row is None:
        raise FileNotFoundError(f"{config.DB_SCHEMA}.bm25_index에 {index_version} 색인이 없어요. "
                                "python -m scripts.index_chunks bm25 --index-version …로 올리세요.")
    return bytes(row[0])


# 콜드 스타트 직후 동시에 들어온 요청이 같은 .part 파일을 함께 쓰다 replace가 실패한 적이 있다 (11/26, RetrievalError).
# 한 프로세스 안에서는 한 번만 받고, 이름도 프로세스·스레드별로 달리 써서 다른 프로세스와도 겹치지 않게 한다.
_DOWNLOAD_LOCK = threading.Lock()


def _download(cached: Path) -> None:
    with _DOWNLOAD_LOCK:
        if cached.exists():  # 기다리는 동안 다른 요청이 받아 둔 경우
            return
        data = fetch(config.INDEX_VERSION)
        tmp = cached.with_name(f"{cached.name}.{os.getpid()}.{threading.get_ident()}.part")
        tmp.write_bytes(data)
        try:
            os.replace(tmp, cached)
        except OSError:
            if not cached.exists():
                raise
            tmp.unlink(missing_ok=True)


def load_index(path: Path = INDEX_PATH) -> BM25Index:
    if path.exists():
        return BM25Index.load(path)
    cached = _cache_path()
    if not cached.exists():
        _download(cached)
    with cached.open("rb") as f:
        return pickle.load(f)

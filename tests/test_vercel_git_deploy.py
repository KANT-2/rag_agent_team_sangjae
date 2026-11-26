"""Vercel Git 연결 배포: BM25를 DB에서 받기, Vercel 기본 설정 (python -m pytest -q)"""
import importlib
import json
import pickle
from pathlib import Path

import pytest

from app import bm25_store, config
from app.bm25 import BM25Index

ROOT = Path(__file__).resolve().parent.parent


def tiny_index() -> BM25Index:
    chunks = [{"chunk_id": f"c{i}", "applicable_models": ["MFC-L2805DW"], "document_id": "MAN-LASER-CVL2508",
               "text": t, "title": ""} for i, t in enumerate(["토너 교체 방법", "용지 걸림 해결", "무선 LAN 설정"])]
    return BM25Index.build(chunks, {"n_chunks": 3})


def test_local_file_wins(tmp_path, monkeypatch):
    path = tmp_path / "bm25.pkl"
    tiny_index().save(path)
    monkeypatch.setattr(bm25_store, "fetch", lambda v: pytest.fail("로컬 파일이 있으면 DB를 부르지 않는다"))
    assert bm25_store.load_index(path).ids == ["c0", "c1", "c2"]


def test_db_fetch_when_no_file_and_cached(tmp_path, monkeypatch):
    blob = pickle.dumps(tiny_index())
    calls = []
    monkeypatch.setattr(bm25_store, "fetch", lambda v: calls.append(v) or blob)
    monkeypatch.setattr(bm25_store, "_cache_path", lambda: tmp_path / "cache.pkl")
    missing = tmp_path / "none.pkl"
    first = bm25_store.load_index(missing)
    second = bm25_store.load_index(missing)
    assert first.ids == second.ids == ["c0", "c1", "c2"]
    assert calls == [config.INDEX_VERSION]  # 두 번째는 /tmp 캐시
    assert first.search("토너 교체", k=1)[0]["chunk_id"] == "c0"


def test_vercel_defaults_only_on_vercel(monkeypatch):
    for k in ("DB_SCHEMA", "INDEX_VERSION", "RUNS_DIR"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setattr("dotenv.main.find_dotenv", lambda *a, **k: "")  # 로컬 .env는 읽지 않게
    cfg = importlib.reload(config)
    want = dict(l.split("=", 1) for l in (ROOT / "deploy/vercel/vercel.env").read_text(encoding="utf-8").splitlines()
                if l and not l.startswith("#"))
    assert cfg.DB_SCHEMA == want["DB_SCHEMA"] and cfg.INDEX_VERSION == want["INDEX_VERSION"]
    assert cfg.RUNS_DIR == "/tmp/runs"
    monkeypatch.delenv("VERCEL")
    for k in ("DB_SCHEMA", "INDEX_VERSION", "RUNS_DIR", "PIPELINE_MODE", "ANSWER_CACHE"):
        monkeypatch.delenv(k, raising=False)
    importlib.reload(config)


def test_root_vercel_config_matches_entrypoint():
    vercel = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    assert (ROOT / "index.py").exists() and "index.py" in vercel["functions"]
    assert vercel["functions"]["index.py"]["maxDuration"] <= 60 and vercel["regions"] == ["bom1"]
    assert "from app.main import app" in (ROOT / "index.py").read_text(encoding="utf-8")
    # 프로젝트 프리셋이 Other여도 FastAPI로 빌드하고, 서버용 패키지만 설치한다 (streamlit 등 포함 시 500MB 초과)
    assert vercel["framework"] == "fastapi"
    assert vercel["installCommand"] == "pip install -r deploy/vercel/requirements.txt"
    slim = {line.split("==")[0].split("[")[0].strip() for line in
            (ROOT / "deploy/vercel/requirements.txt").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")}
    assert {"fastapi", "psycopg", "kiwipiepy"} <= slim and not {"streamlit", "pdfplumber"} & slim


def test_concurrent_cold_start_downloads_once(tmp_path, monkeypatch):
    """11/26: 콜드 스타트 직후 동시 요청이 같은 .part 파일을 쓰다 RetrievalError가 났다. 동시에 불러도 한 번만 받고 모두 성공한다."""
    import threading
    import time
    blob = pickle.dumps(tiny_index())
    calls = []

    def slow_fetch(v):
        calls.append(v)
        time.sleep(0.2)  # 다른 요청이 그 사이에 들어오게
        return blob

    monkeypatch.setattr(bm25_store, "fetch", slow_fetch)
    monkeypatch.setattr(bm25_store, "_cache_path", lambda: tmp_path / "cache.pkl")
    missing = tmp_path / "none.pkl"
    results, errors = [], []

    def worker():
        try:
            results.append(bm25_store.load_index(missing).ids)
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert results == [["c0", "c1", "c2"]] * 8
    assert len(calls) == 1
    assert not list(tmp_path.glob("*.part"))

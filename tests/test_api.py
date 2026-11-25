"""#23 서버 골격 테스트: python -m pytest -q"""
import json
import time

import pytest
from fastapi.testclient import TestClient

from app import config, main, pipeline


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", str(tmp_path))
    monkeypatch.setattr(config, "RUN_ID", "test")
    return TestClient(main.app)


def read_log(tmp_path):
    return [json.loads(l) for l in (tmp_path / "test.jsonl").read_text(encoding="utf-8").splitlines()]


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_health_trailing_slash_no_redirect(client):
    r = client.get("/health/", follow_redirects=False)
    assert r.status_code not in (301, 302, 307, 308)


def test_invoke_connection_test_response(client, tmp_path, monkeypatch):
    monkeypatch.setitem(config.PIPELINE_CONFIG, "mode", "stub")
    r = client.post("/agent/invoke", json={"question": "MFC-L2805DW ADF 용량은?", "request_id": "r1"})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/json")
    assert r.json() == {
        "answer": "연결 테스트용 응답입니다.", "evidence": [], "abstained": True,
        "usage": {"model": "gpt-6-luna", "input_tokens": 0, "output_tokens": 0, "total_tokens": 0,
                  "embedding_model": "text-embedding-3-small", "cache_hit": False},
    }
    rec = read_log(tmp_path)[0]
    assert rec["request_id"] == "r1" and rec["status"] == "NO_EVIDENCE"
    assert rec["latency_ms"]["total"] >= 0


@pytest.mark.parametrize("body", [b"not json", b"[]", b'{"request_id": "r2"}', b'{"question": ""}'])
def test_invoke_bad_request_still_200_refusal(client, body, tmp_path):
    r = client.post("/agent/invoke", content=body, headers={"content-type": "application/json"})
    assert r.status_code == 200
    data = r.json()
    assert data["abstained"] is True and data["evidence"] == [] and data["answer"]
    assert read_log(tmp_path)[0]["error"]["stage"] == "request"


def test_invoke_retrieval_error(client, monkeypatch, tmp_path):
    def boom(q, rid):
        raise pipeline.RetrievalError("db down")
    monkeypatch.setattr(pipeline, "answer", boom)
    r = client.post("/agent/invoke", json={"question": "q", "request_id": "r3"})
    assert r.status_code == 200 and r.json()["abstained"] is True
    assert r.json()["retrieved_chunk_ids"] == []
    assert read_log(tmp_path)[0]["status"] == "RETRIEVAL_ERROR"


def test_invoke_unexpected_error(client, monkeypatch, tmp_path):
    monkeypatch.setattr(pipeline, "answer", lambda q, rid: 1 / 0)
    r = client.post("/agent/invoke", json={"question": "q", "request_id": "r4"})
    assert r.status_code == 200 and r.json()["abstained"] is True
    assert read_log(tmp_path)[0]["status"] == "GENERATION_ERROR"


def test_invoke_deadline(client, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DEADLINE_S", 0.2)
    monkeypatch.setattr(pipeline, "answer", lambda q, rid: time.sleep(1))
    t0 = time.perf_counter()
    r = client.post("/agent/invoke", json={"question": "q", "request_id": "r5"})
    assert time.perf_counter() - t0 < 1.0
    assert r.status_code == 200 and r.json()["abstained"] is True
    assert read_log(tmp_path)[0]["status"] == "TIMEOUT"


def test_invoke_size_and_list_limits(client, monkeypatch):
    big = {
        "response": {
            "answer": "가" * 100_000,
            "evidence": [{"document_id": "MAN-LASER-CVL2508", "pdf_page": i} for i in range(1, 9)],
            "abstained": False,
            "retrieved_chunk_ids": [f"c{i}" for i in range(30)],
        },
        "status": "OK", "calls": [], "error": None,
    }
    monkeypatch.setattr(pipeline, "answer", lambda q, rid: big)
    r = client.post("/agent/invoke", json={"question": "q", "request_id": "r6"})
    assert r.status_code == 200
    assert len(r.content) <= 64 * 1024
    data = r.json()
    assert len(data["evidence"]) == 5 and len(data["retrieved_chunk_ids"]) == 20


def test_run_error_logged_separately_with_secrets_masked(monkeypatch, caplog, tmp_path):
    """run_log 줄은 500자에서 잘리므로 error를 run_error로 따로 남기고, 비밀은 가린다."""
    import logging
    from app import config as cfg
    from app import main as m
    monkeypatch.setattr(cfg, "RUNS_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p%21%40ss@h:5432/db")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-abcdef")
    caplog.set_level(logging.WARNING)
    m.write_run_log({"question": "x" * 600, "error": {"stage": "retrieval", "type": "OperationalError",
                     "message": "bad postgresql://u:p%21%40ss@h:5432/db pw p!@ss key sk-test-abcdef"}})
    out = " ".join(r.getMessage() for r in caplog.records if r.getMessage().startswith("run_error"))
    assert "OperationalError" in out and "retrieval" in out
    assert "p!@ss" not in out and "p%21%40ss" not in out and "sk-test-abcdef" not in out

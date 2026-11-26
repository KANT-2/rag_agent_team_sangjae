"""공식 평가 응답 보관(app/run_store.py): 켜면 응답 전체를 DB에 쓰고, 실패해도 응답은 그대로 나간다."""
import pytest
from fastapi.testclient import TestClient

from app import config, main, run_store


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", str(tmp_path))
    monkeypatch.setattr(config, "RUN_ID", "test")
    monkeypatch.setitem(config.PIPELINE_CONFIG, "mode", "stub")
    return TestClient(main.app)


def test_invoke_saves_full_record_when_enabled(client, monkeypatch):
    saved = []
    monkeypatch.setattr(run_store, "ENABLED", True)
    monkeypatch.setattr(run_store, "save", lambda record, stages=None: saved.append(record) or True)
    r = client.post("/agent/invoke", json={"question": "MFC-L2805DW ADF 용량은?", "request_id": "r-keep"})
    assert r.status_code == 200
    assert len(saved) == 1
    rec = saved[0]
    assert rec["request_id"] == "r-keep" and rec["question"] == "MFC-L2805DW ADF 용량은?"
    assert rec["response"]["answer"] == r.json()["answer"]  # 응답 본문이 그대로 남는다
    assert rec["response"]["usage"]["total_tokens"] == 0


def test_invoke_not_saved_when_disabled(client, monkeypatch):
    monkeypatch.setattr(run_store, "ENABLED", False)
    monkeypatch.setattr(run_store, "save", lambda *a, **k: pytest.fail("꺼져 있으면 DB에 쓰지 않는다"))
    assert client.post("/agent/invoke", json={"question": "q", "request_id": "r"}).status_code == 200


def test_db_failure_does_not_change_response(client, monkeypatch):
    monkeypatch.setattr(run_store, "ENABLED", True)
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")
    monkeypatch.setattr(run_store, "_conn", None)

    def broken():
        raise OSError("db down")

    monkeypatch.setattr(run_store, "_connect", broken)
    r = client.post("/agent/invoke", json={"question": "MFC-L2805DW ADF 용량은?", "request_id": "r-down"})
    assert r.status_code == 200 and r.json()["answer"] == "연결 테스트용 응답입니다."
    assert run_store.save({"request_id": "x"}) is False


def test_save_creates_table_once_and_inserts(monkeypatch):
    calls = []

    class FakeConn:
        closed = False

        def execute(self, sql, params=None):
            calls.append((sql.split()[0], params))

    monkeypatch.setattr(run_store, "ENABLED", True)
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")
    monkeypatch.setattr(run_store, "_conn", None)
    monkeypatch.setattr(run_store, "_ready", False)
    monkeypatch.setattr(run_store, "_connect", FakeConn)
    rec = {"request_id": "r1", "question": "q", "status": "OK", "commit": "abc", "latency_ms": {"total": 12.5},
           "config": {"index_version": "v5.4-openai-1024"},
           "response": {"answer": "답", "abstained": False, "usage": {"total_tokens": 3000}}}
    assert run_store.save(rec, [{"stage": "bm25"}]) is True
    assert run_store.save(rec) is True
    kinds = [k for k, _ in calls]
    assert kinds.count("CREATE") == 2 and kinds.count("INSERT") == 2  # 표·색인은 처음 한 번만
    params = [p for k, p in calls if k == "INSERT"][0]
    assert params[:9] == ("r1", "q", "답", False, "OK", "abc", "v5.4-openai-1024", 3000, 12.5)
    assert config.DB_SCHEMA + ".run_log" in config.sql(run_store.INSERT)


def test_export_markdown_lists_answer_and_citations():
    from scripts.export_run_log import markdown
    md = markdown([{"received_kst": "2026-11-26 09:01:02", "request_id": "uuid-1", "question": "q|1",
                    "latency_ms": {"total": 2300},
                    "response": {"answer": "297mm입니다.", "abstained": False, "usage": {"total_tokens": 2880},
                                 "evidence": [{"document_id": "MAN-INKJET-CVT830", "pdf_page": 459}]}}])
    assert "09:01:02" in md and "297mm입니다." in md and "INKJET 459" in md and "q\|1" in md and "2.3초" in md

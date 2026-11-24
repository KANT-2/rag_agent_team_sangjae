"""#27 시연 화면 로직 테스트 (Streamlit 없이): python -m pytest -q"""
import json

import httpx

from ui import view

BODY = {"answer": "약 920 W입니다.", "abstained": False,
        "evidence": [{"document_id": "MAN-LASER-CVL2508", "pdf_page": 622, "title": "일반 사양 > 소비 전력",
                      "url": "https://example.test/PDF.pdf#page=622"}],
        "retrieved_chunk_ids": ["MAN-LASER-CVL2508#p622#05", "QSG-INKJET-CVT830#p003#02"],
        "usage": {"model": "gpt-6-luna", "input_tokens": 10, "output_tokens": 2, "total_tokens": 12,
                  "embedding_model": "text-embedding-3-small", "cache_hit": False}}


def client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_ask_sends_runner_request():
    seen = {}

    def handler(req):
        seen["path"] = req.url.path
        seen["body"] = json.loads(req.content)
        return httpx.Response(200, json=BODY)

    r = view.ask(client(handler), "http://x/", "피크 소비 전력?")
    assert seen["path"] == "/agent/invoke" and seen["body"]["question"] == "피크 소비 전력?"
    assert seen["body"]["request_id"].startswith("ui-") and r["request_id"] == seen["body"]["request_id"]
    assert r["body"] == BODY and r["error"] is None and view.status_of(r) == "답변" and r["latency_ms"] >= 0


def test_ask_errors_are_reported_not_raised():
    r = view.ask(client(lambda req: httpx.Response(500)), "http://x", "q")
    assert r["error"] == "HTTP 500" and view.status_of(r) == "오류"

    def refuse(req):
        raise httpx.ConnectError("refused", request=req)
    assert "연결할 수 없음" in view.ask(client(refuse), "http://x", "q")["error"]

    def slow(req):
        raise httpx.ReadTimeout("slow", request=req)
    assert "응답 없음" in view.ask(client(slow), "http://x", "q")["error"]


def test_refusal_status_and_health():
    r = view.ask(client(lambda req: httpx.Response(200, json={**BODY, "abstained": True, "evidence": []})), "http://x", "q")
    assert view.status_of(r) == "거부"
    assert view.health(client(lambda req: httpx.Response(200, json={"status": "ok"})), "http://x")
    assert not view.health(client(lambda req: httpx.Response(404)), "http://x")


def test_evidence_and_top_chunks_use_document_names(tmp_path):
    ev = view.evidence_rows(BODY)
    assert ev == [{"문서": "흑백 레이저 설명서", "PDF 쪽": 622, "제목": "일반 사양 > 소비 전력",
                   "링크": "https://example.test/PDF.pdf#page=622"}]
    chunks = tmp_path / "chunks.jsonl"
    chunks.write_text(json.dumps({"chunk_id": "MAN-LASER-CVL2508#p622#05", "title": "소비 전력", "pdf_page": 622},
                                 ensure_ascii=False), encoding="utf-8")
    rows = view.top_chunks(BODY, view.load_chunk_titles(chunks))
    assert rows[0]["제목"] == "소비 전력" and rows[1]["문서"] == "잉크젯 빠른 설정 가이드"
    assert view.load_chunk_titles(tmp_path / "none.jsonl") == {}


def test_md_table_escapes_pipes():
    md = view.md_table([{"a": "x|y", "b": None}])
    assert md.splitlines()[2] == "| x/y |  |" and view.md_table([]) == ""

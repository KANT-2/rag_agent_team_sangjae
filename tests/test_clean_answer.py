"""응답 answer의 제어 문자 정리 (11/24 공식 #39 20번 '*51' 깨짐): python -m pytest -q"""
import pytest
from fastapi.testclient import TestClient

from app import config, main, pipeline


@pytest.mark.parametrize("raw, clean", [
    ("원격 활성화 코드 **\x1b[31m*51\x1b[0m**을 누르세요.", "원격 활성화 코드 ***51**을 누르세요."),
    ("코드 **\x1a51**(출고 시 기본 설정)", "코드 **51**(출고 시 기본 설정)"),
    ("앞\x00뒤\x07끝\x7f", "앞뒤끝"),
])
def test_control_characters_removed(raw, clean):
    assert main.clean_answer(raw) == clean


def test_newlines_tabs_and_text_kept():
    text = "HL-L2464DW: 지원 안 함\nMFC-L2805DW:\t10BASE-T/100BASE-TX · [메뉴] > [설정] ▲/▼ ①\r\n"
    assert main.clean_answer(text) == text


def test_fit_response_cleans_and_still_rejects_empty():
    assert main.fit_response({"answer": "\x1b[31m*51\x1b[0m", "evidence": []})["answer"] == "*51"
    # 제어 문자만 있던 답은 빈 답으로 보지 않고 규격의 오류 문구로 바꾼다
    assert main.fit_response({"answer": "\x1b[0m\x1a", "evidence": []})["answer"] == main.ERROR_ANSWER


def test_invoke_returns_clean_answer(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", str(tmp_path))
    monkeypatch.setattr(config, "RUN_ID", "test")
    monkeypatch.setattr(pipeline, "answer", lambda q, rid: {
        "response": {"answer": "전화기에서 **\x1b[31m*51\x1b[0m**을 누르세요.", "abstained": False,
                     "evidence": [{"document_id": "MAN-INKJET-CVT830", "pdf_page": 351}]},
        "status": "OK", "calls": [], "error": None})
    r = TestClient(main.app).post("/agent/invoke", json={"question": "MFC-T930DW 원격 코드?", "request_id": "c1"})
    assert r.status_code == 200 and r.json()["answer"] == "전화기에서 ***51**을 누르세요."

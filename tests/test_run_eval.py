"""#24 평가기 테스트: python -m pytest -q"""
import importlib.util
import json
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("run_eval", ROOT / "eval" / "run_eval.py")
run_eval = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_eval)

USAGE = {"model": "gpt-6-luna", "input_tokens": 0, "output_tokens": 0, "total_tokens": 0,
         "embedding_model": "text-embedding-3-small", "cache_hit": False}  # API 규격 v2 (#41)
OK_BODY = {"answer": "50매까지 가능합니다.", "evidence": [{"document_id": "MAN-LASER-CVL2508", "pdf_page": 52}],
           "abstained": False, "retrieved_chunk_ids": ["MAN-LASER-CVL2508#p052#02"], "usage": USAGE}
REFUSAL = {"answer": "연결 테스트용 응답입니다.", "evidence": [], "abstained": True, "usage": USAGE}


def client_with(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_ok_and_abstained_status():
    c = client_with(lambda req: httpx.Response(200, json=OK_BODY))
    assert run_eval.call_invoke(c, "http://x", "q", "r")["status"] == "OK"
    c = client_with(lambda req: httpx.Response(200, json=REFUSAL))
    res = run_eval.call_invoke(c, "http://x", "q", "r")
    assert res["status"] == "NO_EVIDENCE" and res["retry_count"] == 0


def test_sends_question_and_request_id():
    seen = {}

    def handler(req):
        seen.update(json.loads(req.content))
        assert req.url.path == "/agent/invoke"
        return httpx.Response(200, json=REFUSAL)

    run_eval.call_invoke(client_with(handler), "http://x/", "질문", "rid-1")
    assert seen == {"question": "질문", "request_id": "rid-1"}


def test_retry_once_on_5xx_then_success():
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        return httpx.Response(503) if calls["n"] == 1 else httpx.Response(200, json=OK_BODY)

    res = run_eval.call_invoke(client_with(handler), "http://x", "q", "r")
    assert res["status"] == "OK" and res["retry_count"] == 1 and calls["n"] == 2


def test_5xx_twice_is_failure_not_refusal():
    res = run_eval.call_invoke(client_with(lambda req: httpx.Response(500)), "http://x", "q", "r")
    assert res["status"] == "GENERATION_ERROR" and res["response"] is None and res["retry_count"] == 1


def test_connection_error_retried_once():
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        raise httpx.ConnectError("refused", request=req)

    res = run_eval.call_invoke(client_with(handler), "http://x", "q", "r")
    assert res["status"] == "GENERATION_ERROR" and calls["n"] == 2


def test_timeout_not_retried():
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        raise httpx.ReadTimeout("slow", request=req)

    res = run_eval.call_invoke(client_with(handler), "http://x", "q", "r")
    assert res["status"] == "TIMEOUT" and res["response"] is None and calls["n"] == 1


def test_4xx_not_retried():
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        return httpx.Response(404)

    res = run_eval.call_invoke(client_with(handler), "http://x", "q", "r")
    assert res["status"] == "GENERATION_ERROR" and calls["n"] == 1


@pytest.mark.parametrize("body,expected", [
    ({"answer": "", "evidence": []}, "answer"),
    ({"answer": "a", "evidence": {}}, "evidence"),
    ({"answer": "a", "evidence": [{"pdf_page": 1}]}, "document_id"),
    ({"answer": "a", "evidence": [], "abstained": "yes"}, "abstained"),
    ({"answer": "a", "evidence": [], "retrieved_chunk_ids": ["c"] * 21}, "retrieved_chunk_ids"),
])
def test_format_errors_detected(body, expected):
    res = run_eval.call_invoke(client_with(lambda req: httpx.Response(200, json=body)), "http://x", "q", "r")
    assert res["status"] == "GENERATION_ERROR"
    assert res["error"]["stage"] == "response_format" and expected in res["error"]["message"]


def test_run_writes_log_and_summary(tmp_path):
    questions = run_eval.load_questions(ROOT / "eval" / "dev_gold.example.jsonl")
    c = client_with(lambda req: httpx.Response(200, json=REFUSAL))
    records = run_eval.run(questions, "http://x", "t1", tmp_path, {"mode": "stub"}, c, "abc1234")
    lines = (tmp_path / "t1.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == len(questions) == len(records)
    rec = json.loads(lines[0])
    assert rec["request_id"] == "t1-example-adf" and rec["question_id"] == "example-adf"
    assert rec["commit"] == "abc1234" and rec["config"] == {"mode": "stub"}
    for key in ["products", "response", "status", "latency_ms", "retry_count", "calls", "error", "cache_hit", "rewrite"]:
        assert key in rec
    s = run_eval.summarize(records)
    assert s["n"] == 2 and s["by_status"] == {"NO_EVIDENCE": 2} and s["completed_n"] == 2

    log = tmp_path / "score_log.md"
    run_eval.append_score_log(log, "t1", "abc1234", "stub", "연결 테스트", s)
    text = log.read_text(encoding="utf-8")
    assert "| t1 | abc1234 | 연결 테스트 | stub | 0/2/0 |" in text


def test_percentile_nearest_rank():
    vals = [2.1, 2.3, 2.4, 2.6, 2.8, 3.0, 3.1, 3.3, 3.9, 18.0]
    assert run_eval.percentile(vals, 50) == 2.8
    assert run_eval.percentile(vals, 95) == 18.0
    assert run_eval.percentile([], 95) is None

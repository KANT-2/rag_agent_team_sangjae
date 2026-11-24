"""제출 전 회귀 비교 테스트: python -m pytest -q"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
spec = importlib.util.spec_from_file_location("compare_runs", ROOT / "eval" / "compare_runs.py")
compare_runs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare_runs)
import metrics  # noqa: E402

LASER = "MAN-LASER-CVL2508"
GOLD = [
    {"question_id": "Q1", "question": "Q1?", "type": "answerable", "key_any": [["50"]],
     "gold": [{"document_id": LASER, "pdf_page": 52, "role": "value"}]},
    {"question_id": "N1", "question": "N1?", "type": "no_evidence", "gold": []},
]


def rec(qid, answer="50매", page=52, abstained=False, status="OK", error=None):
    body = {"answer": answer, "abstained": abstained, "usage": {"total_tokens": 10},
            "evidence": [] if abstained else [{"document_id": LASER, "pdf_page": page}],
            "retrieved_chunk_ids": [f"{LASER}#p{page:03d}#01"]}
    return {"question_id": qid, "question": f"{qid}?", "status": status, "error": error,
            "response": None if error else body, "latency_ms": {"total": 1000.0}}


GOOD = [rec("Q1"), rec("N1", answer="근거를 찾지 못했습니다", abstained=True, status="NO_EVIDENCE")]


def test_no_change():
    _, _, changes = compare_runs.compare(GOLD, GOOD, GOOD)
    assert changes == []


def test_regressions_detected():
    bad = [rec("Q1", answer="30매", page=99), rec("N1", answer="가격은 10만 원입니다")]
    _, _, changes = compare_runs.compare(GOLD, GOOD, bad)
    by = {c["question_id"]: c for c in changes}
    assert "Answer 1→0" in by["Q1"]["worse"] and "Hit@5 1→0" in by["Q1"]["worse"]
    assert by["N1"]["worse"] == ["거부 1→0"]


def test_error_is_regression_and_improvement_is_separate():
    err = [rec("Q1", status="TIMEOUT", error={"stage": "http"}), GOOD[1]]
    _, _, changes = compare_runs.compare(GOLD, GOOD, err)
    assert "상태 OK→TIMEOUT" in changes[0]["worse"]
    _, _, changes = compare_runs.compare(GOLD, err, GOOD)
    assert changes[0]["worse"] == [] and "Answer 0→1" in changes[0]["better"]


def test_cli_exit_code(tmp_path):
    g, b, a = tmp_path / "g.jsonl", tmp_path / "b.jsonl", tmp_path / "a.jsonl"
    g.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in GOLD), encoding="utf-8")
    b.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in GOOD), encoding="utf-8")
    a.write_text(json.dumps(rec("Q1", answer="30매"), ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "cmp.md"
    args = ["--gold", str(g), "--before", str(b), "--after", str(a), "--chunks", str(tmp_path / "none"),
            "--out", str(out)]
    assert compare_runs.main(args) == 0
    assert compare_runs.main(args + ["--fail-on-regression"]) == 1
    text = out.read_text(encoding="utf-8")
    assert "나빠진 문항 2개" in text and "| Q1 |" in text


def test_qsg_selfcheck_format_is_normalized():
    qsg = {"question_id": "Q1", "question": "Q1?", "answer": "최대 50매", "abstained": False,
           "evidence": [{"document_id": LASER, "pdf_page": 52}], "candidates": [f"{LASER}#p052#01"],
           "latency_s": 2.5, "error": None, "status": "OK"}
    s, rows = metrics.evaluate(GOLD[:1], [qsg])
    assert (s["hit5"], s["evidence"], s["answer"]) == (1, 1, 1) and s["p50_ms"] == 2500
    broken = {**qsg, "error": "RuntimeError: x", "status": None}
    s, rows = metrics.evaluate(GOLD[:1], [broken])
    assert rows[0]["status"] == "GENERATION_ERROR" and s["answer"] == 0

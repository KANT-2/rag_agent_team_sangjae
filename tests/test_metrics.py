"""#26 지표 계산 테스트: python -m pytest -q"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("metrics", ROOT / "eval" / "metrics.py")
metrics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics)

LASER = "MAN-LASER-CVL2508"
USAGE = {"input_tokens": 100, "output_tokens": 10, "total_tokens": 110}


def gold(qid, type_="answerable", pages=(52,), **extra):
    g = [{"document_id": LASER, "pdf_page": p, "role": "value"} for p in pages]
    return {"question_id": qid, "question": f"{qid}?", "type": type_, "gold": g if type_ == "answerable" else [],
            **extra}


def rec(qid, answer="50매", evidence=((LASER, 52),), ids=(f"{LASER}#p052#01",), abstained=False,
        status="OK", error=None, total=1000.0, response=True):
    body = {"answer": answer, "abstained": abstained, "usage": USAGE,
            "evidence": [{"document_id": d, "pdf_page": p} for d, p in evidence],
            "retrieved_chunk_ids": list(ids)}
    return {"request_id": f"run-{qid}", "question_id": qid, "question": f"{qid}?",
            "response": body if response else None, "status": status, "error": error,
            "latency_ms": {"total": total}}


def test_hit_evidence_answer_with_key_any():
    s, rows = metrics.evaluate([gold("Q1", key_any=[["50"], ["매"]])], [rec("Q1")])
    assert (s["hit5"], s["evidence"], s["answer"], s["answer_graded_n"]) == (1, 1, 1, 1)
    assert s["tokens_total"] == 110 and s["tokens_in"] == 100


def test_hit5_only_top5_and_value_role():
    ids = [f"{LASER}#p{p:03d}#01" for p in (1, 2, 3, 4, 5, 52)]
    _, rows = metrics.evaluate([gold("Q1")], [rec("Q1", ids=ids)])
    assert rows[0]["hit5"] == 0
    g = gold("Q2")
    g["gold"].append({"document_id": LASER, "pdf_page": 624, "role": "footnote"})
    _, rows = metrics.evaluate([g], [rec("Q2", ids=[f"{LASER}#p624#01"], evidence=[(LASER, 624)])])
    assert rows[0]["hit5"] == 0 and rows[0]["evidence"] == 0 and rows[0]["cited_roles"] == ["footnote"]


def test_page_span_from_chunk_meta():
    meta = {"c1": {"chunk_id": "c1", "document_id": LASER, "pdf_page": 51, "page_span": [51, 52]}}
    _, rows = metrics.evaluate([gold("Q1")], [rec("Q1", ids=["c1"])], meta)
    assert rows[0]["hit5"] == 1


def test_evidence_ignores_null_page():
    _, rows = metrics.evaluate([gold("Q1")], [rec("Q1", evidence=[(LASER, None)])])
    assert rows[0]["evidence"] == 0


def test_errors_score_zero_and_are_not_refusals():
    golds = [gold("Q1"), gold("N1", "no_evidence")]
    recs = [rec("Q1", response=False, status="TIMEOUT", error={"stage": "http"}),
            rec("N1", response=False, status="GENERATION_ERROR", error={"stage": "http"})]
    s, rows = metrics.evaluate(golds, recs)
    assert (s["hit5"], s["evidence"], s["answer"]) == (0, 0, 0)
    assert s["abstention"] == 0 and s["false_answer"] == 1 and s["false_abstention"] == 0
    assert s["completed_n"] == 0


def test_abstention_and_partial_answer():
    golds = [gold("N1", "no_evidence"), gold("O1", "out_of_scope"), gold("Q1")]
    recs = [rec("N1", answer="근거를 찾지 못했습니다.", abstained=True, evidence=[]),
            rec("O1", answer="DCP-L2600D는 지원 대상 모델 범위 밖입니다.", evidence=[]),
            rec("Q1", answer="A: 50매. B는 설명서에서 근거를 찾지 못했습니다.")]
    s, rows = metrics.evaluate(golds, recs)
    # Day-2 공지: abstained=true만 거부. '범위 밖' 문구만 있고 abstained=false면 거부로 세지 않는다.
    assert s["abstention"] == 1 and s["negative_n"] == 2 and rows[1]["abstention_ok"] is False
    assert rows[2]["refused"] is False and s["false_abstention"] == 0


def test_answerable_abstained_is_false_abstention():
    s, rows = metrics.evaluate([gold("Q1", key_any=[["50"]])], [rec("Q1", abstained=True, answer="근거 없음")])
    assert s["false_abstention"] == 1 and rows[0]["answer"] == 0


def test_manual_grades_and_ungraded():
    s, _ = metrics.evaluate([gold("Q1"), gold("Q2")], [rec("Q1"), rec("Q2")], manual={"Q1": 0.5})
    assert s["answer"] == 0.5 and s["answer_graded_n"] == 1 and s["answer_ungraded_n"] == 1
    assert metrics.score_cells(s) == ("2/2", "0.5/1 (+1 미채점)")


def test_model_coverage_for_comparison():
    g = gold("C1")
    g["gold"] = [{"document_id": LASER, "pdf_page": 623, "role": "value", "model": "HL-L2464DW"},
                 {"document_id": LASER, "pdf_page": 627, "role": "value", "model": "MFC-L2805DW"}]
    _, rows = metrics.evaluate([g], [rec("C1", ids=[f"{LASER}#p627#13"])])
    assert rows[0]["model_coverage"] == "1/2" and rows[0]["hit5"] == 1


def test_match_old_logs_without_question_id():
    r = rec("H02")
    r["question_id"] = None
    r["request_id"] = "H02"
    _, rows = metrics.evaluate([gold("H02")], [r])
    assert rows[0]["status"] == "OK"
    missing, _ = metrics.evaluate([gold("X9")], [])
    assert missing["by_status"] == {"MISSING": 1}


def test_latency_and_cost():
    s, _ = metrics.evaluate([gold("Q1"), gold("Q2")], [rec("Q1", total=100), rec("Q2", total=300)],
                            price_in=1.0, price_out=10.0)
    assert s["p50_ms"] == 100 and s["p95_ms"] == 300
    assert s["cost_usd"] == round(200 / 1e6 * 1 + 20 / 1e6 * 10, 4)


def test_report_renders():
    s, rows = metrics.evaluate([gold("Q1"), gold("N1", "no_evidence")],
                               [rec("Q1"), rec("N1", abstained=True, answer="근거를 찾지 못했습니다", evidence=[])])
    md = metrics.render_markdown("t1", s, rows)
    assert "| Hit@5 | 1/1 (100.0%) | 정답형 |" in md and "| N1 | no_evidence |" in md

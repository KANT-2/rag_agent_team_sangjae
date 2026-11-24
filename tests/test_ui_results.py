"""#27 평가 결과 페이지 로직 테스트 (Streamlit 없이): python -m pytest -q"""
import json

from ui import results

LASER = "MAN-LASER-CVL2508"
GOLD = [
    {"question_id": "Q1", "question": "Q1?", "type": "answerable", "key_any": [["50"]],
     "gold": [{"document_id": LASER, "pdf_page": 52, "role": "value"}]},
    {"question_id": "N1", "question": "N1?", "type": "no_evidence", "gold": []},
]


def rec(qid, answer="50매", abstained=False):
    return {"question_id": qid, "question": f"{qid}?", "status": "NO_EVIDENCE" if abstained else "OK", "error": None,
            "latency_ms": {"total": 1000.0},
            "response": {"answer": answer, "abstained": abstained, "usage": {"total_tokens": 5},
                         "evidence": [] if abstained else [{"document_id": LASER, "pdf_page": 52}],
                         "retrieved_chunk_ids": [f"{LASER}#p052#01"]}}


def write(path, rows):
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    return path


def test_list_runs_guesses_gold_and_skips_retrieval_logs(tmp_path):
    golds = {"dev_gold": GOLD, "holdout_gold": [{**GOLD[0], "question_id": "H1", "question": "H1?"}]}
    write(tmp_path / "good.jsonl", [rec("Q1"), rec("N1", "없음", True)])
    write(tmp_path / "x.retrieval.jsonl", [rec("Q1")])
    write(tmp_path / "retrieval_only.jsonl", [{"request_id": "Q1", "candidates": []}])
    write(tmp_path / "other.jsonl", [{"question_id": "ZZ", "response": {}}])
    runs = results.list_runs(golds, tmp_path)
    assert [(r["name"], r["gold"], r["matched"], r["total"]) for r in runs] == [("good", "dev_gold", 2, 2)]


def test_score_cards_and_misses():
    s, rows = results.score(GOLD, [rec("Q1", "30매"), rec("N1", "가격은 10만 원")])
    cards = dict(results.summary_cards(s))
    assert cards["Hit@5"] == "1/1" and cards["Answer"] == "0/1" and cards["올바른 거부"] == "0/1"
    m = {x["문항"]: x["문제"] for x in results.misses(rows)}
    assert m == {"Q1": "Answer", "N1": "거부해야 하는데 답함"}
    _, rows = results.score(GOLD, [rec("Q1"), rec("N1", "없음", True)])
    assert results.misses(rows) == []


def test_compare_counts_regressions():
    md, worse = results.compare(GOLD, [rec("Q1"), rec("N1", "없음", True)], [rec("Q1", "30매"), rec("N1", "없음", True)], "a → b")
    assert worse == 1 and "| Q1 |" in md


def test_qsg_selfcheck_file_is_read(tmp_path):
    qsg = {"question_id": "Q1", "question": "Q1?", "answer": "50매", "abstained": False, "error": None,
           "evidence": [{"document_id": LASER, "pdf_page": 52}], "candidates": [], "latency_s": 1.0}
    recs = results.read_run(write(tmp_path / "qsg.jsonl", [qsg]))
    assert results.guess_gold(recs, {"dev_gold": GOLD}) == ("dev_gold", 1)
    assert results.read_run(tmp_path / "missing.jsonl") == []

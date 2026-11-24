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


# ── 보기 편한 화면용 로직 (11/24) ─────────────────────────────────────────

def test_fail_kinds_and_counts():
    _, rows = results.score(GOLD, [rec("Q1", "30매"), rec("N1", "가격은 10만 원")])
    assert [results.fail_kinds(r) for r in rows] == [["답변 실패"], ["거부해야 하는데 답함"]]
    c = results.fail_counts(rows)
    assert c["답변 실패"] == 1 and c["거부해야 하는데 답함"] == 1 and c["검색 실패"] == 0
    _, rows = results.score(GOLD, [rec("Q1", "없음", True), rec("N1", "없음", True)])
    assert results.fail_kinds(rows[0]) == ["답할 수 있는데 거부"] and results.fail_kinds(rows[1]) == []
    _, rows = results.score(GOLD, [])
    assert results.fail_kinds(rows[0]) == ["오류·누락"]


def test_detail_shows_missing_keys_pages_and_rank():
    g = {**GOLD[0], "key_any": [["50"], ["매", "장"]], "key_facts": ["ADF 최대 50매"],
         "evidence_sets": [[{"document_id": LASER, "pdf_page": 52}]]}
    r = rec("Q1", "50개")
    r["response"]["retrieved_chunk_ids"] = [f"{LASER}#p010#01", f"{LASER}#p052#01"]
    d = results.detail(g, [r], {})
    assert d["missing_keys"] == ["매 / 장"] and d["first_gold_rank"] == 2 and d["candidates_n"] == 2
    assert d["gold_pages"] == ["레이저 설명서 52쪽"] and d["cited"] == ["레이저 설명서 52쪽"]
    assert d["evidence_sets"] == ["레이저 설명서 52쪽"] and d["facts"] == ["ADF 최대 50매"]


def test_history_newest_first_and_run_info(tmp_path):
    golds = {"dev_gold": GOLD}
    old = write(tmp_path / "old.jsonl", [{**rec("Q1", "30매"), "commit": "aaaaaaa1111", "config": {"mode": "hybrid"}},
                                         rec("N1", "없음", True)])
    new = write(tmp_path / "new.jsonl", [{**rec("Q1"), "commit": "bbbbbbb2222", "config": {"mode": "hybrid"}},
                                         rec("N1", "없음", True)])
    import os
    os.utime(old, (1_000_000, 1_000_000))
    hist = results.history("dev_gold", golds, results.list_runs(golds, tmp_path))
    assert [h["name"] for h in hist] == ["new", "old"]
    assert hist[0]["커밋"] == "bbbbbbb" and hist[0]["검색 모드"] == "hybrid"
    assert (hist[0]["s"]["answer"], hist[1]["s"]["answer"]) == (1, 0)


def test_html_table_escapes_and_badges():
    t = results.html_table(["a", "b"], [["<script>", ("bad", "X")]])
    assert "&lt;script&gt;" in t and '<span class="b bad">X</span>' in t
    assert results.mark(1) == ("ok", "O") and results.mark(0) == ("bad", "X") and results.mark(None) == "-"
    assert results.status_text({"OK": 3, "NO_EVIDENCE": 1}) == "답함 3 · 거부 1"

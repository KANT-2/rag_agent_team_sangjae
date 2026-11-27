"""대시보드 시안 보완: 팀 PDF 검토 판정·정답 쪽 순위·반복 다수결 (python -m pytest -q)"""
from pathlib import Path

import pytest

from ui import audit, dash, testrun

ROOT = Path(__file__).resolve().parent.parent
TXT = """질문 07
DCP-L2640DW 로고 용지?

답변
근거를 찾지 못했습니다.

[PDF 원문 대조 · 수기 검토]
답변 판정: 오거부
서버 인용: 없음
인용 근거 판정: 없음 · 답할 근거 있음
PDF 대조: 레이저 설명서 41쪽 '인쇄방향'의 자동 양면 인쇄 그림은 로고 면을 위로 안내한다.

질문 16
두 모델 중 다용도 용지함?

[PDF 원문 대조 · 수기 검토]
답변 판정: 부분 답변 · 모델 비교 미완성
인용 근거 판정: 충분
PDF 대조: 잉크젯 설명서 47쪽은 용도를, 459~460쪽은 적용 모델을 보여 준다.

질문 20
원격 코드?

[PDF 원문 대조 · 수기 검토]
답변 판정: 정확 · 코드 표기 주의
인용 근거 판정: 부분 근거 · 조건 보완 필요
PDF 대조: 코드는 *51. 조건은 180쪽.
"""


def test_parse_verdicts_pages_and_partial_citation():
    a = audit.parse_txt(TXT)
    assert a[7]["kind"] == "fail" and a[7]["gold"] == [{"document_id": "MAN-LASER-CVL2508", "pdf_page": 41}]
    # 문서 이름 없이 이어지는 '459~460쪽'은 바로 앞 문서(잉크젯 설명서)로 본다
    assert [g["pdf_page"] for g in a[16]["gold"]] == [47, 459, 460] and a[16]["kind"] == "part"
    assert a[20]["kind"] == "part" and a[20]["verdict"].startswith("인용 부분")  # 답은 맞고 인용이 부분


def test_real_round_39_matches_team_review():
    a = audit.load(ROOT / "experiments/2026-11-24/submission-39")
    if not a:
        return  # 검토 파일이 없는 체크아웃
    assert dash.verdict_counts([v["kind"] for v in a.values()]) == {"ok": 26, "part": 3, "fail": 1}
    assert a[7]["kind"] == "fail" and {16, 20, 23} == {n for n, v in a.items() if v["kind"] == "part"}


def test_gold_ranks_per_stage():
    stages = [{"stage": "bm25", "candidates": [{"chunk_id": "MAN-LASER-CVL2508#p041#01", "rank": 1}]},
              {"stage": "vector", "candidates": [{"chunk_id": f"MAN-LASER-CVL2508#p{p:03d}#01", "rank": r}
                                                 for r, p in enumerate(range(100, 120), 1)]},
              {"stage": "rrf", "candidates": [{"chunk_id": "X#p001#01", "rank": 1},
                                              {"chunk_id": "MAN-LASER-CVL2508#p041#01", "rank": 6}]}]
    gold = [{"document_id": "MAN-LASER-CVL2508", "pdf_page": 41}]
    assert dash.gold_ranks(stages, gold) == "bm25 1 · vector 20위 밖 · rrf 6"
    assert dash.gold_ranks(stages, []) == ""


def test_majority_vote_picks_majority_outcome():
    LASER = "MAN-LASER-CVL2508"
    gold = [{"question_id": "Q1", "question": "Q1?", "type": "answerable", "key_any": [["50"]],
             "gold": [{"document_id": LASER, "pdf_page": 52, "role": "value"}]}]
    rec = lambda ans, k: {"question_id": "Q1", "question": "Q1?", "attempt": k, "status": "OK", "error": None,
                          "latency_ms": {"total": 1000.0},
                          "response": {"answer": ans, "abstained": False, "evidence": [{"document_id": LASER, "pdf_page": 52}],
                                       "retrieved_chunk_ids": [f"{LASER}#p052#01"], "usage": {"total_tokens": 1}}}
    two_right = testrun.majority(gold, [rec("50매", 1), rec("30매", 2), rec("최대 50매", 3)])
    assert len(two_right) == 1 and "50" in two_right[0]["response"]["answer"]
    two_wrong = testrun.majority(gold, [rec("30매", 1), rec("50매", 2), rec("20매", 3)])
    assert two_wrong[0]["response"]["answer"] == "30매"
    single = [rec("50매", 1)]
    assert testrun.majority(gold, single) == single


def test_attempt_hits_counts_each_attempt(tmp_path):
    from ui import data
    LASER = "MAN-LASER-CVL2508"
    gold = {"g": [{"question_id": "Q1", "question": "Q1?", "type": "answerable", "key_any": [["50"]],
                   "gold": [{"document_id": LASER, "pdf_page": 52, "role": "value"}]}]}
    rec = lambda ans, k: {"question_id": "Q1", "question": "Q1?", "attempt": k, "status": "OK", "error": None,
                          "latency_ms": {"total": 1000.0},
                          "response": {"answer": ans, "abstained": False, "evidence": [{"document_id": LASER, "pdf_page": 52}],
                                       "retrieved_chunk_ids": [f"{LASER}#p052#01"], "usage": {"total_tokens": 1}}}
    run = {"id": "t1", "sets": ["g"]}
    data.save_test_run(run, {"g": [rec("50매", 1), rec("30매", 2), rec("최대 50매", 3)]}, tmp_path)
    assert testrun.attempt_hits(run, gold, tmp_path) == {"g": {"Q1": (2, 3)}}


def test_card_sets_split_rounds_in_submission_order(tmp_path):
    from ui import testrun
    team = [{"question_id": f"B4-{i}", "question": f"t{i}", "type": "answerable"} for i in range(3)]
    s39 = [{"question_id": f"D2-S39-{i:02d}", "question": f"a{i}", "type": "answerable"} for i in (1, 2)]
    s44 = [{"question_id": "D3-S44-01", "question": "b", "type": "unanswerable"}]
    (tmp_path / "day1_submission_1_questions.txt").write_text("첫 질문\n\n둘째 질문\n", encoding="utf-8")
    (tmp_path / "day2_submission_1_questions.txt").write_text("셋째\n", encoding="utf-8")
    sets = testrun.card_sets({"contest284_gold": team + s39 + s44}, tmp_path)
    assert list(sets) == ["mock344", "team224", "official_1123", "official_30", "official_39", "official_44"]
    assert [g["question_id"] for g in sets["team224"]] == ["B4-0", "B4-1", "B4-2"]
    assert [g["question"] for g in sets["official_1123"]] == ["첫 질문", "둘째 질문"]
    assert sets["official_1123"][0]["question_id"] == "D1-S08-01"
    assert [g["question_id"] for g in sets["official_39"]] == ["D2-S39-01", "D2-S39-02"]
    assert len(sets["mock344"]) == 3 + 2 + 1 + 2 + 1
    assert sets["mock344"][3]["question_id"] == "D1-S08-01"  # 팀 합성 뒤에 회차 순서


def test_reasoning_sets_in_full_mock():
    from ui import results, testrun
    cards = testrun.card_sets(results.load_golds())
    mock = cards["mock344"]
    assert len(mock) == len({q["question_id"] for q in mock}) == len({q["question"] for q in mock}) == 704
    assert [g["question_id"] for g in cards["official_64"]] == [f"D4-S64-{i:02d}" for i in range(1, 31)]
    for key in results.REASONING_SETS:
        assert len(cards[key]) == (100 if key == "day5_sangjae_reasoning_v4_100_gold" else 50)
        assert all(q in mock for q in cards[key])
    gold = next(q for q in mock if q["question_id"] == "R-45")
    rec = {"question_id": "R-45", "status": "OK", "response": {
        "answer": gold["reference_answer"], "evidence": gold["gold"]}}
    summary, _ = results.metrics.evaluate([gold], [rec], manual={"R-45": 1})
    assert summary["answer"] == summary["answerable_n"] == 1
    assert summary["evidence_n"] == 0
    assert summary["separate_evidence"] == {"R-45": (5, 6)}


def test_day5_mock_uses_six_documents_without_changing_historical_grades():
    from collections import Counter
    from ui import results, testrun

    cards = testrun.card_sets(results.load_golds())
    rows = cards[testrun.DAY5]
    current = {r["question_id"]: r for r in rows}
    historical = {r["question_id"]: r for r in cards["mock344"]}
    assert len(current) == len(rows) == len({r["question"] for r in rows}) == 734
    assert Counter(r["type"] for r in rows) == {"answerable": 656, "no_evidence": 62, "out_of_scope": 16}
    assert {k for k in current if k not in historical} == {f"HEAVY-{n:02d}" for n in range(1, 31)}
    assert {k for k in historical if historical[k]["type"] != current[k]["type"]} == {"D1-S08-03", "D1-S08-18"}
    for qid, page in [("D1-S08-03", 7), ("D1-S08-18", 6), ("HEAVY-27", 6)]:
        gold = current[qid]
        evidence = [{"document_id": "BRO-INKJET-T830", "pdf_page": page}]
        record = {"response": {"answer": gold["reference_answer"], "evidence": evidence}}
        score = results.metrics.grade_one(gold, record, {}, {})
        assert score["answer"] == score["evidence"] == 1
    assert current["R3-50"]["type"] == "no_evidence"
    assert current["R3-50"]["gold"] == []


@pytest.mark.parametrize("set_key, stem, prefix, count, answerable", [
    ("day4_sangjae_reasoning_v3_50_gold", "상재님-reasoning_v3_50문항", "R5", 50, 45),
    ("day5_sangjae_reasoning_v4_100_gold", "상재님-reasoning_v4_100문항", "D5", 100, 88),
])
def test_sangjae_requests_and_evidence_match_grader(set_key, stem, prefix, count, answerable):
    import json
    from ui import results

    rows = results.load_golds()[set_key]
    requests_file = ROOT / "eval" / f"{stem}_requests.json"
    requests = json.loads(requests_file.read_text(encoding="utf-8"))
    assert requests == [{k: row[k] for k in ("request_id", "question")} for row in rows]
    assert [row["question_id"] for row in rows] == [f"{prefix}-{i:02d}" for i in range(1, count + 1)]
    assert sum(row["type"] == "answerable" for row in rows) == answerable
    for row in rows:
        if row["type"] == "no_evidence":
            assert row["gold"] == row["evidence_sets"] == []
            record = {"status": "NO_EVIDENCE", "response": {"abstained": True, "evidence": []}}
            assert results.metrics.grade_one(row, record, {}, {})["abstention_ok"]
            continue
        assert row["evidence_sets"] and row["rubric"]["facts"]
        for evidence in row["evidence_sets"]:
            assert 1 <= len(evidence) <= 5
            record = {"status": "OK", "response": {"answer": row["reference_answer"], "evidence": evidence}}
            assert results.metrics.grade_one(row, record, {}, {})["evidence"] == 1


def test_unscored_question_is_not_a_miss_and_not_in_denominator():
    from ui import dash, results, testrun
    row = {"question_id": "D1-S08-01", "question": "q", "type": testrun.UNSCORED, "exclude_reason": "정답표 없음"}
    rec = {"question_id": "D1-S08-01", "status": "OK", "error": None, "latency_ms": {"total": 900},
           "response": {"answer": "답", "abstained": False, "evidence": [], "retrieved_chunk_ids": []}}
    summary, rows = results.score([row], [rec])
    assert dash.verdict(rows[0]) == ("채점 안 함", "none")
    assert not dash.is_miss(rows[0])
    assert summary["answerable_n"] == 0 and summary["negative_n"] == 0


def test_round_gold_replaces_question_only_rows(tmp_path):
    from ui import testrun
    (tmp_path / "day2_submission_1_questions.txt").write_text("질문" + chr(10), encoding="utf-8")
    (tmp_path / "official30_gold.jsonl").write_text(
        '{"question_id":"D2-S30-01","question":"질문","type":"answerable","gold":[],"key_any":[["1"]]}' + chr(10), encoding="utf-8")
    sets = testrun.card_sets({}, tmp_path)
    assert sets["official_30"][0]["type"] == "answerable"


def test_official30_gold_matches_received_questions():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "eval"
    qs = [l.strip() for l in (root / "day2_submission_1_questions.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [json.loads(l) for l in (root / "official30_gold.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["question"] for r in rows] == qs
    assert [r["question_id"] for r in rows] == [f"D2-S30-{i:02d}" for i in range(1, 31)]
    assert sum(r["type"] == "answerable" for r in rows) == 26


def test_official1123_gold_matches_received_questions():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "eval"
    qs = [l.strip() for l in (root / "day1_submission_1_questions.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [json.loads(l) for l in (root / "official1123_gold.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["question"] for r in rows] == qs
    assert [r["question_id"] for r in rows] == [f"D1-S08-{i:02d}" for i in range(1, 31)]
    assert {r["question_id"] for r in rows if r["type"] != "answerable"} == {"D1-S08-03", "D1-S08-10", "D1-S08-18", "D1-S08-24"}


def test_official2200_gold_matches_received_questions():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    qs = [l.strip() for l in (root / "experiments/2026-11-25/submission-2200/questions.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [json.loads(l) for l in (root / "eval/official2200_gold.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["question"] for r in rows] == qs
    assert {r["question_id"] for r in rows if r["type"] != "answerable"} == {"D3-S2200-10", "D3-S2200-11", "D3-S2200-12"}

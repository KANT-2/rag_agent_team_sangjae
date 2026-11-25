"""대시보드 시안 보완: 팀 PDF 검토 판정·정답 쪽 순위·반복 다수결 (python -m pytest -q)"""
from pathlib import Path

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

"""PR #120(상재님 QSG 150문항 PDF 전수 검토)의 통제 입력 80건 — 정답표·채점기가 PDF 판독과 같은 답/쪽 판정을 내는지.

tests/fixtures/qsg120_controls.json: 문항, 사람이 만든 통제 답변, 인용 쪽, PDF 기준 답·쪽 판정, 이유 (#120 채점-대조실험.md에서 옮김).
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
from grade_qsg_selfcheck import judge  # noqa: E402

GOLD = {}
for name in ("selfcheck", "user", "vague"):
    for line in (ROOT / "eval" / f"qsg_{name}_gold.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            GOLD[r["question_id"]] = r
ALL_CONTROLS = json.loads((ROOT / "tests" / "fixtures" / "qsg120_controls.json").read_text(encoding="utf-8"))
# 11/25: 질문에 모델명이 없는 QV42~QV46은 점수용 정답표에서 뺐다 (eval/model_named.py) → 그 문항 통제 입력은 대상 없음
REMOVED = {"QV42", "QV43", "QV44", "QV45", "QV46"}
CONTROLS = [c for c in ALL_CONTROLS if c["question_id"] not in REMOVED]


def test_only_removed_questions_lose_controls():
    missing = {c["question_id"] for c in ALL_CONTROLS if c["question_id"] not in GOLD}
    assert missing == {"QV42", "QV45"} and missing <= REMOVED
    assert len(CONTROLS) == len(ALL_CONTROLS) - 2


@pytest.mark.parametrize("c", CONTROLS, ids=[f"{c['question_id']}-{i}" for i, c in enumerate(CONTROLS)])
def test_matches_pdf_reading(c):
    r = {"answer": c["answer"], "abstained": False, "error": None, "candidates": [],
         "evidence": [{"document_id": d, "pdf_page": p} for d, p in c["pages"]]}
    ans, ev, _, why = judge(GOLD[c["question_id"]], r)
    assert (ans, ev) == (c["pdf_answer"], c["pdf_evidence"]), f"{c['why']} | 채점기: {why}"


def test_wps_only_with_condition():
    """11/24 합의: 무선 메뉴는 네트워크 찾기가 기본, WPS는 공유기 지원 조건을 밝힐 때만 보조 경로."""
    QI, QL = "QSG-INKJET-CVT830", "QSG-LASER-CVL2480"
    run = lambda a, p: {"answer": a, "abstained": False, "error": None, "candidates": [],
                        "evidence": [{"document_id": d, "pdf_page": n} for d, n in p]}
    ok16 = "[Find Network (네트워크 찾기)]를 고르세요. 공유기에 WPS 버튼이 있으면 [WPS/PushButton]도 쓸 수 있어요."
    ok30 = "메뉴 > [네트워크] > [WLAN(Wi-Fi)] > [네트워크 찾기]예요. 공유기가 WPS를 지원하는 경우 WPS/누름 버튼도 됩니다."
    assert judge(GOLD["QV16"], run(ok16, [(QI, 7)]))[0] is True
    assert judge(GOLD["QV30"], run(ok30, [(QL, 2)]))[0] is True
    assert judge(GOLD["QV16"], run("[Find Network (네트워크 찾기)]를 고르거나 [WPS/PushButton]을 누르세요.", [(QI, 7)]))[0] is False
    assert judge(GOLD["QV16"], run("[WPS/PushButton]을 고르세요.", [(QI, 7)]))[0] is False
    assert judge(GOLD["QV16"], run("[Find Network (네트워크 찾기)]를 고르세요.", [(QI, 7)]))[0] is True


@pytest.mark.parametrize("cond", ["있으면", "있다면", "있을 때는", "있는 경우", "지원하면", "지원한다면", "지원하는 경우"])
def test_wps_condition_wordings(cond):
    """11/24 상재님: 실제 답 '공유기에 WPS 버튼이 있다면'이 '있으면'과 다르게 탈락하던 것. 조건 표현은 모두 같은 조건으로 인정."""
    QI = "QSG-INKJET-CVT830"
    ans = f"먼저 [Find Network (네트워크 찾기)]를 고르세요. 공유기에 WPS 버튼이 {cond} [WPS/PushButton]도 쓸 수 있어요."
    r = {"answer": ans, "abstained": False, "error": None, "candidates": [],
         "evidence": [{"document_id": QI, "pdf_page": 7}]}
    assert judge(GOLD["QV16"], r)[0] is True


@pytest.mark.parametrize("ans", ["[Find Network (네트워크 찾기)]를 고르거나 WPS로 연결하세요.",
                                 "WPS 버튼을 누르세요. [Find Network (네트워크 찾기)]도 있습니다.",
                                 "[WPS/PushButton]을 고르세요."])
def test_wps_without_condition_still_fails(ans):
    QI = "QSG-INKJET-CVT830"
    r = {"answer": ans, "abstained": False, "error": None, "candidates": [],
         "evidence": [{"document_id": QI, "pdf_page": 7}]}
    assert judge(GOLD["QV16"], r)[0] is False


_WPS_GOLD = {"QV16": ("[Find Network (네트워크 찾기)]", [("QSG-INKJET-CVT830", 7)]),
             "QV30": ("메뉴 > [네트워크] > [WLAN(Wi-Fi)] > [네트워크 찾기]", [("QSG-LASER-CVL2480", 2)]),
             "QV41": ("[Wi-Fi 네트워크 찾기]", [("QSG-INKJET-CVT830", 7)])}


def _wps_run(q, tail):
    head, pages = _WPS_GOLD[q]
    return {"answer": f"먼저 {head}를 고르세요. {tail}", "abstained": False, "error": None, "candidates": [],
            "evidence": [{"document_id": d, "pdf_page": p} for d, p in pages]}


@pytest.mark.parametrize("q", list(_WPS_GOLD))
@pytest.mark.parametrize("tail", ["공유기가 WPS를 지원하지 않아도 WPS로 연결하세요.",
                                  "공유기 WPS 지원 여부와 관계없이 WPS로 연결하세요.",
                                  "공유기의 WPS 지원 여부와 관계없이 WPS로 연결하세요."])   # 상재님 문장 그대로
def test_wps_condition_negated_fails(q, tail):
    """11/24 상재님: 조건을 부정하며 WPS를 권하는 답 6건(3문항 × 2)이 통과하던 것."""
    assert judge(GOLD[q], _wps_run(q, tail))[0] is False


@pytest.mark.parametrize("q", list(_WPS_GOLD))
@pytest.mark.parametrize("tail", ["공유기에 WPS 버튼이 있다면 WPS/누름 버튼도 쓸 수 있어요.",
                                  "공유기가 WPS를 지원하지 않으면 이 방법만 쓰고, 지원하면 WPS도 됩니다."])
def test_wps_real_condition_still_passes(q, tail):
    assert judge(GOLD[q], _wps_run(q, tail))[0] is True

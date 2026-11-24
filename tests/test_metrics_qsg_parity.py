"""metrics.py(compare_runs)와 QSG 채점기(grade_qsg_selfcheck.judge)가 같은 판정을 내는지 확인한다.

QSG 정답표 150문항 전부에 대해 여러 모양의 가짜 응답을 만들어 두 채점기의 Answer·Evidence·거부 판정을 비교한다.
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
import metrics  # noqa: E402

spec = importlib.util.spec_from_file_location("grade_qsg", ROOT / "eval" / "grade_qsg_selfcheck.py")
grade_qsg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grade_qsg)

GOLD = [json.loads(l) for f in ("qsg_selfcheck_gold", "qsg_user_gold", "qsg_vague_gold")
        for l in (ROOT / "eval" / f"{f}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def pages(items):
    return [(x["document_id"], x["pdf_page"]) for x in items]


def responses(g):
    """정답형마다 맞는 답·틀린 답·일부 인용·거부를 만든다."""
    groups = g.get("key_any") or []
    option = (g.get("answer_options") or [[]])[0]
    good = " ".join(grp[0] for grp in groups + option) or "답"
    first_set = pages(g["evidence_sets"][0]) if g.get("evidence_sets") else pages(g["gold"][:1])
    return [
        (good, first_set, False),                    # 키와 근거 묶음을 모두 갖춘 답
        (good, first_set[:1], False),                # 근거 묶음의 일부만 인용
        ("설명서를 참고하세요.", first_set, False),  # 키가 없는 답
        ("근거를 찾지 못했습니다.", [], True),       # 거부
    ]


def as_qsg(qid, text, cited, abstained):
    return {"question_id": qid, "answer": text, "abstained": abstained, "error": None, "status": "OK",
            "evidence": [{"document_id": d, "pdf_page": p} for d, p in cited], "candidates": [], "latency_s": 1.0}


@pytest.mark.parametrize("g", GOLD, ids=[g["question_id"] for g in GOLD])
def test_same_verdict_as_qsg_grader(g):
    cases = responses(g) if g["type"] == "answerable" else [("근거를 찾지 못했습니다.", [], True),
                                                           ("가격은 10만 원입니다.", [], False)]
    for text, cited, abstained in cases:
        r = as_qsg(g["question_id"], text, cited, abstained)
        _, rows = metrics.evaluate([g], [r])
        row = rows[0]
        if g["type"] == "answerable":
            ans, ev, _, why = grade_qsg.judge(g, r)
            assert (row["answer"], row["evidence"]) == (int(ans), int(ev)), (text, cited, why)
        else:
            ok, _ = grade_qsg.judge(g, r)
            assert row["abstention_ok"] == ok, text


def test_fields_used_by_named_questions():
    by = {g["question_id"]: g for g in GOLD}
    assert (by["QS31"].get("answer_options") or by["QS31"].get("answer_paths")) and by["QS43"].get("evidence_sets")
    # QS31: key_any가 비어 있어도 대안 답으로 자동 채점된다 (미채점으로 빠지지 않음)
    s, _ = metrics.evaluate([by["QS31"]], [as_qsg("QS31", "모르겠어요", pages(by["QS31"]["gold"][:1]), False)])
    assert s["answer_graded_n"] == 1
    # QS43: 627쪽만 인용하면 근거 불통과
    _, rows = metrics.evaluate([by["QS43"]], [as_qsg("QS43", "카테고리 5 이상", [("MAN-LASER-CVL2508", 627)], False)])
    assert rows[0]["evidence"] == 0


@pytest.mark.parametrize("text", ["Wi‑Fi 설정", "Wi–Fi 설정", "wi-fi 설정", "WI-FI 설정"])
def test_special_hyphen_same_in_both(text):
    """답의 특수 하이픈(U+2011·U+2013)·대소문자 차이를 두 채점기가 똑같이 정답으로 본다."""
    g = {"question_id": "X1", "question": "?", "type": "answerable", "key_any": [["Wi-Fi"]],
         "gold": [{"document_id": "QSG-INKJET-CVT830", "pdf_page": 6}]}
    r = as_qsg("X1", text, [("QSG-INKJET-CVT830", 6)], False)
    _, rows = metrics.evaluate([g], [r])
    assert rows[0]["answer"] == 1 and grade_qsg.judge(g, r)[0] is True

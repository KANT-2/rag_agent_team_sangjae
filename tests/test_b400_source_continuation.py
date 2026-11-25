"""PDF 원문 대조 중 확인한 400문항 회귀 사례를 두 채점기로 판정한다."""
import json
import sys
from pathlib import Path

import pytest

EVAL = Path(__file__).resolve().parents[1] / "eval"
sys.path.insert(0, str(EVAL))
from grade_qsg_selfcheck import judge
from metrics import grade_one

def rows(filename):
    return {g["question_id"]: g for g in map(json.loads, (EVAL / filename).read_text(encoding="utf-8").splitlines())}

GOLD = rows("brother400_gold_all.jsonl")
CONTEST = rows("brother400_contest_gold_all.jsonl")

def grades(g, answer, evidence):
    flat = {"answer": answer, "evidence": evidence}
    metrics = grade_one(g, {"response": flat}, {}, {})
    return judge(g, flat)[:2], (metrics["answer"], metrics["evidence"])

@pytest.mark.parametrize("suffix,answer,ok", [
    ("MI-S05", "T730/735는 148~355.6mm, T830/835 및 T930/935는 210~355.6mm", False),
    ("MI-S06", "BTD100BK 약 5000장, BTD100Y·BTD100C·BTD100M 약 7500장", False),
    ("MI-S09", "보급한 색은 아니오, 보급하지 않은 색은 예", False),
    ("MI-S02", "DCP-T530DW/T535DW/T536DW는 70노즐×3, DCP-T730DW/DCP-T735DW/DCP-T830DW/DCP-T835DW/MFC-T930DW/MFC-T935DW는 210노즐×3", True),
    ("QL-S29", "SSID와 네트워크 키", False),
])
def test_answers(suffix, answer, ok):
    g = GOLD["B4-" + suffix]
    for a, _ in grades(g, answer, g["gold"]):
        assert bool(a) == ok

def test_echo_and_reference_answers():
    for gold in (GOLD, CONTEST):
        for g in gold.values():
            if g["type"] != "answerable" or g.get("exclude_reason"):
                continue
            cited = (g.get("evidence_sets") or [g["gold"]])[0]
            for answer, expected in ((g["question"], False), (g["reference_answer"], True)):
                for a, e in grades(g, answer, cited):
                    assert bool(a) == expected, g["question_id"]
                    if expected:
                        assert e, g["question_id"]

def test_drum_location_and_reinstallation_evidence():
    g = GOLD["B4-ML-S09"]
    for pages, expected in [([521,523], False), ([521,522,523], True),
                            ([523,525], False), ([523,525,526], False),
                            ([523,524,525,526], True)]:
        cited = [{"document_id": "MAN-LASER-CVL2508", "pdf_page": p} for p in pages]
        for _, e in grades(g, g["reference_answer"], cited):
            assert bool(e) == expected


@pytest.mark.parametrize("suffix,answer,pages,answer_ok,evidence_ok", [
    ("MI-S05", "T730/735는 210~300mm, T830/835와 T930/935는 148~355.6mm", [459], False, True),
    ("MI-S05", "T830/835와 T930/935는 148~355.6mm, T730/735는 210~355.6mm", [459], True, True),
])
def test_source_check(suffix, answer, pages, answer_ok, evidence_ok):
    for gold in (GOLD, CONTEST):
        g = gold["B4-" + suffix]
        doc = g["gold"][0]["document_id"]
        evidence = [{"document_id": doc, "pdf_page": page} for page in pages]
        for result in grades(g, answer, evidence):
            assert result == (answer_ok, evidence_ok)


@pytest.mark.parametrize("suffix,source_value,wrong_value", [
    ("ML-S05", "3,000매", "3,017매"), ("ML-S06", "단면 1장", "단면 18장"),
    ("ML-S13", "23°C", "40°C"), ("ML-S36", "50매", "67매"),
])
def test_wrong_quantity_in_otherwise_correct_answer(suffix, source_value, wrong_value):
    for gold in (GOLD, CONTEST):
        g = gold["B4-" + suffix]
        assert source_value in g["reference_answer"]
        answer = g["reference_answer"].replace(source_value, wrong_value, 1)
        for a, _ in grades(g, answer, g["gold"]):
            assert not a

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

GOLD = rows("brother400_gold.jsonl")
CONTEST = rows("brother400_contest_gold.jsonl")

def grades(g, answer, evidence):
    flat = {"answer": answer, "evidence": evidence}
    metrics = grade_one(g, {"response": flat}, {}, {})
    return judge(g, flat)[:2], (metrics["answer"], metrics["evidence"])

@pytest.mark.parametrize("suffix,answer,ok", [
    ("MI-S05", "T730/735는 148~355.6mm, T830/835 및 T930/935는 210~355.6mm", False),
    ("MI-S06", "BTD100BK 약 5000장, BTD100Y·BTD100C·BTD100M 약 7500장", False),
    ("MI-S09", "보급한 색은 아니오, 보급하지 않은 색은 예", False),
    ("MI-S02", "DCP-T530DW/T535DW/T536DW는 70노즐×3, DCP-T730DW/DCP-T735DW/DCP-T830DW/DCP-T835DW/MFC-T930DW/MFC-T935DW는 210노즐×3", True),
    ("QL-V02", "주황색 부품은 분리하지 마세요", False),
    ("QL-V08", "별도로 구매해야 합니다", True),
    ("QL-V09", "USB 2.0 A-B 타입 2m 이하", True),
    ("QI-V30", "SSID와 암호", False),
    ("ML-V33", "부품 수명", False),
    ("QL-S29", "SSID와 네트워크 키", False),
    ("MI-V23", "PDF로 스캔합니다", False),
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
    ("MI-V44", "MFC-T930DW는 구글 드라이브로 스캔을 업로드할 수 있습니다.", [276], True, True),
    ("MI-V44", "구글 드라이브로 스캔하려면 제품에 계정을 등록합니다.", [276], True, False),
    ("MI-V44", "구글 드라이브로 스캔하려면 제품에 계정을 등록합니다.", [276,284], True, True),
    ("MI-S05", "T730/735는 210~300mm, T830/835와 T930/935는 148~355.6mm", [459], False, True),
    ("MI-S05", "T830/835와 T930/935는 148~355.6mm, T730/735는 210~355.6mm", [459], True, True),
    ("ML-V40", "전원을 끄고 10분 뒤 양면 용지함을 빼세요.", [470], False, True),
    ("ML-V40", "전원을 켠 채 약 10분 기다린 후 양면 용지함을 빼고 걸린 종이를 제거합니다.", [470], True, True),
    ("QL-V09", "USB 2.0 A/B형 케이블은 2m 이상이어야 합니다.", [1], False, True),
    ("QL-V09", "USB 2.0 A/B형 2m 이하가 권장됩니다.", [1], True, True),
    ("MI-V31", "용지 걸림 해제 커버", [333], False, True),
])
def test_source_check(suffix, answer, pages, answer_ok, evidence_ok):
    for gold in (GOLD, CONTEST):
        g = gold["B4-" + suffix]
        doc = g["gold"][0]["document_id"]
        evidence = [{"document_id": doc, "pdf_page": page} for page in pages]
        for result in grades(g, answer, evidence):
            assert result == (answer_ok, evidence_ok)


@pytest.mark.parametrize("suffix,source_value,wrong_value", [
    ("MI-V20", "210mm", "227mm"), ("MI-V27", "80gsm", "97gsm"),
    ("MI-V30", "4초", "21초"), ("MI-S16", "80gsm", "97gsm"),
    ("MI-S41", "0.10W", "17W"), ("ML-V49", "3,000장", "3,017장"),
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

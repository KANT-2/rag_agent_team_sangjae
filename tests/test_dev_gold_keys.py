"""DEV·확인용·연습 정답표 key_any/forbid가 고의 오답은 떨어뜨리고 표기만 다른 정답은 통과시키는지 (metrics.grade_one)."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("metrics", ROOT / "eval" / "metrics.py")
metrics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics)

GOLD = {}
for name in ("dev", "holdout", "practice"):
    for line in (ROOT / "eval" / f"{name}_gold.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            GOLD[r["question_id"]] = r


def answer_ok(qid, text):
    rec = {"question_id": qid, "status": "OK", "error": None, "latency_ms": {"total": 1.0},
           "response": {"answer": text, "abstained": False, "evidence": [], "retrieved_chunk_ids": []}}
    return metrics.grade_one(GOLD[qid], rec, {}, {})["answer"] == 1


def test_every_answerable_has_keys():
    for qid, g in GOLD.items():
        # 답 경로별 짝 채점(answer_paths)을 쓰는 문항은 key_any가 비어 있어도 된다 (P17, QSG와 같은 방식)
        assert bool(g.get("key_any") or g.get("answer_paths")) == (g["type"] == "answerable"), qid


WRONG = [
    ("DEV-03", "피크 소비 전력은 약 470 W입니다."),
    ("DEV-04", "보관 온도는 10°C~40°C입니다."),          # '0°C~'가 '10°C~' 안에 있음
    ("DEV-04", "보관 온도는 10 °C ~ 32.5 °C입니다."),
    ("DEV-06", "둘 다 유선 LAN을 지원합니다. MFC-L2805DW와 HL-L2464DW 모두 가능합니다."),
    ("DEV-07", "HL-L2464DW는 11.4 kg, DCP-L2640DW는 10.1 kg입니다."),  # 값이 뒤바뀜
    ("H01", "최대 100매까지 넣을 수 있습니다."),
    ("H02", "터치스크린이 아닙니다. 2.7인치 LCD입니다."),
    ("H03", "메모리는 256 MB입니다."),
    ("H09", "자동 양면 인쇄는 불가능합니다."),
    ("H09", "양면 인쇄는 지원하지 않습니다."),
    ("P01", "ADF에는 최대 250매를 넣을 수 있습니다."),   # 용지함 용량을 ADF로 답함
    ("P05", "대기 전력은 약 2.5W입니다."),
    ("P09", "인쇄 소음은 48 dB입니다."),
    ("P11", "휴대폰 인쇄는 지원하지 않습니다. Mopria도 불가능합니다."),
    ("P14", "ADF에는 최대 50매 들어갑니다."),
    ("P18", "기본 비밀번호는 0000입니다."),
]

RIGHT = [
    ("DEV-03", "피크 약 920W입니다."),
    ("DEV-04", "0 °C ~ 40 °C입니다."),
    ("DEV-04", "보관 시 0℃에서 40℃까지입니다."),
    ("DEV-06", "MFC-L2805DW만 유선 LAN을 지원하고 HL-L2464DW는 지원하지 않습니다."),
    ("DEV-07", "HL-L2464DW 10.1kg, DCP-L2640DW 11.4kg입니다."),
    ("H07", "휴대폰에서 Wi‑Fi Direct를 켜고 프린터에서 [Push Button]을 고른 뒤 [연결?]에서 OK를 누르세요."),
    ("H09", "네, 자동 양면 인쇄가 가능합니다."),
    ("H12", "잉크 흡수 상자를 교체해야 하니 Brother 고객 서비스에 문의하세요."),
    ("P01", "ADF에 최대 50장 넣을 수 있습니다."),
    ("P06", "플러그를 뽑고 용지함을 꺼낸 뒤 걸린 종이를 천천히 빼세요."),
    ("P12", "[품질 확인]으로 점검 시트를 인쇄하고 노즐이 막혔으면 인쇄 헤드를 청소하세요."),
    # 저장 로그(practice-rerank-v43-issue19)의 실제 정답 표현: 원문 용어를 줄이거나 동사로 바꿈
    ("P04", "전면 커버를 열고 녹색 잠금 레버를 눌러 분리한 뒤 새 카트리지 포장을 풀어 끼우세요."),
    ("P16", "용지함을 빼내 물을 적신 천으로 베이스 패드를 닦고 다시 넣으세요."),
]


@pytest.mark.parametrize("qid,text", WRONG)
def test_wrong_answers_fail(qid, text):
    assert not answer_ok(qid, text)


@pytest.mark.parametrize("qid,text", RIGHT)
def test_right_answers_pass(qid, text):
    assert answer_ok(qid, text)

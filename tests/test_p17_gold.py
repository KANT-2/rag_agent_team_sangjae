"""P17 '인쇄 대기열에 걸린 작업' 정답 기준 (11/24 팀 합의): PC 대기열 삭제(p496) 필수, 본체 [중지/나가기](p78)는 선택."""
import json
from pathlib import Path

import pytest

from eval import metrics

ROOT = Path(__file__).resolve().parent.parent
GOLD = next(json.loads(l) for l in (ROOT / "eval" / "practice_gold.jsonl").read_text(encoding="utf-8").splitlines()
            if '"P17"' in l)
ML = "MAN-LASER-CVL2508"


def grade(answer, pages):
    rec = {"question_id": "P17", "question": GOLD["question"], "status": "OK", "error": None,
           "latency_ms": {"total": 1.0},
           "response": {"answer": answer, "abstained": False, "usage": {"total_tokens": 1},
                        "evidence": [{"document_id": ML, "pdf_page": p} for p in pages],
                        "retrieved_chunk_ids": [f"{ML}#p{p:03d}#01" for p in pages]}}
    _, rows = metrics.evaluate([GOLD], [rec])
    return rows[0]["answer"], rows[0]["evidence"]


@pytest.mark.parametrize("answer,pages,expected", [
    ("컴퓨터의 인쇄 대기열에서 실패한 작업을 삭제하세요. control printers", [496], (1, 1)),   # 기본 정답
    ("PC 대기열에서 삭제하고, 본체에서는 [중지/나가기]를 누르세요.", [496, 78], (1, 1)),    # 두 방법 + 두 근거
    ("PC 대기열에서 삭제하고, 본체에서는 [중지/나가기]를 누르세요.", [496], (1, 0)),        # 본체 근거 누락
    ("인쇄 대기열의 작업을 취소하려면 [중지/나가기]를 누르세요.", [78], (0, 1)),            # 본체만 = 부분 답
])
def test_p17_paths(answer, pages, expected):
    assert grade(answer, pages) == expected


def test_p17_hit5_accepts_both_pages():
    assert {(g["document_id"], g["pdf_page"]) for g in GOLD["gold"]} == {(ML, 78), (ML, 496)}

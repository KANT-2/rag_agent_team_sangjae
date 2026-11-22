import json
from pathlib import Path

import pytest

from app.rewrite import preserved, rewrite, rules

CHUNKS = Path(__file__).resolve().parents[1] / "data" / "chunks" / "chunks.jsonl"


def test_adds_manual_terms_and_keeps_original():
    r = rewrite("MFC-L2805DW로 원본 서류 여러 장을 연속 스캔하면 몇 장?")
    assert r.query.startswith("MFC-L2805DW로 원본 서류 여러 장을 연속 스캔하면 몇 장?")
    assert {"자동 문서 공급장치", "ADF"} <= set(r.added)
    assert r.log() == {"original": r.original, "rewritten": r.query}


def test_spacing_and_case_insensitive():
    assert "무선 네트워크" in rewrite("와이 파이 연결이 안돼요").added
    assert "무선 네트워크" in rewrite("WiFi 설정").added


def test_no_rule_means_no_change():
    r = rewrite("MFC-L2805DW의 피크 소비 전력은 얼마입니까?")
    assert r.added == [] and r.query == r.original and r.log() is None


def test_does_not_add_terms_already_in_question():
    assert "용지 걸림" not in rewrite("용지 걸림이 생겼는데 종이가 끼었어요").added


def test_preserved_conditions():
    q = "Windows 11에서 MFC-L2805DW 양면 인쇄가 안 돼요 2장만"
    assert preserved(q, rewrite(q).query) == []  # 덧붙이기만 하므로 항상 보존
    assert preserved(q, "MFC-L2805DW 양면 인쇄") != []  # 숫자·부정·OS를 잃은 변환문은 잡아냄


@pytest.mark.skipif(not CHUNKS.exists(), reason="청크 파일이 없는 환경 (Git 밖 자료)")
def test_every_added_term_exists_in_manual_chunks():
    text = "\n".join(json.loads(l)["text"] for l in CHUNKS.open(encoding="utf-8"))
    missing = {t for r in rules() for t in r["add"] if t not in text}
    assert missing == set()

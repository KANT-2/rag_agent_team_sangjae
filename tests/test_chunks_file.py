"""만들어진 청크 파일 점검 (청크는 Git 밖 자료라 파일이 없으면 건너뜀)."""
import csv
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = ROOT / "data" / "chunks" / "chunks.jsonl"
REQUIRED = ["chunk_id", "document_id", "pdf_page", "applicable_models", "text", "title",
            "document_type", "source_url", "version", "collected_at"]

pytestmark = pytest.mark.skipif(not CHUNKS.exists(), reason="청크 파일이 없는 환경")


@pytest.fixture(scope="module")
def chunks():
    return [json.loads(l) for l in CHUNKS.open(encoding="utf-8")]


def test_required_fields_and_unique_ids(chunks):
    assert all(all(k in c for k in REQUIRED) for c in chunks)  # interfaces.md 1절 + 발제 필수 메타데이터
    ids = [c["chunk_id"] for c in chunks]
    assert len(ids) == len(set(ids))


def test_file_sha256_matches_sources(chunks):
    with (ROOT / "sources" / "sources.csv").open(encoding="utf-8", newline="") as f:
        sha = {r["document_id"]: r["sha256"] for r in csv.DictReader(f)}
    assert all(c.get("file_sha256") == sha[c["document_id"]] for c in chunks)


def test_quote_text_is_text_without_search_header(chunks):
    for c in chunks:
        assert c["quote_text"] and c["quote_text"] in c["text"]
        # 머리말 '[잉크젯 설명서] 경로' / '적용 모델:' 없음 ('[색 설정]' 같은 메뉴 이름으로는 시작할 수 있음)
        assert not c["quote_text"].startswith(("[잉크젯 설명서]", "[흑백 레이저 설명서]", "적용 모델:"))


def test_neighbors_stay_in_same_model_block(chunks):
    by_id = {c["chunk_id"]: c for c in chunks}
    for c in chunks:
        n = c.get("next_chunk_id")
        if n:
            assert by_id[n]["parent_id"] == c["parent_id"]
            assert by_id[n]["applicable_models"] == c["applicable_models"]


def test_table_footnote_marks_become_notes(chunks):
    # v4.2: 표 칸의 위첨자 각주 번호('150¹')를 값에서 떼고 각주 내용을 붙인다 (H01 용지함 용량)
    by_id = {c["chunk_id"]: c for c in chunks}
    assert "매수: 150 (※ 일반 용지 사용 시 80gsm.)" in by_id["MAN-INKJET-CVT830#p061#01"]["quote_text"]
    assert "매수: 150 1" not in by_id["MAN-INKJET-CVT830#p061#01"]["quote_text"]


def test_spec_rows_keep_all_middle_cells(chunks):
    # v4.4: 소음 레벨 | 음압 | 인쇄·대기 | 값 — 가운데 칸을 모두 남기고, 인쇄 음압 행(48/49 dB)이 빠지지 않는다 (P09)
    p624 = [c for c in chunks if c["document_id"] == "MAN-LASER-CVL2508" and c["pdf_page"] == 624]
    print49 = [c for c in p624 if "LpAm = 49 dB" in c["quote_text"]]
    assert print49 and "음압" in print49[0]["quote_text"] and "/ 인쇄\n" in print49[0]["quote_text"]
    assert "DCP-L2640DW" in print49[0]["applicable_models"] and "HL-L2464DW" not in print49[0]["applicable_models"]
    standby = [c for c in p624 if "LpAm = 30 dB" in c["quote_text"]]
    assert standby and "/ 대기\n" in standby[0]["quote_text"]


def test_not_listed_models_only_from_single_explicit_list(chunks):
    # v4.5: LAN 목록에 없는 HL-L2464DW만 '목록에 없음'. 표가 깨진 행(잉크젯 크기 p457·해상도 p461)에는 붙이지 않는다
    by_id = {c["chunk_id"]: c for c in chunks}
    lan = [c for c in chunks if c["document_id"] == "MAN-LASER-CVL2508" and c["pdf_page"] == 627
           and c["quote_text"].startswith("항목: LAN\n")]
    assert lan and lan[0]["not_applicable_models"] == ["HL-L2464DW"]
    assert "HL-L2464DW" in lan[0]["text"] and "HL-L2464DW" not in lan[0]["quote_text"]
    for c in chunks:
        if c["document_id"] == "MAN-INKJET-CVT830" and c["pdf_page"] in (457, 461):
            assert not c.get("not_applicable_models")
    assert all(not (set(c.get("not_applicable_models") or []) & set(c["applicable_models"])) for c in chunks)

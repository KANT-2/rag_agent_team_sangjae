from pathlib import Path

import pdfplumber
import pytest

from scripts.build_chunks import spec_rows, spec_chunks
from ingest.matrix import requirements_header


@pytest.fixture(scope="module")
def requirements():
    path = Path(__file__).resolve().parents[1] / "data/raw/MAN-LASER-CVL2508.pdf"
    if not path.exists():
        pytest.skip("Source PDF unavailable")
    with pdfplumber.open(path) as pdf:
        rows, notes = spec_rows(pdf, [628, 629], {p: "Home > 부록 > 사양" for p in [628, 629]})
        return spec_chunks("MAN-LASER-CVL2508", rows, notes, [])


def test_chrome_os_preserves_column_meaning(requirements):
    row = next(c for c in requirements if c["quote_text"].startswith("항목: Chrome OS"))
    text = row["quote_text"]
    assert "PC 인터페이스 > 무선 LAN: 인쇄 스캔" in text
    assert "프로세서: 해당 사항 없음" in text
    assert "드라이버: 해당 사항 없음" in text
    assert "(드라이버 포함): 해당 사항 없음" in text
    assert {1, 2} <= set(row["footnote_ids"])


def test_vertical_merges_keep_each_os_and_its_values(requirements):
    expected = ["Windows 10", "Windows 11", "Windows Server 2012\n", "Windows Server 2012 R2",
                "Windows Server 2016", "Windows Server 2019", "Windows Server 2022",
                "macOS v11", "macOS v12", "macOS v13", "Chrome OS"]
    rows = [c for c in requirements if c["pdf_page"] == 629]
    assert len(rows) == len(expected)
    for name in expected:
        assert sum(c["quote_text"].startswith("항목: " + name) for c in rows) == 1
    server = next(c for c in rows if c["quote_text"].startswith("항목: Windows Server 2022"))
    assert "USB 2: 인쇄 스캔" in server["quote_text"]
    assert "유선 LAN: 인쇄\n" in server["quote_text"]
    mac = next(c for c in rows if c["quote_text"].startswith("항목: macOS v13"))
    assert {3, 6} <= set(mac["footnote_ids"])


@pytest.fixture(scope="module")
def inkjet_requirements():
    path = Path(__file__).resolve().parents[1] / "data/raw/MAN-INKJET-CVT830.pdf"
    if not path.exists():
        pytest.skip("Source PDF unavailable")
    with pdfplumber.open(path) as pdf:
        rows, notes = spec_rows(pdf, [462, 463], {p: "Home > 부록 > 사양" for p in [462, 463]})
        return spec_chunks("MAN-INKJET-CVT830", rows, notes, [])


def test_mixed_header_and_data_table_reads_header_and_rows():
    """잉크젯 462쪽: 2단 머리글과 Windows 10 행이 한 표. 머리글 아래 y와 열 이름을 돌려준다."""
    path = Path(__file__).resolve().parents[1] / "data/raw/MAN-INKJET-CVT830.pdf"
    if not path.exists():
        pytest.skip("Source PDF unavailable")
    with pdfplumber.open(path) as pdf:
        mixed = next(t for t in pdf.pages[461].find_tables() if "Windows" in str(t.extract()))
        columns, below = requirements_header(mixed)
    labels = [c[2] for c in columns]
    assert "PC 인터페이스 > USB 2" in labels and "설치할 하드 디스크 공간 1 > 드라이버" in labels
    assert below < mixed.bbox[3]


def _row(chunks, start):
    return next(c["quote_text"] for c in chunks if c["quote_text"].startswith("항목: " + start))


def test_inkjet_header_row_is_not_a_chunk(inkjet_requirements):
    assert not any(c["quote_text"].startswith("항목: 컴퓨터 플랫폼") for c in inkjet_requirements)


def test_inkjet_rows_cut_at_page_top_join_previous_row(inkjet_requirements):
    """463쪽 위 윗선 없는 'Windows 10 Pro/Education/Enterprise'·'(x64) 프로세서'는 462쪽 Windows 10 행."""
    win10 = _row(inkjet_requirements, "Windows 운영 체제")
    assert "Windows 10 Enterprise" in win10.splitlines()[0]
    assert "프로세서: 32비트(x86) 또는 64비트 (x64) 프로세서" in win10
    assert "PC 인터페이스 > 유선 LAN 3: 인쇄 PC Fax 6 스캔" in win10
    assert "응용 프로그램의 경우 (드라이버 포함): 1.3 GB" in win10


def test_inkjet_merged_cells_continue_onto_next_page(inkjet_requirements):
    """Windows 11 행은 PC 인터페이스·디스크 공간 칸을 Windows 10과 함께 쓴다 (칸이 쪽을 넘어감)."""
    win11 = _row(inkjet_requirements, "Windows 11")
    assert "PC 인터페이스 > WLAN(Wi- Fi): 인쇄 PC Fax 6 스캔" in win11
    assert "프로세서: 64비트(x64) 프로세서" in win11
    assert "드라이버: 650 MB" in win11 and "(드라이버 포함): 1.3 GB" in win11
    server = _row(inkjet_requirements, "Windows Server 2016")
    assert "USB 2: 인쇄 스캔" in server and "유선 LAN 3: 인쇄\n" in server and "드라이버: 80 MB" in server


def test_inkjet_mac_keeps_category_footnote(inkjet_requirements):
    """'Mac 운영 체제 ⁷'(Mac 드라이버 없음, AirPrint)의 각주가 macOS 행에 붙고, '해당 없음'은 드라이버 열이다."""
    mac = next(c for c in inkjet_requirements if "macOS v12" in c["quote_text"].splitlines()[0])
    assert 7 in mac["footnote_ids"] and "Mac 드라이버가 제공되지 않습니다" in mac["quote_text"]
    assert "설치할 하드 디스크 공간 1 > 드라이버: 해당 없음" in mac["quote_text"]
    assert "(드라이버 포함): 550 MB" in mac["quote_text"]

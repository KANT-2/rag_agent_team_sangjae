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


def test_mixed_header_and_data_table_is_not_discarded_as_header():
    path = Path(__file__).resolve().parents[1] / "data/raw/MAN-INKJET-CVT830.pdf"
    if not path.exists():
        pytest.skip("Source PDF unavailable")
    with pdfplumber.open(path) as pdf:
        tables = pdf.pages[461].find_tables()
        mixed = next(t for t in tables if "Windows" in str(t.extract()))
        assert requirements_header(mixed) is None

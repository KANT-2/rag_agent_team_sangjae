"""표 안 위첨자 각주 번호 찾기 (scripts/build_chunks.py, v4.2)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_chunks import attach_footnotes, superscript_marks  # noqa: E402


def ch(text, x0, top, size):
    return {"text": text, "x0": x0, "x1": x0 + size * 0.5, "top": top, "bottom": top + size, "size": size}


class FakePage:
    def __init__(self, chars):
        self.chars = chars


class FakeRow:
    def __init__(self, cells):
        self.cells = cells


class FakeTable:
    def __init__(self, rows):
        self.rows = rows


def test_small_digits_in_table_are_marks_but_long_runs_are_not():
    body = [ch(t, 10 + i * 5, 100, 9.5) for i, t in enumerate("150")] + [ch("가", 100 + i * 10, 150, 9.5) for i in range(15)]
    sup = [ch(" ", 25, 100, 7.6), ch("1", 26.5, 100, 7.6)]
    pattern = [ch(d, 10 + i * 4, 200, 7.6) for i, d in enumerate("123456789")]  # 테스트 인쇄 무늬
    marks = superscript_marks(FakePage(body + sup + pattern + [ch("x", 60, 200, 9.5)]), [(0, 0, 300, 300)])
    assert [m["num"] for m in marks] == [1]


def test_attach_footnotes_to_cell_and_split_joined_marks():
    raw = [["용지함", "150"], ["토너", "약 1,200페이지"]]
    table = FakeTable([FakeRow([(0, 0, 50, 10), (50, 0, 100, 10)]), FakeRow([(0, 10, 50, 20), (50, 10, 100, 20)])])
    marks = [{"num": 1, "x": 60, "y": 5}, {"num": 12, "x": 60, "y": 15}]
    attach_footnotes(table, raw, marks, {1: "일반 용지 사용 시 80gsm.", 2: "A4 단면"})
    assert raw[0][1] == "150 (※ 일반 용지 사용 시 80gsm.)"
    assert raw[1][1] == "약 1,200페이지 (※ 일반 용지 사용 시 80gsm.) (※ A4 단면)"

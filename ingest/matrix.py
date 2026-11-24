"""Preserve hierarchical headers and spanning cells in continued requirements tables.

컴퓨터 요구 사항 표(레이저 628~629쪽, 잉크젯 462~463쪽)는 2단 머리글·병합 칸·쪽 넘김이 섞여 있다.
- 머리글: '컴퓨터 플랫폼' 칸 높이까지가 머리글 행. 같은 표에 데이터 행이 이어져도 된다 (잉크젯 462쪽).
- 값: 열마다 그 행을 실제로 덮는 칸의 글자만 쓴다. 빈 칸은 빈 칸으로 둔다.
- 쪽 넘김: 다음 쪽 표의 첫 행에서 칸 상자가 아예 없는 열은 앞 쪽 마지막 행의 병합 칸이 이어진 것이다
  (잉크젯 463쪽 Windows 11 행의 PC 인터페이스·디스크 공간 = 462쪽 Windows 10 행과 같은 칸).
- 윗선 없이 이어진 행: 표 위로 세로선만 올라가 있는 구간의 글자는 앞 쪽 마지막 행에 붙는다
  (잉크젯 463쪽 위 'Windows 10 Pro/Education/Enterprise', '(x64) 프로세서').
"""
import re

from ingest.chunking import join_cell


def _cells(table):
    return [(box, text) for row, geometry in zip(table.extract(), table.rows, strict=True)
            for box, text in zip(geometry.cells, row, strict=True) if box is not None]


def requirements_header(table):
    """머리글 열 목록 [(왼쪽, 오른쪽, '상위 > 하위')]과 머리글 아래 y. 요구 사항 표가 아니면 None."""
    cells = _cells(table)
    heading = next((box for box, text in cells if "컴퓨터 플랫폼" in (text or "")), None)
    if heading is None:
        return None
    head = [(box, text) for box, text in cells if box[3] <= heading[3] + 0.1]
    edges = sorted({x for box, _ in head for x in (box[0], box[2])})
    columns = []
    for left, right in zip(edges, edges[1:]):
        mid = (left + right) / 2
        labels = [join_cell(text) for box, text in sorted(head, key=lambda c: c[0][1])
                  if box[0] < mid < box[2] and text]
        columns.append((left, right, " > ".join(dict.fromkeys(labels))))
    return columns, heading[3]


def requirements_rows(table, columns, below=0.0, inherit=None):
    """Read each physical row against the header grid, including merged-cell coverage.

    A blank cell stays blank. Only a rectangle actually spanning the row can supply
    an inherited value; blindly forward-filling would invent support relationships.
    inherit: 앞 쪽 마지막 행의 값. 이 표 첫 행에서 칸 상자가 없는 열(병합 칸이 쪽을 넘어옴)만 물려받는다.
    반환: [(항목, [열별 값])] — 값 목록은 columns[1:] 순서.
    """
    if abs(table.bbox[0] - columns[0][0]) > 2 or abs(table.bbox[2] - columns[-1][1]) > 2:
        return None
    cells = _cells(table)
    result = []
    first_row = True
    for row in table.rows:
        boxes = [c for c in row.cells if c is not None]
        if not boxes:
            continue
        y = (min(c[1] for c in boxes) + min(c[3] for c in boxes)) / 2
        if y < below:
            continue
        values = []
        for i, (left, right, _) in enumerate(columns):
            x = (left + right) / 2
            covering = [(box, text) for box, text in cells if box[0] < x < box[2] and box[1] <= y < box[3]]
            if not covering and first_row and inherit is not None and i > 0:
                values.append(inherit[i - 1])
                continue
            if i == 0:
                # 항목 열 머리글 아래 칸이 '구분 | 운영 체제'로 나뉜 표 (잉크젯: 'Mac 운영 체제 ⁷ | macOS v12…').
                # 구분 칸의 각주(7: Mac 드라이버 없음)를 잃지 않게 같은 열 범위의 칸을 모두 잇는다.
                inside = sorted((box[0], join_cell(text)) for box, text in cells
                                if box[0] >= left - 1 and box[2] <= right + 1 and box[1] <= y < box[3] and text)
                if len(inside) > 1:
                    values.append(" / ".join(t for _, t in inside))
                    continue
            values.append(join_cell(covering[0][1]) if len(covering) == 1 else "")
        first_row = False
        if not values[0]:
            continue
        result.append((values[0], values[1:]))
    return result


def continued_columns(table, columns):
    """다음 쪽에서 머리글이 끊겨 표 위에 남은 괄호 한정어를 열 이름에 붙인다 ('(드라이버 포함)')."""
    out = []
    for left, right, label in columns:
        fragment = join_cell(table.page.crop((left, max(0, table.bbox[1] - 40),
                                             right, table.bbox[1])).extract_text())
        if re.fullmatch(r"\([^()]+\)", fragment):
            label += " " + fragment
        out.append((left, right, label))
    return out


def cut_top(table, columns):
    """표 윗선 없이 앞 쪽에서 이어진 행 조각: 표 위로 올라간 세로선 구간의 열별 글자.
    머리글 한정어('(드라이버 포함)')만 있으면 데이터가 아니므로 None."""
    page = table.page
    up = [e["top"] for e in page.edges if e["orientation"] == "v"
          and table.bbox[0] - 1 <= e["x0"] <= table.bbox[2] + 1
          and e["top"] < table.bbox[1] - 5 and e["bottom"] >= table.bbox[1] - 1]
    if not up:
        return None, None
    top = min(up)
    parts = [join_cell(page.crop((left, top, right, table.bbox[1])).extract_text()) for left, right, _ in columns]
    if not any(parts) or all(re.fullmatch(r"\([^()]+\)", p) or not p for p in parts):
        return None, (top, table.bbox[1])
    return parts, (top, table.bbox[1])


def format_values(columns, values):
    return "\n".join(f"{col[2]}: {value}" for col, value in zip(columns[1:], values) if value)

"""Preserve hierarchical headers and spanning cells in continued requirements tables."""
from ingest.chunking import join_cell
import re


def _cells(table):
    return [(box, text) for row, geometry in zip(table.extract(), table.rows, strict=True)
            for box, text in zip(geometry.cells, row, strict=True) if box is not None]


def requirements_header(table):
    cells = _cells(table)
    heading = next((box for box, text in cells if "컴퓨터 플랫폼" in (text or "")), None)
    if heading is None:
        return None
    # Mixed header/data tables use a different row-label layout. Leave them to
    # the existing parser until that layout has its own source-backed tests.
    if any(box[1] >= heading[3] - 0.1 for box, _ in cells):
        return None
    edges = sorted({x for box, _ in cells for x in (box[0], box[2])})
    columns = []
    for left, right in zip(edges, edges[1:]):
        mid = (left + right) / 2
        labels = [join_cell(text) for box, text in sorted(cells, key=lambda c: c[0][1])
                  if box[0] < mid < box[2] and text]
        columns.append((left, right, " > ".join(dict.fromkeys(labels))))
    return columns


def requirements_rows(table, columns):
    """Read each physical row against the header grid, including merged-cell coverage.

    A blank cell stays blank. Only a rectangle actually spanning the row can supply
    an inherited value; blindly forward-filling would invent support relationships.
    """
    if abs(table.bbox[0] - columns[0][0]) > 2 or abs(table.bbox[2] - columns[-1][1]) > 2:
        return None
    cells = _cells(table)
    # A header can break across a page: retain a parenthesized qualifier above
    # the continued table in the same column, e.g. application size (driver included).
    continued = []
    for left, right, label in columns:
        fragment = join_cell(table.page.crop((left, max(0, table.bbox[1] - 40),
                                             right, table.bbox[1])).extract_text())
        if re.fullmatch(r"\([^()]+\)", fragment):
            label += " " + fragment
        continued.append((left, right, label))
    columns = continued
    result = []
    for row in table.rows:
        first = row.cells[0]
        if first is None:
            continue
        y = (first[1] + first[3]) / 2
        values = []
        for left, right, label in columns:
            x = (left + right) / 2
            matches = [text for box, text in cells if box[0] < x < box[2] and box[1] <= y < box[3]]
            values.append(join_cell(matches[0]) if len(matches) == 1 else "")
        if not values[0]:
            continue
        result.append((values[0], "\n".join(f"{col[2]}: {value}" for col, value in
                      zip(columns[1:], values[1:]) if value)))
    return result

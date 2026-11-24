"""사양표 '크기' 그림의 치수 숫자에 높이·폭·깊이를 붙인다 (v4.13).

크기는 그림(정면도·옆면도)에 치수선과 숫자로만 나온다. 글자만 뽑으면 '164 mm 148.5 mm / 390 mm / 343 mm'처럼
어느 치수인지 사라진다 (잉크젯 457~458쪽). 레이저 623쪽은 그림에 '*'·'**'·'***'를 찍고 값 칸에 '* : 410'으로 적는다.
원문 그림의 도형 좌표로 판별한다:
- 숫자(또는 별표) 옆 치수선이 세로면 높이.
- 가로면 정면도의 폭 또는 옆면도의 깊이. 모델 묶음(모델 목록 줄) 안에서 읽는 순서로 첫 가로 치수가 정면도 폭,
  나머지는 옆면도 깊이 (두 설명서 그림 모두 정면도가 먼저: 잉크젯은 위, 레이저는 왼쪽).
"""
from __future__ import annotations

import re

from ingest.chunking import MODEL_RE

_NUM = re.compile(r"^\d+(?:\.\d+)?$")
_STARS = re.compile(r"^\*{1,3}$")


def _orientation(page, w) -> str | None:
    cy = (w["top"] + w["bottom"]) / 2
    for e in page.edges:
        if e["orientation"] != "h":
            continue
        # 치수선은 숫자·별표 자리에서 끊겨 있다 (선 끝이 글자 바로 옆). 레이저 623쪽 별표는 선보다 3.5pt 아래
        if abs(e["top"] - cy) < 5 and (
                abs(e["x1"] - w["x0"]) < 8 or abs(e["x0"] - w["x1"]) < 8 or e["x0"] <= w["x0"] <= e["x1"]):
            return "가로"
    for e in page.edges:
        if e["orientation"] == "v" and e["top"] - 2 <= cy <= e["bottom"] + 2 and (
                abs(e["x0"] - w["x1"]) < 10 or abs(e["x0"] - w["x0"]) < 10):
            return "세로"
    return None


def _tokens(page, bbox):
    """bbox 안 치수 표시: ('148.5', 단어) 또는 ('**', 단어). 'mm'가 떨어진 숫자도 숫자로 본다."""
    words = page.crop(bbox).extract_words()
    out = []
    for w in words:
        if _NUM.match(w["text"]) or _STARS.match(w["text"]):
            out.append((w["text"], w))
        elif (m := re.match(r"^(\d+(?:\.\d+)?)mm$", w["text"])):
            out.append((m.group(1), w))
    heads = [w["top"] for w in words if MODEL_RE.search(w["text"])]
    return out, heads


def dimension_labels(page, bbox) -> list[tuple[str, str]]:
    """[(숫자 또는 별표, '높이'|'폭'|'깊이')] — 읽는 순서."""
    tokens, heads = _tokens(page, bbox)
    labeled = []
    for text, w in tokens:
        kind = _orientation(page, w)
        if kind:
            head = max((h for h in heads if h < w["top"]), default=-1.0)
            labeled.append([text, kind, head, w["top"], w["x0"]])
    out = []
    first_h: dict[float, tuple[float, float]] = {}
    for text, kind, head, top, x0 in sorted(labeled, key=lambda t: (round(t[3] / 6), t[4])):
        if kind == "세로":
            out.append((text, "높이"))
            continue
        first = first_h.setdefault(head, (top, x0))
        out.append((text, "폭" if (top, x0) == first else "깊이"))
    return out


def label_size_value(value: str, labels: list[tuple[str, str]]) -> str:
    """값 글자의 '390 mm'·'* : 410'에 치수 이름을 붙인다. 같은 숫자는 읽는 순서대로 하나씩 쓴다."""
    stars = {}
    pool = []
    for text, dim in labels:
        if _STARS.match(text):
            stars.setdefault(text, dim)
        else:
            pool.append([text, dim])

    def num(m):
        for item in pool:
            if item[0] == m.group(1):
                pool.remove(item)
                return f"{item[1]} {m.group(0)}"
        return m.group(0)

    value = re.sub(r"(?<![\d.])(\d+(?:\.\d+)?)\s*mm", num, value)
    return re.sub(r"(?m)^(\*{1,3})\s*:", lambda m: f"{stars[m.group(1)]}({m.group(1)}):" if m.group(1) in stars else m.group(0), value)

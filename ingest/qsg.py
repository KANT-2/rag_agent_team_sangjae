"""빠른 설정 가이드(QSG) 청킹 (v4.8, Day-2 BROTHER10-PUBLIC-v2).

설명서와 달리 QSG는 목차·제목 구조가 없는 포스터형 그림 설명서다. 단이 2~4개로 나뉘어
`extract_text()`로 뽑으면 왼쪽·오른쪽 단 줄이 섞인다. 그래서
1. 단어를 XY-cut(세로 빈틈 먼저, 없으면 가로 빈틈)으로 나눠 읽는 순서를 되살리고
2. 단계 표시(잉크젯 a~m: BrotherNum 글꼴 원 문자, 레이저 1~8: 24pt 숫자)를 청크 경계로 쓴다.
청크 하나 = 한 단계의 한 쪽 부분. 다음 쪽으로 넘어간 단계는 '(계속)'을 붙여 따로 청크로 만든다.
"""

from __future__ import annotations

import re

from ingest.chunking import MODEL_RE

QSG_TARGETS: dict[str, list[str]] = {
    "QSG-INKJET-CVT830": ["DCP-T530DW", "DCP-T730DW", "DCP-T830DW", "DCP-T835DW", "MFC-T930DW"],
    "QSG-LASER-CVL2480": ["HL-L2464DW", "DCP-L2605DW", "DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"],
}
QSG_LABEL = {"QSG-INKJET-CVT830": "잉크젯 빠른 설정 가이드", "QSG-LASER-CVL2480": "흑백 레이저 빠른 설정 가이드"}

VGAP, HGAP = 9.0, 5.0  # 단 사이 세로 빈틈, 문단 사이 가로 빈틈(pt)
NOISE = re.compile(r"^(?:다음 열에서 계속|\d{1,2}|KO|KOR|버전 [A0-9]|D0[0-9A-Z]+-\d+(?: \d+)?"
                   r"|© 20\d\d Brother Industries.*|D0\w+-\d+ \d+ © .*)$")
MAX_CHARS = 1400


def _marker(w: dict, doc_id: str) -> str | None:
    """단계 표시 단어면 그 글자(a~m 또는 1~8)."""
    if "INKJET" in doc_id:
        ok = "BrotherNum" in w.get("fontname", "") and w["size"] >= 7 and re.fullmatch(r"[a-z]", w["text"])
    else:
        ok = w["size"] >= 20 and re.fullmatch(r"[1-9]", w["text"])
    return w["text"] if ok else None


def _cut(ws: list[dict], axis: str) -> list[list[dict]]:
    lo, hi = ("x0", "x1") if axis == "x" else ("top", "bottom")
    gap = VGAP if axis == "x" else HGAP
    ws = sorted(ws, key=lambda w: w[lo])
    parts, cur, edge = [], [], None
    for w in ws:
        if cur and w[lo] - edge >= gap:
            parts.append(cur)
            cur, edge = [], None
        cur.append(w)
        edge = w[hi] if edge is None else max(edge, w[hi])
    parts.append(cur)
    return parts


def xy_cut(ws: list[dict]) -> list[list[dict]]:
    """읽는 순서대로 나눈 단어 묶음. 세로(단) 빈틈을 먼저 본다 — 2단 본문이 줄마다 섞이지 않게."""
    if len(ws) <= 1:
        return [ws] if ws else []
    for axis in ("x", "y"):
        parts = _cut(ws, axis)
        if len(parts) > 1:
            return [b for p in parts for b in xy_cut(p)]
    return [ws]


def _lines(block: list[dict]) -> list[list[dict]]:
    rows: list[list[dict]] = []
    for w in sorted(block, key=lambda w: (round(w["top"]), w["x0"])):
        if rows and abs(rows[-1][0]["top"] - w["top"]) < 2.5:
            rows[-1].append(w)
        else:
            rows.append([w])
    return [sorted(r, key=lambda w: w["x0"]) for r in rows]


def page_items(page, doc_id: str) -> list[tuple[str, str, float]]:
    """(종류, 글자, 글자 크기) 목록을 읽는 순서로. 종류: 'step'(단계 표시) | 'line'."""
    ws = page.extract_words(extra_attrs=["size", "fontname"])
    markers = [w for w in ws if _marker(w, doc_id)]
    unused = list(markers)
    items = []
    for block in xy_cut([w for w in ws if w not in markers]):
        for row in _lines(block):
            text = " ".join(w["text"] for w in row).replace("(cid:171)", "→").strip()
            size = max(w["size"] for w in row)
            if size >= 13.5:
                # 단계 표시는 제목 첫 줄 왼쪽(같은 높이)에 있다. 잉크젯은 표시가 제목보다 몇 pt 아래라
                # 읽는 순서로는 제목 뒤에 나오므로 위치로 짝을 짓는다.
                x0, top = row[0]["x0"], row[0]["top"]
                m = next((m for m in unused if abs(m["top"] - top) < 12 and m["x1"] <= x0 + 1
                          and x0 - m["x1"] < 40), None)
                if m:
                    unused.remove(m)
                    items.append(("step", m["text"], m["size"], m))
            if text and not NOISE.match(text):
                items.append(("line", text, size, row[0]))
    if "LASER" in doc_id and markers:
        items = _regroup_by_area(items, markers)
    return [it[:3] for it in items]


def _regroup_by_area(items: list[tuple], markers: list[dict]) -> list[tuple]:
    """레이저 가이드는 단계가 격자(같은 줄에 3|4, 5|6)로 놓인다. 제목 줄과 본문 줄이 가로 빈틈으로
    따로 잘리면 읽는 순서만으로는 5단계 본문이 6단계 뒤에 붙는다. 줄마다 '위쪽에서 가장 가까운 단계 줄'
    안에서 '왼쪽에서 가장 가까운 단계 표시'의 단계로 보낸다."""
    def owner(w):
        above = [m for m in markers if m["top"] <= w["top"] + 15]
        if not above:
            return None
        row_top = max(m["top"] for m in above)
        row = sorted((m for m in above if abs(m["top"] - row_top) < 15), key=lambda m: m["x0"])
        left = [m for m in row if m["x0"] <= w["x0"] + 10]
        return (left[-1] if left else row[0])["text"]

    head = [it for it in items if it[0] == "line" and owner(it[3]) is None]
    steps = sorted((it for it in items if it[0] == "step"), key=lambda it: (it[3]["top"] // 30, it[3]["x0"]))
    out = list(head)
    for st in steps:
        out.append(st)
        out += [it for it in items if it[0] == "line" and owner(it[3]) == st[1]]
    return out


def _models(title: str, body: str, targets: list[str]) -> list[str]:
    named = [m for m in targets if m in MODEL_RE.findall(title)]
    if named:
        return named
    if re.search(r"MFC 모델", title):
        return [m for m in targets if m.startswith("MFC")]
    return list(targets)


def qsg_chunks(doc_id: str, pdf) -> list[dict]:
    targets = QSG_TARGETS[doc_id]
    sections: list[dict] = []  # {step, title, page, lines}
    cur = {"step": None, "title": "표지·구성품", "page": 1, "lines": [], "need_title": False}
    for pno, page in enumerate(pdf.pages, 1):
        if cur["lines"] or cur["step"]:
            sections.append(cur)
            cur = dict(cur, page=pno, lines=[], cont=True, need_title=False)
        for kind, text, size in page_items(page, doc_id):
            if kind == "step":
                sections.append(cur)
                cur = {"step": text, "title": "", "page": pno, "lines": [], "need_title": True}
                continue
            if cur["need_title"] and size >= 13.5:
                cur["title"] = (cur["title"] + " " + text).strip()
                continue
            cur["need_title"] = False
            if size >= 13.5 and not cur["lines"] and cur["step"] is None and cur["page"] == 1 and text != "빠른 설정 가이드":
                cur["lines"].append(f"[{text}]")
                continue
            cur["lines"].append(text)
    sections.append(cur)

    out = []
    for s in sections:
        if not s["lines"] and not (s["step"] and s["title"] and not s.get("cont")):
            continue  # 그림만 있는 단계도 제목은 남긴다 (예: 레이저 3. 전원 코드를 연결하고 …)
        step = f"{s['step']}. " if s["step"] else ""
        title = step + (s["title"] or "표지") + (" (계속)" if s.get("cont") else "")
        body_lines = s["lines"]
        pieces, buf = [], []
        for ln in body_lines:
            if buf and sum(len(x) + 1 for x in buf) + len(ln) > MAX_CHARS:
                pieces.append(buf)
                buf = []
            buf.append(ln)
        pieces.append(buf)
        for piece in pieces:
            body = "\n".join(piece)
            models = _models(s["title"], body, targets)
            out.append({"pdf_page": s["page"], "title": title, "body": body, "models": models})
    return out

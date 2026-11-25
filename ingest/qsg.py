"""빠른 설정 가이드(QSG) 청킹 (v4.8, Day-2 BROTHER10-PUBLIC-v2).

설명서와 달리 QSG는 목차·제목 구조가 없는 포스터형 그림 설명서다. 단이 2~4개로 나뉘어
`extract_text()`로 뽑으면 왼쪽·오른쪽 단 줄이 섞인다. 그래서
1. 단어를 XY-cut(세로 빈틈 먼저, 없으면 가로 빈틈)으로 나눠 읽는 순서를 되살리고
2. 단계 표시(잉크젯: BrotherNum 글꼴 a~m = 화면의 ①~⑬, 레이저 1~8: 24pt 숫자)를 청크 경계로 쓴다.
청크 하나 = 한 단계의 한 쪽 부분. 다음 쪽으로 넘어간 단계는 '(계속)'을 붙여 따로 청크로 만든다.
"""

from __future__ import annotations

import re

from ingest.chunking import MODEL_RE
from ingest.icons import icon_objects, signature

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


def _floating(w: dict) -> bool:
    """기준선이 본문과 몇 pt 어긋나는 단어 — 본문 줄에 붙여야 한다.
    잉크젯 본문 속 단계 번호(BrotherNum 작은 글자 '⑥ 단계로 이동'), 레이저 메뉴 괄호(CourierNew '[' ']')."""
    f = w.get("fontname", "")
    return "BrotherNum" in f or ("CourierNew" in f and w["text"].startswith("[") != w["text"].endswith("]"))


def _lines(block: list[dict]) -> list[list[dict]]:
    rows: list[list[dict]] = []
    for w in sorted((w for w in block if not _floating(w)), key=lambda w: (round(w["top"]), w["x0"])):
        if rows and abs(rows[-1][0]["top"] - w["top"]) < 2.5:
            rows[-1].append(w)
        else:
            rows.append([w])
    for w in (w for w in block if _floating(w)):
        near = min(rows, key=lambda r: abs(r[0]["top"] - w["top"]), default=None)
        if near is not None and abs(near[0]["top"] - w["top"]) < 6:
            near.append(w)
        else:
            rows.append([w])
    rows.sort(key=lambda r: min(w["top"] for w in r))
    return [sorted(r, key=lambda w: w["x0"]) for r in rows]


def _span_arrows(ws: list[dict]) -> list[dict]:
    """두 줄짜리 모델 묶음에 걸친 '→ 2-A' (v4.13.3). 잉크젯 가이드 1쪽은 'DCP-T530DW…' 줄과 'DCP-T730DW…' 줄이
    한 묶음이고 화살표가 두 줄 가운데 높이에 있다. 줄 나누기로는 화살표가 첫 줄 뒤에 붙어 T730·T735가 다음 묶음(2-B)처럼
    읽혔다. 화살표 가운데가 왼쪽 두 줄의 가운데 사이에 있으면 화살표와 꼬리표를 아래 줄 높이로 옮겨 묶음 끝에 붙인다."""
    out = list(ws)
    for i, a in enumerate(out):
        if a["text"] != "(cid:171)":
            continue
        mid = (a["top"] + a["bottom"]) / 2
        left = [w for w in out if w is not a and w["x1"] <= a["x0"] + 0.5 and a["x0"] - w["x1"] < 80
                and w.get("size", 99) < a.get("size", 0) and abs((w["top"] + w["bottom"]) / 2 - mid) < 9]
        rows: dict[float, dict] = {}
        for w in left:
            key = next((k for k in rows if abs(k - w["top"]) < 1), w["top"])
            rows.setdefault(key, w)
        centers = sorted(((r["top"] + r["bottom"]) / 2, r) for r in rows.values())
        above = [c for c in centers if c[0] < mid - 1]
        below = [c for c in centers if c[0] > mid + 1]
        if not (above and below):
            continue
        target = below[0][1]
        tags = [j for j, w in enumerate(out) if w is not a and 0 <= w["x0"] - a["x1"] < 25 and abs(w["top"] - a["top"]) < 1.5]
        for j in [i, *tags]:
            out[j] = {**out[j], "top": target["top"], "bottom": target["bottom"]}
    return out


def step_no(letter: str) -> str:
    """잉크젯 단계 표시는 BrotherNum 글꼴의 a~m이 화면에 ①~⑬으로 찍힌다."""
    return str(ord(letter) - 96) if re.fullmatch(r"[a-m]", letter) else letter


def _word_text(w: dict) -> str:
    return step_no(w["text"]) if "BrotherNum" in w.get("fontname", "") else w["text"]


def _join_row(row: list[dict]) -> str:
    """한 줄의 낱말을 잇는다. extract_words(extra_attrs=fontname)는 글꼴이 바뀌는 곳(한글 맑은 고딕 ↔ 마침표·괄호·영문
    Arial)에서 간격 0인데도 낱말을 끊어 '켜집니다 .', '( 특정', 'LCD 의'가 됐다 (v4.13). 실제 간격이 없으면 붙인다."""
    out = ""
    for i, w in enumerate(row):
        if i and not (w["x0"] - row[i - 1]["x1"] < 0.5 and w.get("fontname") != row[i - 1].get("fontname")):
            out += " "
        out += _word_text(w)
    return out


def page_items(page, doc_id: str) -> list[tuple[str, str, float]]:
    """(종류, 글자, 글자 크기) 목록을 읽는 순서로. 종류: 'step'(단계 표시) | 'line'."""
    ws = page.extract_words(extra_attrs=["size", "fontname"])
    # 맨 아래 쪽 번호는 두 단 사이 빈틈에 놓여 단 나누기를 막는다 (잉크젯 6쪽: 12·13단계 본문이 섞였음)
    ws = [w for w in ws if not (w["top"] > page.height - 40 and re.fullmatch(r"\d{1,2}", w["text"]))]
    ws = _span_arrows(ws)
    markers = [w for w in ws if _marker(w, doc_id)]
    unused = list(markers)
    items = []
    ws = ws + _buttons(page, ws) + _icons(page)
    ws = _flow_rows(page, ws)  # 아이콘([7]·[8])을 넣은 뒤에 흐름도 칸을 엮는다
    if "INKJET" in doc_id:
        ws = ws + _arrows(page)
    for block in xy_cut([w for w in ws if w not in markers]):
        for row in _lines(block):
            if row[0]["text"] == ARROW:
                items.append(("break", ARROW, 0.0, row[0]))
                continue
            text = _join_row(row).replace("(cid:171)", "→").replace("\x84", "■").strip()
            text = re.sub(r"\[\s+", "[", re.sub(r"\s+\]", "]", text))
            text = re.sub(rf"([{BUTTONS}]) (?=을|를|로|으로)", r"\1", text)  # '◀ 을' → '◀을'
            text = re.sub(r"(\[(?:\d|홈|Wi-Fi)\]) (?=을|를|로|으로)", r"\1", text)   # '[7] 로' → '[7]로' (v4.10 아이콘)
            size = max(w["size"] for w in row)
            if size >= 13.5:
                # 단계 표시는 제목 첫 줄 왼쪽(같은 높이)에 있다. 잉크젯은 표시가 제목보다 몇 pt 아래라
                # 읽는 순서로는 제목 뒤에 나오므로 위치로 짝을 짓는다.
                x0, top = row[0]["x0"], row[0]["top"]
                m = next((m for m in unused if abs(m["top"] - top) < 12 and m["x1"] <= x0 + 1
                          and x0 - m["x1"] < 40), None)
                if m:
                    unused.remove(m)
                    items.append(("step", step_no(m["text"]), m["size"], m))
            if text and not NOISE.match(text):
                items.append(("line", text, size, row[0]))
    if "LASER" in doc_id and markers:
        items = _regroup_by_area(items, markers)
    return [(it[0], it[1], it[2], it[3]["top"], it[3]["x0"]) for it in items]


ARROW = "▼"


def _arrows(page) -> list[dict]:
    """잉크젯 단 가운데의 회색 ▼(14×9pt 그림). 모델별 상자 다음 공통 단계로 넘어가는 경계라 가짜 단어로 넣는다."""
    out = []
    for o in page.curves + page.rects:
        if 12 <= o["width"] <= 16 and 7 <= o["height"] <= 11 and o.get("non_stroking_color") in (0.75, (0.75,)):
            out.append({"text": ARROW, "x0": o["x0"], "x1": o["x1"], "top": o["top"], "bottom": o["bottom"],
                        "size": 0.0, "fontname": "arrow"})
    return out


PARTICLE_START = ("을", "를", "로", "으로", "또는")  # '▲ 또는 ▼를'의 앞 버튼은 뒤에 '또는'이 온다
BUTTONS = "◀▶▲▼"


def _triangle_dir(o: dict) -> str | None:
    """채운 검은 삼각형 도형의 방향. 밑변의 반대쪽이 뾰족한 쪽이다.
    이 가이드의 삼각형은 변 중간점까지 꼭짓점이 6~7개이고, ▲도 세로가 길어(4.6×6.1) 가로세로 비율로는
    못 가른다. 그래서 상자의 네 변마다 그 변 위에 놓인 점들이 얼마나 넓게 퍼졌는지 보고, 가장 넓은 변을 밑변으로 본다."""
    pts = o.get("pts") or []
    if len(pts) < 3:
        return None
    x0, x1, t, b = o["x0"], o["x1"], o["top"], o["bottom"]
    on = lambda v, edge: abs(v - edge) < 0.4

    def spread(vals):
        return max(vals) - min(vals) if len(vals) >= 2 else 0.0
    sides = {
        "▶": spread([y for x, y in pts if on(x, x0)]) / (b - t),   # 밑변이 왼쪽
        "◀": spread([y for x, y in pts if on(x, x1)]) / (b - t),   # 밑변이 오른쪽
        "▲": spread([x for x, y in pts if on(y, b)]) / (x1 - x0),  # 밑변이 아래 (y는 아래로 커짐)
        "▼": spread([x for x, y in pts if on(y, t)]) / (x1 - x0),  # 밑변이 위
    }
    best = max(sides, key=sides.get)
    others = sorted(sides.values())[:-1]
    return best if sides[best] > 0.8 and max(others) < 0.3 else None


FLOW_HEAD = "연결이 안 됩니까?"


def _flow_rows(page, ws: list[dict]) -> list[dict]:
    """레이저 가이드 7단계 '연결이 안 됩니까? 다음을 확인하십시오.' 흐름도 (v4.10).
    상자(무선 네트워크 / 유선 네트워크·USB 연결 → 조치 → 공통 조치 → 다음 조치)가 화살표로 이어진 그림이라
    단어 순서로 읽으면 무선·유선 행의 칸이 섞인다. 상자 좌표로 행마다 '■ 라벨: 칸 → 칸 → 칸' 한 줄을 만들어
    그 행 왼쪽 끝 위치의 가짜 단어로 넣고, 상자 안 단어는 뺀다 (사양표 행을 '■ 머리글: 값'으로 펴는 것과 같은 방식).
    두 행에 걸친 상자(가운데 '제품과 컴퓨터를 재시작한 다음 [7]로 이동')는 두 행 모두에 넣는다."""
    head = [w for w in ws if "됩니까?" in w["text"]]
    if not head:
        return ws
    top = head[0]["top"]
    boxes = {(round(o["x0"]), round(o["top"]), round(o["x1"]), round(o["bottom"]))
             for o in page.rects + page.curves
             if top < o["top"] < top + 130 and o["width"] > 60 and o["height"] > 20}
    if len(boxes) < 4:
        return ws
    inside = lambda w, b: b[0] <= w["x0"] and w["x1"] <= b[2] + 1 and b[1] <= w["top"] and w["bottom"] <= b[3] + 1
    def text_of(b):
        got = sorted((w for w in ws if inside(w, b)), key=lambda w: (round(w["top"]), w["x0"]))
        t = " ".join(w["text"] for w in got)
        return re.sub(r"(\[(?:\d|홈|Wi-Fi)\]) (?=을|를|로|으로)", lambda m: m.group(1), t)
    left = min(b[0] for b in boxes)
    labels = sorted((b for b in boxes if b[0] - left < 3), key=lambda b: b[1])
    rows, used = [], set()
    for lb in labels:
        cells = sorted((b for b in boxes if b[0] > lb[0] and b[1] <= lb[1] + 2 and b[3] >= lb[3] - 2), key=lambda b: b[0])
        rows.append((lb, f"■ {text_of(lb)}: " + " → ".join(text_of(b) for b in cells)))
        used.update([lb, *cells])
    kept = [w for w in ws if not any(inside(w, b) for b in used)]
    for lb, line in rows:
        kept.append({"text": line, "x0": lb[0], "x1": max(b[2] for b in used), "top": lb[1], "bottom": lb[1] + 9,
                     "size": head[0]["size"] - 4, "fontname": "flow"})
    return kept


# 가이드 전용 그림 아이콘 (v4.10). 서명은 ingest/icons.signature, 이름은 원본 렌더링으로 확인.
# 레이저 가이드 2쪽: 흐름도의 파란 상자 단계 번호와 터치스크린 언어 설정 '2. [홈]를 누릅니다'.
# 설명서용 ingest/icons.json에 넣지 않는다 (같은 모양이 설명서에서 다른 뜻일 수 있음).
QSG_ICONS = {
    "cur:13x13:9|cur:5x7:12": "7",                               # '다음 [7]로 이동합니다' (상자 + 숫자 7)
    "cur:13x13:9|cur:2x2:9|cur:3x3:10|cur:5x7:17": "8",          # '[8]로 이동' '[8]을 반복' (숫자 8의 구멍 두 개)
    "cur:8x9:14|rect:10x10": "홈",                                # 집 모양 아이콘
    # 잉크젯 7쪽 '패널에서 [Wi-Fi]를 누릅니다' — 부채꼴 전파 + 'WiFi' 글자 도형 (v4.13.3, 설명서 사전과 같은 이름)
    "cur:2x1:5|cur:2x3:11|cur:4x1:7|cur:5x5:4|cur:6x2:7|rect:0x0|rect:0x0|rect:0x2|rect:0x2|rect:1x0": "Wi-Fi",
}


def _icons(page) -> list[dict]:
    """조사(을·를·로) 바로 왼쪽의 그림 아이콘을 QSG_ICONS로 찾아 '[7]'·'[홈]' 가짜 단어로 넣는다."""
    out = []
    chars = page.chars
    for i, ch in enumerate(chars):
        if ch["text"] not in ("을", "를", "로", "단"):  # 단: 레이저 가이드 2쪽 '[7]단계로 이동' (v5)
            continue
        prev = chars[i - 1] if i else None
        if prev and abs(prev["top"] - ch["top"]) < 2 and ch["x0"] - prev["x1"] < 1.5 and prev["text"].strip():
            continue                                             # 낱말 중간 글자
        objs = icon_objects(page, ch)
        name = QSG_ICONS.get(signature(objs)) if objs else None
        if name:
            out.append({"text": f"[{name}]", "x0": min(o["x0"] for _, o in objs), "x1": ch["x0"] - 0.5,
                        "top": ch["top"], "bottom": ch["bottom"], "size": ch["size"], "fontname": "icon"})
    return out


def _buttons(page, words: list[dict]) -> list[dict]:
    """본문 속 방향 버튼(◀ ▶ ▲ ▼). 가이드는 글자가 아니라 4~5pt 검은 삼각형 그림이라
    '1. QR 코드 화면이 나타나면 을 누릅니다'처럼 빠진다 (잉크젯 3·4·5·7쪽).
    조사('을/를/로')로 시작하는 단어 바로 왼쪽(4pt 안, 같은 줄)에 붙은 삼각형만 버튼으로 본다 —
    흐름도 화살표·머리 표시 같은 장식 삼각형은 뒤에 조사가 없다."""
    out = []
    for o in page.curves:
        if not (3 < o["width"] < 9 and 3 < o["height"] < 9 and o.get("fill")):
            continue
        if o.get("non_stroking_color") not in ((0, 0, 0, 1), (0.0, 0.0, 0.0, 1.0), [0, 0, 0, 1], (0,), 0):
            continue
        mid = (o["top"] + o["bottom"]) / 2
        nxt = [w for w in words if w["text"].startswith(PARTICLE_START) and 0 <= w["x0"] - o["x1"] < 4
               and abs((w["top"] + w["bottom"]) / 2 - mid) < 4]
        d = _triangle_dir(o) if nxt else None
        if d:
            w = nxt[0]
            out.append({"text": d, "x0": o["x0"], "x1": o["x1"], "top": w["top"], "bottom": w["bottom"],
                        "size": w["size"], "fontname": "button"})
    return out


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
    # 본문 첫머리 'MFC-T930DW / MFC-T935DW 모델만 이 단계를 따르십시오' (잉크젯 9단계)
    only = re.match(r"((?:[A-Z]{2,3}-[A-Z0-9]+\s*/?\s*)+)모델만", body.replace("\n", " "))
    if only:
        named = [m for m in targets if m in MODEL_RE.findall(only.group(1))]
        if named:
            return named
    return list(targets)


def qsg_chunks(doc_id: str, pdf) -> list[dict]:
    targets = QSG_TARGETS[doc_id]
    sections: list[dict] = []  # {step, title, page, lines}
    cur = {"step": None, "title": "표지·구성품", "page": 1, "lines": [], "need_title": False}
    for pno, page in enumerate(pdf.pages, 1):
        if cur["lines"] or cur["step"]:
            sections.append(cur)
            cur = dict(cur, page=pno, lines=[], cont=True, need_title=False)
        for kind, text, size, top, x0 in page_items(page, doc_id):
            if kind == "break":
                cur["lines"].append({"kind": "break"})
                continue
            if kind == "step":
                sections.append(cur)
                cur = {"step": text, "title": "", "page": pno, "lines": [], "need_title": True, "ttop": None}
                continue
            if text.startswith(FLOW_HEAD) and cur["step"]:  # 흐름도는 같은 단계의 별도 청크로 (v4.10)
                sections.append(cur)
                cur = {"step": cur["step"], "title": cur["title"] + " — " + FLOW_HEAD, "page": pno, "lines": [],
                       "need_title": False, "ttop": None}
            # 제목은 바로 이어지는 큰 글자 줄까지만 ('설정 방법 선택' 아래 상자 제목 '간편 설정'은 본문)
            if cur["need_title"] and size >= 13.5 and (cur["ttop"] is None or top - cur["ttop"] < 28):
                cur["title"] = (cur["title"] + " " + text).strip()
                cur["ttop"] = top
                continue
            cur["need_title"] = False
            if size >= 13.5 and not cur["lines"] and cur["step"] is None and cur["page"] == 1 and text != "빠른 설정 가이드":
                cur["lines"].append({"kind": "line", "text": f"[{text}]", "size": size, "x0": x0, "top": top})
                continue
            cur["lines"].append({"kind": "line", "text": text, "size": size, "x0": x0, "top": top})
    sections.append(cur)

    out = []
    carry, prev_step = None, None
    for s in sections:
        texts = [ln["text"] for ln in s["lines"] if ln["kind"] == "line"]
        if not texts and not (s["step"] and s["title"] and not s.get("cont")):
            prev_step = s["step"]
            continue  # 그림만 있는 단계도 제목은 남긴다 (예: 레이저 3. 전원 코드를 연결하고 …)
        step = f"{s['step']}. " if s["step"] else ""
        title = step + (s["title"] or "표지") + (" (계속)" if s.get("cont") else "")
        models = _models(s["title"], "\n".join(texts), targets)
        grouping = s["step"] is not None and not any("→" in t for t in texts)
        start = carry if (grouping and s.get("cont") and s["step"] == prev_step) else None
        tagged, groups, carry = _assign_groups(s["lines"], start) if grouping else ([(None, t) for t in texts], [], None)
        prev_step = s["step"]
        variants = []  # (적용 모델, 줄 목록, 제목 꼬리)
        covered: set[str] = set()
        for g in groups:
            g_models = [m for m in models if m in g["codes"]]
            if g_models and any(gid == g["id"] for gid, _ in tagged):
                covered.update(g_models)
                variants.append((g_models, [t for gid, t in tagged if gid in (None, g["id"])], g_models))
        rest = [m for m in models if m not in covered]
        common = [t for gid, t in tagged if gid is None]
        if rest and (common or not variants):
            variants.append((rest, common, rest if variants else None))
        for v_models, lines, tail in variants:
            v_title = title + (f" — {' / '.join(tail)}" if tail else "")
            pieces, buf = [], []
            for ln in lines:
                if buf and sum(len(x) + 1 for x in buf) + len(ln) > MAX_CHARS:
                    pieces.append(buf)
                    buf = []
                buf.append(ln)
            pieces.append(buf)
            for piece in pieces:
                out.append({"pdf_page": s["page"], "title": v_title, "body": "\n".join(piece), "models": v_models})
    return out


GROUP_LINE = re.compile(r"^(?:(?:DCP|MFC|HL)-[A-Z0-9]+\s*/?\s*)+$")
# 레이저 5·8단계는 모델 코드 대신 화면 종류로 나뉜다. 설명서 p560 'LCD에서 언어 변경'과 같은 묶음:
# LCD = HL-L2464DW·DCP-L2605DW·DCP-L2640DW·MFC-L2805DW, 터치스크린 = MFC-L2885DW.
UI_LINE = re.compile(r"^■?\s*(LCD|터치스크린) 모델의 경우:$")
UI_MODELS = {"LCD": ["HL-L2464DW", "DCP-L2605DW", "DCP-L2640DW", "MFC-L2805DW"], "터치스크린": ["MFC-L2885DW"]}


def _assign_groups(lines: list[dict], carry: dict | None):
    """잉크젯 단계 안의 모델별 상자('DCP-T530DW / … ' 머리줄 + 들여 쓴 절차)를 나눈다.
    상자는 다음 머리줄, ▼, 큰 글자 줄, 머리줄보다 왼쪽으로 나온 줄(공통 문장)에서 끝난다.
    머리줄 바로 아래가 상자 왼쪽 끝에서 시작하면 '참고' 한 문장짜리 상자라 문장이 끝나면 닫는다.
    반환: [(그룹 번호 또는 None, 줄)], 그룹 목록, 다음 쪽으로 이어지는 열린 그룹."""
    groups: list[dict] = []
    cur = None
    if carry:
        cur = dict(carry, id=0, hx=None, n=0)  # 다음 쪽은 단 위치가 달라 첫 줄 위치를 기준으로 다시 잡는다
        groups.append(cur)
    tagged: list[tuple[int | None, str]] = []
    i, prev_top = 0, 0.0
    while i < len(lines):
        ln = lines[i]
        if i > 0 and lines[i - 1]["kind"] == "line":
            prev_top = lines[i - 1]["top"]
        if ln["kind"] == "break":
            cur = None
            i += 1
            continue
        if GROUP_LINE.match(ln["text"]):
            head, j = [ln["text"]], i + 1
            while j < len(lines) and lines[j]["kind"] == "line" and GROUP_LINE.match(lines[j]["text"]):
                head.append(lines[j]["text"])
                j += 1
            cur = {"id": len(groups), "codes": MODEL_RE.findall(" ".join(head)), "hx": ln["x0"], "n": 0, "note": False}
            groups.append(cur)
            tagged += [(cur["id"], h) for h in head]
            i = j
            continue
        ui = UI_LINE.match(ln["text"])
        if ui:
            cur = {"id": len(groups), "codes": UI_MODELS[ui.group(1)], "hx": ln["x0"], "n": 0, "note": False}
            groups.append(cur)
            tagged.append((cur["id"], ln["text"]))
            i += 1
            continue
        if cur is not None and cur["hx"] is None:
            cur["hx"] = ln["x0"]
        if cur is not None:
            # 큰 글자, 또는 오른쪽 다른 단으로 넘어감 (위로 올라간 줄 — 아이콘 때문에 같은 줄이 갈라진 경우와 구별)
            if ln["size"] >= 13.5 or (ln["x0"] > cur["hx"] + 100 and ln["top"] < prev_top - 5):
                cur = None
            elif ln["x0"] < cur["hx"] - 10:
                if cur["n"] == 0:
                    cur["note"] = True
                elif not cur["note"]:
                    cur = None
        if cur is not None:
            tagged.append((cur["id"], ln["text"]))
            cur["n"] += 1
            if cur["note"] and re.search(r"[다오]\s?\.$", ln["text"]):
                cur = None
        else:
            tagged.append((None, ln["text"]))
        i += 1
    return tagged, groups, (cur if cur is not None and not cur["note"] else None)

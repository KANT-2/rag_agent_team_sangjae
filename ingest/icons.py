"""버튼·아이콘 이름 복원 (v4.7).

PDF에서 홈·전원·취소 같은 버튼은 글자가 아니라 도형(사각형+곡선)이나 그림이라 텍스트로 뽑으면
'7. 를 누릅니다.'처럼 이름이 빠진다. 이름 빠진 '을/를' 바로 왼쪽의 도형 묶음을 서명으로 만들어
`ingest/icons.json` 사전(서명 → 설명서가 쓰는 이름)에서 찾고, 그 자리에 '[홈]'을 넣는다.
원문을 되살리는 것이라 특정 문항 답을 넣는 것이 아니다. 사전에 없는 서명은 그대로 둔다.
"""

from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

ICONS_PATH = Path(__file__).with_name("icons.json")
PARTICLES = {"을", "를", "가"}  # 가: 잉크젯 p425 "홈 화면에 [저소음 모드]가 나타납니다" (v4.13.3)
# v5 전수 검수: 그림 바로 뒤 글자가 조사·낱말 첫 글자인 자리 — '[≡]부터/에서 탐색'(웹 관리 46쪽),
# '[Windows] 키를 … [R] 키를'(16쪽), '잠금·경고 아이콘 [잠금]이', '0, # 및 [*]의', '[주소록]와', '[Wi-Fi] > [WLAN 복구]',
# '[Status Monitor] 아이콘을'. 사전에 있는 그림이 4pt 안에 붙어 있을 때만 이름을 넣으므로 일반 글자는 건드리지 않는다.
PARTICLES |= {"이", "의", "와", "에", "부", "키", ">", "아"}
SPACED = {"또", "키", ">", "아"}  # 이름 뒤에 띄어 쓰는 자리 ('[Windows] 키를', '[Wi-Fi] > [WLAN 복구]')
# '아이콘 또는 아이콘를'처럼 조사 대신 '또는'이 붙는 자리 (잉크젯 p20 '[<] 또는 [>]를', p21 '[*] 또는 #를', v4.13)
CONJUNCTION = ("또", "는")
KINDS = ("rect", "curve", "image", "line")


@lru_cache(maxsize=1)
def icon_names() -> dict[str, str]:
    return json.loads(ICONS_PATH.read_text(encoding="utf-8"))["icons"]


def _near(o: dict, x0: float, mid: float) -> bool:
    return abs((o["top"] + o["bottom"]) / 2 - mid) < 9 and o["bottom"] - o["top"] < 26


def icon_objects(page, ch: dict) -> list[tuple[str, dict]]:
    """조사 글자 ch 바로 왼쪽(4pt 안)에 붙은 도형과, 그 도형과 같은 묶음(왼쪽으로 이어진 것)."""
    x0, mid = ch["x0"], (ch["top"] + ch["bottom"]) / 2
    out = [(k, o) for k in KINDS for o in getattr(page, k + "s")
           if o["x1"] <= x0 + 0.8 and x0 - o["x1"] < 4 and o["x1"] - o["x0"] <= 41 and _near(o, x0, mid)]  # 41: 레이저 p544 AM/PM 그림 40pt (v4.13.3)
    if not out:
        return []
    left = min(o["x0"] for _, o in out)
    for k in KINDS:
        for o in getattr(page, k + "s"):
            if o["x0"] >= left - 0.5 and o["x1"] <= x0 + 0.8 and _near(o, x0, mid) and (k, o) not in out:
                out.append((k, o))
    return out


def wrapped_objects(page, ch: dict, before: list[dict]) -> list[tuple[str, dict]]:
    """줄 첫 글자인 조사의 그림이 윗줄 끝에 찍힌 경우 (v5 전수 검수): 레이저 472·499쪽 표 칸
    '… 누른 상태에서 [R]⏎키를 눌러'. 윗줄(같은 칸 안, ch보다 9~16pt 위)의 마지막 글자 오른쪽에 붙은 그림 묶음."""
    line = [c for c in before if 6 < ch["top"] - c["top"] < 18 and c["text"].strip() and c["x0"] < ch["x0"] + 300]
    if not line:
        return []
    top = max(c["top"] for c in line)
    line = [c for c in line if abs(c["top"] - top) < 2]
    last = max(line, key=lambda c: c["x1"])
    mid = (last["top"] + last["bottom"]) / 2
    return [(k, o) for k in KINDS for o in getattr(page, k + "s")
            if 0 <= o["x0"] - last["x1"] < 6 and o["x1"] - o["x0"] <= 41 and _near(o, o["x0"], mid)]


def signature(objs: list[tuple[str, dict]]) -> str:
    parts = []
    for k, o in objs:
        w, h = round(o["x1"] - o["x0"]), round(o["bottom"] - o["top"])
        if k == "image":
            try:
                parts.append("img:" + hashlib.sha1(o["stream"].get_data()).hexdigest()[:8])
            except Exception:
                parts.append(f"img:{w}x{h}")
        elif k == "curve":
            parts.append(f"cur:{w}x{h}:{len(o.get('pts', []))}")
        else:
            parts.append(f"{k}:{w}x{h}")
    return "|".join(sorted(parts))


def icon_marks(page) -> list[tuple[dict, str]]:
    """(조사 글자, 버튼 이름) 목록. 앞 글자가 같은 줄에 바로 붙어 있으면(낱말의 일부) 건너뛴다."""
    names = icon_names()
    chars = page.chars
    marks = []
    for i, ch in enumerate(chars):
        conj = ch["text"] == CONJUNCTION[0] and i + 1 < len(chars) and chars[i + 1]["text"] == CONJUNCTION[1]
        if ch["text"] not in PARTICLES and not conj:
            continue
        prev = chars[i - 1] if i else None
        if prev and abs(prev["top"] - ch["top"]) < 2 and ch["x0"] - prev["x1"] < 1.5 and prev["text"].strip():
            continue
        objs = icon_objects(page, ch)
        if not objs and (prev is None or prev["top"] < ch["top"] - 4):
            objs = wrapped_objects(page, ch, chars[:i])
        name = names.get(signature(objs)) if objs else None
        if name in ("<", ">"):
            name = _chevron(objs) or name
        if name:
            marks.append((ch, name))
    return marks


def _chevron(objs) -> str | None:
    """화면 화살표 '<'·'>'는 서명이 같다(꺾쇠 크기 동일). 꺾쇠 곡선의 세로 가운데 점이 왼쪽이면 '<', 오른쪽이면 '>'."""
    for kind, o in objs:
        pts = o.get("pts") or []
        if kind != "curve" or round(o["x1"] - o["x0"]) != 6 or len(pts) < 3:
            continue
        mid_y = (o["top"] + o["bottom"]) / 2
        tip = min(pts, key=lambda pt: abs(pt[1] - mid_y))
        return "<" if tip[0] - o["x0"] < (o["x1"] - o["x0"]) / 2 else ">"
    return None


# 설명서는 방향 버튼을 Brother 기호 글꼴(BSymbolFont)의 a·b·c·d 글자로 찍는다. 텍스트로 뽑으면
# '[WLAN을활성화하시겠습니까?]가 나타나면 c를 누릅니다'처럼 알파벳이 남아 답에도 'c를 눌러'로 나간다.
# 두 설명서 모두 그림과 대조 (잉크젯 p244, 레이저 p17): a=▲ b=▼ c=▶ d=◀.
# u는 '➤➤ 관련 정보' 표시로 chunking.normalize_for_search가 이미 '→'로 바꾸므로 건드리지 않는다.
SYMBOL_FONT = "BSymbolFont"
SYMBOL_BUTTONS = {"a": "▲", "b": "▼", "c": "▶", "d": "◀"}


GLYPHS_PATH = Path(__file__).with_name("glyphs.json")
_CID = re.compile(r"^\(cid:(\d+)\)$")


@lru_cache(maxsize=1)
def glyph_names() -> dict[str, str]:
    return json.loads(GLYPHS_PATH.read_text(encoding="utf-8"))["glyphs"]


def _glyph_key(fontname: str, cid: str) -> str:
    base = re.sub(r"^[A-Z]{6}\+", "", fontname)  # 부분 글꼴 접두어 'EQHLFW+' 제거
    return f"{base.split('-')[0]}:{cid}"


def fix_symbol_chars(page) -> int:
    """페이지 글자 중 기호 글꼴 a~d를 ▲▼▶◀로, 유니코드 없는 그림 속 글자 '(cid:N)'을 글리프 사전 값으로
    바꾼다 (제자리, 여러 번 불러도 같음). 바꾼 글자 수. 사전에 없는 '(cid:N)'은 그대로 둔다."""
    n = 0
    glyphs = None
    for c in page.chars:
        if SYMBOL_FONT in c.get("fontname", "") and c["text"] in SYMBOL_BUTTONS:
            c["text"] = SYMBOL_BUTTONS[c["text"]]
            n += 1
        elif c["text"].startswith("(cid:") and (m := _CID.match(c["text"])):
            glyphs = glyphs if glyphs is not None else glyph_names()
            value = glyphs.get(_glyph_key(c.get("fontname", ""), m.group(1)))
            if value is not None:
                c["text"] = value
                n += 1
    return n


def annotate_lines(lines: list[dict], marks: list[tuple[dict, str]]) -> list[str]:
    """extract_text_lines() 결과의 줄 글자에 '[이름]'을 조사 바로 앞에 넣는다."""
    out = []
    for ln in lines:
        text = ln["text"]
        hits = []
        for ch, name in marks:
            for j, c in enumerate(ln.get("chars", [])):
                if c["text"] == ch["text"] and abs(c["x0"] - ch["x0"]) < 0.1 and abs(c["top"] - ch["top"]) < 0.1:
                    nth = sum(1 for cc in ln["chars"][:j] if cc["text"] == c["text"])  # 줄에서 몇 번째 같은 조사
                    hits.append((nth, c["text"], name))
        for nth, part, name in sorted(hits, reverse=True):  # 뒤에서부터 넣어야 위치가 안 밀린다
            pos = -1
            for _ in range(nth + 1):
                pos = text.find(part, pos + 1)
            if pos >= 0:
                text = text[:pos] + f"[{name}]" + (" " if part in SPACED else "") + text[pos:]
        out.append(text)
    return out


def annotate_table(table, raw: list[list[str | None]], marks: list[tuple[dict, str]]) -> list[list[str | None]]:
    """표 칸 안 버튼 아이콘 이름 복원 (v4.13). annotate_lines는 본문 줄에만 적용돼, 오류 표의 '조치' 칸
    ('• [전원]을 길게 눌러 제품을 끄고', 레이저 448쪽)처럼 표 안의 아이콘은 이름이 빠진 채 남았다.
    조사 글자가 든 칸을 좌표로 찾고, 칸 글자에서 몇 번째 같은 조사인지 세어 그 앞에 '[이름]'을 넣는다."""
    rows = getattr(table, "rows", None)
    if not marks or not rows or len(rows) != len(raw):
        return raw
    out = [list(r) for r in raw]
    hits: dict[tuple[int, int], list[tuple[int, str, str]]] = {}
    for ch, name in marks:
        cx, cy = (ch["x0"] + ch["x1"]) / 2, (ch["top"] + ch["bottom"]) / 2
        for i, g in enumerate(rows):
            for j, box in enumerate(g.cells):
                if box and box[0] <= cx <= box[2] and box[1] <= cy <= box[3] and out[i][j]:
                    # 칸 안 글자 순서(줄 위→아래, 왼→오)에서 이 조사 앞에 같은 글자가 몇 개 있는지
                    same = [c for c in table.page.chars if c["text"] == ch["text"]
                            and box[0] <= (c["x0"] + c["x1"]) / 2 <= box[2] and box[1] <= (c["top"] + c["bottom"]) / 2 <= box[3]]
                    same.sort(key=lambda c: (round(c["top"]), c["x0"]))
                    nth = next((k for k, c in enumerate(same) if abs(c["x0"] - ch["x0"]) < 0.1 and abs(c["top"] - ch["top"]) < 0.1), None)
                    if nth is not None:
                        hits.setdefault((i, j), []).append((nth, ch["text"], name))
    for (i, j), items in hits.items():
        text = out[i][j]
        for nth, part, name in sorted(items, reverse=True):
            pos = -1
            for _ in range(nth + 1):
                pos = text.find(part, pos + 1)
            if pos >= 0:
                text = text[:pos] + f"[{name}]" + (" " if part in SPACED else "") + text[pos:]
        out[i][j] = text
    return out

"""버튼·아이콘 이름 복원 (v4.7).

PDF에서 홈·전원·취소 같은 버튼은 글자가 아니라 도형(사각형+곡선)이나 그림이라 텍스트로 뽑으면
'7. 를 누릅니다.'처럼 이름이 빠진다. 이름 빠진 '을/를' 바로 왼쪽의 도형 묶음을 서명으로 만들어
`ingest/icons.json` 사전(서명 → 설명서가 쓰는 이름)에서 찾고, 그 자리에 '[홈]'을 넣는다.
원문을 되살리는 것이라 특정 문항 답을 넣는 것이 아니다. 사전에 없는 서명은 그대로 둔다.
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

ICONS_PATH = Path(__file__).with_name("icons.json")
PARTICLES = {"을", "를"}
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
           if o["x1"] <= x0 + 0.8 and x0 - o["x1"] < 4 and o["x1"] - o["x0"] < 40 and _near(o, x0, mid)]
    if not out:
        return []
    left = min(o["x0"] for _, o in out)
    for k in KINDS:
        for o in getattr(page, k + "s"):
            if o["x0"] >= left - 0.5 and o["x1"] <= x0 + 0.8 and _near(o, x0, mid) and (k, o) not in out:
                out.append((k, o))
    return out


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
        if ch["text"] not in PARTICLES:
            continue
        prev = chars[i - 1] if i else None
        if prev and abs(prev["top"] - ch["top"]) < 2 and ch["x0"] - prev["x1"] < 1.5 and prev["text"].strip():
            continue
        objs = icon_objects(page, ch)
        name = names.get(signature(objs)) if objs else None
        if name:
            marks.append((ch, name))
    return marks


# 설명서는 방향 버튼을 Brother 기호 글꼴(BSymbolFont)의 a·b·c·d 글자로 찍는다. 텍스트로 뽑으면
# '[WLAN을활성화하시겠습니까?]가 나타나면 c를 누릅니다'처럼 알파벳이 남아 답에도 'c를 눌러'로 나간다.
# 두 설명서 모두 그림과 대조 (잉크젯 p244, 레이저 p17): a=▲ b=▼ c=▶ d=◀.
# u는 '➤➤ 관련 정보' 표시로 chunking.normalize_for_search가 이미 '→'로 바꾸므로 건드리지 않는다.
SYMBOL_FONT = "BSymbolFont"
SYMBOL_BUTTONS = {"a": "▲", "b": "▼", "c": "▶", "d": "◀"}


def fix_symbol_chars(page) -> int:
    """페이지 글자 중 기호 글꼴 a~d를 ▲▼▶◀로 바꾼다 (제자리, 여러 번 불러도 같음). 바꾼 글자 수."""
    n = 0
    for c in page.chars:
        if SYMBOL_FONT in c.get("fontname", "") and c["text"] in SYMBOL_BUTTONS:
            c["text"] = SYMBOL_BUTTONS[c["text"]]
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
                text = text[:pos] + f"[{name}]" + text[pos:]
        out.append(text)
    return out

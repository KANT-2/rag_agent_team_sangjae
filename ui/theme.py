"""대시보드 공통 모양: 다크 네이비 바탕, 청록·파랑 지표, 핑크 강조 (Geist 글꼴).

Streamlit 기본 위젯은 그대로 쓰고, 지표 칸·칩·단계 표처럼 반복되는 조각만 HTML로 그린다.
문자열은 모두 html.escape를 거친다 (답변·질문 원문에 <, & 가 섞여 있다).
"""
from __future__ import annotations

from html import escape

import streamlit as st

OK, PART, FAIL = "#67E8F9", "#7AA2F7", "#F472B6"
TEXT, SUB, MUTED, LINE = "#E6E9F5", "#9097B6", "#6B7194", "#20253A"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500&display=swap');
:root { --ok:#67E8F9; --part:#7AA2F7; --fail:#F472B6; --line:#20253A; --panel:rgba(17,20,33,0.82); }
.stApp { background:
  radial-gradient(900px 500px at 85% -10%, rgba(244,114,182,0.10), transparent 60%),
  radial-gradient(800px 500px at -10% 10%, rgba(103,232,249,0.08), transparent 60%), #0B0D17; color:#E6E9F5; }
html, body, .stApp, .stMarkdown, button, input, textarea, select { font-family: 'Geist', system-ui, sans-serif; }
code, .mono { font-family: 'Geist Mono', ui-monospace, monospace !important; }
[data-testid="stSidebar"] { background:#0E1120; border-right:1px solid #20253A; }
[data-testid="stHeader"] { background:transparent; }
h1, h2, h3 { letter-spacing:-0.02em; font-weight:600 !important; }
[data-testid="stExpander"] details { border:1px solid #20253A; border-radius:10px; background:rgba(17,20,33,0.82); }
[data-testid="stExpander"] summary:hover { color:#E6E9F5; }
.stButton button[kind="primary"] { background:linear-gradient(90deg,#F472B6,#A78BFA); color:#0B0D17; border:0; font-weight:600; }
.stTabs [aria-selected="true"] { color:#E6E9F5 !important; }
.stTabs [data-baseweb="tab-highlight"] { background:#F472B6 !important; }
.tiles { display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); border:1px solid #20253A;
  border-radius:10px; overflow:hidden; background:rgba(17,20,33,0.82); margin:4px 0 14px; }
.tile { padding:14px 16px; display:flex; flex-direction:column; gap:7px; border-right:1px solid #20253A;
  border-bottom:1px solid #20253A; margin:0 -1px -1px 0; min-width:0; }
.tile .k { font-size:12px; color:#9097B6; }
.tile .v { font-family:'Geist Mono',monospace; font-size:21px; font-weight:500; letter-spacing:-0.02em;
  text-shadow:0 0 18px rgba(122,162,247,0.25); }
.tile .d { font-family:'Geist Mono',monospace; font-size:12px; }
.bar { height:3px; border-radius:99px; background:#20253A; overflow:hidden; }
.bar > span { display:block; height:100%; }
.chips { display:flex; flex-wrap:wrap; gap:6px; margin:2px 0 8px; }
.chip { font-family:'Geist Mono',monospace; font-size:12px; padding:2px 8px; border:1px solid #2B314A;
  border-radius:6px; color:#C9CEE3; }
.chip.cyan { border-color:#1F3A44; color:#67E8F9; background:rgba(103,232,249,0.06); }
.chip.pink { border-color:#3A2440; color:#F472B6; background:rgba(244,114,182,0.06); }
.raw { padding:12px 14px; max-height:260px; overflow-y:auto; border:1px solid #20253A; border-radius:8px;
  background:#0B0D17; line-height:1.7; white-space:pre-wrap; font-size:14px; color:#E6E9F5; }
.stages { border:1px solid #20253A; border-radius:8px; overflow:hidden; background:#0B0D17; }
.stage { display:grid; grid-template-columns:120px minmax(0,1fr) 90px; gap:12px; align-items:center;
  padding:7px 12px; border-bottom:1px solid #20253A; font-family:'Geist Mono',monospace; font-size:12px; }
.stage:last-child { border-bottom:0; }
.stage .n { color:#67E8F9; } .stage .t { color:#9097B6; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.stage .ms { color:#C9CEE3; text-align:right; }
.muted { color:#6B7194; font-size:12px; }
.hit { color:#67E8F9; }
</style>
"""


def apply(title: str) -> None:
    st.set_page_config(page_title=f"{title} · Brother RAG Agent", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)


def bar_color(pct: float | None) -> str:
    if pct is None:
        return LINE
    return OK if pct >= 90 else PART if pct >= 75 else FAIL


def tiles(items: list[dict]) -> None:
    """items: {label, value, pct(0~100 막대), delta, good(True/False/None)}"""
    cells = []
    for t in items:
        color = MUTED if t.get("good") is None else (OK if t["good"] else FAIL)
        pct = t.get("pct")
        cells.append(
            f'<div class="tile"><span class="k">{escape(t["label"])}</span>'
            f'<span class="v">{escape(str(t["value"]))}</span>'
            f'<div class="bar"><span style="width:{max(0, min(100, pct or 0)):.1f}%;background:{bar_color(pct)}"></span></div>'
            f'<span class="d" style="color:{color}">{escape(t.get("delta") or "")}</span></div>')
    st.markdown(f'<div class="tiles">{"".join(cells)}</div>', unsafe_allow_html=True)


def chips(values: list[str], kind: str = "") -> None:
    if values:
        st.markdown('<div class="chips">' + "".join(f'<span class="chip {kind}">{escape(str(v))}</span>'
                                                    for v in values) + "</div>", unsafe_allow_html=True)


def raw(text: str) -> None:
    st.markdown(f'<div class="raw">{escape(text or "(빈 답변)")}</div>', unsafe_allow_html=True)


def stages(rows: list[dict]) -> None:
    """rows: {name, detail, ms}"""
    if not rows:
        st.markdown('<span class="muted">단계 기록이 없어요.</span>', unsafe_allow_html=True)
        return
    body = "".join(f'<div class="stage"><span class="n">{escape(r["name"])}</span>'
                   f'<span class="t" title="{escape(r["detail"])}">{escape(r["detail"])}</span>'
                   f'<span class="ms">{escape(r["ms"])}</span></div>' for r in rows)
    st.markdown(f'<div class="stages">{body}</div>', unsafe_allow_html=True)


def muted(text: str) -> None:
    st.markdown(f'<span class="muted">{escape(text)}</span>', unsafe_allow_html=True)


KIND_COLOR = {"ok": OK, "part": PART, "fail": FAIL}
KIND_LABEL = {"ok": "정확", "part": "부분", "fail": "오답 · 오거부"}


def panel(rows: list[tuple[str, str]]) -> None:
    """오른쪽 구성 패널: (항목, 값) 줄."""
    body = "".join(f'<div style="display:flex;justify-content:space-between;gap:12px;padding:8px 14px;'
                   f'border-bottom:1px solid {LINE};font-size:13px"><span style="color:{SUB};white-space:nowrap">{escape(k)}</span>'
                   f'<span style="font-family:\'Geist Mono\',monospace;color:{TEXT};text-align:right">{escape(v)}</span></div>'
                   for k, v in rows)
    st.markdown(f'<div style="border:1px solid {LINE};border-radius:10px;overflow:hidden;'
                f'background:rgba(17,20,33,0.82)">{body}</div>', unsafe_allow_html=True)


def distribution(counts: dict[str, int]) -> None:
    """판정 분포: 색 막대 + 범례 (ok · part · fail)."""
    total = sum(counts.values()) or 1
    bar = "".join(f'<span style="flex:{n};background:{KIND_COLOR[k]}"></span>' for k, n in counts.items() if n)
    legend = "".join(f'<div style="display:flex;justify-content:space-between;font-size:13px;padding:3px 0">'
                     f'<span><span style="color:{KIND_COLOR[k]}">●</span> {KIND_LABEL[k]}</span>'
                     f'<span style="font-family:\'Geist Mono\',monospace">{n}</span></div>' for k, n in counts.items())
    st.markdown(f'<div style="display:flex;gap:2px;height:5px;border-radius:99px;overflow:hidden;margin:6px 0 10px;'
                f'background:{LINE}" title="{total}문항">{bar}</div>{legend}', unsafe_allow_html=True)

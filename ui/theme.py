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
:root { --ok:#67E8F9; --part:#7AA2F7; --fail:#F472B6; --line:#20253A; --panel:rgba(17,20,33,0.82);
  /* 글자 크기 단계 (의미별): 섹션 제목 > 본문 > 보조 설명 > 표 머리·칩 > 아주 작은 표시 */
  --fs-sec:18px; --fs-body:14px; --fs-meta:13px; --fs-cap:12.5px; --fs-tiny:12px; }
.stApp { background:
  radial-gradient(900px 500px at 85% -10%, rgba(244,114,182,0.10), transparent 60%),
  radial-gradient(800px 500px at -10% 10%, rgba(103,232,249,0.08), transparent 60%), #0B0D17; color:#E6E9F5; }
html, body, .stApp, .stMarkdown, button, input, textarea, select { font-family: 'Geist', system-ui, sans-serif; }
code, .mono { font-family: 'Geist Mono', ui-monospace, monospace !important; }
[data-testid="stSidebar"] { background:#0E1120; border-right:1px solid #20253A; }
[data-testid="stHeader"] { background:rgba(11,13,23,0.92); backdrop-filter:blur(6px); border-bottom:1px solid #1A1E30; }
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
.tile .k { font-size:var(--fs-cap); color:#9097B6; }
.tile .v { font-family:'Geist Mono',monospace; font-size:21px; font-weight:500; letter-spacing:-0.02em;
  text-shadow:0 0 18px rgba(122,162,247,0.25); }
.tile .d { font-family:'Geist Mono',monospace; font-size:12px; }
.bar { height:3px; border-radius:99px; background:#20253A; overflow:hidden; }
.bar > span { display:block; height:100%; }
.chips { display:flex; flex-wrap:wrap; gap:6px; margin:2px 0 8px; }
.chip { font-family:'Geist Mono',monospace; font-size:var(--fs-tiny); padding:2px 8px; border:1px solid #2B314A;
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
.muted { color:#8087A8; font-size:var(--fs-meta); }
.hit { color:#67E8F9; }
/* ── 시안 레이아웃 (표·카드·탭) ── */
.block-container { padding-top:3.2rem; max-width:1240px; }
.sub { color:#9097B6; font-size:var(--fs-body); margin:-6px 0 14px; }
.sub b { color:#E6E9F5; font-family:'Geist Mono',monospace; font-weight:500; }
.sub .up { color:#67E8F9; font-family:'Geist Mono',monospace; }
.sub .down { color:#F472B6; font-family:'Geist Mono',monospace; }
.right { display:flex; justify-content:flex-end; align-items:center; gap:8px; flex-wrap:wrap; }
.right .chips { margin:0; }
.sec { display:flex; align-items:baseline; gap:10px; margin:26px 0 12px; flex-wrap:wrap; }
.sec h4 { margin:0; padding:0; font-size:var(--fs-sec); font-weight:600; }
.sec .muted { font-size:var(--fs-meta); }
.tbl { border:1px solid #20253A; border-radius:10px; overflow:hidden; background:rgba(17,20,33,0.82); margin:0 0 10px; }
.tbl .th, .tbl summary, .tbl .tr0 { display:grid; grid-template-columns:var(--cols); gap:14px; align-items:center;
  padding:12px 16px; font-size:var(--fs-body); }
.tbl .th { color:#8087A8; font-size:var(--fs-cap); border-bottom:1px solid #20253A; padding:9px 16px; }
.tbl details, .tbl .tr0 { border-bottom:1px solid #20253A; }
.tbl details:last-child, .tbl .tr0:last-child { border-bottom:0; }
.tbl summary { cursor:pointer; list-style:none; }
.tbl summary::-webkit-details-marker { display:none; }
.tbl summary:hover, .tbl details[open] > summary { background:rgba(255,255,255,0.025); }
.tbl .c { min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.tbl .q { color:#E6E9F5; font-weight:500; }
.tbl .m { font-family:'Geist Mono',monospace; font-size:var(--fs-cap); color:#9097B6; }
.tbl .r { text-align:right; }
.tbl .num { font-family:'Geist Mono',monospace; font-size:13px; color:#E6E9F5; }
.tbl .tb { padding:4px 16px 16px; background:rgba(255,255,255,0.025); white-space:normal; }
.tbl .tb .lbl { color:#8087A8; font-size:var(--fs-cap); margin:10px 0 6px; display:flex; justify-content:space-between; }
.grid2 { display:grid; grid-template-columns:minmax(0,3fr) minmax(0,2fr); gap:18px; }
.grid2e { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:24px; }
.dot { font-size:10px; margin-right:6px; vertical-align:1px; }
.list { border:1px solid #20253A; border-radius:8px; background:#0B0D17; overflow:hidden; }
.list > div { display:grid; grid-template-columns:28px minmax(0,1fr) auto; gap:8px; padding:6px 12px;
  border-bottom:1px solid #20253A; font-family:'Geist Mono',monospace; font-size:var(--fs-tiny); color:#C9CEE3; }
.list > div:last-child { border-bottom:0; }
.list .n { color:#6B7194; } .list .gold { color:#67E8F9; }
.note { color:#E6E9F5; font-size:var(--fs-body); line-height:1.6; }
.kv { display:grid; grid-template-columns:minmax(0,1fr) 70px 70px; gap:8px; font-size:var(--fs-meta); padding:3px 0; }
.kv .num { font-family:'Geist Mono',monospace; text-align:right; }
.chg { display:grid; grid-template-columns:100px minmax(0,1fr) 70px; gap:10px; font-size:var(--fs-meta); padding:4px 0; }
.chg .id { font-family:'Geist Mono',monospace; color:#9097B6; }
.chg .s { text-align:right; font-size:var(--fs-cap); }
a.linkbtn { display:inline-block; margin-top:10px; padding:4px 10px; border:1px solid #3A2440; border-radius:6px;
  color:#F472B6 !important; text-decoration:none; font-size:var(--fs-meta); }
.sbar { display:flex; flex-direction:column; gap:6px; padding-right:24px; }
.more { margin-top:12px; border-top:1px dashed #20253A; padding-top:8px; }
.more summary { color:#9097B6; font-size:var(--fs-meta); cursor:pointer; padding:4px 0; display:block; }
.more pre, .rtabs pre { max-height:300px; overflow:auto; font-size:11.5px; background:#0B0D17; border:1px solid #20253A;
  border-radius:8px; padding:10px; color:#C9CEE3; white-space:pre-wrap; }
/* 결과 행 안의 탭 (CSS 라디오 탭, 새로 고침 없음: label이 input을 감싸고 :has로 고른다) */
.rtabs > label { display:inline-block; padding:4px 12px; margin:10px 2px 6px 0; border:1px solid #20253A;
  border-radius:6px; font-size:var(--fs-meta); color:#9097B6; cursor:pointer; }
.rtabs > label input { display:none; }
.rtabs > label:has(input:checked) { color:#E6E9F5; background:#1A1F33; border-color:#2B314A; }
.rtabs > .pane { display:none; }
.rtabs:has(> label:nth-of-type(1) input:checked) > .pane:nth-of-type(1),
.rtabs:has(> label:nth-of-type(2) input:checked) > .pane:nth-of-type(2),
.rtabs:has(> label:nth-of-type(3) input:checked) > .pane:nth-of-type(3) { display:block; }
/* 섹션 전체 접기 (실행 기록) */
.fold > summary { list-style:none; cursor:pointer; display:flex; justify-content:space-between; align-items:flex-end; }
.fold > summary::-webkit-details-marker { display:none; }
.fold .fr { display:flex; align-items:center; gap:10px; margin-bottom:10px; }
.fold .tg { font-size:var(--fs-cap); color:#C9CEE3; border:1px solid #2B314A; border-radius:6px; padding:2px 9px; }
.fold .tg .x { display:none; }
.fold:not([open]) .tg .o { display:none; }
.fold:not([open]) .tg .x { display:inline; }
/* 세트 카드: 체크하면 청록 테두리 */
[class*="st-key-card-"] { position:relative; height:auto; min-height:112px; gap:0 !important; overflow:hidden;
  padding:14px 14px 18px !important; margin-bottom:8px; }
[class*="st-key-card-"]:has(input:checked) { border-color:#2E7F8C !important; background:rgba(103,232,249,0.05); }
[class*="st-key-card-"] [data-testid="stElementContainer"]:has([data-testid="stCheckbox"]) {
  position:absolute; top:10px; right:6px; width:auto !important; z-index:2; }
[class*="st-key-card-"] .stMarkdown p, [class*="st-key-card-"] .stMarkdown { margin:0; }
.card { line-height:1.3; }
.card .s { display:flex; align-items:center; gap:6px; padding-right:24px; white-space:nowrap;
  font-family:'Geist Mono',monospace; font-size:var(--fs-tiny); color:#8087A8; }
.card .s .id { overflow:hidden; text-overflow:ellipsis; min-width:0; }
.card .badge { flex:none; padding:0 5px; border:1px solid #3A2440; border-radius:4px; color:#F472B6;
  font-family:'Geist',sans-serif; font-size:11.5px; }
.card .t { font-weight:600; font-size:15px; margin:8px 0 6px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.card .n { display:flex; align-items:baseline; }
.card .n b { font-family:'Geist Mono',monospace; font-size:19px; font-weight:500; letter-spacing:-0.02em; }
.card .n .u { font-size:var(--fs-meta); color:#9097B6; margin-left:3px; }
.st-key-ctrlbar { padding:14px 18px 16px !important; }
.st-key-ctrlbar .lab { color:#C9CEE3; font-size:var(--fs-meta); font-weight:600; letter-spacing:0.02em; margin:0 0 6px; }
.st-key-ctrlbar .lab span { color:#8087A8; font-weight:400; margin-left:6px; }
.st-key-ctrlbar .est { color:#C9CEE3; font-size:var(--fs-body); line-height:1.5; }
.st-key-ctrlbar .est b { font-family:'Geist Mono',monospace; font-weight:500; color:#E6E9F5; }
.st-key-ctrlbar .est .muted { display:block; font-size:var(--fs-cap); }
.st-key-ctrlbar [data-testid="stButtonGroup"] button p { font-size:var(--fs-body); }
/* 질문 원문: 질문 칸은 줄바꿈 (자르지 않음) */
.tbl.wrap .c { white-space:normal; overflow:visible; }
.tbl.wrap .tr0 { align-items:start; line-height:1.55; }
.tbl .tbl { margin:8px 0 2px; background:#0B0D17; }
/* 회차 탭: 밑줄 탭 */
.st-key-roundtab [role="radiogroup"] { gap:0; border-bottom:1px solid #20253A; }
.st-key-roundtab [role="radiogroup"] label { padding:10px 16px; margin:0; border-bottom:2px solid transparent; }
.st-key-roundtab [role="radiogroup"] label > div > div:first-child { display:none; }
/* 위쪽 메뉴: 로고 왼쪽, 메뉴 오른쪽 (시안) */
[data-testid="stTopNav"] { justify-content:flex-end; padding-right:12px; }
[data-testid="stAppDeployButton"] { display:none; }
[data-testid="stTopNavLink"] p { font-size:13.5px; }
.st-key-roundtab [role="radiogroup"] label:has(input:checked) { border-bottom-color:#F472B6; }
.st-key-roundtab [role="radiogroup"] label:has(input:checked) p { color:#E6E9F5; font-weight:600; }
.st-key-roundtab [role="radiogroup"] p { color:#9097B6; font-family:'Geist Mono',monospace; font-size:13px; }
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


# ── 시안 레이아웃용 HTML 조각 (st.markdown 한 번에 그린다) ──────────────────
def html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def sec(title: str, note: str = "") -> str:
    return f'<div class="sec"><h4>{escape(title)}</h4><span class="muted">{escape(note)}</span></div>'


def kind_dot(kind: str | None, label: str) -> str:
    color = KIND_COLOR.get(kind or "", MUTED)
    mark = "○" if kind == "fail" else "●"
    return f'<span class="dot" style="color:{color}">{mark}</span>{escape(label)}'


def bar_html(pct: float | None, color: str | None = None) -> str:
    return (f'<div class="bar"><span style="width:{max(0, min(100, pct or 0)):.1f}%;'
            f'background:{color or bar_color(pct)}"></span></div>')


def table(cols: str, head: list[str], rows: list[dict], right: frozenset = frozenset(), cls: str = "") -> str:
    """접히는 표 HTML. rows: {cells: [html], body: html | None, open}. cols는 grid-template-columns. cls="wrap"이면 칸 글자를 자르지 않는다."""
    def cells(cs):
        return "".join(f'<div class="c{" r" if i in right else ""}">{c}</div>' for i, c in enumerate(cs))
    out = [f'<div class="tbl {cls}" style="--cols:{cols}"><div class="th">'
           + "".join(f'<div class="c{" r" if i in right else ""}">{escape(h)}</div>' for i, h in enumerate(head))
           + "</div>"]
    for r in rows:
        if r.get("body"):
            out.append(f'<details{" open" if r.get("open") else ""}><summary>{cells(r["cells"])}</summary>'
                       f'<div class="tb">{r["body"]}</div></details>')
        else:
            out.append(f'<div class="tr0">{cells(r["cells"])}</div>')
    return "".join(out) + "</div>"


def tabs(uid: str, panes: list[tuple[str, str]]) -> str:
    """새로 고침 없이 바뀌는 CSS 탭 (결과 행 안: 답변 · 실행 로그 · 원본 JSON)."""
    labels = "".join(f'<label><input type="radio" name="{uid}"{" checked" if i == 0 else ""}>{escape(t)}</label>'
                     for i, (t, _) in enumerate(panes))
    bodies = "".join(f'<div class="pane">{b}</div>' for _, b in panes)
    return f'<div class="rtabs">{labels}{bodies}</div>'


def chips_html(values: list[str], kind: str = "") -> str:
    return ('<div class="chips">' + "".join(f'<span class="chip {kind}">{escape(str(v))}</span>' for v in values)
            + "</div>") if values else ""


def raw_html(text: str) -> str:
    return f'<div class="raw">{escape(text or "(빈 답변)")}</div>'


def stages_html(rows: list[dict]) -> str:
    if not rows:
        return '<span class="muted">단계 기록이 없어요.</span>'
    return '<div class="stages">' + "".join(
        f'<div class="stage"><span class="n">{escape(r["name"])}</span>'
        f'<span class="t" title="{escape(r["detail"])}">{escape(r["detail"])}</span>'
        f'<span class="ms">{escape(r["ms"])}</span></div>' for r in rows) + "</div>"


def tiles_html(items: list[dict]) -> str:
    cells = []
    for t in items:
        color = MUTED if t.get("good") is None else (OK if t["good"] else FAIL)
        cells.append(f'<div class="tile"><span class="k">{escape(t["label"])}</span>'
                     f'<span class="v">{escape(str(t["value"]))}</span>{bar_html(t.get("pct"), t.get("color"))}'
                     f'<span class="d" style="color:{color}">{escape(t.get("delta") or "")}</span></div>')
    return f'<div class="tiles">{"".join(cells)}</div>'


def pre_json(obj) -> str:
    import json
    return f'<pre>{escape(json.dumps(obj, ensure_ascii=False, indent=2))}</pre>'


def fold(title: str, note: str, right: str, inner: str, open: bool = True) -> str:
    """섹션 전체 접기: 제목 줄 오른쪽 '접기 ▴ / 펼치기 ▾'를 누르면 안쪽(표)이 접힌다. 새로 고침 없음."""
    return (f'<details class="fold"{" open" if open else ""}><summary><div class="sec"><h4>{escape(title)}</h4>'
            f'<span class="muted">{escape(note)}</span></div><span class="fr"><span class="muted">{escape(right)}</span>'
            '<span class="tg"><span class="o">접기 ▴</span><span class="x">펼치기 ▾</span></span></span></summary>'
            f'{inner}</details>')

"""공식 제출 회차별 보기: 포털 지표 + 문항별 질문·답변 원문·인용·검색 로그 + 팀 PDF 검토 판정.

회차 데이터는 ui/data.py가 준다 (지금은 experiments/*/submission-*/round.json + runs/official-*.jsonl).
새 회차 폴더가 생기면 새로고침만으로 탭이 늘어난다. 표는 HTML <details>라 펼쳐도 새로 고침이 없다.
"""
from __future__ import annotations

import sys
from html import escape
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ui import dash, data, theme  # noqa: E402

theme.apply("공식 제출")
SEARCH = {"hybrid": "bm25 + vector + rrf", "vector": "vector", "rerank": "bm25 + vector + rrf + 재정렬"}

rounds = data.list_rounds()
if not rounds:
    st.title("공식 제출")
    st.info("공식 제출 회차가 없어요. experiments/<날짜>/submission-<번호>/round.json을 넣으면 여기에 나타나요.")
    st.stop()

short = lambda r: r["label"].split("· ")[-1]  # 'Day 2 · 2차 #39' → '2차 #39'
comp = lambda r: r["metrics"].get("Composite")
labels = [r["label"] for r in rounds]
if st.session_state.get("roundtab") not in labels:
    st.session_state["roundtab"] = labels[-1]

head = st.container()  # 제목·요약 줄은 고른 회차를 알아야 해서 탭 아래에서 채운다
pick = st.radio("회차", labels, key="roundtab", horizontal=True, label_visibility="collapsed",
                format_func=lambda l: (lambda r: f"{short(r)}   {comp(r):.2f}   {r['chunks'].split(' ·')[0]}"
                                       if comp(r) is not None else f"{short(r)}   {r['chunks'].split(' ·')[0]}")(
                    rounds[labels.index(l)]))
i = labels.index(pick)
cur, prev = rounds[i], rounds[i - 1] if i > 0 else None
items = data.round_items(cur["id"]) if cur["has_items"] else []
audited = [it for it in items if it.get("audit")]
n_abst = sum(it["abstained"] for it in items)

with head:
    st.title("공식 제출")
    left, right = st.columns([3, 2])
    bits = [f"{escape(short(cur))}"]
    if comp(cur) is not None:
        d = comp(cur) - comp(prev) if prev and comp(prev) is not None else None
        bits.append(f"종합 <b>{comp(cur):.2f}</b>" + (f' <span class="{"up" if d >= 0 else "down"}">'
                                                     f'{d:+.2f}</span>' if d is not None else ""))
    if items:
        bits += [f"일반 답변 {len(items) - n_abst}", f"거부 {n_abst}"]
    if audited:
        bits.append(f"손실 후보 {sum(it['audit']['kind'] != 'ok' for it in audited)}")
    left.markdown(f'<div class="sub">{" · ".join(bits)}</div>', unsafe_allow_html=True)
    right.markdown('<div class="right">' + theme.chips_html([f"{cur['commit']}"], "pink")
                   + theme.chips_html([f"청크 {cur['chunks']}"], "cyan")
                   + f'<span class="muted">{escape(cur["date"][5:].replace("-", "/"))}</span></div>',
                   unsafe_allow_html=True)

theme.html(theme.tiles_html(dash.metric_tiles(cur["metrics"], prev and prev["metrics"], since="이전 대비" if prev else "")))
if cur["note"]:
    theme.muted(cur["note"])
if not items:
    st.info("이 회차는 응답 원문 로그가 없어요. 포털 지표만 보여 줘요.")
    st.stop()


def cites(evidence: list[dict]) -> str:
    """인용을 문서별로 묶어 '잉크젯 47·459'."""
    by: dict[str, list[str]] = {}
    for e in evidence:
        by.setdefault(dash.DOC_SHORT.get(e.get("document_id"), e.get("document_id")), []).append(str(e.get("pdf_page")))
    return " · ".join(f"{d} {'·'.join(dict.fromkeys(p))}" for d, p in by.items()) or "—"


def body(it: dict) -> str:
    rev = it.get("audit") or {}
    gold = rev.get("gold") or []
    cited = {(e.get("document_id"), e.get("pdf_page")) for e in it["evidence"]}
    gold_pages = {(g["document_id"], g["pdf_page"]) for g in gold}
    top = "".join(
        f'<div><span class="n">{n}</span><span class="{"gold" if dash.chunk_page(c) in gold_pages else ""}">'
        f'{escape(c)}</span><span>{"★" if dash.chunk_page(c) in gold_pages else ""}'
        f'{" ✓" if dash.chunk_page(c) in cited else ""}</span></div>'
        for n, c in enumerate(it["retrieved"][:5], 1)) or '<div><span></span><span>검색 결과 없음</span><span></span></div>'
    right = f'<div class="lbl"><span>검색 상위 5 · 정답 쪽 ★ · 인용 ✓</span></div><div class="list">{top}</div>'
    if rev:
        ranks = dash.gold_ranks(it["stages"], gold)
        right += (f'<div class="lbl"><span>PDF 대조 · {escape(rev["verdict"])}</span></div>'
                  f'<div class="note">{escape(rev.get("note") or "-")}</div>'
                  + (theme.chips_html(dash.evidence_labels(gold), "cyan") if gold else "")
                  + (f'<div class="muted mono">{escape(ranks)}</div>' if ranks else ""))
    left = (f'<div class="lbl"><span>답변 원문 · 제출 그대로</span><span>{len(it["answer"]):,}자</span></div>'
            + theme.raw_html(it["answer"])
            + '<div class="lbl"><span>인용 근거</span></div>'
            + theme.chips_html(dash.evidence_labels(it["evidence"]) or ["인용 없음"])
            + theme.chips_html([f"서버 {it['latency_ms'] / 1000:.1f}초" if it["latency_ms"] else "지연 -",
                                f"토큰 {it['tokens']:,}" if it["tokens"] else "토큰 -",
                                "모델 " + (", ".join(it["products"]) or "인식 못 함")]
                               + ([f"재작성 {it['rewrite']}"] if it.get("rewrite") else [])))
    more = (f'<details class="more"><summary>실행 로그 · 단계별 상위 후보 (정답 쪽 ✓)</summary>'
            f'{theme.stages_html(dash.stage_rows(it["stages"], gold or None))}</details>'
            f'<details class="more"><summary>원본 JSON</summary>'
            f'{theme.pre_json({k: v for k, v in it.items() if k != "stages"})}</details>')
    return f'<div class="grid2"><div>{left}</div><div>{right}</div></div>{more}'


main, side = st.columns([5, 2], gap="large")
with main:
    h, f = st.columns([3, 2])
    h.markdown(theme.sec("문항별 결과", "번호는 서버 수신 순번" + (" · 판정은 팀 PDF 검토" if audited else "")),
               unsafe_allow_html=True)
    views = ["전체", "틀린 것", "거부"] if audited else ["전체", "거부", "답변"]
    with f:
        st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
        flt = st.segmented_control("보기", views, default="전체", label_visibility="collapsed") or "전체"
    rows = []
    for it in items:
        rev = it.get("audit") or {}
        if (flt == "거부" and not it["abstained"]) or (flt == "답변" and it["abstained"]):
            continue
        if flt == "틀린 것" and rev.get("kind", "ok") == "ok":
            continue
        label = rev["verdict"].split(" · ")[0] if rev else ("거부" if it["abstained"] else "답변")
        rows.append({"cells": [f'<span class="m">{it["seq"]:02d}</span>', f'<span class="q">{escape(it["question"])}</span>',
                               theme.kind_dot(rev.get("kind"), label), f'<span class="m">{escape(cites(it["evidence"]))}</span>',
                               f'<span class="m">{it["latency_ms"] / 1000:.1f}s</span>' if it["latency_ms"] else "-"],
                     "body": body(it)})
    theme.html(theme.table("44px minmax(0,1fr) 110px 130px 52px", ["#", "질문", "판정", "인용", "지연"], rows,
                           right=frozenset({4})) if rows else '<div class="muted">해당하는 문항이 없어요.</div>')
    theme.muted(f"{len(items)}문항 · 행을 누르면 답변 원문·검색 상위 5·PDF 대조가 펼쳐져요."
                + ("" if audited else " 정답 여부는 포털이 문항별로 공개하지 않아요."))

with side:
    cfg = next((it["config"] for it in items if it.get("config")), {})
    st.markdown(theme.sec("구성"), unsafe_allow_html=True)
    theme.panel([("청크", cur["chunks"]), ("검색", SEARCH.get(cfg.get("mode"), cfg.get("mode") or "-")),
                 ("생성", cfg.get("model") or "-"), ("임베딩", cfg.get("embedding_model") or "-"),
                 ("토큰", f"{cur['metrics'].get('tokens'):,}" if cur["metrics"].get("tokens") else "-")])
    if audited:
        st.markdown(theme.sec("판정 분포", f"팀 PDF 검토 {len(audited)}문항"), unsafe_allow_html=True)
        theme.distribution(dash.verdict_counts([it["audit"]["kind"] for it in audited]))
    theme.muted("새 회차는 experiments/<날짜>/submission-<번호>/에 round.json과 runs/official-*.jsonl, "
                "검토 파일을 넣으면 자동으로 추가돼요.")

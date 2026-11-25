"""공식 제출 회차별 보기: 포털 지표 + 문항별 질문·답변 원문·인용·검색 로그.

회차 데이터는 ui/data.py가 준다 (지금은 experiments/*/submission-*/round.json + runs/official-*.jsonl).
새 회차 폴더가 생기면 새로고침만으로 탭이 늘어난다.
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ui import dash, data, theme  # noqa: E402

theme.apply("공식 제출")
st.title("공식 제출")

rounds = data.list_rounds()
if not rounds:
    st.info("공식 제출 회차가 없어요. experiments/<날짜>/submission-<번호>/round.json을 넣으면 여기에 나타나요.")
    st.stop()

labels = [r["label"] for r in rounds]
pick = st.segmented_control("회차", labels, default=labels[-1], label_visibility="collapsed") or labels[-1]
i = labels.index(pick)
cur, prev = rounds[i], rounds[i - 1] if i > 0 else None

theme.chips([f"commit {cur['commit']}"], "pink")
theme.chips([f"청크 {cur['chunks']}", cur["date"], cur["source"]], "cyan")
theme.tiles(dash.metric_tiles(cur["metrics"], prev and prev["metrics"], since=prev["label"].split("· ")[-1] + " 대비" if prev else ""))
if cur["note"]:
    theme.muted(cur["note"])

items = data.round_items(cur["id"]) if cur["has_items"] else []
if not items:
    st.info("이 회차는 응답 원문 로그가 없어요. 포털 지표만 보여 줘요.")
    st.stop()

n_abst = sum(it["abstained"] for it in items)
lat = sorted(it["latency_ms"] for it in items if it["latency_ms"] is not None)
audited = [it for it in items if it.get("audit")]
SEARCH = {"hybrid": "bm25 + vector + rrf", "vector": "vector", "rerank": "bm25 + vector + rrf + 재정렬"}

main, side = st.columns([5, 2], gap="large")
with side:
    st.subheader("구성")
    cfg = next((it["config"] for it in items if it.get("config")), {})
    theme.panel([("청크", cur["chunks"]), ("검색", SEARCH.get(cfg.get("mode"), cfg.get("mode") or "-")),
                 ("생성", cfg.get("model") or "-"), ("임베딩", cfg.get("embedding_model") or "-"),
                 ("토큰", f"{cur['metrics'].get('tokens'):,}" if cur["metrics"].get("tokens") else "-")])
    if audited:
        st.subheader("판정 분포")
        theme.distribution(dash.verdict_counts([it["audit"]["kind"] for it in audited]))
        theme.muted(f"팀 PDF 검토 {len(audited)}문항 기준 · 포털은 문항별 정답을 공개하지 않아요.")
    theme.muted("새 회차는 experiments/<날짜>/submission-<번호>/에 round.json과 runs/official-*.jsonl, "
                "검토 파일을 넣으면 새로고침으로 탭이 늘어나요.")

with main:
    st.subheader("문항별 결과")
    theme.muted(f"{len(items)}문항 · 일반 답변 {len(items) - n_abst} · 거부 {n_abst}"
                + (f" · 서버 측 최대 {lat[-1] / 1000:.1f}초" if lat else "")
                + " · 번호는 서버 수신 순번."
                + (" 판정은 팀 PDF 검토예요." if audited else " 정답 여부는 포털이 문항별로 공개하지 않아요."))

    c1, c2 = st.columns([1, 2])
    views = ["전체", "틀린 것", "거부"] if audited else ["전체", "거부", "답변"]
    flt = c1.segmented_control("보기", views, default="전체", label_visibility="collapsed") or "전체"
    query = c2.text_input("검색", placeholder="질문·답변에서 찾기", label_visibility="collapsed")

    for it in items:
        rev = it.get("audit") or {}
        if (flt == "거부" and not it["abstained"]) or (flt == "답변" and it["abstained"]):
            continue
        if flt == "틀린 것" and rev.get("kind", "ok") == "ok":
            continue
        if query and query not in it["question"] and query not in it["answer"]:
            continue
        tag = rev.get("verdict") or ("거부" if it["abstained"] else "답변")
        mark = {"ok": "●", "part": "◐", "fail": "○"}.get(rev.get("kind"), "")
        cites = ", ".join(dash.evidence_labels(it["evidence"])) or "인용 없음"
        lat_s = f"{it['latency_ms'] / 1000:.1f}s" if it["latency_ms"] else "-"
        with st.expander(f"{it['seq']:02d}  ·  {mark} {tag}  ·  {it['question']}  ·  {cites}  ·  {lat_s}"):
            t_ans, t_log, t_json = st.tabs(["답변", "실행 로그", "원본 JSON"])
            gold = rev.get("gold") or []
            with t_ans:
                left, right = st.columns([3, 2])
                with left:
                    theme.muted(f"답변 원문 · 제출 그대로 · {len(it['answer']):,}자")
                    theme.raw(it["answer"])
                    theme.muted("인용 근거")
                    theme.chips(dash.evidence_labels(it["evidence"]) or ["인용 없음"])
                with right:
                    cited = {(e.get("document_id"), e.get("pdf_page")) for e in it["evidence"]}
                    gold_pages = {(g["document_id"], g["pdf_page"]) for g in gold}
                    theme.muted("최종 검색 상위 5 · 인용 ✓ · 정답 쪽 ★")
                    theme.chips([f"{n} {dash.short_chunk(c)}" + (" ✓" if dash.chunk_page(c) in cited else "")
                                 + (" ★" if dash.chunk_page(c) in gold_pages else "")
                                 for n, c in enumerate(it["retrieved"][:5], 1)] or ["검색 결과 없음"])
                    if rev:
                        theme.muted(f"PDF 대조 · {rev['verdict']}")
                        st.caption(rev.get("note") or "-")
                        if gold:
                            theme.chips(dash.evidence_labels(gold), "cyan")
                        ranks = dash.gold_ranks(it["stages"], gold)
                        if ranks:
                            theme.chips([f"정답 쪽 순위 · {ranks}"], "pink" if rev.get("kind") != "ok" else "cyan")
                    theme.chips([f"서버 {it['latency_ms'] / 1000:.1f}초" if it["latency_ms"] else "지연 -",
                                 f"토큰 {it['tokens']:,}" if it["tokens"] else "토큰 -",
                                 "모델 " + (", ".join(it["products"]) or "인식 못 함")])
            with t_log:
                if it.get("rewrite"):
                    theme.chips([f"재작성 {it['rewrite']}"])
                theme.stages(dash.stage_rows(it["stages"], gold or None))
                theme.muted("단계별 상위 후보 (순위 · 청크, 정답 쪽 ✓). 공식 서버가 남긴 .retrieval 기록이에요.")
            with t_json:
                st.json({k: v for k, v in it.items() if k != "stages"}, expanded=False)

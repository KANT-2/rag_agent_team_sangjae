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
st.subheader("문항")
theme.muted(f"{len(items)}문항 · 일반 답변 {len(items) - n_abst} · 거부 {n_abst}"
            + (f" · 서버 측 최대 {lat[-1] / 1000:.1f}초" if lat else "")
            + " · 번호는 서버 수신 순번. 정답 여부는 포털이 문항별로 공개하지 않아요.")

c1, c2 = st.columns([1, 2])
flt = c1.segmented_control("보기", ["전체", "거부", "답변"], default="전체", label_visibility="collapsed") or "전체"
query = c2.text_input("검색", placeholder="질문·답변에서 찾기", label_visibility="collapsed")

for it in items:
    if (flt == "거부" and not it["abstained"]) or (flt == "답변" and it["abstained"]):
        continue
    if query and query not in it["question"] and query not in it["answer"]:
        continue
    tag = "거부" if it["abstained"] else "답변"
    with st.expander(f"{it['seq']:02d}  ·  {tag}  ·  {it['question']}"):
        t_ans, t_log, t_json = st.tabs(["답변", "실행 로그", "원본 JSON"])
        with t_ans:
            left, right = st.columns([3, 2])
            with left:
                theme.muted(f"답변 원문 · 제출 그대로 · {len(it['answer']):,}자")
                theme.raw(it["answer"])
                theme.muted("인용 근거")
                theme.chips(dash.evidence_labels(it["evidence"]) or ["인용 없음"])
            with right:
                cited = {(e.get("document_id"), e.get("pdf_page")) for e in it["evidence"]}
                theme.muted("최종 검색 상위 5 · 인용한 쪽 ✓")
                theme.chips([f"{n} {dash.short_chunk(c)}" + (" ✓" if dash.chunk_page(c) in cited else "")
                             for n, c in enumerate(it["retrieved"][:5], 1)] or ["검색 결과 없음"])
                theme.chips([f"서버 {it['latency_ms'] / 1000:.1f}초" if it["latency_ms"] else "지연 -",
                             f"토큰 {it['tokens']:,}" if it["tokens"] else "토큰 -",
                             "모델 " + (", ".join(it["products"]) or "인식 못 함")])
        with t_log:
            if it.get("rewrite"):
                theme.chips([f"재작성 {it['rewrite']}"])
            theme.stages(dash.stage_rows(it["stages"]))
            theme.muted("단계별 상위 후보 (순위 · 청크). 공식 서버가 남긴 .retrieval 기록이에요.")
        with t_json:
            st.json({k: v for k, v in it.items() if k != "stages"}, expanded=False)

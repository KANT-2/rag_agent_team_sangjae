"""평가 결과 페이지 (#27): runs/의 실행 로그를 골라 성적표와 전후 비교를 본다.

채점은 eval/metrics.py, 비교는 eval/compare_runs.py와 같은 규칙이라 CLI 숫자와 같다.
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ui import results, view  # noqa: E402

st.set_page_config(page_title="평가 결과 · Brother RAG Agent", layout="wide")
st.title("평가 결과")
st.caption("runs/의 실행 로그를 정답표로 채점해요. 채점 규칙은 eval/metrics.py와 같아요 "
           "(Answer는 key_any 자동 채점, 거부는 abstained=true만 인정).")

golds = results.load_golds()
runs = results.list_runs(golds)

extra = st.text_input("다른 위치의 로그 (선택)", placeholder="예: C:/work/qsg_out/qv_v49.jsonl  — run_qsg_selfcheck 출력도 돼요")
if extra.strip():
    p = Path(extra.strip().strip('"'))
    recs = results.read_run(p) if p.exists() else []
    stem, n = results.guess_gold(recs, golds)
    if stem:
        runs.insert(0, {"path": p, "name": p.stem, "gold": stem, "matched": n, "total": len(golds[stem])})
    else:
        st.error("파일이 없거나 어떤 정답표와도 문항이 맞지 않아요.")

if not runs:
    st.info("채점할 실행 로그가 없어요. `python eval/run_eval.py …`로 먼저 실행하세요.")
    st.stop()

label = lambda r: f"{r['name']}  ·  {results.GOLD_NAMES[r['gold']]}  ({r['matched']}/{r['total']}문항)"
after = st.selectbox("실행 로그", runs, format_func=label)
gold_stem = st.selectbox("정답표", list(results.GOLD_NAMES), index=list(results.GOLD_NAMES).index(after["gold"]),
                         format_func=lambda s: results.GOLD_NAMES[s])
gold_rows = golds[gold_stem]
after_recs = results.read_run(after["path"])
n_match = results.matched(gold_rows, after_recs)
try:
    s, rows = results.score(gold_rows, after_recs)
except ValueError as exc:
    st.error(f"이 정답표로 채점할 수 없습니다. {exc}")
    st.stop()
if n_match < len(gold_rows):
    st.warning(f"정답표 {len(gold_rows)}문항 중 {n_match}문항만 로그에 있어요. 없는 문항은 0점(MISSING)으로 계산돼요.")

cols = st.columns(6)
for col, (name, value) in zip(cols, results.summary_cards(s)):
    col.metric(name, value)
st.caption(f"정답형 {s['answerable_n']} · 거부형 {s['negative_n']} · 상태 {s['by_status']}"
           + (f" · Answer 미채점 {s['answer_ungraded_n']}" if s["answer_ungraded_n"] else ""))

tab_miss, tab_all, tab_cmp = st.tabs(["만점 아닌 문항", "문항별 전체", "전후 비교"])
with tab_miss:
    m = results.misses(rows)
    st.markdown(view.md_table(m) if m else "모든 문항 만점이에요.")
with tab_all:
    st.markdown(results.metrics.render_markdown(after["name"], s, rows).split("## 문항별", 1)[1])
with tab_cmp:
    same_gold = [r for r in runs if r["gold"] == gold_stem and r["path"] != after["path"]]
    if not same_gold:
        st.info("같은 정답표로 돌린 다른 로그가 없어요.")
    else:
        before = st.selectbox("기준 로그 (전)", same_gold, format_func=label)
        try:
            md, worse = results.compare(gold_rows, results.read_run(before["path"]), after_recs,
                                        f"{before['name']} → {after['name']}")
        except ValueError as exc:
            st.error(f"이 로그를 비교할 수 없습니다. {exc}")
            st.stop()
        (st.error if worse else st.success)(
            f"나빠진 문항 {worse}개 — 확인 전 제출 보류" if worse else "나빠진 문항 없음")
        st.markdown(md.split("\n", 3)[3])

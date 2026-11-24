"""평가 결과 페이지 (#27): runs/의 실행 로그를 골라 성적표·틀린 문항·전후 비교·실행 이력을 본다.

채점은 eval/metrics.py, 비교는 eval/compare_runs.py와 같은 규칙이라 CLI 숫자와 같다.
표는 HTML로 그린다 (st.dataframe·차트는 pyarrow가 필요한데 이 PC에서 막힘 — requirements.txt 주석).
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ui import results  # noqa: E402

st.set_page_config(page_title="평가 결과 · Brother RAG Agent", layout="wide")
st.markdown("""
<style>
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:2px 0 10px}
.chip{border:1px solid rgba(128,128,128,.35);border-radius:999px;padding:2px 10px;font-size:.85rem;opacity:.9}
.chip b{font-weight:600}
.chip.bad{border-color:rgba(230,80,80,.6)} .chip.zero{opacity:.45}
.rt{width:100%;border-collapse:collapse;table-layout:fixed;font-size:.86rem}
.rt th,.rt td{border-bottom:1px solid rgba(128,128,128,.25);padding:5px 6px;text-align:left;vertical-align:top;
  overflow-wrap:anywhere}
.rt th{font-weight:600;opacity:.8}
.b{display:inline-block;min-width:1.6em;text-align:center;border-radius:4px;padding:0 4px;font-weight:600}
.b.ok{background:rgba(60,170,90,.22)} .b.bad{background:rgba(230,80,80,.28)} .b.warn{background:rgba(230,170,40,.28)}
.verdict{border-radius:8px;padding:10px 14px;margin:6px 0 12px;font-weight:600}
.verdict.bad{background:rgba(230,80,80,.18)} .verdict.ok{background:rgba(60,170,90,.18)}
</style>""", unsafe_allow_html=True)

golds = results.load_golds()
runs = results.list_runs(golds)
meta = results.metrics.load_chunk_meta(results.metrics.DEFAULT_CHUNKS)

# ── 왼쪽: 고르는 것만 ─────────────────────────────────────────────────────
with st.sidebar:
    st.subheader("무엇을 볼까요")
    with st.expander("다른 위치의 로그", expanded=False):
        extra = st.text_input("파일 경로", placeholder="C:/work/qsg_out/qv_v49.jsonl",
                              help="run_qsg_selfcheck 출력도 돼요")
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
    label = lambda r: f"{r['name']} · {results.GOLD_NAMES[r['gold']]}"
    after = st.selectbox("실행 로그", runs, format_func=label)
    gold_stem = st.selectbox("정답표", list(golds), index=list(golds).index(after["gold"]),
                             format_func=lambda s: results.GOLD_NAMES[s])
    same_gold = [r for r in runs if r["gold"] == gold_stem and r["path"] != after["path"]]
    before = st.selectbox("비교할 기준 로그 (전)", [None] + same_gold,
                          format_func=lambda r: "비교 안 함" if r is None else label(r),
                          help="고르면 성적 카드에 증감이 나오고 '전후 비교' 탭이 채워져요")

gold_rows = golds[gold_stem]
after_recs = results.read_run(after["path"])
s, rows = results.score(gold_rows, after_recs)
info = results.run_info(after["path"], after_recs)
sb = None
if before is not None:
    sb, sa, changes = results.compare_detail(gold_rows, results.read_run(before["path"]), after_recs)

# ── 머리: 어떤 실행인지 ────────────────────────────────────────────────────
st.title("평가 결과")
chips = [f"<span class='chip'>{k} <b>{v}</b></span>" for k, v in info.items()]
chips.insert(0, f"<span class='chip'>정답표 <b>{results.GOLD_NAMES[gold_stem]}</b></span>")
st.markdown(f"<div class='chips'>{''.join(chips)}</div>", unsafe_allow_html=True)
n_match = results.matched(gold_rows, after_recs)
if n_match < len(gold_rows):
    st.warning(f"정답표 {len(gold_rows)}문항 중 {n_match}문항만 로그에 있어요. 없는 문항은 0점(로그에 없음)으로 계산돼요.")

# ── 성적 카드 (3 × 2, 기준 로그가 있으면 증감) ──────────────────────────────
n, neg = s["answerable_n"], s["negative_n"]


def card(col, name, key, den, graded=False, help_=None):
    d = s["answer_graded_n"] if graded else den
    delta = None
    if sb is not None and d:
        diff = s[key] - sb[key]
        delta = None if diff == 0 else f"{diff:+g}"
    col.metric(name, "-" if not d else f"{s[key]:g} / {d}", delta=delta, help=help_,
               delta_color="normal")


ms = lambda v: "-" if v is None else f"{v / 1000:.1f}초"
r1 = st.columns(3)
card(r1[0], "검색 Hit@5", "hit5", n, help_="정답 쪽이 검색 상위 5개 안에 있는 정답형 문항")
card(r1[1], "인용 근거", "evidence", n, help_="답변이 인용한 쪽이 정답 쪽(또는 묶음)과 맞는 정답형 문항")
card(r1[2], "답변", "answer", n, graded=True, help_="key_any·대안 답·require·forbid 자동 채점")
r2 = st.columns(3)
card(r2[0], "올바른 거부", "abstention", neg, help_="근거 없음·범위 밖 문항에서 abstained=true")
r2[1].metric("응답 시간 P50 / P95", f"{ms(s['p50_ms'])} / {ms(s['p95_ms'])}",
             delta=None if sb is None or sb["p95_ms"] is None or s["p95_ms"] is None
             else f"P95 {(s['p95_ms'] - sb['p95_ms']) / 1000:+.1f}초", delta_color="inverse")
r2[2].metric("토큰", f"{s['tokens_total']:,}",
             delta=None if sb is None else f"{s['tokens_total'] - sb['tokens_total']:+,}", delta_color="inverse")
st.caption(f"정답형 {n} · 거부형 {neg} · {results.status_text(s['by_status'])}"
           + (f" · 답변 미채점 {s['answer_ungraded_n']}" if s["answer_ungraded_n"] else "")
           + (f" · 점수 제외 {s['excluded_n']}" if s.get("excluded_n") else ""))

counts = results.fail_counts(rows)
fc = [f"<span class='chip {'bad' if v else 'zero'}'>{k} <b>{v}</b></span>" for k, v in counts.items()]
st.markdown(f"<div class='chips'>{''.join(fc)}</div>", unsafe_allow_html=True)

wrong = [(g, r) for g, r in zip(gold_rows, rows) if results.fail_kinds(r) and not r.get("excluded")]
tab_miss, tab_all, tab_cmp, tab_hist = st.tabs([f"틀린 문항 ({len(wrong)})", "문항별 전체", "전후 비교", "실행 이력"])

# ── 틀린 문항: 한 문항씩 펼쳐서 원인 보기 ──────────────────────────────────
with tab_miss:
    if not wrong:
        st.success("모든 문항 만점이에요.")
    else:
        kinds = [k for k, v in counts.items() if v]
        pick = st.multiselect("실패 유형", kinds, default=kinds)
        for g, r in wrong:
            ks = results.fail_kinds(r)
            if not set(ks) & set(pick):
                continue
            d = results.detail(g, after_recs, meta)
            with st.expander(f"**{r['question_id']}** · {', '.join(ks)} · {d['question'][:60]}"):
                st.markdown(f"**질문** {d['question']}")
                st.markdown("**답변**" + (" (거부: abstained=true)" if d["abstained"] else ""))
                st.markdown("> " + (d["answer"] or "(빈 답)").replace("\n", "\n> "))
                rows_ = [["정답 쪽", ", ".join(d["gold_pages"]) or "-"],
                         ["인용한 쪽", ", ".join(d["cited"]) or "-"]]
                if d["evidence_sets"]:
                    rows_.insert(1, ["허용 근거 묶음", " | ".join(d["evidence_sets"])])
                if r["answerable"]:
                    rank = d["first_gold_rank"]
                    rows_.append(["검색 후보 중 정답 쪽", f"{rank}위 / 후보 {d['candidates_n']}개" if rank
                                  else f"후보 {d['candidates_n']}개 안에 없음"])
                    if d["missing_keys"]:
                        rows_.append(["답에 없는 표현", " · ".join(d["missing_keys"])])
                    if d["require_fail"]:
                        rows_.append(["순서·조건", "필수 동작 순서 또는 조건을 만족하지 않음"])
                    if d["forbid_hit"]:
                        rows_.append(["금지 표현", " · ".join(d["forbid_hit"])])
                if d["facts"]:
                    rows_.append(["정답 핵심", " / ".join(d["facts"])])
                st.markdown(results.html_table(["항목", "내용"], rows_, ["22%", "78%"]), unsafe_allow_html=True)

# ── 문항별 전체 ────────────────────────────────────────────────────────────
with tab_all:
    only_wrong = st.toggle("틀린 문항만", value=False)
    body = []
    for g, r in zip(gold_rows, rows):
        ks = results.fail_kinds(r)
        if only_wrong and not ks:
            continue
        cited = ", ".join(f"{d.split('-')[1][:3] if '-' in d else d}{p}" for d, p in r["cited"])
        refuse = results.mark(r["abstention_ok"]) if not r["answerable"] else (("warn", "거부") if r["refused"] else "")
        body.append([r["question_id"] + (" (제외)" if r.get("excluded") else ""),
                     results.TYPE_NAMES.get(r["type"], r["type"]), g.get("question", "")[:70],
                     results.mark(r["hit5"]), results.mark(r["evidence"]), results.mark(r["answer"]), refuse,
                     cited, r["answer_text"][:90]])
    st.markdown(results.html_table(["문항", "유형", "질문", "검색", "근거", "답변", "거부", "인용", "답변 앞부분"],
                                   body, ["7%", "7%", "24%", "5%", "5%", "5%", "6%", "11%", "30%"]),
                unsafe_allow_html=True)

# ── 전후 비교 ──────────────────────────────────────────────────────────────
with tab_cmp:
    if before is None:
        st.info("왼쪽에서 '비교할 기준 로그'를 고르면 나빠진·좋아진 문항이 나와요."
                + ("" if same_gold else " (같은 정답표로 돌린 다른 로그가 아직 없어요.)"))
    else:
        worse = [c for c in changes if c["worse"]]
        better = [c for c in changes if c["better"] and not c["worse"]]
        cls, msg = (("bad", f"나빠진 문항 {len(worse)}개 — 확인 전 제출 보류") if worse else ("ok", "나빠진 문항 없음"))
        st.markdown(f"<div class='verdict {cls}'>{msg} · 좋아진 문항 {len(better)}개 "
                    f"<span style='opacity:.7;font-weight:400'>({before['name']} → {after['name']})</span></div>",
                    unsafe_allow_html=True)
        den = {"hit5": n, "evidence": n, "answer": None, "abstention": neg}
        table = []
        for key, name in (("hit5", "검색 Hit@5"), ("evidence", "인용 근거"), ("answer", "답변"), ("abstention", "올바른 거부")):
            d_b = sb["answer_graded_n"] if key == "answer" else den[key]
            d_a = sa["answer_graded_n"] if key == "answer" else den[key]
            diff = sa[key] - sb[key]
            table.append([name, results.pct(sb[key], d_b), results.pct(sa[key], d_a),
                          ("ok", f"{diff:+g}") if diff > 0 else (("bad", f"{diff:+g}") if diff < 0 else "0")])
        table.append(["정답형인데 거부", sb["false_abstention"], sa["false_abstention"],
                      ("bad", f"{sa['false_abstention'] - sb['false_abstention']:+d}")
                      if sa["false_abstention"] > sb["false_abstention"] else ""])
        table.append(["응답 P95", ms(sb["p95_ms"]), ms(sa["p95_ms"]), ""])
        st.markdown(results.html_table(["지표", "전", "후", "변화"], table, ["28%", "26%", "26%", "20%"]),
                    unsafe_allow_html=True)
        for head, items, key in (("나빠진 문항", worse, "worse"), ("좋아진 문항", better, "better")):
            st.markdown(f"#### {head} ({len(items)})")
            for c in items:
                q = next((g["question"] for g in gold_rows if g["question_id"] == c["question_id"]), "")
                with st.expander(f"**{c['question_id']}** · {', '.join(c[key])} · {q[:50]}"):
                    st.markdown(results.html_table(["", "답변"], [["전", c["before"] or "(빈 답)"],
                                                                  ["후", c["after"] or "(빈 답)"]], ["8%", "92%"]),
                                unsafe_allow_html=True)

# ── 실행 이력: 같은 정답표로 채점되는 로그를 한 표로 ────────────────────────
with tab_hist:
    hist = results.history(gold_stem, golds, runs)
    if len(hist) < 2:
        st.info("같은 정답표로 돌린 로그가 하나뿐이에요.")
    body = []
    for h in hist:
        x = h["s"]
        here = h["name"] == after["name"]
        body.append([("ok", "지금") if here else "", h["날짜"], h["name"], h["커밋"], h["검색 모드"],
                     results.frac(x["hit5"], x["answerable_n"]), results.frac(x["evidence"], x["answerable_n"]),
                     results.frac(x["answer"], x["answer_graded_n"]), results.frac(x["abstention"], x["negative_n"]),
                     ms(x["p95_ms"])])
    st.markdown(results.html_table(["", "날짜", "로그", "커밋", "모드", "검색 Hit@5", "인용 근거", "답변", "올바른 거부", "P95"],
                                   body, ["6%", "11%", "24%", "8%", "7%", "9%", "9%", "9%", "9%", "8%"]),
                unsafe_allow_html=True)
    st.caption("최신부터. 같은 정답표 기준으로 다시 채점한 값이라 로그를 만든 당시의 정답표와 다를 수 있어요.")

st.divider()
st.download_button("이 실행의 성적표 내려받기 (Markdown)",
                   results.metrics.render_markdown(after["name"], s, rows),
                   file_name=f"{after['name']}.report.md", mime="text/markdown")

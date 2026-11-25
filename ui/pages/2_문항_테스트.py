"""문항 테스트: 등록한 정답표 세트를 여러 개 골라 지금 서버로 돌리고 바로 채점한다.

실행 기록은 ui/data.py가 저장·조회한다 (지금은 runs/tests/<실행 ID>/). 문항마다 서버 실행 로그를 붙여 보여 준다.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ui import dash, data, results, testrun, theme, view  # noqa: E402

theme.apply("문항 테스트")


@st.cache_data
def golds() -> dict:
    return results.load_golds()


@st.cache_data(show_spinner=False)
def scored(run_id: str, _run: dict) -> dict:
    return testrun.score_run(_run, golds())


@st.cache_data(show_spinner=False)
def logs_for(run_id: str, request_ids: tuple, since: float) -> dict:
    return data.server_log(list(request_ids), since=since)


G = golds()
NAMES = results.GOLD_NAMES
short = lambda s: NAMES.get(s, s).split(" (")[0]

head, srv = st.columns([3, 2])
with head:
    st.title("문항 테스트")
    theme.muted("세트를 골라 지금 서버로 돌리고 정답표 규칙(eval/metrics.py)으로 바로 채점해요. "
                "점수용 세트는 질문에 모델명이 있는 문항만 들어 있어요.")
with srv:
    base_url = st.text_input("서버", os.getenv("UI_API_URL", "http://127.0.0.1:8000"))
    with httpx.Client() as c:
        ok = view.health(c, base_url)
    runs = data.list_test_runs()
    last = runs[0] if runs else {}
    theme.chips([("연결됨" if ok else "연결 안 됨") + (f" · 최근 실행 청크 {last.get('chunks')}" if last else "")],
                "cyan" if ok else "pink")

# ── 세트·범위 ───────────────────────────────────────────────────────────────
stems = [s for s in NAMES if s in G]
sel = st.pills("세트 · 여러 개 선택", stems, selection_mode="multi", default=stems[:1],
               format_func=lambda s: f"{short(s)} · {len(G[s])}") or []
c1, c4, c2, c3 = st.columns([3, 2, 2, 1])
scope = c1.segmented_control("범위", list(testrun.SCOPES), default="all", format_func=testrun.SCOPES.get) or "all"
repeat = c4.segmented_control("반복", list(testrun.REPEATS), default=1, format_func=testrun.REPEATS.get) or 1
missed = testrun.missed_latest(runs, G) if scope == "miss" else {}
todo = testrun.plan(G, sel, scope, missed)
n = sum(len(v) for v in todo.values())
c2.markdown(f"<div style='padding-top:30px;color:#9097B6'>{len(todo)}개 세트 · {n}문항 × {repeat}회 · "
            f"요청 {n * repeat}건 · 약 {max(1, round(n * repeat * 4.2 / 4 / 60))}분</div>", unsafe_allow_html=True)
go = c3.button("실행", type="primary", disabled=not (n and ok), use_container_width=True)
if scope == "miss" and sel and not n:
    theme.muted("고른 세트의 최근 실행에서 틀린 문항이 없어요.")

if go:
    bar = st.progress(0.0, text="실행 중…")
    run = testrun.execute(base_url, todo, scope, repeat=repeat,
                          on_progress=lambda d, t: bar.progress(d / t, text=f"{d}/{t}건"))
    st.session_state["shown"] = run["id"]
    st.rerun()



def ask_one() -> None:
    """한 문항만 물어보기: 공식 평가와 같은 POST /agent/invoke로 보내고 답·인용·지연·토큰을 보여 준다."""
    st.subheader("한 문항만 물어보기")
    a, b = st.columns([6, 1])
    q = a.text_input("질문", key="ask_one_q", placeholder="예: MFC-L2805DW ADF에 한 번에 몇 장 넣을 수 있나요?",
                     label_visibility="collapsed")
    if b.button("보내기", key="ask_one_go", disabled=not (q.strip() and ok), use_container_width=True):
        with st.spinner("서버에 묻는 중…"), httpx.Client() as c:
            st.session_state["ask_one"] = (q.strip(), view.ask(c, base_url, q.strip()))
    theme.muted("공식 평가와 같은 POST /agent/invoke를 호출하고 답변·인용 쪽·지연·토큰을 보여 줘요. 실행 기록에는 남지 않아요.")
    if "ask_one" in st.session_state:
        asked, res = st.session_state["ask_one"]
        body = res.get("body") or {}
        usage = body.get("usage") or {}
        theme.chips([f"질문 · {asked}"])
        theme.chips([view.status_of(res), f"{res.get('latency_ms', 0) / 1000:.1f}초",
                     f"토큰 {usage.get('total_tokens', 0):,}" if usage else "토큰 -"], "cyan")
        if res.get("error"):
            st.error(f"요청 실패: {res['error']}")
        theme.raw(body.get("answer") or "")
        theme.chips(dash.evidence_labels(body.get("evidence") or []) or ["인용 없음"])
        theme.chips([f"{n} {dash.short_chunk(c)}" for n, c in enumerate((body.get("retrieved_chunk_ids") or [])[:5], 1)])


# ── 실행 기록 ───────────────────────────────────────────────────────────────
if not runs:
    st.info("아직 실행 기록이 없어요. 세트를 골라 실행하세요.")
    ask_one()
    st.stop()


def prev_of(run: dict, stem: str) -> dict | None:
    """run보다 앞선 실행 중 같은 세트를 돌린 가장 최근 것."""
    older = [r for r in runs if r["created"] <= run["created"] and r["id"] != run["id"]]
    return next((r for r in older if stem in r.get("sets", [])), None)


def frac(a, n) -> str:
    return "-" if not n else f"{a:g}/{n} · {100 * a / n:.1f}%"


with st.expander(f"실행 기록 · {len(runs)}건", expanded=True):
    with st.container(height=340):
        for run in runs:
            sc = scored(run["id"], run)
            m = dash.test_metrics([s for s, _ in sc.values()])
            rep = run.get("repeat") or 1
            title = (f"{run['created']}  ·  {' + '.join(short(s) for s in run['sets'])}  ·  "
                     f"{run['n'] // rep}문항" + (f" × {rep}회 다수결" if rep > 1 else "") + "  ·  "
                     f"청크 {run.get('chunks') or '-'}  ·  Answer "
                     + ("-" if m["Answer"] is None else f"{m['Answer']:.1f}%")
                     + "  ·  Evidence " + ("-" if m["Evidence"] is None else f"{m['Evidence']:.1f}%"))
            with st.expander(title, expanded=False):
                theme.chips([run["id"], f"청크 {run.get('chunks') or '-'}", f"범위 {testrun.SCOPES.get(run['scope'])}",
                             f"commit {run.get('commit') or '-'}", run["base_url"]])
                left, right = st.columns(2)
                with left:
                    theme.muted("세트별 Answer · Evidence")
                    st.markdown("\n".join(f"- **{short(st_)}**  \n  Answer {frac(s['answer'], s['answer_graded_n'])}"
                                          f" · Evidence {frac(s['evidence'], s['answerable_n'])}"
                                          for st_, (s, _) in sc.items()))
                with right:
                    theme.muted("틀린 문항 · 직전 실행 대비")
                    lines = []
                    for stem, (_, rows) in sc.items():
                        p = prev_of(run, stem)
                        ch = testrun.changes(rows, scored(p["id"], p)[stem][1] if p and stem in scored(p["id"], p) else None)
                        lines += [f"`{r['question_id']}` {dash.verdict(r)[0]}" + (f" · **{ch[r['question_id']]}**"
                                  if r["question_id"] in ch else "") for r in rows if dash.is_miss(r)]
                    st.markdown("\n".join(f"- {x}" for x in lines[:12]) or "틀린 문항이 없어요.")
                    if len(lines) > 12:
                        theme.muted(f"외 {len(lines) - 12}문항")
                if st.button("이 실행 결과 전체 보기", key=f"show-{run['id']}"):
                    st.session_state["shown"] = run["id"]

# ── 선택한 실행의 결과 ─────────────────────────────────────────────────────
shown = next((r for r in runs if r["id"] == st.session_state.get("shown")), runs[0])
sc = scored(shown["id"], shown)
st.subheader("결과")
theme.chips([f"청크 {shown.get('chunks') or '-'}", shown["created"], f"runs/tests/{shown['id']}/"], "cyan")
same = next((r for r in runs if r["created"] < shown["created"] and r["sets"] == shown["sets"]), None)
cur_m = dash.test_metrics([s for s, _ in sc.values()])
prev_m = dash.test_metrics([s for s, _ in scored(same["id"], same).values()]) if same else None
theme.tiles(dash.metric_tiles(cur_m, prev_m, since="같은 세트 직전 실행 대비"))
theme.muted("Composite는 Day-3 공지 비율(Answer 70 · Evidence 30)로 계산한 참고값이에요. "
            "P95는 세트별 P95 중 가장 큰 값(평가기 왕복)이에요.")

flt = st.segmented_control("문항", ["전체", "틀린 것"], default="틀린 것", label_visibility="collapsed") or "틀린 것"
recs = data.test_records(shown["id"])
all_rids = tuple(r["request_id"] for rs in recs.values() for r in rs)
logs = logs_for(shown["id"], all_rids, shown.get("started_ts", 0) - 5)
gold_by = {g["question_id"]: g for rs in G.values() for g in rs}
for stem, (s, rows) in sc.items():
    rec_by = {r["question_id"]: r for r in recs.get(stem, [])}
    shown_rows = [r for r in rows if flt == "전체" or dash.is_miss(r)]
    st.markdown(f"**{NAMES.get(stem, stem)}** · {len(shown_rows)}/{len(rows)}문항")
    for r in shown_rows:
        v, _ = dash.verdict(r)
        rec = rec_by.get(r["question_id"], {})
        resp = rec.get("response") or {}
        with st.expander(f"{r['question_id']}  ·  {v}  ·  {rec.get('question', '')}"):
            t_ans, t_log, t_json = st.tabs(["답변", "실행 로그", "원본 JSON"])
            gold = gold_by.get(r["question_id"], {})
            with t_ans:
                left, right = st.columns([3, 2])
                with left:
                    theme.muted(f"답변 원문 · {len(resp.get('answer') or ''):,}자")
                    theme.raw(resp.get("answer") or "")
                with right:
                    theme.muted("인용")
                    theme.chips(dash.evidence_labels(resp.get("evidence") or []) or ["인용 없음"])
                    theme.muted("정답표 쪽")
                    theme.chips(dash.evidence_labels(gold.get("gold") or []) or ["거부형 (정답 쪽 없음)"], "cyan")
                    if gold.get("reference_answer"):
                        theme.muted("참고 답")
                        st.caption(gold["reference_answer"])
            with t_log:
                lg = logs.get(rec.get("request_id"), {})
                theme.chips(dash.log_chips(lg.get("record"), rec.get("request_id")))
                srv_rec = lg.get("record") or {}
                if srv_rec.get("rewrite"):
                    theme.chips([f"재작성 {srv_rec['rewrite']}"])
                if srv_rec.get("products") is not None:
                    theme.chips(["모델 " + (", ".join(srv_rec["products"]) or "인식 못 함")])
                theme.stages(dash.stage_rows(lg.get("stages") or [], gold.get("gold")))
                if not lg.get("record"):
                    theme.muted("서버 로그를 못 찾았어요. 서버를 이 저장소 폴더에서 켜야 runs/에 남은 기록을 읽을 수 있어요.")
            with t_json:
                st.json({"eval": rec, "server": lg.get("record")}, expanded=False)

ask_one()

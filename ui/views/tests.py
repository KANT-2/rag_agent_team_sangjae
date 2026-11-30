"""문항 테스트: 등록한 정답표 세트를 여러 개 골라 지금 서버로 돌리고 바로 채점한다.

실행 기록은 ui/data.py가 저장·조회한다 (지금은 runs/tests/<실행 ID>/). 문항마다 서버 실행 로그를 붙여 보여 준다.
표는 HTML <details>라 펼쳐도 새로 고침이 없다. 실행 기록의 '전체 보기'는 ?shown=<실행 ID>로 고른다.
"""
from __future__ import annotations

import os
import sys
from html import escape
from pathlib import Path

import httpx
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ui import dash, data, results, testrun, theme, view  # noqa: E402

theme.apply("문항 테스트")
CARD = {"dev_gold": "공개 DEV", "holdout_gold": "팀 확인용", "practice_gold": "팀 연습",
        "qsg_selfcheck_gold": "빠른 설정 · 평이형", "qsg_user_gold": "빠른 설정 · 사용자형",
        "qsg_vague_gold": "빠른 설정 · 모호형", "brother400_contest_gold": "B4 상세형 · 대회판",
        "brother400_gold": "B4 상세형 · PDF판", "brother_refusal_gold": "거절",
        "contest254_gold": "팀 모의고사 254 (이전)", "contest284_gold": "팀 모의고사 284",
        "table_figure_50_paraphrase_gold": "표·그림 · 사용자형",
        "table_figure_50_gold": "표·그림 · 원문형"}
CHANGE_COLOR = {"새로 틀림": theme.FAIL, "고쳐짐": theme.OK, "그대로": theme.MUTED}


@st.cache_data
def golds() -> dict:
    g = results.load_golds()
    return {**g, **testrun.card_sets(g)}  # 회차 카드 세트(팀 합성·공식 회차)도 같은 이름으로 채점한다


@st.cache_data(show_spinner=False)
def scored(run_id: str, _run: dict) -> dict:
    return testrun.score_run(_run, golds())


@st.cache_data(show_spinner=False)
def records(run_id: str) -> dict:
    return data.test_records(run_id)


@st.cache_data(show_spinner=False)
def hits(run_id: str, _run: dict) -> dict:
    return testrun.attempt_hits(_run, golds())


@st.cache_data(show_spinner=False)
def logs_for(run_id: str, request_ids: tuple, since: float) -> dict:
    return data.server_log(list(request_ids), since=since)


G = golds()
CARD.update(testrun.CARDS)
TF = ("table_figure_50_paraphrase_gold", "table_figure_50_gold")
main = [s for s in testrun.CARDS if s in G] + [s for s in TF if s in G]  # 회차 카드 6개 + 표·그림 (별도 세트)
others = [s for s in results.GOLD_NAMES if s in G and s not in main]
stems = main + others
# 처음 고르는 세트: 이전 기준(팀 모의고사 284 + 표·그림 사용자형 50)과 같은 문항
base = [s for s in ("team224", "official_39", "official_44", "table_figure_50_paraphrase_gold", *results.REASONING_SETS) if s in G] or stems[:1]
title = lambda s: CARD.get(s, results.GOLD_NAMES.get(s, s).split(" (")[0])
stem_name = lambda s: s.removesuffix("_gold")
runs = data.list_test_runs()

# ── 머리: 제목 + 서버 ───────────────────────────────────────────────────────
head, srv = st.columns([3, 2], vertical_alignment="bottom")
with head:
    st.title("문항 테스트")
    st.markdown('<div class="sub">세트를 골라 지금 서버로 돌리고 정답표 규칙(eval/metrics.py)으로 바로 채점해요. '
                '팀 모의고사와 표·그림 세트에서 새 표현은 사실별 검토가 필요해요.</div>', unsafe_allow_html=True)
with srv:
    a, b = st.columns([3, 2], vertical_alignment="center")
    base_url = a.text_input("서버", os.getenv("UI_API_URL", "http://127.0.0.1:8000"), label_visibility="collapsed")
    with httpx.Client() as c:
        ok = view.health(c, base_url)
    last = runs[0] if runs else {}
    b.markdown(f'<div class="muted"><span style="color:{theme.OK if ok else theme.FAIL}">●</span> '
               + ("연결됨" if ok else "연결 안 됨") + (f" · 최근 청크 {escape(str(last.get('chunks')))}" if last else "")
               + "</div>", unsafe_allow_html=True)

# ── 세트 카드 ───────────────────────────────────────────────────────────────
if not any(f"pick-{s}" in st.session_state for s in stems) and stems:
    for s in base:  # 처음 열면 현재 팀 회귀 기준 세트를 고른다
        st.session_state[f"pick-{s}"] = True


def pick_all(on: bool) -> None:
    """모두 선택 = 전체 모의고사 + 표·그림 (겹치는 회차 카드는 뺀다). 기준 세트만 = 처음 고른 세트."""
    every = [s for s in ("mock344", *TF) if s in G] if on else base
    for s in stems:
        st.session_state[f"pick-{s}"] = s in every


def kind_of(g: dict) -> str:
    return {"answerable": "정답형", testrun.UNSCORED: "정답표 없음"}.get(g.get("type"), "거부형")


def cards(group: list[str]) -> None:
    for row in range(0, len(group), 6):
        cols = st.columns(6)
        for col, s in zip(cols, group[row:row + 6]):
            with col.container(border=True, key=f"card-{s}"):
                st.checkbox("선택", key=f"pick-{s}", label_visibility="collapsed")
                badge = '<span class="badge">기준</span>' if s in base else ""
                st.markdown(f'<div class="card"><div class="s"><span class="id" title="{escape(stem_name(s))}">'
                            f'{escape(stem_name(s))}</span>{badge}</div>'
                            f'<div class="t" title="{escape(title(s))}">{escape(title(s))}</div>'
                            f'<div class="n"><b>{len(G[s])}</b><span class="u">문항</span></div></div>',
                            unsafe_allow_html=True)


sel = [s for s in stems if st.session_state.get(f"pick-{s}")]
h, btn1, btn2 = st.columns([8, 1, 1], vertical_alignment="bottom")
h.markdown(theme.sec("세트", f"여러 개 선택 가능 · {len(sel)}개 · {sum(len(G[s]) for s in sel)}문항"),
           unsafe_allow_html=True)
btn1.button("모두 선택", on_click=pick_all, args=(True,), use_container_width=True)
btn2.button("기준 세트만", on_click=pick_all, args=(False,), use_container_width=True)
cards(main)
if others:
    with st.expander(f"다른 세트 · {len(others)}개 (DEV·확인용·연습·QSG·B4·거절·이전 모의고사)",
                     expanded=any(st.session_state.get(f"pick-{s}") for s in others)):
        cards(others)
sel = [s for s in stems if st.session_state.get(f"pick-{s}")]
if "mock344" in sel and len(set(sel) & set(testrun.CARDS)) > 1:
    theme.muted("전체 모의고사에는 회차 카드와 Day-4·Day-5 추론 카드의 문항이 모두 들어 있어요. 같이 고르면 같은 질문을 두 번 보내요.")

# ── 고른 세트의 질문 원문 (서버 실행 전에도 볼 수 있다) ───────────────────────
if sel:
    set_rows = []
    for s in sel:
        qs = [{"cells": [f'<span class="num">{i}</span>', f'<span class="m">{escape(g["question_id"])}</span>',
                         f'<span class="muted">{kind_of(g)}</span>', f'<span class="q">{escape(g["question"])}</span>']}
              for i, g in enumerate(G[s], 1)]
        kinds = [kind_of(g) for g in G[s]]
        note = " · 제출 당시 수신 순서" if s.startswith("official_") else ""
        set_rows.append({"cells": [f'<span class="q">{escape(title(s))}</span> '
                                   f'<span class="muted mono">{escape(stem_name(s))}{note}</span>',
                                   f'<span class="num">{kinds.count("정답형")}</span>',
                                   f'<span class="num">{kinds.count("거부형")}</span>',
                                   f'<span class="num">{len(qs)}</span>'],
                         "body": theme.table("48px 150px 84px minmax(0,1fr)", ["#", "ID", "유형", "질문"], qs, cls="wrap"),
                         "open": len(sel) == 1})
    total = sum(len(G[s]) for s in sel)
    theme.html(theme.fold("질문 원문", "고른 세트의 질문 · 세트를 누르면 펼쳐져요", f"{len(sel)}개 세트 · {total}문항",
                          theme.table("minmax(0,1fr) 80px 80px 80px", ["세트", "정답형", "거부형", "문항"], set_rows,
                                      right=frozenset({1, 2, 3})), open=False)
               + '<div style="height:14px"></div>')
    if any(g.get("type") == testrun.UNSCORED for x in sel for g in G[x]):
        theme.muted("정답표가 없는 문항은 질문 원문만 있어요. 실행하면 답변은 보이고, 점수 분모에서는 빠져요(채점 안 함).")

# ── 범위·반복·실행 ──────────────────────────────────────────────────────────
with st.container(border=True, key="ctrlbar"):
    c1, c2, est, go_col = st.columns([3, 2.2, 3.2, 1.1], vertical_alignment="bottom", gap="large")
    c1.markdown('<div class="lab">범위<span>어떤 문항을 보낼지</span></div>', unsafe_allow_html=True)
    scope = c1.segmented_control("범위", list(testrun.SCOPES), default="all", format_func=testrun.SCOPES.get,
                                 label_visibility="collapsed") or "all"
    c2.markdown('<div class="lab">반복<span>문항당 몇 번</span></div>', unsafe_allow_html=True)
    repeat = c2.segmented_control("반복", list(testrun.REPEATS), default=1, format_func=testrun.REPEATS.get,
                                  label_visibility="collapsed") or 1
    missed = testrun.missed_latest(runs, G) if scope == "miss" else {}
    todo = testrun.plan(G, sel, scope, missed)
    n = sum(len(v) for v in todo.values())
    est.markdown(f'<div class="lab">보낼 양</div><div class="est"><b>{n}</b>문항 × <b>{repeat}</b>회 = 요청 <b>{n * repeat}</b>건'
                 f'<span class="muted">{len(todo)}개 세트 · 약 {max(1, round(n * repeat * 4.2 / 4 / 60))}분</span></div>',
                 unsafe_allow_html=True)
    go = go_col.button("실행", type="primary", disabled=not (n and ok), use_container_width=True)
if scope == "miss" and sel and not n:
    theme.muted("고른 세트의 최근 실행에서 틀린 문항이 없어요.")

if go:
    bar = st.progress(0.0, text="실행 중…")
    run = testrun.execute(base_url, todo, scope, repeat=repeat,
                          on_progress=lambda d, t: bar.progress(d / t, text=f"{d}/{t}건"))
    st.query_params["shown"] = run["id"]
    st.cache_data.clear()
    st.rerun()


def ask_one() -> None:
    """한 문항만 물어보기: 공식 평가와 같은 POST /agent/invoke로 보내고 답·인용·지연·토큰을 보여 준다."""
    st.markdown(theme.sec("한 문항만 물어보기"), unsafe_allow_html=True)
    a, b = st.columns([9, 1], vertical_alignment="center")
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
        if res.get("error"):
            st.error(f"요청 실패: {res['error']}")
        theme.html(f'<div class="grid2" style="margin-top:10px"><div><div class="muted">질문 · {escape(asked)}</div>'
                   + theme.raw_html(body.get("answer") or "") + "</div><div>"
                   + theme.chips_html([view.status_of(res), f"{res.get('latency_ms', 0) / 1000:.1f}초",
                                       f"토큰 {usage.get('total_tokens', 0):,}" if usage else "토큰 -"], "cyan")
                   + theme.chips_html(dash.evidence_labels(body.get("evidence") or []) or ["인용 없음"])
                   + theme.chips_html([f"{i} {dash.short_chunk(c)}"
                                       for i, c in enumerate((body.get("retrieved_chunk_ids") or [])[:5], 1)])
                   + "</div></div>")


# ── 실행 기록 ───────────────────────────────────────────────────────────────
if not runs:
    st.info("아직 실행 기록이 없어요. 세트를 골라 실행하세요.")
    ask_one()
    st.stop()


def frac(a, n) -> str:
    return "-" if not n else f"{a:g}/{n}"


def sums(sc: dict) -> dict:
    t = lambda k: sum(s.get(k) or 0 for s, _ in sc.values())
    return {"a": t("answer"), "an": t("answer_graded_n"), "e": t("evidence"), "en": t("evidence_n")}


def prev_of(run: dict, stem: str) -> dict | None:
    """run보다 앞선 실행 중 같은 세트를 돌린 가장 최근 것."""
    older = [r for r in runs if r["created"] <= run["created"] and r["id"] != run["id"]]
    return next((r for r in older if stem in r.get("sets", [])), None)


def changes_of(run: dict, sc: dict) -> dict[str, str]:
    out = {}
    for stem, (_, rows) in sc.items():
        p = prev_of(run, stem)
        psc = scored(p["id"], p) if p else {}
        out.update(testrun.changes(rows, psc[stem][1] if stem in psc else None))
    return out


def reason(r: dict) -> str:
    return r.get("answer_reason") or ("" if not dash.is_miss(r) else dash.verdict(r)[0])


def run_body(run: dict, sc: dict) -> str:
    recs = [x for rs in records(run["id"]).values() for x in rs]
    n_ok = sum(x.get("status") in ("OK", "NO_EVIDENCE") for x in recs)
    left = ('<div class="lbl"><span>요약</span></div>'
            + theme.chips_html([f"runs/tests/{run['id']}/", f"청크 {run.get('chunks') or '-'}",
                                f"status OK {n_ok}/{len(recs)}", f"범위 {testrun.SCOPES.get(run['scope'])}",
                                f"commit {run.get('commit') or '-'}", run["base_url"]])
            + '<div class="lbl"><span>세트별 · 정답 · 근거</span></div>'
            + "".join(f'<div class="kv"><span>{escape(title(s))}</span><span class="num">{frac(v["answer"], v["answer_graded_n"])}</span>'
                      f'<span class="num" style="color:#9097B6">{frac(v["evidence"], v["evidence_n"])}</span></div>'
                      for s, (v, _) in sc.items()))
    ch = changes_of(run, sc)
    miss = [r for _, rows in sc.values() for r in rows if dash.is_miss(r)]
    lines = "".join(f'<div class="chg"><span class="id">{escape(r["question_id"])}</span>'
                    f'<span class="c">{escape(reason(r))}</span>'
                    f'<span class="s" style="color:{CHANGE_COLOR.get(ch.get(r["question_id"]), theme.MUTED)}">'
                    f'{escape(ch.get(r["question_id"], ""))}</span></div>' for r in miss[:12])
    right = ('<div class="lbl"><span>틀린 문항 · 직전 실행 대비</span></div>'
             + (lines or '<div class="muted">틀린 문항이 없어요.</div>')
             + (f'<div class="muted">외 {len(miss) - 12}문항</div>' if len(miss) > 12 else "")
             + f'<a class="linkbtn" href="?shown={escape(run["id"])}" target="_self">이 실행 결과 전체 보기 ↓</a>')
    return f'<div class="grid2e"><div>{left}</div><div>{right}</div></div>'


shown_id = st.query_params.get("shown")
shown = next((r for r in runs if r["id"] == shown_id), runs[0])
hist = []
for run in runs[:30]:
    sc = scored(run["id"], run)
    t = sums(sc)
    m = dash.test_metrics([s for s, _ in sc.values()])
    rep = run.get("repeat") or 1
    names = " + ".join(title(s).split(" · ")[-1] for s in run["sets"])
    hist.append({"cells": [f'<span class="num">{escape(run["created"][5:].replace("-", "/"))}</span>',
                           f'<span class="q">{escape(names)}</span> <span class="muted">· {run["n"] // rep}문항 × '
                           + (f"{rep}회 다수결" if rep > 1 else "1회") + "</span>",
                           f'<span class="m hit">{escape((run.get("chunks") or "-").split(" ·")[0])}</span>',
                           f'<span class="num">{frac(t["a"], t["an"])}</span>', f'<span class="num">{frac(t["e"], t["en"])}</span>',
                           f'<span class="m">{"-" if m["P95_ms"] is None else f"{round(m["P95_ms"]):,} ms"}</span>'],
                 "body": run_body(run, sc), "open": run["id"] == shown["id"] and run is runs[0]})
theme.html(theme.fold("실행 기록", "실행할 때마다 한 줄씩 쌓여요 · 누르면 펼쳐져요", f"{len(runs)}건 · runs/tests/",
                      theme.table("110px minmax(0,1fr) 80px 80px 80px 90px",
                                  ["시각", "세트", "청크", "Answer", "Evidence", "P95"], hist, right=frozenset({3, 4, 5}))))

# ── 선택한 실행의 결과 ─────────────────────────────────────────────────────
sc = scored(shown["id"], shown)
same = next((r for r in runs if r["created"] < shown["created"] and r["sets"] == shown["sets"]), None)
h, r_ = st.columns([3, 2], vertical_alignment="bottom")
h.markdown(theme.sec("결과", " · " + ", ".join(title(s) for s in shown["sets"])), unsafe_allow_html=True)
base_txt = f"직전 실행 {same.get('chunks') or '-'} · {same['id']}" if same else "없음"
r_.markdown('<div class="right">' + theme.chips_html([f"청크 {shown.get('chunks') or '-'}"], "cyan")
            + f'<span class="muted">비교 기준: {escape(base_txt)}</span></div>', unsafe_allow_html=True)

set_rows = []
for s, (v, rows) in sc.items():
    pa = None if not v["answer_graded_n"] else 100 * v["answer"] / v["answer_graded_n"]
    for qid, (found, total) in v["separate_evidence"].items():
        st.caption(f"{title(s)} · {qid} 별도 근거 {found}/{total}쪽 (앞 5개 인용)")
    pe = None if not v["evidence_n"] else 100 * v["evidence"] / v["evidence_n"]
    cell = lambda a, n_, p: (f'<div class="sbar"><span class="num">{frac(a, n_)}'
                             + (f" · {p:.1f}%" if p is not None else "") + f"</span>{theme.bar_html(p)}</div>")
    set_rows.append({"cells": [f'<div class="q">{escape(title(s))}</div><div class="muted mono">{escape(stem_name(s))}</div>',
                               cell(v["answer"], v["answer_graded_n"], pa), cell(v["evidence"], v["evidence_n"], pe),
                               f'<span class="num">{len(rows)}</span>']})
theme.html(theme.table("minmax(0,1.4fr) minmax(0,1.2fr) minmax(0,1.2fr) 60px", ["세트별", "정답", "근거", "문항"],
                       set_rows, right=frozenset({3})))

cur_m = dash.test_metrics([s for s, _ in sc.values()])
pending = sum(s["answer_ungraded_n"] for s, _ in sc.values())
if pending:
    st.info(f"답변 {pending}문항이 미채점입니다. 사실별 검토를 마친 뒤 최종 점수를 확정하세요.")
prev_m = dash.test_metrics([s for s, _ in scored(same["id"], same).values()]) if same else None
ch = changes_of(shown, sc)
better = sum(v == "고쳐짐" for v in ch.values())
worse = sum(v == "새로 틀림" for v in ch.values())
tiles = dash.metric_tiles(cur_m, prev_m, since="같은 세트 직전 대비")
tiles.append({"label": "바뀐 문항", "value": better + worse, "pct": 100 * worse / max(1, better + worse),
              "color": theme.FAIL, "delta": f"좋아짐 {better} · 나빠짐 {worse}", "good": None})
theme.html(theme.tiles_html(tiles))
theme.muted("Composite는 Day-3 공지 비율(Answer 70 · Evidence 30)로 계산한 참고값이에요. P95는 세트별 P95 중 가장 큰 값(평가기 왕복)이에요.")

flt = st.segmented_control("문항", ["전체", "틀린 것"], default="전체", label_visibility="collapsed") or "전체"
recs_by = records(shown["id"])
all_rids = tuple(r["request_id"] for rs in recs_by.values() for r in rs)
logs = logs_for(shown["id"], all_rids, shown.get("started_ts", 0) - 5)
gold_by = {g["question_id"]: g for rs in G.values() for g in rs}
tally = hits(shown["id"], shown) if (shown.get("repeat") or 1) > 1 else {}


def q_body(stem: str, r: dict, rec: dict, uid: str) -> str:
    resp = rec.get("response") or {}
    gold = gold_by.get(r["question_id"], {})
    a_n = tally.get(stem, {}).get(r["question_id"])
    ans = (f'<div class="grid2"><div><div class="lbl"><span>답변 원문</span><span>{len(resp.get("answer") or ""):,}자</span></div>'
           f'{theme.raw_html(resp.get("answer") or "")}</div><div><div class="lbl"><span>인용 · 정답표 기준</span></div>'
           + theme.chips_html(dash.evidence_labels(resp.get("evidence") or []) or ["인용 없음"])
           + theme.chips_html(dash.evidence_labels(gold.get("gold") or []) or ["거부형 (정답 쪽 없음)"], "cyan")
           + (f'<div class="note">{escape(gold["reference_answer"])}</div>' if gold.get("reference_answer") else "")
           + (f'<div class="muted mono">{a_n[1]}회 중 {a_n[0]}회 정답</div>' if a_n else "") + "</div></div>")
    lg = logs.get(rec.get("request_id"), {})
    srv_rec = lg.get("record") or {}
    log = (theme.chips_html(dash.log_chips(lg.get("record"), rec.get("request_id")))
           + theme.chips_html(([f"재작성 {srv_rec['rewrite']}"] if srv_rec.get("rewrite") else [])
                              + (["모델 " + (", ".join(srv_rec["products"]) or "인식 못 함")]
                                 if srv_rec.get("products") is not None else []))
           + theme.stages_html(dash.stage_rows(lg.get("stages") or [], gold.get("gold")))
           + ("" if lg.get("record") else '<div class="muted">서버 로그를 못 찾았어요. 서버를 이 저장소 폴더에서 켜야 '
                                           'runs/에 남은 기록을 읽을 수 있어요.</div>'))
    return theme.tabs(uid, [("답변", ans), ("실행 로그", log), ("원본 JSON", theme.pre_json({"eval": rec, "server": lg.get("record")}))])


q_rows = []
for stem, (_, rows) in sc.items():
    rec_by = {x["question_id"]: x for x in recs_by.get(stem, [])}
    for i, r in enumerate(rows):
        if flt == "틀린 것" and not dash.is_miss(r):
            continue
        v, kind = dash.verdict(r)
        rec = rec_by.get(r["question_id"], {})
        q_rows.append({"cells": [f'<span class="m">{escape(r["question_id"])}</span>', theme.kind_dot(kind, v),
                                 f'<span class="q">{escape(rec.get("question", ""))}</span>',
                                 f'<span class="muted">{escape(reason(r) or "—")}</span>'],
                       "body": q_body(stem, r, rec, f"q-{stem}-{i}")})
theme.html(theme.table("110px 110px minmax(0,1fr) 220px", ["ID", "판정", "질문", "이유"], q_rows)
           if q_rows else '<div class="muted">틀린 문항이 없어요.</div>')

ask_one()

"""평가 결과 페이지(#27)의 화면 밖 로직: 실행 로그 찾기, 정답표 자동 선택, 채점·비교.

채점 규칙은 eval/metrics.py, 비교는 eval/compare_runs.py를 그대로 쓴다 (CLI와 같은 숫자).
"""
from __future__ import annotations

import html
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
import compare_runs  # noqa: E402
import metrics  # noqa: E402

RUNS_DIR = ROOT / "runs"
GOLD_DIR = ROOT / "eval"
GOLD_NAMES = {
    "dev_gold": "공개 DEV 10",
    "holdout_gold": "확인용 H 14",
    "practice_gold": "연습 P 20",
    "qsg_selfcheck_gold": "QSG 평이형 QG 50",
    "qsg_user_gold": "QSG 사용자형 QS 50",
    "qsg_vague_gold": "QSG 모호형 QV 50",
}


def load_golds(gold_dir: Path = GOLD_DIR) -> dict[str, list[dict]]:
    out = {}
    for stem in GOLD_NAMES:
        p = gold_dir / f"{stem}.jsonl"
        if p.exists():
            out[stem] = metrics.load_jsonl(p)
    return out


def read_run(path: Path) -> list[dict]:
    try:
        return [metrics.normalize_record(r) for r in metrics.load_jsonl(path)]
    except (OSError, ValueError):
        return []


def matched(gold_rows: list[dict], records: list[dict]) -> int:
    return sum(1 for g in gold_rows if metrics.match_record(g, records) is not None)


def guess_gold(records: list[dict], golds: dict[str, list[dict]]) -> tuple[str | None, int]:
    """기록과 가장 많이 맞는 정답표와 그 문항 수. 하나도 안 맞으면 (None, 0)."""
    best, n = None, 0
    for stem, rows in golds.items():
        m = matched(rows, records)
        if m > n:
            best, n = stem, m
    return best, n


def list_runs(golds: dict[str, list[dict]], runs_dir: Path = RUNS_DIR) -> list[dict]:
    """정답표와 맞는 실행 로그만, 최근 수정 순."""
    out = []
    for p in sorted(runs_dir.glob("*.jsonl"), key=lambda x: x.stat().st_mtime, reverse=True):
        if p.name.endswith(".retrieval.jsonl"):
            continue
        recs = read_run(p)
        if not any("response" in r for r in recs):  # 검색만 기록한 로그(retrieval_*)는 채점 대상 아님
            continue
        stem, n = guess_gold(recs, golds)
        if stem:
            out.append({"path": p, "name": p.stem, "gold": stem, "matched": n, "total": len(golds[stem])})
    # 평가기 로그를 앞에, 서버 로그(server-*, *-server-*)는 뒤에 둔다. 서버 로그는 여러 세트가 섞일 수 있다.
    return sorted(out, key=lambda r: "server" in r["name"])


def score(gold_rows: list[dict], records: list[dict]) -> tuple[dict, list[dict]]:
    return metrics.evaluate(gold_rows, records, metrics.load_chunk_meta(metrics.DEFAULT_CHUNKS))


def summary_cards(s: dict) -> list[tuple[str, str]]:
    def frac(a, n):
        return "-" if not n else f"{a:g}/{n}"
    ms = lambda v: "-" if v is None else f"{v / 1000:.1f}초"
    return [
        ("Hit@5", frac(s["hit5"], s["answerable_n"])),
        ("Evidence", frac(s["evidence"], s["answerable_n"])),
        ("Answer", frac(s["answer"], s["answer_graded_n"])),
        ("올바른 거부", frac(s["abstention"], s["negative_n"])),
        ("P50 / P95", f"{ms(s['p50_ms'])} / {ms(s['p95_ms'])}"),
        ("토큰", f"{s['tokens_total']:,}"),
    ]


def misses(rows: list[dict]) -> list[dict]:
    """만점이 아닌 문항 (정답형은 Answer·Evidence·Hit@5 중 하나라도 0, 거부형은 잘못 답함)."""
    out = []
    for r in rows:
        if r["answerable"]:
            bad = [k for k, v in (("Hit@5", r["hit5"]), ("Evidence", r["evidence"]), ("Answer", r["answer"]))
                   if v == 0]
        else:
            bad = [] if r["abstention_ok"] else ["거부해야 하는데 답함"]
        if r["status"] not in ("OK", "NO_EVIDENCE"):
            bad.insert(0, r["status"])
        if bad:
            out.append({"문항": r["question_id"], "문제": ", ".join(bad), "답변": r["answer_text"][:120]})
    return out


def compare(gold_rows: list[dict], before: list[dict], after: list[dict], title: str) -> tuple[str, int]:
    sb, sa, changes = compare_runs.compare(gold_rows, before, after,
                                           metrics.load_chunk_meta(metrics.DEFAULT_CHUNKS))
    return compare_runs.render(title, sb, sa, changes), sum(1 for c in changes if c["worse"])


def dumps_rows(rows: list[dict]) -> str:
    return "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)


# ── 보기 편한 화면용 (11/24): 실행 정보, 실패 유형, 틀린 문항 상세, 실행 이력, HTML 표 ─────────────
# Streamlit의 st.dataframe·차트는 pyarrow가 필요한데 이 PC에서는 스마트 앱 제어가 pyarrow DLL을 막아,
# 표는 HTML로 그린다 (requirements.txt 주석).

TYPE_NAMES = {"answerable": "정답형", "no_evidence": "근거 없음", "out_of_scope": "범위 밖"}
FAIL_KINDS = ("검색 실패", "근거 실패", "답변 실패", "답할 수 있는데 거부", "거부해야 하는데 답함", "오류·누락")


def run_info(path: Path, records: list[dict]) -> dict:
    """로그 첫 기록과 파일 시각으로 '어떤 실행인지'를 보여 준다. 없는 값은 '-'."""
    first = next((r for r in records if r.get("response") is not None), records[0] if records else {})
    usage = (first.get("response") or {}).get("usage") or {}
    try:
        when = time.strftime("%m-%d %H:%M", time.localtime(path.stat().st_mtime))
    except OSError:
        when = "-"
    commit = first.get("commit") or "-"
    return {"날짜": when.replace(" ", " "), "커밋": commit[:7] if commit != "-" else "-",
            "검색 모드": (first.get("config") or {}).get("mode") or "-",
            "생성 모델": usage.get("model") or "-", "기록 수": len(records)}


def fail_kinds(row: dict) -> list[str]:
    """한 문항이 틀린 이유 (화면의 필터·집계용). 만점이면 빈 목록."""
    if row["status"] in ("MISSING",) or (row["status"] not in ("OK", "NO_EVIDENCE") and not row["answer_text"]):
        return ["오류·누락"]
    if not row["answerable"]:
        return [] if row["abstention_ok"] else ["거부해야 하는데 답함"]
    if row["refused"]:
        return ["답할 수 있는데 거부"]
    out = []
    if row["hit5"] == 0:
        out.append("검색 실패")
    if row["evidence"] == 0:
        out.append("근거 실패")
    if row["answer"] == 0:
        out.append("답변 실패")
    return out


def fail_counts(rows: list[dict]) -> dict[str, int]:
    counts = {k: 0 for k in FAIL_KINDS}
    for r in rows:
        if r.get("excluded"):
            continue
        for k in fail_kinds(r):
            counts[k] += 1
    return counts


def _pages(items) -> list[tuple[str, int]]:
    return [(x["document_id"], x["pdf_page"]) for x in items]


def page_label(doc: str, page: int) -> str:
    short = {"MAN-INKJET-CVT830": "잉크젯 설명서", "MAN-LASER-CVL2508": "레이저 설명서",
             "QSG-INKJET-CVT830": "잉크젯 가이드", "QSG-LASER-CVL2480": "레이저 가이드"}
    return f"{short.get(doc, doc)} {page}쪽"


def detail(gold: dict, records: list[dict], meta: dict) -> dict:
    """틀린 문항을 볼 때 필요한 것: 질문·답 전문, 정답 쪽과 인용 쪽, 답에 없는 key, 검색 후보 중 정답 첫 순위."""
    rec = metrics.match_record(gold, records) or {}
    resp = rec.get("response") or {}
    text = resp.get("answer") or ""
    flat = metrics._norm(text)
    missing = [grp for grp in gold.get("key_any") or [] if not any(metrics._norm(k) in flat for k in grp)]
    options = gold.get("answer_options") or []
    if options and not any(all(any(metrics._norm(k) in flat for k in grp) for grp in o) for o in options):
        missing.append(["(대안 답 중 하나: " + " / ".join(" + ".join(g[0] for g in o) for o in options) + ")"])
    require_fail = bool(gold.get("require")) and not re.search(gold["require"], text, re.I | re.S)
    forbid_hit = [p for p in gold.get("forbid", []) if re.search(p, text, re.I)]
    gold_pages = {p for p in _pages(gold.get("gold") or []) if True}
    rank = None
    for i, cid in enumerate(resp.get("retrieved_chunk_ids") or [], 1):
        if metrics.chunk_pages(cid, meta) & gold_pages:
            rank = i
            break
    return {
        "question": gold.get("question", ""), "answer": text, "abstained": resp.get("abstained"),
        "gold_pages": [page_label(d, p) for d, p in sorted(gold_pages)],
        "evidence_sets": [" + ".join(page_label(d, p) for d, p in _pages(s)) for s in gold.get("evidence_sets") or []],
        "cited": [page_label(d, p) for d, p in _pages(resp.get("evidence") or []) if p is not None],
        "missing_keys": [" / ".join(grp) for grp in missing],
        "require_fail": require_fail, "forbid_hit": forbid_hit,
        "facts": gold.get("key_facts") or ([gold["reference_answer"]] if gold.get("reference_answer") else []),
        "first_gold_rank": rank, "candidates_n": len(resp.get("retrieved_chunk_ids") or []),
    }


def history(gold_stem: str, golds: dict[str, list[dict]], runs: list[dict]) -> list[dict]:
    """같은 정답표로 채점되는 실행들의 점수 (최신부터) — 제출 SHA를 고를 때 한눈에 비교."""
    out = []
    for r in runs:
        if r["gold"] != gold_stem:
            continue
        recs = read_run(r["path"])
        s, _ = score(golds[gold_stem], recs)
        info = run_info(r["path"], recs)
        out.append({"name": r["name"], **info, "s": s, "mtime": r["path"].stat().st_mtime})
    return sorted(out, key=lambda x: -x["mtime"])


def pct(a, n) -> str:
    return "-" if not n else f"{a:g}/{n} ({a / n:.0%})"


def frac(a, n) -> str:
    return "-" if not n else f"{a:g}/{n}"


def html_table(headers: list[str], rows: list[list], widths: list[str] | None = None) -> str:
    """이스케이프한 HTML 표. 셀 값이 ('ok'|'bad'|'warn', 글자) 튜플이면 색 배지로 그린다."""
    def cell(v):
        if isinstance(v, tuple):
            kind, s = v
            return f'<span class="b {kind}">{html.escape(str(s))}</span>'
        return html.escape("" if v is None else str(v))
    cols = "".join(f'<col style="width:{w}">' for w in widths) if widths else ""
    head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell(v)}</td>" for v in r) + "</tr>" for r in rows)
    return f'<table class="rt"><colgroup>{cols}</colgroup><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def mark(v) -> tuple[str, str] | str:
    if v is None:
        return "-"
    return ("ok", "O") if v == 1 else (("warn", "△") if v == 0.5 else ("bad", "X"))


def compare_detail(gold_rows: list[dict], before: list[dict], after: list[dict]) -> tuple[dict, dict, list[dict]]:
    """전후 점수 요약과 문항별 변화 목록 (화면에서 나빠진·좋아진 문항을 펼쳐 보기)."""
    return compare_runs.compare(gold_rows, before, after, metrics.load_chunk_meta(metrics.DEFAULT_CHUNKS))


def status_text(by_status: dict) -> str:
    names = {"OK": "답함", "NO_EVIDENCE": "거부", "MISSING": "로그에 없음"}
    return " · ".join(f"{names.get(k, k)} {v}" for k, v in sorted(by_status.items(), key=lambda x: -x[1]))

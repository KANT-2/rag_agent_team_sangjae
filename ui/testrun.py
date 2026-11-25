"""문항 테스트 실행: 고른 세트들을 /agent/invoke로 돌리고 기록·채점한다. Streamlit 없이 테스트한다.

기록 형식은 eval/run_eval.py와 같다 (metrics.evaluate로 그대로 채점).
청크 버전·커밋은 서버가 runs/에 남긴 본 기록의 config에서 읽는다 (서버를 이 저장소 폴더에서 켠 경우).
"""
from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Callable

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))
import run_eval  # noqa: E402

from ui import dash, data, results  # noqa: E402

SCOPES = {"all": "전체", "rand": "무작위 10", "miss": "지난번 틀린 것"}
REPEATS = {1: "1회", 3: "3회 다수결"}


def plan(golds: dict, stems: list[str], scope: str, missed: dict[str, set] | None = None) -> dict[str, list[dict]]:
    return {s: dash.pick_questions(golds[s], scope, (missed or {}).get(s)) for s in stems if s in golds}


def _record(run_id: str, stem: str, q: dict, res: dict, request_id: str, attempt: int = 1) -> dict:
    return {"request_id": request_id, "attempt": attempt, "question_id": q.get("question_id"), "question": q["question"],
            "products": q.get("products"), "commit": None,
            "config": {"mode": "dashboard", "set": stem, "run_id": run_id},
            "response": res["response"], "status": res["status"],
            "latency_ms": {"total": res["total_ms"], "retrieval": None, "rerank": None, "generation": None},
            "retry_count": res["retry_count"], "calls": [], "error": res["error"],
            "cache_hit": None, "rewrite": None}


def execute(base_url: str, todo: dict[str, list[dict]], scope: str, workers: int = 4, repeat: int = 1,
            on_progress: Callable[[int, int], None] | None = None, client: httpx.Client | None = None,
            runs_dir: Path = data.RUNS_DIR, tests_dir: Path = data.TESTS_DIR) -> dict:
    started = time.time()
    run_id = "test-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    # 반복 실행: 같은 문항을 repeat번 보내고 채점 때 다수결로 하나를 고른다 (생성이 실행마다 흔들리는 것 줄이기)
    jobs = [(stem, q, f"{run_id}-{stem}-{q.get('question_id')}" + (f"-r{k}" if repeat > 1 else ""), k)
            for stem, qs in todo.items() for q in qs for k in range(1, repeat + 1)]
    out: dict[str, dict] = {}
    own = client is None
    client = client or httpx.Client()
    try:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futs = {pool.submit(run_eval.call_invoke, client, base_url, q["question"], rid): (stem, q, rid, k)
                    for stem, q, rid, k in jobs}
            for done, f in enumerate(as_completed(futs), 1):
                stem, q, rid, k = futs[f]
                out[rid] = _record(run_id, stem, q, f.result(), rid, k)
                if on_progress:
                    on_progress(done, len(jobs))
    finally:
        if own:
            client.close()
    records = {stem: [out[rid] for s, _, rid, _ in jobs if s == stem] for stem in todo}
    logs = data.server_log([rid for _, _, rid, _ in jobs], runs_dir, since=started - 5)
    server = next((v["record"] for v in logs.values() if v["record"]), None) or {}
    cfg = server.get("config") or {}
    run = {"id": run_id, "created": datetime.now().strftime("%Y-%m-%d %H:%M"), "started_ts": started,
           "sets": list(todo), "scope": scope, "base_url": base_url, "n": len(jobs), "repeat": repeat,
           "index_version": cfg.get("index_version"), "chunks": data._chunks_label(cfg.get("index_version")),
           "commit": (server.get("commit") or "")[:7] or None}
    data.save_test_run(run, records, tests_dir)
    return run


def score_run(run: dict, golds: dict, tests_dir: Path = data.TESTS_DIR) -> dict[str, tuple[dict, list[dict]]]:
    """세트별 (요약, 문항 행). 실행 때 고른 문항만 채점한다 (무작위·틀린 것 실행은 그 문항이 분모)."""
    out = {}
    for stem, recs in data.test_records(run["id"], tests_dir).items():
        if stem not in golds or not recs:
            continue
        ids = {r["question_id"] for r in recs}
        gold_rows = [g for g in golds[stem] if g["question_id"] in ids]
        out[stem] = results.score(gold_rows, majority(gold_rows, [results.metrics.normalize_record(r) for r in recs]))
    return out


def majority(gold_rows: list[dict], recs: list[dict]) -> list[dict]:
    """같은 문항을 여러 번 돌렸으면 다수결: 맞은 횟수가 과반이면 맞은 응답, 아니면 틀린 응답 하나를 대표로 남긴다."""
    by_q: dict[str, list[dict]] = {}
    for r in recs:
        by_q.setdefault(r.get("question_id"), []).append(r)
    if all(len(v) == 1 for v in by_q.values()):
        return recs
    gold_by = {g["question_id"]: g for g in gold_rows}
    chosen = []
    for qid, rs in by_q.items():
        if len(rs) == 1 or qid not in gold_by:
            chosen.append(rs[0])
            continue
        miss = [dash.is_miss(results.score([gold_by[qid]], [r])[1][0]) for r in rs]
        majority_miss = sum(miss) * 2 > len(rs)
        chosen.append(next(r for r, m in zip(rs, miss) if m == majority_miss))
    return chosen


def missed_latest(runs: list[dict], golds: dict, tests_dir: Path = data.TESTS_DIR) -> dict[str, set]:
    """세트마다 그 세트를 돌린 가장 최근 실행에서 틀린 문항 ID."""
    out: dict[str, set] = {}
    for run in runs:  # 최근 순
        need = [s for s in run.get("sets", []) if s not in out]
        if not need:
            continue
        for stem, (_, rows) in score_run(run, golds, tests_dir).items():
            if stem in need:
                out[stem] = {r["question_id"] for r in rows if dash.is_miss(r)}
    return out


def changes(rows: list[dict], prev_rows: list[dict] | None) -> dict[str, str]:
    """문항 ID → '새로 틀림' / '그대로' / '고쳐짐' (직전 실행에 같은 문항이 없으면 표시 없음)."""
    prev = {r["question_id"]: dash.is_miss(r) for r in prev_rows or []}
    out = {}
    for r in rows:
        q = r["question_id"]
        if q not in prev:
            continue
        now = dash.is_miss(r)
        if now and not prev[q]:
            out[q] = "새로 틀림"
        elif now:
            out[q] = "그대로"
        elif prev[q]:
            out[q] = "고쳐짐"
    return out


def attempt_hits(run: dict, golds: dict, tests_dir: Path = data.TESTS_DIR) -> dict[str, dict[str, tuple[int, int]]]:
    """반복 실행에서 문항별 (맞은 횟수, 보낸 횟수). 회차(attempt)마다 한 번씩만 채점한다."""
    out: dict[str, dict[str, tuple[int, int]]] = {}
    for stem, recs in data.test_records(run["id"], tests_dir).items():
        if stem not in golds or not recs:
            continue
        by_k: dict[int, list[dict]] = {}
        for r in recs:
            by_k.setdefault(r.get("attempt") or 1, []).append(results.metrics.normalize_record(r))
        tally: dict[str, list[int]] = {}
        for rs in by_k.values():
            ids = {r["question_id"] for r in rs}
            for row in results.score([g for g in golds[stem] if g["question_id"] in ids], rs)[1]:
                t = tally.setdefault(row["question_id"], [0, 0])
                t[0] += 0 if dash.is_miss(row) else 1
                t[1] += 1
        out[stem] = {q: (a, n) for q, (a, n) in tally.items()}
    return out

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


def plan(golds: dict, stems: list[str], scope: str, missed: dict[str, set] | None = None) -> dict[str, list[dict]]:
    return {s: dash.pick_questions(golds[s], scope, (missed or {}).get(s)) for s in stems if s in golds}


def _record(run_id: str, stem: str, q: dict, res: dict, request_id: str) -> dict:
    return {"request_id": request_id, "question_id": q.get("question_id"), "question": q["question"],
            "products": q.get("products"), "commit": None,
            "config": {"mode": "dashboard", "set": stem, "run_id": run_id},
            "response": res["response"], "status": res["status"],
            "latency_ms": {"total": res["total_ms"], "retrieval": None, "rerank": None, "generation": None},
            "retry_count": res["retry_count"], "calls": [], "error": res["error"],
            "cache_hit": None, "rewrite": None}


def execute(base_url: str, todo: dict[str, list[dict]], scope: str, workers: int = 4,
            on_progress: Callable[[int, int], None] | None = None, client: httpx.Client | None = None,
            runs_dir: Path = data.RUNS_DIR, tests_dir: Path = data.TESTS_DIR) -> dict:
    started = time.time()
    run_id = "test-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    jobs = [(stem, q, f"{run_id}-{stem}-{q.get('question_id')}") for stem, qs in todo.items() for q in qs]
    out: dict[str, dict] = {}
    own = client is None
    client = client or httpx.Client()
    try:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futs = {pool.submit(run_eval.call_invoke, client, base_url, q["question"], rid): (stem, q, rid)
                    for stem, q, rid in jobs}
            for done, f in enumerate(as_completed(futs), 1):
                stem, q, rid = futs[f]
                out[rid] = _record(run_id, stem, q, f.result(), rid)
                if on_progress:
                    on_progress(done, len(jobs))
    finally:
        if own:
            client.close()
    records = {stem: [out[rid] for s, _, rid in jobs if s == stem] for stem in todo}
    logs = data.server_log([rid for _, _, rid in jobs], runs_dir, since=started - 5)
    server = next((v["record"] for v in logs.values() if v["record"]), None) or {}
    cfg = server.get("config") or {}
    run = {"id": run_id, "created": datetime.now().strftime("%Y-%m-%d %H:%M"), "started_ts": started,
           "sets": list(todo), "scope": scope, "base_url": base_url, "n": len(jobs),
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
        out[stem] = results.score(gold_rows, [results.metrics.normalize_record(r) for r in recs])
    return out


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

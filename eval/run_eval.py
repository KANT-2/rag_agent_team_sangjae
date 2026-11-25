"""DEV 문항으로 /agent/invoke를 호출해 실행 로그를 남긴다 (#24).

사용:
    python eval/run_eval.py                                  # http://localhost:8000, eval/dev_gold.jsonl
    python eval/run_eval.py --base-url https://xxx.trycloudflare.com --mode hybrid --note "B Hybrid 첫 점수"

하는 일
- 문항을 순서대로 호출한다. 문항당 60초(재시도 포함), 연결 실패·5xx만 1회 재시도한다.
- 문항마다 runs/<run_id>.jsonl에 한 줄을 남긴다 (docs/interfaces.md 4절).
- 응답 형식·상태·지연을 요약하고 experiments/score_log.md에 한 줄을 추가한다.

주의
- 여기서 기록하는 status는 평가기(클라이언트)가 본 상태다. abstained=true면 NO_EVIDENCE로 적는다.
  서버 내부 오류로 거부한 경우도 같은 모양이므로, 정확한 원인은 같은 request_id의 서버 로그로 확인한다.
- 문항에 type(정답표 형식)이 있으면 실행 후 eval/metrics.py로 Hit@5·Evidence·Answer를 계산해
  runs/<run_id>.report.md를 쓰고 score_log 칸을 채운다 (#26).
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metrics  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TIME_LIMIT_S = 60.0
MAX_RETRIES = 1  # 연결 실패·5xx에 한해 1회


def load_questions(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, timeout=5, check=True).stdout.strip()
    except Exception:
        return None


def call_invoke(client: httpx.Client, base_url: str, question: str, request_id: str,
                time_limit_s: float = TIME_LIMIT_S, max_retries: int = MAX_RETRIES) -> dict:
    """한 문항을 호출한다. 시간 제한은 재시도까지 포함한 전체 시간이다."""
    url = base_url.rstrip("/") + "/agent/invoke"
    started = time.perf_counter()
    retries, error = 0, None

    while True:
        remaining = time_limit_s - (time.perf_counter() - started)
        if remaining <= 0:
            return _result(None, "TIMEOUT", {"stage": "http", "type": "Timeout", "message": f">{time_limit_s}s"},
                           retries, started)
        try:
            r = client.post(url, json={"question": question, "request_id": request_id}, timeout=remaining)
        except httpx.TimeoutException:
            return _result(None, "TIMEOUT", {"stage": "http", "type": "Timeout", "message": f">{time_limit_s}s"},
                           retries, started)
        except httpx.TransportError as e:  # 연결 실패 등 → 재시도 대상
            error = {"stage": "http", "type": type(e).__name__, "message": str(e)[:300]}
            if retries < max_retries:
                retries += 1
                continue
            return _result(None, "GENERATION_ERROR", error, retries, started)

        if r.status_code >= 500:
            error = {"stage": "http", "type": "HTTPStatus", "message": str(r.status_code)}
            if retries < max_retries:
                retries += 1
                continue
            return _result(None, "GENERATION_ERROR", error, retries, started)
        if r.status_code != 200:
            return _result(None, "GENERATION_ERROR",
                           {"stage": "http", "type": "HTTPStatus", "message": str(r.status_code)}, retries, started)

        try:
            body = r.json()
        except ValueError as e:
            return _result(None, "GENERATION_ERROR",
                           {"stage": "response_format", "type": "JSONDecodeError", "message": str(e)[:300]},
                           retries, started)
        problems = check_response_format(body, len(r.content))
        if problems:
            return _result(body, "GENERATION_ERROR",
                           {"stage": "response_format", "type": "FormatError", "message": "; ".join(problems)},
                           retries, started)
        status = "NO_EVIDENCE" if body.get("abstained") is True else "OK"
        return _result(body, status, None, retries, started)


def check_response_format(body, size_bytes: int) -> list[str]:
    """공식 규격(docs/interfaces.md 3절) 위반을 찾는다."""
    problems = []
    if not isinstance(body, dict):
        return ["응답이 JSON 객체가 아님"]
    if not isinstance(body.get("answer"), str) or not body["answer"].strip():
        problems.append("answer가 비었거나 문자열이 아님")
    ev = body.get("evidence")
    if not isinstance(ev, list):
        problems.append("evidence가 배열이 아님")
    else:
        for i, e in enumerate(ev):
            if not isinstance(e, dict) or not e.get("document_id"):
                problems.append(f"evidence[{i}]에 document_id 없음")
            elif e.get("pdf_page") is not None and not isinstance(e["pdf_page"], int):
                problems.append(f"evidence[{i}].pdf_page가 정수가 아님")
    if "abstained" in body and not isinstance(body["abstained"], bool):
        problems.append("abstained가 bool이 아님")
    ids = body.get("retrieved_chunk_ids")
    if ids is not None and (not isinstance(ids, list) or len(ids) > 20):
        problems.append("retrieved_chunk_ids가 배열이 아니거나 20개 초과")
    if size_bytes > 64 * 1024:
        problems.append(f"응답 크기 {size_bytes}B > 64KB")
    problems += check_usage(body.get("usage"))
    return problems


OFFICIAL_MODEL = "gpt-6-luna"
OFFICIAL_EMBEDDING_MODEL = "text-embedding-3-small"


def check_usage(usage) -> list[str]:
    """API 규격 v2 usage (11/24 09:00부터 사전 테스트 필수, #41)."""
    if not isinstance(usage, dict):
        return ["usage 없음"]
    problems = []
    if usage.get("model") != OFFICIAL_MODEL:
        problems.append(f"usage.model이 {OFFICIAL_MODEL}이 아님: {usage.get('model')!r}")
    if usage.get("embedding_model") != OFFICIAL_EMBEDDING_MODEL:
        problems.append(f"usage.embedding_model이 {OFFICIAL_EMBEDDING_MODEL}이 아님: {usage.get('embedding_model')!r}")
    toks = {}
    for k in ("input_tokens", "output_tokens", "total_tokens"):
        v = usage.get(k)
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            problems.append(f"usage.{k}가 0 이상 정수가 아님: {v!r}")
        else:
            toks[k] = v
    if not isinstance(usage.get("cache_hit"), bool):
        problems.append(f"usage.cache_hit가 불리언이 아님: {usage.get('cache_hit')!r} (11/24 09:00부터 필수)")
    if len(toks) == 3 and toks["total_tokens"] != toks["input_tokens"] + toks["output_tokens"]:
        problems.append("usage.total_tokens ≠ input_tokens + output_tokens")
    return problems


def _result(response, status, error, retries, started) -> dict:
    return {"response": response, "status": status, "error": error, "retry_count": retries,
            "total_ms": round((time.perf_counter() - started) * 1000, 1)}


def percentile(values: list[float], p: float) -> float | None:
    """nearest-rank 방식 백분위."""
    if not values:
        return None
    s = sorted(values)
    return s[max(0, math.ceil(p / 100 * len(s)) - 1)]


def run(questions: list[dict], base_url: str, run_id: str, runs_dir: Path, config: dict,
        client: httpx.Client, commit: str | None) -> list[dict]:
    runs_dir.mkdir(parents=True, exist_ok=True)
    out_path = runs_dir / f"{run_id}.jsonl"
    records = []
    with out_path.open("a", encoding="utf-8") as f:
        for q in questions:
            qid = q.get("question_id")
            request_id = f"{run_id}-{qid}"
            res = call_invoke(client, base_url, q["question"], request_id)
            rec = {
                "request_id": request_id,
                "question_id": qid,
                "question": q["question"],
                "products": q.get("products"),
                "commit": commit,
                "config": config,
                "response": res["response"],
                "status": res["status"],
                "latency_ms": {"total": res["total_ms"], "retrieval": None, "rerank": None, "generation": None},
                "retry_count": res["retry_count"],
                "calls": [],
                "error": res["error"],
                "cache_hit": None,
                "rewrite": None,
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            records.append(rec)
            print(f"  {qid:<24} {res['status']:<17} {res['total_ms']:>8.1f} ms")
    return records


def summarize(records: list[dict]) -> dict:
    by_status: dict[str, int] = {}
    for r in records:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
    completed = [r["latency_ms"]["total"] for r in records if r["response"] is not None and r["error"] is None]
    return {
        "n": len(records),
        "by_status": by_status,
        "completed_n": len(completed),
        "p50_ms": percentile(completed, 50),
        "p95_ms": percentile(completed, 95),
        "max_ms": max(completed) if completed else None,
        "format_errors": sum(1 for r in records if (r["error"] or {}).get("stage") == "response_format"),
    }


SCORE_LOG_HEADER = """# score_log

실행·제출 기록. 한 줄 = 한 번의 실행. 바꾼 것은 한 번에 하나만 적는다.
Hit@5·Answer는 eval/metrics.py가 채운다 (정답형 분모, Answer는 자동 채점 가능한 문항만). 지연은 완료 응답 기준 nearest-rank.

| 날짜 | run_id / 태그 | commit | 바꾼 것 1개 | 조건(mode) | 정상/거부/실패 | Hit@5 | Answer | P50 / P95 (ms) | 메모 |
|---|---|---|---|---|---|---|---|---|---|
"""


def append_score_log(path: Path, run_id: str, commit: str | None, mode: str, note: str, s: dict,
                     hit5: str = "-", answer: str = "-") -> None:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(SCORE_LOG_HEADER, encoding="utf-8")
    ok = s["by_status"].get("OK", 0)
    abst = s["by_status"].get("NO_EVIDENCE", 0)
    fail = s["n"] - ok - abst
    p50 = "-" if s["p50_ms"] is None else f"{s['p50_ms']:.0f}"
    p95 = "-" if s["p95_ms"] is None else f"{s['p95_ms']:.0f}"
    row = (f"| {datetime.now().strftime('%m-%d %H:%M')} | {run_id} | {(commit or '-')[:7]} | {note or '-'} "
           f"| {mode} | {ok}/{abst}/{fail} | {hit5} | {answer} | {p50} / {p95} (n={s['completed_n']}) | |\n")
    with path.open("a", encoding="utf-8") as f:
        f.write(row)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="DEV 문항으로 /agent/invoke 평가 실행 (#24)")
    ap.add_argument("--base-url", default="http://localhost:8000")
    ap.add_argument("--questions", default=str(ROOT / "eval" / "dev_gold.jsonl"))
    ap.add_argument("--mode", default="stub", help="검색 구성 표시 (vector / hybrid / rerank / stub)")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--runs-dir", default=str(ROOT / "runs"))
    ap.add_argument("--score-log", default=str(ROOT / "experiments" / "score_log.md"))
    ap.add_argument("--no-score-log", action="store_true")
    ap.add_argument("--note", default="", help="이번 실행에서 바꾼 것 1개")
    a = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    qpath = Path(a.questions)
    if not qpath.exists():
        qpath = ROOT / "eval" / "dev_gold.example.jsonl"
        print(f"[경고] {a.questions} 이 없어 예시 문항으로 실행합니다: {qpath.name}")
    questions = load_questions(qpath)

    run_id = a.run_id or f"eval-{a.mode}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    commit = git_commit()
    config = {"mode": a.mode, "base_url": a.base_url, "questions": qpath.name}

    print(f"run_id={run_id}  문항 {len(questions)}개  → {a.base_url}")
    with httpx.Client() as client:
        records = run(questions, a.base_url, run_id, Path(a.runs_dir), config, client, commit)

    s = summarize(records)
    print(f"\n상태별: {s['by_status']}  형식 오류: {s['format_errors']}")
    print(f"지연(완료 {s['completed_n']}건, nearest-rank): P50 {s['p50_ms']} ms / P95 {s['p95_ms']} ms / 최대 {s['max_ms']} ms")
    print(f"로그: {Path(a.runs_dir) / (run_id + '.jsonl')}")
    hit5 = answer = "-"
    if questions and all("type" in q for q in questions):
        m, rows = metrics.evaluate(questions, records, metrics.load_chunk_meta(metrics.DEFAULT_CHUNKS))
        hit5, answer = metrics.score_cells(m)
        report = Path(a.runs_dir) / f"{run_id}.report.md"
        report.write_text(metrics.render_markdown(run_id, m, rows), encoding="utf-8")
        pending = {r['question_id']: r['semantic_review'] for r in rows if r.get('semantic_review')}
        if pending:
            review_path = Path(a.runs_dir) / f"{run_id}.review.json"
            review_path.write_text(json.dumps(pending, ensure_ascii=False, indent=2), encoding='utf-8')
            print(f"의미 검토 대기 {len(pending)}건: {review_path}")
        print(f"Hit@5 {hit5}  Evidence {m['evidence']}/{m['answerable_n']}  Answer {answer}  "
              f"Abstention {m['abstention']}/{m['negative_n']}  → {report}")
    if not a.no_score_log:
        append_score_log(Path(a.score_log), run_id, commit, a.mode, a.note, s, hit5, answer)
        print(f"score_log: {a.score_log}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

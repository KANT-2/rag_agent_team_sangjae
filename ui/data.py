"""대시보드가 읽는 데이터의 계약 + 파일 기반 임시 구현.

화면(ui/views/official.py, tests.py)은 이 모듈의 함수만 부른다.
저장소(DB)가 붙으면 아래 함수들만 같은 반환 형태로 바꿔 끼우면 된다. 지금은 저장소의 파일을 읽는다.

  list_rounds()            → [Round]      공식 제출 회차, 오래된 순
  round_items(round_id)    → [Item]       그 회차의 문항별 질문·답변 원문·인용·검색 로그
  list_test_runs()         → [TestRun]    문항 테스트 실행 기록, 최근 순
  test_records(run_id)     → {set: [eval 기록]}  run_eval.py와 같은 형식의 문항별 기록
  save_test_run(run, recs) → 저장 (임시: runs/tests/<id>/)
  server_log(request_ids)  → {request_id: Log}  서버가 남긴 실행 로그 (재작성·단계별 후보·지연·호출)

Round  = {id, label, date, commit, chunks, index_version, metrics, source}
         metrics = {Composite, Answer, Evidence, Hit@5, Abstention, False Answer, P95_ms, tokens} (없으면 None)
Item   = {seq, question, answer, abstained, status, evidence, retrieved, latency_ms, tokens, stages}
TestRun = {id, created, sets, scope, base_url, index_version, commit, n}
Log    = {record: 서버 본 기록 | None, stages: [단계별 후보]}
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "runs"
TESTS_DIR = RUNS_DIR / "tests"
SUBMISSION_GLOB = "experiments/*/submission-*"
METRIC_KEYS = ["Composite", "Answer", "Evidence", "Hit@5", "Abstention", "False Answer", "P95_ms", "tokens"]


def _jsonl(path: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def _chunks_label(index_version: str | None, n_chunks: int | None = None) -> str:
    """'eval-v4.13-16209357f3fa' → 'v4.13'. 청크 수를 알면 붙인다."""
    if not index_version:
        return "-"
    ver = next((p for p in index_version.split("-") if p.startswith("v") and p[1:2].isdigit()), index_version)
    return f"{ver} · {n_chunks:,}" if n_chunks else ver


# ── 공식 제출 ────────────────────────────────────────────────────────────────
def list_rounds(root: Path = ROOT, *, metadata_only: bool = False) -> list[dict]:
    """submission-*/round.json(포털 공식 지표)과 runs/official-*.jsonl(응답 원문)이 있는 폴더를 회차로 본다."""
    out = []
    for d in root.glob(SUBMISSION_GLOB):
        meta = {}
        if (d / "round.json").exists():
            try:
                meta = json.loads((d / "round.json").read_text(encoding="utf-8"))
            except ValueError:
                meta = {}
        # Flowchart callers must never inspect response logs.
        logs = [] if metadata_only else _official_logs(d)
        if not meta and not logs:
            continue
        first = (_jsonl(logs[0])[:1] or [{}])[0] if logs else {}
        index_version = meta.get("index_version") or (first.get("config") or {}).get("index_version")
        out.append({
            "id": f"{d.parent.name}/{d.name}",
            "label": meta.get("label") or "#" + d.name.split("-")[-1],
            "date": meta.get("date") or d.parent.name,
            "commit": (meta.get("commit") or first.get("commit") or "-")[:7],
            "chunks": _chunks_label(index_version, meta.get("chunk_count")),
            "index_version": index_version,
            "metrics": {k: (meta.get("metrics") or {}).get(k) for k in METRIC_KEYS},
            "note": meta.get("note") or "",
            "has_items": bool(logs),
            "source": d.relative_to(root).as_posix(),
        })
    return sorted(out, key=lambda r: (r["date"], r["id"]))


def _official_logs(d: Path) -> list[Path]:
    return sorted(p for p in (d / "runs").glob("official-*.jsonl") if not p.name.endswith(".retrieval.jsonl"))


def round_items(round_id: str, root: Path = ROOT) -> list[dict]:
    """문항별 원문·인용·검색 기록 + 팀 PDF 검토(있으면 audit: 판정·PDF 대조·정답 쪽)."""
    from ui import audit  # 지연 import: 검토 파일이 없는 회차에는 영향 없음
    d = root / "experiments" / round_id
    reviews = audit.load(d)
    items = []
    for log in _official_logs(d):
        stages: dict = {}
        for s in _jsonl(log.with_suffix(".retrieval.jsonl")):
            stages.setdefault(s.get("sequence"), []).append(s)
        for r in sorted(_jsonl(log), key=lambda r: r.get("sequence", 0)):
            resp = r.get("response") or {}
            items.append({
                "seq": r.get("sequence"),
                "question": r.get("question") or "",
                "answer": resp.get("answer") or "",
                "abstained": bool(resp.get("abstained")),
                "status": r.get("status") or "-",
                "evidence": resp.get("evidence") or [],
                "retrieved": resp.get("retrieved_chunk_ids") or [],
                "latency_ms": (r.get("latency_ms") or {}).get("total"),
                "tokens": (resp.get("usage") or {}).get("total_tokens"),
                "products": r.get("products") or [],
                "rewrite": r.get("rewrite"),
                "stages": stages.get(r.get("sequence"), []),
                "audit": reviews.get(r.get("sequence")),
                "config": r.get("config") or {},
            })
    return items


# ── 문항 테스트 ──────────────────────────────────────────────────────────────
def list_test_runs(tests_dir: Path = TESTS_DIR) -> list[dict]:
    out = []
    for m in tests_dir.glob("*/manifest.json"):
        try:
            out.append(json.loads(m.read_text(encoding="utf-8")))
        except ValueError:
            continue
    return sorted(out, key=lambda r: r.get("created", ""), reverse=True)


def test_records(run_id: str, tests_dir: Path = TESTS_DIR) -> dict[str, list[dict]]:
    d = tests_dir / run_id
    try:
        sets = json.loads((d / "manifest.json").read_text(encoding="utf-8"))["sets"]
    except (OSError, ValueError, KeyError):
        return {}
    return {s: _jsonl(d / f"{s}.jsonl") for s in sets}


def save_test_run(run: dict, records: dict[str, list[dict]], tests_dir: Path = TESTS_DIR) -> None:
    d = tests_dir / run["id"]
    d.mkdir(parents=True, exist_ok=True)
    for s, recs in records.items():
        (d / f"{s}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs),
                                      encoding="utf-8")
    (d / "manifest.json").write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")


def server_log(request_ids: list[str], runs_dir: Path = RUNS_DIR, since: float = 0) -> dict[str, dict]:
    """서버(app/main.py write_run_log)가 runs/<RUN_ID>.jsonl·.retrieval.jsonl에 남긴 기록을 request_id로 모은다.

    since(유닉스 시각) 이후에 바뀐 파일만 본다. 서버를 다른 폴더에서 켰다면 찾지 못하고 빈 로그가 된다.
    """
    want = set(request_ids)
    out = {rid: {"record": None, "stages": []} for rid in want}
    if not want or not runs_dir.exists():
        return out
    for p in runs_dir.glob("*.jsonl"):
        if p.stat().st_mtime < since:
            continue
        is_stage = p.name.endswith(".retrieval.jsonl")
        try:
            lines = p.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for line in lines:
            if '"request_id"' not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            rid = r.get("request_id")
            if rid not in want:
                continue
            if is_stage:
                out[rid]["stages"].append(r)
            elif "response" in r and "config" in r and isinstance(r.get("config"), dict) \
                    and "index_version" in r["config"]:
                out[rid]["record"] = r
    return out

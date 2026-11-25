"""평가 결과 페이지(#27)의 화면 밖 로직: 실행 로그 찾기, 정답표 자동 선택, 채점·비교.

채점 규칙은 eval/metrics.py, 비교는 eval/compare_runs.py를 그대로 쓴다 (CLI와 같은 숫자).
"""
from __future__ import annotations

import json
import sys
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
    "qsg_vague_gold": "QSG 모호형 QV 45 (모델명 있는 문항)",
    # 같은 문항 ID라 자동 선택은 앞의 대회 기준이 먼저 (PDF 독해 기준은 목록에서 직접 고른다)
    "brother400_contest_gold": "Brother 4종 B4 상세형 37 (대회 기준, 모델명 있는 문항)",
    "brother400_gold": "Brother 4종 B4 상세형 25 (PDF 독해, 모델명 있는 문항)",
    "brother_refusal_gold": "거절 RJ 22",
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

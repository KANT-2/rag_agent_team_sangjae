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
# 팀 회귀 기준 세트 (11/25 상재님): 문항 테스트에서 맨 앞에 두고 기본으로 고른다
BASELINE = ("contest284_gold", "table_figure_50_paraphrase_gold")
REASONING_SETS = {
    "day4_antigravity_reasoning_50_gold": "상재님-*reasoning 50문항",
    "day4_heeju_reasoning_50_v3_gold": "희주님-*reasoning 50문항",
    "day4_sangjae_reasoning_v2_50_gold": "상재님-reasoning_v2_50문항",
    "day4_sangjae_reasoning_v3_50_gold": "상재님-reasoning_v3_50문항",
    "day5_sangjae_reasoning_v4_100_gold": "상재님-reasoning_v4_100문항",
}
REASONING_GOLD_FILES = {
    "day4_antigravity_reasoning_50_gold": "상재님-reasoning 50문항-정답과채점기준.jsonl",
    "day4_heeju_reasoning_50_v3_gold": "희주님-reasoning 50문항-정답과채점기준.jsonl",
    "day4_sangjae_reasoning_v2_50_gold": "상재님-reasoning_v2_50문항_gold.jsonl",
    "day4_sangjae_reasoning_v3_50_gold": "상재님-reasoning_v3_50문항_gold.jsonl",
    "day5_sangjae_reasoning_v4_100_gold": "상재님-reasoning_v4_100문항_gold.jsonl",
}
GOLD_NAMES = {
    **REASONING_SETS,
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
    "contest254_gold": "팀 모의고사 254",
    "contest284_gold": "팀 모의고사 284",
    "table_figure_50_paraphrase_gold": "표·그림 사용자형 50 (기준)",
    "table_figure_50_gold": "표·그림 원문형 50 (비교)",
}


def load_golds(gold_dir: Path = GOLD_DIR) -> dict[str, list[dict]]:
    out = {}
    for stem in GOLD_NAMES:
        p = gold_dir / REASONING_GOLD_FILES.get(stem, f"{stem}.jsonl")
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
        ("Evidence", frac(s["evidence"], s.get("evidence_n", s["answerable_n"]))),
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


# ── 정답표 없는 로그 (공식 제출 질문 등): 채점 없이 답변만 보고 두 로그를 질문끼리 나란히 비교 ──
OFFICIAL_GLOB = "experiments/*/submission-*/runs/official-*.jsonl"  # 팀이 저장한 공식 제출 응답


def list_unscored(golds: dict[str, list[dict]], runs_dir: Path = RUNS_DIR, root: Path = ROOT) -> list[dict]:
    """응답이 있지만 어떤 정답표와도 맞지 않는 로그 (runs/ + 저장된 공식 제출 로그), 최근 수정 순."""
    paths = [p for p in runs_dir.glob("*.jsonl") if not p.name.endswith(".retrieval.jsonl")]
    paths += [p for p in root.glob(OFFICIAL_GLOB) if not p.name.endswith(".retrieval.jsonl")]
    out = []
    for p in sorted(paths, key=lambda x: x.stat().st_mtime, reverse=True):
        recs = read_run(p)
        if not any(r.get("response") for r in recs) or guess_gold(recs, golds)[0]:
            continue
        name = p.stem if p.parent == runs_dir else f"{p.parent.parent.name}/{p.stem}"
        out.append({"path": p, "name": name, "n": len(recs)})
    return out


def _ordered(records: list[dict]) -> list[dict]:
    """공식 로그는 수신 순번(sequence), 평가기 로그는 파일 순서."""
    return sorted(records, key=lambda r: r.get("sequence", 0)) if any("sequence" in r for r in records) else records


def _view(r: dict) -> dict:
    resp = r.get("response") or {}
    usage = resp.get("usage") or {}
    return {"status": r.get("status") or "-", "abstained": bool(resp.get("abstained")),
            "pages": [e.get("pdf_page") for e in resp.get("evidence") or []],
            "answer": (resp.get("answer") or "").strip(),
            "latency": ((r.get("latency_ms") or {}).get("total") or 0) / 1000,
            "tokens": usage.get("total_tokens") or 0}


def answer_rows(records: list[dict]) -> list[dict]:
    rows = []
    for i, r in enumerate(_ordered(records), 1):
        v = _view(r)
        rows.append({"#": i, "질문": r.get("question") or "", "상태": "거부" if v["abstained"] else v["status"],
                     "인용 쪽": ", ".join(map(str, v["pages"])) or "-", "지연(초)": f"{v['latency']:.1f}",
                     "답변": v["answer"][:160]})
    return rows


def answers_summary(records: list[dict]) -> dict:
    views = [_view(r) for r in records]
    lat = sorted(v["latency"] for v in views) or [0]
    return {"문항": len(views), "거부": sum(v["abstained"] for v in views),
            "오류": sum(v["status"] not in ("OK", "NO_EVIDENCE") for v in views),
            "P95": lat[max(0, int(round(0.95 * len(lat))) - 1)], "토큰": sum(v["tokens"] for v in views)}


def side_by_side(before: list[dict], after: list[dict]) -> list[dict]:
    """같은 질문(공백 무시)끼리 짝지어 거부·인용·답이 바뀐 문항을 표시한다."""
    key = lambda r: " ".join((r.get("question") or "").split())
    after_by = {key(r): r for r in after}
    rows = []
    for i, b in enumerate(_ordered(before), 1):
        a = after_by.get(key(b))
        vb = _view(b)
        va = _view(a) if a else None
        changed = va is None or vb["abstained"] != va["abstained"] or sorted(map(str, vb["pages"])) != sorted(
            map(str, va["pages"])) or vb["answer"] != va["answer"]
        state = lambda v: "-" if v is None else ("거부" if v["abstained"] else v["status"])
        pages = lambda v: "-" if v is None else (", ".join(map(str, v["pages"])) or "-")
        rows.append({"#": i, "바뀜": "●" if changed else "", "질문": (b.get("question") or "")[:60],
                     "전 상태": state(vb), "후 상태": state(va), "전 인용": pages(vb), "후 인용": pages(va),
                     "전 답변": vb["answer"][:110], "후 답변": "(없음)" if va is None else va["answer"][:110]})
    return rows

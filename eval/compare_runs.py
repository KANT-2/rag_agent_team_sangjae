"""두 실행 로그를 같은 정답표로 채점해 바뀐 문항을 보여 준다 (제출 전 회귀 확인).

사용:
    python eval/compare_runs.py --gold eval/dev_gold.jsonl --before runs/어제.jsonl --after runs/오늘.jsonl
    python eval/compare_runs.py --gold eval/holdout_gold.jsonl --before A.jsonl --after B.jsonl --out cmp.md --fail-on-regression

- 채점은 eval/metrics.py와 같다 (Hit@5·Evidence·Answer·거부).
- 문항마다 전 → 후를 비교해 '나빠짐'(1→0, 정상 거부→답변, 성공→오류)과 '좋아짐'을 나눈다.
- --fail-on-regression이면 나빠진 문항이 하나라도 있을 때 종료 코드 1 (제출 보류 신호).
- 생성은 실행마다 흔들린다. 나빠진 문항은 같은 버전을 한 번 더 돌려 재현되는지 확인한 뒤 판단한다.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metrics  # noqa: E402

FIELDS = [("hit5", "Hit@5"), ("evidence", "Evidence"), ("answer", "Answer"), ("abstention_ok", "거부")]
OK_STATUS = ("OK", "NO_EVIDENCE")


def compare_rows(before: list[dict], after: list[dict]) -> list[dict]:
    """문항별 변화. 값이 None(해당 없음·미채점)인 칸은 비교하지 않는다."""
    out = []
    for b, a in zip(before, after):
        worse, better = [], []
        for key, label in FIELDS:
            vb, va = b[key], a[key]
            if vb is None or va is None or vb == va:
                continue
            (worse if va < vb else better).append(f"{label} {vb:g}→{va:g}")
        if b["status"] in OK_STATUS and a["status"] not in OK_STATUS:
            worse.append(f"상태 {b['status']}→{a['status']}")
        elif b["status"] not in OK_STATUS and a["status"] in OK_STATUS:
            better.append(f"상태 {b['status']}→{a['status']}")
        if worse or better:
            out.append({"question_id": b["question_id"], "worse": worse, "better": better,
                        "before": b["answer_text"], "after": a["answer_text"]})
    return out


def compare(gold_rows, before_recs, after_recs, meta=None):
    sb, rb = metrics.evaluate(gold_rows, before_recs, meta)
    sa, ra = metrics.evaluate(gold_rows, after_recs, meta)
    return sb, sa, compare_rows(rb, ra)


def _ms(v):
    return "-" if v is None else f"{v:,.0f} ms"


def render(title: str, sb: dict, sa: dict, changes: list[dict]) -> str:
    n, neg = sa["answerable_n"], sa["negative_n"]

    def frac(s, key, den, graded=False):
        d = s["answer_graded_n"] if graded else den
        return "-" if not d else f"{s[key]:g}/{d}"

    rows = [
        ("Hit@5", frac(sb, "hit5", n), frac(sa, "hit5", n)),
        ("Evidence", frac(sb, "evidence", sb["evidence_n"]), frac(sa, "evidence", sa["evidence_n"])),
        *((f"별도 근거 · {qid}", "{}/{}쪽".format(*sb["separate_evidence"][qid]), f"{found}/{total}쪽")
          for qid, (found, total) in sa["separate_evidence"].items()),
        ("Answer", frac(sb, "answer", n, True), frac(sa, "answer", n, True)),
        ("정답형인데 거부", f"{sb['false_abstention']}/{n}", f"{sa['false_abstention']}/{n}"),
        ("Abstention", frac(sb, "abstention", neg), frac(sa, "abstention", neg)),
        ("P50", _ms(sb["p50_ms"]), _ms(sa["p50_ms"])),
        ("P95", _ms(sb["p95_ms"]), _ms(sa["p95_ms"])),
        ("토큰", f"{sb['tokens_total']:,}", f"{sa['tokens_total']:,}"),
        ("상태", str(sb["by_status"]), str(sa["by_status"])),
    ]
    worse = [c for c in changes if c["worse"]]
    better = [c for c in changes if c["better"] and not c["worse"]]
    out = [f"# 실행 비교 · {title}", "",
           f"**판정: {'나빠진 문항 ' + str(len(worse)) + '개 — 확인 전 제출 보류' if worse else '나빠진 문항 없음'}**", "",
           "| 지표 | 전 | 후 |", "|---|---|---|"]
    out += [f"| {k} | {b} | {a} |" for k, b, a in rows]
    for head, items, key in (("나빠진 문항", worse, "worse"), ("좋아진 문항", better, "better")):
        out += ["", f"## {head} ({len(items)})", ""]
        if not items:
            out.append("없음")
            continue
        out += ["| 문항 | 바뀐 것 | 전 답변 | 후 답변 |", "|---|---|---|---|"]
        for c in items:
            changed = ", ".join(c[key] + (c["better"] if key == "worse" else []))
            clip = lambda s: s[:70].replace("|", "/")
            out.append(f"| {c['question_id']} | {changed} | {clip(c['before'])} | {clip(c['after'])} |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="두 실행 로그 비교 (제출 전 회귀 확인)")
    ap.add_argument("--gold", required=True)
    ap.add_argument("--before", required=True, help="기준 실행 (예: 어제 제출 버전)")
    ap.add_argument("--after", required=True, help="새 실행 (예: 오늘 제출 후보)")
    ap.add_argument("--chunks", default=str(metrics.DEFAULT_CHUNKS))
    ap.add_argument("--out", help="비교 결과 .md 경로")
    ap.add_argument("--fail-on-regression", action="store_true", help="나빠진 문항이 있으면 종료 코드 1")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    gold = metrics.load_jsonl(Path(a.gold))
    sb, sa, changes = compare(gold, metrics.load_jsonl(Path(a.before)), metrics.load_jsonl(Path(a.after)),
                              metrics.load_chunk_meta(Path(a.chunks)))
    md = render(f"{Path(a.before).stem} → {Path(a.after).stem}", sb, sa, changes)
    print(md)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(md, encoding="utf-8")
        print(f"비교 결과: {a.out}")
    return 1 if a.fail_on_regression and any(c["worse"] for c in changes) else 0


if __name__ == "__main__":
    raise SystemExit(main())

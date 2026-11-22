"""리라이트 전후 BM25 Hit@5 비교 (#15).

    python eval/compare_rewrite.py                         # 기본: eval/practice_gold.jsonl
    python eval/compare_rewrite.py --gold eval/dev_gold.jsonl

Hit@5 판정은 docs/interfaces.md 5절: 상위 5개 청크 중 하나라도 value 근거의
(document_id, pdf_page)와 같거나 page_span 안에 있으면 1. 분모는 정답형 문항.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.bm25 import BM25Index  # noqa: E402
from app.products import extract_products  # noqa: E402
from app.rewrite import preserved, rewrite  # noqa: E402

CHUNKS = ROOT / "data" / "chunks" / "chunks.jsonl"


def hit_rank(hits: list[dict], meta: dict[str, dict], gold: list[dict]) -> int | None:
    values = [g for g in gold if g.get("role", "value") == "value"]
    for h in hits:
        c = meta[h["chunk_id"]]
        lo, hi = (c["page_span"] or [c["pdf_page"], c["pdf_page"]])
        for g in values:
            if g["document_id"] == c["document_id"] and lo <= g["pdf_page"] <= hi:
                return h["rank"]
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", type=Path, default=ROOT / "eval" / "practice_gold.jsonl")
    ap.add_argument("--k", type=int, default=5)
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    meta = {json.loads(l)["chunk_id"]: json.loads(l) for l in CHUNKS.open(encoding="utf-8")}
    idx = BM25Index.load()
    rows = [json.loads(l) for l in args.gold.open(encoding="utf-8") if l.strip()]
    answerable = [r for r in rows if r["type"] == "answerable"]

    print(f"{'문항':<5} {'원질문':>6} {'리라이트':>8}  덧붙인 검색어")
    base_hits = rw_hits = 0
    for r in answerable:
        m = extract_products(r["question"])
        b = hit_rank(idx.search(r["question"], products=m.products or None, k=20), meta, r["gold"])
        rw = rewrite(r["question"])
        a = hit_rank(idx.search(rw.query, products=m.products or None, k=20), meta, r["gold"])
        lost = preserved(r["question"], rw.query)
        base_hits += bool(b and b <= args.k)
        rw_hits += bool(a and a <= args.k)
        fmt = lambda x: f"{x}위" if x else "20위 밖"
        print(f"{r['question_id']:<5} {fmt(b):>6} {fmt(a):>8}  {', '.join(rw.added) or '-'}"
              + (f"  ⚠️ 보존 실패 {lost}" if lost else ""))
    n = len(answerable)
    print(f"\nHit@{args.k}: 원질문 {base_hits}/{n} = {base_hits / n:.2f}  →  리라이트 {rw_hits}/{n} = {rw_hits / n:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

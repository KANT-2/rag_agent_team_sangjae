"""청킹 버전별 검색 비교 (청킹 개선은 별도 실험으로, 통합 가이드 4절).

같은 질문셋·같은 검색기(현재 BM25 토크나이저·제목 가중·모델 필터)로 청크 파일만 바꿔 Hit@5와 MRR을 잰다.

    python eval/compare_chunk_versions.py v1=path/to/v1/chunks.jsonl v4=data/chunks/chunks.jsonl

옛 버전 청크는 그 커밋에서 다시 만들 수 있다 (docs/chunking_eval.md).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.bm25 import BM25Index  # noqa: E402
from app.products import extract_products  # noqa: E402
from app.rewrite import rewrite  # noqa: E402

GOLDS = {"연습(튜닝에 사용)": ROOT / "eval" / "practice_gold.jsonl",
         "확인용(미사용)": ROOT / "eval" / "holdout_gold.jsonl"}


def first_hit(hits: list[dict], meta: dict[str, dict], gold: list[dict]) -> int | None:
    values = [g for g in gold if g.get("role", "value") == "value"]
    for h in hits:
        c = meta[h["chunk_id"]]
        lo, hi = c.get("page_span") or [c["pdf_page"], c["pdf_page"]]
        if any(g["document_id"] == c["document_id"] and lo <= g["pdf_page"] <= hi for g in values):
            return h["rank"]
    return None


def evaluate(chunks: list[dict], rows: list[dict], use_rewrite: bool) -> dict:
    idx = BM25Index.build(chunks)
    meta = {c["chunk_id"]: c for c in chunks}
    ranks = []
    for r in rows:
        q = rewrite(r["question"]).query if use_rewrite else r["question"]
        m = extract_products(r["question"])
        ranks.append(first_hit(idx.search(q, products=m.products or None, k=20), meta, r["gold"]))
    n = len(ranks)
    return {"hit5": sum(1 for x in ranks if x and x <= 5) / n,
            "mrr": sum(1 / x for x in ranks if x) / n,
            "ranks": ranks}


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    versions = [a.split("=", 1) for a in argv]
    gold_rows = {name: [json.loads(l) for l in p.open(encoding="utf-8") if l.strip()] for name, p in GOLDS.items()}
    gold_rows = {k: [r for r in v if r["type"] == "answerable"] for k, v in gold_rows.items()}
    print("| 청크 | 개수 | " + " | ".join(f"{g} Hit@5 원질문 / 리라이트" for g in gold_rows) + " |")
    print("|---|---:|" + "---|" * len(gold_rows))
    detail = {}
    for label, path in versions:
        chunks = [json.loads(l) for l in Path(path).open(encoding="utf-8")]
        cells = []
        for g, rows in gold_rows.items():
            a, b = evaluate(chunks, rows, False), evaluate(chunks, rows, True)
            cells.append(f"{a['hit5']:.2f} (MRR {a['mrr']:.2f}) / **{b['hit5']:.2f}** (MRR {b['mrr']:.2f})")
            detail[(label, g)] = b["ranks"]
        print(f"| {label} | {len(chunks)} | " + " | ".join(cells) + " |")
    print("\n문항별 첫 정답 순위 (리라이트, 20위 밖 = -)")
    for g, rows in gold_rows.items():
        print(f"\n[{g}]  " + "  ".join(r["question_id"] for r in rows))
        for label, _ in versions:
            print(f"{label:>5}  " + "  ".join(f"{(x or '-'):>3}" for x in detail[(label, g)]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

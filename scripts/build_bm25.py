"""chunks.jsonl → index/bm25.pkl (#12).

    python scripts/build_chunks.py
    python scripts/build_bm25.py          # 약 10초

색인은 PDF에서 나온 자료라 Git에 넣지 않는다 (index/는 .gitignore).
같은 chunks.jsonl로 만든 Vector 색인과 chunk_id 집합이 같아야 한다 → check_same_ids().
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.bm25 import INDEX_PATH, TOKENIZER_VERSION, BM25Index  # noqa: E402
from app.products import extract_products  # noqa: E402

CHUNKS = ROOT / "data" / "chunks" / "chunks.jsonl"

SAMPLES = [
    "MFC-L2805DW로 원본 서류 여러 장을 연속 스캔할 때 한 번에 몇 장 넣을 수 있나요?",
    "MFC-L2805DW의 피크 소비 전력은 얼마입니까?",
    "MFC-L2885DW로 복사할 때 평균 소비 전력은?",
    "HL-L2464DW 토너 카트리지 교체 방법",
    "용지 걸림이 발생했을 때 해결 방법",
    "DCP-T830DW 대기 전력",
]


def load_chunks(path: Path = CHUNKS) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def check_same_ids(index_ids: list[str], chunks: list[dict]) -> list[str]:
    """색인의 chunk_id가 청크 파일과 정확히 같은지 (Vector 색인에도 같은 함수를 쓴다)."""
    errors = []
    want = [c["chunk_id"] for c in chunks]
    if len(index_ids) != len(set(index_ids)):
        errors.append("색인에 중복 chunk_id")
    if set(index_ids) != set(want):
        errors.append(f"chunk_id 집합 다름: 색인에만 {len(set(index_ids) - set(want))}, 청크에만 {len(set(want) - set(index_ids))}")
    return errors


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    chunks = load_chunks()
    digest = hashlib.sha256(CHUNKS.read_bytes()).hexdigest()
    meta = {
        "tokenizer": TOKENIZER_VERSION,
        "chunks_sha256": digest,
        "chunks_version": chunks[0]["version"] if chunks else None,
        "n_chunks": len(chunks),
        # v5.2: 검색용 말 사전 해시 (search_text가 있는 청크 파일일 때만)
        "search_terms_sha256": (hashlib.sha256((ROOT / "ingest" / "search_terms.json").read_bytes()).hexdigest()
                                if any(c.get("search_text") for c in chunks) else None),
        "chunks_with_search_text": sum(1 for c in chunks if c.get("search_text")),
    }
    idx = BM25Index.build(chunks, meta)
    errors = check_same_ids(idx.ids, chunks)
    idx.save()
    print(json.dumps({**meta, "errors": errors, "saved": str(INDEX_PATH.relative_to(ROOT))}, ensure_ascii=False, indent=2))

    by_id = {c["chunk_id"]: c for c in chunks}
    for q in SAMPLES:
        m = extract_products(q)
        hits = idx.search(q, products=m.products or None, k=5)
        print(f"\n▶ {q}  (products={m.products})")
        for h in hits:
            c = by_id[h["chunk_id"]]
            print(f"  {h['rank']}. {h['chunk_id']}  {h['score']:.2f}  {c['title'][:50]}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

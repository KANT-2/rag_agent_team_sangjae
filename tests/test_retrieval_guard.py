"""BM25 1위 보장 (app/retrieval.guard_top1)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.retrieval import guard_top1  # noqa: E402


def _c(ids):
    return [{"chunk_id": c, "rank": i, "score": 1.0 / i} for i, c in enumerate(ids, 1)]


def test_moves_bm25_top1_into_fifth_slot():
    cands = _c(["a", "b", "c", "d", "e", "f", "g", "x"])
    out = guard_top1(cands, "x", 5)
    assert [c["chunk_id"] for c in out] == ["a", "b", "c", "d", "x", "e", "f", "g"]
    assert [c["rank"] for c in out] == list(range(1, 9))


def test_keeps_order_when_already_in_top_k():
    cands = _c(["a", "x", "c", "d", "e", "f"])
    assert guard_top1(cands, "x", 5) is cands


def test_adds_when_missing_from_rrf_list_and_keeps_length():
    cands = _c(["a", "b", "c", "d", "e", "f"])
    out = guard_top1(cands, "x", 5)
    assert [c["chunk_id"] for c in out] == ["a", "b", "c", "d", "x", "e"] and len(out) == len(cands)

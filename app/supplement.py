"""Bounded evidence completion without replacing established scope decisions."""
import re


def supplement_context(question, products, chunks, scope, stages):
    """Promote linked steps already retrieved, only within the anchor's model block.

    Existing scope, setup, exclusions and footnote handling remain authoritative.
    This first rollout does not add an LLM selector or cross-section guesses.
    """
    if scope or len(products) != 1 or not chunks:
        return chunks, scope
    if not re.search(r"순서|절차|방법|먼저|직전|다음|메뉴|경로", question):
        return chunks, scope
    if any(c.get("setup_step") or c.get("package_contents") or c.get("exclusion_claim")
           or c.get("not_applicable_models") for c in chunks[:5]):
        return chunks, scope
    anchor = chunks[0]
    if not anchor.get("parent_id") or products[0] not in anchor["applicable_models"]:
        return chunks, scope
    pool = {c["chunk_id"]: c for c in chunks}
    selected = list(chunks[:5])
    ids = {c["chunk_id"] for c in selected}
    pending = [anchor]
    visited = set()
    while pending and len(selected) < 8:
        current = pending.pop(0)
        if current["chunk_id"] in visited:
            continue
        visited.add(current["chunk_id"])
        for field in ("prev_chunk_id", "next_chunk_id"):
            candidate = pool.get(current.get(field))
            if not candidate or candidate.get("parent_id") != anchor["parent_id"]:
                continue
            if (candidate["document_id"] != anchor["document_id"]
                    or set(candidate["applicable_models"]) != set(anchor["applicable_models"])
                    or candidate.get("setup_step") or candidate.get("exclusion_claim")
                    or candidate.get("not_applicable_models")):
                continue
            pending.append(candidate)
            if candidate["chunk_id"] not in ids and len(selected) < 8:
                selected.append(candidate)
                ids.add(candidate["chunk_id"])
    if len(selected) == min(5, len(chunks)):
        return chunks, scope
    ordered = selected + [c for c in chunks if c["chunk_id"] not in ids]
    stages.append({"stage": "selective_supplement", "added_ids": [c["chunk_id"] for c in selected[5:]]})
    return ordered, {"selective_supplement": True, "context_limit": len(selected)}

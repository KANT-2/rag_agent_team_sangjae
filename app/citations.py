"""인용 검증 (#13): 답변에 붙일 evidence를 실제 검색된 청크의 메타데이터로만 만들고,
질문한 모델에 적용되지 않는 청크(교차 모델 인용)를 걸러 낸다.

규칙 (docs/interfaces.md 3절):
1. 이번 요청에서 실제로 검색된 청크만 인용한다 (retrieved_ids를 주면 그 밖의 청크는 버림).
2. 질문에 모델이 있으면 청크의 applicable_models에 그 모델이 하나라도 있어야 한다.
   not_applicable_models(설명서 적용 모델 목록에서 빠진 모델)에 있으면 "해당 없음" 근거로 인정하고 negative에 기록한다 (v4.5).
   - 여러 모델 질문: 청크마다 어느 모델을 뒷받침하는지 supports로 기록한다.
3. 같은 (document_id, pdf_page)는 한 번만, 앞에서 최대 5개.
4. evidence의 document_id·pdf_page는 청크 메타데이터에서 가져온다 (LLM이 쓴 페이지를 쓰지 않음).

    from app.citations import check_citations
    result = check_citations(products, cited_chunks, retrieved_ids=[c["chunk_id"] for c in candidates])
    response["evidence"] = result.evidence
    if result.uncovered:   # 비교 질문에서 근거를 못 찾은 모델 → 답변에 "근거를 찾지 못했다"고 밝히기
        ...
"""

from __future__ import annotations

from dataclasses import dataclass, field

MAX_EVIDENCE = 5


@dataclass
class CitationCheck:
    evidence: list[dict] = field(default_factory=list)          # API 응답 evidence (최대 5)
    kept_chunk_ids: list[str] = field(default_factory=list)
    dropped: list[dict] = field(default_factory=list)            # [{"chunk_id", "reason"}]
    supports: dict[str, list[str]] = field(default_factory=dict)  # 모델 → 그 모델을 뒷받침하는 chunk_id
    uncovered: list[str] = field(default_factory=list)           # 근거 청크가 하나도 없는 질문 모델
    negative: dict[str, list[str]] = field(default_factory=dict)  # 모델 → '적용 모델 목록에 없음' 근거 chunk_id (v4.5)

    @property
    def cross_model(self) -> list[str]:
        return [d["chunk_id"] for d in self.dropped if d["reason"] == "model_mismatch"]


def evidence_item(chunk: dict) -> dict:
    return {
        "document_id": chunk["document_id"],
        "pdf_page": chunk["pdf_page"],
        "title": chunk.get("title"),
        "section": chunk.get("section_path"),
        "url": chunk.get("source_url"),
    }


def check_citations(products: list[str] | None, cited: list[dict],
                    retrieved_ids: list[str] | set[str] | None = None,
                    max_evidence: int = MAX_EVIDENCE) -> CitationCheck:
    """products: 질문의 대상 모델(extract_products().products). cited: 인용하려는 청크(우선순위 순).
    retrieved_ids: 이번 요청에서 검색된 chunk_id. None이면 검사하지 않음."""
    products = list(products or [])
    retrieved = set(retrieved_ids) if retrieved_ids is not None else None
    out = CitationCheck(supports={p: [] for p in products})
    seen_pages: set[tuple[str, int | None]] = set()
    seen_ids: set[str] = set()
    for c in cited:
        cid = c.get("chunk_id")
        if cid in seen_ids:
            continue
        seen_ids.add(cid)
        if retrieved is not None and cid not in retrieved:
            out.dropped.append({"chunk_id": cid, "reason": "not_retrieved"})
            continue
        models = set(c.get("applicable_models") or [])
        not_listed = set(c.get("not_applicable_models") or [])
        hit = [p for p in products if p in models or p in not_listed]
        if products and not hit:
            out.dropped.append({"chunk_id": cid, "reason": "model_mismatch"})
            continue
        for p in hit:
            out.supports[p].append(cid)
            if p in not_listed:
                out.negative.setdefault(p, []).append(cid)  # '해당 없음' 근거 (목록에서 빠진 모델)
        key = (c.get("document_id"), c.get("pdf_page"))
        if key in seen_pages:
            out.kept_chunk_ids.append(cid)  # 같은 페이지 근거는 evidence에 한 번만
            continue
        if len(out.evidence) >= max_evidence:
            out.dropped.append({"chunk_id": cid, "reason": "over_limit"})
            continue
        seen_pages.add(key)
        out.kept_chunk_ids.append(cid)
        out.evidence.append(evidence_item(c))
    out.uncovered = [p for p in products if not out.supports[p]]
    return out

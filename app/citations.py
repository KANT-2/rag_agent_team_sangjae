"""인용 검증 (#13): 답변에 붙일 evidence를 실제 검색된 청크의 메타데이터로만 만들고,
질문한 모델에 적용되지 않는 청크(교차 모델 인용)를 걸러 낸다.

규칙 (docs/interfaces.md 3절):
1. 이번 요청에서 실제로 검색된 청크만 인용한다 (retrieved_ids를 주면 그 밖의 청크는 버림).
2. 질문에 모델이 있으면 청크의 applicable_models에 그 모델이 하나라도 있어야 한다.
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
                    max_evidence: int = MAX_EVIDENCE, *, exclusions=(), used_footnotes=()) -> CitationCheck:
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
        hit = [p for p in products if p in models or
               ((p, cid) in exclusions and p in (c.get("not_applicable_models") or []))]
        if products and not hit:
            out.dropped.append({"chunk_id": cid, "reason": "model_mismatch"})
            continue
        for p in hit:
            out.supports[p].append(cid)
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
    # 두 쪽에 걸친 행(page_span)은 이어지는 쪽도 근거다: 잉크젯 456~457쪽 MFC-T930DW 소비 전력 행처럼
    # 값이 다음 쪽에 있으면 시작 쪽만 인용해서는 그 값을 뒷받침하지 못한다 (224문항 B4-MI-S41 인용 0/3).
    for c in cited:
        if len(out.evidence) >= max_evidence:
            break
        span = c.get("page_span")
        if c.get("chunk_id") not in out.kept_chunk_ids or not span or len(span) != 2:
            continue
        for page in range(span[0], span[1] + 1):
            key = (c["document_id"], page)
            if key in seen_pages or len(out.evidence) >= max_evidence:
                continue
            item = evidence_item(c)
            item["pdf_page"] = page
            if item["url"]:
                item["url"] = f"{item['url'].partition('#')[0]}#page={page}"
            seen_pages.add(key)
            out.evidence.append(item)
    # 표의 모델별 주 근거를 먼저 보존한 뒤, 실제 사용한 각주의 PDF 쪽을 추가한다.
    for c in cited:
        if len(out.evidence) >= max_evidence:
            break
        cid = c.get("chunk_id")
        if not used_footnotes or cid not in out.kept_chunk_ids:
            continue
        for page in c.get("footnote_pages") or []:
            key = (c["document_id"], page)
            if (cid, page) not in used_footnotes or key in seen_pages:
                continue
            item = evidence_item(c)
            item["pdf_page"] = page
            if item["url"]:
                item["url"] = f"{item['url'].partition('#')[0]}#page={page}"
            seen_pages.add(key)
            out.evidence.append(item)
            if len(out.evidence) >= max_evidence:
                break
    out.uncovered = [p for p in products if not out.supports[p]]
    return out

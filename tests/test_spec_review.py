import pytest

from app import generation, spec_review


@pytest.mark.parametrize("answer,table,expected", [
    ("DCP-L2605DW는 A4 자동 양면 인쇄를 지원합니다.", True, False),
    ("ＭＦＣ‑Ｌ２８０５ＤＷ, 2605DW, t530은 A5/B5를 지원합니다.", True, False),
    ("A4 이상 크기를 지원합니다.", False, False),
    ("2605는 A4를 지원합니다.", True, False),
    ("최대 2605매입니다.", True, True),
    ("A4(210 × 297 mm)를 지원합니다.", True, True),
    ("DCP-L2605DW는 60~105 g/m²입니다.", False, True),
    ("A4 일반 용지 80gsm에서 최대 250매입니다.", True, True),
    ("MFC-L2805DW의 최대 적재량은 50장입니다.", False, True),
    ("표의 최대값은 250입니다.", True, True),
])
def test_identifiers_alone_do_not_trigger_quantity_review(monkeypatch, answer, table, expected):
    parts = [{"model": "DCP-L2605DW", "refs": [1], "answer": answer}]
    chunk = {"applicable_models": ["DCP-L2605DW"], "content_type": "spec_row" if table else "text", "text": answer}
    calls = []

    def review(model, instructions, inputs, *args, **kwargs):
        calls.append(inputs["drafts"][0]["answer"])
        return {"reviews": [{"index": 0, "decision": "keep", "spans": [{"ref": 1, "line": 1}]}]}

    monkeypatch.setattr(spec_review, "structured_response", review)
    result = spec_review.review_specs(parts, [dict(chunk, pdf_page=1)], "규격은?", "gpt-6-luna",
                                      calls=[], timeout=5)
    assert calls == ([answer] if expected else [])
    assert result == parts


@pytest.mark.parametrize("ref, verify, expected_pages", [
    (1, False, [32]), (2, False, [32, 34]), (2, True, [32, 34]),
])
def test_only_cited_footnotes_add_their_pdf_page(monkeypatch, ref, verify, expected_pages):
    chunk = dict(chunk_id="row", document_id="manual", pdf_page=32, applicable_models=["A"],
                 source_url="https://example.org/manual.pdf#page=32", content_type="spec_row",
                 text="값: 허용 폭 20 mm\n각주 2: 20 mm는 안쪽에서 측정한다.", footnote_pages=[34])

    def generate(model, instructions, inputs, schema, **kwargs):
        row, note = inputs["excerpts"]
        assert row["text"] == "값: 허용 폭 20 mm" and note["footnote_for"] == 1
        return {"parts": [{"model": "A", "refs": [ref], "answer": "20 mm"}]}

    monkeypatch.setattr(generation, "structured_response", generate)
    monkeypatch.setattr(spec_review, "structured_response", lambda *args, **kw: {
        "reviews": [{"index": 0, "decision": "quote", "spans": [{"ref": ref, "line": 1}]}]})
    out = generation.generate("폭은 얼마인가요?", ["A"], [chunk], "gpt-6-luna",
                              verify_specs=verify)["response"]
    assert out["retrieved_chunk_ids"] == ["row"]
    assert [e["pdf_page"] for e in out["evidence"]] == expected_pages
    assert all(e["url"].endswith(f"#page={e['pdf_page']}") for e in out["evidence"])
    if verify:
        assert "(PDF 34쪽)" in out["answer"]


def test_procedure_with_numbers_does_not_enter_spec_review(monkeypatch):
    chunk = dict(chunk_id="guide", document_id="guide", pdf_page=3,
                 applicable_models=["A"], text="덮개 2개를 엽니다.")
    monkeypatch.setattr(generation, "structured_response", lambda *a, **kw: {
        "parts": [{"model": "A", "answer": chunk["text"], "refs": [1]}]})
    monkeypatch.setattr(spec_review, "structured_response", lambda *a, **kw: pytest.fail("사양 검증 호출됨"))
    out = generation.generate("덮개를 어떻게 열어요?", ["A"], [chunk], "gpt-6-luna",
                              scope={"procedure": True, "context_limit": 1}, verify_specs=True)["response"]
    assert out["answer"] == chunk["text"]


@pytest.mark.parametrize("decision, spans, expected", [
    ("quote", [(1, 1), (2, 1)], "“12 cm 초과” (PDF 7쪽)\n“12 cm 이상” (PDF 9쪽)"),
    ("keep", [(1, 1)], "12 cm 초과"),
    ("quote", [(1, 9)], None),
    ("quote", [(1, 1), (3, 1)], None),
    ("abstain", [], None),
])
def test_reviewed_answer_and_citations(monkeypatch, decision, spans, expected):
    chunks = [dict(chunk_id=str(page), document_id="manual", pdf_page=page,
                   applicable_models=[model], text=text, content_type="spec_row")
              for page, model, text in [(7, "A", "12 cm 초과"), (9, "A", "12 cm 이상"), (11, "B", "12 cm 미만")]]
    monkeypatch.setattr(generation, "structured_response", lambda *a, **kw: {
        "parts": [{"model": "A", "refs": [1], "answer": "12 cm 초과"}]})

    def review(model, instructions, inputs, schema, *, kind, calls, timeout):
        assert len(inputs["excerpts"]) == 3 and inputs["drafts"][0]["refs"] == [1]
        return {"reviews": [{"index": 0, "decision": decision,
                             "spans": [{"ref": r, "line": line} for r, line in spans]}]}

    monkeypatch.setattr(spec_review, "structured_response", review)
    out = generation.generate("치수 제한은?", ["A"], chunks, "gpt-6-luna", verify_specs=True)["response"]
    assert out["abstained"] == (expected is None)
    assert out["answer"] == (expected or generation.NO_EVIDENCE)
    assert [e["pdf_page"] for e in out["evidence"]] == (
        [chunks[r - 1]["pdf_page"] for r, _ in spans] if expected else [])

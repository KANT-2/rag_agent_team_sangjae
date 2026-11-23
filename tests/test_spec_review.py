import pytest

from app import generation, spec_review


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
    ("quote", [(1, "12 cm 초과"), (2, "12 cm 이상")], "“12 cm 초과” (PDF 7쪽)\n“12 cm 이상” (PDF 9쪽)"),
    ("keep", [(1, "12 cm 초과")], "12 cm 초과"),
    ("quote", [(1, "12 mm 초과")], None),
    ("quote", [(1, "12 cm 초과"), (3, "12 cm 미만")], None),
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
                             "spans": [{"ref": r, "quote": q} for r, q in spans]}]}

    monkeypatch.setattr(spec_review, "structured_response", review)
    out = generation.generate("치수 제한은?", ["A"], chunks, "gpt-6-luna", verify_specs=True)["response"]
    assert out["abstained"] == (expected is None)
    assert out["answer"] == (expected or generation.NO_EVIDENCE)
    assert [e["pdf_page"] for e in out["evidence"]] == (
        [chunks[r - 1]["pdf_page"] for r, _ in spans] if expected else [])

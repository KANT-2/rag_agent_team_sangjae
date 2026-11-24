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
    ("예약 팩스는 최대 50건입니다.", False, True),
    ("예약 팩스는 최대 500건입니다.", False, True),
    ("24시간 이내입니다.", False, True),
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


def test_numeric_review_keeps_row_conditions_and_independent_supported_fact(monkeypatch):
    row = "■ 용지: 일반 용지 / 평량: 80gsm / 매수: 150"
    parts = [{"model": "A", "refs": [1], "answer": "일반 용지 80gsm에서 최대 150매입니다."},
             {"model": "A", "refs": [1], "answer": "팩스는 최대 500건입니다."}]
    def review(model, instructions, inputs, *args, **kwargs):
        assert inputs["excerpts"][0]["lines"] == {1: row}
        return {"reviews": [{"index": 0, "decision": "quote", "spans": [{"ref": 1, "line": 1}]},
                            {"index": 1, "decision": "abstain", "spans": []}]}
    monkeypatch.setattr(spec_review, "structured_response", review)
    result = spec_review.review_specs(parts, [dict(applicable_models=["A"], quote_text=row,
        content_type="spec_row", pdf_page=61)], "최대 용량은?", "unused", calls=[], timeout=5)
    assert len(result) == 1
    assert row in result[0]["answer"]


def test_quantity_claim_is_checked_even_without_quantity_word_in_question(monkeypatch):
    called = []
    def review(*args, **kwargs):
        called.append(True)
        return {"reviews": [{"index": 0, "decision": "abstain", "spans": []}]}
    monkeypatch.setattr(spec_review, "structured_response", review)
    result = spec_review.review_specs([dict(model="A", refs=[1], answer="500건을 예약할 수 있습니다.")],
        [dict(applicable_models=["A"], text="최대 50개", pdf_page=161)],
        "예약이 가능해?", "unused", calls=[], timeout=5)
    assert called and not result


@pytest.mark.parametrize("decision", ["keep", "quote"])
def test_comparison_recovers_only_each_models_confirmed_row(monkeypatch, decision):
    chunks = [dict(chunk_id=product, document_id="manual", applicable_models=[product],
                   content_type="spec_row", pdf_page=page, text=f"항목: 무게\n값: {weight} kg (비품 포함)")
              for product, page, weight in [("A", 10, 12), ("B", 11, 19)]]
    parts = [dict(model="A", refs=[1], answer="A 12 kg, B 99 kg"),
             dict(model="B", refs=[1, 2], answer="B 19 kg, A 99 kg")]
    monkeypatch.setattr(generation, "structured_response", lambda *a, **kw: {"parts": parts})
    def review(model, instructions, inputs, *args, **kwargs):
        assert [p["refs"] for p in inputs["drafts"]] == [[1], [2]]
        return {"reviews": [dict(index=i, decision=decision,
                                 spans=[dict(ref=r, line=2) for r in (1, 2)]) for i in (0, 1)]}
    monkeypatch.setattr(spec_review, "structured_response", review)
    result = generation.generate("두 모델의 무게는?", ["A", "B"], chunks, "gpt-6-luna", verify_specs=True)["response"]
    assert result["answer"].split("B: ")[0].count("12 kg (비품 포함)") == 1
    assert "19 kg" not in result["answer"].split("B: ")[0]
    assert "19 kg (비품 포함)" in result["answer"].split("B: ")[1]
    assert "12 kg" not in result["answer"].split("B: ")[1] and "99" not in result["answer"]
    assert [e["pdf_page"] for e in result["evidence"]] == [10, 11]


@pytest.mark.parametrize("spans", [[(2, 2)], [(1, 1), (2, 2)], [(1, 2), (2, 9)]])
def test_comparison_rejects_foreign_value_header_only_and_invalid_line(monkeypatch, spans):
    chunks = [dict(applicable_models=[m], content_type="spec_row", text=f"항목: 매수\n값: {n}매", pdf_page=1)
              for m, n in [("A", 12), ("B", 19)]]
    monkeypatch.setattr(spec_review, "structured_response", lambda *a, **kw: {"reviews": [
        dict(index=0, decision="keep", spans=[dict(ref=r, line=l) for r, l in spans])]})
    assert not spec_review.review_specs([dict(model="A", refs=[1], answer="19매")], chunks, "매수는?", "unused",
                                        products=["A", "B"], calls=[], timeout=5)

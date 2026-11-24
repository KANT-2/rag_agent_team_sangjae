from copy import deepcopy

import pytest

from app.supplement import supplement_context


def candidates():
    rows = [dict(chunk_id=str(i), parent_id="section", document_id="manual",
                 applicable_models=["A"], quote_text="step", pdf_page=i + 1) for i in range(8)]
    rows[0]["next_chunk_id"] = "6"
    rows[6]["next_chunk_id"] = "7"
    rows[7]["prev_chunk_id"] = "6"
    return rows


def test_adds_only_linked_evidence_without_dropping_original_conditions():
    chunks = candidates()
    chunks[0]["footnote_pages"] = [10]
    before = deepcopy(chunks)
    result, scope = supplement_context("메뉴 경로와 다음 단계는?", ["A"], chunks, None, [])
    assert result[:5] == chunks[:5]
    assert [c["chunk_id"] for c in result[5:7]] == ["6", "7"]
    assert scope["context_limit"] == 7
    assert chunks == before


@pytest.mark.parametrize("scope", [
    {"first_setup": True, "context_limit": 5}, {"setup_method": True, "context_limit": 5},
    {"procedure": True, "context_limit": 5},
    {"conditions": ["유선 LAN"], "exclusions": [{"model": "A"}], "context_limit": 5},
])
def test_existing_scope_is_preserved_exactly(scope):
    chunks = candidates()
    result, actual = supplement_context("설정 방법은?", ["A"], chunks, scope, [])
    assert result is chunks and actual is scope


@pytest.mark.parametrize("field,value", [("setup_step", "7"), ("package_contents", True),
    ("exclusion_claim", "지원하지 않음"), ("not_applicable_models", ["A"])])
def test_protected_evidence_is_not_reselected(field, value):
    chunks = candidates()
    chunks[0][field] = value
    assert supplement_context("설정 방법은?", ["A"], chunks, None, []) == (chunks, None)


@pytest.mark.parametrize("field,value", [("applicable_models", ["B"]),
    ("parent_id", "different-component"), ("document_id", "different-manual"),
    ("not_applicable_models", ["A"])])
def test_link_cannot_cross_model_or_component_boundary(field, value):
    chunks = candidates()
    chunks[6][field] = value
    assert supplement_context("순서는?", ["A"], chunks, None, []) == (chunks, None)

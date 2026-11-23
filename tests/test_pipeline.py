import json

import httpx
import pytest

from app import generation, pipeline


def test_unofficial_generation_model_is_rejected_before_api_call():
    with pytest.raises(ValueError, match="gpt-6-luna"):
        generation.generate("메모리는?", [], [], "other-model")


@pytest.mark.parametrize("second_ref", [1, 99])
def test_partial_comparison_rejects_wrong_model_or_unknown_reference(monkeypatch, second_ref):
    models = ["HL-L2464DW", "DCP-L2640DW"]
    chunks = [{"chunk_id": "a", "applicable_models": models[:1], "text": "표준 메모리 128 MB",
               "document_id": "laser", "pdf_page": 622}]
    parts = [{"model": model, "answer": answer, "refs": [ref]} for model, answer, ref in
             [(models[0], "128 MB", 1), (models[1], "잘못된 값", second_ref)]]
    payload = {"status": "completed", "usage": {"input_tokens": 31, "output_tokens": 12},
               "output": [{"type": "message", "content": [{"type": "output_text",
                           "text": json.dumps({"parts": parts})}]}]}
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.setattr(httpx, "post", lambda url, **kw: httpx.Response(
        200, request=httpx.Request("POST", url), json=payload))
    result = generation.generate("메모리는?", models, chunks, "gpt-6-luna")
    assert result["status"] == "OK"
    assert result["response"]["answer"] == "HL-L2464DW: 128 MB\nDCP-L2640DW에 대해서는 설명서에서 근거를 찾지 못했습니다."
    assert [e["pdf_page"] for e in result["response"]["evidence"]] == [622]
    assert result["calls"][0]["input_tokens"] == 31


def test_generation_failure_keeps_retrieval_trace_and_spent_usage(monkeypatch):
    def retrieve(query, products, mode, k, *, calls, stages, original_question):
        calls.append({"kind": "embedding", "input_tokens": 9})
        stages.append({"stage": "rrf", "candidates": [{"chunk_id": "a", "rank": 1}]})
        return [{"chunk_id": "a"}]

    def generate(question, products, chunks, model, *, calls, timeout, scope, verify_specs):
        assert verify_specs
        calls.append({"kind": "generation", "output_tokens": 3})
        raise ValueError("invalid model output")

    monkeypatch.setitem(pipeline.config.PIPELINE_CONFIG, "mode", "hybrid")
    monkeypatch.setattr(pipeline, "retrieve", retrieve)
    monkeypatch.setattr(pipeline, "generate", generate)
    with pytest.raises(pipeline.GenerationError) as error:
        pipeline.answer("HL-L2464DW 메모리는?", "test")
    assert [c["kind"] for c in error.value.calls] == ["embedding", "generation"]
    assert error.value.info["stages"][0]["candidates"][0]["chunk_id"] == "a"

import json

import httpx
import pytest

from app import generation, pipeline, retrieval


def test_flow_excerpt_keeps_matching_row_and_other_requested_evidence(monkeypatch):
    wireless = "■ 무선 네트워크: 공유기를 점검 → 공통 조치 → 무선 설정"
    wired = "■ 유선 네트워크 USB 연결: 케이블 점검 → 공통 조치 → 고객 지원"
    flow = dict(chunk_id="flow", document_id="guide", pdf_page=1, applicable_models=["A"],
                title="연결 점검", text="\n".join((wireless, wired)), setup_step=True)
    spec = dict(chunk_id="usb", document_id="manual", pdf_page=4, applicable_models=["A"],
                title="USB 사양", text="USB 케이블 길이")
    seen = []

    def respond(model, instructions, inputs, *args, **kwargs):
        seen.append([excerpt["text"] for excerpt in inputs["excerpts"]])
        return {"parts": []}

    monkeypatch.setattr(generation, "structured_response", respond)
    for question, expected in (("와이파이 연결 실패", [wireless]), ("USB 연결 실패와 케이블 길이", [wired, spec["text"]]),
                               ("Wi-Fi와 USB 연결이 둘 다 안 될 때", [flow["text"], spec["text"]])):
        generation.generate(question, ["A"], [flow, spec], "gpt-6-luna")
        assert seen[-1] == expected
    assert not generation._connection_flow_rows("USB 연결 실패", "USB 연결\n공통 조치")


def test_missing_step_uses_the_selected_flow_row_only():
    row = "■ 무선: 장치를 점검합니다. → [3]으로 이동합니다. → 실패하면 [9]로 이동합니다."
    short = "장치를 점검하세요."
    assert generation._keep_flow_steps("먼저 뭘 해요?", row, short) == short
    fixed = generation._keep_flow_steps("첫 조치부터 끝까지 순서가 뭔가요?", row, short)
    assert fixed == "장치를 점검합니다. 3단계로 이동합니다. 실패하면 9단계로 이동합니다."
    complete = "장치를 점검하고 3단계로 간 뒤 실패하면 9단계로 가세요."
    assert generation._keep_flow_steps("연결이 안 돼요", row, complete) == complete


def test_setup_duration_context_needs_matching_operation_and_named_model(monkeypatch):
    guide = dict(chunk_id="setup", document_id="guide", pdf_page=1, document_type="quick_setup_guide",
                 applicable_models=["A"], text="초기 정렬에는 몇 분 정도 걸립니다.")
    other = dict(guide, chunk_id="other", applicable_models=["B"])
    unrelated = dict(guide, chunk_id="later", text="정렬 시트를 확인하세요. 충전에는 몇 분 정도 걸립니다.")
    captures = []

    def respond(model, instructions, inputs, *args, **kwargs):
        captures.append("진행 표시가 계속" in instructions)
        return {"parts": []}

    monkeypatch.setattr(generation, "structured_response", respond)
    for q, models in (("정렬 중이라고 떠요", ["A"]), ("정렬 중이라고 떠요", []),
                      ("수동 정렬 중인데 얼마나 기다리나요?", ["A"]), ("정렬 시트를 어디에 놓나요?", ["A"])):
        chunks, scope = retrieval.complete_scope(q, models, [other, unrelated, guide], [], seconds_left=0)
        if scope and scope.get("setup_wait"):
            assert chunks == [guide, other, unrelated]
        generation.generate(q, models, chunks, "gpt-6-luna", scope=scope)
    assert captures == [True, False, False, False]


def test_unofficial_generation_model_is_rejected_before_api_call():
    with pytest.raises(ValueError, match="gpt-6-luna"):
        generation.generate("메모리는?", [], [], "other-model")


@pytest.mark.parametrize("draft,abstained", [
    ("설치 방문은 예약 후 가능합니다.", False), ("설치 방문은 무료입니다.", True),
])
def test_service_answer_requires_a_span_from_its_cited_source(monkeypatch, draft, abstained):
    chunk = {"chunk_id": "notice", "applicable_models": ["printer"], "document_id": "guide",
             "pdf_page": 2, "text": "설치 방문은 예약 후 가능합\n니다 ."}

    def respond(model, instructions, inputs, *args, **kwargs):
        assert instructions == generation.SERVICE_PROMPT
        return {"parts": [{"model": "printer", "answer": draft, "refs": [1]}]}

    monkeypatch.setattr(generation, "structured_response", respond)
    response = generation.generate("설치 방문 조건은?", ["printer"], [chunk], "gpt-6-luna",
                                   verify_specs=True)["response"]
    assert response["abstained"] is abstained
    assert [e["pdf_page"] for e in response["evidence"]] == ([] if abstained else [2])


def test_excluded_interface_cites_only_scope_without_other_models_cable_or_footnote(monkeypatch):
    proof = {"chunk_id": "lan", "document_id": "manual", "pdf_page": 12,
             "applicable_models": ["wired"], "not_applicable_models": ["wireless"],
             "text": "100Base-TX\n각주 1: 케이블 규격", "footnote_pages": [13],
             "exclusion_claim": "wireless는 유선 LAN 인터페이스를 지원하지 않습니다."}

    def respond(model, instructions, inputs, *args, **kwargs):
        assert [e["text"] for e in inputs["excerpts"]] == [proof["exclusion_claim"]]
        return {"parts": [{"model": "wireless", "answer": proof["exclusion_claim"], "refs": [1]}]}

    monkeypatch.setattr(generation, "structured_response", respond)
    result = generation.generate("유선 연결이 가능한가요?", ["wireless"], [proof], "gpt-6-luna")
    assert not result["response"]["abstained"]
    assert [e["pdf_page"] for e in result["response"]["evidence"]] == [12]
    assert proof["applicable_models"] == ["wired"]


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

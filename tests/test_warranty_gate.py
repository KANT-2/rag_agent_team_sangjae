import pytest

from app import generation


# Fictional manual and model, independent of the competition questions.
ROW = ("■ 표시: [분리 롤러 점검] / 원인: 분리 롤러를 교체해야 합니다. "
       "교체는 보증 대상에서 제외됩니다. / 조치: 공인 서비스센터에 문의하십시오.")
OTHER_ROW = "■ 표시: [덮개 열림] / 조치: 덮개를 닫으십시오."
SERVICE_ONLY = "■ 표시: [분리 롤러 점검] / 조치: 공인 서비스센터에 문의하십시오."
ANSWER = "교체는 보증 대상에서 제외됩니다."


@pytest.mark.parametrize("question,source,model,quote", [
    ("분리 롤러를 보증 기간 안에 교체하면 무상인가요?", OTHER_ROW + "\n" + ROW, "A", ANSWER),
    ("무상 보증으로 분리롤러 교체가 가능한가요?", "분리 롤러 교체는 보증 대상에서 제외됩니다.", "A",
     "분리 롤러 교체는 보증 대상에서 제외됩니다."),
    ("보증 기간 내 [분리 롤러 점검]이 뜨면 어디에 교체를 문의하죠?", SERVICE_ONLY, "A",
     "공인 서비스센터에 문의하십시오."),
    ("분리 롤러의 보증 기간은 몇 년인가요?", ROW, "A", None),
    ("보증 기간 내 분리 롤러 교체 공임이 얼마죠?", ROW, "A", None),
    ("보증 기간 내 분리 롤러 교체가 무상인가요?", SERVICE_ONLY, "A", None),
    ("보증 기간 내 급지판 교체도 무상인가요?", ROW, "A", None),
    ("보증 기간 내 분리 롤러함 교체도 무상인가요?", ROW, "A", None),
    ("보증 기간 내 [덮개 열림] 교체도 무상인가요?", OTHER_ROW + "\n" + ROW, "A", None),
    ("보증 기간 안에 분리 롤러 교체가 무상인가요?", ROW, "B", None),
    ("보증 기간 안에 분리 롤러 교체가 무상인가요?", ROW, None, None),
    ("보증 기간 내 분리 롤러 교체 가격과 판매처는?", ROW, "A", None),
    ("보증 기간 내 분리 롤러 교체 시 보증 대상인가요?", "분리 롤러 교체 전에 보증 대상을 문의하십시오.", "A", None),
])
def test_policy_route(monkeypatch, question, source, model, quote):
    monkeypatch.setenv("TOK_RULE_REFUSE", "1")
    monkeypatch.setenv("TOK_NO_SPEC", "1")
    chunk = dict(chunk_id="example", applicable_models=["A"], document_id="manual",
                 pdf_page=3, text=source)
    sent = []
    def respond(_model, instructions, inputs, *_args, **_kwargs):
        assert quote and instructions == generation.SERVICE_PROMPT
        sent.append(inputs)
        assert OTHER_ROW not in str(inputs["excerpts"])
        return {"parts": [{"model": model, "refs": [1], "answer": quote}]}
    monkeypatch.setattr(generation, "structured_response", respond)
    result = generation.generate(question, [model] if model else [], [chunk], "gpt-6-luna", verify_specs=True)
    assert len(sent) == int(bool(quote))
    assert result["response"]["abstained"] == (quote is None)
    if quote:
        assert result["response"]["answer"] == quote
        assert result["response"]["evidence"][0]["pdf_page"] == 3

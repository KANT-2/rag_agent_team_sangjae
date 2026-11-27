"""공식 Responses API의 구조화 출력과 실제 토큰 사용량을 읽는다."""
import json
import os

import httpx


def structured_response(model, instructions, inputs, schema, *, kind, calls, timeout):
    if model != "gpt-6-luna":
        raise ValueError("공식 생성 모델은 gpt-6-luna만 사용할 수 있습니다")
    # TOK_INSTR_DENSE=1 등: 공통 지시문 앞부분만 압축 (11/27, 꺼지면 원래 그대로)
    from app.token_transforms import transform, restore
    instructions, inputs, schema, decode = transform(instructions, inputs, schema)
    response = httpx.post(
        "https://api.openai.com/v1/responses",
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
        json={"model": model, "store": False, "instructions": instructions,
              "input": json.dumps(inputs, ensure_ascii=False, separators=(",", ":")), "text": {"format": schema}},
        timeout=timeout,
    )
    response.raise_for_status()
    body = response.json()
    usage = body["usage"]
    if calls is not None:
        calls.append({"kind": kind, "model": model, "input_tokens": usage["input_tokens"],
                      "output_tokens": usage["output_tokens"]})
    if body["status"] != "completed":
        raise ValueError("모델 응답이 완료되지 않았습니다")
    text = "".join(part["text"] for msg in body["output"] if msg["type"] == "message"
                   for part in msg["content"] if part["type"] == "output_text")
    return restore(json.loads(text), decode)

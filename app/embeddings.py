import os

import httpx

MODEL = "text-embedding-3-small"
DIMENSIONS = 1024
REVISION = f"dimensions={DIMENSIONS}"


def embed_texts(texts, *, calls=None, timeout=60):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("프로젝트 .env에 OPENAI_API_KEY를 설정하세요")
    response = httpx.post(
        "https://api.openai.com/v1/embeddings",
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": MODEL, "input": texts, "dimensions": DIMENSIONS, "encoding_format": "float"},
        timeout=timeout,
    )
    response.raise_for_status()
    payload = response.json()
    if calls is not None:
        calls.append({"model": MODEL, "kind": "embedding",
                      "input_tokens": payload["usage"]["prompt_tokens"], "output_tokens": 0})
    items = sorted(payload["data"], key=lambda item: item["index"])
    if payload["model"] != MODEL or [item["index"] for item in items] != list(range(len(texts))):
        raise ValueError("임베딩 응답의 모델 또는 입력 번호가 일치하지 않습니다")
    vectors = [item["embedding"] for item in items]
    if any(len(vector) != DIMENSIONS for vector in vectors):
        raise ValueError("임베딩 응답 차원이 일치하지 않습니다")
    return vectors

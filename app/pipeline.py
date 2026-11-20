"""질문 하나를 처리하는 파이프라인 진입점.

지금은 연결 테스트용 임시 응답만 돌려준다. 검색·생성(B)이 준비되면
answer() 안에서 retrieve() → generate()를 호출하도록 바꾼다.

반환 형식은 docs/interfaces.md 3절의 generate() 반환값과 같다.
    {"response": {...}, "status": "...", "calls": [...], "error": None,
     "latency_ms": {"retrieval": ..., "rerank": ..., "generation": ...}}  # latency_ms는 선택
"""


class RetrievalError(Exception):
    """검색 단계 실패 (색인 없음, DB 연결 실패 등) → status RETRIEVAL_ERROR"""


class GenerationError(Exception):
    """생성 단계 실패 (LLM 호출 실패, 형식 깨짐 등) → status GENERATION_ERROR"""


CONNECTION_TEST_RESPONSE = {
    "answer": "연결 테스트용 응답입니다.",
    "evidence": [],
    "abstained": True,
}


def answer(question: str, request_id: str) -> dict:
    return {
        "response": dict(CONNECTION_TEST_RESPONSE),
        "status": "NO_EVIDENCE",
        "calls": [],
        "error": None,
    }

"""Runner가 호출하는 API 서버 (#23).

GET  /health        → 200 {"status": "ok"}. LLM·DB를 호출하지 않는다.
POST /agent/invoke  → 200 {"answer", "evidence", "abstained", ...}
                      어떤 실패에도 HTTP 200 + 거부 형식으로 응답하고, 원인은 로그에만 남긴다.

규격: docs/interfaces.md 3·4절, Portal 공지 621번.
"""
import asyncio
import json
import logging
import os
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app import config, pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("agent")

# redirect_slashes=False: "/health/"처럼 끝에 슬래시가 붙어도 307 리다이렉트를 하지 않는다.
app = FastAPI(title="Brother RAG Agent", redirect_slashes=False)

ERROR_ANSWER = "요청 처리 중 오류가 발생해 답변을 제공할 수 없습니다."
TIMEOUT_ANSWER = "제한 시간 안에 답변을 만들지 못해 답변을 제공할 수 없습니다."


def refusal(answer_text: str) -> dict:
    return {"answer": answer_text, "evidence": [], "abstained": True, "retrieved_chunk_ids": []}


def fit_response(resp: dict) -> dict:
    """공식 규격에 맞게 정리한다: answer는 빈 문자열 금지, evidence 최대 5개,
    retrieved_chunk_ids 최대 20개, 본문 64KB 이하."""
    out = dict(resp)
    answer = out.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        out["answer"] = ERROR_ANSWER
    if not isinstance(out.get("evidence"), list):
        out["evidence"] = []
    out["evidence"] = out["evidence"][: config.MAX_EVIDENCE]
    if "retrieved_chunk_ids" in out:
        ids = out["retrieved_chunk_ids"]
        out["retrieved_chunk_ids"] = ids[: config.MAX_RETRIEVED_IDS] if isinstance(ids, list) else []

    def size(d: dict) -> int:
        return len(json.dumps(d, ensure_ascii=False).encode("utf-8"))

    while size(out) > config.MAX_RESPONSE_BYTES and len(out["answer"]) > 1:
        overflow = size(out) - config.MAX_RESPONSE_BYTES
        cut = max(1, len(out["answer"]) - overflow // 3 - 16)  # 한글은 글자당 3바이트
        out["answer"] = out["answer"][:cut]
    return out


def write_run_log(record: dict) -> None:
    """runs/<run_id>.jsonl에 한 줄을 남긴다. 실패해도 응답에는 영향을 주지 않는다."""
    line = json.dumps(record, ensure_ascii=False)
    log.info("run_log %s", line[:500])
    try:
        os.makedirs(config.RUNS_DIR, exist_ok=True)
        with open(os.path.join(config.RUNS_DIR, f"{config.RUN_ID}.jsonl"), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError as e:
        log.warning("run_log 파일 기록 실패: %s", e)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/agent/invoke")
async def invoke(request: Request) -> JSONResponse:
    started = time.perf_counter()
    question, request_id = None, None
    status, error, calls, stage_latency = "OK", None, [], {}

    try:
        body = await request.json()
        if not isinstance(body, dict):
            raise ValueError("body must be a JSON object")
        question = body.get("question")
        request_id = body.get("request_id")
        if request_id is not None:
            request_id = str(request_id)
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string")
    except Exception as e:
        status = "GENERATION_ERROR"
        error = {"stage": "request", "type": type(e).__name__, "message": str(e)[:300]}
        response = refusal(ERROR_ANSWER)
    else:
        try:
            result = await asyncio.wait_for(
                run_in_threadpool(pipeline.answer, question, request_id), timeout=config.DEADLINE_S
            )
            response = result["response"]
            status = result.get("status", "OK")
            calls = result.get("calls") or []
            error = result.get("error")
            stage_latency = result.get("latency_ms") or {}
        except asyncio.TimeoutError:
            status = "TIMEOUT"
            error = {"stage": "deadline", "type": "TimeoutError", "message": f">{config.DEADLINE_S}s"}
            response = refusal(TIMEOUT_ANSWER)
        except pipeline.RetrievalError as e:
            status = "RETRIEVAL_ERROR"
            error = {"stage": "retrieval", "type": type(e).__name__, "message": str(e)[:300]}
            response = refusal(ERROR_ANSWER)
        except Exception as e:  # 생성 단계 및 예상하지 못한 오류
            status = "GENERATION_ERROR"
            error = {"stage": "generation", "type": type(e).__name__, "message": str(e)[:300]}
            response = refusal(ERROR_ANSWER)

    response = fit_response(response)
    total_ms = round((time.perf_counter() - started) * 1000, 1)

    write_run_log({
        "request_id": request_id,
        "question_id": None,  # 공식 Runner는 문항 번호를 보내지 않는다. DEV 평가기가 따로 기록한다.
        "question": question,
        "products": None,
        "commit": config.COMMIT,
        "config": config.PIPELINE_CONFIG,
        "response": response,
        "status": status,
        "latency_ms": {
            "total": total_ms,
            "retrieval": stage_latency.get("retrieval"),
            "rerank": stage_latency.get("rerank"),
            "generation": stage_latency.get("generation"),
        },
        "retry_count": 0,
        "calls": calls,
        "error": error,
        "cache_hit": None,
        "rewrite": None,
    })
    return JSONResponse(status_code=200, content=response)

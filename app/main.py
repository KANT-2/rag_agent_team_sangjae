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
import re
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app import config, pipeline, run_store

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("agent")

# redirect_slashes=False: "/health/"처럼 끝에 슬래시가 붙어도 307 리다이렉트를 하지 않는다.
app = FastAPI(title="Brother RAG Agent", redirect_slashes=False)

ERROR_ANSWER = "요청 처리 중 오류가 발생해 답변을 제공할 수 없습니다."
TIMEOUT_ANSWER = "제한 시간 안에 답변을 만들지 못해 답변을 제공할 수 없습니다."


def refusal(answer_text: str) -> dict:
    return {"answer": answer_text, "evidence": [], "abstained": True, "retrieved_chunk_ids": []}


def _nonneg_int(v) -> int | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, int) and v >= 0:
        return v
    return None


def build_usage(response: dict, calls: list, cache_hit: bool = False) -> tuple[dict, list[str]]:
    """API 규격 v2 usage를 만든다 (#41). 모든 응답(거부·오류 포함)에 붙인다.

    - cache_hit: 11/24 09:00부터 필수 불리언 (공지 #621). 캐시가 없거나 미적중이면 False.

    - 파이프라인이 response["usage"]를 주면 그 토큰 값을 쓰고 total만 다시 계산한다.
    - 없으면 calls(이번 요청의 실제 LLM 호출 기록)의 input/output 토큰을 합산한다.
    - LLM을 한 번도 부르지 않았으면(임시 응답, 요청 오류, 캐시 적중) 토큰은 0.
    토큰은 실제 API usage 값만 쓴다. 이 함수는 추정하지 않는다.
    """
    warnings: list[str] = []
    given = response.get("usage") if isinstance(response.get("usage"), dict) else None
    gen_calls = [c for c in (calls or []) if isinstance(c, dict) and c.get("kind", "generation") != "embedding"]
    if given is not None:
        tin, tout = _nonneg_int(given.get("input_tokens")), _nonneg_int(given.get("output_tokens"))
        if tin is None or tout is None:
            warnings.append(f"파이프라인 usage 토큰 형식 오류: {given}")
            tin, tout = tin or 0, tout or 0
        model = given.get("model") or config.OPENAI_MODEL
        emb = given.get("embedding_model") or config.OPENAI_EMBEDDING_MODEL
    else:
        tin = tout = 0
        for c in gen_calls:
            ci, co = _nonneg_int(c.get("input_tokens")), _nonneg_int(c.get("output_tokens"))
            if ci is None or co is None:
                warnings.append(f"calls 토큰 형식 오류: {c}")
            tin += ci or 0
            tout += co or 0
        model = next((c["model"] for c in gen_calls if c.get("model")), config.OPENAI_MODEL)
        emb = config.OPENAI_EMBEDDING_MODEL
    if model != config.OPENAI_MODEL:
        warnings.append(f"공식 생성 모델이 아님: {model}")
    if emb != config.OPENAI_EMBEDDING_MODEL:
        warnings.append(f"공식 임베딩 모델이 아님: {emb}")
    usage = {"model": model, "input_tokens": tin, "output_tokens": tout, "total_tokens": tin + tout,
             "embedding_model": emb, "cache_hit": cache_hit is True}
    return usage, warnings


_ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")  # 터미널 색상·커서 코드 (예: \x1b[31m)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")  # 줄바꿈(\n)·탭(\t)·\r을 뺀 제어 문자


def clean_answer(text: str) -> str:
    """모델 출력에 섞인 제어 문자를 지운다 (11/24 #39 20번: '*51'이 '\\x1a51', '\\x1b[31m*51\\x1b[0m'로 나옴).
    글자·줄바꿈·마크다운은 그대로 둔다."""
    return _CONTROL.sub("", _ANSI.sub("", text))


def fit_response(resp: dict) -> dict:
    """공식 규격에 맞게 정리한다: answer는 빈 문자열 금지, 제어 문자 제거, evidence 최대 5개,
    retrieved_chunk_ids 최대 20개, 본문 64KB 이하."""
    out = dict(resp)
    answer = out.get("answer")
    if isinstance(answer, str):
        answer = out["answer"] = clean_answer(answer)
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


def mask_secrets(text: str) -> str:
    """로그에 비밀이 섞이지 않게 DATABASE_URL·비밀번호(인코딩 전후)·API 키를 ***로 바꾼다."""
    from urllib.parse import unquote, urlsplit
    secrets = [os.getenv("DATABASE_URL", ""), os.getenv("OPENAI_API_KEY", "")]
    try:
        pw = urlsplit(secrets[0]).password or ""
    except ValueError:
        pw = ""
    if not pw and "://" in secrets[0] and "@" in secrets[0]:  # 특수문자 때문에 URL 해석이 깨진 경우
        pw = secrets[0].split("://", 1)[1].rsplit("@", 1)[0].partition(":")[2]
    secrets += [pw, unquote(pw)]
    for s in sorted({x for x in secrets if len(x) >= 4}, key=len, reverse=True):
        text = text.replace(s, "***")
    return re.sub(r"postgres(?:ql)?://\S+", "postgresql://***", text)


def write_run_log(record: dict, suffix: str = "") -> None:
    """runs/<run_id>.jsonl에 한 줄을 남긴다. 실패해도 응답에는 영향을 주지 않는다."""
    line = json.dumps(record, ensure_ascii=False)
    log.info("run_log %s", line[:500])
    if record.get("error"):  # 위 줄은 500자에서 잘려 error가 안 보이므로 따로 남긴다 (Vercel 로그 확인용)
        log.warning("run_error %s", mask_secrets(json.dumps(record["error"], ensure_ascii=False)))
    try:
        os.makedirs(config.RUNS_DIR, exist_ok=True)
        with open(os.path.join(config.RUNS_DIR, f"{config.RUN_ID}{suffix}.jsonl"), "a", encoding="utf-8") as f:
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
    status, error, calls, info = "OK", None, [], {}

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
            info = result
        except asyncio.TimeoutError:
            # 마감 전에 이미 부른 LLM 토큰은 알 수 없다 (스레드가 아직 돌고 있음) → 로그에 남긴다.
            status = "TIMEOUT"
            error = {"stage": "deadline", "type": "TimeoutError", "message": f">{config.DEADLINE_S}s"}
            response = refusal(TIMEOUT_ANSWER)
        except pipeline.RetrievalError as e:
            status = "RETRIEVAL_ERROR"
            error = {"stage": "retrieval", "type": type(e).__name__, "message": str(e)[:300]}
            calls = getattr(e, "calls", None) or []
            info = getattr(e, "info", {})
            response = refusal(ERROR_ANSWER)
        except Exception as e:  # 생성 단계 및 예상하지 못한 오류
            status = "GENERATION_ERROR"
            error = {"stage": "generation", "type": type(e).__name__, "message": str(e)[:300]}
            # 실패 전까지 실제로 부른 LLM 호출이 있으면 예외의 .calls로 넘겨받아 합산한다.
            calls = getattr(e, "calls", None) or []
            info = getattr(e, "info", {})
            response = refusal(ERROR_ANSWER)

    # 캐시(#28)가 붙으면 pipeline 결과에 cache_hit=True/False를 넣는다. 없으면 False.
    usage, usage_warnings = build_usage(response, calls, cache_hit=info.get("cache_hit") is True)
    response = {**response, "usage": usage}
    for w in usage_warnings:
        log.warning("usage %s", w)
    response = fit_response(response)
    total_ms = round((time.perf_counter() - started) * 1000, 1)

    stage_latency = info.get("latency_ms") or {}
    for stage in info.get("stages", []):
        write_run_log({"request_id": request_id, **stage}, ".retrieval")
    record = {
        "request_id": request_id,
        "question_id": None,  # 공식 Runner는 문항 번호를 보내지 않는다. DEV 평가기가 따로 기록한다.
        "question": question,
        "products": info.get("products"),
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
        "cache_hit": info.get("cache_hit"),  # 캐시 미사용이면 None (interfaces.md 4절)
        "rewrite": info.get("rewrite"),
        "usage_warnings": usage_warnings or None,
    }
    write_run_log(record)
    if run_store.ENABLED:  # 공식 평가 응답 보관 (Vercel /tmp·500자 로그로는 답변이 안 남는다). 실패해도 응답은 그대로.
        try:
            await asyncio.wait_for(run_in_threadpool(run_store.save, record, info.get("stages")),
                                   timeout=run_store.TIMEOUT_S + 1)
        except Exception as e:  # noqa: BLE001
            log.warning("run_store 대기 실패: %s", type(e).__name__)
    return JSONResponse(status_code=200, content=response)

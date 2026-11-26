"""Runner 요청의 모델 추출, 검색, 근거 기반 생성."""
from time import monotonic

from app import cache, config, heavy
from app.generation import generate
from app.products import extract_products
from app.procedures import procedure_context
from app.retrieval import complete_scope, retrieve
from app.rewrite import rewrite
from app.supplement import supplement_context


class RetrievalError(Exception):
    """색인·DB·검색 실패."""


class GenerationError(Exception):
    """답변 생성·형식 검증 실패."""


def answer(question: str, request_id: str) -> dict:
    started = monotonic()
    mode = config.PIPELINE_CONFIG["mode"]
    if mode == "stub":
        return {"response": {"answer": "연결 테스트용 응답입니다.", "evidence": [], "abstained": True},
                "status": "NO_EVIDENCE", "calls": [], "error": None}
    calls, stages = [], []
    if heavy.enabled():
        heavy.mark_start()
    match = extract_products(question)
    rewritten = rewrite(question)
    info = {"products": match.products, "rewrite": rewritten.log(), "stages": stages, "latency_ms": {}}
    cache_key, cached = cache.lookup(question, match.products)
    if cache_key is not None:
        info["cache_hit"] = cached is not None
    if cached is not None:  # 적중: LLM·검색을 부르지 않는다 (토큰 0)
        return {**cached, "calls": [], "error": None, **info}
    result = _answer(question, mode, started, calls, stages, match, rewritten, info)
    cache.save(cache_key, question, result)
    return result


def _answer(question, mode, started, calls, stages, match, rewritten, info) -> dict:
    try:
        chunks = []
        scope = None
        if match.products or not match.out_of_scope:
            chunks = retrieve(rewritten.query, match.products, mode, config.MAX_RETRIEVED_IDS,
                              calls=calls, stages=stages, original_question=question)
            if mode == "hybrid" and heavy.enabled() and chunks:
                # 정확도 우선(HEAVY=1): 하위 검색어로 문맥을 넓힌다. 범위 보완·절차 묶음 대신 넓은 문맥을 쓴다.
                chunks = heavy.gather(question, match.products, chunks, mode, calls=calls, stages=stages)
            elif mode == "hybrid" and config.PIPELINE_CONFIG["scope_completion"]:
                remaining = config.DEADLINE_S - (monotonic() - started)
                procedure = procedure_context(rewritten.query, match.products, chunks, stages, remaining)
                chunks, scope = procedure or complete_scope(question, match.products, chunks, stages,
                                                           seconds_left=remaining)
                if config.PIPELINE_CONFIG.get("selective_supplement", False):
                    chunks, scope = supplement_context(question, match.products, chunks, scope, stages)
    except Exception as exc:
        error = RetrievalError(str(exc))
        error.calls, error.info = calls, info
        raise error from exc
    retrieved = monotonic()
    info["latency_ms"]["retrieval"] = round((retrieved - started) * 1000, 1)
    if stages and stages[-1]["stage"] == "rerank":
        info["latency_ms"]["rerank"] = stages[-1]["latency_ms"]
        info["latency_ms"]["retrieval"] -= stages[-1]["latency_ms"]
    try:
        remaining = config.DEADLINE_S - (retrieved - started)
        if remaining <= 0:
            raise TimeoutError("검색 후 생성 대기 시간이 초과됐습니다")
        if heavy.enabled() and heavy.drafts() > 1 and mode == "hybrid":
            result = heavy.multi_draft(generate, question, match.products, chunks, config.OPENAI_MODEL,
                                       calls=calls, timeout=min(remaining, 40), scope=scope)
        else:
            result = generate(question, match.products, chunks, config.OPENAI_MODEL,
                              calls=calls, timeout=min(remaining, 35), scope=scope, verify_specs=mode == "hybrid")
        result.pop("_excerpts", None)
        if match.products and match.out_of_scope and result["status"] == "OK":
            result["response"]["answer"] += "\n" + ", ".join(match.out_of_scope) + "은 지원 대상 모델 범위 밖입니다."
    except Exception as exc:
        error = GenerationError(str(exc))
        error.calls, error.info = calls, info
        raise error from exc
    info["latency_ms"]["generation"] = round((monotonic() - retrieved) * 1000, 1)
    return {**result, **info}

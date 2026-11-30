"""Runner 요청의 모델 추출, 검색, 근거 기반 생성."""
import os
from concurrent.futures import ThreadPoolExecutor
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
    p9_job = None
    try:
        chunks = []
        scope = None
        if match.products or not match.out_of_scope:
            chunks = retrieve(rewritten.query, match.products, mode, config.MAX_RETRIEVED_IDS,
                              calls=calls, stages=stages, original_question=question)
            if mode == "hybrid" and heavy.enabled() and chunks:
                if os.getenv("TOK_HV_P9") == "1":   # 11/30 고친 HEAVY: p9 경로를 같은 검색 결과로 동시에 돌린다
                    p9_job = _start_p9(question, rewritten.query, match, list(chunks), started)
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
            try:
                result = heavy.multi_draft(generate, question, match.products, chunks, config.OPENAI_MODEL,
                                           calls=calls, timeout=min(remaining, 40), scope=scope)
            except Exception:
                p9 = _finish_p9(p9_job, calls, stages)
                if p9 is None:
                    raise
                stages.append({"stage": "hv_p9", "used": "fallback"})
                result = p9   # 초안이 모두 실패하면 p9 답을 그대로 낸다
            else:
                if p9_job is not None:
                    result = _combine_p9(result, _finish_p9(p9_job, calls, stages), stages)
            result.pop("_hv_nref", None)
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


# ---- 11/30 고친 HEAVY (TOK_HV_P9=1) ----
# 원래 HEAVY에 p9 경로(같은 env, HEAVY만 끈 기본 경로: 상위 TOK_TOP + 범위 보완)를 동시에 돌려
#  ① p9가 거부했고 HEAVY 초안이 1개 이상 거부했으면 거부, ② 근거 뒤에 p9 인용을 덧붙임(최대 5쪽),
#  ③ HEAVY 초안이 모두 실패하면 p9 답을 그대로 낸다. 답 문장은 HEAVY 그대로.
_P9_POOL = ThreadPoolExecutor(max_workers=16)


def _p9_path(question, query, match, chunks, started, calls, stages):
    heavy._OFF.set(True)   # 이 스레드에서만 HEAVY를 끈다
    scope = None
    if config.PIPELINE_CONFIG["scope_completion"]:
        remaining = config.DEADLINE_S - (monotonic() - started)
        procedure = procedure_context(query, match.products, chunks, stages, remaining)
        chunks, scope = procedure or complete_scope(question, match.products, chunks, stages, seconds_left=remaining)
        if config.PIPELINE_CONFIG.get("selective_supplement", False):
            chunks, scope = supplement_context(question, match.products, chunks, scope, stages)
    remaining = config.DEADLINE_S - (monotonic() - started)
    return generate(question, match.products, chunks, config.OPENAI_MODEL,
                    calls=calls, timeout=min(remaining, 35), scope=scope, verify_specs=True)


def _start_p9(question, query, match, chunks, started):
    sub_calls, sub_stages = [], []
    fut = _P9_POOL.submit(_p9_path, question, query, match, chunks, started, sub_calls, sub_stages)
    return fut, sub_calls, sub_stages, started


def _finish_p9(job, calls, stages):
    if job is None:
        return None
    fut, sub_calls, sub_stages, started = job
    try:
        res = fut.result(timeout=max(1.0, config.DEADLINE_S - 2 - (monotonic() - started)))
    except Exception as exc:
        stages.append({"stage": "hv_p9_error", "error": str(exc)[:200]})
        res = None
    calls.extend(sub_calls)   # 토큰 보고에 p9 호출도 넣는다
    if res is not None:
        res.pop("_excerpts", None)
        res["calls"] = calls
    return res


def _combine_p9(result, p9, stages):
    if p9 is None:
        return result
    nref = result.get("_hv_nref", 0)
    p9_refused = p9.get("status") != "OK" or (p9.get("response") or {}).get("abstained") is True
    if result.get("status") == "OK" and p9_refused and nref >= 1:
        stages.append({"stage": "hv_p9", "used": "refuse", "drafts_refused": nref})
        p9["calls"] = result.get("calls", p9.get("calls"))
        return p9   # p9의 거부 응답을 낸다
    if result.get("status") == "OK":
        resp = result["response"]
        ev = list(resp.get("evidence") or [])
        have = {(e.get("document_id"), e.get("pdf_page")) for e in ev}
        for e in (p9.get("response") or {}).get("evidence") or []:
            k = (e.get("document_id"), e.get("pdf_page"))
            if len(ev) >= int(os.getenv("TOK_HV_P9_EVMAX", "5")):
                break
            if k not in have:
                ev.append(e); have.add(k)
        resp["evidence"] = ev
    return result

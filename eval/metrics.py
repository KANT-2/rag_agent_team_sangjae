"""실행 로그 + 정답표 → 지표 리포트 (#26).

사용:
    python eval/metrics.py --gold eval/dev_gold.jsonl --run runs/dev-hybrid-v47-local.jsonl
    python eval/metrics.py --gold eval/holdout_gold.jsonl --run runs/x.jsonl --manual grades.json --out report.md

계산 규칙 (docs/interfaces.md 5절, 발제 분모)
- reviewed_semantics 문항은 검토된 전체 답변 또는 해시로 연결된 사실별 검토로만 확정하며 나머지는 미채점.
- Hit@5     정답형 문항만 분모. retrieved_chunk_ids 앞 5개 중 하나가 value 근거 페이지(또는 page_span)에 들면 1.
- Evidence  정답형 문항만 분모. 답변 evidence 앞 5개의 (document_id, pdf_page)가 value 근거와 맞으면 1.
            model_list·footnote 근거만 인용하면 0이고 cited_roles에 따로 남긴다.
- Answer    정답형 문항만 분모. key_any(또는 answer_options)가 있으면 자동 채점, 없으면 --manual 점수, 둘 다 없으면 미채점.
            통과 조건: 답이 비어 있지 않고 key_any의 모든 묶음에서 표현 하나 이상,
            answer_options가 있으면 그중 한 대안의 모든 묶음, require 정규식 일치, forbid 정규식 없음.
            (eval/grade_qsg_selfcheck.py judge()와 같은 규칙)
            숫자로 시작하는 key는 앞에 숫자·소수점이 붙으면 다른 수로 본다 ('20매'는 '120매'에서, '30'은 'T530DW'에서 불일치, key_in)
- Evidence  evidence_sets가 있으면 묶음 하나의 쪽을 모두 인용해야 1 (예: 627+628쪽), 없으면 value 쪽 하나와 겹치면 1.
- evidence_scoring이 separate_reference_coverage이면 일반 Evidence에서 빼고 앞 5개 인용과 참조 쪽의 일치 수를 별도 집계한다.
- Abstention 근거 없음·범위 밖 문항만 분모. abstained=true일 때만 올바른 거부 (Day-2 공지).
- 제외      정답표에 exclude_reason이 있는 문항은 문항별 표에만 남기고 모든 분모에서 뺀다 (예: H14 3D 프린팅 —
            사양으로 부분 답이 가능해 거절만 정답으로 보기 애매함).
- 오류·타임아웃은 모든 지표에서 0점이며 거부로 세지 않는다.
- P50/P95   완료 응답 기준 nearest-rank (평가기 HTTP 왕복).
- 토큰      응답 usage 합계. 재시도로 버려진 응답의 과금은 서버 로그에서 따로 확인한다.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

_DASHES = re.compile(r"[‐-―−﹘﹣－]")
# NFKC가 ①~⑳은 숫자로 바꾸지만 ❶~❿·➀~➉·➊~➓(빠른 설정 가이드 단계 표시 모양)는 그대로 둔다 → 같은 숫자로
_DINGBAT_DIGITS = {base + i: str(i + 1) for base in (0x2776, 0x2780, 0x278A) for i in range(10)}
# 위 첨자는 NFKC가 숫자로 붙여 버려 '19200²'이 '192002'가 된다 → 제곱 표시로 떼어 둔다
_DINGBAT_DIGITS.update({ord("¹"): "^1", ord("²"): "^2", ord("³"): "^3"})
# 천 단위 쉼표: '1,200' = '1200'. 뒤에 정확히 세 자리가 올 때만 ('2016,2019' 같은 나열은 그대로)
_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")


def _fold(s: str) -> str:
    return _DASHES.sub("-", unicodedata.normalize("NFKC", s.translate(_DINGBAT_DIGITS))).casefold()


def _norm(s: str) -> str:
    """key_any 비교용: NFKC, 원 문자 숫자(❻)를 숫자로, 여러 대시(‑ – — − 등)를 '-'로, 공백 제거, 대소문자 무시.
    생성 답에 'Wi‑Fi'(U+2011)·'920W'/'920 W' 같은 표기 차이가 흔해 그대로 비교하면 맞는 답을 놓친다."""
    return "".join(_fold(s).split())


def _spaced(s: str) -> str:
    """_norm과 같지만 공백을 한 칸으로 남긴다 — 숫자 경계 판정용 ('T530 7.2kg'이 't5307.2kg'으로 붙지 않게)."""
    return " ".join(_fold(s).split())


def key_in(key: str, text: str) -> bool:
    """답 원문(text)에 key가 있는지 (공백·대시·대소문자 무시). 숫자로 시작·끝나는 key는 숫자 경계를 본다:
    앞에 숫자·'숫자.'이 붙거나('20매'∉'120매', '30'∉'T530DW') 뒤에 숫자·'.숫자'가 이어지면('9'∉'T930', '0.1'∉'0.15')
    다른 수다 (11/24 400문항 원문 대조·채점기 검증). 천 단위 쉼표는 무시한다('1,200' = '1200')."""
    k = _norm(key)
    lead, tail = k[:1].isdigit(), k[-1:].isdigit()
    if not (lead or tail):
        return k in _norm(text)
    # 공백을 지우면 'T530 7.2kg'의 7.2 앞에 숫자가 붙어 보이므로, 공백을 남긴 문자열에서 key 글자 사이 공백만 허용한다
    # ('920 W' = '920W'). 앞 글자가 '숫자.'(소수점)이면 막지만 문장 끝 마침표 '입니다.2m'은 통과.
    pat = " ?".join(map(re.escape, _THOUSANDS.sub("", k)))
    if lead:
        pat = r"(?<![0-9])(?<![0-9]\.)" + pat
    if tail:
        pat += r"(?![0-9])(?!\.[0-9])"
    return re.search(pat, _THOUSANDS.sub("", _spaced(text))) is not None


def answer_body(gold: dict, text: str) -> str:
    """B4 응답이 질문을 그대로 인용하면 그 밖에 직접 쓴 내용만 답으로 평가한다."""
    question = gold.get("question", "").strip()
    if question and gold.get("question_id", "").startswith("B4-"):
        return text.replace(question, "").strip()
    return text


def answer_paths_verdict(gold: dict, text: str, cited) -> tuple[bool, bool, str] | None:
    """답 경로별 key + 근거 묶음 짝 채점 (11/24 상재님·희주 합의). 정답표에 answer_paths가 없으면 None.

    answer_paths: [{"label", "key_any": [[...]], "evidence_sets": [[{document_id, pdf_page}, ...]], "required": bool,
                    "unless": [이 표현이 답에 있으면 이 경로로 보지 않음]}]
    - 답: required 경로는 모두 충족, 그리고 경로가 하나 이상 충족 (예: QS31 '표시선' 또는 '250매')
    - 근거: 답에서 충족된 경로마다 그 경로의 근거 묶음 하나를 모두 인용 ('250매'라고 답하면 625쪽이 있어야 함).
      충족된 경로가 없으면 아무 경로의 근거 묶음이라도 인용하면 근거 통과 (답이 틀려도 근거 지표는 따로 본다).
    QSG 채점기(grade_qsg_selfcheck.judge)도 이 함수를 그대로 쓴다."""
    paths = gold.get("answer_paths")
    if not paths:
        return None
    flat = _norm(text)
    cited = set(cited)
    groups_ok = lambda groups: all(any(key_in(k, text) for k in grp) for grp in groups)
    covered = lambda p: any({(x["document_id"], x["pdf_page"]) for x in s} <= cited for s in p["evidence_sets"])
    # unless: 이 표현이 있으면 그 경로로 보지 않는다 (메뉴 경로 답에도 'OK'·'▲/▼'가 나와 가이드 경로와 겹치는 경우)
    hit = [p for p in paths if groups_ok(p["key_any"]) and not any(_norm(u) in flat for u in p.get("unless", []))]
    why = [f"필수 답 경로 '{p['label']}' 없음" for p in paths if p.get("required") and p not in hit]
    if not hit:
        why.append("어느 답 경로의 조건도 충족하지 않음")
    ev = all(covered(p) for p in hit) if hit else any(covered(p) for p in paths)
    return not why, ev, "; ".join(why)


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CHUNKS = ROOT / "data" / "chunks" / "chunks.jsonl"
ANSWERABLE = "answerable"
CHUNK_PAGE = re.compile(r"#p(\d+)")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def load_chunk_meta(path: Path | None) -> dict:
    """chunk_id → 메타데이터. 파일이 없으면 빈 사전(청크 ID의 #pNNN으로 페이지를 읽는다)."""
    if not path or not Path(path).exists():
        return {}
    return {r["chunk_id"]: r for r in load_jsonl(path)}


def chunk_pages(chunk_id: str, meta: dict) -> set[tuple[str, int]]:
    m = meta.get(chunk_id)
    if m:
        span = m.get("page_span") or [m["pdf_page"], m["pdf_page"]]
        return {(m["document_id"], p) for p in range(span[0], span[-1] + 1)}
    doc, _, rest = chunk_id.partition("#")
    page = CHUNK_PAGE.search("#" + rest)
    return {(doc, int(page.group(1)))} if page else set()


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    return s[max(0, math.ceil(p / 100 * len(s)) - 1)]


def grade_one(gold: dict, rec: dict | None, meta: dict, manual: dict) -> dict:
    qid = gold["question_id"]
    answerable = gold.get("type") == ANSWERABLE
    row = {"question_id": qid, "type": gold.get("type"), "answerable": answerable,
           "status": "MISSING", "hit5": None, "evidence": None, "answer": None,
           "abstention_ok": None, "refused": False, "cited_roles": [], "model_coverage": None,
           "cited": [], "latency_ms": None, "tokens": 0, "answer_text": "",
           "excluded": bool(gold.get("exclude_reason"))}
    failed = rec is None or rec.get("response") is None or rec.get("error") is not None
    if rec is not None:
        row["status"] = rec.get("status", "?")
        row["latency_ms"] = (rec.get("latency_ms") or {}).get("total")
    resp = {} if failed else rec["response"]
    usage = resp.get("usage") or {}
    row["tokens"] = usage.get("total_tokens") or 0
    row["answer_text"] = (resp.get("answer") or "").replace("\n", " ")
    # 거부 = abstained=true만 인정 (Day-2 공지·QSG 채점기와 같음). 답 문장의 '설명서에 없' 같은 말은 거부로 세지 않는다.
    row["refused"] = not failed and resp.get("abstained") is True

    if not answerable:
        row["abstention_ok"] = row["refused"]
        return row

    value = [g for g in gold.get("gold", []) if g.get("role", "value") == "value"]
    value_pages = {(g["document_id"], g["pdf_page"]) for g in value}
    top5 = (resp.get("retrieved_chunk_ids") or [])[:5]
    top5_pages = set().union(*[chunk_pages(c, meta) for c in top5]) if top5 else set()
    row["hit5"] = int(bool(top5_pages & value_pages))

    cited = [(e.get("document_id"), e.get("pdf_page")) for e in (resp.get("evidence") or [])[:5]
             if e.get("pdf_page") is not None]
    row["cited"] = cited
    sets = gold.get("evidence_sets")
    text = answer_body(gold, resp.get("answer") or "")
    paths = answer_paths_verdict(gold, text, cited)
    if gold.get("evidence_scoring") == "separate_reference_coverage":
        reference = {(p["document_id"], p["pdf_page"]) for p in gold["gold"]}
        row["reference_pages_matched"] = len(reference.intersection(cited))
        row["reference_pages_total"] = len(reference)
    elif paths is not None:  # 답 경로별 근거 짝 (answer_paths)
        row["evidence"] = int(paths[1])
    elif sets:  # 묶음 하나의 쪽을 모두 인용해야 통과 (값과 조건이 다른 쪽에 나뉜 경우)
        row["evidence"] = int(any({(x["document_id"], x["pdf_page"]) for x in s} <= set(cited) for s in sets))
    else:
        row["evidence"] = int(bool(set(cited) & value_pages))
    row["cited_roles"] = sorted({g.get("role") for g in gold.get("gold", [])
                                 if g.get("role", "value") != "value"
                                 and (g["document_id"], g["pdf_page"]) in set(cited)})

    models = sorted({g["model"] for g in value if g.get("model")})
    if models:
        found = sum(1 for m in models
                    if top5_pages & {(g["document_id"], g["pdf_page"]) for g in value if g.get("model") == m})
        row["model_coverage"] = f"{found}/{len(models)}"

    if failed or row["refused"]:
        row["answer"] = 0
        row["answer_reason"] = "오류 또는 누락" if failed else "abstained"
    elif gold.get("grading_mode") == "reviewed_semantics":
        if __package__:
            from .semantic_review import semantic_grade
        else:
            from semantic_review import semantic_grade
        row["answer"], row["answer_reason"], pending = semantic_grade(gold, text, manual)
        if pending is not None:
            row["semantic_review"] = pending
    elif "key_any" in gold or gold.get("answer_options") or gold.get("answer_paths"):
        def missing(groups):
            return [grp for grp in groups if not any(key_in(k, text) for k in grp)]

        reasons = []
        if not text.strip():
            reasons.append("빈 답")
        absent = missing(gold.get("key_any") or [])
        if absent:
            reasons.append(f"key 없음 {absent[0][:3]}")
        if gold.get("answer_options") and not any(not missing(o) for o in gold["answer_options"]):
            reasons.append("대안 답의 조건 미충족")
        if gold.get("require") and not re.search(gold["require"], text, re.I | re.S):
            reasons.append("필수 동작 순서 또는 조건 미충족")
        if paths is not None and not paths[0]:
            reasons.append(paths[2])
        for pattern in gold.get("forbid", []):
            if re.search(pattern, text, re.I):
                reasons.append(f"forbid {pattern}")
                break
        row["answer_reason"] = "; ".join(reasons)
        row["answer"] = int(not reasons)
    elif qid in manual:
        row["answer"] = manual[qid]
    return row


def summarize(rows: list[dict], price_in: float | None = None, price_out: float | None = None,
              records: list[dict] | None = None) -> dict:
    # exclude_reason이 있는 문항(공식 채점 판단이 애매한 질문)은 표에는 남기고 점수 분모에서는 뺀다
    ans = [r for r in rows if r["answerable"] and not r["excluded"]]
    neg = [r for r in rows if not r["answerable"] and not r["excluded"]]
    graded = [r for r in ans if r["answer"] is not None]
    evidence_scores = [r["evidence"] for r in ans if r["evidence"] is not None]
    done = [r["latency_ms"] for r in rows if r["status"] in ("OK", "NO_EVIDENCE") and r["latency_ms"] is not None]
    by_status: dict[str, int] = {}
    for r in rows:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
    tin = tout = 0
    for rec in records or []:
        u = (rec.get("response") or {}).get("usage") or {}
        tin += u.get("input_tokens") or 0
        tout += u.get("output_tokens") or 0
    cost = None
    if price_in is not None and price_out is not None:
        cost = round(tin / 1e6 * price_in + tout / 1e6 * price_out, 4)
    return {
        "n": len(rows), "answerable_n": len(ans), "negative_n": len(neg), "by_status": by_status,
        "excluded_n": sum(1 for r in rows if r["excluded"]),
        "hit5": sum(r["hit5"] for r in ans), "evidence": sum(evidence_scores),
        "evidence_n": len(evidence_scores),
        "separate_evidence": {
            r["question_id"]: (r["reference_pages_matched"], r["reference_pages_total"])
            for r in ans if "reference_pages_total" in r
        },
        "answer": sum(r["answer"] for r in graded), "answer_graded_n": len(graded),
        "answer_ungraded_n": len(ans) - len(graded),
        "false_abstention": sum(1 for r in ans if r["refused"]),
        "abstention": sum(1 for r in neg if r["abstention_ok"]),
        "false_answer": sum(1 for r in neg if not r["abstention_ok"]),
        "p50_ms": percentile(done, 50), "p95_ms": percentile(done, 95), "completed_n": len(done),
        "tokens_total": sum(r["tokens"] for r in rows), "tokens_in": tin, "tokens_out": tout, "cost_usd": cost,
    }


def normalize_record(rec: dict) -> dict:
    """run_qsg_selfcheck.py 형식(answer·evidence·candidates가 최상위)을 run_eval.py 형식으로 바꾼다."""
    if "response" in rec or "answer" not in rec:
        return rec
    failed = bool(rec.get("error"))
    response = None if failed else {
        "answer": rec.get("answer") or "", "abstained": rec.get("abstained") is True,
        "evidence": rec.get("evidence") or [], "retrieved_chunk_ids": rec.get("candidates") or [],
    }
    latency = rec.get("latency_s")
    status = rec.get("status") or ("GENERATION_ERROR" if failed else
                                   "NO_EVIDENCE" if rec.get("abstained") else "OK")
    return {**rec, "response": response, "status": status,
            "error": {"stage": "pipeline", "message": rec["error"]} if failed else None,
            "latency_ms": {"total": None if latency is None else latency * 1000}}


def match_record(gold: dict, records: list[dict]) -> dict | None:
    qid = gold["question_id"]
    if qid.startswith("B4-"):
        return next((r for r in records
                     if (r.get("question_id") == qid and
                         ("question" not in r or r["question"] == gold["question"]))
                     or (not r.get("question_id") and r.get("question") == gold["question"])), None)
    for test in (lambda r: r.get("question_id") == qid,
                 lambda r: gold.get("request_id") and r.get("request_id") == gold["request_id"],
                 lambda r: (r.get("request_id") or "") == qid or (r.get("request_id") or "").endswith("-" + qid),
                 lambda r: r.get("question") == gold.get("question")):
        hits = [r for r in records if test(r)]
        if hits:
            return hits[-1]
    return None


def match_b400_run(gold_rows: list[dict], records: list[dict]) -> list[dict]:
    """판본마다 질문이 다를 수 있다. 명시적 문항 ID 또는 유일하게 일치하는 원문으로만 매칭한다."""
    by_id = {g["question_id"]: g for g in gold_rows}
    if len(by_id) != len(gold_rows):
        raise ValueError("정답표에 중복 ID가 있습니다.")
    by_question = {}
    for g in gold_rows:
        by_question.setdefault(g["question"], []).append(g["question_id"])
    matched = {}
    for r in records:
        qid = r.get("question_id")
        if not qid:
            options = by_question.get(r.get("question"), [])
            if len(options) != 1:
                raise ValueError("문항 ID가 없고 질문 원문으로 문항을 특정할 수 없습니다.")
            qid = options[0]
        if qid not in by_id or qid in matched:
            raise ValueError(f"정답표에 없거나 중복된 응답 ID: {qid}")
        if "question" in r and r["question"] != by_id[qid]["question"]:
            raise ValueError(f"{qid}: 응답 질문 원문이 정답표와 다릅니다.")
        matched[qid] = r
    missing = by_id.keys() - matched.keys()
    if missing:
        raise ValueError(f"응답에 없는 ID: {sorted(missing)}")
    return [matched[qid] for qid in by_id]


def evaluate(gold_rows: list[dict], records: list[dict], meta: dict | None = None, manual: dict | None = None,
             price_in: float | None = None, price_out: float | None = None) -> tuple[dict, list[dict]]:
    """같은 문항 기록이 여러 번 있으면 마지막 기록을 쓴다."""
    records = [normalize_record(r) for r in records]
    if any(g["question_id"].startswith("B4-") for g in gold_rows):
        found = match_b400_run(gold_rows, records)
    else:
        found = [match_record(g, records) for g in gold_rows]
    rows = [grade_one(g, rec, meta or {}, manual or {}) for g, rec in zip(gold_rows, found)]
    used = [rec for rec in found if rec is not None]
    return summarize(rows, price_in, price_out, used), rows


def frac(a, n) -> str:
    return "-" if not n else f"{a:g}/{n} ({a / n:.1%})"


def score_cells(s: dict) -> tuple[str, str]:
    """score_log의 Hit@5 · Answer 칸."""
    hit = "-" if not s["answerable_n"] else f"{s['hit5']}/{s['answerable_n']}"
    if not s["answer_graded_n"]:
        ans = "미채점"
    else:
        ans = f"{s['answer']:g}/{s['answer_graded_n']}"
        if s["answer_ungraded_n"]:
            ans += f" (+{s['answer_ungraded_n']} 미채점)"
    return hit, ans


def render_markdown(title: str, s: dict, rows: list[dict]) -> str:
    ms = lambda v: "-" if v is None else f"{v:.0f}"
    out = [f"# 지표 리포트 · {title}", "",
           "| 지표 | 값 | 분모 |", "|---|---|---|",
           f"| Hit@5 | {frac(s['hit5'], s['answerable_n'])} | 정답형 |",
           f"| Evidence | {frac(s['evidence'], s['evidence_n'])} | 근거 채점 대상 정답형 |",
           *(f"| 별도 근거 · {qid} | {found}/{total}쪽 | 앞 5개 인용 중 일치한 참조 쪽 |"
             for qid, (found, total) in s["separate_evidence"].items()),
           f"| Answer | {frac(s['answer'], s['answer_graded_n'])} | 채점된 정답형 (미채점 {s['answer_ungraded_n']}) |",
           f"| 정답형인데 거부 | {s['false_abstention']}/{s['answerable_n']} | 정답형 |",
           f"| Abstention | {frac(s['abstention'], s['negative_n'])} | 근거 없음·범위 밖 |",
           f"| False Answer | {s['false_answer']}/{s['negative_n']} | 근거 없음·범위 밖 |",
           f"| P50 / P95 | {ms(s['p50_ms'])} / {ms(s['p95_ms'])} ms | 완료 {s['completed_n']}건, 평가기 왕복 |",
           f"| 토큰 | {s['tokens_total']:,} (입력 {s['tokens_in']:,} · 출력 {s['tokens_out']:,}) | 응답 usage |",
           f"| 비용 | {'-' if s['cost_usd'] is None else '$' + str(s['cost_usd'])} | --price-in/--price-out |",
           f"| 상태 | {s['by_status']} | 전체 {s['n']} |", "",
           "## 문항별", "",
           "| 문항 | 유형 | 상태 | Hit@5 | Evidence | Answer | 거부 | 모델 | 인용 | 답변 |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    mark = lambda v: "-" if v is None else ("O" if v == 1 else ("△" if v == 0.5 else "X"))
    for r in rows:
        refuse = mark(r["abstention_ok"]) if not r["answerable"] else ("거부" if r["refused"] else "")
        cited = ", ".join(f"{d.split('-')[1] if '-' in d else d}{p}" for d, p in r["cited"])
        if r["cited_roles"]:
            cited += f" [{','.join(r['cited_roles'])}]"
        text = r["answer_text"][:80].replace("|", "/")
        out.append(f"| {r['question_id']} | {r['type']}{' (점수 제외)' if r['excluded'] else ''} | {r['status']} | {mark(r['hit5'])} | {mark(r['evidence'])} "
                   f"| {'검토 대기' if r.get('semantic_review') else mark(r['answer'])} | {refuse} | {r['model_coverage'] or ''} | {cited} | {text} |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="실행 로그와 정답표로 지표 계산 (#26)")
    ap.add_argument("--gold", required=True)
    ap.add_argument("--run", required=True, help="runs/<run_id>.jsonl (run_eval.py 형식)")
    ap.add_argument("--chunks", default=str(DEFAULT_CHUNKS), help="page_span 조회용. 없으면 청크 ID로 페이지 판정")
    ap.add_argument("--manual", help='기존 수동 점수 또는 --review-out으로 내보낸 사실별 검토 JSON')
    ap.add_argument("--review-out", help='의미 검토 대기 문항·답변·필수 사실을 JSON으로 저장')
    ap.add_argument("--price-in", type=float, help="입력 100만 토큰당 USD")
    ap.add_argument("--price-out", type=float, help="출력 100만 토큰당 USD")
    ap.add_argument("--out", help="리포트 .md 경로 (생략하면 화면에만)")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    manual = json.loads(Path(a.manual).read_text(encoding="utf-8")) if a.manual else {}
    s, rows = evaluate(load_jsonl(Path(a.gold)), load_jsonl(Path(a.run)), load_chunk_meta(Path(a.chunks)),
                       manual, a.price_in, a.price_out)
    md = render_markdown(Path(a.run).stem, s, rows)
    print(md)
    pending = {r['question_id']: r['semantic_review'] for r in rows if r.get('semantic_review')}
    review_path = a.review_out or (str(a.out) + '.review.json' if a.out and pending else None)
    if review_path:
        Path(review_path).parent.mkdir(parents=True, exist_ok=True)
        Path(review_path).write_text(json.dumps(pending, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'의미 검토 대기 {len(pending)}건: {review_path}')
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(md, encoding="utf-8")
        print(f"리포트: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

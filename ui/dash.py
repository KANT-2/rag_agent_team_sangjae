"""대시보드 화면 밖 로직: 지표 칸·판정·단계 로그를 표시용으로 정리한다. Streamlit 없이 테스트한다."""
from __future__ import annotations

import random

DOC_SHORT = {"MAN-INKJET-CVT830": "잉크젯", "MAN-LASER-CVL2508": "레이저",
             "QSG-INKJET-CVT830": "잉크젯 QSG", "QSG-LASER-CVL2480": "레이저 QSG"}
LOWER_BETTER = {"False Answer", "P95_ms"}
LABELS = {"P95_ms": "P95", "tokens": "토큰"}


# ── 지표 칸 ──────────────────────────────────────────────────────────────────
def _fmt(key: str, v: float) -> str:
    if key == "Composite":
        return f"{v:.2f}"
    if key == "P95_ms":
        return f"{round(v):,} ms"
    if key == "tokens":
        return f"{round(v):,}"
    return f"{v:.1f}%"


def _pct(key: str, v: float) -> float:
    if key == "P95_ms":
        return max(0.0, 100 - v / 15000 * 100)  # 15초면 0
    if key == "tokens":
        return min(100.0, v / 250000 * 100)
    if key == "False Answer":
        return 100 - v
    return v


def _delta(key: str, v: float, pv: float | None, since: str) -> tuple[str, bool | None]:
    if pv is None:
        return "첫 기록 · 비교 기준 없음", None
    d = v - pv
    sign = "+" if d > 0 else "−" if d < 0 else "±"
    if key == "P95_ms":
        text = f"{sign}{abs(round(d)):,} ms" + (" 빨라짐" if d < 0 else " 느려짐" if d > 0 else "")
    elif key == "tokens":
        text = f"{sign}{abs(round(d)):,}"
    elif key == "Composite":
        text = f"{sign}{abs(d):.2f}"
    else:
        text = f"{sign}{abs(d):.1f}%p"
    good = None if d == 0 or key == "tokens" else ((d < 0) if key in LOWER_BETTER else (d > 0))
    return f"{text} · {since}", good


def metric_tiles(metrics: dict, prev: dict | None = None, since: str = "이전 대비") -> list[dict]:
    out = []
    for key, v in metrics.items():
        if v is None:
            out.append({"label": LABELS.get(key, key), "value": "-", "pct": None, "delta": "", "good": None})
            continue
        pv = (prev or {}).get(key)
        delta, good = _delta(key, v, pv, since)
        out.append({"label": LABELS.get(key, key), "value": _fmt(key, v), "pct": _pct(key, v),
                    "delta": delta, "good": good})
    return out


def test_metrics(scores: list[dict]) -> dict:
    """세트별 metrics.evaluate 요약을 합쳐 리더보드와 같은 지표로. Composite는 Day-3 규칙(Answer 70 · Evidence 30)."""
    tot = lambda k: sum(s.get(k) or 0 for s in scores)
    pct = lambda a, n: None if not n else 100 * a / n
    answer = pct(tot("answer"), tot("answer_graded_n"))
    evidence = pct(tot("evidence"), sum(s.get("evidence_n", s.get("answerable_n", 0)) for s in scores))
    p95 = max((s["p95_ms"] for s in scores if s.get("p95_ms") is not None), default=None)
    return {
        "Composite": None if answer is None or evidence is None else 0.7 * answer + 0.3 * evidence,
        "Answer": answer, "Evidence": evidence, "Hit@5": pct(tot("hit5"), tot("answerable_n")),
        "Abstention": pct(tot("abstention"), tot("negative_n")),
        "False Answer": pct(tot("false_answer"), tot("negative_n")),
        "P95_ms": p95, "tokens": tot("tokens_total"),
    }


# ── 판정 ─────────────────────────────────────────────────────────────────────
def verdict(row: dict) -> tuple[str, str]:
    """metrics.evaluate 문항 행 → (판정, 색 종류 ok/part/fail)."""
    if row.get("status") not in ("OK", "NO_EVIDENCE"):
        return row.get("status") or "실패", "fail"
    if row.get("type") == "unscored":  # 정답표 없는 공식 회차 질문: 답변만 보고 맞다/틀리다는 따지지 않는다
        return "채점 안 함", "none"
    if not row.get("answerable"):
        return ("올바른 거부", "ok") if row.get("abstention_ok") else ("거부 실패", "fail")
    if row.get("refused"):
        return "오거부", "fail"
    if row.get("answer") is None:
        return ("근거 맞음 · 답 미채점", "part") if row.get("evidence") else ("답 미채점", "part")
    if row["answer"] >= 1:
        if "reference_pages_total" in row:
            return "정답 · 근거 별도", "ok"
        return ("정답", "ok") if (row.get("evidence") or 0) >= 1 else ("근거 부족", "part")
    return "오답", "fail"


def is_miss(row: dict) -> bool:
    return verdict(row)[1] not in ("ok", "none")


def pick_questions(gold_rows: list[dict], scope: str, missed: set[str] | None = None,
                   n_random: int = 10, seed: int | None = None) -> list[dict]:
    if scope == "rand":
        rows = list(gold_rows)
        random.Random(seed).shuffle(rows)
        return rows[:n_random]
    if scope == "miss":
        return [g for g in gold_rows if g["question_id"] in (missed or set())]
    return list(gold_rows)


# ── 단계 로그 ────────────────────────────────────────────────────────────────
def short_chunk(cid: str) -> str:
    """'MAN-INKJET-CVT830#p057#01' → '잉크젯 p57#01'"""
    parts = cid.split("#")
    doc = DOC_SHORT.get(parts[0], parts[0])
    if len(parts) >= 2 and parts[1].startswith("p"):
        page = parts[1][1:].lstrip("0") or "0"
        return f"{doc} p{page}" + (f"#{parts[2]}" if len(parts) > 2 else "")
    return f"{doc} {'#'.join(parts[1:])}".strip()


def chunk_page(cid: str) -> tuple[str, int | None]:
    parts = cid.split("#")
    try:
        return parts[0], int(parts[1][1:])
    except (IndexError, ValueError):
        return parts[0], None


def stage_rows(stages: list[dict], gold: list[dict] | None = None, k: int = 5) -> list[dict]:
    """서버 .retrieval 기록 → {name, detail, ms}. 정답표 쪽과 같은 후보에는 ✓를 붙인다."""
    gold_pages = {(g.get("document_id"), g.get("pdf_page")) for g in gold or []}
    rows = []
    for s in stages:
        cands = sorted(s.get("candidates") or [], key=lambda c: c.get("rank") or 0)
        bits = []
        for c in cands[:k]:
            mark = " ✓" if chunk_page(c.get("chunk_id", "")) in gold_pages else ""
            bits.append(f"{c.get('rank')} {short_chunk(c.get('chunk_id', ''))}{mark}")
        hit = next((c.get("rank") for c in cands if chunk_page(c.get("chunk_id", "")) in gold_pages), None)
        detail = " · ".join(bits) or ("추가 " + ", ".join(map(short_chunk, s.get("added_ids") or [])) or "-")
        if gold_pages:
            detail = (f"정답 쪽 {hit}위 · " if hit else "정답 쪽 없음 · ") + detail
        ms = s.get("latency_ms")
        rows.append({"name": s.get("stage", "?"), "detail": detail, "ms": "-" if ms is None else f"{ms:,.0f} ms"})
    return rows


def log_chips(record: dict | None, request_id: str | None = None) -> list[str]:
    if not record:
        return [f"request_id {request_id}", "서버 로그 없음"] if request_id else []
    lat = record.get("latency_ms") or {}
    chips = [f"status {record.get('status')}"]
    for k in ("total", "retrieval", "generation"):
        if lat.get(k) is not None:
            chips.append(f"{k} {lat[k]:,.0f} ms")
    usage = (record.get("response") or {}).get("usage") or {}
    if usage.get("total_tokens") is not None:
        chips.append(f"토큰 {usage.get('input_tokens', 0):,}+{usage.get('output_tokens', 0):,}")
    chips.append("cache hit" if record.get("cache_hit") else "cache miss")
    if record.get("error"):
        chips.append(f"error {record['error'].get('stage')}:{record['error'].get('type')}")
    chips.append(f"request_id {record.get('request_id')}")
    return chips


def evidence_labels(evidence: list[dict]) -> list[str]:
    return [f"{DOC_SHORT.get(e.get('document_id'), e.get('document_id'))} p.{e.get('pdf_page')}" for e in evidence]


def gold_ranks(stages: list[dict], gold: list[dict] | None) -> str:
    """정답 쪽이 단계별로 몇 위였는지: 'bm25 1 · vector 20위 밖 · rrf 6'. 정답 쪽이나 기록이 없으면 빈 문자열."""
    pages = {(g.get("document_id"), g.get("pdf_page")) for g in gold or []}
    if not pages or not stages:
        return ""
    bits = []
    for s in stages:
        cands = s.get("candidates") or []
        if not cands:
            continue
        hit = min((c.get("rank") or 99 for c in cands if chunk_page(c.get("chunk_id", "")) in pages), default=None)
        bits.append(f"{s.get('stage', '?')} {hit if hit is not None else f'{len(cands)}위 밖'}")
    return " · ".join(bits)


def verdict_counts(kinds: list[str]) -> dict[str, int]:
    """판정 분포: 정확(ok) · 부분(part) · 오답/오거부(fail)."""
    return {k: sum(1 for x in kinds if x == k) for k in ("ok", "part", "fail")}


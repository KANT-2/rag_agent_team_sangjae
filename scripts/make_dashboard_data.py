"""모니터링 대시보드용 데이터 만들기 → data/dashboard/*.json (Git 밖).

    python scripts/make_dashboard_data.py

각 파일은 {"rows": [...], "meta": [...]} 형식이다. 청크 원문은 넣지 않고 개수·순위·상태만 넣는다.
GitHub 이슈는 gh CLI로 읽는다 (로그인 필요).
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.products import all_targets, document_of  # noqa: E402
from eval.compare_chunk_versions import evaluate  # noqa: E402

OUT = ROOT / "data" / "dashboard"
KST = timezone(timedelta(hours=9))
NOW = datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")
CODE = Path(__file__).read_text(encoding="utf-8")
REPO = "KANT-2/rag_agent_team_sangjae"

BASIS_KO = {
    "section_model_list": "절의 '관련 모델' 줄",
    "inline_model_block": "절 안 모델별 블록",
    "chapter_default": "장 기본값 (팩스=MFC 등)",
    "ancestor_model_list": "상위 절의 '관련 모델' 줄",
    "spec_table": "사양표 (전 모델 공통 행)",
    "spec_row_group": "사양표 모델 그룹",
    "spec_capability_rule": "사양표 기능 규칙",
    "table_row_models": "표 행 첫 칸의 모델 목록",
}

# 지난 버전 비교는 eval/compare_chunk_versions.py 실행 결과 (docs/chunking_eval.md, 2026-11-22)
VERSIONS = [
    ("v1", "7e529b7", 1372, "649e1568", 0.95, 0.67, 0.83, 0.69, "절 단위 라벨, 사양표 모델 그룹"),
    ("v2", "9636f55", 1359, "63f490e8", 0.95, 0.70, 0.83, 0.69, "각주 오인 수정, 빈 사양 행 제거"),
    ("v3", "0dcdaa5", 1448, "fe491e47", 0.95, 0.77, 0.75, 0.62, "본문 여러 열 표를 행 단위로"),
    ("v3.1", "1ebc633", 1279, "fa7ad8ca", 0.95, 0.77, 0.75, 0.67, "링크 목록 조각 제거, 이웃 연결"),
    ("v4", "f3ac055", 1512, "5739b56c", 1.00, 0.78, 0.83, 0.69, "절 안 모델별 블록 분리"),
    ("v4.2", "33abe1b", 1513, "685b26c7", 1.00, 0.78, 0.83, 0.69, "표 안 각주 번호 → 각주 내용"),
    ("v4.3", "3c8f93f", 1527, "48c64298", 1.00, 0.78, 0.92, 0.71,
     "표 행 첫 칸의 모델 목록으로 행 라벨. 확인용 0.92는 H01을 보고 만든 리라이트 규칙(#64) 포함"),
    ("v4.4", "9db5898", 1528, "c2758297", 1.00, 0.78, 0.92, 0.82,
     "사양표 가운데 칸(음압/인쇄·대기)·괄호 머리 값, 표에 붙인 각주 줄 정리 (P09 49 dB)"),
    # v4.6~ (11/24 재측정): 각 버전의 마지막 커밋으로 청크를 다시 만들고 11/24 main의 리라이트 규칙으로 잰 값.
    # 위 행들은 그때의 규칙으로 잰 값이라 확인용 숫자를 바로 비교하지 않는다 (v4.4 0.92 → 규칙이 바뀐 뒤 1.00).
    ("v4.6", "9002bc8", 1528, "354963f4", 1.00, 0.81, 1.00, 0.90,
     "모델 범위·끊긴 사양 행·각주 복구 (제출 8번 분석). 11/23 2차 제출(100점)은 v4.7"),
    ("v4.7", "e518113", 1528, "5a152b85", 1.00, 0.81, 1.00, 0.90,
     "버튼 아이콘 이름([홈] 등), 목록에 없는 모델, 항목명 각주"),
    ("v4.8", "3919b9a", 1574, "c9f6eb20", 1.00, 0.81, 1.00, 0.89,
     "Day-2 빠른 설정 가이드 2종 추가 (QSG 37청크), 기능 전용 사양 행 '해당 없음' (#92)"),
    ("v4.9", "947c903", 1574, "58bcdca2", 1.00, 0.81, 1.00, 0.90,
     "방향 버튼 기호 복원 (설명서 a~d → ▲▼▶◀ 343청크, 가이드 그림 버튼 10청크)"),
]
CURRENT = "v4.9"

# 내 PC 로컬 서버로 돌린 실행 (클라이언트 로그에는 색인 버전이 없어 여기 적는다)
RUN_INDEX = {
    "local-holdout-v42": "v4.2-openai-1024", "local-practice-v42": "v4.2-openai-1024",
    "local-holdout-v43": "v4.3-openai-1024", "local-practice-v43": "v4.3-openai-1024",
    "local-holdout-v43-main": "v4.3-openai-1024 + #64", "local-practice-v43-main": "v4.3-openai-1024 + #64",
    "local-holdout-v44": "v4.4 시도 (각주 줄 정리 전)", "local-practice-v44": "v4.4 시도 (각주 줄 정리 전)",
    "local-holdout-v44b": "v4.4-openai-1024", "local-practice-v44b": "v4.4-openai-1024",
    "local-holdout-v47": "v4.7-openai-1024", "local-practice-v47": "v4.7-openai-1024", "local-dev-v47": "v4.7-openai-1024",
    "local-holdout-v48": "v4.8-openai-1024", "local-practice-v48": "v4.8-openai-1024", "local-dev-v48": "v4.8-openai-1024",
    "local-holdout-v49": "v4.9-openai-1024", "local-practice-v49": "v4.9-openai-1024", "local-dev-v49": "v4.9-openai-1024",
    "local-holdout-v49b": "v4.9-openai-1024",
    "regress-dev-v49-5fdfaa3": "v4.9 (우섭님 PC)", "regress-holdout-v49-5fdfaa3": "v4.9 (우섭님 PC)",
    "regress-practice-v49-5fdfaa3": "v4.9 (우섭님 PC)",
    "rehearsal-dev-v48-7214304": "v4.8 (#30 재현 리허설, 새 DB)",
}

CHECKS = [
    # (구분, 할 일, 언제, 담당, 상태, 확인 방법, 왜)
    ("제출", "사전 테스트 다시 실행 (09:00 이후)", "11/23 제출 전", "제출자", "완료",
     "Portal [사전 테스트] 9개 항목 PASS", "09:00 이전 PASS는 만료"),
    ("제출", "검색·생성 파이프라인 main 반영", "11/23 제출 전", "상재", "완료",
     "PR #58~#61 머지 (Hybrid + gpt-6-luna)", "11/23은 첫 제출만 점수 반영"),
    ("제출", "청크 v4.3으로 재색인 (pgvector·BM25)", "11/23 제출 전", "상재", "완료",
     "상재님 PC 확인용 14문항: 근거 맞음 11, 정상 거부 2, 근거 다름 1 (H01 답변)", "희주 로컬 결과와 같음"),
    ("제출", "청크 v4.9로 재색인 (각자 PC, pgvector·BM25)", "11/24", "전원", "완료",
     "희주 로컬 v4.9 색인, 우섭님 회귀 regress-*-v49-5fdfaa3, 상재님 해시 58bcdca2 일치 확인", "버튼 기호 복원 청크 353개 재임베딩"),
    ("제출", "11/23 2차 제출", "11/23 22:00 전", "상재", "완료",
     "B Hybrid + 청크 v4.7로 제출, Portal Composite 91.26 → 100.00", "1차는 v4.4"),
    ("평가", "청크 단위 평가 추가", "DEV 받은 뒤", "희주", "대기",
     "정답 행 청크가 생성 상위 5개에 들었는지", "페이지 단위 Hit@5는 '맞는 페이지·틀린 행'을 못 잡음 (H01)"),
    ("제출", "11/24 09:00 usage 필수 검증", "11/24 09:00", "제출자", "준비됨",
     "사전 테스트 Token usage PASS (#41로 구현됨)", "없으면 사전 테스트 FAIL"),
    ("평가", "공개 DEV 10문항 받기 → 정답 근거 표(#3)", "받는 대로", "희주·상재", "완료",
     "eval/dev_gold.jsonl 10줄 + checked_by", "운영진 배포 방법 미안내"),
    ("평가", "DEV 10문항으로 리라이트 재측정", "DEV 받은 뒤", "희주", "대기",
     "python eval/compare_rewrite.py --gold eval/dev_gold.jsonl", "확인용 0.83과 비교, 규칙 고치기 전에"),
    ("평가", "답변 정확도로 청크 v1 vs v4 비교", "파이프라인 붙은 뒤", "희주·우섭", "대기",
     "같은 질문으로 Answer·Evidence 비교", "Hit@5가 못 보는 모델 블록 분리 효과"),
    ("평가", "A/B/C 검색 비교 (Vector·Hybrid·Rerank)", "11/23", "상재", "완료",
     "H·P 두 세트 A/B/C 실행 (PR #68)", "발제 필수 비교"),
    ("제출", "OpenAI 호출 실패 시 1회 재시도", "빠를수록", "상재", "대기",
     "429·5xx에서 마감 안 재시도", "한 번 실패하면 그 문항은 거부로 점수 손실"),
    ("평가", "캐시·리라이트 4조합 (#28)", "11/25", "우섭", "대기",
     "빈 캐시에서 시작, 적중/미적중 분리", "도전 실습"),
    ("평가", "생성 모델 비교 허용 여부 Q&A (#21)", "빠를수록", "상재", "대기",
     "Portal Q&A 답변", "공식 모델은 gpt-6-luna 하나"),
    ("재현", "다른 팀원 PC에서 청크 재생성", "11/26 (#30)", "우섭", "진행 중",
     "python scripts/build_chunks.py → sha256 b85f9625… (chunker-v4.10)", "데이터 재현성 증빙"),
    ("데이터", "약점 보완: 무게↔중량, 용지함 용량", "DEV 재측정 뒤", "희주", "대기",
     "새 확인용 질문으로 다시 재기", "확인용 셋 오염 방지"),
    ("데이터", "'미지원' 근거 청크 조사 (예: HL 스캔 불가)", "11/24", "희주", "완료",
     "#92 기능 전용 사양 행 '해당 없음' 49청크, #109 설치 단계·유선 LAN 모델 제외 근거", "거부가 아닌 근거 있는 부정 답변"),
    # 11/24 Day-2
    ("평가", "QSG 150문항 정답표·채점기 PDF 대조 보완", "11/24", "희주·상재", "완료",
     "#93·#95·#97 머지, metrics.py와 같은 규칙 #105·#106", "느슨한 key로 오답도 통과하던 문제"),
    ("평가", "DEV·확인용·연습 key_any 자동 채점", "11/24", "희주", "완료",
     "#96 머지, 정답형 39문항 + forbid", "Answer '미채점' 해소"),
    ("평가", "Brother 4종 400문항 + 거절 23문항 정답표", "11/24", "희주", "검토 중",
     "#108 (대회 기준 정답표, H14 점수 제외로 분모 43)", "거절 성능을 따로 재기"),
    ("평가", "400 + 23문항 파이프라인 실행", "#108 머지 뒤", "희주", "대기",
     "grade_qsg_selfcheck.py로 PDF 독해·대회 기준 각각 채점", "실제 점수 아직 없음"),
    ("평가", "답 경로별 근거 짝 채점 (날짜·USB·용지량)", "11/24", "희주", "검토 중",
     "#118 (상재님 합의)", "같은 답이 문항마다 다르게 채점되던 문제"),
    ("생성", "방문·비용 질문 정상 거부 (QV49)", "11/24", "상재", "완료",
     "#111 머지", "abstained=false로 '설명서에 없음' 답하던 것"),
    ("생성", "수치 검증 답 형식 (확인용 H09 '항목: … 값: 예')", "11/24", "상재", "확인 필요",
     "#112·#114 머지 뒤 H09 다시 실행", "v4.9 회귀에서 유일하게 나빠진 문항"),
    ("검색", "구성품 동봉·문자 입력 질문의 모델별 가이드 근거", "11/24", "상재", "검토 중",
     "#115·#116", "QS29·QV25 토너 포장, 특수문자 입력"),
    ("데이터", "레이저 가이드 단계 번호 그림('7로 이동') 복원", "11/24~", "희주", "대기",
     "흐름도 숫자 상자가 청크에서 빠짐", "400문항 레이저 가이드 16문항 key에 영향 가능"),
]

SCHEDULE = [
    ("11/23 (월)", "BASELINE", "2회 · 첫 제출만 점수"),
    ("11/24 (화)", "SCALE", "2회 · 최고점"),
    ("11/25 (수)", "STRUCTURE", "2회 · 최고점"),
    ("11/26 (목)", "REASONING", "2회 · 최고점"),
    ("11/27 (금)", "MAXIMUM", "2회 · 최고점"),
    ("11/28 (토)", "WEEKEND IMPROVEMENT", "2회 · 최고점"),
    ("11/29 (일)", "FINAL PREPARATION", "2회 · 최고점"),
    ("11/30 (월)", "FINAL", "09:00~12:00 1회 · 14:00 발표"),
]


# A/B/C 검색 비교 (발제 필수). BM25 행은 계산, 나머지는 결과가 나오면 숫자를 채운다.
RETRIEVAL = [
    # (방식, 담당, 이슈, 연습 Hit@5, 확인용 Hit@5, 메모) — 상재님 11/23 실행, 청크 v4.3, 같은 생성 모델·프롬프트
    ("A Vector (text-embedding-3-small)", "상재", "#17", 0.84, 0.83,
     "검색 1위 H 7/12 · P 11/19 | 정답표 페이지 인용 H 9/12 · P 16/19 | P50 2.1~2.4초 | H06·H12 거부"),
    ("B Hybrid (BM25 + Vector, RRF)", "상재", "#18", 0.95, 1.00,
     "검색 1위 H 6/12 · P 9/19 | 인용 H 12/12 · P 17/19 | P50 2.1~2.6초 | 11/23 1차 제출 구성"),
    ("C Hybrid + Re-rank", "상재", "#19", 1.00, 1.00,
     "검색 1위 H 12/12 · P 15/19 | 인용 H 11/12 · P 16/19 | P50 5.9~6.3초 | P 20문항 토큰 156k(B의 4.3배) | 2차 비교 후보"),
]


# 문서 ID → 대시보드 표시 이름. 빠른 설정 가이드(QSG)가 설명서로 잘못 표시되던 문제 수정 (#27)
MANUAL_NAMES = {
    "MAN-INKJET-CVT830": "잉크젯",
    "MAN-LASER-CVL2508": "흑백 레이저",
    "QSG-INKJET-CVT830": "잉크젯 QSG",
    "QSG-LASER-CVL2480": "흑백 레이저 QSG",
}


def gold_rows(path: str) -> list[dict]:
    return [r for r in (json.loads(l) for l in (ROOT / path).open(encoding="utf-8") if l.strip())
            if r["type"] == "answerable"]


def chunk_quality_rows(chunks: list[dict]) -> list[dict]:
    return [{
        "chunk_id": c["chunk_id"],
        "manual": MANUAL_NAMES.get(c["document_id"], c["document_id"]),
        "pdf_page": c["pdf_page"],
        "title": c["title"],
        "basis": BASIS_KO.get(c["applicability_basis"], c["applicability_basis"]),
        "content_type": c.get("content_type", ""),
        "chars": len(c["quote_text"]),
        "models": len(c["applicable_models"]),
        "unresolved_footnotes": len(c.get("unresolved_footnotes") or []),
    } for c in chunks]


def miss_rows(chunks: list[dict]) -> list[dict]:
    from app.bm25 import BM25Index
    from app.products import extract_products
    from app.rewrite import rewrite
    from eval.compare_chunk_versions import first_hit

    idx = BM25Index.build(chunks)
    meta = {c["chunk_id"]: c for c in chunks}
    out = []
    for set_name, path in (("연습", "eval/practice_gold.jsonl"), ("확인용", "eval/holdout_gold.jsonl")):
        for r in gold_rows(path):
            q = rewrite(r["question"]).query
            m = extract_products(r["question"])
            hits = idx.search(q, products=m.products or None, k=20)
            rank = first_hit(hits, meta, r["gold"])
            if rank and rank <= 5:
                continue
            gold = [g for g in r["gold"] if g.get("role", "value") == "value"]
            gold_txt = ", ".join(f"{g['document_id'].split('-')[1]} p{g['pdf_page']}" for g in gold)
            for h in hits[:5]:
                c = meta[h["chunk_id"]]
                lo, hi = c.get("page_span") or [c["pdf_page"], c["pdf_page"]]
                out.append({"key": f"{r['question_id']}-{h['rank']}", "qid": r["question_id"], "set": set_name, "question": r["question"],
                            "rewritten": q, "gold": gold_txt, "first_rank": rank,
                            "rank": h["rank"], "chunk_id": c["chunk_id"], "pdf_page": c["pdf_page"],
                            "title": c["title"], "basis": BASIS_KO.get(c["applicability_basis"], c["applicability_basis"]),
                            "same_page": "정답 페이지" if any(g["document_id"] == c["document_id"] and lo <= g["pdf_page"] <= hi
                                                         for g in gold) else ""})
    return out


def retrieval_rows(chunks: list[dict]) -> list[dict]:
    p = evaluate(chunks, gold_rows("eval/practice_gold.jsonl"), use_rewrite=True)
    h = evaluate(chunks, gold_rows("eval/holdout_gold.jsonl"), use_rewrite=True)
    rows = [{"method": f"BM25 + 리라이트 (청크 {CURRENT})", "owner": "희주", "issue": "#15",
             "practice_hit5": round(p["hit5"], 2), "holdout_hit5": round(h["hit5"], 2),
             "status": "완료", "note": "Kiwi BM25, 모델 필터"}]
    for name, owner, issue, ph, hh, note in RETRIEVAL:
        rows.append({"method": name, "owner": owner, "issue": issue, "practice_hit5": ph, "holdout_hit5": hh,
                     "status": "완료" if hh is not None else "대기", "note": note})
    return rows


def eval_run_rows() -> list[dict]:
    golds = {r["question_id"]: r for path in ("eval/practice_gold.jsonl", "eval/holdout_gold.jsonl")
             for r in (json.loads(l) for l in (ROOT / path).open(encoding="utf-8") if l.strip())}
    rows = []
    for f in sorted((ROOT / "runs").glob("*.jsonl")):
        recs = [json.loads(l) for l in f.open(encoding="utf-8") if l.strip()]
        if not recs or "status" not in recs[0] or "latency_ms" not in recs[0]:
            continue  # 검색 단계 로그(*.retrieval.jsonl 등)는 실행 기록이 아님
        for r in recs:  # 상재님 실행 로그는 request_id에 문항 번호(H01…)를 넣었다
            if r.get("question_id") is None and r.get("request_id") in golds:
                r["question_id"] = r["request_id"]
        if recs[0].get("question_id") is None:
            continue  # 서버 쪽 로그 (같은 요청을 평가기 로그가 이미 기록)
        ans = [r for r in recs if golds.get(r["question_id"], {}).get("type") == "answerable"]
        refuse = [r for r in recs if r["question_id"] in golds and golds[r["question_id"]]["type"] != "answerable"]

        def ev_ok(r):
            gp = {(g["document_id"], g["pdf_page"]) for g in golds[r["question_id"]]["gold"] if g.get("role", "value") == "value"}
            resp = r.get("response") or {}
            return not resp.get("abstained") and bool(gp & {(e.get("document_id"), e.get("pdf_page")) for e in resp.get("evidence", [])})
        done = [r["latency_ms"].get("total") for r in recs if r.get("response") is not None and r.get("error") is None]
        done = [d for d in done if isinstance(d, (int, float))]
        toks = [((r["response"] or {}).get("usage") or {}).get("total_tokens") for r in recs]
        toks = [t for t in toks if isinstance(t, int)]
        st = [r["status"] for r in recs]
        pct = lambda v, q: sorted(v)[max(0, -(-q * len(v) // 100) - 1)] if v else None  # nearest-rank
        rows.append({
            "run_id": f.stem, "mode": recs[0]["config"].get("mode", ""),
            "questions": recs[0]["config"].get("questions", ""),
            "commit": (recs[0].get("commit") or "")[:7],
            "index_version": RUN_INDEX.get(f.stem) or (recs[0].get("config") or {}).get("index_version") or "",
            "n": len(recs),
            "evidence_ok": f"{sum(ev_ok(r) for r in ans)}/{len(ans)}" if ans else "",
            "refusal_ok": f"{sum(1 for r in refuse if (r.get('response') or {}).get('abstained'))}/{len(refuse)}" if refuse else "",
            "ok": st.count("OK"), "abstained": st.count("NO_EVIDENCE"),
            "failed": len(st) - st.count("OK") - st.count("NO_EVIDENCE"),
            "format_errors": sum(1 for r in recs if (r.get("error") or {}).get("stage") == "response_format"),
            "p50_ms": pct(done, 50), "p95_ms": pct(done, 95),
            "avg_tokens": round(sum(toks) / len(toks)) if toks else None,
        })
    return rows


def write(name: str, rows: list[dict], extra_meta: list[dict] | None = None) -> None:
    meta = [{"label": "만든 시각", "value": NOW},
            {"label": "make_dashboard_data.py", "value": CODE, "type": "code", "lang": "python"}]
    (OUT / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta + (extra_meta or [])},
                                                 ensure_ascii=False), encoding="utf-8")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    chunks = [json.loads(l) for l in (ROOT / "data" / "chunks" / "chunks.jsonl").open(encoding="utf-8")]
    report = json.loads((ROOT / "data" / "chunks" / "build_report.json").read_text(encoding="utf-8"))
    with (ROOT / "sources" / "faq_availability.csv").open(encoding="utf-8", newline="") as f:
        faq = {r["product_code"]: r for r in csv.DictReader(f)}

    write("models", [{
        "model": m,
        "manual": "잉크젯" if document_of(m) == "MAN-INKJET-CVT830" else "흑백 레이저",
        "chunks": sum(1 for c in chunks if m in c["applicable_models"]),
        "block_chunks": sum(1 for c in chunks if m in c["applicable_models"]
                            and c["applicability_basis"] == "inline_model_block"),
        "faq": "있음" if faq[m]["kr_faq_registered"] == "yes" else "없음",
        "faq_titles": int(faq[m]["list_count"] or 0),
    } for m in all_targets()], [{"label": "입력", "value": f"chunks.jsonl ({report['version']}, sha256 {report['sha256'][:8]})"}])

    basis_rows = [{"basis": BASIS_KO.get(k, k), "chunks": v} for k, v in
                  sorted(report["by_applicability_basis"].items(), key=lambda kv: -kv[1])]
    write("basis", basis_rows, [{"label": "입력", "value": "build_report.json"}])

    write("versions", [dict(zip(["version", "commit", "chunks", "sha256", "practice_hit5", "practice_mrr",
                                 "holdout_hit5", "holdout_mrr", "change"], v)) for v in VERSIONS],
          [{"label": "출처", "value": "eval/compare_chunk_versions.py 실행 결과 (docs/chunking_eval.md). BM25 + 리라이트"}])

    q_rows = []
    for set_name, path in (("연습", "eval/practice_gold.jsonl"), ("확인용", "eval/holdout_gold.jsonl")):
        rows = [json.loads(l) for l in (ROOT / path).open(encoding="utf-8") if l.strip()]
        ans = [r for r in rows if r["type"] == "answerable"]
        base = evaluate(chunks, ans, use_rewrite=False)["ranks"]
        rw = evaluate(chunks, ans, use_rewrite=True)["ranks"]
        for r, b, a in zip(ans, base, rw):
            q_rows.append({"set": set_name, "qid": r["question_id"], "question": r["question"],
                           "model": ", ".join(r["products"]), "rank_original": b, "rank_rewrite": a,
                           "hit5": "적중" if a and a <= 5 else "놓침"})
    write("questions", q_rows, [{"label": "판정", "value": "상위 5개 안에 정답 페이지 청크가 있으면 적중 (BM25 + 리라이트, 모델 필터)"}])

    issues = json.loads(subprocess.run(
        ["gh", "issue", "list", "-R", REPO, "--state", "all", "--limit", "100",
         "--json", "number,title,state,assignees,milestone,labels"],
        capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    names = {"kixxuya": "희주", "sangjae-lee97": "상재", "tladntjq1-lgtm": "우섭"}
    write("tasks", [{
        "issue": i["number"], "title": i["title"],
        "owner": ", ".join(names.get(a["login"], a["login"]) for a in i["assignees"]),
        "milestone": (i["milestone"] or {}).get("title", ""),
        "state": "완료" if i["state"] == "CLOSED" else "진행 중",
    } for i in sorted(issues, key=lambda x: x["number"])], [{"label": "출처", "value": f"gh issue list -R {REPO}"}])

    write("checks", [dict(zip(["area", "task", "when", "owner", "status", "how", "why"], c)) for c in CHECKS]
          + [{"area": "일정", "task": f"{d} {s}", "when": d, "owner": "팀", "status": "예정", "how": n, "why": "Portal 공지"}
             for d, s, n in SCHEDULE],
          [{"label": "출처", "value": "팀 계획·Portal 공지를 희주가 정리"}])
    write("chunk_quality", chunk_quality_rows(chunks),
          [{"label": "입력", "value": f"chunks.jsonl ({report['version']})"},
           {"label": "글자 수", "value": "quote_text 길이 (검색용 머리말 제외)"}])
    write("misses", miss_rows(chunks), [{"label": "판정", "value": "리라이트 후 상위 5위 안에 정답 페이지가 없는 질문의 상위 5개 결과"}])
    write("retrieval", retrieval_rows(chunks), [{"label": "출처", "value": "BM25는 이 스크립트가 계산, 나머지는 팀원 결과를 받아 RETRIEVAL에 적음"}])
    write("eval_runs", eval_run_rows(), [{"label": "입력", "value": "runs/*.jsonl (eval/run_eval.py 실행 로그)"}])
    print("wrote", sorted(p.name for p in OUT.glob("*.json")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

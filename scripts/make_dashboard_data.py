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
}

# 지난 버전 비교는 eval/compare_chunk_versions.py 실행 결과 (docs/chunking_eval.md, 2026-11-22)
VERSIONS = [
    ("v1", "7e529b7", 1372, "649e1568", 0.95, 0.67, 0.83, 0.69, "절 단위 라벨, 사양표 모델 그룹"),
    ("v2", "9636f55", 1359, "63f490e8", 0.95, 0.70, 0.83, 0.69, "각주 오인 수정, 빈 사양 행 제거"),
    ("v3", "0dcdaa5", 1448, "fe491e47", 0.95, 0.77, 0.75, 0.62, "본문 여러 열 표를 행 단위로"),
    ("v3.1", "1ebc633", 1279, "fa7ad8ca", 0.95, 0.77, 0.75, 0.67, "링크 목록 조각 제거, 이웃 연결"),
    ("v4", "f3ac055", 1512, "5739b56c", 1.00, 0.78, 0.83, 0.69, "절 안 모델별 블록 분리"),
]

CHECKS = [
    # (구분, 할 일, 언제, 담당, 상태, 확인 방법, 왜)
    ("제출", "사전 테스트 다시 실행 (09:00 이후)", "11/23 제출 전", "제출자", "대기",
     "Portal [사전 테스트] 9개 항목 PASS", "09:00 이전 PASS는 만료"),
    ("제출", "검색·생성 파이프라인 main 반영", "11/23 제출 전", "상재", "대기",
     "app/pipeline.py가 거부 대신 실제 답", "11/23은 첫 제출만 점수 반영"),
    ("제출", "11/24 09:00 usage 필수 검증", "11/24 09:00", "제출자", "준비됨",
     "사전 테스트 Token usage PASS (#41로 구현됨)", "없으면 사전 테스트 FAIL"),
    ("평가", "공개 DEV 10문항 받기 → 정답 근거 표(#3)", "받는 대로", "희주·상재", "대기",
     "eval/dev_gold.jsonl 10줄 + checked_by", "운영진 배포 방법 미안내"),
    ("평가", "DEV 10문항으로 리라이트 재측정", "DEV 받은 뒤", "희주", "대기",
     "python eval/compare_rewrite.py --gold eval/dev_gold.jsonl", "확인용 0.83과 비교, 규칙 고치기 전에"),
    ("평가", "답변 정확도로 청크 v1 vs v4 비교", "파이프라인 붙은 뒤", "희주·우섭", "대기",
     "같은 질문으로 Answer·Evidence 비교", "Hit@5가 못 보는 모델 블록 분리 효과"),
    ("평가", "A/B/C 검색 비교 (Vector·Hybrid·Rerank)", "11/24", "상재", "대기",
     "같은 청크·질문·생성 모델로 Hit@5·순위 로그", "발제 필수 비교"),
    ("평가", "캐시·리라이트 4조합 (#28)", "11/25", "우섭", "대기",
     "빈 캐시에서 시작, 적중/미적중 분리", "도전 실습"),
    ("평가", "생성 모델 비교 허용 여부 Q&A (#21)", "빠를수록", "상재", "대기",
     "Portal Q&A 답변", "공식 모델은 gpt-6-luna 하나"),
    ("재현", "다른 팀원 PC에서 청크 재생성", "11/26 (#30)", "우섭", "대기",
     "python scripts/build_chunks.py → sha256 fd5599e8…", "데이터 재현성 증빙"),
    ("데이터", "약점 보완: 무게↔중량, 용지함 용량", "DEV 재측정 뒤", "희주", "대기",
     "새 확인용 질문으로 다시 재기", "확인용 셋 오염 방지"),
    ("데이터", "'미지원' 근거 청크 조사 (예: HL 스캔 불가)", "11/24", "희주", "대기",
     "설명서에서 기능 없음 근거 찾기", "거부가 아닌 근거 있는 부정 답변"),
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
    print("wrote", sorted(p.name for p in OUT.glob("*.json")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

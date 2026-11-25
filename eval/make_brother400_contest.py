"""400문항의 대회 기준 정답표 (eval/brother400_contest_gold.jsonl) — 11/24 상재님 검토 반영.

사용: python eval/make_brother400_contest.py   (eval/brother400_gold.jsonl → 대회 기준 파일, 다시 돌려도 같은 결과)

brother400_gold.jsonl은 PDF 독해 기준이라 범위 밖 형제 모델까지 답해야 맞는다. 대회(대상 10종)에서는
- 범위 밖 모델만 묻는 질문(contest_scope=out, ML-S22)은 거절이 정답 → type out_of_scope
- key에서 범위 밖 모델 이름은 요구하지 않는다 (MI-S04 'ADF 지원 모델' 목록에 T735DW·T935DW가 없어도 정답)
  묶음 안의 범위 밖 이름만 빼고, 묶음 전체가 범위 밖 이름이면 묶음을 뺀다. require 정규식도 같은 이름은 요구하지 않게 둔다.
- 범위 밖 모델에만 해당하는 수치 key는 직접 뺀다 (VALUE_DROPS, 원문 쪽 표시)
- 이름을 빼고 나면 대상 10종 기준 정답이 정의되지 않는 문항은 exclude_reason으로 점수에서 뺀다 (ML-V31)
문항 ID와 순서를 유지한다. 대상 모델 수나 범위를 바꾼 대회 질문은 대회판 문구로 새로 실행한다.
"""
import json
import re
from pathlib import Path
import b400_repairs_mi_s
import b400_repairs_ml_s
import b400_repairs_ml_v
import b400_repairs_qi
import b400_repairs_ql
from model_named import named_only, write_jsonl

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "eval" / "brother400_gold_all.jsonl"
OUT_ALL = ROOT / "eval" / "brother400_contest_gold_all.jsonl"  # 전체 200문항 (생성기·규칙 테스트용)
OUT = ROOT / "eval" / "brother400_contest_gold.jsonl"          # 점수용: 대회판 질문에 모델명이 있는 문항만 (11/25)

TARGETS = {"DCP-T530DW", "DCP-T730DW", "DCP-T830DW", "DCP-T835DW", "MFC-T930DW",
           "HL-L2464DW", "DCP-L2605DW", "DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"}
# 키는 'T735DW'·'L2920DW'처럼 접두어 없이도 적혀 있어 시리즈 숫자로 판별한다
OUT_RE = re.compile(r"(?<![0-9])(?:T535|T536|T735|T935|L2480|L2600|L2625|L2680|L2800|L2806|L2820|L2861|L2880|L2886|L2920)(?:DWXL|DW|D)?(?![0-9])")

VALUE_DROPS = {  # 문항: 범위 밖 모델에만 해당하는 값 (레이저 설명서 원문)
    "B4-ML-S02": ["3.5"],          # p622 3.5인치 터치스크린 = MFC-L2880DW/L2880DWXL/L2920DW
    "B4-ML-S46": ["11.9", "421"],  # p623 11.9kg = MFC-L2880DWXL, 깊이 421mm = MFC-L2880DW/XL/L2920DW
}
# 범위 밖 전용 값을 빼면 그 값이 있던 쪽이 근거로 필요 없어지는 문항 (624쪽 11.9kg은 MFC-L2880DWXL 전용)
EVIDENCE_OVERRIDE = {
    "B4-ML-S46": [[{"document_id": "MAN-LASER-CVL2508", "pdf_page": 623}]],
}
NO_TARGET_ANSWER = {
    **dict.fromkeys(("B4-ML-V45", "B4-ML-S28", "B4-ML-S30"), "인용된 기능의 관련 모델은 대회 범위 밖 MFC-L2920DW뿐입니다."),
    "B4-ML-V31": "Universal Print는 범위 밖 MFC-L2920DW만 지원(레이저 p82·83) — 대상 10종 기준 정답이 정의되지 않아 대회 기준 점수에서 제외",
}


def contest_row(g: dict) -> dict:
    r = {k: v for k, v in g.items()}
    qid = r["question_id"]
    if r.get("contest_scope") == "out":
        r.update(type="out_of_scope", gold=[], key_any=[], contest_note="범위 밖 모델만 묻는 질문 — 대회 기준 거절이 정답")
        for k in ("evidence_sets", "answer_options", "require", "forbid"):
            r.pop(k, None)
        return r
    drops = set(VALUE_DROPS.get(qid, []))

    def keep(groups):
        out = []
        for grp in groups:
            alts = [k for k in grp if not OUT_RE.search(k) and k not in drops]
            if alts:
                out.append(alts)
        return out
    before = json.dumps(r.get("key_any")) + json.dumps(r.get("answer_options"))
    r["key_any"] = keep(r.get("key_any") or [])
    if r.get("answer_options"):
        r["answer_options"] = [keep(o) for o in r["answer_options"]]
    if qid in EVIDENCE_OVERRIDE:
        r["evidence_sets"] = EVIDENCE_OVERRIDE[qid]
    if qid in NO_TARGET_ANSWER:
        r["exclude_reason"] = NO_TARGET_ANSWER[qid]
    elif not r["key_any"] and not (r.get("answer_options") or r.get("answer_paths") or r.get("require")):
        raise SystemExit(f"{qid}: 범위 밖 이름을 빼니 key가 비었음 — NO_TARGET_ANSWER에 이유를 적어야 함")
    if json.dumps(r.get("key_any")) + json.dumps(r.get("answer_options")) != before:
        r["contest_note"] = "대회 기준: 범위 밖 모델 이름·전용 값은 요구하지 않음"
    return r


def main() -> None:
    src = [json.loads(l) for l in SRC.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [contest_row(g) for g in src]
    assert len(rows) == 200
    assert all(re.fullmatch(r"B4-(MI|ML|QI|QL)-S[0-9]{2}", r["question_id"]) for r in rows)
    indexed = {r["question_id"]: r for r in rows}
    for module in (b400_repairs_mi_s, b400_repairs_ml_s,
                   b400_repairs_qi, b400_repairs_ql):
        module.apply_contest(indexed)
    for qid in list(VALUE_DROPS) + list(NO_TARGET_ANSWER) + list(EVIDENCE_OVERRIDE):
        if "-S" in qid:
            assert any(r["question_id"] == qid for r in rows), qid
    OUT_ALL.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    write_jsonl(OUT, named_only(rows))
    changed = sum(1 for r in rows if r.get("contest_note") and r["type"] == "answerable")
    print(f"{len(rows)}문항 저장: 거절형 {sum(r['type'] != 'answerable' for r in rows)}, key 조정 {changed}, "
          f"점수 제외 {sum(bool(r.get('exclude_reason')) for r in rows)}")


if __name__ == "__main__":
    main()

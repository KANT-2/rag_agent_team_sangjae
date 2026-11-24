"""Brother 4종 400문항 정답표(eval/brother400_gold.jsonl) 보정 (11/24, 희주).

사용: python eval/fix_brother400_gold.py   (제자리 갱신, 다시 돌려도 같은 결과)

400문항 원본(직접 만든 질문 세트 brother_manual_rag_questions.md)과 1:1로 맞춘 정답표를 PDF 원문으로 다시 보고
확인된 오류만 고친다. 질문·순서·문항 수는 바꾸지 않는다 (거절 문항은 eval/brother_refusal_gold.jsonl에 따로).

1. 근거 쪽 오류 (data/derived/pages.json 원문 확인)
   - MI-V27 ADF 몇 장: 64쪽은 넣는 방법뿐 → '최대 20매'는 458쪽, 적용 모델·80gsm 조건은 459쪽
   - MI-V07 품질 확인 후 청소: 397쪽은 품질 확인 시작, 청소를 시작하는 조작은 398쪽 → 398쪽 필수
2. key가 원문 표기와 어긋나 맞는 답을 떨어뜨리던 것
   - QL-V10·QL-S04: 레이저 가이드 1쪽 원문 '카테고리 5(이상)' → '5(이상)'도 인정 ('이상'은 계속 필수)
   - MI-V46: 운반 원문 '기울이거나 뒤집지 마십시오' → '기울이거나'·'뒤집지'도 인정
3. 대회 범위 표시 contest_scope (app.products.extract_products 기준, 문항 유형은 바꾸지 않음)
   - in: 대상 10종만 또는 모델 언급 없음 / mixed: 대상 모델과 범위 밖 형제 모델이 함께 나옴
   - out: 범위 밖 모델만 나옴. 단 '~'로 적은 모델 범위는 사이에 대상 모델이 있을 수 있어 mixed로 본다 (ML-S46)
   PDF 독해 세트로는 400문항 모두 정답형이고, 대회 기준 채점에서 mixed는 대상 모델 부분만, out은 거절이 정답이다.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.products import extract_products  # noqa: E402

PATH = ROOT / "eval" / "brother400_gold.jsonl"
MI, ML, QL = "MAN-INKJET-CVT830", "MAN-LASER-CVL2508", "QSG-LASER-CVL2480"
NOTE = "kixxuya 11/24: PDF 원문 대조 보정 (eval/fix_brother400_gold.py)"


def pages(*xs):
    return [{"document_id": d, "pdf_page": p, "role": "value"} for d, p in xs]


def replace_group(groups, old_first, new_group):
    out = [new_group if g and g[0] == old_first else g for g in groups]
    assert out != groups or new_group in groups, (old_first, groups)
    return out


CAT5 = ["5 이상", "5이상", "5(이상)", "5 (이상)", "Cat5 이상", "Cat 5 이상", "CAT5 이상"]

FIXES = {
    "B4-MI-V27": lambda g: g.update(gold=pages((MI, 458), (MI, 459)),
                                    evidence_sets=[[{"document_id": MI, "pdf_page": 458}]]),
    "B4-MI-V07": lambda g: g.update(gold=pages((MI, 397), (MI, 398)),
                                    evidence_sets=[[{"document_id": MI, "pdf_page": 398}]]),
    "B4-QL-S04": lambda g: g.update(key_any=replace_group(g["key_any"], "5 이상", CAT5)),
    "B4-MI-V46": lambda g: g.update(key_any=replace_group(
        g["key_any"], "수평", ["수평", "평평", "기울이지", "기울이거나", "뒤집지"])),
    # (상재님 검토) 잉크젯 p456: 컬러 70노즐×3 = T530 계열, 210노즐×3 = T730 이상. 값을 뒤집은 답도 통과하던 것 →
    # 모델과 수치를 짝으로 요구. 사이에 다른 모델 이름이 끼면 짝으로 보지 않는다 (순서는 자유).
    "B4-MI-S02": lambda g: g.update(require=(
        r"(?=.*?530(?:(?!730|830|930).){0,40}?(?<![0-9])70(?![0-9]))"
        r"(?=.*?730(?:(?!530).){0,40}?(?<![0-9])210(?![0-9]))")),
    # (상재님 검토) 케이블 규격은 레이저 설명서 627쪽 LAN 행 + 628쪽 각주 3도 뒷받침 → 가이드 1쪽 또는 627+628쪽
    "B4-QL-V10": lambda g: g.update(
        key_any=replace_group(g["key_any"], "5 이상", CAT5),
        gold=pages((QL, 1), (ML, 627), (ML, 628)),
        evidence_sets=[[{"document_id": QL, "pdf_page": 1}],
                       [{"document_id": ML, "pdf_page": 627}, {"document_id": ML, "pdf_page": 628}]]),
}


def contest_scope(question: str) -> tuple[str, list[str], list[str]]:
    m = extract_products(question)
    if not m.out_of_scope:
        return "in", m.products, []
    if m.products or "~" in question:
        return "mixed", m.products, m.out_of_scope
    return "out", m.products, m.out_of_scope


def main() -> None:
    rows = [json.loads(l) for l in PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(rows) == 400 and len({r["question_id"] for r in rows}) == 400
    done = set()
    for r in rows:
        f = FIXES.get(r["question_id"])
        if f:
            f(r)
            done.add(r["question_id"])
        scope, prods, out = contest_scope(r["question"])
        r["contest_scope"] = scope
        if out:
            r["out_of_scope_models"] = out
        else:
            r.pop("out_of_scope_models", None)
        if f:
            r["checked_by"] = [c for c in r.get("checked_by", []) if "fix_brother400_gold" not in c] + [NOTE]
    assert done == set(FIXES), set(FIXES) - done
    PATH.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    scopes = {}
    for r in rows:
        scopes[r["contest_scope"]] = scopes.get(r["contest_scope"], 0) + 1
    print(f"{len(done)}문항 보정, contest_scope {scopes}")


if __name__ == "__main__":
    main()

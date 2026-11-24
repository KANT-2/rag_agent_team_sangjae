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
4. 11/24 400문항 원문 감사 반영 (data/derived/pages.json·PDF 그림 대조)
   - ML-V33: 레이저 528쪽은 [기기 정보] > [부품 수명]에서 토너·드럼을 고른다. '토너 상태'는 PDF 4종 어디에도 없음 → 참고 답 수정, forbid
   - ML-S46: 수치만 맞히면 모델과 무게를 바꿔 적어도 통과 → 대상 모델 무게 짝을 require (623쪽: L2805 11.6kg, L2885 11.8kg)
   - MI-V29: 봉투를 용지함에 넣는 4·5단계(인쇄면 아래, 조정대)는 잉크젯 42쪽 → 근거 쪽에 42 추가
   - ML-V23: 원문 메뉴 이름이 [지연된 팩스] → key에 '지연된 팩스' 인정
   - QI-S04: 원문 '범주 5 이상'인데 범주 key가 없어 범주 3을 적어도 통과 → '5 이상' 묶음 필수
   - QI-V30: 수동 연결 2~4단계(네트워크 찾기·SSID·네트워크 키)는 잉크젯 가이드 7쪽 → 7쪽 근거 필수 (6쪽만으로는 부족)
   - QI 단계 이름: PDF 글자는 BrotherNum 글꼴 a~m이지만 화면에는 ❶~⑬으로 보인다 → 질문·참고 답의 'f단계'를 '6단계'로
   - QL-S32: '뒤쪽/앞쪽' 표시는 1단계가 아니라 3단계(전원 코드 연결) 그림에 있다 → 전제가 틀린 질문을 원문대로 고쳐 씀
   질문 문구는 단계 이름(QI)과 전제 오류(QL-S32)만 바꾸고 ID·순서·문항 수는 그대로 둔다.
"""
import re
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
QI = "QSG-INKJET-CVT830"


def ev(*xs):
    return [[{"document_id": d, "pdf_page": p} for d, p in xs]]


def add_group(groups, new_group):
    return groups if new_group in groups else groups + [new_group]


def letter_steps(text):
    """잉크젯 가이드 단계 표시 a~m(BrotherNum 글꼴) → 화면에 보이는 숫자 1~13."""
    return re.sub(r"(?<![A-Za-z0-9-])([a-m])(?=\s*단계)", lambda m: str(ord(m.group(1)) - 96), text) if text else text


def fix_letter_steps(g):
    g.update(question=letter_steps(g["question"]), reference_answer=letter_steps(g.get("reference_answer")))


# 무게 짝 (623쪽 대상 모델만): 모델 번호 뒤 60자 안에 다른 무게(10.x·11.x) 없이 그 모델의 무게가 오거나,
# '2805와 2885는 각각 11.6kg, 11.8kg'처럼 모델 둘 다음에 같은 순서로 무게 둘이 와야 한다. 순서를 뒤집으면 탈락
_NW = r"(?:(?!1[01]\.[0-9]).)"  # 다른 무게를 건너뛰지 않는 한 글자
S46_PAIRS = ("(?:"
             rf"(?=.*?2805{_NW}{{0,60}}?11\.6(?![0-9]))(?=.*?2885{_NW}{{0,60}}?11\.8(?![0-9]))"
             rf"|2805{_NW}{{0,80}}?2885{_NW}{{0,80}}?11\.6(?![0-9]){_NW}{{0,20}}?11\.8(?![0-9])"
             rf"|2885{_NW}{{0,80}}?2805{_NW}{{0,80}}?11\.8(?![0-9]){_NW}{{0,20}}?11\.6(?![0-9])"
             ")")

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
    # --- 11/24 400문항 원문 감사 ---
    "B4-ML-V33": lambda g: g.update(
        reference_answer="[기기 정보] > [부품 수명]에서 [토너] 또는 [드럼]을 고르면 남은 수명이 대략 표시됩니다. "
                         "터치스크린 모델은 [부품 수명]에서 드럼 수명이 보이고, [토너 수명]을 누르면 토너 수명이 보입니다.",
        forbid=[r"토너\s*상태"]),
    "B4-ML-S46": lambda g: g.update(require=S46_PAIRS),
    "B4-MI-V29": lambda g: g.update(gold=pages((MI, 41), (MI, 42)), evidence_sets=ev((MI, 42))),
    "B4-ML-V23": lambda g: g.update(key_any=replace_group(g["key_any"], "지연 팩스", ["지연 팩스", "지연된 팩스"])),
    "B4-QI-S04": lambda g: g.update(key_any=add_group(g["key_any"], CAT5)),
    "B4-QI-V30": lambda g: g.update(evidence_sets=ev((QI, 7))),
    "B4-QL-S32": lambda g: g.update(
        question="빠른 설정 가이드 그림에 붙은 '뒤쪽'과 '앞쪽' 표시는 몇 단계 그림에 있고, 각각 무엇을 하는 모습인가요?",
        reference_answer="3단계(전원 코드를 연결하고 제품의 전원을 켭니다) 그림입니다. 뒤쪽은 제품 뒷면에 전원 코드를 꽂는 모습, "
                         "앞쪽은 앞면의 전원 버튼을 누르는 모습입니다.",
        key_any=[["3단계"], ["코드"], ["버튼", "전원을 켜", "전원 켜"]]),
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
    done, steps = set(), 0
    for r in rows:
        f = FIXES.get(r["question_id"])
        if f:
            f(r)
            done.add(r["question_id"])
        if r["question_id"].startswith("B4-QI-"):
            before = (r["question"], r.get("reference_answer"))
            fix_letter_steps(r)
            if (r["question"], r.get("reference_answer")) != before:
                steps += 1
                f = f or fix_letter_steps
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
    left = [r["question_id"] for r in rows if r["question_id"].startswith("B4-QI-")
            and re.search(r"(?<![A-Za-z0-9-])[a-m]\s*단계", r["question"] + (r.get("reference_answer") or ""))]
    assert not left, left
    print(f"{len(done)}문항 보정, 단계 이름 {steps}문항, contest_scope {scopes}")


if __name__ == "__main__":
    main()

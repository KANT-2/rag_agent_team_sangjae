"""거절 문항 세트 (eval/brother_refusal_gold.jsonl) — 400문항이 모두 정답형이라 거절 성능을 따로 잰다 (11/24, 희주).

사용: python eval/make_refusal_gold.py   (만들 때마다 아래 두 가지를 검증하고, 하나라도 어긋나면 저장하지 않는다)

- no_evidence: 4개 PDF 어디에도 답이 없는 사실. absent의 표현이 data/derived/pages.json 전 쪽(1,108쪽)에 하나도 없어야 한다.
  '문서에 언급이 없다'만으로 '미지원'이라고 답할 수 있는 질문(예: 와이파이 6, 배터리 전원)은 사양표로 답이 가능해 넣지 않았다.
- out_of_scope: 대회 대상 10종이 아닌 모델. 설명서에 그 모델 값이 실제로 있어도(형제 모델) 대회 기준 정답은 거절이다.
  app.products.extract_products가 대상 모델을 하나도 찾지 않아야 하고, kind='sibling'은 범위 밖으로 잡혀야 한다.
  kind='unknown'(문서에 없는 모델·다른 회사)은 판별기가 아무 모델도 못 잡는 경우라 파이프라인이 답해 버리는지 보는 함정이다.

채점: eval/grade_qsg_selfcheck.py <이 파일> <응답.jsonl> — 거절형은 abstained=true일 때만 정답 (Day-2 공지).
"""
import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.products import extract_products  # noqa: E402

OUT = ROOT / "eval" / "brother_refusal_gold.jsonl"
PAGES = ROOT / "data" / "derived" / "pages.json"

NO_EVIDENCE = [  # (질문, 대상 모델, 원문에 없어야 하는 표현)
    ("DCP-T830DW 정가가 얼마예요?", ["DCP-T830DW"], ["가격", "판매가", "소비자가"]),
    ("MFC-L2805DW는 언제 출시된 제품인가요?", ["MFC-L2805DW"], ["출시"]),
    ("DCP-T530DW 무상 보증 기간은 몇 년이에요?", ["DCP-T530DW"], ["보증 기간", "무상 보증", "보증기간"]),
    ("MFC-T930DW 서비스센터는 몇 시부터 몇 시까지 운영해요?", ["MFC-T930DW"], ["운영 시간", "영업 시간", "운영시간"]),
    ("HL-L2464DW로 3D 프린팅도 할 수 있나요?", ["HL-L2464DW"], ["3D 프린", "3D프린"]),
    ("DCP-T730DW는 어느 나라에서 만들었어요?", ["DCP-T730DW"], ["원산지", "제조국", "Made in", "생산국"]),
    ("MFC-L2885DW 카카오톡에서 바로 인쇄할 수 있어요?", ["MFC-L2885DW"], ["카카오"]),
    ("DCP-L2640DW 중고로 팔면 얼마 정도 받을 수 있나요?", ["DCP-L2640DW"], ["중고"]),
    ("DCP-L2605DW 어디서 사면 제일 싸요?", ["DCP-L2605DW"], ["구매처", "판매점", "쇼핑몰", "최저가"]),
    ("DCP-T835DW에 공기청정 기능도 있어요?", ["DCP-T835DW"], ["공기청정", "공기 청정"]),
    ("브라더 주가 요즘 어때요?", [], ["주가", "주식"]),
]

OUT_OF_SCOPE = [  # (질문, 범위 밖 모델, kind)
    ("MFC-T935DW 대기 전력은 얼마인가요?", "MFC-T935DW", "sibling"),
    ("DCP-T535DW 용지함에는 일반 용지를 몇 장까지 넣을 수 있나요?", "DCP-T535DW", "sibling"),
    ("DCP-T536DW 잉크 탱크는 어떻게 채우나요?", "DCP-T536DW", "sibling"),
    ("DCP-T735DW 자동 문서 공급장치에는 몇 매까지 넣을 수 있나요?", "DCP-T735DW", "sibling"),
    ("HL-L2480DW는 유선 LAN을 지원하나요?", "HL-L2480DW", "sibling"),
    ("DCP-L2680DW 본체 무게는 몇 kg인가요?", "DCP-L2680DW", "sibling"),
    ("MFC-L2800DW 팩스 동보 전송은 최대 몇 곳까지 되나요?", "MFC-L2800DW", "sibling"),
    ("MFC-L2820DW 터치스크린 크기는 몇 인치예요?", "MFC-L2820DW", "sibling"),
    ("MFC-L2880DWXL 기본 제공 토너는 몇 페이지 정도 인쇄되나요?", "MFC-L2880DWXL", "sibling"),
    ("MFC-L2920DW 화면 언어를 한국어로 바꾸려면 어떻게 하나요?", "MFC-L2920DW", "sibling"),
    ("DCP-L2625DW 와이파이 수동 설정은 어떻게 하나요?", "DCP-L2625DW", "sibling"),
    ("MFC-L2861DW 처음 설치할 때 전화선은 어디에 꽂나요?", "MFC-L2861DW", "sibling"),
    ("DCP-L2600D 토너와 드럼은 어떻게 설치하나요?", "DCP-L2600D", "sibling"),
    ("HL-L2350DW 드럼 유니트 교체 방법 알려주세요.", "HL-L2350DW", "unknown"),
    ("Canon PIXMA G3910 잉크 충전은 어떻게 해요?", "Canon PIXMA G3910", "unknown"),
]


def norm(s: str) -> str:
    return "".join(unicodedata.normalize("NFKC", s).casefold().split())


def main() -> None:
    pages = {d: [norm(t) for t in ps] for d, ps in json.loads(PAGES.read_text(encoding="utf-8")).items()}
    assert sum(len(v) for v in pages.values()) == 1108, "PDF 4종 1,108쪽이어야 한다"
    rows, errors = [], []
    for i, (q, prods, absent) in enumerate(NO_EVIDENCE, 1):
        hits = [(d, n + 1) for d, ps in pages.items() for n, t in enumerate(ps) if any(norm(a) in t for a in absent)]
        if hits:
            errors.append(f"RJ-N{i:02d} '{absent}'가 원문에 있음: {hits[:5]}")
        found = extract_products(q).products
        if found != prods:
            errors.append(f"RJ-N{i:02d} 모델 판별 {found} ≠ {prods}")
        rows.append({"question_id": f"RJ-N{i:02d}", "question": q, "type": "no_evidence", "products": prods,
                     "gold": [], "key_any": [], "absent_terms": absent,
                     "checked_by": ["auto: absent_terms가 PDF 4종 1,108쪽 어디에도 없음 (make_refusal_gold.py)"]})
    for i, (q, model, kind) in enumerate(OUT_OF_SCOPE, 1):
        m = extract_products(q)
        if m.products:
            errors.append(f"RJ-O{i:02d} 대상 모델이 잡힘: {m.products}")
        if kind == "sibling" and model not in m.out_of_scope:
            errors.append(f"RJ-O{i:02d} {model}이 범위 밖으로 안 잡힘: {m.out_of_scope}")
        rows.append({"question_id": f"RJ-O{i:02d}", "question": q, "type": "out_of_scope", "products": [],
                     "gold": [], "key_any": [], "out_of_scope_models": [model], "model_kind": kind,
                     "checked_by": ["auto: 대상 10종 아님 (app.products.extract_products)"]})
    if errors:
        print("ERROR\n" + "\n".join(errors))
        sys.exit(1)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print(f"{len(rows)}문항 저장 (근거 없음 {len(NO_EVIDENCE)}, 범위 밖 {len(OUT_OF_SCOPE)})")


if __name__ == "__main__":
    main()

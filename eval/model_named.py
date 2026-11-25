"""점수용 정답표는 질문에 모델명이 있는 문항만 남긴다 (11/25, 희주).

공식 평가 질문은 모두 모델명을 포함한다 (Day-1·Day-2 60문항 확인). 모델명 없는 질문은 공식과 조건이 달라
생성 단계가 답의 model 칸을 채우는 경우 답 전체가 버려지는 등 점수를 흔들었다 (11/24 v4.13 비교).
- 대상 10종·형제 모델: app.products.extract_products
- 그 밖에 질문에 적힌 모델 표기: Brother 'DCP/MFC/HL-…' 형식, 타사 브랜드+모델 번호 (거절 세트 RJ-O14 HL-L2350DW, RJ-O15 Canon PIXMA G3910)
전체 문항은 *_all.jsonl에 그대로 두고(생성기 입력·규칙 테스트용), 점수용 파일만 거른다.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.products import extract_products  # noqa: E402

_OTHER = re.compile(r"(?<![A-Za-z0-9-])(?:DCP|MFC|HL)-[A-Z]{0,2}\d{3,}[A-Z]{0,4}(?![A-Za-z0-9])"
                    r"|(?:Canon|Epson|HP|Samsung|캐논|엡손|삼성)\s*[A-Za-z]*\s*[A-Z]{0,4}\d{2,}", re.I)


def has_model_name(question: str) -> bool:
    m = extract_products(question)
    return bool(m.products or m.out_of_scope or _OTHER.search(question))


def named_only(rows: list[dict]) -> list[dict]:
    return [r for r in rows if has_model_name(r["question"])]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")

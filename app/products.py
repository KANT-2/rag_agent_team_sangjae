"""질문에서 제품 코드를 뽑는다 (#11).

    >>> extract_products("mfc l2805 ADF 몇 장?").products
    ['MFC-L2805DW']

- 한 질문에 모델이 여러 개 나오면 나온 순서대로 모두 돌려준다 (중복 제거).
- 범위 밖 형제 모델(MFC-L2880DW 등)은 products에 넣지 않고 out_of_scope로 따로 알린다.
- 숫자만 있는 표기('2805')는 뒤에 DW가 붙고 한 모델로만 정해질 때만 인정한다 ('50매' 같은 숫자 오인 방지).
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ALIASES_PATH = Path(__file__).with_name("aliases.json")

_DASHES = dict.fromkeys(map(ord, "‐‑‒–—―−﹣－_"), "-")

# 접두어(선택) + 시리즈 문자 + 숫자 3~4자리 + 접미사(선택). 앞뒤가 영문·숫자에 붙어 있으면 제외.
_CODE_RE = re.compile(
    r"(?<![A-Z0-9])(?:(DCP|MFC|HL)\s*-?\s*)?([LT])\s*-?\s*(\d{3,4})\s*(DWXL|DW|D|W)?(?![A-Z0-9])"
)
_BARE_RE = re.compile(r"(?<![A-Z0-9-])(\d{3,4})\s*(DWXL|DW)(?![A-Z0-9])")
# 사용자가 모델 번호만 쓰는 경우 ('2805 종이 얼마나', '530 잉크 청소'). 앞뒤가 숫자·소수점·단위면 제외
# ('2805장', '600 dpi', '297mm', '1200 x 1200'). 번호가 사전의 모델 하나와만 맞을 때만 인정한다.
_NUM_ONLY_RE = re.compile(
    r"(?<![A-Z0-9.,/:×X-])(\d{3,4})(?!\s*(?:[0-9.,/:%×X°℃]|매|장|DPI|ML|MM|CM|KG|G|W|V|원|분|초|페이지|번|개|자|년|월|일|시간|시|도|권|부|회|줄|명))"
)


@dataclass
class ProductMatch:
    products: list[str] = field(default_factory=list)       # 대상 10종, 질문에 나온 순서
    out_of_scope: list[str] = field(default_factory=list)   # 범위 밖 형제 모델
    documents: list[str] = field(default_factory=list)      # products가 속한 문서 ID
    spans: list[tuple[str, str]] = field(default_factory=list)  # (원문 표기, 정규 코드)


@lru_cache(maxsize=1)
def registry() -> dict:
    data = json.loads(ALIASES_PATH.read_text(encoding="utf-8"))
    by_key: dict[str, str] = {}
    by_number: dict[str, list[str]] = {}
    doc_of: dict[str, str] = {}
    targets: set[str] = set()
    for doc_id, d in data["documents"].items():
        for code in d["targets"] + d["siblings"]:
            doc_of[code] = doc_id
            m = re.fullmatch(r"(DCP|MFC|HL)-([LT])(\d{3,4})(DWXL|DW|D|W)?", code)
            letter, num, suffix = m.group(2), m.group(3), m.group(4) or ""
            by_key[f"{letter}{num}{'XL' if suffix == 'DWXL' else ''}"] = code
            # Day-5 브로슈어에만 나오는 범위 밖 모델(접미사 없음·W)은 번호만 쓴 표기로는 잡지 않는다 ('236매' 같은 오인 방지)
            if suffix in ("DWXL", "DW", "D"):
                by_number.setdefault(num + ("XL" if suffix == "DWXL" else ""), []).append(code)
        targets.update(d["targets"])
    return {"by_key": by_key, "by_number": by_number, "doc_of": doc_of, "targets": targets,
            "documents": data["documents"]}


def normalize(text: str) -> str:
    """전각→반각, 대시 변형→'-', 대문자."""
    return unicodedata.normalize("NFKC", text).translate(_DASHES).upper()


def without_model_codes(text: str, model: str) -> str:
    """수치 판정용으로 모델 표기를 지운다. 단위가 붙거나 홀로 쓰인 수치는 남긴다."""
    text = _BARE_RE.sub(" ", _CODE_RE.sub(" ", normalize(text)))
    code = _CODE_RE.fullmatch(normalize(model))
    if code:
        # '2805 모델', '2805에서는'처럼 해당 모델을 가리키는 번호만 처리한다.
        text = re.sub(rf"(?<![A-Z0-9.]){code[3]}(?=\s*(?:모델|기종))|"
                      rf"^\s*{code[3]}(?=에서|은|는)", " ", text)
    return text


def extract_products(question: str) -> ProductMatch:
    reg = registry()
    text = normalize(question)
    found: list[tuple[int, str, str]] = []  # (위치, 원문 표기, 코드)
    taken: list[tuple[int, int]] = []
    for m in _CODE_RE.finditer(text):
        _, letter, num, suffix = m.groups()
        code = reg["by_key"].get(f"{letter}{num}{'XL' if suffix == 'DWXL' else ''}")
        if code:
            found.append((m.start(), m.group(0).strip(), code))
            taken.append(m.span())
    for m in _BARE_RE.finditer(text):
        if any(a <= m.start() < b for a, b in taken):
            continue
        num, suffix = m.groups()
        cands = reg["by_number"].get(num + ("XL" if suffix == "DWXL" else ""), [])
        if len(cands) == 1:
            found.append((m.start(), m.group(0).strip(), cands[0]))
            taken.append(m.span())
    for m in _NUM_ONLY_RE.finditer(text):
        if any(a <= m.start() < b for a, b in taken):
            continue
        cands = reg["by_number"].get(m.group(1), [])
        if len(cands) == 1:
            found.append((m.start(), m.group(1), cands[0]))
    found.sort()
    out = ProductMatch()
    for _, raw, code in found:
        out.spans.append((raw, code))
        bucket = out.products if code in reg["targets"] else out.out_of_scope
        if code not in bucket:
            bucket.append(code)
    for code in out.products:
        doc = reg["doc_of"][code]
        if doc not in out.documents:
            out.documents.append(doc)
    return out


def document_of(code: str) -> str | None:
    return registry()["doc_of"].get(code)


def all_targets() -> list[str]:
    reg = registry()
    return [c for d in reg["documents"].values() for c in d["targets"]]

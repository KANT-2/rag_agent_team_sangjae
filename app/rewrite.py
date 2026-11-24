"""규칙 기반 쿼리 리라이트 (#15). LLM을 부르지 않아 토큰·지연이 0이다.

질문에 사용자 표현('종이가 씹혀요', '여러 장 연속 스캔')이 있으면 설명서 용어('용지 걸림', 'ADF')를
검색어 **뒤에 덧붙인다**. 원문은 바꾸지 않으므로 제품 코드·숫자·부정·OS 조건이 그대로 남는다.
덧붙인 검색어는 검색(BM25·임베딩)에만 쓰고, 답변 생성에는 원질문을 쓴다.

    from app.rewrite import rewrite
    r = rewrite("MFC-L2805DW로 원본 여러 장 연속 스캔하면 몇 장?")
    r.query        # 원질문 + " 자동 문서 공급장치 ADF 최대"  → BM25Index.search(r.query, ...)
    r.added        # ['자동 문서 공급장치', 'ADF', '최대']
    r.log()        # {"original": ..., "rewritten": ...}  → 실행 로그의 rewrite 필드 (interfaces.md 4절)
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from app import config
from app.products import normalize

SYNONYMS_PATH = Path(__file__).with_name("synonyms.json")


@dataclass
class Rewrite:
    original: str
    added: list[str] = field(default_factory=list)
    matched: list[str] = field(default_factory=list)  # 걸린 사용자 표현

    @property
    def query(self) -> str:
        return self.original if not self.added else f"{self.original} {' '.join(self.added)}"

    def log(self) -> dict | None:
        return {"original": self.original, "rewritten": self.query} if self.added else None


@lru_cache(maxsize=1)
def rules() -> list[dict]:
    data = json.loads(SYNONYMS_PATH.read_text(encoding="utf-8"))
    return data["rules"]


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", normalize(s))


def rewrite(question: str) -> Rewrite:
    out = Rewrite(original=question)
    if not config.PIPELINE_CONFIG.get("rewrite", True):  # REWRITE=0: 원질문 그대로 (#28 4조합 실험)
        return out
    q = _squash(question)  # 띄어쓰기·대소문자 차이 무시 ('와이 파이' = '와이파이')
    for rule in rules():
        hits = [w for w in rule["when"] if _squash(w) in q]
        if not hits:
            continue
        # "with"가 있으면 그 문맥 낱말도 하나 이상 있어야 한다 ('여러 장' + '원본/스캔' → ADF)
        if rule.get("with") and not any(_squash(w) in q for w in rule["with"]):
            continue
        # "without"이 있으면 그 낱말이 있을 때는 걸지 않는다 ('소음' 규칙은 '저소음 모드'(전력 질문)에 걸지 않기)
        if rule.get("without") and any(_squash(w) in q for w in rule["without"]):
            continue
        out.matched += hits
        for term in rule["add"]:
            if term not in out.added and _squash(term) not in q:
                out.added.append(term)
    return out


# ── 보존 검사 (리라이트가 조건을 잃지 않았는지) ─────────────────

_CODE = re.compile(r"(?:DCP|MFC|HL)\s*-?\s*[LT]\s*-?\s*\d{3,4}\s*(?:DWXL|DW)?", re.I)
_NUM = re.compile(r"\d+(?:\.\d+)?")
_NEG = re.compile(r"안\s|않|못|없|아닌|말고|제외")
_OS = re.compile(r"Windows\s*\d*|macOS|Mac|iOS|Android|Chromebook", re.I)


def preserved(original: str, rewritten: str) -> list[str]:
    """원질문의 제품 코드·숫자·부정 표현·OS가 변환문에 모두 남았는지. 빠진 것 목록을 돌려준다."""
    missing = []
    for name, rx in (("code", _CODE), ("number", _NUM), ("negation", _NEG), ("os", _OS)):
        for m in rx.findall(original):
            if m.strip() and m.strip() not in rewritten:
                missing.append(f"{name}:{m.strip()}")
    return missing

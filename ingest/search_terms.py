"""검색용 말 붙이기 (v5.2): 설명서 용어 → 사용자가 쓰는 말.

사용자 질문 말('가장자리가 빠진', '종이 크기 바꾸라는 안내', '예약 전송')과 설명서 용어('스캔 불가능 영역',
'용지 확인', '지연된 팩스')가 달라 BM25·벡터 모두 정답 청크를 놓치는 경우가 있었다. 사전(ingest/search_terms.json)의
용어가 본문에 있는 청크에만 사용자 표현을 search_text 칸으로 붙인다. 질문 쪽에 단어를 덧붙이는 리라이트와 달리
그 용어가 실제로 있는 청크만 찾기 쉬워진다.

- 생성·인용은 원문(quote_text/text)만 쓴다. search_text는 임베딩·BM25 입력(search_input)에만 들어간다.
- search_text가 없는 청크(옛 청크 파일 포함)는 search_input이 text를 그대로 돌려준다 → 기존과 같은 동작.
"""
from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

from app.bm25 import search_input  # noqa: F401 (검색 입력은 운영 묶음 app/에 한 곳만 둔다)

TERMS_PATH = Path(__file__).with_name("search_terms.json")


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text)


@lru_cache(maxsize=1)
def groups() -> list[dict]:
    return json.loads(TERMS_PATH.read_text(encoding="utf-8"))["groups"]


def terms_sha256() -> str:
    return hashlib.sha256(TERMS_PATH.read_bytes()).hexdigest()


def search_terms_for(text: str) -> list[str]:
    """본문에 묶음의 원문 표기가 하나라도 있으면 그 묶음의 '붙일 말'을 (본문에 이미 있는 말은 빼고) 순서대로."""
    flat = _norm(text)
    out: list[str] = []
    for g in groups():
        if any(_norm(v) in flat for v in g["원문"]):
            out += [a for a in g["붙일 말"] if a not in out and _norm(a) not in flat]
    return out

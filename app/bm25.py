"""Kiwi 형태소 + BM25 키워드 검색 (#12).

- 질문과 청크를 **같은 tokenize()**로 나눈다.
- 제품 코드는 Kiwi에 넣기 전에 떼어 내 `mfc-l2805dw` 한 토큰으로 보존한다
  (Kiwi는 MFC / - / L / 2805 / DW로 쪼갬).
- 모델 필터: products가 있으면 그 모델이 applicable_models에 든 청크만, 없으면 documents, 그것도 없으면 전체.
  필터에 맞는 청크가 없으면 다른 모델로 넓히지 않고 빈 목록을 돌려준다.
- 점수는 전체 청크로 계산한 뒤 필터를 적용해 상위 k개를 고른다 (필터가 top-k보다 먼저).

    from app.bm25 import BM25Index
    idx = BM25Index.load()                         # index/bm25.pkl
    idx.search("ADF 몇 장", products=["MFC-L2805DW"], k=20)
    # [{"chunk_id": "...", "rank": 1, "score": 12.3, "stage": "bm25"}, ...]
"""

from __future__ import annotations

import json
import pickle
import re
from functools import lru_cache
from pathlib import Path

from rank_bm25 import BM25Okapi

from app.products import normalize

SEARCH_LABEL = "검색어: "


def search_input(chunk: dict) -> str:
    """임베딩·BM25에 넣을 글 (v5.2): 본문 + (있으면) '검색어: …' 한 줄.
    search_text(ingest/search_terms.py가 청크 빌드 때 채움)가 없으면 text 그대로 → 기존 색인과 같다.
    생성·인용은 이 함수를 쓰지 않는다 (quote_text/text만)."""
    extra = chunk.get("search_text")
    return chunk["text"] + ("\n" + SEARCH_LABEL + extra if extra else "")

ROOT = Path(__file__).resolve().parents[1]
INDEX_PATH = ROOT / "index" / "bm25.pkl"
TOKENIZER_VERSION = "kiwi-bm25-v2"  # v2: 절 제목 토큰을 한 번 더 넣어 제목 가중 (#15)

_CODE_RE = re.compile(r"(?<![A-Z0-9])(DCP|MFC|HL)\s*-?\s*([LT])\s*-?\s*(\d{3,4})\s*(DWXL|DW)?(?![A-Z0-9])")
_KEEP_TAGS = {"NNG", "NNP", "NNB", "NR", "SN", "SL", "SH", "XR", "VV", "VA", "MAG"}
_STOP = {"하", "있", "되", "않", "수", "것", "등", "및"}


@lru_cache(maxsize=1)
def _kiwi():
    from kiwipiepy import Kiwi
    return Kiwi()


def tokenize(text: str) -> list[str]:
    norm = normalize(text)
    codes = []

    def grab(m: re.Match) -> str:
        prefix, letter, num, suffix = m.groups()
        codes.append(f"{prefix}-{letter}{num}{suffix or 'DW'}".lower())
        return " "

    rest = _CODE_RE.sub(grab, norm)
    toks = [t.form.lower() for t in _kiwi().tokenize(rest) if t.tag in _KEEP_TAGS]
    return [t for t in toks if t not in _STOP] + codes


class BM25Index:
    def __init__(self, ids: list[str], models: list[list[str]], docs: list[str], corpus: list[list[str]],
                 meta: dict | None = None):
        self.ids, self.models, self.docs = ids, models, docs
        self.meta = meta or {}
        self.bm25 = BM25Okapi(corpus)

    @classmethod
    def build(cls, chunks: list[dict], meta: dict | None = None) -> "BM25Index":
        return cls(
            [c["chunk_id"] for c in chunks],
            [c["applicable_models"] for c in chunks],
            [c["document_id"] for c in chunks],
            # 제목은 그 청크가 무엇에 관한지 가장 잘 말해 준다. 본문(머리말에 경로 포함) + 제목 한 번 더.
            # 연습 질문셋에서 ADF·토너 교체 질문이 2위 → 1위, 나머지 순위 하락 없음 (#15)
            [tokenize(search_input(c)) + tokenize(c.get("title") or "") for c in chunks],
            meta,
        )

    def save(self, path: Path = INDEX_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as f:
            pickle.dump(self, f)
        path.with_suffix(".meta.json").write_text(json.dumps(self.meta, ensure_ascii=False, indent=2),
                                                  encoding="utf-8")

    @classmethod
    def load(cls, path: Path = INDEX_PATH) -> "BM25Index":
        with path.open("rb") as f:
            return pickle.load(f)

    def allowed(self, products: list[str] | None = None, documents: list[str] | None = None) -> list[int]:
        if products:
            want = set(products)
            return [i for i, ms in enumerate(self.models) if want & set(ms)]
        if documents:
            want = set(documents)
            return [i for i, d in enumerate(self.docs) if d in want]
        return list(range(len(self.ids)))

    def search(self, query: str, products: list[str] | None = None, documents: list[str] | None = None,
               k: int = 20) -> list[dict]:
        toks = tokenize(query)
        if not toks:
            return []
        scores = self.bm25.get_scores(toks)
        cand = [i for i in self.allowed(products, documents) if scores[i] > 0]
        cand.sort(key=lambda i: (-scores[i], i))
        return [{"chunk_id": self.ids[i], "rank": r, "score": round(float(scores[i]), 4), "stage": "bm25"}
                for r, i in enumerate(cand[:k], start=1)]


class FusedBM25Index:
    """v6 카드(색인 시점 추출)를 '찾기'에만 쓰는 어휘 색인 (11/25 v6c5).

    청크 BM25 순위 + 카드 BM25 순위(카드 → 원 청크)를 RRF로 합쳐 청크 순위를 돌려준다. 생성 입력·인용은 원 청크 그대로.
    keep: "top1" = 청크 BM25 1위는 카드가 밀어내지 못함, "qsg" = 양쪽 상위 3 안의 QSG 청크를 위로.
    """

    def __init__(self, base: BM25Index, cards: BM25Index, card_chunk: dict, keep: str = "", meta: dict | None = None):
        self.base, self.cards, self.card_chunk, self.keep = base, cards, card_chunk, keep
        self.ids, self.models, self.docs = base.ids, base.models, base.docs
        self.meta = meta or base.meta

    def allowed(self, products=None, documents=None):
        return self.base.allowed(products, documents)

    def search(self, query: str, products: list[str] | None = None, documents: list[str] | None = None,
               k: int = 20) -> list[dict]:
        sc: dict[str, float] = {}
        base = self.base.search(query, products=products, documents=documents, k=30)
        for h in base:
            sc[h["chunk_id"]] = sc.get(h["chunk_id"], 0) + 1 / (60 + h["rank"])
        seen: list[str] = []
        if not documents:
            for h in self.cards.search(query, products=products, k=60):
                cid = self.card_chunk[h["chunk_id"]]
                if cid not in seen:
                    seen.append(cid)
        for r, cid in enumerate(seen[:30], 1):
            sc[cid] = sc.get(cid, 0) + 1 / (60 + r)
        if "top1" in self.keep and base:
            sc[base[0]["chunk_id"]] += 1.0
        if "qsg" in self.keep:
            for cid in [h["chunk_id"] for h in base[:3]] + seen[:3]:
                if cid.startswith("QSG-"):
                    sc[cid] += 0.5
                    break
        top = sorted(sc.items(), key=lambda x: (-x[1], x[0]))[:k]
        return [{"chunk_id": c, "rank": i, "score": round(v, 6), "stage": "bm25"} for i, (c, v) in enumerate(top, 1)]

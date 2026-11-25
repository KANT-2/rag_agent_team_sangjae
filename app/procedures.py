"""교체·용지 걸림 안내에서 같은 모델 블록의 연결된 절차만 순서대로 읽는다."""
import os
import re
from time import monotonic

import psycopg

from app import config


def procedure_context(query, products, chunks, stages, seconds_left):
    if len(products) != 1:
        return None
    jam = bool(re.search(r"(용지|종이).{0,6}(걸림|걸렸|걸려|씹|끼었|끼임|끼어|껴)", query))
    if not jam and ("교체" not in query or re.search("수명|몇장|몇 장|주기|가격", query)):
        return None
    started = monotonic()
    action = "걸림" if jam else "교체"
    names = [name for name in ("다용도", "양면", "ADF", "수동", "드럼", "토너", "잉크") if name in query]
    def eligible(c):
        title = c.get("title", "")
        return (c.get("parent_id") and action in title and products[0] in c["applicable_models"]
                and all(name in title for name in names))

    anchors = [c for c in chunks[:5] if eligible(c)]
    if jam and not names:
        general = [c for c in anchors if not re.search("다용도|양면|ADF|수동", c["title"])]
        anchors = general or anchors
    anchor = next(iter(anchors), None)
    if not anchor:
        return None
    pool = {c["chunk_id"]: c for c in chunks}
    block = [anchor]
    seen = {anchor["chunk_id"]}
    missing = set()

    def extend():
        missing.clear()
        for side, field in ((0, "prev_chunk_id"), (-1, "next_chunk_id")):
            while len(block) < 5:
                link = block[side].get(field)
                if not link or link in seen:
                    break
                if link not in pool:
                    missing.add(link)
                    break
                c = pool[link]
                if (c.get("parent_id") != anchor["parent_id"] or c["document_id"] != anchor["document_id"]
                        or set(c["applicable_models"]) != set(anchor["applicable_models"])):
                    break
                seen.add(link)
                if side == 0:
                    block.insert(0, c)
                else:
                    block.append(c)
    extend()
    fallback = None
    if missing and seconds_left >= 8:
        try:
            with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as db:
                db.execute("SET LOCAL statement_timeout = '1500ms'")
                rows = db.execute(config.sql("""SELECT chunk_id, payload FROM rag.chunks
                    WHERE index_version=%s AND payload->>'parent_id'=%s AND applicable_models @> ARRAY[%s]::text[]"""),
                    (config.INDEX_VERSION, anchor["parent_id"], products[0]))
                pool.update(rows.fetchall())
            extend()
        except psycopg.Error as exc:
            fallback = type(exc).__name__
    if not jam and len(block) == 1:
        return None
    ordered = {c["chunk_id"]: c for c in block}
    if not jam:
        # 교체 후 초기화처럼 별도 절에 있는 관련 단계도 원래 검색 순위대로 남긴다.
        for c in chunks[:5]:
            if c["chunk_id"] not in ordered and len(ordered) < 5:
                ordered[c["chunk_id"]] = c
    size = len(ordered)
    stages.append({"stage": "procedure", "products": products, "fallback": fallback,
                   "candidates": [{"chunk_id": c["chunk_id"], "rank": i, "score": 1}
                                  for i, c in enumerate(block, 1)],
                   "latency_ms": round((monotonic() - started) * 1000, 1)})
    for c in chunks:
        ordered.setdefault(c["chunk_id"], c)
    return list(ordered.values())[:config.MAX_RETRIEVED_IDS], {"procedure": True, "context_limit": size}

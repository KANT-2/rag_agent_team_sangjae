"""모델별 후보를 모아 BM25와 pgvector 순위를 결합한다."""
import json
import os
import re
from collections import Counter
from functools import lru_cache
from time import monotonic

import httpx
import psycopg

from app import bm25_store, config
from app.bm25 import BM25Index, tokenize
from app.embeddings import MODEL, REVISION, embed_texts
from app.rerank import rerank
from app.scope import AUXILIARY_PAPER, PAPER_SOURCES, requested_rows

_bm25 = lru_cache(maxsize=1)(bm25_store.load_index)  # 로컬 파일, 없으면 DB (Git 배포)

def _capacity_table_title(row):
    """본문 표 첫 열의 장치명과 매수 열로 사양표와 같은 항목을 식별한다."""
    if row.get("applicability_basis") != "table_row_models" or row.get("content_type") != "text":
        return ""
    first = (row.get("quote_text") or "").partition("\n")[0]
    match = re.match(r"■\s*(수동 급지 슬롯|다용도 용지함)\s*\(", first)
    if match and "/ 매수:" in first:
        return "용지입력>" + match[1].replace(" ", "") + "/최대용지용량"
    return ""

def _body_table_matches(row, pattern):
    if re.search(pattern, _capacity_table_title(row)):
        return True
    if (row.get("content_type") == "text" and row.get("applicability_basis") == "table_row_models"
            and pattern.startswith("^pc팩스")):
        for line in (row.get("quote_text") or "").splitlines():
            cell = line.partition("(")[0].lower().replace("fax", "팩스")
            key = re.sub(r"\s+", "", cell).removeprefix("■운영체제:")
            if re.search(pattern, key):
                return True
    return False


def _wireless_menu_sources(question, product, chunks):
    """일반 공유기를 찾는 조작 질문에 기존 후보의 모델별 설정 절차를 보존한다."""
    wifi = r"(?:와이파이|와파|wi[\s‐‑-]?fi|무선|SSID)"
    if not re.search(wifi, question, re.I) or not re.search(
            r"메뉴|[뭐뭘]\s*골|어디.{0,6}누|직접\s*찾", question):
        return []
    if not re.search(r"연결|수동|잡|찾|목록|검색|" + wifi + r"\s*버튼", question, re.I):
        return []
    # 특수 연결 방식, 키 입력, 상태·사양 및 장애 처리는 각각 다른 근거가 필요하다.
    if re.search(r"WPS|PIN|푸시|누름\s*버튼|공유기.{0,4}버튼|Direct|다이렉트|숨겨|숨긴|숨은|비공개|동보|"
                 r"숨김|SSID.{0,8}(?:직접|수동)\s*입력|암호|비밀\s*번호|네트워크\s*키|문자|"
                 r"실패|오류|안\s*[되돼됨]|활성화|켜[기지]|끄[기려]|해제|초기화|상태|규격|사양|보안", question, re.I):
        return []
    return [c for c in chunks if product in c["applicable_models"]
            and re.search(r"수동 무선 설정|제어판 설정 마법사", c.get("title", ""))
            and "네트워크 찾기" in (c.get("quote_text") or c.get("text") or "")]


def _asks_device_setup(question):
    q = re.sub(r"\s+", "", question.lower())
    return (re.search(r"(?:앱|어플|스마트폰|휴대폰|qr(?:코드)?)(?:을|를|은|는)?(?:말고|대신|없이|안쓰|안깔|건너뛰)", q)
            and re.search(r"(?:프린터|복합기|제품|기기|본체|제어판|lcd|화면)(?:에서|로|으로)?(?:직접|바로|자체)?(?:설정|설치)", q)
            and not re.search(r"와이파이|wi[‐‑-]?fi|무선|공유기|ssid|wps|날짜|언어|암호|비밀번호|초기화", q))


def _setup_step_terms(question):
    """사용자가 설명한 작업과 상황을 함께 나타내는 가이드 검색어."""
    q = re.sub(r"\s+", "", question.lower())
    failed = re.search(r"연결.{0,4}(?:안[되돼됨됩]|실패|되지않|못하)|접속.{0,3}실패", q)
    if failed and not re.search(r"wps|direct|다이렉트|드라이버|암호|비밀번호|ssid|오류코드|설치프로그램", q):
        if "usb" in q:
            return ("USB 연결", "케이블", "재시작")
        if re.search(r"무선|와이파이|wi-?fi", q) and re.search(r"처음|설치|초기설정", q):
            return ("무선 네트워크", "라우터", "재시작")
    if ("펌웨어" in q and re.search(r"화면|메시지|알림|안내", q)
            and not re.search(r"오류|에러|실패|멈|끄|해제|버전확인", q)):
        return ("펌웨어 업데이트 알림", "정보 화면")
    if re.search(r"조정|정렬|맞추는|맞춤", q) and re.search(r"시트|종이|용지", q) and re.search(r"스캐너|유리", q):
        return ("조정 시트", "스캐너 유리")
    if ("잉크" in q and re.search(r"처음|초기|첫인쇄|첫출력", q)
            and re.search(r"(?:색|컬러|출력물|인쇄물).{0,8}(?:이상|흐리|흐릿|빠져|안나)", q)):
        return ("초기 잉크", "인쇄 품질", "시트")
    return ()


def _matching_setup_step(chunks, product, terms):
    if terms:
        for c in chunks:
            if c.get("document_type") != "quick_setup_guide" or product not in c["applicable_models"]:
                continue
            body = re.sub(r"\s+", "", (c.get("quote_text") or c["text"]).lower())
            if all(term.lower().replace(" ", "") in body for term in terms):
                return c
    return None


def _setup_guide_sources(question, product, chunks):
    q = re.sub(r"\s+", "", question.lower())
    usb = "usb" in q
    lan = bool(re.search(r"랜선|유선(?:lan|랜|네트워크)|이더넷", q))
    if ((usb or lan) and re.search(r"어디|어딨|위치|어느(?:면|쪽)|꽂을데", q)
            and not re.search(r"길이|미터|규격|구매|구입|드라이버|다운로드|장치관리자|연결안|인식", q)):
        kind = "port_location"
    elif (re.search("처음|첫설치|설치중|초기설치", q) and re.search("날짜|시간설정|시계", q)
          and not re.search("다시|재설정|틀려|초기화|시간대", q)):
        kind = "first_setup"
    elif _asks_device_setup(question):
        kind = "setup_method"
    else:
        return None, []

    selected = []
    for c in chunks:
        if c.get("document_type") != "quick_setup_guide" or product not in c["applicable_models"]:
            continue
        text = re.sub(r"\s+", "", (c.get("quote_text") or c.get("text") or "").lower())
        if kind == "port_location":
            # 비밀번호 위치 등 같은 쪽의 다른 주의 사항을 포트 위치로 읽지 않는다.
            if (usb and "usb" not in text) or (lan and not re.search(r"유선네트워크|유선lan|이더넷", text)):
                continue
            if re.search(r"(?:usb|유선네트워크|유선lan|이더넷)[^.]{0,65}(?:측면|옆면|안쪽|후면|뒷면|앞면)[^.]{0,30}(?:포트|단자)", text):
                selected.append(c)
        elif kind == "setup_method":
            if "제어판에서설정" in re.sub(r"\s+", "", c.get("title", "")) and "누" in text:
                selected.append(c)
        elif re.search("날짜.*시간.*설정", c.get("title", "")) and "lcd" in text:
            selected.append(c)
    return kind, selected


def _setup_wait_source(question, product, chunks):
    """진행 중인 동작과 그 소요 시간이 함께 적힌 해당 모델의 설치 발췌만 찾는다."""
    operation = re.search(r"(청소|정렬|준비|초기화|충전|업데이트)\s*(?:중|[이가]?\s*(?:끝나지|안\s*끝))", question)
    if not operation or re.search(r"수동|유지\s*보수|드라이버|오류|에러|청소\s*불가", question):
        return None
    duration = operation[1] + r"[^.。]{0,30}(?:몇|수|약?\d+)(?:분|초|시간)(?:정도|동안|이상|이내|소요|걸)"
    for c in chunks:
        if c.get("document_type") == "quick_setup_guide" and product in c["applicable_models"]:
            if re.search(duration, re.sub(r"\s+", "", c.get("quote_text") or c["text"])):
                return c
    return None


def complete_scope(question, products, chunks, stages, *, seconds_left):
    """기존 후보 전체를 먼저 확인하고, 부족한 모델·조건의 표 행만 한 번 조회한다."""
    if len(products) == 1:
        started = monotonic()
        wait = _setup_wait_source(question, products[0], chunks)
        if wait:
            stages.append({"stage": "setup_wait", "products": products,
                           "candidates": [{"chunk_id": wait["chunk_id"], "rank": 1}],
                           "latency_ms": round((monotonic() - started) * 1000, 1)})
            remaining = [c for c in chunks if c["chunk_id"] != wait["chunk_id"]]
            return [wait] + remaining, {"setup_wait": True, "context_limit": 5}
        kind, selected = _setup_guide_sources(question, products[0], chunks)
        if not selected and chunks and chunks[0].get("exclusion_claim"):
            # 제외된 인터페이스와 별도로 실제 조작이 근거에 있으면 사양표에서 답을 끝내지 않는다.
            step = _matching_setup_step(chunks, products[0], _setup_step_terms(question))
            if step:
                kind, selected = "procedure", [chunks[0], step]
        if not selected:
            kind = "wireless_menu"
            selected = _wireless_menu_sources(question, products[0], chunks)
        if selected:
            ids = {c["chunk_id"] for c in selected}
            stages.append({"stage": kind, "products": products,
                           "candidates": [{"chunk_id": c["chunk_id"], "rank": i}
                                          for i, c in enumerate(selected, 1)],
                           "latency_ms": round((monotonic() - started) * 1000, 1)})
            remaining = [c for c in chunks if c["chunk_id"] not in ids]
            if kind == "first_setup":
                # 설치 화면과 사용 중 변경 메뉴는 제목이 같다. 다른 주제의 보조 근거는 유지한다.
                remaining.sort(key=lambda c: c.get("document_type") == "manual"
                               and bool(re.search("날짜.*시간.*설정", c.get("title", ""))))
            ordered = selected + remaining
            if kind == "procedure":
                return ordered, {"procedure": True, "context_limit": len(selected)}
            scope = {kind: True, "context_limit": 5} if kind in ("first_setup", "setup_method") else None
            return ordered, scope
    facets = requested_rows(question, single_model=len(products) == 1) if products else []
    _smode = os.getenv("TOK_SCOPE_MODE", "")   # 11/27 시험: nofacet = 사양 행 보충 끔(설치·절차 분기는 유지), pad = 대표 행만 앞에 두고 원래 후보로 채움
    if not facets or _smode == "nofacet":
        return chunks, None
    started = monotonic()
    needs = [(p, label, pattern) for label, pattern in facets for p in products]
    # '최대 용지 용량' 같은 포괄 조건은 하나의 장치로 단정할 수 없다.
    exclusion_fields = {"유선 LAN", "무선 LAN", "다용도 용지함", "수동 급지 슬롯", "PC 팩스 송신", "PC 팩스 수신", "NFC"}

    def excluded(row, product, label, pattern):
        return (label in exclusion_fields and product in (row.get("not_applicable_models") or [])
                and (_body_table_matches(row, pattern) or
                     (row.get("content_type") == "spec_row" and
                      re.search(pattern, re.sub(r"\s+", "", row.get("title", "").lower())))))

    def matches(row, product, pattern):
        title = re.sub(r"\s+", "", row.get("title", "").lower())
        if product not in row["applicable_models"]:
            return False
        if row.get("content_type") != "spec_row":
            return _body_table_matches(row, pattern)
        if re.search(pattern, title):
            return True
        # 잉크젯 표는 모드가 별도 청크 대신 '값: 복사 3: 약 16W' 같은 행으로 묶여 있다.
        if pattern.startswith("소비전력") and re.fullmatch("일반사양>소비전력[0-9]*", title):
            for line in (row.get("quote_text") or "").lower().splitlines():
                mode = re.match(r"(?:값:\s*)?([^:]+?)\s*:\s*(?:약\s*)?[0-9]", line.strip())
                if mode and re.search(pattern, "소비전력>" + re.sub(r"\s+", "", mode[1])):
                    return True
        return False

    def covered(pool, need):
        product, _, pattern = need
        return [c for c in pool if matches(c, product, pattern)]

    pool = list(chunks)
    missing = [n for n in needs if not covered(pool, n)]
    fallback = None
    extra = []
    lookup = [n for n in needs if n in missing or
              (n[1] in (AUXILIARY_PAPER, "수동 급지 슬롯", "다용도 용지함") and
               not any(_capacity_table_title(c) for c in covered(pool, n)))]
    if lookup and seconds_left >= 8:
        try:
            with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as db:
                db.execute("SET LOCAL statement_timeout = '1500ms'")
                rows = db.execute(config.sql("""
                    SELECT c.payload FROM rag.chunks c
                    WHERE c.index_version=%s
                      AND EXISTS (SELECT 1 FROM unnest(%s::text[], %s::text[]) AS f(product, pat)
                                  WHERE (c.applicable_models @> ARRAY[f.product]
                                         OR c.payload->'not_applicable_models' ? f.product)
                                    AND ((c.payload->>'applicability_basis'='table_row_models'
                                          AND (f.pat LIKE '용지입력>%%' OR f.pat LIKE '^pc팩스%%'))
                                         OR (c.payload->>'content_type'='spec_row' AND
                                         (regexp_replace(lower(c.payload->>'title'), '\\s+', '', 'g') ~ f.pat
                                         OR (f.pat LIKE '소비전력%%' AND
                                             regexp_replace(c.payload->>'title', '\\s+', '', 'g') ~ '^일반사양>소비전력[0-9]*$')))))
                    ORDER BY c.chunk_id
                """), (config.INDEX_VERSION, [n[0] for n in lookup], [n[2] for n in lookup]))
                existing = {c["chunk_id"] for c in chunks}
                extra = [c for (c,) in rows if c["chunk_id"] not in existing
                         and any(matches(c, p, pat) or excluded(c, p, label, pat) for p, label, pat in lookup)]
            pool.extend(extra)
        except psycopg.Error as exc:
            fallback = type(exc).__name__
    elif missing:
        fallback = "deadline"

    selected = {}
    remaining_matches = {}
    row_conditions = {}
    source_rows = []
    exclusions = []
    absent = []
    for n in needs:
        found = covered(pool, n)
        if n[1] in (AUXILIARY_PAPER, "수동 급지 슬롯", "다용도 용지함"):
            found.sort(key=lambda c: (not bool(_capacity_table_title(c)), c["chunk_id"]))
        product, label, _ = n
        # 양성 사양 행을 DB까지 조회했을 때만 명시 목록을 쓴다. 공통 오류 안내의
        # 장치명·숫자가 이 목록보다 우선하면 모델별 장치 지원 여부를 잃는다.
        proof = None
        if not found and fallback is None:
            proof = next((c for c in pool if excluded(c, *n)), None)
        if label in PAPER_SOURCES or label == AUXILIARY_PAPER:
            if not found and not proof and label in PAPER_SOURCES:
                # 사양표에 행이 없으면 장치와 매수가 함께 나오는 해당 모델 원문만 후보로 쓴다.
                for c in pool:
                    if product not in c["applicable_models"] or c.get("content_type") != "text":
                        continue
                    text = re.sub(r"[^\S\n]+", "", (c.get("quote_text") or c.get("text") or "").lower())
                    title = re.sub(r"\s+", "", c.get("title", "").lower())
                    quantity = r"(?:\d+|한)(?:매|장)|지원하지|사용할수없"
                    if (re.search(PAPER_SOURCES[label], title) and re.search(quantity, text)
                            or any(re.search(PAPER_SOURCES[label], line) and re.search(quantity, line)
                                   for line in text.splitlines())):
                        found.append(c)
            source_rows.append({"model": product, "field": label, "ids": [c["chunk_id"] for c in found]})
        if not found:
            if proof:
                selected[proof["chunk_id"]] = proof
                entry = {"model": product, "field": label, "id": proof["chunk_id"]}
                if label in {"수동 급지 슬롯", "다용도 용지함"}:
                    for c in pool:
                        title = re.sub(r"\s+", "", c.get("title", ""))
                        other = "수동 급지 슬롯" if label == "다용도 용지함" else "다용도 용지함"
                        value = re.search(r"^값: ([^\n]+)", c.get("quote_text", ""), re.M)
                        if ("용지입력>" + other.replace(" ", "") in title and "/최대용지용량" in title and value
                                and not c.get("footnote_ids") and not c.get("unresolved_footnotes")
                                and product in c["applicable_models"] and c.get("content_type") == "spec_row"):
                            entry["alternative"] = {"id": c["chunk_id"], "field": other, "value": value[1]}
                            selected[c["chunk_id"]] = c
                            break
                exclusions.append(entry)
                continue
            absent.append(f"{n[0]} {n[1]}")
            continue
        # 같은 행이 여러 조건을 충족할 때는 한 번만 쓴다. 나머지 행은 각 조건의 대표 근거 뒤에 둔다.
        if not any(c["chunk_id"] in selected for c in found):
            selected[found[0]["chunk_id"]] = found[0]
        for c in found:
            remaining_matches.setdefault(c["chunk_id"], c)
            if len(facets) > 1 and c.get("content_type") == "spec_row":
                row_conditions.setdefault(c["chunk_id"], set()).add(label)
    reps = dict(selected)
    selected.update(remaining_matches)
    ordered = {**selected}
    if _smode == "pad":
        ordered = {**reps}
        for c in list(chunks) + list(remaining_matches.values()):
            ordered.setdefault(c["chunk_id"], c)
    for c in chunks:
        ordered.setdefault(c["chunk_id"], c)
    stages.append({"stage": "scope", "products": products,
                   "candidates": [{"chunk_id": cid, "rank": i, "score": sum(
                       bool(matches(c, p, pat)) for p, _, pat in needs)}
                       for i, (cid, c) in enumerate(selected.items(), 1)],
                   "items": [n[1] for n in needs], "missing_before": len(missing),
                   "added": len(extra), "unresolved": absent, "fallback": fallback,
                   "latency_ms": round((monotonic() - started) * 1000, 1)})
    if not selected and not source_rows:
        return chunks, None
    # 기존 후보도 유지해 복합 질문의 다른 사실·조건을 설명할 수 있게 한다.
    limit = min(config.MAX_RETRIEVED_IDS, max(5, len(selected)))
    if _smode == "pad":
        limit = min(config.MAX_RETRIEVED_IDS, max(int(os.getenv("TOK_TOP", "5")), len(reps)))
    if not selected and len(source_rows) == len(needs):
        limit = 0
    return list(ordered.values())[:config.MAX_RETRIEVED_IDS], {
        "conditions": [label for label, _ in facets], "context_limit": limit, "source_rows": source_rows,
        "exclusions": exclusions, "row_conditions": {cid: sorted(labels) for cid, labels in row_conditions.items()}}


def ranked(scores, limit):
    ids = sorted(scores, key=lambda cid: (-scores[cid], cid))[:limit]
    return [{"chunk_id": cid, "rank": i, "score": scores[cid]} for i, cid in enumerate(ids, 1)]


def guard_top1(candidates: list[dict], top1_id: str, k: int) -> list[dict]:
    """BM25 1위가 RRF 상위 k 밖이면 k번째 자리로 올린다 (나머지 순서는 그대로, 순위 번호만 다시 매김).
    RRF는 두 검색기에 모두 나온 청크를 앞세워, 벡터 상위 20에 없는 BM25 1위(정확한 용어 일치)를 6~14위로 미뤘다."""
    pos = next((i for i, c in enumerate(candidates) if c["chunk_id"] == top1_id), None)
    if pos is not None and pos < k:
        return candidates
    item = candidates[pos] if pos is not None else {"chunk_id": top1_id, "score": None}
    rest = [c for c in candidates if c["chunk_id"] != top1_id]
    out = rest[:k - 1] + [item] + rest[k - 1:]
    return [{**c, "rank": i} for i, c in enumerate(out[:len(candidates)], 1)]


def _excluded_sources(db, question, product):
    """명시적으로 제외된 설치 단계나 인터페이스만 그 항목의 부정 근거로 읽는다."""
    q = re.sub(r"\s+", "", question.lower())
    wired = bool(re.search(r"유선(?:랜|lan|네트워크)|랜선|이더넷|ethernet|(?:랜|lan)케이블", q))
    setup = bool(re.search(r"처음|초기|설치|단계|연결해야|꽂아야|설정해야", q))
    if not wired and not setup:
        return []
    rows = db.execute(config.sql("""
        SELECT payload FROM rag.chunks
        WHERE index_version=%s AND payload->'not_applicable_models' ? %s
          AND NOT (applicable_models @> ARRAY[%s]::text[])
          AND (payload->>'applicability_basis'='qsg_step_title'
               OR (payload->>'content_type'='spec_row' AND payload->>'title'='인터페이스 사양 > LAN'))
        ORDER BY chunk_id
    """), (config.INDEX_VERSION, product, product))
    proofs = []
    for row, in rows:
        title = row["title"]
        if row.get("applicability_basis") == "qsg_step_title":
            # 모델 꼬리표와 공통 동작을 빼고 단계 제목의 대상이 전부 일치해야 한다.
            words = set(re.findall(r"[가-힣a-zA-Z]+", title.partition("(")[0].lower()))
            subject = words - {"코드", "연결", "설정", "업데이트", "설치", "단계"}
            if not setup or not subject or not all(word in q for word in subject):
                continue
            claim = f"{product}에는 빠른 설정 가이드의 '{title}' 설치 단계가 해당하지 않습니다."
            if re.search(r"(?:어떤|어느|어떠한)\s*(?:모델|기종)|(?:수행|해당|지원|적용)(?:하는|되는|할)\s*(?:모델|기종)", question):
                # 모델 범위를 물을 때만 원문 절차를 실제 적용 모델과 묶어서 제공한다.
                claim += ("\n대회 대상 중 이 단계의 적용 모델: " + ", ".join(row["applicable_models"])
                          + "\n위 적용 모델 전용 원문: " + row["quote_text"])
        elif wired:
            claim = f"{product}는 유선 LAN 인터페이스를 지원하지 않습니다."
        else:
            continue
        proofs.append(dict(row, exclusion_claim=claim))
    return proofs


def _scope_cable_actions(db, payloads, products):
    """공통 오류 표의 케이블 조치는 같은 문서의 유선 LAN 적용 범위를 따른다."""
    cable_bullet = re.compile(r"•\s*네트워크\s*케이블이\s*제품에\s*연결되어\s*있는\s*경우[^•\n.]*\.")
    affected = [c for c in payloads.values() if cable_bullet.search(c.get("quote_text") or "")]
    if not affected or not products:
        return
    docs = sorted({c["document_id"] for c in affected})
    rows = db.execute(config.sql("""
        SELECT payload FROM rag.chunks WHERE index_version=%s
          AND payload->>'document_id'=ANY(%s) AND payload->>'content_type'='spec_row'
          AND payload->>'title'='인터페이스 사양 > LAN'
    """), (config.INDEX_VERSION, docs))
    for proof, in rows:
        excluded = set(products).intersection(proof.get("not_applicable_models") or [])
        if not excluded:
            continue
        for c in affected:
            if c["document_id"] == proof["document_id"]:
                if excluded.issuperset(products):
                    c["quote_text"] = cable_bullet.sub("", c["quote_text"]).strip()
                else:
                    c["cable_action_excluded"] = sorted(excluded)


def _package_source(db, question, product):
    """동봉 상태를 묻는 경우 그 부품을 언급한 모델별 구성품 목록을 찾는다."""
    packaging = re.search(r"상자|박스|구성품|동봉|포장.*풀", question)
    supplied_part = re.search(r"(?:케이블|코드|잉크병|토너|카트리지|드럼|설치\s*CD)"
                              r"(?:[이가은는도을를]|까지)?\s*(?:(?:같이|함께|기본(?:으로)?)\s*)?"
                              r"(?:포함|(?:안\s*)?들어\s*있|제공)", question, re.I)
    if not packaging and not supplied_part:
        return None
    if re.search(r"몇\s*(장|매|쪽|페이지)|매수|수명|출력량|인쇄량|(?:페이지|장)\s*수|"
                 r"얼마나.{0,5}(인쇄|출력)|교체|교환|꽂|끼우|단자|(?:어디|어떻게).{0,6}연결|"
                 r"연결.{0,5}(방법|어떻게|안\s*[돼되됨])|설치.{0,5}(방법|어떻게)", question):
        return None
    generic = {"상자", "박스", "포장", "구성품", "동봉", "포함", "제품", "모델", "프린터", "구입", "구매",
               "함께", "기본", "제공", "따로", "처음", "어디", "어떻게", "사용", "확인"}
    terms = {t for t in tokenize(question) if len(t) > 1 and not re.search(r"\d", t)} - generic
    if not terms:
        return None
    rows = db.execute(config.sql("""
        SELECT payload FROM rag.chunks WHERE index_version=%s AND applicable_models @> ARRAY[%s]::text[]
          AND payload->>'document_type'='quick_setup_guide' AND strpos(payload->>'title', '구성품') > 0
        ORDER BY chunk_id
    """), (config.INDEX_VERSION, product))
    best, best_score = None, 0
    for row, in rows:
        text = (row.get("quote_text") or row["text"]).lower()
        score = sum(len(term) for term in terms if term in text)
        if score > best_score:
            best, best_score = row, score
    return best


def _asks_print_queue(question):
    queue = re.search(r"인쇄\s*(?:대기열|큐|작업\s*목록)|프린터\s*(?:대기열|큐)|print\s*queue", question, re.I)
    host_queue = re.search(r"(?:PC|컴퓨터|윈도우|Windows|맥북|Mac).{0,12}대기열", question, re.I)
    action = re.search(r"취소|삭제|지우|지워|지울|비우|비워|남[아았]|걸[려린]|멈[춰춘]|cancel|clear", question, re.I)
    return bool(action and (queue or (host_queue and not re.search(r"팩스|스캔", question))))


def _print_queue_source(hits, payloads, product):
    for hit in hits:
        chunk = payloads[hit["chunk_id"]]
        if product not in chunk["applicable_models"]:
            continue
        for row in (chunk.get("quote_text") or "").splitlines():
            if "인쇄 대기열" in row and "컴퓨터" in row and re.search(r"삭제|취소", row):
                return dict(chunk, quote_text=row, print_queue=True)
    return None


def _asks_character_input(question):
    if re.search(r"입력(?:했|해도|한\s*(?:뒤|후)).{0,20}(?:연결|실패|오류)|"
                 r"(?:느낌표|물음표|기호).{0,6}(?:아이콘|표시등|떠요|떴)", question):
        return False
    target = re.search(r"문자|글자|텍스트|기호|느낌표|물음표|골뱅이|공백|띄어쓰기|"
                       r"[!@#$%&*?](?:['\"’”]?\s*[을를]|\s*입력)", question)
    action = re.search(r"입력(?!했|한\s*뒤|한\s*후)|어떻게\s*(?:쳐|치|찍|넣)|"
                       r"치려|치는\s*(?:법|방법)|전환|바꾸|어떤\s*(?:키|버튼)|누르|눌러", question)
    return bool(target and action)


def _character_source(lexical, payloads, product):
    """BM25 순서에서 실제 키 조작이 담긴 해당 모델의 발췌를 고른다."""
    for hit in lexical:
        row = payloads[hit["chunk_id"]]
        if product not in row["applicable_models"]:
            continue
        text = " ".join((row.get("quote_text") or row["text"]).split())
        if re.search(r"텍스트(?:를)? 입력", row["title"]) and re.search(r"눌러|누르|누릅|누름|전환", text):
            return row
        if row.get("document_type") == "quick_setup_guide":
            if "LCD DCP 모델의 경우" in text and not product.startswith("DCP-"):
                continue
            if re.search(r"(?:길게|반복).{0,45}눌러.{0,35}문자.{0,12}선택", text):
                return row
    return None


def retrieve(question, products, mode="hybrid", k=20, *, calls=None, stages=None, original_question=None):
    if mode not in ("vector", "hybrid", "rerank"):
        raise ValueError(f"지원하지 않는 검색 방식: {mode}")
    pools = products or [None]
    stages = stages if stages is not None else []
    scores = Counter()
    start_search = monotonic()

    def record(stage, candidates, started):
        stages.append({"stage": stage, "products": products, "candidates": candidates,
                       "latency_ms": round((monotonic() - started) * 1000, 1)})

    if mode in ("hybrid", "rerank"):
        started = monotonic()
        bm25 = {}
        index = _bm25()
        for product in pools:
            for hit in index.search(question, products=[product] if product else None, k=20):
                bm25[hit["chunk_id"]] = hit["score"]
        lexical = ranked(bm25, 20)
        record("bm25", lexical, started)
    started = monotonic()
    if config.OPENAI_EMBEDDING_MODEL != MODEL:
        raise ValueError("질문 임베딩 모델과 벡터 색인의 모델이 다릅니다")
    vector = json.dumps(embed_texts([question], calls=calls, timeout=10)[0])
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=4) as db:
        db.execute("SET LOCAL search_path TO pg_catalog, extensions, public")
        db.execute("SET LOCAL statement_timeout = '4s'")
        dense = {}
        for product in pools:
            rows = db.execute(config.sql("""
                SELECT c.chunk_id, 1 - (e.embedding <=> %s::vector) AS similarity
                FROM rag.chunks c JOIN rag.embeddings e USING (embedding_key)
                WHERE c.index_version=%s AND e.model_name=%s AND e.model_revision=%s
                  AND (%s::text IS NULL OR c.applicable_models @> ARRAY[%s]::text[])
                ORDER BY similarity DESC, c.chunk_id LIMIT 20
            """), (vector, config.INDEX_VERSION, MODEL, REVISION, product, product))
            dense.update(rows.fetchall())
        candidates = ranked(dense, 20)
        record("vector", candidates, started)
        if not candidates and not db.execute(config.sql("""
            SELECT 1 FROM rag.chunks c JOIN rag.embeddings e USING (embedding_key)
            WHERE c.index_version=%s AND e.model_name=%s AND e.model_revision=%s LIMIT 1
        """), (config.INDEX_VERSION, MODEL, REVISION)).fetchone():
            raise ValueError("선택한 버전의 벡터 색인이 없습니다")
        if mode in ("hybrid", "rerank"):
            started = monotonic()
            for hit in lexical + candidates:
                scores[hit["chunk_id"]] += 1 / (config.PIPELINE_CONFIG["rrf_k"] + hit["rank"])
            candidates = ranked(scores, 20)
            record("rrf", candidates, started)
            if config.PIPELINE_CONFIG.get("bm25_top1_guard") and lexical:
                # k는 반환 ID 수(20)라, 보장 자리는 생성 문맥·Hit@5 기준인 상위 PIPELINE_CONFIG["k"](5)
                guarded = guard_top1(candidates, lexical[0]["chunk_id"], config.PIPELINE_CONFIG["k"])
                if guarded != candidates:
                    candidates = guarded
                    record("bm25_top1_guard", candidates, started)
        if mode != "rerank":
            candidates = candidates[:k]
        character_hits = []
        manual_hits = []
        if mode == "hybrid" and len(products) == 1 and _asks_character_input(original_question or question):
            character_hits = lexical
            # 가이드는 선택 동작만 설명할 수 있어, 같은 모델의 문자 확정·전환 조작도 찾는다.
            manual_hits = index.search("제품에서 텍스트를 입력하는 방법 문자 기호 선택", products=products, k=5)
        setup_hits = []
        queue_hits = []
        terms = ()
        if mode == "hybrid" and len(products) == 1 and config.PIPELINE_CONFIG["scope_completion"]:
            source_question = original_question or question
            if _asks_print_queue(source_question):
                queue_hits = index.search("컴퓨터 인쇄 대기열 작업 삭제 취소", products=products, k=5)
            terms = _setup_step_terms(source_question)
            if terms:
                setup_hits = index.search(" ".join(terms), products=products, k=20)
            elif _asks_device_setup(source_question):
                setup_hits = index.search("제어판에서 설정 설정 방법 선택 LCD", products=products, k=20)
        ids = {h["chunk_id"] for h in candidates + character_hits + manual_hits + setup_hits + queue_hits}
        rows = db.execute(config.sql("""
            SELECT c.chunk_id, c.payload FROM rag.chunks c JOIN rag.embeddings e USING (embedding_key)
            WHERE c.index_version=%s AND c.chunk_id=ANY(%s) AND e.model_name=%s AND e.model_revision=%s
        """), (config.INDEX_VERSION, sorted(ids), MODEL, REVISION))
        payloads = dict(rows.fetchall())
        if len(payloads) != len(ids):
            raise ValueError("BM25와 pgvector 색인의 청크가 일치하지 않습니다")
        if mode == "hybrid" and config.PIPELINE_CONFIG["scope_completion"]:
            _scope_cable_actions(db, payloads, products)
        preferred = []
        if mode == "hybrid" and len(products) == 1 and config.PIPELINE_CONFIG["scope_completion"]:
            started = monotonic()
            preferred = _excluded_sources(db, original_question or question, products[0])
            if preferred:
                record("model_exclusion", [{"chunk_id": c["chunk_id"], "rank": i}
                                           for i, c in enumerate(preferred, 1)], started)
            else:
                started = monotonic()
                package = _package_source(db, original_question or question, products[0])
                if package:
                    preferred = [dict(package, package_contents=True)]
                    record("package_contents", [{"chunk_id": package["chunk_id"], "rank": 1}], started)
        if queue_hits and not preferred:
            started = monotonic()
            queue = _print_queue_source(queue_hits + candidates, payloads, products[0])
            if queue:
                preferred = [queue]
                record("print_queue", [{"chunk_id": queue["chunk_id"], "rank": 1}], started)
        if terms and not preferred:
            started = monotonic()
            row = _matching_setup_step((payloads[h["chunk_id"]] for h in setup_hits + candidates), products[0], terms)
            if row:
                preferred = [dict(row, setup_step=True)]
                record("setup_step", [{"chunk_id": row["chunk_id"], "rank": 1}], started)
        elif setup_hits and not preferred:
            _, preferred = _setup_guide_sources(original_question or question, products[0],
                                                [payloads[h["chunk_id"]] for h in setup_hits])
        if (manual_hits or character_hits) and not preferred:
            started = monotonic()
            source = _character_source(character_hits, payloads, products[0])
            if source is None or source.get("document_type") == "quick_setup_guide":
                manuals = [h for h in manual_hits if payloads[h["chunk_id"]].get("document_type") == "manual"]
                manual = _character_source(manuals, payloads, products[0])
                if manual:
                    preferred.append(manual)
            if source:
                preferred.append(source)
            if preferred:
                record("character_input", [{"chunk_id": c["chunk_id"], "rank": i}
                                           for i, c in enumerate(preferred, 1)], started)
    chunks = [{**payloads[h["chunk_id"]], **h} for h in candidates]
    if preferred:
        preferred_ids = {c["chunk_id"] for c in preferred}
        chunks = (preferred + [c for c in chunks if c["chunk_id"] not in preferred_ids])[:k]
    if mode == "rerank" and len(chunks) > 1 and k > 0:
        started = monotonic()
        # 답변 생성 시간을 남기고, 선택 단계 실패 시 이미 확보한 RRF 순위를 쓴다.
        timeout = min(10, config.DEADLINE_S - (started - start_search) - 15)
        fallback = None
        if timeout > 0:
            try:
                chunks = rerank(original_question or question, products, chunks, calls=calls, timeout=timeout)
            except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
                fallback = type(exc).__name__
        else:
            fallback = "deadline"
        record("rerank", [{key: c[key] for key in ("chunk_id", "rank", "score")} for c in chunks], started)
        if fallback:
            stages[-1]["fallback"] = fallback
    return chunks[:k] if mode == "rerank" else chunks

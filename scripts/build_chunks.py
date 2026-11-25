"""공식 PDF 4개(설명서 2 + 빠른 설정 가이드 2) → chunks.jsonl (청킹 v1, #10 · QSG는 v4.8).

    python scripts/fetch_sources.py --check
    python scripts/build_chunks.py              # 약 2분, data/chunks/chunks.jsonl

청크 형식은 docs/interfaces.md 1절. 결과는 PDF에서 나온 자료라 Git에 넣지 않는다.
같은 PDF·같은 코드면 chunk_id와 내용이 항상 같게 나온다 (끝에 해시 출력).
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ingest.icons import annotate_lines, annotate_table, fix_symbol_chars, icon_marks  # noqa: E402
from ingest.dimensions import dimension_labels, label_size_value  # noqa: E402
from ingest.matrix import continued_columns, cut_top, format_values, requirements_header, requirements_rows  # noqa: E402
from ingest.qsg import QSG_LABEL, QSG_TARGETS, qsg_chunks  # noqa: E402
from ingest.search_terms import search_terms_for, terms_sha256  # noqa: E402
from ingest.chunking import (  # noqa: E402
    DOC_LABEL, MODEL_RE, PRINTER_ONLY, SKIP_CHAPTERS, TARGETS, chapter_of, drop_nested, fill_merged_down, first_row_spans_down,
    footnote_marks, normalize_for_search,
    is_header_row, is_navigation, join_cell, leading_paren_models, parse_page, render_table, resolve_models, split_body, split_groups, split_model_blocks,
    split_row_models, ROW_MARK, without_menu,
    table_columns, trailing_paren_models,
)

RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "chunks"
CHUNKER_VERSION = "chunker-v5.2"  # v5 + search_text (검색용 말, ingest/search_terms.py)
DATASET_VERSION = "BROTHER10-PUBLIC-v2"  # Day-2: 빠른 설정 가이드 2종 추가
_FOOTDEF_RE = re.compile(r"^(\d{1,2}) (\S.+)$")
_SUBSECTION_RE = re.compile(r"^[^>\s].*사양$")
_SCOPE_RE = re.compile(r"이 기능은\s*(.+?)에서?\s*사용할 수 있습니다")


def load_sources() -> dict[str, dict]:
    with (ROOT / "sources" / "sources.csv").open(encoding="utf-8", newline="") as f:
        return {r["document_id"]: r for r in csv.DictReader(f)}


_FOOTDEF_RE = re.compile(r"^(\d{1,2})\s+(\S.*)$")


def superscript_marks(page, boxes) -> list[dict]:
    """표 안의 위첨자 숫자(각주 번호)를 찾는다. 그 표의 본문 글자보다 확연히 작은(0.9배 미만) 숫자와
    바로 앞 작은 공백. 반환: [{"num", "x", "y", "chars"}] (v4.2)."""
    marks: list[dict] = []
    for b in boxes:
        inside = [c for c in page.chars if b[0] <= (c["x0"] + c["x1"]) / 2 <= b[2] and b[1] <= (c["top"] + c["bottom"]) / 2 <= b[3]]
        sizes = Counter(round(c["size"], 1) for c in inside if c["text"].strip())
        if not sizes:
            continue
        body = sizes.most_common(1)[0][0]
        small = [c for c in inside if c["size"] < body * 0.9 and (c["text"].isdigit() or not c["text"].strip())]
        small.sort(key=lambda c: (round(c["top"]), c["x0"]))
        run: list[dict] = []
        for c in small + [None]:
            if c is not None and run and abs(c["top"] - run[-1]["top"]) < 1 and c["x0"] - run[-1]["x1"] < 1.5:
                run.append(c)
                continue
            digits = "".join(ch["text"] for ch in run if ch["text"].isdigit())
            if 0 < len(digits) <= 2:  # 각주 번호는 한두 자리. 테스트 인쇄 무늬 '123456789' 같은 작은 숫자는 제외
                d = [ch for ch in run if ch["text"].isdigit()]
                marks.append({"num": int(digits), "x": (d[0]["x0"] + d[-1]["x1"]) / 2,
                              "y": (d[0]["top"] + d[0]["bottom"]) / 2, "chars": run})
            run = [c] if c is not None else []
    return marks


def footnote_defs(page, boxes, below: float | None = None, cont: dict | None = None) -> dict[int, str]:
    """표 밖 '1 일반 용지 사용 시 80gsm.' 같은 각주 정의 줄. 번호가 작은 글씨인 줄만 본다 (v4.2).
    below: 표 아래 y. 같은 번호 정의가 한 쪽에 둘 이상이면 표 아래 첫 정의를 쓴다 (v4.13 — 레이저 631쪽은 위에
    앞 쪽 토너 표 각주 1이 넘어와 있고, 드럼 표 각주 1 '작업당 1페이지 기준 약 15,000페이지'는 표 아래에 있다)."""
    def outside(obj):
        x = (obj["x0"] + obj["x1"]) / 2
        y = (obj["top"] + obj["bottom"]) / 2
        return not any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)
    sizes = Counter(round(c["size"], 1) for c in page.chars if c["text"].strip())
    body = sizes.most_common(1)[0][0] if sizes else 0
    found: dict[int, list[list]] = {}
    last = None  # 직전 각주 정의 [top, 글자, 아래 y, 글자 크기] — 바로 아래 같은 크기 줄은 이어지는 줄
    for ln in page.filter(outside).extract_text_lines():
        m = _FOOTDEF_RE.match(ln["text"].strip())
        first = next((c for c in ln["chars"] if c["text"].strip()), None)
        if m and first is not None and first["size"] < body * 0.9:
            # 각주 번호는 위첨자라 더 작다 → 정의 글자 크기는 줄에서 가장 흔한 크기
            text_size = Counter(round(c["size"], 1) for c in ln["chars"] if c["text"].strip()).most_common(1)[0][0]
            last = [ln["top"], m.group(2).strip(), ln["bottom"], text_size, int(m.group(1))]
            found.setdefault(int(m.group(1)), []).append(last)
        elif (last and first is not None and abs(first["size"] - last[3]) < 0.3
              and 0 <= ln["top"] - last[2] < last[3] * 0.8 and not re.fullmatch(r"\d+", ln["text"].strip())):
            last[1] += " " + ln["text"].strip()  # 여러 줄 각주 (레이저 631쪽 '…여러 가지 요인에 의한 영향을 받을 수 있습니다.')
            last[2] = ln["bottom"]
            if cont is not None:
                cont.setdefault(last[4], set()).add(round(ln["top"], 1))  # 본문에서 뺄 이어지는 줄
        else:
            last = None
    defs: dict[int, str] = {}
    for n, items in found.items():
        after = [it[1] for it in items if below is not None and it[0] >= below - 1]
        defs[n] = after[0] if after else items[0][1]
    return defs


def attach_footnotes(table, raw: list[list[str | None]], marks: list[dict], defs: dict[int, str]) -> None:
    """각주 번호가 있던 칸 끝에 ' (※ 각주 내용)'을 붙인다. 정의가 없으면 ' (※N)' (v4.2)."""
    for m in marks:
        for i, row in enumerate(table.rows):
            for j, cell in enumerate(row.cells):
                if cell and cell[0] <= m["x"] <= cell[2] and cell[1] <= m["y"] <= cell[3] and raw[i][j]:
                    nums = [m["num"]]
                    if m["num"] not in defs and m["num"] >= 10 and all(int(d) in defs for d in str(m["num"])):
                        nums = [int(d) for d in str(m["num"])]  # 붙어 있는 각주 두 개 ('¹²' → 1, 2)
                    for n in nums:
                        note = f" (※ {defs[n]})" if n in defs else f" (※{n})"
                        if note not in raw[i][j]:
                            raw[i][j] += note
    for row in raw:  # 번호를 지운 자리의 ' ,' ('광택지 2,' → '광택지 ,') 정리
        for j, v in enumerate(row):
            if v:
                row[j] = re.sub(r"[ \t]+,", ",", v)


def page_text(page, carry: dict, p: int = 0) -> str:
    """페이지 글자. 열이 2개 이상인 표는 extract_text() 대신 행 단위 '■ 머리글: 값' 줄로 바꿔 끼운다 (v3).
    carry["header"]: 앞 페이지에서 이어지는 표의 머리글.
    carry["line_table"]: 이 페이지에서 표 행 줄 → 표 ID (청크의 table_ids용, v4.1)."""
    fix_symbol_chars(page)  # 방향 버튼 기호 글꼴 a~d → ▲▼▶◀ (v4.9, ingest/icons.py)
    text = page.extract_text() or ""
    # 버튼 아이콘 이름 복원 (v4.7): '7. 를 누릅니다.' → '7. [홈]를 누릅니다.' (ingest/icons.py)
    marks = icon_marks(page)
    if marks:
        text = chr(10).join(annotate_lines(page.extract_text_lines(), marks))
    if text.startswith("Home >"):
        carry.clear()  # 새 절의 첫 페이지 → 앞 절 표의 머리글·행을 물려받지 않음
    carry["line_table"] = {}
    tables = drop_nested([t for t in page.find_tables() if table_columns(t.extract()) >= 2])
    if not tables:
        return fix_trailing_items(join_bracket_wraps(text))
    boxes = [t.bbox for t in tables]
    # 표 칸 안 위첨자 각주 번호 ('150¹' → 추출하면 '150 1'): 지우고 칸 끝에 각주 내용을 붙인다 (v4.2)
    sups = superscript_marks(page, boxes)
    if sups:
        sup_ids = {id(c) for m in sups for c in m["chars"]}
        page = page.filter(lambda o: id(o) not in sup_ids)
        tables = drop_nested([t for t in page.find_tables() if table_columns(t.extract()) >= 2])
        boxes = [t.bbox for t in tables]
        cont: dict[int, set] = {}
        defs = footnote_defs(page, boxes, cont=cont)

    def outside(obj):
        x = (obj["x0"] + obj["x1"]) / 2
        y = (obj["top"] + obj["bottom"]) / 2
        return not any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)

    free = page.filter(outside).extract_text_lines()
    if sups:
        # 표 칸에 붙인 각주의 정의 줄은 본문에서 뺀다 (v4.4). 남기면 각주만 모인 조각이 검색 상위를 차지한다 (H01)
        used = {m["num"] for m in sups} | {int(d) for m in sups if m["num"] >= 10 for d in str(m["num"])}
        cont_tops = {t for n in used for t in cont.get(n, ())}
        free = [ln for ln in free if not ((m := _FOOTDEF_RE.match(ln["text"].strip()))
                                         and int(m.group(1)) in used and int(m.group(1)) in defs)
                and round(ln["top"], 1) not in cont_tops]
    free_texts = annotate_lines(free, marks) if marks else [ln["text"] for ln in free]
    events = [(ln["top"], [tx]) for ln, tx in zip(free, free_texts)]
    for k, t in enumerate(sorted(tables, key=lambda t: t.bbox[1]), start=1):
        raw = t.extract()
        if sups:
            attach_footnotes(t, raw, sups, footnote_defs(page, boxes, below=t.bbox[3]))
        raw = annotate_table(t, raw, marks)  # 표 칸 안 버튼 아이콘 이름 (v4.13)
        raw = fill_merged_down(t, raw)  # 세로 병합 칸('조치'·'설명')을 덮는 행마다 (v4.13)
        allow_header = not first_row_spans_down(t)
        first = next(([join_cell(c) for c in r] for r in raw if any(c and c.strip() for c in r)), [])
        prev_header = carry.get("header")
        continued = bool(prev_header) and bool(first) and (
            first == prev_header or ((not is_header_row(first) or not allow_header) and len(first) == len(prev_header)))
        table_id = carry["table_id"] if continued and carry.get("table_id") else f"p{p:03d}#t{k}"
        carry["table_id"] = table_id
        lines, carry["header"], carry["prev"] = render_table(raw, prev_header, carry.get("prev"), allow_header)
        # 설정 메뉴 표('레벨 3 | 레벨 4 | … | 설명')는 표 바로 위 줄이 상위 메뉴('[네트워크]', '[설정]')다.
        # 첫 청크에만 들어가 이어지는 청크·다음 쪽 행에서 빠졌다 (v4.13) → 행마다 붙이고 다음 쪽 표에도 물려준다.
        above = [(top, tx) for top, (tx,) in ((e[0], e[1]) for e in events if len(e[1]) == 1)
                 if t.bbox[1] - 40 < top < t.bbox[1]]
        nearest = max(above, default=None)  # 표 바로 위 줄
        menu = next((tx.strip() for _, tx in sorted(above, reverse=True)
                     if re.fullmatch(r"(?:[가-힣A-Za-z]{1,6}\s*>\s*)?(?:\[[^\]]+\]\s*(?:>\s*)?)+", tx.strip())), None)
        if (not menu and nearest and raw and any((c or "").startswith("레벨") for c in raw[0])
                and len(nearest[1].strip()) <= 30 and not re.search(r"(?:다|\.|:)$", nearest[1].strip())
                # '다른 모델의 경우' 같은 모델 조건 소제목은 메뉴가 아니다 (괄호 밖 글자가 '…경우'로 끝남, 레이저 589쪽)
                and not re.sub(r"\([^()]*\)", "", nearest[1]).strip().endswith("경우")):
            menu = nearest[1].strip()  # 버튼 기능 표: '스캔', '팩스 (팩스 기능이 있는 모델의 경우)', 'Wi-Fi'
        if menu:
            carry["menu"] = menu
        if carry.get("menu") and carry["header"] and any(h.startswith("레벨") for h in carry["header"]):
            lines = [ln.replace(ROW_MARK, f"{ROW_MARK}상위 메뉴: {carry['menu']} / ", 1) if ln.startswith(ROW_MARK) else ln
                     for ln in lines]
        for ln in lines:
            carry["line_table"][ln] = table_id
        events.append((t.bbox[1], lines))
    events.sort(key=lambda e: e[0])
    return fix_trailing_items(join_bracket_wraps("\n".join(line for _, ls in events for line in ls)))


def join_bracket_wraps(text: str) -> str:
    """줄바꿈으로 끊긴 대괄호 메뉴·메시지 이름을 잇는다 (v4.13): '[Shutting Down (시스템 종' + '료 중)]이'.
    끊긴 이름은 검색에서 '[Other Glossy (기타 광택)]'·'[양면⇒양면]'과 맞지 않았다 (56곳). 줄 끝에 닫히지 않은 '['가
    있고 다음 줄이 ']'로 닫히면(그 앞에 새 '['가 없으면) 붙인다. 띄어쓰기는 표 칸 잇기(join_cell)와 같은 규칙."""
    out: list[str] = []
    for ln in text.split("\n"):
        if out and not ln.startswith(ROW_MARK):
            prev = out[-1]
            close = ln.find("]")
            if (prev.rfind("[") > prev.rfind("]") and close >= 0 and "[" not in ln[:close]
                    and len(prev) - prev.rfind("[") < 80):
                out[-1] = join_cell(prev + "\n" + ln)
                continue
        out.append(ln)
    return "\n".join(out)


_LIST_HEAD = re.compile(r"^((?:\d{1,2}\.|[a-z]\.|•)\s?)")
_TAIL_ITEM = re.compile(r"(?<=다\.)(\[[^\[\]\n]{1,30}\]|[가-힣A-Za-z][가-힣A-Za-z ]{1,10}[가-힣A-Za-z])$")
_SENT_END = re.compile(r"(?:다\.|다)$")


def fix_trailing_items(text: str) -> str:
    """PDF 조판 결함 보정 (v4.13.3): 문장 첫 항목이 줄 끝에 찍힌 줄을 되돌린다.

    두 설명서 일부 쪽은 화면에도 '2. , [중간] 또는 [진하게] 옵션을 누릅니다.[밝게]',
    '4. 또는 컬러 시작 버튼을 누릅니다.흑백 시작'처럼 인쇄돼 있다(텍스트층·렌더링 모두, 상재님 11/25 점검 10곳).
    줄 끝 '다.' 바로 뒤에 붙은 [항목](또는 짧은 버튼 이름)을, 그 문장 첫머리가 비어 있다는 표시
    (', ' · '또는 ' · 조사 '을/를' · '설정에서'/'옵션을')가 있을 때만 문장 첫머리(목록 표시 뒤)로 옮긴다.
    '를 입력한 후 를 누릅니다.[OK]'처럼 빈자리가 둘이라 위치가 확실하지 않은 줄은 그대로 둔다."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        m = _TAIL_ITEM.search(ln)
        if not m:
            continue
        tail = m.group(1).strip()
        # 줄 첫 '를/을'이 윗줄 낱말에서 넘어온 조사면(윗줄이 문장 끝이 아님) 그 조사를 빼고 빈자리를 센다 (v5).
        # 레이저 214쪽 '… 이메일 주소⏎를 입력한 후 를 누릅니다.[OK]' → 남은 빈자리 하나 → '를 입력한 후 [OK]를 누릅니다.'
        if tail.startswith("[") and re.match(r"[을를] ", ln) and i > 0 and not _SENT_END.search(lines[i - 1].rstrip()):
            body = ln[:m.start()]
            gaps = [g.start() + 3 for g in re.finditer(r" (?=[을를] )", body[2:])]
            if len(gaps) == 1:
                lines[i] = body[:gaps[0]] + tail + body[gaps[0]:]
                continue
        start = i  # 문장 첫 줄: 위로 올라가며 목록 표시로 시작하거나 바로 위 줄이 문장 끝인 줄
        while start > 0 and i - start < 3 and not _LIST_HEAD.match(lines[start]) \
                and not _SENT_END.search(lines[start - 1].rstrip()) and not lines[start - 1].startswith(ROW_MARK):
            start -= 1
        first = lines[start] if start != i else ln[:m.start()]
        hm = _LIST_HEAD.match(first)
        head, rest = (hm.group(1), first[hm.end():]) if hm else ("", first)
        bracket = tail.startswith("[")
        if rest.startswith(", ") or rest.startswith("또는 "):
            joined = tail + ("" if rest.startswith(",") else " ") + rest
        elif bracket and re.match(r"[을를] ", rest) and rest.count(" 를 ") + rest.count(" 을 ") == 0:
            joined = tail + rest
        elif bracket and re.match(r"(?:설정에서|옵션을) ", rest):
            joined = tail + " " + rest
        else:
            continue
        if start == i:
            lines[i] = head + joined
        else:
            lines[start] = head + joined
            lines[i] = ln[:m.start()]
    return "\n".join(lines)


def header(doc_id: str, crumb: str, models: list[str]) -> str:
    path = crumb.removeprefix("Home > ")
    return f"[{DOC_LABEL[doc_id]}] {path}\n적용 모델: {', '.join(models)}"


# ── 사양표 ────────────────────────────────────────────────────

def spec_rows(pdf, pages: list[int], crumbs: dict[int, str],
              notes_out: list[dict] | None = None) -> tuple[list[dict], list[dict]]:
    """사양 장 페이지들의 표 행과 각주 정의를 페이지 순서대로 모은다.
    페이지를 넘어 이어지는 행(값 칸 이어짐·값 없는 마지막 그룹)은 앞 행에 합친다."""
    rows: list[dict] = []
    footdefs: list[dict] = []
    subsection = None
    sub_scope: list[str] | None = None
    free: dict | None = None  # 표가 아닌 항목 목록 (v4.8)
    matrix_header = None
    matrix_section = None
    matrix_last = None  # 요구 사항 표의 마지막 행 (쪽 넘김 병합 칸·윗선 없는 이어짐용)
    notes: list[dict] = notes_out if notes_out is not None else []  # 표·각주·하위 표 제목이 아닌 안내 문장 (v5)
    in_related = False

    def matrix_row(label, values, columns, p):
        value = format_values(columns, values)
        row = {"label": label, "sub": "", "subsection": subsection, "crumb": crumbs[p],
               "groups": _groups_with_pages(value, p), "pages": {p}, "scope": sub_scope, "raw": value,
               "matrix": True, "matrix_values": values, "matrix_columns": columns}
        rows.append(row)
        return row

    for p in pages:
        page = pdf.pages[p - 1]
        fix_symbol_chars(page)
        tables = drop_nested(sorted(page.find_tables(), key=lambda t: t.bbox[1]))
        boxes = [t.bbox for t in tables]

        def outside(obj, boxes=boxes):
            x = (obj["x0"] + obj["x1"]) / 2
            y = (obj["top"] + obj["bottom"]) / 2
            return not any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in boxes)

        free_lines = page.filter(outside).extract_text_lines()
        if matrix_header:
            # 윗선 없이 이어진 요구 사항 표 조각은 표 행으로 읽는다 → 본문 줄에서 뺀다
            cut = [region for t in tables if (region := cut_top(t, matrix_header)[1])]
            free_lines = [ln for ln in free_lines
                          if not any(top - 1 <= ln["top"] and ln["bottom"] <= bottom + 1 for top, bottom in cut)]
        # 줄마다 가장 큰 글자 크기도 둔다: 각주(8pt)를 이어 붙일 때 아래 제목(12.5pt)·본문(10pt)까지 가져가지 않게
        events = [("line", ln["top"], (ln["text"].strip(), max((c["size"] for c in ln["chars"]), default=0), ln["x0"]))
                  for ln in free_lines]
        events += [("table", t.bbox[1], t) for t in tables]
        events.sort(key=lambda e: e[1])
        first_row_on_page = True
        last_was_footdef = False
        for kind, _, obj in events:
            if kind == "line":
                text, size, x0 = obj
                # v4.8: 표가 아닌 '항목 / 들여 쓴 값' 목록 (레이저 628쪽 '지원되는 프로토콜 및 보안 기능' — 12.5pt 제목,
                # 항목 x≈53, 값 x≈65). 지금까지 어느 청크에도 없었다(각주에 우연히 붙었을 뿐).
                if size >= 12 and not _SUBSECTION_RE.match(text) and not _FOOTDEF_RE.match(text):
                    _flush_free(free, rows, crumbs)
                    free = {"heading": text, "items": [], "label_x": None, "page": p}
                    last_was_footdef = False
                    continue
                if free is not None and not _SUBSECTION_RE.match(text):
                    if text.isdigit():
                        continue  # 쪽 번호
                    if free["label_x"] is None and not free["items"] and text.endswith("."):
                        # 제목 아래 안내 문장 ('… 모델에 따라 다릅니다.') — 목록 항목은 아니지만 버리지 않는다 (v5)
                        _collect_note(notes, f"{free['heading']}: {text}", p, subsection, crumbs[p])
                        continue
                    if free["label_x"] is None or x0 <= free["label_x"] + 4:
                        free["label_x"] = free["label_x"] or x0
                        free["items"].append({"label": text, "value": [], "page": p})
                    else:
                        free["items"][-1]["value"].append(text)
                    continue
                if free is not None:
                    _flush_free(free, rows, crumbs)
                    free = None
                if _SUBSECTION_RE.match(text) and not text.startswith(">>"):
                    subsection = text
                    sub_scope = None
                    last_was_footdef = False
                elif (m := _SCOPE_RE.search(text)) and MODEL_RE.search(m.group(1)):
                    sub_scope = MODEL_RE.findall(m.group(1))  # 'USB 플래시 드라이브 사양 / 이 기능은 MFC-T930DW/…에 사용' (v4.6)
                elif m := _FOOTDEF_RE.match(text):
                    footdefs.append({"page": p, "num": int(m.group(1)), "text": m.group(2),
                                     "subsection": subsection, "size": size})
                    last_was_footdef = True
                elif last_was_footdef and size > footdefs[-1]["size"] + 0.5:
                    # v4.8: 각주보다 큰 글자 줄(다음 절 제목·본문)에서 각주가 끝난다
                    # (레이저 628쪽 각주 3 뒤 '지원되는 프로토콜 및 보안 기능' 12.5pt가 각주에 붙던 문제)
                    last_was_footdef = False
                    _collect_note(notes, text, p, subsection, crumbs[p])  # 그 줄 자체는 안내 문장 (v5: '최신 드라이버 …')
                elif last_was_footdef and not text.startswith((">>", "Home >")) and not text.isdigit():
                    footdefs[-1]["text"] += " " + text  # 여러 줄 각주
                else:
                    _collect_note(notes, text, p, subsection, crumbs[p])
                continue
            last_was_footdef = False
            if free is not None:
                _flush_free(free, rows, crumbs)
                free = None
            found = requirements_header(obj)
            if found:
                # 머리글 행 아래에 데이터 행이 같은 표로 이어질 수 있다 (잉크젯 462쪽 Windows 10 행)
                matrix_header, below = found
                matrix_section, matrix_last = (crumbs[p], subsection), None
                for label, values in requirements_rows(obj, matrix_header, below=below) or []:
                    matrix_last = matrix_row(label, values, matrix_header, p)
                continue
            if matrix_header and matrix_section == (crumbs[p], subsection):
                columns = continued_columns(obj, matrix_header)
                carried = matrix_last if matrix_last and matrix_last["pages"] == {p - 1} else None
                parts, _ = cut_top(obj, columns)
                if parts and carried:
                    # 윗선 없이 이어진 앞 행: 항목·값 칸 글자를 앞 쪽 마지막 행에 붙인다
                    carried["label"] = " ".join(x for x in (carried["label"], parts[0]) if x)
                    carried["matrix_values"] = [" ".join(x for x in (v, extra) if x)
                                                for v, extra in zip(carried["matrix_values"], parts[1:])]
                    value = format_values(carried["matrix_columns"], carried["matrix_values"])
                    carried.update(raw=value, groups=_groups_with_pages(value, p - 1))
                    carried["pages"].add(p)
                matrix_rows = requirements_rows(obj, columns, inherit=carried and carried["matrix_values"])
                if matrix_rows is not None:
                    for label, values in matrix_rows:
                        matrix_last = matrix_row(label, values, columns, p)
                    continue
            prev_label = None
            prev_mids: list[str] = []
            for raw, geometry in zip(obj.extract(), obj.rows, strict=True):
                cells = [(c or "").strip() if c is not None else None for c in raw]
                if not any(cells):
                    continue
                label = cells[0]
                value = cells[-1] or ""
                if (label or (rows[-1]["label"] if rows and first_row_on_page else "")).startswith("크기"):
                    # 크기 그림의 치수 숫자·별표에 높이·폭·깊이 (v4.13, ingest/dimensions.py)
                    value = label_size_value(value, dimension_labels(page, geometry.bbox))
                # 가운데 칸이 여러 개일 수 있다 (소음 레벨 | 음압 | 인쇄·대기 | 값, v4.4).
                # 병합 셀(None)은 같은 항목 안에서 위 행의 값을 물려받는다.
                mids = []
                for i, c in enumerate(cells[1:-1]):
                    if c is None and label is None and i < len(prev_mids):
                        mids.append(prev_mids[i])
                    else:
                        mids.append(" ".join((c or "").split()))
                prev_mids = mids
                sub = "\n".join(m for m in mids if m)
                if first_row_on_page and rows and _continues(rows[-1], label, sub):
                    _merge_continuation(rows[-1], value, p)
                    first_row_on_page = False
                    prev_label = rows[-1]["label"]
                    continue
                first_row_on_page = False
                if label is None:
                    label = prev_label or (rows[-1]["label"] if rows else "")
                prev_label = label
                rows.append({"label": label, "sub": sub, "subsection": subsection, "crumb": crumbs[p],
                             "groups": _groups_with_pages(value, p), "pages": {p}, "scope": sub_scope, "raw": value})
    _flush_free(free, rows, crumbs)
    _join_split_model_lists(rows)
    return rows, footdefs


_NOTE_SKIP = re.compile(r"^(?:Home >|>>|관련 정보$|•\s*(?:사양|부록|[^(].{0,25})$|\d{1,3}$)")


def _collect_note(notes: list[dict], text: str, p: int, subsection: str | None, crumb: str) -> None:
    """사양 장에서 표·각주·하위 표 제목·적용 범위 문장이 아닌 줄을 안내 문장으로 모은다 (v5 전수 검수).
    지금까지 버려졌던 것: 잉크젯 462쪽 '네트워크 사양' 머리의 모델별 안내(DCP 모델은 네트워크 인쇄·스캔,
    MFC-T930DW는 PC-Fax 송수신까지), 레이저 628쪽 '지원되는 프로토콜 및 보안 기능은 모델에 따라 다릅니다.',
    사양 끝 '최신 드라이버/지원 OS는 support.brother.com/…' 안내. '관련 정보' 아래 링크 목록과 쪽 번호는 뺀다."""
    if text.startswith("관련 정보"):
        notes.append({"stop": True, "page": p})
        return
    if notes and notes[-1].get("stop") and notes[-1]["page"] == p:
        return  # 관련 정보 링크 목록
    if not text or _NOTE_SKIP.match(text) and not re.search(r"\((?:DCP|MFC|HL)-", text):
        return
    last = notes[-1] if notes and not notes[-1].get("stop") else None
    if last and last["page"] in (p, p - 1) and last["subsection"] == subsection:
        last["lines"].append(text)
    else:
        notes.append({"page": p, "subsection": subsection, "crumb": crumb, "lines": [text]})


def spec_note_chunks(doc_id: str, notes: list[dict]) -> list[dict]:
    """안내 문장 묶음 → 텍스트 청크. '• (모델 목록)' 머리로 나뉜 부분은 그 모델만, 나머지는 하위 표 기본 범위."""
    out = []
    for n in notes:
        if n.get("stop") or not n["lines"]:
            continue
        parts: list[tuple[list[str] | None, list[str]]] = [(None, [])]
        buf = ""
        for ln in n["lines"]:
            head = buf + ln if buf else ln
            if re.match(r"^•\s*\(", head) and MODEL_RE.search(head):
                if ")" not in head:
                    buf = head + " "  # 모델 목록이 다음 줄로 이어짐
                    continue
                buf = ""
                parts.append(([m for m in MODEL_RE.findall(head) if m in TARGETS[doc_id]], [head]))
                continue
            buf = ""
            parts[-1][1].append(ln)
        base = subsection_default(doc_id, n["subsection"])
        for models, lines in parts:
            body = chr(10).join(lines).strip()
            if not body or (models is not None and len(lines) < 2):
                continue
            ms = [m for m in base if m in models] if models is not None else base
            if not ms:
                continue
            path = n["crumb"] + (f" > {n['subsection']}" if n["subsection"] else "")
            out.append({
                "pdf_page": n["page"], "page_span": None, "printed_page": None,
                "applicable_models": ms,
                # 하위 표 자체가 일부 모델 전용(팩스 사양 = MFC)이면 나머지 대상 모델은 해당 없음. 모델 머리 부분은 비움
                "not_applicable_models": [t for t in TARGETS[doc_id] if t not in base] if models is None else [],
                "applicability_basis": "inline_model_block" if models is not None else "spec_capability_rule",
                "label_confidence": "high" if models is not None else "medium",
                "related_models_raw": None, "title": f"{n['subsection'] or '사양'} > 안내", "section_path": path,
                "content_type": "text", "footnote_ids": [], "footnote_pages": [], "_note": True,
                "text": header(doc_id, path, ms) + chr(10) * 2 + body, "quote_text": body, "table_ids": [],
            })
    return out


def _flush_free(free: dict | None, rows: list[dict], crumbs: dict[int, str]) -> None:
    """표가 아닌 '항목 / 값' 목록을 사양 행으로 (v4.8). 값이 없는 목록(제목만)은 버린다."""
    if not free:
        return
    for it in free["items"]:
        value = "\n".join(it["value"])
        if not value.strip():
            continue
        p = it["page"]
        rows.append({"label": it["label"], "sub": "", "subsection": free["heading"], "crumb": crumbs[p],
                     "groups": _groups_with_pages(value, p), "pages": {p}, "scope": None, "raw": value,
                     "free_list": True})
    free["items"] = []


def _join_split_model_lists(rows: list[dict]) -> None:
    """가운데 칸의 괄호 모델 목록이 페이지에서 잘린 경우 이어 붙인다 (v4.6).
    p459 '수동 급지 슬롯 (DCP-T530DW/ DCP-T535DW/ DCP-T536DW/' + p460 'DCP-T730DW/ DCP-T735DW)'
    → 두 쪽의 행 모두 '수동 급지 슬롯 (DCP-T530DW/ … DCP-T735DW)'. 이걸 못 하면 p460의 '최대 1매'가
    어느 장치 값인지 잃고 모든 모델에 붙는다 (다용도 용지함 질문에 '1매' 오답)."""
    nl = chr(10)  # row["sub"]는 가운데 칸들을 줄바꿈으로 이은 것

    def split(sub: str) -> list[str]:
        return sub.split(nl) if sub else []

    for i, row in enumerate(rows):
        parts = split(row["sub"])
        for j, part in enumerate(parts):
            if not (MODEL_RE.match(part) and part.count(")") > part.count("(")):
                continue  # 목록의 뒷부분 조각이 아님
            k, open_part = i - 1, None
            while k >= 0 and i - k <= 8 and rows[k]["subsection"] == row["subsection"]:
                open_part = next((q for q in split(rows[k]["sub"])
                                  if q.count("(") > q.count(")") and MODEL_RE.search(q)), None)
                if open_part:
                    break
                k -= 1
            if not open_part:
                continue
            full = open_part.rstrip() + " " + part.strip()
            parts[j] = full
            while k >= 0 and open_part in split(rows[k]["sub"]):  # 앞쪽의 같은 열린 목록 행들도 완성
                rows[k]["sub"] = nl.join(full if q == open_part else q for q in split(rows[k]["sub"]))
                k -= 1
        if parts:
            row["sub"] = nl.join(parts)


def _continues(prev: dict, label: str | None, sub: str) -> bool:
    if label == "":
        return True  # 항목 칸이 빈 행 = 앞 페이지 값 칸의 이어짐
    last_group_empty = prev["groups"] and not prev["groups"][-1]["lines"]
    return bool(last_group_empty and sub == "")


def _groups_with_pages(value: str, page: int) -> list[dict]:
    groups = split_groups(value)
    if all(g is None for g, _ in groups):
        groups = leading_paren_models(value) or trailing_paren_models(value)
    return [{"models": g, "lines": [(page, ln) for ln in v.splitlines() if ln.strip()], "pages": {page}}
            for g, v in groups]


def _merge_continuation(row: dict, value: str, page: int) -> None:
    row["pages"].add(page)
    row["raw"] = row.get("raw", "") + chr(10) + value  # 원문 값 칸 (목록에 없는 모델 검사용, v4.7)
    more = _groups_with_pages(value, page)
    if more and more[0]["models"] is None:
        row["groups"][-1]["lines"] += more[0]["lines"]
        row["groups"][-1]["pages"].add(page)
        more = more[1:]
    row["groups"] += more


def subsection_default(doc_id: str, subsection: str | None) -> list[str]:
    """사양 하위 표의 기능 기본값: 팩스=MFC. 복사·스캐너·문서 크기는 모든 대상 모델 (v4.6: HL-L2464DW도 스캐너 있음)."""
    targets = TARGETS[doc_id]
    s = subsection or ""
    if s.startswith("팩스"):
        return [m for m in targets if m.startswith("MFC-")]
    if s.startswith(("복사", "스캐너", "스캔", "문서 크기")):
        return [m for m in targets if m not in PRINTER_ONLY]
    return list(targets)


def spec_chunks(doc_id: str, rows: list[dict], footdefs: list[dict], adf_models: list[str]) -> list[dict]:
    targets = TARGETS[doc_id]
    out = []
    for row in rows:
        label = " ".join(row["label"].split())
        label_models = MODEL_RE.findall(row["label"])
        label_clean = " ".join(MODEL_RE.sub("", row["label"]).replace("(", " ").replace(")", " ").replace("/", " ").split())
        label_clean = " ".join(w for w in label_clean.split() if not set(w) <= {"*"})  # 치수 그림 표시 제거 (v2)
        sub_parts = [" ".join(s.split()) for s in row["sub"].split("\n") if s.strip()]
        sub = " / ".join(sub_parts)
        # 가운데 칸의 닫힌 괄호 모델 목록 '다용도 용지함 (DCP-T830DW/…/MFC-T935DW)' → 그 모델만 (v4.4).
        # 행이 나뉘며 잘린 목록 '(DCP-T530DW/ DCP-T535DW/'는 범위가 불확실하므로 쓰지 않는다.
        for part in sub_parts:
            m = re.search(r"\(([^()]*(?:DCP|MFC|HL)-[LT]\d{3,4}[^()]*)\)", part)
            if m:
                label_models = label_models + MODEL_RE.findall(m.group(1)) if not label_models else \
                    [x for x in label_models if x in MODEL_RE.findall(m.group(1))]
        crumb = row["crumb"]
        base = subsection_default(doc_id, row["subsection"])
        if row.get("scope"):
            base = [m for m in base if m in row["scope"]]
        is_adf = "ADF" in row["label"] or "ADF" in row["sub"]
        if is_adf and adf_models:
            base = [m for m in base if m in adf_models]
        # 이 행의 어느 그룹에도 들지 않는 대상 모델 = 설명서 적용 모델 목록에서 빠진 모델 (v4.7, PR #74에서 옮김).
        # 'LAN (DCP-L2605DW/…/MFC-L2805DW/…)'에 HL-L2464DW가 없으면 HL-L2464DW는 유선 LAN 미지원 (DEV-06 유형).
        # 보수적으로: 모델 목록이 하나뿐인 행, 항목명이 있고, 원문 행에 적힌 대상 모델을 모두 읽은 경우만.
        covered: set[str] = set()
        valued = [g for g in row["groups"] if any(t.strip() for _, t in g["lines"])]
        raw_text = row["label"] + chr(10) + row["sub"] + chr(10) + row.get("raw", "")
        explicit = (bool(label_clean) and len(valued) == 1
                    and (bool(label_models) or bool(valued[0]["models"])))
        for g in valued:
            ms = list(base)
            if g["models"]:
                ms = [m for m in ms if m in g["models"]]
            if label_models:
                ms = [m for m in ms if m in label_models]
            covered |= set(ms)
        if not {m for m in MODEL_RE.findall(raw_text) if m in targets} <= covered:
            explicit = False  # 원문에 적힌 대상 모델을 다 읽지 못함 = 파싱이 불완전
        not_listed = [m for m in base if m not in covered] if explicit else []
        # v4.8: 기능 자체가 일부 모델 전용으로 좁혀진 행은 나머지 대상 모델을 '해당 없음'으로 (Day-2 함정 대비).
        # 근거는 설명서 원문뿐: ADF 절 '관련 모델' 목록(adf_models), 하위 표의 '이 기능은 …에서 사용할 수 있습니다'
        # 문장(row['scope'], USB 플래시), 팩스 사양 = MFC 전용(팩스 절 '관련 모델'이 전부 MFC, 구조 조사 3절).
        narrowed_by = ((is_adf and adf_models) or row.get("scope")
                       or (row["subsection"] or "").startswith("팩스"))
        if narrowed_by and covered:
            not_listed += [m for m in targets if m not in base and m not in not_listed]
            not_listed = [m for m in targets if m in not_listed]
        for g in row["groups"]:
            models = list(base)
            if g["models"]:
                models = [m for m in models if m in g["models"]]
            if label_models:
                models = [m for m in models if m in label_models]
            if not models:
                continue
            value = "\n".join(t for _, t in g["lines"])
            if not value.strip():
                continue  # 병합 셀 때문에 값이 빈 행 (예: 컴퓨터 요구 사항 Windows Server) (v2)
            marks = sorted(set(footnote_marks("\n".join([label_clean, *sub_parts]))
                               + footnote_marks(value, in_label=False)))
            if row.get("matrix"):
                markers = re.findall(r"\s([1-9])(?=\s|:|$)", label_clean + "\n" + value)
                marks = sorted(set(marks) | {int(n) for n in markers if any(
                    d["num"] == int(n) and d["subsection"] == row["subsection"] for d in footdefs)})
            # 값 줄 끝 '한글 낱말 + 한두 자리 숫자'('USB 플래시 드라이브 2')도 각주 번호일 수 있다.
            # '최대 99'처럼 값 자체의 숫자와 헷갈리므로, 같은 하위 표에 그 번호의 각주 정의가 있을 때만 (v4.6)
            # v4.8: 닫는 괄호 뒤도 ('• 최대 600 x 600 dpi(ADF에서) 1' → 627쪽 각주 1 'ADF 모델만 해당', 상재님 확인)
            # v4.8: 영문 대문자 뒤도 ('10Base-T/100Base-TX 3' → 627쪽 각주 3 '카테고리 5(이상)', 자체 50문항 QS43)
            # v4.13: 번호가 둘 이상 이어진 경우도 ('최대 19200 × 19200dpi(보간) 1 2' → 잉크젯 461쪽 각주 1 WIA 1200×1200, 2)
            # v4.13.3: 단위 소문자·위첨자 뒤도 ('204mm 1' → 잉크젯 460쪽 각주 1 'A4 크기 용지에 복사할 때',
            # '60 - 163 g/m2 1'(제곱은 뒤에서 ²로 바뀜) → 레이저 625쪽 각주 1 '105 g/m² 이상이면 페이스업 배지용지함', 상재님 11/25 점검)
            loose = [n for ln in value.splitlines()
                     if (m := re.search(r"(?:[가-힣)A-Za-z²]|g/m2)((?:\s\d{1,2}){1,3})$", ln.strip())) for n in m.group(1).split()]
            # v4.13.3: 위첨자 번호가 값 첫 줄 위에 따로 찍혀 한 줄로 남은 경우 ('값: 1⏎4.5cm(1.8인치) TFT 컬러 LCD'
            # → 잉크젯 459쪽 각주 1 '대각선 방향으로 측정'). 각주 정의가 있을 때만 번호로 보고 값에서 그 줄을 뺀다.
            bare = [ln.strip() for ln in value.splitlines() if re.fullmatch(r"\d{1,2}", ln.strip())]
            bare = [n for n in bare if any(d["num"] == int(n) and d["subsection"] == row["subsection"]
                                           and d["page"] >= min(row["pages"]) for d in footdefs)]
            if bare and len(value.splitlines()) > len(bare):
                value = "\n".join(ln for ln in value.splitlines() if ln.strip() not in bare)
                loose += bare
            # 항목명의 '장치명 + 번호 + (모델 목록)'('다용도 용지함 2 (DCP-T830DW/…)', 'ADF 길이 1 (…)')도 같은 조건으로 (v4.7)
            for part in [label_clean, *sub_parts]:
                loose += [m.group(1) for m in re.finditer(r"[가-힣A-Za-z]\s(\d{1,2})\s\(", part)]
            for n_txt in loose:
                n = int(n_txt)
                if n not in marks and any(d["num"] == n and d["subsection"] == row["subsection"]
                                          and d["page"] >= min(row["pages"]) for d in footdefs):
                    marks = sorted(set(marks) | {n})
            notes = []
            for n in marks:
                cands = [d for d in footdefs if d["num"] == n and d["subsection"] == row["subsection"]
                         and d["page"] >= min(row["pages"])]
                if cands:
                    notes.append(cands[0])
            value_page = g["lines"][0][0] if g["lines"] else min(g["pages"])
            span = sorted(g["pages"] | {pg for pg, _ in g["lines"]})
            body = f"항목: {label_clean}" + (f" / {sub}" if sub else "") + f"\n값: {value}"
            for d in notes:
                body += f"\n각주 {d['num']}: {d['text']}"
            confidence = "low" if ("*" in value or len(notes) < len(marks)) else "high"
            path = crumb + (f" > {row['subsection']}" if row["subsection"] else "")
            out.append({
                "pdf_page": value_page,
                "page_span": [span[0], span[-1]] if len(span) > 1 else None,
                "applicable_models": models,
                "applicability_basis": ("spec_row_group" if (g["models"] or label_models)
                                        else "spec_capability_rule" if base != targets else "spec_table"),
                "label_confidence": confidence,
                "title": f"{row['subsection'] or '사양'} > {label_clean}" + (f" > {sub}" if sub else ""),
                "section_path": path,
                "content_type": "spec_row",
                "footnote_ids": [d["num"] for d in notes],
                "footnote_pages": sorted({d["page"] for d in notes}),
                "unresolved_footnotes": [n for n in marks if n not in {d["num"] for d in notes}],
                "not_applicable_models": not_listed,
                "text": header(doc_id, path, models) + "\n" + body,
                "quote_text": body,
                "table_ids": [f"{doc_id}#spec:{row['subsection'] or '사양'}"],
                "_wired": bool(row.get("free_list") and re.search(r"Ethernet|이더넷|\(유선\)", row["label"])),
            })
    # v4.8: 표가 아닌 목록의 유선 항목(Ethernet, 네트워크 보안(유선))은 같은 설명서 '인터페이스 사양 > LAN' 행의
    # 적용 범위를 따른다 (레이저: HL-L2464DW는 유선 LAN 미지원).
    lan = next((c for c in out if c["title"].endswith("> LAN") and c["title"].startswith("인터페이스")), None)
    for c in out:
        if c.pop("_wired") and lan:
            c["applicable_models"] = list(lan["applicable_models"])
            c["not_applicable_models"] = list(lan["not_applicable_models"])
            c["applicability_basis"] = "spec_row_group"
            c["text"] = header(doc_id, c["section_path"], c["applicable_models"]) + "\n" + c["quote_text"]
    return out


# ── 문서 전체 ─────────────────────────────────────────────────

def resolve_cross_page_footnotes(pdf, chunks: list[dict]) -> None:
    """표 칸 각주 번호의 정의가 다른 쪽에 있는 경우 (v5 전수 검수). page_text는 같은 쪽 정의만 보므로
    '(※1)'로 남았다: 레이저 609쪽 기능 표 '[MAC 주소] (※1)'의 정의는 표가 시작한 608쪽, 415쪽 '이미지 다운로드 및 인쇄 (※1)'은
    표가 끝나는 416쪽에 있다. 앞 쪽 → 뒤 쪽 → 두 쪽 앞 → 두 쪽 뒤 순서로 같은 번호 정의를 찾아 채운다."""
    cache: dict[int, dict[int, str]] = {}

    def defs_on(q: int) -> dict[int, str]:
        if q not in cache:
            if not 1 <= q <= len(pdf.pages):
                cache[q] = {}
            else:
                page = pdf.pages[q - 1]
                boxes = [t.bbox for t in page.find_tables()]
                cache[q] = footnote_defs(page, boxes)
        return cache[q]

    for c in chunks:
        if "(※" not in c["text"]:
            continue
        for n in sorted({int(x) for x in re.findall(r"\(※(\d+)\)", c["text"])}):
            p = c["pdf_page"]
            hit = next(((q, defs_on(q)[n]) for q in (p - 1, p + 1, p - 2, p + 2) if n in defs_on(q)), None)
            if hit:
                q, text = hit
                for key in ("text", "quote_text"):
                    c[key] = c[key].replace(f"(※{n})", f"(※ {text})")
                c["footnote_pages"] = sorted(set(c.get("footnote_pages") or []) | {q})


def build_document(doc_id: str, src: dict, report: Counter) -> list[dict]:
    chunks: list[dict] = []
    ancestors: dict[str, list[str]] = {}
    section = None
    spec_pages: list[int] = []
    spec_crumbs: dict[int, str] = {}
    section_no = 0
    adf_models: list[str] = []
    with pdfplumber.open(RAW_DIR / src["file_name"]) as pdf:
        carry: dict = {}
        for p, page in enumerate(pdf.pages, start=1):
            head = parse_page(page_text(page, carry, p))
            if head.breadcrumb:
                models, basis = resolve_models(doc_id, head.breadcrumb, head.title, head.related_raw, ancestors)
                if head.related_raw is not None:
                    ancestors[head.breadcrumb] = models
                    if "자동 문서 공급장치(ADF)에 문서를 넣" in (head.title or ""):
                        adf_models = models
                section_no += 1
                section = {"crumb": head.breadcrumb, "title": head.title, "models": models,
                           "basis": basis, "related_raw": head.related_raw,
                           "parent_id": f"{doc_id}#sec{section_no:04d}", "block": None}
            if section is None:
                report["skip_before_first_section"] += 1
                continue
            chap = chapter_of(section["crumb"])
            if chap in SKIP_CHAPTERS:
                report["skip_toc_pages"] += 1
                continue
            if not section["models"]:
                report["skip_out_of_scope_pages"] += 1
                continue
            if chap == "부록" and section["crumb"].endswith("사양"):
                spec_pages.append(p)
                spec_crumbs[p] = section["crumb"]
                continue
            # 절 안의 모델별 블록 (v4): 블록 머리(모델 목록만 있는 줄) 아래는 그 모델들만의 내용
            blocks, section["block"] = split_model_blocks(head.body_lines, section["block"])
            for block_models, lines in blocks:
                if block_models is None:
                    models, basis = section["models"], section["basis"]
                else:
                    models = [m for m in section["models"] if m in block_models]
                    basis = "inline_model_block"
                    if not models:
                        report["skip_out_of_scope_blocks"] += 1  # 범위 밖 형제 모델만의 블록
                        continue
                # 표 행 첫 칸의 괄호 모델 목록 (v4.3): 그 행은 그 모델들만의 내용
                for row_ms, sub in split_row_models(lines):
                    piece_models, piece_basis, piece_not = models, basis, []
                    if row_ms is not None:
                        piece_models = [m for m in models if m in row_ms]
                        # 표 첫 칸 모델 목록에 없는 같은 절의 대상 모델 → 이 행(장치·메뉴)이 없음 (v4.7)
                        # 예: p61 '다용도 용지함 (DCP-T830DW/…)' 행 → DCP-T530DW·DCP-T730DW에는 다용도 용지함 없음
                        # 메뉴 경로 표('■ 레벨 1: [Paper Type] (T530/…)', '■ 옵션: …')는 제외: 다른 모델은 같은 설정이
                        # 다른 메뉴 위치에 있을 수 있어(T830의 용지 종류는 [Tray Setting] 아래) '없음'이 틀린 답이 된다
                        first = without_menu(sub[0].strip()) if sub else ""
                        if not re.match(r"■\s*(레벨|옵션)", first):
                            piece_not = [m for m in models if m not in row_ms]
                        piece_basis = "table_row_models"
                        if not piece_models:
                            report["skip_out_of_scope_rows"] += 1  # 범위 밖 형제 모델만의 행
                            continue
                    for piece in split_body(sub):
                        if is_navigation(piece):
                            report["skip_navigation_pieces"] += 1  # 링크 목록뿐인 조각 (v3.1)
                            continue
                        chunks.append({
                            "pdf_page": p, "page_span": None, "printed_page": head.printed_page,
                            "applicable_models": piece_models,
                            "not_applicable_models": piece_not,
                            "applicability_basis": piece_basis,
                            "label_confidence": "high" if piece_basis in (
                                "section_model_list", "inline_model_block", "table_row_models") else "medium",
                            "related_models_raw": section["related_raw"],
                            "title": section["title"], "section_path": section["crumb"],
                            "parent_id": section["parent_id"],
                            "content_type": "text", "footnote_ids": [], "footnote_pages": [],
                            "text": header(doc_id, section["crumb"], piece_models) + "\n\n" + piece,
                            "quote_text": piece,
                            "table_ids": sorted({f"{doc_id}#{carry['line_table'][ln]}"
                                                 for ln in piece.splitlines() if ln in carry.get("line_table", {})}),
                        })
        resolve_cross_page_footnotes(pdf, chunks)
        if spec_pages:
            notes: list[dict] = []
            rows, footdefs = spec_rows(pdf, spec_pages, spec_crumbs, notes)
            for c in spec_note_chunks(doc_id, notes) + spec_chunks(doc_id, rows, footdefs, adf_models):
                c["printed_page"] = c["pdf_page"] - (spec_pages[0] - _printed_offset(pdf, spec_pages[0]))
                c["related_models_raw"] = None
                chunks.append(c)

    # chunk_id: 페이지 안 순서대로 번호. 같은 입력이면 항상 같은 번호.
    # 사양 안내 청크(v5)는 그 쪽 사양 행 뒤에 둔다 → 기존 사양 행 chunk_id가 밀리지 않는다
    chunks.sort(key=lambda c: (c["pdf_page"], 2 if c.get("_note") else c["content_type"] != "text"))
    per_page: Counter = Counter()
    final = []
    for c in chunks:
        per_page[c["pdf_page"]] += 1
        final.append({
            "chunk_id": f"{doc_id}#p{c['pdf_page']:03d}#{per_page[c['pdf_page']]:02d}",
            "document_id": doc_id,
            "pdf_page": c["pdf_page"],
            "applicable_models": c["applicable_models"],
            "text": normalize_for_search(c["text"]),
            "title": c["title"],
            "document_type": "manual",
            "source_url": f"{src['source_url']}#page={c['pdf_page']}",
            "version": f"{DATASET_VERSION}+{CHUNKER_VERSION}",
            "collected_at": src["collected_at"],
            # ── 선택 필드 ──
            "file_sha256": src["sha256"],
            "quote_text": normalize_for_search(c["quote_text"]),  # 머리말 없는 원문 (인용·화면 표시용, v4.1)
            "table_ids": c["table_ids"],
            "printed_page": c["printed_page"],
            "page_span": c["page_span"],
            "section_path": c["section_path"],
            "parent_id": c.get("parent_id"),
            "content_type": c["content_type"],
            "applicability_basis": c["applicability_basis"],
            "label_confidence": c["label_confidence"],
            "related_models_raw": c["related_models_raw"],
            "footnote_ids": c["footnote_ids"],
            "footnote_pages": c["footnote_pages"],
            "unresolved_footnotes": c.get("unresolved_footnotes", []),
            # 설명서 적용 모델 목록에서 빠진 대상 모델 → '해당 없음·미지원' 근거 후보 (v4.7). 검색·인용 사용은 B 쪽에서
            "not_applicable_models": c.get("not_applicable_models", []),
            # 본문에 따로 적힌 적용 모델 (v2): 절 안에서 모델별로 내용이 갈리는 표시. 생성 단계 참고용
            "mentioned_models": _mentioned(c),
        })
    link_neighbors(final)
    return final


def build_qsg(doc_id: str, src: dict) -> list[dict]:
    """빠른 설정 가이드 → 단계별 청크 (v4.8, ingest/qsg.py). 설명서와 같은 필드를 채운다."""
    with pdfplumber.open(RAW_DIR / src["file_name"]) as pdf:
        pieces = qsg_chunks(doc_id, pdf)
    final, per_page = [], Counter()
    for c in pieces:
        per_page[c["pdf_page"]] += 1
        quote = c["title"] + ("\n" + c["body"] if c["body"] else "")
        text = f"[{QSG_LABEL[doc_id]}] {c['title']}\n적용 모델: {', '.join(c['models'])}\n{quote}"
        final.append({
            "chunk_id": f"{doc_id}#p{c['pdf_page']:03d}#{per_page[c['pdf_page']]:02d}",
            "document_id": doc_id,
            "pdf_page": c["pdf_page"],
            "applicable_models": c["models"],
            "text": normalize_for_search(text),
            "title": c["title"],
            "document_type": "quick_setup_guide",
            "source_url": f"{src['source_url']}#page={c['pdf_page']}",
            "version": f"{DATASET_VERSION}+{CHUNKER_VERSION}",
            "collected_at": src["collected_at"],
            "file_sha256": src["sha256"],
            "quote_text": normalize_for_search(quote),
            "table_ids": [],
            "printed_page": c["pdf_page"],
            "page_span": None,
            "section_path": f"빠른 설정 가이드 > {c['title']}",
            "parent_id": f"{doc_id}#step-{c['title'].split('.')[0] if '.' in c['title'][:3] else '0'}",
            "content_type": "text",
            # 모델별 상자(제목 ' — 모델')면 qsg_model_box, 단계 제목·본문 첫머리로 좁혔으면 qsg_step_title
            "applicability_basis": ("qsg_model_box" if " — " in c["title"] else
                                    "qsg_step_title" if len(c["models"]) < len(QSG_TARGETS[doc_id]) else "qsg_document"),
            "label_confidence": "medium",
            "related_models_raw": None,
            "footnote_ids": [],
            "footnote_pages": [],
            "unresolved_footnotes": [],
            # 단계 전체가 일부 모델 전용(전화선·펌웨어 알림)이면 나머지 대상 모델은 '해당 없음' 근거.
            # 모델별 상자는 다른 모델에 자기 상자가 있으므로 표시하지 않는다.
            "not_applicable_models": ([m for m in QSG_TARGETS[doc_id] if m not in c["models"]]
                                      if " — " not in c["title"] else []),
            "mentioned_models": _mentioned({"text": text, "applicable_models": c["models"]}),
        })
    link_neighbors(final)
    return final


def link_neighbors(chunks: list[dict]) -> None:
    """같은 절의 본문 청크를 페이지 순서로 잇는다 (v3.1).
    절차가 다음 페이지로 넘어갈 때 B가 이웃 청크를 함께 읽되, 인용 페이지는 각 청크의 pdf_page를 쓰도록."""
    by_section: dict[tuple, list[dict]] = defaultdict(list)
    for c in chunks:
        c["prev_chunk_id"] = c["next_chunk_id"] = None
        if c["content_type"] == "text":
            # 같은 절이라도 모델 블록이 다르면 잇지 않는다 (다른 모델 조건이 섞이지 않게, v4)
            by_section[(c["parent_id"], tuple(c["applicable_models"]))].append(c)
    for seq in by_section.values():
        for a, b in zip(seq, seq[1:]):
            a["next_chunk_id"], b["prev_chunk_id"] = b["chunk_id"], a["chunk_id"]


def _mentioned(c: dict) -> list[str]:
    body = c["text"].split("\n", 2)[-1]  # 머리말 두 줄(경로·적용 모델) 제외
    found = set(MODEL_RE.findall(body))
    return [m for m in c["applicable_models"] if m in found]


def _printed_offset(pdf, p: int) -> int:
    lines = [ln.strip() for ln in (pdf.pages[p - 1].extract_text() or "").splitlines() if ln.strip()]
    return int(lines[-1]) if lines and lines[-1].isdigit() else p


def validate(chunks: list[dict]) -> list[str]:
    errors = []
    ids = [c["chunk_id"] for c in chunks]
    if len(ids) != len(set(ids)):
        errors.append("chunk_id 중복")
    for c in chunks:
        if not c["text"].strip():
            errors.append(f"{c['chunk_id']} 빈 text")
        if not c["applicable_models"] or not set(c["applicable_models"]) <= set({**TARGETS, **QSG_TARGETS}[c["document_id"]]):
            errors.append(f"{c['chunk_id']} applicable_models 이상: {c['applicable_models']}")
    return errors


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sources = load_sources()
    report: Counter = Counter()
    chunks: list[dict] = []
    for doc_id in TARGETS:
        chunks += build_document(doc_id, sources[doc_id], report)
    for doc_id in QSG_TARGETS:
        chunks += build_qsg(doc_id, sources[doc_id])
    errors = validate(chunks)
    # 검색용 말 (v5.2, ingest/search_terms.py): 임베딩·BM25만 읽는 칸. 본문·인용 글(text, quote_text)은 그대로
    for c in chunks:
        terms = search_terms_for(c["text"])
        if terms:
            c["search_text"] = ", ".join(terms)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / "chunks.jsonl"
    with out.open("w", encoding="utf-8", newline="\n") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()

    by_doc = Counter(c["document_id"] for c in chunks)
    by_type = Counter(c["content_type"] for c in chunks)
    by_basis = Counter(c["applicability_basis"] for c in chunks)
    by_conf = Counter(c["label_confidence"] for c in chunks)
    per_model = defaultdict(int)
    for c in chunks:
        for m in c["applicable_models"]:
            per_model[m] += 1
    lens = sorted(len(c["text"]) for c in chunks)
    summary = {
        "chunks": len(chunks), "by_document": by_doc, "by_content_type": by_type,
        "by_applicability_basis": by_basis, "by_label_confidence": by_conf,
        "chunks_per_model": dict(per_model), "skipped_pages": dict(report),
        "text_chars_p50_p95_max": [lens[len(lens) // 2], lens[int(len(lens) * 0.95)], lens[-1]],
        "sha256": digest, "version": f"{DATASET_VERSION}+{CHUNKER_VERSION}", "errors": errors,
        "search_terms_sha256": terms_sha256(), "chunks_with_search_text": sum(1 for c in chunks if c.get("search_text")),
    }
    (OUT_DIR / "build_report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

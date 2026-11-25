"""청킹 v1의 순수 함수 모음 (#10). PDF 입출력은 scripts/build_chunks.py가 맡는다.

라벨 규칙(docs/structure_survey.md 6절):
1. 절의 '관련 모델:' 줄 ∩ 대상 5종                       → section_model_list
2. 줄이 없으면 가장 가까운 상위 절의 '관련 모델:' 줄       → ancestor_model_list
3. 그것도 없으면 장 기본값(팩스=MFC, 레이저 복사·스캔=HL 제외) → chapter_default
4. 사양표 행은 값 칸의 모델 그룹 ∩ 위 결과                  → spec_row_group
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

TARGETS: dict[str, list[str]] = {
    "MAN-INKJET-CVT830": ["DCP-T530DW", "DCP-T730DW", "DCP-T830DW", "DCP-T835DW", "MFC-T930DW"],
    "MAN-LASER-CVL2508": ["HL-L2464DW", "DCP-L2605DW", "DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"],
}
DOC_LABEL = {"MAN-INKJET-CVT830": "잉크젯 설명서", "MAN-LASER-CVL2508": "흑백 레이저 설명서"}
# v4.6: 대상 모델은 모두 스캐너·복사가 있다. HL-L2464DW도 제어판(레이저 p18~19)이 DCP-L2605DW·DCP-L2640DW와
# 같고(복사 모드·스캔 버튼·신분증 복사), 스캔 장의 '관련 모델' 줄 없는 절(= 공통)이 23쪽이다.
# 이전 가정('HL은 프린터 전용')으로 레이저 청크 69개에서 HL이 빠져 있었다.
PRINTER_ONLY: set[str] = set()
# ADF가 있는 모델: 'ADF에 문서를 넣' 절의 관련 모델 (잉크젯 p64, 레이저 p52). ADF 절·항목은 이 모델만.
ADF_MODELS = {
    "MAN-INKJET-CVT830": ["DCP-T730DW", "DCP-T830DW", "DCP-T835DW", "MFC-T930DW"],
    "MAN-LASER-CVL2508": ["DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"],
}

MODEL_RE = re.compile(r"(?:DCP|MFC|HL)-[LT]\d{3,4}[A-Z]*")
SKIP_CHAPTERS = {"목차"}

# 청크 크기(글자 수). text-embedding-3-small 한도보다 훨씬 작게 잡아 근거 위치를 좁힌다.
TARGET_CHARS = 900
MAX_CHARS = 1400


# ── 페이지 머리말 ──────────────────────────────────────────────

@dataclass
class PageHead:
    breadcrumb: str | None  # "Home > 장 > … > 제목"
    title: str | None
    related_raw: list[str] | None  # '관련 모델:' 줄의 원문 모델 목록, 줄이 없으면 None
    body_lines: list[str] = field(default_factory=list)
    printed_page: int | None = None


def _last_seg(crumb: str) -> str:
    return crumb.split(" > ")[-1].strip()


def parse_page(text: str) -> PageHead:
    """페이지 글자에서 절 경로·제목·관련 모델·본문·인쇄 쪽번호를 나눈다."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    printed = None
    if lines and lines[-1].isdigit():
        printed = int(lines.pop())
    if not lines or not lines[0].startswith("Home >"):
        return PageHead(None, None, None, lines, printed)

    # 긴 경로는 다음 줄로 넘어간다. 다음 줄이 제목(=경로의 마지막 조각)과 맞을 때까지 붙인다.
    crumb, i = lines[0], 1
    for _ in range(3):
        if i < len(lines) and _title_matches(_last_seg(crumb), lines[i]):
            break
        if i + 1 >= len(lines):
            break
        joined = None
        for sep in ("", " "):
            cand = crumb + sep + lines[i]
            if _title_matches(_last_seg(cand), lines[i + 1]):
                joined = cand
                break
        if joined is None:
            break
        crumb, i = joined, i + 1
    title = lines[i] if i < len(lines) else None
    rest = lines[i + 1:]

    related = None
    body: list[str] = []
    j = 0
    while j < len(rest):
        ln = rest[j]
        if related is None and ln.startswith("관련 모델"):
            buf = ln
            while buf.rstrip().endswith("/") and j + 1 < len(rest):
                j += 1
                buf += rest[j]
            related = MODEL_RE.findall(buf)
        else:
            body.append(ln)
        j += 1
    return PageHead(crumb, title, related, body, printed)


def _title_matches(last_seg: str, line: str) -> bool:
    return line == last_seg or (len(line) >= 6 and last_seg.startswith(line))


# ── 적용 모델 ─────────────────────────────────────────────────

def chapter_of(breadcrumb: str) -> str:
    parts = breadcrumb.split(" > ")
    return parts[1].strip() if len(parts) > 1 else ""


def chapter_default(doc_id: str, breadcrumb: str, title: str | None) -> list[str]:
    """'관련 모델:' 줄이 없는 절의 기본값. 장(chapter)과 절 제목의 기능 키워드로 정한다 (v2)."""
    targets = TARGETS[doc_id]
    mfc = [m for m in targets if m.startswith("MFC-")]
    scanners = [m for m in targets if m not in PRINTER_ONLY]
    chap = chapter_of(breadcrumb)
    text = f"{breadcrumb} {title or ''}"
    if chap == "팩스" or "팩스 기능이 있는 모델" in text:
        return mfc
    t = title or breadcrumb.split(" > ")[-1]
    # v4.6: 절 제목이 ADF를 다루면 ADF가 있는 모델만 (복사·스캔 장 안이어도 장 기본값보다 먼저)
    if "인쇄" not in t and re.search(r"ADF|자동 문서 공급", t):
        return list(ADF_MODELS.get(doc_id, scanners))
    if chap in {"복사", "스캔"}:
        return scanners
    # 다른 장에 있어도 제목이 인쇄 없이 스캔·복사·팩스만 다루면 그 기능이 있는 모델만 (v2)
    if "인쇄" not in t:
        if re.search(r"팩스|PC-FAX", t) and not re.search(r"스캔|복사", t):
            return mfc
        if re.search(r"스캔|복사", t):
            return scanners
    return list(targets)


def resolve_models(doc_id: str, breadcrumb: str, title: str | None,
                   related_raw: list[str] | None,
                   ancestors: dict[str, list[str]]) -> tuple[list[str], str]:
    """절의 적용 대상 모델과 근거(applicability_basis)."""
    targets = TARGETS[doc_id]
    if related_raw is not None:
        return [m for m in targets if m in related_raw], "section_model_list"
    parts = breadcrumb.split(" > ")
    for k in range(len(parts) - 1, 1, -1):
        key = " > ".join(parts[:k])
        if key in ancestors:
            return list(ancestors[key]), "ancestor_model_list"
    return chapter_default(doc_id, breadcrumb, title), "chapter_default"


# ── 본문 나누기 ───────────────────────────────────────────────

_BREAK_RE = re.compile(r"^(?:\d{1,2}\. |• |■ |중요$|참고$|관련 정보$|관련 내용:?$|>> )")


def split_body(lines: list[str], target: int = TARGET_CHARS, limit: int = MAX_CHARS) -> list[str]:
    """줄 목록을 target 글자 안팎의 조각으로 나눈다. 번호 절차·글머리·'중요/참고' 앞에서 끊는다."""
    pieces: list[str] = []
    cur: list[str] = []
    size = 0
    for ln in lines:
        boundary = bool(_BREAK_RE.match(ln))
        if cur and ((size >= target and boundary) or size + len(ln) > limit):
            pieces.append("\n".join(cur))
            cur, size = [], 0
        cur.append(ln)
        size += len(ln) + 1
    if cur:
        tail = "\n".join(cur)
        if pieces and len(tail) < 120 and len(pieces[-1]) + len(tail) <= limit:
            pieces[-1] += "\n" + tail  # 짧은 꼬리는 앞 조각에 붙인다
        else:
            pieces.append(tail)
    return pieces


# ── 절 안의 모델별 블록 (v4) ───────────────────────────────────
# 한 절 안에서 모델마다 절차가 다르면 설명서는 모델 목록만 있는 줄을 블록 머리로 쓴다.
#   >> DCP-T530DW/…/DCP-T735DW        ← 블록으로 가는 링크 (버림)
#   DCP-T530DW/…/DCP-T735DW           ← 블록 머리
#   1. …                              ← 이 모델들만의 절차
# 괄호로 감싼 모델 줄 '(DCP-T530DW/…)'은 그림 설명이나 한 문단짜리 조건이라 블록 머리가 아니다
# (뒤따르는 공통 절차까지 그 모델로 좁히면 다른 모델이 절차를 잃는다).
_MODEL_ONLY = re.compile(r"^(?:(?:DCP|MFC|HL)-[LT]\d{3,4}[A-Z]*\s*/?\s*)+$")
_BLOCK_NAV = re.compile(r"^>>\s*\(?(?:DCP|MFC|HL)-[LT]\d{3,4}")


def split_model_blocks(lines: list[str], current: list[str] | None = None
                       ) -> tuple[list[tuple[list[str] | None, list[str]]], list[str] | None]:
    """본문 줄을 (블록 모델, 줄들)로 나눈다. 모델이 None이면 절 공통 내용.
    current: 앞 페이지에서 이어지는 블록의 모델 (페이지가 바뀌어도 블록은 이어진다).
    반환: (블록 목록, 마지막 블록의 모델)."""
    out: list[tuple[list[str] | None, list[str]]] = []
    models = current
    buf: list[str] = []
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        if _BLOCK_NAV.match(ln):
            i += 1
            while ln.endswith("/") and i < len(lines) and _MODEL_ONLY.match(lines[i].strip()):
                ln = lines[i].strip()
                i += 1
            continue
        if _MODEL_ONLY.match(ln):
            head = ln
            while head.endswith("/") and i + 1 < len(lines) and _MODEL_ONLY.match(lines[i + 1].strip()):
                i += 1
                head += lines[i].strip()
            if buf:
                out.append((models, buf))
            models, buf = MODEL_RE.findall(head), [head]
            i += 1
            continue
        buf.append(lines[i])
        i += 1
    if buf:
        out.append((models, buf))
    return out, models


# ── 표 행의 모델 (v4.3) ───────────────────────────────────────
# 표 첫 칸에 괄호 모델 목록이 있으면 그 행은 그 모델들만의 내용이다.
#   ■ 다용도 용지함 (DCP-T830DW/ DCP-T835DW/ MFC-T930DW/ MFC-T935DW) / 용지 크기: … / 매수: 80
# 다른 칸(용지 크기 칸의 '• DCP-T530DW/… A4, …')이나 각주 '(※ MFC-T930DW만 해당)'은 행 전체의 범위가 아니다.
_ROW_FIRST_MODELS = re.compile(r"\((?!※)([^()]*?(?:DCP|MFC|HL)-[LT]\d{3,4}[^()]*)\)")


def without_menu(line: str) -> str:
    """'■ 상위 메뉴: … / 레벨 1: …' → '■ 레벨 1: …'. 상위 메뉴(v4.13)는 행의 칸이 아니라 표 위 제목이다.
    행 첫 칸으로 판단하는 규칙(행 모델 목록, 메뉴 표 예외)은 이 칸을 건너뛰어야 한다 (v4.13.1 — v4.13에서
    '[Tray Setting (용지함설정)] (DCP-T830DW/DCP-T835DW)' 같은 행 28개가 모델 범위를 잃었던 회귀).
    상위 메뉴 이름에도 ' / '가 들어갈 수 있어('복사 / 스캔 옵션') 첫 '레벨 N:' 칸 앞까지를 상위 메뉴로 본다."""
    m = re.match(r"■ 상위 메뉴: .*? / (?=레벨 \d+: )", line)
    return ROW_MARK + line[m.end():] if m else line


def row_models(line: str) -> list[str] | None:
    """'■ …' 표 행의 첫 칸 괄호 모델 목록. 없으면 None."""
    if not line.startswith(ROW_MARK):
        return None
    line = without_menu(line)
    first = line[len(ROW_MARK):].split(" / ", 1)[0]
    if ": " in first:
        first = first.split(": ", 1)[1]
    m = _ROW_FIRST_MODELS.search(first)
    if not m:
        return None
    rest = MODEL_RE.sub("", m.group(1)).replace("/", "").replace(",", "").strip()
    return MODEL_RE.findall(m.group(1)) if not rest else None  # 괄호 안이 모델 목록뿐일 때만


def split_row_models(lines: list[str]) -> list[tuple[list[str] | None, list[str]]]:
    """줄들을 (행 모델, 줄들)로 나눈다. 모델이 있는 표 행이 연달아 나오면 같은 모델끼리 묶는다.
    모델이 None인 묶음은 원래 범위(절·블록 모델) 그대로."""
    out: list[tuple[list[str] | None, list[str]]] = []
    for ln in lines:
        models = row_models(ln.strip())
        if out and out[-1][0] == models:
            out[-1][1].append(ln)
        else:
            out.append((models, [ln]))
    return out


_NAV_LINE = re.compile(r"^(?:• .+|관련 정보|관련 내용:?|KOR|버전 \d+)$")


def is_navigation(piece: str) -> bool:
    """하위 절 링크 목록·'관련 정보' 링크만 있는 조각 (v3.1). 내용이 없어 검색 잡음만 되므로 버린다."""
    lines = [ln.strip() for ln in piece.splitlines() if ln.strip()]
    return bool(lines) and all(_NAV_LINE.match(ln) for ln in lines) and sum(map(len, lines)) < 600


# ── 사양표 ────────────────────────────────────────────────────

_GROUP_RE = re.compile(r"^•\s*\(?((?:(?:DCP|MFC|HL)-[LT]\d{3,4}[A-Z]*/?\s*)+)\)?\s*(.*)$")
# 각주 번호는 한두 자리 숫자가 공백으로 떨어져 있다 ('4 5'). '2022' 같은 연도는 각주가 아님 (v2).
_FOOTMARK_RE = re.compile(r"(?<=[^\s\d/(-])\s(\d{1,2}(?:\s\d{1,2})*)(?=:|$)")


_VALUE_MARK_RE = re.compile(r"(\S+)\s(\d{1,2}(?:\s\d{1,2})*)(:|$)")
_NOT_MARK_BEFORE = {"WINDOWS", "SERVER", "MACOS", "MAC", "OS", "IOS", "ANDROID", "GROUP", "ITU-T",
                    "VER.", "VERSION", "EDITION", "X"}


def footnote_marks(s: str, in_label: bool = True) -> list[int]:
    """꼬리 각주 번호. 항목명('인쇄 2', '소비 전력 2')은 끝 숫자를 모두 각주로 본다.

    값 칸(in_label=False)은 값 자체의 숫자('ITU-T 그룹 3', '최대 6', 'Windows 10')와 헷갈리므로
    '복사 3: …'처럼 콜론 앞이거나 'LCD 1'처럼 영문 낱말 바로 뒤일 때만 각주로 본다 (v2)."""
    marks: list[int] = []
    for ln in s.splitlines():
        ln = ln.strip()
        if in_label:
            for m in _FOOTMARK_RE.finditer(ln):
                marks += [int(x) for x in m.group(1).split()]
            continue
        for m in _VALUE_MARK_RE.finditer(ln):
            before, nums, colon = m.group(1), m.group(2), m.group(3)
            latin = re.fullmatch(r"[A-Za-z][A-Za-z.\-]*", before) and before.upper() not in _NOT_MARK_BEFORE
            if colon or latin:
                marks += [int(x) for x in nums.split()]
    return sorted(set(marks))


def split_groups(value: str) -> list[tuple[list[str] | None, str]]:
    """값 칸을 (모델 그룹, 값 글자) 목록으로 나눈다. 그룹 표기가 없으면 [(None, 값)].

    '• (A/B/\\nC)' 처럼 그룹 목록이 여러 줄로 넘어가는 경우도 붙여 읽는다."""
    lines = [ln.strip() for ln in value.splitlines() if ln.strip()]
    groups: list[tuple[list[str] | None, list[str]]] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("•") and MODEL_RE.search(ln):
            buf = ln
            while (buf.rstrip().endswith("/") or buf.count("(") > buf.count(")")) and i + 1 < len(lines):
                i += 1
                buf += lines[i]
            models = MODEL_RE.findall(buf)
            rest = MODEL_RE.sub("", buf).lstrip("•").replace("/", "").replace("(", "").replace(")", "").strip()
            groups.append((models, [rest] if rest else []))
        elif groups:
            groups[-1][1].append(ln)
        else:
            groups.append((None, [ln]))
        i += 1
    if not groups:
        return [(None, "")]
    return [(g, "\n".join(v)) for g, v in groups]


_PAREN_HEAD = re.compile(r"^\((?:DCP|MFC|HL)-[LT]\d{3,4}")


def leading_paren_models(value: str) -> list[tuple[list[str] | None, str]]:
    """레이저식 '(A/B/\\nC)\\n값' 표기: 괄호 모델 목록 줄 아래가 그 모델들의 값 (v4.4).
    예: '(HL-L2464DW/DCP-L2605DW)\\nLpAm = 48 dB (A)\\n(DCP-L2640DW/…)\\nLpAm = 49 dB (A)'.
    이 표기가 아니면 빈 목록."""
    lines = [ln.strip() for ln in value.splitlines() if ln.strip()]
    if not lines or not _PAREN_HEAD.match(lines[0]):
        return []
    out: list[tuple[list[str] | None, str]] = []
    i = 0
    while i < len(lines):
        if not _PAREN_HEAD.match(lines[i]):
            return []  # 괄호 머리 없이 시작하는 값 → 이 표기가 아님
        head = lines[i]
        while ")" not in head and i + 1 < len(lines):
            i += 1
            head += lines[i]
        i += 1
        vals = []
        while i < len(lines) and not _PAREN_HEAD.match(lines[i]):
            vals.append(lines[i])
            i += 1
        if not vals:
            return []
        out.append((MODEL_RE.findall(head), "\n".join(vals)))
    return out


def trailing_paren_models(value: str) -> list[tuple[list[str] | None, str]]:
    """잉크젯식 '값 (A/B/\\nC)' 표기: 줄마다 값 뒤 괄호 안 모델 목록."""
    text = " ".join(ln.strip() for ln in value.splitlines())
    parts = re.findall(r"([^()]+?)\s*\(((?:(?:DCP|MFC|HL)-[LT]\d{3,4}[A-Z]*/?\s*)+)\)", text)
    if not parts:
        return [(None, value)]
    return [(MODEL_RE.findall(models), val.strip()) for val, models in parts]


# ── 본문 표 (v3) ──────────────────────────────────────────────
# extract_text()는 여러 열 표를 줄 단위로 섞는다 ("토너 카 토너 카트리지가 … 드럼 유니트 및").
# 열이 2개 이상인 표는 행마다 "머리글: 값"으로 펼친다.

_HANGUL = re.compile(r"[가-힣]")
ROW_MARK = "■ "


def _kiwi():
    from app.bm25 import _kiwi as k  # 같은 Kiwi 인스턴스 재사용
    return k()


def _space_at_wrap(left: str, right: str) -> bool:
    """줄이 바뀐 자리(한글|한글)에 띄어쓰기가 있었는지 Kiwi로 판단한다.
    바뀐 자리 앞뒤 어절만 넣어 보고, 정확히 그 자리에 공백을 넣으면 띄운다 ('꺼낸|다음' → 띄움, '카|트리지' → 붙임)."""
    lw, rw = left.split()[-1], right.split()[0]
    spaced = _kiwi().space(lw + rw, reset_whitespace=False)
    return spaced.startswith(lw + " ")


def join_cell(cell: str | None) -> str:
    """표 칸 안의 줄바꿈을 붙인다. 한글-한글 경계는 Kiwi로 띄어쓰기 여부를 정하고, 그 밖은 띄운다."""
    if not cell:
        return ""
    parts = [p.strip() for p in cell.splitlines() if p.strip()]
    out = ""
    for p in parts:
        if out and _HANGUL.match(out[-1]) and _HANGUL.match(p[0]):
            out += (" " if _space_at_wrap(out, p) else "") + p
        elif out:
            out += " " + p
        else:
            out = p
    return out


def is_header_row(row: list[str]) -> bool:
    cells = [c for c in row if c]
    return len(cells) >= 2 and all(len(c) <= 30 for c in cells)


def table_columns(rows: list[list[str | None]]) -> int:
    return max((sum(1 for c in r if c and c.strip()) for r in rows), default=0)


def drop_nested(tables: list) -> list:
    """다른 표 상자 안에 통째로 든 표는 뺀다 (v4.13). 사양표 칸 안 그림의 치수선을 pdfplumber가 작은 표로 읽어
    '항목: 182. / 값: 5 mm', '항목: 92 mm' 같은 청크가 잉크젯 5종 전체 적용으로 생겼다 (잉크젯 457~458쪽).
    바깥 표 칸 글자에 같은 숫자가 이미 들어 있다."""
    def inside(a, b):
        return a is not b and b.bbox[0] - 1 <= a.bbox[0] and b.bbox[1] - 1 <= a.bbox[1]             and a.bbox[2] <= b.bbox[2] + 1 and a.bbox[3] <= b.bbox[3] + 1
    return [t for t in tables if not any(inside(t, o) for o in tables)]


def fill_merged_down(table, raw: list[list[str | None]]) -> list[list[str | None]]:
    """세로 병합 칸의 글자를 그 칸이 덮는 아래 행에도 넣는다 (v4.13).

    pdfplumber는 병합 칸 글자를 첫 행에만 주고 아래 행 자리는 None으로 둔다. 그래서 오류 표의 '조치'나
    메뉴 표의 '설명'이 여러 행에 걸치면 첫 행에만 붙고 나머지 행에서 빠졌다 (render_table은 앞쪽 빈 칸만 물려받음).
    칸 상자 좌표로 '위 행에서 시작해 이 행까지 내려오는 칸'만 채운다. 같은 행 안의 가로 병합은 그대로 None."""
    rows = getattr(table, "rows", None)
    if not rows or len(rows) != len(raw):
        return raw
    ncol = max(len(r) for r in raw)
    centers = []
    for j in range(ncol):
        xs = sorted((c[0] + c[2]) / 2 for g in rows if j < len(g.cells) and (c := g.cells[j]))
        centers.append(xs[len(xs) // 2] if xs else None)
    cells = [(i, c, raw[i][j]) for i, g in enumerate(rows) for j, c in enumerate(g.cells) if c and raw[i][j]]
    out = [list(r) for r in raw]
    for i, g in enumerate(rows):
        y = (g.bbox[1] + g.bbox[3]) / 2
        for j in range(len(out[i])):
            if out[i][j] is not None or j >= len(g.cells) or g.cells[j] is not None or centers[j] is None:
                continue
            x = centers[j]
            above = [text for r, c, text in cells if r < i and c[0] < x < c[2] and c[1] < y < c[3]]
            if len(above) == 1:
                out[i][j] = above[0]
    return out


def first_row_spans_down(table) -> bool:
    """첫 행 칸이 둘째 행까지 내려가면 그 행은 머리글이 아니라 데이터다 (레이저 395쪽 'SMTP | Port | 587' 표)."""
    rows = getattr(table, "rows", None)
    if not rows or len(rows) < 2:
        return False
    # pdfplumber의 행 상자는 병합 칸까지 포함하므로, 그 행에서 가장 먼저 끝나는 칸을 행 높이로 본다
    cells = [c for c in rows[0].cells if c]
    bottom = min(c[3] for c in cells)
    return any(c[3] > bottom + 1 for c in cells)


def render_table(rows: list[list[str | None]], carry_header: list[str] | None = None,
                 carry_prev: list[str] | None = None,
                 allow_header: bool = True) -> tuple[list[str], list[str] | None, list[str] | None]:
    """표 행들을 '■ 머리글: 값 / 머리글: 값' 줄로 펼친다.

    - 첫 행이 짧은 낱말들이면 머리글. 없으면 앞 페이지에서 이어진 표의 머리글(carry_header, 열 수가 같을 때).
    - 앞쪽 빈 칸은 위 행 값을 물려받는다 (같은 오류 메시지의 원인이 여러 행, 설정 메뉴의 레벨 계층).
    - 앞 페이지에서 이어진 표면(carry_prev) 그 마지막 행의 값도 물려받는다 (오류 메시지 이름 등).
    반환: (줄 목록, 이 표의 머리글, 마지막 행)."""
    cells = [[join_cell(c) for c in r] for r in rows if any(c and c.strip() for c in r)]
    if not cells:
        return [], carry_header, carry_prev
    header = None
    prev: list[str] | None = None
    caption = None
    lone = [i for i, c in enumerate(cells[0]) if c]
    if (allow_header and len(cells) > 2 and lone == [0]
            and not is_header_row(cells[0]) and is_header_row(cells[1])):
        # 표 첫 행이 첫 열 제목 한 칸('드럼 유니트:')이고 둘째 행이 머리글 (레이저 631쪽, v4.13).
        # v4.13.2: 칸 하나가 첫 열에 있을 때만 제목이다. 첫 열이 비고 다른 열에만 글자가 있으면 그 열의 머리글
        # (레이저 358쪽 '| Brother 제품에 저장되는 최대 인증서 수' — 값 행 '… / 6'을 머리글로 잘못 읽던 회귀).
        caption, cells = cells[0][0], cells[1:]
    if (allow_header and len(cells) > 1 and len(lone) == 1 and lone[0] > 0 and len(cells[0][lone[0]]) <= 30
            and not is_header_row(cells[0])):
        header, cells = cells[0], cells[1:]  # 값 열에만 머리글이 있는 표: '항목 / 머리글: 값'
    elif allow_header and is_header_row(cells[0]):
        header, cells = cells[0], cells[1:]
        if carry_header == header:
            prev = carry_prev  # 머리글을 반복하며 다음 페이지로 이어진 같은 표
    elif carry_header and len(carry_header) == len(cells[0]):
        header = carry_header
        prev = carry_prev
    lines: list[str] = [caption] if caption else []
    for r in cells:
        r = list(r)
        if prev is not None and len(prev) == len(r):
            first = next((i for i, c in enumerate(r) if c), len(r))
            for i in range(min(first, len(r) - 1)):
                r[i] = prev[i]
        prev = r
        if header and len(header) == len(r):
            parts = [f"{h}: {v}" if h else v for h, v in zip(header, r) if v]
        else:
            parts = [v for v in r if v]
        if parts:
            lines.append(ROW_MARK + " / ".join(parts))
    return lines, header, prev


def normalize_for_search(text: str) -> str:
    """검색용 표기 정규화. 원문 의미는 바꾸지 않는다."""
    text = re.sub(r"g/m2\b", "g/m²", text)
    text = re.sub(r"(?<![A-Za-z0-9])uu (?=[가-힣])", "→ ", text)  # 'uu 관련 정보' = PDF 화살표 기호 (v3)
    return text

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
PRINTER_ONLY = {"HL-L2464DW"}  # 스캐너·복사·팩스가 없는 대상 모델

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
    targets = TARGETS[doc_id]
    chap = chapter_of(breadcrumb)
    text = f"{breadcrumb} {title or ''}"
    if chap == "팩스" or "팩스 기능이 있는 모델" in text:
        return [m for m in targets if m.startswith("MFC-")]
    if chap in {"복사", "스캔"}:
        return [m for m in targets if m not in PRINTER_ONLY]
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

_BREAK_RE = re.compile(r"^(?:\d{1,2}\. |• |중요$|참고$|관련 정보$|관련 내용:?$|>> )")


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


# ── 사양표 ────────────────────────────────────────────────────

_GROUP_RE = re.compile(r"^•\s*\(?((?:(?:DCP|MFC|HL)-[LT]\d{3,4}[A-Z]*/?\s*)+)\)?\s*(.*)$")
_FOOTMARK_RE = re.compile(r"(?<=[^\s\d/(-])\s((?:\d{1,2}\s?)+)(?=:|$)")


def footnote_marks(s: str) -> list[int]:
    """'인쇄 2', '복사 3: 약 16W', '전원 Off 4 5: 약 0.15W', 'LCD 1' 같은 꼬리 각주 번호."""
    marks: list[int] = []
    for ln in s.splitlines():
        for m in _FOOTMARK_RE.finditer(ln.strip()):
            marks += [int(x) for x in m.group(1).split()]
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


def trailing_paren_models(value: str) -> list[tuple[list[str] | None, str]]:
    """잉크젯식 '값 (A/B/\\nC)' 표기: 줄마다 값 뒤 괄호 안 모델 목록."""
    text = " ".join(ln.strip() for ln in value.splitlines())
    parts = re.findall(r"([^()]+?)\s*\(((?:(?:DCP|MFC|HL)-[LT]\d{3,4}[A-Z]*/?\s*)+)\)", text)
    if not parts:
        return [(None, value)]
    return [(MODEL_RE.findall(models), val.strip()) for val, models in parts]


def normalize_for_search(text: str) -> str:
    """검색용 표기 정규화. 원문 의미는 바꾸지 않는다."""
    text = re.sub(r"g/m2\b", "g/m²", text)
    return text

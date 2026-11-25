"""공식 제출 회차의 팀 PDF 검토(수기 판정)를 문항 순번별로 읽는다.

포털은 문항별 정답을 공개하지 않아서, 회차 폴더에 남긴 팀 검토 파일로 판정·PDF 대조·정답 쪽을 보여 준다.
- 질문답변원문 .txt (#39 형식): '질문 07' 블록 안의 '답변 판정:', '대조 위치:', 'PDF 대조:' 줄
- README.md (#30 형식): '#### 07 · 오거부' 제목과 '- 대조 위치 · …' 줄
"""
from __future__ import annotations

import re
from pathlib import Path

DOCS = {("잉크젯", "설명서"): "MAN-INKJET-CVT830", ("레이저", "설명서"): "MAN-LASER-CVL2508",
        ("잉크젯", "가이드"): "QSG-INKJET-CVT830", ("레이저", "가이드"): "QSG-LASER-CVL2480"}
PAGE = re.compile(r"(?:(잉크젯|레이저)\s*(설명서|가이드)\s*)?(\d+)(?:\s*[~∼-]\s*(\d+))?\s*쪽")
OK_WORDS = ("정확", "일치", "정상 거부", "거부 타당")
FAIL_WORDS = ("오거부", "오답", "거부 실패", "반대", "절차 오류", "경로 누락")


def kind(verdict: str) -> str:
    """판정 문구 → ok / part / fail (화면 색과 '틀린 것' 거르기에 쓴다)."""
    v = verdict.strip()
    if any(w in v for w in FAIL_WORDS):
        return "fail"
    if "부분" in v or "보완" in v or "부족" in v:
        return "part"
    if any(v.startswith(w) for w in OK_WORDS):
        return "ok"
    return "part"


def pages(text: str) -> list[dict]:
    """'잉크젯 설명서 459~460쪽' → [{document_id, pdf_page}, …] (중복 제거, 나온 순서)."""
    out, seen, doc = [], set(), None
    for m in PAGE.finditer(text or ""):
        if m.group(1):  # 문서 이름이 앞에 있으면 그 문서, 없으면 바로 앞에 나온 문서 ('47쪽은 …, 459~460쪽은 …')
            doc = DOCS[(m.group(1), m.group(2))]
        if doc is None:
            continue
        first, last = int(m.group(3)), int(m.group(4) or m.group(3))
        for p in range(first, min(last, first + 5) + 1):
            if (doc, p) not in seen:
                seen.add((doc, p))
                out.append({"document_id": doc, "pdf_page": p})
    return out


def _field(block: str, name: str) -> str:
    m = re.search(rf"^{name}\s*[:·]\s*(.+)$", block, re.M)
    return m.group(1).strip() if m else ""


def parse_txt(text: str) -> dict[int, dict]:
    out = {}
    parts = re.split(r"^질문 (\d{2})\s*$", text, flags=re.M)
    for num, block in zip(parts[1::2], parts[2::2]):
        verdict = _field(block, "답변 판정")
        if not verdict:
            continue
        where = _field(block, "대조 위치") or _field(block, "PDF 대조")
        cite = _field(block, "인용 근거 판정")
        k = kind(verdict)
        if k == "ok" and cite.startswith("부분"):  # 답은 맞지만 인용이 조건을 다 받치지 못함
            verdict, k = f"인용 부분 · {verdict}", "part"
        out[int(num)] = {"verdict": verdict, "kind": k, "note": _field(block, "PDF 대조"),
                         "cite_note": cite, "gold": pages(where)}
    return out


def parse_md(text: str) -> dict[int, dict]:
    out = {}
    parts = re.split(r"^#### (\d{2}) · (.+)$", text, flags=re.M)
    for num, verdict, block in zip(parts[1::3], parts[2::3], parts[3::3]):
        note = re.search(r"^- 서버 응답 요지 및 원문 대조 · (.+)$", block, re.M)
        where = re.search(r"^- 대조 위치 · (.+)$", block, re.M)
        out[int(num)] = {"verdict": verdict.strip(), "kind": kind(verdict), "note": note.group(1) if note else "",
                         "cite_note": "", "gold": pages(where.group(1) if where else "")}
    return out


def load(round_dir: Path) -> dict[int, dict]:
    """회차 폴더의 검토 파일들을 읽어 합친다. 없으면 빈 사전."""
    out: dict[int, dict] = {}
    for p in sorted(round_dir.glob("*.md")) + sorted(round_dir.glob("*.txt")):
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "답변 판정" in text:
            out.update(parse_txt(text))
        elif re.search(r"^#### \d{2} · ", text, re.M):
            out.update(parse_md(text))
    return out

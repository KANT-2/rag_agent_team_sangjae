"""두 설명서의 구조를 페이지 단위로 조사한다 (#7).

페이지마다 절 경로(Home > …), 절 제목, '관련 모델:' 목록, 본문 안 모델 그룹 표기,
인쇄 쪽번호, 각주 줄을 뽑아 data/derived/structure_survey.jsonl에 저장하고 요약을 출력한다.
결과 파일은 PDF에서 나온 정제 자료라 Git에 넣지 않는다 (data/는 .gitignore).

    python scripts/survey_structure.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT = ROOT / "data" / "derived" / "structure_survey.jsonl"

TARGETS = {
    "MAN-INKJET-CVT830": ["DCP-T530DW", "DCP-T730DW", "DCP-T830DW", "DCP-T835DW", "MFC-T930DW"],
    "MAN-LASER-CVL2508": ["HL-L2464DW", "DCP-L2605DW", "DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"],
}
MODEL_RE = re.compile(r"(?:DCP|MFC|HL)-[LT]\d{3,4}[A-Z]*")
FOOTNOTE_RE = re.compile(r"^(\d{1,2}) (?!mm|g|W|매|kg|%|°)\S")


def related_models(lines: list[str]) -> list[str] | None:
    """'관련 모델:' 줄(다음 줄로 이어지는 경우 포함)의 모델 목록. 없으면 None."""
    for i, line in enumerate(lines):
        if line.startswith("관련 모델"):
            text = line
            j = i
            while text.rstrip().endswith("/") and j + 1 < len(lines):
                j += 1
                text += lines[j]
            return MODEL_RE.findall(text)
    return None


def survey_page(doc_id: str, pdf_page: int, text: str) -> dict:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    breadcrumb = lines[0] if lines and lines[0].startswith("Home >") else None
    title = lines[1] if breadcrumb and len(lines) > 1 else None
    rel = related_models(lines)
    body = [ln for ln in lines if not ln.startswith("관련 모델")]
    # 본문 안 모델 그룹 표기: "(HL-L2464DW/DCP-L2605DW)" 또는 "• DCP-T530DW/..." 처럼 행·값을 모델로 가르는 곳
    inline_models = sorted({m for ln in body for m in MODEL_RE.findall(ln)})
    printed = lines[-1] if lines and lines[-1].isdigit() else None
    footnotes = [int(m.group(1)) for ln in lines[-12:] if (m := FOOTNOTE_RE.match(ln))]
    targets = TARGETS[doc_id]
    return {
        "document_id": doc_id,
        "pdf_page": pdf_page,
        "printed_page": int(printed) if printed else None,
        "breadcrumb": breadcrumb,
        "title": title,
        "is_section_start": breadcrumb is not None,
        "related_models_raw": rel,
        "related_targets": [m for m in targets if rel and m in rel] if rel is not None else None,
        "inline_models": inline_models,
        "inline_targets": [m for m in targets if m in inline_models],
        "footnote_numbers": footnotes,
        "is_spec": bool(breadcrumb and "부록 > 사양" in breadcrumb),
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for doc_id in TARGETS:
        with pdfplumber.open(RAW_DIR / f"{doc_id}.pdf") as pdf:
            last_crumb = None
            for i, page in enumerate(pdf.pages, start=1):
                row = survey_page(doc_id, i, page.extract_text() or "")
                if row["breadcrumb"]:
                    last_crumb = row["breadcrumb"]
                else:  # 절이 이어지는 페이지는 앞 절 경로를 물려받는다
                    row["breadcrumb_inherited"] = last_crumb
                    row["is_spec"] = bool(last_crumb and "부록 > 사양" in last_crumb)
                rows.append(row)
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    for doc_id, targets in TARGETS.items():
        rs = [r for r in rows if r["document_id"] == doc_id]
        starts = [r for r in rs if r["is_section_start"]]
        with_rel = [r for r in rs if r["related_models_raw"] is not None]
        excl = Counter()
        for r in with_rel:
            for m in targets:
                if m not in r["related_targets"]:
                    excl[m] += 1
        no_target = [r["pdf_page"] for r in with_rel if not r["related_targets"]]
        inline = [r for r in rs if r["inline_targets"]]
        spec = [r["pdf_page"] for r in rs if r["is_spec"]]
        fn = [r for r in rs if r["footnote_numbers"]]
        cont = [r for r in rs if not r["is_section_start"]]
        print(f"===== {doc_id} ({len(rs)}쪽)")
        print(f"절 시작 페이지 {len(starts)} · 이어지는 페이지 {len(cont)}")
        print(f"'관련 모델:' 줄이 있는 페이지 {len(with_rel)}")
        print(f"  대상 모델이 하나도 없는 절: {len(no_target)}  {no_target[:15]}")
        print("  대상 모델별 '빠진 절' 수: " + ", ".join(f"{m} {excl[m]}" for m in targets))
        print(f"본문에 대상 모델 그룹 표기가 있는 페이지 {len(inline)}  예: {[r['pdf_page'] for r in inline[:12]]}")
        print(f"사양 페이지 {spec[0] if spec else '-'}~{spec[-1] if spec else '-'} ({len(spec)}쪽)")
        print(f"각주 줄이 있는 페이지 {len(fn)}  예: {[r['pdf_page'] for r in fn[:12]]}")
        miss_printed = [r["pdf_page"] for r in rs if r["printed_page"] is None]
        offsets = Counter(r["pdf_page"] - r["printed_page"] for r in rs if r["printed_page"])
        print(f"인쇄 쪽번호 없음 {len(miss_printed)}쪽 · pdf_page−printed 차이 분포 {offsets.most_common(4)}")
    print(f"\n저장: {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

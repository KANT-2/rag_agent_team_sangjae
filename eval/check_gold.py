"""정답표(gold) 점검 — 문항을 만들거나 고칠 때마다 돌린다.

    python eval/check_gold.py eval/practice_gold.jsonl eval/holdout_gold.jsonl eval/dev_gold.jsonl
    python eval/check_gold.py eval/holdout_gold.jsonl --only H01 --out docs/gold_check.md

원본 PDF(data/raw, Git 밖)의 페이지 글자로 정답표를 원문과 대조한다. 우리 문항에서 실제로 난 실수
(H01·H09·P10·P18·P19: 같은 사실이 실린 다른 페이지를 정답표에서 빠뜨림)와 공개 DEV 교차 검증에서
본 함정(같은 항목의 조건별 다른 값, 모델별 다른 값)을 잡는 것이 목적이다.

점검 항목
- ERROR 정답 페이지에 key_facts의 값이 없다 → 페이지 번호(PDF 1-based)나 값이 틀렸을 수 있다.
- WARN  key_facts에 숫자·단위 값이 없다 ("용지함 용량") → Answer 채점 기준이 흐리다. 값까지 적기.
- WARN  같은 값이 질문 낱말과 함께 다른 페이지에도 있다 → 대체 근거 후보. 원문을 보고 정답표에 추가할지 정하기.
- INFO  정답 페이지에 같은 단위의 다른 값이 있다 → 조건(인쇄/복사, 작동/보관, 모델 그룹) 차이. 질문에 조건이 분명한지 보기.
- WARN  정답 페이지에 질문 모델이 없고 다른 대상 모델 목록만 있다 → 모델 적용 범위 확인.

자동 점검은 후보를 보여 줄 뿐이다. 추가·수정은 원문을 직접 보고 정한다.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.products import all_targets  # noqa: E402

RAW = ROOT / "data" / "raw"
CACHE = ROOT / "data" / "derived" / "pages.json"

UNITS = r"(?:dB\s*\(A\)|dB|B\s*\(A\)|kg|mm|cm|MB|GB|gsm|g/m²|g/m2|dpi|ppm|°C|%|W|매|장|페이지|위치|초|분|자|줄|개|비트|레벨)"
VALUE_RE = re.compile(r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(" + UNITS + r")")
MODEL_RE = re.compile(r"(?:DCP|MFC|HL)-[LT]\d{3,4}[A-Z]*")
NOUN_RE = re.compile(r"[가-힣A-Za-z]{2,}")
STOP = {"얼마", "얼마예요", "얼마입니까", "무엇", "무엇입니까", "어떻게", "있나요", "되나요", "해요", "하나요", "각각",
        "까지", "최대", "몇", "어떤", "궁금해요", "알려주세요", "방법", "제품", "모델", "가요", "나요", "입니까"}


def norm(s: str) -> str:
    return re.sub(r"\s+", "", s).replace("g/m2", "g/m²")


def load_pages() -> dict[str, list[str]]:
    """문서 ID → 페이지 글자 목록 (index 0 = PDF 1쪽). 한 번 뽑으면 data/derived/pages.json에 둔다 (Git 밖)."""
    if CACHE.exists():
        return json.loads(CACHE.read_text(encoding="utf-8"))
    import pdfplumber
    out = {}
    for pdf_path in sorted(RAW.glob("*.pdf")):
        with pdfplumber.open(pdf_path) as pdf:
            out[pdf_path.stem] = [p.extract_text() or "" for p in pdf.pages]
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def values_in(text: str) -> list[tuple[str, str]]:
    """'최대 150매, 80gsm' → [('150', '매'), ('80', 'gsm')]"""
    return [(n.replace(",", ""), re.sub(r"\s+", "", u)) for n, u in VALUE_RE.findall(text)]


# 사용자 말 → 설명서 말 (질문 낱말을 원문에서 찾을 때만 쓴다)
MANUAL_WORDS = {"비밀번호": "암호", "무게": "중량", "받는": "수신", "보내는": "송신", "와이파이": "Wi-Fi",
                "휴대폰": "모바일", "프린터": "제품", "종이": "용지", "전기": "전력"}


def question_terms(question: str) -> list[str]:
    """질문의 내용 낱말 (모델 코드·의문사 제외, 조사 일부 제거) + 설명서식 표현."""
    q = MODEL_RE.sub(" ", question)
    words = []
    for w in NOUN_RE.findall(q):
        w = re.sub(r"(은|는|이|가|을|를|에|의|에서|으로|로|와|과|도|만)$", "", w)
        if len(w) >= 2 and w not in STOP:
            words.append(w)
            for k, v in MANUAL_WORDS.items():
                if k in w:
                    words.append(v)
    return list(dict.fromkeys(words))


GENERIC = {"방법", "원인", "조치", "절차", "설명", "오류", "메시지", "확인", "설정", "사용", "경우", "모드", "기능",
           "용량", "일반", "지원", "가능", "변경", "권장", "제품", "표시", "해당", "선택"}


def fact_terms(fact: str) -> tuple[list[str], list[str]]:
    """key fact의 (강한 낱말, 내용 낱말). 강한 낱말 = 따옴표·대괄호 안 말, 영문·제품 코드처럼 흔하지 않은 말."""
    strong = re.findall(r"[\"'“‘]([^\"'”’]{2,30})[\"'”’]", fact) + re.findall(r"\[([^\]]{2,30})\]", fact)
    strong += [w for w in re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", fact) if w not in strong]
    strong += [m for m in MODEL_RE.findall(fact) if m not in strong]
    words = []
    for w in NOUN_RE.findall(fact):
        w = re.sub(r"(은|는|이|가|을|를|에|의|에서|으로|로|와|과|도|만|시)$", "", w)
        if len(w) >= 2 and w not in STOP and w not in GENERIC and w not in words:
            words.append(w)
    return list(dict.fromkeys(strong)), words


@dataclass
class Finding:
    level: str
    qid: str
    message: str
    detail: list[str] = field(default_factory=list)


def snippet(text: str, start: int, end: int, ctx: int = 50) -> str:
    return text[max(0, start - ctx):end + ctx].replace("\n", " ⏎ ")


def check_row(row: dict, pages: dict[str, list[str]], targets: set[str]) -> list[Finding]:
    qid, out = row["question_id"], []
    if row.get("type") != "answerable":
        return out
    facts = " ".join(row.get("key_facts") or [])
    vals = values_in(facts)
    terms = question_terms(row["question"])
    products = row.get("products") or MODEL_RE.findall(row["question"])
    gold = [g for g in row.get("gold", []) if g.get("role", "value") == "value"]
    gold_keys = {(g["document_id"], g["pdf_page"]) for g in gold}
    gold_text = {k: norm(pages.get(k[0], [""] * k[1])[k[1] - 1]) for k in gold_keys}

    # 0) 글자 사실 ("기본 암호는 제품 뒷면 'Pwd' 표시"): 정답 페이지에 있는지 + 다른 페이지에도 있는지
    for fact in row.get("key_facts") or []:
        if values_in(fact):
            continue
        strong, words = fact_terms(fact)
        broad = not strong and len(words) <= 2
        if broad:
            out.append(Finding("WARN", qid, f"key fact '{fact}'이 너무 넓어요 → 답의 값·조건까지 적기 "
                                            "(예: '용지함 용량' → '최대 150매 (80gsm 일반 용지)')"))
        need = strong or words
        if not need:
            continue

        def covers(flat: str) -> float:
            return sum(1 for w in need if norm(w) in flat) / len(need)

        best = max((covers(t) for t in gold_text.values()), default=0)
        if gold_text and best < 0.6:
            out.append(Finding("ERROR" if strong else "WARN", qid,
                               f"정답 페이지에서 key fact '{fact}'의 낱말을 찾기 어려워요 ({best:.0%}) → 페이지·사실 확인",
                               [f"찾은 낱말 기준: {need}"]))
        if broad:
            continue  # 넓은 사실로 찾으면 후보가 수십 곳이라 쓸모가 없다
        all_words = list(dict.fromkeys(strong + words))
        cands = []
        for d in ({d for d, _ in gold_keys} or set(pages)):
            for i, text in enumerate(pages.get(d, [])):
                if (d, i + 1) in gold_keys or not text or "목차" in text.splitlines()[0]:
                    continue
                flat = norm(text)
                if covers(flat) < (1.0 if strong else 0.8):
                    continue
                cover_all = sum(1 for w in all_words if norm(w) in flat) / len(all_words)
                near = [t for t in terms if norm(t) in flat]
                head = norm(text.splitlines()[0])  # 'Home > … > 절 제목' 경로
                in_head = sum(1 for t in terms + words if norm(t) in head)
                if cover_all >= 0.8 and len(near) >= max(1, len(terms) // 2):
                    cands.append((cover_all, in_head, len(near),
                                  f"{d} p{i + 1} — {text.splitlines()[0][:70]}"))
        if cands:
            cands.sort(key=lambda x: (-x[0], -x[1], -x[2]))
            out.append(Finding("WARN", qid, f"key fact '{fact}'과 같은 내용이 정답표에 없는 페이지에도 있어요 "
                                            "→ 대체 근거인지 원문 확인",
                               [c[3] for c in cands[:6]] + ([f"… 외 {len(cands) - 6}곳"] if len(cands) > 6 else [])))

    # 1) 정답 페이지에 값이 있는가 (페이지가 여러 개면 어느 하나에라도)
    for n, u in vals:
        token = norm(n + u)
        hit = [k for k in gold_keys if token in norm(pages.get(k[0], [""] * k[1])[k[1] - 1])]
        if not hit:
            out.append(Finding("ERROR", qid, f"정답 페이지 어디에도 key fact 값 '{n}{u}'이 없어요",
                               [f"정답 페이지: {sorted(p for _, p in gold_keys)}"]))

    # 2) 같은 값 + 질문 낱말이 있는 다른 페이지 = 대체 근거 후보
    #    '25°C에서 약 270 W'의 25°C처럼 측정 조건인 값은 빼고 본다
    docs = {d for d, _ in gold_keys} or set(pages)
    conditions = {(n, re.sub(r"\s+", "", u)) for n, u in re.findall(VALUE_RE.pattern + r"\s*에서", facts)}
    for n, u in vals:
        if (n, u) in conditions:
            continue
        token = norm(n + u)
        cands = []
        for d in docs:
            for i, text in enumerate(pages.get(d, [])):
                if (d, i + 1) in gold_keys:
                    continue
                flat = norm(text)
                pos = flat.find(token)
                if pos < 0:
                    continue
                window = flat[max(0, pos - 300):pos + 300]
                near = [t for t in terms if norm(t) in window]
                if near:
                    m = re.search(re.escape(n) + r"\s*" + re.escape(u), text)
                    cands.append(f"{d} p{i + 1} (가까운 질문 낱말: {', '.join(near[:4])}) — "
                                 + (snippet(text, m.start(), m.end()) if m else ""))
        if cands:
            out.append(Finding("WARN", qid, f"'{n}{u}'이 정답표에 없는 페이지에도 있어요 → 대체 근거인지 원문 확인",
                               cands[:6] + ([f"… 외 {len(cands) - 6}곳"] if len(cands) > 6 else [])))

    # 3) 정답 페이지의 같은 단위 다른 값 = 조건·모델 차이 후보
    for n, u in vals:
        for d, p in sorted(gold_keys):
            text = pages.get(d, [""] * p)[p - 1]
            others = []
            for m in VALUE_RE.finditer(text):
                n2, u2 = m.group(1).replace(",", ""), re.sub(r"\s+", "", m.group(2))
                if u2 == u and n2 != n:
                    others.append(f"{n2}{u2}: {snippet(text, m.start(), m.end(), 40)}")
            if others:
                out.append(Finding("INFO", qid, f"정답 페이지 {d} p{p}에 '{u}' 단위의 다른 값 {len(others)}개 → 질문 조건 확인",
                                   list(dict.fromkeys(others))[:5]))

    # 3-1) 정답 페이지 앞뒤 쪽이 같은 절의 이어짐인가 (첫 줄이 'Home >' 경로가 아니면 앞 쪽의 이어짐)
    #       P19: [스캔 불가] 행은 p443에서 시작해 조치가 p444로 넘어간다
    for d, p in sorted(gold_keys):
        doc = pages.get(d, [])
        nxt = p + 1
        while nxt <= len(doc) and (d, nxt) not in gold_keys and doc[nxt - 1] and \
                not doc[nxt - 1].lstrip().startswith("Home >"):
            out.append(Finding("INFO", qid, f"{d} p{nxt}는 정답 페이지 p{p}와 같은 절의 이어짐이에요 → 함께 넣을지 확인",
                               [doc[nxt - 1].splitlines()[0][:80]]))
            break
        if 1 < p <= len(doc) and doc[p - 1] and not doc[p - 1].lstrip().startswith("Home >") \
                and (d, p - 1) not in gold_keys:
            out.append(Finding("INFO", qid, f"정답 페이지 {d} p{p}는 앞 쪽 p{p - 1}에서 이어지는 절이에요 "
                                            "→ 절의 시작(제목·적용 모델)이 앞 쪽에 있어요"))

    # 4) 정답 페이지의 모델 적용 범위
    for d, p in sorted(gold_keys):
        text = pages.get(d, [""] * p)[p - 1]
        listed = set(MODEL_RE.findall(text)) & targets
        missing = [m for m in products if m in targets and m not in text]
        if listed and missing:
            out.append(Finding("WARN", qid, f"정답 페이지 {d} p{p}에 질문 모델 {missing}이 안 보이고 다른 모델 목록만 있어요 "
                                            "→ 모델 적용 범위 확인 (공통 내용이면 무시)",
                               [f"페이지의 대상 모델: {sorted(listed)}"]))
    return out


def check_files(paths: list[Path], pages: dict[str, list[str]], only: set[str] | None = None) -> list[Finding]:
    targets = set(all_targets())
    findings: list[Finding] = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if only and row["question_id"] not in only:
                continue
            findings += check_row(row, pages, targets)
    return findings


def render(findings: list[Finding], paths: list[Path]) -> str:
    order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    counts = {lv: sum(1 for f in findings if f.level == lv) for lv in order}
    lines = ["# 정답표 점검", "", f"대상: {', '.join(p.name for p in paths)}",
             f"ERROR {counts['ERROR']} · WARN {counts['WARN']} · INFO {counts['INFO']}", ""]
    for f in sorted(findings, key=lambda f: (order[f.level], f.qid)):
        lines.append(f"- **{f.level}** `{f.qid}` {f.message}")
        lines += [f"  - {d}" for d in f.detail]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="정답표를 원본 PDF와 대조")
    ap.add_argument("gold", nargs="+")
    ap.add_argument("--only", default="", help="쉼표로 구분한 question_id만")
    ap.add_argument("--out", default=None, help="마크다운으로 저장할 경로")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    paths = [Path(p) for p in a.gold]
    only = {x.strip() for x in a.only.split(",") if x.strip()} or None
    findings = check_files(paths, load_pages(), only)
    report = render(findings, paths)
    if a.out:
        Path(a.out).write_text(report, encoding="utf-8")
    print(report)
    return 1 if any(f.level == "ERROR" for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())

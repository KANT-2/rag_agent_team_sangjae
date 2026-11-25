"""검색용 말 (v5.2): search_text는 임베딩·BM25 입력에만 들어가고, 없으면 기존과 같다."""
import json
from pathlib import Path

from app.bm25 import BM25Index, search_input, tokenize
from ingest.search_terms import groups, search_terms_for, terms_sha256

ROOT = Path(__file__).resolve().parents[1]


def chunk(text, **kw):
    return {"chunk_id": "X#p001#01", "document_id": "MAN-LASER-CVL2508", "applicable_models": ["MFC-L2805DW"],
            "title": "", "text": text, **kw}


def test_without_search_text_input_is_unchanged():
    c = chunk("본문")
    assert search_input(c) == "본문"
    assert BM25Index.build([c]).bm25.doc_freqs == BM25Index.build([chunk("본문", search_text="")]).bm25.doc_freqs


def test_search_text_is_one_labeled_line_after_text():
    assert search_input(chunk("본문", search_text="급지대, ADF")) == "본문\n검색어: 급지대, ADF"


def test_spelling_groups_get_the_same_terms_in_any_manual():
    """잉크젯 '출력 용지함'·레이저 '배지용지함', ADF·자동 문서 공급장치처럼 문서마다 다른 표기에 같은 말이 붙는다."""
    inkjet, laser = search_terms_for("출력 용지함을 엽니다."), search_terms_for("배지용지함을 엽니다.")
    assert "종이 나오는 곳" in inkjet and "종이 나오는 곳" in laser
    assert "배지용지함" in inkjet and "출력 용지함" in laser
    assert "급지대" in search_terms_for("ADF에 원고를 넣습니다.") and "급지대" in search_terms_for("자동 문서 공급장치")
    assert "와이파이" in search_terms_for("Wi-Fi 설정") and "와이파이" in search_terms_for("WLAN 활성화")


def test_terms_already_in_text_are_not_repeated_and_unrelated_text_gets_none():
    assert "ADF" not in search_terms_for("ADF에 원고를 넣습니다.")
    assert search_terms_for("토너를 교체합니다.") == []


def test_dictionary_avoids_words_with_other_meanings():
    """'초기화'(네트워크 초기화 등)·'시간대'·'팩스 저장'은 다른 뜻으로 이미 쓰여 붙이지 않는다."""
    added = {a for g in groups() for a in g["붙일 말"]}
    assert not added & {"초기화", "시간대", "팩스 저장", "제어판", "LCD"}


def test_search_text_reaches_bm25_tokens():
    other = [dict(chunk(f"토너 교체 {i}"), chunk_id=f"Y#p00{i}#01") for i in range(3)]  # IDF가 0보다 크도록
    with_terms = chunk("배지용지함을 엽니다.", search_text=", ".join(search_terms_for("배지용지함을 엽니다.")))
    hits = BM25Index.build([with_terms] + other).search("출력 용지함", ["MFC-L2805DW"])
    plain = BM25Index.build([chunk("배지용지함을 엽니다.")] + other).search("출력 용지함", ["MFC-L2805DW"])
    assert hits and hits[0]["chunk_id"] == "X#p001#01"
    assert hits[0]["score"] > (plain[0]["score"] if plain else 0)   # '출력' 토큰이 검색어로 더해짐


def test_app_does_not_import_ingest():
    """운영 묶음(scripts/vercel_bundle.py)에는 app/만 들어간다."""
    for p in (ROOT / "app").glob("*.py"):
        src = p.read_text(encoding="utf-8")
        assert "from ingest" not in src and "import ingest" not in src, p.name


def test_terms_hash_is_stable():
    assert len(terms_sha256()) == 64
    assert json.loads((ROOT / "ingest" / "search_terms.json").read_text(encoding="utf-8"))["groups"]

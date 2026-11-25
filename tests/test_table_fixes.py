"""v4.13 표·그림 청크 보정을 원문 PDF로 점검 (PDF가 없는 환경은 건너뜀).

세로 병합 칸, 머리글 판정, 표 칸 안 아이콘, 그림 속 글리프, 각주, 크기 그림 치수, 설정표 상위 메뉴, 끊긴 대괄호,
빠른 설정 가이드 띄어쓰기. 각 기대값은 원문 렌더링과 대조한 것이다.
"""
from pathlib import Path

import pdfplumber
import pytest

from ingest.qsg import qsg_chunks
from scripts.build_chunks import page_text, spec_chunks, spec_rows

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
LASER, INKJET = RAW / "MAN-LASER-CVL2508.pdf", RAW / "MAN-INKJET-CVT830.pdf"
pytestmark = pytest.mark.skipif(not LASER.exists() or not INKJET.exists(), reason="원본 PDF가 없는 환경")


def _text(path, *pages):
    carry, out = {}, []
    with pdfplumber.open(path) as pdf:
        for p in pages:
            out.append(page_text(pdf.pages[p - 1], carry, p))
    return "\n".join(out)


def test_vertical_merge_fills_every_row():
    """레이저 442쪽: '조치' 칸 하나를 [감지가 안됩니다] 두 원인이 함께 쓴다 → 두 행 모두 조치가 붙는다."""
    rows = [ln for ln in _text(LASER, 442).splitlines() if "[감지가 안됩니다.]" in ln]
    assert len(rows) == 2 and all("조치: 토너 카트리지 및 드럼 유니트 어셈블리를 분리하십시오" in r for r in rows)


def test_first_row_spanning_down_is_data_not_header():
    """레이저 395쪽 'SMTP | Port | 587' 표는 머리글이 없다 (첫 칸이 아래 행까지 병합)."""
    text = _text(LASER, 395)
    assert "■ SMTP / Server Authentication Method (서버 인증 방법) / SMTP-AUTH" in text
    assert "■ POP3 / Port (포트) / 995" in text and "Port (포트): Server" not in text


def test_icons_inside_table_cells():
    """레이저 448쪽 '조치' 칸의 전원 버튼 그림 → '[전원]을 길게 눌러'."""
    assert "조치: [전원]을 길게 눌러 제품을 끄고" in _text(LASER, 448)


def test_new_icons_and_chevron_direction():
    text = _text(INKJET, 20, 21)
    assert "▶를 눌러 [<] 또는 [>]를 선택한 다음" in text      # 같은 서명, 꺾쇠 방향으로 구분
    assert "[*] 또는 #를 반복해서 누릅니다" in text
    assert "[≡]를 누른 다음 [핀]를 누릅니다" in _text(INKJET, 452)
    assert "[전화/봉투]를 누르고 이메일 주소를 입력" in _text(LASER, 158)


def test_unicode_less_glyphs_in_figures():
    """레이저 324쪽 그림 속 굴림 글리프(유니코드 정보 없음) → 글리프 사전."""
    text = _text(LASER, 324)
    assert "(cid:" not in text
    assert "전자 메일 주소" in text and '"fax#"라는 단어를 전화 번호와' in text
    assert "접두어" in _text(LASER, 332) and "대상 팩스 번호" in _text(LASER, 332)


def test_footnote_below_table_wins_and_keeps_second_line():
    """레이저 631쪽: 위에는 앞 쪽 토너 각주 1, 드럼 표 각주 1은 표 아래 두 줄."""
    text = _text(LASER, 631)
    assert "(※ 작업당 1페이지 기준 약 15,000페이지" in text and "여러 가지 요인에 의한 영향을 받을 수 있습니다.)" in text
    assert "15,000페이지 (※ 대략적인 카트리지 용량" not in text
    assert "■ 비품 제품 코드: DR2530" in text                         # 제목 행('드럼 유니트:') 아래 머리글


def test_spec_footnotes_after_several_marks():
    """잉크젯 461쪽 '(보간) 1 2' → 각주 1(WIA 1200 × 1200dpi)과 2."""
    with pdfplumber.open(INKJET) as pdf:
        rows, notes = spec_rows(pdf, [461], {461: "Home > 부록 > 사양"})
    res = next(c for c in spec_chunks("MAN-INKJET-CVT830", rows, notes, []) if "19200" in c["quote_text"])
    assert "WIA 드라이버를 사용하여 최대 1200 × 1200dpi" in res["quote_text"] and {1, 2, 3} <= set(res["footnote_ids"])


def test_size_figures_get_dimension_names_and_no_fake_tables():
    with pdfplumber.open(INKJET) as pdf:
        rows, notes = spec_rows(pdf, [457, 458], {p: "Home > 부록 > 사양" for p in (457, 458)})
    chunks = spec_chunks("MAN-INKJET-CVT830", rows, notes, [])
    size = {tuple(c["applicable_models"]): c["quote_text"] for c in chunks if c["quote_text"].startswith("항목: 크기")}
    assert "높이 164 mm 높이 148.5 mm" in size[("DCP-T530DW",)] and "폭 390 mm" in size[("DCP-T530DW",)]
    assert "폭 435 mm" in size[("DCP-T830DW", "DCP-T835DW", "MFC-T930DW")]
    assert not any(c["quote_text"].startswith(("항목: 182.", "항목: 92 mm", "항목: 435 mm")) for c in chunks)
    with pdfplumber.open(LASER) as pdf:
        rows, notes = spec_rows(pdf, [623], {623: "Home > 부록 > 사양"})
    laser = [c["quote_text"] for c in spec_chunks("MAN-LASER-CVL2508", rows, notes, []) if "(**)" in c["quote_text"]]
    assert laser and all("폭(*): 410" in t and "높이(**)" in t and "깊이(***)" in t for t in laser)


def test_menu_tables_carry_upper_menu_across_pages():
    text = _text(LASER, *range(585, 592))  # 절 첫 쪽부터 읽어야 상위 메뉴가 이어진다
    rows = [ln for ln in text.splitlines() if ln.startswith("■") and "레벨 3" in ln]
    assert rows and all(ln.startswith("■ 상위 메뉴: [모든 설정] > ") for ln in rows)
    assert "■ 상위 메뉴: 메뉴 > [Network (네트워크)] / 레벨 1: [Wired LAN" in _text(INKJET, 432, 433)


def test_bracket_names_split_by_line_wrap_are_joined():
    assert "[Shutting Down (시스템 종료 중)]" in _text(INKJET, 17)
    assert "[Other Glossy (기타 광택)]" in _text(INKJET, 53)


def test_qsg_words_split_at_font_change_are_joined():
    """잉크젯 빠른 설정 가이드: 한글·마침표·괄호·영문 글꼴이 바뀌는 자리에 공백이 끼던 문제."""
    with pdfplumber.open(RAW / "QSG-INKJET-CVT830.pdf") as pdf:
        body = "\n".join(c["body"] for c in qsg_chunks("QSG-INKJET-CVT830", pdf))
    assert "제품이 자동으로 켜집니다." in body and "LCD의 지침" in body and "켜집니다 ." not in body


def test_menu_rows_keep_row_model_scope_after_upper_menu():
    """v4.13.1: '상위 메뉴:' 칸을 붙인 뒤에도 행 첫 칸의 모델 목록으로 범위를 정한다.
    잉크젯 431~438쪽 '[Tray Setting (용지함설정)] (DCP-T830DW/ DCP-T835DW)' 같은 행이 T530·T730 청크에 들어가던 회귀."""
    from ingest.chunking import row_models, without_menu
    line = "■ 상위 메뉴: 복사 / 스캔 옵션 / 레벨 1: [Select Tray (용지함 선택)] (DCP-T830DW/ DCP-T835DW) / 레벨 2: - / 설명: x"
    assert without_menu(line).startswith("■ 레벨 1: [Select Tray")      # 상위 메뉴 이름 안의 ' / '를 건너뜀
    assert row_models(line) == ["DCP-T830DW", "DCP-T835DW"]
    assert row_models("■ 상위 메뉴: 설정 > [네트워크] / 레벨 3: [WLAN(Wi-Fi)] / 레벨 4: [WLAN 활성화]") is None
    text = _text(INKJET, *range(431, 439))
    rows = [ln for ln in text.splitlines() if "[Tray Setting (용지함설정)] (DCP-T830DW" in ln]
    assert rows and all(row_models(ln) == ["DCP-T830DW", "DCP-T835DW"] for ln in rows)


def test_header_only_in_value_column_is_a_header_not_a_caption():
    """v4.13.2: 첫 행에 칸 하나만 있어도 첫 열이 비어 있으면 제목이 아니라 그 열의 머리글이다.
    레이저 358쪽 '| Brother 제품에 저장되는 최대 인증서 수' 표가 '자체 서명 인증서 또는 CA 인증서: CA Certificate / 6: 9'로
    뒤엉키던 회귀. 첫 열 제목('드럼 유니트:', 631쪽)은 그대로 제목."""
    text = _text(LASER, 358)
    assert "■ 자체 서명 인증서 또는 CA 인증서 / Brother 제품에 저장되는 최대 인증서 수: 6" in text
    assert "■ CA Certificate (CA 인증서) / Brother 제품에 저장되는 최대 인증서 수: 9" in text
    assert "■ 비품 제품 코드: DR2530" in _text(LASER, 631)

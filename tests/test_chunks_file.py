"""만들어진 청크 파일 점검 (청크는 Git 밖 자료라 파일이 없으면 건너뜀)."""
import csv
import json
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# 후보 청크를 점검할 때: CHUNKS_FILE=runs/<후보>/chunks/chunks.jsonl
CHUNKS = ROOT / os.environ.get("CHUNKS_FILE", "data/chunks/chunks.jsonl")
REQUIRED = ["chunk_id", "document_id", "pdf_page", "applicable_models", "text", "title",
            "document_type", "source_url", "version", "collected_at"]

pytestmark = pytest.mark.skipif(not CHUNKS.exists(), reason="청크 파일이 없는 환경")


@pytest.fixture(scope="module")
def chunks():
    return [json.loads(l) for l in CHUNKS.open(encoding="utf-8")]


def test_required_fields_and_unique_ids(chunks):
    assert all(all(k in c for k in REQUIRED) for c in chunks)  # interfaces.md 1절 + 발제 필수 메타데이터
    ids = [c["chunk_id"] for c in chunks]
    assert len(ids) == len(set(ids))


def test_file_sha256_matches_sources(chunks):
    with (ROOT / "sources" / "sources.csv").open(encoding="utf-8", newline="") as f:
        sha = {r["document_id"]: r["sha256"] for r in csv.DictReader(f)}
    assert all(c.get("file_sha256") == sha[c["document_id"]] for c in chunks)


def test_quote_text_is_text_without_search_header(chunks):
    for c in chunks:
        assert c["quote_text"] and c["quote_text"] in c["text"]
        # 머리말 '[잉크젯 설명서] 경로' / '적용 모델:' 없음 ('[색 설정]' 같은 메뉴 이름으로는 시작할 수 있음)
        assert not c["quote_text"].startswith(("[잉크젯 설명서]", "[흑백 레이저 설명서]", "적용 모델:"))


def test_neighbors_stay_in_same_model_block(chunks):
    by_id = {c["chunk_id"]: c for c in chunks}
    for c in chunks:
        n = c.get("next_chunk_id")
        if n:
            assert by_id[n]["parent_id"] == c["parent_id"]
            assert by_id[n]["applicable_models"] == c["applicable_models"]


def test_table_footnote_marks_become_notes(chunks):
    # v4.2: 표 칸의 위첨자 각주 번호('150¹')를 값에서 떼고 각주 내용을 붙인다 (H01 용지함 용량)
    by_id = {c["chunk_id"]: c for c in chunks}
    assert "매수: 150 (※ 일반 용지 사용 시 80gsm.)" in by_id["MAN-INKJET-CVT830#p061#01"]["quote_text"]
    assert "매수: 150 1" not in by_id["MAN-INKJET-CVT830#p061#01"]["quote_text"]


def test_spec_rows_keep_all_middle_cells(chunks):
    # v4.4: 소음 레벨 | 음압 | 인쇄·대기 | 값 — 가운데 칸을 모두 남기고, 인쇄 음압 행(48/49 dB)이 빠지지 않는다 (P09)
    p624 = [c for c in chunks if c["document_id"] == "MAN-LASER-CVL2508" and c["pdf_page"] == 624]
    print49 = [c for c in p624 if "LpAm = 49 dB" in c["quote_text"]]
    assert print49 and "음압" in print49[0]["quote_text"] and "/ 인쇄\n" in print49[0]["quote_text"]
    assert "DCP-L2640DW" in print49[0]["applicable_models"] and "HL-L2464DW" not in print49[0]["applicable_models"]
    standby = [c for c in p624 if "LpAm = 30 dB" in c["quote_text"]]
    assert standby and "/ 대기\n" in standby[0]["quote_text"]


def test_v46_spec_scope_footnote_and_split_rows(chunks):
    # v4.6 ① HL-L2464DW도 복사 사양(첫 복사본)에 포함
    copy_first = [c for c in chunks if c["document_id"] == "MAN-LASER-CVL2508" and "첫 복사본 출력 시간" in c["quote_text"]]
    assert copy_first and "HL-L2464DW" in copy_first[0]["applicable_models"]
    ink = [c for c in chunks if c["document_id"] == "MAN-INKJET-CVT830"]
    # ② 페이지를 넘은 '수동 급지 슬롯 (… DCP-T735DW)' 행: 장치명이 남고 T530·T730만
    slot1 = [c for c in ink if c["pdf_page"] == 460 and "최대 1매" in c["quote_text"]]
    assert slot1 and "수동 급지 슬롯" in slot1[0]["quote_text"] and slot1[0]["applicable_models"] == ["DCP-T530DW", "DCP-T730DW"]
    # ③ 'USB 플래시 드라이브 사양 / 이 기능은 MFC-T930DW/…' → MFC-T930DW만, ④ 각주 2(파일 시스템) 연결
    usb = [c for c in ink if c["pdf_page"] == 461 and "USB 플래시 드라이브 2" in c["quote_text"]]
    assert usb and usb[0]["applicable_models"] == ["MFC-T930DW"] and "exFAT" in usb[0]["quote_text"]


def test_v47_icons_not_listed_and_label_footnotes(chunks):
    by_page = {}
    for c in chunks:
        by_page.setdefault((c["document_id"], c["pdf_page"]), []).append(c)
    # ② 버튼 아이콘 이름 복원: 레이저 p41 '2. [홈]를 누릅니다.'
    p41 = " ".join(c["quote_text"] for c in by_page[("MAN-LASER-CVL2508", 41)])
    assert "[홈]를 누릅니다" in p41
    # ① 목록에 없는 모델: 유선 LAN 행에 HL-L2464DW, 다용도 용지함 행에 T530·T730
    lan = [c for c in by_page[("MAN-LASER-CVL2508", 627)] if c["quote_text"].startswith("항목: LAN\n")]
    assert lan and lan[0]["not_applicable_models"] == ["HL-L2464DW"]
    mp = [c for c in by_page[("MAN-INKJET-CVT830", 61)] if c["quote_text"].startswith("■ 다용도 용지함")]
    assert mp and set(mp[0]["not_applicable_models"]) == {"DCP-T530DW", "DCP-T730DW"}
    # 메뉴 경로 표(레벨·옵션 행)에는 붙이지 않음 (다른 메뉴 위치에 같은 설정이 있을 수 있음)
    assert not any(c["not_applicable_models"] for c in chunks if c["quote_text"].startswith(("■ 레벨", "■ 옵션")))
    assert all(not (set(c["not_applicable_models"]) & set(c["applicable_models"])) for c in chunks)
    # ③ 항목명 '다용도 용지함 2 (…)'의 각주 2 연결
    mp_spec = [c for c in by_page[("MAN-INKJET-CVT830", 459)] if "다용도 용지함 2" in c["quote_text"] and "최대 용지 용량" in c["quote_text"]]
    assert mp_spec and "각주 2:" in mp_spec[0]["quote_text"] and "각주 3:" in mp_spec[0]["quote_text"]


def test_v48_quick_setup_guides_are_step_chunks(chunks):
    # v4.8 (Day-2 BROTHER10-PUBLIC-v2): 빠른 설정 가이드 2종을 단계별로. 기존 설명서 청크는 그대로
    qsg = [c for c in chunks if c["document_id"].startswith("QSG-")]
    assert {c["document_id"] for c in qsg} == {"QSG-INKJET-CVT830", "QSG-LASER-CVL2480"}
    # v4.12: remove one header-only row and recover seven merged OS rows (+6).
    # v4.13: 표 세로 병합(조치·설명)·상위 메뉴·각주로 길어진 청크 분할(+26), 그림 속 가짜 치수 표·머리글 행 제거(-6)
    # v4.13.1: 메뉴 표 행의 모델 범위 복원으로 행 모델별 청크가 다시 나뉨(+6)
    version = chunks[0]["version"].rsplit("chunker-", 1)[-1]
    expected_manual = {"v4.12": 1543, "v4.13": 1563, "v4.13.1": 1569, "v4.13.2": 1569, "v4.13.3": 1569, "v5": 1576, "v5.2": 1576}.get(version, 1537)
    assert sum(c["document_id"].startswith("MAN-") for c in chunks) == expected_manual
    # v4.13부터 글꼴 경계 공백이 빠져 '연결 ( 필요한 경우 )' → '연결(필요한 경우)'(원문 추출과 같음). 공백을 지운 제목으로 찾는다
    ink_by = {re.sub(r"\s+", "", c["title"]): c for c in qsg if c["document_id"] == "QSG-INKJET-CVT830"}

    class _Ink(dict):
        def __getitem__(self, title):
            return ink_by[re.sub(r"\s+", "", title)]
    ink = _Ink()
    titles = {c["title"]: c for c in qsg if c["document_id"] == "QSG-LASER-CVL2480"}
    # 잉크젯: 단계 표시(BrotherNum a~m = 화면의 1~13)가 제목 뒤에 읽혀도 제목과 짝이 맞는다
    assert ink["3. 전화선 코드 연결 (MFC-T930DW / MFC-T935DW)"]["applicable_models"] == ["MFC-T930DW"]
    # 9단계는 본문 첫머리 'MFC-T930DW / MFC-T935DW 모델만 이 단계를 따르십시오'
    assert ink["9. 펌웨어 업데이트 알림 설정"]["applicable_models"] == ["MFC-T930DW"]
    # 6쪽: 맨 아래 쪽 번호를 빼야 두 단이 나뉜다 — 12단계 포트 안내·기본 암호가 12단계에, 13단계에 안 섞임
    side = ink["12. 제품에 컴퓨터 또는 모바일 장치 연결 (필요한 경우) — DCP-T530DW / DCP-T730DW"]
    inside = ink["12. 제품에 컴퓨터 또는 모바일 장치 연결 (필요한 경우) — DCP-T830DW / DCP-T835DW / MFC-T930DW"]
    assert "제품 측면에서 올바른 포" in side["quote_text"] and "제품 안쪽" not in side["quote_text"]
    assert "제품 안쪽에 보" in inside["quote_text"] and "측면" not in inside["quote_text"]
    assert "기본 암호" in side["quote_text"] and "기본 암호" in inside["quote_text"]  # 공통 문장은 양쪽에
    assert all("포트" not in c["quote_text"] for t, c in ink.items() if t.startswith("13."))
    # 모델별 상자는 그 모델 청크로만 (DCP 절차가 MFC 청크에 안 섞임), 다음 쪽으로 이어진 상자도
    mfc8 = ink["8. 날짜 및 시간 설정 (계속) — MFC-T930DW"]
    assert mfc8["applicable_models"] == ["MFC-T930DW"] and "MFC-T930DW" not in ink["8. 날짜 및 시간 설정 — DCP-T530DW / DCP-T730DW / DCP-T830DW / DCP-T835DW"]["applicable_models"]
    dcp13 = ink["13. 수동 무선 설정 (계속) — DCP-T530DW / DCP-T730DW / DCP-T830DW / DCP-T835DW"]["quote_text"]
    mfc13 = ink["13. 수동 무선 설정 (계속) — MFC-T930DW"]["quote_text"]
    assert "Find Network" in dcp13 and "Wi-Fi 네트워크 찾기" not in dcp13
    assert "Wi-Fi 네트워크 찾기" in mfc13 and "Find Network" not in mfc13
    assert "Connected" in dcp13 and "Connected" in mfc13  # 상자 뒤 공통 문장
    # ▼ 뒤 공통 단계(품질 점검 시트 1~4)는 두 그룹 모두에
    assert all("약 절반" in c["quote_text"] for t, c in ink.items() if t.startswith("10."))
    # 본문 속 단계 번호 '⑥ 단계로 이동합니다'
    assert "6 단계로 이동합니다" in ink["5. 설정 방법 선택"]["quote_text"]
    # 레이저: 나란히 놓인 5|6단계 — 5단계 본문(메뉴 경로)이 6단계(전화선)로 넘어가지 않는다
    lcd = "HL-L2464DW / DCP-L2605DW / DCP-L2640DW / MFC-L2805DW"
    five_lcd = titles[f"5. 언어를 선택합니다 (필요한 경우) — {lcd}"]
    five_touch = titles["5. 언어를 선택합니다 (필요한 경우) — MFC-L2885DW"]
    five = five_lcd["quote_text"] + five_touch["quote_text"]
    # LCD / 터치스크린 상자도 모델별로 (설명서 p560 묶음과 같음): 메뉴 버튼은 LCD 쪽에만
    assert "메뉴 (Menu)" in five_lcd["quote_text"] and "메뉴 (Menu)" not in five_touch["quote_text"]
    assert "[모든 설정] >" in five_touch["quote_text"] and five_touch["applicable_models"] == ["MFC-L2885DW"]
    assert five_lcd["applicability_basis"] == "qsg_model_box"
    # 단계 전체가 일부 모델 전용이면 나머지 대상 모델은 '해당 없음' (모델별 상자는 표시 안 함)
    assert ink["9. 펌웨어 업데이트 알림 설정"]["not_applicable_models"] == ["DCP-T530DW", "DCP-T730DW", "DCP-T830DW", "DCP-T835DW"]
    assert titles["6. 전화선 연결 (MFC 모델의 경우)"]["not_applicable_models"] == ["HL-L2464DW", "DCP-L2605DW", "DCP-L2640DW"]
    assert five_lcd["not_applicable_models"] == []
    six = titles["6. 전화선 연결 (MFC 모델의 경우)"]
    assert "메뉴 (Menu)" in five and "메뉴" not in six["quote_text"]
    assert six["applicable_models"] == ["MFC-L2805DW", "MFC-L2885DW"]
    # 메뉴 괄호(CourierNew)가 몇 pt 아래에 찍혀도 같은 줄로: [설정] > [모든 설정] > …
    eight_touch = titles["8. 수동 무선 설정 (무선 모델) — MFC-L2885DW"]["quote_text"]
    eight_lcd = titles[f"8. 수동 무선 설정 (무선 모델) — {lcd}"]["quote_text"]
    assert "[Wi-Fi 네트워크 찾기]" in eight_touch and "[WLAN(Wi-Fi)]" not in eight_touch
    assert "[WLAN(Wi-Fi)]" in eight_lcd and "SSID" in eight_lcd and "SSID" in eight_touch  # 공통 문장은 양쪽
    assert all(c["document_type"] == "quick_setup_guide" for c in qsg)


def test_v48_footnote_after_uppercase_value(chunks):
    # '10Base-T/100Base-TX 3' — 영문 대문자 뒤 각주 번호도 연결 (레이저 627쪽 각주 3, 자체 50문항 QS43)
    lan = [c for c in chunks if c["chunk_id"] == "MAN-LASER-CVL2508#p627#13"]
    assert lan and "각주 3: 스트레이트 쓰루 카테고리 5(이상)" in lan[0]["quote_text"]
    # 쪽의 마지막 각주는 각주보다 큰 글자 줄(다음 절 제목·본문)에서 끝난다
    assert "지원되는 프로토콜" not in lan[0]["quote_text"] and len(lan[0]["quote_text"]) < 120
    ink = [c for c in chunks if c["chunk_id"] == "MAN-INKJET-CVT830#p464#03"]
    assert ink and ink[0]["quote_text"].endswith("ISO/IEC 24711에 근거하지 않습니다.")


def test_v48_free_text_protocol_list(chunks):
    # 레이저 628쪽 '지원되는 프로토콜 및 보안 기능'은 표가 아닌 '항목 / 들여 쓴 값' 목록 — 항목별 사양 청크로
    p628 = {c["title"].split(" > ")[-1]: c for c in chunks
            if c["document_id"] == "MAN-LASER-CVL2508" and c["title"].startswith("지원되는 프로토콜 및 보안 기능")}
    assert {"Ethernet 이더넷", "무선 LAN 2.4GHz", "무선 LAN 5GHz", "무선 네트워크 보안", "무선 인증"} <= set(p628)
    assert "WPA3-SAE" in p628["무선 네트워크 보안"]["quote_text"]
    # 유선 항목은 설명서 LAN 행처럼 HL-L2464DW 제외
    assert p628["Ethernet 이더넷"]["not_applicable_models"] == ["HL-L2464DW"]
    assert "HL-L2464DW" in p628["무선 네트워크 보안"]["applicable_models"]


def test_v48_capability_rows_mark_other_targets(chunks):
    # 기능 자체가 일부 모델 전용인 사양 행: 나머지 대상 모델은 '해당 없음' (Day-2 함정 대비)
    def row(doc, title_part):
        return [c for c in chunks if c["document_id"] == doc and c.get("content_type") == "spec_row"
                and title_part in c["title"]]
    adf_ink = row("MAN-INKJET-CVT830", "일반 사양 > 자동 문서 공급장치")[0]
    assert adf_ink["not_applicable_models"] == ["DCP-T530DW"]
    adf_las = row("MAN-LASER-CVL2508", "일반 사양 > 자동 문서 공급장치")[0]
    assert adf_las["not_applicable_models"] == ["HL-L2464DW", "DCP-L2605DW"]
    usb = row("MAN-INKJET-CVT830", "USB 플래시 드라이브 사양")
    assert usb and all(c["not_applicable_models"] == ["DCP-T530DW", "DCP-T730DW", "DCP-T830DW", "DCP-T835DW"] for c in usb)
    fax = [c for c in chunks if c["document_id"] == "MAN-LASER-CVL2508" and c["title"].startswith("팩스 사양")]
    assert fax and all({"HL-L2464DW", "DCP-L2605DW", "DCP-L2640DW"} <= set(c["not_applicable_models"]) for c in fax)



def test_direction_buttons_restored(chunks):
    """v4.9: 방향 버튼 복원. 설명서 기호 글꼴 a~d → ▲▼▶◀, 가이드 그림 삼각형 → 조사 앞 ◀▶▲▼ (원본 렌더링 대조)."""
    by_id = {c["chunk_id"]: c["text"] for c in chunks}
    qr = by_id["QSG-INKJET-CVT830#p003#03"]          # MFC-T930DW 상자: QR 화면 ◀, [제품에서 설정] ▶
    assert "QR 코드 화면이 나타나면 ◀을 누릅니다" in qr and "화면이 나타나면 ▶을 누릅니" in qr
    assert "3. ▶를 눌러 예를 선택합니다" in by_id["QSG-INKJET-CVT830#p007#02"]
    man = next(c["text"] for c in chunks if c["document_id"] == "MAN-INKJET-CVT830" and c["pdf_page"] == 244
               and "WLAN을활성화" in c["text"])
    assert "나타나면 ▶를 누릅니다" in man and "취소하려면 ◀를 누릅니다" in man
    import re
    left = [c["chunk_id"] for c in chunks
            if re.search(r"(?<![A-Za-z0-9])[abcd](?:\s*또는\s*[abcd])?(?:를|을)\s*(?:눌|누르)", c["text"])]
    assert left == []


def test_laser_guide_icons_and_flow(chunks):
    """v4.10: 레이저 가이드 2쪽 그림 아이콘([7]·[8]·[홈])과 '연결이 안 됩니까?' 흐름도 행 (원본 렌더링 대조)."""
    page2 = [c for c in chunks if c["document_id"] == "QSG-LASER-CVL2480" and c["pdf_page"] == 2]
    flow = [c for c in page2 if c["title"].endswith("연결이 안 됩니까?")]
    assert len(flow) == 1
    t = flow[0]["text"]
    assert ("■ 무선 네트워크: 무선 액세스 포인트 또는 라우터를 재시작합니다. 가능하지 않으면 다음 단계로 이동하십시오. "
            "→ 제품과 컴퓨터를 재시작한 다음 [7]로 이동합니다. → 아직도 연결이 안 될 경우 [8]로 이동합니다.") in t
    assert "■ 유선 네트워크 USB 연결: 케이블을 뺍니다. → 제품과 컴퓨터를 재시작한 다음 [7]로 이동합니다." in t
    text = "\n".join(c["text"] for c in page2)
    assert "2. [홈]를 누릅니다." in text and "[7]로 이동하여" in text and "[8]을 반복합니다." in text
    assert not any(" 로 이동합니다" in c["text"].replace("단계로", "") for c in page2)   # 숫자 빠진 '다음 로 이동' 없음


def test_v4133_pdf_audit_fixes(chunks):
    """11/25 상재님 1,607청크 PDF 대조 점검 4종 (v4.13.3)."""
    by = {c["chunk_id"]: c["text"] for c in chunks}
    I, L, QI = "MAN-INKJET-CVT830", "MAN-LASER-CVL2508", "QSG-INKJET-CVT830"
    # 1. 그림으로만 찍힌 버튼 이름
    assert "패널에서 [Wi-Fi]를 누릅니다" in by[f"{QI}#p007#02"]
    assert "[AM/PM]를 눌러 [AM] 또는 [PM]" in by[f"{L}#p544#02"]
    assert "들리면 [뒤로] 또는 [홈]을" in by[f"{L}#p155#03"]
    assert "4. [공유] 또는 [공유]를" in by[f"{I}#p290#01"] and "4. [공유] 또는 [공유]를" in by[f"{L}#p435#01"]
    assert "홈 화면에 [저소음 모드]가 나타납니다" in by[f"{I}#p425#01"]
    # 2. 두 줄 모델 묶음의 화살표
    assert "DCP-T730DW / DCP-T735DW → 2-A" in by[f"{QI}#p001#02"]
    # 3. 사양표 각주
    assert "값: 4.5cm(1.8인치) TFT 컬러 LCD" in by[f"{I}#p456#07"] and "각주 1: 대각선 방향으로 측정" in by[f"{I}#p456#07"]
    assert "각주 1: A4 크기 용지에 복사할 때" in by[f"{I}#p460#20"]
    assert "각주 1: 용지가 105 g/m² 이상인 경우" in by[f"{L}#p625#01"]
    # 4. 줄 끝으로 밀린 첫 항목 (PDF 조판 결함)
    assert "4. 흑백 시작 또는 컬러 시작 버튼을 누릅니다." in by[f"{I}#p259#02"]
    assert "2. [밝게], [중간] 또는 [진하게] 옵션을 누릅니다." in by[f"{L}#p547#01"]
    assert "• [EAP-FAST], [PEAP] 또는 [EAP-TTLS] 옵션을" in by[f"{L}#p290#01"]


def test_no_leftover_icon_gaps_or_trailing_items(chunks):
    """같은 유형이 다시 생기면 잡는다: 문장 끝 '다.' 뒤에 붙은 [항목], 목록 첫머리의 빈 ', '·'또는',
    줄이 조사로 끝나고 다음 줄이 '를 누릅니다'로 시작하는 아이콘 빈자리, 값 첫 줄에 홀로 남은 각주 번호."""
    bad = []
    for c in chunks:
        t = c["text"]
        # 설명서 각주는 숫자, 브로슈어 표 각주는 로마 숫자다. 브로슈어의 단위 없는 정수는 실제 사양값일 수 있다.
        marker = r"(?:\([ivx]+\)|[ivx]+)" if c["document_type"] == "brochure" else r"\d{1,2}"
        if (re.search(r"다\.\[[^\]\n]{1,30}\]$", t, re.M) or re.search(r"^(?:\d{1,2}\.|•) (?:, |또는 [^\[▲▼◀▶])", t, re.M)
                or re.search(r"(?:에서|화면에)\n?[를을가] (?:누릅니다|나타납니다)", t) or re.search(rf"^값: {marker}$", t, re.M)):
            bad.append(c["chunk_id"])
    assert not bad, bad


def test_brochure_numeric_cell(chunks):
    brochures = [c for c in chunks if c["document_id"] == "BRO-INKJET-T830"]
    if not brochures:
        pytest.skip("브로슈어 이전 색인")
    assert any(c["pdf_page"] == 7 and c["applicable_models"] == ["MFC-T930DW"]
               and c["quote_text"] == "항목: 팩스 기능 / 스피드 다이얼\n값: 40" for c in brochures)


def test_v5_full_audit_fixes(chunks):
    """11/25 전수 검수(글자·아이콘·각주·사양 안내)에서 찾은 것 (v5)."""
    by = {c["chunk_id"]: c["text"] for c in chunks}
    texts = "\n".join(by.values())
    I, L, QL = "MAN-INKJET-CVT830", "MAN-LASER-CVL2508", "QSG-LASER-CVL2480"
    # 그림 버튼·아이콘 (조사 '키·에·부·이·의·와·아·>' 앞, 윗줄 끝 그림)
    assert "컴퓨터 키보드에서 키를" not in texts and texts.count("[Windows] 키를 길게 누른 상태에서 [R] 키를") >= 15
    assert "보이지 않을 경우 부터" not in texts and "보이지 않는 경우 에서" not in texts
    assert "[구성원 추가]을 클릭하여" in by[f"{I}#p218#01"] and "[표지 편집]를 클릭하여" in by[f"{L}#p260#01"]
    assert "잠금 아이콘 [잠금]이" in by[f"{L}#p023#01"] and "0, # 및 [*]의 버튼은" in by[f"{I}#p020#03"]
    assert "[Status Monitor] 아이콘을" in by[f"{L}#p071#01"] and "누르거나 [주소록]와 3자리" in by[f"{L}#p194#02"]
    assert "[7] 단계로 이동합니다" in by[f"{QL}#p002#03"]
    assert "를 입력한 후 [OK]를 누릅니다." in by[f"{L}#p214#01"]
    # 다른 쪽에 있는 각주 정의
    assert "[MAC 주소] (※ Wi-Fi® 연결을 구성한 후에 사용할 수 있습니다.)" in by[f"{L}#p609#01"]
    assert "(※1)" not in texts
    # 사양 장 안내 문장 (지금까지 버려짐)
    notes = [c for c in chunks if c["title"].endswith("> 안내")]
    dcp = next(c for c in notes if "네트워크 인쇄 및 네트워크 스캔을 위해" in c["text"])
    mfc = next(c for c in notes if "PC-Fax 송신 및 PC-Fax 수신" in c["text"])
    assert "MFC-T930DW" not in dcp["applicable_models"] and mfc["applicable_models"] == ["MFC-T930DW"]
    assert any("모델에 따라 다릅니다" in c["text"] for c in notes)
    assert any("support.brother.com/downloads" in c["text"] for c in notes)

import json
from pathlib import Path

import pytest

from app.rewrite import preserved, rewrite, rules

CHUNKS = Path(__file__).resolve().parents[1] / "data" / "chunks" / "chunks.jsonl"


def test_adds_manual_terms_and_keeps_original():
    r = rewrite("MFC-L2805DW로 원본 서류 여러 장을 연속 스캔하면 몇 장?")
    assert r.query.startswith("MFC-L2805DW로 원본 서류 여러 장을 연속 스캔하면 몇 장?")
    assert {"자동 문서 공급장치", "ADF"} <= set(r.added)
    assert r.log() == {"original": r.original, "rewritten": r.query}


def test_spacing_and_case_insensitive():
    assert "무선 네트워크" in rewrite("와이 파이 연결이 안돼요").added
    assert "무선 네트워크" in rewrite("WiFi 설정").added


def test_many_sheets_is_adf_only_with_document_context():
    # 원본·스캔 문맥이 있으면 ADF
    assert "ADF" in rewrite("서류를 여러 장 한꺼번에 스캔하고 싶어요").added
    # 용지가 여러 장 같이 들어가는 건 급지 문제 → ADF가 아니라 베이스 패드·다중 급지
    r = rewrite("DCP-T830DW에 용지가 여러 장이 한꺼번에 들어가요")
    assert "ADF" not in r.added and {"베이스 패드", "다중 급지"} <= set(r.added)


def test_tray_capacity_terms_require_a_tray_and_a_quantity_question():
    assert {"용지함 용량", "매수"} <= set(rewrite("다용도 용지함에 광택지는 최대 몇 매 들어가요?").added)
    assert "매수" not in rewrite("ADF에 원본을 몇 장까지 넣을 수 있나요?").added
    assert "매수" not in rewrite("용지함에서 용지가 두 장씩 들어가요").added


def test_faq_view_phrases():
    assert "기본 암호" in rewrite("웹 관리 기본 비밀번호가 뭐예요?").added
    assert "인쇄 작업 취소" in rewrite("인쇄 대기열에 걸린 거 지우고 싶어요").added
    assert "프린트 헤드" in rewrite("파란색이 빈 상태로 나와요").added
    assert rewrite("광택 용지에 인쇄하고 싶어요").added == []  # 급지 문맥이 없으면 안 붙임
    assert "광택지" in rewrite("광택 용지가 안 들어가요").added


def test_no_rule_means_no_change():
    r = rewrite("MFC-L2805DW의 피크 소비 전력은 얼마입니까?")
    assert r.added == [] and r.query == r.original and r.log() is None


def test_does_not_add_terms_already_in_question():
    assert "용지 걸림" not in rewrite("용지 걸림이 생겼는데 종이가 끼었어요").added


def test_preserved_conditions():
    q = "Windows 11에서 MFC-L2805DW 양면 인쇄가 안 돼요 2장만"
    assert preserved(q, rewrite(q).query) == []  # 덧붙이기만 하므로 항상 보존
    assert preserved(q, "MFC-L2805DW 양면 인쇄") != []  # 숫자·부정·OS를 잃은 변환문은 잡아냄


@pytest.mark.skipif(not CHUNKS.exists(), reason="청크 파일이 없는 환경 (Git 밖 자료)")
def test_every_added_term_exists_in_manual_chunks():
    text = "\n".join(json.loads(l)["text"] for l in CHUNKS.open(encoding="utf-8"))
    missing = {t for r in rules() for t in r["add"] if t not in text}
    assert missing == set()


def test_general_v3_spec_terms():
    # v3: 사양·인터페이스·환경 질문의 흔한 사용자 표현 (특정 문항 답 아님)
    assert "중량" in rewrite("HL-L2464DW 무게는 얼마예요?").added
    assert "프린터 유형" in rewrite("이건 무슨 프린터예요?").added  # #79 규칙에 합침
    assert "유선 LAN" in rewrite("랜선으로 연결할 수 있나요?").added
    assert "유선 LAN" not in rewrite("무선이랑 유선 둘 다 되나요?").added  # without: 무선
    assert "온도" in rewrite("보관할 때 몇 도까지 괜찮아요?").added
    assert "인쇄 속도" in rewrite("분당 몇 장 뽑혀요?").added
    assert "너비" in rewrite("스캔 폭이 얼마예요?").added


def test_low_noise_mode_is_not_noise_level():
    # '저소음 모드' 소비 전력 질문에 '음압'(소리 크기)을 붙이지 않는다
    r = rewrite("MFC-L2805DW에서 저소음 모드로 인쇄할 때 소비 전력은?")
    assert "음압" not in r.added and "저소음 모드" not in r.added  # 이미 질문에 있음
    assert "음압" in rewrite("인쇄할 때 소음이 몇 dB예요?").added
    assert "인터페이스" not in rewrite("네트워크 구성 리포트 출력 방법").added


def test_standby_is_not_sleep():
    # v3.1: 설명서에서 대기(약 43 W)와 절전(약 4.1 W)은 다른 상태
    assert "절전 모드" not in rewrite("대기 모드에서 첫 장 인쇄 시간은?").added
    assert "절전 모드" in rewrite("잠자기 들어가면 전력은?").added


def test_v32_platform_colors_and_symptoms():
    # 휴대폰: 플랫폼별 (아이폰에 Mopria, 갤럭시에 AirPrint를 붙이지 않음)
    assert "AirPrint" in rewrite("아이폰으로 인쇄하려면?").added and "Mopria" not in rewrite("아이폰으로 인쇄하려면?").added
    assert "Mopria" in rewrite("갤럭시 폰으로 인쇄").added and "AirPrint" not in rewrite("갤럭시 폰으로 인쇄").added
    # 색 이름: 설명서는 청색·적색
    assert "청색" in rewrite("파란색이 잘 안 나와요").added
    assert "적색" in rewrite("빨간색이 흐려요").added
    # 급지 불량에 '용지 걸림'을 붙이지 않음, 포괄 소음은 음향 파워까지
    assert "용지 걸림" not in rewrite("종이가 안 들어가요").added
    assert "음향 파워" in rewrite("이 프린터 소음은 어느 정도예요?").added
    assert "빈 페이지가 인쇄" in rewrite("백지만 나와요").added


def test_color_missing_symptom():
    r = rewrite("DCP-T830DW에서 파란색이 잘 안 나와요")
    assert {"청색", "인쇄 품질", "프린트 헤드"} <= set(r.added)
    assert "프린트 헤드" not in rewrite("종이가 안 나와요").added  # 색 증상이 아님


def test_v48_quick_setup_guide_terms():
    # Day-2 빠른 설정 가이드: 처음 잉크 채우기는 '다시 채우기'가 아니다
    first = rewrite("DCP-T830DW 처음 설치할 때 잉크는 어떻게 채우나요?").added
    assert "기본 제공 잉크" in first and "다시 채우기" not in first
    assert "다시 채우기" not in rewrite("동봉된 잉크를 잉크 탱크에 처음 넣는 법").added
    assert "다시 채우기" in rewrite("DCP-T830DW 잉크 보충은 어떻게 하나요?").added
    # 와이파이 비밀번호 = 네트워크 키, 제품 기본 암호 아님
    wifi = rewrite("MFC-T930DW 와이파이 비밀번호는 어디에 입력하나요?").added
    assert "네트워크 키" in wifi and "기본 암호" not in wifi
    assert "기본 암호" in rewrite("HL-L2464DW 관리자 비밀번호가 뭐예요?").added
    # 처음 설치(토너·드럼)는 교체가 아님, 드라이버 설치는 가이드 규칙에 안 걸림
    toner = rewrite("DCP-L2605DW 토너 처음 장착 방법").added
    assert "주황색 부품" in toner and "교체" not in toner
    assert "빠른 설정 가이드" not in rewrite("드라이버 설치 방법 알려줘").added
    assert "사용 언어" in rewrite("MFC-L2885DW 화면을 한국어로 바꾸려면?").added
    assert "LINE" in rewrite("MFC-T930DW 전화선은 어디에 꽂나요?").added
    assert "펌웨어 업데이트 알림" in rewrite("MFC-T930DW 업데이트 알림 끄는 법").added
    # 떨어진 표현 (자체 50문항 QG27·QG36)
    assert "구성품" in rewrite("MFC-T930DW 상자에 전화선 코드가 없으면 어떻게 하나요?").added
    assert "수동 무선 설정" in rewrite("MFC-L2805DW 와이파이를 수동으로 설정하는 메뉴 경로는?").added
    assert "수동 무선 설정" not in rewrite("수동 급지 슬롯으로 무선 인쇄").added
    # 불친절한 사용자 말투 (자체 50문항 QS)
    assert "수동 무선 설정" in rewrite("L2885 터치화면 와파 수동 뭐 누름").added
    assert "기본 암호" in rewrite("L2605 기본비번 어디").added
    assert "기본 암호" not in rewrite("와파 비번 몰라요").added
    assert "다시 삽입" in rewrite("T730 잉크가 안 들어가는데요").added
    assert "포트 위치" in rewrite("T830 랜선 꽂는데 어딨음").added
    assert "카테고리 5(이상)" in rewrite("L2805 랜선 카테고리 몇").added
    assert "연결이 안 됩니까" in rewrite("L2805 유선 usb 연결 안됨").added
    assert "제품의 제어판에서 설정" in rewrite("T530 앱 말고 프린터에서 바로 설정하는 메뉴 뭐임").added
    # 증상형·짜증형 (자체 50문항 QV)
    assert "초기 잉크 시스템 청소" in rewrite("아까부터 계속 청소중이라고만 떠요 고장난거 아님? T530").added
    assert "인쇄 품질 확인 시트" in rewrite("줄 그어진 종이 나왔는데 화면에서 뭘 고르라는거임 T830").added
    assert "이 표시를 초과하지" in rewrite("종이를 어디까지 채워야 되는지 모르겠어요 2805").added
    assert "사용 언어" in rewrite("화면 글씨가 영어라 하나도 못 읽겠어요 L2640").added
    assert "사용 언어" not in rewrite("와이파이 버튼 눌렀더니 영어만 잔뜩 나와요 뭐 골라요 T530").added
    assert "텍스트를 입력하는 방법" in rewrite("와이파이 비번에 느낌표 들어가는데 그건 어떻게 쳐요 L2640").added
    assert "support.brother.com/downloads" in rewrite("프로그램 깔라고 하는데 어디서 받는지 안 나와 있어요 L2464").added
    assert "2m 이하" in rewrite("usb 케이블 몇 미터까지 돼요").added
    assert "별도로 코드를 구입" in rewrite("박스에 전화선이 없던데 빠뜨린거 아니에요? T930").added

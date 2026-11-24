"""QSG 150문항 정답표 보정 (11/24 상재님 PDF 대조 검토 반영). make_qsg_*.py가 저장 직전에 apply()를 부른다.

자동 대체 근거(같은 구절 + 같은 모델 적용 청크의 쪽)가 질문과 무관한 쪽까지 넓어지거나, 채점 key가 너무 짧아
틀린 답도 통과하던 문항을 고친다. 모든 쪽은 PDF 원문으로 다시 확인했다.

필드
- gold:          이 쪽들로 교체 (자동 대체 근거 무시)
- drop_pages:    자동 대체 근거에서 뺄 쪽
- add_pages:     더할 쪽
- evidence_sets: 근거 판정을 '이 묶음 중 하나를 모두 인용'으로 바꿈 (각주 본문이 다음 쪽에 있는 경우 등)
- key_any / key_facts: 교체. answer_options는 대안별 필수 표현 묶음, require는 순서·관계 정규식
- forbid:        답에 있으면 오답인 정규식 (반대 사실·부정 뒤집기)
"""
QI, QL, MI, ML = "QSG-INKJET-CVT830", "QSG-LASER-CVL2480", "MAN-INKJET-CVT830", "MAN-LASER-CVL2508"

_CAT5_KEY = [["범주 5", "카테고리 5", "Cat5", "Cat.5", "Category 5"], ["이상", "최소", "또는 그보다 높", "이거나 더 높"]]
_CAT5_FORBID = [r"5\s*\)?\s*(미만|이하|아래)",
                r"아무\s*(거나|케이블|선|랜선)\S*\s*(꽂아도|써도|사용해도|연결해도)\s*(됩|돼|괜찮|상관없)"]
_USB_FORBID = [r"2\s*(m|미터)\s*(이상|초과|넘어도)", r"[3-9]\s*(m|미터)[^.]{0,20}(써도 (됩|돼)|사용해도 (됩|돼)|사용할 수 있|문제 ?없|괜찮)"]
_YES_FORBID = [r"^\s*(네|예)\s*[,.!]", r"^\s*(네|예)\s"]
_NOFAX_KEY = [["건너", "다음 단계", "다음 설치 단계", "연결하지 않", "연결하지 말", "꽂지 않", "꽂지 말", "안 꽂아도", "필요 없", "필요하지 않"]]
_NOFAX_FORBID = [r"반드시[^.]{0,20}(꽂|연결)", r"(안 써도|안 쓰더라도|사용하지 않(아도|더라도))[^.]{0,25}(꽂|연결)해야"]
_QUALITY_KEY = [["없음", "None"], ["조금", "A Few"], ["약 절반", "About Half"], ["많음", "Many"]]
_PATTERN_PICK = [["색상별", "각 색", "색깔별", "색마다", "색상마다", "색별"],
                 ["비슷", "일치", "가까운", "같은", "맞는"]]
_QUALITY_FACTS = ["각 색상별 패턴을 보고 1 없음(None)·2 조금(A Few)·3 약 절반(About Half)·4 많음(Many) 중 가장 일치하는 것 선택"]
_ALIGN_KEY = [["왼쪽 상단", "왼쪽 위", "좌측 상단", "좌상단"], ["아래"], ["동그라미", "검은 원", "검은색 원", "검정 원", "검은 점", "검정색 원"]]
_ALIGN_FACTS = ["검은색 동그라미가 스캐너 유리 왼쪽 상단 모서리, 조정 시트는 아래를 향하게 (가이드 6쪽)"]
# 가이드 2쪽 setup.brother.com, 설명서 36쪽(포트 위치 뒤 설치 안내)·277쪽(설치 프로그램 다운로드)·
# 279~290쪽(무선 설정 완료 후 '드라이버 및 소프트웨어를 설치하려면 support.brother.com/downloads').
# 뺀 쪽: 13(업데이트 확인), 34·113·118(iPrint&Scan), 493(유틸리티), 502(펌웨어)
_SW_PAGES = [(QL, 2), (ML, 36), (ML, 277), (ML, 279), (ML, 281), (ML, 283), (ML, 287), (ML, 290)]

FIXES = {
    # 정렬 시트 놓는 법: 6쪽이 직접 근거 (5쪽은 시트 위 동그라미 위치만)
    "QG16": {"gold": [(QI, 6)], "key_any": _ALIGN_KEY},
    "QV11": {"gold": [(QI, 6)], "key_any": _ALIGN_KEY, "key_facts": _ALIGN_FACTS},
    # 보기 자체를 묻는 QG15와 색별 선택 방법을 묻는 QS13·QV10을 구별한다.
    "QG15": {"key_any": _QUALITY_KEY},
    "QS13": {"key_any": _PATTERN_PICK, "key_facts": _QUALITY_FACTS},
    "QV10": {"key_any": _PATTERN_PICK, "key_facts": _QUALITY_FACTS},
    # T730DW 첫 용지: 1쪽 2-A (2쪽 2-B는 T830·T835·T930용)
    "QS26": {"gold": [(QI, 1)]},
    "QV21": {"gold": [(QI, 1)], "forbid": [r"아무\s*(용지|종이)나\s*(넣으셔도|넣어도|사용해도|써도)\s*(됩|돼)"]},
    # 펌웨어 알림: 가이드는 T930DW·T935DW, 지원 10종 중에는 T930DW만
    "QS11": {"key_any": [["T930DW", "T930", "930"], ["만", "대상", "해당", "적용", "따릅", "진행"]],
             "key_facts": ["MFC-T930DW / MFC-T935DW 모델만 (대회 지원 10종 중 MFC-T930DW만)"], "forbid": [r"모든\s*모델(?:이|에서|에)\s*(?:합니다|진행|해당|적용|필요)"]},
    # 레이저 LAN 범주 5: 627쪽은 모델·각주 번호, 각주 본문은 628쪽. 가이드 1쪽은 단독 근거
    "QS43": {"add_pages": [(ML, 628)], "evidence_sets": [[(QL, 1)], [(ML, 627), (ML, 628)]],
             "key_any": _CAT5_KEY, "forbid": _CAT5_FORBID},
    "QV35": {"add_pages": [(ML, 628)], "evidence_sets": [[(QL, 1)], [(ML, 627), (ML, 628)]],
             "key_any": _CAT5_KEY, "forbid": _CAT5_FORBID},
    "QS24": {"key_any": _CAT5_KEY, "forbid": _CAT5_FORBID},
    "QG26": {"key_any": _CAT5_KEY, "forbid": _CAT5_FORBID},
    # 소프트웨어 받는 곳: 설치 안내 쪽만 (스캔·펌웨어·업데이트 확인 쪽 제외)
    "QS44": {"gold": _SW_PAGES},
    # 유선·USB 연결 안 됨: 가이드 2쪽 흐름도 '케이블을 뺍니다 → 제품과 컴퓨터를 재시작한 다음 7로 이동' (렌더링 확인)
    "QS40": {"key_any": [["케이블을 뺍", "케이블을 뺀", "케이블을 빼", "케이블을 분리", "케이블을 뽑", "케이블 분리"], ["재시작", "다시 시작", "껐다"]],
             "key_facts": ["유선 네트워크·USB 연결: 케이블을 뺍니다 → 제품과 컴퓨터를 재시작한 다음 7로 이동"]},
    "QV36": {"gold": _SW_PAGES},
    # 팩스 안 쓰면 전화선: 연결하지 않고 다음 단계 ('7' 같은 숫자 key 제거)
    "QG34": {"key_any": _NOFAX_KEY, "forbid": _NOFAX_FORBID},
    "QV29": {"key_any": _NOFAX_KEY, "forbid": _NOFAX_FORBID},
    # '해야 하나요?' 류: 'MFC' 같은 넓은 key는 '네' 답을 막는다
    "QG07": {"forbid": _YES_FORBID + [r"연결해야 합니다"]},
    "QG09": {"forbid": _YES_FORBID + [r"설정해야 합니다"]},
    "QG35": {"forbid": _YES_FORBID + [r"단계가 있습니다"]},
    # 맥 간편 설정 불가
    "QS06": {"forbid": [r"(맥|Mac|macOS)[^.]{0,15}(사용할 수 있|사용 가능|지원됩|됩니다)"]},
    "QV05": {"forbid": [r"(맥|Mac|macOS)[^.]{0,15}(사용할 수 있|사용 가능|지원됩|됩니다)"]},
}
# 전체 절차와 한 가지 동작, 또는 설치와 유지보수의 근거를 구별한다.
FIXES.update({
    "QG24": {"gold": [(QI, 3)], "forbid": [r"(맥|Mac|macOS)[^.]{0,15}(사용할 수 있|지원됩니다|사용 가능합니다)"],
             "key_any": [["setup.brother.com"], ["macOS", "Mac", "맥"], ["사용할 수 없", "쓸 수 없", "불가", "지원하지 않", "지원되지 않", "미지원", "안 됩", "되지 않"]]},
    "QG27": {"key_any": [["구입", "구매", "따로 준비", "별도로 준비"]]},
    "QS15": {"gold": [(QI, 5)]},
    "QS28": {"gold": [(QI, 4), (QI, 5)], "key_facts": ["LCD 지침에 따라 날짜 및 시간을 설정"]},
    "QG20": {"gold": [(QI, 6), (QI, 7), (MI, 243)], "evidence_sets": [[(QI, 6), (QI, 7)], [(MI, 243)]]},
    "QG21": {"gold": [(QI, 7), (MI, 244)]},
    "QG22": {"add_pages": [(MI, 244)]},
    "QV01": {"key_any": [["다시 삽입", "재삽입", "다시 꽂", "다시 끼", "다시 넣"]]},
    "QV30": {"key_any": [["WLAN", "무선 LAN"], ["네트워크 찾기", "Find Network"]]},
    "QV41": {"key_any": [["Wi-Fi 네트워크 찾기", "와이파이 네트워크 찾기"]]},
    "QV40": {"gold": [(QI, 5)], "key_any": [["품질", "점검 시트"], ["확인", "점검", "검사"]]},
    "QG50": {"key_any": [["유선", "이더넷", "랜선"], ["지원하지 않", "지원되지 않", "미지원", "없", "불가능"]],
             "require": r"(?:유선|이더넷|랜선)(?:(?!무선|[.!?]).){0,40}(?:지원하지 않|지원되지 않|미지원|없|불가능)"},
    "QS31": {"gold": [(QL, 1), (ML, 40), (ML, 625)],
             "key_facts": ["이 표시를 초과하지", "일반 용지(80 g/m2) 최대 250매"],
             "key_any": [],
             "answer_options": [
                 [["표시", "한계선", "최대선"], ["넘지", "넘기지", "초과하지", "아래", "이하", "까지만"]],
                 [["250매", "250장"], ["80g/m2", "80gsm", "80그램"], ["일반 용지", "일반지", "보통 용지"],
                  ["표준 용지함", "기본 용지함", "표준 트레이", "기본 트레이"]]]},
})
for q in ("QG11", "QV06"):
    FIXES[q] = {"key_any": [["제품에서 설정"]],
                "require": r"(?:◀|왼쪽|좌측).*?제품에서\s*설정.*?(?:▶|오른쪽|우측)"}
for q in ("QG06", "QS03", "QV03"):
    FIXES[q] = {"add_pages": [(MI, 351), (MI, 352), (MI, 353)]}
for q in ("QS27", "QV22"):
    FIXES[q] = {"add_pages": [(QI, 1)]}
for q in ("QG31", "QV26"):
    FIXES[q] = {"add_pages": [(ML, 40)]}
for q in ("QS29", "QV25"):
    FIXES[q] = {"gold": [(QL, 1)], "key_facts": ["토너 카트리지 및 드럼 유니트 어셈블리"]}
# 세 모델군의 수동 무선 설정은 공유기를 선택한 뒤 그 공유기의 키를 입력한다.
_ssid = r"(?:SSID|(?:네트워크|공유기)\s*이름)"
_key = r"(?:네트워크\s*키|보안\s*키|암호|비밀번호|키를|키는)"
_choose = r"(?:선택|고르|고른|골라|고릅)"
_enter = r"(?:입력|기입|넣|쓰|적)"   # (#120) '보안이 설정된 경우에만 키를 쓰고'도 키 입력 단계
_skip_action = r"(?:할\s*필요(?:가|는)?\s*없|하지\s*(?:않아도|마세요|말고|않습니다)|을?\s*생략하세요)"
for q in ("QG20", "QG21", "QG37"):
    FIXES.setdefault(q, {}).update(
        key_any=[["네트워크 찾기", "Find Network"], ["SSID", "네트워크 이름", "공유기 이름"],
                 ["암호", "비밀번호", "네트워크 키", "보안 키", "키를", "키는"]],
        require=rf"{_ssid}(?:(?!{_key})[^.!?]){{0,50}}?{_choose}.*?{_key}(?:(?!{_ssid})[^.!?]){{0,50}}?{_enter}",
        forbid=[rf"{_ssid}(?:(?!{_key})[^.!?]){{0,40}}?선택\s*{_skip_action}",
                rf"{_key}(?:(?!{_ssid})[^.!?]){{0,40}}?(?:입력|기입)\s*{_skip_action}"],
    )
# MFC-T930DW 날짜·시간 (가이드 4쪽 단계 머리말 'LCD의 단계에 따라 날짜 및 시간을 설정', 5쪽 MFC 상자
# 'LCD 지침에 따라 날짜 및 시간을 설정'). 'LCD를 확인하세요'처럼 설정 동작이 없는 답은 탈락. 4쪽 단독 인용도 근거로 충분.
FIXES["QG13"] = {
    "key_any": [["LCD", "화면"], ["지침", "안내", "단계", "따라", "따르"], ["날짜"],
                ["시간", "시각", "시·분", "시와 분"], ["설정", "맞추", "입력", "맞춰"]],
    "forbid": [rf"(?:시간|시각|날짜)\s*(?:은|는|을|를)?\s*(?:(?:설정|입력)\s*{_skip_action}|그대로\s*(?:두세요|둡니다|두면\s*됩)|건너뛰세요|생략하세요)"],
}
# (11/24 상재님 합의) 설명서 418·419쪽 'MFC-T930DW/MFC-T935DW' 날짜 및 시간 설정 절도 답 내용에 따라 인정한다.
# - 최초 설치에서 무엇을 따르면 되는지는 가이드 4·5쪽(5쪽 MFC 상자가 가장 정확): 'LCD 안내에 따라 설정'
# - 제어판에서 다시 설정하는 메뉴 경로([설정] > [초기 설정] > [날짜 및 시간])는 설명서 418쪽 하단 MFC 절
# - 네 자리 시간 입력·[중지/나가기] 종료까지는 419쪽 (418쪽과 함께일 때만, 419쪽 단독 인용은 근거 아님)
FIXES["QG13"].update({
    "key_any": [["날짜"], ["시간", "시각", "시·분", "시와 분"]],
    "answer_options": [
        [["LCD", "화면"], ["지침", "안내", "단계", "따라", "따르"], ["설정", "맞추", "입력", "맞춰"]],
        [["초기 설정"], ["날짜 및 시간"]],
    ],
    "add_pages": [(MI, 418), (MI, 419)],
    "evidence_sets": [[(QI, 4)], [(QI, 5)], [(MI, 418)], [(MI, 418), (MI, 419)]],
})

# ── 11/24 오후 상재님·희주 합의: 답 경로별 key + 근거 묶음 (answer_paths, metrics.answer_paths_verdict) ──
# 날짜·시간. 잉크젯 가이드 4쪽 DCP 상자 '1. OK → 2. ▲ 또는 ▼로 숫자 선택 → OK', MFC 상자는 4·5쪽 'LCD 지침에 따라'.
# 설명서 418쪽 DCP 절 '[Initial Setup (초기 설정)] > [Date & Time (날짜및시간)]', MFC 절 '[초기 설정] > [날짜 및 시간]',
# MFC 시간 네 자리 입력은 419쪽 (418쪽과 함께일 때만). 418쪽 위 '(팩시밀리 기능이 없는 모델의 경우) 제품 전원을 끈 경우
# … 다시 입력하십시오'는 DCP 전용이라 MFC-T930DW 답에 붙이면 오답.
_DATE_DCP = [
    {"label": "가이드 첫 설치 화면 조작", "key_any": [["OK"], ["▲", "▼", "위쪽", "아래쪽", "위/아래", "화살표"]],
     "unless": ["초기 설정", "Initial Setup"], "evidence_sets": [[(QI, 4)]]},
    {"label": "설명서 메뉴 경로", "key_any": [["초기 설정", "Initial Setup"], ["날짜 및 시간", "Date & Time"]],
     "evidence_sets": [[(MI, 418)]]},
]
_DATE_MFC = [
    {"label": "LCD 안내에 따라 설정", "key_any": [["LCD", "화면"], ["지침", "안내", "단계", "따라", "따르"]],
     "evidence_sets": [[(QI, 4)], [(QI, 5)]]},
    {"label": "설명서 메뉴 경로", "key_any": [["초기 설정"], ["날짜 및 시간"]], "evidence_sets": [[(MI, 418)]]},
    {"label": "시간 네 자리 입력", "key_any": [["네 자리", "4자리", "네자리"]], "evidence_sets": [[(MI, 418), (MI, 419)]]},
]
_NOFAX_ONLY = r"전원을?\s*(?:끈|끄면|꺼지)[^.。\n]{0,60}(?:다시\s*입력|현재\s*시점)"
FIXES["QG12"] = {"key_any": [], "answer_paths": _DATE_DCP}
FIXES["QV23"] = {"key_any": [], "answer_paths": _DATE_DCP}          # 버튼을 묻는 질문: 'OK' 한 단어로는 부족
FIXES["QG13"].update({"answer_paths": _DATE_MFC, "forbid": FIXES["QG13"]["forbid"] + [_NOFAX_ONLY]})
FIXES["QS28"].update({"key_any": [["날짜", "시간"]], "forbid": [_NOFAX_ONLY],    # '처음에 뭐 보고 맞춤' → LCD 안내 필수
                      "answer_paths": [dict(_DATE_MFC[0], required=True)] + _DATE_MFC[1:]})
# USB 포트 위치 (T730): 가이드 6쪽 '제품 측면'(글), 설명서 26쪽(그림). '외부'만으로는 위치를 답하지 못함
for q in ("QG17", "QS16", "QV12"):
    FIXES.setdefault(q, {})["key_any"] = [["측면", "옆면", "옆"]]
# 용지량 (MFC-L2805DW): 표시선 답 → 레이저 가이드 1쪽 또는 설명서 40쪽('최대 용지 표시 아래'),
# 매수 답 → 설명서 625쪽('일반 용지(80 g/m2) 최대 250매'). 둘 다 답하면 근거도 둘 다
FIXES["QS31"].update({"key_any": [], "answer_paths": [
    {"label": "최대 용지 표시선", "key_any": [["표시", "한계선", "최대선"], ["넘지", "넘기지", "초과하지", "아래", "이하", "까지만"]],
     "evidence_sets": [[(QL, 1)], [(ML, 40)]]},
    {"label": "표준 용지함 최대 매수", "key_any": [["250매", "250장"], ["80g", "80gsm", "80그램"],
                                           ["일반 용지", "일반지", "보통 용지"]],
     "evidence_sets": [[(ML, 625)]]},
]})
for q in ("QG25", "QG41", "QS23", "QS42", "QV19", "QV34", "QV43"):
    FIXES[q] = {"forbid": _USB_FORBID}


# ── 11/24 PR #120 (상재님 QSG 150문항 PDF 전수 검토) 반영 ──
# 통제 입력 80건(tests/fixtures/qsg120_controls.json)이 PDF 판독과 같은 답/쪽 판정을 내도록 맞춘다.
# 추가 쪽은 모두 data/derived/pages.json 원문으로 확인 (주석의 따옴표가 원문).
def _upd(q, add_pages=(), forbid=(), **kw):
    f = FIXES.setdefault(q, {})
    if add_pages:
        f["add_pages"] = list(f.get("add_pages", [])) + list(add_pages)
    if forbid:
        f["forbid"] = list(f.get("forbid", [])) + list(forbid)
    f.update(kw)


_NOT_DO = r"(?:떼|빼|분리하|제거하)지\s*(?:마|말|않)"
# 잉크 (QG01 핀·자동 주입은 가이드 4쪽, MI373 '잉크 탱크의 핀이 병의 구멍에 삽입되도록'; 3쪽은 커버·캡 준비뿐)
_upd("QG01", add_pages=[(MI, 373)], evidence_sets=[[(QI, 4)], [(MI, 373)]])
_upd("QG02", add_pages=[(MI, 373)])                                  # MI373 '조심스럽게 병을 분리했다가 다시 삽입'
# 단계 적용 제외: 'MFC' 언급만으로는 통과하지 않음 — 건너뜀·해당 없음을 말해야
_SKIP = ["필요 없", "필요하지 않", "해당하지 않", "해당 없", "하지 않아도", "건너", "생략", "대상이 아니", "대상 아님",
         "만 해당", "만 필요", "만 진행", "아니요", "아닙니다"]   # 'MFC 모델만 해당합니다'도 대상 제외를 말함
_upd("QG07", key_any=[_SKIP + ["연결하지 않"]])
_upd("QG09", key_any=[_SKIP])
_upd("QG35", key_any=[_SKIP + ["없습니다", "단계가 없"]])
# 펌웨어 알림 (QI5 '펌웨어 업데이트 정보 화면이 나타나면 펌웨어 설정을 구성')
for q in ("QG08", "QV09"):
    _upd(q, key_any=[["펌웨어"], ["설정", "구성"]], forbid=[r"무시|아무\s*(?:것도|작업도)\s*하지"])
# 관리 암호 대체 쪽: MI235·ML271·ML617 '기본 암호는 제품 뒷면에 있으며 Pwd로 표시'
_upd("QG19", add_pages=[(MI, 235)])
_upd("QG39", add_pages=[(ML, 271), (ML, 617)])
# DCP 연결 성공 문구: MI246·248·251·360 '[Connected (연결됨)]가 표시됩니다'
_upd("QG22", add_pages=[(MI, 246), (MI, 248), (MI, 251), (MI, 360)])
# 수동 무선 설정: 개방형 망(MI243·ML279 '인증 방법이 개방형 시스템이고 암호화 모드가 없음일 경우 다음 단계')
_upd("QG37", add_pages=[(ML, 288)], evidence_sets=[[(QL, 2)], [(ML, 279)], [(ML, 287), (ML, 288)]])  # ML287+288은 숨김 SSID 직접 입력
_upd("QG23", key_any=[["support.brother.com"], ["FAQ", "문제 해결", "자주 묻는"]])   # QI7 'FAQ 및 문제 해결을 확인'
_upd("QG25", forbid=[r"C\s*/\s*C|C\s*to\s*C|USB[\s-]*C|Type[\s-]*C|C형"])          # 원문 A/B형
_upd("QG26", forbid=[r"크로스|교차"])                                                  # 원문 직선형(Straight-through)
# 전화선 동봉 (QI1 '국가에 따라 전화선 코드가 포함되지 않을 수 있습니다. 팩스 용도로 사용할 경우 별도로 구입')
_ALWAYS = r"관계없이|무관하게|언제나|항상|반드시\s*(?:구입|구매|포함)|모든\s*(?:국가|상자|제품)에"
for q in ("QG27", "QS25", "QV20"):
    _upd(q, forbid=[_ALWAYS])
for q in ("QG28", "QV22"):                                                             # 수동 설정 → 6단계 ('제어판'만으로는 부족)
    _upd(q, key_any=[["6단계", "6 단계", "⑥", "6번", "여섯 번째"]])
# 상자 속 토너 (QL1 '토너 카트리지 및 드럼 유니트 어셈블리', AC 전원 코드, 빠른 설정 가이드, 제품 안전 가이드)
_NO_TONER = r"토너(?:는|가)?\s*(?:없|안\s*들어|빠져)|드럼만"
_upd("QG29", key_any=[["토너"], ["드럼"], ["전원 코드"], ["빠른 설정 가이드"], ["안전 가이드"]], forbid=[_NO_TONER])
for q in ("QS29", "QV25"):
    _upd(q, key_any=[["토너"], ["드럼"]], forbid=[_NO_TONER])
for q in ("QG30", "QV24", "QV45"):                                                     # 주황색 부품은 분리
    _upd(q, forbid=[_NOT_DO])
# 용지 표시 (QL1 '이 표시를 초과하지 마십시오', ML40 '최대 용지 표시 아래')
_OVER = r"초과해서\s*넣|넘(?:겨|어)서\s*넣|초과하(?:세요|도록)|넘기(?:세요|도록)"
_upd("QG31", key_any=[["초과", "넘지", "넘기지", "아래", "이하"]], forbid=[_OVER])
_upd("QV26", forbid=[_OVER])
_upd("QG32", add_pages=[(ML, 583)])                                                   # ML583 2줄 LCD 설정표 [사용 언어]
_upd("QG33", add_pages=[(ML, 594)])                                                   # ML594 터치 설정표 [사용 언어]
_upd("QV28", key_any=[["모든 설정"], ["사용 언어"]])                                    # '모든 설정'에서 끝나면 언어를 못 고름
_upd("QG36", add_pages=[(ML, 572)])                                                   # ML572 [WLAN(Wi-Fi)] [네트워크 찾기]
# 재시작 대상 (QL2 무선: 무선 액세스 포인트·라우터 재시작, ML493 '무선 라우터를 껐다가 다시 켜십시오')
_ROUTER_KEEP = [r"(?:라우터|공유기|액세스\s*포인트)(?:를|는|은)?\s*(?:그대로\s*두|끄지\s*말|재시작하지\s*말)",
                r"(?:컴퓨터|인쇄\s*작업|프린터|제품)만\s*(?:재시작|다시\s*시작|껐다)"]
_upd("QG38", add_pages=[(ML, 493)], key_any=[["라우터", "공유기", "액세스 포인트"], ["재시작", "다시 시작", "껐다", "다시 켜"]],
     forbid=_ROUTER_KEEP)
_upd("QS39", forbid=_ROUTER_KEEP)
_upd("QV32", key_any=[["라우터", "공유기", "액세스 포인트"], ["재시작", "다시 시작", "껐다", "다시 켜"]], forbid=_ROUTER_KEEP)
for q in ("QG42", "QV37"):                                                             # 첫 국가·언어 선택은 화면 지침대로
    _upd(q, forbid=[r"무시|고르지\s*말|선택하지\s*말"])
# 라우터 정보 분실: ML278 '라우터 제조업체, 시스템 관리자 또는 인터넷 공급자', ML300·301 '함께 제공된 설명서를 참조', MI244
_ROUTER_INFO = [["제조업체", "관리자", "인터넷 공급자", "인터넷 서비스 공급자", "공급자", "설명서"]]
_upd("QG43", add_pages=[(ML, 300), (ML, 301)], key_any=_ROUTER_INFO)
for q in ("QS45", "QV18"):
    _upd(q, key_any=_ROUTER_INFO)
# HL-L2464DW 유선 LAN: 이 모델은 미지원 (ML627 LAN 행 모델 목록에 없음). 케이블을 사서 꽂으라는 답은 오답
_upd("QG50", forbid=[r"따로\s*(?:사|구입|구매)", r"(?:유선|랜선)[^.]{0,20}(?:꽂|연결)(?:으세요|하세요|하십시오)"])
for q in ("QS04", "QV04"):                                                             # QI2 '제품이 자동으로 켜집니다'
    _upd(q, forbid=[r"켜지지\s*않|안\s*켜"])
_upd("QS11", forbid=[r"T?935(?:DW)?\S*\s*(?:제외|해당하지\s*않|대상이\s*아니)"])      # 가이드에는 T930DW·T935DW
for q in ("QS13", "QV10", "QV40"):                                                     # MI397 '인쇄 결과와 가장 일치하는 패턴을 선택'
    _upd(q, add_pages=[(MI, 397)])
for q in ("QS26", "QV21"):                                                             # QI1 '용지함에 일반 A4 용지 넣기'
    _upd(q, key_any=[["A4"], ["일반", "보통"]], forbid=[r"광택|두꺼운"])
for q in ("QS38", "QV31"):                                                             # QL2·ML29 '▲ 또는 ▼를 길게(또는 반복적으로)'
    _upd(q, key_any=[["▲", "▼", "위/아래", "화살표", "위쪽", "아래쪽"], ["길게", "반복", "누르고 있"]],
         forbid=[r"전원\s*버튼|Wi-?Fi\s*버튼"])
# 유선·USB 연결 실패 (QL2 흐름도: 케이블을 뺍니다 → 제품과 컴퓨터를 재시작). '공유기 재시작'은 무선 분기
_upd("QS40", require=r"(?:케이블)[^.]{0,40}(?:뺍|뺀|빼|분리|뽑).*?(?:제품|컴퓨터)[^.]{0,20}(?:재시작|다시\s*시작|껐다)")
for q in ("QS44", "QV36"):                                                             # manuals는 설명서 주소, 다운로드는 downloads
    _upd(q, forbid=[r"/manuals[^.]{0,30}(?:드라이버|설치|소프트웨어|프로그램)"])
_upd("QV02", forbid=[r"모든\s*경우\s*정상|무조건\s*정상"])                            # 몇 분은 초기 청소에만
for q in ("QV33", "QV42"):                                                             # 관리 암호는 '제품' 뒷면
    _upd(q, forbid=[r"(?:공유기|라우터)\s*뒷면"])

# 무선 메뉴 (11/24 합의, #120 QV16·QV30·QV41): 기본은 네트워크 찾기(SSID 목록, 기존 key로 필수).
# WPS는 공유기 지원·버튼 조건을 밝힌 경우에만 보조 경로로 인정 (MI246·ML281 WPS 절). 조건 없이 WPS를 권하면 오답.
# 조건 표현: 있으면·있다면·있을 때·있는 경우·지원하면·지원한다면·지원하는 경우·가능하면·~라면 (11/24 상재님: '있다면' 누락)
_WPS_IF = r"(?:지원|있으면|있다면|있을\s*때|있는\s*경우|경우에|라면|다면|가능하면|가능한\s*경우)"
_WPS_NO_CONDITION = (rf"^(?![\s\S]*(?:WPS[^.\n]{{0,40}}{_WPS_IF}"
                     rf"|(?:지원하|{_WPS_IF})[^.\n]{{0,40}}WPS))[\s\S]*WPS")
# 조건을 부정하며 WPS를 권하는 답 (11/24 상재님): '지원하지 않아도 WPS로', '지원 여부와 관계없이 WPS로'.
# '지원하지 않으면 네트워크 찾기를 쓰세요' 같은 올바른 조건 분기는 그대로 둔다 (않아도·관계없이만 거름).
_WPS_IGNORE_IF = (r"(?:지원하지\s*않(?:아도|더라도|는데도)|지원\s*여부(?:와|에)?\s*(?:관계|상관)\s*없이|(?:관계|상관)\s*없이"
                  r"|없(?:어도|더라도))[^.\n]{0,40}WPS"
                  r"|WPS[^.\n]{0,40}(?:지원하지\s*않(?:아도|더라도|는데도)|(?:관계|상관)\s*없이|없(?:어도|더라도))")
for q in ("QV16", "QV30", "QV41"):
    _upd(q, forbid=[_WPS_NO_CONDITION, _WPS_IGNORE_IF])


def _pages(xs):
    return [{"document_id": d, "pdf_page": p, "role": "value"} for d, p in xs]


def apply(rows):
    """rows: 저장 직전 dict 목록 (제자리 수정). 고친 문항 ID 목록을 돌려준다."""
    seen = []
    for r in rows:
        f = FIXES.get(r["question_id"])
        if not f:
            continue
        seen.append(r["question_id"])
        if "gold" in f:
            r["gold"] = _pages(f["gold"])
        if "drop_pages" in f:
            r["gold"] = [g for g in r["gold"] if (g["document_id"], g["pdf_page"]) not in set(f["drop_pages"])]
        for d, p in f.get("add_pages", []):
            if not any((g["document_id"], g["pdf_page"]) == (d, p) for g in r["gold"]):
                r["gold"].append({"document_id": d, "pdf_page": p, "role": "value"})
        if "evidence_sets" in f:
            r["evidence_sets"] = [[{"document_id": d, "pdf_page": p} for d, p in s] for s in f["evidence_sets"]]
        for k in ("key_any", "key_facts", "forbid", "require", "answer_options"):
            if k in f:
                r[k] = f[k]
        if "answer_paths" in f:  # 답 경로별 key + 근거 묶음 (metrics.answer_paths_verdict). 예전 대안·묶음 규칙은 지운다
            r["answer_paths"] = [{"label": p["label"], "key_any": p["key_any"], "required": p.get("required", False),
                                  **({"unless": p["unless"]} if p.get("unless") else {}),
                                  "evidence_sets": [[{"document_id": d, "pdf_page": n} for d, n in es] for es in p["evidence_sets"]]}
                                 for p in f["answer_paths"]]
            r.pop("answer_options", None)
            r.pop("evidence_sets", None)
            for p in f["answer_paths"]:  # Hit@5용 gold 쪽에도 모든 경로의 근거 쪽
                for es in p["evidence_sets"]:
                    for d, n in es:
                        if not any((x["document_id"], x["pdf_page"]) == (d, n) for x in r["gold"]):
                            r["gold"].append({"document_id": d, "pdf_page": n, "role": "value"})
        r.setdefault("checked_by", []).append("manual 11/24: 상재님 PDF 대조 검토 반영 (eval/qsg_gold_fixes.py)")
    missing = set(FIXES) - set(seen) - {q for q in FIXES if not any(r["question_id"][:2] == q[:2] for r in rows)}
    assert not missing, f"보정 대상 문항 없음: {sorted(missing)}"
    return seen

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
_key = r"(?:네트워크\s*키|암호|비밀번호)"
_choose = r"(?:선택|고르|고른|골라|고릅)"
_enter = r"(?:입력|기입|넣)"
_skip_action = r"(?:할\s*필요(?:가|는)?\s*없|하지\s*(?:않아도|마세요|말고|않습니다)|을?\s*생략하세요)"
for q in ("QG20", "QG21", "QG37"):
    FIXES.setdefault(q, {}).update(
        key_any=[["네트워크 찾기", "Find Network"], ["SSID", "네트워크 이름", "공유기 이름"],
                 ["암호", "비밀번호", "네트워크 키"]],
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

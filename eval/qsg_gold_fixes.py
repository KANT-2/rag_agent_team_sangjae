"""QSG 150문항 정답표 보정 (11/24 상재님 PDF 대조 검토 반영). make_qsg_*.py가 저장 직전에 apply()를 부른다.

자동 대체 근거(같은 구절 + 같은 모델 적용 청크의 쪽)가 질문과 무관한 쪽까지 넓어지거나, 채점 key가 너무 짧아
틀린 답도 통과하던 문항을 고친다. 모든 쪽은 PDF 원문으로 다시 확인했다.

필드
- gold:          이 쪽들로 교체 (자동 대체 근거 무시)
- drop_pages:    자동 대체 근거에서 뺄 쪽
- add_pages:     더할 쪽
- evidence_sets: 근거 판정을 '이 묶음 중 하나를 모두 인용'으로 바꿈 (각주 본문이 다음 쪽에 있는 경우 등)
- key_any / key_facts: 교체
- forbid:        답에 있으면 오답인 정규식 (반대 사실·부정 뒤집기)
"""
QI, QL, MI, ML = "QSG-INKJET-CVT830", "QSG-LASER-CVL2480", "MAN-INKJET-CVT830", "MAN-LASER-CVL2508"

_CAT5_KEY = [["범주 5", "카테고리 5", "Cat5", "CAT5", "Cat 5", "CAT 5", "Category 5"]]
_CAT5_FORBID = [r"5\s*\)?\s*(미만|이하|아래)",
                r"아무\s*(거나|케이블|선|랜선)\S*\s*(꽂아도|써도|사용해도|연결해도)\s*(됩|돼|괜찮|상관없)"]
_USB_FORBID = [r"2\s*(m|미터)\s*(이상|초과|넘어도)", r"[3-9]\s*(m|미터)[^.]{0,20}(써도 (됩|돼)|사용해도 (됩|돼)|사용할 수 있|문제 ?없|괜찮)"]
_YES_FORBID = [r"^\s*(네|예)\s*[,.!]", r"^\s*(네|예)\s"]
_NOFAX_KEY = [["건너", "다음 단계", "다음 설치 단계", "연결하지 않", "연결하지 말", "꽂지 않", "꽂지 말", "안 꽂아도", "필요 없", "필요하지 않"]]
_NOFAX_FORBID = [r"반드시[^.]{0,20}(꽂|연결)", r"(안 써도|안 쓰더라도|사용하지 않(아도|더라도))[^.]{0,25}(꽂|연결)해야"]
_QUALITY_KEY = [["없음", "None"], ["조금", "A Few"], ["약 절반", "About Half"], ["많음", "Many"]]
_QUALITY_FACTS = ["각 색상별 패턴을 보고 1 없음(None)·2 조금(A Few)·3 약 절반(About Half)·4 많음(Many) 중 가장 일치하는 것 선택"]
_ALIGN_KEY = [["왼쪽 상단", "왼쪽 위"], ["아래"]]
_ALIGN_FACTS = ["검은색 동그라미가 스캐너 유리 왼쪽 상단 모서리, 조정 시트는 아래를 향하게 (가이드 6쪽)"]
# 가이드 2쪽 setup.brother.com, 설명서 36쪽(포트 위치 뒤 설치 안내)·277쪽(설치 프로그램 다운로드)·
# 279~290쪽(무선 설정 완료 후 '드라이버 및 소프트웨어를 설치하려면 support.brother.com/downloads').
# 뺀 쪽: 13(업데이트 확인), 34·113·118(iPrint&Scan), 493(유틸리티), 502(펌웨어)
_SW_PAGES = [(QL, 2), (ML, 36), (ML, 277), (ML, 279), (ML, 281), (ML, 283), (ML, 287), (ML, 290)]

FIXES = {
    # 정렬 시트 놓는 법: 6쪽이 직접 근거 (5쪽은 시트 위 동그라미 위치만)
    "QG16": {"gold": [(QI, 6)], "key_any": _ALIGN_KEY},
    "QV11": {"gold": [(QI, 6)], "key_any": _ALIGN_KEY, "key_facts": _ALIGN_FACTS},
    # 품질 확인 시트 선택지: 네 가지 모두
    "QG15": {"key_any": _QUALITY_KEY},
    "QS13": {"key_any": _QUALITY_KEY, "key_facts": _QUALITY_FACTS},
    "QV10": {"key_any": _QUALITY_KEY, "key_facts": _QUALITY_FACTS},
    # T730DW 첫 용지: 1쪽 2-A (2쪽 2-B는 T830·T835·T930용)
    "QS26": {"gold": [(QI, 1)]},
    "QV21": {"gold": [(QI, 1)], "forbid": [r"아무\s*(용지|종이)나\s*(넣으셔도|넣어도|사용해도|써도)\s*(됩|돼)"]},
    # 펌웨어 알림: 가이드는 T930DW·T935DW, 지원 10종 중에는 T930DW만
    "QS11": {"key_facts": ["MFC-T930DW / MFC-T935DW 모델만 (대회 지원 10종 중 MFC-T930DW만)"], "forbid": [r"모든 모델"]},
    # 레이저 LAN 범주 5: 627쪽은 모델·각주 번호, 각주 본문은 628쪽. 가이드 1쪽은 단독 근거
    "QS43": {"add_pages": [(ML, 628)], "evidence_sets": [[(QL, 1)], [(ML, 627), (ML, 628)], [(ML, 628)]],
             "key_any": _CAT5_KEY, "forbid": _CAT5_FORBID},
    "QV35": {"add_pages": [(ML, 628)], "evidence_sets": [[(QL, 1)], [(ML, 627), (ML, 628)], [(ML, 628)]],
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
    "QG24": {"forbid": [r"(맥|Mac|macOS)[^.]{0,15}(사용할 수 있|사용 가능|지원됩)"]},
}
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
        for k in ("key_any", "key_facts", "forbid"):
            if k in f:
                r[k] = f[k]
        r.setdefault("checked_by", []).append("manual 11/24: 상재님 PDF 대조 검토 반영 (eval/qsg_gold_fixes.py)")
    missing = set(FIXES) - set(seen) - {q for q in FIXES if not any(r["question_id"][:2] == q[:2] for r in rows)}
    assert not missing, f"보정 대상 문항 없음: {sorted(missing)}"
    return seen

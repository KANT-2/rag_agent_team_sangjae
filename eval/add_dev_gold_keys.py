"""DEV·확인용(holdout)·연습(practice) 정답표 44문항에 자동 채점 key_any(+forbid)를 넣는다 (11/24, 희주).

사용: python eval/add_dev_gold_keys.py   (eval/{dev,holdout,practice}_gold.jsonl 제자리 갱신, 다시 돌려도 같은 결과)

원칙 (QSG 150문항 검토에서 배운 것)
- 모든 표현은 정답 쪽 PDF 원문에서 확인한 값·용어다 (data/derived/pages.json 대조, 쪽은 주석).
- 비교는 metrics.py가 NFKC·대시 통일·공백 제거·대소문자 무시로 한다 ('920W'='920 W', 'Wi‑Fi'='Wi-Fi').
- 숫자는 단위까지 넣는다 ('0°C'는 '40°C' 안에도 있으므로 '0°C ~'·'0°C에서'처럼 경계를 둔다).
- 예/아니요 질문은 forbid로 부정 뒤집기('불가능', '지원하지 않')를 막는다. metrics.py가 forbid를 지원한다.
- 절차형은 핵심 동작 2~3개를 각각 요구한다 (한 낱말만 있으면 통과하던 문제).
- 거부형(no_evidence) 문항에는 key를 넣지 않는다.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
W = lambda n: [f"{n} W", f"{n}W"]          # 원문 '약 920 W' / '약 16W' 표기 차이
KG = lambda n: [f"{n} kg", f"{n}kg"]
MB = lambda n: [f"{n} MB", f"{n}MB"]
SHEETS = lambda n: [f"{n}매", f"{n} 매", f"{n}장", f"{n} 장"]
# answer_paths·gold용 근거 쪽 (gold에는 role=value, evidence_sets에는 문서·쪽만)
def _LASER(page, ref=False):
    d = {"document_id": "MAN-LASER-CVL2508", "pdf_page": page}
    return d if ref else {**d, "role": "value"}


YES_FORBID = [r"불가능", r"지원하지 않", r"지원되지 않", r"되지 않습니다", r"할 수 없"]

KEYS = {
    # ── DEV (공식 공개 10문항) ──
    "DEV-01": {"key_any": [["잉크젯"]]},                                             # 잉크젯 p456 프린터 유형 잉크젯
    "DEV-02": {"key_any": [["전자사진"]]},                                           # 레이저 p622 전자사진 레이저 프린터
    "DEV-03": {"key_any": [W(920)]},                                                 # p622 피크 약 920 W
    "DEV-04": {"key_any": [["0°C ~", "0°C~", "0 °C ~", "0 °C~", "0°C에서", "0 °C에서", "0℃", "0도"],
                           ["40°C", "40 °C", "40℃", "40도"]],
               # 공백을 지우고 비교하므로 '10°C~'에도 '0°C~'가 들어 있다 → 0이 아닌 시작 온도는 오답
               "forbid": [r"(?<![\d.])[1-9]\d*(?:\.\d+)?\s*(?:°C|℃|°|도)\s*(?:~|에서|부터)"]},   # p624 보관 0°C ~ 40°C
    "DEV-05": {"key_any": [W(270)]},                                                 # p622 인쇄(저소음 모드) 25 °C에서 약 270 W
    "DEV-06": {"key_any": [["MFC-L2805DW"], ["HL-L2464DW"],
                           ["지원하지 않", "지원되지 않", "미지원", "없", "해당하지 않", "포함되지 않"]]},  # p627 LAN 목록
    "DEV-07": {"key_any": [KG("10.1"), KG("11.4")],                                  # p623
               "forbid": [r"HL-L2464DW[^.\n]{0,20}11\.4", r"DCP-L2640DW[^.\n]{0,20}10\.1"]},  # 값 뒤바뀜
    "DEV-08": {"key_any": [["208 mm", "208mm"], ["207.4 mm", "207.4mm"]]},           # p625 팩스
    # ── 확인용 H01~H12 ──
    "H01": {"key_any": [SHEETS(150)]},                                               # 잉크젯 p61·p459 최대 150매 (80gsm 일반 용지)
    "H02": {"key_any": [["터치스크린"], ["2.7인치", "2.7 인치", "67.5"]],
            "forbid": [r"터치스크린이 아닙", r"터치스크린이 아니"]},                   # p622 2.7인치(67.5 mm) TFT 컬러 터치스크린
    "H03": {"key_any": [MB(128)]},                                                   # p622
    "H04": {"key_any": [MB(256)]},                                                   # p622
    "H05": {"key_any": [["창을 통해", "창으로", "탱크 창", "탱크의 창"],
                        ["다시 채", "채우", "보충"]]},                                 # 잉크젯 p304 [잉크 부족]: 창으로 잔량 확인, 최소 라인 이하면 다시 채움
    "H06": {"key_any": [["전면 커버"], ["녹색 잠금 레버", "잠금 레버"], ["새 드럼"]]},  # 레이저 p513 드럼 유니트 교체
    "H07": {"key_any": [["Wi-Fi Direct"],
                        ["Brother Mobile Connect", "연결?", "Connect?", "푸시 버튼", "수동", "SSID"]]},  # 잉크젯 p255·257
    "H08": {"key_any": [["수신 설정"], ["수신 모드"],
                        ["팩스만", "팩스/전화", "팩스전화", "외부 TAD", "수동"]]},       # 레이저 p173 [팩스] > [수신 설정] > [수신 모드]
    "H09": {"key_any": [["양면"], ["가능", "됩니다", "지원"]], "forbid": YES_FORBID},  # p625·627 자동 양면 인쇄 예
    "H10": {"key_any": [KG("10.1")]},                                                # p623
    "H11": {"key_any": [W(16)]},                                                     # 잉크젯 p456 DCP-T830DW/T835DW 복사 약 16W
    "H12": {"key_any": [["업소버", "흡수 상자"], ["교체"], ["고객 서비스", "서비스 센터", "대리점"]]},  # 잉크젯 p299 [InkBox Full]
    # ── 연습 P01~P20 ──
    "P01": {"key_any": [SHEETS(50)],                                                 # 레이저 p624 ADF 최대 50매
            "forbid": [r"(?<!\d)[1-9]50\s*(?:매|장)"]},                                # '250매'(용지함) 안의 '50매' 오인 방지
    "P02": {"key_any": [W(920)]},
    "P03": {"key_any": [W(490)]},                                                    # p622→623 복사 MFC-L2885DW 약 490 W
    "P04": {"key_any": [["전면 커버"], ["녹색 잠금 레버", "잠금 레버"], ["새 토너", "새 카트리지"]]},  # 레이저 p510 "새 토너 카트리지" (답은 "새 카트리지"로 줄이기도 함)
    "P05": {"key_any": [["3.0W", "3.0 W"]]},                                         # 잉크젯 p456 DCP-T830DW 대기 약 3.0W
    "P06": {"key_any": [["플러그"], ["용지함"], ["걸린 용지", "걸린 종이"]]},                      # 잉크젯 p318 용지 걸림 1~4단계
    "P07": {"key_any": [["SSID", "네트워크 이름"], ["네트워크 키", "암호", "비밀번호"]]},  # 잉크젯 p243·244 제어판 설정 마법사
    "P08": {"key_any": [["최소 라인", "최소"], ["다시 채", "채우", "보충"]]},          # 잉크젯 p372
    "P09": {"key_any": [["49 dB", "49dB"]]},                                         # 레이저 p624 LpAm = 49 dB (A)
    "P10": {"key_any": [["팩스만", "팩스 전용"], ["팩스/전화", "팩스전화"], ["수동"]]},  # 잉크젯 p176 수신 모드
    "P11": {"key_any": [["Mopria", "Brother Mobile Connect"]], "forbid": YES_FORBID},  # 레이저 p439
    "P12": {"key_any": [["인쇄 품질", "품질 확인", "품질 점검"], ["프린트 헤드", "인쇄 헤드", "헤드 청소", "노즐"]]},                 # 잉크젯 p347·348
    "P13": {"key_any": [KG("11.8")]},                                                # p623
    "P14": {"key_any": [SHEETS(20)]},                                                # 잉크젯 p458 ADF 최대 20매
    "P16": {"key_any": [["베이스 패드"], ["청소", "닦"]]},                            # 잉크젯 p393 "청소합니다" / "닦아서"
    # 11/24 상재님 제안·팀 합의(#126 논의): '인쇄 대기열에 걸린 작업'은 PC 대기열 삭제가 기본 정답(레이저 p496
    # '실패한 인쇄 작업이 컴퓨터의 인쇄 대기열에 남아 있을 경우 삭제'). 본체 [중지/나가기](p78)만 안내하면 부분 답.
    # 두 방법을 모두 설명하면 각 설명에 맞는 쪽을 함께 인용해야 근거 통과.
    "P17": {"key_any": [], "gold": [_LASER(78), _LASER(496)], "answer_paths": [
        {"label": "PC 인쇄 대기열에서 삭제", "required": True,
         "key_any": [["컴퓨터", "PC", "Windows", "윈도우", "Mac", "control printers", "장치 및 프린터", "프린터 및 스캐너"],
                     ["삭제", "취소"]],
         "evidence_sets": [[_LASER(496, ref=True)]]},
        {"label": "본체 [중지/나가기]", "key_any": [["중지/나가기", "Stop/Exit"]],
         "evidence_sets": [[_LASER(78, ref=True)]]}]},
    "P18": {"key_any": [["뒷면"], ["Pwd"]]},                                         # 레이저 p532·619
    "P19": {"key_any": [["기계"], ["다시 켜", "껐다", "끄고", "재시작"]]},             # 레이저 p443·444 [스캔 불가] 기계적 문제 → 껐다 켜기
    "P20": {"key_any": [["뒷면 커버"], ["양면 용지함"]]},                             # 레이저 p444 [양면 비활성화]
}
NOTE = "kixxuya 11/24: key_any·forbid를 정답 쪽 PDF 원문으로 확인 (eval/add_dev_gold_keys.py)"

seen = set()
for name in ("dev", "holdout", "practice"):
    path = ROOT / f"{name}_gold.jsonl"
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in rows:
        k = KEYS.get(r["question_id"])
        if r["type"] != "answerable":
            assert k is None, r["question_id"]
            continue
        assert k, f"key 없음: {r['question_id']}"
        seen.add(r["question_id"])
        r["key_any"] = k["key_any"]
        if "forbid" in k:
            r["forbid"] = k["forbid"]
        else:
            r.pop("forbid", None)
        for field in ("answer_paths",):  # 답 경로별 근거 짝 채점 (metrics.answer_paths_verdict)
            if field in k:
                r[field] = k[field]
            else:
                r.pop(field, None)
        if "gold" in k:  # 허용 근거 쪽을 바꾸는 문항만 (기존 gold의 다른 필드는 유지)
            r["gold"] = k["gold"]
        r["checked_by"] = [c for c in r.get("checked_by", []) if "eval/add_dev_gold_keys.py" not in c] + [NOTE]
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
assert seen == set(KEYS), set(KEYS) - seen
print(len(seen), "문항 key 저장")

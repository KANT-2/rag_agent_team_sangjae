"""증상형·짜증형·모델 생략 50문항 (QV01~QV50) 정답표 자동 검증.

'아니 그 색깔이 잘 안 보인다니까'처럼 용어 없이 증상만, 앞 대화를 전제하거나, 모델을 빼먹는 질문.
질문마다 정답이 되는 사실은 하나. 정답표 검증은 make_qsg_user_gold.py와 같다:
1) 정답 쪽에 원문 구절이 있고 그 청크가 질문 모델에 적용되는지 (모델 생략 문항은 모델 조건 없음) — 아니면 ERROR
2) 4개 문서 전체에서 같은 구절(+ALT 구절, 원문 대조한 것)이 있는 쪽을 전부 대체 근거로
"""
import json, sys, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qsg_gold_fixes import apply as apply_fixes

QI, QL, MI = "QSG-INKJET-CVT830", "QSG-LASER-CVL2480", "MAN-INKJET-CVT830"
A, N, O = "answerable", "no_evidence", "out_of_scope"
KEY_RESEAT = ["다시 삽입", "재삽입", "다시 꽂", "다시 끼", "분리"]
NO = ["사용할 수 없", "불가", "지원하지", "안 됩", "되지 않", "쓸 수 없"]

rows = [
 # ── 잉크젯 가이드 (증상·짜증) ──
 ("잉크병 꽂아놨는데 아무리 기다려도 하나도 안 줄어드는데요 T830", ["DCP-T830DW"], [(QI,4)], ["병을 분리했다가 다시 삽입"], [KEY_RESEAT]),
 ("아까부터 계속 청소중이라고만 떠요 고장난거 아님? T530", ["DCP-T530DW"], [(QI,4)], ["몇 분 정도 소요"], [["몇 분"]]),
 ("전화선 꽂으라는데 뒤에 구멍이 두 개라 어디다 하라는건지 모르겠네 T930", ["MFC-T930DW"], [(QI,2)], ["LINE이 표시된 콘센트"], [["LINE"]]),
 ("전원선 꽂자마자 지 혼자 켜졌는데 원래 이래요? T730", ["DCP-T730DW"], [(QI,2)], ["제품이 자동으로 켜집니다"], [["자동"]]),
 ("맥북에서 설정 앱 아무리 해도 안 되는데요 T830", ["DCP-T830DW"], [(QI,3)], ["macOS에서는 사용할 수 없습니다"], [NO]),
 ("QR 뜨고 나서 뭘 누르라는 건지 하나도 모르겠어요 T930", ["MFC-T930DW"], [(QI,3)], ["[제품에서 설정]"], [["제품에서 설정"]]),
 ("처음 켰더니 Set up? 어쩌구 영어로 뜨는데 컴퓨터 없이 하려면 T530", ["DCP-T530DW"], [(QI,3)], ["Set up using LCD"], [["Set up using LCD", "LCD를사용해", "LCD를 사용해", "LCD를 사용하여"]]),
 ("잉크병 빼는데 잉크가 막 흘러서 손에 다 묻었어요 어떻게 빼야돼요 T835", ["DCP-T835DW"], [(QI,4)], ["노즐을 천천히 당기면서"], [["천천히"]]),
 ("펌웨어 뭐시기 화면 뜨는데 이거 해야돼요? T930", ["MFC-T930DW"], [(QI,5)], ["펌웨어 설 정을 구성"], [["펌웨어"]]),
 ("줄 그어진 종이 나왔는데 화면에서 뭘 고르라는거임 T830", ["DCP-T830DW"], [(QI,5)], ["About Half"], [["약 절반", "조금", "많음", "A Few", "About Half", "Many"]]),
 ("아니 그 맞추는 종이를 스캐너에 어떻게 놓냐고요 T930", ["MFC-T930DW"], [(QI,5)], ["왼쪽 상단 모서리에 검은색 동그라미"], [["왼쪽 상단", "왼쪽 위", "왼쪽"]]),
 ("뒤를 아무리 봐도 USB 꽂을 데가 없는데요 T730", ["DCP-T730DW"], [(QI,6)], ["제품 측면에서 올바른 포"], [["측면", "옆", "외부"]]),
 ("랜선 꽂을 구멍이 겉에는 안 보여요 T830", ["DCP-T830DW"], [(QI,6)], ["제품 안쪽에 보"], [["안쪽", "내부"]]),
 ("관리 화면 들어가려니까 비번 내놓으라는데 그런거 정한 적 없거든요 T835", ["DCP-T835DW"], [(QI,6)], ["기본 암호는 제품 뒷면"], [["뒷면"]]),
 ("와이파이 연결된 건지 안 된 건지 어떻게 알아요 T830", ["DCP-T830DW"], [(QI,7)], ["Connected"], [["Connected", "연결됨"]]),
 ("와이파이 버튼 눌렀더니 영어만 잔뜩 나와요 뭐 골라요 T530", ["DCP-T530DW"], [(QI,7)], ["Find Network"], [["Find Network", "네트워크 찾기"]]),
 ("공유기 이름 고르는 데까지 어떻게 가요 MFC-T930DW", ["MFC-T930DW"], [(QI,7)], ["Wi-Fi 네트워크 찾기"], [["Wi-Fi 네트워크 찾기"]]),
 ("와이파이 이름도 비번도 모르는데 그럼 어쩌라고요 T930", ["MFC-T930DW"], [(QI,6)], ["라우터 제조업체에 문의"], [["관리자", "제조업체"]]),
 ("집에 굴러다니는 usb선 3미터짜리 써도 돼요? T830", ["DCP-T830DW"], [(QI,1)], ["2m 이하의 USB 2.0"], [["2m", "2 m", "2미터"]]),
 ("박스에 전화선이 없던데 빠뜨린거 아니에요? T930", ["MFC-T930DW"], [(QI,1)], ["전화선 코드가 포함되지 않을 수"], [["국가", "구입", "구매", "포함되지"]]),
 ("처음에 종이 아무거나 넣으면 되는거죠? T730", ["DCP-T730DW"], [(QI,1)], ["일반 A4 용지"], [["A4"]]),
 ("가이드에 수동 설정 고르면 어디로 가라는거예요 T530", ["DCP-T530DW"], [(QI,3)], ["6 단계로 이동합니다"], [["6단계", "6 단계", "⑥", "제어판"]]),
 ("날짜 맞추라고 뜨는데 버튼이 뭐가 뭔지 하나도 T730", ["DCP-T730DW"], [(QI,4)], ["OK 를 눌러서 날짜 및 시간을 설정"], [["OK"]]),
 # ── 레이저 가이드 ──
 ("토너 넣으려는데 주황색 그거 꼭 빼야돼요? L2605", ["DCP-L2605DW"], [(QL,1)], ["주황색 부품을 분리"], [["주황", "분리", "빼"]]),
 ("박스 열었는데 토너가 따로 안 보여요 어디 들어있어요 L2464", ["HL-L2464DW"], [(QL,1)], ["토너 카트리지 및 드럼 유니트", "AC 전원 코드"], [["드럼"]]),
 ("종이를 어디까지 채워야 되는지 모르겠어요 2805", ["MFC-L2805DW"], [(QL,1)], ["이 표시를 초과하지"], [["표시", "넘", "초과"]]),
 ("화면 글씨가 영어라 하나도 못 읽겠어요 L2640", ["DCP-L2640DW"], [(QL,2)], ["[사용 언어]", "[초기 설정]"], [["사용 언어"]]),
 ("터치되는 화면인데 언어 바꾸는 게 아무리 찾아도 없어요 L2885", ["MFC-L2885DW"], [(QL,2)], ["[모든 설정]", "[사용 언어]"], [["모든 설정"]]),
 ("팩스 안 쓸건데 전화선 그냥 안 꽂아도 되는거죠? L2805", ["MFC-L2805DW"], [(QL,2)], ["팩스 기능을 사용하지 않을 경우"], [["건너", "다음 단계", "안 꽂아도", "연결하지 않", "하지 않아도", "필요 없", "않아도", "됩니다"]]),
 ("와이파이 잡는 메뉴 대체 어디 숨어있어요 L2805", ["MFC-L2805DW"], [(QL,2)], ["[WLAN(Wi-Fi)]", "[네트워크 찾기]"], [["WLAN"]]),
 ("와이파이 비번에 느낌표 들어가는데 그건 어떻게 쳐요 L2640", ["DCP-L2640DW"], [(QL,2)], ["길게(또는 반복적으로) 눌러"], [["길게", "반복", "누르고 있"]]),
 ("와이파이가 계속 안 붙어요 몇 번을 해도 L2464", ["HL-L2464DW"], [(QL,2)], ["라우터를", "재시작합니다"], [["재시작", "다시 시작", "껐다", "다시 켜"]]),
 ("웹 설정 들어가는데 처음 비번이 뭐냐고요 L2605", ["DCP-L2605DW"], [(QL,2)], ["제품 뒷면에 있으며"], [["뒷면"]]),
 ("usb선 긴 거 쓰면 안 돼요? L2885", ["MFC-L2885DW"], [(QL,1)], ["2m 이하의 USB 2.0"], [["2m", "2 m", "2미터"]]),
 ("인터넷선 집에 있는 아무거나 꽂아도 됨? L2805", ["MFC-L2805DW"], [(QL,1)], ["카테고리 5(이상)"], [["5"]]),
 ("프로그램 깔라고 하는데 어디서 받는지 안 나와 있어요 L2464", ["HL-L2464DW"], [(QL,2)], ["setup.brother.com에서 Brother 소프트웨어"], [["setup.brother.com", "support.brother.com"]]),
 ("처음 켰더니 나라를 고르라고 나오는데요 L2640", ["DCP-L2640DW"], [(QL,1)], ["국가 또는 언어를 설정해야 할 수"], [["국가", "언어", "지침"]]),
 # ── 설명서 증상형 (질문 예시 그대로) ──
 ("아니 그 색깔이 잘 안 보인다니까요 T830", ["DCP-T830DW"], [(MI,397)], ["인쇄 품질 점검 시트"], [["품질", "청소", "헤드", "노즐", "점검 시트"]]),
 ("글씨가 자꾸 삐뚤게 번져서 나와요 T530", ["DCP-T530DW"], [(QI,5)], ["인쇄 정렬"], [["정렬"]]),
 ("처음 잉크 넣고 뽑았는데 색이 이상하게 나와요 T730", ["DCP-T730DW"], [(QI,5)], ["초기 잉크 시스템 청소가 완료되면 인쇄 품질 확인"], [["품질", "청소"]]),
 ("아니 와이파이 연결하는 그거 어디서 누르냐고요 930", ["MFC-T930DW"], [(QI,7)], ["Wi-Fi 네트워크 찾기"], [["Wi-Fi 네트워크 찾기", "Wi-Fi"]]),
 # ── 모델 생략 (공통 사실) ──
 ("기본 비밀번호 대체 어디 적혀있는 거예요", [], [(QI,6)], ["기본 암호는 제품 뒷면"], [["뒷면"]]),
 ("usb 케이블 몇 미터까지 돼요", [], [(QI,1)], ["2m 이하의 USB 2.0"], [["2m", "2 m", "2미터"]]),
 ("잉크 처음 넣고 나면 청소한다고 기다리라는데 얼마나 걸려요", [], [(QI,4)], ["몇 분 정도 소요"], [["몇 분"]]),
 ("토너 처음 넣을 때 주황색 뭐 빼라던데 그거 뭐예요", [], [(QL,1)], ["주황색 부품을 분리"], [["주황"]]),
 ("와이파이 제대로 연결되면 화면에 뭐라고 떠요", [], [(QI,7)], ["Connected"], [["Connected", "연결됨"]]),
 # ── 범위 밖·근거 없음 ──
 ("L2625 와이파이가 안 잡혀요", None, [], [], []),
 ("T536 잉크가 안 내려가요", None, [], [], []),
 ("처음 설치하러 기사님이 오는 거예요? T830", ["DCP-T830DW"], [], [], []),
 ("처음부터 끝까지 설치하는데 몇 시간 걸려요 L2805", ["MFC-L2805DW"], [], [], []),
]
# 설명서가 다른 말로 같은 사실을 적은 곳 (원문 대조): 문항 번호 → (구절[모두], 제한 쪽(None=전체))
ALT = {
    1: (["병을 분리했다가 다시 삽입"], None),
    12: (["USB 포트는 그림과 같이 제품 외부"], None),
    13: (["USB 및 이더넷 포트는 제품 내부"], None),
    16: (["Find Network (네트워크 찾기)"], None),
    23: (["Date & Time (날짜및시간)]를 선택"], [(MI, 418)]),
    27: (["[사용 언어]"], None),
    31: (["누르고 있거나 반복해서 눌러"], None),
    32: (["무선 라우터를 껐다가 다시 켜십시오"], None),
    35: (["카테고리 5(이상) 이중 나선 케이블"], None),
    36: (["support.brother.com/downloads", "소프트웨어"], None),  # 펌웨어 다운로드(p502) 제외
    38: (["프린트 헤드"], [(MI, 347), (MI, 348), (MI, 379), (MI, 381), (MI, 382)]),  # 인쇄 품질 문제 표·헤드 청소
    39: (["인쇄 정렬"], None),
    46: (["[연결됨]"], None),
    18: (["SSID", "제조업체"], [(MI, 244)]),   # MFC 무선 마법사 절: 모르면 라우터 제조업체·관리자 문의
    40: (["초기 잉크 시스템 청소"], [(QI, 4)]),           # 처음 잉크 후 초기 청소 (가이드 7단계)
}
sq = lambda s: re.sub(r"\s+", "", s)
chunks = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
out, errors, report = [], [], []
for i, (q, prods, gold, phrases, key) in enumerate(rows, 1):
    qid = f"QV{i:02d}"
    if not gold:
        out.append({"question_id": qid, "question": q, "type": O if prods is None else N, "products": prods or [],
                    "gold": [], "key_facts": [], "key_any": []})
        continue
    alt_phr, alt_pages = ALT.get(i, (None, None))
    applies = lambda c: all(m in c["applicable_models"] for m in prods)
    main_ok = lambda c: all(sq(p) in sq(c["quote_text"]) for p in phrases) and applies(c)
    def ok(c):
        if main_ok(c):
            return True
        if not alt_phr or not applies(c):
            return False
        if alt_pages and (c["document_id"], c["pdf_page"]) not in alt_pages:
            return False
        return all(sq(p) in sq(c["quote_text"]) for p in alt_phr)
    for d, p in gold:
        if not any(main_ok(c) for c in chunks if c["document_id"] == d and c["pdf_page"] == p):
            errors.append(f"{qid} 정답 쪽 {d} p{p}에 구절 {phrases} (모델 {prods}) 없음")
    if alt_pages:
        for d, p in alt_pages:
            if not any(ok(c) for c in chunks if c["document_id"] == d and c["pdf_page"] == p):
                errors.append(f"{qid} ALT 쪽 {d} p{p}에 구절 {alt_phr} 없음")
    pages = sorted({(c["document_id"], c["pdf_page"]) for c in chunks if ok(c)})
    alts = [x for x in pages if x not in gold]
    report.append(f"{qid} 정답 {[(d[:3]+d[4:7], p) for d, p in gold]} + 대체 {len(alts)} {[(d[:3]+d[4:7], p) for d, p in alts][:12]}")
    out.append({"question_id": qid, "question": q, "type": A, "products": prods,
                "gold": [{"document_id": d, "pdf_page": p, "role": "value"} for d, p in gold + alts],
                "key_facts": phrases + (alt_phr or []), "key_any": key, "labeled_by": "kixxuya",
                "checked_by": ["auto: 구절·모델 적용 확인, 같은 구절 쪽 전수 대체 근거"]})
sys.stdout.reconfigure(encoding="utf-8")
print("\n".join(report))
if errors:
    print("\nERROR\n" + "\n".join(errors)); sys.exit(1)
print("보정:", apply_fixes(out))
# 모델을 생략한 문항(QV42~QV46)은 점수에서 뺀다 — 공식 질문은 모두 모델명을 포함 (11/25, eval/model_named.py)
from model_named import has_model_name, named_only  # noqa: E402
print("모델명 없어 제외:", [r["question_id"] for r in out if not has_model_name(r["question"])])
out = named_only(out)
with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(out), "문항 저장")

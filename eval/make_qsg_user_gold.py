"""단순 사실형 50문항 (QS01~QS50) 정답표 자동 검증.

질문마다 PDF 원문 구절(phrase)을 정하고
1) 정답 쪽(가이드)에 그 구절이 있고, 그 청크가 질문 모델에 적용되는지 확인 — 아니면 ERROR로 멈춤
2) 4개 문서 전체에서 같은 구절이 있고 질문 모델에 적용되는 청크의 쪽을 모두 대체 근거로 추가
비교는 공백을 지운 글자열로 한다 (가이드 추출문의 '합니다 .' 같은 띄어쓰기 차이 무시).
"""
import json, sys, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qsg_gold_fixes import apply as apply_fixes

QI, QL = "QSG-INKJET-CVT830", "QSG-LASER-CVL2480"
A, N, O = "answerable", "no_evidence", "out_of_scope"

# (질문, 모델, 정답 문서·쪽(가이드), 원문 구절[모두 있어야 함], 채점 key_any)
rows = [
 # ── 잉크젯 가이드 ──
 ("DCP-T830DW 잉크병을 처음 꽂을 때 무슨 소리가 나나요?", ["DCP-T830DW"], [(QI,4)], ["딸깍 소리가 납니다"], [["딸깍"]]),
 ("DCP-T530DW 초기 잉크 시스템 청소는 얼마나 걸려요?", ["DCP-T530DW"], [(QI,4)], ["몇 분 정도 소요"], [["몇 분"]]),
 ("MFC-T930DW 전화선 코드는 어떤 표시가 있는 콘센트에 꽂나요?", ["MFC-T930DW"], [(QI,2)], ["LINE이 표시된 콘센트"], [["LINE"]]),
 ("DCP-T730DW 처음에 전원 코드를 연결하면 어떻게 되나요?", ["DCP-T730DW"], [(QI,2)], ["제품이 자동으로 켜집니다"], [["자동으로 켜"]]),
 ("DCP-T835DW 간편 설정은 어느 사이트에서 하나요?", ["DCP-T835DW"], [(QI,3)], ["setup.brother.com"], [["setup.brother.com"]]),
 ("DCP-T830DW 간편 설정은 macOS에서도 쓸 수 있나요?", ["DCP-T830DW"], [(QI,3)], ["macOS에서는 사용할 수 없습니다"], [["사용할 수 없","불가","쓸 수 없","지원하지","안 됩","되지 않"]]),
 ("MFC-T930DW 제어판에서 설정할 때 QR 코드 화면 다음에 나오는 화면은?", ["MFC-T930DW"], [(QI,3)], ["[제품에서 설정]"], [["제품에서 설정"]]),
 ("DCP-T530DW 제어판에서 직접 설정할 때 고르는 메뉴는?", ["DCP-T530DW"], [(QI,3)], ["Set up using LCD"], [["Set up using LCD","LCD를사용해","LCD를 사용해","LCD를 사용하여"]]),
 ("DCP-T730DW 잉크가 자동으로 안 채워지면 어떻게 하나요?", ["DCP-T730DW"], [(QI,4)], ["병을 분리했다가 다시 삽입"], [["다시 삽입","재삽입","다시 꽂","다시 끼"]]),
 ("DCP-T835DW 잉크병을 뺄 때 노즐은 어떻게 당기나요?", ["DCP-T835DW"], [(QI,4)], ["노즐을 천천히 당기면서"], [["천천히"]]),
 ("펌웨어 업데이트 알림 설정 단계는 어떤 모델만 하나요? MFC-T930DW 기준으로요", ["MFC-T930DW"], [(QI,5)], ["MFC-T935DW 모델만"], [["MFC-T930DW"], ["만"]]),
 ("DCP-T830DW 인쇄 품질 확인 시트를 인쇄하려면 어떤 버튼을 누르나요?", ["DCP-T830DW"], [(QI,5)], ["시작 을 누릅니다", "인쇄 품질 점검 시트가 인쇄"], [["시작"]]),
 ("DCP-T530DW 인쇄 품질 확인에서 LCD로 고르는 선택지는 무엇인가요?", ["DCP-T530DW"], [(QI,5)], ["About Half"], [["약 절반","About Half"]]),
 ("MFC-T930DW 정렬 조정 시트의 검은색 동그라미는 시트 어디에 있나요?", ["MFC-T930DW"], [(QI,5)], ["왼쪽 상단 모서리에 검은색 동그라미"], [["왼쪽 상단","왼쪽 위"]]),
 ("DCP-T730DW 처음 설치할 때 인쇄 정렬 조정은 필수인가요?", ["DCP-T730DW"], [(QI,5)], ["인쇄 정렬 조정 ( 권장 )"], [["권장"]]),
 ("DCP-T730DW USB 포트는 제품 어디에 있나요?", ["DCP-T730DW"], [(QI,6)], ["제품 측면에서 올바른 포"], [["측면","옆"]]),
 ("DCP-T830DW 유선 네트워크 포트는 어디에 있나요?", ["DCP-T830DW"], [(QI,6)], ["제품 안쪽에 보"], [["안쪽","내부"]]),
 ("DCP-T835DW 기본 암호는 제품 어디에 있나요?", ["DCP-T835DW"], [(QI,6)], ["기본 암호는 제품 뒷면"], [["뒷면"]]),
 ("DCP-T530DW 기본 암호는 어떤 글자로 표시되어 있나요?", ["DCP-T530DW"], [(QI,6)], ["Pwd"], [["Pwd"]]),
 ("DCP-T830DW 무선 설정에 성공하면 LCD에 무엇이 표시되나요?", ["DCP-T830DW"], [(QI,7)], ["Connected"], [["Connected","연결됨"]]),
 ("MFC-T930DW 수동 무선 설정에서 고르는 메뉴는?", ["MFC-T930DW"], [(QI,7)], ["Wi-Fi 네트워크 찾기"], [["Wi-Fi 네트워크 찾기"]]),
 ("DCP-T530DW 수동 무선 설정에서 고르는 메뉴는?", ["DCP-T530DW"], [(QI,7)], ["Find Network"], [["Find Network","네트워크 찾기"]]),
 ("DCP-T830DW 권장 USB 케이블 길이는?", ["DCP-T830DW"], [(QI,1)], ["2m 이하의 USB 2.0"], [["2m","2 m","2미터"]]),
 ("DCP-T835DW 유선 LAN 케이블은 범주 몇 이상이어야 하나요?", ["DCP-T835DW"], [(QI,1)], ["범주 5 이상"], [["5"]]),
 ("MFC-T930DW 전화선 코드가 상자에 없으면 어떻게 하나요?", ["MFC-T930DW"], [(QI,1)], ["별도로 코드를 구입해야"], [["구입","구매","준비"]]),
 ("DCP-T730DW 처음 용지함에 넣는 용지는 무엇인가요?", ["DCP-T730DW"], [(QI,1)], ["일반 A4 용지"], [["A4"]]),
 ("DCP-T530DW 빠른 설정 가이드에서 '수동 설정'을 고르면 몇 단계로 가나요?", ["DCP-T530DW"], [(QI,3)], ["6 단계로 이동합니다"], [["6단계","6 단계","⑥"]]),
 ("MFC-T930DW 처음 설정할 때 날짜와 시간은 무엇을 따라 설정하나요?", ["MFC-T930DW"], [(QI,5)], ["LCD 지침에 따라 날짜 및 시간을 설정"], [["LCD"]]),
 # ── 레이저 가이드 ──
 ("HL-L2464DW 상자에 토너는 어떤 형태로 들어 있나요?", ["HL-L2464DW"], [(QL,1)], ["토너 카트리지 및 드럼 유니트", "AC 전원 코드"], [["드럼"]]),
 ("DCP-L2605DW 토너와 드럼을 처음 설치할 때 분리하는 부품은 무슨 색인가요?", ["DCP-L2605DW"], [(QL,1)], ["주황색 부품"], [["주황"]]),
 ("MFC-L2805DW 처음 용지를 넣을 때 무엇을 넘지 말아야 하나요?", ["MFC-L2805DW"], [(QL,1)], ["이 표시를 초과하지"], [["표시"]]),
 ("DCP-L2640DW 국가/언어 선택은 언제만 하나요?", ["DCP-L2640DW"], [(QL,1)], ["초기 설정만 해당"], [["초기 설정","처음"]]),
 ("DCP-L2640DW 언어 변경은 어떤 메뉴에서 하나요?", ["DCP-L2640DW"], [(QL,2)], ["[사용 언어]", "[초기 설정]"], [["사용 언어"]]),
 ("MFC-L2885DW 터치스크린에서 언어 변경은 어떤 메뉴로 들어가나요?", ["MFC-L2885DW"], [(QL,2)], ["[모든 설정]", "[사용 언어]"], [["모든 설정"], ["사용 언어"]]),
 ("MFC-L2805DW 빠른 설정 가이드의 전화선 연결 단계는 어떤 모델에 해당하나요?", ["MFC-L2805DW"], [(QL,2)], ["전화선 연결 (MFC 모델의 경우)"], [["MFC"]]),
 ("MFC-L2805DW 수동 무선 설정 메뉴 경로는?", ["MFC-L2805DW"], [(QL,2)], ["[WLAN(Wi-Fi)]", "[네트워크 찾기]"], [["WLAN"], ["네트워크 찾기"]]),
 ("MFC-L2885DW 터치스크린에서 수동 무선 설정은 무엇을 누르나요?", ["MFC-L2885DW"], [(QL,2)], ["[Wi-Fi 네트워크 찾기]"], [["Wi-Fi 네트워크 찾기"]]),
 ("DCP-L2640DW 네트워크 키를 입력할 때 문자는 어떻게 고르나요?", ["DCP-L2640DW"], [(QL,2)], ["길게(또는 반복적으로) 눌러"], [["길게","반복"]]),
 ("HL-L2464DW 무선 연결이 안 되면 먼저 무엇을 재시작하나요?", ["HL-L2464DW"], [(QL,2)], ["라우터를", "재시작합니다"], [["라우터","액세스 포인트"]]),
 ("MFC-L2805DW 유선이나 USB 연결이 안 되면 먼저 어떻게 하나요?", ["MFC-L2805DW"], [(QL,2)], ["케이블을 뺍니다"], [["케이블"]]),
 ("DCP-L2605DW 기본 암호는 제품 어디에 있나요?", ["DCP-L2605DW"], [(QL,2)], ["제품 뒷면에 있으며"], [["뒷면"]]),
 ("MFC-L2885DW 권장 USB 케이블 길이는?", ["MFC-L2885DW"], [(QL,1)], ["2m 이하의 USB 2.0"], [["2m","2 m","2미터"]]),
 ("MFC-L2805DW 네트워크 케이블은 카테고리 몇 이상인가요?", ["MFC-L2805DW"], [(QL,1)], ["카테고리 5(이상)"], [["5"]]),
 ("HL-L2464DW Brother 소프트웨어는 어디서 받나요?", ["HL-L2464DW"], [(QL,2)], ["setup.brother.com에서 Brother 소프트웨어"], [["setup.brother.com"]]),
 ("DCP-L2640DW 공유기 SSID와 네트워크 키를 모르면 누구에게 물어보나요?", ["DCP-L2640DW"], [(QL,2)], ["라우터제조업체에 문의"], [["관리자","제조업체"]]),
 # ── 범위 밖·근거 없음 ──
 ("DCP-L2625DW 언어 변경 방법은?", [], [], [], []),
 ("MFC-T935DW 펌웨어 업데이트 알림 설정은?", [], [], [], []),
 ("MFC-L2806DW 전화선 연결 방법은?", [], [], [], []),
 ("DCP-T730DW 빠른 설정 가이드대로 설치하면 총 몇 분 걸리나요?", ["DCP-T730DW"], [], [], []),
 ("HL-L2464DW 설치 기사 방문은 어떻게 신청하나요?", ["HL-L2464DW"], [], [], []),
]

UNFRIENDLY = """T830 잉크병 꽂을때 무슨 소리남?
530 처음 잉크 청소 얼마나 걸림
T930 전화선 어디 꽂음
T730 전원 꽂으면 그냥 켜짐?
T835 간편설정 사이트 주소
맥북인데 T830 간편설정 됨?
T930 QR 화면 다음에 뭐 나옴
T530 앱 말고 프린터에서 바로 설정하는 메뉴 뭐임
T730 잉크가 안 들어가는데요
T835 잉크병 뺄 때 노즐 어떻게 빼요
펌웨어 알림 설정 그거 930만 하는거임?
T830 품질 확인 시트 뭐 눌러야 나옴
T530 품질체크 시트 보고 뭘 고르라는거
T930 정렬 시트 동그라미 어디있음
T730 정렬 조정 꼭 해야됨?
730 usb 꽂는데 어디
T830 랜선 꽂는데 어딨음
T835 기본비번 어디 써있음
T530 기본 비번 표시 뭐라고 돼있음
T830 와파 연결되면 화면에 뭐 뜸
T930 와이파이 수동 메뉴 이름
T530 와파 수동으로 할때 메뉴 뭐
T830 usb선 몇미터
T835 랜선 범주 몇
T930 전화선 안들어있는데요
T730 처음에 종이 뭐 넣음
T530 수동설정 고르면 몇단계로 가라는거
T930 날짜시간 처음에 뭐 보고 맞춤
L2464 박스에 토너 어떻게 들어있음
L2605 토너 넣을때 떼는거 무슨색
2805 종이 얼마나 넣어도 됨
L2640 국가 언어 선택 언제함
L2640 언어 어디서 바꿈
L2885 영어로 나옴 한국어 어케
L2805 전화선 연결 단계 이거 무슨 모델용임
L2805 와이파이 수동 메뉴 경로
L2885 터치화면 와파 수동 뭐 누름
L2640 와파 비번 입력할때 문자 어케 고름
L2464 와파 안됨 뭐 재시작함
L2805 유선 usb 연결 안됨
L2605 기본비번 어디
2885 usb선 길이
L2805 랜선 카테고리 몇
L2464 소프트웨어 어디서 받음
L2640 공유기 ssid 모름
L2625 언어 바꾸는법
T935 펌웨어 알림
L2806 전화선
T730 설치 총 몇분 걸림
L2464 설치기사 부르는법""".splitlines()
assert len(UNFRIENDLY) == len(rows)
# 같은 질문에 대한 설명서 쪽 표현(원문 대조): 문항 번호 → (대체 구절[모두 있어야 함], 채점 key 첫 묶음에 더할 표현)
ALT = {
    16: (["USB 포트는 그림과 같이 제품 외부"], ["외부"]),            # 설명서 p26 (T530·T730)
    17: (["USB 및 이더넷 포트는 제품 내부"], []),                    # 설명서 p26 (T830·T835·T930)
    39: (["무선 라우터를 껐다가 다시 켜십시오"], []),                 # 설명서 p493
    43: (["카테고리 5(이상) 이중 나선 케이블"], []),                  # 설명서 p627 LAN 각주 3 (v4.8 연결)
    28: (["[날짜 및 시간]를 선택합니다", "[날짜]를 선택합니다"], ["날짜 및 시간"]),       # MFC 메뉴 경로 (설명서 p418)
    38: (["누르고 있거나 반복해서 눌러"], []),                     # 설명서 p29 텍스트 입력
    44: (["support.brother.com/downloads"], ["support.brother.com"]),  # 설명서: 드라이버·소프트웨어 다운로드
    45: (["라우터 제조업체, 시스템 관리자"], []),                  # 설명서 p278·p286
}
sq = lambda s: re.sub(r"\s+", "", s)
chunks = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
out, errors, report = [], [], []
for i, (plain, prods, gold, phrases, key) in enumerate(rows, 1):
    qid = f"QS{i:02d}"
    q = UNFRIENDLY[i - 1]
    if not gold:
        t = O if not prods else N
        out.append({"question_id": qid, "question": q, "type": t, "products": prods, "gold": [], "key_facts": [], "key_any": [], "question_plain": plain})
        continue
    alt_phr, alt_key = ALT.get(i, (None, []))
    def main_ok(c):
        return all(sq(p) in sq(c["quote_text"]) for p in phrases) and all(m in c["applicable_models"] for m in prods)
    def ok(c):
        return main_ok(c) or bool(alt_phr and all(sq(p) in sq(c["quote_text"]) for p in alt_phr)
                                  and all(m in c["applicable_models"] for m in prods))
    if alt_key:
        key = [key[0] + alt_key] + key[1:]
    for d, p in gold:
        if not any(main_ok(c) for c in chunks if c["document_id"] == d and c["pdf_page"] == p):
            errors.append(f"{qid} 정답 쪽 {d} p{p}에 구절 {phrases} (모델 {prods} 적용) 없음")
    pages = sorted({(c["document_id"], c["pdf_page"]) for c in chunks if ok(c)})
    alts = [x for x in pages if x not in gold]
    report.append(f"{qid} 정답 {[(d[:3]+d[4:7], p) for d, p in gold]} + 대체 {[(d[:3]+d[4:7], p) for d, p in alts]}")
    out.append({"question_id": qid, "question": q, "type": A, "products": prods,
                "gold": [{"document_id": d, "pdf_page": p, "role": "value"} for d, p in gold + alts],
                "key_facts": phrases + (alt_phr or []), "key_any": key, "question_plain": plain, "labeled_by": "kixxuya",
                "checked_by": ["auto: 구절·모델 적용 확인, 같은 구절 쪽 전수 대체 근거"]})
print("\n".join(report))
if errors:
    print("\nERROR\n" + "\n".join(errors)); sys.exit(1)
print("보정:", apply_fixes(out))
with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(out), "문항 저장")

"""Brother 4종 400문항 정답표(eval/brother400_gold.jsonl) 보정 (11/24, 희주).

사용: python eval/fix_brother400_gold.py   (제자리 갱신, 다시 돌려도 같은 결과)

400문항 원본(직접 만든 질문 세트 brother_manual_rag_questions.md)과 1:1로 맞춘 정답표를 PDF 원문으로 다시 보고
확인된 오류만 고친다. 질문·순서·문항 수는 바꾸지 않는다 (거절 문항은 eval/brother_refusal_gold.jsonl에 따로).

1. 근거 쪽 오류 (data/derived/pages.json 원문 확인)
   - MI-V27 ADF 몇 장: 64쪽은 넣는 방법뿐 → '최대 20매'는 458쪽, 적용 모델·80gsm 조건은 459쪽
   - MI-V07 품질 확인 후 청소: 397쪽은 품질 확인 시작, 청소를 시작하는 조작은 398쪽 → 398쪽 필수
2. key가 원문 표기와 어긋나 맞는 답을 떨어뜨리던 것
   - QL-V10·QL-S04: 레이저 가이드 1쪽 원문 '카테고리 5(이상)' → '5(이상)'도 인정 ('이상'은 계속 필수)
   - MI-V46: 운반 원문 '기울이거나 뒤집지 마십시오' → '기울이거나'·'뒤집지'도 인정
3. 대회 범위 표시 contest_scope (app.products.extract_products 기준, 문항 유형은 바꾸지 않음)
   - in: 대상 10종만 또는 모델 언급 없음 / mixed: 대상 모델과 범위 밖 형제 모델이 함께 나옴
   - out: 범위 밖 모델만 나옴. 단 '~'로 적은 모델 범위는 사이에 대상 모델이 있을 수 있어 mixed로 본다 (ML-S46)
   PDF 독해 세트로는 400문항 모두 정답형이고, 대회 기준 채점에서 mixed는 대상 모델 부분만, out은 거절이 정답이다.
4. 11/24 400문항 원문 감사 반영 (data/derived/pages.json·PDF 그림 대조)
   - ML-V33: 레이저 528쪽은 [기기 정보] > [부품 수명]에서 토너·드럼을 고른다. '토너 상태'는 PDF 4종 어디에도 없음 → 참고 답 수정, forbid
   - ML-S46: 수치만 맞히면 모델과 무게를 바꿔 적어도 통과 → 대상 모델 무게 짝을 require (623쪽: L2805 11.6kg, L2885 11.8kg)
   - MI-V29: 봉투를 용지함에 넣는 4·5단계(인쇄면 아래, 조정대)는 잉크젯 42쪽 → 근거 쪽에 42 추가
   - ML-V23: 원문 메뉴 이름이 [지연된 팩스] → key에 '지연된 팩스' 인정
   - QI-S04: 원문 '범주 5 이상'인데 범주 key가 없어 범주 3을 적어도 통과 → '5 이상' 묶음 필수
   - QI-V30: 수동 연결 2~4단계(네트워크 찾기·SSID·네트워크 키)는 잉크젯 가이드 7쪽 → 7쪽 근거 필수 (6쪽만으로는 부족)
   - QI 단계 이름: PDF 글자는 BrotherNum 글꼴 a~m이지만 화면에는 ❶~⑬으로 보인다 → 질문·참고 답의 'f단계'를 '6단계'로
   - QL-S32: '뒤쪽/앞쪽' 표시는 1단계가 아니라 3단계(전원 코드 연결) 그림에 있다 → 전제가 틀린 질문을 원문대로 고쳐 씀
   질문 문구는 단계 이름(QI)과 전제 오류(QL-S32)만 바꾸고 ID·순서·문항 수는 그대로 둔다.
5. 11/24 채점기 검증 (공식 채점처럼 인용 앞 5개만 본다)
   - ML-S09: 근거 묶음이 두 모델군 절차 6쪽(521~526) 전부라 5개 인용으로는 통과할 수 없었다 →
     2줄 LCD 절차(521 [드럼 도트 인쇄] + 523 마른 면봉) 또는 터치스크린 절차(523 [드럼 도트 인쇄] + 525 마른 면봉)
"""
import re
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.products import extract_products  # noqa: E402
import b400_repairs_mi_s
from model_named import named_only, write_jsonl
import b400_repairs_mi_v
import b400_repairs_ml_s
import b400_repairs_ml_v
import b400_repairs_qi
import b400_repairs_ql

PATH = ROOT / "eval" / "brother400_gold_all.jsonl"   # 전체 200문항 (생성기 입력·규칙 테스트용)
NAMED = ROOT / "eval" / "brother400_gold.jsonl"      # 점수용: 질문에 모델명이 있는 문항만 (eval/model_named.py)
MI, ML, QL = "MAN-INKJET-CVT830", "MAN-LASER-CVL2508", "QSG-LASER-CVL2480"
NOTE = "kixxuya 11/24: PDF 원문 대조 보정 (eval/fix_brother400_gold.py)"


def pages(*xs):
    return [{"document_id": d, "pdf_page": p, "role": "value"} for d, p in xs]


def replace_group(groups, old_first, new_group):
    out = [new_group if g and g[0] == old_first else g for g in groups]
    assert out != groups or new_group in groups, (old_first, groups)
    return out


CAT5 = ["5 이상", "5이상", "5(이상)", "5 (이상)", "Cat5 이상", "Cat 5 이상", "CAT5 이상"]
QI = "QSG-INKJET-CVT830"


def ev(*xs):
    return [[{"document_id": d, "pdf_page": p} for d, p in xs]]


def add_group(groups, new_group):
    return groups if new_group in groups else groups + [new_group]


def letter_steps(text):
    """잉크젯 가이드 단계 표시 a~m(BrotherNum 글꼴) → 화면에 보이는 숫자 1~13."""
    return re.sub(r"(?<![A-Za-z0-9-])([a-m])(?=\s*단계)", lambda m: str(ord(m.group(1)) - 96), text) if text else text


def fix_letter_steps(g):
    g.update(question=letter_steps(g["question"]), reference_answer=letter_steps(g.get("reference_answer")))


# 무게 짝 (623쪽 대상 모델만): 모델 번호 뒤 60자 안에 다른 무게(10.x·11.x) 없이 그 모델의 무게가 오거나,
# '2805와 2885는 각각 11.6kg, 11.8kg'처럼 모델 둘 다음에 같은 순서로 무게 둘이 와야 한다. 순서를 뒤집으면 탈락
_NW = r"(?:(?!1[01]\.[0-9]).)"  # 다른 무게를 건너뛰지 않는 한 글자
S46_PAIRS = ("(?:"
             rf"(?=.*?2805{_NW}{{0,60}}?11\.6(?![0-9]))(?=.*?2885{_NW}{{0,60}}?11\.8(?![0-9]))"
             rf"|2805{_NW}{{0,80}}?2885{_NW}{{0,80}}?11\.6(?![0-9]){_NW}{{0,20}}?11\.8(?![0-9])"
             rf"|2885{_NW}{{0,80}}?2805{_NW}{{0,80}}?11\.8(?![0-9]){_NW}{{0,20}}?11\.6(?![0-9])"
             ")")

FIXES = {
    "B4-MI-V27": lambda g: g.update(gold=pages((MI, 458), (MI, 459)),
                                    evidence_sets=[[{"document_id": MI, "pdf_page": 458}]]),
    "B4-MI-V07": lambda g: g.update(gold=pages((MI, 397), (MI, 398)),
                                    evidence_sets=[[{"document_id": MI, "pdf_page": 398}]]),
    "B4-QL-S04": lambda g: g.update(key_any=replace_group(g["key_any"], "5 이상", CAT5)),
    "B4-MI-V46": lambda g: g.update(key_any=replace_group(
        g["key_any"], "수평", ["수평", "평평", "기울이지", "기울이거나", "뒤집지"])),
    # (상재님 검토) 잉크젯 p456: 컬러 70노즐×3 = T530 계열, 210노즐×3 = T730 이상. 값을 뒤집은 답도 통과하던 것 →
    # 모델과 수치를 짝으로 요구. 사이에 다른 모델 이름이 끼면 짝으로 보지 않는다 (순서는 자유).
    "B4-MI-S02": lambda g: g.update(require=(
        r"(?=.*?530(?:(?!730|830|930).){0,40}?(?<![0-9])70(?![0-9]))"
        r"(?=.*?730(?:(?!530).){0,40}?(?<![0-9])210(?![0-9]))")),
    # (상재님 검토) 케이블 규격은 레이저 설명서 627쪽 LAN 행 + 628쪽 각주 3도 뒷받침 → 가이드 1쪽 또는 627+628쪽
    "B4-QL-V10": lambda g: g.update(
        key_any=replace_group(g["key_any"], "5 이상", CAT5),
        gold=pages((QL, 1), (ML, 627), (ML, 628)),
        evidence_sets=[[{"document_id": QL, "pdf_page": 1}],
                       [{"document_id": ML, "pdf_page": 627}, {"document_id": ML, "pdf_page": 628}]]),
    "B4-ML-S09": lambda g: g.update(evidence_sets=ev((ML, 521), (ML, 523)) + ev((ML, 523), (ML, 525))),
    # --- 11/24 400문항 원문 감사 ---
    "B4-ML-V33": lambda g: g.update(
        reference_answer="[기기 정보] > [부품 수명]에서 [토너] 또는 [드럼]을 고르면 남은 수명이 대략 표시됩니다. "
                         "터치스크린 모델은 [부품 수명]에서 드럼 수명이 보이고, [토너 수명]을 누르면 토너 수명이 보입니다.",
        forbid=[r"토너\s*상태"]),
    "B4-ML-S46": lambda g: g.update(require=S46_PAIRS),
    "B4-MI-V29": lambda g: g.update(gold=pages((MI, 41), (MI, 42)), evidence_sets=ev((MI, 42))),
    "B4-ML-V23": lambda g: g.update(key_any=replace_group(g["key_any"], "지연 팩스", ["지연 팩스", "지연된 팩스"])),
    "B4-QI-S04": lambda g: g.update(key_any=add_group(g["key_any"], CAT5)),
    "B4-QI-V30": lambda g: g.update(evidence_sets=ev((QI, 7))),
    "B4-QL-S32": lambda g: g.update(
        question="빠른 설정 가이드 그림에 붙은 '뒤쪽'과 '앞쪽' 표시는 몇 단계 그림에 있고, 각각 무엇을 하는 모습인가요?",
        reference_answer="3단계(전원 코드를 연결하고 제품의 전원을 켭니다) 그림입니다. 뒤쪽은 제품 뒷면에 전원 코드를 꽂는 모습, "
                         "앞쪽은 앞면의 전원 버튼을 누르는 모습입니다.",
        key_any=[["3단계"], ["코드"], ["버튼", "전원을 켜", "전원 켜"]]),
}


# Source corrections shared by the PDF and contest editions.
FEED = ("DCP: 유지 관리 → 품질 향상 → 올바른 공급. "
        "MFC: 인쇄 품질 검사를 먼저 마친 뒤 잉크 → 인쇄 품질 향상 → 올바른 용지 공급. "
        "용지 크기와 지원 모델의 용지 종류를 선택해 점검 시트를 출력하고 LCD 안내를 따릅니다.")

def source_corrections(g):
    q = g["question_id"][3:]
    answers = {
        "MI-V06": FEED, "MI-S39": FEED,
        "MI-V23": "PC로 스캔에서 파일을 선택하고 파일 유형을 [PDF 다중 페이지]로 설정한 뒤 흑백 시작 또는 컬러 시작을 누릅니다.",
        "MI-V31": "MFC-T930DW/T935DW는 필요한 수신 팩스를 먼저 전송하고 전원을 분리합니다. 용지함을 빼고 안쪽 녹색 레버 두 개를 당깁니다. 뒤쪽 양쪽 레버를 돌려 용지 걸림 해제 커버를 열고 종이를 천천히 빼낸 뒤 커버를 완전히 닫고 용지함을 넣습니다. 용지 지지대를 당겨 지지 플랩을 펴고 전원 코드를 다시 연결합니다.",
        "MI-V44": "MFC-T930DW/T935DW에서 Google Drive를 지원합니다. Brother Web Connect에 계정을 등록한 뒤 서비스를 선택해 스캔 문서를 업로드합니다.",
        "MI-S46": "128MB입니다. 중지/나가기로 취소하고 다른 작업이 끝나면 재시도하거나, 흑백 시작 또는 컬러 시작으로 지금까지 스캔한 페이지를 복사합니다.",
        "ML-V24": "기지국 ID를 먼저 설정해야 합니다. 표지 설정에서 다음 팩스 또는 모든 송신 팩스에 표지를 추가하고 메시지를 선택합니다.",
        "ML-V40": "제품 전원을 켠 채 내부 팬으로 약 10분 식힙니다. 용지함과 양면 용지함을 빼고 제품 안과 아래의 걸린 용지를 제거합니다. 양면 용지함 안에 걸리지 않았다면 뒤 커버를 엽니다. 녹색 봉투 레버가 봉투 위치라면 원위치에 놓고 파란 탭으로 퓨저 커버를 내립니다. 식은 뒤 양손으로 종이를 빼고 퓨저 커버를 닫습니다. 봉투 인쇄 시에는 봉투 레버를 봉투 위치로 되돌립니다. 뒤 커버를 닫고 두 용지함을 다시 장착합니다.",
        "QL-S08": "단단히 누릅니다.", "QL-S09": "용지 조정대를 조절합니다. 이 표시를 초과하지 마십시오.",
        "QL-S29": "SSID (네트워크 이름), 네트워크 키 (암호)",
    }
    if q in answers:
        g["reference_answer"] = answers[q]
    if q in {"ML-V45", "ML-S28", "ML-S30"}:
        prefix = "설명서의 관련 모델은 MFC-L2920DW입니다. "
        g["reference_answer"] = prefix + g["reference_answer"].removeprefix(prefix)
    if q == "ML-S46":
        g["question"] = g["question"].replace("(10.1kg ~ 11.9kg)", "").replace("무게및", "무게 및")
    if q == "QL-S46":
        g["question"] = g["question"].replace("1단계에서", "포장 풀기 및 구성품 점검에서")
    if q == "QL-S29":
        g["question"] = "8단계 수동 무선 설정 표에 적힌 두 항목의 명칭을 괄호 안 표기까지 알려주세요."
    groups = {
        "MI-V23": [["PDF"], ["다중 페이지", "여러 페이지", "멀티페이지", "multi-page", "multipage"]],
        "MI-V31": [["전원", "플러그"], ["분리", "뽑", "빼"], ["레버"], ["커버", "덮개"], ["종이", "용지"]],
        "ML-V40": [["양면 용지함", "양면 트레이"], ["10분", "십 분"],
                   ["켠", "켜 둔", "켜둔", "켜 놓", "켜놓", "켜진", "끄지", "켜고", "켜 두", "켜두"],
                   ["걸린 용지", "걸린 종이", "용지 걸림"]],
        "QL-S29": [["SSID"], ["네트워크 이름"], ["네트워크 키"], ["암호", "비밀번호"]],
        "ML-V24": [["기지국 ID", "스테이션 ID", "Station ID"], ["표지", "커버 페이지"]],
        "QL-V08": [["구입", "구매", "따로 준비", "별도 준비"]],
        "QL-V09": [["2m", "2미터"], ["USB 2.0"], ["A/B", "A-B", "A형과 B형", "A to B"]],
        "QL-V02": [["주황색", "오렌지색"], ["분리", "제거", "빼", "떼"]],
        "QL-V04": [["소모품"], ["제거", "분리", "떼", "벗"]],
        "QL-V05": [["포장재"], ["상자", "박스"], ["보관", "보존", "남겨"]],
        "QL-V07": [["용지 조정대", "가이드"], ["조절", "조정합니다", "맞추", "맞춰"]],
        "ML-V33": [["부품 수명", "부품수명"], ["기기 정보", "기기정보"], ["드럼"], ["토너"]],
        "QI-V30": [["네트워크 찾기", "Find Network"], ["활성화", "WLAN Enable"], ["SSID", "네트워크 이름"], ["네트워크 키", "암호", "비밀번호"]],
    }
    if q in groups:
        g["key_any"] = groups[q]
    if q == "MI-S10":
        g["key_any"] = [([".JPG", "JPG"] if ".JPG" in group else group) for group in g["key_any"]]
    # Bind values to the model or cartridge without crossing the other group's identifier.
    pairs = {
        "MI-S02": [(r"530", r"730|830|930", r"70"), (r"730", r"530", r"210")],
        "MI-S05": [(r"730", r"830|930", r"210"), (r"830|930", r"730", r"148")],
        "MI-S06": [(r"검정|검은색|BTD100BK", r"컬러|BTD100[YCM]", r"7,?500"),
                   (r"컬러|BTD100[YCM]", r"검정|BTD100BK", r"5,?000")],
    }
    if q in pairs:
        g["require"] = "".join(
            rf"(?=.*?(?:{label})(?:(?!(?:{other})).)*?(?<![0-9])(?:{value})(?![0-9]))"
            for label, other, value in pairs[q])
    forbidden = {
        "MI-S05": r"(?:148|210)\s*(?:mm)?\s*(?:[~～–—-]|부터|에서)\s*(?!355\.6(?![\d.]))\d",
        "ML-V40": r"(?:전원|제품|프린터)(?:을|를)?\s*끄고\s*(?:약\s*)?(?:10|십)\s*분",
        "QL-V09": r"2\s*(?:미터|m)\s*(?:이상|초과)(?:입니|이어야|만\s*(?:사용|권장)|(?:의)?\s*(?:케이블을?\s*)?(?:사용해야|권장))",
        "QL-V02": r"(?:분리|제거)하지\s*(?:않|마)|안\s*(?:빼|떼)",
        "QL-V04": r"(?:제거|분리)하지\s*(?:않|마)|안\s*(?:떼|벗)",
        "QL-V05": r"보관하지\s*(?:않|마)|(?:상자|포장재).{0,10}버려도",
        "QL-V07": r"(?:조절|조정)하지\s*(?:않|마)",
        "MI-S01": r"(?:TFT|컬러 LCD)\s*(?:는|:|모델은)\s*DCP|1(?:열|줄)\s*(?:LCD)?\s*(?:는|:|모델은)\s*MFC",
        "MI-S09": r"(?:보급한|채운)\s*색(?:상)?(?:은|에는)?\s*(?:아니오|no\b)|(?:않은|않으신)\s*색(?:상)?(?:은|에는)?\s*(?:예|yes\b)",
    }
    # When an optional numeric condition is stated, its value must agree with the PDF.
    # Test the unit as well: a model suffix, paper size or humidity is not a capacity.
    if q in {"MI-V27", "MI-S16"}:
        forbidden[q] = r"(?<![\d.])(?!80(?:\.0+)?\s*(?:gsm|g/m[²2]))\d+(?:\.\d+)?\s*(?:gsm|g/m[²2])"
    additional = {
        "MI-V30": r"(?<![\d.])(?!4(?:\.0+)?\s*초)\d+(?:\.\d+)?\s*초",
        "MI-V20": r"(?:여백\s*없이|테두리\s*없|A4)[^.!?]{0,32}?폭(?:은|이|이\s*최대)?\s*(?:최대\s*)?(?!210(?:\.0+)?\s*mm)\d+(?:\.\d+)?\s*mm",
        "MI-S41": r"(?:T830|T930)[^()\n]{0,25}\(\s*16(?:\.0+)?\s*/[^/()]+/[^/()]+/\s*(?!0\.10*\s*W)\d+(?:\.\d+)?\s*W",
        "ML-V49": r"초대용량(?:\s*토너)?\s*(?:약\s*)?(?!5,?000(?:\s*(?:장|페이지)))\d[\d,]*\s*(?:장|페이지)",
        "ML-S05": r"TN25[67]0/XL\s*\(\s*1,?200\s*/\s*(?!3,?000(?:\s*(?:장|페이지)))\d[\d,]*\s*(?:장|페이지)",
        "ML-S06": r"작업당[^.!?\n]{0,22}?단면\s*(?!1\s*(?:장|페이지))\d+\s*(?:장|페이지)",
        "ML-S13": r"대기(?:\s*모드)?\s*(?!23(?:\.0+)?\s*°C)\d+(?:\.\d+)?\s*°C",
        "ML-S36": r"(?<![\d.])(?!50\s*(?:매|장))\d+\s*(?:매|장)",
    }
    forbidden.update(additional)
    if q in forbidden:
        g["forbid"] = list(dict.fromkeys([*g.get("forbid", []), forbidden[q]]))
    sources = {
        "MI-V08": (MI,[99,461]), "MI-V44": (MI,[276,284,285]), "MI-V45": (MI,[55,300]),
        "MI-S08": (MI,[299,304]), "MI-S33": (MI,[301,303]), "ML-V34": (ML,[513,514]),
        "QL-V35": (QL,[1,2]), "QL-S42": (QL,[1,2]), "QI-S25": (QI,[5,6]),
    }
    if q == "ML-S09":
        # Position matching is on 522 (LCD) / 525 (touch); reinstallation on 523 / 526.
        lcd = ev((ML, 521), (ML, 522), (ML, 523))
        touch = ev((ML, 523), (ML, 525))
        reinstall = ["재장착", "다시 삽입", "다시 넣", "다시 설치", "다시 장착"]
        g["evidence_sets"] = lcd + ev((ML, 523), (ML, 525), (ML, 526))
        g["answer_paths"] = [
            {"label": "위치 확인과 청소", "key_any": [["면봉"]], "evidence_sets": lcd + touch},
            {"label": "청소 후 재장착", "key_any": [reinstall], "evidence_sets": g["evidence_sets"]},
        ]
    if q == "ML-S46":
        g["forbid"] = [r"(?:폭|너비|가로)\s*[:=]?\s*(?:319|399|421)|(?:높이|세로 높이)\s*[:=]?\s*(?:410|399|421)|깊이\s*[:=]?\s*(?:319|410)"]
    if q in sources:
        doc, nums = sources[q]
        g["gold"] = pages(*[(doc,n) for n in nums])
    if q == "MI-V44":
        # 지원 여부는 276쪽 표, 제품에 계정을 등록하는 조작은 284쪽.
        g["evidence_sets"] = ev((MI,276), (MI,284), (MI,285))
        g["key_any"] = [["Google Drive", "구글 드라이브"], ["스캔", "업로드", "올릴", "올립"]]
        g["answer_paths"] = [
            {"label": "스캔 이미지 업로드 지원", "key_any": [["Google Drive", "구글 드라이브"]],
             "required": True, "evidence_sets": ev((MI,276))},
            {"label": "제품에 계정 등록", "key_any": [["등록"]], "evidence_sets": ev((MI,284))},
        ]
    if q in {"MI-V08","MI-V45"}:
        doc, nums = sources[q]
        g["evidence_sets"] = ev(*[(doc,n) for n in nums])


def contest_scope(question: str) -> tuple[str, list[str], list[str]]:
    m = extract_products(question)
    if not m.out_of_scope:
        return "in", m.products, []
    if m.products or "~" in question:
        return "mixed", m.products, m.out_of_scope
    return "out", m.products, m.out_of_scope


def main() -> None:
    rows = [json.loads(l) for l in PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(rows) == 200 and len({r["question_id"] for r in rows}) == 200
    assert all(re.fullmatch(r"B4-(MI|ML|QI|QL)-S[0-9]{2}", r["question_id"]) for r in rows)
    done, steps = set(), 0
    for r in rows:
        f = FIXES.get(r["question_id"])
        if f:
            f(r)
            done.add(r["question_id"])
        if r["question_id"].startswith("B4-QI-"):
            before = (r["question"], r.get("reference_answer"))
            fix_letter_steps(r)
            if (r["question"], r.get("reference_answer")) != before:
                steps += 1
                f = f or fix_letter_steps
        source_corrections(r)
        scope, prods, out = contest_scope(r["question"])
        r["contest_scope"] = scope
        if out:
            r["out_of_scope_models"] = out
        else:
            r.pop("out_of_scope_models", None)
        if f:
            r["checked_by"] = [c for c in r.get("checked_by", []) if "fix_brother400_gold" not in c] + [NOTE]
    assert done == set(FIXES) & {r["question_id"] for r in rows}
    indexed = {r["question_id"]: r for r in rows}
    for module in (b400_repairs_mi_s, b400_repairs_ml_s, b400_repairs_qi, b400_repairs_ql):
        module.apply(indexed)
    # Some reviewed records replace the old forbid list. Keep it in a stable
    # position even if a prior run had already introduced a require field.
    for row in rows:
        if "forbid" in row:
            row["forbid"] = row.pop("forbid")
    PATH.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    write_jsonl(NAMED, named_only(rows))
    scopes = {}
    for r in rows:
        scopes[r["contest_scope"]] = scopes.get(r["contest_scope"], 0) + 1
    left = [r["question_id"] for r in rows if r["question_id"].startswith("B4-QI-")
            and re.search(r"(?<![A-Za-z0-9-])[a-m]\s*단계", r["question"] + (r.get("reference_answer") or ""))]
    assert not left, left
    print(f"{len(done)}문항 보정, 단계 이름 {steps}문항, contest_scope {scopes}")


if __name__ == "__main__":
    main()

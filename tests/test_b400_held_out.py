"""독립 원문 재검에서 수집한 자연어 답변을 실제 PDF·대회 정답표로 채점한다."""

import json
import sys
from pathlib import Path

import pytest

EVAL = Path(__file__).resolve().parents[1] / "eval"
sys.path.insert(0, str(EVAL))

from grade_qsg_selfcheck import judge
from metrics import grade_one


def load_gold(filename):
    lines = (EVAL / filename).read_text(encoding="utf-8").splitlines()
    return {row["question_id"]: row for row in map(json.loads, lines)}


EDITIONS = {
    "PDF": load_gold("brother400_gold.jsonl"),
    "대회": load_gold("brother400_contest_gold.jsonl"),
}

DOCUMENTS = {"QI": "QSG-INKJET-CVT830", "QL": "QSG-LASER-CVL2480",
             "MI": "MAN-INKJET-CVT830", "ML": "MAN-LASER-CVL2508"}

# Either one answer shared by both editions or a (PDF, contest) pair when scope differs.
CASES = [
    ("QI-V02", (1,), True, "버리면 안 됩니다. 나중에 운반할 때 쓰도록 상자와 포장재를 보관하세요."),
    ("QI-V08", (2,), False, "팩스를 사용하지 않아도 전화선을 반드시 연결해야 합니다."),
    ("QI-V19", (5,), True, (
        "모든 모델은 아닙니다. MFC-T930DW와 MFC-T935DW에만 나옵니다.",
        "모든 모델은 아닙니다. 대회 대상에서는 MFC-T930DW에만 나옵니다.",
    )),
    ("QI-S13", (3,), True, "QR 코드가 보이면 왼쪽 화살표를, 다음 제품에서 설정 화면에선 오른쪽 화살표를 누릅니다."),
    ("QI-S13", (3,), False, "QR 코드에서는 오른쪽(▶), 제품에서 설정에서는 왼쪽(◀)을 누릅니다."),
    ("QI-S46", (1,), True, "일부 국가에만 들어 있습니다. 제공되는 나라가 하나도 없다는 뜻은 아닙니다."),
    ("QI-S46", (1,), False, "일부 국가에만 제공되는 것이 아니라 모든 국가에 기본 포함됩니다."),
    ("QI-S46", (1,), False, "일부 국가에서만 제외되고 다른 모든 나라에 기본 포함됩니다."),
    ("QL-V02", (1,), True, "분리하지 말라는 뜻이 아닙니다. 드럼에 붙은 주황색 플라스틱을 떼어 내세요."),
    ("QL-V10", (1,), True, "유선 모델용으로 카테고리 5 이상의 스트레이트형 이중 나선 케이블을 쓰세요. 카테고리 3은 사용할 수 없습니다."),
    ("QL-V30", (2,), True, "바닥면이 아니라 본체 뒷면에서 Pwd라고 표시된 값을 확인하세요."),
    ("QL-V30", (2,), False, "Pwd는 제품 뒷면에 표시된 것이 아닙니다. 암호는 제품 바닥면에 있습니다."),
    ("QL-S24", (2,), True, "support.brother.com"),
    ("QL-S24", (2,), True, "setup.brother.com이 아니라 support.brother.com을 방문합니다."),
    ("QL-S24", (2,), False, "support.brother.com 대신 setup.brother.com으로 들어가세요."),
    ("QL-S46", (1,), True, "소모품에 남아 있는 보호 테이프나 필름도 제거합니다."),
    ("QL-V19", (2,), True, "제품과 컴퓨터를 재시작한 뒤 7단계로 가세요."),
    ("QL-V19", (2,), False, "7단계부터 다시 끝낸 뒤에 제품과 컴퓨터를 재시작합니다."),
    ("QL-S15", (2,), True, "라우터를 재시작하고, 여의치 않으면 제품과 컴퓨터를 재부팅한 뒤 7단계로 돌아갑니다."),
    ("QL-S15", (2,), False, "7단계를 먼저 다시 시도한 후 제품과 컴퓨터를 재시작하고 마지막으로 라우터를 재시작합니다."),
    ("QL-S23", (2,), True, "제품과 라우터를 재시작한 뒤 8단계를 반복하세요."),
    ("QL-S23", (2,), False, "8단계부터 다시 끝낸 뒤에 제품과 라우터를 재시작합니다."),
    ("QL-S48", (2,), True, "소프트웨어를 설치하려면 7단계로 돌아가세요."),
    ("QL-S48", (2,), False, "소프트웨어를 먼저 설치한 뒤에야 7단계로 돌아갑니다."),
    ("MI-V07", (399,), True,
        "무조건 헤드부터 청소하지 마세요. 인쇄 품질 점검 시트에 누락된 선이 있으면 청소하고, 선이 모두 선명하면 마칩니다."),
    ("MI-V07", (399,), False,
        "인쇄 품질 확인 시트에 누락된 선이 있으면 청소합니다. 다만 선이 완벽하게 인쇄돼도 헤드 청소는 항상 해야 합니다."),
    ("MI-S04", (458, 459), True, (
        "DCP-T730DW/T735DW/T830DW/T835DW와 MFC-T930DW/T935DW는 80gsm일 때 ADF 최대 20매입니다. "
        "20매를 초과할 수 없습니다.",
        "DCP-T730DW/T830DW/T835DW와 MFC-T930DW는 80gsm일 때 ADF 최대 20매입니다. 20매를 초과할 수 없습니다.",
    )),
    ("MI-S04", (458, 459), False, (
        "DCP-T730DW/T735DW/T830DW/T835DW와 MFC-T930DW/T935DW는 80gsm ADF 최대 20매입니다. 단, "
        "MFC-T930DW는 같은 80gsm 조건에서 40매까지 가능합니다.",
        "DCP-T730DW/T830DW/T835DW와 MFC-T930DW는 80gsm ADF 최대 20매입니다. 단, MFC-T930DW는 같은 "
        "80gsm 조건에서 40매까지 가능합니다.",
    )),
    ("MI-S35", (390, 391, 394), True,
        "물에 적신 부드럽고 보풀 없는 천으로 닦고 마른 천으로 습기를 제거합니다. 완전히 마르기 전에는 제품을 사용하면 안 됩니다."),
    ("MI-S35", (390, 391, 394), False,
        "물에 적신 부드럽고 보풀 없는 천으로 닦고 마른 천으로 습기를 제거합니다. 롤러가 아직 덜 말랐더라도 제품은 사용해도 좋습니다."),
    ("ML-S05", (630,), True, (
        "호주·뉴질랜드는 TN2530 1,200매, TN2530XL 3,000매, TN2530XXL 5,000매입니다. 인도 "
        "TN2570·TN2570XL과 기타 국가 TN2560·TN2560XL은 각각 1,200매·3,000매이며 두 지역에는 XXL이 없습니다. "
        "ISO/IEC 19752 기준 A4/Letter 단면입니다.",
        "호주·뉴질랜드의 HL-L2464DW, DCP-L2640DW는 TN2530 1,200매 또는 TN2530XL 3,000매입니다. 인도의 "
        "TN2570·TN2570XL, 기타 국가의 TN2560·TN2560XL은 각각 1,200매·3,000매입니다. ISO/IEC 19752 기준 "
        "A4/Letter 단면입니다.",
    )),
    ("ML-S05", (630,), False, (
        "호주·뉴질랜드는 TN2530 1,200매, TN2530XL 3,000매, TN2530XXL 5,000매입니다. 인도 "
        "TN2570·TN2570XL과 기타 국가 TN2560·TN2560XL은 각각 1,200매·3,000매이고 두 지역에도 5,000매 XXL이 "
        "있습니다. ISO/IEC 19752 기준 A4/Letter 단면입니다.",
        "호주·뉴질랜드의 HL-L2464DW, DCP-L2640DW는 TN2530 1,200매 또는 TN2530XL 3,000매입니다. 인도의 "
        "TN2570·TN2570XL, 기타 국가의 TN2560·TN2560XL은 각각 1,200매·3,000매입니다. ISO/IEC 19752 기준 "
        "A4/Letter 단면입니다. 인도와 기타 국가의 대상 모델에도 5,000매 XXL이 있습니다.",
    )),
    ("ML-S27", (387, 389, 391), True,
        "웹 관리의 관리자 → 사용자 제한 기능에서 Secure Function Lock을 켜고 사용자별 그룹·기능·매수 제한을 설정합니다. 공개 "
        "모드는 로그인 없이 사용할 권한입니다. 기존 등록 IC 카드를 NFC에 대고 사용자 ID → 카드 등록 → 새 ID 카드를 NFC에 댄 뒤 "
        "OK입니다."),
    ("ML-S27", (387, 389, 391), False,
        "웹 관리의 사용자 제한 기능에서 Secure Function Lock을 켜고 그룹별 기능과 매수 제한을 지정합니다. 공개 모드 이용자는 "
        "반드시 암호를 입력하고 로그인해야 합니다. 기존 등록 IC 카드를 NFC에 대고 사용자 ID → 카드 등록 → 새 ID 카드를 NFC에 대고 "
        "OK를 누릅니다."),
    ("ML-S37", (626, 627), True,
        "광학은 스캐너 유리 1200×1200dpi, ADF 600×600dpi입니다. 19200×19200dpi는 광학 해상도가 아니라 보간 "
        "최대입니다. Windows 10/11 WIA는 1200×1200dpi, Brother 스캐너 유틸리티는 최대 "
        "19200×19200dpi입니다. 컬러는 입력 30·출력 24비트, 회색조는 입력 10·출력 8비트입니다."),
    ("ML-S37", (626, 627), False,
        "광학 해상도는 스캐너 유리 600×600dpi, ADF 1200×1200dpi입니다. 보간은 19200×19200dpi, Windows "
        "10/11 WIA는 1200×1200dpi, 스캐너 유틸리티는 19200×19200dpi입니다. 컬러는 입력 30·출력 24비트, 회색조는 "
        "입력 10·출력 8비트입니다."),
]


@pytest.mark.parametrize("edition", EDITIONS)
@pytest.mark.parametrize(
    "suffix,pages,expected,answers", CASES,
    ids=[suffix + ("-correct" if expected else "-wrong") for suffix, _, expected, _ in CASES],
)
def test_held_out_answers(suffix, pages, expected, answers, edition):
    row = EDITIONS[edition]["B4-" + suffix]
    assert row["type"] == "answerable" and not row.get("exclude_reason")
    answer = answers
    if isinstance(answers, tuple):
        pdf_answer, contest_answer = answers
        answer = contest_answer if edition == "대회" else pdf_answer
    citations = [{"document_id": DOCUMENTS[suffix[:2]], "pdf_page": page} for page in pages]
    response = {"answer": answer, "evidence": citations}
    self_answer, self_evidence, _, reason = judge(row, response)
    metrics = grade_one(row, {"response": response}, {}, {})
    assert self_answer == expected, reason
    assert bool(metrics["answer"]) == expected
    if expected:
        assert self_evidence and metrics["evidence"]

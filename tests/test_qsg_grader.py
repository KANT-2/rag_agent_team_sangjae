"""QSG 150문항 채점기(eval/grade_qsg_selfcheck.py)가 고의 오답을 거르고 정답은 통과시키는지 확인."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
from grade_qsg_selfcheck import judge  # noqa: E402

GOLD = {}
for name in ("selfcheck", "user", "vague"):
    for line in open(ROOT / "eval" / f"qsg_{name}_gold.jsonl", encoding="utf-8"):
        r = json.loads(line)
        GOLD[r["question_id"]] = r

QI, QL, ML = "QSG-INKJET-CVT830", "QSG-LASER-CVL2480", "MAN-LASER-CVL2508"


def run(answer, pages=(), abstained=False):
    return {"answer": answer, "abstained": abstained,
            "evidence": [{"document_id": d, "pdf_page": p} for d, p in pages], "candidates": []}


WRONG = [  # (문항, 틀린 답) — QV10 말고는 11/24 이전 정답표·채점기에서 Answer를 통과했다
    ("QS43", "카테고리 5 미만 케이블을 쓰세요."),
    ("QV35", "아무 케이블이나 꽂아도 됩니다. 5년 이상 쓴 선도 괜찮아요."),
    ("QS24", "범주 5 이하 케이블을 사용하십시오."),
    ("QG34", "팩스를 안 써도 전화선을 반드시 꽂아야 됩니다. 그다음 7단계로 가세요."),
    ("QV29", "아니요, 팩스를 사용하지 않아도 전화선은 연결해야 합니다. 그래야 됩니다."),
    ("QG07", "네, MFC 모델과 마찬가지로 연결해야 합니다."),
    ("QS06", "네, 맥에서도 사용할 수 있습니다. 사용할 수 없는 기능은 없습니다."),
    ("QV19", "3미터 USB도 사용해도 됩니다. 권장은 2m 이하입니다."),
    ("QS42", "2m 이상의 USB 2.0 케이블을 쓰세요."),
    ("QS13", "약 절반을 고르세요."),
    ("QV10", "LCD에서 가장 비슷한 패턴을 고르고 OK를 누르세요."),
    ("QV11", "시트를 왼쪽에 대충 놓으면 됩니다."),
    ("QS11", "MFC-T930DW만이 아니라 모든 모델이 합니다."),
    ("QV21", "아무 종이나 넣어도 됩니다. A4면 더 좋습니다."),
    ("QS40", "USB 케이블이 정품인지 확인하세요."),
]

RIGHT = [  # (문항, 맞는 답, 인용 쪽)
    ("QS43", "카테고리 5(이상) 이중 나선 케이블을 사용하십시오.", [(QL, 1)]),
    ("QS43", "스트레이트 쓰루 카테고리 5(이상) 이중 나선 케이블을 사용하십시오.", [(ML, 627), (ML, 628)]),
    ("QV35", "아무 케이블이나 쓰면 안 됩니다. 스트레이트 쓰루 카테고리 5 이상 이중 나선 케이블을 사용하세요.", [(QL, 1)]),
    ("QG34", "팩스 기능을 사용하지 않을 경우 전화선을 연결하지 말고 다음 설치 단계로 이동하세요.", [(QL, 2)]),
    ("QG07", "아니요, 전화선 연결은 MFC-T930DW/MFC-T935DW 모델만 해당합니다.", [(QI, 2)]),
    ("QS06", "아니요, 간편 설정 앱은 macOS에서는 사용할 수 없습니다.", [(QI, 3)]),
    ("QV19", "3미터는 안 됩니다. 2m 이하의 USB 2.0 케이블을 사용하십시오.", [(QI, 1)]),
    ("QS13", "각 색상 패턴을 보고 없음(None), 조금(A Few), 약 절반(About Half), 많음(Many) 중 가장 비슷한 것을 고릅니다.", [(QI, 5)]),
    ("QV11", "검은색 동그라미가 스캐너 유리 왼쪽 상단 모서리에 오도록 조정 시트를 아래를 향하게 놓습니다.", [(QI, 6)]),
    ("QS11", "네, 지원 모델 중에서는 MFC-T930DW만 이 단계를 수행합니다.", [(QI, 5)]),
    ("QS26", "일반 A4 용지를 넣습니다.", [(QI, 1)]),
    ("QS40", "케이블을 뺀 다음 제품과 컴퓨터를 재시작하세요. 그래도 안 되면 7단계로 돌아가 다시 연결합니다.", [(QL, 2)]),
]


@pytest.mark.parametrize("qid,answer", WRONG)
def test_wrong_answers_fail(qid, answer):
    assert judge(GOLD[qid], run(answer))[0] is False


@pytest.mark.parametrize("qid,answer,pages", RIGHT)
def test_right_answers_pass(qid, answer, pages):
    ans, ev, _, why = judge(GOLD[qid], run(answer, pages))
    assert ans and ev, why


def test_refusal_needs_abstained_true():
    g = GOLD["QG48"]  # 근거 없음: 설치 총 소요 시간
    assert judge(g, run("제공된 설명서 기준 총 30분입니다."))[0] is False
    assert judge(g, run("설명서에서 근거를 찾지 못했습니다."))[0] is False   # 공지: 거절이면 abstained=true
    assert judge(g, run("설명서에서 근거를 찾지 못했습니다.", abstained=True))[0] is True


def test_evidence_rules():
    # 정렬 시트 놓는 법은 6쪽, 5쪽만으로는 근거 아님
    assert judge(GOLD["QV11"], run("왼쪽 상단, 아래", [(QI, 5)]))[1] is False
    # T730DW 첫 용지: 2쪽(2-B)은 다른 모델용
    assert judge(GOLD["QS26"], run("일반 A4 용지", [(QI, 2)]))[1] is False
    # 레이저 LAN: 627쪽만은 각주 본문이 없어 부족
    assert judge(GOLD["QS43"], run("카테고리 5", [(ML, 627)]))[1] is False
    # 소프트웨어: 펌웨어 쪽만 인용하면 근거 아님
    assert judge(GOLD["QS44"], run("support.brother.com", [(ML, 502)]))[1] is False
    assert judge(GOLD["QS44"], run("support.brother.com", [(ML, 277)]))[1] is True


@pytest.mark.parametrize("qid,wrong,right", [
    ("QV06", "오른쪽 버튼, 제품에서 설정, 왼쪽 버튼 순서입니다.",
     "QR 화면에서 ◀, 제품에서 설정 화면에서 ▶를 누르세요."),
    ("QG24", "setup.brother.com에서 받으면 macOS에서도 됩니다.",
     "setup.brother.com에서 받으세요. 맥에서는 이 간편 설정을 쓸 수 없습니다."),
    ("QG50", "유선은 지원하고 무선은 지원하지 않습니다.", "이 모델은 유선 LAN을 지원하지 않습니다."),
    ("QV10", "항상 약 절반을 고르세요.", "각 색상별로 인쇄된 결과와 가장 비슷한 패턴을 선택하세요."),
    ("QS31", "250장이라고 합니다.", "표준 용지함은 80 g/m² 일반 용지를 최대 250매 넣습니다."),
    ("QV40", "잉크 청소만 기다리세요.", "초기 청소가 끝나면 인쇄 품질 점검 시트에서 각 색을 확인하세요."),
])
def test_pdf_conditions(qid, wrong, right):
    assert not judge(GOLD[qid], run(wrong))[0]
    assert judge(GOLD[qid], run(right))[0]


def test_footnote_needs_model_row_and_text_in_the_same_document():
    for pages, expected in [
        ([(ML, 628)], False), ([(QL, 627), (ML, 628)], False),
        ([(ML, 627), (ML, 628)], True), ([(QL, 1)], True),
    ]:
        assert judge(GOLD["QS43"], run("카테고리 5 이상", pages))[1] is expected


@pytest.mark.parametrize("qid,wrong,right,pages", [
    ("QG13", "LCD를 확인하세요.", "화면 안내에 따라 날짜와 시간을 설정하세요.", [(QI, 4)]),
    ("QG21", "Wi-Fi 네트워크 찾기를 선택하세요.",
     "Wi-Fi 버튼을 누르고 [Wi-Fi 네트워크 찾기]에서 예를 고른 뒤 SSID를 선택하고 네트워크 키를 입력하세요.", [(QI, 7)]),
    ("QG37", "Wi-Fi 네트워크 찾기를 누르세요.",
     "Wi-Fi 아이콘 > [Wi-Fi 네트워크 찾기]를 누르고 공유기 SSID를 고른 다음 네트워크 키(암호)를 입력하세요.", [(QL, 2)]),
])
def test_procedure_needs_actions(qid, wrong, right, pages):
    assert judge(GOLD[qid], run(wrong, pages))[0] is False
    ans, ev, _, why = judge(GOLD[qid], run(right, pages))
    assert ans and ev, why


def test_check_ids_catches_missing_extra_and_duplicates():
    from grade_qsg_selfcheck import check_ids
    gold = ["Q1", "Q2", "Q3"]
    assert check_ids(gold, ["Q3", "Q1", "Q2"]) == []
    # 개수는 같아도 Q3이 빠지고 Q1이 두 번
    errs = check_ids(gold, ["Q1", "Q2", "Q1"])
    assert any("중복" in e and "Q1" in e for e in errs) and any("응답에 없는" in e and "Q3" in e for e in errs)
    assert any("정답표에 없는" in e for e in check_ids(gold, gold + ["Q9"]))
    assert any("정답표 중복" in e for e in check_ids(gold + ["Q2"], gold))


@pytest.mark.parametrize("qid,text,expected", [
    ("QG13", "화면 안내에 따라 날짜만 설정하고 시간은 그대로 두세요.", False),
    ("QG13", "화면 지침에 따라 날짜를 맞춰 주세요.", False),
    ("QG13", "LCD 안내에 따라 날짜와 시간을 입력하세요.", True),
    ("QG13", "LCD 지침에 따라 날짜만 먼저 설정하고, 다음 화면에서 시간을 맞추세요.", True),
    ("QG37", "네트워크 찾기 메뉴에서 SSID와 네트워크 키를 확인만 하세요. 선택하거나 입력할 필요는 없습니다.", False),
    ("QG37", "네트워크 찾기에서 SSID를 선택하세요. 암호를 입력할 필요는 없습니다.", False),
    ("QG37", "네트워크 찾기에서 SSID를 확인하고 암호 종류를 선택한 뒤 암호를 입력하세요.", False),
    ("QG37", "Wi-Fi 네트워크 찾기에서 공유기 이름을 고른 뒤 비밀번호를 입력하세요.", True),
    ("QG20", "Find Network에서 SSID를 선택한 뒤 네트워크 키를 입력하세요.", True),
    ("QG21", "네트워크 찾기에서 SSID를 골라 주세요. 암호를 입력합니다.", True),
])
def test_actions_in_both_graders(qid, text, expected):
    from metrics import grade_one
    response = run(text)
    assert judge(GOLD[qid], response)[0] is expected
    assert grade_one(GOLD[qid], {"status": "OK", "response": response}, {}, {})["answer"] == int(expected)


def test_matching_ids_with_swapped_questions_stop_before_scoring(tmp_path, capsys):
    from grade_qsg_selfcheck import main
    items = [GOLD["QG13"], GOLD["QG37"]]
    gold_path, run_path = tmp_path / "gold.jsonl", tmp_path / "run.jsonl"
    gold_path.write_text("\n".join(map(json.dumps, items)), encoding="utf-8")
    responses = [dict(run(""), question_id=g["question_id"], question=h["question"], latency_s=1)
                 for g, h in zip(items, reversed(items))]
    run_path.write_text("\n".join(map(json.dumps, responses)), encoding="utf-8")
    with pytest.raises(SystemExit) as stopped:
        main(gold_path, run_path)
    assert stopped.value.code == 2
    output = capsys.readouterr().out
    assert "QG13" in output and "QG37" in output and "Hit@5" not in output
    # Older runs can omit question text; input order is immaterial.
    for r in responses:
        del r["question"]
    run_path.write_text("\n".join(map(json.dumps, reversed(responses))), encoding="utf-8")
    main(gold_path, run_path)
    assert "Hit@5" in capsys.readouterr().out


def test_qg13_manual_menu_path_accepted_but_not_p419_alone():
    """11/24 합의: 설명서 418쪽 MFC 날짜·시간 절(메뉴 경로)도 인정, 419쪽 단독 인용은 근거 아님."""
    MI = "MAN-INKJET-CVT830"
    menu = ("[설정]을 누르고 [초기 설정] > [날짜 및 시간] > [날짜]를 선택해 다이얼 패드로 날짜를 입력한 뒤, "
            "[시간]에서 시간 네 자리를 입력하고 중지/나가기를 누릅니다.")
    # 시간 네 자리 입력까지 말하면 419쪽도 필요 (answer_paths, 11/24 오후 합의)
    assert judge(GOLD["QG13"], run(menu, [(MI, 418)]))[:2] == (True, False)
    assert judge(GOLD["QG13"], run(menu, [(MI, 419), (MI, 418)]))[:2] == (True, True)
    menu_only = "[설정]을 누르고 [초기 설정] > [날짜 및 시간]에서 날짜와 시간을 입력합니다."
    assert judge(GOLD["QG13"], run(menu_only, [(MI, 418)]))[:2] == (True, True)
    assert judge(GOLD["QG13"], run(menu, [(MI, 419)]))[:2] == (True, False)
    assert judge(GOLD["QG13"], run("LCD 안내에 따라 날짜와 시간을 설정하세요.", [(QI, 5)]))[:2] == (True, True)
    assert judge(GOLD["QG13"], run("LCD를 확인하세요.", [(QI, 4)]))[0] is False
    assert judge(GOLD["QG13"], run("날짜와 시간을 맞추세요.", [(QI, 4)]))[0] is False   # 방법 없이 결과만


MI_ = "MAN-INKJET-CVT830"
ML_ = "MAN-LASER-CVL2508"
QL_ = "QSG-LASER-CVL2480"


def test_answer_paths_date_time():
    """11/24 오후 합의: 날짜·시간은 '가이드 조작' 또는 '설명서 메뉴 경로'를 각각의 근거와 짝지어 채점."""
    # T730 (QG12·QV23): 가이드 4쪽 'OK → ▲/▼로 숫자 선택 → OK' 또는 설명서 418쪽 메뉴
    guide = "처음 화면에서 OK를 누르고 ▲ 또는 ▼로 숫자를 고른 다음 OK로 확정하세요."
    menu = "메뉴 > [초기 설정] > [날짜 및 시간]에서 ▲/▼로 숫자를 고르고 OK를 누르세요."
    for q in ("QG12", "QV23"):
        assert judge(GOLD[q], run(guide, [(QI, 4)]))[:2] == (True, True)
        assert judge(GOLD[q], run(menu, [(MI_, 418)]))[:2] == (True, True)
    assert judge(GOLD["QV23"], run("OK를 누르세요.", [(QI, 4)]))[0] is False          # OK 한 단어로는 부족
    assert judge(GOLD["QG12"], run("날짜는 OK를 눌러 맞춥니다.", [(QI, 4)]))[0] is False
    # T930 QS28: LCD 안내 필수, 메뉴 경로는 추가로 말하면 418쪽도 필요
    lcd = "LCD 화면의 안내에 따라 날짜와 시간을 맞추세요."
    assert judge(GOLD["QS28"], run(lcd, [(QI, 5)]))[:2] == (True, True)
    assert judge(GOLD["QS28"], run("[초기 설정] > [날짜 및 시간]에서 날짜와 시간을 입력하세요.", [(MI_, 418)]))[0] is False
    both = lcd + " 나중에 바꾸려면 [초기 설정] > [날짜 및 시간]을 쓰세요."
    assert judge(GOLD["QS28"], run(both, [(QI, 5)]))[:2] == (True, False)              # 메뉴 경로 근거 418쪽 없음
    assert judge(GOLD["QS28"], run(both, [(QI, 5), (MI_, 418)]))[:2] == (True, True)
    # 팩스 없는 모델용 주의문을 MFC-T930DW에 붙이면 오답 (418쪽 '(팩시밀리 기능이 없는 모델의 경우)')
    nofax = lcd + " 전원을 끈 경우 날짜와 시간을 다시 입력해야 합니다."
    assert judge(GOLD["QS28"], run(nofax, [(QI, 5)]))[0] is False
    assert judge(GOLD["QG13"], run(nofax, [(QI, 5)]))[0] is False


def test_usb_side_and_paper_amount_paths():
    for q in ("QG17", "QS16", "QV12"):                                                # T730 USB: 측면만 인정
        assert judge(GOLD[q], run("USB 포트는 제품 측면에 있습니다.", [(QI, 6)]))[0] is True
        assert judge(GOLD[q], run("USB 포트는 제품 외부에 있으며 어느 면인지는 확인할 수 없습니다.", [(QI, 6)]))[0] is False
    g = GOLD["QS31"]                                                                   # 표시선 ↔ 가이드 1쪽·설명서 40쪽, 250매 ↔ 625쪽
    line = "용지함의 최대 용지 표시를 넘지 않게 넣으세요."
    count = "표준 용지함에는 80 g/m² 일반 용지를 최대 250매 넣을 수 있습니다."
    assert judge(g, run(line, [(QL_, 1)]))[:2] == (True, True)
    assert judge(g, run(count, [(ML_, 625)]))[:2] == (True, True)
    assert judge(g, run(count, [(QL_, 1)]))[:2] == (True, False)                       # 가이드 1쪽에는 매수가 없음
    assert judge(g, run(line + " " + count, [(QL_, 1)]))[:2] == (True, False)
    assert judge(g, run(line + " " + count, [(QL_, 1), (ML_, 625)]))[:2] == (True, True)

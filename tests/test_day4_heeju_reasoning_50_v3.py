"""Regression cases for Day-4 gold; no network or model calls."""
import copy
import json
from pathlib import Path

import pytest

from eval.metrics import grade_one
from eval.semantic_review import review_item

ROOT = Path(__file__).resolve().parents[1]
GOLD = [json.loads(s) for s in (ROOT / 'eval/day4_heeju_reasoning_50_v3_gold.jsonl').read_text(encoding='utf8').splitlines()]
BY_ID = {g['question_id']: g for g in GOLD}
BAD = [
    ('R4-01', '표준 용지함 적재 불가, 자동 양면 인쇄 가능, 페이스업 사용.', 'F1'),
    ('R4-08', 'DCP-T730DW는 최소 148mm라 가능하고 DCP-T830DW는 최소 210mm라 불가능합니다.', 'F1'),
    ('R4-15', 'DCP-T530DW는 630개, DCP-T730DW는 210개로 T530DW가 420개 더 많습니다.', 'F1'),
    ('R4-20', '인쇄는 210 W 감소하고 복사는 200 W 감소합니다.', 'F1'),
    ('R4-29', '인쇄 정렬 → 인쇄 품질 → 잉크 → 전원 → 전화선 순입니다. 운반 후 텍스트가 번지면 정렬합니다.', 'F1'),
    ('R4-34', 'HL-L2464DW는 유선 LAN과 NFC를 모두 지원하고 MFC-L2885DW는 둘 다 지원하지 않습니다.', 'F1'),
    ('R4-39', '퓨저 커버와 뒷면 커버를 닫으세요.', 'F1'),
    ('R4-41', '4를 입력하여 팩스 전달 번호를 등록하세요.', 'F1'),
]
GOOD = [
    ('R4-18', '사양표 기재 중량 기준으로 MFC-L2885DW가 2.1kg 더 무겁습니다.'),
    ('R4-44', '수동 급지 슬롯을 사용하고, 인쇄물이 배출되면 곧바로 꺼내세요.'),
    ('R4-05', '봉투용지와 양면 인쇄에서는 테두리 없음 기능을 이용할 수 없습니다.'),
    ('R4-43', '광택지는 다용도 용지함에 넣고 인쇄된 페이지는 출력 용지함에서 곧바로 꺼냅니다.'),
]


def record(g, answer, evidence=None, abstained=False):
    return {'status': 'NO_EVIDENCE' if abstained else 'OK', 'response': {
        'answer': answer, 'abstained': abstained,
        'evidence': g['gold'] if evidence is None else evidence, 'retrieved_chunk_ids': []}}


def decision(g, answer, failed=None):
    d = review_item(g, answer)
    d.update(fact_verdicts={f['id']: f['id'] != failed for f in g['rubric']['facts']},
             contradiction=False, reviewer='Regression fixture: explicitly reviewed answer',
             reason='필수 사실 누락 또는 대응 오류' if failed else '동의 표현으로 모든 필수 사실 충족')
    return {g['question_id']: d}


def test_requests_match_and_only_use_request_schema():
    requests = json.loads((ROOT / 'eval/day4_heeju_reasoning_50_v3_requests.json').read_text(encoding='utf8'))
    assert len(requests) == len(GOLD) == len(BY_ID) == 50
    assert len({r['request_id'] for r in requests}) == 50
    assert all(set(r) == {'question', 'request_id'} for r in requests)
    assert [r['question'] for r in requests] == [g['question'] for g in GOLD]


@pytest.mark.parametrize('g', [g for g in GOLD if g['type'] == 'answerable'], ids=lambda g: g['question_id'])
def test_no_unreviewed_reference_answer_auto_pass(g):
    assert g['grading_mode'] == 'reviewed_semantics'
    assert 'key_any' not in g
    assert len({f['id'] for f in g['rubric']['facts']}) == len(g['rubric']['facts'])
    assert grade_one(g, record(g, g['reference_answer']), {}, {})['answer'] is None


@pytest.mark.parametrize('qid,answer,failed', BAD)
def test_old_false_positives_require_review_and_fail_after_review(qid, answer, failed):
    g = BY_ID[qid]
    assert grade_one(g, record(g, answer), {}, {})['answer'] is None
    assert grade_one(g, record(g, answer), {}, decision(g, answer, failed))['answer'] == 0


@pytest.mark.parametrize('qid,answer', GOOD)
def test_natural_correct_answers_pass_only_after_review(qid, answer):
    g = BY_ID[qid]
    assert grade_one(g, record(g, answer), {}, {})['answer'] is None
    approved = decision(g, answer)
    assert grade_one(g, record(g, answer), {}, approved)['answer'] == 1
    # A reviewed result cannot authorize an altered answer or altered criteria.
    assert grade_one(g, record(g, answer + ' 앞 설명은 틀렸습니다.'), {}, approved)['answer'] is None
    changed = copy.deepcopy(g)
    changed['rubric']['facts'][0]['statement'] += ' 추가 조건'
    assert grade_one(changed, record(changed, answer), {}, approved)['answer'] is None


def test_category_and_capacity_scope_repairs():
    assert 'A5' in BY_ID['R4-19']['question']
    assert all(any(e['document_id'] == 'MAN-INKJET-CVT830' and e['pdf_page'] in (61, 460) for e in s)
               for s in BY_ID['R4-19']['evidence_sets'])
    for n in [33, 34]:
        assert BY_ID[f'R4-{n}']['reasoning_category'] != 'cross_document_synthesis'


def test_cable_evidence_alternatives():
    g = BY_ID['R4-35']
    for evidence in g['evidence_sets']:
        assert grade_one(g, record(g, g['reference_answer'], evidence), {}, {})['evidence'] == 1
        for i in range(len(evidence)):
            incomplete = evidence[:i] + evidence[i+1:]
            assert grade_one(g, record(g, g['reference_answer'], incomplete), {}, {})['evidence'] == 0


@pytest.mark.parametrize('g', [g for g in GOLD if g['type'] == 'no_evidence'], ids=lambda g: g['question_id'])
def test_refusal_flag_required(g):
    answer = '제공된 설명서에 근거가 없습니다.'
    assert grade_one(g, record(g, answer, abstained=False), {}, {})['abstention_ok'] is False
    assert grade_one(g, record(g, answer, abstained=True), {}, {})['abstention_ok'] is True


@pytest.mark.parametrize('qid', ['R4-01','R4-02','R4-03','R4-04','R4-08','R4-14','R4-19','R4-28','R4-32','R4-44'])
def test_v3_complete_evidence_alternatives(qid):
    g = BY_ID[qid]
    for evidence in g['evidence_sets']:
        assert grade_one(g, record(g, g['reference_answer'], evidence), {}, {})['evidence'] == 1


def test_v3_source_boundaries_and_required_steps():
    assert '105' not in BY_ID['R4-02']['reference_answer']
    assert 'Letter/A4 크기 이상' not in BY_ID['R4-03']['reference_answer']
    assert '작동 20~80%' in BY_ID['R4-11']['reference_answer']
    assert '무선 상태 아이콘' in BY_ID['R4-30']['rubric']['facts'][3]['statement']
    assert '2바이트' in BY_ID['R4-30']['rubric']['facts'][0]['statement']
    assert '청소' not in BY_ID['R4-33']['reference_answer']
    assert '직선형' in BY_ID['R4-35']['rubric']['facts'][0]['statement']
    assert '트위스트 페어' in BY_ID['R4-35']['rubric']['facts'][0]['statement']
    assert '레이저의 기재 최대값' in BY_ID['R4-38']['question']
    assert '실제 총 인쇄비용(원/장)' in BY_ID['R4-46']['question']
    assert BY_ID['R4-32']['reasoning_category'] == 'cross_document_synthesis'


@pytest.mark.parametrize('qid,answer', [
    ('R4-06', 'A5 크기는 지원하지만 광택지는 일반·재생 용지가 아니므로 자동 양면 인쇄할 수 없습니다.'),
    ('R4-12', 'Progressive JPEG와 Photo L 모두 USB 직접 사진 인쇄에서 지원하지 않습니다.'),
    ('R4-22', '모뎀은 19200bps, 주소록은 160위치, 메모리 전송은 230페이지 차이입니다.'),
    ('R4-25', '일반 인쇄는 레이저가 약 8dB(A) 낮고, 레이저 저소음 모드와의 차이는 약 13dB(A)입니다.'),
])
def test_v3_minimal_answers_explicitly_reviewed(qid, answer):
    g = BY_ID[qid]
    assert grade_one(g, record(g, answer), {}, {})['answer'] is None
    assert grade_one(g, record(g, answer), {}, decision(g, answer))['answer'] == 1


@pytest.mark.parametrize('qid,answer,failed', [
    ('R4-30', 'HL은 한국 사양 10자(2바이트) 또는 20자(1바이트) 2줄 LCD, 메뉴→네트워크→WLAN(Wi-Fi)→네트워크 찾기입니다. MFC는 2.7인치 컬러 터치스크린이며 Wi-Fi 네트워크 찾기를 선택합니다.', 'F4'),
    ('R4-35', '두 모델 모두 카테고리5 이상 케이블과 2m 이하 USB 2.0 케이블을 사용합니다.', 'F1'),
])
def test_v3_missing_required_detail_fails_review(qid, answer, failed):
    g = BY_ID[qid]
    assert grade_one(g, record(g, answer), {}, decision(g, answer, failed))['answer'] == 0

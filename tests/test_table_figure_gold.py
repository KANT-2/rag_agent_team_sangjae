"""Table/figure gold regression: wrong associations must not earn full credit."""
import json
from pathlib import Path

import pytest

from eval.metrics import grade_one

ROOT = Path(__file__).resolve().parents[1]
GOLD = [json.loads(line) for line in (ROOT / 'eval/table_figure_50_gold.jsonl').read_text(encoding='utf-8').splitlines()]
BY_ID = {g['question_id']: g for g in GOLD}
NEGATIVE = json.loads((ROOT / 'eval/audits/table_figure_50_negative_cases.json').read_text(encoding='utf-8'))


def grade(qid, answer, evidence=None):
    g = BY_ID[qid]
    return grade_one(g, {'status': 'OK', 'response': {
        'answer': answer, 'abstained': False,
        'evidence': g['gold'] if evidence is None else evidence,
    }}, {}, {})


def test_requests_stay_aligned():
    requests = json.loads((ROOT / 'eval/table_figure_50_requests.json').read_text(encoding='utf-8'))
    assert len(requests) == len(GOLD) == 50
    assert len({g['question_id'] for g in GOLD}) == 50
    assert [r['question'] for r in requests] == [g['question'] for g in GOLD]


def test_user_phrased_baseline():
    folder = ROOT / 'eval'
    rows = [json.loads(line) for line in (folder / 'table_figure_50_paraphrase_gold.jsonl').read_text(encoding='utf8').splitlines()]
    requests = json.loads((folder / 'table_figure_50_paraphrase_requests.json').read_text(encoding='utf8'))
    assert len(rows) == len({g['question_id'] for g in rows}) == 50
    assert requests == [{'request_id': g['question_id'], 'question': g['question']} for g in rows]
    for g, original in zip(rows[:45], GOLD[:45]):
        assert g['paired_with'] == original['question_id']
        assert g['question'] != original['question'] == g['original_question']
        assert g['rubric'] == original['rubric']
        for answer in g['reviewed_answers']:
            assert grade_one(g, {'response': {'answer': answer['answer']}}, {}, {})['answer'] == answer['score']
    assert [g['question_id'] for g in rows[45:]] == [f'TF-N{i}' for i in range(1, 6)]
    assert all(g['type'] == 'no_evidence' for g in rows[45:])


@pytest.mark.parametrize('g', GOLD[:45], ids=lambda g: g['question_id'])
def test_reference_answers(g):
    result = grade(g['question_id'], '\n'.join(g['key_facts']))
    assert result['answer'] == 1, result['answer_reason']
    assert result['evidence'] == 1


@pytest.mark.parametrize('case', NEGATIVE, ids=lambda c: c['question_id'])
def test_wrong_answers_rejected(case):
    assert grade(case['question_id'], case['synthetic_wrong_answer'])['answer'] == 0


@pytest.mark.parametrize(('qid', 'answer'), [
    ('TF-02', '길이: 147.3에서 355.6 mm; 너비: 105에서 215.9 mm; 평량: 60에서 105 g/m2'),
    ('TF-06', 'DCP-T730DW는 최대 1200 × 2400dpi입니다.\nDCP-T530DW는 최대 1200 × 1800dpi입니다.'),
    ('TF-13', 'DCP-L2640DW는 미지원이며 MFC-L2885DW는 ADF 자동 양면 스캔이 가능합니다.'),
    ('TF-14', 'IMAP4: 993, SSL\nPOP3: 995, SSL\nSMTP: 587, TLS'),
    ('TF-17', 'WEP 64/128비트, WPA-PSK(TKIP/AES), WPA2-PSK(TKIP/AES), WPA3-SAE(AES). Wi-Fi Direct에서는 WPA2-PSK(AES)만 지원합니다.'),
    ('TF-28', '봉합부는 왼쪽에 놓고, 인쇄할 면은 위를 향하게 합니다.'),
    ('TF-37', 'MFC-T930DW만 이 단계를 수행합니다.'),
    ('TF-38', 'DCP-T830DW: 2-B\nDCP-T730DW: 2-A'),
    ('TF-39', '[제품에서 설정] 화면에서는 오른쪽 버튼입니다.\nQR 코드 화면에서는 왼쪽 버튼입니다.'),
    ('TF-43', '기본값은 켜짐(On)입니다. HL-L2464DW: 메뉴 > 일반 설정 > 용지함 설정 > 용지 확인. MFC-L2885DW: 설정 > 모든 설정 > 일반 설정 > 용지함 설정 > 용지 확인.'),
    ('TF-45', '#, *, 0 버튼입니다.'),
])
def test_valid_variants(qid, answer):
    result = grade(qid, answer)
    # Unreviewed paraphrases must be pending, never falsely marked incorrect.
    assert result['answer'] in (1, None), result['answer_reason']
    if result['answer'] is None:
        assert result.get('semantic_review')


@pytest.mark.parametrize('qid', ['TF-15', 'TF-17', 'TF-24', 'TF-25', 'TF-29'])
def test_partial_evidence_rejected(qid):
    g = BY_ID[qid]
    assert grade(qid, '\n'.join(g['key_facts']), g['gold'][:1])['evidence'] == 0


def test_photo_loading_complete_alternative():
    g = BY_ID['TF-32']
    answer = '\n'.join(g['key_facts'])
    assert grade('TF-32', answer, g['gold'][:1])['evidence'] == 0
    assert grade('TF-32', answer, g['gold'][1:])['evidence'] == 1


@pytest.mark.parametrize(('qid', 'doc', 'pages', 'expected'), [
    ('TF-35', 'MAN-INKJET-CVT830', [398], 0),
    ('TF-35', 'QSG-INKJET-CVT830', [5], 1),
    ('TF-38', 'QSG-INKJET-CVT830', [2], 0),
    ('TF-38', 'QSG-INKJET-CVT830', [1], 1),
    ('TF-44', 'MAN-LASER-CVL2508', [578], 0),
    ('TF-44', 'MAN-LASER-CVL2508', [585], 0),
    ('TF-44', 'MAN-LASER-CVL2508', [578, 585], 1),
])
def test_pdf_reviewed_citations(qid, doc, pages, expected):
    citations = [{'document_id': doc, 'pdf_page': p} for p in pages]
    assert grade(qid, '\n'.join(BY_ID[qid]['key_facts']), citations)['evidence'] == expected


def test_symbols_page_without_zero_is_insufficient():
    assert grade('TF-45', '0, *, # 버튼', [{'document_id': 'MAN-INKJET-CVT830', 'pdf_page': 21}])['evidence'] == 0


LANGUAGE_CASES = json.loads((ROOT / 'eval/audits/table_figure_50_language_cases.json').read_text(encoding='utf-8'))


@pytest.mark.parametrize('case', LANGUAGE_CASES, ids=lambda c: c['question_id'])
def test_reviewed_language_and_model_associations(case):
    result = grade(case['question_id'], case['answer'])
    assert result['answer'] == case['expected'], result['answer_reason']


def test_merged_footnote_citation_contract():
    g = BY_ID['TF-05']
    answer = '\n'.join(g['key_facts'])
    assert grade('TF-05', answer, g['gold'][:1])['evidence'] == 1
    assert grade('TF-05', answer, g['gold'])['evidence'] == 1
    assert grade('TF-05', answer, g['gold'][1:])['evidence'] == 0


@pytest.mark.parametrize('case', LANGUAGE_CASES, ids=lambda c: c['question_id'])
def test_qsg_grader_same_constraints(case):
    from eval.grade_qsg_selfcheck import judge
    g = BY_ID[case['question_id']]
    result = judge(g, {'answer': case['answer'], 'evidence': g['gold'], 'abstained': False})
    assert result[0] == bool(case['expected'])


SEMANTIC_CASES = json.loads((ROOT / 'eval/audits/table_figure_50_semantic_cases.json').read_text(encoding='utf-8'))


@pytest.mark.parametrize('case', SEMANTIC_CASES, ids=lambda c: c['qid'])
def test_reviewed_semantic_counterexamples(case):
    assert grade(case['qid'], case['answer'])['answer'] == case['expected']


def test_new_answer_is_not_auto_passed_by_keywords():
    answer = '길이는 215.9mm이고 너비는 297mm, 무게는 2kg이라는 답변을 드립니다.'
    result = grade('TF-01', answer)
    assert result['answer'] is None
    assert result['semantic_review']['answer'] == answer


def test_fact_review_and_stale_review_protection():
    import copy
    from eval.metrics import summarize
    qid = 'TF-01'
    answer = '문서 최대 길이는 297mm, 너비는 215.9mm이며 최대 중량은 2kg입니다.'
    pending = grade(qid, answer)
    assert pending['answer'] is None
    assert summarize([pending])['answer_graded_n'] == 0
    assert summarize([pending])['answer_ungraded_n'] == 1
    decision = copy.deepcopy(pending['semantic_review'])
    decision.update(fact_verdicts={k: True for k in decision['fact_verdicts']},
                    contradiction=False, reviewer='test reviewer', reason='세 항목의 관계 확인')
    def score(text=answer, gold=BY_ID[qid], review=decision):
        return grade_one(gold, {'response': {'answer': text, 'evidence': gold['gold'], 'abstained': False}}, {}, {qid: review})
    assert score()['answer'] == 1
    assert score(answer + ' 추가 문장')['answer'] is None
    updated = copy.deepcopy(BY_ID[qid])
    updated['rubric']['facts'][0]['statement'] += ' 기준 변경'
    assert score(gold=updated)['answer'] is None
    decision['fact_verdicts']['F1'] = False
    assert score()['answer'] == 0
    decision['fact_verdicts']['F1'] = True
    decision['contradiction'] = True
    assert score()['answer'] == 0
    decision['contradiction'] = None
    assert score()['answer'] is None


def test_full_answer_matching_cannot_ignore_extra_contradiction():
    g = BY_ID['TF-01']
    answer = '\n'.join(g['key_facts']) + '\n앞서 적은 값은 모두 틀립니다.'
    assert grade('TF-01', answer)['answer'] is None


def test_qsg_preserves_pending_state():
    from eval.grade_qsg_selfcheck import judge
    assert judge(BY_ID['TF-01'], {'answer': '새로운 표현의 미검토 답변', 'abstained': False})[0] is None


def test_cli_review_export_and_import(tmp_path):
    import subprocess
    import sys
    gold_path = tmp_path / 'gold.jsonl'
    run_path = tmp_path / 'run.jsonl'
    review_path = tmp_path / 'review.json'
    remaining_path = tmp_path / 'remaining.json'
    gold_path.write_text(json.dumps(BY_ID['TF-01'], ensure_ascii=False) + '\n', encoding='utf-8')
    run_path.write_text(json.dumps({'question_id': 'TF-01', 'status': 'OK', 'response': {
        'answer': '최대 문서 크기: 길이 297mm, 너비 215.9mm. 중량 제한은 2kg입니다.',
        'abstained': False, 'evidence': BY_ID['TF-01']['gold'],
    }}, ensure_ascii=False) + '\n', encoding='utf-8')
    command = [sys.executable, '-X', 'utf8', str(ROOT / 'eval/metrics.py'),
               '--gold', str(gold_path), '--run', str(run_path), '--chunks', str(tmp_path / 'missing.jsonl')]
    subprocess.run(command + ['--review-out', str(review_path)], cwd=ROOT, check=True, capture_output=True)
    reviews = json.loads(review_path.read_text(encoding='utf-8'))
    r = reviews['TF-01']
    r.update(fact_verdicts={f: True for f in r['fact_verdicts']}, contradiction=False,
             reviewer='test reviewer', reason='문서의 길이·너비·무게를 확인')
    review_path.write_text(json.dumps(reviews, ensure_ascii=False), encoding='utf-8')
    result = subprocess.run(command + ['--manual', str(review_path), '--review-out', str(remaining_path)],
                            cwd=ROOT, check=True, capture_output=True, encoding='utf-8')
    assert json.loads(remaining_path.read_text(encoding='utf-8')) == {}
    assert '| Answer | 1/1' in result.stdout


def test_reviewed_answer_invalidated_by_rubric_change():
    import copy
    g = copy.deepcopy(BY_ID['TF-01'])
    g['rubric']['facts'][0]['statement'] += ' 새로운 조건'
    r = grade_one(g, {'response': {'answer': '\n'.join(g['key_facts']), 'abstained': False}}, {}, {})
    assert r['answer'] is None

"""Conservative semantic grading: reviewed answers or explicit fact-level review.

This does NOT infer entailment from keyword presence. Unknown paraphrases remain
ungraded until reviewed; verdicts are bound to both answer and rubric hashes.
"""
import hashlib
import json
import re
import unicodedata


def normalize(text):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', text)).casefold()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def review_item(gold, answer):
    return {
        'question': gold['question'], 'answer': answer,
        'answer_sha256': fingerprint(answer),
        'rubric_sha256': fingerprint({'question': gold['question'], 'rubric': gold['rubric']}),
        'rubric': gold['rubric'], 'sources': gold.get('gold', []),
        'fact_verdicts': {f['id']: None for f in gold['rubric']['facts']},
        'contradiction': None, 'reviewer': '', 'reason': '',
    }


def semantic_grade(gold, answer, manual):
    if not answer.strip():
        return 0, '빈 답', None
    item = review_item(gold, answer)
    decision = manual.get(gold['question_id'])
    if isinstance(decision, dict):
        valid = (decision.get('answer_sha256') == item['answer_sha256']
                 and decision.get('rubric_sha256') == item['rubric_sha256']
                 and isinstance(decision.get('reviewer'), str) and bool(decision['reviewer'].strip())
                 and isinstance(decision.get('reason'), str) and bool(decision['reason'].strip())
                 and type(decision.get('contradiction')) is bool)
        verdicts = decision.get('fact_verdicts', {})
        valid = valid and isinstance(verdicts, dict) and set(verdicts) == set(item['fact_verdicts'])
        valid = valid and all(type(v) is bool for v in verdicts.values())
        if valid:
            return int(all(verdicts.values()) and not decision['contradiction']), decision['reason'], None
        return None, '의미 검토 필요: 미완료 또는 답변/기준 해시 불일치', item
    # Only complete, previously reviewed answers may bypass semantic review.
    norm = normalize(answer)
    for approved in gold.get('reviewed_answers', []):
        if (approved.get('rubric_sha256') == item['rubric_sha256']
                and normalize(approved['answer']) == norm):
            return approved['score'], '검토된 전체 답변 일치: ' + approved['reason'], None
    return None, '의미 검토 필요: 대상·값·조건·부정 여부를 필수 사실별로 확인', item

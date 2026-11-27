# eval/

현재 팀 회귀는 [284문항 답지와 실행 방법](contest284_gold.md)을 사용한다. 기존 254문항에 공식 제출 #44의 질문 30개와 팀이 검수한 PDF 정답을 추가했다. [표·그림 사용자형 50문항](table_figure_50_paraphrase_gold.jsonl)은 별도로 집계한다. 기존 254문항 실험은 [11/25 팀 인계](../experiments/2026-11-25/v5-mock/README.md)에 있다.

## Day-5 전체 모의고사

문항 테스트에서 **Day-5 전체 734문항 (PDF 6종)** 카드 하나를 선택한다. [6종 기준 통합 답지](day5_734_gold.jsonl)는 합성 224, 기출 210, 상재 V1~V4 250, 희주 50문항으로 구성된다. 개별 세트는 각 행의 `day5_set`으로 구분한다. 과거 제출의 재채점에는 해당 회차의 기존 답지를 사용한다.

브로슈어 추가로 기출 D1-S08-03·D1-S08-18·HEAVY-27이 정답형으로 바뀌었다. 전체 집계는 정답형 656, 근거 없음 62, 대상 밖 16이다. R3-50은 첫 복사 시간만 확인되고 음향 파워는 확인되지 않아 거부를 유지한다. HEAVY의 정답형과 출처 해석이 필요한 일부 문항은 새 답변 표현을 의미 검토로 확정한다.

```shell
python eval/metrics.py --gold eval/day5_734_gold.jsonl --run runs/<run_id>.jsonl
```

| 파일 | 내용 |
|---|---|
| `dev_gold.jsonl` | 공개 DEV 10문항과 정답 근거 (#3, 형식은 `docs/interfaces.md` 5절). 원문 대조 후 작성 |
| `dev_gold.example.jsonl` | 형식 확인·평가기 시험용 예시 2문항 (정답형 1, 근거 없음 1). **실제 공개 문항이 아님** |
| `run_eval.py` | `/agent/invoke`를 순서대로 호출하고 `runs/<run_id>.jsonl`에 기록 (#24) |
| `metrics.py` | 실행 로그 + 정답표 → Hit@5·Evidence·Answer·Abstention·P50/P95·토큰 리포트 (#26). `run_eval.py`가 실행 끝에 자동 호출 |
| `compare_runs.py` | 두 실행 로그를 같은 정답표로 채점해 나빠진·좋아진 문항을 보여 줌 (제출 전 회귀 확인) |
| `check_gold.py` | 정답표를 원본 PDF와 대조 — 빠진 대체 근거 페이지, 조건별 다른 값, 넓은 key fact를 찾음 |

`dev_gold.jsonl`이 없으면 `run_eval.py`는 예시 파일로 실행하고 경고를 출력합니다.

## 지표 계산 (#26)

```
python eval/metrics.py --gold eval/holdout_gold.jsonl --run runs/holdout-hybrid-a94fa60.jsonl --out runs/holdout-hybrid-a94fa60.report.md
```

- **Hit@5·Evidence** 분모는 정답형 문항이에요. `role`이 `value`인 근거 페이지만 인정하고, `page_span`은 `data/chunks/chunks.jsonl`이 있으면 읽어요.
- **Answer**는 정답표에 `key_any`가 있는 문항만 자동 채점해요(QSG 세트). DEV·H·P처럼 `key_facts`만 있으면 `--manual grades.json`(`{"H08": 0.5}`)으로 사람이 준 점수를 넣고, 없으면 '미채점'으로 따로 세요.
- 오류·타임아웃은 모든 지표 0점이고 거부로 세지 않아요. 정답형에서는 `abstained=true`만 거부로 봐요.
- `run_eval.py`로 실행하면 `runs/<run_id>.report.md`가 생기고 score_log의 Hit@5·Answer 칸이 채워져요.

## 제출 전 회귀 확인

오늘 제출 후보로 돌린 로그를 기준 로그(어제 제출 버전 등)와 비교해요.

```
python eval/compare_runs.py --gold eval/dev_gold.jsonl --before runs/<기준>.jsonl --after runs/<후보>.jsonl --fail-on-regression
```

- 지표 전후 표와 함께 **나빠진 문항**(1→0, 정상 거부→답변, 성공→오류)과 좋아진 문항을 답변 원문과 같이 보여 줘요.
- `--fail-on-regression`이면 나빠진 문항이 있을 때 종료 코드 1이에요. 확인하기 전에는 그 SHA로 제출하지 않아요.
- 생성 결과는 실행마다 흔들려요. 나빠진 문항은 같은 버전을 한 번 더 돌려 재현되는지 본 뒤 판단해요.
- `run_qsg_selfcheck.py` 출력 형식도 그대로 넣을 수 있어요 (metrics.py가 자동 변환).

## 정답표 만들 때 (재발 방지)

H01·H09·P10·P18·P19에서 **같은 사실이 실린 다른 페이지를 정답표에서 빠뜨린** 일이 반복됐어요(상재님 #66·#73에서 보완). 문항을 만들거나 고칠 때마다:

```
python eval/check_gold.py eval/practice_gold.jsonl eval/holdout_gold.jsonl eval/dev_gold.jsonl
```

- **ERROR** 정답 페이지에 key fact 값이 없음 → 페이지 번호(PDF 1-based)나 값 오류. 종료 코드 1
- **WARN** 같은 값·같은 문장이 다른 페이지에도 있음 → 원문을 보고 대체 근거로 넣을지 결정 (사양표 + 본문 절, 표가 다음 쪽으로 이어지는 경우가 많아요)
- **WARN** key fact가 너무 넓음 ("용지함 용량") → 값과 조건까지 ("최대 150매, 80gsm 일반 용지")
- **INFO** 정답 페이지에 같은 단위의 다른 값(인쇄/복사, 작동/보관, 모델 그룹), 다음 쪽이 같은 절의 이어짐

자동 점검은 후보만 보여 줘요. 추가·수정은 원문을 직접 보고 정하고, 모델 답을 본 뒤 정답표를 넓힌 경우는 PR에 적어 두세요(그 세트 점수는 낙관적이 돼요).
원본 PDF 글자는 처음 실행 때 `data/derived/pages.json`(Git 밖)에 저장해요.

## Brother 4종 상세형 200문항 · 거절 문항 세트 (11/24)

사용자 요청으로 사용자형(대충의 질문) V01~V50을 문서별 50개씩 제거했습니다. S01~S50만 남겼으며 기존 파일명과 상세형 ID·질문·정답은 유지합니다. 과거 400문항 감사 기록은 당시 기준입니다.

**11/25: 점수용 정답표는 질문에 모델명이 있는 문항만 남겼습니다** (`eval/model_named.py`). 공식 평가 질문은 모두 모델명을 포함하고, 모델명 없는 질문은 생성 단계가 답의 model 칸을 채우면 답이 통째로 버려지는 등 공식과 다른 조건으로 점수를 흔들었습니다. 전체 200문항은 `*_all.jsonl`에 그대로 두고 생성기 입력과 규칙 테스트에 씁니다. 거절 세트에서 RJ-N11(주가), QSG 모호형에서 QV42~QV46을 뺐습니다.

| 파일 | 내용 |
|---|---|
| `brother400_gold.jsonl` | 점수용 PDF판: 상세형 중 질문에 모델명이 있는 25문항. 전체 200문항은 `brother400_gold_all.jsonl` (`fix_brother400_gold.py`가 둘 다 씀) |
| `fix_brother400_gold.py` · `b400_repairs_*.py` | 원문 근거, 모델·수치 대응, 조건·절차를 보정합니다. PDF판을 생성한 다음 대회판을 생성합니다. |
| `brother400_contest_gold.jsonl` · `make_brother400_contest.py` | 점수용 대회판: 대회판 질문(대상 모델명으로 고친 문구 포함)에 모델명이 있는 37문항. 전체 200문항(정답형 197 + 범위 밖 ML-S22, ML-S28·S30 점수 제외)은 `brother400_contest_gold_all.jsonl` |
| `brother_refusal_gold.jsonl` · `make_refusal_gold.py` | 거절 22문항 (11/25 모델명 없는 RJ-N11 주가 제외): 근거 없음 8(가격·출시일·보증 기간·운영 시간·제조국·중고 시세·최저가·주가, 표현이 PDF 1,108쪽에 없음을 자동 확인) + 범위 밖 15(형제 모델 13, 문서에 없는 모델·다른 회사 2). 3D 프린팅·카카오톡·공기청정은 사양으로 부분 답이 가능해 뺐어요 |

```
python eval/grade_qsg_selfcheck.py eval/brother400_gold.jsonl <응답.jsonl>
python eval/grade_qsg_selfcheck.py eval/brother_refusal_gold.jsonl <응답.jsonl>   # abstained=true만 거절로 인정
```

채점은 key 묶음 기반이라 키워드만 나열한 답도 통과할 수 있어요(순서·부정은 `require`·`forbid`가 있는 문항만 거름). 점수가 높게 나오면 답 원문을 함께 보세요.

B4는 두 판의 ID와 순서가 같아도 질문 문구가 다른 문항이 있습니다. 변경된 문항을 새 질문으로 실행한 뒤 같은 판의 응답과 합쳐 채점하세요. 중복·누락·질문 불일치는 오류로 처리합니다. Hit@5 비교 시 두 채점기에 같은 `--chunks` 파일을 지정하세요. `tests/fixtures/brother400_facts.jsonl`에는 PDF 원문과 대조한 독립 정답·오답과 시험 인용이 문항별로 들어 있습니다.

**점수 제외 (`exclude_reason`)**: 정답표에 이 필드가 있는 문항은 `metrics.py`·`grade_qsg_selfcheck.py` 둘 다 문항별 표에만 남기고 분모에서 빼요. 지금은 확인용 H14('MFC-T930DW로 3D 프린팅이 되나요?') 하나예요. 사양으로 부분 답이 가능해 거절만 정답으로 보기 애매하고, 과거 실행과 비교할 수 있게 문항은 남겨 뒀어요.

**분모 변경 (11/24, PR #108)**: DEV·확인용·연습은 여전히 44문항을 실행하지만 채점 대상은 **43개(정답형 39 + 거절형 4)**예요. #111까지는 거절형 분모가 5였으니, 전후를 비교할 때는 이전 저장 응답도 H14 제외 기준으로 다시 채점해서 맞춰요.

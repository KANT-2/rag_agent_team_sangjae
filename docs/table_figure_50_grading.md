# 표·그림 50문항 채점 기준

팀 회귀 기준은 Claude가 작성한 **사용자형 50문항**이다. TF-01-P~45-P는 원래 질문에 대응하고, TF-N1~N5는 새 거부 질문이다. 원문형 TF-01~50은 비교용으로 보관한다. 두 세트의 점수는 따로 보고한다. [기준 요청](../eval/table_figure_50_paraphrase_requests.json) · [기준 답지](../eval/table_figure_50_paraphrase_gold.jsonl)

2026-11-25: 정답형 45문항은 `reviewed_semantics` 모드를 사용한다. 근거 없음 5문항은 거부 여부를 채점한다.

[비교용 원문 요청](../eval/table_figure_50_requests.json) · [비교용 원문 답지](../eval/table_figure_50_gold.jsonl) · [50문항 원문 대조표](../experiments/2026-11-25/v5-mock/50문항-PDF-검증.md)

TF-15는 응용 프로그램 공간 1.3 GB와 550 MB가 필수다. TF-35와 TF-38은 각각 가이드 5쪽과 1쪽이 필수다. TF-44는 설명서 49쪽 또는 578+585쪽을 인정한다. TF-05는 각주를 포함한 461쪽 청크 정책을 유지한다.

## 점수의 의미

- 원문 기준으로 검토한 **전체 답변**과 일치하면 등록된 0/1점을 적용한다. 공백·대소문자·유니코드 정규화만 허용하며 부분 키워드 일치는 사용하지 않는다.
- 새로운 답변은 `answer: null` / **검토 대기**다. 이는 오답 0점이 아니다. 정규식이나 모델이 의미를 자동 판정하는 기능을 구현한 것은 아니다.
- `rubric.facts`의 대상·값·조건 연결, 부정·예외, 필수 단계와 순서를 검토한다. 모든 필수 사실이 맞고 모순이 없으면 1점, 하나라도 누락·오류이거나 모순이 있으면 0점이다.
- 오류 응답, 빈 답, 정답형 문항에 대한 답변 거부는 기존과 같이 0점이다.
- 답변 점수와 근거 페이지 점수는 별도다. TF-05는 p461 청크에 p462 각주가 병합된 현 코퍼스 기준으로 p461 인용을 인정한다.

검토 대기 문항은 Answer 분모에서 제외되며 대기 수를 함께 표시한다. **일부만 채점된 비율을 50문항 최종 정확도로 보고하지 않는다.** 이전 키워드 점수와 비교하려면 이전 답변도 같은 기준으로 재채점한다.

## 실행과 의미 검토

`eval/run_eval.py`는 대기 문항이 있으면 실행 결과 옆에 `<run-id>.review.json`을 만든다. 저장된 응답을 채점할 때도 검토 목록을 내보낼 수 있다.

```powershell
.venv\Scripts\python.exe eval/metrics.py --gold eval/table_figure_50_paraphrase_gold.jsonl --run runs/table-figure-50.jsonl --out runs/table-figure-50.report.md --review-out runs/table-figure-50.review.json
```

검토 JSON의 각 문항에는 실제 답변, 원문 페이지, 필수 사실이 포함된다. 원문을 확인한 뒤:

1. `fact_verdicts`의 각 F1/F2/...를 충족하면 `true`, 누락·오류이면 `false`로 기록한다. 애매하면 `null`을 유지한다.
2. 잘못된 추가 주장·모순이 있으면 `contradiction: true`, 없으면 `false`로 기록한다.
3. `reviewer`와 `reason`을 작성한다. 답변·정답 기준 해시는 수정하지 않는다.
4. 아래 명령으로 다시 채점한다. 검토 파일을 덮어쓰지 않도록 대기 목록 출력 경로는 다르게 지정한다.

```powershell
.venv\Scripts\python.exe eval/metrics.py --gold eval/table_figure_50_paraphrase_gold.jsonl --run runs/table-figure-50.jsonl --manual runs/table-figure-50.review.json --out runs/table-figure-50.reviewed.md --review-out runs/table-figure-50.remaining.json
```

검토 결과는 답변과 정답 기준의 SHA-256에 연결된다. 다른 답변, 변경된 기준, 미완료 검토는 점수로 확정하지 않는다. 기존 수동 숫자 점수만 넣어 이 모드를 우회할 수 없다.

`grade_qsg_selfcheck.py`도 같은 판정을 사용하며 미채점을 0점으로 바꾸지 않는다. 사실별 검토 결과를 반영하려면 위 `metrics.py --manual` 경로를 사용한다.

## 검증 범위

이전 22개 반례는 이미 원문 기준으로 판정한 답변이므로 검토 기록에 등록했다. 이들의 통과는 **검토 결과 적용 확인**이지, 처음 보는 문장을 자동으로 이해한다는 증거가 아니다. 별도 테스트로 미등록 답변의 대기 처리, 모순 문장 추가, 사실별 검토 반영, 오래된 답변/기준 해시 거부 및 두 채점기 일치를 확인한다. 모델 API 호출이나 비용은 발생하지 않는다.

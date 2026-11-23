# eval/

| 파일 | 내용 |
|---|---|
| `dev_gold.jsonl` | 공개 DEV 10문항과 정답 근거 (#3, 형식은 `docs/interfaces.md` 5절). 원문 대조 후 작성 |
| `dev_gold.example.jsonl` | 형식 확인·평가기 시험용 예시 2문항 (정답형 1, 근거 없음 1). **실제 공개 문항이 아님** |
| `run_eval.py` | `/agent/invoke`를 순서대로 호출하고 `runs/<run_id>.jsonl`에 기록 (#24) |
| `check_gold.py` | 정답표를 원본 PDF와 대조 — 빠진 대체 근거 페이지, 조건별 다른 값, 넓은 key fact를 찾음 |

`dev_gold.jsonl`이 없으면 `run_eval.py`는 예시 파일로 실행하고 경고를 출력합니다.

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

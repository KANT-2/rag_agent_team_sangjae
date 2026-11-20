# eval/

| 파일 | 내용 |
|---|---|
| `dev_gold.jsonl` | 공개 DEV 10문항과 정답 근거 (#3, 형식은 `docs/interfaces.md` 5절). 원문 대조 후 작성 |
| `dev_gold.example.jsonl` | 형식 확인·평가기 시험용 예시 2문항 (정답형 1, 근거 없음 1). **실제 공개 문항이 아님** |
| `run_eval.py` | `/agent/invoke`를 순서대로 호출하고 `runs/<run_id>.jsonl`에 기록 (#24) |

`dev_gold.jsonl`이 없으면 `run_eval.py`는 예시 파일로 실행하고 경고를 출력합니다.

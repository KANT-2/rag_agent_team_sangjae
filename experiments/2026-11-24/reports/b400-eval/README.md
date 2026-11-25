# 400문항 구성 비교 (B · 규칙 재조회 · LLM 재조회)

11/24 제출 #30 이후 검색 방식 비교의 후속. 팀 194문항은 B가 만점이라 차이를 보기 어려워, 튜닝에 쓰지 않은 Gemini 400문항으로 비교한다.

## 세트 (sets.py → gold.jsonl)

| 출처 | 문항 | 비고 |
|---|---:|---|
| origin/main `eval/brother400_contest_gold.jsonl` (#132 이후 상세형만, 대회 대상 모델 기준) | 200 | 질문에 대상 모델명이 있는 문항은 37개뿐 → report의 '모델 있음/없음' 표를 따로 본다. `exclude_reason` 문항은 점수 제외 |
| origin/main `eval/brother_refusal_gold.jsonl` | 23 | 범위 밖 15, 근거 없음 8 (REF-out_of_scope / REF-no_evidence로 따로 집계) |
| `brother_contest_model_variants.jsonl` (variants.py, 11/24 추가) | 153 | 모델 없는 177문항을 대회 형식으로 바꾼 변형. 제외 24(문서 메타·쪽·단계 번호·L2920DW 전용), 검토 필요 8. 상세는 `variants.review.md` |
| `menu_gold.jsonl` (이번에 추가) | 12 | 400문항에 없는 메뉴·설정 표 질문. PDF 431~446쪽(잉크젯), 568~609쪽(레이저)에서 경로를 확인해 작성 |

문항마다 `tags`(출처·문서·문체·표 유형·표 여러 쪽·대회 범위)를 붙여 유형별로 집계한다.

전체 388문항을 돌린 뒤 report의 '대회 형식 여부' 표를 1차 지표로 본다(원문 b400 중 모델 없는 177문항은 '원문(모델 없음)'으로 따로 집계). 시간을 줄이려면 `run.py b --sources b400_model,menu,refusal`로 188문항만 먼저 돌린다(원문 b400 중 모델 있는 23문항은 빠짐).

## 구성 (run.py)

| 구성 | 내용 |
|---|---|
| `b` | 제출 B 그대로 (`app.pipeline.answer`) |
| `toc_rule` | B 응답을 받은 뒤 **질문 형태 규칙**으로 재조회 여부 결정 → 목차 경로. 방법 질문인데 인용에 번호 단계가 없으면 거부 |
| `toc_llm` | B 응답을 받은 뒤 retrieval-design/gate.py와 같은 **LLM 충분성 판정** → 목차 경로 |

규칙 재조회 사유(gates.py): 기존 거부 / 단계 순서('먼저·직전·~기 전에·다음에·이후') / 두 모델 이상 + 메뉴·경로 / '함께·동시에·여러 개' / 두 가지를 묻는 질문 / 조작 방법. 400+12문항에서 거부 외 사유로 걸리는 문항은 92개(22%).

목차 경로(route)와 원문 선택 지침은 retrieval-design/gen.py와 같다. 재조회 문항의 B 상위 5개도 후보에 남긴다.

## 실행 (Windows, retrieval-design과 같은 7cbe996 작업 트리에서)

```
cd <7cbe996 작업 트리>
python cache\day2-1124\b400-eval\sets.py
python cache\day2-1124\b400-eval\run.py b --limit 5      # 연결 확인
python cache\day2-1124\b400-eval\run.py b
python cache\day2-1124\b400-eval\run.py toc_rule
python cache\day2-1124\b400-eval\run.py toc_llm
python cache\day2-1124\b400-eval\report.py
```

- 결과: `runs/{b,toc_rule,toc_llm}.jsonl`, 집계 `report.md`. 중간에 멈춰도 다시 실행하면 이어 달린다.
- `toc_*`는 `runs/b.jsonl`의 B 응답을 이어받아 재조회 문항만 새로 생성한다. 같은 B 응답 위에서 비교하므로 생성 흔들림이 판정 차이에 섞이지 않는다.
- envrun.py가 커밋·색인(`flow-eval-v4.10-b85f9625`)·청크 해시·DB 청크 수를 확인한다. 공식 제출·운영 서버와 무관한 로컬 실험.

## 읽는 법

- 자동 채점은 key_any 기반이라 키가 느슨하거나 엄격한 문항이 섞여 있다. **절대 점수보다 report.md의 '판정이 바뀐 문항'을 PDF로 확인**하는 데 쓴다.
- 생성 결과가 흔들리므로 바뀐 문항은 `run.py <arm> --only ID,...`로 별도 파일에 2~3회 더 돌려 재현을 본다(같은 파일에는 이미 있는 ID를 건너뛰므로 runs 폴더를 복사해서 실행).
- 지연은 B 시간 + 판정 + 재조회 시간의 합(서버였다면 순차). 60초 제한과 내부 마감 50초에 걸리는 문항이 있는지 '최대' 칸을 본다.

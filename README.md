# rag_agent_team_sangjae

Brother 프린터·복합기 10개 모델의 기술지원 질문에, 한국어 공식 PDF 2종에서 해당 모델의 근거를 찾아 페이지까지 인용해 답하는 RAG Agent입니다. (프로젝트 3 · Brother RAG Agent 정확도 경진대회, AX2반 나조)

- 공식 평가는 Portal Runner가 이 저장소의 서버(`POST /agent/invoke`)를 터널 주소로 호출해 진행합니다.
- 자료에 없는 질문에는 근거 부족을 알리고 거부합니다.

> 🚧 작성 중입니다. 각 항목은 해당 이슈가 끝날 때 채웁니다.

## 팀

| 역할 | 담당 | 주요 산출물 |
|---|---|---|
| A · 데이터 | 채희주 | `sources.csv`, `chunks.jsonl`, 별칭 사전, BM25 색인, `check_citations()` |
| B · 검색·생성 | 이상재 | 임베딩·pgvector, A/B/C 검색, `generate`, 생성 모델 2개 |
| C · 서버·평가 | 심우섭 | FastAPI 서버·터널, `run_eval.py`, 지표, Streamlit, 캐싱, 재현 |

## 요구 환경

- Python 3.12 (`.python-version`)
- 의존성: `requirements.txt` (모든 패키지 버전 고정)

## 설치

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # 값을 채운다. .env는 커밋하지 않는다.
```

## 실행

| 무엇 | 명령 | 이슈 |
|---|---|---|
| 서버 | _작성 예정_ | #23 |
| 터널 | _작성 예정_ | #23 |
| DEV 10문항 평가 | _작성 예정_ | #24 |
| 화면 | _작성 예정_ | #27 |

## 재현 절차

공식 URL로 PDF 받기 → SHA-256 확인 → `build_chunks` → `build_index` → 서버 실행 → `run_eval`

세부 명령은 각 단계가 구현되면 채웁니다 (#30).

## 저장소에 올리지 않는 것

PDF 원문, 정제 결과, 청크, 색인, 캐시, `.env`, API 키, 비공개 문항은 커밋하지 않습니다. `.gitignore`에 등록돼 있으며, 원문은 공식 URL·버전·SHA-256과 재현 절차로만 공유합니다.

## 협업 규칙

### 작업 흐름: 이슈 1개 = 작업 → AI 검증 → `main` 머지 → 팀 공유

1. **작업:** 이슈 단위로 작업합니다. 브랜치는 선택이며, 쓰는 경우 `<역할>/<이슈번호>-<짧은설명>` (예: `c/22-repo-setup`).
2. **AI 검증:** 머지 전에 각자 AI로 변경분을 검증합니다. 아래 "머지 전 체크리스트"를 기준으로 합니다.
3. **머지:** 이슈가 끝날 때마다 바로 `main`에 머지(또는 push)합니다. 다른 사람 리뷰를 기다리지 않습니다.
4. **공유:** 머지했으면 바로 말로 알리거나 Slack에 올립니다. 예) `main 머지했어요 (#22 저장소 세팅) → git pull 해 주세요`
5. **pull:** 작업을 시작하기 전과 공유를 받은 뒤에는 `git pull`을 먼저 합니다.

### 머지 전 체크리스트 (AI 검증 기준)

- [ ] 로컬에서 실행해 봤다 (서버·스크립트가 있으면 실제로 돌려 봄)
- [ ] PDF·청크·색인·`.env`·API 키가 커밋에 없다 (`git status`로 확인)
- [ ] 새 패키지는 `requirements.txt`에 `==`로 버전을 고정해 추가했다
- [ ] 약속한 형식(청크·검색·생성·로그·정답 근거, `/agent/invoke` 응답)을 깨지 않았다
- [ ] 실험이면 바꾼 것은 하나뿐이고, 설정·커밋·결과를 `experiments/score_log.md`에 남겼다
- [ ] `main`을 pull한 뒤 충돌 없이 머지된다

### 그 밖의 규칙

- 커밋 메시지에 이슈 번호를 적습니다. 예) `chore: 저장소 초기 세팅 (#22)`. `closes #22`를 넣으면 머지할 때 이슈가 닫힙니다.
- Portal 공식 제출은 하루 2회입니다. 제출마다 git 태그·SHA·설정·결과를 `experiments/score_log.md`에 기록합니다.
- 공식 제출 SHA를 정한 뒤에는 그 SHA를 바꾸는 머지를 하지 않습니다 (제출 동안 서버는 제출 SHA 그대로 유지).

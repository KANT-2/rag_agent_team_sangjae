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

- `main`에 직접 push하지 않습니다. 브랜치 → PR → **다른 역할 1명 리뷰** → 머지.
- 리뷰 순환: A(희주) → B(상재) 리뷰, B → C(우섭) 리뷰, C → A 리뷰.
- 브랜치 이름: `<역할>/<이슈번호>-<짧은설명>` 예) `c/22-repo-setup`
- 커밋·PR에 이슈 번호를 적습니다. 예) `chore: 저장소 초기 세팅 (#22)`
- 새 패키지는 `requirements.txt`에 `==`로 버전을 고정해 추가합니다.
- 실험은 한 번에 하나만 바꾸고, 설정·커밋·결과를 `experiments/score_log.md`에 남깁니다.
- Portal 공식 제출은 하루 2회입니다. 제출마다 git 태그·SHA·설정·결과를 기록합니다.

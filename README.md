# rag_agent_team_sangjae

Brother 프린터·복합기 10개 모델의 기술지원 질문에, 한국어 공식 PDF 4권(온라인 설명서 2권·빠른 설정 가이드 2권)에서 해당 모델의 근거를 찾아 페이지까지 인용해 답하는 RAG Agent입니다. (프로젝트 3 · Brother RAG Agent 정확도 경진대회, AX2반 나조)

- 공식 평가는 Portal Runner가 등록된 서버의 `POST /agent/invoke`를 호출해 진행합니다.
- 자료에 없는 질문에는 근거 부족을 알리고 거부합니다.

검색 실험과 비교할 대회 채점 코드·팀별 실험 기록은 [Upstage 경진대회 참고자료](docs/upstage-competition-references.md)에 정리했습니다.

문항 테스트의 **전체 모의고사는 704문항**입니다. 팀 합성 224문항, 공식 기출 180문항, Day-4 추론 200문항, Day-5 혼합 추론 100문항을 포함합니다. 추론 문항은 [상재님-\*reasoning 50문항](<eval/상재님-reasoning 50문항-가이드.md>), [희주님-\*reasoning 50문항](<eval/희주님-reasoning 50문항-가이드.txt>), [상재님-reasoning_v2_50문항](<eval/상재님-reasoning_v2_50문항_guide.md>), [상재님-reasoning_v3_50문항](<eval/상재님-reasoning_v3_50문항_guide.md>), [상재님-reasoning_v4_100문항](<eval/상재님-reasoning_v4_100문항_guide.md>)으로 나눠 실행할 수도 있습니다.

11/25 팀 모의고사는 **284문항**입니다. 기존 254문항과 공식 제출 #44의 PDF 검수 문항 30개를 함께 실행합니다. 표·그림은 Claude 사용자형 50문항을 기준으로 별도 채점하고, 원문형은 비교에 씁니다. [284문항 답지·실행 방법](eval/contest284_gold.md) · [이전 v5 · 1,614청크 회귀 기록](experiments/2026-11-25/v5-mock/README.md) · [표·그림 50문항 채점 지침](docs/table_figure_50_grading.md)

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

### 공식 임베딩 벡터 색인 (#16)

프로젝트의 `.env`에 `OPENAI_API_KEY`를 설정한다. 색인과 질문 검색 모두 `text-embedding-3-small`에 `dimensions=1024`를 지정해 기존 pgvector 열과 차원을 맞춘다.

1. 로컬 pgvector 또는 Supabase Postgres의 연결 문자열을 `.env`의 `DATABASE_URL`에 넣는다. Supabase에서는 프로젝트의 **Connect**에서 Direct 또는 Session pooler 주소를 확인하고 `sslmode=require`를 사용한다.
   팀 계정처럼 스키마가 정해져 있으면 `.env`에 `DB_SCHEMA=<스키마>`를 함께 넣는다 (기본 `rag`). `init`은 이미 있는 스키마와 `vector` 확장은 다시 만들지 않아서, DB 수준 생성 권한이 없는 계정에서도 테이블 2개만 만든다.
2. 저장소 루트에서 아래 명령을 실행한다. 입력은 [인터페이스 1절](docs/interfaces.md)의 UTF-8 JSONL이며 `--index-version`은 실행 로그의 `config.index_version`과 맞춘다.

```bash
python -m scripts.index_chunks init
python -m scripts.index_chunks load data/chunks/chunks.jsonl --index-version v5-openai-1024
```

현재 main의 청크는 `chunker-v5`(1,614청크 = 설명서 1,576 + 빠른 설정 가이드 38, sha256 `7e82476b…faec`, 11/25 PDF 1,108쪽 전수 검수 — `docs/chunking_v4.md` 16·17절, Day-2 BROTHER10-PUBLIC-v2). 11/24 2차 제출 #39는 v4.13(1,601청크, `16209357…5410`)이에요. 청크를 다시 만들면 색인 버전 이름도 바꾸고 서버 `.env`의 `INDEX_VERSION`을 같은 이름으로 맞춰요. `app/config.py`의 기본값(`v4.1-openai-1024`)은 `.env`에 `INDEX_VERSION`이 없을 때만 쓰여요.

`rag.embeddings`는 모델명·리비전·본문으로 만든 키마다 정규화된 1024차원 벡터를 저장한다. 같은 본문은 재실행하거나 새 색인 버전을 만들 때도 재사용한다. `rag.chunks`에는 원래 청크 전체와 모델 필터용 `applicable_models` GIN 인덱스가 있다. 같은 색인 버전·청크 ID는 갱신하고, 입력에 없는 기존 청크는 유지한다. 청크 삭제를 반영한 전체 색인은 새 버전명으로 적재한다. 검색은 버전과 모델을 먼저 제한하고 코사인 거리로 정확 검색한다.

## 실행

| 무엇 | 명령 | 이슈 |
|---|---|---|
| 원본 PDF 받기·해시 확인 | `python scripts/fetch_sources.py` (출처는 `sources/sources.csv`) | #6 |
| 청크 만들기 | `python scripts/build_chunks.py` → `data/chunks/chunks.jsonl` (규칙: `docs/chunking_v1.md`, v2 변경·검수: `docs/chunking_v2.md`, v3 본문 표: `docs/chunking_v3.md`, v4 모델 블록: `docs/chunking_v4.md`) | #10 #14 |
| BM25 색인 | `python scripts/build_bm25.py` → `index/bm25.pkl` (`app/bm25.py`의 `BM25Index.search`) | #12 |
| 서버 | `uvicorn app.main:app --host 0.0.0.0 --port 8000` | #23 |
| 시연 화면 | 서버를 켠 뒤 `streamlit run ui/streamlit_app.py` → http://localhost:8501 (Windows는 `.venv\Scripts\python -m streamlit run ui/streamlit_app.py`). 위쪽 메뉴 **공식 제출**(회차별 지표·문항별 판정) · **문항 테스트**(세트 골라 실행·채점, 한 문항 물어보기) · **더보기**(평가 결과·로그 비교 · 한 문항 시연 · 제출 흐름 순서도: 11/23~11/30 공식 제출 11회(일자별 10 + FINAL 1)). 서버 주소 기본값은 환경변수 `UI_API_URL`(없으면 `http://127.0.0.1:8000`). 화면 파일은 `ui/views/` | #27 |
| 테스트 | `python -m pytest -q` | #23 |
| 터널 | 아래 "외부에 공개하기" 참고 | #23 |
| DEV 10문항 평가 | `python eval/run_eval.py --base-url http://localhost:8000 --mode hybrid --note "바꾼 것"` | #24 |
| 화면 | _작성 예정_ | #27 |

### API (Runner가 호출)

| 경로 | 응답 |
|---|---|
| `GET /health` | `200 {"status":"ok"}` — LLM·DB를 호출하지 않음 |
| `POST /agent/invoke` `{"question", "request_id"}` | `200 {"answer", "evidence", "abstained", "retrieved_chunk_ids", "usage"}` — 형식은 `docs/interfaces.md` 3절. `usage`는 모든 응답에 붙음 (#41) |

- 어떤 실패(잘못된 요청, 검색·생성 오류)에도 **HTTP 200 + 거부 형식**으로 응답하고, 원인은 실행 로그에만 남깁니다.
- 내부 마감 `DEADLINE_S`(기본 50초)를 넘기면 거부 응답을 보내고 로그에 `TIMEOUT`으로 남깁니다. Runner의 60초 제한보다 먼저 끊기 위해서입니다.
- 응답은 64KB 이하로 자르고, `evidence`는 5개, `retrieved_chunk_ids`는 20개까지 보냅니다.
- 요청마다 `runs/<RUN_ID>.jsonl`에 한 줄을 남기고, 표준 출력에도 찍습니다.
- 기본 모드는 `hybrid`입니다. 서버를 시작하기 전 같은 청크 파일로 위의 pgvector 색인과 `python scripts/build_bm25.py`를 준비합니다. 서버는 모델 필터와 리라이트를 적용하고, BM25·벡터 검색 결과를 RRF로 합친 뒤 상위 5개 청크로 답변을 생성합니다. 별도 색인 버전은 `INDEX_VERSION`으로 선택합니다. 연결 점검용 고정 응답은 `PIPELINE_MODE=stub`으로 실행할 수 있습니다.
- `PIPELINE_MODE=rerank`로 서버를 시작하면 공식 모델 `gpt-6-luna`가 원질문과 RRF 후보 최대 20개를 읽고 근거 5개를 먼저 배치합니다. 나머지는 RRF 순서를 유지합니다. `runs/<run_id>.retrieval.jsonl`의 `rrf`와 `rerank` 단계에서 순위를 비교할 수 있습니다. 재정렬 점수는 최종 순위의 역수입니다. 재정렬 호출 실패·잘못된 후보 번호·시간 부족 시 RRF 순위로 생성하고 재정렬 로그에 `fallback`을 남깁니다. 모델이 보고한 재정렬 토큰도 응답의 `usage`에 합산합니다.

### DEV 평가 (`eval/run_eval.py`)

- `eval/dev_gold.jsonl`의 문항을 `/agent/invoke`로 순서대로 호출합니다. 파일이 없으면 `eval/dev_gold.example.jsonl`(예시 2문항)로 실행합니다.
- 문항당 60초(재시도 포함), 연결 실패·5xx만 1회 재시도합니다. 응답이 공식 규격(빈 answer, evidence 형식, 64KB 등)을 어기면 형식 오류로 기록합니다.
- 결과: `runs/<run_id>.jsonl`(문항별 한 줄) + `experiments/score_log.md`에 요약 한 줄.
- 기록되는 `status`는 평가기가 본 상태입니다(`abstained: true` → `NO_EVIDENCE`). 서버 내부 원인은 같은 `request_id`의 서버 로그로 확인합니다.
- Hit@5·Answer·Evidence는 #26에서 붙입니다.
- 8000번 포트를 다른 프로그램이 쓰고 있으면 서버를 `--port 8765` 등으로 띄우고 `--base-url`도 맞춥니다.

### 외부에 공개하기 (튜터님·Runner 연결)

서버를 켠 PC에서 HTTPS 터널을 엽니다. 둘 중 하나를 씁니다.

```bash
# Cloudflare 임시 터널 (계정 없이 사용 가능, 주소가 매번 바뀜)
cloudflared tunnel --url http://localhost:8000

# ngrok (계정 필요)
ngrok http 8000
```

1. 터널이 알려 주는 `https://…` 주소를 **시크릿 창**에서 `https://…/health`로 열어 `{"status":"ok"}`가 바로 보이는지 확인합니다.
2. 튜터님(또는 Portal)에는 **기본 주소만** 전달합니다. 끝에 `/health`, `/agent/invoke`를 붙이지 않습니다.
3. 확인이 끝날 때까지 서버·터널을 켜 두고, 서버 로그에 요청이 찍혔는지 봅니다. PC 절전 모드를 끕니다.
4. Vercel 계정을 받으면 Vercel 배포 주소로 바꿉니다. 배포 보호(Deployment Protection)가 켜져 있으면 `/health`에 로그인 화면이 뜨므로 꺼야 합니다.

### Vercel Git 연결 배포 (KANT01 / p3-sangjae-rag)

저장소 루트의 `index.py`·`vercel.json`(리전 `bom1`, 최대 60초)으로 Git 연결 배포가 돼요. main에 머지하면 Production에 배포돼요.

- `vercel.json`이 `framework: fastapi`를 지정해요 (대시보드 프리셋이 Other라 없으면 `index.py`를 함수로 못 찾음). 설치는 `deploy/vercel/requirements.txt`(서버용)만 해요. 루트 `requirements.txt`는 streamlit·pdfplumber 포함이라 함수 500MB를 넘어요. 서버에 패키지를 추가하면 두 파일 모두에 같은 버전으로 넣어 주세요.

- **BM25 색인**은 Git에 없어서 Supabase `DB_SCHEMA.bm25_index` 표에 올려 두고, 서버가 처음 켜질 때 받아 `/tmp`에 둬요 (`app/bm25_store.py`). 로컬에 `index/bm25.pkl`이 있으면 그 파일을 먼저 써요.
- **비밀이 아닌 설정**(스키마·색인 버전·로그 폴더·모드·캐시)은 `deploy/vercel/vercel.env`에 있고 Vercel(`VERCEL` 환경)에서만 읽혀요. 비밀 2개(`OPENAI_API_KEY`, `DATABASE_URL`)는 프로젝트 환경변수에만 둬요.
- **청크를 다시 만들 때 순서**: `build_chunks` → `build_bm25` → Supabase에 `index_chunks load data/chunks/chunks.jsonl --index-version <이름>` → `index_chunks bm25 --index-version <이름>` → `deploy/vercel/vercel.env`의 `INDEX_VERSION`을 같은 이름으로 바꿔 커밋.

### Vercel 배포 (Supabase 색인 사용)

저장소가 조직 비공개 저장소라 Vercel Hobby의 Git 연결 대신 **CLI로 묶음을 올립니다.** BM25 색인(`index/bm25.pkl`)은 Git에 없어서 묶음에 같이 넣습니다.

1. 준비: Supabase에 같은 청크로 색인을 적재해 둡니다 (위 "공식 임베딩 벡터 색인", `DB_SCHEMA`). 로컬 `index/bm25.pkl`도 같은 청크로 만든 것이어야 합니다.
2. 묶음 만들기: `python scripts/vercel_bundle.py` → `%TEMP%/brother-rag-vercel/` (git 저장소 밖) (커밋된 `app/` + `index/bm25.pkl` + `deploy/vercel/`의 `index.py`·`vercel.json`·서버용 `requirements.txt`). 출력되는 커밋·청크 sha를 확인합니다.
3. 처음 한 번: `cd %TEMP%/brother-rag-vercel` → `npx vercel login` → `npx vercel link --yes --project brother-rag-agent`
4. 프로젝트 환경변수 (Production):

   | 이름 | 값 | 종류 |
   |---|---|---|
   | `OPENAI_API_KEY` | OpenAI 키 | Secret (대시보드에서 직접) |
   | `DATABASE_URL` | Supabase Session pooler 주소 (`?sslmode=require`, 비밀번호 특수문자 %인코딩) | Secret (대시보드에서 직접) |
   | `DB_SCHEMA` | 예: `p3_sangjae_rag` | Config |
   | `INDEX_VERSION` | 예: `v4.13.1-openai-1024` (Supabase에 적재한 이름) | Config |
   | `RUNS_DIR` | `/tmp/runs` (Vercel은 `/tmp`만 쓰기 가능) | Config |
   | `GIT_COMMIT` | 2단계에서 출력된 커밋 | Config |
   | `PIPELINE_MODE` | `hybrid` | Config |
   | `ANSWER_CACHE` | `off` (공식 제출 서버) | Config |
5. Settings → **Deployment Protection** → Vercel Authentication(Require Log In) 끄기.
6. 배포: `npx vercel deploy --prod --yes` (함수 리전 `bom1` = Supabase와 같은 뭄바이, 최대 60초).
7. 확인: `https://<프로젝트>.vercel.app/health` → `{"status":"ok"}`, 그다음 `python eval/run_eval.py --base-url https://<프로젝트>.vercel.app --questions eval/dev_gold.jsonl --run-id vercel-dev-<커밋> --no-score-log`.
   - 쉬던 함수의 **첫 요청은 20초 이상**(한국어 형태소 분석기 로드). 제출 직전에 `/health`와 질문 1개로 깨워 둡니다.
   - 11/25 기준(main `3f727e7`, v4.13.1, Supabase 뭄바이): DEV·확인용·연습 44문항 Hit@5 39/39, Answer 38/39, Evidence 38/39, 거부 4/4, P50 3.4초 / P95 6.2초. 놓친 1건은 P17(정답표가 합의 전 기준) — #141 기준으로 채점하면 연습 19/19.
   - 설정값(`INDEX_VERSION`·`GIT_COMMIT`)을 바꾼 뒤에는 **다시 배포해야 적용**돼요. 바꾸지 않으면 BM25(새 청크)와 pgvector(옛 색인)가 어긋나 "BM25와 pgvector 색인의 청크가 일치하지 않습니다" 오류가 나요.
   - 배포 폴더는 git 저장소 밖에 있어야 해요(스크립트 기본값이 저장소 밖). 저장소 안에서 올리면 Hobby 요금제가 커밋 작성자를 확인해 배포를 막아요.

> Windows에서 `curl`로 한글 질문을 보내면 UTF-8이 아닌 인코딩으로 전송돼 오류 응답이 납니다. 직접 시험할 때는 Python(`httpx`)이나 Postman을 쓰세요.

## 재현 절차

공식 URL로 PDF 받기 → SHA-256 확인 → `build_chunks` → 색인(BM25·pgvector) → 서버 실행 → `run_eval`

같은 PDF와 같은 커밋이면 아래 값이 **항상 똑같이** 나와야 해요. 값이 다르면 다른 데이터로 실험하고 있는 거예요. 마지막 리허설 기록은 `experiments/rehearsal_log.md`에 있어요 (#30).

| 단계 | 명령 | 키 필요 | 확인할 값 (청크 v4.9 기준) |
|---|---|---|---|
| 1. PDF 받기·해시 | `python scripts/fetch_sources.py` | - | `OK` 4줄 (설명서 2 + 빠른 설정 가이드 2). 이미 받았으면 `--check` |
| 2. 청크 | `python scripts/build_chunks.py` | - | 1,614청크 (잉크젯 647 · 레이저 929 · QSG 잉크젯 26 · QSG 레이저 12), sha256 `7e82476b…faec` (chunker-v5), errors `[]` |
| 3. BM25 | `python scripts/build_bm25.py` | - | `n_chunks` 1607, `chunks_sha256`이 2단계와 같음, errors `[]` |
| 4. 벡터 색인 | `python -m scripts.index_chunks init` → `python -m scripts.index_chunks load data/chunks/chunks.jsonl --index-version v4.13.1-openai-1024` | `OPENAI_API_KEY`, `DATABASE_URL` | 처음이면 DB `brother_rag`와 `create extension vector`를 먼저 만들어요. 1,607개 적재, `.env`의 `INDEX_VERSION`과 같은 이름 |
| 5. 서버 | `uvicorn app.main:app --host 0.0.0.0 --port 8000` | 위와 같음 | `GET /health` → 200 `{"status":"ok"}` |
| 6. 평가 | `python eval/run_eval.py --base-url http://localhost:8000 --mode hybrid --note "재현"` | - | 공개 DEV: Hit@5 8/8 · Evidence 8/8 · Answer 8/8 · 거부 2/2 (11/24 리허설) |
| 테스트 | `python -m pytest -q` | - | 모두 통과 (DB가 필요한 1개는 건너뜀) |

- 2단계 해시는 청크를 바꾸는 PR이 머지될 때마다 바뀌어요. 그때 이 표와 위 "공식 임베딩 벡터 색인" 절의 값을 같이 고쳐요.
- `python eval/compare_rewrite.py`로 리라이트 전후 BM25 Hit@5를 볼 수 있어요 (연습 질문 기준 11/19 → 19/19).

## 인용 기준 (페이지)

- 응답의 `evidence.pdf_page`는 **PDF 파일 기준 1부터 세는 페이지**예요 (공식 규격). 설명서에 인쇄된 쪽번호가 아니에요.
- 두 설명서 모두 차이가 일정해요: 잉크젯 `pdf_page = 인쇄 쪽 + 6`, 레이저 `pdf_page = 인쇄 쪽 + 7` (예: 레이저 ADF 절 = pdf 52 / 인쇄 45). 청크의 `printed_page`는 화면 표시용이에요.
- 인용 페이지는 LLM이 쓰지 않고 **청크 메타데이터에서** 붙여요 (`app/citations.py`). 근거가 두 페이지에 걸친 표 행은 값이 있는 페이지가 `pdf_page`, 범위는 `page_span`.
- 화면·답변에 원문을 보여 줄 때는 검색용 머리말이 없는 `quote_text`를 써요.

## 저장소에 올리지 않는 것

PDF 원문, 정제 결과, 청크, 색인, 캐시, `.env`, API 키, 비공개 문항은 커밋하지 않습니다. `.gitignore`에 등록돼 있으며, 원문은 공식 URL·버전·SHA-256과 재현 절차로만 공유합니다.

## 협업 규칙

### 작업 흐름: 이슈 1개 = 브랜치 → PR → AI 검증 → `main` 머지 → 팀 공유

`main`에 직접 push하지 않습니다. 모든 변경은 브랜치에서 PR로 들어갑니다.

1. **pull:** 작업을 시작하기 전에 `git switch main` → `git pull`을 먼저 합니다. `requirements.txt`가 바뀌었으면 `python -m pip install -r requirements.txt`도 다시 실행합니다.
2. **브랜치:** 이슈마다 새 브랜치를 만듭니다. 이름은 `<역할>/<이슈번호>-<짧은설명>` (예: `git switch -c c/26-metrics`). 이미 있는 브랜치로 갈 때만 `-c` 없이 `git switch <이름>`.
3. **PR:** 작업을 커밋하고 push한 뒤 `main`을 대상으로 PR을 올립니다. PR 설명에 무엇을 바꿨는지, 어떻게 확인했는지, `closes #이슈번호`를 적습니다.
4. **AI 검증:** PR 변경분을 각자 AI로 검증합니다. 아래 "머지 전 체크리스트"를 기준으로 하고, 지적 사항은 같은 브랜치에 커밋해 고칩니다. 검증 결과는 PR 코멘트로 남깁니다.
5. **머지:** 검증을 통과하면 PR 작성자가 바로 `main`에 머지합니다. 다른 사람 리뷰를 기다리지 않습니다. 머지한 브랜치는 삭제합니다.
6. **공유:** 머지했으면 바로 말로 알리거나 Slack에 올립니다. 예) `main 머지했어요 (#26 지표) → git pull 해 주세요`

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

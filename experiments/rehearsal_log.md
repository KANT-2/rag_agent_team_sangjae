# 재현 리허설 기록 (#30)

README "재현 절차"만 보고 새 작업 폴더에서 처음부터 다시 만들어 팀 기준값과 같은지 확인한 기록이다.
같은 값이 나오면 팀원 모두 같은 데이터로 실험하고 있다는 뜻이다.

## 2026-11-24 · 심우섭 (C) · 데이터 단계

| 항목 | 값 |
|---|---|
| 커밋 | main `6223c6c` (PR #98 머지 직후), `git worktree add --detach`로 만든 새 폴더 |
| 환경 | Windows 11, Python 3.12.10, `requirements.txt` 고정 버전 |
| PDF | 공식 PDF 4개를 `data/raw/`에 두고 `fetch_sources.py --check` |

| 단계 | 결과 | 기준값과 비교 |
|---|---|---|
| 1. PDF 해시 | `OK` 4줄 (MAN-INKJET-CVT830, MAN-LASER-CVL2508, QSG-INKJET-CVT830, QSG-LASER-CVL2480) | `sources/sources.csv`와 일치 |
| 2. 청크 | 1,574청크 (잉크젯 639 · 레이저 898 · QSG 잉크젯 26 · QSG 레이저 11), sha256 `c9f6eb201dfd65f20d93707868840ee7bb0bd202bd230b8bfaf7342bebd9d97c`, errors 0, 43초 | README `c9f6eb20…d97c`와 일치. 기존 로컬 `data/chunks/chunks.jsonl`과도 같음 |
| 3. BM25 | `kiwi-bm25-v2`, n_chunks 1574, `chunks_sha256` 2단계와 같음. 두 번 만들어도 `bm25.pkl` sha256 `83690c7eac10dce7…` 동일 | 결정적(같은 입력 → 같은 파일) |
| 리라이트 비교 | 연습 질문 BM25 Hit@5 원질문 11/19 → 리라이트 19/19 | - |
| 테스트 | `pytest` 245 passed, 1 skipped | - |

### 4~6단계 (같은 날 11:40, main `7214304`)

키를 받은 뒤 **비어 있는 새 DB**에서 이어서 돌렸다.

| 단계 | 결과 |
|---|---|
| DB | 로컬 PostgreSQL 18 + pgvector 0.8.7, 새 데이터베이스 `brother_rag` 생성 |
| 4. 벡터 색인 | `index_chunks init` → `load … --index-version v4.8-openai-1024`: 청크 1,574개 적재, 새로 임베딩 1,574개, 27초. `.env`에 `INDEX_VERSION=v4.8-openai-1024` |
| 5. 서버 | `uvicorn app.main:app --port 8765` → `GET /health` 200 `{"status":"ok"}` |
| 6. 평가 | `run_eval.py` 공개 DEV 10문항 → 정상 8 · 거부 2 · 실패 0, 형식 오류 0 |

| 지표 (metrics.py) | 값 |
|---|---|
| Hit@5 | 8/8 |
| Evidence | 8/8 |
| Answer (key_any 자동 채점) | 8/8 (DEV-06 '해당 없음'까지 정답) |
| Abstention | 2/2, False Answer 0/2 |
| P50 / P95 (평가기 왕복) | 4,775 / 6,121 ms |
| 토큰 | 24,712 (입력 23,234 · 출력 1,478) |

성적표 `runs/rehearsal-dev-v48-7214304.report.md`, 로그 `runs/rehearsal-dev-v48-7214304.jsonl`, score_log 11-24 11:44 줄.

**결론:** README "재현 절차"만으로 PDF → 청크 → BM25 → pgvector → 서버 → 평가까지 다른 PC에서 같은 결과를 냈다.

### 리허설 중 걸린 점
- `.env.example`의 `DATABASE_URL` 예시가 `user:password@…`라서 비밀번호만 바꾸면 사용자 이름 `user`로 인증이 실패한다. 로컬 PostgreSQL 기본 계정은 `postgres`다.
- `brother_rag` 데이터베이스와 `vector` 확장은 `index_chunks init` 전에 만들어 둬야 한다.

### README에서 고친 것
- "PDF 2개 받기 + SHA-256 OK 2줄" → Day 2부터 빠른 설정 가이드가 더해져 **4개·4줄**.
- "검색·생성·서버 단계의 세부 명령은 … 채웁니다"로 비어 있던 부분 → 단계별 명령·필요한 키·확인할 값 표로 채움.
- Slack에 공유됐던 v4.8 sha `4adfb4c7…8637`은 PR #89·#92 이후 `c9f6eb20…d97c`로 바뀌었다. 지금 기준은 README 표의 값이다.

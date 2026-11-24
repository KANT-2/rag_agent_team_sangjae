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

### 하지 못한 것
- 4~6단계(pgvector 색인, 서버, run_eval)는 `OPENAI_API_KEY`·`DATABASE_URL`이 없어 이번에 돌리지 않았다. 키를 받으면 같은 표에 이어서 적는다.

### README에서 고친 것
- "PDF 2개 받기 + SHA-256 OK 2줄" → Day 2부터 빠른 설정 가이드가 더해져 **4개·4줄**.
- "검색·생성·서버 단계의 세부 명령은 … 채웁니다"로 비어 있던 부분 → 단계별 명령·필요한 키·확인할 값 표로 채움.
- Slack에 공유됐던 v4.8 sha `4adfb4c7…8637`은 PR #89·#92 이후 `c9f6eb20…d97c`로 바뀌었다. 지금 기준은 README 표의 값이다.

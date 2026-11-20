# 인수인계: C(우섭) → A(희주)

작성 2026-11-21 · 대상 기간: 토 11/21 ~ 월 11/23 (우섭 부재) · 관련 이슈 #25

우섭이 없는 동안 희주님이 **서버·터널 실행, DEV 평가, 월요일 첫 공식 제출(#4)**을 이어받기 위한 문서예요.
위에서부터 순서대로 따라 하면 돼요.

---

## 0. 한눈에 보기

| 할 일 | 언제 | 문서 위치 |
|---|---|---|
| 처음 한 번 준비 (pull, 가상환경, cloudflared) | 지금 | 2절 |
| 서버 켜기 → 터널 켜기 → 외부 확인 | 튜터님 연결 테스트 때, 공식 제출 때 | 3·4절 |
| 튜터님께 주소 전달 | 튜터님이 요청할 때 | 5절 |
| Portal 공식 제출 (월 11/23, 09:00~22:00, 하루 2회) | 월요일 | 6절 |
| DEV 평가 돌리기 | 검색·생성을 붙였을 때 | 7절 |
| 막히면 | 언제든 | 9절 |

---

## 1. 지금 상태 (2026-11-21 기준)

| 이슈 | 상태 | 내용 |
|---|---|---|
| #22 저장소 세팅 | ✅ 완료 | `.gitignore`, `requirements.txt`, README |
| #23 서버 + 터널 | ✅ 완료 | `GET /health`, `POST /agent/invoke`. Cloudflare 임시 터널로 외부 주소에서 두 경로 모두 200 확인 |
| #24 DEV 평가기 | ✅ 완료 | `eval/run_eval.py`, `runs/`, `experiments/score_log.md` |
| #25 인수인계 | 🟡 이 문서 | 완료 기준: 희주님과 한 번 같이 실행 (10절 체크리스트) |
| #2 형식 합의 | 🟡 마무리 중 | 여러 페이지 표 채점 규칙(`role`, `page_span`)을 5절에 반영 후 상재님이 닫음 |

- **서버는 아직 임시 응답만 줘요.** `/agent/invoke`는 항상 `{"answer": "연결 테스트용 응답입니다.", "evidence": [], "abstained": true}`를 돌려줘요.
- 검색·생성을 붙일 곳은 `app/pipeline.py`의 `answer()` 함수 하나예요 (B 담당). 반환 형식은 `docs/interfaces.md` 3절.
- Supabase·Vercel 계정은 아직 없어요. 그래서 지금은 **PC에서 서버를 켜고 터널로 공개**하는 방식이에요.

---

## 2. 처음 한 번 준비

```bash
git pull origin main
python --version                 # 3.12.x 인지 확인
python -m venv .venv
.venv\Scripts\activate           # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q              # 25 passed 나오면 준비 끝
```

**cloudflared(터널 프로그램) 받기** — 계정 없이 사용 가능
- Windows: <https://github.com/cloudflare/cloudflared/releases> 에서 `cloudflared-windows-amd64.exe` → 이름을 `cloudflared.exe`로 바꿔 아무 폴더에 저장
  - 또는 PowerShell: `winget install --id Cloudflare.cloudflared`
- macOS: `brew install cloudflared`

---

## 3. 서버 켜기

```bash
.venv\Scripts\activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

확인: 브라우저에서 <http://localhost:8000/health> → `{"status":"ok"}`

- `[Errno 10048]` 또는 "address already in use"가 나오면 8000번을 다른 프로그램이 쓰는 중이에요. `--port 8765`처럼 바꾸고, 아래 터널 명령의 포트도 똑같이 바꿔요.
- 요청이 들어오면 이 창에 `"POST /agent/invoke HTTP/1.1" 200 OK` 같은 줄이 찍혀요. 튜터님 요청이 왔는지 여기서 확인해요.
- 요청마다 `runs/server-<시각>.jsonl`에 한 줄씩 기록돼요.

---

## 4. 터널 켜기 (외부에 공개)

**서버 창은 그대로 두고**, 새 터미널에서:

```bash
cloudflared tunnel --url http://localhost:8000
```

출력 중에 `https://무작위-이름.trycloudflare.com` 주소가 나와요. 이게 **우리 서버의 외부 주소**예요.

확인 순서
1. **시크릿 창**에서 `https://…trycloudflare.com/health` → `{"status":"ok"}`가 바로 보이면 성공
2. 가능하면 **휴대폰 LTE**(와이파이 끄고)로도 같은 주소를 열어 보기
3. **PC 절전 모드 끄기** (설정 → 전원 → 화면·절전 "안 함"). PC가 잠들면 서버도 멈춰요.

주의
- 터널을 껐다 켜면 **주소가 바뀌어요.** 바뀌면 튜터님·Portal에 다시 알려야 해요.
- 확인·제출이 끝날 때까지 **서버 창과 터널 창 둘 다 켜 둬요.**

---

## 5. 튜터님 연결 테스트

1. 3·4절대로 서버와 터널을 켜요.
2. 튜터님께 **기본 주소만** 보내요: `https://…trycloudflare.com`
   - 끝에 `/health`나 `/agent/invoke`를 붙이지 않아요.
3. 튜터님이 확인하는 것
   - `GET /health` → 200 `{"status":"ok"}`
   - `POST /agent/invoke` (`question`, `request_id`) → 200 `{"answer":"연결 테스트용 응답입니다.","evidence":[],"abstained":true}`
4. 서버 창에 요청 줄이 찍혔는지 보고, **튜터님이 "확인됐다"고 할 때까지** 켜 둬요.

> 우섭이 11/21 새벽에 같은 절차로 외부 주소에서 `/health` 200, `/agent/invoke` 200을 확인했어요. 그대로 하면 돼요.

---

## 6. Portal 공식 제출 (#4 · 월 11/23)

- 시간: **09:00~22:00, 하루 2회**. 2일차 계획은 낮에 연결·형식 확인, 저녁에 B Hybrid 첫 점수.
- 사전 조건: Portal 저장소 연결(#1)이 "연결됨" 상태여야 해요.

순서
1. 제출할 코드를 정해요: `git pull origin main` → 서버를 **다시 시작**해서 최신 코드로 띄워요.
2. DEV로 한 번 돌려서 60초 안·형식 오류 없음을 확인해요 (7절).
3. 지금 서버가 돌리는 코드의 SHA 40자리를 확인해요:
   ```bash
   git rev-parse HEAD
   ```
4. Portal 제출 화면에 **Endpoint(4절의 기본 주소) + SHA 40자리 + 메모**를 입력해요.
5. **결과가 나올 때까지 서버·터널 유지.** 그동안 `git pull`이나 서버 재시작을 하지 않아요. 제출한 SHA와 실제로 도는 코드가 같아야 해요.
6. 기록을 남겨요:
   ```bash
   git tag submit-d2-1          # 두 번째 제출은 submit-d2-2
   git push origin submit-d2-1
   ```
   `experiments/score_log.md`에 태그·SHA·설정·결과를 한 줄로 적어요.

---

## 7. DEV 평가 돌리기

서버가 켜진 상태에서, 새 터미널:

```bash
python eval/run_eval.py --base-url http://localhost:8000 --mode hybrid --note "이번에 바꾼 것 1개"
```

- 문항: `eval/dev_gold.jsonl`(#3). 아직 없으면 `eval/dev_gold.example.jsonl`(예시 2문항)로 돌고 경고가 떠요.
- 문항당 60초(재시도 포함), 연결 실패·5xx만 1회 재시도해요.
- 결과
  - 화면: 문항별 상태, 상태별 개수, 형식 오류 수, P50/P95
  - `runs/<run_id>.jsonl`: 문항별 한 줄
  - `experiments/score_log.md`: 요약 한 줄 자동 추가
- 터널 주소로도 돌릴 수 있어요: `--base-url https://…trycloudflare.com`

상태 읽는 법

| 화면의 상태 | 뜻 |
|---|---|
| `OK` | 서버가 답했음 (`abstained: false`) |
| `NO_EVIDENCE` | 서버가 거부했음 (`abstained: true`). 지금 임시 서버는 전부 이것 |
| `TIMEOUT` | 60초 안에 응답 없음 |
| `GENERATION_ERROR` | 연결 실패·5xx·형식 오류 등. `runs/…jsonl`의 `error`에 원인 |

Hit@5·Answer·Evidence 점수는 #26(우섭, 화요일)에서 붙여요.

---

## 8. 로그 위치

| 파일 | 누가 씀 | 내용 |
|---|---|---|
| `runs/server-<시각>.jsonl` | 서버 | 들어온 요청마다 한 줄 (`status`, `error`, `latency_ms`…) |
| `runs/<run_id>.jsonl` | 평가기 | DEV 문항마다 한 줄 |
| `experiments/score_log.md` | 평가기 + 사람 | 실행·제출 요약 |

두 로그는 `request_id`로 이어져요. 평가기 화면에서 `NO_EVIDENCE`인데 실제로는 서버 오류였는지는 서버 로그의 같은 `request_id` 줄에서 확인해요.

---

## 9. 막히면

| 증상 | 원인 | 해결 |
|---|---|---|
| 서버 시작 시 `Errno 10048` | 포트가 이미 사용 중 | `--port 8765`로 바꾸고 터널 포트도 같이 변경 |
| `ImportError: DLL load failed ... pydantic_core` | Windows 스마트 앱 컨트롤이 최신 pydantic DLL을 차단 | `requirements.txt` 버전(2.14.2) 그대로 설치. 다른 버전으로 올리지 않기 |
| curl로 한글 질문을 보내면 오류 응답 | Windows curl이 UTF-8이 아닌 인코딩으로 전송 | `run_eval.py`나 Postman으로 시험 |
| 터널 주소가 502 | 서버가 꺼져 있거나 포트가 다름 | 서버 창 확인, 터널 포트와 서버 포트 일치 확인 |
| 터널 주소가 안 열림 | 터널을 다시 켜서 주소가 바뀜 | 새 주소를 튜터님·Portal에 다시 전달 |
| (나중에 Vercel) `/health`에 로그인 화면 | 배포 보호 켜짐 | Vercel 설정에서 Deployment Protection 끄기 |
| 평가기에서 404 | `--base-url` 포트·주소가 다른 서버를 가리킴 | 서버를 띄운 포트와 맞추기 |

규칙 요약 (README "협업 규칙")
- 이슈 끝나면 AI로 검증 → `main` 머지 → 말·슬랙으로 "pull 해 주세요" 공유
- PDF·청크·색인·`.env`·API 키는 커밋 금지
- **공식 제출 SHA를 정한 뒤에는 그 SHA를 바꾸는 머지를 하지 않기**

---

## 10. 같이 한 번 실행하기 (#25 완료 기준)

우섭과 희주님이 함께 아래를 한 번 해 보고 체크해요.

- [ ] 2절 준비 완료 (`pytest` 25 passed)
- [ ] 3절 서버 켜기 → `localhost:8000/health` 200
- [ ] 4절 터널 켜기 → 시크릿 창(가능하면 LTE)에서 `https://…/health` 200
- [ ] 7절 `run_eval.py`를 터널 주소로 실행 → 형식 오류 0, `score_log.md`에 한 줄 추가
- [ ] 6절 SHA 확인 명령(`git rev-parse HEAD`)과 태그 명령 연습
- [ ] 끝나면 서버·터널 끄기 (Ctrl+C 두 번)

---

## 11. 우섭이 돌아와서 할 일 (참고)

| 이슈 | 마감 |
|---|---|
| #26 지표 계산 (Hit@5·Answer·Evidence·Abstention·P50/P95·비용, `role`/`page_span` 규칙 포함) | D3 화 11/24 |
| #27 Streamlit 화면 | D3 화 11/24 |
| #28 캐싱 + 캐시·리라이트 4조합 실험 | D4 수 11/25 |
| #29 생성 모델 비교표 (상재님과) | D4 수 11/25 |
| #30 버전 고정·README·재실행 리허설 | D5 목 11/26 |
| Vercel·Supabase 계정이 오면 Vercel 배포로 전환 | 계정 받는 대로 |

# sources/

공식 원본 자료의 출처·해시 기록이에요 (#6). **PDF 자체는 커밋하지 않고**(재배포 금지), 이 표와 스크립트로 누구나 같은 파일을 받아요.

| 파일 | 내용 |
|---|---|
| `sources.csv` | 문서 ID · 저장 이름 · 공식 URL · SHA-256 · 쪽수 · 표지 버전 · 데이터셋 버전 · 수집 일시 |
| `faq_availability.csv` | 대상 10개 모델의 공식 FAQ 가용성·열람·처리 기록 (아래 "FAQ" 절) |

## 받기와 동일본 확인

```bash
python scripts/fetch_sources.py           # data/raw/에 없는 파일만 받고 해시 확인
python scripts/fetch_sources.py --check   # 해시만 확인
```

두 줄 모두 `OK`가 나와야 해요. Portal 공지(데이터셋 `BROTHER10-PUBLIC-v1`)의 SHA-256과 같은 값이에요.

```
MAN-INKJET-CVT830: OK
MAN-LASER-CVL2508: OK
```

- 저장 위치 `data/raw/`는 `.gitignore`에 들어 있어요.

## FAQ (선택 자료) — 가용성·처리 기록

발제(STEP 2·도전 실습)와 Portal 데이터 공지 기준으로 처리했어요. 모델별 기록은 `faq_availability.csv`.

| 항목 | 결과 |
| --- | --- |
| 한국 FAQ 등록 모델 | **4/10** — DCP-T730DW, DCP-T830DW, MFC-T930DW, MFC-L2805DW (Portal 공지와 같음) |
| 열람한 목록 | DCP-T830DW 인기 112 · DCP-T730DW 인기 109 · MFC-T930DW 인기 138 · MFC-L2805DW 전체 10 (2026-11-22, 희주, 브라우저 수동 열람) |
| 자동 수집 | 하지 않음 (공지: 사이트가 막고 있고 약관상 배포 불가). 발제의 11/18 조사도 자동 확보 본문 0건·HTTP 403 |
| **본문 사용** | **안 함.** 공지가 "브라우저로 열람해 참고하는 것만 허용"이라 본문을 Agent 자료로 넣는 범위가 불명확 → 팀 결정으로 배제. 필요해지면 Portal Q&A로 허용 범위·`evidence.document_id` 표기 확인 후 진행 |
| 처리 방법 | 제목의 **사용자 표현만** 쿼리 리라이트 규칙에 반영: `app/synonyms.json`의 `source: "faq-view"` 규칙 13개 (전체 45개 중). FAQ 문장은 저장소에 없음 |
| FAQ ID | 목록 단위로 열람해 개별 FAQ ID는 기록하지 않음 (본문을 쓰지 않아 ID별 추적이 필요 없음) |
| 관찰 | 제목 대부분이 설명서 절 제목과 같은 말투(`*` = 온라인 사용자 가이드에 있음)이거나 설명서 밖 주제(Linux·Windows 드라이버 설치). 증상형 제목과 LCD 오류 이름만 표현 차이가 있음 |
| 미확보 범위 | FAQ가 없는 6개 모델(DCP-T530DW, DCP-T835DW, HL-L2464DW, DCP-L2605DW, DCP-L2640DW, MFC-L2885DW)은 설명서의 문제 해결·유지보수·설정 절로만 답함. 유사 제품 FAQ를 이 모델들에 적용하지 않음 |

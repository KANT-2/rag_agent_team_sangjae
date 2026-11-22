# sources/

공식 원본 자료의 출처·해시 기록이에요 (#6). **PDF 자체는 커밋하지 않고**(재배포 금지), 이 표와 스크립트로 누구나 같은 파일을 받아요.

| 파일 | 내용 |
|---|---|
| `sources.csv` | 문서 ID · 저장 이름 · 공식 URL · SHA-256 · 쪽수 · 표지 버전 · 데이터셋 버전 · 수집 일시 |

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
- FAQ는 쓰지 않아요. 공식 FAQ는 자동 수집·배포가 금지라 브라우저 열람 참고만 해요.

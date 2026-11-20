# 검색·생성·평가 인터페이스 초안

팀 리뷰용 제안 · 2026-11-20 · [공통 이슈 #2](https://github.com/KANT-2/rag_agent_team_sangjae/issues/2)

아래 다섯 가지 형식을 A(데이터), B(검색·생성), C(API·평가)가 함께 검토한다. 예시의 문장과 점수는 형식 확인용 테스트 데이터다.

## 1. A → B · 청크 한 건

청크 파일은 JSONL로 전달한다. 한 줄이 청크 한 건이다. 아래 예시는 읽기 쉽게 펼쳤다.

```json
{
  "chunk_id": "MAN-LASER-CVL2508#p052#02",
  "document_id": "MAN-LASER-CVL2508",
  "pdf_page": 52,
  "applicable_models": ["DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"],
  "text": "테스트용 요약. 표준 용지(80 g/m²) 사용 시 ADF에는 원본을 최대 50매까지 넣을 수 있다.",
  "title": "자동 문서 공급 장치(ADF)에 문서 적재",
  "document_type": "manual",
  "source_url": "https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf",
  "version": "fixture-v1",
  "collected_at": "2026-11-20T00:00:00+09:00"
}
```

`pdf_page`는 1부터 세는 PDF 파일의 페이지 번호다. 위 위치의 인쇄 쪽수는 45이고 API에 보낼 값은 52다. 벡터 검색과 BM25는 같은 `chunk_id`를 사용한다. 실제 청크·색인은 Git 밖에 보관한다.

## 2. B → 생성·평가 · 검색 결과

`retrieve(question, products, mode, k)`에서 `products`는 정규화한 제품 코드 목록, `mode`는 `vector`, `hybrid`, `rerank`, `k`는 반환할 최대 건수다. 반환값은 관련도가 높은 순서의 목록이다. 각 항목은 **1절의 청크 전체에 `rank`와 `score`를 더한 객체**다. 아래는 한 건을 반환한 예시다.

```json
[
  {
    "chunk_id": "MAN-LASER-CVL2508#p052#02",
    "document_id": "MAN-LASER-CVL2508",
    "pdf_page": 52,
    "applicable_models": ["DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"],
    "text": "테스트용 요약. 표준 용지(80 g/m²) 사용 시 ADF에는 원본을 최대 50매까지 넣을 수 있다.",
    "title": "자동 문서 공급 장치(ADF)에 문서 적재",
    "document_type": "manual",
    "source_url": "https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf",
    "version": "fixture-v1",
    "collected_at": "2026-11-20T00:00:00+09:00",
    "rank": 1,
    "score": 0.8
  }
]
```

`rank`는 1부터 시작한다. `score`는 해당 모드의 점수이며 벡터 유사도, RRF 점수, 재정렬 점수는 각 단계 안에서 해석한다. 모델 필터를 적용한 뒤 상위 후보를 뽑고, 비교 질문은 모델별 후보를 모아 청크 ID로 중복을 제거한다. 해당하는 후보가 없으면 빈 목록을 반환한다. DB 연결이나 검색 실행이 실패하면 호출자가 오류를 받아 4절의 상태로 기록한다.

## 3. B → C · 생성과 API 응답

`generate(question, products, chunks, model)`은 2절의 검색 결과를 받는다. 생성 단계에서는 답변에 사용한 청크 ID를 고르고, 응답 변환 코드는 해당 청크의 메타데이터에서 인용을 만든다. C의 `POST /agent/invoke`는 `question`과 `request_id`를 받아 아래 형식으로 반환한다.

```json
{
  "answer": "네. MFC-L2805DW는 표준 용지(80 g/m²) 기준 최대 50매이므로 원본 48매를 한 번에 올릴 수 있습니다.",
  "evidence": [{"document_id": "MAN-LASER-CVL2508", "pdf_page": 52}],
  "abstained": false,
  "retrieved_chunk_ids": ["MAN-LASER-CVL2508#p052#02"]
}
```

`evidence`에는 답변을 뒷받침하는 위치를 최대 5개 담는다. `retrieved_chunk_ids`에는 실제 검색 결과를 순서대로 최대 20개 담는다. 근거가 부족하면 `answer`에 안내 문장을 넣고 `evidence: []`, `abstained: true`를 반환한다. 검색 결과가 있어도 주장을 뒷받침하지 못하면 인용은 비울 수 있다.

## 4. B·C → 평가 · 실행 로그

| 파일 | 한 줄의 단위와 필드 |
| --- | --- |
| `runs/<run_id>.jsonl` | 질문 한 번의 시도 결과. `request_id`, `question`, `products`, `commit`, `config`, `response`(3절), `status`, `latency_ms`, `retry_count`, `calls`, `error` |
| `runs/retrieval_<config>_<commit>.jsonl` | 같은 `request_id`의 검색 기록. `stage`(vector / bm25 / rrf / rerank), `candidates`(청크 ID·순위·점수 목록), `latency_ms`. 단계별로 한 줄을 남겨 재정렬 전후를 비교한다. |

`status`는 `OK`, `NO_EVIDENCE`, `RETRIEVAL_ERROR`, `GENERATION_ERROR`, `TIMEOUT` 중 하나다. `error`에는 실패 단계와 원인을 남긴다. `calls`는 재시도를 포함한 과금 호출 목록이며 각 항목에 모델, 입력·출력 토큰, 비용과 통화를 기록한다. 측정하지 못한 값은 `null`로 둔다. `config`로 검색 설정, 색인·프롬프트 버전, 생성 모델, 단가 기준을 추적할 수 있어야 한다.

## 5. A·B → C · 공개 DEV 정답 근거

`eval/dev_gold.jsonl`은 공개 질문마다 한 줄을 둔다. 아래는 형식 설명용 예시다. 공개 DEV 10문항의 실제 라벨은 원문 대조 후 작성한다.

```json
{
  "question_id": "example-adf",
  "question": "MFC-L2805DW에 표준 용지 원본 48매를 한 번에 올려도 되나요?",
  "type": "answerable",
  "products": ["MFC-L2805DW"],
  "gold": [{"document_id": "MAN-LASER-CVL2508", "pdf_page": 52, "section": "ADF에 문서 적재"}],
  "key_facts": ["표준 용지 80 g/m²", "최대 50매", "48매 가능"],
  "checked_by": []
}
```

`type`은 `answerable` 또는 `no_evidence`다. 근거가 없는 유형의 `gold`는 빈 목록이다. 실제 검토자는 원문 확인 후 `checked_by`에 계정을 남긴다. 상재는 공개 질문 중 2~3문항을 교차 확인한다.

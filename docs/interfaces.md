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

### Runner가 받는 공식 응답

`POST /agent/invoke`는 `question`과 `request_id`를 받고, HTTP 200과 UTF-8 `application/json`으로 64KB 이하의 응답을 보낸다. 공식 필드의 정의와 채점 용도는 다음과 같다. [포털 공지 621번 §4~5 · API 규격 v1](https://unawarely-lubricatory-lanita.ngrok-free.dev/#/announcements/621)

| 필드 | 공식 규격 |
| --- | --- |
| `answer`, `evidence` | 필수. 답변은 빈 문자열을 허용하지 않는다. 근거는 배열이며, 빈 배열도 유효하다. 채점에는 앞에서 최대 5개를 사용한다. |
| `evidence[].document_id` | 근거 항목마다 필수. 공식 ID는 `MAN-INKJET-CVT830`, `MAN-LASER-CVL2508`이다. |
| `evidence[].pdf_page` | 선택. PDF 파일 기준 1부터 세는 정수 또는 `null`. 생략하면 문서 일치만 인정되므로 팀 응답에는 확인한 페이지를 넣는다. |
| `evidence[].title`, `section`, `url` | 선택. 표시용 문자열 또는 `null`. |
| `abstained` | 선택. 기본값은 `false`다. 팀 응답에는 거부 여부를 명시한다. |
| `retrieved_chunk_ids` | 선택. 검색 순서대로 최대 20개를 보내는 문자열 배열이다. 포털은 순위 산정과 별도로 진단용 Hit@5에 사용한다. |

### 팀 내부 반환값

`generate(question, products, chunks, model)`은 아래 네 필드를 C에 반환한다. API는 `response` 객체만 Runner에 보내고, C는 나머지를 실행 로그에 남긴다. 호출 예시의 모델명과 측정값은 설명용이다.

```json
{
  "response": {
    "answer": "네. MFC-L2805DW는 표준 용지(80 g/m²) 기준 최대 50매이므로 원본 48매를 한 번에 올릴 수 있습니다.",
    "evidence": [{"document_id": "MAN-LASER-CVL2508", "pdf_page": 52}],
    "abstained": false,
    "retrieved_chunk_ids": ["MAN-LASER-CVL2508#p052#02"]
  },
  "status": "OK",
  "calls": [{"model": "fixture-model", "input_tokens": 120, "output_tokens": 32, "cost": null, "currency": null}],
  "error": null
}
```

인용은 이번 요청에서 검색된 청크 중 답변의 모델과 주장을 지지하는 청크로 제한한다. 코드는 청크 메타데이터에서 인용을 만들고 `check_citations()`로 적용 모델을 확인한다. 같은 `(document_id, pdf_page)`는 한 번만 담고 최대 5개를 반환한다. 두 기종 중 한쪽만 근거가 있으면 해당 부분만 답하고 다른 기종의 근거를 찾지 못했다고 명시한다. 이때 `status`는 `OK`, `abstained`는 `false`다.

근거 부족은 `NO_EVIDENCE`로 기록한다. 안내 문장과 빈 `evidence`, `abstained: true`를 보내며 검색이 정상적으로 끝났다면 실제 검색 ID를 보존한다. 처리 가능한 검색·생성 예외에는 아래 **외부 응답**을 HTTP 200으로 보내고, 원인과 실패 전까지의 후보·과금 호출은 내부 로그에 보존한다. 60초 안에 응답이 도착하지 않으면 Runner가 시간 초과로 처리한다. [팀 이슈 #23](https://github.com/KANT-2/rag_agent_team_sangjae/issues/23) · [포털 공지 §5·7](https://unawarely-lubricatory-lanita.ngrok-free.dev/#/announcements/621)

```json
{"answer": "요청 처리 중 오류가 발생해 답변을 제공할 수 없습니다.", "evidence": [], "abstained": true, "retrieved_chunk_ids": []}
```

서버는 Runner의 60초 제한 안에 응답을 보낼 수 있도록 내부 마감 시간(예: 요청 시작 후 50초)을 둔다. 이 시간이 지나면 HTTP 200으로 처리 시간 초과 안내와 빈 `evidence`, `abstained: true`, 빈 `retrieved_chunk_ids`를 반환하고, 실행 로그에는 `status: TIMEOUT`을 남겨 실패로 집계한다.

### usage (API 규격 v2, #41)

서버(`app/main.py`)가 **모든 응답**(정상·거부·오류·시간 초과)에 `usage`를 붙인다. 11/24 09:00부터 없으면 사전 테스트 FAIL이다.

```json
"usage": {"model": "gpt-6-luna", "input_tokens": 1500, "output_tokens": 230, "total_tokens": 1730,
          "embedding_model": "text-embedding-3-small", "cache_hit": false}
```

- `cache_hit`(불리언)는 11/24 09:00부터 필수예요(Day-2 공지, 공지 #621). 캐시를 쓰지 않거나 미적중이면 `false`. 캐시(#28)가 붙으면 `pipeline.answer()` 결과에 `"cache_hit": true/false`를 넣으면 서버가 그대로 옮긴다. 실행 로그의 `cache_hit`은 캐시 미사용 시 `null`로 남긴다.

- B는 `generate()`의 `calls`에 이번 요청의 **실제 LLM 호출마다** `{"model", "kind", "input_tokens", "output_tokens"}`를 넣는다. 값은 OpenAI 응답의 `usage`를 그대로 쓴다(추정 금지). 서버가 리라이트·생성·LLM 재정렬 호출을 모두 합산하고, `kind: "embedding"` 호출은 합산에서 뺀다.
- `response`에 `usage`를 직접 넣어도 된다. 서버는 `total_tokens`만 다시 계산한다.
- 생성 중 예외가 나면 그 전까지 부른 호출을 예외의 `.calls` 속성으로 넘긴다. 서버가 그 토큰을 거부 응답의 `usage`에 넣는다.
- LLM을 부르지 않은 응답(임시 응답, 요청 오류, 캐시 적중)은 토큰 0이다.
- 모델 이름은 `.env`의 `OPENAI_MODEL`, `OPENAI_EMBEDDING_MODEL`(기본값이 공식 모델). 공식 모델이 아니면 서버 로그에 경고를 남긴다.

## 4. B·C → 평가 · 실행 로그

| 파일 | 한 줄의 단위와 필드 |
| --- | --- |
| `runs/<run_id>.jsonl` | 문항별 결과. `request_id`, `question_id`, `question`, `products`, `commit`, `config`, `response`, `status`, `latency_ms`, `retry_count`, `calls`, `error`, `cache_hit`, `rewrite` |
| `runs/<run_id>.retrieval.jsonl` | 같은 실행의 검색 기록. 단계별로 `request_id`, 실제 적용한 `products` 필터, `stage`(vector / bm25 / rrf / scope / procedure / rerank), `candidates`(청크 ID·순위·점수 목록), 해당 단계의 `latency_ms`를 남긴다. scope 점수는 해당 사양 행이 충족한 모델·조건 조합 수다. procedure 순위는 같은 모델 블록의 절차를 읽는 순서이며 선택된 청크의 점수는 1이다. |

DEV 평가기는 호출 전에 `request_id`와 정답표의 `question_id`를 연결한다. 공식 Runner는 문항 번호를 보내지 않으므로 공식 요청의 `question_id`는 `null`이다. 두 로그는 실행별 파일명과 `request_id`로 연결한다. [포털 공지 §4](https://unawarely-lubricatory-lanita.ngrok-free.dev/#/announcements/621)

| 내부 상태 | 응답·기록 규칙 |
| --- | --- |
| `OK` | `abstained: false`. 적어도 한 부분에 근거 있는 답을 제공했다. |
| `NO_EVIDENCE` | `abstained: true`. 정답표와 대조해 올바른 거부와 부당 거부를 가른다. |
| `RETRIEVAL_ERROR`, `GENERATION_ERROR`, `TIMEOUT` | 실패로 집계한다. 응답을 보낼 수 있으면 `abstained: true`이며, 시간 내 응답을 못 받은 평가기는 `response: null`과 실패 상태를 기록한다. |

`error`는 정상 처리 시 `null`, 실패 시 단계와 원인을 담은 객체다. `calls`는 재시도를 포함해 실제 발생한 과금 호출을 누적한다. 미측정 비용·토큰은 `null`이다. `latency_ms`는 `total`, `retrieval`, `rerank`, `generation`을 밀리초로 기록한다. DEV의 P95에는 평가기가 잰 완료 응답의 `total`(재시도 포함 요청 시작~최종 응답)을 쓰고, 오류·시간 초과 건수는 별도 보고한다. 공식 P95는 Runner가 측정한다.

`cache_hit`는 적중 시 `true`, 조회 후 미적중 시 `false`, 캐시를 사용하지 않은 경우 `null`이다. `rewrite`는 원질문과 변환 질의를 담은 `{"original": "…", "rewritten": "…"}` 또는 미적용 시 `null`이다. 다음은 `config` 필드 예시다.

```json
{
  "mode": "hybrid", "k": 5, "candidate_limits": {"vector": 20, "bm25": 20, "rrf": 20},
  "rrf_k": 60, "model": "fixture-model", "prompt_version": "fixture-v1",
  "index_version": "fixture-v1", "price_as_of": null
}
```

실제 유료 모델 실험은 `price_as_of`에 단가 기준일을 기록한다.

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
  "labeled_by": null,
  "checked_by": []
}
```

`type`은 `answerable` 또는 `no_evidence`다. 근거가 없는 유형의 `gold`는 빈 목록이다. 실제 라벨링을 마치면 `labeled_by`에 최초 작성자의 계정을, `checked_by`에 원문을 교차 확인한 사람의 계정을 남긴다. 상재는 공개 질문 중 2~3문항을 교차 확인한다.

### 정답 근거 표기

`gold`의 각 항목에 `role`을 지정할 수 있다. `value`는 질문이 요구한 값이나 기능을 보여 주는 핵심 근거다. `model_list`는 적용 모델 목록, `footnote`는 각주와 조건을 담은 보조 근거다. `role`을 생략한 기존 항목은 `value`로 읽는다. 모델 비교 문항은 각 `value` 항목의 `model`에 해당 제품 코드를 적고, `key_facts`에도 어느 모델의 사실·조건인지 명시한다. 공통 표가 두 모델을 모두 뒷받침하면 같은 문서·페이지를 모델별로 한 항목씩 기록한다.

### 검색 결과 판정

**팀 DEV Hit@5**는 정답형 문항마다 최종 검색 순위 앞 5개 청크 ID를 해당 색인 버전의 메타데이터로 조회한다. `document_id`가 같고 `value` 근거의 페이지가 청크의 `pdf_page`와 일치하거나 선택 필드 `page_span`의 범위(시작·끝 페이지 포함)에 들면 1점이다. 여러 핵심 근거 중 하나만 찾아도 1점이고, 보조 근거 페이지만 찾거나 검색이 실패·누락되면 0점이다. 분모는 정답형 문항 전체다. 포털 공지 §5는 검색 ID의 순서·개수·진단 용도를 정하며, 이 페이지 대조 규칙은 팀 DEV에서 사용한다.

**두 모델의 비교 근거**는 같은 상위 5개 청크를 함께 읽고, 질문이 요구한 사실과 조건을 확인할 수 있는 모델 수를 `0/2`, `1/2`, `2/2`로 따로 기록한다. 예를 들어 인쇄 중 소비전력을 비교할 때 A의 값만 찾으면 Hit@5는 1이고 비교 근거는 `1/2`다. 한 공통 표에서 두 모델과 각각의 값을 확인할 수 있으면 청크 하나로 `2/2`다. 표 머리글이나 조건이 각주에 있으면 해당 모델에 값을 연결할 때 그 근거까지 확인한다.

### 답변의 근거 인용 판정

자동 판정은 답변의 `evidence` 앞 5개에서 `(document_id, pdf_page)`가 `value` 근거와 일치하는지 확인한다. `pdf_page`가 없거나 `null`이면 페이지 일치 판정에서 제외한다. 인용한 보조 근거의 역할은 `cited_roles`에 따로 기록한다. 최종 검토자는 인용한 내용이 `key_facts`에 적힌 모델·주장·조건을 지지하는지 확인한다.

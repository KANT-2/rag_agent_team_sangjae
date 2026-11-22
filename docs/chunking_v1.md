# 청킹 v1 (#10)

2026-11-22 · `chunker-v1` · 입력 `BROTHER10-PUBLIC-v1` (PDF 2개, `sources/sources.csv`)

```bash
python scripts/fetch_sources.py --check   # OK 2줄
python scripts/build_chunks.py            # 약 50초 → data/chunks/chunks.jsonl, build_report.json
```

같은 PDF·같은 코드면 결과가 바이트 단위로 같아요. 실행 끝에 `sha256`이 찍히니 다른 PC에서 재생성한 뒤 비교하면 돼요. 청크 파일은 PDF에서 나온 자료라 **Git에 넣지 않아요** (`data/`는 `.gitignore`).

## 1. 결과 요약 (v1 첫 빌드)

| 항목 | 값 |
| --- | --- |
| 청크 수 | **1,372** (잉크젯 604 · 레이저 768) |
| 종류 | 본문 `text` 1,147 · 사양표 행 `spec_row` 225 |
| 길이(글자) | 중앙값 465 · 95% 1,177 · 최대 1,531 |
| 건너뛴 페이지 | 표지 2 · 목차 11 · 대상 모델이 없는 절 37 |
| 검증 오류 | 0 (chunk_id 중복 없음, 빈 text 없음, 대상 밖 모델 없음) |

모델별 청크 수: DCP-T530DW 424 · DCP-T730DW 432 · DCP-T830DW 439 · DCP-T835DW 439 · MFC-T930DW 570 · HL-L2464DW 395 · DCP-L2605DW 449 · DCP-L2640DW 463 · MFC-L2805DW 661 · MFC-L2885DW 721

## 2. 청크 필드

`docs/interfaces.md` 1절 필드는 모두 그대로 있어요. 그 뒤에 선택 필드를 더했어요.

| 필드 | 뜻 |
| --- | --- |
| `chunk_id` | `문서ID#p{pdf_page 3자리}#{그 페이지 안 순번 2자리}` 예: `MAN-LASER-CVL2508#p052#01` |
| `pdf_page` | 근거 값이 있는 PDF 페이지 (1부터). API `evidence.pdf_page`에 그대로 씀 |
| `applicable_models` | 대상 10종 중 이 청크가 적용되는 모델 (형제 모델 제외) |
| `text` | `[설명서] 절 경로` + `적용 모델:` 머리말 + 본문. 임베딩·BM25 모두 이 글자를 씀 |
| `version` | `BROTHER10-PUBLIC-v1+chunker-v1` |
| `printed_page` | 설명서에 인쇄된 쪽번호 (표시용) |
| `page_span` | 근거가 두 페이지에 걸치면 `[시작, 끝]`, 아니면 `null` |
| `section_path` | `Home > 장 > … > 절` |
| `content_type` | `text` 또는 `spec_row` |
| `applicability_basis` | 모델 라벨 근거 (아래 3절) |
| `label_confidence` | `high` / `medium` / `low` |
| `related_models_raw` | 원문 `관련 모델:` 목록 (범위 밖 모델 포함), 없으면 `null` |
| `footnote_ids`, `footnote_pages` | 붙인 각주 번호와 각주 설명이 있던 페이지 |

## 3. 모델 라벨 규칙

| `applicability_basis` | 규칙 | 청크 수 | 신뢰도 |
| --- | --- | ---: | --- |
| `section_model_list` | 절의 `관련 모델:` 줄 ∩ 대상 5종. 이어지는 페이지도 같은 값 | 487 | high |
| `ancestor_model_list` | 줄이 없으면 가장 가까운 상위 절의 줄 | 2 | medium |
| `chapter_default` | 그것도 없으면 장 기본값: 팩스·"팩스 기능이 있는 모델" → MFC만, 레이저 복사·스캔 → HL-L2464DW 제외, 그 밖 → 5종 | 658 | medium |
| `spec_row_group` | 사양표 행의 모델 그룹 표기(`• (A/B)`, `• A/B`, `값 (A/B)`) ∩ 대상 | 61 | high |
| `spec_capability_rule` | 그룹 표기 없는 사양 행: 팩스 사양 → MFC, 복사·스캐너·문서 크기 사양 → 프린터 전용 제외, ADF 행 → ADF 절의 모델만 | 51 | high |
| `spec_table` | 위 규칙이 없는 사양 행 → 5종 | 113 | high |

`low` 11건: 각주 번호는 있는데 같은 표에서 설명을 못 찾은 행, 치수 그림(`*` 표시) 행. #14에서 원문 대조해요.

## 4. 사양표 처리

- `pdfplumber.extract_tables()`의 `[항목, 세부 항목, 값]` 행을 **모델 그룹마다 청크 1개**로 나눠요.
- 페이지를 넘는 행을 이어 붙여요 (`docs/parser_decision.md` 함정 1·2).
  - 레이저 "소비 전력 (평균) / 복사": HL-L2464DW·DCP-L2605DW·MFC-L2805DW 480 W → `p622`, DCP-L2640DW·MFC-L2885DW 490 W → `p623` (`page_span [622, 623]`)
  - 잉크젯 "소비 전력" MFC-T930DW: 전원 Off 0.10W가 457쪽 → `p456`, `page_span [456, 457]`
- 각주 번호(`인쇄 2`, `복사 3:`)를 찾아 같은 표의 각주 설명(여러 줄 포함)을 청크 끝에 붙여요.

## 5. 확인한 예

| 질문 | 청크 | 확인 |
| --- | --- | --- |
| MFC-L2805DW ADF 최대 매수 | `MAN-LASER-CVL2508#p052#01` | 적용 DCP-L2640DW·MFC-L2805DW·MFC-L2885DW, "최대 50매", "80 g/m²", 인쇄 45쪽 |
| MFC-L2805DW 피크 소비 전력 | `MAN-LASER-CVL2508#p622#08` | 레이저 5종, "약 920 W" |
| MFC-L2885DW 복사 평균 소비 전력 | `MAN-LASER-CVL2508#p623#01` | DCP-L2640DW·MFC-L2885DW만, "약 490 W", 각주 2 |
| DCP-T830DW 대기 전력 | `MAN-INKJET-CVT830#p456#11` | DCP-T830DW·DCP-T835DW만, "약 3.0W", 각주 2–5 |
| HL-L2464DW 복사 | — | 복사·스캔·팩스 장과 해당 사양 행에 HL-L2464DW 없음 |

## 6. 다음 (v2, #14)

- 본문 안 모델 그룹 표기(잉크젯 117쪽·레이저 165쪽)는 v1에서 절 단위 라벨만 붙이고 본문 글자에 그대로 둬요. 생성 모델이 읽어서 구분하고, 검색 결과를 보고 v2에서 행 단위로 쪼갤지 정해요.
- `chapter_default` 658건 중 표본을 원문과 대조해요.

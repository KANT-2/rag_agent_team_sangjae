# 지표 리포트 · regress-dev-v49-5fdfaa3

| 지표 | 값 | 분모 |
|---|---|---|
| Hit@5 | 8/8 (100.0%) | 정답형 |
| Evidence | 8/8 (100.0%) | 정답형 |
| Answer | 8/8 (100.0%) | 채점된 정답형 (미채점 0) |
| 정답형인데 거부 | 0/8 | 정답형 |
| Abstention | 2/2 (100.0%) | 근거 없음·범위 밖 |
| False Answer | 0/2 | 근거 없음·범위 밖 |
| P50 / P95 | 4173 / 8326 ms | 완료 10건, 평가기 왕복 |
| 토큰 | 26,457 (입력 24,599 · 출력 1,858) | 응답 usage |
| 비용 | - | --price-in/--price-out |
| 상태 | {'OK': 8, 'NO_EVIDENCE': 2} | 전체 10 |

## 문항별

| 문항 | 유형 | 상태 | Hit@5 | Evidence | Answer | 거부 | 모델 | 인용 | 답변 |
|---|---|---|---|---|---|---|---|---|---|
| DEV-01 | answerable | OK | O | O | O |  |  | INKJET456 | 잉크젯 프린터입니다. |
| DEV-02 | answerable | OK | O | O | O |  |  | LASER622 | 인쇄 방법은 전자사진 레이저 프린터입니다. |
| DEV-03 | answerable | OK | O | O | O |  |  | LASER622 | 피크 소비 전력은 약 920 W입니다. |
| DEV-04 | answerable | OK | O | O | O |  |  | LASER624 | 보관 시 허용 온도 범위는 0°C~40°C입니다. |
| DEV-05 | answerable | OK | O | O | O |  |  | LASER622, LASER624 | 인쇄(저소음 모드) 시 소비 전력은 25°C에서 약 270 W입니다. ENERGY STAR Ver. 3.1 시험 방법과 동일한 네트워크 연결을  |
| DEV-06 | answerable | OK | O | O | O |  |  | LASER627, LASER628 | HL-L2464DW: 설명서의 유선 LAN 적용 모델 목록에 포함되지 않습니다. MFC-L2805DW: 유선 LAN(이더넷)을 지원합니다(10B |
| DEV-07 | answerable | OK | O | O | O |  |  | LASER623 | HL-L2464DW: 비품 포함 10.1 kg입니다. DCP-L2640DW: 비품 포함 11.4 kg입니다. |
| DEV-08 | answerable | OK | O | O | O |  |  | LASER625 | 팩스 스캔 너비는 최대 208 mm이고, 인쇄 너비는 최대 207.4 mm입니다. |
| DEV-09 | no_evidence | NO_EVIDENCE | - | - | - | O |  |  | 제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다. |
| DEV-10 | no_evidence | NO_EVIDENCE | - | - | - | O |  |  | 제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다. |

# 공식 제출 #30 질문·응답 검토

SANGJAE · 2026-11-24 KST · 평가 세트 day2-2026-11-24-v2 · 18:26:51 접수, 18:29:46 확정. 포털은 집계만 공개한다. 아래 문항별 판정은 채점표 원본을 볼 수 없는 상태에서 서버가 실제 반환한 답을 해당 모델의 PDF와 대조한 팀 검토 결과다.

| Composite | Answer | Evidence | Hit@5 | Abstention | False Answer | P95 | 토큰 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 79.29 | 73.3% | 93.2% | 80.8% | 83.3% | 25.0% | 11.453초 | 90,157 |

제출 커밋 `0da3b11`, 후보 `7cbe996`과 같은 실행 코드. v4.10 1,575청크, 색인 `flow-eval-v4.10-b85f9625`, B(벡터+BM25+RRF), text-embedding-3-small 1024차원, gpt-6-luna. P95는 포털에서 측정한 값이다. 첨부 리더보드에서 순위는 Answer → Evidence → P95 → Abstention → False Answer 순으로 비교한다. Composite는 참고 지표다.

### 로그에서 확인한 손실

공식 요청 30건 중 일반 응답 23건, 근거 없음 응답 7건. 로컬 점검 1건 및 포털 사전 테스트 1건을 제외했고 공식 30건의 사용 토큰 합계가 포털과 같다. 아래 번호는 서버 수신 순번이다.

- 02·16·17·25는 PDF에 답이 있는 질문을 거부했다. 29는 설정 절차의 근거가 없어도 일반 답변으로 끝냈다. 이 다섯 건을 거부 판단 오류로 보면 25/30 = 83.3%, 거부해야 할 네 건 중 일반 답변 한 건은 1/4 = 25%로 공식 지표와 일치한다.
- 14는 다른 작업 단계를, 20은 원문의 반대 결론을 안내했다. 23은 모델별 중간 메뉴가 빠진 부분 답변이다. 이 8건을 답변 손실 후보로 보면 22/30 = 73.3%와 일치하지만 공식 문항별 판정은 공개되지 않았다. 19는 별도 표현 보완 사례다.
- Hit@5는 페이지가 상위 5개에 있었는지, Evidence는 반환한 인용, Answer는 최종 답변에 관한 지표다. 93.2%를 단순히 틀린 인용의 개수로 환산할 수 없다.

### 팀에서 먼저 확인할 사항

1. 검색 담당은 사용자 표현과 문서의 기능명이 다른 02·16을 확인한다. 02는 스캔 불가능 영역 행 자체가 색인에 있다. 16은 모델을 둘 다 인식했지만 scope 단계가 메뉴 대신 무선 LAN 사양 행을 1위에 올렸다. 독립 질문에서는 설정 켜기/끄기, 공유기 검색, 지원 규격을 따로 물어 서로 바뀌지 않는지 본다.
2. 검색·생성 담당은 14·17·23·25의 단계, 모델별 자식 청크, 복합 조건을 확인한다. 14의 34쪽은 벡터 5위에서 최종 16위로 밀렸다. 17의 55쪽 공통 설명은 최종 3위였지만 조작법 두 청크는 벡터 17·18위에서 최종 상위 20개 밖으로 밀렸다. 23은 설정을 묻는데 실제 리라이트에는 일반 A4·적재 용어가 추가됐다. 25는 최대 건수와 초기화 효과를 따로 찾고, 일부만 찾은 경우에도 근거 있는 부분을 답하는지 본다.
3. 생성·거부 담당은 20의 상위 제한과 부가 기능, 29의 OS 지원 여부와 설치 절차를 구분한다. 20의 상위 규칙은 최종 6위. 29는 일반 무선 설정을 반환하며 근거 없음 플래그를 해제했다. 다른 옵션·다른 OS를 쓴 독립 질문으로 검증한다.
4. 결과는 기존 194문항과 독립 질문에서 답변·인용·근거 청크 순위·거부 사유를 분리해 비교한다. 아래 공식 질문은 분석 재료이며 제품 코드에 문항별 분기나 고정 답을 넣지 않는다.

### 문항별 대조

[수신 질문 원문 30줄](../../../eval/day2_submission_1_questions.txt) · [PDF 출처 및 해시](../../../sources/sources.csv). 쪽수는 PDF 뷰어 페이지로 센다. ‘20위 밖’은 이 요청의 최종 반환 목록에 해당 청크가 없다는 뜻이다.

#### 01 · 일치

DCP-T530DW에 검정 잉크를 한 병 다 채우면 대략 몇 장 정도 출력할 수 있나요?

- 서버 응답 요지 및 원문 대조 · 검정 약 7,500페이지와 추정 방식 안내.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [잉크젯 설명서 464쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=464)

#### 02 · 오거부

DCP-T835DW로 문서를 스캔하면 종이 가장자리가 얼마만큼 빠진 채로 읽히나요? 위아래·좌우 여백 기준으로 알려 주세요.

- 서버 응답 요지 및 원문 대조 · 스캔 행의 상·하·좌·우는 각각 1 mm. 응용 프로그램 설정에 따라 달라질 수 있다. 팩스·복사 행과 구분한다.
- 서버 상태 · `NO_EVIDENCE`, abstained=true · 실제 인용 없음
- 대조 위치 · [잉크젯 설명서 67쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=67)
- 최종 검색 · `p067#01` 20위 밖

#### 03 · 일치

MFC-T930DW에서 자주 쓰는 번호를 두 자리 번호로 불러 쓰도록 주소록에 넣어 두려는데, 최대 몇 개까지 등록할 수 있나요?

- 서버 응답 요지 및 원문 대조 · 두 자리 단축 번호 최대 40개.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [잉크젯 설명서 192쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=192)

#### 04 · 일치

HL-L2464DW를 오래 켜 두면 가장 깊은 절전 상태로 들어가는데, 그때 화면에는 뭐라고 나오나요?

- 서버 응답 요지 및 원문 대조 · 버튼식 모델 LCD에 최대 절전 표시.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 542쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=542)

#### 05 · 일치

DCP-L2605DW 출력물에 같은 간격으로 점이 계속 찍혀 나옵니다. 드럼 쪽이 원인일 때 점과 점 사이 간격은 얼마인가요?

- 서버 응답 요지 및 원문 대조 · 드럼에 이물질이 있으면 반복되는 점의 간격이 94 mm.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 521쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=521)

#### 06 · 일치

MFC-L2805DW로 팩스를 나중에 자동으로 보내도록 예약하려면, 지금부터 얼마 이내의 시각까지 지정할 수 있나요?

- 서버 응답 요지 및 원문 대조 · 다음 24시간 안에 송신할 시각을 지정.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 161쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=161)

#### 07 · 일치

DCP-L2640DW 위쪽 자동 급지기에 원고를 넣을 때, 폭이 몇 mm부터 몇 mm까지인 종이를 쓸 수 있나요?

- 서버 응답 요지 및 원문 대조 · ADF 원고 너비 105~215.9 mm.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 52쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52), [레이저 설명서 624쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624)

#### 08 · 일치

MFC-L2885DW로 비밀번호를 걸어 보낸 문서를 프린터 앞에서 꺼내려면 비밀번호를 몇 자리로 입력하나요?

- 서버 응답 요지 및 원문 대조 · 보안 인쇄를 꺼낼 때 네 자리 암호 입력.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 64쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=64)

#### 09 · 일치

DCP-T730DW가 일정 시간 쓰지 않으면 저절로 꺼지게 하고 싶습니다. 일반 설정으로 들어간 다음 어느 메뉴를 골라야 하나요?

- 서버 응답 요지 및 원문 대조 · 일반 설정 → 환경보호 → 자동 전원 끄기.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [잉크젯 설명서 417쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=417)

#### 10 · 일치

MFC-L2805DW에 팩스가 걸려 오면 벨이 한 번도 울리지 않고 바로 받게 하려면 벨 횟수를 어떤 값으로 맞춰야 하나요?

- 서버 응답 요지 및 원문 대조 · 벨소리 지연 00이면 즉시 응답. 일부 국가 조건도 안내.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 174쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=174)

#### 11 · 일치

MFC-L2885DW가 가장 깊은 절전 상태에 들어가면 화면과 전원 표시등은 각각 어떻게 보이나요?

- 서버 응답 요지 및 원문 대조 · 터치식 모델은 LCD 백라이트 꺼짐·전원 LED 점멸.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 542쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=542)

#### 12 · 일치

DCP-L2605DW에서 토너를 아껴 쓰는 기능을 켜려고 합니다. 메뉴에서 일반 설정을 고른 뒤 어디로 들어가야 하나요?

- 서버 응답 요지 및 원문 대조 · 일반 설정 → 환경보호 → 토너 절약 → 설정.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 552쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=552)

#### 13 · 일치

MFC-T930DW에 USB 메모리를 꽂고 사진을 화면에서 확인한 뒤 바로 출력하려면 처음에 어떤 메뉴를 눌러야 하나요?

- 서버 응답 요지 및 원문 대조 · USB 삽입 후 JPEG 인쇄 → 파일 선택.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [잉크젯 설명서 101쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=101)

#### 14 · 절차 오류

DCP-T830DW 용지함에 리갈 크기 종이를 넣으려고 합니다. 용지함을 꺼낸 뒤, 길이를 늘리기 전에 먼저 무엇을 해야 하나요?

- 서버 응답 요지 및 원문 대조 · 서버는 너비 조정대를 먼저 맞추라고 안내했다. 너비 조정은 다음 쪽 5단계다. 질문 시점은 용지함을 뺀 직후로, 출력 용지함 커버를 먼저 올린 뒤 확장 버튼을 눌러 LGL 위치까지 당긴다.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [잉크젯 설명서 35쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=35)
- 대조 위치 · [잉크젯 설명서 34쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=34), [잉크젯 설명서 35쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=35)
- 최종 검색 · `p034#01` 16위

#### 15 · 일치

MFC-L2805DW에서 기기를 처음 상태로 되돌리는 재설정을 하면 팩스 관련 항목 말고 함께 초기화되는 설정이 하나 있습니다. 그 설정은 무엇이고, MFC-L2885DW에서는 같은 재설정을 해도 무엇이 그대로 남나요?

- 서버 응답 요지 및 원문 대조 · L2805는 언어 설정도 초기화. L2885는 주소록·팩스 보고서·통화 이력을 유지.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 505쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=505), [레이저 설명서 506쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=506)

#### 16 · 오거부

DCP-T730DW와 MFC-T930DW에서 와이파이 기능 자체를 켜거나 끄려면 각각 어떤 메뉴를 골라야 하나요?

- 서버 응답 요지 및 원문 대조 · T730은 WLAN Enable (WLAN 활성화), T930은 WLAN 활성화. 각 모델 설정표에서 해당 항목이 무선 연결을 켜거나 끈다고 명시.
- 서버 상태 · `NO_EVIDENCE`, abstained=true · 실제 인용 없음
- 대조 위치 · [잉크젯 설명서 434쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=434), [잉크젯 설명서 438쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=438), [잉크젯 설명서 442쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=442)
- 최종 검색 · `p434#03` 20위 밖, `p438#03` 20위 밖, `p442#01` 20위 밖

#### 17 · 오거부

DCP-T530DW와 MFC-T930DW에서 용지함을 넣을 때마다 종이 크기를 확인하라는 안내를 다루는 설정은 각각 어떤 메뉴를 거쳐 들어가나요?

- 서버 응답 요지 및 원문 대조 · T530은 메뉴 → 일반 설정 → 용지 확인. T930은 설정 → 일반 설정 → 용지함 설정 → 용지 확인. 각 모델에서 설정/해제를 선택.
- 서버 상태 · `NO_EVIDENCE`, abstained=true · 실제 인용 없음
- 대조 위치 · [잉크젯 설명서 55쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=55)
- 최종 검색 · `p055#01` 3위, `p055#02` 20위 밖, `p055#03` 20위 밖, `p432#02` 10위

#### 18 · 일치

ID 카드(신분증) 앞뒷면을 종이 한 장에 복사하려고 합니다. DCP-T835DW와 MFC-T930DW에서 그 배치를 고르는 메뉴 이름은 각각 무엇인가요?

- 서버 응답 요지 및 원문 대조 · T835는 Layout(2in1 ID), T930은 페이지 레이아웃. 두 모델에 맞는 페이지를 함께 인용.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [잉크젯 설명서 155쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=155), [잉크젯 설명서 156쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=156)

#### 19 · 표현 보완

HL-L2464DW와 MFC-L2885DW 중 전화선(LINE) 단자가 있는 모델은 어느 쪽인가요? 그리고 이 시리즈에서 네트워크 모델의 유선 랜 단자는 어떤 규격인가요?

- 서버 응답 요지 및 원문 대조 · 서버는 LINE 대상은 MFC-L2885DW라고 지목했고 LAN 10Base-T/100Base-TX도 답했다. 다만 HL-L2464DW 설명에서는 질문한 LINE 유무 대신 유선 LAN 제외를 설명했다. 별도 공식 오답으로 세지 않는다.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 627쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627), [레이저 가이드 2쪽](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2), [레이저 설명서 628쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=628)
- 대조 위치 · [레이저 가이드 2쪽](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2), [레이저 설명서 627쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627), [레이저 설명서 628쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=628)

#### 20 · 반대 답변

MFC-T930DW에서 받은 팩스를 PC로 넘기거나 기기에 저장했다가 출력하는 기능들을 여러 개 함께 켜 둘 수 있나요?

- 서버 응답 요지 및 원문 대조 · PC-FAX 수신과 백업 인쇄를 예로 들어 “네”라고 답했다. 184쪽의 상위 규칙은 한 번에 메모리 수신 옵션 하나만 사용한다는 것. 백업 인쇄는 한 옵션의 부가 설정이다.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [잉크젯 설명서 185쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=185), [잉크젯 설명서 226쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=226)
- 대조 위치 · [잉크젯 설명서 184쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=184), [잉크젯 설명서 185쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=185)
- 최종 검색 · `p184#01` 6위

#### 21 · 일치

MFC-L2885DW로 보안 인쇄(비밀번호를 건 인쇄)를 보내 놓고 꺼내기 전에 프린터를 꺼 버리면 그 문서는 어떻게 되나요?

- 서버 응답 요지 및 원문 대조 · 프린터를 끄면 보안 데이터가 삭제됨.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 64쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=64)

#### 22 · 일치

DCP-T530DW로 신분증 앞뒷면 복사를 할 때 카드를 유리판 왼쪽 위 모서리에서 얼마나 띄워 놓아야 하나요?

- 서버 응답 요지 및 원문 대조 · 유리판 상단·왼쪽에서 각각 3 mm 이상.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [잉크젯 설명서 155쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=155)

#### 23 · 경로 누락

DCP-T830DW에 리갈 종이를 넣으려고 용지함을 뺄 때마다 종이 크기와 종류를 바꾸라는 안내가 화면에 뜹니다. 이 안내가 안 뜨게 하려면 일반 설정에서 어느 메뉴로 가서 무엇을 해제하나요?

- 서버 응답 요지 및 원문 대조 · 용지 확인을 해제한다는 끝점은 맞다. T830 전용 중간 경로인 일반 설정 → 용지함 설정 → 용지 확인 → 해제에서 용지함 설정이 빠졌다. 인용한 31쪽은 안내가 뜨는 조건만 설명한다.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [잉크젯 설명서 31쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=31)
- 대조 위치 · [잉크젯 설명서 31쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=31), [잉크젯 설명서 55쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=55)
- 최종 검색 · `p055#01` 14위, `p055#02` 20위 밖

#### 24 · 일치

DCP-L2640DW 위쪽 자동 급지기로 한쪽 면만 복사할 때 원고는 어느 면이 보이게 놓아야 하고, 그 급지기에 넣을 수 있는 종이 평량은 어느 범위인가요?

- 서버 응답 요지 및 원문 대조 · 인쇄면 위·상단부터 투입, 60~105 g/m².
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 52쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52)

#### 25 · 오거부

MFC-L2805DW에서 나중에 보내도록 예약해 둘 수 있는 팩스는 최대 몇 건이고, 기기를 재설정하면 예약해 둔 팩스들은 어떻게 되나요?

- 서버 응답 요지 및 원문 대조 · 예약 최대 50건(다음 24시간). L2805의 제품 재설정은 메모리에 예약된 지연 팩스 작업도 초기화한다. 두 사실이 서로 다른 절에 있다.
- 서버 상태 · `NO_EVIDENCE`, abstained=true · 실제 인용 없음
- 대조 위치 · [레이저 설명서 161쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=161), [레이저 설명서 505쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=505)
- 최종 검색 · `p161#02` 3위, `p161#01` 5위, `p505#02` 20위 밖

#### 26 · 일치

MFC-T930DW에서 팩스 송수신 기록이 일주일마다 출력되게 해 두었는데 그 전에 기기가 저절로 꺼지면 어떻게 되나요? 그리고 저절로 꺼지기까지 고를 수 있는 가장 긴 시간은 얼마인가요?

- 서버 응답 요지 및 원문 대조 · 예정 전 자동 전원 꺼짐 시 저널 인쇄 후 기록 삭제. 선택 가능한 최장 시간 8시간.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [잉크젯 설명서 212쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=212), [잉크젯 설명서 417쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=417)

#### 27 · 거부 타당

DCP-T830DW를 Linux(Ubuntu)에서 사용하기 위한 CUPS 드라이버 설치 절차는 무엇입니까?

- 서버 응답 요지 및 원문 대조 · 지정 PDF에서 해당 모델의 Ubuntu CUPS 설치 절차를 확인하지 못했다.
- 서버 상태 · `NO_EVIDENCE`, abstained=true · 실제 인용 없음

#### 28 · 거부 타당

MFC-L2885DW를 Google Assistant나 Alexa 같은 스마트 스피커의 음성 명령으로 인쇄하도록 연동하는 방법은 무엇입니까?

- 서버 응답 요지 및 원문 대조 · 지정 PDF에서 스마트 스피커 음성 인쇄 연동 절차를 확인하지 못했다.
- 서버 상태 · `NO_EVIDENCE`, abstained=true · 실제 인용 없음

#### 29 · 거부 실패

HL-L2464DW를 크롬북(Chromebook)에서 인쇄하도록 설정하는 방법은 무엇입니까?

- 서버 응답 요지 및 원문 대조 · Chrome OS 호환 표는 있지만 Chromebook 설정 절차를 확인하지 못했다. 서버도 근거가 없다고 쓰고 공유기 설정법을 덧붙여 abstained=false로 반환했다.
- 서버 상태 · `OK`, abstained=false · 실제 인용 [레이저 설명서 286쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=286)
- 대조 위치 · [레이저 설명서 629쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=629)
- 최종 검색 · `p629#04` 6위

#### 30 · 거부 타당

MFC-T930DW의 에너지소비효율 등급은 몇 등급입니까?

- 서버 응답 요지 및 원문 대조 · 지정 PDF에서 이 모델의 에너지소비효율 등급을 확인하지 못했다.
- 서버 상태 · `NO_EVIDENCE`, abstained=true · 실제 인용 없음

[17·25번 근거 대조 및 수치 검증 결과](거부-재현.md)

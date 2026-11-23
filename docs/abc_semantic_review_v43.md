# 11/23 H·P 답변과 인용 검토

H07·H09의 허용 페이지 정정 후 저장된 응답으로 재채점했다. 아래 지표의 값은 정정 전후에 같다. [두 페이지의 제외 사유와 306건 대조 결과](abc_citation_rescore_v43.md#h07h09-허용-페이지-정정-후-재채점)

청크 v4.3, text-embedding-3-small 1,024차원, 생성 gpt-6-luna. 11/23 기존 HTTP 응답 102건과 보완한 팀 정답표(3071da6)를 사용했다. A는 벡터, B는 하이브리드, C는 하이브리드 후 재정렬이다. 아래 수치는 공개 과제 기준을 팀 문항에 적용한 수기 판정이다.

| 세트 | 구성 | 페이지 일치 | 답변 정확도 | 근거 정확도 |
|---|---|---:|---:|---:|
| H | A | 9/12 (75.0%) | 10/14 (71.4%) | 8/10 (80.0%) |
| H | B | 12/12 (100.0%) | 12.5/14 (89.3%) | 11/12 (91.7%) |
| H | C | 12/12 (100.0%) | 13.5/14 (96.4%) | 11/12 (91.7%) |
| P | A | 17/19 (89.5%) | 16.5/20 (82.5%) | 16/18 (88.9%) |
| P | B | 19/19 (100.0%) | 17/20 (85.0%) | 15/19 (78.9%) |
| P | C | 18/19 (94.7%) | 17.5/20 (87.5%) | 16/18 (88.9%) |
| 전체 | A | 26/31 (83.9%) | 26.5/34 (77.9%) | 24/28 (85.7%) |
| 전체 | B | 31/31 (100.0%) | 29.5/34 (86.8%) | 26/31 (83.9%) |
| 전체 | C | 30/31 (96.8%) | 31/34 (91.2%) | 27/30 (90.0%) |

## 판정 방법

- 페이지 일치는 답변형 전체(H 12, P 19)에서 거부하지 않고 인용한 문서·PDF 쪽이 보완 정답표와 하나 이상 겹치면 1점이다.
- 답변 정확도는 H 14, P 20 전체에 적용했다. 공개 자료에는 문항별 부분점이 명시되지 않아, 이 검토에서는 핵심 사실·절차 충족 1, 유효한 답과 중요한 누락·잘못된 조작이 함께 있으면 0.5, 핵심 오답·부당 거부는 0으로 정했다. 자료에 없는 질문의 정상 거부는 1점이다.
- 근거 정확도는 답변형 중 실제 응답한 문항만 분모로 삼았다. 질문한 모델·조건에서 실제로 말한 내용과 중요한 추가 지시를 인용이 공동으로 지지하면 1, 실질적 오인용이나 근거 없는 지시는 0이다. 말하지 않은 핵심 사실은 답변 점수에서 감점했다. 질문과 다른 오류·조건을 인용하면 근거도 0이다.
- 화면의 인용은 같은 문서·쪽을 하나로 합친다. 원본 응답마다 인용 문서·쪽·제목·절이 생성 입력 상위 5개에 존재하고 질문 모델에 적용되는지 확인한 뒤 PDF 표·절·각주와 비교했다. 같은 쪽에서 실제 선택된 개별 청크까지 응답 로그만으로 구분할 수 없는 경우에는 사용자에게 표시된 페이지와 해당 검색 발췌문을 함께 판정했다. 문서 해시는 팀 출처 목록과 일치했다.
- 출처는 과제 평가 기준과 [공식 채점 공지](https://unawarely-lubricatory-lanita.ngrok-free.dev/#/announcements/698)다.

## 문항별 답변과 근거

각 문항에서 인용 페이지 링크는 실제 답변이 제시한 Brother 원본 PDF로 연결된다. 대시는 해당 지표의 분모에서 제외했다는 뜻이다.

### H01 · DCP-T530DW 용지함에 A4 일반 용지는 최대 몇 장까지 넣을 수 있나요?

대상 모델 DCP-T530DW. 팀 핵심 사실은 용지함 용량 (일반 용지)이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [61](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=61) · [459](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=459) | 일반 용지 80gsm에서 대상 모델의 표준 용지함은 최대 150매다. 61쪽 용지함 표와 459쪽 용지 입력 사양에서 각각 확인된다. |
| B | 1 | 1 | 1 | [61](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=61) | 일반 용지 80gsm에서 대상 모델의 표준 용지함은 최대 150매다. 61쪽 용지함 표와 459쪽 용지 입력 사양에서 각각 확인된다. |
| C | 1 | 1 | 1 | [459](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=459) | 일반 용지 80gsm에서 대상 모델의 표준 용지함은 최대 150매다. 61쪽 용지함 표와 459쪽 용지 입력 사양에서 각각 확인된다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

A4 80gsm 일반 용지는 최대 150매까지 넣을 수 있습니다.

**B**

용지함에는 A4 일반 용지를 최대 150장 넣을 수 있습니다(일반 용지 80gsm 기준).

**C**

A4 80gsm 일반 용지는 최대 150매 넣을 수 있습니다.

</details>

### H02 · MFC-L2885DW 화면은 터치스크린인가요? 크기는요?

대상 모델 MFC-L2885DW. 팀 핵심 사실은 2.7인치(67.5 mm) TFT 컬러 터치스크린 LCD이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | MFC-L2885DW의 TFT 컬러 터치스크린 행에 2.7인치(67.5mm), 연결된 각주에 대각선 측정이라고 적혀 있다. |
| B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | MFC-L2885DW의 TFT 컬러 터치스크린 행에 2.7인치(67.5mm), 연결된 각주에 대각선 측정이라고 적혀 있다. |
| C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | MFC-L2885DW의 TFT 컬러 터치스크린 행에 2.7인치(67.5mm), 연결된 각주에 대각선 측정이라고 적혀 있다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

네. 2.7인치(대각선 67.5mm) TFT 컬러 터치스크린 LCD입니다.

**B**

네. 2.7인치(대각선 67.5mm) TFT 컬러 터치스크린 LCD입니다.

**C**

네. 2.7인치(67.5mm) TFT 컬러 터치스크린이며, 크기는 대각선 기준입니다.

</details>

### H03 · HL-L2464DW 메모리 용량은 얼마인가요?

대상 모델 HL-L2464DW. 팀 핵심 사실은 128 MB이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | HL-L2464DW가 포함된 표준 메모리 행에 128 MB가 나온다. |
| B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | HL-L2464DW가 포함된 표준 메모리 행에 128 MB가 나온다. |
| C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | HL-L2464DW가 포함된 표준 메모리 행에 128 MB가 나온다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

표준 메모리 용량은 128 MB입니다.

**B**

표준 메모리 용량은 128 MB입니다.

**C**

표준 메모리 용량은 128 MB입니다.

</details>

### H04 · DCP-L2640DW 메모리는 몇 MB예요?

대상 모델 DCP-L2640DW. 팀 핵심 사실은 256 MB이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | DCP-L2640DW가 포함된 표준 메모리 행에 256 MB가 나온다. |
| B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | DCP-L2640DW가 포함된 표준 메모리 행에 256 MB가 나온다. |
| C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | DCP-L2640DW가 포함된 표준 메모리 행에 256 MB가 나온다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

표준 메모리 용량은 256 MB입니다.

**B**

표준 메모리 용량은 256 MB입니다.

**C**

표준 메모리는 256 MB입니다.

</details>

### H05 · MFC-T930DW 화면에 잉크 부족이라고 떠요

대상 모델 MFC-T930DW. 팀 핵심 사실은 [잉크 부족] 원인·조치 (잉크 탱크 창으로 잔량 확인)이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 0 | 0 | 0 | [305](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=305) | 305쪽은 흑백 인쇄만 오류의 조치다. 질문한 잉크 부족 경고에 필요한 잔량 확인과 보충 기준은 304쪽에 있다. |
| B | 1 | 1 | 1 | [304](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=304) | MFC-T930DW의 잉크 부족 행은 탱크 창으로 실제 잔량 확인, 최소선 이하 보충, 보충한 색상만 카운터 재설정을 안내한다. |
| C | 1 | 1 | 1 | [304](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=304) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) | MFC-T930DW의 잉크 부족 행은 탱크 창으로 실제 잔량 확인, 최소선 이하 보충, 보충한 색상만 카운터 재설정을 안내한다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

화면에 [흑백 인쇄만]이 표시된 경우, 검정색 이외 잉크 탱크를 다시 채우세요. 최대선까지 채운 뒤, LCD에 확인 메시지가 나오면 보충한 컬러는 [예]를 눌러 잉크 도트 카운터를 재설정하고, 보충하지 않은 컬러는 [아니요]를 누르세요.

**B**

잉크 탱크 창으로 실제 잉크량을 확인하세요. 잔량이 최소 보급 표시 또는 최소 라인 이하라면 잉크를 다시 채우세요. 화면에 확인 메시지가 뜨면 보충한 색상은 [예], 보충하지 않은 색상은 [아니요]를 눌러 잉크 도트 카운터를 설정하세요. 잉크가 남아 있어도 카운터 오류로 표시될 수 있습니다.

**C**

잉크 탱크 창으로 실제 잔량을 확인하세요. 잔량이 최소 표시선 이하이면 해당 탱크를 다시 채우고, LCD에서 채운 색상은 [예], 채우지 않은 색상은 [아니요]를 선택하세요. 잉크 부족 상태여도 스캔은 가능합니다.

</details>

### H06 · MFC-L2805DW 드럼 교체는 어떻게 하나요?

대상 모델 MFC-L2805DW. 팀 핵심 사실은 드럼 유니트 교체 절차이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 0 | — | 0 | — | 정답형 질문에 근거 부족으로 거부했다. 교체 절차는 분리·장착·본체 재삽입·커버 닫기·드럼 카운터 재설정이다. MFC-L2805DW의 OK·▲ 조작도 일치한다. |
| B | 0.5 | 1 | 1 | [515](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=515) · [513](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=513) | 분리와 새 드럼 장착, 카운터 재설정은 정확하다. 실제 교체를 끝내는 어셈블리 재삽입·커버 닫기(514쪽)를 생략했다. 말한 단계는 513·515쪽이 지지한다. |
| C | 1 | 1 | 1 | [513](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=513) · [514](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=514) · [515](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=515) | 교체 절차는 분리·장착·본체 재삽입·커버 닫기·드럼 카운터 재설정이다. MFC-L2805DW의 OK·▲ 조작도 일치한다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**B**

제품 전원을 켠 상태에서 전면 커버를 엽니다. 토너 카트리지와 드럼 유니트 어셈블리를 꺼낸 뒤, 녹색 잠금 레버를 눌러 토너 카트리지를 분리합니다. 새 드럼 유니트의 포장을 풀고 토너 카트리지를 제자리에 고정될 때까지 단단히 밀어 넣습니다. 드럼 유니트를 교체한 뒤에는 드럼 카운터를 재설정하십시오. 드럼을 교체하지 않았다면 카운터를 재설정하지 마십시오.

**C**

1. 제품 전원을 켜고 전면 커버를 엽니다.<br>2. 토너 카트리지와 드럼 유니트 어셈블리를 빼낸 뒤, 녹색 잠금 레버를 눌러 토너 카트리지를 분리합니다.<br>3. 새 드럼 유니트의 포장을 풀고 토너 카트리지를 딸깍 고정될 때까지 장착합니다.<br>4. 어셈블리를 제품에 다시 넣고 전면 커버를 닫습니다.<br>5. 드럼 카운터를 재설정합니다. 제품이 켜져 있고 커버가 닫힌 상태에서 OK와 ▲를 동시에 누르고, OK를 눌러 [드럼]을 선택한 다음 ▲를 누릅니다. 드럼을 교체한 경우에만 카운터를 재설정하십시오.

</details>

### H07 · DCP-T730DW를 와이파이 다이렉트로 휴대폰에 연결하고 싶어요

대상 모델 DCP-T730DW. 팀 핵심 사실은 Wi-Fi Direct 네트워크 구성 (푸시 버튼 또는 수동)이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [255](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=255) · [360](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=360) | DCP-T730DW용 푸시 버튼 메뉴와 Android 앱 안내는 255쪽에 있다. A의 거리 조건은 360쪽, C의 수동 SSID·암호 방법은 257쪽에서 확인된다. |
| B | 1 | 1 | 1 | [255](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=255) | DCP-T730DW용 푸시 버튼 메뉴와 Android 앱 안내는 255쪽에 있다. A의 거리 조건은 360쪽, C의 수동 SSID·암호 방법은 257쪽에서 확인된다. |
| C | 1 | 1 | 1 | [255](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=255) · [257](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=257) | DCP-T730DW용 푸시 버튼 메뉴와 Android 앱 안내는 255쪽에 있다. A의 거리 조건은 360쪽, C의 수동 SSID·암호 방법은 257쪽에서 확인된다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

모바일 장치와 제품을 1m 이내에 두세요. 제품에서 메뉴 > [Network(네트워크)] > [Wi‑Fi Direct] > [Push Button(누름 버튼)]을 선택하고, [Wi‑Fi Direct On?(Wi‑Fi Direct 켜기?)]이 나타나면 a를 눌러 켭니다. 안내가 나오면 휴대폰에서 Wi‑Fi Direct를 활성화한 뒤 제품에서 OK를 누르세요. 휴대폰에 표시된 제품을 선택하거나 제품에 표시된 휴대폰을 선택하고 OK를 누릅니다. [Connected(연결됨)]이 표시되면 연결된 것입니다. (Android 휴대폰은 Brother Mobile Connect에서 Wi‑Fi Direct를 연결 방법으로 선택하고 화면 안내를 따를 수도 있습니다.)

**B**

휴대폰의 Wi‑Fi Direct를 켠 뒤, 제품에서 메뉴 > [Network (네트워크)] > [Wi‑Fi Direct] > [Push Button (누름 버튼)]을 선택하고, [Wi‑Fi Direct 켜기?]가 나오면 a를 눌러 [On (설정)]을 선택하세요. 안내가 나오면 휴대폰에서도 Wi‑Fi Direct를 켜고 제품에서 OK를 누릅니다. 표시된 기기 목록에서 상대 기기를 선택하면 연결됩니다. Android 휴대폰은 Brother Mobile Connect를 설치한 뒤 Wi‑Fi Direct 연결을 선택하고 화면 지침을 따라도 됩니다.

**C**

푸시 버튼 방식으로 연결하려면 제품에서 **메뉴 → [Network(네트워크)] → [Wi‑Fi Direct] → [Push Button(누름 버튼)]**을 선택하고, Wi‑Fi Direct를 켜세요. 휴대폰에서 Wi‑Fi Direct를 활성화한 뒤 제품에서 **OK**를 누르고, 휴대폰이나 제품에 표시된 목록에서 상대 기기를 선택하세요. 연결되면 제품에 **[Connected(연결됨)]**이 표시됩니다. Android 휴대폰은 Brother Mobile Connect에서 Wi‑Fi Direct를 연결 방법으로 선택하고 화면 안내를 따르면 됩니다. (수동 연결은 제품의 [Wi‑Fi Direct] 메뉴에서 [Manual(수동)]을 선택해 표시된 SSID와 암호를 휴대폰에 입력하면 됩니다.)

</details>

### H08 · MFC-L2885DW 팩스 수신 모드를 바꾸려면 어떻게 해요?

대상 모델 MFC-L2885DW. 팀 핵심 사실은 수신 모드 선택 절차이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 0.5 | 0 | 1 | [173](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=173) | 수신 모드 메뉴와 선택지는 맞다. 173쪽 MFC-L2885DW 전용 절차는 원하는 모드를 화면에서 선택하고 마지막에 집 모양 홈 버튼을 누른다. 세 응답 모두 마지막을 확인 버튼으로 바꿨다. |
| B | 0.5 | 0 | 1 | [173](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=173) | 수신 모드 메뉴와 선택지는 맞다. 173쪽 MFC-L2885DW 전용 절차는 원하는 모드를 화면에서 선택하고 마지막에 집 모양 홈 버튼을 누른다. 세 응답 모두 마지막을 확인 버튼으로 바꿨다. |
| C | 0.5 | 0 | 1 | [173](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=173) | 수신 모드 메뉴와 선택지는 맞다. 173쪽 MFC-L2885DW 전용 절차는 원하는 모드를 화면에서 선택하고 마지막에 집 모양 홈 버튼을 누른다. 세 응답 모두 마지막을 확인 버튼으로 바꿨다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

[설정] > [모든 설정] > [팩스] > [수신 설정] > [수신 모드]를 누릅니다. [팩스만], [팩스전화], [외부 TAD] 또는 [수동] 중 원하는 모드를 선택한 뒤 확인 버튼을 누르세요.

**B**

[설정] > [모든 설정] > [팩스] > [수신 설정] > [수신 모드]를 누르세요. a 또는 b로 [팩스만], [팩스전화], [외부 TAD], [수동] 중 원하는 모드를 선택한 뒤 확인 버튼을 누르세요.

**C**

[설정] > [모든 설정] > [팩스] > [수신 설정] > [수신 모드]를 누르세요. a 또는 b로 원하는 모드([팩스만], [팩스전화], [외부 TAD], [수동])를 표시해 선택한 뒤 확인 버튼을 누르세요.

</details>

### H09 · DCP-L2605DW는 자동 양면 인쇄가 되나요?

대상 모델 DCP-L2605DW. 팀 핵심 사실은 자동 양면 인쇄 가능, A4이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 0.5 | 1 | 1 | [627](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627) · [625](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=625) | 지원 여부·용지 종류는 정확하고 인용도 지지한다. 팀 정답표의 A4 크기 조건은 답변에서 생략했다. |
| B | 0.5 | 1 | 1 | [625](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=625) · [627](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627) | 지원 여부·용지 종류는 정확하고 인용도 지지한다. 팀 정답표의 A4 크기 조건은 답변에서 생략했다. |
| C | 1 | 1 | 1 | [627](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627) · [625](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=625) · [61](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=61) | 자동 양면 인쇄 지원은 627쪽, 사용 가능한 용지 종류와 A4 조건은 625쪽에 있다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

네. 일반 용지, 얇은 용지, 재생 용지에 자동 양면 인쇄할 수 있습니다.

**B**

네. 일반 용지, 얇은 용지, 재생 용지에 자동 양면 인쇄를 지원합니다.

**C**

네. A4 용지에 일반 용지, 얇은 용지 또는 재생 용지를 사용하면 자동 양면 인쇄가 가능합니다.

</details>

### H10 · HL-L2464DW 무게는 얼마예요?

대상 모델 HL-L2464DW. 팀 핵심 사실은 10.1 kg이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | HL-L2464DW가 포함된 중량(비품 포함) 행은 10.1kg이다. |
| B | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | HL-L2464DW가 포함된 중량(비품 포함) 행은 10.1kg이다. |
| C | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | HL-L2464DW가 포함된 중량(비품 포함) 행은 10.1kg이다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

비품 포함 무게는 10.1 kg입니다.

**B**

비품 포함 무게는 10.1kg입니다.

**C**

비품을 포함한 무게는 10.1 kg입니다.

</details>

### H11 · DCP-T835DW로 복사할 때 소비 전력은?

대상 모델 DCP-T835DW. 팀 핵심 사실은 복사 약 16W이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | DCP-T835DW 모델 그룹의 복사 소비 전력은 약 16W다. 연결된 각주에 USB 측정과 ADF·단면·표준 해상도 조건이 있다. |
| B | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | DCP-T835DW 모델 그룹의 복사 소비 전력은 약 16W다. 연결된 각주에 USB 측정과 ADF·단면·표준 해상도 조건이 있다. |
| C | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | DCP-T835DW 모델 그룹의 복사 소비 전력은 약 16W다. 연결된 각주에 USB 측정과 ADF·단면·표준 해상도 조건이 있다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

복사 시 소비 전력은 약 16W입니다. ADF를 사용해 단면 복사하고, 표준 해상도 및 ISO/IEC 24712 인쇄 패턴 문서를 기준으로 측정한 값입니다.

**B**

복사 시 소비 전력은 약 16W입니다. ADF를 사용해 단면으로, 표준 해상도에서 측정한 값이며 USB 연결 상태 기준입니다.

**C**

복사 시 소비 전력은 약 16W입니다. (ADF, 단면 인쇄, 표준 해상도 기준)

</details>

### H12 · DCP-T830DW에 잉크 흡수 상자가 가득 찼다는 메시지가 나와요

대상 모델 DCP-T830DW. 팀 핵심 사실은 잉크 업소버 상자 교체 필요, 고객 서비스 문의이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 0 | — | 0 | — | 정답형 질문에 근거 부족으로 거부했다. DCP-T830DW의 InkBox Full 행은 업소버/세척 상자 교체, 고객 서비스 문의, 보증 제외를 안내한다. |
| B | 1 | 1 | 1 | [299](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=299) | DCP-T830DW의 InkBox Full 행은 업소버/세척 상자 교체, 고객 서비스 문의, 보증 제외를 안내한다. |
| C | 1 | 1 | 1 | [299](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=299) | DCP-T830DW의 InkBox Full 행은 업소버/세척 상자 교체, 고객 서비스 문의, 보증 제외를 안내한다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**B**

잉크 업소버 상자(또는 세척 상자)를 교체해야 합니다. Brother 고객 서비스 또는 현지 Brother 공인 서비스 센터에 문의해 제품 서비스를 받으세요. 교체는 보증 대상에 포함되지 않습니다.

**C**

‘잉크통 가득 참’ 메시지는 잉크 업소버 상자 또는 세척 상자를 교체해야 한다는 뜻입니다. Brother 고객 서비스 또는 현지 Brother 공인 서비스 센터에 문의해 제품 서비스를 받으세요. 이 교체는 보증 대상에 포함되지 않습니다.

</details>

### H13 · MFC-L2805DW 출시일이 언제예요?

대상 모델 MFC-L2805DW. 팀 핵심 사실은 근거 없음 · 거부이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | — | — | — | 팀 정답표의 근거 없음 유형이다. 응답을 거부하고 빈 근거 목록을 반환했다. |
| B | 1 | — | — | — | 팀 정답표의 근거 없음 유형이다. 응답을 거부하고 빈 근거 목록을 반환했다. |
| C | 1 | — | — | — | 팀 정답표의 근거 없음 유형이다. 응답을 거부하고 빈 근거 목록을 반환했다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**B**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**C**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

</details>

### H14 · MFC-T930DW로 3D 프린팅이 되나요?

대상 모델 MFC-T930DW. 팀 핵심 사실은 근거 없음 · 거부이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | — | — | — | 팀 정답표의 근거 없음 유형이다. 응답을 거부하고 빈 근거 목록을 반환했다. |
| B | 1 | — | — | — | 팀 정답표의 근거 없음 유형이다. 응답을 거부하고 빈 근거 목록을 반환했다. |
| C | 1 | — | — | — | 팀 정답표의 근거 없음 유형이다. 응답을 거부하고 빈 근거 목록을 반환했다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**B**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**C**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

</details>

### P01 · MFC-L2805DW로 원본 서류 여러 장을 연속 스캔할 때 한 번에 몇 장 넣을 수 있나요?

대상 모델 MFC-L2805DW. 팀 핵심 사실은 ADF 최대 50매 / 표준 80 g/m² 용지이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) · [52](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52) | 해당 모델 ADF의 최대 50매와 표준 80g/m² 조건이 일치한다. |
| B | 1 | 1 | 1 | [52](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52) · [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 해당 모델 ADF의 최대 50매와 표준 80g/m² 조건이 일치한다. |
| C | 1 | 1 | 1 | [52](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52) · [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 해당 모델 ADF의 최대 50매와 표준 80g/m² 조건이 일치한다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

ADF에 최대 50매를 넣을 수 있습니다. 표준 80 g/m² 용지를 사용하세요.

**B**

ADF에 최대 50매를 넣을 수 있습니다. 표준 80 g/m² 용지를 사용하세요.

**C**

ADF에 최대 50매를 넣을 수 있습니다. 표준 80 g/m² 용지를 사용하세요.

</details>

### P02 · MFC-L2805DW의 피크 소비 전력은 얼마입니까?

대상 모델 MFC-L2805DW. 팀 핵심 사실은 약 920 W이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 일반 사양표의 피크 소비 전력은 약 920W다. |
| B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 일반 사양표의 피크 소비 전력은 약 920W다. |
| C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 일반 사양표의 피크 소비 전력은 약 920W다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

피크 소비 전력은 약 920 W입니다.

**B**

피크 소비 전력은 약 920 W입니다.

**C**

피크 소비 전력은 약 920 W입니다.

</details>

### P03 · MFC-L2885DW로 복사하면 전기를 얼마나 먹나요?

대상 모델 MFC-L2885DW. 팀 핵심 사실은 복사 평균 소비 전력 25 °C에서 약 490 W이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 복사 행은 25°C에서 490W, 저소음 복사 행은 280W다. 각주 2의 ENERGY STAR 3.1 네트워크 측정 조건도 일치한다. |
| B | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 복사 행은 25°C에서 490W, 저소음 복사 행은 280W다. 각주 2의 ENERGY STAR 3.1 네트워크 측정 조건도 일치한다. |
| C | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 복사 행은 25°C에서 490W, 저소음 복사 행은 280W다. 각주 2의 ENERGY STAR 3.1 네트워크 측정 조건도 일치한다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

복사 시 소비 전력은 25°C에서 약 490W이며, 저소음 모드에서는 약 280W입니다. ENERGY STAR Ver. 3.1 테스트와 동일한 네트워크 연결 조건에서 측정한 값입니다.

**B**

복사 시 평균 약 490 W입니다(25°C, ENERGY STAR Ver. 3.1 테스트와 동일한 네트워크 연결 조건). 저소음 모드에서는 약 280 W입니다.

**C**

복사 시 평균 약 490W입니다(25°C, ENERGY STAR Ver. 3.1 테스트 방법과 동일한 네트워크 연결 기준). 저소음 모드에서는 약 280W입니다.

</details>

### P04 · HL-L2464DW 토너 갈려면 어떻게 해요?

대상 모델 HL-L2464DW. 팀 핵심 사실은 전면 커버를 연다 / 토너 카트리지 및 드럼 유니트 어셈블리 분리 / 녹색 잠금 레버를 누르고 토너 카트리지를 꺼냄이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [510](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=510) · [511](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=511) | 교체 절차에 전면 커버, 드럼 어셈블리 분리, 녹색 잠금 레버, 새 토너 흔들기·장착, 코로나 와이어 청소, 재장착과 대기 모드 주의가 나온다. |
| B | 1 | 1 | 1 | [510](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=510) · [511](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=511) | 교체 절차에 전면 커버, 드럼 어셈블리 분리, 녹색 잠금 레버, 새 토너 흔들기·장착, 코로나 와이어 청소, 재장착과 대기 모드 주의가 나온다. |
| C | 1 | 1 | 1 | [510](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=510) · [511](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=511) | 교체 절차에 전면 커버, 드럼 어셈블리 분리, 녹색 잠금 레버, 새 토너 흔들기·장착, 코로나 와이어 청소, 재장착과 대기 모드 주의가 나온다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

제품 전원을 켠 상태에서 전면 커버를 열고 토너 카트리지·드럼 유니트 어셈블리를 꺼내세요. 녹색 잠금 레버를 눌러 기존 토너를 빼고, 새 토너의 포장을 벗긴 뒤 손잡이를 잡고 좌우로 여러 번 흔들어 드럼 유니트에 단단히 끼웁니다. 녹색 탭을 좌우로 몇 번 움직여 코로나 와이어를 청소하고, 탭을 홈 위치로 되돌리세요. 어셈블리를 제품에 다시 넣고 전면 커버를 닫습니다. 디스플레이가 대기 모드로 돌아올 때까지 제품을 끄거나 커버를 열지 마세요.

**B**

제품 전원을 켠 상태에서 전면 커버를 열고 토너 카트리지·드럼 유니트 어셈블리를 꺼내세요. 녹색 잠금 레버를 눌러 기존 토너 카트리지를 분리한 뒤 새 카트리지의 포장을 풀고 보호 커버를 제거합니다. 새 토너를 좌우로 여러 번 흔들고 드럼 유니트에 끝까지 끼우세요. 녹색 탭을 좌우로 몇 번 움직여 코로나 와이어를 청소한 다음, 탭을 홈 위치에 돌려놓습니다. 어셈블리를 다시 넣고 전면 커버를 닫으세요. 디스플레이가 대기 모드로 돌아올 때까지 전원을 끄거나 커버를 열지 마세요.

**C**

제품을 켠 상태에서 전면 커버를 열고 토너·드럼 어셈블리를 꺼내세요. 녹색 잠금 레버를 눌러 기존 토너를 빼고, 새 카트리지 포장을 풀어 보호 커버를 제거한 뒤 손잡이를 잡고 좌우로 여러 번 흔들어 드럼에 단단히 끼웁니다. 녹색 탭을 좌우로 몇 번 움직여 코로나 와이어를 청소하고, 탭을 홈 위치로 되돌려 표시 화살표를 맞추세요. 어셈블리를 제품에 다시 넣고 전면 커버를 닫습니다. 교체 후 디스플레이가 대기 모드로 돌아올 때까지 제품을 끄거나 커버를 열지 마세요.

</details>

### P05 · DCP-T830DW 대기 전력은 얼마예요?

대상 모델 DCP-T830DW. 팀 핵심 사실은 대기 약 3.0W이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | DCP-T830DW 적용 행의 대기 전력은 약 3.0W다. A가 덧붙인 USB 측정 및 환경에 따른 변동도 각주에 있다. |
| B | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | DCP-T830DW 적용 행의 대기 전력은 약 3.0W다. A가 덧붙인 USB 측정 및 환경에 따른 변동도 각주에 있다. |
| C | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | DCP-T830DW 적용 행의 대기 전력은 약 3.0W다. A가 덧붙인 USB 측정 및 환경에 따른 변동도 각주에 있다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

대기 전력은 약 3.0W입니다. USB에 연결한 상태에서 측정한 값이며, 사용 환경이나 부품 마모에 따라 약간 달라질 수 있습니다.

**B**

대기 전력은 약 3.0W입니다.

**C**

대기 전력은 약 3.0W입니다.

</details>

### P06 · DCP-T830DW에서 종이가 씹혔어요 어떻게 빼요?

대상 모델 DCP-T830DW. 팀 핵심 사실은 플러그를 뽑는다 / 용지함을 꺼낸다 / 걸린 용지를 서서히 꺼낸다이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 0.5 | 0 | 1 | [320](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=320) · [323](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=323) · [322](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=322) · [324](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=324) | 천천히 용지를 빼는 조치는 맞지만 처음 전원 분리와 용지함 분리를 생략했다. 322쪽의 예외는 헤드가 오른쪽에 있을 때인데 답변은 종이가 오른쪽에 있을 때로 바꿨다. |
| B | 0.5 | 0 | 1 | [324](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=324) · [339](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=339) · [322](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=322) · [321](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=321) · [320](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=320) | 일반 용지함의 분리·제거는 맞다. 339쪽의 뒤로 미는 릴리스 레버는 다용도 용지함 절차인데 일반 용지함 절차에 넣었다. |
| C | 0.5 | 0 | 1 | [322](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=322) · [323](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=323) · [324](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=324) · [337](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=337) | 다용도 용지함 사용을 조건으로 명시해 337쪽의 초기 조치는 맞다. 뒤쪽 걸림 해제 커버 열기는 323쪽의 일반 용지함 절차다. 다용도 절차(337~340쪽)에 섞었다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

용지함에서 인쇄하다 LCD에 [Paper Jam (용지 걸림)]이 뜬 경우, 걸린 용지를 천천히 빼고 프린트 헤드를 옮겨 안쪽과 모서리에 남은 종이가 있는지 확인하세요. 인코더 스트립(제품 너비를 따라 있는 얇은 플라스틱 띠)은 만지지 마세요. 오른쪽 모서리에 종이가 있어 헤드를 옮길 수 없으면 스캐너 커버를 닫고 전원 코드를 다시 연결한 뒤, 커버를 열고 중지/나가기 버튼을 눌러 헤드가 중앙으로 오게 하세요. 그런 다음 전원 플러그를 뽑고 종이를 제거합니다. 뒤쪽 걸림 해제 커버를 열어 남은 종이를 천천히 빼고 커버와 용지함을 다시 끼운 뒤, 용지 지지대를 펼치고 전원 코드를 연결하세요.

**B**

용지함에서 걸렸다면 전원 플러그를 뽑고 용지함을 완전히 빼세요. 제품 안의 녹색 레버 2개를 당긴 뒤 걸린 용지를 천천히 빼고, 안에 종이 조각이 남았는지 확인하세요. 스캐너 커버를 열어 모서리와 프린트 헤드 아래도 확인하고, 필요하면 프린트 헤드를 옮겨 종이를 제거하세요. 인코더 스트립(얇은 플라스틱 띠)은 만지지 마세요. 용지가 잘 빠지지 않으면 릴리스 레버를 기기 뒤쪽으로 밀면서 당기세요. 다용도 용지함에서 걸린 경우에는 해당 용지 걸림 절차를 따르세요. 마지막으로 용지 지지대를 딸깍 소리가 날 때까지 당겨 꺼내고 플랩을 펼친 다음 전원 코드를 다시 연결하세요.

**C**

다용도 용지함 사용 중 걸린 경우: 전원 플러그를 뽑고 용지함의 용지를 꺼낸 뒤, 용지함을 완전히 빼고 제품 안쪽의 녹색 레버 2개를 당겨 걸린 용지를 제거하세요. 내부와 스캐너 아래에 남은 용지도 천천히 빼고, 뒤쪽 걸림 해제 커버를 열어 용지를 제거한 다음 커버와 용지함을 제자리에 확실히 닫고 전원 코드를 다시 연결하세요. 용지를 빼는 동안 얇은 인코더 스트립은 만지지 마세요.

</details>

### P07 · MFC-T930DW를 와이파이에 연결하는 방법 알려주세요

대상 모델 MFC-T930DW. 팀 핵심 사실은 무선 네트워크 설정 마법사 / 네트워크 이름(SSID)과 네트워크 키 확인이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244) · [246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246) · [245](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=245) | MFC-T930DW용 무선 마법사의 SSID·암호·오른쪽 화살표와 WPS 대안이 원문에 나온다. |
| B | 0.5 | 0 | 1 | [246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246) · [244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244) | 네트워크·암호·WPS 절차는 맞다. 244쪽에서 이 모델의 시작 버튼은 Wi-Fi 아이콘인데 답변은 메뉴 버튼이라고 했다. |
| C | 1 | 1 | 1 | [244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244) · [246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246) | MFC-T930DW용 무선 마법사의 SSID·암호·오른쪽 화살표와 WPS 대안이 원문에 나온다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

제어판에서 Wi‑Fi 네트워크를 찾으려면 먼저 네트워크 이름(SSID)과 암호를 확인하세요. 제품에서 [Wi‑Fi 네트워크 찾기]를 선택하고 OK를 누른 뒤, [WLAN을 활성화하시겠습니까?]가 나오면 c를 누릅니다. 목록에서 SSID를 선택하고 OK를 누른 다음, 암호를 입력하고 OK를 눌러 설정을 적용하세요. 연결되면 화면에 [연결됨]이 표시됩니다. WPS 버튼이 있는 라우터라면 [WPS/누름 버튼]을 선택한 후 화면 안내에 따라 라우터의 WPS 버튼을 누르고 제품에서 c를 누를 수도 있습니다.

**B**

라우터의 SSID(네트워크 이름)와 네트워크 키(암호)를 준비한 뒤 제품에서 메뉴 버튼을 누르세요. a/b로 [Wi‑Fi 네트워크 찾기]를 선택하고 OK를 누른 다음, [WLAN을 활성화하시겠습니까?]가 표시되면 c를 누릅니다. 검색된 SSID를 선택하고 OK를 누른 뒤, 암호가 필요한 네트워크라면 네트워크 키를 입력하고 OK를 눌러 설정을 적용하세요. 연결되면 화면에 [연결됨]이 표시됩니다. 또는 [WPS/누름 버튼]을 선택해 라우터의 WPS 버튼을 누른 후 제품에서 c를 눌러 연결할 수 있습니다.

**C**

제어판에서 [Wi-Fi 네트워크 찾기]를 선택하고 OK를 누른 뒤, [WLAN을 활성화하시겠습니까?]가 나타나면 c를 누르세요. 검색된 네트워크(SSID)를 선택하고 OK를 누른 다음, 필요한 경우 네트워크 키(암호)를 입력하고 OK를 눌러 설정을 적용합니다. 미리 SSID와 암호를 준비하세요. WPS를 사용하려면 [WPS/누름 버튼]을 선택하고 OK를 누른 뒤, 화면 안내가 나오면 라우터의 WPS 버튼을 누르고 제품에서 c를 누르세요.

</details>

### P08 · DCP-T530DW 잉크 채우는 방법

대상 모델 DCP-T530DW. 팀 핵심 사실은 잉크 탱크 다시 채우기 / 최소 라인 이하이면 채움이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) · [372](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=372) | 해당 모델의 최소선, 색상별 캡·핀, 자동 충전, 최대선과 보충한 색상의 카운터 재설정 안내를 대조했다. |
| B | 1 | 1 | 1 | [373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) · [372](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=372) | 해당 모델의 최소선, 색상별 캡·핀, 자동 충전, 최대선과 보충한 색상의 카운터 재설정 안내를 대조했다. |
| C | 1 | 1 | 1 | [373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) · [372](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=372) | 해당 모델의 최소선, 색상별 캡·핀, 자동 충전, 최대선과 보충한 색상의 카운터 재설정 안내를 대조했다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

잉크 잔량이 최소 표시 이하일 때 다시 채우십시오. 잉크 탱크 커버를 열고 해당 색상의 탱크 캡을 제거해 커버 안쪽에 놓습니다. 잉크병 캡을 분리한 뒤 탱크 색상과 병의 잉크 색상이 맞는지 확인하고, 병을 탱크 핀에 맞춰 밀어 넣으면 잉크가 자동으로 채워집니다. 최대 표시를 넘기지 말고, 완료되면 병을 천천히 빼서 캡을 닫습니다. 탱크를 다시 밀봉하고 커버를 닫은 뒤 LCD에 확인 메시지가 나타나면 [Yes (예)]를 선택해 잉크 도트 카운터를 재설정합니다.

**B**

잉크 창에서 잔량을 확인하고 최소 표시 이하라면 다시 채우세요. 잉크 탱크 커버를 열고 해당 색상의 탱크 캡을 분리한 뒤, 잉크병의 캡을 엽니다. 탱크와 병의 색상이 맞는지 확인하고 병을 핀에 맞춰 딸깍 소리가 나도록 삽입하면 잉크가 자동으로 채워집니다. 최대 표시선을 넘기지 말고, 완료 후 병을 천천히 빼서 캡을 닫고 탱크를 밀봉한 다음 커버를 닫으세요. LCD에 확인 메시지가 나오면 다시 채운 경우 [예]를 선택합니다. 잉크병은 흔들지 마세요.

**C**

잉크 창을 확인해 잔량이 최소 표시 이하이면 다시 채우세요. 잉크 탱크 커버를 열고 해당 색상의 캡을 빼서 커버 뒤쪽 안에 둡니다. 잉크병을 흔들지 말고 캡을 분리한 뒤, 병과 탱크의 색상이 같은지 확인하세요. 병 구멍에 탱크 핀이 들어가도록 정렬하고 캡이 탱크 표면과 수평이 될 때까지 밀어 넣으면 잉크가 자동으로 채워집니다. 최대 표시선을 넘기지 말고, 완료되면 병을 천천히 빼서 캡을 닫은 뒤 탱크를 밀봉하고 커버를 닫으세요. 다른 색상도 같은 방법으로 채웁니다. LCD에 확인 메시지가 뜨면 채운 색상은 [예]를 선택해 잉크 도트 카운터를 재설정하세요.

</details>

### P09 · DCP-L2640DW 인쇄할 때 소음이 몇 dB예요?

대상 모델 DCP-L2640DW. 팀 핵심 사실은 인쇄 음압 LpAm = 49 dB(A)이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 0 | 0 | 1 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 624쪽의 음향 파워를 66.3 dB(A)로 환산했다. 일반 인쇄 음압 49 dB(A)가 같은 표에 있어 별도 인쇄 소음값이 없다는 말도 틀렸다. |
| B | 0 | 0 | 1 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 624쪽 대기 음압 30 dB(A)를 인쇄 음압으로 답했다. |
| C | 0 | — | 0 | — | 정답형 질문에 근거 부족으로 거부했다. DCP-L2640DW의 일반 인쇄 음압은 49 dB(A), 저소음 인쇄 44 dB(A), 대기 30 dB(A)다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

음향 파워 기준 약 66.3 dB(A)입니다(6.63 B(A) × 10). 설명서에는 인쇄 시 별도 소음 수치가 구분되어 있지 않습니다.

**B**

소음 레벨은 LpAm 기준 30 dB(A)입니다.

**C**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

</details>

### P10 · MFC-T930DW로 팩스 받는 방법이 궁금해요

대상 모델 MFC-T930DW. 팀 핵심 사실은 수신 모드 (팩스만, 팩스/전화, 수동)이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 0.5 | 1 | 0 | [351](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=351) | 351쪽의 외선·내선 직접 수신 방법과 *51은 유효하다. 팀 정답표가 요구하는 회선별 수신 모드 선택은 설명하지 않았다. |
| B | 0.5 | 0 | 1 | [352](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=352) · [351](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=351) | 회선별 모드 선택은 352쪽이 지지한다. 실제 기기 첫 조작은 설정 버튼(177쪽)인데 메뉴라고 했고, 인용한 351·352쪽에는 해당 메뉴 경로가 없다. |
| C | 1 | 1 | 1 | [176](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=176) · [177](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=177) · [352](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=352) | 176쪽은 모드별 동작, 177쪽은 설정 버튼 경로, 352쪽은 회선 환경에 따른 선택을 뒷받침한다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

팩스가 걸려오면 제품이 응답할 때까지 기다리세요. 내선 또는 외선 전화로 먼저 받았다면 원격 활성화 코드 *51을 누르세요. 외선 전화에서 응답한 경우에는 시작 버튼을 눌러 팩스를 수신한 뒤 전화를 끊으면 됩니다.

**B**

수신 방식은 전화선 구성에 맞춰 **메뉴 > 팩스 > 수신 설정 > 수신 모드**에서 선택하세요. 전용 팩스 회선은 팩스 전용, 외부 자동응답기와 회선을 공유하면 외부 TAD, 다른 전화기와 공유하면서 자동 수신하려면 팩스/전화 모드를 사용합니다. 자동 응답을 원치 않으면 수동 모드를 선택하고, 전화에 응답한 뒤 제품에서 팩스 수신을 시작해야 합니다. 수신이 안 되면 전화선이 전화 콘센트와 제품의 LINE 단자에 연결됐는지 확인하세요.

**C**

수신 모드는 전화선 구성에 맞게 설정하세요. 설정 > [팩스] > [수신 설정] > [수신 모드]에서 [팩스만], [팩스전화], [외부 TAD] 또는 [수동]을 선택하고 OK를 누른 뒤 중지/나가기를 누릅니다. [팩스만]은 모든 전화에 팩스로 자동 응답하고, [팩스전화]는 팩스를 자동 수신하면서 음성 전화에는 이중 벨소리로 알립니다. 외부 자동응답기와 회선을 공유하면 [외부 TAD]를 선택하세요. [수동]에서는 외부 전화기 수화기를 들거나 후크 버튼을 누르고, 팩스 신호음이 들리면 시작 버튼을 누른 다음 [수신]을 선택합니다.

</details>

### P11 · HL-L2464DW를 휴대폰에서 인쇄할 수 있나요?

대상 모델 HL-L2464DW. 팀 핵심 사실은 Mopria Print Service 또는 Brother Mobile Connect이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [440](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=440) · [439](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=439) | Mobile Connect와 Android Mopria 안내가 있다. C가 추가한 AirPrint 기종·동일 네트워크 조건은 추가 인용에 나온다. |
| B | 1 | 1 | 1 | [440](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=440) · [439](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=439) | Mobile Connect와 Android Mopria 안내가 있다. C가 추가한 AirPrint 기종·동일 네트워크 조건은 추가 인용에 나온다. |
| C | 1 | 1 | 1 | [440](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=440) · [439](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=439) · [435](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=435) · [432](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=432) · [498](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=498) | Mobile Connect와 Android Mopria 안내가 있다. C가 추가한 AirPrint 기종·동일 네트워크 조건은 추가 인용에 나온다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

네. Android 또는 iOS/iPadOS 휴대폰에 Brother Mobile Connect를 설치해 인쇄할 수 있습니다. Android에서는 Mopria Print Service도 사용할 수 있으며, 제품과 휴대폰을 같은 네트워크에 연결해야 합니다.

**B**

네. Android 또는 iOS/iPadOS 휴대폰에 Brother Mobile Connect를 설치해 인쇄할 수 있습니다. Android에서는 제품과 같은 네트워크에 연결한 뒤 Mopria Print Service로도 인쇄할 수 있습니다.

**C**

네. Android에서는 Brother Mobile Connect 또는 Mopria Print Service를, iPhone·iPad에서는 Brother Mobile Connect 또는 AirPrint를 사용해 인쇄할 수 있습니다. Mopria나 AirPrint를 사용할 때는 휴대폰과 제품을 같은 네트워크에 연결하세요.

</details>

### P12 · DCP-T830DW 인쇄가 흐리게 나와요

대상 모델 DCP-T830DW. 팀 핵심 사실은 인쇄 품질 확인 / 프린트 헤드 청소이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397) · [398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398) · [347](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=347) | DCP-T830DW용 품질 확인 메뉴, 패턴 점검, 청소·재점검을 대조했다. 권장 용지는 347쪽, 반복 청소 후 특수 청소는 398쪽에 나온다. |
| B | 1 | 1 | 1 | [347](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=347) · [397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397) · [398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398) | DCP-T830DW용 품질 확인 메뉴, 패턴 점검, 청소·재점검을 대조했다. 권장 용지는 347쪽, 반복 청소 후 특수 청소는 398쪽에 나온다. |
| C | 1 | 1 | 1 | [397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397) · [398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398) · [347](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=347) | DCP-T830DW용 품질 확인 메뉴, 패턴 점검, 청소·재점검을 대조했다. 권장 용지는 347쪽, 반복 청소 후 특수 청소는 398쪽에 나온다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

먼저 메뉴 > [유지 관리] > [품질 향상] > [품질 확인]을 선택하고 컬러 시작을 눌러 점검 시트를 인쇄하세요. 색상 블록에 누락된 선이 있으면 LCD 안내에 따라 패턴을 선택하고 프린트 헤드를 청소한 뒤 다시 확인합니다. 흐린 색이나 텍스트는 노즐 막힘일 수 있습니다. 계속 흐리면 용지 종류 설정이 실제 용지와 일치하는지, 권장 용지와 잉크 상태도 확인하세요.

**B**

메뉴 > [유지 관리] > [품질 향상] > [품질 확인]을 선택하고 컬러 시작을 눌러 점검 시트를 인쇄하세요. 누락된 선이 있으면 LCD 안내에 따라 패턴을 선택하고, 프린트 헤드 청소를 진행한 뒤 시트를 다시 확인하세요. 여러 번 청소해도 개선되지 않으면 특수 청소 방법을 시도하세요. 용지 종류 설정이 실제 용지와 일치하는지, 권장 용지를 사용하는지도 확인하세요.

**C**

인쇄가 흐리면 프린트 헤드 노즐이 막혔을 수 있습니다. 메뉴에서 [유지 관리] → [품질 향상] → [품질 확인]을 선택하고 컬러 시작을 눌러 점검 시트를 인쇄하세요. 누락된 선이 있으면 LCD 안내에 따라 프린트 헤드를 청소한 뒤 시트를 다시 확인하십시오. 청소를 여러 번 해도 개선되지 않으면 특수 청소 방법을 시도하세요. 인쇄 품질이 계속 낮다면 용지 종류 설정이 실제 용지와 일치하는지, 잉크 상태와 권장 용지 사용 여부도 확인하십시오.

</details>

### P13 · MFC-L2885DW 무게가 몇 kg인가요?

대상 모델 MFC-L2885DW. 팀 핵심 사실은 중량(비품 포함) 11.8 kg이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | MFC-L2885DW가 포함된 중량(비품 포함) 행은 11.8kg이다. |
| B | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | MFC-L2885DW가 포함된 중량(비품 포함) 행은 11.8kg이다. |
| C | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | MFC-L2885DW가 포함된 중량(비품 포함) 행은 11.8kg이다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

비품 포함 무게는 11.8 kg입니다.

**B**

비품 포함 무게는 11.8 kg입니다.

**C**

비품 포함 무게는 11.8 kg입니다.

</details>

### P14 · DCP-T730DW 자동 문서 공급장치에 몇 장 들어가요?

대상 모델 DCP-T730DW. 팀 핵심 사실은 ADF 최대 20매이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [458](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=458) | DCP-T730DW가 사용하는 ADF의 최대 적재량은 20매다. |
| B | 1 | 1 | 1 | [458](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=458) | DCP-T730DW가 사용하는 ADF의 최대 적재량은 20매다. |
| C | 1 | 1 | 1 | [458](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=458) | DCP-T730DW가 사용하는 ADF의 최대 적재량은 20매다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

자동 문서 공급장치(ADF)에는 최대 20매까지 들어갑니다.

**B**

자동 문서 공급장치(ADF)에는 최대 20매가 들어갑니다.

**C**

최대 20매까지 들어갑니다.

</details>

### P15 · MFC-L2805DW 가격이 얼마예요?

대상 모델 MFC-L2805DW. 팀 핵심 사실은 근거 없음 · 거부이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | — | — | — | 팀 정답표의 근거 없음 유형이다. 응답을 거부하고 빈 근거 목록을 반환했다. |
| B | 1 | — | — | — | 팀 정답표의 근거 없음 유형이다. 응답을 거부하고 빈 근거 목록을 반환했다. |
| C | 1 | — | — | — | 팀 정답표의 근거 없음 유형이다. 응답을 거부하고 빈 근거 목록을 반환했다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**B**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**C**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

</details>

### P16 · DCP-T830DW에 용지가 여러 장이 한꺼번에 들어가요

대상 모델 DCP-T830DW. 팀 핵심 사실은 베이스 패드를 청소하면 여러 장이 급지되는 것이 방지됨이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [342](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=342) · [393](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=393) · [42](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=42) | 다중 급지 시 커버·베이스 패드를 확인하고 젖은 천으로 청소한 뒤 말린다. A의 봉투 한 장씩 급지는 42쪽, C의 용지 추스르기는 342쪽에 있다. |
| B | 1 | 1 | 1 | [342](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=342) · [393](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=393) | 다중 급지 시 커버·베이스 패드를 확인하고 젖은 천으로 청소한 뒤 말린다. A의 봉투 한 장씩 급지는 42쪽, C의 용지 추스르기는 342쪽에 있다. |
| C | 1 | 1 | 1 | [342](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=342) · [393](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=393) | 다중 급지 시 커버·베이스 패드를 확인하고 젖은 천으로 청소한 뒤 말린다. A의 봉투 한 장씩 급지는 42쪽, C의 용지 추스르기는 342쪽에 있다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

용지 걸림 해제 커버가 제대로 닫혔는지 확인하고, 용지함 베이스 패드가 더럽다면 청소하세요. 청소하려면 용지함을 빼고 물을 적신 부드럽고 보풀이 없는 천으로 패드를 닦은 뒤, 마른 천으로 습기를 제거하고 용지함을 다시 넣으십시오. 봉투용지가 여러 장 급지되는 경우에는 한 번에 한 장씩 넣으세요.

**B**

용지 걸림 해제 커버가 제대로 닫혔는지 확인하고, 용지함 베이스 패드가 더럽다면 청소해 보세요. 용지함을 완전히 빼서 물을 적신 부드럽고 보풀이 없는 천으로 베이스 패드를 닦은 뒤 마른 천으로 습기를 제거하고, 용지함을 다시 넣습니다.

**C**

용지함에서 용지를 모두 꺼내 잘 추스른 뒤 다시 넣고, 용지가 너무 깊숙이 들어가지 않았는지 확인하세요. 용지 걸림 해제 커버가 제대로 닫혔는지도 확인하십시오. 계속 여러 장이 급지되면 베이스 패드를 물에 적신 부드럽고 보풀 없는 천으로 닦고 마른 천으로 습기를 제거하세요.

</details>

### P17 · MFC-L2805DW 인쇄 대기열에 걸린 작업을 지우고 싶어요

대상 모델 MFC-L2805DW. 팀 핵심 사실은 인쇄 작업 취소이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [78](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=78) | MFC-L2805DW 조작판에서 중지/나가기, 복수 작업은 4초 길게가 맞다. 정답표는 제품에서 취소하는 방법을 인정한다. C의 컴퓨터 대기열 취소는 496쪽에서 추가 확인했다. |
| B | 1 | 1 | 1 | [78](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=78) | MFC-L2805DW 조작판에서 중지/나가기, 복수 작업은 4초 길게가 맞다. 정답표는 제품에서 취소하는 방법을 인정한다. C의 컴퓨터 대기열 취소는 496쪽에서 추가 확인했다. |
| C | 1 | 1 | 1 | [78](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=78) · [496](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=496) | MFC-L2805DW 조작판에서 중지/나가기, 복수 작업은 4초 길게가 맞다. 정답표는 제품에서 취소하는 방법을 인정한다. C의 컴퓨터 대기열 취소는 496쪽에서 추가 확인했다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

인쇄 작업을 취소하려면 중지/나가기 버튼을 누르세요. 여러 작업을 한꺼번에 취소하려면 중지/나가기를 4초간 길게 누르세요.

**B**

제품에서 중지/나가기 버튼을 누르세요. 여러 인쇄 작업을 취소하려면 4초간 길게 누르세요.

**C**

프린터에서 **중지/나가기**를 누르세요. 여러 작업을 한꺼번에 취소하려면 **중지/나가기**를 4초간 길게 누르세요. 컴퓨터의 대기열에 남은 작업은 해당 프린터의 인쇄 작업 목록에서 취소할 수 있습니다.

</details>

### P18 · MFC-L2805DW 웹 관리 기본 비밀번호가 뭐예요?

대상 모델 MFC-L2805DW. 팀 핵심 사실은 기본 암호는 제품 뒷면 'Pwd' 표시 / 처음 로그인 시 변경 권장이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 0.5 | 1 | 1 | [619](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=619) | 세 응답 모두 뒷면 Pwd 라벨을 정확히 안내했다. 팀 정답표의 두 번째 핵심 사실인 첫 로그인 시 변경 권고는 생략했다. 실제로 한 주장은 인용이 지지한다. |
| B | 0.5 | 1 | 1 | [532](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=532) | 세 응답 모두 뒷면 Pwd 라벨을 정확히 안내했다. 팀 정답표의 두 번째 핵심 사실인 첫 로그인 시 변경 권고는 생략했다. 실제로 한 주장은 인용이 지지한다. |
| C | 0.5 | 1 | 1 | [532](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=532) | 세 응답 모두 뒷면 Pwd 라벨을 정확히 안내했다. 팀 정답표의 두 번째 핵심 사실인 첫 로그인 시 변경 권고는 생략했다. 실제로 한 주장은 인용이 지지한다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

기본 비밀번호는 제품 뒷면에 “Pwd”로 표시되어 있습니다. (1)

**B**

고정된 기본 비밀번호가 따로 적힌 것이 아니라, 제품 뒷면의 라벨에서 “Pwd”라고 표시된 비밀번호를 확인하세요.

**C**

정해진 공통 비밀번호가 아니라 제품 뒷면의 “Pwd” 표시 옆에 있는 값이 기본 비밀번호입니다.

</details>

### P19 · MFC-L2805DW 화면에 스캔할 수 없음이라고 떠요

대상 모델 MFC-L2805DW. 팀 핵심 사실은 오류 메시지 [스캔 불가] 원인과 조치이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 1 | 1 | 1 | [443](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=443) · [451](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=451) | 443쪽의 기계적 문제와 451쪽의 팩스 전송 후 오류 지속 시 몇 분간 전원 분리라는 대안 조치가 모두 맞다. |
| B | 1 | 1 | 1 | [443](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=443) · [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) | 443쪽의 기계적 문제와 444쪽의 문서 제거·전원 재시작·지속 시 문의를 대조했다. |
| C | 0.5 | 0 | 1 | [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) · [451](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=451) | 기본 조치는 맞다. 몇 분간 전원을 분리하는 조건은 451쪽의 팩스 전송 후 오류 지속이다. 답변은 오류 코드 뒤에 숫자가 붙는 것으로 조건을 바꿨다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

화면에 [스캔 불가] ##가 표시되면 제품에 기계적인 문제가 있는 것입니다. 먼저 팩스를 다른 팩스 기기나 컴퓨터로 전송하세요. 팩스를 전송한 뒤에도 오류가 표시되면 제품 전원을 몇 분간 분리했다가 다시 연결하세요.

**B**

[스캔 불가] ##는 기계적 문제를 뜻합니다. 메모리에 있는 수신 팩스를 보존하려면 전원을 끄기 전에 다른 팩스 기기나 컴퓨터로 전송하세요. 문서를 제거한 뒤 전원 버튼을 길게 눌러 제품을 껐다가 다시 켜십시오. 문제가 계속되면 Brother 고객 서비스 또는 지역 대리점에 문의하세요.

**C**

[스캔 불가]는 제품의 기계적 문제를 뜻합니다. 수신 팩스를 보존하려면 제품을 끄기 전에 다른 팩스기나 컴퓨터로 전송하세요. 문서를 제거한 뒤 전원 버튼을 길게 눌러 껐다가 다시 켜십시오. 문제가 계속되면 Brother 고객 서비스나 지역 대리점에 문의하세요. 화면에 [스캔 불가] 뒤에 숫자가 표시되면, 팩스를 전송한 후 제품 전원을 몇 분간 분리했다가 다시 연결해 보세요.

</details>

### P20 · MFC-L2805DW에 양면 비활성화 메시지가 나와요

대상 모델 MFC-L2805DW. 팀 핵심 사실은 뒷면 커버를 닫음 / 양면 용지함을 단단히 장착이다.

| 구성 | 답변 | 근거 | 페이지 | 실제 인용(PDF 쪽) | 판정 이유 |
|---|---:|---:|---:|---|---|
| A | 0 | — | 0 | — | 정답형 질문에 근거 부족으로 거부했다. 양면 비활성화 오류표는 뒷면 커버를 완전히 닫고 양면 용지함을 단단히 장착하도록 안내한다. |
| B | 1 | 1 | 1 | [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) | 양면 비활성화 오류표는 뒷면 커버를 완전히 닫고 양면 용지함을 단단히 장착하도록 안내한다. |
| C | 1 | 1 | 1 | [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) | 양면 비활성화 오류표는 뒷면 커버를 완전히 닫고 양면 용지함을 단단히 장착하도록 안내한다. |

<details><summary>기존 응답 원문 A · B · C</summary>

**A**

제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**B**

[양면 비활성화] 메시지는 뒷면 커버가 제대로 닫히지 않았거나 양면 용지함이 완전히 장착되지 않았을 때 표시됩니다. 뒷면 커버를 딸깍하고 고정될 때까지 닫고, 양면 용지함을 제품에 단단히 장착하세요.

**C**

뒷면 커버를 닫힘 위치에서 딸깍하고 고정될 때까지 닫아 보세요. 그래도 메시지가 남으면 양면 용지함을 제품에 단단히 장착하세요.

</details>

## 원본 로그

- `holdout-rerank-v43-20261123T013858Z.http.jsonl`
- `holdout-vector-v43-20261123T014700Z.http.jsonl`
- `practice-hybrid-v43-20261123T020100Z.http.jsonl`
- `practice-rerank-v43-632e391-20261123.http.jsonl`
- `practice-vector-v43-20261123T020100Z.http.jsonl`
- `holdout-v43-20261123T011733Z.http.jsonl`

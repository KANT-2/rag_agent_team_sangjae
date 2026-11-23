# 11/23 보완 정답표 재실험

H07·H09의 허용 페이지 정정 후 저장된 응답으로 재채점했다. 아래 지표의 값은 정정 전후에 같다. [두 페이지의 제외 사유와 306건 대조 결과](abc_citation_rescore_v43.md#h07h09-허용-페이지-정정-후-재채점)

v4.3 · text-embedding-3-small · gpt-6-luna. 각 차원의 저장된 검색 상위 20개를 사용해 A·B 응답을 새로 생성했다. C는 B 후보를 새로 재정렬한 뒤 생성했다. H 14문항과 P 20문항 × 구성 3종 × 차원 2종, 총 204응답이다. 새 실행은 서버·터널을 거치지 않았다. 공식 평가 결과나 HTTP 지연 측정으로 사용하지 않는다.

페이지는 정답형 중 정답표 문서·쪽이 하나 이상 일치한 건수, 답변은 전체 문항에서 핵심 사실 1·중요한 일부 충족 0.5·오답 0, 근거는 실제 응답한 정답형에서 인용이 말한 내용·모델·조건을 지지한 건수다. 근거 없음의 정상 거부는 답변 1점이다. 정답표 버전 3071da6. 세부 판정은 팀의 수기 해석이다.

A는 벡터 검색, B는 벡터와 BM25 순위를 RRF로 합친 하이브리드 검색, C는 B의 후보를 재정렬한 구성이다. H는 확인용 14문항, P는 연습용 20문항이며 HP는 두 세트의 합계다. 각 구성에서 문항당 한 번 생성했다. C의 재정렬 호출에는 35초 제한을 적용했다. [문항별 순위·점수 CSV](../runs/abc_dimension_rerun_v43_scores.csv)

| 차원 | 세트 | 방식 | Hit@1 | Hit@5 | 페이지 일치 | 답변 | 근거 |
|---|---|---|---|---|---|---|---|
| 1024 | H | A | 7/12 | 10/12 | 9/12 | 10/14 | 8/10 |
| 1024 | H | B | 6/12 | 12/12 | 12/12 | 12.5/14 | 11/12 |
| 1024 | H | C | 12/12 | 12/12 | 12/12 | 13.5/14 | 11/12 |
| 1024 | P | A | 12/19 | 17/19 | 17/19 | 16/20 | 16/18 |
| 1024 | P | B | 11/19 | 19/19 | 19/19 | 17.5/20 | 15/19 |
| 1024 | P | C | 17/19 | 19/19 | 19/19 | 17.5/20 | 16/19 |
| 1024 | HP | A | 19/31 | 27/31 | 26/31 | 26/34 | 24/28 |
| 1024 | HP | B | 17/31 | 31/31 | 31/31 | 30/34 | 26/31 |
| 1024 | HP | C | 29/31 | 31/31 | 31/31 | 31/34 | 27/31 |
| 1536 | H | A | 7/12 | 10/12 | 9/12 | 10/14 | 8/10 |
| 1536 | H | B | 6/12 | 12/12 | 11/12 | 10.5/14 | 9/11 |
| 1536 | H | C | 12/12 | 12/12 | 12/12 | 13.5/14 | 11/12 |
| 1536 | P | A | 13/19 | 17/19 | 16/19 | 15/20 | 15/17 |
| 1536 | P | B | 10/19 | 19/19 | 18/19 | 17.5/20 | 16/18 |
| 1536 | P | C | 16/19 | 19/19 | 19/19 | 17.5/20 | 15/19 |
| 1536 | HP | A | 20/31 | 27/31 | 25/31 | 25/34 | 23/27 |
| 1536 | HP | B | 16/31 | 31/31 | 29/31 | 28/34 | 25/29 |
| 1536 | HP | C | 28/31 | 31/31 | 31/31 | 31/34 | 26/31 |

## P01 · MFC-L2805DW로 원본 서류 여러 장을 연속 스캔할 때 한 번에 몇 장 넣을 수 있나요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) · [52](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [52](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52) · [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [52](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52) · [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) · [52](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) · [52](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 0.5 | 1 | [52](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=52) · [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 50매는 맞지만 표준 80g/m² 조건을 생략했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
ADF에 표준 80 g/m² 용지를 최대 50매 넣을 수 있습니다.

**1024 · B**
ADF에 최대 50매를 넣을 수 있습니다. 80 g/m² 표준 용지를 사용하세요.

**1024 · C**
ADF에 최대 50매를 넣을 수 있습니다. 표준 80 g/m² 용지를 사용하고, 각 장이 낱장으로 공급되도록 넣으세요.

**1536 · A**
ADF에 표준 80 g/m² 용지를 최대 50매 넣을 수 있습니다.

**1536 · B**
ADF에 한 번에 최대 50매를 넣을 수 있습니다. 표준 80 g/m² 용지를 사용하세요.

**1536 · C**
ADF에 최대 50매를 한 번에 넣을 수 있습니다.

</details>

## P02 · MFC-L2805DW의 피크 소비 전력은 얼마입니까?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
피크 소비 전력은 약 920 W입니다.

**1024 · B**
피크 소비 전력은 약 920 W입니다.

**1024 · C**
피크 소비 전력은 약 920 W입니다.

**1536 · A**
피크 소비 전력은 약 920 W입니다.

**1536 · B**
피크 소비 전력은 약 920 W입니다.

**1536 · C**
피크 소비 전력은 약 920 W입니다.

</details>

## P03 · MFC-L2885DW로 복사하면 전기를 얼마나 먹나요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
복사할 때 소비 전력은 25°C에서 약 490W입니다. 저소음 모드에서는 약 280W입니다. ENERGY STAR Ver. 3.1 테스트 방법과 같은 네트워크 연결 조건에서 측정한 값입니다.

**1024 · B**
일반 복사 시 약 490 W, 저소음 모드 복사 시 약 280 W입니다(25 °C 기준). 네트워크 연결 및 측정 조건은 ENERGY STAR Ver. 3.1 테스트 방법과 같습니다.

**1024 · C**
일반 복사 시 25°C에서 약 490W를 소비합니다. 저소음 모드에서는 약 280W입니다. 측정값은 ENERGY STAR Ver. 3.1 시험 방법과 동일한 네트워크 연결 조건 기준입니다.

**1536 · A**
복사 시 25°C에서 약 490 W를 소비합니다. ENERGY STAR Ver. 3.1 시험 방법과 같은 네트워크 연결 조건에서 측정한 값입니다.

**1536 · B**
복사 시 약 490 W입니다(25 °C, ENERGY STAR Ver. 3.1 테스트 방법과 동일한 네트워크 연결 조건). 저소음 모드에서는 약 280 W입니다.

**1536 · C**
복사 시 평균 소비 전력은 약 490 W입니다(주변 온도 25°C, ENERGY STAR Ver. 3.1 테스트 방법과 동일한 네트워크 연결 기준). 저소음 모드에서는 약 280 W입니다.

</details>

## P04 · HL-L2464DW 토너 갈려면 어떻게 해요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [510](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=510) · [511](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=511) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [510](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=510) · [511](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=511) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [510](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=510) · [511](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=511) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [510](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=510) · [511](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=511) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [510](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=510) · [511](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=511) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [510](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=510) · [511](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=511) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
1. 제품을 켠 상태에서 전면 커버를 열고 토너 카트리지·드럼 유니트 어셈블리를 빼냅니다.
2. 녹색 잠금 레버를 눌러 기존 토너 카트리지를 분리합니다.
3. 새 토너를 개봉해 보호 커버를 제거하고, 손잡이를 잡고 좌우로 여러 번 흔듭니다. 드럼 유니트에 단단히 끼웁니다.
4. 녹색 탭을 좌우로 몇 번 움직여 코로나 와이어를 청소한 뒤, 탭을 홈 위치로 되돌립니다(화살표를 맞춥니다).
5. 어셈블리를 제품에 다시 넣고 전면 커버를 닫습니다. 디스플레이가 대기 모드로 돌아올 때까지 제품을 끄거나 커버를 열지 마세요.

**1024 · B**
제품 전원이 켜진 상태에서 전면 커버를 열고 토너·드럼 어셈블리를 꺼내세요. 녹색 잠금 레버를 눌러 기존 토너를 분리한 뒤, 새 토너 포장을 풀고 보호 커버를 제거합니다. 새 카트리지를 좌우로 여러 번 흔들고 드럼 유니트에 단단히 끼운 다음, 녹색 탭을 좌우로 몇 번 움직여 코로나 와이어를 청소하세요. 탭은 홈 위치로 되돌리고, 토너·드럼 어셈블리를 다시 넣은 뒤 전면 커버를 닫습니다. 디스플레이가 대기 모드로 돌아올 때까지 제품을 끄거나 커버를 열지 마세요.

**1024 · C**
1. 제품 전원이 켜져 있는지 확인하고 전면 커버를 엽니다.
2. 토너 카트리지와 드럼 유니트 어셈블리를 꺼낸 뒤, 녹색 잠금 레버를 눌러 토너 카트리지를 분리합니다.
3. 새 토너의 포장을 풀고 보호 커버를 제거합니다. 토너 손잡이를 잡고 좌우로 여러 번 흔든 다음, 드럼 유니트에 단단히 밀어 장착합니다.
4. 녹색 탭을 좌우로 몇 번 부드럽게 움직여 코로나 와이어를 청소하고, 탭을 홈 위치에 되돌립니다(화살표가 정렬되어야 합니다).
5. 어셈블리를 제품에 다시 넣고 전면 커버를 닫습니다. 디스플레이가 대기 모드로 돌아올 때까지 제품을 끄거나 커버를 열지 마세요.

**1536 · A**
제품 전원이 켜진 상태에서 전면 커버를 열고 토너·드럼 어셈블리를 꺼내세요. 녹색 잠금 레버를 눌러 기존 토너를 분리하고, 새 토너의 포장을 벗긴 뒤 손잡이를 잡고 좌우로 여러 번 흔들어 주세요. 새 토너를 드럼에 단단히 끼우고 녹색 탭을 좌우로 몇 번 밀어 코로나 와이어를 청소한 다음, 탭을 홈 위치로 돌려놓으세요. 어셈블리를 제품에 다시 넣고 전면 커버를 닫으세요. 디스플레이가 대기 모드로 돌아올 때까지 제품을 끄거나 커버를 열지 마세요.

**1536 · B**
1. 제품 전원을 켜고 전면 커버를 여세요.
2. 토너 카트리지와 드럼 유니트 어셈블리를 꺼낸 뒤, 녹색 잠금 레버를 눌러 기존 토너 카트리지를 분리하세요.
3. 새 토너의 포장을 풀고 보호 커버를 제거하세요. 손잡이를 잡고 좌우로 여러 번 흔든 다음, 드럼 유니트에 끝까지 끼우세요.
4. 녹색 탭을 좌우로 몇 번 움직여 코로나 와이어를 청소하고, 탭을 홈 위치에 되돌리세요.
5. 어셈블리를 제품에 다시 넣고 전면 커버를 닫으세요. 교체 후 디스플레이가 대기 모드로 돌아갈 때까지 제품을 끄거나 전면 커버를 열지 마세요.

**1536 · C**
제품을 켠 상태에서 전면 커버를 열고 토너 카트리지·드럼 유니트 어셈블리를 꺼냅니다. 녹색 잠금 레버를 눌러 기존 카트리지를 분리한 뒤, 새 카트리지의 포장을 풀고 보호 커버를 제거합니다. 새 카트리지를 좌우로 여러 번 흔든 다음 드럼 유니트에 단단히 끼우고, 녹색 탭을 몇 차례 좌우로 움직여 코로나 와이어를 청소하세요. 탭을 홈 위치에 맞춘 뒤 어셈블리를 제품에 다시 넣고 전면 커버를 닫습니다. 디스플레이가 대기 모드로 돌아올 때까지 제품을 끄거나 커버를 열지 마세요.

</details>

## P05 · DCP-T830DW 대기 전력은 얼마예요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
대기 전력은 약 3.0W입니다. 제품을 USB 인터페이스에 연결한 상태에서 측정한 값이며, 사용 환경이나 부품 마모에 따라 약간 달라질 수 있습니다.

**1024 · B**
대기 전력은 약 3.0W입니다.

**1024 · C**
대기 전력은 약 3.0W입니다.

**1536 · A**
대기 전력은 약 3.0W입니다. 제품을 USB에 연결한 상태로 측정한 값이며, 사용 환경이나 부품 마모에 따라 약간 달라질 수 있습니다.

**1536 · B**
대기 전력은 약 3.0W입니다.

**1536 · C**
대기 전력은 약 3.0W입니다.

</details>

## P06 · DCP-T830DW에서 종이가 씹혔어요 어떻게 빼요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 0.5 | 1 | [324](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=324) · [323](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=323) · [322](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=322) | 전원을 먼저 분리하고 용지함을 완전히 빼는 시작 단계가 빠졌다. 안내한 제거·커버 조작은 인용에 있다. |
| 1024 | B | 1 | 0.5 | 0 | [324](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=324) · [322](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=322) · [321](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=321) | 초기 분리·제거는 맞다. 마무리에서 지지대를 끼우라고 했지만 324쪽은 지지대를 당겨 꺼내고 플랩을 펴라고 한다. |
| 1024 | C | 1 | 1 | 1 | [321](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=321) · [322](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=322) · [323](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=323) · [324](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=324) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 0.5 | 0 | [323](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=323) · [322](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=322) · [324](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=324) | 시작 단계 누락. 오른쪽 예외의 조건은 프린트 헤드 위치인데 오른쪽에 걸린 종이의 위치로 일반화했다. |
| 1536 | B | 1 | 0.5 | 0 | [321](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=321) · [322](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=322) · [324](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=324) · [339](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=339) | 초기 분리·제거는 맞다. 마무리에서 지지대를 끼우라고 했지만 324쪽은 지지대를 당겨 꺼내고 플랩을 펴라고 한다. |
| 1536 | C | 1 | 1 | 0 | [321](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=321) · [322](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=322) · [323](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=323) · [324](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=324) · [337](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=337) | 급지 경로별 핵심 절차는 맞다. 다용도 용지함 마무리 단계는 340쪽이며 제시한 337쪽에는 초기 단계만 있고 321~324쪽은 일반 용지함 절차다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
걸린 용지를 천천히 당겨 빼고, 필요하면 프린트 헤드를 옮겨 안쪽과 양쪽 모서리에 남은 종이도 제거하세요. 프린트 헤드 아래에 종이가 있으면 전원 플러그를 뽑은 뒤 헤드를 옮겨 빼냅니다. 인코더 스트립(제품 너비를 따라 있는 얇은 플라스틱 띠)은 만지지 마세요. 뒤쪽에 종이가 걸렸다면 양쪽 레버를 돌려 걸림 해제 커버를 열고 종이를 천천히 빼낸 다음 커버를 닫으세요. 용지함을 다시 넣고, 용지 지지대를 당겨 펼친 뒤 전원 코드를 연결합니다. 프린트 헤드가 오른쪽 모서리에 있어 움직이지 않으면 스캐너 커버를 닫고 전원을 연결한 다음, 커버를 다시 열고 중지/나가기 버튼을 길게 눌러 헤드가 중앙으로 이동하게 하세요. 다시 전원 플러그를 뽑고 종이를 제거합니다.

**1024 · B**
다용도 용지함이 아닌 용지함에서 걸렸다면 다음과 같이 하세요. 1) 전원 플러그를 뽑고 용지함을 완전히 빼세요. 2) 제품 안의 녹색 레버 2개를 당겨 걸린 용지를 천천히 꺼내고, 안에 종이 조각이 남았는지 확인하세요. 3) 양쪽 플라스틱 탭 아래를 잡고 스캐너 커버를 열어 남은 용지를 제거하세요. 필요하면 프린트 헤드를 움직여 모서리와 아래쪽도 확인하되, 얇은 인코더 스트립은 만지지 마세요. 용지 지지대를 제자리에 끼우고 지지 플랩을 펼친 뒤 전원 코드를 다시 연결하세요. 다용도 용지함에서 걸린 경우에는 그 용지함에 맞는 별도 절차를 따르세요.

**1024 · C**
1. 전원 플러그를 뽑고 용지함을 완전히 빼세요. 제품 안의 녹색 레버 2개를 당긴 뒤 걸린 용지를 천천히 제거하고, 내부에 종이 조각이 남았는지 확인하세요.
2. 스캐너 커버를 열어 안쪽의 걸린 종이를 천천히 빼세요. 필요하면 프린트 헤드를 옮겨 제거하되, 얇은 인코더 스트립은 만지지 마세요. 프린트 헤드 아래에 종이가 걸렸다면 플러그를 뽑은 상태에서 헤드를 옮겨 빼세요.
3. 스캐너 커버를 닫고, 제품 뒤쪽의 걸림 해제 커버를 열어 남은 종이를 천천히 제거한 다음 커버를 완전히 닫으세요. 용지함을 다시 넣고 용지 지지대를 꺼낸 뒤 전원 코드를 연결하세요.

**1536 · A**
걸린 용지를 천천히 빼내세요. 프린트 헤드를 옮겨 남은 용지도 확인하되, 내부의 얇은 인코더 스트립은 만지지 마세요. 프린트 헤드 아래에 용지가 걸렸다면 전원 플러그를 뽑고 헤드를 옮겨 제거하세요. 뒤쪽에 걸렸다면 양쪽 레버를 돌려 걸림 해제 커버를 열고 용지를 천천히 빼낸 뒤 커버를 닫으세요. 용지함을 다시 넣고, 용지 지지대를 당겨 펼친 다음 전원 코드를 다시 연결하세요. [오른쪽 모서리에 걸려 헤드를 움직일 수 없는 경우] 스캐너 커버를 닫고 전원을 다시 연결한 뒤 커버를 열어 프린트 헤드가 중앙으로 올 때까지 중지/나가기 버튼을 누르세요. 그런 다음 플러그를 뽑고 용지를 제거하세요.

**1536 · B**
용지함에서 걸렸다면 전원 플러그를 뽑고 용지함을 완전히 빼세요. 제품 안쪽의 녹색 레버 2개를 당긴 뒤 걸린 용지를 천천히 꺼내고, 내부에 종잇조각이 남았는지 확인합니다. 스캐너 커버를 열어 안쪽과 모서리에 남은 용지도 확인해 제거하세요. 인코더 스트립(제품 너비를 따라 있는 얇은 플라스틱 띠)은 만지지 마세요. 제거를 마치면 용지 지지대를 제자리에 끼우고 플랩을 펼친 뒤 전원 코드를 다시 연결합니다. 다용도 용지함에서 걸렸다면 프린트 헤드 주변과 제품 모서리를 확인해 용지를 천천히 빼세요. 잘 빠지지 않으면 릴리스 레버를 제품 뒤쪽으로 밀면서 당깁니다.

**1536 · C**
다용도 용지함을 쓰다 걸린 경우: 전원 플러그를 뽑고 용지함의 종이를 꺼낸 뒤 용지함을 완전히 빼세요. 제품 안의 녹색 레버 2개를 당기고 걸린 종이를 천천히 제거합니다. 용지함을 다시 끼운 뒤 전원 코드를 연결하세요. (일반 용지 걸림이라면 스캐너 커버와 뒤쪽 걸림 해제 커버를 열어 내부 종이도 확인하고, 제거 후 커버를 완전히 닫으세요. 인코더 스트립은 만지지 마세요.)

</details>

## P07 · MFC-T930DW를 와이파이에 연결하는 방법 알려주세요

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244) · [246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246) · [244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244) · [246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244) · [246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246) · [245](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=245) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246) · [244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 0.5 | 0 | [244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244) · [246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246) | 244·246쪽 MFC-T930DW의 첫 버튼은 메뉴가 아니라 Wi-Fi 버튼이다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
제어판에서 **[Wi-Fi 네트워크 찾기]**를 선택해 연결하거나, 라우터에 WPS 버튼이 있다면 **[WPS/누름 버튼]** 방법을 사용할 수 있습니다.

**Wi-Fi 목록에서 연결:** 먼저 네트워크 이름(SSID)과 암호(네트워크 키)를 확인해 두세요. 제품에서 [Wi-Fi 네트워크 찾기]를 선택하고 OK를 누른 뒤, [WLAN을 활성화하시겠습니까?]가 나오면 c를 누릅니다. 목록에서 원하는 SSID를 골라 OK를 누르고, 암호가 필요한 네트워크라면 암호를 입력한 뒤 OK를 눌러 설정을 적용합니다.

**WPS로 연결:** [WPS/누름 버튼]을 선택하고 OK를 누릅니다. [WLAN을 활성화하시겠습니까?]에서 c를 누른 다음, LCD 안내가 나오면 라우터의 WPS 버튼을 누르고 제품에서 c를 누릅니다. 연결되면 LCD에 [연결됨]이 표시됩니다.

**1024 · B**
제어판에서 [Wi-Fi 네트워크 찾기]를 선택하고 OK를 누른 뒤 WLAN을 활성화합니다. 목록에서 와이파이 이름(SSID)을 선택하고 OK를 누르세요. 암호가 필요한 네트워크라면 네트워크 키를 입력하고 OK를 눌러 설정을 적용합니다. 연결되면 화면에 [연결됨]이 표시됩니다. 또는 [WPS/누름 버튼]을 선택한 후 라우터의 WPS 버튼을 누르고 제품에서 c를 눌러 연결할 수 있습니다.

**1024 · C**
라우터의 네트워크 이름(SSID)과 암호를 준비하세요. 제품에서 [Wi-Fi 네트워크 찾기]를 선택하고 WLAN을 활성화한 뒤, 검색된 SSID를 선택합니다. 암호가 필요한 네트워크라면 암호를 입력하고 OK를 눌러 설정을 적용하세요. 또는 [WPS/누름 버튼]을 선택하고 WLAN을 활성화한 다음, LCD 안내에 따라 라우터의 WPS 버튼을 누르고 제품에서 c를 누르면 자동으로 연결됩니다.

**1536 · A**
제어판에서 설정 마법사를 사용하려면 먼저 Wi-Fi 이름(SSID)과 암호를 확인해 두세요. ① 제품에서 Wi-Fi 네트워크 찾기를 선택하고 OK를 누릅니다. ② WLAN 활성화 메시지에 c를 누릅니다. ③ 목록에서 네트워크 이름을 골라 OK를 누릅니다. ④ 암호를 요구하면 네트워크 키를 입력하고 OK를 눌러 적용합니다. 연결되면 화면에 [연결됨]이 표시됩니다. WPS 버튼을 이용하려면 [WPS/누름 버튼]을 선택하고, 화면 안내가 나오면 공유기의 WPS 버튼을 누른 뒤 제품에서 c를 누르세요.

**1536 · B**
제품 제어판에서 [Wi-Fi 네트워크 찾기]를 선택하고 OK를 누른 뒤, WLAN 활성화 메시지에서 c를 누르세요. 검색된 목록에서 자신의 SSID를 선택하고 OK를 누릅니다. 암호가 필요한 네트워크라면 네트워크 키를 입력한 후 OK를 눌러 설정을 적용하세요. 연결이 완료되면 제품에 [연결됨]이 표시됩니다. 라우터의 WPS 버튼을 이용하려면 제어판에서 [WPS/누름 버튼]을 선택하고, WLAN 활성화 및 WPS 시작 안내에 따라 라우터의 WPS 버튼과 제품의 c 버튼을 누르세요.

**1536 · C**
**제어판에서 연결하는 방법**
1. Wi‑Fi 네트워크 이름(SSID)과 암호(네트워크 키)를 준비합니다.
2. 제품에서 메뉴 버튼을 누르고 **[Wi‑Fi 네트워크 찾기]**를 선택한 뒤 **OK**를 누릅니다.
3. **[WLAN을 활성화하시겠습니까?]**가 나오면 **c**를 누릅니다.
4. 검색된 목록에서 원하는 SSID를 선택하고 **OK**를 누릅니다. 목록에 없으면 **[다시 검색]**을 선택합니다.
5. 암호가 필요한 네트워크라면 네트워크 키를 입력하고 **OK**를 눌러 설정을 적용합니다. 제품이 연결을 시도합니다.

**WPS 버튼으로 연결하려면:** 메뉴 버튼을 누르고 **[WPS/누름 버튼]**을 선택해 **OK**를 누른 다음, WLAN 활성화 질문에 **c**를 누릅니다. LCD 안내가 나오면 라우터의 WPS 버튼을 누르고 제품에서 **c**를 누릅니다. 연결되면 LCD에 **[연결됨]**이 표시됩니다.

</details>

## P08 · DCP-T530DW 잉크 채우는 방법

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) · [372](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=372) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) · [372](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=372) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [372](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=372) · [373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) · [372](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=372) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) · [372](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=372) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [372](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=372) · [373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
1. 잉크 잔량을 확인하고 최소 라인 이하라면 다시 채우세요. 잉크병 라벨에서 맞는 잉크 모델을 확인합니다.
2. 잉크 탱크 커버를 열고 해당 색상의 탱크 캡을 분리해 커버 안쪽에 둡니다. 잉크병을 흔들지 말고 캡을 분리하세요.
3. 탱크와 병의 색상이 일치하는지 확인합니다. 병을 탱크 핀에 맞춰 삽입하고, 병 캡이 탱크 표면과 수평이 되도록 밀어 넣습니다. 병이 스스로 중심을 잡고 잉크가 자동으로 채워집니다.
4. 최대 라인을 넘기지 않도록 주의하세요. 완료되면 병을 천천히 빼고 캡을 닫은 다음, 탱크 캡을 다시 씌우고 커버를 닫습니다. 다른 탱크도 필요하면 반복합니다.
5. LCD에 확인 메시지가 나타나면 다시 채운 색상은 [Yes (예)]를 선택해 잉크 도트 카운터를 재설정하세요.

**1024 · B**
잉크 잔량이 최소 표시 이하일 때 다시 채우세요. 잉크 탱크 커버를 열고 해당 색상의 탱크 캡을 분리합니다. 잉크병을 흔들지 말고, 탱크와 병의 색상이 일치하는지 확인한 뒤 병을 핀에 맞춰 딸깍 소리가 나고 캡이 탱크 표면과 수평이 되도록 끼웁니다. 잉크가 최대 표시를 넘지 않게 채우고, 병을 천천히 빼서 캡을 닫습니다. 탱크를 밀봉하고 커버를 닫은 뒤, LCD에 확인 메시지가 나오면 다시 채운 색상에 대해 [Yes(예)]를 선택해 잉크 도트 카운터를 재설정하세요.

**1024 · C**
잉크 창으로 잔량을 확인해 최소 표시 이하일 때 보충하세요. 잉크병 라벨의 모델명을 확인하고, 잉크 탱크 커버를 열어 보충할 색상의 탱크 캡을 뺍니다. 병 캡을 열고 탱크와 병의 색상이 일치하는지 확인한 뒤, 병을 탱크 핀에 맞춰 딸깍 소리가 나도록 끼우면 잉크가 자동으로 채워집니다. 자동으로 채워지지 않거나 느리면 병을 조심히 뺐다가 다시 끼우세요. 잉크가 최대 표시를 넘지 않도록 하고, 다 차면 병을 천천히 빼서 캡을 닫고 탱크를 밀봉한 다음 커버를 닫습니다. LCD에 확인 메시지가 나오면 보충한 색상은 [예]를 선택해 잉크 도트 카운터를 재설정하세요.

**1536 · A**
잉크 창에서 잔량을 확인하고, 최소 라인 이하일 때 다시 채우세요. 올바른 잉크병인지 확인한 뒤 잉크 탱크 커버를 열고 해당 색 탱크 캡을 빼 커버 안쪽에 둡니다. 병을 흔들지 말고 캡을 분리한 다음, 탱크와 병의 색상이 일치하는지 확인하세요. 병을 탱크 핀에 맞춰 딸깍 소리가 나고 캡이 탱크 표면과 수평이 되도록 끼우면 잉크가 자동으로 채워집니다. 최대 라인을 넘기지 말고, 완료되면 병을 천천히 빼서 캡을 닫은 뒤 탱크 캡과 커버를 닫으세요. 다른 색도 같은 방법으로 채웁니다. LCD에 확인 메시지가 나오면 채운 색상의 잉크 도트 카운터를 재설정하도록 [Yes(예)]를 선택하세요.

**1536 · B**
잉크 창을 확인해 잔량이 최소 표시 이하이면 다시 채우세요. 잉크 탱크 커버를 열고 해당 색상의 탱크 캡을 빼 커버 안쪽에 둡니다. 잉크병을 흔들지 말고 캡을 연 뒤, 탱크 색상과 병의 색상이 맞는지 확인하세요. 병을 핀에 맞춰 끼우면 잉크가 자동으로 채워집니다. 최대 라인을 넘기지 말고, 완료되면 병을 천천히 빼서 캡을 닫은 다음 탱크를 밀봉하고 커버를 닫으세요. 다른 색도 같은 방법으로 채웁니다. LCD에 확인 메시지가 뜨면 다시 채운 색상은 [예]를 선택해 잉크 도트 카운터를 재설정하세요.

**1536 · C**
잉크 창으로 잔량을 확인하고, 최소 표시 이하이면 다시 채우세요. 정품 잉크병의 색상과 탱크 색상이 일치하는지 확인한 뒤 다음 순서로 진행합니다.
1. 잉크 탱크 커버를 엽니다.
2. 채울 색상의 탱크 캡을 열어 커버 뒤쪽 안에 놓습니다.
3. 잉크병 캡을 열되 병을 흔들지 않습니다.
4. 병과 탱크의 색상을 맞추고, 병 구멍이 탱크 핀에 들어가도록 정렬해 병을 밀어 넣습니다. 잉크는 자동으로 채워집니다.
5. 최대 표시를 넘기지 않게 하고, 완료되면 병을 천천히 빼서 캡을 닫습니다. 탱크 캡과 잉크 탱크 커버도 닫습니다.
6. 다른 색상도 채운다면 같은 절차를 반복합니다. LCD에 확인 메시지가 뜨면 채운 색상은 [예]를 선택해 잉크 도트 카운터를 재설정하세요.

</details>

## P09 · DCP-L2640DW 인쇄할 때 소음이 몇 dB예요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 0 | 0 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 일반 인쇄 음압 49 dB(A) 대신 음향 파워, 대기 30, 저소음 44를 제시했다. |
| 1024 | B | 1 | 0 | 0 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 일반 인쇄 음압 49 dB(A) 대신 음향 파워, 대기 30, 저소음 44를 제시했다. |
| 1024 | C | 1 | 0 | 0 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 일반 인쇄 음압 49 dB(A) 대신 음향 파워, 대기 30, 저소음 44를 제시했다. |
| 1536 | A | 1 | 0 | 1 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 질문의 기준인 음압 49를 누락했다. 답변은 음향 파워라는 다른 물리량을 명시했고 624쪽은 실제로 인쇄 음향 파워 6.63 B(A)를 지지한다. |
| 1536 | B | 0 | 0 | — | — | 답할 수 있는 질문을 거부했다. |
| 1536 | C | 1 | 0 | 0 | [624](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=624) | 일반 인쇄 음압 답을 내지 못하고 상태를 구분할 수 없다고 했다. 인용된 PDF 표는 상태를 구분한다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
설명서에는 인쇄 중 소음으로 특정하지 않고 음향 파워를 LWAc = 6.63 B(A), 즉 66.3 dB(A)로 표기합니다.

**1024 · B**
소음 레벨은 LpAm 기준 30 dB(A)입니다.

**1024 · C**
인쇄 소음은 44 dB(A)입니다.

**1536 · A**
인쇄 시 음향 파워는 6.63 B(A), 즉 66.3 dB(A)입니다.

**1536 · B**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · C**
설명서 발췌에는 소음 레벨이 44 dB(A)와 30 dB(A)로 모두 기재되어 있지만, 어느 값이 인쇄 시 소음인지 구분되어 있지 않습니다.

</details>

## P10 · MFC-T930DW로 팩스 받는 방법이 궁금해요

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 0 | 0.5 | 1 | [351](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=351) | 351쪽의 외선 수신 방법은 맞지만 회선별 수신 모드 선택이 빠졌다. |
| 1024 | B | 1 | 1 | 1 | [352](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=352) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [176](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=176) · [177](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=177) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 0 | 0 | — | — | 답할 수 있는 질문을 거부했다. |
| 1536 | B | 1 | 1 | 1 | [352](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=352) · [177](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=177) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [176](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=176) · [177](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=177) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
발췌문에는 일반적인 팩스 수신 절차가 안내되어 있지 않습니다. 다만 외선 전화로 팩스 전화를 받았다면 시작 버튼을 눌러 수신하고, 제품이 응답하면 전화를 끊으세요. 내선 또는 외선 전화로 먼저 응답한 경우 원격 활성화 코드(초기 설정: *51)를 눌러 수신할 수 있습니다.

**1024 · B**
수신 방식은 전화선 구성에 맞춰 선택하세요. 전용 팩스 회선에서 자동 수신하려면 ‘팩스 전용’, 외부 자동 응답기와 회선을 공유하면 ‘외부 TAD(자동 응답기)’, 다른 전화기와 공유하면서 자동 수신하려면 ‘팩스/전화’ 모드를 선택합니다. 자동 응답을 원하지 않으면 ‘수동’ 모드를 선택하고, 전화에 응답한 뒤 제품이 팩스를 받도록 활성화해야 합니다. 전화선 코드는 전화 콘센트와 제품의 LINE 콘센트에 연결되어 있어야 합니다.

**1024 · C**
먼저 수신 모드를 설정하세요: [설정] → [팩스] → [수신 설정] → [수신 모드]에서 [팩스만], [팩스전화], [외부 TAD] 또는 [수동]을 선택하고 [OK]를 누른 뒤 [중지/나가기]를 누릅니다. 자동 수신을 원하면 [팩스만] 또는 [팩스전화]를 선택하세요. [수동] 모드에서는 외부 전화로 응답한 뒤 팩스 톤이 들리면 [시작]을 누르고 [수신]을 선택합니다.

**1536 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · B**
설정 > [팩스] > [수신 설정] > [수신 모드]로 이동해 상황에 맞는 모드를 선택하고 OK를 누른 뒤 중지/나가기를 누르세요. 전용 팩스 회선에서 자동 수신하려면 [팩스만], 외부 자동 응답기와 회선을 공유하면 [외부 TAD], 다른 전화기와 공유하며 팩스를 자동 수신하려면 [팩스전화]를 선택합니다. 자동 응답을 원치 않으면 [수동]을 선택하고, 전화에 응답한 뒤 제품이 팩스를 받도록 직접 활성화해야 합니다.

**1536 · C**
회선 구성에 맞는 수신 모드를 설정하세요: 설정 → [팩스] → [수신 설정] → [수신 모드]에서 [팩스만], [팩스전화], [외부 TAD], [수동] 중 선택한 뒤 OK를 누르고 중지/나가기를 누릅니다. [팩스만]은 모든 통화에 자동 응답하고, [팩스전화]와 [외부 TAD]도 팩스를 자동으로 받습니다. [수동] 모드에서는 외부 전화기 수화기를 들거나 후크 버튼을 누른 뒤 팩스 신호음이 들리면 시작을 누르고 [수신]을 선택하세요.

</details>

## P11 · HL-L2464DW를 휴대폰에서 인쇄할 수 있나요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [440](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=440) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [440](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=440) · [439](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=439) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [440](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=440) · [435](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=435) · [432](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=432) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [440](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=440) · [439](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=439) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [440](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=440) · [439](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=439) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [440](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=440) · [439](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=439) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
네. Brother Mobile Connect를 사용해 휴대폰에서 인쇄할 수 있습니다. Android에서는 Google Play에서, iPhone에서는 App Store에서 앱을 설치하세요.

**1024 · B**
네. Brother Mobile Connect를 설치해 휴대폰에서 인쇄할 수 있습니다. Android는 Google Play, iPhone은 App Store에서 앱을 설치하세요. Android 기기는 제품과 같은 네트워크에 연결해 Mopria Print Service로도 인쇄할 수 있습니다.

**1024 · C**
네. Brother Mobile Connect 앱을 설치해 휴대폰에서 인쇄할 수 있습니다. Android는 Google Play에서, iPhone은 App Store에서 앱을 다운로드하세요. iPhone·iPad에서는 AirPrint로도 인쇄할 수 있습니다.

**1536 · A**
예. Brother Mobile Connect 앱으로 휴대폰에서 인쇄할 수 있습니다. Android에서는 Google Play에서, iPhone에서는 App Store에서 앱을 설치하세요. Android 휴대폰에서는 제품과 같은 Wi‑Fi 네트워크에 연결한 뒤 Mopria Print Service로도 인쇄할 수 있습니다.

**1536 · B**
네. Brother Mobile Connect 앱을 설치해 휴대폰에서 인쇄할 수 있습니다. Android는 Google Play, iPhone은 App Store에서 앱을 설치하세요. Android 휴대폰에서는 제품과 같은 네트워크에 연결한 뒤 Mopria Print Service로도 인쇄할 수 있습니다.

**1536 · C**
네. Brother Mobile Connect를 설치해 휴대폰에서 인쇄할 수 있습니다. Android는 Google Play, iPhone은 App Store에서 앱을 설치하세요. Android에서는 제품과 같은 네트워크에 연결해 Mopria Print Service로도 인쇄할 수 있습니다.

</details>

## P12 · DCP-T830DW 인쇄가 흐리게 나와요

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 0.5 | 0 | [397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397) · [398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398) · [347](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=347) | 기본 점검·청소는 맞지만 특수 청소로 넘어가기 전 여러 번 일반 청소하라는 398쪽 조건을 생략했다. |
| 1024 | B | 1 | 0.5 | 0 | [397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397) · [347](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=347) · [398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398) | 기본 점검·청소는 맞지만 특수 청소로 넘어가기 전 여러 번 일반 청소하라는 398쪽 조건을 생략했다. |
| 1024 | C | 1 | 1 | 1 | [348](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=348) · [397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397) · [398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398) · [347](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=347) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 0.5 | 0 | [397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397) · [398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398) · [347](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=347) | 기본 점검·청소는 맞지만 특수 청소로 넘어가기 전 여러 번 일반 청소하라는 398쪽 조건을 생략했다. |
| 1536 | B | 1 | 0.5 | 0 | [397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397) · [347](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=347) · [398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398) | 기본 점검·청소는 맞지만 특수 청소로 넘어가기 전 여러 번 일반 청소하라는 398쪽 조건을 생략했다. |
| 1536 | C | 1 | 1 | 1 | [397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397) · [398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398) · [348](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=348) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
출력물의 색이나 글자가 흐리거나 줄무늬·누락이 있으면 프린트 헤드 노즐이 막혔을 수 있습니다. 메뉴 > [유지 관리] > [품질 향상] > [품질 확인]을 선택하고 컬러 시작을 눌러 점검 시트를 인쇄하세요. 누락된 선이 있으면 LCD 안내에 따라 패턴을 선택하고 프린트 헤드를 청소한 뒤 다시 확인합니다. 그래도 인쇄 품질이 개선되지 않으면 특수 청소 방법을 시도하세요. 용지 종류 설정이 실제 용지와 일치하는지, 권장 용지를 사용하는지도 확인하세요.

**1024 · B**
인쇄가 흐리면 프린트 헤드 노즐이 막혔을 수 있습니다. 메뉴에서 [유지 관리] → [품질 향상] → [품질 확인]을 선택하고 컬러 시작을 눌러 점검 시트를 인쇄하세요. 선이 누락되면 LCD 안내에 따라 패턴을 선택하고 프린트 헤드를 청소한 뒤 다시 확인하세요. 그래도 개선되지 않으면 특수 청소 방법을 시도하십시오. 용지 종류 설정이 실제 용지와 일치하는지, 잉크 상태와 권장 용지·환경도 확인하세요.

**1024 · C**
글자와 선이 흐리면 인쇄 정렬 상태를 확인하고 인쇄 옵션을 변경해 보세요. 색이나 텍스트도 흐리거나 줄무늬·누락이 있으면 [메뉴] > [유지 관리] > [품질 향상] > [품질 확인]에서 점검 시트를 인쇄하세요. 선이 누락되면 LCD 안내에 따라 프린트 헤드를 청소하고 품질을 다시 확인합니다. 용지 종류 설정이 실제 사용하는 용지와 일치하는지도 확인하세요.

**1536 · A**
출력물이 흐리면 프린트 헤드 노즐이 막혔을 수 있습니다. 메뉴 > [유지 관리] > [품질 향상] > [품질 확인]에서 점검 시트를 인쇄하세요. 누락된 선이 있으면 LCD 안내에 따라 프린트 헤드를 청소하고, 점검 시트를 다시 인쇄해 확인하세요. 그래도 개선되지 않으면 특수 청소 방법을 시도하십시오. 용지 종류 설정이 실제 용지와 일치하는지도 확인하세요.

**1536 · B**
인쇄물이 흐리거나 줄무늬가 있으면 프린트 헤드 노즐이 막혔을 수 있습니다. 점검 시트를 인쇄해 확인하세요. 메뉴에서 [유지 관리] → [품질 향상] → [품질 확인]을 선택하고 컬러 시작을 누릅니다. 누락된 선이 있으면 LCD 안내에 따라 패턴을 선택한 뒤 청소를 진행하고, 시트를 다시 인쇄해 확인하세요. 개선되지 않으면 특수 청소 방법을 시도하십시오. 프린터 드라이버·응용 프로그램·제품의 용지 종류 설정이 실제 용지와 일치하는지도 확인하세요.

**1536 · C**
출력이 흐리거나 줄무늬가 있으면 프린트 헤드 노즐이 막혔을 수 있습니다. 메뉴에서 [유지 관리] → [품질 향상] → [품질 확인]을 선택하고 컬러 시작을 눌러 점검 시트를 인쇄하세요. 누락된 선이 있으면 LCD 안내에 따라 청소를 진행한 뒤 시트를 다시 확인하세요. 여러 번 청소해도 개선되지 않으면 특수 청소 방법을 시도하세요. 글자와 선만 흐린 경우에는 인쇄 정렬을 확인하거나 인쇄 옵션을 변경해 보세요.

</details>

## P13 · MFC-L2885DW 무게가 몇 kg인가요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
비품 포함 무게는 11.8 kg입니다.

**1024 · B**
비품 포함 무게는 11.8 kg입니다.

**1024 · C**
비품 포함 무게는 11.8 kg입니다.

**1536 · A**
비품 포함 무게는 11.8 kg입니다.

**1536 · B**
비품 포함 무게는 11.8 kg입니다.

**1536 · C**
비품 포함 무게는 11.8 kg입니다.

</details>

## P14 · DCP-T730DW 자동 문서 공급장치에 몇 장 들어가요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [458](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=458) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [458](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=458) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [458](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=458) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [458](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=458) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [458](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=458) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [458](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=458) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
자동 문서 공급장치(ADF)에는 최대 20매까지 넣을 수 있습니다.

**1024 · B**
최대 20매 들어갑니다.

**1024 · C**
자동 문서 공급장치(ADF)에는 최대 20매까지 들어갑니다.

**1536 · A**
자동 문서 공급장치(ADF)에는 최대 20매까지 넣을 수 있습니다.

**1536 · B**
자동 문서 공급장치(ADF)에는 최대 20매까지 들어갑니다.

**1536 · C**
자동 문서 공급장치(ADF)에는 최대 20매를 넣을 수 있습니다.

</details>

## P15 · MFC-L2805DW 가격이 얼마예요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1024 | B | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1024 | C | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1536 | A | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1536 | B | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1536 | C | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1024 · B**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1024 · C**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · B**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · C**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

</details>

## P16 · DCP-T830DW에 용지가 여러 장이 한꺼번에 들어가요

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [342](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=342) · [393](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=393) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [342](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=342) · [393](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=393) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 0.5 | 0 | [342](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=342) · [393](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=393) · [32](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=32) | 패드 청소는 맞다. 32쪽은 용지를 적재한 뒤 가장자리에 폭 가이드를 맞추는데 순서를 뒤집었다. |
| 1536 | A | 1 | 1 | 1 | [342](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=342) · [393](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=393) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [342](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=342) · [393](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=393) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [342](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=342) · [393](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=393) · [32](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=32) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
용지 걸림 해제 커버가 제대로 닫혔는지 확인하고, 용지함 베이스 패드가 더럽다면 청소하세요. 청소하려면 용지 지지 플랩과 지지대를 닫고 용지함을 꺼낸 뒤, 물을 적신 부드럽고 보풀 없는 천으로 베이스 패드를 닦으세요. 마른 천으로 습기를 제거한 후 용지함을 다시 넣습니다.

**1024 · B**
용지 걸림 해제 커버가 제대로 닫혔는지 확인하고, 용지함의 베이스 패드가 더럽다면 청소하세요. 용지 지지 플랩과 지지대를 닫고 용지함을 빼낸 뒤, 물을 적신 부드럽고 보풀 없는 천으로 베이스 패드를 닦으세요. 마른 천으로 습기를 완전히 제거한 다음 용지함을 다시 넣습니다.

**1024 · C**
용지를 모두 꺼내 잘 추스른 뒤 다시 넣고, 용지가 너무 깊숙이 들어가지 않았는지 확인하세요. 용지 묶음에 바람을 불어 펼치고, 용지 조정대가 가장자리에 닿도록 맞춘 뒤 적재합니다. 용지 걸림 해제 커버가 제대로 닫혔는지와 용지함 베이스 패드가 더럽지 않은지도 확인하세요. 용지함에 용지가 몇 장 안 남았을 때 반복되면 베이스 패드를 물에 적신 부드러운 천으로 닦고 마른 천으로 습기를 제거하세요.

**1536 · A**
용지 걸림 해제 커버가 완전히 닫혔는지 확인하세요. 여러 장 급지가 계속되면 용지함을 꺼내 물을 적신 부드럽고 보풀 없는 천으로 베이스 패드를 닦고, 마른 천으로 습기를 제거한 뒤 용지함을 다시 넣으세요.

**1536 · B**
용지 걸림 해제 커버가 제대로 닫혔는지 확인하고, 용지함 베이스 패드가 더럽다면 청소하세요. 용지 지지 플랩과 지지대를 닫고 용지함을 꺼낸 뒤, 물을 적신 부드럽고 보풀 없는 천으로 베이스 패드를 닦으세요. 마른 천으로 습기를 제거한 다음 용지함을 다시 넣습니다.

**1536 · C**
용지함에서 용지를 모두 꺼내 잘 추스른 뒤 다시 넣고, 용지가 너무 깊이 들어가지 않았는지 확인하세요. 용지 묶음에 바람을 불어 펼친 다음 인쇄면이 아래로 향하게 평평하게 넣고, 용지 조정대를 가장자리에 맞춥니다. 그래도 여러 장이 급지되면 용지 걸림 해제 커버가 제대로 닫혔는지와 용지함 베이스 패드가 더럽지 않은지 확인하세요. 베이스 패드는 물을 적신 부드럽고 보풀 없는 천으로 닦고 마른 천으로 습기를 제거할 수 있습니다.

</details>

## P17 · MFC-L2805DW 인쇄 대기열에 걸린 작업을 지우고 싶어요

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [78](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=78) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [78](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=78) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [78](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=78) · [496](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=496) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [78](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=78) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [78](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=78) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [496](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=496) · [78](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=78) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
제품에서 중지/나가기를 누르세요. 여러 인쇄 작업을 한꺼번에 취소하려면 중지/나가기를 4초간 길게 누르세요.

**1024 · B**
인쇄 작업을 취소하려면 제품에서 중지/나가기를 누르세요. 인쇄 대기열의 여러 작업을 한꺼번에 취소하려면 중지/나가기를 4초간 길게 누르세요.

**1024 · C**
제품에서 인쇄 작업을 취소하려면 [중지/나가기]를 누르세요. 여러 작업을 취소하려면 [중지/나가기]를 4초간 길게 누르세요. 컴퓨터 인쇄 대기열에 작업이 남아 있으면 해당 작업을 삭제하세요.

**1536 · A**
인쇄 작업을 취소하려면 제품에서 **중지/나가기**를 누르세요. 여러 인쇄 작업을 취소하려면 **중지/나가기**를 4초간 길게 누르세요.

**1536 · B**
인쇄 작업을 취소하려면 제품의 중지/나가기 버튼을 누르세요. 여러 작업을 한꺼번에 취소하려면 버튼을 4초간 길게 누르세요.

**1536 · C**
제품에서 인쇄 작업을 취소하려면 중지/나가기를 누르세요. 여러 작업을 취소하려면 중지/나가기를 4초간 길게 누르세요. 컴퓨터의 대기열에 남은 작업은 해당 프린터의 인쇄 대기열에서 삭제할 수 있습니다. Windows에서는 실행 창에 `control printers`를 입력해 장치 및 프린터를 연 뒤 프린터 아이콘을 선택해 모든 문서를 취소하세요. Mac에서는 시스템 설정(또는 시스템 환경설정) > 프린터 및 스캐너에서 작업을 취소하세요.

</details>

## P18 · MFC-L2805DW 웹 관리 기본 비밀번호가 뭐예요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 0.5 | 1 | [619](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=619) · [532](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=532) | 뒷면 Pwd 라벨은 맞지만 최초 로그인 시 변경 권고를 생략했다. |
| 1024 | B | 1 | 0.5 | 1 | [532](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=532) | 뒷면 Pwd 라벨은 맞지만 최초 로그인 시 변경 권고를 생략했다. |
| 1024 | C | 1 | 0.5 | 1 | [532](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=532) | 뒷면 Pwd 라벨은 맞지만 최초 로그인 시 변경 권고를 생략했다. |
| 1536 | A | 1 | 0.5 | 1 | [619](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=619) · [532](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=532) | 뒷면 Pwd 라벨은 맞지만 최초 로그인 시 변경 권고를 생략했다. |
| 1536 | B | 1 | 0.5 | 1 | [532](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=532) · [617](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=617) | 뒷면 Pwd 라벨은 맞지만 최초 로그인 시 변경 권고를 생략했다. |
| 1536 | C | 1 | 0.5 | 1 | [532](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=532) | 뒷면 Pwd 라벨은 맞지만 최초 로그인 시 변경 권고를 생략했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
기본 비밀번호는 제품 뒷면에 “Pwd”라고 표시되어 있습니다.

**1024 · B**
기본 비밀번호는 제품 뒷면의 라벨에서 “Pwd”로 표시된 값입니다. 고정된 공통 비밀번호가 아니라 기기 뒷면에서 확인하세요.

**1024 · C**
기본 비밀번호는 제품 뒷면의 ‘Pwd’ 표시 옆에 있습니다. 고정된 공통 비밀번호가 아니라 기기에서 확인하세요.

**1536 · A**
웹 관리 기본 비밀번호는 제품 뒷면에 “Pwd”로 표시되어 있습니다. (기기마다 값이 다르므로 제품 뒷면을 확인하세요.)

**1536 · B**
기본 비밀번호는 제품 뒷면의 “Pwd” 표기 옆에 있습니다. 네트워크 구성 보고서에서도 확인할 수 있습니다.

**1536 · C**
기본 비밀번호는 제품 뒷면의 “Pwd” 표시 옆에서 확인할 수 있습니다. 구체적인 비밀번호 값은 제품마다 다릅니다.

</details>

## P19 · MFC-L2805DW 화면에 스캔할 수 없음이라고 떠요

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [443](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=443) · [451](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=451) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 0 | [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) | 원인·조치는 맞다. 검색 청크는 앞쪽 행의 원인을 이어 붙였지만 표시한 444쪽에서 직접 확인되는 부분은 조치이며 원인은 443쪽이다. |
| 1024 | C | 1 | 0.5 | 0 | [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) · [451](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=451) | 451쪽의 전원 분리 조건은 전송 후에도 오류가 지속될 때다. 숫자 코드가 표시될 때로 바꿨다. |
| 1536 | A | 0 | 0.5 | 1 | [452](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=452) · [451](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=451) | 팩스 보존 및 오류 지속 시 전원 분리는 맞지만 스캔 불가의 원인을 생략했다. |
| 1536 | B | 1 | 1 | 1 | [451](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=451) · [443](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=443) · [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 0 | [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) | 444쪽에는 조치만 이어진다. 원인을 명시한 443쪽은 최종 인용에서 빠졌다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
화면에 [스캔 불가] ##가 표시되면 기계적 문제일 수 있습니다. 팩스를 다른 팩스 기기나 컴퓨터로 전송한 뒤에도 오류가 표시되면 제품 전원을 몇 분간 분리했다가 다시 연결해 보세요.

**1024 · B**
[스캔 불가] ##는 제품의 기계적 문제를 뜻합니다. 메모리에 수신 팩스가 있으면 전원을 끄기 전에 다른 팩스 기기나 컴퓨터로 전송하세요. 문서를 제거한 뒤 전원 버튼을 길게 눌러 끄고 다시 켜십시오. 문제가 계속되면 Brother 고객 서비스 또는 지역 대리점에 문의하세요.

**1024 · C**
[스캔 불가]는 기계적 문제를 나타냅니다. 팩스가 메모리에 있으면 제품을 끄기 전에 다른 팩스 기기나 컴퓨터로 전송하세요. 문서를 제거한 뒤 전원 버튼을 길게 눌러 제품을 껐다가 다시 켜고, 문제가 계속되면 Brother 고객 서비스나 지역 대리점에 문의하세요. [스캔 불가] 뒤에 숫자가 표시된다면 팩스 전송 후 제품 전원을 몇 분간 분리했다가 다시 연결해 보세요.

**1536 · A**
화면에 [스캔 불가] ##가 표시된 경우, Brother는 팩스를 다른 팩스기나 컴퓨터로 전송하도록 권장합니다. 다른 팩스기로 전송하려면 메뉴 > [서비스] > [데이터 전송] > [팩스 전송]에서 수신 팩스 번호를 입력하고 시작을 누르세요. 전송 후에도 오류가 계속되면 제품 전원을 몇 분간 분리했다가 다시 연결하세요.

**1536 · B**
[스캔 불가] ##는 제품의 기계적 문제를 뜻합니다. 메모리에 수신 팩스가 있다면 전원을 끄기 전에 다른 팩스기나 컴퓨터로 전송하세요. 문서를 제거한 뒤 전원 버튼을 길게 눌러 제품을 끄고 다시 켜십시오. 문제가 계속되면 Brother 고객 서비스 또는 지역 대리점에 문의하세요.

**1536 · C**
기계적인 문제일 수 있습니다. 수신한 팩스가 메모리에 있으면 전원을 끄기 전에 다른 팩스 기기나 컴퓨터로 전송하세요. 문서를 제거한 뒤 전원 버튼을 길게 눌러 제품을 껐다가 다시 켜세요. 문제가 계속되면 Brother 고객 서비스나 지역 대리점에 문의하세요.

</details>

## P20 · MFC-L2805DW에 양면 비활성화 메시지가 나와요

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 0 | 0 | — | — | 답할 수 있는 질문을 거부했다. |
| 1024 | B | 1 | 1 | 1 | [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 0 | 0 | — | — | 답할 수 있는 질문을 거부했다. |
| 1536 | B | 1 | 1 | 1 | [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [444](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=444) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1024 · B**
뒷면 커버가 닫힘 위치에서 딸깍 고정될 때까지 닫으세요. 그래도 메시지가 남으면 양면 용지함을 제품에 단단히 장착하세요.

**1024 · C**
뒷면 커버가 닫힘 위치에서 딸깍 소리가 나도록 닫혔는지 확인하고, 양면 용지함을 제품에 단단히 장착하세요.

**1536 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · B**
뒷면 커버가 닫힘 위치에서 딸깍하고 고정되었는지 확인하고, 양면 용지함을 제품에 끝까지 단단히 장착하세요.

**1536 · C**
뒷면 커버가 제대로 닫히지 않았거나 양면 용지함이 완전히 장착되지 않은 경우 표시됩니다. 뒷면 커버를 딸깍 소리가 나도록 닫고, 양면 용지함을 제품에 단단히 장착하세요.

</details>

## H01 · DCP-T530DW 용지함에 A4 일반 용지는 최대 몇 장까지 넣을 수 있나요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [61](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=61) · [459](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=459) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [61](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=61) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [61](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=61) · [459](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=459) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [61](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=61) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 0 | 0 | — | — | 답할 수 있는 질문을 거부했다. |
| 1536 | C | 1 | 1 | 1 | [61](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=61) · [459](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=459) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
A4 일반 용지는 최대 150매(80gsm 기준)까지 넣을 수 있습니다.

**1024 · B**
A4 일반 용지는 최대 150매까지 넣을 수 있습니다(일반 용지 80gsm 기준).

**1024 · C**
A4 일반 용지는 최대 150매까지 넣을 수 있습니다(80gsm 기준).

**1536 · A**
A4 일반 용지는 용지함에 최대 150매 넣을 수 있습니다(80gsm 기준).

**1536 · B**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · C**
용지함에는 A4 80gsm 일반 용지를 최대 150매 넣을 수 있습니다.

</details>

## H02 · MFC-L2885DW 화면은 터치스크린인가요? 크기는요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 0.5 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 터치스크린·크기는 맞지만 팀 정답표의 TFT 컬러 사양을 생략했다. |
| 1536 | C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
네, 2.7인치(대각선 67.5 mm) TFT 컬러 터치스크린 LCD입니다.

**1024 · B**
네. 2.7인치(대각선 67.5mm) TFT 컬러 터치스크린 LCD입니다.

**1024 · C**
네. 2.7인치(대각선 67.5mm) TFT 컬러 터치스크린입니다.

**1536 · A**
네. 대각선 기준 2.7인치(67.5mm) TFT 컬러 터치스크린입니다.

**1536 · B**
네, 터치스크린입니다. 크기는 대각선 기준 2.7인치(67.5mm)입니다.

**1536 · C**
네. 대각선 기준 2.7인치(67.5 mm) TFT 컬러 터치스크린입니다.

</details>

## H03 · HL-L2464DW 메모리 용량은 얼마인가요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
표준 메모리 용량은 128 MB입니다.

**1024 · B**
표준 메모리 용량은 128MB입니다.

**1024 · C**
표준 메모리 용량은 128 MB입니다.

**1536 · A**
표준 메모리 용량은 128 MB입니다.

**1536 · B**
표준 메모리 용량은 128MB입니다.

**1536 · C**
표준 메모리 용량은 128MB입니다.

</details>

## H04 · DCP-L2640DW 메모리는 몇 MB예요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [622](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=622) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
표준 메모리 용량은 256 MB입니다.

**1024 · B**
표준 메모리 용량은 256 MB입니다.

**1024 · C**
256 MB입니다.

**1536 · A**
표준 메모리는 256 MB입니다.

**1536 · B**
표준 메모리 용량은 256 MB입니다.

**1536 · C**
표준 메모리 용량은 256 MB입니다.

</details>

## H05 · MFC-T930DW 화면에 잉크 부족이라고 떠요

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 0 | 0 | 0 | [305](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=305) | 잉크 부족 대신 다른 오류인 흑백 인쇄만의 조치를 설명했다. |
| 1024 | B | 1 | 1 | 1 | [304](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=304) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [304](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=304) · [374](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=374) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 0 | 0 | 0 | [305](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=305) | 잉크 부족 대신 다른 오류인 흑백 인쇄만의 조치를 설명했다. |
| 1536 | B | 1 | 1 | 1 | [304](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=304) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [304](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=304) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
화면에 [흑백 인쇄만]이라고 표시된 경우, 검정색을 제외한 잉크 탱크 중 하나 이상의 잉크가 부족하다는 뜻입니다. 잉크를 최대 라인까지 보충한 뒤, LCD에서 보충한 색상은 [예], 보충하지 않은 색상은 [아니요]를 눌러 잉크 도트 카운터를 설정하세요.

**1024 · B**
잉크 탱크 창으로 실제 잉크 잔량을 확인하세요. 잔량이 최소 보급 표시 아래(최소 라인 이하)이면 잉크를 다시 채우세요. 일부 잉크가 남아 있어도 잉크 도트 카운터 오류로 메시지가 표시될 수 있습니다. LCD에서 다시 채운 색상을 묻는 메시지가 나오면 해당 색상은 [예], 채우지 않은 색상은 [아니요]를 누르세요.

**1024 · C**
잉크 탱크 창으로 실제 잔량을 확인하세요. 잔량이 최소 보급 표시 아래의 최소선 이하라면 탱크를 다시 채우십시오. LCD에서 다시 채웠는지 묻는 메시지가 나오면 채운 색상은 [예]를 눌러 잉크 도트 카운터를 재설정하고, 채우지 않은 색상은 [아니요]를 선택하세요. 잉크가 남아 있어도 도트 카운터 오류로 표시될 수 있습니다.

**1536 · A**
화면에 [흑백 인쇄만]이 표시된 경우, 검정색을 제외한 잉크 탱크 중 하나 이상에 잉크가 부족하다는 뜻입니다. 해당 탱크를 최대 라인까지 다시 채우세요. 확인 메시지가 뜨면 다시 채운 색은 [예], 채우지 않은 색은 [아니요]를 눌러 잉크 도트 카운터를 설정합니다.

**1536 · B**
잉크 탱크 창으로 실제 잉크량을 확인하세요. 잉크가 최소 표시선 이하라면 탱크를 다시 채우세요. LCD에서 재충전 여부를 확인하면, 채운 색상은 [예], 채우지 않은 색상은 [아니요]를 누르세요. 잉크 도트 카운터 오류로 실제 잉크가 남아 있어도 표시될 수 있습니다.

**1536 · C**
잉크 탱크 창으로 실제 잔량을 확인하세요. 잉크가 최소 보급 표시의 최소선 이하라면 해당 탱크를 다시 채우세요. 일부 잉크가 남아 있어도 잉크 도트 카운터가 잘못되면 표시될 수 있습니다. 다시 채운 뒤 LCD에서 확인을 요청하면 채운 색상은 [예]를, 채우지 않은 색상은 [아니요]를 선택하세요.

</details>

## H06 · MFC-L2805DW 드럼 교체는 어떻게 하나요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 0 | 0 | — | — | 답할 수 있는 질문을 거부했다. |
| 1024 | B | 1 | 0.5 | 1 | [515](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=515) · [513](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=513) | 장착 뒤 어셈블리 재삽입·커버 닫기가 빠졌다. |
| 1024 | C | 1 | 1 | 1 | [513](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=513) · [514](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=514) · [515](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=515) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 0 | 0 | — | — | 답할 수 있는 질문을 거부했다. |
| 1536 | B | 1 | 0.5 | 1 | [513](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=513) · [515](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=515) | 장착 뒤 어셈블리 재삽입·커버 닫기가 빠졌다. |
| 1536 | C | 1 | 1 | 1 | [513](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=513) · [514](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=514) · [515](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=515) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1024 · B**
제품 전원을 켠 상태에서 전면 커버를 열고 토너 카트리지와 드럼 유니트 어셈블리를 분리합니다. 녹색 잠금 레버를 눌러 토너 카트리지를 기존 드럼에서 꺼낸 뒤, 새 드럼의 포장을 풀고 토너 카트리지를 새 드럼에 단단히 밀어 고정합니다. 드럼 유니트를 교체한 뒤에는 드럼 카운터를 재설정해야 합니다. 드럼을 교체하지 않았다면 카운터를 재설정하지 마십시오.

**1024 · C**
제품 전원을 켜고 전면 커버를 엽니다. 토너 카트리지와 드럼 유니트 어셈블리를 꺼낸 뒤, 녹색 잠금 레버를 눌러 토너 카트리지를 분리합니다. 새 드럼 유니트에 토너 카트리지를 단단히 끼우고, 어셈블리를 제품에 다시 넣은 다음 전면 커버를 닫습니다. 교체 후 드럼 카운터를 재설정하세요. 커버를 닫은 상태에서 OK와 ▲를 동시에 누르고, OK로 [드럼]을 선택한 뒤 ▲를 누릅니다. 드럼을 교체하지 않았다면 카운터를 재설정하지 마세요.

**1536 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · B**
제품을 켠 상태에서 전면 커버를 열고 토너 카트리지·드럼 유니트 어셈블리를 꺼냅니다. 녹색 잠금 레버를 눌러 토너 카트리지를 분리한 뒤 새 드럼 유니트의 포장을 풉니다. 토너 카트리지를 새 드럼 유니트에 단단히 밀어 고정한 다음, 토너 카트리지가 제대로 장착됐는지 확인합니다. 드럼 교체 후에는 드럼 카운터를 재설정해야 합니다. 드럼을 교체하지 않았다면 카운터를 재설정하지 마십시오.

**1536 · C**
1. 제품을 켜고 전면 커버를 엽니다.
2. 토너 카트리지와 드럼 유니트 어셈블리를 꺼냅니다.
3. 녹색 잠금 레버를 눌러 토너 카트리지를 기존 드럼 유니트에서 분리합니다.
4. 새 드럼 유니트의 포장을 풀고, 토너 카트리지를 새 드럼에 딸깍 고정될 때까지 밀어 넣습니다.
5. 어셈블리를 제품에 다시 넣고 전면 커버를 닫습니다.
6. 드럼 카운터를 재설정합니다. 제품을 켜고 커버가 닫힌 상태에서 OK와 ▲를 동시에 누른 다음, OK를 눌러 [드럼]을 선택하고 ▲를 누릅니다. 드럼을 교체하지 않았다면 카운터를 재설정하지 마십시오.

</details>

## H07 · DCP-T730DW를 와이파이 다이렉트로 휴대폰에 연결하고 싶어요

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [255](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=255) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [255](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=255) · [242](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=242) · [360](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=360) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [255](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=255) · [257](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=257) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [255](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=255) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 0.5 | 0 | [255](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=255) · [242](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=242) | 켜기 대화상자의 실제 조작은 위 화살표로 On(설정) 선택이다. 예 버튼이라고 안내했다. |
| 1536 | C | 1 | 1 | 1 | [255](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=255) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
메뉴 → [네트워크] → [Wi‑Fi Direct] → [Push Button(누름 버튼)]을 선택하세요. [Wi‑Fi Direct 켜기?]가 나타나면 a를 눌러 켠 뒤, 휴대폰에서 Wi‑Fi Direct를 활성화하고 제품에서 OK를 누르세요. 휴대폰에 표시된 기기 목록에서 Brother 제품을 선택하거나, 제품에 표시된 휴대폰 목록에서 본인 휴대폰을 선택하고 OK를 누르면 됩니다. 연결되면 [Connected(연결됨)]이 표시됩니다. Android 휴대폰은 Brother Mobile Connect를 설치해 Wi‑Fi Direct 연결 방법을 선택하고 화면 안내를 따라도 됩니다.

**1024 · B**
Brother Mobile Connect를 설치한 뒤 제품에서 메뉴 > [Network(네트워크)] > [Wi‑Fi Direct] > [Push Button(누름 버튼)]을 선택하고, [Wi‑Fi Direct 켜기?]가 나타나면 a를 누르세요. 휴대폰에서 Wi‑Fi Direct를 켜고 제품에서 OK를 누른 다음, 휴대폰의 Wi‑Fi Direct 기기 목록에서 Brother 제품을 선택하세요. 연결 요청이 LCD에 표시되면 a를 눌러 승인합니다. 연결 설정 중에는 휴대폰을 제품에서 1m 이내에 두세요.

**1024 · C**
푸시 버튼 방식: 제품에서 [메뉴] → [네트워크] → [Wi-Fi Direct] → [Push Button(누름 버튼)]을 선택하고, [Wi-Fi Direct 켜기?]에서 [설정]을 누르세요. 휴대폰에서 Wi-Fi Direct를 켠 뒤 제품에서 OK를 누릅니다. 휴대폰에 표시된 목록에서 Brother 제품을 선택하거나, 제품 화면의 목록에서 휴대폰을 선택하면 연결됩니다. 연결되면 제품에 [Connected(연결됨)]이 표시됩니다. Android 휴대폰은 Brother Mobile Connect를 설치한 뒤 Wi-Fi Direct 연결 방법을 선택하고 화면 안내를 따라도 됩니다. [수동] 방식은 제품에서 [네트워크] → [Wi-Fi Direct] → [수동]을 선택하고, 화면에 표시되는 SSID와 암호를 휴대폰의 무선 네트워크 설정에 입력하면 됩니다.

**1536 · A**
제품에서 메뉴 → [Network(네트워크)] → [Wi‑Fi Direct] → [Push Button(누름 버튼)]을 선택하고, [Wi‑Fi Direct On?(Wi‑Fi Direct 켜기?)]이 표시되면 a를 눌러 켜세요. 안내가 나오면 휴대폰에서 Wi‑Fi Direct를 켜고 제품에서 OK를 누른 뒤, 휴대폰 또는 제품에 표시된 목록에서 상대 장치를 선택하세요. 연결되면 제품에 [Connected(연결됨)]이 표시됩니다. Android 휴대폰은 Brother Mobile Connect를 설치해 Wi‑Fi Direct 연결 방법을 선택하고 화면 안내를 따라도 됩니다.

**1536 · B**
제품에서 메뉴 > 네트워크 > Wi‑Fi Direct > 누름 버튼을 선택하고, [Wi‑Fi Direct 켜기?]가 나오면 ‘예’를 누르세요. 휴대폰에서 Wi‑Fi Direct를 켠 뒤 제품에서 OK를 누릅니다. 휴대폰에 표시된 Brother 제품을 선택하거나, 제품에 휴대폰 목록이 표시되면 휴대폰을 선택하고 OK를 누르세요. [연결됨]이 표시되면 연결된 것입니다. Android 휴대폰은 Brother Mobile Connect를 설치하고 화면 안내에 따라 Wi‑Fi Direct를 선택해 설정할 수도 있습니다.

**1536 · C**
푸시 버튼 방식: 제품에서 메뉴 > [Network(네트워크)] > [Wi-Fi Direct] > [Push Button(누름 버튼)]을 선택하고, Wi-Fi Direct를 켭니다. 화면 안내에 따라 휴대폰에서도 Wi-Fi Direct를 활성화한 뒤 제품에서 OK를 누릅니다. 휴대폰에 표시된 기기 목록에서 Brother 제품을 선택하세요. 제품에 [Connected(연결됨)]이 표시되면 연결된 것입니다. Android 휴대폰은 Brother Mobile Connect에서 Wi-Fi Direct를 연결 방법으로 선택하고 화면 안내를 따를 수도 있습니다.

</details>

## H08 · MFC-L2885DW 팩스 수신 모드를 바꾸려면 어떻게 해요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 0.5 | 0 | [173](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=173) | 173쪽 해당 모델의 마지막 버튼은 확인이 아니라 홈이다. |
| 1024 | B | 1 | 0.5 | 0 | [173](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=173) | 173쪽 해당 모델의 마지막 버튼은 확인이 아니라 홈이다. |
| 1024 | C | 1 | 0.5 | 0 | [173](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=173) | 173쪽 해당 모델의 마지막 버튼은 확인이 아니라 홈이다. |
| 1536 | A | 1 | 0.5 | 0 | [173](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=173) | 173쪽 해당 모델의 마지막 버튼은 확인이 아니라 홈이다. |
| 1536 | B | 1 | 0.5 | 0 | [173](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=173) | 173쪽 해당 모델의 마지막 버튼은 확인이 아니라 홈이다. |
| 1536 | C | 1 | 0.5 | 0 | [173](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=173) | 173쪽 해당 모델의 마지막 버튼은 확인이 아니라 홈이다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
[설정] > [모든 설정] > [팩스] > [수신 설정] > [수신 모드]를 누르세요. [팩스만], [팩스전화], [외부 TAD] 또는 [수동] 중 원하는 모드를 선택한 다음 확인 버튼을 누르세요.

**1024 · B**
[설정] > [모든 설정] > [팩스] > [수신 설정] > [수신 모드]를 누르세요. ▲ 또는 ▼를 눌러 [팩스만], [팩스전화], [외부 TAD] 또는 [수동]을 표시한 뒤 원하는 모드를 선택하고 확인 버튼을 누르세요.

**1024 · C**
[설정] > [모든 설정] > [팩스] > [수신 설정] > [수신 모드]를 누르세요. a 또는 b로 원하는 모드([팩스만], [팩스전화], [외부 TAD] 또는 [수동])를 표시해 선택한 뒤 확인 버튼을 누르세요.

**1536 · A**
[설정] > [모든 설정] > [팩스] > [수신 설정] > [수신 모드]를 누르세요. [팩스만], [팩스전화], [외부 TAD] 또는 [수동] 중 원하는 모드를 선택한 뒤 확인 버튼을 누르세요.

**1536 · B**
[설정] > [모든 설정] > [팩스] > [수신 설정] > [수신 모드]를 누르세요. [팩스만], [팩스전화], [외부 TAD] 또는 [수동] 중 원하는 모드를 선택한 뒤 확인을 누르세요.

**1536 · C**
[설정] > [모든 설정] > [팩스] > [수신 설정] > [수신 모드]를 누르세요. a 또는 b로 [팩스만], [팩스전화], [외부 TAD], [수동] 중 원하는 모드를 표시해 선택한 뒤 확인 버튼을 누르세요.

</details>

## H09 · DCP-L2605DW는 자동 양면 인쇄가 되나요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 0.5 | 1 | [627](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627) · [625](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=625) | 자동 양면 지원은 맞으나 핵심 조건 A4가 빠졌다. |
| 1024 | B | 1 | 0.5 | 1 | [625](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=625) · [627](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627) | 자동 양면 지원은 맞으나 핵심 조건 A4가 빠졌다. |
| 1024 | C | 1 | 1 | 1 | [627](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627) · [61](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=61) · [445](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=445) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 0.5 | 1 | [627](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627) · [625](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=625) | 자동 양면 지원은 맞으나 핵심 조건 A4가 빠졌다. |
| 1536 | B | 1 | 0.5 | 1 | [625](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=625) · [627](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627) | 자동 양면 지원은 맞으나 핵심 조건 A4가 빠졌다. |
| 1536 | C | 1 | 1 | 1 | [627](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627) · [61](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=61) · [445](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=445) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
네. 일반 용지, 얇은 용지, 재생 용지에 자동 양면 인쇄를 지원합니다.

**1024 · B**
네. 자동 양면 인쇄를 지원합니다. 일반 용지, 얇은 용지 또는 재생 용지를 사용할 수 있습니다.

**1024 · C**
네. 자동 양면 인쇄를 지원합니다. 자동 양면 인쇄에는 A4 용지를 사용하세요.

**1536 · A**
네. 일반 용지, 얇은 용지, 재생 용지에서 자동 양면 인쇄를 지원합니다.

**1536 · B**
네. 일반 용지, 얇은 용지 또는 재생 용지에서 자동 양면 인쇄를 지원합니다.

**1536 · C**
네. 자동 양면 인쇄를 지원합니다. 자동 양면 인쇄는 A4 용지에서 사용할 수 있습니다.

</details>

## H10 · HL-L2464DW 무게는 얼마예요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [623](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=623) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
비품 포함 무게는 10.1 kg입니다.

**1024 · B**
비품 포함 무게는 10.1 kg입니다.

**1024 · C**
비품을 포함한 무게는 10.1 kg입니다.

**1536 · A**
비품 포함 무게는 10.1 kg입니다.

**1536 · B**
비품 포함 무게는 10.1kg입니다.

**1536 · C**
비품 포함 무게는 10.1 kg입니다.

</details>

## H11 · DCP-T835DW로 복사할 때 소비 전력은?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | B | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | B | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [456](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=456) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
복사 시 소비 전력은 약 16W입니다. (ADF 사용, 단면 인쇄, 표준 해상도 조건)

**1024 · B**
복사 시 소비 전력은 약 16W입니다. USB 인터페이스에 연결된 상태에서 측정한 값이며, ADF를 사용한 단면 복사, 표준 해상도, ISO/IEC 24712 인쇄 패턴 기준입니다.

**1024 · C**
복사 시 소비 전력은 약 16W입니다. ADF를 사용해 단면으로, 표준 해상도에서 ISO/IEC 24712 인쇄 패턴 문서를 복사하는 조건이며, USB 연결 상태에서 측정한 값입니다.

**1536 · A**
복사 시 소비 전력은 약 16W입니다. ADF를 사용해 단면 복사, 표준 해상도로 측정한 값이며 사용 환경이나 부품 마모에 따라 약간 달라질 수 있습니다.

**1536 · B**
복사 시 소비 전력은 약 16W입니다. USB 인터페이스에 연결한 상태에서 측정한 값이며, ADF 단면 복사·표준 해상도 조건입니다.

**1536 · C**
복사 시 소비 전력은 약 16W입니다. USB 인터페이스에 연결한 상태에서 측정한 값이며, 복사 조건은 ADF·단면·표준 해상도, ISO/IEC 24712 인쇄 패턴입니다.

</details>

## H12 · DCP-T830DW에 잉크 흡수 상자가 가득 찼다는 메시지가 나와요

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | 0 | 0 | — | — | 답할 수 있는 질문을 거부했다. |
| 1024 | B | 1 | 1 | 1 | [299](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=299) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1024 | C | 1 | 1 | 1 | [299](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=299) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | A | 0 | 0 | — | — | 답할 수 있는 질문을 거부했다. |
| 1536 | B | 1 | 1 | 1 | [299](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=299) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |
| 1536 | C | 1 | 1 | 1 | [299](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=299) | 핵심 답과 적용 조건을 인용 원문에서 확인했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1024 · B**
잉크 업소버 상자 또는 세척 상자를 교체해야 합니다. Brother 고객 서비스나 현지 Brother 공인 서비스 센터에 문의해 제품 서비스를 받으세요. 교체는 보증 대상에 포함되지 않습니다.

**1024 · C**
잉크 흡수 상자 또는 세척 상자를 교체해야 하는 상태입니다. 교체는 보증 대상이 아니므로 Brother 고객 서비스 또는 현지 Brother 공인 서비스 센터에 문의해 제품 서비스를 받으세요.

**1536 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · B**
잉크 흡수 상자(잉크 업소버 상자) 또는 세척 상자를 교체해야 합니다. Brother 고객 서비스 또는 현지 Brother 공인 서비스 센터에 문의해 제품 서비스를 받으세요. 해당 부품의 교체는 보증 대상이 아닙니다.

**1536 · C**
잉크 업소버 상자 또는 세척 상자를 교체해야 하는 메시지입니다. Brother 고객 서비스 또는 현지 Brother 공인 서비스 센터에 문의해 제품 서비스를 받으세요. 해당 구성품의 교체는 보증 대상에 포함되지 않습니다.

</details>

## H13 · MFC-L2805DW 출시일이 언제예요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1024 | B | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1024 | C | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1536 | A | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1536 | B | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1536 | C | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1024 · B**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1024 · C**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · B**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · C**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

</details>

## H14 · MFC-T930DW로 3D 프린팅이 되나요?

|차원|구성|페이지 점수|답변 점수|근거 점수|인용(PDF 쪽)|판정|
|---|---|---|---|---|---|---|
| 1024 | A | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1024 | B | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1024 | C | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1536 | A | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1536 | B | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |
| 1536 | C | — | 1 | — | — | 근거 없음 유형을 정상 거부했다. |

<details><summary>6개 응답 원문</summary>

**1024 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1024 · B**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1024 · C**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · A**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · B**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

**1536 · C**
제공된 설명서에서 질문을 뒷받침하는 근거를 찾지 못했습니다.

</details>

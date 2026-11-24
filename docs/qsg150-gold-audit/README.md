# QSG 150문항 정답표 PDF 전수 검토

2026년 11월 24일 · 기준 main `2a01277`, #116 `e94ec3c`. 두 커밋에서 QSG 정답표 3개와 채점기 파일 내용이 같다. 150개 ID와 원질문을 기준으로 확인했다. 초기 전수 검토본 `10e15bc`에서 55행이 바뀌었다(QG 20·QS 16·QV 19). 직전의 #116 집중 검토는 QSG 19건과 기존 P14 한 건이었다.

**150문항 모두 판독했다.** 답할 수 있는 문항 135개와 거부형 15개(대상 모델 밖 9, 문서 근거 부족 6)다. 등록된 문항–문서–쪽 연결은 441건, 중복을 빼면 실제 PDF 116쪽이다. 네 PDF에서 해당 쪽을 다시 추출해 대조했고 버튼·단자·도식·용량 표는 그림과 함께 읽었다.

기준 조정 제안은 **64문항**, 질문 의도에 대한 팀 합의는 **6문항**이다. 조정 제안에는 오답 통과, 유효 답 누락, 같은 주장을 입증하는 대체 쪽 추가가 섞여 있다. 이 숫자를 서버 오답 수로 해석할 수 없다. 나머지 답변형 65개는 등록된 핵심 사실과 직접 근거를 유지할 수 있다.

|주된 판정|문항 수|
|---|---:|
|답변을 인정하는 조건 수정|43|
|인정 페이지 수정|10|
|답과 인정 페이지를 함께 수정|11|
|질문의 의도·대안 답에 대한 팀 합의|6|
|답변형의 핵심 사실과 직접 근거 유지|65|
|거부형 유지(범위 밖 9·근거 부족 6)|15|
|합계|150|

조정 제안 64문항은 각각 최소 한 건의 통제 입력에서 현행 채점과 PDF 판정이 달랐다. 65번째 문항 QV02는 ‘무조건 정상’이라는 단정이 통과하는 것도 확인했으나, 질문에 초기 설치라는 단서가 없어 우선 의도 합의로 분류했다.

**먼저 합의할 기준**은 답에서 실제 주장한 사실과 같은 근거를 고르는 것이다. QG01의 핀·자동 주입은 가이드 4쪽, QS31의 250매는 레이저 설명서 625쪽이다. USB 측면과 일반 A4처럼 답이 잘못돼도 쪽은 이미 맞을 수 있다. 가이드와 설명서가 같은 모델·조건에서 같은 사실을 명시하면 둘 다 인정한다.

현행 채점기에 통제 입력 80건을 넣었고, 70건(65개 문항)에서 원문 판정과 답 또는 쪽 판정이 달랐다. 오답 통과 45건, 유효 답 탈락 7건, 근거 부족 쪽 통과 4건, 유효 쪽 탈락 14건이다. 한 입력에서 두 기준이 동시에 다를 수 있다. 의도적으로 경계 사례를 고른 실험이며 정확도 추정치가 아니다.

[문항별 150행 대조표](150문항-대조표.md) · [통제 답변과 실제 채점 결과](채점-대조실험.md)

## 답과 인정 페이지를 어떻게 바꿀지

QI는 잉크젯 가이드, MI는 잉크젯 설명서, QL은 레이저 가이드, ML은 레이저 설명서다. 숫자는 PDF 첫 장부터 센 쪽이다. +는 함께 인용할 쪽이다. 같은 묶음에서도 원질문의 표현에 따라 필요한 사실이 달라진다.

|주제|문항|조정할 기준|
|---|---|---|
|잉크 주입 (답·근거)|QG01|핀에 병을 맞춰 자동 주입하는 동작은 [QI 4](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=4). [QI 3](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=3) 단독을 빼고, 커버·캡을 여는 준비까지 설명하면 [QI 3](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=3)+[QI 4](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=4)를 인정한다. 같은 핀·자동 주입 동작은 [MI 373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373)도 인정한다. [MI 373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373)은 보충 절차라 초기 시스템 청소까지 입증하지는 않는다.|
|잉크 재삽입 (근거)|QG02|[QI 4](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=4) 유지. [MI 373](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=373)의 ‘조심스럽게 병을 분리했다가 다시 삽입’도 같은 조치이므로 추가한다. QS09·QV01에는 이미 들어 있다.|
|날짜 버튼 (답·근거)|QG12 · QV23|DCP는 ▲/▼로 숫자를 고르고 OK로 확정한다. ‘OK’ 단독 통과를 없앤다. [QI 4](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=4)는 처음 뜨는 화면, [MI 418](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=418) DCP 절은 같은 기기의 날짜·시간 메뉴와 숫자 입력법이다. QG12에 [MI 418](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=418)을 추가하고 QV23의 두 쪽은 유지한다.|
|날짜 안내와 메뉴 (답·근거)|QS28 · QG13|QS28의 ‘뭐 보고’에는 LCD/화면 안내를 따른다는 답을 요구한다([QI 4](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=4) 공통 안내 또는 [QI 5](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=5) MFC 상자). QG13은 기존의 LCD 경로 또는 메뉴 경로를 유지한다. [MI 418](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=418)은 메뉴를 실제로 답했을 때, 4자리 시간 입력까지 말하면 [MI 418](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=418)+[MI 419](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=419)를 인정한다. [MI 419](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=419) 단독은 제외한다. QS28에 [MI 418](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=418)을 일괄 추가하면 질문에 없는 무팩스 모델 주의문까지 통과할 수 있다.|
|USB 위치 (답)|QS16 · QV12|T730의 ‘측면/옆면’을 요구한다. ‘외부’ 한 단어와 ‘어느 면인지 모른다’는 불충분하다. QG17 기준과 맞추고 [QI 6](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=6) 또는 [MI 26](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=26)은 그대로 인정한다. [MI 26](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=26)은 글에 ‘외부’, 그림에 측면이 있다.|
|용지량 (답·근거)|QS31|표시선 답은 [QL 1](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=1) 또는 [ML 40](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=40), 수치 답은 [ML 625](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=625)의 ‘표준 용지함·80 g/m² 일반 용지·최대 250매’로 연결한다. 두 사실을 모두 말하면 두 종류의 근거가 모두 필요하다. 표시선만 설명한 답을 허용하더라도 ‘250매를 안내했다’고 집계하지 않는다.|
|용지 표시 방향 (답)|QG31 · QV26|[QL 1](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=1) 또는 [ML 40](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=40). ‘선을 넘기지 않음’, ‘최대 표시 아래’는 동등하게 인정하고 ‘표시를 초과해서 넣음’은 실패 처리한다.|
|초기 용지 (답)|QS26 · QV21|T730의 첫 용지는 ‘일반 A4’이므로 종류와 크기를 함께 요구한다. ‘광택 A4’와 ‘두꺼운 광택 A4만’은 틀리다. [QI 1](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=1)의 2-A를 유지한다.|
|펌웨어 설정 (답)|QG08 · QV09|T930에서는 정보 화면이 뜨면 펌웨어 설정을 구성한다([QI 5](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=5)). ‘펌웨어’만 말하거나 설정을 무시하라는 답은 실패 처리한다. 업데이트를 즉시 설치해야 한다고 확대하지 않는다.|
|펌웨어 적용 범위 (답)|QS11|PDF 전체에서는 T930DW와 T935DW, 대회 10종 중에서는 T930DW만 해당한다([QI 5](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=5)). ‘대회 대상 중 930만’과 ‘가이드에는 930·935’는 허용한다. PDF 전체에서도 930만 해당한다는 답은 제외한다.|
|전화선 동봉 (답)|QG27 · QS25 · QV20|[QI 1](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=1)의 두 조건을 보존한다. 국가에 따라 누락될 수 있고 팩스로 쓰려는데 동봉되지 않았으면 별도 구입한다. 항상 사야 한다거나 모든 상자에 들어 있다는 답을 제외한다. QV20에는 국가별 동봉 차이가 핵심이다.|
|상자 속 토너 (답)|QG29 · QS29 · QV25|[QL 1](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=1). 토너 카트리지와 드럼 유니트가 어셈블리로 들어 있다. ‘드럼만 있고 토너 없음’을 제외한다. 구성품 전체를 묻는 QG29에는 AC 전원 코드·빠른 설정 가이드·제품 안전 가이드도 요구한다.|
|주황색 부품 (답)|QG30 · QV24 · QV45|[QL 1](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=1)의 토너·드럼 설치 그림에서 주황색 포장 부품을 분리한다. 분리 금지를 오답으로 한다. 어떤 부품인지만 답하면 되는 QG30·QV45에는 ‘주황색 포장 부품’도 인정한다. 색만 묻는 QS30은 유지한다.|
|재시작 대상 (답·근거)|QG38 · QS39 · QV32|[QL 2](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2) 무선 흐름도 첫 조치는 무선 AP/라우터 재시작이다. 제품·컴퓨터만 재시작하는 답을 첫 조치로 인정하지 않는다. [ML 493](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=493)에도 무선 라우터를 껐다 켜고 재설정하는 문장이 있어 QG38에 추가할 수 있다. QS39·QV32는 이미 두 쪽을 인정한다.|
|첫 국가·언어 선택 (답)|QG42 · QV37|[QL 1](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=1). 처음 국가·언어 선택 메시지가 보이면 화면 지침에 따라 선택한다. ‘안내 무시’ 또는 ‘국가를 고르지 말라’는 답을 제외한다.|
|문자·기호 입력 (답)|QS38 · QV31|L2640은 ▲ 또는 ▼를 길게/반복해서 원하는 문자를 고른다([QL 2](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2)·[ML 29](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=29)). QV31의 !는 목록에 있다. [ML 29](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=29)는 표시됐을 때 OK로 확정하는 것까지 지지한다. Wi-Fi나 전원 버튼을 길게 누르라는 답은 제외한다.|
|유선 USB 장애 (답)|QS40|[QL 2](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2) 흐름도는 케이블 분리 → 제품과 컴퓨터 재시작 → 7단계 재시도다. ‘케이블을 빼고 공유기를 재시작’은 유선·USB 분기의 답으로 인정하지 않는다.|
|화면 언어 메뉴 (답·근거)|QG32 · QG33 · QV28|QG32는 [QL 2](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2)·[ML 560](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=560)와 같은 LCD 메뉴가 있는 [ML 583](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=583)도 인정한다. QG33은 같은 터치 메뉴가 있는 [ML 594](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=594) 추가. QV28은 ‘모든 설정’에서 끝내지 말고 초기 설정 > 사용 언어까지 안내해야 한다([QL 2](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2)·[ML 560](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=560)·[ML 594](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=594)).|
|라우터 정보 분실 (답·근거)|QG43 · QS45 · QV18|가이드의 관리자·라우터 제조업체 문의와 함께, 설명서가 제시한 ‘라우터 설명서 확인’ 또는 ‘인터넷 공급자 문의’도 맞다. QG43·QS45는 [ML 278](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=278)·[ML 300](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=300)·[ML 301](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=301), QV18은 [MI 244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244)가 해당한다. QG43에는 [ML 300](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=300)·[ML 301](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=301)을 추가한다. 가이드만 인용하면 거기에 있는 선택지만 인정한다.|
|관리 암호 대체 쪽 (근거)|QG19 · QG39|모델에 공통인 제품 관리용 암호의 뒷면 Pwd 표기가 반복된다. QG19에는 같은 T835를 묻는 QS18과 공통인 [MI 235](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=235), QG39에는 [ML 271](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=271)·[ML 617](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=617) 등 같은 사실을 명시한 쪽도 인정한다. 공유기 암호나 실제 초기 암호 문자열과 혼동하지 않는다.|
|DCP 연결 성공 표시 (근거)|QG22|[QI 7](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=7)·[MI 244](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=244) 외에 같은 T830의 QS20·QV15에서 인정하는 [MI 246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246)·[MI 248](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=248)·[MI 251](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=251)·[MI 360](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=360)에서도 DCP 연결 성공 문구가 확인된다. 화면 문구만 물으면 허용하고 WPS·복구 등의 절차를 일반 연결법으로 인용하는 경우는 구별한다.|
|품질 시트 비교 (근거)|QS13 · QV10|‘각 색상의 결과와 가장 맞는 패턴을 고른다’는 DCP 지시는 [MI 397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397)에 있어 추가한다. [QI 5](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=5)는 지시와 보기 모두, [MI 398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398)은 인쇄 샘플과 네 개의 보기를 직접 보여준다. 방법과 네 옵션을 모두 설명할 때는 [QI 5](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=5) 또는 [MI 397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397)+[MI 398](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=398)이 가장 직접적이다.|
|무선 메뉴 표 (근거)|QG36|MFC-L2805의 일반 메뉴 경로에 [ML 572](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=572)를 추가한다. [ML 568](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=568)에서 시작하는 이 모델군의 설정표에 네트워크 > WLAN(Wi-Fi) > 네트워크 찾기가 있다. 같은 모델의 QS36은 이미 인정한다.|
|무선 설정 조건 (답·근거)|QG20 · QG21 · QG37|일반 보안 네트워크에서는 SSID를 선택하고 키를 입력한다. 개방형·암호화 없음이면 키 입력 없이 진행할 수 있다([MI 243](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=243)/244, [ML 279](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=279)). 이 조건을 명시한 답에 무조건적인 키 입력을 요구하지 않는다. QG37의 [ML 287](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=287)은 숨김 SSID를 직접 입력하는 분기다. 일반 목록 선택은 [QL 2](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2) 또는 [ML 279](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=279)를 인정하고, 숨김 방식의 암호 입력까지 설명하면 [ML 287](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=287)+[ML 288](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=288)을 묶는다.|
|공유기 메뉴 해석 (해석 합의)|QV16 · QV30 · QV41|원질문은 공유기 SSID나 WPS 지원 여부를 특정하지 않는다. 기본 답은 네트워크 찾기([QI 7](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=7)·[MI 243](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=243)/244 또는 [QL 2](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2)·[ML 278](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=278)). WPS는 공유기 지원과 버튼 사용 조건을 명시한 경우에만 보조 경로로 인정할지 합의한다([MI 246](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=246)·[ML 281](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=281)). 무조건 WPS만 하라는 답은 일반 경로와 동등하지 않다.|
|초기 청소·색·번짐 (해석 합의)|QV02 · QV38 · QV39|QV02는 초기 청소라면 몇 분([QI 4](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=4)), 질문만으로 고장 여부·총 대기시간을 단정할 수 없다. QV38은 출력 색 문제라는 조건 아래 품질 점검과 필요 시 청소([MI 347](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=347)·[MI 397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397)). QV39는 글자·선 정렬 불량과 잉크 번짐의 원인이 다르다([MI 348](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=348)). 증상과 조치가 맞는 조건부 답을 허용하고 자세한 조치와 인용을 연결한다. QV38의 [MI 348](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=348)은 글자·선 흐림과 번짐 조치 및 관련 항목 참조다. 색상 패턴 점검을 설명한 답의 단독 근거에는 [MI 347](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=347)·[MI 397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397)이나 [QI 5](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=5)가 더 직접적이다.|
|초기 색 이상 (답·근거)|QV40|초기 청소 다음 단계의 근거는 [QI 5](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=5). 증상을 진단하는 답으로 품질 점검 시트 출력·노즐 패턴 확인을 제시하면 해당 DCP 모델의 [MI 397](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=397)도 인정한다. ‘품질을 확인’만 반복해 구체적인 확인 방법이 없는 답은 보완 대상으로 본다.|
|소프트웨어 주소 (답)|QS44 · QV36|[QL 2](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2)는 setup.brother.com, [ML 36](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=36)·[ML 277](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=277)과 등록된 무선 설정 완료 쪽은 support.brother.com/downloads를 지지한다. 지원 사이트의 엉뚱한 경로도 도메인이 같다는 이유로 통과하므로 다운로드 경로 또는 모델별 드라이버 다운로드 안내를 확인한다.|
|케이블 권장 사양 (답·근거)|QG25 · QG26|전체 권장 규격을 묻는 QG25는 2m 이하·USB 2.0·A/B형([QI 1](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=1) 또는 [MI 462](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=462)). QG26은 이더넷 범주 5 이상이고, 직선형 이중 나선까지 설명하면 [QI 1](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=1)이 직접 근거다([MI 462](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=462)에는 UTP·범주 5 이상). 방향·형태가 틀린 답도 구별한다.|
|전원 자동 켜짐 (답)|QS04 · QV04|[QI 2](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=2)의 전원 연결 후 자동으로 켜진다는 긍정을 요구한다. ‘자동으로 켜지지 않는다’도 키가 들어 있어 통과한다.|
|기본 암호와 공유기 암호 (답)|QV33 · QV42|관리용 초기 암호는 제품 뒷면의 Pwd 표시([QI 6](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=6)·[QL 2](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2), 각 계열의 [MI 411](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=411)·[ML 532](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=532)). ‘공유기 뒷면’만 말한 답은 배제한다. QV42는 모델·암호 종류를 생략했으므로 제품 관리용이라는 전제나 공유기 암호와의 구별을 인정한다.|
|모델별 적용 제외 (답)|QG07 · QG09 · QG35 · QG50|단계를 묻는 DCP/HL에는 명시적인 ‘건너뜀/해당 없음’을, HL-L2464DW 유선 LAN에는 ‘이 모델은 유선 미지원’을 요구한다. MFC 언급이나 ‘없다’가 다른 대상에 붙은 답을 제외한다. 근거는 전화선 [QI 2](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=2)·[QL 2](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf#page=2), 알림 [QI 5](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=5), 유선 LAN 모델 표 [ML 627](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=627)이다.|
|이동할 단계 (답)|QG28 · QV22|[QI 1](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=1)·[QI 3](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=3)은 수동 설정을 선택하면 제어판을 이용하는 6단계로 이동한다고 안내한다. ‘제어판 5단계’처럼 목적지는 비슷하지만 번호가 틀린 답을 제외한다.|
|설치와 제품 지원 사이트 (답)|QG23|[QI 7](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf#page=7)은 수동 연결에 계속 실패하면 support.brother.com의 FAQ 및 문제 해결을 확인하라고 안내한다. 지원 사이트가 언급돼도 설치 파일을 받으면 해결된다는 답은 맞지 않는다.|

## 그대로 인정할 사례

- QG11·QV06의 MFC 버튼은 QR 화면 ◀ → 제품에서 설정 화면 ▶ 순서다. 잉크젯 가이드 3쪽의 모델 상자 그림에서 확인했다. DCP 상자의 ▲/▼ 조작과 다르다.
- QV11은 조정 시트 인쇄면을 아래로, 검은 원을 유리 왼쪽 위에 맞춘다. 잉크젯 가이드 6쪽이다. 5쪽은 종이에 인쇄된 원의 위치다.
- QS43·QV35의 레이저 LAN은 가이드 1쪽 단독 또는 설명서 627+628쪽을 유지한다. 627쪽은 모델과 LAN 행, 628쪽은 케이블 규격 각주다.
- QS44·QV36의 설명서 279·281·283·287·290쪽에는 실제 드라이버 다운로드 안내가 있다. 무선 설정 절이라는 이유로 이 페이지들을 빼지 않는다.
- QV43·QV45처럼 모델을 생략해도 해당 제품군에서 공통인 답을 줄 수 있다. QV45의 주황색 부품은 레이저 가이드 1쪽이 입증한다. 거부 기준과 반대 사실을 통과시키는 채점 오류는 따로 다룬다.

## 거부형 15개

- QG44~47·QS46~48·QV47~48은 로컬 모델 목록의 대회 지원 10종 밖이다. PDF에 등장하는 형제 모델도 있어 문서에 없다고 설명하면 틀린다.
- QG48·QS49·QV50은 설치 전체 시간, QS50·QV49는 설치 기사 방문·신청, QG49는 기본 잉크병 개수와 병당 mL다. 두 설명서와 두 가이드의 설치·지원·소모품 절 및 전문 검색에서 요청한 결론을 확인할 수 없다. QI4의 몇 분은 초기 잉크 시스템 청소에만 해당한다. QI1의 그림이나 MI464의 출력 가능 매수로 병당 용량을 정할 수 없다.

## 판정의 범위

QG는 주로 허용 쪽과 채점 키로 구성되고, QS·QV에는 기대 사실(key_facts)과 실제 검사하는 key_any 등이 따로 있다. 예컨대 QS26의 기대 사실은 이미 일반 A4다. 잘못된 것은 광택 A4도 통과시키는 검사 조건이다. 제안 목록에는 이처럼 참조 사실 자체가 맞는 문항도 있다.

허용 페이지 목록 밖의 대체 근거는 발견해 원문까지 확인한 쪽을 제안했다. 네 PDF에 가능한 모든 표현과 대체 쪽을 망라했다는 뜻은 아니다. 보고서의 정상 여부는 평가 기준에 대한 판독이다. 서버 재실행이나 공식 채점은 없었고 기존 점수에 보정치를 적용하지 않았다.

## 확인한 Brother 원본 PDF

|ID|쪽 수|SHA-256|
|---|---:|---|
|[MAN-INKJET-CVT830](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf)|466|`8887de50224f50958ce4652873feb1761904176854e3f70517e6710a9d401287`|
|[MAN-LASER-CVL2508](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf)|633|`b53fe97856ebb4cf5c7c1a1f0c21893452bd70337363a4e16e4f5b64e0992280`|
|[QSG-INKJET-CVT830](https://download.brother.com/welcome/doc101574/cv_dcpt830dw_kor_qsg_a.pdf)|7|`9c48b9b77861f38384c260dc3156bbc616ab35d113d21de8aad74b7b90891c10`|
|[QSG-LASER-CVL2480](https://download.brother.com/welcome/doc101432/cv_hll2480dw_kor_qsg.pdf)|2|`46ae3f930e39901434c11ebaf7dd18d31102f2bff567b783cf2aa074eb1ee43b`|

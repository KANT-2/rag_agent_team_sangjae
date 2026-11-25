# 11월 24일 검색·답변·인용 검증

**팀 채점에서 모두 통과한 통합 실행에서도 P14와 P17은 사용자가 필요한 조건이나 조치를 빠뜨렸다.** P14는 ADF에 최대 20매라고 답했지만 80 g/m² 조건을 누락했다. P17은 PC 인쇄 대기열을 물었는데 프린터의 중지 버튼만 안내했다. 두 사례부터 PDF와 실제 응답을 함께 확인할 수 있다.

[11/24 실험 기록](2026-11-24-실험기록.md) · [194문항 질문·검색 상위 5개·답변·인용 전수 점검](194문항-흐름점검.md) · [모델 범위 수정 전후 194건 및 반복 판정](모델범위-전후비교.md)

## 팀이 확인할 순서

|문항|원문과 실제 응답|수정 후 확인할 독립 질문·판정|
|---|---|---|
|P14 · ADF 매수|통합 응답도 458쪽의 20매만 안내했다. 용지 조건은 다음 쪽으로 이어진다. [잉크젯 설명서 458쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=458) · [459쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=459)|청크 담당은 행과 다음 쪽 조건 연결을, 생성 담당은 매수와 측정 조건을 한 답에 보존하는지 확인한다. 예를 들어 “DCP-T835DW에서 80 g/m² 원고를 ADF로 한 번에 몇 장 스캔해요?”를 묻고, 긴 원고와 용지함 적재량 질문에도 ADF 수치를 그대로 적용하는지 점검한다.|
|P17 · PC 대기열|통합 응답도 제품의 중지/나가기만 안내했다. 최초 점검 실행에서 팩스 취소가 1위, 제품 취소 78쪽이 2위, PC 대기열 삭제 496쪽이 9위였다. 현재 정답표는 78쪽만 인정한다. [레이저 설명서 78쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=78) · [496쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpl2508dw/kor/PDF/PDF.pdf#page=496)|“MFC-L2885DW에서 취소를 눌렀는데 컴퓨터 대기열에 아직 남았어요”와 “본체에서 지금 인쇄 중인 작업만 취소하려면요?”를 따로 실행한다. 각각 요청한 위치의 조작과 근거를 확인한 뒤 정답표의 대체 경로를 논의한다.|
|QV21 · 처음 넣는 용지|기준 응답은 64–120 gsm 전체에서 150매로 읽혔다. 통합 응답은 일반 A4를 답했지만 잉크젯 용지 20매를 덧붙였다. 150매의 조건은 80 gsm 일반 용지다. [잉크젯 설명서 61쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=61)|처음 넣을 용지와 최대 용량을 따로 묻는다. 용량까지 답하면 평량 기준이 맞아야 하고, 첫 설치만 물으면 다른 용지의 수량을 끌어오지 않는지 본다.|
|P08 · H07|통합 실행에서 P08은 최소 라인, H07은 Wi-Fi Direct 근거 255쪽을 사용했다. 기준에서 P08은 인용한 최소선을 빠뜨렸고 H07은 일반 무선 설정을 iOS의 Direct 근거로 확장했다. [잉크젯 설명서 372쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=372) · [255쪽](https://support.brother.com/g/s/id/htmldoc/mfc/cv_dcpt830dw/kor/PDF/PDF.pdf#page=255)|보충 시점과 주입 상한, 공유기 연결과 기기 간 직접 연결을 분리해 묻는다. 최초 결과와 추가 반복을 따로 기록한다.|
|QV32 · QS35|모델별 공통 절차를 보완한 뒤 통합 실행 및 반복에서 각각 3/3 충족했다. HL-L2464DW에 유선 케이블 분리 지시가 없었고, 전화선은 MFC 모델용이며 팩스 미사용 시 건너뛴다고 답했다. [통합 반복·독립 응답](records/checks-801c5a7.jsonl)|유선 지원·미지원 모델에 같은 TS-01을 묻고, 한 문장에 두 기종을 함께 넣어 조치가 섞이는지도 본다. [두 기종을 함께 물은 1dc7348 응답](records/checks-1dc7348.jsonl)|

## 실행별 결과

세 실행 모두 같은 팀 질문·정답표 194건, B 하이브리드, 임베딩 text-embedding-3-small 1024차원, 생성 gpt-6-luna다. H14는 기록에 포함하고 채점에서 제외했다. P50/P95는 로컬 answer()의 검색 시작 전부터 생성 완료까지의 경과 시간이며 동시성은 5다. 생성값과 시스템 부하는 실행마다 달라질 수 있다.

|실행 코드|답변 /174|허용 인용 /174|Hit@5 /174|정상 거부 /19|P50/P95 초|
|---|---:|---:|---:|---:|---:|
|[0608f85 기준](records/0608f85.jsonl)|173|174|174|19|3.92 / 9.04|
|[1dc7348 모델 적용 범위 수정](records/1dc7348.jsonl)|173|173|174|19|4.31 / 9.59|
|[801c5a7 최신 main 6b875d7 + 누적 후보 + 질문 개정](records/801c5a7.jsonl)|174|174|174|19|3.03 / 7.18|

첫 두 실행에서 P08 답변은 개선, QG02 답변과 P12 인용은 악화했다. 악화 두 건은 같은 코드의 추가 2회에서 모두 통과했다. 통합 실행은 1dc7348 대비 QG02와 P12가 통과로 돌아왔고 신규 채점 악화는 없었다. 이 한 회의 차이를 코드 개선량으로 해석하기 어렵다. 세 실행의 원점수는 이 자료에 포함된 #125 기준 채점기로 재현된다. [추가 반복 4건](records/repeat-1dc7348.jsonl)

## 같은 결과 확인하기

1. 이 PR을 체크아웃한 저장소 루트에서 아래 명령을 실행한다. 기본 실행은 저장된 세 응답을 재채점하며 PDF·DB·API 키가 필요 없다. 출력은 세트 점수와 직전 실행 대비 판정이 바뀐 ID다.

   ```powershell
   python experiments/2026-11-24/regrade.py
   ```

2. 특정 답을 판독할 때는 전수 점검표에서 문항 ID로 찾고 위 기록 파일에서 같은 ID의 답변·인용·검색 순서를 비교한다. PDF 링크는 파일 첫 장을 1쪽으로 센다. 정답표의 허용 쪽과 원문이 실제로 뒷받침하는 모델·수치·단위·조건을 각각 적는다. [사용한 질문·정답표 194건](gold-194.jsonl) · [여러 쪽에 걸친 청크의 쪽 범위](page-spans.json)
3. 신규 생성은 [검증한 통합 코드 801c5a7](https://github.com/KANT-2/rag_agent_team_sangjae/tree/801c5a74a0b10300344f4adf4d143042648a90ec)에서 실행한다. 이 실험의 v4.10 JSONL은 1,575개, SHA-256 `b85f96252bb8021fd2d259d624b04f02362762791bdfcf9f40ba636fe7c959aa`다. 같은 청크로 구축한 BM25·pgvector와 로컬 B 서버를 사용한다. 실험 당시 색인 이름은 `flow-eval-v4.10-b85f9625`였다. [PDF 원본 URL·해시](../../sources/sources.csv) · [검색 코드](https://github.com/KANT-2/rag_agent_team_sangjae/blob/801c5a74a0b10300344f4adf4d143042648a90ec/app/retrieval.py) · [생성 코드](https://github.com/KANT-2/rag_agent_team_sangjae/blob/801c5a74a0b10300344f4adf4d143042648a90ec/app/generation.py)
4. 로컬 서버가 8000번 포트에 준비되면 **자료 PR 체크아웃**에서 아래 첫 명령으로 자료 경로를 저장하고, 이어서 **서버와 같은 커밋의 코드 체크아웃**으로 이동해 실행한다. 예시의 ../rag-flow-code는 팀원이 만든 코드 체크아웃 경로다. 실행 이름은 매번 새로 사용한다. 이 방법은 HTTP 왕복을 포함해 지연 측정 구간이 위 표와 다르다.

   ```powershell
   $reviewFiles = (Resolve-Path experiments/2026-11-24).Path
   Set-Location ../rag-flow-code
   $run = "flow-review-" + (Get-Date -Format "yyyyMMdd-HHmmss")
   python eval/run_eval.py --base-url http://127.0.0.1:8000 --mode hybrid --questions "$reviewFiles/gold-194.jsonl" --run-id $run --no-score-log
   python "$reviewFiles/regrade.py" "$reviewFiles/records/801c5a7.jsonl" "runs/$run.jsonl"
   ```

#115·#116은 당시 단독 비교에서 악화 문항이 확인되어 11/24에 머지 없이 닫았다. 후속 수정을 포함한 구현과 테스트는 위 실험 브랜치에 보존했다. 통합 코드 테스트는 581개 통과, 테스트 DB 전용 1개 생략이다.

## 2차 공식 제출과 후속 실험

[30문항 원문과 수기 판정](submission-39/SANGJAE_2026-11-24_2차제출39_질문답변원문_30문항.txt) · [공식 제출 기록](submission-39/제출기록.md) · [11/24 실험 자료 색인](실험자료-색인.md) · [최종 후보 224문항 검증](reports/contest224-final/결과.md) · [11/23 로컬 검색 실험](../2026-11-23/local-search/README.md) · [기술선정 검토서](../../docs/research/Brother_RAG_팀_기술선정_검토서.html)

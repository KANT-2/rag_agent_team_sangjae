# Upstage 경진대회 참고자료

2026년 11월 21일 기준. 검색·생성 담당자가 먼저 볼 자료는 아래 첫 두 저장소다. 나머지는 다른 기수의 실험과 문서 기반 서비스 과제를 찾아볼 때 쓴다.

| 자료 | 확인한 내용과 Brother 프로젝트에서 참고할 점 |
| --- | --- |
| [Upstage AI Lab 1기 IR · 평가 함수](https://github.com/UpstageAILab/upstage-ai-final-ir2) | README의 `calc_map`은 과학 문서 4,272개에서 검색한 상위 3개 문서 ID를 채점한다. 검색이 필요 없는 문항은 빈 목록을 내면 1점이다. 정답 문서가 두 개여도 1위에서 하나만 찾으면 1점이 될 수 있다. 팀 DEV에서는 5절의 Hit@5와 두 모델의 비교 근거를 각각 기록한다. |
| [과학 지식 질의응답 · 최종 2위 팀 실험](https://github.com/8pril/upstage-ai-final-ir) | 팀이 보고한 Public MAP는 0.9045, Private MAP는 0.8652다. 하이브리드 검색을 적용한 단계의 Public 점수는 0.7485에서 0.7939로 올랐다. 우리 실험에서는 같은 청크·모델 필터·질문으로 벡터 검색과 BM25 + 벡터 + RRF를 비교한다. |
| [AI Lab 4기 IR 참가자 회고](https://yijoon009.tistory.com/entry/IR-contest-review) | 2024년 12월 사례. 검색 필요 여부 분류, 대화에서 독립 질의 추출, 원질의와 변환 질의의 결합 과정을 볼 수 있다. 모델명·숫자를 포함한 프린터 질문의 리라이트를 검토할 때 참고한다. |
| [AI Lab 5기 IR 참가자 회고](https://yes-it-spot.tistory.com/entry/Upstage-AI-Lab-5기-부트캠프-Information-Retrieval-경진대회-─-정보-검색부터-RAG까지의-실전-경험기) | 2025년 2월 사례. BM25와 임베딩을 결합하고 재정렬을 적용한 실험을 설명한다. 우리 검색 로그에서 정답 청크가 처음 후보에 들었는지, 재정렬 후 몇 위에 남았는지 비교할 때 참고한다. |
| [AI Bootcamp Innovation Challenger · Upstage 과제](https://axr.kr/ai2026/topics) | 국가법령정보 Open API로 조문을 찾고 Solar가 해당 근거로 답하는 공공 법령 Q&A 과제다. 과제 정원은 8팀이다. Brother 문서·페이지 인용 설계와 비교할 수 있다. |
| [AI Document Builders Challenge · 성균관대 공고](https://www.skku.edu/skku/campus/skk_comm/notice05.do?articleNo=137850&mode=view) | 성균관대 재학생·휴학생이 문서의 정보를 웹 서비스로 구현한 프로그램이다. 2026년 6~7월 모집, 7월 데모데이 일정과 제출물의 성격을 확인할 수 있다. |
| [Upstage × BDAI Skillthon · 주최 측 접수 안내](https://bdai.co.kr/lectures/contest/10/?section=description&tab=overview) | 2026년 7월 데이터 분석 자동화 스킬·에이전트 제작 행사다. BDAI는 외부 참가자를 포함한다고 안내했고, 행사 소개의 대상 표기는 전국 대학생·취업준비생이다. |
| [대·울·경 대학 연합 AI Agent Hackathon V2 · 영남대 공고](https://www.yu.ac.kr/swedu/notice/notice.do?articleNo=231893313&mode=view) | 참여 6개 대학 재학생이 대상이며 2026년 11월 13일 데모데이로 안내됐다. 자유 주제 AI 자동화와 지정 주제 금융문서 민감정보 식별 과제를 확인할 수 있다. |
| [Making AI Beneficial Challenge 2026 · Upstage](https://www.upstage.ai/mabc-2026) | 만 19세 이상 대상의 에이전트 제작 대회다. 예선에서는 스킬을, 결선에서는 서비스 MVP를 제출했다. 7월 8일 접수를 시작해 9월 19일 최종 발표회를 열었다. |

일정과 참가 범위를 확인할 때는 [Innovation Challenger 참가 자격](https://axr.kr/ai2026/guide), [공식 일정](https://axr.kr/ai2026/schedule), [BDAI 행사 안내](https://upstage-bdai-skillthon.figma.site/)를 함께 본다.

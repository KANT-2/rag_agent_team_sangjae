"""사양 질문에서 필요한 조건을 고른다. 반환값은 정답이 아니라 설명서 표의 행 제목 패턴이다."""
import re


# 장치별로 같은 '최대 용지 용량' 행이 반복된다. 장치 열까지 일치시킨다.
PAPER_SOURCES = {
    "다용도 용지함": r"다용도(?:용지)?함|mp트레이",
    "수동 급지 슬롯": r"수동(?:급지|공급)(?:슬롯|구)?",
    "표준 용지함": r"(?:표준|기본|일반)용지함",
    "자동 문서 공급장치": r"자동문서공급(?:장치|기)|자동급지장치|adf",
}
AUXILIARY_PAPER = "보조 급지 장치"


def _capacity_rows(q):
    rows = []
    amount = r"몇(?:장|매)|얼마나|얼마까지"
    loading = bool(re.search(r"용지|종이", q) and re.search(rf"(?:{amount}).{{0,6}}(?:넣|담|적재|채우)", q))
    if (loading or re.search(r"용량|몇(?:장|매)|최대.{0,8}(?:장|매)|매수|적재량", q)) and not re.search(r"분당|ppm|ipm", q):
        fields = {"다용도 용지함": "용지입력>다용도용지함", "수동 급지 슬롯": "용지입력>수동급지슬롯",
                  "표준 용지함": "용지입력>용지함", "자동 문서 공급장치": "일반사양>자동문서공급장치"}
        if re.search(r"보조(?:용지함|급지)|추가(?:용지함|급지)", q):
            rows.append((AUXILIARY_PAPER, "용지입력>(수동급지슬롯|다용도용지함).*/최대용지용량"))
        for name, alias in PAPER_SOURCES.items():
            original_stack = (name == "자동 문서 공급장치" and not rows and re.search(r"원고|원본", q)
                              and re.search(r"급지|연속|한번에|동시에", q))
            if name == "표준 용지함" and rows and re.search(alias + r"(?:외|이외|말고|제외)", q):
                continue
            if re.search(alias, q) or original_stack:
                pattern = fields[name]
                if name != "자동 문서 공급장치":
                    pattern += ".*/최대용지용량"
                rows.append((name, pattern))
        # 투입량만 물었을 때는 기본 용지함의 행으로 답한다. 별도 급지 경로는 추정하지 않는다.
        if loading and not rows and not re.search(r"수동|슬롯|다목적|다용도|후면|보조|추가|출력|배지|원본|원고|토너|잉크", q):
            rows.append(("표준 용지함", fields["표준 용지함"] + ".*/최대용지용량"))
    if re.search(r"몇|최대|용량|개수|저장.{0,6}(?:수량|한도)", q):
        # 그룹 수와 그룹당 구성원 수는 별도 값이다. 후자는 절차 본문에서 찾는다.
        for field in ("주소록", "바로가기", "그룹", "동보전송", "메모리전송"):
            if field in q and not (field == "그룹" and re.search("그룹당|그룹마다|그룹에.{0,10}(?:번호|구성원)", q)):
                rows.append((field, "팩스사양>" + field + "$"))
    return rows


def requested_rows(question, *, single_model=True):
    if single_model:
        # 문장 경계에서만 나눈다. '저소음 모드의 전력 및 소음'처럼 조건을 공유하는 구는 함께 읽는다.
        boundary = r"(?:[?？!！]+|(?<=[가-힣])\.(?=\s|$))\s*(?:그리고\s+)?|(?<=[요까])\s+그리고\s+"
        clauses = [s for s in re.split(boundary, question.strip()) if s.strip()]
        if len(clauses) > 1:
            groups = [_clause_rows(s) for s in clauses]
            if all(groups):
                return list(dict.fromkeys(row for group in groups for row in group))
    return _clause_rows(question)


def _clause_rows(question):
    q = re.sub(r"\s+", "", question.lower())
    if re.search("교체|고장|걸림|오류|설치|하는방법|연결방법|설정방법|줄이는방법|왜|이상한소리|갑자기|어떻게|바꾸|하려면", q):
        return []
    capacities = _capacity_rows(q)
    topics = _topic_rows(q)
    if any(label in PAPER_SOURCES or label == AUXILIARY_PAPER for label, _ in capacities):
        topics = [row for row in topics if row[0] != "최대용지용량"]
    return list(dict.fromkeys(topics + capacities))


def _topic_rows(q):
    if re.search(r"pc(?:팩스|fax)", q):
        directions = [d for d, terms in (("송신", r"송신|전송|보내"), ("수신", r"수신|받"))
                      if re.search(terms, q)]
        return [("PC 팩스 " + d, "^pc팩스" + d + "$") for d in directions]
    if "nfc" in q:
        return [("NFC", "^인터페이스사양>nfc$")]
    quiet = bool(re.search("저소음|조용|정숙", q))
    compare = bool(re.search("차이|비교|줄어|줄었|줄죠|줄어드|줄어들|조용해|감소|낮아|달라", q))
    if re.search("전력|전기를|전기소비", q):
        topic = "소비전력"
        modes = ["피크", "인쇄", "복사", "대기", "절전", "최대절전", "전원off"]
        explicit = [m for m in modes if m in q and not (m == "절전" and "최대절전" in q)]
        modes = explicit or modes
        rows = []
        for mode in modes:
            if mode in ("인쇄", "복사"):
                if not quiet or compare:
                    rows.append((mode, topic + ".*>" + mode + "[0-9]*$"))
                if quiet or not explicit:
                    rows.append((mode + " 저소음", topic + ".*>" + mode + ".*저소음"))
            else:
                rows.append((mode, topic + ".*>" + mode + "[0-9]*$"))
        return rows
    if re.search("소음|음압|음향파워|조용|시끄|데시벨", q):
        if re.search("켜는|끄는|전환|설정|활성|해제|방법|고장|소리나", q):
            return []
        pressure = bool(re.search("음압|데시벨|db", q))
        power = bool(re.search("음향파워|음향출력", q))
        metrics = [m for m, wanted in (("음압", pressure or not power), ("음향파워", power or not pressure)) if wanted]
        if compare and quiet and not power:
            metrics = ["음압"]
        modes = []
        if ("대기" not in q or "인쇄" in q or compare) and (not quiet or compare or "일반" in q):
            modes.append(("일반 인쇄", "인쇄[0-9]*$"))
        if quiet or not any(w in q for w in ("일반", "표준", "대기")):
            modes.append(("저소음 인쇄", "인쇄.*저소음"))
        if "대기" in q or not any(w in q for w in ("인쇄", "출력", "저소음", "조용", "정숙", "일반", "표준")):
            modes.append(("대기", "대기[0-9]*$"))
        return [(m + " " + label, "소음레벨.*" + m + "[0-9]*/" + pattern)
                for m in metrics for label, pattern in modes]

    if re.search("유선lan|이더넷|무선lan|네트워크|wi-?fi|와이파이", q) and not re.search("휴대폰|연결하고|비밀번호|안돼", q):
        wired = bool(re.search("유선|이더넷", q))
        wireless = bool(re.search("무선|wi-?fi|와이파이", q))
        return [(name, "인터페이스사양>" + pat + "[0-9]*$") for name, pat, wanted in
                (("유선 LAN", "lan", wired or not wireless), ("무선 LAN", "무선lan", wireless or not wired)) if wanted]
    if re.search("양면", q) and not re.search("용지|메시지|비활성|속도", q):
        functions = {"인쇄": "프린터사양>자동양면인쇄", "복사": "복사사양>자동양면복사",
                     "스캔": "스캐너사양>자동양면스캔", "팩스": "팩스사양>.*양면"}
        selected = [m for m in functions if m in q] or list(functions)
        rows = [(m, functions[m]) for m in selected]
        if "인쇄" in selected:
            rows.append(("양면 인쇄 용지", "자동양면인쇄.*용지(크기|종류|유형)"))
        return rows
    if re.search("운영체제|windows|macos|리눅스|윈도우|맥os|크롬os", q):
        platforms = (("Windows", "windows", "windows|윈도우"), ("macOS", "mac", "mac|맥"),
                     ("Chrome OS", "chromeos", "chrome|크롬"), ("Linux", "linux", "linux|리눅스"))
        chosen = [v for v in platforms if re.search(v[2], q)] or platforms
        return [(name, "컴퓨터요구사항사양>" + pat) for name, pat, _ in chosen]
    # 한 행에 여러 조건이 실린 표는 원문의 값과 각주를 함께 생성기에 전달한다.
    # '스캔할 때의 해상도', '몇 dpi로 스캔'도 같은 사양이다. 다른 기능·문장 경계는 넘지 않는다.
    for clause in re.split(r"[?？!.;]", q):
        if re.search("스캔|스캐너", clause) and re.search("해상도|dpi", clause):
            if not re.search("인쇄|출력|복사|팩스", clause) or re.search("(스캔|스캐너)해상도", clause):
                return [("스캔해상도", "스캐너사양>.*해상도")]
    topics = (
        ("방식의프린터|프린터방식|인쇄방식|출력방식|프린터(유형|종류)", "일반사양>(프린터유형|인쇄방법)$", ()),
        ("인쇄속도|출력속도", "인쇄속도", ("단면", "양면")),
        ("온도|습도", "일반사양>" + ("온도" if "온도" in q else "습도"), ("작동", "보관")),
        ("팩스.*너비|팩스.*폭", "팩스사양>", ("스캔너비", "인쇄너비")),
        ("용지함.*용량|용지.*최대몇장|용지함.*몇장", "용지입력.*", ("최대용지용량",)),
    )
    for trigger, topic, conditions in topics:
        if re.search(trigger, q):
            selected = [c for c in conditions if c in q] or conditions
            return [(c, topic + ".*" + c) for c in selected] or [(trigger.split("|")[0], topic)]
    return []

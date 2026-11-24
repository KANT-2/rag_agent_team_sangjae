"""Source and answer criteria for the inkjet Quick Setup Guide (D030BC001-01)."""

DOCUMENT = "QSG-INKJET-CVT830"
CONTACT = ["네트워크 관리자", "무선 액세스 포인트 제조", "라우터 제조", "공유기 제조"]
UP = r"(?:▲|위쪽|위\s*(?:방향|버튼))"
RIGHT = r"(?:▶|오른쪽|우측)"
DOWN = r"(?:▼|아래쪽|아래\s*(?:방향|버튼))"
NEG = r"(?:하지\s*(?:않|말|마)|하지는\s*않|할\s*수\s*없|할\s*필요\s*없|하면\s*안)"
NEXT = ["다음 단계", "다음 설정", "다른 설정", "다음 작업"]
SMALL = ("530", "535", "536", "730", "735")
LARGE = ("830", "835", "930", "935")
DATE_ARROW = r"(?:▲|▼|위쪽|아래쪽|위아래|상하|방향\s*키|화살표)"
# The digit and arrow belong between the initial OK and the final confirmation.
BEFORE_OK = r"(?:(?!\bOK).){0,90}?"
DATE_ENTRY = rf"\bOK(?={BEFORE_OK}{DATE_ARROW})(?={BEFORE_OK}(?:숫자|수치|값)){BEFORE_OK}\bOK"


def _wireless_steps(enable):
    # A Wi-Fi button press is distinct from the menu item called “Wi-Fi 네트워크 찾기”.
    wifi = r"(?:Wi[\s‐‑–-]?Fi|와이파이)(?!\s*네트워크\s*찾기)"
    find = r"(?:Find\s*Network|(?:Wi[\s‐‑–-]?Fi\s*)?네트워크\s*찾기)"
    select = r"(?:선택|골라|고르|고른)"
    name = r"(?:SSID|네트워크\s*이름)"
    key = r"(?:네트워크\s*키|암호|비밀번호)"
    return (rf"{wifi}.{{0,75}}?(?:OK.{{0,24}}?{find}|{find}.{{0,24}}?OK)"
            rf".{{0,100}}?{enable}.{{0,85}}?{name}.{{0,26}}?{select}.{{0,48}}?{key}.{{0,22}}?입력")


def _connected_status():
    # Consume complete negated statuses before searching for an independent success label.
    label = r"(?:(?<![A-Za-z])Connected(?![A-Za-z])|연결됨)"
    negated = (rf"(?:(?<![A-Za-z])(?:not|never)[\s-]+(?:yet\s+)?connected(?![A-Za-z])|"
               rf"{label}(?:\s*[\]”’'\"])?\s*(?:이|가|은|는)?\s*(?:아니|아님|아닌|아닙))")
    return rf"\A(?:(?:{negated})|(?!{negated}).)*?(?!{negated}){label}"


def _groups(rows, ids):
    return [rows["B4-QI-" + item] for item in ids.split()]


def _pages(row, *options):
    def refs(pages):
        return [{"document_id": DOCUMENT, "pdf_page": page} for page in pages]

    row["gold"] = [dict(ref, role="value") for ref in refs(sorted({page for opt in options for page in opt}))]
    row["evidence_sets"] = [refs(option) for option in options]


def _route(group, route):
    """A label may precede a model list or follow it. Do not cross the other route label."""
    adjacent = r"(?:(?!2\s*-\s*[AB]).){0,150}?"
    label = rf"2\s*-\s*{route}"
    return "".join(
        rf"(?=.*(?:{label}(?:는|은|:|\s*→|\s*경로)?{adjacent}T{model}DW|"
        rf"T{model}DW{adjacent}(?:는|은|→|에\s*해당|경로는)\s*{label}))"
        for model in group
    )


def _setup_port_groups():
    side = r"(?:측면|옆면|옆쪽)"
    inside = r"(?:안쪽|내부|안에)"
    return (rf"(?=.*T(?:53|73)\w{{1,3}}[^.;。]{{0,120}}?{side})"
            rf"(?=.*(?:T(?:83|93)\w{{1,3}})[^.;。]{{0,100}}?{inside})")


def _unlisted_models(dcp, mfc):
    """Reject extra model names in a list, allowing a clause explicitly excluding them."""
    dcp_codes = "|".join(dcp)
    mfc_codes = "|".join(mfc)
    exclusion = r"(?![^.;。]{0,28}(?:제외|미포함|범위\s*밖|대상(?:이|은)?\s*(?:아니|아닌|아닙|아님)|포함되지))"
    # Korean particles attach to DW; only an ASCII letter/digit can continue a model code.
    suffix = r"DW(?![A-Za-z0-9])"
    invalid = (
        rf"(?:(?:HL|DCP|MFC)-L\d+[A-Za-z]*|DCP-T(?!(?:{dcp_codes}){suffix})\d{{3}}DW"
        rf"|MFC-T(?!(?:{mfc_codes}){suffix})\d{{3}}DW|(?<![\w-])T(?!(?:{dcp_codes}|{mfc_codes}){suffix})\d{{3}}DW)"
    )
    return invalid + r"(?![A-Za-z0-9])" + exclusion


def apply(rows):
    """Amend the PDF-reading rows in place; safe to reapply when regenerating gold."""
    def change(ids, **fields):
        for row in _groups(rows, ids):
            row.update(fields)

    def forbid(ids, *patterns):
        for row in _groups(rows, ids):
            row["forbid"] = list(dict.fromkeys([*row.get("forbid", []), *patterns]))

    def extra_key(ids, *alts):
        for row in _groups(rows, ids):
            if list(alts) not in row["key_any"]:
                row["key_any"] = [*row["key_any"], list(alts)]

    # Page 1: preparations, cable limits and the model-specific paper-loading paths.
    change("V01", key_any=[["제품 안전 가이드", "안전 안내서", "보호 테이프"]],
           require=r"(?:안전\s*(?:가이드|안내서).{0,30}(?:먼저|읽|확인)|먼저.{0,25}안전\s*(?:가이드|안내서)|(?:테이프|필름).{0,18}(?:제거|벗|떼어|떼고|뗍))")
    forbid("V01 V03", r"(?:필름|테이프).{0,30}(?:남겨|남긴|그대로\s*(?:둡|두)|떼지\s*(?:않|말)|제거하지)")
    forbid("V02 S05", r"(?:포장재|상자|박스).{0,18}(?:폐기(?:합|하세|해도)|버리(?:세요|십시오|면\s*됩)|버려도)",
           r"(?:상자|박스)만\s*(?:필요|보관|남)")
    extra_key("V04", "2-A", "2 A", "모델별", "모델마다", "모델에 따라")
    forbid("V04", r"아무\s*(?:것|경로)|전면.{0,20}(?:없|아니)")
    forbid("V06 S03", r"2\s*(?:m|미터)\s*(?:이상|초과|보다\s*(?:긴|길))")
    forbid("V07 S04", r"크로스(?:형|오버|\s*케이블)?(?:만|을|를|으로).{0,12}(?:사용|가능|권장|쓰|써)",
           rf"(?:스트레이트|직선).{{0,28}}(?:쓸\s*수\s*없|사용{NEG})")
    change("S01", forbid=[_unlisted_models(SMALL + ("830", "835"), ("930", "935"))])
    change("S06", require=_route(SMALL, "A") + _route(LARGE, "B"))
    # Page 2: the fax cord is conditional, country/language selection is model-specific.
    change("V08", key_any=[["팩스"], ["때만", "경우에만", "경우만", "건너", "생략", "필요 없", "연결하지"]])
    forbid("V08 S08", r"팩스.{0,16}(?:사용|쓰)하지\s*않을\s*때에?만|팩스.{0,15}(?:않아도|안\s*써도).{0,16}(?:반드시|연결)",
           r"LINE.{0,15}(?:연결하지|꽂지)|EXT.{0,10}(?:연결|꽂)")
    forbid("V09 S09", r"자동.{0,9}(?:켜지지|안\s*켜)|(?:모든|전)\s*모델.{0,25}(?:반드시|항상)")
    # Page 3: distinguish the easy/manual setup route, and macOS availability.
    change("V10", require=r"(?=.*(?:간편|쉬운|자동).{0,45}setup\.brother\.com)(?=.*(?:수동|직접|제어판).{0,22}(?:6\s*단계|⑥)|.*6\s*단계.{0,20}제어판)")
    forbid("V10", r"간편\s*설정.{0,16}(?:제어판.{0,10}6\s*단계|6\s*단계.{0,10}제어판)")
    change("V11", key_any=[["macOS", "맥"], ["사용할 수 없", "이용할 수 없", "지원하지", "불가", "미지원"]])
    forbid("S10", r"macOS.{0,10}(?:쓸\s*수\s*있|가능|지원됩|사용할\s*수\s*있)|(?:사용할\s*수\s*없|미지원).{0,12}Windows")
    forbid("V28 S11", r"(?:다른|각)\s*장치.{0,15}(?:설치(?:할\s*수\s*없|하면\s*안|하지)|필요\s*없)|첫\s*장치에만")
    change("S12", require=rf"{DOWN}.*?(?:Set\s*up\s*using\s*LCD|LCD를?\s*사용해?\s*설정).*?OK.*?{UP}")
    forbid("S12", rf"(?:Set\s*up\s*\?|설정할까요).{{0,14}}{UP}\s*(?:를|을|→)|(?:마지막|이어지는)\s*메시지.{{0,10}}{DOWN}")
    # Page 4: insertion, automatic filling, cleaning, and the date/time buttons.
    forbid("V13 S41", r"자동.{0,15}(?:않|없|안\s*(?:채|들어))|(?:계속|직접|손으로|반드시)\s*짜(?:야|서)")
    for row in _groups(rows, "V14 S16"):
        row["key_any"] = [["분리", "뺐", "빼", "뺀", "제거"], ["다시 삽입", "다시 꽂", "재삽입", "다시 끼"]]
    forbid("S15 V45", r"수평.{0,13}(?:전에.{0,10}(?:멈|중지)|될\s*필요\s*없|아니어도)")
    forbid("V16", r"청소.{0,12}(?:필요\s*없|생략|건너뛰|하지\s*않고)")
    change("V17", key_any=[NEXT])
    change("S18", key_any=[["초기 잉크 시스템 청소", "초기 청소"], ["몇 분", "수 분", "수분"], NEXT])
    forbid("V17 S18", rf"(?:다음|다른)\s*(?:단계|설정|작업).{{0,12}}(?:진행|수행)?{NEG}",
           r"끝날\s*때까지.{0,20}(?:기다려야|불가)")
    change("V18", reference_answer="LCD 지침에 따라 날짜와 시간을 설정합니다. DCP는 OK를 누르고 ▲/▼로 숫자를 고른 후 OK로 확정합니다.",
           key_any=[["날짜"], ["시간"], ["LCD", "화면", "OK"]],
           require=rf"(?:{DATE_ENTRY}|\A(?!.*DCP)(?=.*(?:LCD|화면))(?=.*(?:설정|맞추|맞춥|입력)).*)")
    change("S19", key_any=[["OK"], ["▲", "위쪽", "위아래", "상하", "방향키", "화살표"],
                            ["▼", "아래쪽", "위아래", "상하", "방향키", "화살표"]], require=DATE_ENTRY)
    forbid("V18 S19", r"(?:좌우|왼쪽.{0,6}오른쪽|◀.{0,6}▶).{0,12}숫자|취소.{0,8}확정")
    # Page 5: the alarms apply only to the two listed MFCs; never accept DCP inclusion.
    forbid("V19 S20", r"(?:DCP(?:-T\d{3}DW)?|모든\s*모델).{0,28}(?:포함해|까지|도\s*(?:해당|지원|표시|설정|펌웨어)|전부|모두\s*표시)",
           r"모든\s*DCP\s*(?:모델)?에\s*해당(?:합|한|됩)")
    forbid("V21 S23", r"청소.{0,24}(?:다시\s*시작하지|반복하지|시작할\s*필요\s*없|필요\s*없)")
    change("S21", require=rf"(?=.*DCP.{{0,25}}시작)(?=.*MFC.{{0,25}}{RIGHT})")
    options = (("1", "None", "없음"), ("2", "A Few", "조금"), ("3", "About Half", r"약\s*절반"), ("4", "Many", "많음"))
    # The Korean and English labels must both belong to the same numbered cell.
    change("S22", require="".join(
        rf"(?=.*(?<!\d){n}(?!\d)[^\d]{{0,18}}{label})" for n, en, ko in options for label in (en, ko)
    ))
    change("S24", require=r"(?=.*DCP.{0,24}정렬\s*확인)(?=.*MFC.{0,24}용지\s*조정)")
    # Page 6: where to connect USB/LAN and where to ask about wireless credentials.
    change("V26", require=_setup_port_groups())
    forbid("S27", r"측면.{0,10}(?:아니|없)|(?:안쪽|내부).{0,8}(?:있|위치)")
    forbid("S28", r"(?:USB|LAN|네트워크)\s*포트.{0,14}(?:외부|측면|옆면)")
    change("V31", key_any=[CONTACT])
    extra_key("S30", *CONTACT)
    forbid("V31 S30", r"(?:관리자|제조업체|제조사).{0,10}(?:아니|아닌|제외|연락하지)|판매점에만")
    # Page 7: mini-display text input and model-specific Wi-Fi actions.
    forbid("V33 S33", r"(?:▲|▼|위쪽|아래쪽).{0,28}(?:수\s*없|누르면\s*안)|(?:좌우|왼쪽.{0,6}오른쪽).{0,8}버튼(?:으로)?만")
    change("V34", require=_connected_status())
    forbid("V39", r"(?:다른|해당)\s*모델.{0,22}(?:따를\s*수\s*없|설치할\s*수\s*없|절차가\s*다)")
    forbid("V42", r"(?:일반\s*)?A4.{0,8}(?:아닌|아니라|사용하지)")
    forbid("V44", r"LINE\s*(?:대신|말고)|LINE.{0,8}(?:연결하지|꽂지)")
    change("V48", require=rf"(?=.*DCP[^.;]{{0,105}}?{UP})(?=.*MFC[^.;]{{0,100}}?{RIGHT})")
    forbid("V48", rf"DCP(?:-T\d+DW)?.{{0,45}}{RIGHT}\s*(?:로|으로)?\s*On|MFC(?:-T\d+DW)?.{{0,55}}{UP}\s*(?:로|으로)?\s*예")
    forbid("V50", r"빠른\s*설정\s*가이드.{0,8}먼저|(?:설치|설정).{0,9}(?:뒤|후).{0,14}안전\s*가이드")
    extra_key("S37", "제품에서 텍스트 입력", "제품에서 문자 입력", "제품의 텍스트 입력")
    forbid("V49 S37 S38", r"온라인\s*사용자\s*설명서.{0,6}(?:아닌|아니라|말고)")
    forbid("S39", r"전화선\s*코드.{0,14}(?:항상|반드시|모든\s*국가).{0,10}(?:포함|동봉)")
    extra_key("S33", "기호", "특수문자")
    extra_key("S33", "숫자")
    change("S40", key_any=[["포함되지", "해당하지", "지원하지", "없습", "빠져", "미포함", "제외", "아니요"]])
    forbid("S42", r"(?:두\s*주소.{0,8}|^)(?:서로\s*)?(?:다릅|다르다|다름)|동일하지|같지\s*않")
    country = r"(?:국가|나라)"
    supply = r"(?:제공|동봉|포함)"
    all_countries = rf"(?:모든|전체)\s*{country}(?:에서?|에는|에서는|에나|마다)?\s*(?:기본(?:으로)?\s*)?"
    forbid("S46", rf"{all_countries}{supply}(?:됩|합|된다|한다|되어\s*있|해\s*드|입니다)",
           rf"일부\s*{country}.{{0,10}}(?:제외되고|빠지고|미제공이고|에만\s*없고)",
           rf"일부\s*{country}.{{0,12}}{supply}(?:되는|된|하는)\s*(?:것|게|건)(?:이|은)?\s*아니라")
    forbid("S47", r"4\s*단계.{0,8}(?:건너|생략)|5\s*단계로\s*바로")
    forbid("S48", r"청소.{0,12}(?:시작하기\s*전|완료되기\s*전|하기\s*전)")
    change("S43", reference_answer="[WLAN을활성화하시겠습니까?]")
    on = r"(?<![A-Za-z])On(?![A-Za-z])"
    dcp_enable = rf"(?:{UP}.{{0,14}}?(?:{on}|설정|활성)|(?:{on}|설정)\s*(?:을|를)?\s*.{{0,8}}?{UP})"
    mfc_enable = rf"(?:{RIGHT}.{{0,14}}?예|예\s*(?:을|를)?\s*.{{0,8}}?{RIGHT})"
    change("S31", require=_wireless_steps(dcp_enable))
    change("S32", require=_wireless_steps(mfc_enable),
           reference_answer="패널 Wi-Fi → OK로 Wi-Fi 네트워크 찾기 → WLAN 활성화에서 ▶로 예 → SSID 선택 → 네트워크 키 입력입니다.")
    for ids, options in (("V29", ((3,), (6,))), ("V43 S36", ((1,), (7,))), ("V40 S07", ((1,), (3,)))):
        for row in _groups(rows, ids):
            _pages(row, *options)
    _pages(rows["B4-QI-S25"], (6,))
    wireless = rows["B4-QI-V30"]
    _pages(wireless, (6, 7), (7,))
    full_dcp, common_steps = wireless["evidence_sets"]
    wireless["answer_paths"] = [
        {"label": "네트워크 선택과 암호 입력", "key_any": [["네트워크 찾기", "Find Network"]],
         "evidence_sets": [common_steps], "required": True},
        {"label": "DCP Wi-Fi 버튼부터 시작", "key_any": [["DCP", "▲", "위쪽"], ["Wi-Fi", "와이파이"]],
         "evidence_sets": [full_dcp]},
    ]
    for row in _groups(rows, "S12 S19 S31"):
        row["contest_scope"] = "mixed"


def apply_contest(rows):
    """Keep the contest question, answer and required model count consistent."""
    changes = {
        "S01": ("DCP-T530DW가 실린 빠른 설정 가이드의 표지에 있는 잉크젯 모델 중 대회 대상 다섯 모델은 무엇인가요?",
                "DCP-T530DW, DCP-T730DW, DCP-T830DW, DCP-T835DW, MFC-T930DW입니다."),
        "S04": ("MFC-T930DW가 실린 가이드에서 유선 고속 이더넷용 케이블 사양과 유선 네트워크를 지원하는 대회 대상 잉크젯 세 모델은 무엇인가요?",
                "10BASE-T/100BASE-TX용 스트레이트형 범주 5 이상 이중 나선 케이블입니다. DCP-T830DW, DCP-T835DW, MFC-T930DW가 해당합니다."),
        "S08": ("DCP-T530DW가 실린 빠른 설정 가이드에서 대회 대상 잉크젯 모델 중 3단계(전화선 코드 연결)를 수행하는 모델과 조건, 콘센트 표시는 무엇인가요?",
                "MFC-T930DW를 팩스로 사용할 때만 전화선을 LINE 콘센트에 연결합니다."),
    }
    for item, (question, answer) in changes.items():
        rows["B4-QI-" + item].update(question=question, reference_answer=answer)
    for row in _groups(rows, "V19 S20"):
        row["reference_answer"] = "대회 대상 중 MFC-T930DW만 해당합니다."
    row = rows["B4-QI-S06"]
    row.update(reference_answer="2-A는 DCP-T530DW와 DCP-T730DW, 2-B는 DCP-T830DW·DCP-T835DW·MFC-T930DW입니다.",
               require=_route(("530", "730"), "A") + _route(("830", "835", "930"), "B"))
    rows["B4-QI-S01"]["forbid"] = [_unlisted_models(("530", "730", "830", "835"), ("930",))]

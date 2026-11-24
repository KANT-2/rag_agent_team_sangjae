"""Source-grounded checks for the two pages of QSG-LASER-CVL2480."""

import re


def _update(rows, ids, *, keys=None, require=None, forbid=(), reference=None):
    for suffix in ids.split():
        if suffix.startswith("V"):
            continue
        row = rows["B4-QL-" + suffix]
        if keys is not None:
            row["key_any"] = [group.split("|") for group in keys]
        if require:
            row["require"] = require
        if forbid:
            row["forbid"] = list(dict.fromkeys([*row.get("forbid", []), *forbid]))
        if reference:
            row["reference_answer"] = reference


def _order(*terms):
    # Menus and numbered steps may be spread over consecutive sentences.
    return r".*?".join("(?:" + term + ")" for term in terms)


def _restart_before_step(first_device, second_device, step):
    pair = rf"(?:{first_device}.{{0,32}}{second_device}|{second_device}.{{0,32}}{first_device})"
    devices_restart = _order(pair, _RESTART)
    # In natural Korean the goal can come first: "7단계를 다시 시도하기 전에
    # 제품과 컴퓨터를 재시작하세요." This describes the same action sequence.
    goal_first = _order(step, r"(?:기\s*전|에\s*앞서|려면|기\s*위해)", devices_restart)
    return rf"(?:{_order(devices_restart, step)}|{goal_first})"


_STEP = {i: rf"(?:{i}\s*단계|단계\s*{i}|\[\s*{i}\s*\]|{i}번\s*단계|{chr(0x245F+i)}|{chr(0x2775+i)})" for i in (3, 7, 8)}
_RESTART = r"(?:재시작|다시\s*(?:시작|켜|켭)|재부팅|껐다.{0,8}켜)"
_ROUTER = r"(?:라우터|공유기|액세스\s*포인트|\bAP\b)"
_PRODUCT = r"(?:프린터|제품|기기|본체|복합기)"
_COMPUTER = r"(?:컴퓨터|PC|피시|피씨)"
_CUT = r"(?:분리|빼|뺀|뺍|뽑|제거)"
_LANGUAGE = r"사용\s*언어"
_INIT = r"초기\s*설정"
_WIFI = r"(?:WLAN|Wi[\s‐‑–-]?Fi|무선\s*LAN)"
_FIND = r"(?:네트워크\s*(?:찾기|검색))"
_AB = "A/B|A-B|A형과 B형|A to B|A형/B형"
_LAN = ["스트레이트|직선", "5 이상|5(이상)|5등급 이상|5 또는 그 이상", "이중 나선|트위스트 페어|연선"]
_LIMIT = r"(?:2\s*(?:m|미터)\s*(?:이하|이내|까지)|최대\s*2\s*(?:m|미터)|2\s*(?:m|미터).{0,12}(?:넘지|초과하지))"
_CABLE_ERROR = (
    r"(?:2\s*(?:m|미터)\s*(?:제한\s*없이|이상(?:이어야|을?\s*권장))|"
    r"(?:[3-9]|[1-9][0-9]+)\s*(?:m|미터).{0,15}(?:권장\s*범위|사용.{0,3}(?:가능|할\s*수)))"
)
_LAN_ERRORS = [
    r"(?:크로스|교차|동축)\s*(?:형|타입|케이블)?(?:을|를)?\s*(?:씁|쓰세|사용(?:해야|합|하세)|권장합)",
    r"(?:카테고리|범주|CAT)\s*[1-4](?:만|부터|\s*이상)",
]
_SKIP_INSTALL = (
    r"(?:설치(?:를)?\s*(?:생략|건너뛰)|설치할\s*필요(?:도|가|는)?\s*없|"
    r"설치하지\s*(?:않|마|말)|7\s*단계(?:를|로)?\s*(?:생략|건너뛰|돌아갈\s*필요.{0,4}없))"
)
_INSTALL_BEFORE_RETURN = r"(?:소프트웨어|프로그램|드라이버).{0,16}설치(?:한|를\s*마친|를\s*끝낸)\s*(?:뒤|후|다음).{0,10}7\s*단계"
_SAVE = r"(?:상자|박스|포장재).{0,12}(?:버리세요|버립|버려도\s*(?:됩|되|좋))"
_ROUTER_CONTACT = "네트워크 관리자|네트워크 관리 담당자|시스템 관리자|라우터 제조|공유기 제조|액세스 포인트 제조|장비 제조|AP 제조"
_ARROWS = ["▲|위쪽|위 화살표|위아래|상하|방향키", "▼|아래쪽|아래 화살표|위아래|상하|방향키"]
_STEP_KEYS = {i: f"{i}단계|단계 {i}|[{i}]|{i}번 단계|{i}으로|{i}로" for i in (3, 7, 8)}
_PRINT = ["인쇄|프린트|출력", "스캔|스캐닝"]
_NO_SCAN = r"스캔(?:은|을|이|도)?\s*(?:사용할\s*수\s*없|(?:지원|제공)하지\s*않|불가|불가능|안\s*(?:됩|되))"
_PACK = ["토너 카트리지|토너카트리지", "드럼 유니트|드럼 유닛|드럼", "전원 코드|전원 케이블", "빠른 설정 가이드", "제품 안전 가이드"]
_ALL_COUNTRIES = r"(?:모든|각)\s*국가.{0,20}(?:동일|같아야|반드시\s*(?:같|동봉)|판매(?:됩|합))"


_COVER = {
    "HL": ["L2464DW", "L2480DW"],
    "DCP": ["L2605DW", "L2600D", "L2625DW", "L2640DW", "L2680DW"],
    "MFC": ["L2800DW", "L2805DW", "L2806DW", "L2820DW", "L2861DW",
            "L2885DW", "L2886DW", "L2880DW", "L2880DWXL", "L2920DW"],
}
_TARGET = {"HL": ["L2464DW"], "DCP": ["L2605DW", "L2640DW"], "MFC": ["L2805DW", "L2885DW"]}

# Previously shipped guards for these same questions. Include their meaning in
# this transformation so regenerating from an already corrected table cannot
# accidentally accumulate obsolete, broader versions of an expression.
_INITIAL_FORBIDS = {
    "V02": [r"(?:분리|제거)하지\s*(?:않(?!으면|을\s*경우)|마)|안\s*(?:빼|떼)"],
    "V04": [r"(?:제거|분리)하지\s*(?:않(?!으면|을\s*경우)|마)|안\s*(?:떼|벗)"],
    "V05": [r"보관하지\s*(?:않[습는]|마)|(?:상자|포장재).{0,10}버려도\s*(?:됩|되)"],
    "V07": [r"(?:조절|조정)하지\s*(?:않(?!으면|을\s*경우)|마)"],
    "V09": [r"2\s*(?:미터|m)\s*(?:이상|초과)(?:입니|이어야|만\s*(?:사용|권장)|(?:의)?\s*(?:케이블을?\s*)?(?:사용해야|권장))"],
    "V42": [r"(?:모든|무선이\s*아닌)\s*모델(?:에서|도)?\s*(?:설정해야|해야)"],
}


def _model_lists(rows, models, contest=False):
    for suffix, series in [("S01", list(models)), ("S26", ["HL"]), ("V49", ["HL"]),
                           ("S27", ["DCP"]), ("S28", ["MFC"])]:
        if suffix.startswith("V"):
            continue
        row = rows["B4-QL-" + suffix]
        names = [f"{prefix}-{model}" for prefix in series for model in models[prefix]]
        short = [name.split("-")[-1] for name in names]
        # A suffix boundary distinguishes L2880DW from L2880DWXL. Expand the
        # prefix for the answer, but accept the guide's slash-separated notation.
        quoted = [re.escape(code) + r"(?![A-Z0-9])" for code in short]
        code_pattern = r"(?:[LT]\d{3,5}[A-Z]{0,4})(?![A-Z0-9])"
        allowed = "|".join(quoted)
        missing = (
            rf"(?:{allowed})(?:도|는|은|가|이)?\s*(?:기본형(?:은)?|모델(?:은)?|가이드에서|표지에서)?\s*"
            r"(?:제외(?:됩|입|된)|포함되지|표지에\s*실리지)"
        )
        # A qualified contrast ("the guide also lists X, but it is outside the
        # competition") does not assert that X belongs to the requested list.
        excluded = r"(?:은|는|이|가)?\s*(?:대회\s*)?(?:대상|범위)?\s*(?:밖|외|에서\s*제외|이?\s*아[닌니])"
        wrong = [missing]
        for prefix in _COVER:
            codes = tuple(models.get(prefix, [])) if prefix in series else ()
            matches = "|".join(re.escape(code) + r"(?![A-Z0-9])" for code in codes)
            unknown = rf"(?!(?:{matches}))" if matches else ""
            wrong.append(rf"(?<![A-Z0-9]){prefix}\s*-\s*{unknown}{code_pattern}(?!{excluded})")
        # Replacing (rather than appending) drops the PDF-specific model allowlist.
        row["forbid"] = wrong
        if suffix == "V49":  # "Is there an HL model?" — one example suffices.
            row["require"] = allowed
            row["key_any"] = [short]
        else:
            row["require"] = "".join(f"(?=.*{pat})" for pat in quoted)
            row["key_any"] = [[code] for code in short]
        if contest:
            category = "레이저" if suffix == "S01" else series[0]
            if suffix == "V49":
                row["question"] = "이 빠른 설정 가이드에 있는 대회 대상 모델 중 HL로 시작하는 제품도 있나요?"
            else:
                row["question"] = f"이 가이드 표지 모델 중 대회 대상인 {category} 모델 {len(names)}종은 무엇인가요?"
            row["reference_answer"] = ", ".join(names) + "입니다."


def apply(rows):
    """Apply PDF-mode repairs to rows indexed by question_id; safe to repeat."""
    def set_(ids, **settings):
        _update(rows, ids, **settings)

    for qid, row in rows.items():
        if qid.startswith("B4-QL-"):
            row.pop("forbid", None)
            if qid[6:] in _INITIAL_FORBIDS:
                row["forbid"] = list(_INITIAL_FORBIDS[qid[6:]])

    # Page 1 — supplied items, packing material, toner and paper.
    set_("V01", keys=_PACK, forbid=[r"USB\s*(?:선|케이블).{0,20}(?:동봉(?:됩|되어|됩니다)|반드시\s*(?:동봉|포함))"])
    set_("S03", keys=[*_PACK, "국가|나라"], forbid=[_ALL_COUNTRIES])
    set_("V02 S07", forbid=[r"(?:주황색|오렌지색).{0,16}(?:그대로\s*두|제거.{0,4}필요.{0,4}없|분리할\s*필요.{0,4}없)", r"빼지\s*(?:않|마|말)"])
    set_("V03 S08", keys=["단단히|단단하게|확실히|힘을 주어|끝까지 밀어|꽉 눌러|꾹 눌러"],
         forbid=[r"(?:단단히|단단하게|확실히).{0,8}(?:누르지\s*(?:마|말|않[습는])|누르면\s*안|밀어\s*넣지\s*(?:마|말|않[습는]))", r"느슨하게\s*(?:걸|올려|넣)"])
    set_("V04", forbid=[r"(?:장치|제품|본체|소모품).{0,15}(?:테이프|필름).{0,10}(?:그대로\s*(?:두|둡)|남겨\s*두)"])
    set_("V05 S05", forbid=[_SAVE])
    set_("V06", keys=["최대 표시|한계선|표시선|이 표시|최대선|표시"], require=r"(?:초과하지|넘(?:지|기지)|이하|이내|까지|아래|넘으면\s*안|높아지지\s*않)")
    set_("V07 S09", forbid=[r"(?:조정대|가이드).{0,22}(?:맞추지\s*(?:마|말)|손대지.{0,4}그대로|최대\s*폭으로\s*고정)"])
    set_("S09", keys=["용지 조정대|용지 가이드|종이 가이드", "초과하지|넘지|넘기지|이하|표시까지"])
    set_("V08 S30", forbid=[r"(?:구입|구매|준비)(?:할\s*필요(?:가|는)?\s*없|하지\s*않아도)|케이블.{0,12}(?:모두\s*)?기본\s*(?:제공|동봉)"])
    set_("S30", keys=["인터페이스|연결 방식|USB|LAN|유선 네트워크", "구입|구매|준비|사야|사세요"])
    set_("V09", keys=["2m|2미터", "USB 2.0", _AB], require=_LIMIT, forbid=[_CABLE_ERROR])
    set_("V10", keys=_LAN, forbid=_LAN_ERRORS)
    set_("S04", keys=["USB 2.0", _AB, *_LAN], require=_LIMIT, forbid=[_CABLE_ERROR, *_LAN_ERRORS])

    # Pages 1–2 — power, region, language and fax connector.
    set_("V11", keys=["화면 지침|화면의 지침|화면 안내|화면의 안내|화면에 따라|화면에 표시|LCD의 안내|LCD 지침|LCD 안내"],
         forbid=[r"(?:화면.{0,8}(?:지침|안내)).{0,5}무시|(?:언어|국가)\s*설정.{0,12}무조건\s*건너"])
    touch = _order(r"설정", r"모든\s*설정", _INIT, _LANGUAGE)
    lcd = _order(r"메뉴", _INIT, _LANGUAGE)
    set_("V12", require=_order(_INIT, _LANGUAGE))
    set_("V13", require=rf"(?=.*(?:{lcd}))(?=.*(?:{touch}))", forbid=[r"(?:터치.{0,20}중지/나가기|둘은\s*같습)"])
    set_("S11", require=touch)
    set_("S12", require=_order(r"메뉴", _INIT, _LANGUAGE, r"중지/나가기|Stop/Exit"),
         forbid=[r"OK.{0,12}(?:끝에|마지막에)\s*한\s*번만"])
    skip_fax_errors = [r"(?:팩스.{0,13}(?:쓰지\s*않|안\s*쓰|미사용).{0,8}(?:아도|어도)\s*.{0,14}전화선.{0,10}(?:연결해야|필수)|7\s*단계.{0,10}갈\s*수\s*없)",
                       r"(?:HL|DCP).{0,25}(?:반드시|모두|전부).{0,10}(?:전화선|연결)|전화선.{0,16}(?:연결한\s*뒤에만|연결해야\s*7)"]
    set_("V14 V44 S45", keys=[_STEP_KEYS[7]], forbid=skip_fax_errors)
    set_("V15", keys=["MFC"], forbid=[*skip_fax_errors, r"MFC.{0,15}(?:HL|DCP).{0,15}(?:연결합|연결해야|해당합)",
                                       r"MFC\s*(?:모델)?(?:에서도|에서는|에는|은|는)?\s*전화선\s*연결.{0,4}필요하지\s*않"])
    set_("S13", keys=["MFC", _STEP_KEYS[7]], forbid=skip_fax_errors)
    set_("S10", keys=["전원 코드|전원 케이블|전원선", "전원을 켜|전원을 켭|전원 켜|전원 켬", "초기 설정|최초 설정", "모델|제품에 따라|필요한 경우"])
    set_("V36", keys=[_STEP_KEYS[3]], forbid=[r"전원\s*코드.{0,5}먼저.{0,10}(?:연결|꽂).{0,14}(?:토너|드럼)"])
    set_("V37", forbid=[r"(?:중지/나가기|Stop/Exit).{0,8}(?:누르면\s*안|누르지\s*(?:말|마|않))"])
    set_("V38 S34", forbid=[r"(?:홈|집\s*모양).{0,12}(?:아니라|건드리지|누르지\s*(?:마|말|않)|누르면\s*안)"])
    set_("S33", require=_order(r"4\s*단계", r"초기\s*설정") + r"|" + _order(r"초기\s*설정", r"4\s*단계"),
         forbid=[r"5단계.{0,8}초기\s*설정.{0,8}(?:때만|에서만|에만)"])

    # Page 2 — software installation and the two branches of the troubleshooting diagram.
    setup_denial = r"setup\.brother\.com.{0,30}(?:제공하지\s*않|다운로드.{0,6}불가|설치할\s*수\s*없)"
    set_("V16 S14", forbid=[setup_denial])
    unsupported_interface = r"(?:유선|USB|무선)(?:\s*네트워크)?(?:는|은|만)?\s*.{0,12}(?:지원하지\s*않|지원(?:되는)?\s*연결\s*방식에서\s*제외)"
    set_("V17 S14", forbid=[unsupported_interface])
    set_("V18", forbid=[rf"(?:{_RESTART}).{{0,6}}(?:하지\s*(?:않[습는]|말|마)|필요(?:가|는)?\s*없)"])
    device_keys = ["제품|프린터|기기|본체|복합기", "컴퓨터|PC|피시", "재시작|다시 시작|재부팅|다시 켜|껐다", _STEP_KEYS[7]]
    wrong_restart = [rf"{_COMPUTER}.{{0,12}}(?:재시작|재부팅)할\s*필요.{{0,4}}없",
                     r"(?:재시작\s*없이|재시작.{0,7}(?:생략|할\s*필요.{0,4}없)|공장\s*초기화.{0,5}(?:합니다|하세요))",
                     rf"{_STEP[7]}.{{0,7}}(?:건너뛰|생략)"]
    computer_retry = _restart_before_step(_PRODUCT, _COMPUTER, _STEP[7])
    set_("V19", keys=device_keys, require=computer_retry, forbid=wrong_restart)
    set_("S15", keys=["라우터|공유기|액세스 포인트|AP", *device_keys], forbid=wrong_restart,
         require=_order(_ROUTER, _RESTART, computer_retry))
    set_("V20 S16", keys=["케이블|USB 선|랜선", *device_keys],
         require=_order(_CUT, _RESTART, _STEP[7]), forbid=wrong_restart)
    support_denial = (
        r"support\.brother\.com(?:에는?[^.!?\n]{0,14}(?:없고|없습)|(?:을|은|이|에)?\s*"
        r"(?:대신|말고|아니라|방문하지\s*(?:않|말|마)))|(?:FAQ|문제\s*해결).{0,8}(?:열지\s*말|보지\s*말)"
    )
    set_("V21 S17 S24", forbid=[support_denial])
    set_("S17", keys=["support.brother.com", "FAQ|자주 묻는 질문", "문제 해결|트러블슈팅"])
    set_("S24", reference="무선 설정이 계속 실패하면 support.brother.com을 방문합니다.")
    set_("V22", forbid=[r"(?:네트워크\s*키|암호|비밀번호).{0,12}(?:필요.{0,4}없|몰라도|확인하지\s*않아도)"])
    bad_contact = [r"(?:제조업체|제조사|관리자).{0,14}(?:알\s*수\s*없으므로|문의하지\s*말|아니라\s*오직)", r"(?:토너|잉크)\s*(?:판매점|제조업체).{0,8}문의"]
    set_("V23", keys=[_ROUTER_CONTACT], forbid=bad_contact)
    set_("S18", keys=["SSID|네트워크 이름", "네트워크 키|암호|비밀번호", _ROUTER_CONTACT], forbid=bad_contact)
    set_("V24 S19", keys=["Wi-Fi 네트워크 찾기|무선 네트워크 찾기|와이파이 네트워크 찾기"],
         forbid=[r"네트워크\s*찾기.{0,12}(?:대신|선택하면\s*안|누르지\s*(?:말|마))"])
    set_("V25 S20", require=_order("메뉴", r"네트워크(?!\s*찾기)", _WIFI, _FIND))
    arrow_action = r"(?:길게|누른\s*채|반복|여러\s*(?:번|차례)|계속\s*눌|누르고\s*있)"
    set_("V26 S21", keys=_ARROWS, require=arrow_action,
         forbid=[r"(?:▲|▼|화살표).{0,18}(?:동시에|함께)\s*(?:한\s*번|눌)"])
    set_("S21", keys=[*_ARROWS, "공백|스페이스", "숫자|0~9", "대문자|대소문자", "소문자|대소문자", "특수문자|기호"],
         forbid=[r"(?:영문|특수문자|공백|숫자).{0,10}(?:입력할\s*수\s*없|제외(?:됩|입)|입력\s*불가)"])
    set_("V27", forbid=[r"연결됨.?.{0,10}(?:뜨지|표시되지|아니라)"])
    set_("V28 S48", keys=[_STEP_KEYS[7], "소프트웨어|프로그램|드라이버"], forbid=[_SKIP_INSTALL, _INSTALL_BEFORE_RETURN])
    set_("S22", keys=["연결됨", _STEP_KEYS[7], "소프트웨어|프로그램|드라이버"], forbid=[_SKIP_INSTALL, _INSTALL_BEFORE_RETURN])
    retry_keys = ["라우터|공유기|액세스 포인트|AP", "제품|프린터|기기|본체|복합기", _STEP_KEYS[8], "재시작|재부팅|다시 시작|다시 켜"]
    set_("V29 S23", keys=retry_keys, require=_restart_before_step(_PRODUCT, _ROUTER, _STEP[8]),
         forbid=[rf"{_PRODUCT}.{{0,8}}{_RESTART}.{{0,3}}하지\s*않", rf"{_STEP[8]}.{{0,5}}건너뛰"])
    set_("S36", keys=[_STEP_KEYS[8]], forbid=[r"(?:7\s*단계|재시도).{0,12}생략.{0,10}8\s*단계|재시작하자마자.{0,35}직행"])
    rows["B4-QL-S36"]["question"] = "7단계에서 무선 라우터와 제품·컴퓨터를 재시작하고 연결을 다시 시도해도 실패하면 몇 단계로 이동하나요?"

    # Locations, scope and short factual lookups.
    set_("V30 S25", forbid=[r"앞면.{0,8}(?:찾습니다|찾으세|표시(?:됩|되어\s*있)|적혀\s*있)|(?:뒷면|후면).{0,8}(?:없습|없고|표시되지)",
                             r"(?:뒷면|후면)(?:에|에서)?\s*(?:표시된|적힌|기재된)\s*(?:것이|게)\s*아[닌닙니]"])
    set_("V31 S25", forbid=[r"(?:변경|바꾸).{0,12}(?:권장하지\s*않|하면\s*안|필요.{0,4}없)|출고\s*상태.{0,6}유지"])
    rows["B4-QL-S25"]["question"] = rows["B4-QL-S25"]["question"].replace("2페이지 하단", "2페이지 7단계 오른쪽")
    set_("V32 S02", forbid=[r"MFC-L2885DW.{0,16}(?:제외|아니라|틀렸)|(?:HL|DCP|MFC)-L(?!2885DW)\d+[A-Z]+.{0,5}(?:대표|기준)"])
    set_("V33 V40", forbid=[_ALL_COUNTRIES, r"모든\s*(?:모델이|제품이)\s*모든\s*국가.{0,8}판매"])
    set_("V34 S06", forbid=[r"제품\s*안전\s*가이드.{0,20}(?:나중에|다음에\s*읽)|빠른\s*설정\s*가이드.{0,6}먼저\s*(?:읽|보|보고)"])
    set_("V35 S42", forbid=[r"support\.brother\.com/manuals.{0,25}(?:없고|아니라|제공하지\s*않)"])
    set_("V39", keys=["케이블", "모델|제품"], forbid=[r"(?:모든\s*모델|모든\s*제품|모델에\s*관계없이).{0,28}(?:같은|동일한)\s*케이블",
                                                  r"(?:케이블|연결\s*방식).{0,8}모델과\s*무관"])
    set_("V41", forbid=[r"(?:표|기록\s*칸).{0,4}(?:없습|없고|제공되지)"])
    set_("V42 S37", forbid=[r"유선\s*전용.{0,15}(?:필수|적용됩|해야)|무선\s*모델.{0,5}제외한"])
    set_("V43 V48 S35", keys=_PRINT, forbid=[_NO_SCAN])
    set_("V45", forbid=[r"(?:뒤쪽|후면|뒷면).{0,12}(?:넣|삽입|장착)"])
    set_("V46", keys=_ARROWS, forbid=[r"(?:▲|▼|화살표).{0,14}항목을\s*확정|OK.{0,7}(?:위아래|상하).{0,6}움직"])
    set_("V47", reference="먼저 케이블을 뺍니다.", forbid=[r"(?:뽑으면|빼면)\s*안|케이블.{0,6}(?:꽂은\s*채|분리하지\s*말)"])
    set_("V50", forbid=[r"Pwd.{0,6}(?:아니라|아닙|아니고)|PIN.{0,6}(?:표기됩|적혀)"])
    set_("S29", forbid=[r"SSID(?:\s*[(（:=]|\s*(?:는|란|가|는\s*곧))\s*(?:암호|비밀번호)|네트워크\s*키(?:\s*[(（:=]|\s*(?:는|가|란))\s*네트워크\s*이름"])
    set_("S31", forbid=[r"(?:무선\s*전용|유선\s*미지원).{0,22}(?:필요합니다|사용해야|해당합니다)"])
    set_("S32", keys=[_STEP_KEYS[3], "코드|케이블", "버튼|전원을 켜|전원 켜|전원을 켬"],
         require=r"(?=.*(?:뒤쪽|후면|뒷면).{0,22}(?:코드|케이블))(?=.*(?:앞쪽|전면|앞면).{0,24}(?:버튼|전원을\s*켬|전원을\s*켜))")
    set_("S38", forbid=[r"네트워크\s*키.{0,18}(?:목록에서\s*선택|선택한\s*(?:뒤|후))|SSID.{0,7}(?:암호로|비밀번호로)\s*입력"])
    set_("S39 S47", forbid=[r"1\s*(?:쪽|페이지).{0,9}(?:아닌|아니라|없고)|2\s*(?:쪽|페이지).{0,5}에만"])
    set_("S40", forbid=[r"언어\s*코드(?:는|가)?\s*[:=]?\s*KOR(?![A-Z])|국가\s*코드(?:는|가)?\s*[:=]?\s*KO(?![A-Z])",
                        r"KOR(?:은|이|는)\s*언어\s*코드|(?<![A-Z])KO(?:은|가|는)\s*국가\s*코드"])
    set_("S41", forbid=[r"(?:Brother\s*Industries.{0,30}(?:표기는\s*없|아니라)|(?:19|20)(?!23)\d\d년.{0,12}(?:저작물|저작권))"])
    set_("S43", forbid=[r"(?:공백|스페이스).{0,16}(?:제외|포함되지|없습니다|입력할\s*수\s*없)"])
    set_("S44", forbid=[rf"{_COMPUTER}.{{0,8}}{_RESTART}.{{0,3}}하지\s*않"])
    set_("S46", forbid=[r"소모품.{0,20}(?:떼지|제거하지|분리하지)\s*(?:마|말|않)"])
    set_("S49", forbid=[r"(?:OK|확인).{0,8}(?:사용하지\s*않|누르지\s*않|아니라)"])
    set_("S50", keys=["8단계|8개|여덟 단계|여덟 개"],
         forbid=[r"(?:총|모두|마지막은)\s*(?!8\s*단계)\d+\s*단계|(?:9|10)\s*단계.{0,6}(?:있어|까지)"])
    # The document ends on page 2 at numbered step 8. This page alone supports
    # the total; page 1 alone stops at step 4.
    rows["B4-QL-S50"]["evidence_sets"] = [[{"document_id": "QSG-LASER-CVL2480", "pdf_page": 2}]]
    _model_lists(rows, _COVER)


def apply_contest(rows):
    """Use the target-model cover lists for the separately worded contest edition."""
    _model_lists(rows, _TARGET, contest=True)

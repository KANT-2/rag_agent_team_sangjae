"""Source-grounded rules for the laser manual's 50 specific questions.

Page numbers are PDF indices. Alternatives below are complete evidence paths.
Source model groups and contest model groups are applied separately.
"""

DOC = "MAN-LASER-CVL2508"


def row(rows, number):
    return rows[f"B4-ML-S{number:02d}"]


def evidence(record, *alternatives):
    def citation(page):
        return {"document_id": DOC, "pdf_page": page}

    record["evidence_sets"] = [[citation(p) for p in path] for path in alternatives]
    record["gold"] = [dict(citation(p), role="value")
                      for p in sorted({p for path in alternatives for p in path})]


def require(record, *patterns):
    # The graders use raw Unicode text with IGNORECASE and DOTALL.
    # Each independently required fact may appear anywhere in the answer.
    record["require"] = r"\A" + "".join(rf"(?=.*?(?:{p}))" for p in patterns)


def before(label, value, competing, limit=100):
    """Value after a label, without crossing another label/value from the same table."""
    return rf"(?:{label})(?:(?!(?:{competing})).){{0,{limit}}}?(?:{value})"


def reject(record, *patterns):
    record["forbid"] = list(dict.fromkeys([*record.get("forbid", ()), *patterns]))


def keys(record, *groups):
    record["key_any"] = [group.split("|") for group in groups]


def add(record, *groups):
    record["key_any"] = [*record["key_any"], *(g.split("|") for g in groups
                        if g.split("|") not in record["key_any"])]


REFERENCE = {
    5: "호주·뉴질랜드는 TN2530 약 1,200매, TN2530XL 약 3,000매, TN2530XXL 약 5,000매입니다. XXL은 MFC-L2880DW/L2880DWXL/L2920DW용입니다. 인도 TN2570·TN2570XL과 기타 국가 TN2560·TN2560XL은 각각 약 1,200·3,000매이며 XXL 항목이 없습니다. 모두 ISO/IEC 19752 기준 A4/Letter 단면입니다.",
    10: "표준 용지함은 60~163g/m², 80g/m² 일반지 기준 최대 250매입니다. 수동 급지 슬롯은 60~230g/m² 용지를 한 장씩 넣습니다. 표준 용지함 무게 행의 각주는 105g/m² 이상이면 뒤 커버를 열고 페이스업 배지하라고 합니다.",
    14: "HL-L2464DW와 DCP-L2605DW의 일반 인쇄는 약 440W·48dB(A), 나머지는 470W·49dB(A)입니다. 저소음 인쇄는 두 그룹 모두 270W·44dB(A)이며 전력은 25°C 기준입니다.",
    15: "퓨저 유니트의 작동 불량 또는 과열입니다. 버튼식 MFC-L2800DW/L2805DW는 수신 팩스를 보존하려면 먼저 다른 팩스나 PC로 전송합니다. 전원 버튼을 길게 눌러 끄고 몇 초 후 켠 뒤 제품을 15분 동안 공전 상태로 둡니다.",
    18: "제품의 메모리가 꽉 찼을 때 뜹니다. 화면의 버튼을 누른 뒤 예전에 저장한 보안 인쇄 데이터를 삭제합니다.",
    20: "잘못된 토너는 기기에 맞지 않는 카트리지이므로 맞는 공급 제품 코드로 교체합니다. 감지 불가는 드럼이나 토너를 인식하지 못한 것이고, 토너 없음은 토너 또는 어셈블리를 바르게 장착하지 않은 것입니다. 둘 다 어셈블리를 빼고 토너를 드럼에서 분리했다가 다시 끼워 재설치합니다. 토너 없음이 계속되면 새 토너로 교체합니다.",
    21: "먼저 기지국 ID를 설정합니다. L2800DW/L2805DW는 메뉴 → 서비스 → 데이터 전송 → 팩스 전송 → 대상 번호 → 시작입니다. 터치 모델은 설정 → 모든 설정 → 서비스 → 데이터 전송 → 팩스 전송 → 번호 → 팩스 시작입니다.",
    23: "DNS를 사용하거나 NetBIOS 이름을 활성화하면 https://SharedPrinter처럼 이름으로 접속합니다. NetBIOS 이름을 활성화했을 때는 https://brn123456abcdef처럼 노드 이름도 가능합니다. NetBIOS 이름은 네트워크 구성 보고서에 있습니다.",
    24: "에뮬레이션 표에 지정된 9종은 PCL6, BR-Script3, PDF 1.7을 지원합니다. HL-L2464DW와 MFC-L2800DW/L2820DW는 이 목록에 없습니다. Windows용 BR-Script3는 PostScript 3 언어를 에뮬레이션해 PostScript 데이터를 인쇄합니다.",
    27: "웹 관리의 관리자 → 사용자 제한 기능에서 Secure Function Lock을 선택합니다. 그룹별 기능과 매수 제한을 설정하고 사용자·암호를 등록해 그룹을 배정합니다. 공개 모드 행은 로그인하지 않은 사용자의 권한입니다. MFC-L2885DW/L2920DW에서 기존 등록 IC 카드를 NFC에 대고 사용자 ID → 카드 등록 → 새 ID 카드를 NFC에 대고 OK를 누릅니다.",
    28: "MFC-L2920DW의 웹 관리에서 관리자 → 사용자 제한 기능 → Active Directory 인증 또는 LDAP 인증을 선택해 전송합니다. AD는 서버 주소·도메인과 인증 방식을, LDAP는 서버 주소·포트와 검색 루트 등을 설정합니다. 제어판에서 AD는 도메인·ID·암호, LDAP는 사용자 ID와 암호를 입력해 인증 후 설정을 변경합니다.",
    29: "웹 관리의 인증서 메뉴에서 자체 서명 인증서를 생성하거나 CSR을 생성해 CA에 제출한 후 CA가 돌려준 인증서를 장치에 설치합니다. 서명한 PDF는 제품과 컴퓨터에 인증서를 설치하고 관리자 → 서명된 PDF에서 인증서를 선택해 전송합니다.",
    30: "MFC-L2920DW의 웹 기반 관리에서 네트워크에 인쇄 로그 저장을 켜고 CIFS 폴더·파일과 인증 정보를 지정합니다. 저장 오류 감지 시 인쇄 취소 또는 로그를 무시하고 인쇄하는 동작을 고릅니다. Secure Function Lock 3.0을 켜면 복사·수신 팩스·Web Connect Print에 등록된 사용자 이름이 기록됩니다.",
    31: "감지 허용을 켜면 제품에 글로벌 IP 주소가 할당될 때 경고가 표시됩니다. 별도로 액세스 거부를 켜면 글로벌 IP를 가진 장치에서 수신하는 작업을 제한합니다.",
    32: "웹 관리의 관리자 → 날짜 및 시간에서 시간대 확인 후 SNTP 서버와 동기화를 선택해 전송합니다. 이때 동기화되는 값은 인증용 시각입니다. 네트워크 → 네트워크 → 프로토콜에서 SNTP를 활성화하고 전송한 뒤 기기를 재시작합니다. 고급 설정에서 자동 또는 정적 서버 주소, 포트와 동기화 간격을 설정합니다.",
    35: "지연된 팩스는 메모리에 문서를 저장했다가 지정한 시각에 전송합니다. I-Fax는 TIFF-F를 이메일 첨부물로 인터넷을 통해 송수신합니다. 서버로 팩스 전송은 스캔한 문서를 네트워크로 팩스 서버에 보내고 서버가 전화선으로 상대방에게 발송합니다.",
    37: "광학 해상도는 스캐너 유리 1200×1200dpi, ADF 600×600dpi이고 보간은 최대 19200×19200dpi입니다. Windows 10/11 WIA 드라이버는 최대 1200×1200dpi이며 Brother 스캐너 유틸리티에서 최대 19200×19200dpi를 선택할 수 있습니다. 컬러는 입력 30비트·출력 24비트, 회색조는 입력 10비트·출력 8비트입니다.",
    40: "제품 안팎을 닦을 때 가연성 물질, 스프레이, 알코올이나 암모니아가 든 유기 용제·액체는 쓰지 않습니다. 터치스크린 LCD도 에탄올 등 액체 세제를 피하고 보풀이 없는 부드러운 마른 천으로 닦습니다.",
    47: "피크는 약 920W, 대기는 약 43W, 절전은 약 4.1W, 꺼짐은 약 0.08W입니다. 최대 절전은 2줄 LCD 그룹(HL-L2464DW, DCP-L2605DW/L2640DW, MFC-L2800DW/L2805DW) 약 0.6W, 다른 터치스크린 모델 그룹은 약 0.7W입니다.",
}


def apply(rows):
    g = {n: row(rows, n) for n in range(1, 51)}
    for n, answer in REFERENCE.items():
        g[n]["reference_answer"] = answer

    g[29]["question"] = g[29]["question"].replace(
        "CA의 CSR(인증서 서명 요청) 설치", "CSR(인증서 서명 요청) 생성 및 CA 발급 인증서 설치")

    for n, paths in {
        8: [(520,), (511,)], 9: [(521, 522, 523), (523, 524, 525, 526)],
        11: [(625, 448), (625, 445)], 15: [(444,), (448,)], 17: [(444,), (448,)],
        23: [(617,), (349,), (351,)], 27: [(387, 389, 391)], 31: [(409, 410)],
        39: [(628, 629)], 43: [(442,), (446,)], 44: [(442,), (446,)], 49: [(511,), (514,)],
    }.items():
        evidence(g[n], *paths)

    # For a partial answer, only claims actually made need supporting pages.
    # LCD disassembly, position mapping and swab/reassembly are on 521–523.
    # On the touch panel, disassembly and reassembly each has its own page.
    def drum_path(label, terms, touch_pages):
        return {"label": label, "key_any": [terms], "evidence_sets": [
            [{"document_id": DOC, "pdf_page": p} for p in path]
            for path in ((521, 522, 523), touch_pages)]}

    g[9]["answer_paths"] = [
        drum_path("확인지 위치 확인과 청소", ["면봉"], (523, 525)),
        drum_path("어셈블리 꺼내기·토너 분리", ["분리", "빼서", "빼고", "빼낸", "꺼내", "꺼낸", "꺼냅"], (523, 524, 525)),
        drum_path("청소 후 재장착", ["재장착", "다시 장착", "다시 삽입", "다시 넣", "다시 설치", "다시 끼"],
                  (523, 525, 526)),
    ]

    # Explicit model groups are indispensable for model-to-specification questions.
    add(g[1], "L2605DW|나머지|그 외", "L2885DW|나머지|그 외")
    require(g[1], r"128\s*MB.{0,100}?2464|2464(?:(?!256).){0,100}?128\s*MB")
    require(g[2], *display_groups(3))
    require(g[3], before(r"범용\s*인쇄|Universal\s*Print", "2920", "2885"),
            r"NFC(?:(?!범용|Universal).){0,60}2885|2885(?:(?!범용|Universal).){0,50}NFC")
    # The key for DW alone would otherwise also match the different DWXL model.
    require(g[4], r"2880DW(?!XL)")
    require(g[5], *supplies("TN25"))
    # Every explicit cartridge yield must agree, even if another region also
    # supplied the correct number elsewhere in the same answer.
    reject(g[5], r"(?<![\d,])(?!(?:1,?200|3,?000|5,?000)\s*(?:매|장|페이지))"
                 r"\d[\d,]*\s*(?:매|장|페이지)",
           r"TN25[367]0XL(?!X)\s*(?:은|는|:|=)?\s*(?:약\s*)?(?:1,?200|5,?000)\s*(?:매|장|페이지)",
           before(r"인도|기타\s*(?:국가|지역)|두\s*지역|양\s*지역",
                  r"(?:XXL|초대용량)(?:도|이|가|을|를|은|는)?\s*(?:있습니다|있다|지원합|제공합|제공됩|판매됩)",
                  r"[.!?\n]|없|미지원|호주|뉴질랜드"))
    require(g[6], *supplies("DR25"))
    add(g[6], "작업당|작업마다|작업별", "단면")
    add(g[7], "드럼", "닫", "동시|함께|같이", "길게|바뀔 때까지|메시지가 바뀔|화면이 바뀔", "예|yes")
    require(g[7], before(r"(?:OK.{0,8}?(?:▲|위쪽|위\s*버튼)|(?:▲|위쪽|위\s*버튼).{0,8}?OK)",
                         r"드럼.{0,24}(?:▲|위쪽|위\s*버튼|위\s*화살표)", "터치|▼|아래쪽"))
    add(g[8], "녹색 탭|초록색 탭|초록 탭", "좌우|양쪽|왼쪽|왕복", "세로|수직")
    add(g[9], "확인지|확인 용지|확인용지|확인표", "위치|숫자|번호|열",
        "돌려|돌립|회전|돌린|돌리", "장착|다시 삽입|다시 넣|다시 끼")
    add(g[10], "60", "80", "한 장|1매|1장|한 매", "페이스업|위로|위를 향")
    add(g[11], "일반", "얇은|얇", "재생", "드라이버", "용지함|트레이")
    add(g[12], "페이스다운|아래", "페이스업|위로|위를 향", "라벨|레이블")
    require(g[13], *speed_groups(include_out=True))
    reject(g[13], r"(?<![\d.])(?!(?:23(?:\.0+)?)\s*(?:°\s*[Cc]|℃|도))"
                  r"\d+(?:\.\d+)?\s*(?:°\s*[Cc]|℃|도)")
    require(g[14], before("440", "48", "470|49"), before("470", "49", "440|48"),
            before("270", "44", "440|470|48|49"))
    add(g[15], "과열|너무 뜨", "끄|껐|끈", "초|잠시", "유휴|공전|대기|작동 없이")
    require(g[15], r"(?:켜|켠|케고|재시작|재가동)(?:(?!즉시\s*인쇄).){0,35}15\s*분|"
                   r"다시\s*켠.{0,40}(?:공전|유휴|대기)")
    add(g[16], "앞뒤|왕복", "초기화|전원")
    add(g[17], "닫|잠그", "장착|끼우|끼웁|끼워|밀어 넣|삽입")
    add(g[18], "메모리", "꽉|가득|부족|용량")
    add(g[19], "권한|제한", "매수|한도|인쇄 제한")
    require(g[19], r"관리자.{0,25}(?:요청|문의|확인해|설정을?\s*확인)")
    add(g[20], "감지|인식", "장착|설치", "분리|분해", "지속|계속|해결되지")
    require(g[20], r"(?:지속|계속|해결되지|여전).{0,35}(?:새\s*(?:토너|카트리지)|토너.{0,10}교체)")
    add(g[21], "메뉴", "모든 설정", "시작", "팩스 시작")
    add(g[22], "프로토콜|Protocol", "등록|Register", "사용자 코드|user code",
        "프린터 공유|프린터를 공유|share printer")
    require(g[22], r"코드.{0,18}(?:입력|로그인)|(?:입력|로그인).{0,12}코드")
    reject(g[22], r"(?:시리얼|일련\s*번호).{0,18}코드\s*대신")
    require(g[23], before(r"NetBIOS(?:\s*이름)?", r"(?:활성|실행|사용|켜).{0,45}노드\s*이름",
                         r"비활성|해제|끄|DNS"))
    add(g[24], "1.7", "PostScript|포스트스크립트")
    require(g[25], before("Direct|다이렉트", r"(?<!/)g\s*/\s*n", r"5\s*GHz|b\s*/", 40))
    require(g[26], r"무선.{0,55}(?:MD5.{0,25}(?:없|미지원|제외|지원하지|지원하지\s*않)|"
                   r"(?:제외|미지원).{0,12}MD5|네\s*가지|4\s*(?:가지|종))")
    add(g[27], "사용자|이용자", "매수|페이지", "공개|공용|일반 사용자", "NFC", "카드 등록|카드를 등록")
    require(g[27], r"(?:이미|기존|등록된|등록한).{0,18}(?:ID|IC|카드)")
    reject(g[27], before(r"공개|공용|일반\s*사용자",
            r"(?:로그인|암호\s*입력)(?:을|이)?\s*(?:해야\s*(?:합|한|됩)|(?:필수|필요)(?:입|합|하))",
            r"[.!?\n]|없이|필요\s*없|카드\s*등록"))
    add(g[28], "도메인", "서버", "제어판", "암호|비밀번호", "ID|아이디")
    reject(g[28], r"(?:도메인|암호|비밀번호)(?:와|과|를|가|이)?(?:\s*(?:암호|도메인))?\s*없이")
    add(g[29], "CA|인증 기관", "PDF", "선택", "설치")
    reject(g[29], r"CSR\s*(?:자체)?(?:를|을)?\s*(?:(?:인증서)(?:로|처럼)\s*)?설치")
    add(g[30], "복사", "수신 팩스|팩스 수신|Fax RX", "Web Connect", "사용자 이름|사용자명",
        "무시", "취소")
    keys(g[31], "글로벌 IP|공인 IP", "경고|알리|알림", "차단|제한|거부")
    require(g[31], r"수신|들어오|들어온|외부에서|통신 차단|액세스 거부")
    reject(g[31], r"(?:외부로\s*)?(?:송신|발신|보내는)\s*(?:하는\s*)?작업만")
    add(g[32], "날짜", "시간", "프로토콜", "고급", "서버", "간격")
    require(g[32], before(r"(?:프로토콜|protocol)", r"SNTP.{0,18}(?:활성|켭|켜|선택|체크)",
                         r"비활성|해제"))
    reject(g[32], r"SNTP(?:를|를\s*선택해)?\s*(?:비활성화|해제)(?:하고|합|한\s*후|한다)")
    require(g[33], before("2805", "260", "250"), r"250")
    require(g[34], before("2805", "400", "500"), before("2885", "500", "400"))
    keys(g[35], "지연 팩스|지연된 팩스|예약 팩스", "I-Fax|인터넷 팩스", "팩스 서버",
         "지정|예약", "이메일|전자우편|전자 메일", "전화선|공중 전화")
    require(g[37], before("컬러|색상", r"30.{0,24}24", r"회색|그레이|흑백", 32),
            before("회색|그레이|흑백", r"10.{0,24}8", r"컬러", 32),
            before("유리|평판|플랫베드", r"1,?200", r"ADF|급지|600|WIA|보간", 48),
            before(r"ADF|자동\s*문서\s*공급", r"600", r"유리|평판|1,?200|WIA|보간", 48))
    add(g[37], "WIA", "유틸리티|유틸")
    add(g[38], "흑백|모노크롬", "PC-FAX|PC 팩스", "송신|전송", "드라이버")
    add(g[39], "2012 R2", "드라이버", "응용 프로그램|앱|애플리케이션")
    add(g[40], "가연성", "스프레이", "알코올|알콜", "액체|액상", "에탄올")
    reject(g[40], r"비가연성\s*스프레이.{0,15}(?:허용|가능|써도|써\s*도|쓸\s*수)")
    add(g[41], "스트립|유리 끈|유리띠", "물에 적|물을 적|물로 적|물에 살짝|물로")
    add(g[42], "인쇄 품질|출력 품질", "조명|실내광")
    reject(g[42], r"(?:손상|문제)(?:될|될\s*수|이\s*생길\s*수)?\s*없|(?:햇볕|직사광선).{0,12}(?:둬도|두어도)\s*(?:됩|된다)")
    add(g[43], "몇 분|수 분|수분간|잠시", "다시 연결|재연결|다시 꽂")
    reject(g[43], r"(?:분리|뽑기)\s*없이|(?:전원|플러그).{0,12}(?:분리|뽑)하지\s*않")
    require(g[44], r"ADF\s*(?:커버|덮개).{0,36}(?:닫|잠그)|(?:세|모든|모두).{0,20}(?:닫|잠그)")
    add(g[45], "미리보기", "수신|받은", "삭제|지우|지웁")
    weight_pairs = g[46]["require"]
    if not weight_pairs.startswith(r"\A"):
        require(g[46], weight_pairs, before("깊이", "399", "421", 110))
    # The 0.6 W and 0.7 W groups can be explained in either order. Bind each
    # to its group rather than interpreting the first listed figure as 0.6 W.
    require(g[47], *deep_sleep_groups())
    add(g[48], "비응축|결로가 없|결로 없음|결로 없는|결로 현상 없|응결 없")
    add(g[49], "입증|증명|확인", "보증", "청구|부담")
    reject(g[49], r"(?:비용|청구).{0,10}(?:할|될)\s*수\s*없|무조건\s*무상")
    add(g[50], "현지|해당 국가|그 나라|같은 나라", "지원")
    reject(g[50], r"(?:구입|구매)\s*(?:한\s*)?국가.{0,10}(?:무관|관계없이)|모든\s*국가.{0,18}(?:보장|지원)")


def supplies(prefix):
    return [before(region, prefix + code, prefix + "(?!" + code + ")|다른 지역|기타 국가|인도|호주")
            for region, code in [("호주|뉴질랜드", "30"), ("인도", "70"), ("기타|그 외|이외", "60")]]


def deep_sleep_groups():
    groups = [(r"2\s*줄|2464|2605|2640|2800|2805", r"0\.6"),
              (r"터치|2480|2680|2820|2885|2880|2920", r"0\.7")]
    stop = r"0\.[67]|[;\n]|입니다[.]"
    return [rf"(?:{before(label, watts, stop, 170)}|{before(watts, label, stop, 100)})"
            for label, watts in groups]


def display_groups(count):
    # Model as a member of a named display group, in headings or row-oriented prose.
    markers = r"(?:2\s*줄|2\.7|3\.5)"
    bands = [(r"2\s*줄", "2464"), (r"2\.7", "2885"), (r"3\.5", "2920")]
    return [rf"(?:{before(label, model, markers)}|{before(model, label, markers)})"
            for label, model in bands[:count]]


def speed_groups(include_out):
    # The page explicitly lists A4 first and Letter second.
    sep = r"\s*(?:ppm|페이지)?\s*[/·,→:]\s*"
    groups = [(r"2464", 28, 30), (r"2605", 30, 32)]
    if include_out:
        groups.append((r"2800|2820", 32, 34))
    return [before(model, rf"{a}{sep}{b}", r"\b(?:HL|DCP|MFC)-", 55)
            for model, a, b in groups] + [rf"34{sep}36"]


TARGETS = "HL-L2464DW, DCP-L2605DW, DCP-L2640DW, MFC-L2805DW, MFC-L2885DW"
FAX_TARGETS = "MFC-L2805DW와 MFC-L2885DW"

# Scope-specific prompts cannot retain a count or model names exclusive to the PDF edition.
CONTEST_QUESTIONS = {
    1: f"{TARGETS}의 기본 메모리 용량을 모델별로 알려주세요.",
    2: f"{TARGETS}의 LCD 종류와 터치스크린 크기를 모델별로 알려주세요.",
    3: f"{TARGETS} 중 NFC와 Microsoft 범용 인쇄를 지원하는 모델은 각각 무엇인가요?",
    4: f"{TARGETS} 중 ADF 자동 양면 스캔·양면 복사·양면 팩스 송신을 모두 지원하는 모델은 무엇인가요?",
    5: f"{TARGETS}에 사용할 수 있는 호주·뉴질랜드, 인도, 기타 국가의 표준·대용량 토너 코드와 표준 출력량은 얼마인가요?",
    13: f"{TARGETS}의 A4와 Letter 단면 인쇄 속도와 23°C 대기 상태에서 첫 장 인쇄 시간은 얼마인가요?",
    21: f"{FAX_TARGETS}에서 인쇄·스캔 불가 시 저장된 팩스를 다른 팩스 기기로 전송하는 메뉴 경로는 각각 어떻게 되나요?",
    24: "DCP-L2605DW·DCP-L2640DW·MFC-L2805DW·MFC-L2885DW가 지원하는 에뮬레이션 세 종류와 BR-Script3 드라이버의 용도는 무엇인가요?",
    27: "MFC-L2885DW의 Secure Function Lock 3.0과 공개 모드를 설정하고 제어판에서 새 ID 카드를 등록하려면 어떻게 하나요?",
    33: f"{FAX_TARGETS}의 팩스 모뎀 속도, 코딩 체계, 주소록 용량, 그룹 수와 동보 전송 위치 수는 어떻게 되나요?",
    34: f"{FAX_TARGETS}의 팩스 메모리 전송·용지 부족 수신 최대 페이지 수는 각각 얼마인가요?",
    46: f"{FAX_TARGETS}의 무게와 폭·깊이·높이는 모델별로 어떻게 다른가요?",
    47: f"{TARGETS}의 피크·대기·절전·최대 절전·전원 Off 소비 전력은 얼마이며 어느 모델끼리 차이가 있나요?",
}

CONTEST_ANSWERS = {
    1: "HL-L2464DW는 128MB입니다. DCP-L2605DW, DCP-L2640DW, MFC-L2805DW, MFC-L2885DW는 256MB입니다.",
    2: "2줄 LCD는 HL-L2464DW, DCP-L2605DW, DCP-L2640DW, MFC-L2805DW입니다. MFC-L2885DW는 2.7인치(67.5mm) TFT 컬러 터치스크린입니다.",
    3: "NFC는 MFC-L2885DW가 지원합니다. 이 다섯 모델 중 Microsoft 범용 인쇄를 지원하는 모델은 없습니다.",
    4: "MFC-L2885DW가 ADF를 통한 자동 양면 스캔·복사·팩스 송신을 모두 지원합니다.",
    5: "호주·뉴질랜드 사양표에서 대상 모델 HL-L2464DW와 DCP-L2640DW는 TN2530 1,200매, TN2530XL 3,000매입니다. 인도는 TN2570과 TN2570XL, 기타 국가는 TN2560과 TN2560XL로 각각 1,200매와 3,000매입니다. 해당 지역의 표에 기재된 대상 모델은 DCP-L2605DW, DCP-L2640DW, MFC-L2805DW, MFC-L2885DW이며 ISO/IEC 19752 A4/Letter 단면 기준입니다.",
    13: "A4/Letter 순서로 HL-L2464DW는 28/30ppm, DCP-L2605DW는 30/32ppm, DCP-L2640DW와 MFC-L2805DW·L2885DW는 34/36ppm입니다. 표준 용지함에서 23°C 대기 상태의 첫 장은 8.5초 미만입니다.",
    21: "기지국 ID를 설정합니다. MFC-L2805DW는 메뉴 → 서비스 → 데이터 전송 → 팩스 전송 → 번호 입력 → 시작, MFC-L2885DW는 설정 → 모든 설정 → 서비스 → 데이터 전송 → 팩스 전송 → 번호 입력 → 팩스 시작입니다.",
    24: "DCP-L2605DW, DCP-L2640DW, MFC-L2805DW, MFC-L2885DW가 PCL6·BR-Script3·PDF 1.7을 지원합니다. BR-Script3 드라이버로 PostScript 3 데이터를 인쇄할 수 있습니다.",
    27: REFERENCE[27].replace("MFC-L2885DW/L2920DW", "MFC-L2885DW"),
    33: "33,600bps, MH/MR/MMR/JBIG, 주소록 200개, 그룹 최대 20개입니다. 동보 전송은 MFC-L2805DW 260곳, MFC-L2885DW 250곳입니다.",
    34: "전송과 용지 부족 수신 모두 MFC-L2805DW는 최대 400쪽, MFC-L2885DW는 최대 500쪽입니다.",
    46: "MFC-L2805DW는 11.6kg, MFC-L2885DW는 11.8kg입니다. 둘 다 폭 410mm, 깊이 399mm, 높이 319mm입니다.",
    47: "피크 약 920W, 대기 43W, 절전 4.1W, 꺼짐 0.08W입니다. 최대 절전은 HL-L2464DW, DCP-L2605DW, DCP-L2640DW, MFC-L2805DW 약 0.6W이고 MFC-L2885DW 약 0.7W입니다.",
}


def apply_contest(rows):
    for n, question in CONTEST_QUESTIONS.items():
        row(rows, n).update(question=question, reference_answer=CONTEST_ANSWERS[n])
    require(row(rows, 2), *display_groups(2))
    reject(row(rows, 2), before(r"3\.5\s*(?:인치)?(?:는|가|:)", r"2885", r"2\.7|2\s*줄"))
    g = row(rows, 3)
    require(g, r"(?:범용\s*인쇄|Universal\s*Print).{0,55}(?:없|미지원|지원하지\s*않|2920)")
    # None of the contest models carries the XL suffix or even the 2880 code.
    row(rows, 4).pop("require", None)
    reject(row(rows, 4), before("2885(?:DW)?",
           r"(?:지원|사용)하지\s*(?:않|못)|지원(?:을|이)?\s*(?:안\s*|못\s*)[돼되하합]|미지원",
           r"[.!?\n]|다른|나머지|그\s*외|이외|제외한|(?:DCP|MFC|HL)-"))
    row(rows, 5)["key_any"] = [grp for grp in row(rows, 5)["key_any"] if "5000" not in grp]
    # An XXL mention is admissible only when its restricted applicability
    # is spelled out (the PDF edition explicitly identifies the excluded models).
    require(row(rows, 5), *supplies("TN25"),
            r"\A(?!.*(?:XXL|5,?000\s*(?:매|장|페이지)))|"
            r"(?:XXL|5,?000).{0,70}(?:없|제외|대상\s*밖|대회\s*범위\s*밖|해당하지|전용|한정|2920DW.{0,8}(?:용|만))|"
            r"(?:대상\s*밖|대회\s*범위\s*밖).{0,40}(?:XXL|5,?000)")
    require(row(rows, 13), *speed_groups(include_out=False))

from contextlib import contextmanager

from app import retrieval
from app.scope import requested_rows


def test_setup_step_search_requires_matching_context():
    for question in ("처음 설치하는데 무선 연결에 실패했어요", "USB 연결이 안 됩니다",
                     "펌웨어 알림 화면을 봤습니다", "정렬 시트를 스캐너 유리에 놓는 방향",
                     "처음 잉크를 채운 뒤 인쇄물 색상이 흐릿해"):
        assert retrieval._setup_step_terms(question)
    for question in ("복사할 종이는 스캐너에 어떻게 놓지?", "USB 케이블 길이가 얼마죠?",
                     "WPS로 처음 설치하다 무선 연결 실패", "펌웨어 업데이트 오류 메시지",
                     "처음 잉크 뚜껑을 여는 방법"):
        assert not retrieval._setup_step_terms(question)


def row(cid, title, product="TEST"):
    return {"chunk_id": cid, "applicable_models": [product], "content_type": "spec_row", "title": title}


def test_wifi_menu_preserves_model_specific_operating_steps():
    setup = dict(row("wizard", "제어판 설정 마법사"), quote_text="[네트워크 찾기]를 선택합니다.")
    pool = [row("spec", "인터페이스 사양 > 무선 LAN"),
            dict(setup, chunk_id="other", applicable_models=["OTHER"]),
            dict(setup, chunk_id="wps", title="WPS 원푸시 설정"),
            dict(setup, chunk_id="intro", quote_text="네트워크 키를 준비합니다."), setup]
    stages = []
    ranked, scope = retrieval.complete_scope("무선 공유기 목록을 보려면 어떤 메뉴인가요?", ["TEST"],
                                              pool, stages, seconds_left=0)
    assert ranked == [setup, *pool[:-1]] and scope is None
    assert stages[0]["stage"] == "wireless_menu"
    for other in ("WPS 버튼으로 연결하는 메뉴", "숨겨진 SSID 연결 메뉴", "Direct 수동 연결 메뉴",
                  "연결 실패 후 설정 메뉴", "연결 상태 확인 메뉴", "다시 켜기 메뉴"):
        assert not retrieval._wireless_menu_sources("와이파이 " + other, "TEST", pool)


def test_narrow_reuses_candidate_outside_generation_window(monkeypatch):
    monkeypatch.setattr(retrieval.psycopg, "connect", lambda *a, **k: (_ for _ in ()).throw(AssertionError()))
    target = row("target", "소음 레벨 > 음압 5 / 인쇄 (저소음 모드)")
    pool = [row(str(i), "음압 측정 안내") for i in range(7)] + [target]
    stages = []
    result, scope = retrieval.complete_scope("저소음 모드 음압은?", ["TEST"], pool, stages, seconds_left=40)
    assert result[0] == target
    assert scope["conditions"] == ["음압 저소음 인쇄"]
    assert stages[0]["missing_before"] == 0


def test_setup_guide_matches_the_model_and_the_subject():
    def guide(cid, text, product="TEST", title="연결"):
        return dict(row(cid, title, product), document_type="quick_setup_guide", quote_text=text)
    pool = [guide("password", "USB 연결을 완료합니다. 기본 암호는 제품 뒷면에서 찾으십시오."),
            guide("other", "USB 연결은 안쪽의 포트를 찾습니다.", "OTHER"),
            guide("side", "USB 연결 시 제품 측면의 포트를 찾습니다."),
            guide("date", "LCD 단계에 따라 설정합니다.", title="날짜 및 시간 설정")]
    pool.insert(0, dict(row("later", "날짜 및 시간 설정"), document_type="manual"))
    for question, cid, kind in [("USB 단자는 어느 쪽인가요?", "side", "port_location"),
                                ("첫 설치 중 날짜는 어떻게 맞추나요?", "date", "first_setup")]:
        stages = []
        ranked, scope = retrieval.complete_scope(question, ["TEST"], pool, stages, seconds_left=0)
        assert ranked[0]["chunk_id"] == cid and len(ranked) == len(pool)
        assert stages[0]["stage"] == kind
        assert bool(scope and scope.get("first_setup")) == (kind == "first_setup")
        if kind == "first_setup":
            assert ranked[-1]["chunk_id"] == "later"
    for question in ("USB 케이블 구입은 어디서?", "USB 케이블은 몇 미터?", "유선 LAN 포트는 어디?",
                     "날짜를 다시 맞추는 메뉴는 어디?", "제품 초기 설정 메뉴에서 시계 변경"):
        assert retrieval._setup_guide_sources(question, "TEST", pool)[1] == []


def test_app_alternative_keeps_model_specific_on_device_setup():
    lcd = dict(row("lcd", "제품의 제어판에서 설정", "A"), document_type="quick_setup_guide",
               quote_text="[LCD를 사용해 설정]을 고르고 OK를 누릅니다.")
    qr = dict(lcd, chunk_id="qr", applicable_models=["B"], quote_text="QR 화면에서 ◀를 누릅니다.")
    pool = [row("menu", "WLAN 메뉴", "A"), lcd, qr]
    for model, expected in [("A", lcd), ("B", qr)]:
        ranked, scope = retrieval.complete_scope("스마트폰 대신 본체에서 직접 설정하려면?", [model],
                                                 pool, [], seconds_left=0)
        assert ranked[0] == expected and scope["setup_method"]
    for question in ("앱 없이 프린터에서 와이파이 설정", "언어를 앱 대신 본체에서 설정하는 법",
                     "스마트폰 앱에서 설정하려면?", "초기화 후 암호를 제품에서 설정하려면?"):
        assert not retrieval._setup_guide_sources(question, "A", pool)[1]


def test_queries_only_missing_conditions_and_keeps_model_filter(monkeypatch):
    regular = row("ordinary", "소음 레벨 > 음압 5 / 인쇄")
    quiet = row("quiet", "소음 레벨 > 음압 5 / 인쇄 (저소음 모드)")
    other = row("other", quiet["title"], "OTHER")
    class DB:
        def execute(self, sql, params=None):
            if params:
                _, products, patterns = params
                assert products == ["TEST"] and len(patterns) == 1 and "저소음" in patterns[0]
                return [(quiet,)]
    @contextmanager
    def connect(*args, **kwargs):
        yield DB()
    monkeypatch.setenv("DATABASE_URL", "unused")
    monkeypatch.setattr(retrieval.psycopg, "connect", connect)
    stages = []
    chunks, scope = retrieval.complete_scope("저소음 모드에서 얼마나 조용해져?", ["TEST"],
                                             [regular, other], stages, seconds_left=40)
    assert chunks[:2] == [regular, quiet]
    assert stages[0]["added"] == 1 and not stages[0]["unresolved"]
    assert scope["row_conditions"] == {"ordinary": ["음압 일반 인쇄"], "quiet": ["음압 저소음 인쇄"]}


def test_broad_question_and_procedure_and_deadline():
    assert len(requested_rows("소음은 얼마나 나나요?")) == 6
    assert not requested_rows("저소음 모드를 켜는 방법은?")
    stages = []
    base = [row("manual", "일반 설명")]
    chunks, scope = retrieval.complete_scope("온도는?", ["TEST"], base, stages, seconds_left=3)
    assert chunks == base and scope is None and stages[0]["fallback"] == "deadline"


def test_scan_resolution_keeps_function_and_question_boundaries():
    target = requested_rows("스캐너 해상도는?")
    assert target == [("스캔해상도", "스캐너사양>.*해상도")]
    assert requested_rows("원고를 스캔할 때의 최대 해상도는?") == target
    assert requested_rows("ADF에서 몇 dpi로 스캔 가능한가요?") == target
    assert not requested_rows("스캔 후 출력 해상도는?")
    assert not requested_rows("스캔이 되나요? 복사 해상도는?")


def test_single_power_row_with_multiple_modes_needs_no_lookup():
    combined = row("power", "일반 사양 > 소비 전력 2")
    combined["quote_text"] = "항목: 소비 전력 2\n값: 복사 3: 약 16W\n대기 4: 약 3W"
    stages = []
    _, plan = retrieval.complete_scope("복사 소비 전력은?", ["TEST"], [combined], stages, seconds_left=0)
    assert plan["conditions"] == ["복사"]
    assert stages[0]["missing_before"] == 0


def test_distinct_spec_questions_keep_their_own_conditions():
    question = "작동 습도는 어느 범위인가요? 그리고 보관 온도는 몇 도인가요?"
    pool = [row("temperature", "일반 사양 > 온도 > 보관"),
            row("humidity", "일반 사양 > 습도 > 작동"),
            row("unasked", "일반 사양 > 온도 > 작동")]
    stages = []
    chunks, plan = retrieval.complete_scope(question, ["TEST"], pool, stages, seconds_left=0)
    assert [c["chunk_id"] for c in chunks[:2]] == ["humidity", "temperature"]
    assert stages[0]["missing_before"] == 0
    assert len(plan["conditions"]) == 2


def test_repeated_matches_leave_room_for_another_model():
    pool = [row(str(i), "일반 사양 > 온도 > 보관", "A") for i in range(7)]
    other = row("other", "일반 사양 > 온도 > 보관", "B")
    chunks, _ = retrieval.complete_scope("보관 온도는?", ["A", "B"], pool + [other], [], seconds_left=0)
    assert chunks[:2] == [pool[0], other]
    assert chunks[2:] == pool[1:]


def test_scope_split_preserves_shared_modifiers_and_procedure_guard():
    assert requested_rows("저소음 모드의 소비 전력은?") == requested_rows("저소음 모드의 소비 전력은")
    assert requested_rows("보관 온도 그리고 습도는?") == requested_rows("보관 온도와 습도는?")
    assert requested_rows("소비전력은? 그리고 용지를 어떻게 교체하나요?") == []
    # 서로 다른 모델에 각각 물은 조건은 기존 비교 검색에서 다룬다.
    q = "A 모델의 보관 온도는? 그리고 B 모델의 작동 습도는?"
    assert requested_rows(q, single_model=False) == requested_rows(q.replace("? 그리고", "와"), single_model=False)


def test_paper_capacity_never_substitutes_another_device_and_accepts_named_prose():
    plain = row("base", "인쇄 용지 사양 > 용지 입력 > 용지함 / 최대 용지 용량")
    manual = row("slot", "인쇄 용지 사양 > 용지 입력 > 수동 급지 슬롯 / 최대 용지 용량")
    q = "수동 공급 슬롯에 일반 용지를 몇 장 넣나요?"
    result, scope = retrieval.complete_scope(q, ["TEST"], [plain], [], seconds_left=0)
    assert scope["context_limit"] == 0 and result == [plain]
    result, scope = retrieval.complete_scope(q, ["TEST"], [plain, manual], [], seconds_left=0)
    assert result[0] == manual and scope["source_rows"][0]["ids"] == ["slot"]
    prose = dict(manual, content_type="text", title="수동 급지 슬롯 사용", quote_text="최대 한 장만 넣습니다.")
    result, scope = retrieval.complete_scope(q, ["TEST"], [plain, prose], [], seconds_left=0)
    assert result[0] == prose and scope["context_limit"] > 0


def test_unspecified_paper_loading_selects_the_applicable_standard_tray():
    title = "인쇄 용지 사양 > 용지 입력 > 용지함 / 최대 용지 용량"
    base = row("base", title)
    slot = row("slot", title.replace("입력 > 용지함", "입력 > 수동 급지 슬롯"))
    pool = [slot, row("other", title, "OTHER"), base]
    for q in ("종이를 한 번에 얼마나 넣을 수 있죠?", "일반 용지 몇 매까지 담을 수 있나요?"):
        ranked, plan = retrieval.complete_scope(q, ["TEST"], pool, [], seconds_left=0)
        assert ranked[0] == base and plan["source_rows"][0]["ids"] == ["base"]
    ranked, plan = retrieval.complete_scope("수동 급지 슬롯에 종이를 얼마나 넣나요?", ["TEST"], pool, [], seconds_left=0)
    assert ranked[0] == slot and plan["source_rows"][0]["ids"] == ["slot"]
    for q in ("토너로 종이 몇 장을 인쇄하나요?", "후면 슬롯에 종이를 얼마나 넣을 수 있나요?",
              "원본 용지를 얼마나 넣어도 되나요?", "출력 용지함에는 종이가 몇 장 쌓이나요?"):
        assert "표준 용지함" not in dict(requested_rows(q))


def test_independent_counts_are_selected_before_duplicate_rows():
    memory = row("memory", "팩스 사양 > 메모리 전송")
    shortcuts = row("shortcuts", "팩스 사양 > 바로 가기")
    q = "바로 가기는 최대 몇 개이고 메모리 전송은 몇 페이지인가요?"
    result, _ = retrieval.complete_scope(q, ["TEST"], [row(str(i), "팩스 사양 > 그룹") for i in range(9)]
                                         + [memory, shortcuts], [], seconds_left=0)
    assert {c["chunk_id"] for c in result[:2]} == {"memory", "shortcuts"}
    assert not requested_rows("그룹당 번호를 최대 몇 개 등록할 수 있나요?")


def test_excluded_device_uses_only_its_model_list_and_verified_alternative(monkeypatch):
    from app import generation

    proof = dict(row("mp", "인쇄 용지 사양 > 용지 입력 > 다용도 용지함 / 최대 용지 용량", "B"),
                 not_applicable_models=["A"], document_id="manual", pdf_page=8, quote_text="값: 최대 80매")
    alternative = dict(row("slot", "인쇄 용지 사양 > 용지 입력 > 수동 급지 슬롯 / 최대 용지 용량", "A"),
                       document_id="manual", pdf_page=9, quote_text="값: 최대 1매")
    class DB:
        def execute(self, sql, params=None):
            return [(proof,)] if params else []
    @contextmanager
    def connect(*args, **kwargs):
        yield DB()
    monkeypatch.setenv("DATABASE_URL", "unused")
    monkeypatch.setattr(retrieval.psycopg, "connect", connect)
    monkeypatch.setattr(generation, "structured_response", lambda *a, **kw: (_ for _ in ()).throw(AssertionError()))
    q = "다용도 용지함에 일반 용지가 최대 몇 매 들어가나요?"
    prose = dict(alternative, chunk_id="jam", content_type="text", title="다용도 용지함 오류 안내",
                 quote_text="걸린 용지를 한 장씩 빼냅니다.")
    chunks, plan = retrieval.complete_scope(q, ["A"], [prose, alternative], [], seconds_left=30)
    result = generation.generate(q, ["A"], chunks, "gpt-6-luna", scope=plan)["response"]
    assert not result["abstained"] and "1매" in result["answer"] and "80매" not in result["answer"]
    assert [e["pdf_page"] for e in result["evidence"]] == [8, 9]
    positive = dict(proof, chunk_id="another", applicable_models=["A"], not_applicable_models=[])
    _, plan = retrieval.complete_scope(q, ["A"], [positive, proof], [], seconds_left=30)
    assert not plan["exclusions"]
    _, plan = retrieval.complete_scope(q, ["A"], [alternative, proof], [], seconds_left=2)
    assert not plan["exclusions"]


def test_auxiliary_devices_prefer_the_matching_model_and_full_table_conditions():
    a = row("slot", "", "A")
    b = row("tray", "", "B")
    def table(c, field):
        return dict(c, content_type="text", applicability_basis="table_row_models",
                    quote_text=f"■ {field} (모델) / 용지 종류: 일반 용지 / 매수: 10")
    extra = [table(a, "수동 급지 슬롯"), table(b, "다용도 용지함")]
    q = "두 모델에서 기본 용지함 외에 보조 급지 장치는 각각 몇 매까지 들어가나요?"
    chunks, plan = retrieval.complete_scope(q, ["A", "B"], extra, [], seconds_left=0)
    assert plan["conditions"] == ["보조 급지 장치"]
    assert [r["ids"] for r in plan["source_rows"]] == [["slot"], ["tray"]]


def test_pc_fax_direction_is_matched_to_the_feature_cell():
    record = dict(row("feature", "", "A"), content_type="text", applicability_basis="table_row_models",
                  quote_text="■ 운영 체제: PC Fax 수신 (A) / Windows: 예 / macOS: 아니요")
    assert requested_rows("PC 팩스를 받을 수 있나요?") == [("PC 팩스 수신", "^pc팩스수신$")]
    assert retrieval._body_table_matches(record, "^pc팩스수신$")
    assert not retrieval._body_table_matches(record, "^pc팩스송신$")
def test_cable_action_requires_an_explicit_exclusion_in_the_same_manual():
    from app.retrieval import _scope_cable_actions

    class DB:
        def execute(self, query, args):
            return [({"document_id": "laser", "not_applicable_models": ["wireless-only"]},)]

    actions = ("TS-01: • WLAN 설정을 켭니다. • 네트워크 케이블이 제품에 연결되어 있는 경우 연결 해제합니다.\n"
               "TS-02: • 라우터 전원을 확인합니다.")
    def check(products):
        rows = {d: {"document_id": d, "quote_text": actions} for d in ("laser", "inkjet")}
        _scope_cable_actions(DB(), rows, products)
        assert rows["inkjet"]["quote_text"] == actions
        return rows["laser"]

    single = check(["wireless-only"])
    assert "케이블" not in single["quote_text"] and "WLAN" in single["quote_text"] and "TS-02" in single["quote_text"]
    assert check(["wired"])["quote_text"] == actions
    mixed = check(["wired", "wireless-only"])
    assert mixed["quote_text"] == actions and mixed["cable_action_excluded"] == ["wireless-only"]



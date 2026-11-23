from contextlib import contextmanager

from app import generation, procedures
from app.rewrite import rewrite


def chunk(cid, section, previous=None, following=None, model="Printer"):
    return dict(chunk_id=cid, document_id="manual", title=section, parent_id=section,
                applicable_models=[model], prev_chunk_id=previous, next_chunk_id=following)


def test_walks_bidirectional_links_and_separates_trays():
    normal = "용지 걸림"
    a, b, c = chunk("a", normal, following="b"), chunk("b", normal, "a", "c"), chunk("c", normal, "b")
    mp = chunk("x", "다용도 용지함 걸림")
    pool = [mp, c, b, a]
    for question, expected in [("종이가 걸렸어요", ["a", "b", "c"]), ("다용도 용지함에 종이가 걸렸어요", ["x"])]:
        ordered, scope = procedures.procedure_context(question, ["Printer"], pool, [], 0)
        assert [x["chunk_id"] for x in ordered[:scope["context_limit"]]] == expected


def test_fetches_missing_link_but_stops_at_other_model(monkeypatch):
    section = "키트 교체"
    a = chunk("a", section, following="b")
    b = chunk("b", section, "a", "other")
    other = chunk("other", section, "b", model="Other")

    class DB:
        def execute(self, sql, args=None):
            if args:
                assert args == (procedures.config.INDEX_VERSION, section, "Printer")
            return self

        def fetchall(self):
            return [("b", b), ("other", other)]

    @contextmanager
    def connect(*args, **kwargs):
        yield DB()

    monkeypatch.setenv("DATABASE_URL", "dummy")
    monkeypatch.setattr(procedures.psycopg, "connect", connect)
    ordered, scope = procedures.procedure_context("키트 교체 방법", ["Printer"], [a], [], 40)
    assert [c["chunk_id"] for c in ordered[:scope["context_limit"]]] == ["a", "b"]


def test_printer_type_rewrite_contains_only_search_terms():
    assert rewrite("새 제품의 프린터 종류는?").added == ["프린터 유형", "인쇄 방법"]
    assert not rewrite("카트리지를 어떤 방식으로 넣어요?").added


def test_missing_button_warning_attached_only_when_excerpt_loses_its_object(monkeypatch):
    prompts = []
    def capture(model, instructions, inputs, *args, **kwargs):
        prompts.append(instructions)
        return {"parts": []}
    monkeypatch.setattr(generation, "structured_response", capture)
    for line in ("1. OK를 누릅니다.", "1. 를 누릅니다."):
        generation.generate("선택 방법", ["Printer"], [dict(chunk("c", "메뉴"), text=line)], "gpt-6-luna")
    assert "이름을 추정하지 않는다" not in prompts[0]
    assert "이름을 추정하지 않는다" in prompts[1]

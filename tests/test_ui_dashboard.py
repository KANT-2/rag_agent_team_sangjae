"""대시보드(공식 제출·문항 테스트)의 화면 밖 로직: ui/data.py, ui/dash.py, ui/testrun.py."""
import json
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ui import dash, data, results, testrun  # noqa: E402


def _w(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def test_repo_rounds_have_portal_metrics():
    rounds = {r["label"]: r for r in data.list_rounds()}
    r30, r39 = rounds["Day 2 · 1차 #30"], rounds["Day 2 · 2차 #39"]
    assert r30["chunks"] == "v4.10 · 1,575" and not r30["has_items"]
    assert r39["chunks"] == "v4.13 · 1,601" and r39["has_items"]
    tiles = {t["label"]: t for t in dash.metric_tiles(r39["metrics"], r30["metrics"])}
    # 리더보드 '이전 최고점 대비' 칸과 같은 숫자
    assert tiles["Composite"]["delta"].startswith("+16.61")
    assert tiles["Answer"]["delta"].startswith("+21.7%p")
    assert tiles["Evidence"]["delta"].startswith("+4.8%p")
    assert tiles["P95"]["delta"].startswith("−2,499 ms 빨라짐") and tiles["P95"]["good"] is True
    assert tiles["False Answer"]["good"] is True and tiles["토큰"]["good"] is None


def test_round_items_join_retrieval_by_sequence():
    items = data.round_items("2026-11-24/submission-39")
    assert len(items) == 30 and [it["seq"] for it in items] == list(range(1, 31))
    assert {s["stage"] for s in items[0]["stages"]} >= {"bm25", "vector"}
    assert all(s["sequence"] == 1 for s in items[0]["stages"])


def test_new_round_folder_appears_without_code_change(tmp_path):
    d = tmp_path / "experiments" / "2026-11-25" / "submission-41"
    _w(d / "runs" / "official-abc1234.jsonl",
       [{"sequence": 1, "question": "q", "commit": "abc1234ffff", "config": {"index_version": "eval-v4.14-aaaa"},
         "response": {"answer": "a", "abstained": False, "evidence": []}, "status": "OK"}])
    rounds = data.list_rounds(tmp_path)
    assert [(r["label"], r["chunks"], r["commit"]) for r in rounds] == [("#41", "v4.14", "abc1234")]
    assert all(v is None for v in rounds[0]["metrics"].values())
    assert data.round_items(rounds[0]["id"], tmp_path)[0]["answer"] == "a"


def test_server_log_matches_request_ids(tmp_path):
    _w(tmp_path / "server-x.jsonl", [
        {"request_id": "r1", "response": {}, "config": {"index_version": "eval-v4.13-x"}, "status": "OK"},
        {"request_id": "other", "response": {}, "config": {"index_version": "v"}}])
    _w(tmp_path / "server-x.retrieval.jsonl", [{"request_id": "r1", "stage": "bm25", "candidates": []}])
    logs = data.server_log(["r1", "r2"], tmp_path)
    assert logs["r1"]["record"]["status"] == "OK" and len(logs["r1"]["stages"]) == 1
    assert logs["r2"] == {"record": None, "stages": []}


def test_verdicts():
    assert dash.verdict({"status": "OK", "answerable": True, "answer": 1, "evidence": 1}) == ("정답", "ok")
    assert dash.verdict({"status": "OK", "answerable": True, "answer": 1, "evidence": 0})[1] == "part"
    assert dash.verdict({"status": "NO_EVIDENCE", "answerable": True, "refused": True})[0] == "오거부"
    assert dash.verdict({"status": "OK", "answerable": False, "abstention_ok": False})[0] == "거부 실패"
    assert dash.verdict({"status": "TIMEOUT", "answerable": True})[1] == "fail"


def test_stage_rows_mark_gold_page():
    stages = [{"stage": "rrf", "latency_ms": 3.2, "candidates": [
        {"chunk_id": "MAN-LASER-CVL2508#p041#02", "rank": 6}, {"chunk_id": "MAN-LASER-CVL2508#p100#01", "rank": 1}]}]
    row = dash.stage_rows(stages, [{"document_id": "MAN-LASER-CVL2508", "pdf_page": 41}])[0]
    assert row["detail"].startswith("정답 쪽 6위 · 1 레이저 p100#01 · 6 레이저 p41#02 ✓")
    assert row["ms"] == "3 ms"


def test_test_metrics_composite_is_day3_rule():
    m = dash.test_metrics([{"answer": 7, "answer_graded_n": 10, "evidence": 9, "answerable_n": 10, "hit5": 8,
                            "abstention": 1, "false_answer": 1, "negative_n": 2, "p95_ms": 900, "tokens_total": 5}])
    assert round(m["Composite"], 2) == round(0.7 * 70 + 0.3 * 90, 2) and m["False Answer"] == 50


def test_execute_saves_run_and_scores(tmp_path):
    golds = results.load_golds()
    gold = golds["holdout_gold"][:3]
    seen = []

    def handler(request):
        body = json.loads(request.content)
        seen.append(body["request_id"])
        return httpx.Response(200, json={"answer": "모름", "abstained": True, "evidence": [],
                                         "retrieved_chunk_ids": [], "usage": {"total_tokens": 0}})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    run = testrun.execute("http://x", {"holdout_gold": gold}, "all", workers=2, client=client,
                          runs_dir=tmp_path / "runs", tests_dir=tmp_path / "tests")
    assert run["n"] == 3 and len(seen) == 3 and all(r.startswith(run["id"]) for r in seen)
    assert data.list_test_runs(tmp_path / "tests")[0]["id"] == run["id"]
    sc = testrun.score_run(run, {"holdout_gold": gold}, tmp_path / "tests")
    s, rows = sc["holdout_gold"]
    assert len(rows) == 3 and s["n"] == 3
    missed = testrun.missed_latest([run], {"holdout_gold": gold}, tmp_path / "tests")
    assert missed["holdout_gold"] == {r["question_id"] for r in rows if dash.is_miss(r)}


def test_changes_between_runs():
    ok = {"status": "OK", "answerable": True, "answer": 1, "evidence": 1}
    bad = {"status": "OK", "answerable": True, "answer": 0, "evidence": 0}
    now = [{**bad, "question_id": "a"}, {**bad, "question_id": "b"}, {**ok, "question_id": "c"}]
    before = [{**ok, "question_id": "a"}, {**bad, "question_id": "b"}, {**bad, "question_id": "c"}]
    assert testrun.changes(now, before) == {"a": "새로 틀림", "b": "그대로", "c": "고쳐짐"}


def test_pick_questions_scopes():
    rows = [{"question_id": str(i)} for i in range(30)]
    assert len(dash.pick_questions(rows, "rand", seed=1)) == 10
    assert dash.pick_questions(rows, "miss", {"3"}) == [{"question_id": "3"}]
    assert len(dash.pick_questions(rows, "all")) == 30

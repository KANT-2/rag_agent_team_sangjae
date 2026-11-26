"""항목 빈칸 채우기 (TOK_ITEM_DIR) — 작은 가짜 자료로 선택 규칙만 확인한다 (실제 자료는 PDF 파생물이라 Git에 없음)."""
import json

from app import item_select


def _write(tmp_path):
    recs = [
        {"chunk_id": "C1", "document_id": "D", "pdf_page": 1, "items": [
            {"item_id": "C1#i01", "topic": "모뎀 속도", "kind": "spec", "models": ["MFC-T930DW"],
             "quote": "모뎀 속도 33,600bps", "asks": ["모뎀 속도는 얼마인가요?"]}]},
        {"chunk_id": "C2", "document_id": "D", "pdf_page": 2, "items": [
            {"item_id": "C2#i01", "topic": "주소록 저장 개수", "kind": "spec", "models": ["MFC-T930DW"],
             "quote": "주소록 최대 200개 저장", "asks": ["주소록에 몇 개 저장되나요?"]}]},
    ]
    # BM25 IDF가 0이 되지 않도록 관계없는 항목을 몇 개 더 둔다
    recs += [{"chunk_id": f"X{i}", "document_id": "D", "pdf_page": 10 + i, "items": [
        {"item_id": f"X{i}#i01", "topic": f"기타 항목 {i}", "kind": "spec", "models": ["MFC-T930DW"],
         "quote": f"용지 걸림 해결 단계 {i}", "asks": ["용지가 걸렸어요"]}]} for i in range(6)]
    (tmp_path / item_select.JSONL).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
    return str(tmp_path)


def test_segments_need_two_parts_and_drop_model_names():
    assert item_select.segments("MFC-T930DW 모뎀 속도는?") == []
    segs = item_select.segments("MFC-T930DW 모뎀 속도 차이와 주소록 저장 개수 차이를 알려 주세요")
    assert len(segs) == 2 and all("MFC" not in s for s in segs)
    # 모델명 뒤에 조사가 바로 붙으면('…DW의') 모델명이 조각에 남는다 — 알려진 동작, TOK_ITEM_FIX는 추론 오거부가 늘어 꺼 둠
    assert "MFC-T930DW의" in item_select.segments("MFC-T930DW의 모뎀 속도 차이와 주소록 저장 개수 차이를 알려 주세요")[0]


def test_select_adds_only_missing_cells(tmp_path):
    d = _write(tmp_path)
    item_select.load.cache_clear()
    q = "MFC-T930DW 모뎀 속도 최대값과 주소록 저장 개수 최대값을 알려 주세요"
    picked = item_select.select(q, ["MFC-T930DW"], ["C1"], directory=d, min_score=0.1)
    assert [cid for _, cid, _ in picked] == ["C2"]            # C1은 이미 문맥에 있음
    assert picked[0][2].startswith("주소록 저장 개수: ")
    assert (tmp_path / item_select.PKL).exists()               # 첫 호출 때 BM25를 만들어 둠


def test_items_dir_returns_local_folder(monkeypatch, tmp_path):
    monkeypatch.setenv("TOK_ITEM_DIR", str(tmp_path))
    assert item_select.items_dir() == str(tmp_path)


def test_db_keys_follow_index_version():
    keys = item_select.db_keys("v5.4-openai-1024")
    assert keys == {"items-v1.jsonl": "items-v1-jsonl@v5.4-openai-1024", "items-v1-bm25.pkl": "items-v1-bm25@v5.4-openai-1024"}

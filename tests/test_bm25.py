from app.bm25 import BM25Index, tokenize
from scripts.build_bm25 import check_same_ids


def test_tokenize_keeps_product_code_as_one_token():
    toks = tokenize("MFC-L2805DW로 원본 서류를 연속 스캔")
    assert "mfc-l2805dw" in toks
    assert "2805" not in toks and "mfc" not in toks
    assert {"원본", "서류", "연속", "스캔"} <= set(toks)
    assert "mfc-l2805dw" in tokenize("mfc l2805dw")  # 질문 표기 변형도 같은 토큰


def _chunks():
    def c(cid, models, doc, text):
        return {"chunk_id": cid, "applicable_models": models, "document_id": doc, "text": text}
    L, I = "MAN-LASER-CVL2508", "MAN-INKJET-CVT830"
    return [
        c("L#p052#01", ["DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"], L, "ADF 최대 50매 표준 용지"),
        c("L#p622#08", ["HL-L2464DW", "MFC-L2805DW"], L, "소비 전력 피크 약 920 W"),
        c("L#p100#01", ["HL-L2464DW"], L, "ADF 없음 토너 교체"),
        c("I#p064#01", ["DCP-T830DW"], I, "ADF 최대 20매"),
    ]


def test_search_filters_by_model_before_topk():
    idx = BM25Index.build(_chunks())
    hits = idx.search("ADF 최대 몇 매", products=["MFC-L2805DW"], k=5)
    assert [h["chunk_id"] for h in hits] == ["L#p052#01"]
    assert hits[0]["rank"] == 1 and hits[0]["stage"] == "bm25"
    # 필터에 맞는 근거가 없으면 다른 모델로 넓히지 않는다
    assert idx.search("ADF 최대 몇 매", products=["DCP-T530DW"]) == []
    # 모델이 없으면 문서 필터, 그것도 없으면 전체
    assert {h["chunk_id"] for h in idx.search("ADF", documents=["MAN-INKJET-CVT830"])} == {"I#p064#01"}
    assert len(idx.search("ADF")) == 3


def test_check_same_ids():
    chunks = _chunks()
    assert check_same_ids([c["chunk_id"] for c in chunks], chunks) == []
    assert check_same_ids(["L#p052#01"], chunks)

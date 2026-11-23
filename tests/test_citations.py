from app.citations import check_citations

L = "MAN-LASER-CVL2508"


def ch(cid, page, models, doc=L):
    return {"chunk_id": cid, "document_id": doc, "pdf_page": page, "applicable_models": models,
            "title": "t", "section_path": "Home > x", "source_url": f"https://x/PDF.pdf#page={page}"}


ADF = ch("L#p052#01", 52, ["DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"])
COPY_480 = ch("L#p622#12", 622, ["HL-L2464DW", "DCP-L2605DW", "MFC-L2805DW"])
COPY_490 = ch("L#p623#01", 623, ["DCP-L2640DW", "MFC-L2885DW"])
PEAK = ch("L#p622#08", 622, ["HL-L2464DW", "DCP-L2605DW", "DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"])


def test_drops_cross_model_citation():
    # DCP-L2605DW는 ADF 절 대상이 아님 → ADF 청크를 근거로 쓰면 안 됨
    r = check_citations(["DCP-L2605DW"], [ADF])
    assert r.evidence == [] and r.cross_model == ["L#p052#01"] and r.uncovered == ["DCP-L2605DW"]
    r = check_citations(["MFC-L2805DW"], [ADF])
    assert r.evidence == [{"document_id": L, "pdf_page": 52, "title": "t", "section": "Home > x",
                           "url": "https://x/PDF.pdf#page=52"}]


def test_similar_spec_rows_by_model():
    # MFC-L2885DW 복사 소비 전력: 480 W 행(622)은 다른 모델 → 버리고 490 W 행(623)만
    r = check_citations(["MFC-L2885DW"], [COPY_480, COPY_490])
    assert [e["pdf_page"] for e in r.evidence] == [623]
    assert r.cross_model == ["L#p622#12"]


def test_only_retrieved_chunks_can_be_cited():
    r = check_citations(["MFC-L2805DW"], [ADF, PEAK], retrieved_ids=["L#p622#08"])
    assert [e["pdf_page"] for e in r.evidence] == [622]
    assert r.dropped == [{"chunk_id": "L#p052#01", "reason": "not_retrieved"}]


def test_same_page_once_and_max_five():
    r = check_citations(["MFC-L2805DW"], [PEAK, COPY_480])  # 둘 다 622쪽
    assert len(r.evidence) == 1 and r.kept_chunk_ids == ["L#p622#08", "L#p622#12"]
    many = [ch(f"L#p{p:03d}#01", p, ["MFC-L2805DW"]) for p in range(100, 108)]
    r = check_citations(["MFC-L2805DW"], many)
    assert len(r.evidence) == 5 and sum(d["reason"] == "over_limit" for d in r.dropped) == 3


def test_two_model_question_reports_coverage():
    r = check_citations(["MFC-L2805DW", "MFC-L2885DW"], [COPY_480, COPY_490])
    assert r.supports == {"MFC-L2805DW": ["L#p622#12"], "MFC-L2885DW": ["L#p623#01"]}
    assert r.uncovered == []
    r = check_citations(["MFC-L2805DW", "DCP-T830DW"], [COPY_480])
    assert r.uncovered == ["DCP-T830DW"] and len(r.evidence) == 1  # 한쪽만 근거 → 그 부분만 답하고 밝히기


def test_no_products_keeps_everything():
    r = check_citations([], [ADF, PEAK])
    assert len(r.evidence) == 2 and r.dropped == [] and r.uncovered == []


def test_not_listed_model_is_negative_evidence():
    # v4.5: 'LAN (…/MFC-L2805DW/…)' 목록에 없는 HL-L2464DW → 같은 청크가 '해당 없음' 근거 (DEV-06)
    lan = {"chunk_id": "MAN-LASER-CVL2508#p627#13", "document_id": "MAN-LASER-CVL2508", "pdf_page": 627,
           "applicable_models": ["DCP-L2605DW", "DCP-L2640DW", "MFC-L2805DW", "MFC-L2885DW"],
           "not_applicable_models": ["HL-L2464DW"]}
    r = check_citations(["HL-L2464DW", "MFC-L2805DW"], [lan], retrieved_ids=[lan["chunk_id"]])
    assert r.uncovered == [] and r.negative == {"HL-L2464DW": [lan["chunk_id"]]}
    assert r.evidence[0]["pdf_page"] == 627
    other = {**lan, "chunk_id": "x", "not_applicable_models": []}
    assert check_citations(["HL-L2464DW"], [other]).cross_model == ["x"]

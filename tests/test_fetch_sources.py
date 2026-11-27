import hashlib

from scripts import fetch_sources as fs


def test_sources_csv_lists_all_official_documents():
    # BROTHER10-PUBLIC-v3 includes two brochures.
    rows = fs.load_sources()
    assert [r["document_id"] for r in rows] == ["MAN-INKJET-CVT830", "MAN-LASER-CVL2508",
                                                "QSG-INKJET-CVT830", "QSG-LASER-CVL2480",
                                                "BRO-INKJET-T830", "BRO-LASER-L2805"]
    assert {r["sha256"] for r in rows} == {
        "8887de50224f50958ce4652873feb1761904176854e3f70517e6710a9d401287",
        "b53fe97856ebb4cf5c7c1a1f0c21893452bd70337363a4e16e4f5b64e0992280",
        "9c48b9b77861f38384c260dc3156bbc616ab35d113d21de8aad74b7b90891c10",
        "46ae3f930e39901434c11ebaf7dd18d31102f2bff567b783cf2aa074eb1ee43b",
        "9e91abc9a92ca6fa0e7ff5178b2228d5fa931732b4cde043a616051524f7adad",
        "74f6a2f8f628ae346593f52b6d330a0cba95e2f8f9f4edc53d5f2c27e9988949",
    }
    assert all(r["source_url"].startswith(("https://support.brother.com/", "https://download.brother.com/",
                                           "https://www.brother-korea.com/"))
               for r in rows)


def test_faq_availability_covers_all_targets_and_matches_rules():
    import csv
    import json

    from app.products import all_targets

    root = fs.ROOT
    with (root / "sources" / "faq_availability.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert sorted(r["product_code"] for r in rows) == sorted(all_targets())
    registered = {r["product_code"] for r in rows if r["kr_faq_registered"] == "yes"}
    assert registered == {"DCP-T730DW", "DCP-T830DW", "MFC-T930DW", "MFC-L2805DW"}  # Portal 공지
    assert all(r["body_used"] == "no" for r in rows)  # 본문 미사용 결정
    rules = json.loads((root / "app" / "synonyms.json").read_text(encoding="utf-8"))["rules"]
    faq_rules = sum(1 for r in rules if r.get("source") == "faq-view")
    assert sum(int(r["rewrite_rules_from_list"]) for r in rows) == faq_rules


def test_verify_detects_ok_missing_and_mismatch(tmp_path):
    body = b"fake pdf"
    row = {"file_name": "x.pdf", "sha256": hashlib.sha256(body).hexdigest()}

    assert fs.verify(row, tmp_path) == (False, "파일 없음")

    (tmp_path / "x.pdf").write_bytes(body)
    assert fs.verify(row, tmp_path) == (True, "OK")

    (tmp_path / "x.pdf").write_bytes(b"other")
    ok, msg = fs.verify(row, tmp_path)
    assert not ok and msg.startswith("해시 불일치")

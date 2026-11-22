import hashlib

from scripts import fetch_sources as fs


def test_sources_csv_lists_both_official_documents():
    rows = fs.load_sources()
    assert [r["document_id"] for r in rows] == ["MAN-INKJET-CVT830", "MAN-LASER-CVL2508"]
    assert {r["sha256"] for r in rows} == {
        "8887de50224f50958ce4652873feb1761904176854e3f70517e6710a9d401287",
        "b53fe97856ebb4cf5c7c1a1f0c21893452bd70337363a4e16e4f5b64e0992280",
    }
    assert all(r["source_url"].startswith("https://support.brother.com/") for r in rows)


def test_verify_detects_ok_missing_and_mismatch(tmp_path):
    body = b"fake pdf"
    row = {"file_name": "x.pdf", "sha256": hashlib.sha256(body).hexdigest()}

    assert fs.verify(row, tmp_path) == (False, "파일 없음")

    (tmp_path / "x.pdf").write_bytes(body)
    assert fs.verify(row, tmp_path) == (True, "OK")

    (tmp_path / "x.pdf").write_bytes(b"other")
    ok, msg = fs.verify(row, tmp_path)
    assert not ok and msg.startswith("해시 불일치")

"""공식 설명서 PDF를 받고 SHA-256을 sources.csv 값과 대조한다 (#6).

PDF는 재배포 금지라 Git에 넣지 않는다. 대신 이 스크립트로 누구나 같은 파일을 받는다.

    python scripts/fetch_sources.py           # 없는 파일만 받고, 전부 해시 확인
    python scripts/fetch_sources.py --check   # 받지 않고 해시만 확인

두 줄 모두 OK가 나와야 한다. 하나라도 다르면 종료 코드 1.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES_CSV = ROOT / "sources" / "sources.csv"
RAW_DIR = ROOT / "data" / "raw"
USER_AGENT = "Mozilla/5.0 (rag-agent-team data fetch)"


def load_sources(path: Path = SOURCES_CSV) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp, tmp.open("wb") as out:
        while chunk := resp.read(1 << 20):
            out.write(chunk)
    tmp.replace(dest)


def verify(row: dict[str, str], raw_dir: Path = RAW_DIR) -> tuple[bool, str]:
    path = raw_dir / row["file_name"]
    if not path.exists():
        return False, "파일 없음"
    actual = sha256_of(path)
    if actual != row["sha256"]:
        return False, f"해시 불일치 ({actual[:12]}…)"
    return True, "OK"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="다운로드 없이 해시만 확인")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    ok_all = True
    for row in load_sources():
        path = args.raw_dir / row["file_name"]
        if not args.check and not path.exists():
            print(f"받는 중: {row['file_name']} ← {row['source_url']}")
            download(row["source_url"], path)
        ok, msg = verify(row, args.raw_dir)
        ok_all &= ok
        print(f"{row['document_id']}: {msg}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())

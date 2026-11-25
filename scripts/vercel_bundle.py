"""Vercel 배포 묶음 만들기: python scripts/vercel_bundle.py [--out <폴더>]

저장소는 KANT-2 조직의 비공개 저장소라 Vercel Hobby의 Git 연결을 쓸 수 없고, BM25 색인(index/bm25.pkl)은
Git에 없다. 그래서 서버 코드와 색인을 한 폴더에 묶어 Vercel CLI로 올린다.

묶음 = app/ (커밋된 내용, git archive) + index/bm25.pkl + deploy/vercel/의 index.py·vercel.json·requirements.txt·.vercelignore
.env·PDF·청크 원본·실행 로그는 넣지 않는다. 비밀(OPENAI_API_KEY, DATABASE_URL)은 Vercel 프로젝트 환경변수에 둔다.

배포 (묶음은 git 저장소 밖에 만든다. 저장소 안에서 올리면 Vercel Hobby가 커밋 작성자를 확인해 배포를 막는다):
    python scripts/vercel_bundle.py                       # 기본: %TEMP%/brother-rag-vercel
    cd %TEMP%/brother-rag-vercel
    npx vercel link --yes --project brother-rag-agent     # 처음 한 번 (이후 .vercel 폴더를 묶음 재생성 때도 보존)
    npx vercel deploy --prod --yes
"""
from __future__ import annotations

import argparse
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "deploy" / "vercel"
BM25 = ROOT / "index" / "bm25.pkl"
TEMPLATE_FILES = ("index.py", "vercel.json", "requirements.txt", ".vercelignore")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def bm25_meta(path: Path) -> dict:
    """build_bm25.py가 옆에 남기는 bm25.meta.json (청크 버전·개수·sha)."""
    side = path.with_suffix(".meta.json")
    return json.loads(side.read_text(encoding="utf-8")) if side.exists() else {}


def build(out: Path, ref: str = "HEAD", bm25: Path = BM25) -> dict:
    if not bm25.exists():
        raise SystemExit(f"{bm25}가 없어요. python scripts/build_bm25.py로 먼저 만드세요.")
    keep = out / ".vercel"
    saved = None
    if keep.exists():  # vercel link 정보는 다시 만들 때도 보존
        saved = out.parent / ".vercel-link-tmp"
        shutil.rmtree(saved, ignore_errors=True)
        shutil.move(str(keep), saved)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    if saved:
        shutil.move(str(saved), keep)

    archive = subprocess.run(["git", "archive", "--format=tar", ref, "app"], cwd=ROOT, check=True,
                             capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(out, filter="data")
    (out / "index").mkdir()
    shutil.copy2(bm25, out / "index" / "bm25.pkl")
    for name in TEMPLATE_FILES:
        shutil.copy2(TEMPLATE / name, out / name)
    return {"commit": git("rev-parse", ref), "bm25": bm25_meta(bm25)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()) / "brother-rag-vercel",
                        help="묶음 폴더 (git 저장소 밖이어야 Vercel Hobby가 배포를 막지 않음)")
    parser.add_argument("--ref", default="HEAD", help="묶을 커밋 (기본 HEAD). 커밋 안 된 app/ 변경은 들어가지 않는다")
    args = parser.parse_args()
    if git("status", "--porcelain", "--", "app"):
        print("주의: app/에 커밋 안 된 변경이 있어요. 묶음에는 커밋된 내용만 들어가요.", file=sys.stderr)
    info = build(args.out, args.ref)
    meta = info["bm25"]
    print(f"묶음: {args.out}")
    print(f"커밋: {info['commit']}  (Vercel 환경변수 GIT_COMMIT을 이 값으로)")
    print(f"BM25: {meta.get('chunks_version')} · {meta.get('n_chunks')}청크 · sha {str(meta.get('chunks_sha256'))[:12]}…"
          "  (Vercel INDEX_VERSION·Supabase 색인과 같은 청크인지 확인)")


if __name__ == "__main__":
    main()

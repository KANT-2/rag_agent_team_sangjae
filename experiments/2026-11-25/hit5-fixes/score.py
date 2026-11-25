"""v5 기준·A(BM25 1위 보장)·B1(+page_span 인용)·B2(+근거 순서 ID)·C(B1+QSG 쪼개기)를 원래/고친 정답표로 채점.
회차 수가 달라 회당 평균으로 비교한다.
사용: python score.py <v5 chunks.jsonl> [<v5.1 chunks.jsonl>]   (청크는 Git 밖 자료, page_span 조회용)"""
import importlib.util, json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
R = HERE.parents[2]; E = R / "experiments/2026-11-24/reports/contest224-final"
RUNS = [HERE / "runs", HERE.parent / "v5-224-compare/runs"]
spec = importlib.util.spec_from_file_location("m224", E / "metrics_3806010.py")
M = importlib.util.module_from_spec(spec); sys.path.insert(0, str(E)); spec.loader.exec_module(M)
GOLDS = {"원래": M.load_jsonl(E / "gold-224.jsonl"), "고침": M.load_jsonl(HERE / "gold-224-v2.jsonl")}
v5 = Path(sys.argv[1]) if len(sys.argv) > 1 else R / "data/chunks/chunks.jsonl"
META = {"v5": M.load_chunk_meta(v5), "v5.1": M.load_chunk_meta(Path(sys.argv[2]) if len(sys.argv) > 2 else v5)}
CONF = [("v5 기준", "v5-224", 3, "v5"), ("A BM25 1위 보장", "guard-224", 3, "v5"), ("B1 A+두 쪽 인용", "b1-224", 1, "v5"),
        ("B2 B1+근거 순서 ID", "b2-224", 1, "v5"), ("C B1+QSG 쪼개기", "c-224", 1, "v5.1")]
both = lambda r: bool(r["answerable"] and r["answer"] == 1 and r["evidence"] == 1)
watch = ["B4-MI-S41", "B4-QI-S31", "B4-QI-S44-M", "B4-QL-S04-M", "B4-QL-S30-M", "B4-QL-S35-M", "B4-ML-S21", "B4-ML-S45-M", "B4-MI-S17-M", "B4-QL-S42-M", "B4-QI-S40"]
for gname, gold in GOLDS.items():
    ans = [g["question_id"] for g in gold if g.get("type") == "answerable"]
    print(f"\n=== 정답표 {gname} (회당 평균, 정답형 {len(ans)}) ===")
    print("| 설정 | 회차 | 답·인용 동시 | 답 | 인용 | Hit@5 |")
    detail = {}
    for label, prefix, n, meta in CONF:
        tot = {"both": 0, "a": 0, "e": 0, "h": 0}; per = {q: [] for q in watch}
        ok = 0
        for i in range(1, n + 1):
            p = next((d / f"{prefix}-r{i}.jsonl" for d in RUNS if (d / f"{prefix}-r{i}.jsonl").exists()), None)
            if p is None:
                continue
            ok += 1
            recs = [M.normalize_record(r) for r in M.load_jsonl(p)]
            s, rows = M.evaluate(gold, recs, META[meta]); rows = {r["question_id"]: r for r in rows}
            tot["both"] += sum(both(rows[q]) for q in ans); tot["a"] += s["answer"]; tot["e"] += s["evidence"]; tot["h"] += s["hit5"]
            for q in watch:
                r = rows[q]; per[q].append(("H" if r["hit5"] else "h") + ("A" if r["answer"] == 1 else "a") + ("E" if r["evidence"] == 1 else "e"))
        if not ok:
            print(f"| {label} | 0 | - | - | - | - |"); continue
        f = lambda v: f"{v / ok:.1f}"
        print(f"| {label} | {ok} | {f(tot['both'])} | {f(tot['a'])} | {f(tot['e'])} | {f(tot['h'])} |")
        detail[label] = per
    if gname == "원래":
        print("\n문항별 (H/h=Hit@5, A/a=답, E/e=인용; 회차별)")
        for q in watch:
            print(f"  {q:13} " + " | ".join(f"{lab.split()[0]} {','.join(detail[lab][q])}" for lab in detail))

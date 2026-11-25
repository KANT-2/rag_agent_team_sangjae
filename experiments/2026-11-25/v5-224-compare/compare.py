"""같은 코드(main f95ebdd)·같은 224 정답표·채점기로 v4.13.3 청크 vs v5 청크 3회씩 비교.
사용: python compare.py <v4.13.3 chunks.jsonl> <v5 chunks.jsonl>   (청크는 Git 밖 자료, page_span 조회용)"""
import importlib.util, json, sys, math, random
from collections import Counter
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
E = ROOT / "experiments/2026-11-24/reports/contest224-final"
spec = importlib.util.spec_from_file_location("m224", E / "metrics_3806010.py")
M = importlib.util.module_from_spec(spec); sys.path.insert(0, str(E)); spec.loader.exec_module(M)
gold = M.load_jsonl(E / "gold-224.jsonl")
ans = [g["question_id"] for g in gold if g.get("type") == "answerable"]
neg = [g["question_id"] for g in gold if g.get("type") != "answerable"]
META = {"v4133": M.load_chunk_meta(Path(sys.argv[1]) if len(sys.argv) > 1 else None),
        "v5": M.load_chunk_meta(Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data/chunks/chunks.jsonl")}

def load(prefix, meta):
    out = []
    for i in (1, 2, 3):
        recs = [M.normalize_record(r) for r in M.load_jsonl(HERE / f"runs/{prefix}-r{i}.jsonl")]
        s, rows = M.evaluate(gold, recs, meta)
        lat = [r["latency_ms"]["total"] for r in recs if r.get("status") in ("OK", "NO_EVIDENCE")]
        out.append((s, {r["question_id"]: r for r in rows}, lat, recs))
    return out

both = lambda r: bool(r["answerable"] and r["answer"] == 1 and r["evidence"] == 1)
res = {"v4133": load("v4133-224", META["v4133"]), "v5": load("v5-224", META["v5"])}
per = {}
for k, runs in res.items():
    b = sum(both(r[1][q]) for r in runs for q in ans)
    a = sum(r[0]["answer"] for r in runs); e = sum(r[0]["evidence"] for r in runs); h = sum(r[0]["hit5"] for r in runs)
    ab = sum(1 for r in runs for q in neg if r[1][q]["abstention_ok"])
    lat = sorted(x for r in runs for x in r[2])
    p = lambda q: lat[max(0, math.ceil(q / 100 * len(lat)) - 1)] / 1000
    per[k] = {q: sum(both(r[1][q]) for r in runs) for q in ans}
    maj = sum(1 for q in ans if per[k][q] >= 2)
    print(f"{k}: 동시 {b}/603 ({100*b/603:.1f}%) · 회차별 {[sum(both(r[1][q]) for q in ans) for r in runs]} · 답 {a} · 인용 {e} · Hit@5 {h}/603 · 정상거부 {ab}/69 · 다수결 {maj}/201 · P50/P95 {p(50):.2f}/{p(95):.2f}초")
d = [per["v5"][q] - per["v4133"][q] for q in ans]
print(f"차이(v5−v4.13.3) {sum(d):+d}/603 = {100*sum(d)/603:+.2f}%p")
random.seed(0); bs = []
for _ in range(5000):
    s = [random.randrange(len(ans)) for _ in ans]
    bs.append(100 * sum(d[i] for i in s) / (3 * len(ans)))
bs.sort(); print(f"문항 묶음 부트스트랩 95% 구간 {bs[125]:+.2f}~{bs[4874]:+.2f}%p")
up = sorted((q, per['v4133'][q], per['v5'][q]) for q in ans if per["v5"][q] - per["v4133"][q] >= 2)
dn = sorted((q, per['v4133'][q], per['v5'][q]) for q in ans if per["v4133"][q] - per["v5"][q] >= 2)
print("v5에서 2회 이상 좋아짐:", up); print("v5에서 2회 이상 나빠짐:", dn)
mv = Counter("up" if x > 0 else "down" for x in d if x)
print("1회 이상 변동 문항:", dict(mv))
json.dump({"per": per, "up": up, "down": dn}, open(HERE / "문항별.json", "w", encoding="utf-8"), ensure_ascii=False)

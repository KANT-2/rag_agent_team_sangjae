"""224문항 3회 (동시 8건). 사용: python run_224.py <서버 URL> <이름>   예) http://127.0.0.1:8030 v5-224
기록은 이 폴더 runs/<이름>-r{1,2,3}.jsonl, 형식은 eval/run_eval.py와 같다."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "eval"))
import httpx, run_eval

GOLD = ROOT / "experiments/2026-11-24/reports/contest224-final/gold-224.jsonl"
qs = [json.loads(l) for l in GOLD.open(encoding="utf-8")]
URL = sys.argv[1]
client = httpx.Client(limits=httpx.Limits(max_connections=16))
for rep in (1, 2, 3):
    run_id = f"{sys.argv[2]}-r{rep}"
    t0 = time.time()
    def one(q):
        rid = f"{run_id}-{q['question_id']}"
        res = run_eval.call_invoke(client, URL, q["question"], rid)
        return {"request_id": rid, "question_id": q["question_id"], "question": q["question"],
                "products": q.get("products"), "commit": "f95ebdd", "config": {"mode": "hybrid", "index": sys.argv[2]},
                "response": res["response"], "status": res["status"],
                "latency_ms": {"total": res["total_ms"], "retrieval": None, "rerank": None, "generation": None},
                "retry_count": res["retry_count"], "calls": [], "error": res["error"], "cache_hit": None, "rewrite": None}
    with ThreadPoolExecutor(8) as pool:
        recs = list(pool.map(one, qs))
    out = HERE / "runs" / f"{run_id}.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8")
    from collections import Counter
    print(run_id, f"{time.time() - t0:.0f}s", Counter(r["status"] for r in recs), flush=True)

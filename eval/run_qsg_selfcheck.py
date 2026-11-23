"""자체 50문항을 app.pipeline.answer로 직접 실행 (작업 트리 = Day-2 브랜치, v4.8 색인)."""
import json, sys, time
sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")
from concurrent.futures import ThreadPoolExecutor
from app.pipeline import answer

gold_path, out_path = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(gold_path, encoding="utf-8")]


def run(r):
    t = time.perf_counter()
    try:
        res = answer(r["question"], "qsg50-" + r["question_id"])
        err = None
    except Exception as e:  # noqa: BLE001
        res, err = {}, f"{type(e).__name__}: {e}"
    resp = res.get("response") or {}
    cands = []
    for st in res.get("stages") or []:
        if st.get("candidates"):
            cands = [c["chunk_id"] for c in st["candidates"]]
    return {"question_id": r["question_id"], "question": r["question"], "status": res.get("status"),
            "answer": resp.get("answer"), "abstained": resp.get("abstained"),
            "evidence": [{"document_id": e.get("document_id"), "pdf_page": e.get("pdf_page"),
                          "chunk_id": e.get("chunk_id")} for e in resp.get("evidence") or []],
            "last_stage": (res.get("stages") or [{}])[-1].get("stage"), "candidates": cands[:10],
            "products": res.get("products"), "rewrite": res.get("rewrite"),
            "latency_s": round(time.perf_counter() - t, 1), "error": err}


with ThreadPoolExecutor(max_workers=4) as ex:
    results = list(ex.map(run, rows))
with open(out_path, "w", encoding="utf-8", newline="\n") as f:
    for x in results:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")
print("done", len(results), sum(1 for x in results if x["error"]))

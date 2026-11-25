"""저장된 bm25·vector·rrf 후보로 '검색기별 상위 보장' 규칙을 모의 실험 (224문항, v5 r1 기록).
기준: 실제 최종 retrieved_chunk_ids 상위 5. 규칙: 최종 상위 5에 bm25 상위 K / vector 상위 K가 없으면 끼워 넣는다
(끼워 넣은 만큼 최종 목록 뒤쪽 비보장 항목이 밀려남)."""
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R = Path(r"C:\dev\rag_wt_dash")
E = R / "experiments/2026-11-24/reports/contest224-final"
gold = {g["question_id"]: g for g in map(json.loads, (E / "gold-224.jsonl").open(encoding="utf-8"))}
recs = {r["question_id"]: r for r in map(json.loads, (R / "runs/v5-224-r1.jsonl").open(encoding="utf-8"))}
st = {}
for s in map(json.loads, (R / "runs/server-v5-224.retrieval.jsonl").open(encoding="utf-8")):
    if s["request_id"] and s["request_id"].startswith("v5-224-r1-"):
        st.setdefault(s["request_id"][10:], {}).setdefault(s["stage"], [c["chunk_id"] for c in sorted(s.get("candidates") or [], key=lambda c: c["rank"])])
page = lambda cid: (cid.split("#")[0], int(cid.split("#")[1][1:]))
ans = [q for q, g in gold.items() if g.get("type") == "answerable"]

def apply(final, s, kb, kv, slots=5):
    top = list(final[:slots])
    must = [c for c in s.get("bm25", [])[:kb]] + [c for c in s.get("vector", [])[:kv]]
    for c in must:
        if c in top:
            continue
        # 보장 아닌 맨 뒤 항목과 교체
        for j in range(len(top) - 1, -1, -1):
            if top[j] not in must:
                top[j] = c
                break
    rest = [c for c in final if c not in top]
    return top + rest

def hit(q, ids):
    gp = {(x["document_id"], x["pdf_page"]) for x in gold[q].get("gold", [])}
    return any(page(c) in gp for c in ids[:5])

base = {q: hit(q, recs[q]["response"].get("retrieved_chunk_ids") or []) for q in ans}
print("기준 Hit@5", sum(base.values()), "/", len(ans))
for kb, kv in [(1, 0), (2, 0), (3, 0), (1, 1), (2, 1), (2, 2), (3, 1)]:
    new = {q: hit(q, apply(recs[q]["response"].get("retrieved_chunk_ids") or [], st.get(q, {}), kb, kv)) for q in ans}
    gain = [q for q in ans if new[q] and not base[q]]; loss = [q for q in ans if base[q] and not new[q]]
    print(f"bm25 상위{kb} + vector 상위{kv} 보장: Hit@5 {sum(new.values())} (+{len(gain)} −{len(loss)}) 잃음 {loss}")

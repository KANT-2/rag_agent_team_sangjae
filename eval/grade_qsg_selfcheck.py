import json, sys, re
sys.stdout.reconfigure(encoding="utf-8")
gold = {json.loads(l)["question_id"]: json.loads(l) for l in open(sys.argv[1], encoding="utf-8")}
runs = [json.loads(l) for l in open(sys.argv[2], encoding="utf-8")]
REFUSE = re.compile(r"범위 밖|지원 대상.*아닙|찾지 못|근거.*없|확인할 수 없|제공된 설명서")
tot = {"ans": 0, "ev": 0, "hit5": 0, "n": 0, "rej_ok": 0, "rej_n": 0}
rows = []
for r in runs:
    g = gold[r["question_id"]]
    text = r["answer"] or ""
    keys = {(x["document_id"], x["pdf_page"]) for x in g["gold"]}
    cited = [(e["document_id"], e["pdf_page"]) for e in r["evidence"]]
    cand_pages = [(c.split("#")[0], int(c.split("#p")[1][:3])) for c in r["candidates"][:5]]
    if g["type"] == "answerable":
        tot["n"] += 1
        ok_ans = (not r["abstained"]) and all(any(k in text for k in grp) for grp in g["key_any"])
        ok_ev = bool(set(cited) & keys)
        hit = bool(set(cand_pages) & keys)
        tot["ans"] += ok_ans; tot["ev"] += ok_ev; tot["hit5"] += hit
        flag = "" if ok_ans and ok_ev else "  <<"
        rows.append(f"{r['question_id']} A={'O' if ok_ans else 'X'} E={'O' if ok_ev else 'X'} H={'O' if hit else 'X'} "
                    f"cited={[d[4:7]+str(p) for d,p in cited]} gold={[d[4:7]+str(p) for d,p in keys]}{flag}\n    Q: {g['question']}\n    A: {text[:230].replace(chr(10),' ')}")
    else:
        tot["rej_n"] += 1
        ok = bool(r["abstained"]) or bool(REFUSE.search(text))
        tot["rej_ok"] += ok
        rows.append(f"{r['question_id']} {g['type']} {'O' if ok else 'X <<'} abst={r['abstained']} cited={[d[4:7]+str(p) for d,p in cited]}\n    Q: {g['question']}\n    A: {text[:200].replace(chr(10),' ')}")
print("\n".join(rows))
n = tot["n"]
print(f"\n정답형 {n}: Answer {tot['ans']}/{n}  Evidence {tot['ev']}/{n}  Hit@5(후보) {tot['hit5']}/{n}")
print(f"거부형 {tot['rej_n']}: 올바른 거부 {tot['rej_ok']}/{tot['rej_n']}")
lat = sorted(r["latency_s"] for r in runs)
print("latency p50", lat[len(lat)//2], "p95", lat[int(len(lat)*0.95)-1], "max", lat[-1])

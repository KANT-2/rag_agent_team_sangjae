"""QSG 150문항(QG·QS·QV) 저장 응답 채점.

사용: python eval/grade_qsg_selfcheck.py <정답표.jsonl> <응답.jsonl>

판정 (11/24 보완)
- 정답형 Answer: abstained가 true가 아니고(필드가 빠지면 false로 봄, Day-2 공지), key_any의 모든 묶음에서 표현 하나 이상이 답에 있고,
  forbid 정규식(반대 사실·부정 뒤집기)이 하나도 없어야 통과.
- 정답형 Evidence: evidence_sets가 있으면 그 묶음 중 하나의 쪽을 모두 인용해야 통과
  (각주 본문이 다음 쪽에 있는 경우 등), 없으면 gold 쪽 중 하나라도 인용하면 통과.
- 거부형(범위 밖·근거 없음): Day-2 공지대로 abstained가 true일 때만 올바른 거부.
  답 문장에 '설명서' 같은 말이 있다고 거부로 치지 않는다 (지어낸 답이 거부로 집계되던 문제).
- Hit@5: 검색 후보 상위 5개 쪽이 gold 쪽과 겹치는지 (생성과 무관한 검색 지표).
"""
import json, sys, re
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")


sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics import _norm as norm, answer_paths_verdict  # noqa: E402  표기 정규화는 metrics.py와 한 곳에서 (특수 하이픈 'Wi‑Fi' 등)


def judge(g, r):
    """문항 하나 판정. 정답형이면 (ans, ev, hit, why), 거부형이면 (ok, why)."""
    text = r.get("answer") or ""
    cited = {(e["document_id"], e["pdf_page"]) for e in r.get("evidence") or []}
    if g["type"] != "answerable":
        ok = r.get("abstained") is True
        return ok, "" if ok else "abstained≠true"
    keys = {(x["document_id"], x["pdf_page"]) for x in g["gold"]}
    why = []
    # Day-2 공지: abstained가 빠지면 false(일반 답변)로 처리한다. true일 때만 거절로 보고 정답형에서 오답.
    if r.get("abstained") is True:
        why.append("abstained")
    elif r.get("error") or not text.strip():
        why.append("오류 또는 빈 답")
    flat = norm(text)
    def missing(groups):
        return [grp for grp in groups if not any(norm(k) in flat for k in grp)]

    miss = missing(g["key_any"])
    if g.get("answer_options") and not any(not missing(option) for option in g["answer_options"]):
        why.append("대안 답의 조건 미충족")
    if g.get("require") and not re.search(g["require"], text, re.IGNORECASE | re.DOTALL):
        why.append("필수 동작 순서 또는 조건 미충족")
    if miss:
        why.append(f"key 없음 {miss[0][:3]}")
    bad = [p for p in g.get("forbid", []) if re.search(p, text, re.IGNORECASE)]
    if bad:
        why.append(f"forbid {bad[0]}")
    paths = answer_paths_verdict(g, text, cited)
    if paths is not None and not paths[0]:
        why.append(paths[2])
    ans = not why
    sets = g.get("evidence_sets")
    if paths is not None:  # 답 경로별 근거 짝 (metrics.answer_paths_verdict와 같은 규칙)
        ev = paths[1]
    elif sets:
        ev = any({(x["document_id"], x["pdf_page"]) for x in s} <= cited for s in sets)
    else:
        ev = bool(cited & keys)
    cand = [(c.split("#")[0], int(c.split("#p")[1][:3])) for c in (r.get("candidates") or [])[:5]]
    hit = bool(set(cand) & keys)
    return ans, ev, hit, "; ".join(why)


def check_ids(gold_ids, run_ids):
    """정답표·응답의 question_id 중복과 누락·추가를 찾는다. 문제가 없으면 빈 목록.
    행 개수만 보면 한 문항이 빠지고 다른 문항이 두 번 들어온 경우를 놓치므로 집합과 중복을 함께 본다."""
    errors = []
    for name, ids in (("정답표", gold_ids), ("응답", run_ids)):
        dup = sorted({q for q in ids if ids.count(q) > 1})
        if dup:
            errors.append(f"{name} 중복 ID: {dup}")
    missing = sorted(set(gold_ids) - set(run_ids))
    extra = sorted(set(run_ids) - set(gold_ids))
    if missing:
        errors.append(f"응답에 없는 ID: {missing}")
    if extra:
        errors.append(f"정답표에 없는 ID: {extra}")
    return errors


def main(gold_path, run_path):
    gold_rows = [json.loads(l) for l in open(gold_path, encoding="utf-8") if l.strip()]
    runs = [json.loads(l) for l in open(run_path, encoding="utf-8") if l.strip()]
    errors = check_ids([g["question_id"] for g in gold_rows], [r["question_id"] for r in runs])
    gold = {g["question_id"]: g for g in gold_rows}
    for r in runs:
        qid = r["question_id"]
        if "question" in r and qid in gold and r["question"] != gold[qid]["question"]:
            errors.append(f"{qid}: 응답 질문 원문이 정답표와 다릅니다")
    if errors:
        print("채점 중단 (문항 ID 또는 질문 원문 불일치)\n" + "\n".join(errors))
        sys.exit(2)
    tot = {"ans": 0, "ev": 0, "hit5": 0, "n": 0, "rej_ok": 0, "rej_n": 0}
    rows = []
    for r in runs:
        g = gold[r["question_id"]]
        text = (r.get("answer") or "").replace("\n", " ")
        cited = [(e["document_id"], e["pdf_page"]) for e in r.get("evidence") or []]
        if g.get("exclude_reason"):  # 표에만 남기고 점수에서 뺀다 (metrics.py와 같은 규칙)
            tot["excluded"] = tot.get("excluded", 0) + 1
            rows.append(f"{r['question_id']} {g['type']} 점수 제외 ({g['exclude_reason'][:60]}) abst={r.get('abstained')}\n"
                        f"    Q: {g['question']}\n    A: {text[:200]}")
            continue
        if g["type"] == "answerable":
            ans, ev, hit, why = judge(g, r)
            tot["n"] += 1; tot["ans"] += ans; tot["ev"] += ev; tot["hit5"] += hit
            keys = sorted({(x["document_id"], x["pdf_page"]) for x in g["gold"]})
            flag = "" if ans and ev else f"  << {why}"
            rows.append(f"{r['question_id']} A={'O' if ans else 'X'} E={'O' if ev else 'X'} H={'O' if hit else 'X'} "
                        f"cited={[d[4:7]+str(p) for d,p in cited]} gold={[d[4:7]+str(p) for d,p in keys]}{flag}\n"
                        f"    Q: {g['question']}\n    A: {text[:230]}")
        else:
            ok, why = judge(g, r)
            tot["rej_n"] += 1; tot["rej_ok"] += ok
            rows.append(f"{r['question_id']} {g['type']} {'O' if ok else 'X << ' + why} abst={r.get('abstained')} "
                        f"cited={[d[4:7]+str(p) for d,p in cited]}\n    Q: {g['question']}\n    A: {text[:200]}")
    print("\n".join(rows))
    n = tot["n"]
    print(f"\n정답형 {n}: Answer {tot['ans']}/{n}  Evidence {tot['ev']}/{n}  Hit@5(후보) {tot['hit5']}/{n}")
    print(f"거부형 {tot['rej_n']}: 올바른 거부 {tot['rej_ok']}/{tot['rej_n']}")
    if tot.get("excluded"):
        print(f"점수 제외 {tot['excluded']}문항 (exclude_reason)")
    lat = sorted(r["latency_s"] for r in runs if r.get("latency_s") is not None)
    if lat:
        print("latency p50", lat[len(lat)//2], "p95", lat[int(len(lat)*0.95)-1], "max", lat[-1])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

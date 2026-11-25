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
import argparse
import json
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")


sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics import DEFAULT_CHUNKS, grade_one, load_chunk_meta, normalize_record


def judge(g, r, meta=None):
    """같은 청크 메타데이터와 응답이면 metrics와 동일한 답변·근거·검색 점수를 반환한다."""
    record = normalize_record({"answer": "", **r})
    row = grade_one(g, record, meta or {}, {})
    if g["type"] != "answerable":
        ok = row["abstention_ok"]
        return ok, "" if ok else "abstained≠true"
    return (None if row['answer'] is None else bool(row['answer'])), bool(row["evidence"]), bool(row["hit5"]), row.get("answer_reason", "")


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


def main(gold_path, run_path, chunks_path=DEFAULT_CHUNKS):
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
    meta = load_chunk_meta(chunks_path)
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
            ans, ev, hit, why = judge(g, r, meta)
            tot["n"] += 1; tot["ans"] += int(ans is True); tot["ev"] += ev; tot["hit5"] += hit
            tot['pending'] = tot.get('pending', 0) + int(ans is None)
            keys = sorted({(x["document_id"], x["pdf_page"]) for x in g["gold"]})
            flag = "" if ans and ev else f"  << {why}"
            rows.append(f"{r['question_id']} A={'검토 대기' if ans is None else ('O' if ans else 'X')} E={'O' if ev else 'X'} H={'O' if hit else 'X'} "
                        f"cited={[d[4:7]+str(p) for d,p in cited]} gold={[d[4:7]+str(p) for d,p in keys]}{flag}\n"
                        f"    Q: {g['question']}\n    A: {text[:230]}")
        else:
            ok, why = judge(g, r, meta)
            tot["rej_n"] += 1; tot["rej_ok"] += ok
            rows.append(f"{r['question_id']} {g['type']} {'O' if ok else 'X << ' + why} abst={r.get('abstained')} "
                        f"cited={[d[4:7]+str(p) for d,p in cited]}\n    Q: {g['question']}\n    A: {text[:200]}")
    print("\n".join(rows))
    n = tot["n"]
    print(f"\n정답형 {n}: Answer {tot['ans']}/{n - tot.get('pending', 0)} (검토 대기 {tot.get('pending', 0)})  Evidence {tot['ev']}/{n}  Hit@5(후보) {tot['hit5']}/{n}")
    print(f"거부형 {tot['rej_n']}: 올바른 거부 {tot['rej_ok']}/{tot['rej_n']}")
    if tot.get("excluded"):
        print(f"점수 제외 {tot['excluded']}문항 (exclude_reason)")
    lat = sorted(r["latency_s"] for r in runs if r.get("latency_s") is not None)
    if lat:
        print("latency p50", lat[len(lat)//2], "p95", lat[int(len(lat)*0.95)-1], "max", lat[-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="정답표와 저장 응답 채점")
    parser.add_argument("gold")
    parser.add_argument("run")
    parser.add_argument("--chunks", type=Path, default=DEFAULT_CHUNKS, help="검색 청크의 전체 PDF 쪽 범위")
    args = parser.parse_args()
    main(args.gold, args.run, args.chunks)

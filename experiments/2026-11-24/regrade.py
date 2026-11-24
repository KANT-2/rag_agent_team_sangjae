"""팀 194문항 저장 응답을 현재 checkout의 채점기로 비교한다. API 호출 없음."""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "eval"))
from grade_qsg_selfcheck import judge
from metrics import grade_one, summarize


def by_id(path):
    items = [json.loads(s) for s in path.read_text(encoding="utf-8-sig").splitlines() if s]
    indexed = {item["question_id"]: item for item in items}
    if len(indexed) != len(items):
        raise ValueError(f"{path}: duplicate question ID")
    return indexed


def score(path, gold, meta):
    records = by_id(path)
    if records.keys() != gold.keys():
        raise ValueError(f"{path}: question IDs differ from gold")
    scored = {}
    for key, row in records.items():
        question = gold[key]
        if row["question"] != question["question"] or row.get("error") or row["status"] not in {"OK", "NO_EVIDENCE"}:
            raise ValueError(f"{key}: changed question or failed execution")
        grade = grade_one(question, row, meta, {})
        if key.startswith("Q") and grade["answerable"]:
            response = row["response"]
            grade["answer"], grade["evidence"], grade["hit5"], _ = judge(
                question, dict(response, candidates=response["retrieved_chunk_ids"]))
        scored[key] = grade
    return scored


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="*", help="비교할 순서대로 실행 JSONL 지정")
    args = parser.parse_args()
    paths = args.runs or [HERE / "records" / f"{sha}.jsonl" for sha in ("0608f85", "1dc7348", "801c5a7")]
    gold = by_id(HERE / "gold-194.jsonl")
    if len(gold) != 194:
        raise ValueError("expected 194 team questions")
    meta = json.loads((HERE / "page-spans.json").read_text(encoding="utf-8"))
    previous = None
    for path in paths:
        current = score(path, gold, meta)
        total = summarize(list(current.values()))
        print(f"{path.name}  답변 {total['answer']}/{total['answer_graded_n']}  인용 {total['evidence']}/{total['answerable_n']}  "
              f"Hit@5 {total['hit5']}/{total['answerable_n']}  정상 거부 {total['abstention']}/{total['negative_n']}  "
              f"P50/P95 {total['p50_ms']/1000:.2f}/{total['p95_ms']/1000:.2f}s")
        if previous:
            for metric in ("answer", "evidence", "hit5", "abstention_ok"):
                for name, before, after in (("개선", 0, 1), ("악화", 1, 0)):
                    ids = [k for k, v in current.items() if not v["excluded"] and
                           previous[k][metric] == before and v[metric] == after]
                    print(f"  {metric} {name} {', '.join(ids) or '없음'}")
        previous = current


if __name__ == "__main__":
    main()

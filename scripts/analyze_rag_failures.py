import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, "/workspace")
from scripts.assert_in_docker import assert_running_in_docker, assert_workspace

assert_running_in_docker()
assert_workspace()

RESULTS_PATH = "submission/rag_results.json"
OUT_DIR = "submission/reports"
OUT_JSON = os.path.join(OUT_DIR, "rag_failure_analysis_before_fix.json")
OUT_MD = os.path.join(OUT_DIR, "rag_failure_analysis_before_fix.md")


def main():
    with open(RESULTS_PATH, encoding="utf-8") as f:
        data = json.load(f)

    summary = data["summary"]
    results = data["results"]

    answerable = [r for r in results if r.get("is_answerable")]
    recall_fails = [r for r in answerable if not r.get("recall_hit")]
    judge_fails = [r for r in results if r.get("judge_score") == 0]

    by_type_recall = defaultdict(list)
    for r in recall_fails:
        by_type_recall[r.get("sample_type", "unknown")].append(r)

    by_type_judge = defaultdict(list)
    for r in judge_fails:
        by_type_judge[r.get("sample_type", "unknown")].append(r)

    report = {
        "source": RESULTS_PATH,
        "overall": {
            "recall_at_5": summary["recall_at_5"],
            "recall_hits": summary["recall_hits"],
            "answerable_samples": summary["answerable_samples"],
            "recall_fail_count": len(recall_fails),
            "avg_judge_score": summary.get("avg_judge_score"),
            "judge_fail_count": len(judge_fails),
        },
        "recall_fail_by_type": {
            t: len(v) for t, v in sorted(by_type_recall.items(), key=lambda x: -len(x[1]))
        },
        "judge_fail_by_type": {
            t: len(v) for t, v in sorted(by_type_judge.items(), key=lambda x: -len(x[1]))
        },
        "recall_fail_details": [
            {
                "id": r["id"],
                "sample_type": r.get("sample_type", ""),
                "question": r.get("question", "")[:120],
                "gold_chunk_ids": r.get("gold_chunk_ids", []),
                "gold_source_unit_ids": r.get("gold_source_unit_ids", []),
                "retrieved_chunk_ids": r.get("retrieved_chunk_ids", []),
                "retrieved_source_unit_ids": r.get("retrieved_source_unit_ids", []),
            }
            for r in recall_fails
        ],
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("# RAG 실패 분석 (개선 전)\n\n")
        f.write(f"소스: `{RESULTS_PATH}`\n\n")
        f.write("## 전체 요약\n\n")
        f.write(f"- Recall@5: **{summary['recall_at_5']:.4f}** "
                f"({summary['recall_hits']}/{summary['answerable_samples']})\n")
        f.write(f"- Recall 실패: **{len(recall_fails)}개**\n")
        if summary.get("avg_judge_score") is not None:
            f.write(f"- Judge 정확도: **{summary['avg_judge_score']:.4f}**\n")
        f.write(f"- Judge 실패(score=0): **{len(judge_fails)}개**\n\n")

        f.write("## Recall 실패 유형별\n\n")
        f.write("| sample_type | 실패 수 |\n|---|---|\n")
        for t, cnt in sorted(by_type_recall.items(), key=lambda x: -len(x[1])):
            f.write(f"| {t} | {cnt} |\n")

        f.write("\n## Judge 실패 유형별\n\n")
        f.write("| sample_type | 실패 수 |\n|---|---|\n")
        for t, cnt in sorted(by_type_judge.items(), key=lambda x: -len(x[1])):
            f.write(f"| {t} | {cnt} |\n")

        f.write("\n## Recall 실패 상세\n\n")
        f.write("| id | type | gold_chunk | retrieved |\n|---|---|---|---|\n")
        for r in recall_fails:
            golds = ",".join(r.get("gold_chunk_ids", [])[:2])
            ret = ",".join(r.get("retrieved_chunk_ids", [])[:2])
            f.write(f"| {r['id']} | {r.get('sample_type','')} | {golds} | {ret} |\n")

    print(f"[분석] 실패 분석 완료: {OUT_JSON}")
    print(f"[분석] Recall 실패 {len(recall_fails)}개 / Judge 실패 {len(judge_fails)}개")
    print("\nRecall 실패 유형별:")
    for t, lst in sorted(by_type_recall.items(), key=lambda x: -len(x[1])):
        print(f"  {t}: {len(lst)}개")


if __name__ == "__main__":
    main()

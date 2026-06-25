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
OUT_JSON = os.path.join(OUT_DIR, "judge_failure_analysis_before_fix.json")
OUT_MD = os.path.join(OUT_DIR, "judge_failure_analysis_before_fix.md")


def main():
    with open(RESULTS_PATH, encoding="utf-8") as f:
        data = json.load(f)

    summary = data["summary"]
    results = data["results"]

    judge_fails = [r for r in results if r.get("judge_score") == 0]
    judge_ok    = [r for r in results if r.get("judge_score") == 1]
    judge_none  = [r for r in results if r.get("judge_score") is None]

    by_type = defaultdict(list)
    for r in judge_fails:
        by_type[r.get("sample_type", "unknown")].append(r)

    recall_true_judge_fail  = [r for r in judge_fails if r.get("recall_hit")]
    recall_false_judge_fail = [r for r in judge_fails if not r.get("recall_hit")]
    unanswerable_fails      = [r for r in judge_fails if not r.get("is_answerable")]

    report = {
        "source": RESULTS_PATH,
        "overall": {
            "total": len(results),
            "recall_at_5": summary["recall_at_5"],
            "avg_judge_score": summary.get("avg_judge_score"),
            "judge_ok": len(judge_ok),
            "judge_fail": len(judge_fails),
            "judge_none": len(judge_none),
        },
        "judge_fail_by_type": {
            t: len(v) for t, v in sorted(by_type.items(), key=lambda x: -len(x[1]))
        },
        "recall_true_judge_fail_count": len(recall_true_judge_fail),
        "recall_false_judge_fail_count": len(recall_false_judge_fail),
        "unanswerable_fail_count": len(unanswerable_fails),
        "judge_fail_details": [
            {
                "id": r["id"],
                "sample_type": r.get("sample_type", ""),
                "is_answerable": r.get("is_answerable"),
                "recall_hit": r.get("recall_hit"),
                "question": r.get("question", "")[:120],
                "gold_answer": r.get("gold_answer", "")[:120],
                "generated_answer": r.get("generated_answer", "")[:120],
            }
            for r in judge_fails
        ],
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("# Judge 실패 분석 (개선 전)\n\n")
        f.write(f"소스: `{RESULTS_PATH}`\n\n")
        f.write("## 전체 요약\n\n")
        f.write(f"- 전체 샘플: {len(results)}\n")
        f.write(f"- Recall@5: **{summary['recall_at_5']:.4f}**\n")
        if summary.get("avg_judge_score") is not None:
            f.write(f"- Judge 정확도: **{summary['avg_judge_score']:.4f}** ({len(judge_ok)}/{len(judge_ok)+len(judge_fails)})\n")
        f.write(f"- Judge 실패(score=0): **{len(judge_fails)}개**\n")
        f.write(f"  - recall_hit=True인데 judge 실패: {len(recall_true_judge_fail)}개\n")
        f.write(f"  - recall_hit=False이면서 judge 실패: {len(recall_false_judge_fail)}개\n")
        f.write(f"  - unanswerable인데 judge 실패: {len(unanswerable_fails)}개\n\n")

        f.write("## Judge 실패 유형별\n\n")
        f.write("| sample_type | 실패 수 |\n|---|---|\n")
        for t, lst in sorted(by_type.items(), key=lambda x: -len(x[1])):
            f.write(f"| {t} | {len(lst)} |\n")

        f.write("\n## Judge 실패 상세\n\n")
        f.write("| id | type | answerable | recall | question | gold | generated |\n")
        f.write("|---|---|---|---|---|---|---|\n")
        for r in judge_fails:
            q = r.get("question", "")[:50].replace("|", " ")
            g = r.get("gold_answer", "")[:40].replace("|", " ")
            gen = r.get("generated_answer", "")[:40].replace("|", " ")
            f.write(
                f"| {r['id']} | {r.get('sample_type','')} | "
                f"{r.get('is_answerable','')} | {r.get('recall_hit','')} | "
                f"{q} | {g} | {gen} |\n"
            )

    print(f"[분석] Judge 실패 분석 완료: {OUT_JSON}")
    print(f"[분석] Judge 실패 총 {len(judge_fails)}개\n")
    print("유형별 실패:")
    for t, lst in sorted(by_type.items(), key=lambda x: -len(x[1])):
        print(f"  {t}: {len(lst)}개")
    print(f"\nrecall_hit=True 이면서 judge 실패: {len(recall_true_judge_fail)}개")
    print(f"recall_hit=False 이면서 judge 실패: {len(recall_false_judge_fail)}개")
    print(f"unanswerable 이면서 judge 실패: {len(unanswerable_fails)}개")

    print("\n상세 (처음 10개):")
    for r in judge_fails[:10]:
        print(f"  [{r['id']}] {r.get('sample_type','')} | recall={r.get('recall_hit','')} | ans={r.get('is_answerable','')}")
        print(f"    Q: {r.get('question','')[:70]}")
        print(f"    Gold: {r.get('gold_answer','')[:70]}")
        print(f"    Gen:  {r.get('generated_answer','')[:70]}")
        print()


if __name__ == "__main__":
    main()

import json
import os
import sys

sys.path.insert(0, "/workspace")
from scripts.assert_in_docker import assert_running_in_docker, assert_workspace

assert_running_in_docker()
assert_workspace()

from dotenv import load_dotenv

load_dotenv()

from rag_pipeline import RAGPipeline

RESULTS_PATH = "submission/rag_results_nojudge_after_fix.json"
OLD_RESULTS_PATH = "submission/rag_results_recall09286_judge05833.json"
OUT_DIR = "submission/reports"
OUT_JSON = os.path.join(OUT_DIR, "failed_answer_preview_after_fix.json")
OUT_MD = os.path.join(OUT_DIR, "failed_answer_preview_after_fix.md")


def main():
    # Load old results to get failed samples
    old_path = OLD_RESULTS_PATH if os.path.exists(OLD_RESULTS_PATH) else "submission/rag_results.json"
    with open(old_path, encoding="utf-8") as f:
        old_data = json.load(f)
    old_by_id = {r["id"]: r for r in old_data["results"]}
    judge_fail_ids = {r["id"] for r in old_data["results"] if r.get("judge_score") == 0}
    print(f"[preview] 이전 judge 실패 샘플: {len(judge_fail_ids)}개 (출처: {old_path})")

    # Load new no-judge results
    if not os.path.exists(RESULTS_PATH):
        print(f"[ERROR] no-judge 결과 파일 없음: {RESULTS_PATH}")
        print("  먼저 python rag_eval.py --no-judge --max-eval 60 을 실행하세요.")
        sys.exit(1)

    with open(RESULTS_PATH, encoding="utf-8") as f:
        new_data = json.load(f)
    new_by_id = {r["id"]: r for r in new_data["results"]}

    # Build comparison
    comparisons = []
    changed = 0
    for sid in sorted(judge_fail_ids):
        old_r = old_by_id.get(sid, {})
        new_r = new_by_id.get(sid, {})

        old_gen = old_r.get("generated_answer", "(없음)")
        new_gen = new_r.get("generated_answer", "(없음)")
        is_changed = old_gen.strip() != new_gen.strip()
        if is_changed:
            changed += 1

        comparisons.append({
            "id": sid,
            "sample_type": old_r.get("sample_type", ""),
            "is_answerable": old_r.get("is_answerable"),
            "recall_hit_old": old_r.get("recall_hit"),
            "recall_hit_new": new_r.get("recall_hit"),
            "question": old_r.get("question", ""),
            "gold_answer": old_r.get("gold_answer", ""),
            "old_generated": old_gen,
            "new_generated": new_gen,
            "answer_changed": is_changed,
        })

    # Print summary
    print(f"\n[preview] 비교 샘플 수: {len(comparisons)}개")
    print(f"[preview] 답변이 변경된 샘플: {changed}개")

    new_summary = new_data.get("summary", {})
    print(f"\n[preview] 새 Recall@5: {new_summary.get('recall_at_5', 'N/A')}")
    print(f"[preview] 이전 Recall@5: {old_data['summary'].get('recall_at_5', 'N/A')}\n")

    for c in comparisons:
        marker = "→ CHANGED" if c["answer_changed"] else "  same"
        print(f"[{c['id']}] {c['sample_type']} | recall={c['recall_hit_new']} | {marker}")
        print(f"  Q:   {c['question'][:70]}")
        print(f"  Gold: {c['gold_answer'][:70]}")
        print(f"  OLD:  {c['old_generated'][:80]}")
        print(f"  NEW:  {c['new_generated'][:80]}")
        print()

    # Save outputs
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "old_source": old_path,
            "new_source": RESULTS_PATH,
            "judge_fail_count": len(judge_fail_ids),
            "changed_count": changed,
            "new_recall_at_5": new_summary.get("recall_at_5"),
            "old_recall_at_5": old_data["summary"].get("recall_at_5"),
            "comparisons": comparisons,
        }, f, ensure_ascii=False, indent=2)

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("# 실패 샘플 답변 비교 (개선 후)\n\n")
        f.write(f"이전 결과: `{old_path}`\n\n")
        f.write(f"새 결과 (no-judge): `{RESULTS_PATH}`\n\n")
        recall_old = old_data["summary"].get("recall_at_5", 0)
        recall_new = new_summary.get("recall_at_5", 0)
        f.write(f"| 항목 | 이전 | 새 |\n|---|---|---|\n")
        f.write(f"| Recall@5 | {recall_old:.4f} | {recall_new:.4f} |\n")
        f.write(f"| Judge 실패 샘플 | {len(judge_fail_ids)} | (재judge 필요) |\n")
        f.write(f"| 답변 변경 수 | - | {changed} |\n\n")

        f.write("## 샘플별 비교\n\n")
        for c in comparisons:
            marker = "**CHANGED**" if c["answer_changed"] else "same"
            f.write(f"### {c['id']} — {c['sample_type']} ({marker})\n\n")
            f.write(f"**Question**: {c['question']}\n\n")
            f.write(f"**Gold**: {c['gold_answer']}\n\n")
            f.write(f"**OLD**: {c['old_generated']}\n\n")
            f.write(f"**NEW**: {c['new_generated']}\n\n")
            f.write(f"recall: {c['recall_hit_new']} | answerable: {c['is_answerable']}\n\n")
            f.write("---\n\n")

    print(f"[preview] 저장 완료: {OUT_JSON}, {OUT_MD}")


if __name__ == "__main__":
    main()

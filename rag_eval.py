import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, "/workspace")
from scripts.assert_in_docker import assert_running_in_docker, assert_workspace

assert_running_in_docker()
assert_workspace()

from dotenv import load_dotenv

load_dotenv()

from rag_pipeline import RAGPipeline, get_chunk_id, get_chunk_source_unit_ids


# ---------------------------------------------------------------------------
# Sample field fallback helpers
# ---------------------------------------------------------------------------
def get_question(s):
    for f in ("question", "query", "instruction"):
        v = s.get(f, "")
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def get_gold_ids(s):
    all_ids = []
    for f in ("gold_chunk_ids", "gold_source_unit_ids", "source_unit_ids"):
        v = s.get(f)
        if isinstance(v, list):
            all_ids.extend([str(x) for x in v if x])
    for f in ("source_unit_id", "source_id"):
        v = s.get(f)
        if isinstance(v, str) and v:
            all_ids.append(v)
    seen = set()
    result = []
    for x in all_ids:
        if x not in seen:
            seen.add(x)
            result.append(x)
    return result


def get_gold_answer(s):
    for f in ("answer", "ground_truth", "output"):
        v = s.get(f, "")
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


# ---------------------------------------------------------------------------
# Judge cache
# ---------------------------------------------------------------------------
JUDGE_PROMPT_VERSION = "v3_unanswerable_and_step_fix"


def make_cache_key(sample_id, question, generated_answer):
    raw = f"{JUDGE_PROMPT_VERSION}|{sample_id}|{question}|{generated_answer}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def load_cache(cache_path):
    if os.path.exists(cache_path):
        try:
            with open(cache_path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_cache(cache_path, cache):
    os.makedirs(os.path.dirname(os.path.abspath(cache_path)), exist_ok=True)
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Gemini judge (API only, no cache logic here)
# ---------------------------------------------------------------------------
def call_gemini_judge(
    question, gold_answer, generated_answer, judge_model, client,
    sample_type="", is_answerable=True, answer_keywords=""
):
    from google.genai import types as genai_types

    eval_type = "unanswerable" if not is_answerable else sample_type
    kw_line = f"Key terms: {answer_keywords}\n\n" if answer_keywords else ""
    prompt = (
        "You are evaluating an answer to a T17 Service Manual question.\n\n"
        f"Question:\n{question}\n\n"
        f"Gold Answer:\n{gold_answer}\n\n"
        + kw_line
        + f"Evaluation type: {eval_type}\n\n"
        f"Generated Answer:\n{generated_answer}\n\n"
        "Evaluation rules:\n"
        "1. Mark YES if the generated answer conveys the same essential meaning as the gold answer.\n"
        "2. Do not require exact wording. Accept synonyms, minor formatting differences, and concise answers.\n"
        "3. For label questions, the label target must match.\n"
        "4. For circuit breaker questions, rating and protected circuit must match.\n"
        "5. For fault code questions, the fault name should be substantially correct.\n"
        "6. For procedure questions, step number and step content must be substantially correct.\n"
        "7. For unanswerable questions, mark YES if the generated answer says the context or manual "
        "does not contain enough information.\n"
        "8. Mark NO if the generated answer gives a conflicting value, wrong label, wrong step, wrong code, "
        "or unsupported password/code/app/email.\n\n"
        "Reply with exactly one word: YES or NO."
    )
    try:
        response = client.models.generate_content(
            model=judge_model,
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                max_output_tokens=int(os.getenv("JUDGE_MAX_OUTPUT_TOKENS", 32)),
                temperature=float(os.getenv("JUDGE_TEMPERATURE", 0)),
            ),
        )
        return 1 if "yes" in response.text.lower() else 0
    except Exception as e:
        print(f"  [WARN] Judge API 오류: {e}")
        return None


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
def make_summary(results, is_dryrun, elapsed_sec):
    answerable = [r for r in results if r.get("is_answerable")]
    unanswerable = [r for r in results if not r.get("is_answerable")]

    recall_hits = sum(1 for r in answerable if r.get("recall_hit"))
    recall_at_5 = recall_hits / len(answerable) if answerable else 0.0

    judge_scored = [r for r in results if r.get("judge_score") is not None]
    avg_judge = sum(r["judge_score"] for r in judge_scored) / len(judge_scored) if judge_scored else None

    return {
        "mode": "dry_run" if is_dryrun else "full",
        "total_samples": len(results),
        "answerable_samples": len(answerable),
        "unanswerable_samples": len(unanswerable),
        "recall_at_5": round(recall_at_5, 4),
        "recall_hits": recall_hits,
        "avg_judge_score": round(avg_judge, 4) if avg_judge is not None else None,
        "judge_scored_count": len(judge_scored),
        "elapsed_seconds": round(elapsed_sec, 1),
        "completed_at": datetime.now().isoformat(),
    }


def save_report_md(summary, results, out_path):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    mode_label = "Dry-run" if summary["mode"] == "dry_run" else "Full"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(f"# RAG 평가 보고서 ({mode_label})\n\n")
        f.write(f"완료 일시: {summary['completed_at']}\n\n")
        f.write("## 요약\n\n")
        f.write("| 항목 | 값 |\n|---|---|\n")
        f.write(f"| 전체 샘플 수 | {summary['total_samples']} |\n")
        f.write(f"| answerable | {summary['answerable_samples']} |\n")
        f.write(f"| unanswerable | {summary['unanswerable_samples']} |\n")
        f.write(f"| **Recall@5** | **{summary['recall_at_5']:.4f}** ({summary['recall_hits']}/{summary['answerable_samples']}) |\n")
        if summary["avg_judge_score"] is not None:
            f.write(f"| **Judge 정확도** | **{summary['avg_judge_score']:.4f}** ({summary['judge_scored_count']}건) |\n")
        else:
            f.write(f"| Judge 정확도 | N/A (judge 미실행) |\n")
        f.write(f"| 소요 시간 | {summary['elapsed_seconds']}초 |\n\n")

        f.write("## 샘플별 결과\n\n")
        f.write("| id | sample_type | answerable | recall_hit | judge | question(60자) |\n")
        f.write("|---|---|---|---|---|---|\n")
        for r in results:
            q60 = r.get("question", "")[:60].replace("|", " ")
            f.write(
                f"| {r.get('id','')} | {r.get('sample_type','')} | "
                f"{r.get('is_answerable','')} | {r.get('recall_hit','')} | "
                f"{r.get('judge_score','')} | {q60} |\n"
            )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="RAG Evaluation")
    parser.add_argument("--dry-run", action="store_true", help="JUDGE_DRY_RUN개만 평가")
    parser.add_argument("--max-eval", type=int, default=int(os.getenv("JUDGE_MAX_EVAL", 60)))
    parser.add_argument("--rebuild-index", action="store_true")
    parser.add_argument("--no-judge", action="store_true", help="Gemini judge 건너뜀")
    parser.add_argument("--eval-file", type=str, default="submission/rag_eval_60.jsonl")
    parser.add_argument("--adapter-dir", type=str, default="submission/adapter")
    parser.add_argument("--index-dir", type=str, default="submission/vector_index")
    parser.add_argument("--corpus", type=str, default="PDF_GEMMA4_DATASET_FINAL/retrieval_corpus.jsonl")
    args = parser.parse_args()

    dry_run_n = int(os.getenv("JUDGE_DRY_RUN", 3))
    max_eval = dry_run_n if args.dry_run else args.max_eval
    judge_model = os.getenv("JUDGE_MODEL", "gemini-2.0-flash-lite")
    cache_path = os.getenv("JUDGE_CACHE_PATH", "submission/judge_cache.json")
    gemini_key = os.getenv("GEMINI_API_KEY", "")

    # Load eval samples
    samples = []
    with open(args.eval_file, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                samples.append(json.loads(line))
    print(f"[eval] 평가 샘플: {len(samples)}개 → 사용: {max_eval}개")

    # Build/load FAISS index
    if args.rebuild_index:
        for fname in ("faiss_index.bin", "chunks.json"):
            p = os.path.join(args.index_dir, fname)
            if os.path.exists(p):
                os.remove(p)

    rag = RAGPipeline(
        adapter_dir=args.adapter_dir,
        corpus_path=args.corpus,
        index_dir=args.index_dir,
        load_generator=True,
    )

    # Gemini client
    gemini_client = None
    if not args.no_judge:
        if not gemini_key:
            print("[WARN] GEMINI_API_KEY 없음 → judge 건너뜀")
            args.no_judge = True
        else:
            from google import genai
            gemini_client = genai.Client(api_key=gemini_key)
            print(f"[eval] Gemini judge 모델: {judge_model}")

    cache = load_cache(cache_path)
    results = []
    start_time = time.time()
    mode_label = "dry-run" if args.dry_run else "full"
    print(f"\n[eval] 평가 시작 (mode={mode_label}, samples={max_eval})\n")

    for i, sample in enumerate(samples[:max_eval]):
        sid = sample.get("id", f"sample_{i}")
        question = get_question(sample)
        gold_answer = get_gold_answer(sample)
        gold_ids = get_gold_ids(sample)
        sample_type = sample.get("sample_type", "")
        is_answerable = bool(gold_ids)

        print(f"[{i+1}/{max_eval}] {sid} ({sample_type}) answerable={is_answerable}")
        print(f"  Q: {question[:70]}")

        # Retrieval
        chunks = rag.retrieve(question)
        retrieved_chunk_ids = [get_chunk_id(c) for c in chunks if get_chunk_id(c)]
        retrieved_source_ids = [s for c in chunks for s in get_chunk_source_unit_ids(c)]
        all_retrieved = set(retrieved_chunk_ids + retrieved_source_ids)

        # Recall@5
        recall_hit = is_answerable and any(gid in all_retrieved for gid in gold_ids)
        if is_answerable:
            print(f"  recall_hit={recall_hit} | gold={gold_ids[:2]} | retrieved_chunks={retrieved_chunk_ids[:2]}")

        # Generation
        generated_answer = rag.generate(question, chunks, bilingual=False)
        print(f"  generated: {generated_answer[:80]}")

        # Judge
        judge_score = None
        if not args.no_judge and gemini_client:
            cache_key = make_cache_key(sid, question, generated_answer)
            if cache_key in cache:
                judge_score = cache[cache_key]
                print(f"  judge (cached): {judge_score}")
            else:
                judge_score = call_gemini_judge(
                    question, gold_answer, generated_answer, judge_model, gemini_client,
                    sample_type=sample_type,
                    is_answerable=is_answerable,
                    answer_keywords=sample.get("answer_keywords", ""),
                )
                cache[cache_key] = judge_score
                save_cache(cache_path, cache)
                print(f"  judge: {judge_score}")
                time.sleep(0.5)

        results.append({
            "id": sid,
            "sample_type": sample_type,
            "is_answerable": is_answerable,
            "question": question,
            "gold_answer": gold_answer,
            "generated_answer": generated_answer,
            "retrieved_chunk_ids": retrieved_chunk_ids,
            "retrieved_source_unit_ids": retrieved_source_ids,
            "gold_chunk_ids": sample.get("gold_chunk_ids", []),
            "gold_source_unit_ids": sample.get("gold_source_unit_ids", []),
            "recall_hit": recall_hit,
            "judge_score": judge_score,
        })

    elapsed = time.time() - start_time
    summary = make_summary(results, args.dry_run, elapsed)

    # Output paths
    if args.dry_run:
        results_path = "submission/rag_results_dryrun.json"
        report_path = "submission/rag_eval_dryrun_report.md"
    elif args.no_judge:
        results_path = "submission/rag_results_nojudge_after_fix.json"
        report_path = "submission/rag_eval_nojudge_after_fix_report.md"
    else:
        results_path = "submission/rag_results.json"
        report_path = "submission/rag_eval_report.md"

    os.makedirs("submission", exist_ok=True)
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "results": results}, f, ensure_ascii=False, indent=2)
    save_report_md(summary, results, report_path)

    print(f"\n{'='*50}")
    print(f"  RAG 평가 완료 ({mode_label})")
    print(f"  Recall@5: {summary['recall_at_5']:.4f} ({summary['recall_hits']}/{summary['answerable_samples']})")
    if summary["avg_judge_score"] is not None:
        print(f"  Judge 정확도: {summary['avg_judge_score']:.4f} ({summary['judge_scored_count']}건)")
    print(f"  결과: {results_path}")
    print(f"  보고서: {report_path}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()

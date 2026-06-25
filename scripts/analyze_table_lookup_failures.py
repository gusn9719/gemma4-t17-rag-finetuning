import json
import os
import re
import sys

sys.path.insert(0, "/workspace")
from scripts.assert_in_docker import assert_running_in_docker, assert_workspace

assert_running_in_docker()
assert_workspace()

RESULTS_PATH = "submission/rag_results_nojudge_after_fix.json"
CORPUS_PATH = "PDF_GEMMA4_DATASET_FINAL/retrieval_corpus.jsonl"
OUT_DIR = "submission/reports"
OUT_JSON = os.path.join(OUT_DIR, "table_lookup_failure_analysis.json")
OUT_MD = os.path.join(OUT_DIR, "table_lookup_failure_analysis.md")


def load_corpus(path):
    chunks = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                chunks.append(json.loads(line))
    return chunks


def get_chunk_text(c):
    for f in ("text", "content", "page_text"):
        v = c.get(f, "")
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def get_chunk_id(c):
    for f in ("chunk_id", "source_unit_id", "source_id", "id"):
        if c.get(f):
            return str(c[f])
    return ""


def find_cb_chunks(corpus, cb_id):
    cb_lower = cb_id.lower()
    results = []
    for c in corpus:
        sids = c.get("source_unit_ids") or []
        if isinstance(sids, str):
            sids = [sids]
        all_sids = " ".join(str(s).lower() for s in sids)
        all_sids += " " + str(c.get("source_unit_id", "")).lower()
        cid = get_chunk_id(c).lower()
        text = get_chunk_text(c).lower()

        if (f"circuit_breaker_{cb_lower}" in all_sids
                or f"circuit_breaker_{cb_lower}" in cid
                or re.search(rf'\b{re.escape(cb_lower)}\b', text)):
            results.append({
                "chunk_id": get_chunk_id(c),
                "source_unit_id": c.get("source_unit_id", ""),
                "source_unit_ids": c.get("source_unit_ids", []),
                "source_type": c.get("source_type", ""),
                "source_group_id": c.get("source_group_id", ""),
                "section": c.get("section", "")[:80],
                "text_preview": get_chunk_text(c)[:120],
            })
    return results


def main():
    with open(RESULTS_PATH, encoding="utf-8") as f:
        data = json.load(f)

    results = data["results"]
    failures = [
        r for r in results
        if r.get("sample_type") == "table_lookup_qa" and not r.get("recall_hit")
    ]

    print(f"[분석] table_lookup_qa recall 실패: {len(failures)}개\n")

    corpus = load_corpus(CORPUS_PATH)
    print(f"[분석] corpus 로드: {len(corpus)}개 청크")

    failure_details = []
    for r in failures:
        question = r.get("question", "")
        cb_match = re.search(r'\b(CB\d+[A-Z]?)\b', question, re.IGNORECASE)
        cb_id = cb_match.group(1) if cb_match else None

        cb_chunks = find_cb_chunks(corpus, cb_id) if cb_id else []

        detail = {
            "id": r["id"],
            "question": question,
            "gold_chunk_ids": r.get("gold_chunk_ids", []),
            "gold_source_unit_ids": r.get("gold_source_unit_ids", []),
            "retrieved_chunk_ids": r.get("retrieved_chunk_ids", []),
            "retrieved_source_unit_ids": r.get("retrieved_source_unit_ids", []),
            "extracted_cb_id": cb_id,
            "corpus_cb_matches": cb_chunks[:10],
        }
        failure_details.append(detail)

        print(f"  [{r['id']}] {question}")
        print(f"    Gold: {r.get('gold_chunk_ids', [])}")
        print(f"    Retrieved: {r.get('retrieved_chunk_ids', [])[:3]}")
        if cb_id:
            print(f"    CB ID: {cb_id}, corpus 매칭 청크: {len(cb_chunks)}개")
            for cc in cb_chunks[:5]:
                print(f"      chunk_id={cc['chunk_id']} | type={cc['source_type']} | text={cc['text_preview'][:80]}")
        print()

    report = {
        "source": RESULTS_PATH,
        "failure_count": len(failures),
        "failures": failure_details,
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("# Table Lookup QA 실패 분석\n\n")
        f.write(f"소스: `{RESULTS_PATH}`\n\n")
        f.write(f"실패 총 {len(failures)}개\n\n")
        for d in failure_details:
            f.write(f"## {d['id']}\n\n")
            f.write(f"**Question**: {d['question']}\n\n")
            f.write(f"**Gold**: {d['gold_chunk_ids']}\n\n")
            f.write(f"**Retrieved**: {d['retrieved_chunk_ids']}\n\n")
            f.write(f"**CB ID**: {d['extracted_cb_id']}\n\n")
            if d['corpus_cb_matches']:
                f.write("**Corpus CB 매칭 청크**:\n\n")
                for cc in d['corpus_cb_matches'][:5]:
                    f.write(f"- `{cc['chunk_id']}` | type={cc['source_type']} | `{cc['text_preview'][:80]}`\n")
            f.write("\n")

    print(f"[분석] 저장 완료: {OUT_JSON}, {OUT_MD}")


if __name__ == "__main__":
    main()

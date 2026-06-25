import argparse
import json
import os
import re
import sys

sys.path.insert(0, "/workspace")
from scripts.assert_in_docker import assert_running_in_docker, assert_workspace

assert_running_in_docker()
assert_workspace()

from dotenv import load_dotenv

load_dotenv()

import faiss
import numpy as np
import torch
from peft import PeftModel
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig


# ---------------------------------------------------------------------------
# Chunk field fallback helpers
# ---------------------------------------------------------------------------
def get_chunk_id(c):
    for f in ("chunk_id", "source_unit_id", "source_id", "id"):
        if c.get(f):
            return str(c[f])
    return None


def get_chunk_text(c):
    for f in ("text", "content", "page_text"):
        v = c.get(f, "")
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def get_chunk_source_unit_ids(c):
    v = c.get("source_unit_ids") or c.get("source_unit_id")
    if isinstance(v, list):
        return [str(x) for x in v]
    if isinstance(v, str) and v:
        return [v]
    return []


# ---------------------------------------------------------------------------
# BM25 helpers
# ---------------------------------------------------------------------------
_TOKEN_RE = re.compile(r'0x[0-9a-f]+|cb\d+[a-z]?|label_[a-z]|[a-z]+|\d+')


def tokenize(text):
    return _TOKEN_RE.findall(text.lower())


def build_searchable_text(c):
    parts = []
    section = c.get("section", "")
    if section:
        parts.append(f"Section: {section}")
    source_type = c.get("source_type", "")
    if source_type:
        parts.append(f"Source type: {source_type}")
    page = c.get("printed_page_range") or c.get("physical_page_range")
    if page:
        parts.append(f"Page: {page}")
    sids = c.get("source_unit_ids") or c.get("source_unit_id") or []
    if isinstance(sids, list) and sids:
        parts.append(f"Source unit ids: {' '.join(str(s) for s in sids)}")
    elif isinstance(sids, str) and sids:
        parts.append(f"Source unit id: {sids}")
    sgid = c.get("source_group_id", "")
    if sgid:
        parts.append(f"Source group: {sgid}")
    text = get_chunk_text(c)
    if text:
        parts.append(f"Text:\n{text}")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Query expansion (Korean → English terms)
# ---------------------------------------------------------------------------
_KOREAN_EXPANSIONS = {
    '배터리': 'battery voltage power',
    '회로 차단기': 'circuit breaker CB rating protected',
    '오류 코드': 'fault code warning cause remedy',
    '라벨': 'label diagram indicates',
    '계기판': 'instruments controls diagram',
    '조작부': 'instruments controls panel',
    '절차': 'procedure step',
    '단계': 'procedure step',
    '점검': 'check verify test',
    '테스트': 'testing check verify',
}


def expand_query(query):
    has_korean = any('가' <= c <= '힣' for c in query)
    if not has_korean:
        return query
    expanded = query
    for kor, eng in _KOREAN_EXPANSIONS.items():
        if kor in query:
            expanded += f" {eng}"
    return expanded


# ---------------------------------------------------------------------------
# Rule-based answer extraction from retrieved context
# (uses only retrieved context text, never eval gold data)
# ---------------------------------------------------------------------------
def try_extract_answer(question, context):
    lines = context.split('\n')

    # Circuit breaker: "CB1 | 60A | Water pickup" OR "CB1 60A Water pickup"
    cb_m = re.search(r'(?<![A-Za-z0-9])(CB\d+[A-Z]?)(?![A-Za-z0-9])', question, re.IGNORECASE)
    if cb_m:
        cb_id = cb_m.group(1).upper()
        for line in lines:
            line = line.strip()
            m = re.match(
                rf'\b{re.escape(cb_id)}\s*\|\s*([^|]+?)\s*\|\s*(.+)',
                line, re.IGNORECASE
            )
            if m:
                return f"{cb_id} is rated {m.group(1).strip()} and protects the {m.group(2).strip()}."
            m = re.match(
                rf'\b{re.escape(cb_id)}\s+(\S+[Aa])\s+(.+)',
                line, re.IGNORECASE
            )
            if m:
                return f"{cb_id} is rated {m.group(1).strip()} and protects the {m.group(2).strip()}."

    # Label: "Label D: Parking brake pedal"
    lbl_m = re.search(r'(?<![A-Za-z0-9])label\s+([A-Z])(?![A-Za-z])', question, re.IGNORECASE)
    if lbl_m:
        lc = lbl_m.group(1).upper()
        for line in lines:
            m = re.search(rf'\bLabel\s+{lc}\s*:\s*(.+)', line, re.IGNORECASE)
            if m:
                return f"Label {lc} indicates {m.group(1).strip()}."

    return None


# ---------------------------------------------------------------------------
# Generation helpers (added in Stage 9)
# ---------------------------------------------------------------------------
MAX_CONTEXT_CHARS = 2400


def build_source_aware_context(chunks, max_chars):
    parts = []
    total = 0
    for i, chunk in enumerate(chunks):
        cid = get_chunk_id(chunk) or f"chunk_{i}"
        sids = get_chunk_source_unit_ids(chunk)
        section = chunk.get("section", "")
        page = chunk.get("printed_page_range") or chunk.get("physical_page_range") or []
        text = get_chunk_text(chunk)
        header = f"[Source {i + 1}]\nchunk_id: {cid}"
        if sids:
            header += f"\nsource_unit_ids: {', '.join(sids)}"
        if section:
            header += f"\nsection: {section}"
        if page:
            header += f"\npage: {page}"
        block = header + f"\ntext:\n{text}\n"
        if total + len(block) > max_chars:
            remaining = max_chars - total
            if remaining > 120:
                block = block[:remaining] + "..."
                parts.append(block)
            break
        parts.append(block)
        total += len(block)
    return "\n".join(parts)


_UNANSWERABLE_TRIGGERS = [
    ("password",            ["password"]),
    ("bluetooth",           ["bluetooth"]),
    ("pairing code",        ["pairing"]),
    ("smartphone app",      ["smartphone"]),
    ("mobile app",          ["mobile"]),
    ("administrator email", ["email"]),
    ("email address",       ["email"]),
]


def try_unanswerable_guard(question, chunks):
    q = question.lower()
    context = "\n".join(get_chunk_text(c) for c in chunks).lower()
    for trigger, required_terms in _UNANSWERABLE_TRIGGERS:
        if trigger in q:
            if not all(term in context for term in required_terms):
                return "The provided context does not contain enough information."
    return None


def try_extract_fault_code(question, chunks):
    code_m = re.search(r'\b(0x[0-9A-Fa-f]+)\b', question)
    if not code_m:
        return None
    code = code_m.group(1).upper()
    for chunk in chunks:
        text = get_chunk_text(chunk)
        for line in text.split('\n'):
            if code in line.upper():
                m = re.search(rf'{re.escape(code)}[:\s]+(.+)', line, re.IGNORECASE)
                if m:
                    fault_desc = m.group(1).strip()
                    if len(fault_desc) > 10:
                        return f"Fault code {code} indicates {fault_desc}."
    return None


def try_extract_procedure_step(question, chunks):
    step_m = re.search(r'(?:test\s+)?step\s+(\d+)', question, re.IGNORECASE)
    if not step_m:
        return None
    step_num = step_m.group(1)
    step_pat = re.compile(
        rf'(?m)(?:^|\:\s*)\s*{re.escape(step_num)}\.\s+(.+)', re.MULTILINE
    )
    proc_m = re.search(
        r'In\s+(?:the\s+|See\s+)?(.+?)\s+(?:procedure|mode|what)', question, re.IGNORECASE
    )
    proc_keywords = []
    if proc_m:
        proc_keywords = [
            w.lower() for w in proc_m.group(1).split() if len(w) > 3
        ]
    for chunk in chunks[:1]:
        text = get_chunk_text(chunk)
        m = step_pat.search(text)
        if not m:
            continue
        combined = (
            chunk.get("section", "") + " " + text + " "
            + " ".join(str(s) for s in (chunk.get("source_unit_ids") or []))
        ).lower()
        if proc_keywords and not all(kw in combined for kw in proc_keywords):
            continue
        step_content = m.group(1).strip()
        section = chunk.get("section", "")
        if section:
            return f"{section}: step {step_num}: {step_content}"
        return f"Step {step_num}: {step_content}"
    return None


_SAFETY_PATTERNS = [
    ("define warning",    r'WARNING[:\s].{20,300}'),
    ("define caution",    r'CAUTION[:\s].{20,300}'),
    ("define for safety", r'FOR SAFETY[:\s].{20,300}'),
    ("flammable",         r'[Ff]lammable[^.]{20,300}\.'),
]


def try_extract_safety_definition(question, chunks):
    q = question.lower()
    for trigger, pattern in _SAFETY_PATTERNS:
        if trigger in q:
            for chunk in chunks:
                text = get_chunk_text(chunk)
                m = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
                if m:
                    extracted = m.group(0).strip()
                    if len(extracted) > 300:
                        extracted = extracted[:300].rsplit(' ', 1)[0] + "."
                    return extracted
    return None


# ---------------------------------------------------------------------------
# RAGPipeline
# ---------------------------------------------------------------------------
class RAGPipeline:
    EMBED_MODEL = "paraphrase-multilingual-mpnet-base-v2"

    def __init__(
        self,
        adapter_dir="submission/adapter",
        base_model_id=None,
        corpus_path="PDF_GEMMA4_DATASET_FINAL/retrieval_corpus.jsonl",
        index_dir="submission/vector_index",
        hf_token=None,
        load_generator=True,
    ):
        self.index_dir = index_dir
        self.adapter_dir = adapter_dir
        self.base_model_id = base_model_id or os.getenv("BASE_MODEL_ID", "")
        self.hf_token = hf_token or os.getenv("HF_TOKEN", "")
        self.tokenizer = None
        self.model = None
        self.bm25 = None
        self.bm25_corpus = None

        print(f"[RAG] Embedder 로딩: {self.EMBED_MODEL}")
        self.embedder = SentenceTransformer(self.EMBED_MODEL)

        index_path = os.path.join(index_dir, "faiss_index.bin")
        chunks_path = os.path.join(index_dir, "chunks.json")
        bm25_path = os.path.join(index_dir, "bm25_corpus.json")
        if os.path.exists(index_path) and os.path.exists(chunks_path) and os.path.exists(bm25_path):
            print(f"[RAG] 기존 인덱스 로딩: {index_dir}")
            self._load_index(index_dir)
        else:
            print(f"[RAG] 인덱스 빌드: {corpus_path}")
            self._build_index(corpus_path, index_dir)

        if load_generator:
            self._load_generator()

    def _build_index(self, corpus_path, index_dir):
        chunks = []
        with open(corpus_path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    chunks.append(json.loads(line))
        print(f"[RAG] corpus 청크 수: {len(chunks)}")

        texts = [get_chunk_text(c) for c in chunks]
        print("[RAG] FAISS 임베딩 생성 중...")
        embeddings = self.embedder.encode(
            texts,
            normalize_embeddings=True,
            batch_size=64,
            show_progress_bar=True,
        ).astype(np.float32)

        dim = embeddings.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(embeddings)

        print("[RAG] BM25 인덱스 빌드 중...")
        bm25_corpus = [tokenize(build_searchable_text(c)) for c in chunks]
        bm25 = BM25Okapi(bm25_corpus)

        os.makedirs(index_dir, exist_ok=True)
        faiss.write_index(index, os.path.join(index_dir, "faiss_index.bin"))
        with open(os.path.join(index_dir, "chunks.json"), "w", encoding="utf-8") as f:
            json.dump(chunks, f, ensure_ascii=False)
        with open(os.path.join(index_dir, "bm25_corpus.json"), "w", encoding="utf-8") as f:
            json.dump(bm25_corpus, f, ensure_ascii=False)

        print(f"[RAG] 인덱스 저장 완료: {index_dir}")
        self.index = index
        self.chunks = chunks
        self.bm25 = bm25
        self.bm25_corpus = bm25_corpus

    def _load_index(self, index_dir):
        self.index = faiss.read_index(os.path.join(index_dir, "faiss_index.bin"))
        with open(os.path.join(index_dir, "chunks.json"), encoding="utf-8") as f:
            self.chunks = json.load(f)
        with open(os.path.join(index_dir, "bm25_corpus.json"), encoding="utf-8") as f:
            self.bm25_corpus = json.load(f)
        self.bm25 = BM25Okapi(self.bm25_corpus)
        print(f"[RAG] 인덱스 로딩 완료: {len(self.chunks)} 청크")

    def _load_generator(self):
        if not self.base_model_id:
            print("[ERROR] BASE_MODEL_ID 없음")
            sys.exit(1)
        if not self.hf_token:
            print("[ERROR] HF_TOKEN 없음")
            sys.exit(1)

        compute_dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=True,
        )

        print(f"[RAG] Tokenizer 로딩: {self.adapter_dir}")
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.adapter_dir, token=self.hf_token, trust_remote_code=True
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
            self.tokenizer.pad_token_id = self.tokenizer.eos_token_id

        base_masked = self.base_model_id[:4] + "***" if len(self.base_model_id) > 4 else "***"
        print(f"[RAG] Base model 로딩: {base_masked}")
        base = AutoModelForCausalLM.from_pretrained(
            self.base_model_id,
            token=self.hf_token,
            quantization_config=bnb_config,
            device_map="auto",
            trust_remote_code=True,
        )
        print(f"[RAG] PEFT adapter 로딩: {self.adapter_dir}")
        self.model = PeftModel.from_pretrained(base, self.adapter_dir)
        self.model.eval()
        print("[RAG] Generator 준비 완료")

    # -----------------------------------------------------------------------
    # Boost methods (use only retrieval_corpus metadata, never eval gold data)
    # -----------------------------------------------------------------------
    def _apply_label_boost(self, query, bm25_scores):
        label_match = re.search(r'(?<![A-Za-z0-9])label\s+([A-Z])(?![A-Za-z])', query, re.IGNORECASE)
        if not label_match:
            return bm25_scores
        label_char = label_match.group(1).lower()
        for i, chunk in enumerate(self.chunks):
            sids = chunk.get("source_unit_ids") or []
            if isinstance(sids, str):
                sids = [sids]
            all_sids = " ".join(str(s).lower() for s in sids)
            all_sids += " " + str(chunk.get("source_unit_id", "")).lower()
            if f"_label_{label_char}" in all_sids or f"diagram_label_{label_char}" in all_sids:
                bm25_scores[i] += 20.0
            else:
                chunk_text = get_chunk_text(chunk)
                if re.search(rf'\blabel\s+{label_char}\s*:', chunk_text, re.IGNORECASE):
                    bm25_scores[i] += 10.0
        return bm25_scores

    def _apply_cb_boost(self, query, bm25_scores):
        cb_match = re.search(r'(?<![A-Za-z0-9])(CB\d+[A-Z]?)(?![A-Za-z0-9])', query, re.IGNORECASE)
        if not cb_match:
            return bm25_scores
        cb_id = cb_match.group(1).lower()
        for i, chunk in enumerate(self.chunks):
            sids = chunk.get("source_unit_ids") or []
            if isinstance(sids, str):
                sids = [sids]
            all_sids = " ".join(str(s).lower() for s in sids)
            all_sids += " " + str(chunk.get("source_unit_id", "")).lower()
            source_type = chunk.get("source_type", "").lower()
            section = chunk.get("section", "").lower()
            chunk_text = get_chunk_text(chunk).lower()
            if f"circuit_breaker_{cb_id}" in all_sids:
                bm25_scores[i] += 15.0
            elif source_type == "table_row" and cb_id in chunk_text:
                bm25_scores[i] += 10.0
            elif "circuit breaker" in section and cb_id in chunk_text:
                bm25_scores[i] += 5.0
            elif "circuit breaker" in section:
                bm25_scores[i] += 3.0
        return bm25_scores

    def _apply_step_boost(self, query, bm25_scores):
        step_match = re.search(r'\bstep\s+(\d+)\b', query, re.IGNORECASE)
        if not step_match:
            return bm25_scores
        step_num = re.escape(step_match.group(1))
        # Match "N." at line start OR after colon (e.g. "Section: 4. step content")
        pat = re.compile(rf'(?m)(?:^|\:\s*)\s*{step_num}\.\s', re.MULTILINE)
        for i, chunk in enumerate(self.chunks):
            chunk_text = get_chunk_text(chunk)
            if pat.search(chunk_text):
                bm25_scores[i] += 8.0
        return bm25_scores

    def _compute_exact_match_bonus(self, query, chunk_idx):
        chunk = self.chunks[chunk_idx]
        bonus = 0.0
        chunk_text = get_chunk_text(chunk)
        sids = chunk.get("source_unit_ids") or []
        if isinstance(sids, str):
            sids = [sids]
        all_sids = " ".join(str(s).lower() for s in sids)
        all_sids += " " + str(chunk.get("source_unit_id", "")).lower()

        cb_m = re.search(r'(?<![A-Za-z0-9])(CB\d+[A-Z]?)(?![A-Za-z0-9])', query, re.IGNORECASE)
        if cb_m and f"circuit_breaker_{cb_m.group(1).lower()}" in all_sids:
            bonus += 0.05

        lbl_m = re.search(r'(?<![A-Za-z0-9])label\s+([A-Z])(?![A-Za-z])', query, re.IGNORECASE)
        if lbl_m:
            lc = lbl_m.group(1).lower()
            if f"_label_{lc}" in all_sids or f"diagram_label_{lc}" in all_sids:
                bonus += 0.05

        step_m = re.search(r'\bstep\s+(\d+)\b', query, re.IGNORECASE)
        if step_m:
            sn = re.escape(step_m.group(1))
            if re.search(rf'(?m)(?:^|\:\s*)\s*{sn}\.\s', chunk_text, re.MULTILINE):
                bonus += 0.02

        return bonus

    # -----------------------------------------------------------------------
    # Retrieve: Hybrid RRF (BM25 weight=2) + exact match bonus
    # -----------------------------------------------------------------------
    def retrieve(self, query, k=5, n_candidates=30):
        expanded = expand_query(query)

        # FAISS (semantic, original query)
        q_emb = self.embedder.encode([query], normalize_embeddings=True).astype(np.float32)
        _, faiss_indices = self.index.search(q_emb, n_candidates)
        faiss_ranking = {int(idx): rank for rank, idx in enumerate(faiss_indices[0])}

        # BM25 (lexical, expanded query + all boosts applied before top-n cut)
        tok_q = tokenize(expanded)
        bm25_raw = self.bm25.get_scores(tok_q)
        bm25_raw = self._apply_label_boost(query, bm25_raw)
        bm25_raw = self._apply_cb_boost(query, bm25_raw)
        bm25_raw = self._apply_step_boost(query, bm25_raw)
        bm25_top = np.argsort(bm25_raw)[::-1][:n_candidates]
        bm25_ranking = {int(idx): rank for rank, idx in enumerate(bm25_top)}

        # RRF: BM25 weight=2, + exact match bonus on final score
        all_candidates = set(faiss_ranking) | set(bm25_ranking)
        rrf_scores = {}
        for idx in all_candidates:
            score = 0.0
            if idx in faiss_ranking:
                score += 1.0 / (60 + faiss_ranking[idx])
            if idx in bm25_ranking:
                score += 2.0 / (60 + bm25_ranking[idx])
            score += self._compute_exact_match_bonus(query, idx)
            rrf_scores[idx] = score

        sorted_ids = sorted(rrf_scores, key=lambda x: rrf_scores[x], reverse=True)[:k]

        result = []
        for rank, idx in enumerate(sorted_ids):
            chunk_meta = dict(self.chunks[idx])
            chunk_meta['_retrieval_meta'] = {
                'rank': rank + 1,
                'hybrid_score': round(rrf_scores[idx], 6),
                'faiss_rank': faiss_ranking.get(idx, -1),
                'bm25_rank': bm25_ranking.get(idx, -1),
            }
            result.append(chunk_meta)
        return result

    # -----------------------------------------------------------------------
    # Generate
    # -----------------------------------------------------------------------
    def generate(self, question, chunks, bilingual=False):
        if self.model is None or self.tokenizer is None:
            raise RuntimeError("Generator가 로딩되지 않았습니다. load_generator=True로 초기화하세요.")

        # 1. Unanswerable guard — prevent hallucinating passwords/BT codes/emails
        guarded = try_unanswerable_guard(question, chunks)
        if guarded:
            return guarded

        # 2. Rule-based CB/Label extraction from raw context
        raw_context = "\n\n".join(get_chunk_text(c) for c in chunks)
        extracted = try_extract_answer(question, raw_context)
        if extracted:
            return extracted

        # 3. Fault code rule extraction from full chunk texts (not truncated context)
        fault_extracted = try_extract_fault_code(question, chunks)
        if fault_extracted:
            return fault_extracted

        # 4. Procedure step extraction (bypass LLM to prevent wrong-step hallucination)
        step_extracted = try_extract_procedure_step(question, chunks)
        if step_extracted:
            return step_extracted

        # 5. Safety definition extraction (WARNING/CAUTION/FOR SAFETY/flammable)
        safety_extracted = try_extract_safety_definition(question, chunks)
        if safety_extracted:
            return safety_extracted

        # 6. LLM fallback with source-aware context (2400 chars)
        context = build_source_aware_context(chunks, MAX_CONTEXT_CHARS)

        rules = (
            "You are answering questions from the T17 Service Manual using only the retrieved context.\n\n"
            "Rules:\n"
            "1. Use only the retrieved context.\n"
            "2. Include the exact key term, value, label name, fault code, rating, or step number when present.\n"
            "3. For label questions, answer: 'Label X indicates {value}.'\n"
            "4. For circuit breaker questions, answer: 'CBx is rated {rating} and protects the {circuit}.'\n"
            "5. For fault code questions, include the fault name and cause/remedy when present.\n"
            "6. For procedure questions, include only the requested step number and its exact content.\n"
            "7. For unanswerable or unsupported questions, say exactly: "
            "'The provided context does not contain enough information.'\n"
            "8. Do not invent passwords, codes, app names, email addresses, URLs, or credentials.\n"
            "9. Do not add information not present in the context.\n"
            "10. Answer in one to three concise sentences.\n\n"
        )

        if bilingual:
            prompt = (
                rules
                + f"Context:\n{context}\n\n"
                + f"Question: {question}\n"
                + "Please answer in both English and Korean.\n\nAnswer:"
            )
        else:
            prompt = (
                rules
                + f"Context:\n{context}\n\n"
                + f"Question: {question}\n\nAnswer:"
            )

        inputs = self.tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=1024,
        )
        embed_device = self.model.get_input_embeddings().weight.device
        inputs = {k: v.to(embed_device) for k, v in inputs.items()}

        with torch.no_grad():
            output_ids = self.model.generate(
                **inputs,
                max_new_tokens=256,
                do_sample=False,
                pad_token_id=self.tokenizer.pad_token_id,
            )

        new_tokens = output_ids[0][inputs["input_ids"].shape[1]:]
        return self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()

    def chat(self):
        print("=" * 50)
        print("  RAG Chatbot (질문을 입력하세요)")
        print("  종료: quit / exit")
        print("=" * 50)
        while True:
            try:
                q = input("\nQuestion: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n종료합니다.")
                break
            if not q or q.lower() in ("quit", "exit", "q"):
                print("종료합니다.")
                break

            chunks = self.retrieve(q)
            answer = self.generate(q, chunks, bilingual=True)

            print(f"\n[Answer]\n{answer}")
            print("\n[Sources]")
            for c in chunks:
                sids = get_chunk_source_unit_ids(c)
                pages = c.get("printed_page_range") or c.get("physical_page_range") or []
                print(f"  - source_unit_ids: {sids} | pages: {pages}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RAG Pipeline")
    parser.add_argument("--chat", action="store_true", help="대화 모드")
    parser.add_argument("--query", type=str, default="", help="단일 질의")
    parser.add_argument("--rebuild-index", action="store_true", help="인덱스 강제 재구축")
    parser.add_argument("--build-index-only", action="store_true", help="인덱스 빌드만 (generator 로드 없음)")
    parser.add_argument("--adapter-dir", type=str, default="submission/adapter")
    parser.add_argument("--index-dir", type=str, default="submission/vector_index")
    parser.add_argument("--corpus", type=str, default="PDF_GEMMA4_DATASET_FINAL/retrieval_corpus.jsonl")
    args = parser.parse_args()

    if args.rebuild_index or args.build_index_only:
        for fname in ("faiss_index.bin", "chunks.json", "bm25_corpus.json"):
            path = os.path.join(args.index_dir, fname)
            if os.path.exists(path):
                os.remove(path)
                print(f"[RAG] 기존 파일 삭제: {path}")

    load_gen = not args.build_index_only
    rag = RAGPipeline(
        adapter_dir=args.adapter_dir,
        corpus_path=args.corpus,
        index_dir=args.index_dir,
        load_generator=load_gen,
    )

    if args.build_index_only:
        print("[RAG] 인덱스 빌드 완료. (--build-index-only 모드, generator 미로드)")
        sys.exit(0)

    if args.chat:
        rag.chat()
    elif args.query:
        chunks = rag.retrieve(args.query)
        print(f"\n[Retrieved Chunks for: {args.query!r}]")
        for i, c in enumerate(chunks):
            cid = get_chunk_id(c)
            meta = c.get('_retrieval_meta', {})
            print(f"  [{i+1}] {cid} | score={meta.get('hybrid_score','')} faiss={meta.get('faiss_rank','')} bm25={meta.get('bm25_rank','')}")
            print(f"       {get_chunk_text(c)[:80]}...")
        answer = rag.generate(args.query, chunks)
        print(f"\n[Answer]\n{answer}")
    else:
        print("[INFO] --chat 또는 --query 옵션을 지정하세요.")
        parser.print_help()

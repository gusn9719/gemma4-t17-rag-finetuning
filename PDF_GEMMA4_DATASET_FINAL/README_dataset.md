# PDF_GEMMA4_DATASET_FINAL - Repaired Full Asset Package

**Asset preservation:** this package keeps the full extracted image set and page renders.

- images files: 801
- page_renders files: 385
- image_manifest entries: 1186
- final training JSONL: train_dataset.jsonl
- final RAG eval JSONL: eval_dataset.jsonl
- separate VLM JSONL files are not included.

---

# PDF_GEMMA4_DATASET_FINAL_REPAIRED

## Purpose
This package contains a repaired Gemma4 fine-tuning dataset and RAG evaluation dataset generated from the T17 Service Manual. The final training/evaluation JSONL files are `train_dataset.jsonl` and `eval_dataset.jsonl`; no separate final VLM JSONL files are used.

## Source PDF
- `S T17 영문 서비스 매뉴얼.pdf`

## Main files
- `train_dataset.jsonl`: Gemma4 instruction/chat SFT training data.
- `eval_dataset.jsonl`: RAG evaluation data with `gold_context`, `gold_contexts`, `gold_source_unit_ids`, and `gold_chunk_ids`.
- `retrieval_corpus.jsonl`: source-unit-aware chunks for vector DB indexing.
- `source_units.json`: minimum evidence units.
- `image_manifest.json`: extracted raster images and rendered visual crops.
- `page_map.json`: physical/printed/PDF-index page mapping.
- `images/`: extracted/cropped images used for visual grounding and image manifest evidence.
- `page_renders/`: rendered PDF pages preserved for visual verification.

## Dataset counts
- train: 360
- eval: 84
- retrieval chunks: 2703
- sample types: 12
- image manifest entries: 1186
- actual image files: 801
- page renders: 385

## Modality handling
Text-only QA remains in the same JSONL files with `requires_image=false`, `image_path=null`, and `image_id=null`. Image-required QA uses `requires_image=true` and includes image blocks inside `messages`.

## Split and leakage policy
Splitting is source-unit based. `source_unit_ids` do not overlap between train and eval. Image IDs also do not overlap between train and eval.

## gold_contexts vs contexts
`eval_dataset.jsonl` uses `gold_contexts` for gold evidence. It does not use a vague `contexts` field. Runtime RAG retrieval outputs should be stored separately as `retrieved_contexts` in `rag_results.json`.

## Fine-tune train/validation split
Use:
```bash
python split_train_for_finetune.py --input train_dataset.jsonl --ratio 0.9
```

## VLM conversion
Use:
```bash
python prepare_vlm_dataset.py --input train_dataset.jsonl
```

## Validation
Use:
```bash
python validate_dataset.py
```

Validation summary:
- validation_passed: true
- question overlap: 0
- answer overlap: 0
- QA pair overlap: 0
- source unit overlap: 0
- image ID overlap: 0
- image path issues: 0

## Repair notes
The repaired version fixes the 80-sample audit findings: truncated questions, wrong procedure section mapping, incomplete fault-code rows, broad mechanical maintenance prompts, residual OCR/table text, suspicious section names, and missing unanswerable eval coverage.

## Known limitations
Some questions are still direct manual QA rather than fully conversational user queries. However, CRITICAL/HIGH issues from the audit were removed, grounding fields are present, and image assets/page renders are preserved.

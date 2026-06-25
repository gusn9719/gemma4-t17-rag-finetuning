# Asset Preservation Report

This package was rebuilt by preserving the full image and page render assets from the earlier full package, then overlaying the repaired dataset JSONL/reports.

| Item | Count |
|---|---:|
| train_count | 360 |
| eval_count | 84 |
| retrieval_corpus_count | 2703 |
| source_unit_count | 2703 |
| image_manifest_count | 1186 |
| actual_images_file_count | 801 |
| actual_page_renders_file_count | 385 |
| train_image_qa_count | 55 |
| eval_image_qa_count | 15 |
| used_image_path_count_in_jsonl | 4 |
| image_path_missing_count | 0 |
| train_eval_source_unit_overlap | 0 |
| train_eval_image_id_overlap | 0 |

## Important

- `images/` is preserved with all extracted PDF image blocks and rendered crops from the previous full package.
- `page_renders/` is preserved with 385 rendered pages.
- `train_dataset_vlm.jsonl` and `eval_dataset_vlm.jsonl` are not included.
- Final learning/evaluation JSONL files are `train_dataset.jsonl` and `eval_dataset.jsonl`.

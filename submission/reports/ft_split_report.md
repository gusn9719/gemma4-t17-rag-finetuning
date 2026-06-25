# 파인튜닝 Train/Validation Split 보고서

생성 일시: 2026-06-24T12:12:00.566068

## Split 결과

| 항목 | 값 |
|---|---|
| source_file | /workspace/PDF_GEMMA4_DATASET_FINAL/train_dataset.jsonl |
| total_count | 360 |
| train_count | 288 |
| val_count | 72 |
| seed | 42 |
| split_ratio | 80%/20% |
| eval_dataset_used_for_validation | false |

## 정책

- `train_dataset.jsonl`만 사용하여 8:2 split을 수행했다.
- `eval_dataset.jsonl`은 파인튜닝 validation에 사용하지 않았다.
- `eval_dataset.jsonl`은 RAG 평가 전용으로 보존된다.

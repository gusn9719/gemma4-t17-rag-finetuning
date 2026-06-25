# RAG 평가용 60개 고정 선택 보고서

생성 일시: 2026-06-24T12:12:03.933338

**결과: PASS**

## 선택 결과

| 항목 | 값 |
|---|---|
| source_file | /workspace/PDF_GEMMA4_DATASET_FINAL/eval_dataset.jsonl |
| source_eval_count | 84 |
| selected_count | 60 |
| seed | 42 |
| selection_passed | True |

## 선택 유형 분포

| sample_type | count |
|---|---|
| visual_label_qa | 10 |
| procedure_qa | 7 |
| specification_qa | 6 |
| table_lookup_qa | 6 |
| maintenance_qa | 6 |
| fault_code_qa | 6 |
| safety_qa | 4 |
| service_mode_qa | 4 |
| component_testing_qa | 4 |
| unanswerable_qa | 4 |
| multi_hop_qa | 3 |

## 정책

- seed=42 고정으로 재실행 시 동일한 60개 선택
- stratified sampling으로 유형 비율 유지
- 원본 eval_dataset.jsonl 수정 없음

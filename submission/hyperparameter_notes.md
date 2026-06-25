# 하이퍼파라미터 선택 근거

## 모델 정보

- 사용 모델: `goog***4-E4B-it` (BASE_MODEL_ID)
- 양자화: QLoRA 4-bit NF4 (BitsAndBytesConfig, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
- compute_dtype: torch.bfloat16 (torch.cuda.is_bf16_supported() 결과 자동 선택)
- Optimizer: AdamW (Hugging Face transformers 기본값, SFTTrainer)

## 최종 파인튜닝 설정

| 파라미터 | 값 | 선택 근거 |
|---|---|---|
| learning_rate | 0.0003 | Mini pilot 탐색 3개 조합 중 eval_loss 최소 달성 |
| lora_r | 16 | eval_loss 유사 조합(r32 diff≤0.05) 중 단순한 r16 우선 선택 |
| lora_alpha | 32 | lora_r × 2 (PEFT 표준 권장값) |
| lora_dropout | 0.05 | PEFT 기본 권장값 |
| gradient_accumulation_steps | 4 | Pilot 실험과 동일, effective_batch=4 |
| per_device_train_batch_size | 1 | RTX A4000 메모리 제약 상 1 고정 |
| max_seq_length | 1024 | 평균 QA 길이 커버 + OOM 여유 확보 |
| num_train_epochs | 3 | Early stopping 포함 최대 3 epoch |

## Mini Pilot 탐색 결과 (5단계)

| label | lr | lora_r | lora_alpha | train_loss | eval_loss | peak GPU |
|---|---|---|---|---|---|---|
| pilot_a_lr2e4_r16 | 0.0002 | 16 | 32 | 1.9747 | 1.1173 | 9714.1 MB |
| pilot_b_lr3e4_r16 | 0.0003 | 16 | 32 | 1.7239 | 1.0143 | 9714.1 MB | ← 추천
| pilot_c_lr2e4_r32 | 0.0002 | 32 | 64 | 1.7216 | 1.0325 | 9980.2 MB |

**추천 근거:** eval_loss 최소: 1.0143 (lora_r=16, lr=0.0003)

## GPU 메모리 분석 (RTX A4000, 16,376 MiB)

- Smoke E2B peak: ~7,040 MB (43%)
- Smoke E4B peak: ~9,572 MB (58%)
- Pilot 최대 peak: ~9,980 MB (61%)
- Final training peak: 9750.8 MB (59.5%)
- OOM 위험: 낮음 (여유 최소 4,000 MB 이상 확인)

## 데이터 분리 정책

- `train_dataset.jsonl` (360개) → 파인튜닝 학습/검증에만 사용
  - `train_ft.jsonl`: 288개 (80%), `val_ft.jsonl`: 72개 (20%), seed=42
- `eval_dataset.jsonl` (84개 중 60개 고정, seed=42) → **RAG 평가 전용으로 완전 분리**
  - 파인튜닝 학습·검증에 절대 사용하지 않음 (data leakage 방지)
  - `submission/rag_eval_60.jsonl`로 저장 후 RAG 평가 단계에서만 사용

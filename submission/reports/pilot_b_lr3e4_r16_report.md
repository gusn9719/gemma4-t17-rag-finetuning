# pilot_b_lr3e4_r16 학습 보고서

완료 일시: 2026-06-24T12:49:05.964413

**결과: PASS**

## 설정

- model_id_masked: goog***4-E4B-it
- train_samples: 120
- val_samples: 24
- max_steps: 60
- num_train_epochs: 1
- learning_rate: 0.0003
- lora_r: 16
- lora_alpha: 32
- gradient_accumulation_steps: 4
- compute_dtype: torch.bfloat16

## 결과

- final_train_loss: 1.7239
- eval_loss: 1.0143
- loss_is_nan: False
- adapter_saved: True
- peak_gpu_memory_mb: 9714.1

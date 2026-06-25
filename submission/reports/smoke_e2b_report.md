# smoke_e2b 학습 보고서

완료 일시: 2026-06-24T12:31:55.313566

**결과: PASS**

## 설정

- model_id_masked: goog***4-E2B-it
- train_samples: 32
- val_samples: 8
- max_steps: 20
- num_train_epochs: 1
- learning_rate: 0.0002
- lora_r: 16
- lora_alpha: 32
- gradient_accumulation_steps: 4
- compute_dtype: torch.bfloat16

## 결과

- final_train_loss: 3.9171
- eval_loss: 2.5869
- loss_is_nan: False
- adapter_saved: True
- peak_gpu_memory_mb: 7040.6

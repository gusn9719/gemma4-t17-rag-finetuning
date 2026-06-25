# pilot_c_lr2e4_r32 학습 보고서

완료 일시: 2026-06-24T12:51:08.316292

**결과: PASS**

## 설정

- model_id_masked: goog***4-E4B-it
- train_samples: 120
- val_samples: 24
- max_steps: 60
- num_train_epochs: 1
- learning_rate: 0.0002
- lora_r: 32
- lora_alpha: 64
- gradient_accumulation_steps: 4
- compute_dtype: torch.bfloat16

## 결과

- final_train_loss: 1.7216
- eval_loss: 1.0325
- loss_is_nan: False
- adapter_saved: True
- peak_gpu_memory_mb: 9980.2

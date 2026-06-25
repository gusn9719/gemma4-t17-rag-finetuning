# final_train 학습 보고서

완료 일시: 2026-06-24T13:10:04.630675

**결과: PASS**

## 설정

- model_id_masked: goog***4-E4B-it
- train_samples: 288
- val_samples: 72
- max_steps: -1
- num_train_epochs: 3
- learning_rate: 0.0003
- lora_r: 16
- lora_alpha: 32
- gradient_accumulation_steps: 4
- compute_dtype: torch.bfloat16

## 결과

- final_train_loss: 0.902
- eval_loss: 0.8034
- loss_is_nan: False
- adapter_saved: True
- peak_gpu_memory_mb: 9750.8

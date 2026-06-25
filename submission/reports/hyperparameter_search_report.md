# 하이퍼파라미터 탐색 보고서

## 조합별 결과

| label | lr | lora_r | lora_alpha | ga | train_loss | eval_loss | nan | adapter | peak_gpu(MB) |
|---|---|---|---|---|---|---|---|---|---|
| pilot_a_lr2e4_r16 | 0.0002 | 16 | 32 | 4 | 1.9747 | 1.1173 | False | True | 9714.1 |
| pilot_b_lr3e4_r16 | 0.0003 | 16 | 32 | 4 | 1.7239 | 1.0143 | False | True | 9714.1 |
| pilot_c_lr2e4_r32 | 0.0002 | 32 | 64 | 4 | 1.7216 | 1.0325 | False | True | 9980.2 |

## 추천 설정

**추천 조합:** `pilot_b_lr3e4_r16`

**선택 이유:** eval_loss 최소: 1.0143 (lora_r=16, lr=0.0003)

## Final Training 권장 파라미터

```json
{
  "learning_rate": 0.0003,
  "lora_r": 16,
  "lora_alpha": 32,
  "lora_dropout": 0.05,
  "gradient_accumulation_steps": 4
}
```

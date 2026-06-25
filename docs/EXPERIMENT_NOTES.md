# 실험 및 스모킹 테스트 메모

> Gemma4 QLoRA 파인튜닝 실험 기록 — T17 서비스 매뉴얼 기반

---

## 목차

- [1. 스모킹 테스트 목적](#1-스모킹-테스트-목적)
- [2. 사전 점검 항목](#2-사전-점검-항목)
- [3. 하이퍼파라미터 초기 접근](#3-하이퍼파라미터-초기-접근)
- [4. GPU 메모리 고려사항](#4-gpu-메모리-고려사항)
- [5. 오류가 발생하기 쉬운 지점](#5-오류가-발생하기-쉬운-지점)
- [6. 다음 실험 계획](#6-다음-실험-계획)

---

## 1. 스모킹 테스트 목적

스모킹 테스트는 전체 학습이 정상적으로 돌아가는지 사전에 확인하는 단계입니다. 성능 측정이 목적이 아니라, 다음 문제들을 조기에 발견하는 것이 목표입니다.

- JSONL 포맷 오류
- messages 필드 구조 불일치
- 이미지 경로 접근 불가
- tokenizer 적용 오류
- max_seq_length 초과 샘플 존재
- GPU 메모리 부족(OOM)
- LoRA target module 설정 오류
- eval 데이터 로딩 충돌

스모킹 테스트를 건너뛰고 전체 학습(216 steps)을 바로 실행하면, 위 문제들이 학습 중반에 발생했을 때 이전까지 쌓인 시간을 낭비하게 됩니다.

---

## 2. 사전 점검 항목

전체 학습 전 확인한 항목 목록입니다.

| 항목 | 확인 방법 | 결과 |
|---|---|---|
| JSONL 로딩 가능 여부 | 소규모 샘플로 DataLoader 실행 | PASS |
| messages 포맷 정상 여부 | system/user/assistant 구조 확인 | PASS |
| image path 접근 가능 여부 | 이미지 있는 샘플에서 파일 열기 테스트 | PASS |
| tokenizer 적용 가능 여부 | 긴 샘플 토크나이저 통과 확인 | PASS |
| max_seq_length 초과 여부 | 1024 토큰 기준 초과 샘플 비율 확인 | 일부 절차 샘플에서 초과 — 잘림(truncation) 허용으로 처리 |
| batch size별 GPU 메모리 | batch=1 기준 peak 측정 | E4B 기준 ~9,572 MB |
| LoRA target module | Gemma4 언어 모델 부분 모듈 이름 확인 | `model.language_model.*.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)` 패턴 적용 |
| eval 데이터 로딩 여부 | eval JSONL을 train과 같은 DataLoader로 로딩 | PASS |

### 스모킹 테스트 실행 명령

```bash
# E2B (2B) 모델로 스모킹 테스트
bash run_smoke_e2b.sh

# E4B (4B) 모델로 스모킹 테스트
bash run_smoke_e4b.sh
```

---

## 3. 하이퍼파라미터 초기 접근

처음부터 큰 값으로 시작하면 OOM이나 학습 불안정이 발생할 수 있습니다. 다음 전략으로 초기 값을 결정했습니다.

### 초기 설정 기준

- **batch size**: GPU 메모리를 고려해 1로 시작
- **gradient accumulation steps**: 4 (effective batch = 4)
- **max_seq_length**: 1024 (매뉴얼 평균 QA 길이 커버 + OOM 여유)
- **LoRA rank (r)**: 작게 시작해 eval_loss 기준으로 비교 (16과 32 비교)
- **learning rate**: 1e-4부터 시작하고, pilot 결과로 최적값 결정

### Pilot 실험 결과

3개 조합(lr × lora_r)에 대해 mini pilot을 실행하고 eval_loss를 비교했습니다.

| label | lr | lora_r | lora_alpha | train_loss | eval_loss | peak GPU |
|---|---|---|---|---|---|---|
| pilot_a_lr2e4_r16 | 2e-4 | 16 | 32 | 1.9747 | 1.1173 | 9,714 MB |
| **pilot_b_lr3e4_r16** | **3e-4** | **16** | **32** | **1.7239** | **1.0143** | **9,714 MB** |
| pilot_c_lr2e4_r32 | 2e-4 | 32 | 64 | 1.7216 | 1.0325 | 9,980 MB |

**채택**: lr=0.0003, lora_r=16, lora_alpha=32

- pilot_b가 eval_loss 최소 달성
- pilot_c (r=32)는 eval_loss 차이(0.0182)가 미미하지만 메모리는 더 많이 사용
- r=16이 메모리 효율과 학습 성능 균형에서 적합

### 최종 학습 설정

```
quantization:               4-bit NF4 (BitsAndBytesConfig)
compute_dtype:              bfloat16 (torch.cuda.is_bf16_supported() 자동 선택)
lora_r:                     16
lora_alpha:                 32
lora_dropout:               0.05
learning_rate:              0.0003
per_device_train_batch_size: 1
gradient_accumulation_steps: 4
num_train_epochs:           3
steps:                      216
optimizer:                  AdamW (SFTTrainer 기본값)
```

---

## 4. GPU 메모리 고려사항

사용 GPU: NVIDIA RTX A4000 (16,376 MiB)

| 단계 | peak GPU 메모리 |
|---|---|
| E2B smoke test | ~7,040 MB (43%) |
| E4B smoke test | ~9,572 MB (58%) |
| pilot_a / pilot_b (r=16) | 9,714 MB (59%) |
| pilot_c (r=32) | 9,980 MB (61%) |
| 최종 학습 | 9,750 MB (59.5%) |

E4B 기준으로 peak 약 9.75 GB로, 여유 약 4 GB 이상을 확보했습니다. batch size=1, max_seq_length=1024 이하에서는 OOM 발생 가능성이 낮습니다.

### OOM 방지를 위해 고려한 항목

- `gradient_checkpointing=True`: 메모리 절약 (속도와 트레이드오프)
- `per_device_train_batch_size=1`: 가장 작은 단위로 고정
- `gradient_accumulation_steps=4`: 실질적 effective batch 확보
- 4-bit NF4 양자화: 모델 파라미터 메모리 대폭 절감
- LoRA: 전체 파라미터가 아닌 일부 모듈만 학습 (adapter만 gradient 계산)

---

## 5. 오류가 발생하기 쉬운 지점

실제 실험 과정에서 주의가 필요했던 지점을 기록합니다.

### 5-1. LoRA target module 패턴

Gemma4는 멀티모달 모델이므로 language_model 부분과 vision encoder 부분이 분리되어 있습니다. LoRA를 언어 모델 부분에만 적용하려면 정확한 모듈 패턴이 필요합니다.

```python
# 올바른 패턴 예시
target_modules="model\.language_model\..*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)"
```

모듈 이름을 잘못 지정하면 "no trainable parameters" 오류가 발생하거나 vision encoder까지 학습 대상이 됩니다.

### 5-2. max_seq_length 초과 샘플

절차(procedure_qa) 유형의 샘플은 다단계 절차 설명이 포함되어 1024 토큰을 초과하는 경우가 있습니다. 이 경우 truncation을 허용하는 것이 일반적이지만, 답변이 잘리면 학습 신호가 약해질 수 있습니다.

대응: `packing=False`, `truncation=True`로 설정하여 개별 샘플 기준으로 잘림 처리

### 5-3. 이미지 경로 접근

Docker 컨테이너 내부에서 실행할 때 이미지 경로는 `/workspace` 기준입니다. 호스트 경로와 컨테이너 경로가 다르면 이미지 로딩 오류가 발생합니다.

```bash
# 컨테이너 내부에서 이미지 경로 확인
ls /workspace/PDF_GEMMA4_DATASET_FINAL/images/
```

### 5-4. eval 데이터셋 포맷

eval_dataset.jsonl이 train과 동일한 messages 포맷이어야 SFTTrainer의 eval 설정과 충돌하지 않습니다. eval 전용 필드(gold_source_unit_ids 등)는 학습 과정에서 무시됩니다.

### 5-5. bfloat16 지원 여부

RTX A4000은 bfloat16을 지원하므로 `torch.cuda.is_bf16_supported()`로 자동 감지 후 적용했습니다. 구형 GPU에서는 float16 또는 float32로 대체해야 합니다.

---

## 6. 다음 실험 계획

현재 파인튜닝 결과(train_loss 0.9020, eval_loss 0.8034)와 RAG 평가 결과(Recall@5 0.9286, Judge 0.8167)를 기반으로 추가 개선 가능한 방향을 정리합니다.

### 단기 개선 항목

- **Judge 정확도 추가 분석**: Judge 0.8167에서 실패한 11건의 패턴을 분석하여, 답변 생성 파이프라인의 추가 개선 여지를 확인합니다
- **procedure_qa 답변 품질**: 절차 단계별 추출 정확도를 높이기 위해 청크 크기와 step 파싱 로직을 검토합니다

### 중기 개선 항목

- **RAG 평가 지표 확장**: 현재 Recall@5와 Judge 외에 MRR, NDCG를 추가 측정합니다
- **데이터셋 보강**: 파인튜닝 후 모델이 실패한 질문 유형(safety_qa, component_testing_qa)을 중심으로 학습 데이터를 추가합니다
- **후반 페이지 커버리지**: 201–385 페이지 범위의 부록·파트 리스트에서 table_lookup_qa를 추가 구성합니다

### 장기 개선 항목

- **Layout Parser 적용**: 표·도면의 레이아웃 정보를 활용하여 이미지 블록 매칭 정밀도를 높입니다
- **OCR 기반 표 파싱**: 현재 텍스트 추출 기반 표 처리의 한계를 OCR로 보완합니다
- **DPO/RLHF 적용**: 파인튜닝 결과를 분석하여 선호 학습 방식으로 추가 개선을 시도합니다

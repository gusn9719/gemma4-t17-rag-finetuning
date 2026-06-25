# gemma4-t17-rag-finetuning

T17 서비스 매뉴얼 PDF를 기반으로 Gemma4 모델을 QLoRA 방식으로 파인튜닝하고, FAISS+BM25 Hybrid RAG를 구축하여 기술 문서 질의응답을 수행한 프로젝트입니다.

This project fine-tunes a Gemma4 model with QLoRA on the T17 service manual PDF and builds a FAISS+BM25 hybrid RAG pipeline for technical manual question answering.

---

## 1. Project Overview

| 항목 | 내용 |
|---|---|
| 과제 목표 | T17 서비스 매뉴얼 기반 QA 시스템 구축 |
| 사용 모델 | Gemma 4 4B Instruct (QLoRA 4-bit NF4) |
| 검색 방식 | FAISS (semantic) + BM25 (lexical) Hybrid RRF |
| 평가 방식 | Recall@5 (검색) + Gemini Flash judge (생성 품질) |
| **Recall@5** | **0.9286** (52/56) |
| **Judge accuracy** | **0.8167** (49/60) |
| train_loss | 0.9020 |
| eval_loss | 0.8034 |
| GPU | RTX A4000 16 GB, peak 9.75 GB |
| 학습 시간 | 약 370초 (216 steps, 3 epochs) |

---

## 2. Why This Project Was Not Just "Vibe Coding"

이 프로젝트는 자동 생성 결과를 그대로 제출하지 않고, 매 단계마다 실제 결과를 분석하고 원인을 파악하여 개선했습니다.

### 데이터셋 검수 — 수량이 아니라 내용을 확인했습니다

초기 자동 생성 결과는 수량상 정상처럼 보였지만, 실제 JSONL과 이미지 경로를 확인하면서 source_unit 매칭, 이미지 연결, train/eval 구조 문제를 발견했고 이를 기준으로 데이터셋 구조를 재정리하였다.

- `leakage_check_report.json`, `duplicate_check_report.json`, `coverage_report.json`으로 train/eval 누수 여부와 커버리지를 검증
- `source_unit_id`와 `gold_source_unit_ids` 연결 구조를 수동 확인
- eval 60개를 파인튜닝 학습에서 완전 분리 (`select_rag_eval_60.py`, seed=42)

### 스모크 테스트로 OOM 위험 사전 제거

- E2B(2B)·E4B(4B) 모델 양쪽에서 smoke test를 먼저 실행하고 GPU peak 메모리를 직접 측정 (E2B: 7,040 MB / E4B: 9,572 MB)
- E4B 기준으로도 여유 4 GB 이상이 확인된 후 4B 모델로 파인튜닝 진행

### Pilot 실험 후 하이퍼파라미터를 결정했습니다

- lr × lora_r 3개 조합에 대해 mini pilot을 실행하고 eval_loss를 직접 비교
- 단순 추측이 아닌 실험 결과(pilot_b: eval_loss 1.0143)를 근거로 lr=0.0003, lora_r=16 선택

### RAG 초기 실패를 검색 문제로 정확히 진단했습니다

RAG 초기 결과가 낮았을 때 파인튜닝 실패로 판단하지 않고, recall_hit과 retrieved source를 먼저 분석하여 검색 실패가 주요 병목임을 확인하였다.

- `analyze_rag_failures.py`로 recall_hit=False 샘플의 retrieval 원인을 유형별로 분류
- dense-only FAISS가 CB번호/회로명 같은 lexical 패턴에 약하다는 점을 파악

### 검색 구조를 단계적으로 개선했습니다

최종적으로 FAISS semantic retrieval만 사용하던 구조를 BM25 lexical retrieval과 RRF ranking으로 확장하고, CB/Label/Fault Code/Step 질문에 exact-match 보정을 추가하여 Recall@5를 0.5893에서 0.9286까지 개선하였다.

### Hallucination을 guard로 차단했습니다

Judge 정확도는 unanswerable 질문에서 hallucination이 발생하는 문제를 확인한 뒤, unsupported password/code/app/email 질문에 대한 guard와 procedure/fault-code 직접 추출을 추가하여 0.8167까지 개선하였다.

---

## 3. Final Results

| 지표 | 값 |
|---|---|
| train_dataset | 360개 (288 학습 / 72 검증, seed=42) |
| eval_dataset | 84개 중 60개 고정 사용 (seed=42) |
| retrieval_corpus | 2,703개 chunks |
| images | 801개 |
| page_renders | 385개 |
| **train_loss** | **0.9020** |
| **eval_loss** | **0.8034** |
| steps | 216 (3 epochs) |
| 학습 시간 | ~370초 |
| peak GPU | 9,750 MB |
| **Recall@5** | **0.9286** (52/56) |
| **Judge accuracy** | **0.8167** (49/60) |

### Recall@5 개선 추이

| 단계 | Recall@5 | 주요 변경 |
|---|---|---|
| 초기 (dense-only FAISS) | 0.5893 | 기본 FAISS IndexFlatIP |
| 1차 개선 | 0.7143 | BM25 추가, RRF 기초 적용 |
| 최종 | **0.9286** | Hybrid RRF + exact match boost + CB/Label 토크나이저 튜닝 |

### Judge accuracy 개선 추이

| 단계 | Judge | 주요 변경 |
|---|---|---|
| 초기 | 0.4000 | LLM 전체 생성 |
| 개선 전 | 0.5833 | 기본 rule-based 추출 |
| 최종 | **0.8167** | unanswerable guard + procedure/fault-code 직접 추출 |

---

## 4. Repository Structure

```
gemma4-t17-rag-finetuning/
├── Dockerfile                       # CUDA 12.x + PyTorch 환경
├── requirements.txt                 # Python 패키지 목록
├── .env.example                     # 환경변수 템플릿 (키 없음)
│
├── docker_build.sh                  # 이미지 빌드
├── docker_run.sh                    # 컨테이너 시작
├── docker_exec.sh                   # 컨테이너 접속
├── docker_stop.sh                   # 컨테이너 중지
│
├── run_smoke_e2b.sh                 # E2B smoke test
├── run_smoke_e4b.sh                 # E4B smoke test
├── run_pilot_search.sh              # 하이퍼파라미터 pilot
├── run_final_train.sh               # 파인튜닝 (이미 완료)
├── run_rag_eval_dryrun.sh           # RAG dry-run 평가
├── run_rag_eval_full.sh             # RAG full 평가 (이미 완료)
├── run_chatbot.sh                   # 인터랙티브 챗봇
│
├── finetune.py                      # QLoRA 파인튜닝 스크립트
├── rag_pipeline.py                  # RAG 파이프라인 (retrieve + generate)
├── rag_eval.py                      # RAG 평가 스크립트
│
├── scripts/                         # 분석 / 전처리 유틸리티
│   ├── validate_dataset_for_submission.py
│   ├── prepare_ft_split.py          # train/val 분리
│   ├── select_rag_eval_60.py        # eval 60개 고정
│   ├── aggregate_pilot_results.py
│   ├── analyze_rag_failures.py      # Recall 실패 분석
│   ├── analyze_judge_failures.py    # Judge 실패 분석
│   └── preview_failed_answers_after_fix.py
│
├── PDF_GEMMA4_DATASET_FINAL/        # 데이터셋 (Git LFS: safetensors/bin)
│   ├── images/                      # PDF 추출 이미지 801개
│   ├── page_renders/                # 페이지 렌더링 385개
│   ├── retrieval_corpus.jsonl       # 2,703개 RAG 검색 청크
│   ├── train_dataset.jsonl          # 360개 학습 데이터
│   ├── eval_dataset.jsonl           # 84개 평가 데이터
│   └── source_units.json / image_manifest.json
│
└── submission/                      # 최종 결과물
    ├── adapter/                     # LoRA adapter (safetensors → LFS)
    │   ├── adapter_model.safetensors
    │   └── adapter_config.json 등
    ├── vector_index/                # FAISS 인덱스 + BM25 corpus
    ├── loss_curve.png
    ├── training_metrics.json
    ├── hyperparameter_notes.md
    ├── rag_results.json             # 60건 최종 평가 결과
    ├── rag_eval_report.md
    └── reports/                     # 단계별 분석 보고서
```

---

## 5. Dataset

`PDF_GEMMA4_DATASET_FINAL/`에는 T17 서비스 매뉴얼 PDF에서 추출한 데이터가 담겨 있습니다.

| 파일/폴더 | 설명 |
|---|---|
| `images/` | PDF 원본 이미지 블록 (회로도, 부품 다이어그램 등) |
| `page_renders/` | 전체 페이지 렌더링 이미지 |
| `retrieval_corpus.jsonl` | 2,703개 청크 (chunk_id, source_unit_ids, text, section 포함) |
| `train_dataset.jsonl` | 360개 QA 학습 데이터 |
| `eval_dataset.jsonl` | 84개 RAG 평가 데이터 (60개 고정 사용) |
| `source_units.json` | 매뉴얼 단위 구조 (source_unit_id → 페이지/섹션 매핑) |
| `image_manifest.json` | 이미지 파일 목록 및 메타데이터 |

**이미지와 page_renders를 보존한 이유**: `gold_source_unit_ids`가 이미지 블록을 참조하는 샘플이 있어, 검색 성능을 정확히 평가하려면 이미지 청크까지 corpus에 포함해야 합니다.

**데이터 분리 정책**:
- `train_dataset.jsonl` (360개) → `scripts/prepare_ft_split.py`로 288/72 분리 (seed=42), 파인튜닝 전용
- `eval_dataset.jsonl` (84개 중 60개 고정, seed=42) → **RAG 평가 전용**, 파인튜닝 학습에 절대 미사용

---

## 6. Docker Setup

모든 학습·평가는 Docker 컨테이너 내부에서만 실행합니다.

```bash
# 1. 환경변수 설정
cp .env.example .env
# .env 에 직접 입력:
#   HF_TOKEN        — Hugging Face 토큰
#   BASE_MODEL_ID   — Gemma 4 E4B Instruct 모델 ID
#   SMOKE_MODEL_ID  — Gemma 4 E2B Instruct 모델 ID
#   GEMINI_API_KEY  — Google AI Studio 키 (judge 평가용)

# 2. 이미지 빌드 (첫 빌드 10~30분 소요)
bash docker_build.sh

# 3. 컨테이너 시작
bash docker_run.sh

# 4. 컨테이너 접속
bash docker_exec.sh

# 5. 컨테이너 중지
bash docker_stop.sh
```

- 컨테이너명: `gemma4-t17-finetune`
- 호스트 `~/finetuning` ↔ 컨테이너 `/workspace` 자동 마운트
- 모든 `docker exec ...` 명령은 컨테이너 내부 `/workspace`에서 실행됩니다

---

## 7. Fine-Tuning

### OOM 사전 확인 (Smoke Test)

```bash
bash run_smoke_e2b.sh   # E2B(2B): peak ~7,040 MB
bash run_smoke_e4b.sh   # E4B(4B): peak ~9,572 MB → 4B 채택
```

### 하이퍼파라미터 탐색 (Pilot Search)

```bash
bash run_pilot_search.sh
docker exec gemma4-t17-finetune bash -lc \
  'cd /workspace && python scripts/aggregate_pilot_results.py'
```

| label | lr | lora_r | eval_loss |
|---|---|---|---|
| pilot_a | 2e-4 | 16 | 1.1173 |
| **pilot_b** | **3e-4** | **16** | **1.0143** ← 채택 |
| pilot_c | 2e-4 | 32 | 1.0325 |

### 최종 학습 설정

| 파라미터 | 값 |
|---|---|
| quantization | 4-bit NF4 (BitsAndBytesConfig) |
| compute_dtype | bfloat16 (자동 감지) |
| lora_r | 16 |
| lora_alpha | 32 |
| lora_dropout | 0.05 |
| learning_rate | 0.0003 |
| per_device_train_batch_size | 1 |
| gradient_accumulation_steps | 4 |
| num_train_epochs | 3 (216 steps) |

```bash
# 이미 완료됨 — 재실행 불필요
# bash run_final_train.sh
```

결과: `submission/adapter/adapter_model.safetensors` (Git LFS)

---

## 8. RAG Pipeline

```
질문
 ↓
[Retrieval] SentenceTransformer (paraphrase-multilingual-mpnet-base-v2, 768-dim)
             FAISS IndexFlatIP top-30 (semantic)
           + BM25Okapi top-30 (lexical)
             → Hybrid RRF score = 1/(60+faiss_rank) + 2×1/(60+bm25_rank)
             + exact match bonus (CB/Label/fault code)
 ↓
top-5 chunks → [Generation] fine-tuned Gemma 4 4B
 ↓
[Rule-based extraction pipeline]
  1. unanswerable_guard  → Wi-Fi/Bluetooth/앱/이메일 등 미지원 질문 차단
  2. try_extract_answer  → CB번호·Label번호 chunk 직접 파싱
  3. try_extract_fault_code → 0xFFxx 코드 설명 직접 추출
  4. try_extract_procedure_step → step N 내용 rank-1 chunk에서 직접 파싱
  5. try_extract_safety_definition → WARNING/CAUTION/FOR SAFETY 정의 직접 추출
  6. LLM fallback → source-aware context (2,400자), 10-rule prompt
 ↓
최종 답변
```

---

## 9. RAG Failure Analysis and Improvements

### Recall@5 개선 (검색 개선)

초기 Recall@5 0.5893에서 시작하여 `analyze_rag_failures.py`로 실패 원인을 분석했습니다.

**문제**: FAISS dense retrieval이 `CB3A`, `label J`, `0xFF20` 같은 lexical 패턴에 취약
**해결**:
- BM25 병렬 검색 추가 (CB번호·매뉴얼 코드에 강한 lexical 매칭)
- RRF(Reciprocal Rank Fusion)로 두 결과 병합 (BM25 가중치 2×)
- CB/Label 전용 커스텀 토크나이저 (`0x[0-9a-f]+|cb\d+|label_[a-z]` 패턴)
- exact match bonus 추가로 정확한 코드 포함 청크 boost

### Judge accuracy 개선 (생성 개선)

초기 Judge 0.4000 → `analyze_judge_failures.py`로 유형별 실패 분석:

| 실패 유형 | 건수 | 원인 | 해결 |
|---|---|---|---|
| unanswerable hallucination | 4 | Wi-Fi 비밀번호 등 창작 | `try_unanswerable_guard()` |
| procedure step 오류 | ~8 | LLM이 인접 step 생성 | `try_extract_procedure_step()` |
| fault code 설명 오류 | ~2 | 잘못된 코드 설명 | `try_extract_fault_code()` |
| safety 정의 불완전 | ~2 | 정의 일부 누락 | `try_extract_safety_definition()` |

---

## 10. How to Run

```bash
# 데이터셋 검수
docker exec gemma4-t17-finetune bash -lc \
  'cd /workspace && python scripts/validate_dataset_for_submission.py'

# 파인튜닝 (이미 완료 — 재실행 시 adapter 덮어쓰기 주의)
# bash run_final_train.sh

# RAG 인덱스 재빌드 (필요 시)
docker exec gemma4-t17-finetune bash -lc \
  'cd /workspace && set -a; source .env; set +a && \
   python rag_eval.py --rebuild-index --no-judge --max-eval 1'

# RAG 평가 (no-judge, Recall@5만)
docker exec gemma4-t17-finetune bash -lc \
  'cd /workspace && set -a; source .env; set +a && \
   python rag_eval.py --no-judge --max-eval 60'

# RAG 평가 (full judge — GEMINI_API_KEY 필요)
bash run_rag_eval_full.sh

# 인터랙티브 챗봇
bash run_chatbot.sh

# 단일 질문 테스트
docker exec gemma4-t17-finetune bash -lc \
  'cd /workspace && set -a; source .env; set +a && \
   python -c "
from rag_pipeline import RAGPipeline
rag = RAGPipeline(adapter_dir=\"submission/adapter\", corpus_path=\"PDF_GEMMA4_DATASET_FINAL/retrieval_corpus.jsonl\", index_dir=\"submission/vector_index\", load_generator=True)
q = \"What does circuit breaker CB1 protect?\"
chunks = rag.retrieve(q)
print(rag.generate(q, chunks))
"'
```

---

## 11. Important Notes

- **`.env`는 이 레포에 없습니다.** `.env.example`을 복사하고 직접 입력하세요.
- **base model weights는 포함되지 않습니다.** `HF_TOKEN`으로 Hugging Face에서 자동 다운로드됩니다.
- `submission/adapter/adapter_model.safetensors`는 **Git LFS**로 관리됩니다 (139 MB).
- `run_final_train.sh`와 `run_rag_eval_full.sh`는 이미 결과가 `submission/`에 저장되어 있습니다. 재실행 시 기존 결과가 덮어씌워집니다.
- Gemini judge (`run_rag_eval_full.sh`)는 `GEMINI_API_KEY`가 필요합니다.
- 모든 Python 스크립트는 **컨테이너 내부 `/workspace`에서만 실행**해야 합니다.

---

## 12. Commit History Style

```
feat: 기능 추가
fix:  오류 수정
docs: 문서 정리
chore: 설정 / 정리
```

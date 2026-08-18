<a id="top"></a>

# Gemma4 T17 RAG Fine-tuning Project

> Tennant T17 영문 서비스 매뉴얼 PDF를 기반으로 Gemma4 파인튜닝 및 RAG 평가용 데이터셋을 구성하고, FAISS+BM25 Hybrid RAG 질의응답 시스템을 구축한 과제 제출 저장소입니다.

---

## 목차

* [1. 프로젝트 개요](#1-프로젝트-개요)
* [2. 과제 목표](#2-과제-목표)
* [3. 전체 진행 흐름](#3-전체-진행-흐름)
* [4. 데이터셋 구성 방식](#4-데이터셋-구성-방식)
* [5. 이미지 및 페이지 매칭 전략](#5-이미지-및-페이지-매칭-전략)
* [6. 검증 과정](#6-검증-과정)
* [7. 주요 학습 고민과 개선 과정](#7-주요-학습-고민과-개선-과정)
* [8. 스모킹 테스트와 실험 메모](#8-스모킹-테스트와-실험-메모)
* [9. 폴더 구조](#9-폴더-구조)
* [10. 실행 방법](#10-실행-방법)
* [11. 제출 파일](#11-제출-파일)
* [12. 한계와 향후 개선점](#12-한계와-향후-개선점)

---

## 1. 프로젝트 개요

이 프로젝트는 Tennant T17 영문 서비스 매뉴얼 PDF를 원본 자료로 하여, Gemma4 모델 파인튜닝과 RAG(Retrieval-Augmented Generation) 평가를 동시에 지원하는 데이터셋을 구성하고, 이를 기반으로 장비 매뉴얼 질의응답 시스템을 구축하는 것을 목표로 합니다.

단순히 질문-답변 쌍을 수량만 채우는 방식이 아니라, **학습 데이터와 평가 데이터를 역할에 따라 명확히 분리**하고, 이미지·표·절차·고장 진단·유지보수 항목을 포함한 **문서 유형을 다양하게 반영**하는 방향으로 설계했습니다.

매뉴얼에는 도면, 부품 위치 이미지, 조작 패널 사진, 절차 단계별 설명, 회로도 등이 포함되어 있어 텍스트만으로 표현하기 어려운 항목이 상당수 존재합니다. 이를 위해 PDF 페이지 렌더링 이미지와 개별 이미지 블록을 별도로 추출·보존하고, 이미지가 필요한 QA는 해당 이미지 경로 또는 페이지 렌더링과 연결되도록 구성했습니다.

이미지 asset과 metadata는 dataset engineering 및 근거 추적을 위해 보존했으며, 현재 QLoRA fine-tuning은 image input을 사용하지 않고 question/answer text만 학습하는 text-only 방식입니다.

최종 목표는 Gemma4 모델이 T17 장비 매뉴얼에 기반한 기술 질의응답에 적합하게 동작하도록 하는 것이며, 이 데이터셋은 파인튜닝 학습과 RAG 파이프라인 평가 양쪽 모두에 활용됩니다.

상세 내용은 [`docs/PROJECT_REPORT.md`](docs/PROJECT_REPORT.md)를 참고하세요.

[⬆ 맨 위로](#top)

---

## 2. 과제 목표

| 요구사항                   | 기준                         | 결과                                                                                                                                                        |
| ---------------------- | -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 학습 데이터 수량              | 300쌍 이상                    | **360쌍**                                                                                                                                                  |
| 평가 데이터 수량              | 60쌍 이상                     | **84쌍** (RAG 평가에 60쌍 고정 사용)                                                                                                                               |
| 질문 유형                  | 4종 이상                      | **12종** (visual_label, specification, table_lookup, safety, maintenance, procedure, service_mode, component_testing, fault_code, supervisor_control, multi_hop, unanswerable) |
| train/eval 간 QA 중복     | 없어야 함                      | **0건** (question·answer·pair 모두 검사, PASS)                                                                                                                 |
| source unit 기준 leakage | 없어야 함                      | **0건** (source_unit_id·image_id 교차 검사, PASS)                                                                                                              |
| RAG 평가용 gold context   | 구성 필요                      | **retrieval_corpus.jsonl 2,703개 청크** + gold_source_unit_ids 포함                                                                                            |
| 이미지 연결                 | 이미지 기반 QA에 경로 또는 페이지 근거 포함 | 학습셋 55샘플, 평가셋 15샘플 이미지 참조                                                                                                                                 |
| 검증 스크립트 및 리포트          | 포함 필요                      | **duplicate_check.py, leakage_check.py, validate_dataset.py + 각종 리포트 포함**                                                                                 |

이 요구사항을 단순 체크리스트로만 처리하지 않고, 실제 파인튜닝과 RAG 평가에서 문제가 생기지 않도록 데이터셋 구조, 근거 연결, 이미지 매칭, 중복 방지, 검색 평가 적합성을 함께 고려했습니다.

[⬆ 맨 위로](#top)

---

## 3. 전체 진행 흐름

```text
1. PDF 원문 분석
   └─ 매뉴얼 구조 파악, 섹션·페이지·이미지 구성 확인

2. 페이지 렌더링 이미지 생성 (page_renders/)
   └─ 전체 385페이지를 PNG로 렌더링, 시각 검수 기준으로 활용

3. PDF 내부 이미지 추출 (images/)
   └─ 이미지 블록 801개 추출, 이미지 기반 QA 근거로 활용

4. image manifest 생성 (image_manifest.json)
   └─ 이미지 파일명과 페이지·섹션 간 매핑 정보 구축

5. source unit 분할 (source_units.json, retrieval_corpus.jsonl)
   └─ 매뉴얼을 의미 단위로 분할, RAG 검색 대상 corpus 구성

6. QA 후보 생성 (train_dataset.jsonl, eval_dataset.jsonl)
   └─ 12종 질문 유형에 따라 학습·평가 QA 생성

7. train/eval 분리
   └─ source unit 기준 분리, 동일 단위가 양쪽에 들어가지 않도록 관리

8. 이미지·페이지·source unit 매칭 검증
   └─ 이미지 경로 존재 여부, 페이지 번호 유효성, gold context 연결 여부 확인

9. 중복 및 leakage 검사 (duplicate_check.py, leakage_check.py)
   └─ question·answer·pair 중복, source_unit_id·image_id 교차 검사

10. 수동 spot-check (manual_spotcheck_report.md)
    └─ 80샘플(train 40 + eval 40) 직접 확인, 발견된 이슈 수정

11. RAG 평가용 corpus 정리 (rag_eval_config.json)
    └─ Recall@5 기준 평가 설정, gold_contexts 필드 검토

12. 최종 제출 패키지 정리
    └─ 검증 완료 데이터셋, 리포트, 이미지, README 일괄 정리
```

각 단계는 앞 단계의 결과를 입력으로 받기 때문에, 중간에 문제가 생기면 이후 단계 전체에 영향을 미칩니다. 특히 source unit 분리와 이미지 매칭 단계는 RAG 평가 품질과 직결되므로 별도 검증 스크립트를 통해 확인했습니다.

[⬆ 맨 위로](#top)

---

## 4. 데이터셋 구성 방식

### 주요 파일 역할

| 파일                       | 역할                                        |
| ------------------------ | ----------------------------------------- |
| `train_dataset.jsonl`    | Gemma4 모델 파인튜닝용 학습 데이터 (360샘플)            |
| `eval_dataset.jsonl`     | RAG 검색 및 답변 성능 평가용 데이터 (84샘플)             |
| `retrieval_corpus.jsonl` | 검색 대상 문서 청크 (2,703개, source_unit 기반)      |
| `source_units.json`      | 매뉴얼 원문 근거 단위 (섹션, 페이지, 텍스트, 이미지 메타데이터 포함) |
| `image_manifest.json`    | 이미지 파일명 ↔ 페이지·섹션 매핑 정보                    |
| `page_map.json`          | 물리 페이지 번호 ↔ 인쇄 페이지 번호 매핑                  |
| `dataset_manifest.json`  | 전체 데이터셋 구성 요약 및 파일 목록                     |
| `page_renders/`          | PDF 전체 페이지 렌더링 이미지 (385페이지)               |
| `images/`                | PDF에서 추출한 개별 이미지 블록 (801개)                |

### 질문 유형 구성

train과 eval 전체에 다음 유형이 포함됩니다.

| 유형                      | 설명                | train | eval |
| ----------------------- | ----------------- | ----: | ---: |
| `visual_label_qa`       | 도면·패널 레이블 확인 질문   |    55 |   15 |
| `specification_qa`      | 제원·규격 수치 질문       |    37 |   10 |
| `table_lookup_qa`       | 표에서 값을 찾는 질문      |    18 |    8 |
| `safety_qa`             | 안전 경고·주의사항 질문     |     5 |    6 |
| `maintenance_qa`        | 유지보수 절차 질문        |    10 |    8 |
| `procedure_qa`          | 단계별 절차 질문         |   115 |   10 |
| `service_mode_qa`       | 서비스 모드 조작 질문      |    45 |    5 |
| `component_testing_qa`  | 부품 점검 절차 질문       |    35 |    5 |
| `fault_code_qa`         | 고장 코드 진단 질문       |    35 |    8 |
| `supervisor_control_qa` | 슈퍼바이저 설정 관련 질문    |     5 |    — |
| `multi_hop_qa`          | 여러 섹션을 참조해야 하는 질문 |     — |    4 |
| `unanswerable_qa`       | 매뉴얼 내 근거가 없는 질문   |     — |    5 |

질문 유형을 다양하게 구성한 이유는, 단일 유형에 치우친 데이터셋으로 파인튜닝된 모델이 다른 유형의 질문에서 제대로 동작하지 않는 문제를 줄이기 위해서입니다.

[⬆ 맨 위로](#top)

---

## 5. 이미지 및 페이지 매칭 전략

처음에는 텍스트 QA만 충분하면 된다고 생각했지만, 실제 PDF를 확인해 보니 한 페이지 안에 여러 도면과 절차 이미지가 함께 배치되어 있었습니다. 이 경우 QA와 이미지가 잘못 연결되면 모델이 잘못된 시각 근거를 학습할 수 있으므로, 이미지 추출 이후에도 페이지 렌더링 기준으로 다시 확인하는 과정이 필요했습니다.

### 구체적인 대응 방식

* **`images/`와 `page_renders/` 동시 보존**
  개별 이미지 블록(801개)과 페이지 전체 렌더링(385페이지)을 모두 유지했습니다. 개별 이미지 블록만으로는 어느 페이지의 어느 위치에서 온 이미지인지 맥락을 잃을 수 있기 때문입니다.

* **이미지 블록 매칭이 애매한 경우 페이지 렌더링 우선**
  개별 이미지 추출 결과가 불확실하거나 여러 이미지가 동일 페이지에 몰려 있을 때는 `page_renders/`의 페이지 전체 이미지를 최종 시각 검수 기준으로 사용했습니다.

* **`image_manifest.json`으로 추적 관리**
  추출된 이미지 파일명, 원본 페이지 번호, 물리 페이지 번호, 연결된 source unit 정보를 manifest 파일에 기록하여 QA ↔ 이미지 연결의 추적이 가능하게 했습니다.

* **이미지 경로 유효성 검사 포함**
  검증 스크립트(`validate_dataset.py`)에서 이미지를 참조하는 QA 샘플의 이미지 경로가 실제로 존재하는지 확인합니다. 최종 검증 결과 이미지 경로 오류는 **0건**입니다.

상세 내용은 [`docs/DATASET_QUALITY_REVIEW.md`](docs/DATASET_QUALITY_REVIEW.md)를 참고하세요.

[⬆ 맨 위로](#top)

---

## 6. 검증 과정

### 자동 검증 항목

* [x] train/eval 개수 확인 (train: 360, eval: 84)
* [x] 질문 유형 4종 이상 확인 (12종 포함)
* [x] question 중복 검사 → 0건
* [x] answer 중복 검사 → 0건
* [x] question+answer pair 중복 검사 → 0건
* [x] train/eval 간 source unit leakage 검사 → 0건
* [x] image_id 교차 검사 → 0건
* [x] 이미지 경로 존재 여부 검사 → 오류 0건
* [x] gold context 존재 여부 검사
* [x] unanswerable eval의 gold context null 여부 확인
* [x] retrieval corpus와 eval gold source 연결 여부 확인

`source_unit_id`·`image_id` 기준 overlap은 0건이지만, 상위 `source_group_id`는 train/eval 사이에 8개가 겹치므로 이 결과는 독립 domain holdout을 의미하지 않습니다.

관련 파일:

| 파일                                                                                    | 내용                               |
| ------------------------------------------------------------------------------------- | -------------------------------- |
| [`validation_result.json`](PDF_GEMMA4_DATASET_FINAL/validation_result.json)           | 전체 자동 검증 통과 여부                   |
| [`duplicate_check_report.json`](PDF_GEMMA4_DATASET_FINAL/duplicate_check_report.json) | question·answer·pair 중복 검사 결과    |
| [`leakage_check_report.json`](PDF_GEMMA4_DATASET_FINAL/leakage_check_report.json)     | source_unit_id·image_id 교차 검사 결과 |
| [`coverage_report.json`](PDF_GEMMA4_DATASET_FINAL/coverage_report.json)               | 질문 유형·지식 영역·페이지 범위 분포            |
| [`manual_spotcheck_report.md`](PDF_GEMMA4_DATASET_FINAL/manual_spotcheck_report.md)   | 수동 샘플 검수 결과                      |

### 수동 spot-check

80샘플(train 40 + eval 40)을 직접 확인했습니다.

* 질문과 답변이 매뉴얼 본문과 일치하는지 확인
* 이미지 참조가 올바른지 확인
* 섹션 이름이 의미 있는지 확인
* 잘못 분류된 샘플, 잘린 섹션명, 미완성 고장코드 QA, OCR 노이즈 잔재 확인
* 수정 후 재검증 진행

결과: [`manual_spotcheck_report.md`](PDF_GEMMA4_DATASET_FINAL/manual_spotcheck_report.md)

[⬆ 맨 위로](#top)

---

## 7. 주요 학습 고민과 개선 과정

### 고민 1 — QA 개수만 채우면 되는가?

처음에는 train 300쌍, eval 60쌍이라는 수량 요구사항이 가장 중요해 보였습니다. 그런데 실제로 데이터셋을 만들고 검증하는 과정에서, 수량보다 근거 품질, 중복 제거, 평가셋 분리, source leakage 방지가 더 중요하다는 것을 확인했습니다.

같은 source unit에서 train과 eval이 동시에 나오면, RAG 평가 시 검색 모델이 train에서 본 텍스트를 그대로 찾아내는 상황이 생겨 실제 검색 성능이 과평가될 수 있습니다. 이를 막기 위해 source unit 단위로 분리를 적용했습니다.

### 고민 2 — 이미지가 있는 PDF에서 텍스트만으로 충분한가?

T17 매뉴얼에는 도면, 부품 위치 이미지, 조작 패널 사진이 많습니다. 텍스트만 추출하면 이미지 기반 절차 설명이나 부품 위치 정보가 손실됩니다. 예를 들어 “레이블 C가 가리키는 부품은 무엇인가?”와 같은 질문은 텍스트만으로 답하기 어렵습니다.

이를 보완하기 위해 개별 이미지 블록(801개)과 전체 페이지 렌더링(385페이지)을 모두 보존했습니다. 이미지 기반 QA는 해당 이미지 경로 또는 페이지 렌더링과 명시적으로 연결하고, 경로 유효성을 검증 스크립트로 자동 확인했습니다.

### 고민 3 — 생성된 데이터셋은 바로 믿어도 되는가?

스크립트로 생성한 QA는 겉보기에는 자연스러워도 실제 매뉴얼 본문과 맞지 않거나, 이미지 블록이 잘못 연결되거나, 페이지 번호가 맞지 않는 경우가 있을 수 있습니다. 자동 검증만으로는 이런 내용 오류를 모두 잡을 수 없습니다.

이를 보완하기 위해 스크립트 검증 후에 수동 spot-check를 별도로 진행했습니다. 실제로 이 과정에서 잘못 분류된 샘플, 미완성 QA, OCR 노이즈가 섞인 답변 등을 발견하고 수정했습니다. 구체적인 수정 사례는 [`docs/PROJECT_REPORT.md`](docs/PROJECT_REPORT.md)를 참고하세요.

### 고민 4 — 파인튜닝 전에 왜 스모킹 테스트가 필요한가?

전체 학습을 바로 돌리면 GPU 메모리 부족, 데이터 포맷 오류, 토큰 길이 초과, 이미지 경로 오류를 뒤늦게 발견할 수 있습니다. 전체 학습이 수백 스텝 진행된 이후 오류가 발생하면 시간과 자원을 낭비하게 됩니다.

그래서 작은 샘플로 먼저 tokenizer, dataloader, batch, max_seq_length, LoRA 설정이 정상 동작하는지 확인하는 스모킹 테스트를 선행했습니다. E2B(2B)와 E4B(4B) 두 모델 규모에서 모두 테스트했습니다.

### 고민 5 — RAG 평가셋은 일반 QA와 무엇이 다른가?

eval 데이터셋은 단순 질문지가 아니라 검색 성능을 평가하기 위한 기준 데이터입니다. 각 질문에 대해 어떤 source unit에서 답을 찾아야 하는지 gold source unit이 필요하고, 검색기가 정답 문서를 top-K 안에 가져오는지(Recall@K)를 측정합니다.

너무 쉬운 질문이나 train과 source unit이 겹치는 질문은 평가 의미가 약해집니다. 이를 위해 `unanswerable_qa` 5건을 포함했습니다. 매뉴얼에 근거가 없는 질문에 모델이 “근거 없음”으로 응답하는지 확인하기 위해서입니다.

고정 60문항은 failure analysis와 개선 후 재평가에 반복 사용했으므로, 결과는 independent test가 아니라 development/evaluation set 기준으로 해석해야 합니다.

[⬆ 맨 위로](#top)

---

## 8. 스모킹 테스트와 실험 메모

전체 학습을 실행하기 전에 데이터셋 로딩, 모델 초기화, LoRA 설정, GPU 메모리 사용량이 정상인지 작은 샘플로 먼저 확인했습니다. 이 단계를 건너뛰면 전체 학습 도중 오류가 발생해 시간을 낭비할 수 있습니다.

| 항목                  | 확인 내용                                    |
| ------------------- | ---------------------------------------- |
| batch size          | GPU 메모리에 맞는지 확인 (RTX A4000 16 GB 기준)     |
| max sequence length | 긴 매뉴얼 문맥이 잘리지 않는지 확인                     |
| LoRA rank           | 학습 가능성과 메모리 사용량 균형                       |
| image reference     | visual_label_qa 샘플에서 이미지 경로가 실제 존재하는지 확인 |
| eval loading        | 평가셋 포맷이 train과 충돌하지 않는지 확인               |

**E2B smoke test** (`run_smoke_e2b.sh`): peak GPU 약 7,040 MB
**E4B smoke test** (`run_smoke_e4b.sh`): peak GPU 약 9,572 MB → 여유 약 4 GB 이상 확보 확인

하이퍼파라미터는 처음부터 크게 설정하지 않았습니다. 3개 조합(lr × lora_r)에 대해 mini pilot을 실행하고 eval_loss 기준으로 최적 조합을 선택했습니다.

자세한 내용은 [`docs/EXPERIMENT_NOTES.md`](docs/EXPERIMENT_NOTES.md)를 참고하세요.

[⬆ 맨 위로](#top)

---

## 9. 폴더 구조

```text
gemma4-t17-rag-finetuning/
│
├── README.md                           # 프로젝트 소개 및 실행 가이드
├── docs/
│   ├── PROJECT_REPORT.md               # 프로젝트 수행 보고서
│   ├── DATASET_QUALITY_REVIEW.md       # 데이터셋 품질 검토 보고서
│   └── EXPERIMENT_NOTES.md             # 실험 및 스모킹 테스트 메모
│
├── Dockerfile                          # CUDA 12.x + PyTorch 환경
├── requirements.txt
├── .env.example                        # 환경변수 템플릿
│
├── docker_build.sh                     # Docker 이미지 빌드
├── docker_run.sh                       # Docker 컨테이너 실행
├── docker_exec.sh                      # 컨테이너 접속
├── docker_stop.sh                      # 컨테이너 중지
│
├── run_smoke_e2b.sh                    # E2B smoke test
├── run_smoke_e4b.sh                    # E4B smoke test
├── run_pilot_search.sh                 # 하이퍼파라미터 pilot
├── run_final_train.sh                  # 파인튜닝 실행
├── run_rag_eval_dryrun.sh              # RAG dry-run 평가
├── run_rag_eval_full.sh                # RAG full 평가
├── run_chatbot.sh                      # 인터랙티브 챗봇
│
├── finetune.py                         # QLoRA 파인튜닝 스크립트
├── rag_pipeline.py                     # RAG 파이프라인 (검색 + 생성)
├── rag_eval.py                         # RAG 평가 스크립트
│
├── scripts/                            # 분석 / 전처리 유틸리티
│   ├── validate_dataset_for_submission.py
│   ├── prepare_ft_split.py
│   ├── select_rag_eval_60.py
│   ├── aggregate_pilot_results.py
│   ├── analyze_rag_failures.py
│   ├── analyze_judge_failures.py
│   └── preview_failed_answers_after_fix.py
│
├── PDF_GEMMA4_DATASET_FINAL/           # 데이터셋 폴더
│   ├── train_dataset.jsonl             # 학습 데이터 (360샘플)
│   ├── eval_dataset.jsonl              # 평가 데이터 (84샘플)
│   ├── retrieval_corpus.jsonl          # RAG 검색 corpus (2,703 청크)
│   ├── source_units.json               # 매뉴얼 원문 단위
│   ├── image_manifest.json             # 이미지 ↔ 페이지 매핑
│   ├── page_map.json                   # 물리·인쇄 페이지 번호 매핑
│   ├── dataset_manifest.json           # 데이터셋 구성 요약
│   ├── rag_eval_config.json            # RAG 평가 설정
│   │
│   ├── validation_result.json          # 자동 검증 결과
│   ├── duplicate_check_report.json     # 중복 검사 결과
│   ├── leakage_check_report.json       # leakage 검사 결과
│   ├── coverage_report.json            # 유형·커버리지 분포
│   ├── manual_spotcheck_report.md      # 수동 검수 결과
│   │
│   ├── duplicate_check.py              # 중복 검사 스크립트
│   ├── leakage_check.py                # leakage 검사 스크립트
│   ├── validate_dataset.py             # 전체 검증 스크립트
│   │
│   ├── images/                         # 추출 이미지 블록 (801개)
│   └── page_renders/                   # 페이지 렌더링 이미지 (385페이지)
│
└── submission/                         # 파인튜닝 및 RAG 결과물
    ├── adapter/                        # LoRA adapter (Git LFS)
    ├── vector_index/                   # FAISS 인덱스 + BM25 corpus
    ├── loss_curve.png
    ├── rag_results.json                # 최종 RAG 평가 결과
    ├── rag_eval_report.md              # 최종 RAG 평가 리포트
    └── reports/                        # 단계별 분석 보고서
```

[⬆ 맨 위로](#top)

---

## 10. 실행 방법

> 간단한 파일 개수 확인은 호스트에서도 가능하지만, 학습·RAG·검증 재현은 Docker 컨테이너 내부 실행을 기준으로 합니다.

### 10-1. 데이터셋 수량 확인

```bash
wc -l PDF_GEMMA4_DATASET_FINAL/train_dataset.jsonl
wc -l PDF_GEMMA4_DATASET_FINAL/eval_dataset.jsonl
wc -l PDF_GEMMA4_DATASET_FINAL/retrieval_corpus.jsonl
```

### 10-2. Docker 환경 준비

```bash
# 환경변수 설정
cp .env.example .env
# .env에 HF_TOKEN, BASE_MODEL_ID, GEMINI_API_KEY 등을 입력

# Docker 이미지 빌드
bash docker_build.sh

# Docker 컨테이너 실행
bash docker_run.sh

# 컨테이너 접속
bash docker_exec.sh
```

### 10-3. Docker 내부에서 데이터셋 검증

```bash
docker exec -it gemma4-t17-finetune bash -lc 'cd /workspace && python PDF_GEMMA4_DATASET_FINAL/duplicate_check.py'

docker exec -it gemma4-t17-finetune bash -lc 'cd /workspace && python PDF_GEMMA4_DATASET_FINAL/leakage_check.py'

docker exec -it gemma4-t17-finetune bash -lc 'cd /workspace && python PDF_GEMMA4_DATASET_FINAL/validate_dataset.py'
```

### 10-4. RAG 평가 설정 확인

```bash
cat PDF_GEMMA4_DATASET_FINAL/rag_eval_config.json
```

### 10-5. RAG 평가 실행

```bash
# dry-run: 소규모 확인
docker exec -it gemma4-t17-finetune bash -lc 'cd /workspace && bash run_rag_eval_dryrun.sh'

# full 평가: API key 필요, 기존 결과가 덮어써질 수 있으므로 주의
docker exec -it gemma4-t17-finetune bash -lc 'cd /workspace && bash run_rag_eval_full.sh'
```

### 10-6. 챗봇 실행

```bash
docker exec -it gemma4-t17-finetune bash -lc 'cd /workspace && bash run_chatbot.sh'
```

### 10-7. 단일 질문 테스트

```bash
docker exec -it gemma4-t17-finetune bash -lc 'cd /workspace && python rag_pipeline.py --query "What does circuit breaker CB1 protect?"'
```

[⬆ 맨 위로](#top)

---

## 11. 제출 파일

| 항목         | 파일/경로                                                                                                                                       |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| GitHub 저장소 | 이 저장소 전체                                                                                                                                    |
| 학습 데이터     | `PDF_GEMMA4_DATASET_FINAL/train_dataset.jsonl`                                                                                              |
| 평가 데이터     | `PDF_GEMMA4_DATASET_FINAL/eval_dataset.jsonl`                                                                                               |
| 검색 corpus  | `PDF_GEMMA4_DATASET_FINAL/retrieval_corpus.jsonl`                                                                                           |
| 이미지        | `PDF_GEMMA4_DATASET_FINAL/images/`, `PDF_GEMMA4_DATASET_FINAL/page_renders/`                                                                |
| 검증 리포트     | `PDF_GEMMA4_DATASET_FINAL/validation_result.json`, `duplicate_check_report.json`, `leakage_check_report.json`, `manual_spotcheck_report.md` |
| 파인튜닝 결과    | `submission/adapter/adapter_model.safetensors` (Git LFS)                                                                                    |
| RAG 평가 결과  | `submission/rag_results.json`, `submission/rag_eval_report.md`                                                                              |
| 문서         | `README.md`, `docs/PROJECT_REPORT.md`, `docs/DATASET_QUALITY_REVIEW.md`, `docs/EXPERIMENT_NOTES.md`                                         |

[⬆ 맨 위로](#top)

---

## 12. 한계와 향후 개선점

* **이미지 블록 매칭의 한계**
  이미지 추출은 자동화 스크립트로 진행했으나, 한 페이지에 이미지가 많거나 도면 안에 텍스트가 중첩된 경우 완벽한 매칭을 보장하기 어렵습니다. 현재는 페이지 렌더링을 최종 기준으로 사용했지만, 향후에는 layout parser를 추가해 이미지 블록의 위치 좌표까지 활용할 수 있습니다.

* **표·도면 기반 QA 품질**
  현재 표에서 추출한 QA는 테이블 구조를 텍스트로 변환한 결과를 기반으로 하므로, 복잡한 병합 셀이나 다단 표에서 오류가 생길 수 있습니다. OCR 기반 table parser를 적용하면 품질을 높일 수 있습니다.

* **RAG 평가 지표 확장**
  현재 Recall@5와 답변 정확도를 주요 지표로 사용하고 있습니다. 향후 MRR(Mean Reciprocal Rank), Precision@K, F1 기반 답변 평가 지표를 추가하면 더 세밀한 검색·생성 품질 분석이 가능합니다.

* **파인튜닝 결과 기반 데이터 보강**
  현재 데이터셋은 매뉴얼 구조 분석을 기반으로 구성했습니다. 실제 파인튜닝 후 모델이 틀린 질문 유형을 분석하고, 해당 유형의 학습 데이터를 추가로 보강하면 성능을 더 높일 수 있습니다.

* **페이지 커버리지 편중**
  현재 QA는 주로 페이지 1–200 범위에 집중되어 있으며, 201–385 범위 커버리지가 상대적으로 낮습니다. 이는 매뉴얼 뒷부분이 부록·파트 리스트 중심이기 때문이지만, 향후에는 해당 영역의 표·파트 번호 QA를 보강할 수 있습니다.

[⬆ 맨 위로](#top)

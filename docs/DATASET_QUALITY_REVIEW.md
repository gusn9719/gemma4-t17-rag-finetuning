# 데이터셋 품질 검토 보고서

> Tennant T17 서비스 매뉴얼 기반 Gemma4 파인튜닝·RAG 평가 데이터셋 품질 검토

---

## 목차

- [1. 검토 목적](#1-검토-목적)
- [2. 검토 기준](#2-검토-기준)
- [3. 자동 검증 항목](#3-자동-검증-항목)
- [4. 수동 검토 항목](#4-수동-검토-항목)
- [5. 이미지 매칭 검토](#5-이미지-매칭-검토)
- [6. 중복 및 누수 검토](#6-중복-및-누수-검토)
- [7. 평가셋 적합성 검토](#7-평가셋-적합성-검토)
- [8. 최종 판단](#8-최종-판단)

---

## 1. 검토 목적

데이터셋 품질 검토의 목적은 다음 두 가지입니다.

1. **파인튜닝 학습의 신뢰성 확보**: 학습 데이터에 중복, 오류, 노이즈가 포함되면 모델이 잘못된 패턴을 학습합니다. 특히 T17 매뉴얼처럼 수치나 절차가 중요한 도메인에서는 부정확한 답변 데이터가 직접적인 학습 오류로 이어집니다.

2. **RAG 평가의 공정성 확보**: 평가 데이터셋이 학습 데이터와 source unit 수준에서 겹치면 평가 성능이 과평가됩니다. 또한 eval gold context가 retrieval corpus와 제대로 연결되지 않으면 Recall@K 측정 자체가 의미를 잃습니다.

---

## 2. 검토 기준

검토 기준을 다음 네 가지 범주로 나눴습니다.

| 범주 | 항목 |
|---|---|
| 구조적 정확성 | 파일 포맷, 필드 존재 여부, 데이터 타입 |
| 내용 품질 | 질문-답변의 매뉴얼 일치 여부, OCR 노이즈, 템플릿성 질문 |
| 이미지 연결 | 이미지 경로 유효성, 이미지와 QA의 연관성 |
| 분리 적합성 | train/eval 중복, source unit leakage, 질문 유형 다양성 |

---

## 3. 자동 검증 항목

자동 검증은 `validate_dataset.py`, `duplicate_check.py`, `leakage_check.py`로 실행했습니다.

### 3-1. 전체 자동 검증 결과 (`validation_result.json`)

| 항목 | 결과 |
|---|---|
| validation_passed | **true** |
| error_count | **0** |
| train_count | 360 |
| eval_count | 84 |
| sample_type_count | 12 |
| train_image_count | 55 |
| eval_image_count | 15 |

### 3-2. 중복 검사 결과 (`duplicate_check_report.json`)

| 검사 항목 | 결과 |
|---|---|
| question 중복 | **0건** |
| answer 중복 | **0건** |
| question+answer pair 중복 | **0건** |
| 상태 | **PASS** |

### 3-3. leakage 검사 결과 (`leakage_check_report.json`)

| 검사 항목 | 결과 |
|---|---|
| source_unit_id 교차 | **0건** |
| source_unit_ids 교차 | **0건** |
| image_id 교차 | **0건** |
| 상태 | **PASS** |

### 3-4. 커버리지 분포 (`coverage_report.json`)

**질문 유형 분포 (train)**

| 유형 | 건수 |
|---|---|
| procedure_qa | 115 |
| visual_label_qa | 55 |
| service_mode_qa | 45 |
| component_testing_qa | 35 |
| fault_code_qa | 35 |
| specification_qa | 37 |
| table_lookup_qa | 18 |
| maintenance_qa | 10 |
| supervisor_control_qa | 5 |
| safety_qa | 5 |
| **합계** | **360** |

**질문 유형 분포 (eval)**

| 유형 | 건수 |
|---|---|
| visual_label_qa | 15 |
| specification_qa | 10 |
| procedure_qa | 10 |
| fault_code_qa | 8 |
| table_lookup_qa | 8 |
| maintenance_qa | 8 |
| safety_qa | 6 |
| service_mode_qa | 5 |
| component_testing_qa | 5 |
| unanswerable_qa | 5 |
| multi_hop_qa | 4 |
| **합계** | **84** |

**페이지 범위별 분포**

| 페이지 범위 | train | eval |
|---|---|---|
| 1–100 | 200 | 47 |
| 101–200 | 125 | 27 |
| 201–300 | 35 | 5 |
| 301–385 | 0 | 0 |

전체 PDF 385페이지 중 95페이지가 QA에 활용되었습니다. 후반부(301–385)는 부록과 부품 리스트 위주라 QA 구성이 어렵습니다.

---

## 4. 수동 검토 항목

자동 검증으로 발견하기 어려운 항목은 수동으로 검토했습니다.

### 4-1. 검토 대상

80샘플(train 40 + eval 40)을 무작위로 선정하여 직접 확인했습니다.

### 4-2. 확인 항목별 결과

| 항목 | 확인 방법 | 이슈 | 조치 |
|---|---|---|---|
| 질문-매뉴얼 일치 여부 | 원본 PDF 페이지와 대조 | 잘못 분류된 충전 유형 샘플 발견 | 올바른 분류로 수정 |
| 섹션명 의미 있는지 | 섹션 이름 직접 확인 | 잘린 섹션명 다수 발견 ("Xxxx.X V" 등) | 의미 있는 섹션명으로 교체 |
| OCR 노이즈 여부 | 답변 텍스트 확인 | 잔여 노이즈 발견 ("VDC WIRE POS" 등) | 해당 항목 수정 |
| 미완성 QA 여부 | 답변 길이·완결성 확인 | 고장코드 QA 일부 미완성 | 재작성 |
| 이미지 연결 정확성 | 이미지 파일 직접 열어서 확인 | 일부 이미지 블록 매칭 오류 | 올바른 블록으로 교체 |

### 4-3. 수동 검토 최종 결과

80샘플 전원 PASS (수정 후 재확인). 결과 파일: `manual_spotcheck_report.md`

---

## 5. 이미지 매칭 검토

### 5-1. 이미지 관련 데이터 구조

| 파일/폴더 | 역할 |
|---|---|
| `images/` | 개별 이미지 블록 (801개) |
| `page_renders/` | 전체 페이지 렌더링 (385페이지) |
| `image_manifest.json` | 이미지 ↔ 페이지 ↔ source unit 매핑 |
| `image_audit_report.json` | 이미지 블록 품질 감사 결과 |

### 5-2. 이미지 매칭 검토 과정

이미지 기반 QA(train 55건, eval 15건)는 다음 순서로 검토했습니다.

1. QA의 image 필드에서 참조하는 이미지 파일 경로가 실제로 존재하는지 확인 (자동)
2. 이미지 파일을 열어 QA의 질문과 실제로 관련된 이미지인지 확인 (수동, 이미지 있는 샘플 전수 확인)
3. 매칭이 불확실한 경우 page_renders에서 해당 페이지 전체를 열어 최종 확인

### 5-3. 검토 결과

- 이미지 경로 오류: **0건** (validate_dataset.py 자동 검사)
- 이미지 블록 매칭 오류: 초기 3건 발견 → 페이지 렌더링과 대조 후 수정
- 최종 이미지 매칭 이슈: **0건**

---

## 6. 중복 및 누수 검토

### 6-1. QA 중복 검토

question 문자열 완전 일치, answer 문자열 완전 일치, question+answer pair 일치를 각각 검사했습니다.

결과: 전 항목 **0건** (PASS)

### 6-2. Source Unit Leakage 검토

train과 eval 간 동일한 source_unit_id가 포함되어 있으면, RAG 검색기가 train에서 학습한 내용을 eval 평가에서 그대로 검색하는 data leakage가 발생합니다.

이를 방지하기 위해 source_unit_id 기준으로 train/eval을 분리하고, leakage_check.py로 교차 검사를 실행했습니다.

결과:
- source_unit_id 교차: **0건**
- source_unit_ids 교차: **0건**
- image_id 교차: **0건**

---

## 7. 평가셋 적합성 검토

eval 데이터셋이 RAG 검색 평가에 적합한지 별도로 검토했습니다.

### 7-1. gold context 연결 확인

각 eval 샘플의 gold_source_unit_ids가 retrieval_corpus.jsonl에 실제로 존재하는 source_unit을 참조하는지 확인했습니다.

결과: 전 샘플 gold context 연결 정상

### 7-2. unanswerable 샘플 구성

unanswerable_qa 5건은 매뉴얼에 없는 정보(Wi-Fi 비밀번호, Bluetooth 페어링 코드, 스마트폰 앱 이름, 관리자 이메일 등)를 묻는 질문으로 구성했습니다.

이 샘플들의 gold_source_unit_ids는 비어 있으며, 모델이 "해당 정보가 없다"고 응답하는지 평가하기 위한 목적입니다.

검증: unanswerable 샘플 전원 gold context null 확인 — PASS

### 7-3. 질문 유형 다양성 확인

eval 데이터셋에 단일 유형이 지나치게 집중되면 평가 편향이 생깁니다.

11종 유형 포함(4건 이하 유형: multi_hop_qa 4건, unanswerable_qa 5건, safety_qa 6건), 최다 유형은 visual_label_qa 15건으로 전체 84건의 17.9% 수준입니다. 특정 유형에 크게 치우치지 않았습니다.

### 7-4. RAG 평가 설정 확인 (`rag_eval_config.json`)

| 항목 | 설정값 |
|---|---|
| eval_dataset | eval_dataset.jsonl |
| retrieval_corpus | retrieval_corpus.jsonl |
| top_k | 5 |
| metrics | Recall@5, answer_accuracy |
| gold_context_field | gold_contexts |

---

## 8. 최종 판단

| 검토 항목 | 결과 |
|---|---|
| 전체 자동 검증 | **PASS** (error 0건) |
| QA 중복 검사 | **PASS** (0건) |
| Source unit leakage | **PASS** (0건) |
| 이미지 경로 유효성 | **PASS** (0건) |
| Gold context 연결 | **PASS** |
| Unanswerable 구성 | **PASS** (5건, gold null 확인) |
| 수동 spot-check | **PASS** (80샘플 전원) |

**최종 판단**: 이 데이터셋은 Gemma4 파인튜닝 학습과 RAG 평가 모두에 적합한 상태입니다. 자동 검증과 수동 검수를 통해 구조적·내용적 오류를 제거했으며, source unit 기준 leakage 방지를 통해 RAG 평가의 공정성을 확보했습니다.

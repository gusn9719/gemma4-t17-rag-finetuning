# RAG 평가 보고서 (Full)

완료 일시: 2026-06-25T02:55:16.101360

## 요약

| 항목 | 값 |
|---|---|
| 전체 샘플 수 | 60 |
| answerable | 56 |
| unanswerable | 4 |
| **Recall@5** | **0.9286** (52/56) |
| **Judge 정확도** | **0.8167** (60건) |
| 소요 시간 | 122.3초 |

## 샘플별 결과

| id | sample_type | answerable | recall_hit | judge | question(60자) |
|---|---|---|---|---|---|
| eval_000003 | visual_label_qa | True | True | 1 | In the instruments and controls diagram, what does label C i |
| eval_000004 | visual_label_qa | True | True | 1 | In the instruments and controls diagram, what does label D i |
| eval_000006 | visual_label_qa | True | True | 1 | In the instruments and controls diagram, what does label F i |
| eval_000007 | visual_label_qa | True | True | 1 | In the instruments and controls diagram, what does label G i |
| eval_000008 | visual_label_qa | True | True | 1 | In the instruments and controls diagram, what does label H i |
| eval_000009 | visual_label_qa | True | True | 1 | In the instruments and controls diagram, what does label I i |
| eval_000010 | visual_label_qa | True | True | 1 | In the instruments and controls diagram, what does label J i |
| eval_000013 | visual_label_qa | True | True | 0 | In the instruments and controls diagram, what does label M i |
| eval_000014 | visual_label_qa | True | True | 1 | In the instruments and controls diagram, what does label N i |
| eval_000015 | visual_label_qa | True | True | 1 | In the instruments and controls diagram, what does label O i |
| eval_000018 | specification_qa | True | True | 1 | What is the Length with Pre-Sweep for S/N 013000 and later? |
| eval_000019 | specification_qa | True | True | 1 | What is the Length with Pre-Sweep for S/N 000000-012999? |
| eval_000020 | specification_qa | True | True | 1 | What is the width less squeegee? |
| eval_000021 | specification_qa | True | True | 1 | What is the width with squeegee? |
| eval_000022 | specification_qa | True | True | 1 | What is the width with side brush? |
| eval_000024 | specification_qa | True | True | 1 | What is the height to top of steering wheel? |
| eval_000026 | table_lookup_qa | True | True | 1 | What does circuit breaker CB1 protect? |
| eval_000028 | table_lookup_qa | True | True | 1 | What does circuit breaker CB3A protect? |
| eval_000029 | table_lookup_qa | True | True | 1 | What does circuit breaker CB3B protect? |
| eval_000030 | table_lookup_qa | True | True | 1 | What does circuit breaker CB4 protect? |
| eval_000031 | table_lookup_qa | True | True | 1 | What does circuit breaker CB5 protect? |
| eval_000033 | table_lookup_qa | True | True | 1 | What does circuit breaker CB7B protect? |
| eval_000034 | safety_qa | True | False | 0 | How does the manual define WARNING? |
| eval_000035 | safety_qa | True | True | 0 | How does the manual define CAUTION? |
| eval_000036 | safety_qa | True | True | 0 | How does the manual define FOR SAFETY? |
| eval_000038 | safety_qa | True | True | 0 | What warning does the manual give about flammable materials  |
| eval_000040 | maintenance_qa | True | True | 1 | What daily maintenance is specified for the side and rear sq |
| eval_000041 | maintenance_qa | True | True | 1 | How often should the steering chain be checked and lubricate |
| eval_000042 | maintenance_qa | True | True | 1 | How often should the drive wheel oil be changed? |
| eval_000044 | maintenance_qa | True | True | 1 | What maintenance is required for battery connections after e |
| eval_000045 | maintenance_qa | True | True | 1 | What does the opportunity charger do at the designated weekl |
| eval_000047 | maintenance_qa | True | True | 0 | What carbon brush inspection intervals are specified for the |
| eval_000048 | procedure_qa | True | True | 1 | In the Pro-Panel Supervisor Controls procedure, what is step |
| eval_000049 | procedure_qa | True | True | 1 | In the Pro-Panel Supervisor Controls procedure, what is step |
| eval_000050 | procedure_qa | True | True | 1 | In the Pro-Panel Supervisor Controls procedure, what is step |
| eval_000051 | procedure_qa | True | True | 1 | In the Pro-Panel Supervisor Controls procedure, what is step |
| eval_000054 | procedure_qa | True | False | 0 | In the Entering The Supervisor Mode procedure, what is step  |
| eval_000055 | procedure_qa | True | True | 1 | In the Entering The Supervisor Mode procedure, what is step  |
| eval_000056 | procedure_qa | True | False | 1 | In the Adding/Editing Profiles procedure, what is step 1? |
| eval_000058 | service_mode_qa | True | True | 1 | In Self-Test Mode - Pro-Panel, what is step 2? |
| eval_000059 | service_mode_qa | True | True | 1 | In Self-Test Mode - Pro-Panel, what is step 3? |
| eval_000060 | service_mode_qa | True | True | 1 | In Self-Test Mode - Pro-Panel, what is step 4? |
| eval_000061 | service_mode_qa | True | True | 1 | In Self-Test Mode - Pro-Panel, what is step 5? |
| eval_000063 | component_testing_qa | True | True | 1 | In Testing The Recovery Tank Level Sensor, what is test step |
| eval_000064 | component_testing_qa | True | True | 0 | In Testing The Recovery Tank Level Sensor, what is test step |
| eval_000065 | component_testing_qa | True | True | 0 | In See INPUT DISPLAY MODE, what is test step 3? |
| eval_000066 | component_testing_qa | True | True | 0 | In Testing The Solution Tank Level Sensor, what is test step |
| eval_000069 | fault_code_qa | True | True | 1 | What does fault code 0xFF11 indicate? |
| eval_000070 | fault_code_qa | True | True | 1 | What does fault code 0xFF12 indicate? |
| eval_000071 | fault_code_qa | True | True | 1 | What does fault code 0xFF20 indicate? |
| eval_000072 | fault_code_qa | True | True | 1 | What does fault code 0xFF21 indicate? |
| eval_000074 | fault_code_qa | True | True | 1 | What does fault code 0xFF23 indicate? |
| eval_000075 | fault_code_qa | True | True | 1 | What does fault code 0xFF26 indicate? |
| eval_000076 | multi_hop_qa | True | True | 1 | When is the ec-H2O module flush procedure required, and how  |
| eval_000077 | multi_hop_qa | True | True | 1 | When should the ec-H2O system be primed, and how long should |
| eval_000078 | multi_hop_qa | True | False | 0 | For fault code 0x0701, what condition does it indicate and w |
| eval_000080 | unanswerable_qa | False | False | 1 | What is the Wi-Fi password for the service diagnostics tool? |
| eval_000081 | unanswerable_qa | False | False | 1 | What is the Bluetooth pairing code for the T17 machine? |
| eval_000083 | unanswerable_qa | False | False | 1 | Which smartphone app is required to calibrate the T17 touch  |
| eval_000084 | unanswerable_qa | False | False | 1 | What is the administrator email address for Tennant IRIS acc |

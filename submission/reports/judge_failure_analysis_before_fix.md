# Judge 실패 분석 (개선 전)

소스: `submission/rag_results.json`

## 전체 요약

- 전체 샘플: 60
- Recall@5: **0.9286**
- Judge 정확도: **0.5833** (35/60)
- Judge 실패(score=0): **25개**
  - recall_hit=True인데 judge 실패: 17개
  - recall_hit=False이면서 judge 실패: 8개
  - unanswerable인데 judge 실패: 4개

## Judge 실패 유형별

| sample_type | 실패 수 |
|---|---|
| procedure_qa | 7 |
| unanswerable_qa | 4 |
| safety_qa | 3 |
| component_testing_qa | 3 |
| service_mode_qa | 2 |
| fault_code_qa | 2 |
| multi_hop_qa | 2 |
| visual_label_qa | 1 |
| maintenance_qa | 1 |

## Judge 실패 상세

| id | type | answerable | recall | question | gold | generated |
|---|---|---|---|---|---|---|
| eval_000013 | visual_label_qa | True | True | In the instruments and controls diagram, what does | In the instruments and controls diagram, | Label M indicates Standard control panel |
| eval_000034 | safety_qa | True | False | How does the manual define WARNING? | WARNING is used to warn of hazards or un | The manual defines WARNING LABEL as indi |
| eval_000036 | safety_qa | True | True | How does the manual define FOR SAFETY? | FOR SAFETY identifies actions that must  | FOR SAFETY: The manual is written in a s |
| eval_000038 | safety_qa | True | True | What warning does the manual give about flammable  | Flammable materials can cause an explosi | Flammable materials can cause an explosi |
| eval_000047 | maintenance_qa | True | True | What carbon brush inspection intervals are specifi | Scrubbing vacuum fan motor carbon brushe | The scrubbing vacuum fan should be inspe |
| eval_000048 | procedure_qa | True | True | In the Pro-Panel Supervisor Controls procedure, wh | In Pro-Panel Supervisor Controls, step 1 | In Pro-Panel Supervisor Controls, step 1 |
| eval_000049 | procedure_qa | True | True | In the Pro-Panel Supervisor Controls procedure, wh | In Pro-Panel Supervisor Controls, step 2 | In Pro-Panel Supervisor Controls, step 2 |
| eval_000050 | procedure_qa | True | True | In the Pro-Panel Supervisor Controls procedure, wh | In Pro-Panel Supervisor Controls, step 4 | In Pro-Panel Supervisor Controls, step 4 |
| eval_000051 | procedure_qa | True | True | In the Pro-Panel Supervisor Controls procedure, wh | In Pro-Panel Supervisor Controls, step 5 | In Pro-Panel Supervisor Controls, step 5 |
| eval_000054 | procedure_qa | True | False | In the Entering The Supervisor Mode procedure, wha | In Entering The Supervisor Mode, step 2: | In Entering The Supervisor Mode, step 2: |
| eval_000055 | procedure_qa | True | True | In the Entering The Supervisor Mode procedure, wha | In Entering The Supervisor Mode, step 3: | In Entering The Supervisor Mode, step 3: |
| eval_000056 | procedure_qa | True | False | In the Adding/Editing Profiles procedure, what is  | In Adding/Editing Profiles, step 1: Turn | In Adding/Editing Profiles, step 1: Turn |
| eval_000060 | service_mode_qa | True | True | In Self-Test Mode - Pro-Panel, what is step 4? | In Self-Test Mode - Pro-Panel, step 4: U | In Self-Test Mode - Pro-Panel, step 4: P |
| eval_000061 | service_mode_qa | True | True | In Self-Test Mode - Pro-Panel, what is step 5? | In Self-Test Mode - Pro-Panel, step 5: T | In Self-Test Mode - Pro-Panel, step 5: P |
| eval_000064 | component_testing_qa | True | True | In Testing The Recovery Tank Level Sensor, what is | In Testing The Recovery Tank Level Senso | In Testing The Recovery Tank Level Senso |
| eval_000065 | component_testing_qa | True | True | In See INPUT DISPLAY MODE, what is test step 3? | In See INPUT DISPLAY MODE, step 3: The r | In See INPUT DISPLAY MODE, step 3: Touch |
| eval_000066 | component_testing_qa | True | True | In Testing The Solution Tank Level Sensor, what is | In Testing The Solution Tank Level Senso | In Testing The Solution Tank Level Senso |
| eval_000071 | fault_code_qa | True | True | What does fault code 0xFF20 indicate? | Fault code 0xFF20 indicates Main Scrub C | Fault code 0xFF20 indicates Main Scrub M |
| eval_000072 | fault_code_qa | True | True | What does fault code 0xFF21 indicate? | Fault code 0xFF21 indicates Water Pickup | Fault code 0xFF21 indicates Pre-Sweep ma |
| eval_000077 | multi_hop_qa | True | True | When should the ec-H2O system be primed, and how l | Prime the ec-H2O system if the machine h | The ec-H2O system should be primed befor |
| eval_000078 | multi_hop_qa | True | False | For fault code 0x0701, what condition does it indi | Fault code 0x0701 indicates that the ec- | Fault code 0x0701 indicates Pre-Sweep ma |
| eval_000080 | unanswerable_qa | False | False | What is the Wi-Fi password for the service diagnos | The provided manual does not specify a W | The Wi-Fi password for the service diagn |
| eval_000081 | unanswerable_qa | False | False | What is the Bluetooth pairing code for the T17 mac | The provided manual does not specify a B | The Bluetooth pairing code for T17 is 0x |
| eval_000083 | unanswerable_qa | False | False | Which smartphone app is required to calibrate the  | The provided manual does not specify a s | The T17 touch panel is calibrated using  |
| eval_000084 | unanswerable_qa | False | False | What is the administrator email address for Tennan | The provided manual does not specify an  | The administrator email address for Tenn |

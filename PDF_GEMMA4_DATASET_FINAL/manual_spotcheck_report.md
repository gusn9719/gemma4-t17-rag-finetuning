# Repaired Dataset 80-Sample Audit

## Overall conclusion

PASS. The previously identified HIGH issues were repaired, and the final 40 train + 40 eval spotcheck did not find CRITICAL or HIGH failures.

## Count summary

- train_count: 360
- eval_count: 84
- retrieval_corpus_count: 2703
- sample_type_count: 12
- image_count: 1186
- actual_image_file_count_recursive: 801
- page_render_count: 385
- source_unit_count: 2703

## Automatic validation summary

- validation_passed: true
- QA pair overlap: 0
- source_unit_ids overlap: 0
- image_id overlap: 0
- image path issue count: 0
- OCR/control noise count: 0
- bad template question count: 0
- weird section count: 0

## Train 40 checked samples

- train_000001 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000002 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000003 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000004 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000005 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000006 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000007 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000008 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000009 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000010 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000176 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000177 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000178 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000179 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000180 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000181 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000182 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000183 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000184 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000185 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000351 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000352 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000353 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000354 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000355 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000356 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000357 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000358 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000359 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000360 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000293 | fault_code_qa | image=False | PASS | No issue found after repair.
- train_000215 | service_mode_qa | image=False | PASS | No issue found after repair.
- train_000164 | procedure_qa | image=False | PASS | No issue found after repair.
- train_000081 | specification_qa | image=False | PASS | No issue found after repair.
- train_000029 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000077 | specification_qa | image=False | PASS | No issue found after repair.
- train_000317 | fault_code_qa | image=False | PASS | No issue found after repair.
- train_000046 | visual_label_qa | image=True | PASS | No issue found after repair.
- train_000270 | component_testing_qa | image=False | PASS | No issue found after repair.
- train_000191 | procedure_qa | image=False | PASS | No issue found after repair.

## Eval 40 checked samples

- eval_000001 | visual_label_qa | eval_type=answerable | image=True | PASS | No issue found after repair.
- eval_000002 | visual_label_qa | eval_type=answerable | image=True | PASS | No issue found after repair.
- eval_000003 | visual_label_qa | eval_type=answerable | image=True | PASS | No issue found after repair.
- eval_000004 | visual_label_qa | eval_type=answerable | image=True | PASS | No issue found after repair.
- eval_000005 | visual_label_qa | eval_type=answerable | image=True | PASS | No issue found after repair.
- eval_000006 | visual_label_qa | eval_type=answerable | image=True | PASS | No issue found after repair.
- eval_000007 | visual_label_qa | eval_type=answerable | image=True | PASS | No issue found after repair.
- eval_000008 | visual_label_qa | eval_type=answerable | image=True | PASS | No issue found after repair.
- eval_000009 | visual_label_qa | eval_type=answerable | image=True | PASS | No issue found after repair.
- eval_000010 | visual_label_qa | eval_type=answerable | image=True | PASS | No issue found after repair.
- eval_000038 | safety_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000039 | safety_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000040 | maintenance_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000041 | maintenance_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000042 | maintenance_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000043 | maintenance_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000044 | maintenance_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000045 | maintenance_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000046 | maintenance_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000047 | maintenance_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000075 | fault_code_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000076 | multi_hop_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000077 | multi_hop_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000078 | multi_hop_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000079 | multi_hop_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000080 | unanswerable_qa | eval_type=unanswerable | image=False | PASS | No issue found after repair.
- eval_000081 | unanswerable_qa | eval_type=unanswerable | image=False | PASS | No issue found after repair.
- eval_000082 | unanswerable_qa | eval_type=unanswerable | image=False | PASS | No issue found after repair.
- eval_000083 | unanswerable_qa | eval_type=unanswerable | image=False | PASS | No issue found after repair.
- eval_000084 | unanswerable_qa | eval_type=unanswerable | image=False | PASS | No issue found after repair.
- eval_000069 | fault_code_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000071 | fault_code_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000033 | table_lookup_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000036 | safety_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000034 | safety_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000022 | specification_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000021 | specification_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000073 | fault_code_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000024 | specification_qa | eval_type=answerable | image=False | PASS | No issue found after repair.
- eval_000027 | table_lookup_qa | eval_type=answerable | image=False | PASS | No issue found after repair.

## Fixed issue summary

- Fixed wrong Opportunity Charging samples that were mislabeled as Weekly Equalization Charge.
- Fixed truncated/meaningless section names such as Xxxx.X V, 0 Bars - Empty, and Fault_Motor* headings.
- Completed and rewrote incomplete fault-code QA entries, including 0x0173.
- Rewrote broad maintenance-template questions into concrete questions.
- Removed residual OCR/table text such as Lead Acid: Lithium-Ion:, VDC WIRE POS, and Standard Panel Pro-Panel from affected answers.
- Added 5 unanswerable eval samples with null/empty grounding fields to test refusal behavior.

## Final judgment

The repaired dataset is suitable as the final submission candidate.

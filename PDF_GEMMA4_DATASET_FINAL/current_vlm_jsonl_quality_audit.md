# Current VLM JSONL Quality Audit

- Generated: 2026-06-23T16:56:21
- Scope: train_dataset_vlm.jsonl and eval_dataset_vlm.jsonl
- Method: structural checks plus manual-style preview of 28 stratified samples across sample types.

## Counts

- train_dataset_vlm.jsonl: 405 rows
- eval_dataset_vlm.jsonl: 87 rows
- image file missing references: 0

## Issue Counts

| Dataset | Issue | Count | Example IDs |
|---|---:|---:|---|
| train | page_render_attached_to_text_qa | 351 | train_000001, train_000002, train_000003, train_000004, train_000005, train_000006, train_000007, train_000008, train_000009, train_000010 |
| train | too_long_or_noisy_question | 51 | train_000020, train_000025, train_000035, train_000040, train_000045, train_000060, train_000065, train_000070, train_000080, train_000085 |
| train | ocr_or_encoding_artifact | 32 | train_000032, train_000033, train_000034, train_000035, train_000037, train_000038, train_000040, train_000041, train_000043, train_000044 |
| train | generic_template_question | 232 | train_000036, train_000037, train_000038, train_000039, train_000040, train_000041, train_000042, train_000043, train_000044, train_000045 |
| eval | page_render_attached_to_text_qa | 69 | eval_000001, eval_000002, eval_000003, eval_000004, eval_000005, eval_000006, eval_000007, eval_000008, eval_000009, eval_000010 |
| eval | generic_template_question | 37 | eval_000006, eval_000007, eval_000008, eval_000009, eval_000010, eval_000011, eval_000012, eval_000013, eval_000014, eval_000015 |
| eval | ocr_or_encoding_artifact | 4 | eval_000006, eval_000067, eval_000069, eval_000081 |

## Judgment

- The files are structurally usable JSONL files and image paths resolve.
- They are not clean enough to treat as final high-quality VLM/SFT training data.
- Main problems: many page-render screenshots are attached to text-only QA, many generated questions are generic/noisy, and OCR/encoding artifacts appear in multiple samples.

## 28 Sample Preview

### 01. train train_000026
- sample_type: safety_qa
- knowledge_unit: safety
- printed_page_range: [10, 10]
- images: 1
- Q: What safety instruction does the manual give about Do not operate or store battery in hazardous environment (electrically?
- A: - Do not operate or store battery in hazardous environment (electrically charged, humidity, extreme temperatures and magnetic fi elds).

### 02. train train_000075
- sample_type: context_grounded_qa
- knowledge_unit: maintenance
- printed_page_range: [97, 97]
- images: 1
- Q: Context: ONLY) Check the scrub head skirts for damage and wear after every 50 hours of operation. Question: What maintenance information does the manual provide for ONLY) Check the scrub head skirts for damage and wear?
- A: ONLY) Check the scrub head skirts for damage and wear after every 50 hours of operation.

### 03. train train_000036
- sample_type: specification_qa
- knowledge_unit: specifications
- printed_page_range: [54, 54]
- images: 1
- Q: What specification information is listed for 3 - 23.7 Nm M10 16 - 21 Nm?
- A: 18.3 - 23.7 Nm M10 16 - 21 Nm 37 - 48 Nm 52 - 67 Nm 63 - 81 Nm M12 28 - 36 Nm 64 - 83 Nm 90 - 117 Nm 108 - 140 Nm M14 45 - 58 Nm 102 - 132 Nm 142 - 185 Nm 169 - 220 Nm M16 68 - 88 Nm 154 - 200 Nm 219 - 285 Nm 262 - 340 Nm M20 132 - 171 Nm 300 - 390 Nm 424 - 550 Nm 508 - 660 Nm M22 177 - 230 Nm 409 - 530 Nm 574 - 745 Nm 686 - 890 Nm M24 227 - 295 Nm 520 - 675 Nm

### 04. train train_000078
- sample_type: maintenance_qa
- knowledge_unit: maintenance
- printed_page_range: [60, 60]
- images: 1
- Q: What maintenance information does the manual provide for check cover seal - Solution tank Check cover seal -?
- A: check cover seal - Solution tank Check cover seal - ES machines only: Recovery tank Clean tank and level sensor - ES machines only: Solution tank Clean tank and level sensor - Vacuum fan inlet fi lter, screen, and debris tray Clean - Cylindrical brushes only: Debris trough Clean - Sweeping or scrubbing side brush (Option) Check for damage, wear, debris - 1 (2)

### 05. train train_000121
- sample_type: procedure_qa
- knowledge_unit: service_procedures
- printed_page_range: [360, 360]
- images: 1
- Q: In the service procedure, what does the manual state about FRONT *Propel cable assembly (inside nylon sleeve) *Propel Controller 36?
- A: FRONT *Propel cable assembly (inside nylon sleeve) *Propel Controller 36 VDC,100-Amp contactor (M3) Steering support channel *NOTE: Be sure all connectors on propel cable assembly are connected to corresponding locations on Propel Controller. Refer to labels on propel cable assembly and markings on Propel Controller. B- B+

### 06. train train_000189
- sample_type: fault_code_qa
- knowledge_unit: fault_codes
- printed_page_range: [136, 136]
- images: 1
- Q: What does fault code 0x0174 indicate and what corrective action is listed?
- A: 2. Check Pre-Sweep Module. 0x0174 (Pre- Sweep) FAULT_MOTOR8_ FAULT_1 0x0175 (Pre- Sweep) FAULT_MOTOR8_ FAULT_2 0x0176 (Pre- Sweep) FAULT_MOTOR8_ SHORT

### 07. train train_000227
- sample_type: service_mode_qa
- knowledge_unit: service_modes
- printed_page_range: [151, 151]
- images: 1
- Q: What service-mode instruction does the manual give for S11:Horn J4-16 Short S46:M PreSweepBr J7-3,4 Open4 S12:Alarm J4-15?
- A: S11:Horn J4-16 Short S46:M PreSweepBr J7-3,4 Open4 S12:Alarm J4-15 Open S47:M PreSweepBr J7-3,4 Short S13:Alarm J4-15 Short S48:R PreSweepBr J6-13,14 Open S14:Vac Fan 1 J7-1,2 Open S49:R PreSweepBr J6-13,14 Sh S15:Vac Fan 1 J7-1,2 Short S50:PreSweep Vac J7-1,2 Open S16:Vac Fan 2 J7-3,4 Open S51:PreSweep Vac J7-1,2 Short S17:Vac Fan 2 J7-3,4 Short S52:PreSweep Act J6-17,18 Open

### 08. train train_000269
- sample_type: troubleshooting_qa
- knowledge_unit: system_troubleshooting
- printed_page_range: [200, 200]
- images: 1
- Q: In troubleshooting, what information is provided for 22/RED-TAN M3B CABLE M1A M3A +36V = Key on?
- A: 22/RED-TAN M3B CABLE M1A M3A +36V = Key on , Main precharge active <0.5VDC = Main precharge complete Main contactor turned on, Start Sweep System precharge. J1-13 17/PUR J1-6 J1-5 DRV2 DRV1 36 VDC 24/YEL 118/GRY Side Sweep/ Vac Module INPUT_2 J4-15 118/GRY

### 09. train train_000343
- sample_type: component_testing_qa
- knowledge_unit: component_testing
- printed_page_range: [293, 293]
- images: 1
- Q: What component-testing information is provided for Reconnect vacuum fan(s) to wire harness?
- A: 5. Reconnect vacuum fan(s) to wire harness. See MANUAL MODE. Activate the vacuum fan in Manual Mode. The amperage displayed should be approximately 14-20 Amps (average 16 Amps) VFM004 M04: Vac Fan 00% XX.XA M04:Vac Fan

### 10. train train_000381
- sample_type: image_label_qa
- knowledge_unit: controls_and_symbols
- printed_page_range: [17, 17]
- images: 1
- Q: In the Instruments and controls diagram, what does label J indicate?
- A: Label J indicates Operating lights/hazard lights switch (option).

### 11. train train_000383
- sample_type: symbol_qa
- knowledge_unit: controls_and_symbols
- printed_page_range: [15, 15]
- images: 1
- Q: What control or symbol information is listed for R. Main brush door S. Right shroud T. ec-H20?
- A: R. Main brush door S. Right shroud T. ec-H20 System Module compartment (Option) - located behind right shroud U. Overhead guard (Option) V. Backup alarm/fl ashing light (Option) W. Pre-Sweep (Option) X. High pressure washer (Option) Y. Live wand dry vacuum (Option)

### 12. train train_000403
- sample_type: schematic_symbol_qa
- knowledge_unit: schematics
- printed_page_range: [34, 34]
- images: 1
- Q: What schematic information is listed for ELECTRICAL SCHEMATIC (012000-011999) - Page 3 356516 ï 1074089?
- A: ELECTRICAL SCHEMATIC (012000-011999) - Page 3 356516 ï 1074089

### 13. train train_000017
- sample_type: safety_qa
- knowledge_unit: safety
- printed_page_range: [9, 9]
- images: 1
- Q: What safety instruction does the manual give about Do not use incompatible battery chargers as this may damage?
- A: - Do not use incompatible battery chargers as this may damage battery packs and potentially cause a fi re.

### 14. train train_000016
- sample_type: safety_qa
- knowledge_unit: safety
- printed_page_range: [9, 9]
- images: 1
- Q: What safety instruction does the manual give about Do not push or tow the machine without an operator?
- A: - Do not push or tow the machine without an operator in the seat controlling the machine.

### 15. train train_000052
- sample_type: specification_qa
- knowledge_unit: specifications
- printed_page_range: [58, 58]
- images: 1
- Q: What specification information is listed for  PP LQ PP LQ 61 PP  LQ 5HDU?
- A:  PP LQ PP LQ 61 PP  LQ 5HDU 6TXHHJHH PP  LQ  PP LQ 

### 16. train train_000119
- sample_type: procedure_qa
- knowledge_unit: service_procedures
- printed_page_range: [346, 346]
- images: 1
- Q: In the service procedure, what does the manual state about Connect power steering wire harness YEL- 1 wire and YEL-?
- A: 5. Connect power steering wire harness YEL- 1 wire and YEL- 2 wire located near the power steering controller to the snap switch (Switch, Snap, 25A SPDT - part number 1008142). YEL- 2 wire (COMMON) YEL- 1 wire

### 17. train train_000129
- sample_type: procedure_qa
- knowledge_unit: maintenance
- printed_page_range: [66, 66]
- images: 1
- Q: What maintenance information does the manual provide for Disconnect the battery side cable connector from the machine by?
- A: 5. Disconnect the battery side cable connector from the machine by pulling down on the connector or the battery quick-disconnect lever (option). Do not pull on the cables.

### 18. train train_000272
- sample_type: troubleshooting_qa
- knowledge_unit: system_troubleshooting
- printed_page_range: [206, 206]
- images: 1
- Q: In troubleshooting, what information is provided for Battery Positive + Battery Negative - Combo Module (Water Pickup)?
- A: Battery Positive + Battery Negative - Combo Module (Water Pickup) Switched B+ From M1B Battery (-) MTR J6-17 SQGE ACT 2 J5-1(B+) J5-2 (B-) CAN (-) J3-2 CAN (+) J3-1 J6-18 SQGE ACT 1 Squeegee Actuator CB1 60A 40/TAN

### 19. eval eval_000005
- sample_type: safety_qa
- knowledge_unit: safety
- printed_page_range: [10, 10]
- images: 1
- Q: What safety instruction does the manual give about Battery installation requires a specifi c service kit which includes?
- A: - Battery installation requires a specifi c service kit which includes a hoisting strap and proper lifting instructions Contact Tennant Service.\

### 20. eval eval_000006
- sample_type: specification_qa
- knowledge_unit: specifications
- printed_page_range: [55, 55]
- images: 1
- Q: What specification information is listed for Item Dimension/capacity Length (S/N 013000ï ) 2245 mm (88?
- A: Item Dimension/capacity Length (S/N 013000ï ) 2245 mm (88.4 in) Length (S/N 000000ï012999) 2230 mm (87.9 in) Length (with PreïSweep) (S/N 013000ï ) 2880 mm (113.4 in) Length (with PreïSweep) (S/N 000000ï012999) 2870 mm (113 in) Width (less squeegee) 1168 mm (46 in) Width (with squeegee) 1245 mm (49 in) Width (with side brush) 1346 mm (53 in) Wheel base 1163 mm (45.8 in)

### 21. eval eval_000012
- sample_type: maintenance_qa
- knowledge_unit: maintenance
- printed_page_range: [98, 98]
- images: 1
- Q: What maintenance information does the manual provide for FOR SAFETY?
- A: FOR SAFETY: Before leaving or servicing machine, stop on level surface, turn off machine, set parking brake, and remove key. The brush drive belts are located on the cylindrical brush scrub head. Check the belts for damage and wear after every 200 hours of operation.

### 22. eval eval_000074
- sample_type: procedure_qa
- knowledge_unit: maintenance
- printed_page_range: [94, 94]
- images: 1
- Q: What maintenance information does the manual provide for Loosen the side brush squeegee assembly handle and remove the?
- A: 1. Loosen the side brush squeegee assembly handle and remove the squeegee assembly from the machine.

### 23. eval eval_000029
- sample_type: fault_code_qa
- knowledge_unit: fault_codes
- printed_page_range: [134, 134]
- images: 1
- Q: What does fault code 0x0121 indicate and what corrective action is listed?
- A: 1. Replace side scrub brush motor. 0x0121 S Scrub Opn Side Scrub Motor Open Warning

### 24. eval eval_000039
- sample_type: service_mode_qa
- knowledge_unit: service_modes
- printed_page_range: [153, 153]
- images: 1
- Q: What service-mode instruction does the manual give for S7:Main Act J4-9,10 Short S42:RSideSwepAct J6-14,16 Open S8:Main Sol?
- A: S7:Main Act J4-9,10 Short S42:RSideSwepAct J6-14,16 Open S8:Main Sol Vlv J4-17 Open S43:RSideSwepAct J6-14,16 Short S9:Main Sol Vlv J4-17 Short S44:L PreSweepBr J6-15,16 Open S10:Horn J4-16 Open S45:L PreSweepBr J6-15,16 Short S11:Horn J4-16 Short S46:M PreSweepBr J7-3,4 Open4 S12:Alarm J4-15 Open S47:M PreSweepBr J7-3,4 Short S13:Alarm J4-15 Short S48:R PreSweepBr J6-13,14 Open

### 25. eval eval_000047
- sample_type: troubleshooting_qa
- knowledge_unit: system_troubleshooting
- printed_page_range: [201, 201]
- images: 1
- Q: In troubleshooting, what information is provided for Is the total battery voltage greater than 30 VDC? Proceed?
- A: - Is the total battery voltage greater than 30 VDC? Proceed to STEP 2 Recharge batteries and test power-up circuit operation

### 26. eval eval_000052
- sample_type: component_testing_qa
- knowledge_unit: component_testing
- printed_page_range: [287, 287]
- images: 1
- Q: What component-testing information is provided for “Tug test” each cable (motor end) to determine if a?
- A: 9. “Tug test” each cable (motor end) to determine if a cable is broken inside the insulation. Do not exceed 10 lbs (45 N) of force as cable damage may occur. Replace broken cables. PMT011 10 lbs (5 kg)

### 27. eval eval_000060
- sample_type: image_label_qa
- knowledge_unit: controls_and_symbols
- printed_page_range: [19, 19]
- images: 1
- Q: In the Standard touch panel diagram, what does label A indicate?
- A: Label A indicates Horn.

### 28. eval eval_000067
- sample_type: symbol_qa
- knowledge_unit: controls_and_symbols
- printed_page_range: [24, 24]
- images: 1
- Q: What control or symbol information is listed for ProïPanel Symbols Zone setting 1 Help Zone setting 2 Alert?
- A: ProïPanel Symbols Zone setting 1 Help Zone setting 2 Alert / Fault Zone setting 3 Enter Zone setting 4 Checklist item unconfirmed Hour meter Checklist item confirmed Login Logout Select Supervisor settings Rotate machine view Supervisor menu Camera settings Startïup video Control help Video help About Video button Backspace Video list button Rearview camera Home (main operating screen)

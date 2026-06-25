# 실패 샘플 답변 비교 (개선 후)

이전 결과: `submission/rag_results_recall09286_judge05833.json`

새 결과 (no-judge): `submission/rag_results_nojudge_after_fix.json`

| 항목 | 이전 | 새 |
|---|---|---|
| Recall@5 | 0.9286 | 0.9286 |
| Judge 실패 샘플 | 25 | (재judge 필요) |
| 답변 변경 수 | - | 21 |

## 샘플별 비교

### eval_000013 — visual_label_qa (same)

**Question**: In the instruments and controls diagram, what does label M indicate?

**Gold**: In the instruments and controls diagram, label M indicates Emergency shut-off button Standard Control Panel (S/N 013000- ).

**OLD**: Label M indicates Standard control panel/Pro-Panel.

**NEW**: Label M indicates Standard control panel/Pro-Panel.

recall: True | answerable: True

---

### eval_000034 — safety_qa (**CHANGED**)

**Question**: How does the manual define WARNING?

**Gold**: WARNING is used to warn of hazards or unsafe practices that could result in severe personal injury or death.

**OLD**: The manual defines WARNING LABEL as indicating a potential hazard.

**NEW**: WARNING LABEL ï Flammable materials or reactive metals can cause explosion or fire. Do not pick up. Located on electrical panel. Located on electrical panel. WARNING LABEL ï Flammable materials can cause explosion or fire. Do not use flammable

recall: False | answerable: True

---

### eval_000036 — safety_qa (**CHANGED**)

**Question**: How does the manual define FOR SAFETY?

**Gold**: FOR SAFETY identifies actions that must be followed for safe operation of equipment.

**OLD**: FOR SAFETY: The manual is written in a standard format. Each section is preceded by a safety warning.

**NEW**: For Safety: wear hearing protection. For Safety: wear protective gloves. For Safety: wear eye protection. For Safety: wear protective dust mask.

recall: True | answerable: True

---

### eval_000038 — safety_qa (same)

**Question**: What warning does the manual give about flammable materials in tanks?

**Gold**: Flammable materials can cause an explosion or fire; do not use flammable materials in the tank(s).

**OLD**: Flammable materials can cause an explosion or fire.

**NEW**: Flammable materials can cause an explosion or fire.

recall: True | answerable: True

---

### eval_000047 — maintenance_qa (**CHANGED**)

**Question**: What carbon brush inspection intervals are specified for the scrubbing vacuum fan and side brush motors?

**Gold**: Scrubbing vacuum fan motor carbon brushes should be inspected after every 500 hours. Scrubbing side brush motor carbon brushes should be inspected after the first 1000 hours and every 100 hours after the initial check.

**OLD**: The scrubbing vacuum fan should be inspected for carbon brush wear after every 500 hours of operation. The scrubbing side brush motor should be inspected for carbon brush wear after every 100 hours of operation.

**NEW**: The scrubbing vacuum fan should have its carbon brushes inspected after every 500 hours of operation. The scrubbing side brush motor brushes should be inspected after the first 100 hours of operation and every 100 hours thereafter.

recall: True | answerable: True

---

### eval_000048 — procedure_qa (**CHANGED**)

**Question**: In the Pro-Panel Supervisor Controls procedure, what is step 1?

**Gold**: In Pro-Panel Supervisor Controls, step 1: Turn on the machine. The main operating screen will appear in the display.

**OLD**: In Pro-Panel Supervisor Controls, step 1: Turn on the machine, login to the main operation screen, and press the setting button to access the supervisor settings screen.

**NEW**: Pro-Panel Supervisor Controls: step 1: Turn on the machine. The main operating screen will appear in the display.

recall: True | answerable: True

---

### eval_000049 — procedure_qa (**CHANGED**)

**Question**: In the Pro-Panel Supervisor Controls procedure, what is step 2?

**Gold**: In Pro-Panel Supervisor Controls, step 2: Press the help button to access the help screen.

**OLD**: In Pro-Panel Supervisor Controls, step 2: Press the settings button to access the supervisor settings screen.

**NEW**: Pro-Panel Supervisor Controls: step 2: Press the help button to access the help screen.

recall: True | answerable: True

---

### eval_000050 — procedure_qa (**CHANGED**)

**Question**: In the Pro-Panel Supervisor Controls procedure, what is step 4?

**Gold**: In Pro-Panel Supervisor Controls, step 4: Use the keypad to enter the factory assigned supervisor login number 1234 into the display above the keypad. Press the enter button when finished entering the supervisor login number. Press the backspace button if necessary to delete and reenter a number.

**OLD**: In Pro-Panel Supervisor Controls, step 4: Press the home button to return to the main operating screen.

**NEW**: Pro-Panel Supervisor Controls: step 4: Use the keypad to enter the factory assigned supervisor login number 1234 into the display above the keypad. Press the enter button when finished entering the supervisor login number. Press the backspace button if necessary to delete and reenter a number.

recall: True | answerable: True

---

### eval_000051 — procedure_qa (**CHANGED**)

**Question**: In the Pro-Panel Supervisor Controls procedure, what is step 5?

**Gold**: In Pro-Panel Supervisor Controls, step 5: The supervisor machine operation screen should appear in the display. Press the settings button to access the supervisor settings screen.

**OLD**: In Pro-Panel Supervisor Controls, step 5: Press the settings button to access the supervisor settings screen.

**NEW**: Pro-Panel Supervisor Controls: step 5: The supervisor machine operation screen should appear in the display. Press the settings button to access the supervisor settings screen.

recall: True | answerable: True

---

### eval_000054 — procedure_qa (**CHANGED**)

**Question**: In the Entering The Supervisor Mode procedure, what is step 2?

**Gold**: In Entering The Supervisor Mode, step 2: Use the keypad to enter the supervisor login number into the display above the keypad. Press the enter button when finished entering the supervisor login number. Press the backspace button if necessary to delete and reenter a number.

**OLD**: In Entering The Supervisor Mode, step 2: Press the Supervisor Mode button to access the Supervisor Mode screen.

**NEW**: Entering The Supervisor Mode.: step 2: Press the Checklist Setup button to access the Pre-Operation checklist setup screen.

recall: False | answerable: True

---

### eval_000055 — procedure_qa (**CHANGED**)

**Question**: In the Entering The Supervisor Mode procedure, what is step 3?

**Gold**: In Entering The Supervisor Mode, step 3: The supervisor machine operation screen should appear in the display. Press the settings button to access the supervisor settings screen.

**OLD**: In Entering The Supervisor Mode, step 3: Press the yes button to enter the Default User screen.

**NEW**: Entering The Supervisor Mode: step 3: The supervisor machine operation screen should appear in the display. Press the settings button to access the supervisor settings screen.

recall: True | answerable: True

---

### eval_000056 — procedure_qa (same)

**Question**: In the Adding/Editing Profiles procedure, what is step 1?

**Gold**: In Adding/Editing Profiles, step 1: Turn on the machine, log into the supervisor screen, and press the settings button to access the supervisor settings screen. See.

**OLD**: In Adding/Editing Profiles, step 1: Turn on the machine, login to the main operation screen, and press the setting button to access the supervisor settings screen.

**NEW**: In Adding/Editing Profiles, step 1: Turn on the machine, login to the main operation screen, and press the setting button to access the supervisor settings screen.

recall: False | answerable: True

---

### eval_000060 — service_mode_qa (**CHANGED**)

**Question**: In Self-Test Mode - Pro-Panel, what is step 4?

**Gold**: In Self-Test Mode - Pro-Panel, step 4: Use the keypad to enter the Service login number into the display above the keypad. Press the enter button when finished entering the supervisor login number.

**OLD**: In Self-Test Mode - Pro-Panel, step 4: Press the configuration mode button to scroll through a list of utilities until SELF TEST appears on the LCD.

**NEW**: Self-Test Mode - Pro-Panel: step 4: Use the keypad to enter the Service login number into the display above the keypad. Press the enter button when finished entering the supervisor login number.

recall: True | answerable: True

---

### eval_000061 — service_mode_qa (**CHANGED**)

**Question**: In Self-Test Mode - Pro-Panel, what is step 5?

**Gold**: In Self-Test Mode - Pro-Panel, step 5: Touch the settings button to access the service settings screen.

**OLD**: In Self-Test Mode - Pro-Panel, step 5: Press and release the brush pressure button to activate the self-test. SELF-TEST STARTING will appear on the LCD.

**NEW**: Self-Test Mode - Pro-Panel: step 5: Touch the settings button to access the service settings screen.

recall: True | answerable: True

---

### eval_000064 — component_testing_qa (same)

**Question**: In Testing The Recovery Tank Level Sensor, what is test step 2?

**Gold**: In Testing The Recovery Tank Level Sensor, step 2: Use an ohmmeter to test the resistance of the recovery tank level sensor. The tank level switch should test at 0-1Ω or closed.

**OLD**: In Testing The Recovery Tank Level Sensor, step 2: Use an ohmmeter to test the resistance of the recovery tank level sensor. The tank level switch should test as O. L. or open.

**NEW**: In Testing The Recovery Tank Level Sensor, step 2: Use an ohmmeter to test the resistance of the recovery tank level sensor. The tank level switch should test as O. L. or open.

recall: True | answerable: True

---

### eval_000065 — component_testing_qa (**CHANGED**)

**Question**: In See INPUT DISPLAY MODE, what is test step 3?

**Gold**: In See INPUT DISPLAY MODE, step 3: The recovery tank full and half-full sensor conditions are also viewable in Input Display Mode. See INPUT DISPLAY MODE. RLT003 I2: Recovery Tank Full Closed I2:Recovery Tank Full Closed.

**OLD**: In See INPUT DISPLAY MODE, step 3: Touch the Login button to go to the Login screen.

**NEW**: In Input Display Mode, step 3: Touch the Login button to go to the Login screen.

recall: True | answerable: True

---

### eval_000066 — component_testing_qa (**CHANGED**)

**Question**: In Testing The Solution Tank Level Sensor, what is test step 2?

**Gold**: In Testing The Solution Tank Level Sensor, step 2: Use a voltmeter to back probe solution tank level sensor connector terminals A and B. The voltmeter should display 10-12 volts.

**OLD**: In Testing The Solution Tank Level Sensor, step 2: Use a voltmeter to back probe the output voltage of the solution tank level sensor. The voltmeter should display 0-5 volts as the tank level changes from empty to full.

**NEW**: In Testing The Solution Tank Level Sensor, step 2: Use an ohmmeter to test the resistance of the level sensor. The resistance should be 0-1Ω.

recall: True | answerable: True

---

### eval_000071 — fault_code_qa (**CHANGED**)

**Question**: What does fault code 0xFF20 indicate?

**Gold**: Fault code 0xFF20 indicates Main Scrub CAN Communication Fault.

**OLD**: Fault code 0xFF20 indicates Main Scrub Motor FET Fault.

**NEW**: Fault code 0XFF20 indicates Main Scrub CAN Communication Fault.

recall: True | answerable: True

---

### eval_000072 — fault_code_qa (**CHANGED**)

**Question**: What does fault code 0xFF21 indicate?

**Gold**: Fault code 0xFF21 indicates Water Pickup CAN Communication Fault.

**OLD**: Fault code 0xFF21 indicates Pre-Sweep main brush motor open warning.

**NEW**: Fault code 0XFF21 indicates Water Pickup CAN Communication Fault.

recall: True | answerable: True

---

### eval_000077 — multi_hop_qa (**CHANGED**)

**Question**: When should the ec-H2O system be primed, and how long should water be allowed to drain during priming?

**Gold**: Prime the ec-H2O system if the machine has been stored for a long period with no water in the solution tank or ec-H2O system. During priming, allow the system to drain water into the container for 2 minutes.

**OLD**: The ec-H2O system should be primed before the machine is ready for operation. After priming, allow the system to drain for 2 minutes.

**NEW**: The ec-H2O system should be primed before the machine is ready for operation. During priming, allow the system to drain into the container for 2 minutes.

recall: True | answerable: True

---

### eval_000078 — multi_hop_qa (**CHANGED**)

**Question**: For fault code 0x0701, what condition does it indicate and what remedy does the table give?

**Gold**: Fault code 0x0701 indicates that the ec-H2O module needs a manually triggered flush, and the remedy is to press the switch on the ec-H2O module.

**OLD**: Fault code 0x0701 indicates Pre-Sweep main brush motor open warning. The remedy is to close the Pre-Sweep main brush motor open warning.

**NEW**: Fault code 0x0701 indicates Pre-Sweep main brush motor open fault. The remedy is to close the main brush motor open fault.

recall: False | answerable: True

---

### eval_000080 — unanswerable_qa (**CHANGED**)

**Question**: What is the Wi-Fi password for the service diagnostics tool?

**Gold**: The provided manual does not specify a Wi-Fi password for the service diagnostics tool.

**OLD**: The Wi-Fi password for the service diagnostics tool is 12345678.

**NEW**: The provided context does not contain enough information.

recall: False | answerable: False

---

### eval_000081 — unanswerable_qa (**CHANGED**)

**Question**: What is the Bluetooth pairing code for the T17 machine?

**Gold**: The provided manual does not specify a Bluetooth pairing code for the T17 machine.

**OLD**: The Bluetooth pairing code for T17 is 0x0123.

**NEW**: The provided context does not contain enough information.

recall: False | answerable: False

---

### eval_000083 — unanswerable_qa (**CHANGED**)

**Question**: Which smartphone app is required to calibrate the T17 touch panel?

**Gold**: The provided manual does not specify a smartphone app for calibrating the T17 touch panel.

**OLD**: The T17 touch panel is calibrated using the Supervisor Mode.

**NEW**: The provided context does not contain enough information.

recall: False | answerable: False

---

### eval_000084 — unanswerable_qa (**CHANGED**)

**Question**: What is the administrator email address for Tennant IRIS account recovery?

**Gold**: The provided manual does not specify an administrator email address for Tennant IRIS account recovery.

**OLD**: The administrator email address for Tennant IRIS account recovery is support@tennantco.com.

**NEW**: The provided context does not contain enough information.

recall: False | answerable: False

---


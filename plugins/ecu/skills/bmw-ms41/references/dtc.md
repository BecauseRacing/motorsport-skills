# BMW MS41: trouble codes and fault suppression

Contents (read only the section you need):

- What an MS41 fault code is
- Reading the fault memory over DS2
- Freeze frame values
- Codes with counter items
- Codes without counter items
- Codes not proven for MS41
- Debounce, confirmation and the MIL
- Switching a code off
- Flaws to look for
- What a log shows

## What an MS41 fault code is

All families. The DME stores one byte per fault, 1 to 255. It is a BMW code, not an SAE P code. [repo: jjshoots/e36cli/research/ds2-protocol.md] A generic scan tool on the OBD socket gets P codes, DIS/MoDiC gets the BMW codes. [train: 85, 89, 91]

The published code list mixes MS41, MS42 and MS43. Its electronic throttle, pedal sensor, DM-TL and SMG entries are not MS41. [repo: jjshoots/e36cli/research/ms41-data.md] This page uses a code for MS41 only when an MS41 source supports it.

## Reading the fault memory over DS2

Frames and layout as published for MS41. DME address 0x12, last byte is the XOR of the frame. [repo: jjshoots/e36cli/research/ms41-data.md] Port settings are in [logging.md](logging.md).

| Request | Frame | Answer |
| --- | --- | --- |
| Prepare | `12 05 04 00 13` | 5 data bytes, the last two (big-endian) are the operating hours counter x 0.1 h |
| Stored faults | `12 05 04 01 12` | count, then 10-byte records |
| Shadow memory | `12 05 14 01 02` | count, then 11-byte records |
| Clear (writes) | `12 04 05 13` | acknowledge |

[repo: jjshoots/e36cli/research/ms41-data.md] The prepare request may answer status `A1` (busy): send it again. An empty memory answers payload `00 00`.

Stored record:

| Byte | Content |
| --- | --- |
| 0 | BMW fault code |
| 1 | status byte |
| 2 | frequency |
| 3 | logistics counter |
| 4 to 7 | four raw freeze frame values |
| 8, 9 | hour stamp, big-endian. Age in hours = (current counter - stamp) x 0.1 |

[repo: jjshoots/e36cli/research/ms41-data.md] The meanings of the status bits are not given here: the one published table appears to come from vendor diagnostic texts.

The shadow record has the same bytes 0 to 7. The sources describe its tail only partly.

The DME also has a block of three bytes of switch states (0x0B 0x04). The only bit tables come from a vendor diagnostic file and a disassembly, so they are not given here.

Checked on one car (ID59, 1429373). The answer to `12 05 04 01` holds count 3 and three 10-byte records: code 217 status 0x78 seen 1 time, code 25 status 0x74 seen 13 times, code 52 status 0x64 seen 41 times. The counter read 0x43F2, so the faults were about 25 h old. [log: car-dtc.jsonl] The byte after the last record is the frame's XOR checksum, recomputed by us. The e36cli note calls it a pad byte. [log: car-dtc.jsonl]

## Freeze frame values

Each stored fault carries four values, taken at its first occurrence. Which four depends on the code. The time stamp is the last occurrence. [train: 91]

The record does not say which values it holds. Three records from the measured car can be read, because their bytes fit the 8-bit scalings below:

| Code | Raw bytes 4 to 7 | Read as |
| --- | --- | --- |
| 52 | 17 18 C8 84 | 736 rpm, 131 mg/stroke, 101 C coolant, 13.5 V battery: a warm idle |
| 217 | 00 00 CC 75 | 0 rpm, 0 mg/stroke, 104 C coolant, 11.9 V battery: ignition on, engine stopped |
| 25 | 00 00 FA CC | 0 rpm, 0 mg/stroke, 4.9 V sensor, 104 C coolant |

Raw bytes: [log: car-dtc.jsonl]. The order of the values is read from the bytes [assumed: each set makes one plausible engine state, and 4.9 V is what the dead sensor shows in the live log / store a fault at a known rpm and battery voltage].

| Value | One byte is worth | Support |
| --- | --- | --- |
| engine speed | x 32 rpm | [ldef: Cut RPM] |
| load | x 1389/255 = 5.447 mg/stroke | high byte of the logged word [ldef: Engine Load] |
| coolant, intake air | x 0.747 - 48 deg C | [ldef: Coolant Temp, Intake Air Temp] |
| battery | x 0.10196 V | [ldef: Battery Voltage] |
| throttle angle | x 0.4686 deg | [ldef: Launch TPS (threshold scale)] |
| vehicle speed | x 1 km/h | [ldef: Vehicle Speed] |
| purge duty | x 100/255 % | [ldef: EVAP Purge Duty] |
| front O2 voltage | x 5/255 V | 8-bit form of the logged 10-bit value [ldef: Front O2 B1 Voltage] |

The scalings of the other values, and the list of values per code, are not covered here.

## Codes with counter items

These codes are named in the titles of counter items in Diolum's definition, so the program of that family has them. [dio: ID41/*, ID43/*, ID59/*, ID42/*, ID60/*, ID85/*, ID12/*] The meaning is from the published list [repo: jjshoots/e36cli/data/dtc_ms41.toml]. The Siemens name in the item (`c_abc_inc_*` step, `c_abc_max_*` threshold) says which monitor it is [xdf: c_abc_inc_*, c_abc_max_*].

All seven families. Step and threshold are those of the images [bin: ID41-328i, ID42-alpina, ID12-M3, ID59, ID60-328i, ID60-528i].

| Code | Meaning | Counter x | Step / threshold |
| --- | --- | --- | --- |
| 1, 2, 3, 29, 30, 31 | ignition coil cyl 2, 4, 6, 1, 3, 5 | igc | 2 / 80 |
| 5, 6, 22, 23, 24, 33 | injector cyl 2, 1, 3, 6, 4, 5 | iv | 2 / 10 |
| 8 | air mass meter | maf | 2 / 20 |
| 10 | coolant temperature sensor | tco | 4 / 8 |
| 12 | throttle sensor or plausibility | thr | 2 / 20; ID42 and ID59 images 2 / 10 |
| 14 | intake air temperature sensor | tia | 4 / 8 |
| 16 | A/C compressor PWM signal | accin_pwm | 0 / 40; ID42 image 2 / 10 |
| 18 | published "EWS signal or camshaft sensor"; item name is immobiliser parity error | par_err_imob | 1 / 4 |
| 21, 212 | VANOS electrical, VANOS mechanical | ivvt | 2 / 10 |
| 25, 55 | upstream O2 heater bank 1, 2 | lsh_up | 2 / 10 |
| 27, 53 | idle valve, the two windings | isa_2, isa_1 | 2 / 10 |
| 52 | exhaust flap solenoid | ef | 2 / 10 |
| 56 | ignition current feedback resistor | igcfb | 2 / 20 |
| 57, 59 | knock sensor bank 1, 2 | nl_knk | 3 / 9 |
| 68 | tank vent (purge) valve | cps | 2 / 10 |
| 69 | fuel pump relay | rly_efp | 2 / 10 |
| 74 | A/C compressor relay | rly_accout | 2 / 10 |
| 75, 76 | upstream O2 voltage bank 1, 2 | vls | 2 / 10 |
| 202, 203 | lambda regulation bank 1, 2. The list says post cat, which MS41.0 does not have | lam | one item for step and threshold, 10 |
| 209 | EWS message | imob | 2 / 6 |
| 215 | ASC, MSR, EML interface not plausible. Rustle's title and the list also say "lambda sensor bank 1" | tcs_msr_eml | 2 / 10 |
| 216 | gear selector lever signal. The list says "lambda sensor bank 2" | gs | 0 / 250 |
| 217 | CAN, gearbox control missing | tout_etcu_1 | 1 / 3 |
| 219 | CAN bus off | can_boff | 0 / 250 |

For 215 and 216 trust the item over the list. Its German name in the XDF is ASC_MSR_EML and GANG_WHL (gear selector) [xdf: c_abc_inc_tcs_msr_eml, c_abc_inc_gs], and Rustle titles 215 "Lambda Sensor Bank 1 or ASC/MSR/EML -Interface not plausible" [rr: ID60/DTC 215 - Lambda Sensor Bank 1 or ASC/MSR/EML -Interface not plausible]. The upstream sensors have codes of their own, 75 and 76. [assumed: one counter serves one monitor / pull the ASC or selector signal and read the code]

MS41.1 and MS41.2 codes, by family. Items exist in ID42, ID60 and ID12 unless the last column says otherwise. ID85 has all of them except 11, 51 and 253. ID41, ID43 and ID59 have none of them. [dio: ID42/*, ID60/*, ID12/*, ID85/*]

| Code | P code in the title | Meaning | Step / threshold in ID60-328i | Other images |
| --- | --- | --- | --- | --- |
| 11 | P0451 | tank pressure sensor | 2 / 20 | ID42 step 0. Not in ID85 |
| 20 | P1690 | check engine lamp circuit | 2 / 10 | ID42 step 0 |
| 35 | P1453 | secondary air pump relay | 2 / 10 | |
| 46 | none | not covered by a source we use | 0 / 10 | step 0 in all |
| 50 | P1145 | running losses 3/2 valve [rr: ID60/DTC 50 - 3/2 Way Running Losses Valve]. The list says "EVAP control valve" | 2 / 10 | ID42 step 0, ID60-528i step 0 |
| 51 | P1403 | tank shut-off valve | 2 / 20 | ID42 step 0. Not in ID85 |
| 62 | P0412 | secondary air switching valve | 2 / 10 | |
| 77 | P0136 | downstream O2 voltage bank 1; 78 is bank 2 on the same item [rr: ID60/DTC 77,78 - Downstream O2 Sensor Voltage (Bank 1,2)] | 2 / 10 | ID42 step 0 |
| 79 | P0141 | downstream O2 heater bank 1; 61 is bank 2 on the same item [rr: ID60/DTC 79,61 - Downstream O2 Sensor Heater (Bank 1,2)] | 2 / 10 | ID42 step 0 |
| 225 | none | catalyst efficiency. Rustle titles the threshold byte 233, 234 [rr: ID12/DTC 233,234 - Catalytic Converter Overall Efficiency] | 0 / 1 | step 0 in all |
| 244 | none | crankshaft interval timing | 9 / 248 | ID42 threshold 126 |
| 253 | P0446 | tank shut-off valve stuck shut | 1 / 30 | ID42 step 0. Not in ID85 |

[bin: ID42-alpina, ID12-M3, ID60-328i, ID60-528i] ID85 also has 196 (P1470) and 197 (P1495), which belong to its leak pump and barometric pressure sensor [dio: ID85/DTC 196 (P1470) - Debounce Step (new), ID85/DTC 197 (P1495) - Debounce Step (new)]. No ID85 image exists, so its values are unknown.

A misfire counter step and threshold has its own item, "Misfire - DTC Debounce Step / Threshold (new)", 6 in the ID42, ID60 and ID12 images [bin: ID42-alpina, ID60-328i, ID12-M3]. ID85 has it too [dio: ID85/Misfire - DTC Debounce Step / Threshold (new)].

Code 255, tank vent valve stuck open, has counter items without a code in Diolum's title: "EVAP Valve Stuck Open (P0440) - Counter Step (new)" and "EVAP Valve Stuck Open (P0440) - Counter Limit (new)", 1 / 40 in the ID60 and ID12 images, step 0 in ID42 [bin: ID60-328i, ID12-M3, ID42-alpina]. ID85 has neither. Rustle gives the code number for the same byte. [rr: ID60/Error counter for EVAP system (255 Tank Ventilation System -Valve Stuck Open), x25Eh (28h) is maximum point]

## Codes without counter items

| Code | Meaning | Families | Support |
| --- | --- | --- | --- |
| 83 | crankshaft sensor | MS41 | a tool vendor names "BMW DTC 83" on MS41 [repo: CAATZ/BimmerStein-ECU-Tool/CHANGELOG.md] |
| 100 | DME self-test | MS41 | the BimmerStein manual names it on MS41 [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md] |
| 200, 201 | lambda regulation bank 1, 2, upstream | MS41.2 | title of the swing limit `c_vls_dif_max_min_diag` [rr: ID12/DTC 200, 201 - Lambda Regulation (Upstream) - Voltage Difference XXX] |
| 214 | vehicle speed signal | MS41.2 | title of the rpm limit `c_n_vs_min_diag` [rr: ID12/DTC 214 - Vehicle Speed Sensor]. Rustle's text on the speed fault limiter names 217 instead [rr: ID41/Engine Speed Limiter (VSS Error)] |
| 227, 228 | mixture deviation bank 1, 2 | MS41.1, MS41.2 | BMW service bulletin title [train: 94] |
| 238 to 243 | misfire cyl 1 to 6 | MS41.1, MS41.2 | numbers from the mixed list [repo: jjshoots/e36cli/data/dtc_ms41.toml] [assumed: MS41.1 and MS41.2 monitor misfire per cylinder, the numbers are the BMW ones / read a provoked misfire] |

MS41.0 has no per-cylinder 238 to 243 entry. It reports coil codes and 56, and its roughness monitor shares a routine with them. [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md]

## Codes not proven for MS41

These are in the mixed list [repo: jjshoots/e36cli/data/dtc_ms41.toml] with no MS41 item, bulletin or capture found. If a DME reports one, it is real, but check its meaning before acting on it.

13, 15, 17, 19, 36 to 40, 42, 43, 45, 47 to 49, 58, 63 to 67, 70 to 72, 80 to 82, 90 to 99, 103 to 106, 109 to 120, 122 to 137, 139 to 147, 149 to 157, 159 to 162, 168 to 176, 186 to 195, 198, 199, 204, 208, 210, 211, 218, 220 to 224, 226, 229 to 232, 235, 236, 245 to 252, 254.

196 and 197 are proven for ID85 only, above.

## Debounce, confirmation and the MIL

All families.

- Each monitor has a step item and a threshold item. A detection adds the step; the fault is confirmed at the threshold [assumed: from the Siemens names `c_abc_inc_*`, `c_abc_max_*` and the values / unplug a part and count runs until the code appears]. So 2 / 10 means five detections.
- BMW codes are stored as soon as they occur, before the lamp. The Siemens system keeps at most ten faults with four environment values each. [train: 91]
- The lamp comes on at the second consecutive driving cycle with the fault present, at once for catalyst damaging misfire. It goes out after three clean cycles. The code erases itself after 40 clean cycles, 80 for catalyst damaging misfire. [train: 83-85]
- Those lamp rules are for US MS41.1 and MS41.2. Other markets and MS41.0 are not documented.

## Switching a code off

The calibration route the definitions show is the step item: set `c_abc_inc_*` to 0 and the counter never rises [assumed: several images hold step 0 with a threshold still set / provoke the fault after the change and read the memory]. The ID42-alpina image does this for 11, 20, 50, 51, 77, 79 and 253 [bin: ID42-alpina].

- One item covers a whole group: `c_abc_inc_iv` is all six injectors, `c_abc_inc_igc` all six coils, `c_abc_inc_lsh_up` both upstream heaters.
- Raising the threshold to 250 as well changes nothing while the step is 0.
- `c_abc_max_lam` (202, 203) and the misfire item hold step and threshold in one byte. Do not write 0 there: it would also be the threshold [assumed: from the titles / test on the car]. The sources give no way to silence these codes.
- It silences the code only. Substitute values, limiters and closed loop switches that react to the detection may still run [assumed: the counter items name the memory entry, not the reaction / log the behaviour with the part unplugged]. See [sensors.md](sensors.md) and [limits.md](limits.md).
- Control bytes switch some monitors off together with the function. All families: byte 8 bit 2 idle valve diagnosis, bit 3 exhaust flap, byte 7 bit 3 canister purge. MS41.1 and MS41.2: byte 8 bits 4 to 6, the OBD-II tests. See [devices.md](devices.md#control-bytes).
- The definitions of the counters hold no per-code error class or MIL mask. Byte 8 bit 0, "MIL not driven by the OBD logic", is named for ID42, ID60, ID12 and ID85 [dio: ID42/Byte 8 - OBD / EWS (new), ID60/Byte 8 - OBD / EWS (new), ID12/Byte 8 - OBD / EWS (new), ID85/Byte 8 - OBD / EWS (new)]. Of the images of these families only ID42-alpina has it set (byte 8 = 25) [bin: ID42-alpina, ID60-328i, ID60-528i, ID12-M3].
- Every edit needs new calibration checksums, see [flashing.md](flashing.md).

## Flaws to look for

- Step items at 0 for monitors whose part is still fitted (`c_abc_inc_maf`, `c_abc_inc_thr`, `c_abc_inc_tco`, `c_abc_inc_vls`): a dead sensor is then silent.
- Step 0 on `c_abc_inc_nl_knk` while knock control is on: a dead knock sensor leaves no trace.
- A code silenced while its function is left on: the hardware is gone but the DME still drives it or still waits for it.
- Counter offsets copied from another family. The same item sits elsewhere in every family.
- Step 0 read as a modification. In the images 216, 219, 46 and 225 are at 0 wherever the item exists, and 16 in all but ID42-alpina.

## What a log shows

- `12 05 04 01` before and after a pull tells whether a fault was set in it. Frequency rising between reads means the fault recurs.
- The hour stamp against the counter separates an old stored fault from today's.
- On the measured car code 25 (bank 1 O2 heater) came with a bank 1 sensor voltage stuck near 4.88 V and no bank 1 trim [log: car-revtest.csv]. A heater code plus a flat sensor channel points at one connector or harness break. A later log of the same car shows bank 1 switching again between 0.5 and 4.8 V [log: car-b1fixed.csv].

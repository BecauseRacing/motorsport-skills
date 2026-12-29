# Link G4X and G5: CAN stream layouts, devices

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Haltech IC7 broadcast
- 2. Haltech IC7 to the ECU
- 3. Link CAN-Lambda, module to ECU
- 4. Link CAN-Lambda, ECU to module
- 5. Link Razor PDM, ECU to PDM
- 6. Link Razor PDM, IO status to ECU
- 7. Link Razor PDM, keypad functions to ECU
- 8. Link DI Driver
- 9. DYNOLYZE dyno
- 10. ID map of the built-in streams
- Flaws to look for
- Not documented

Bytes are counted from 0. The conversion rules, the Generic Dash, Generic Dash 2 and Gauge Extra streams are in
[can-stream.md](can-stream.md); device setup steps are in [can-devices.md](can-devices.md). "Big endian" is what
PCLink calls `MS First`.

## 1. Haltech IC7 broadcast

Channel mode `Haltech IC7`, 1 Mbit/s. IDs are fixed; the ID typed in the window only has to be non-zero. Set
`Transmit Rate` to 50 Hz; the slower messages keep their own rate [help: device_specific_can_informatio]. The help
gives no byte layout: it calls the stream the Haltech CAN Broadcast Protocol, so the layout is in Haltech's own
document [assumed: compare one capture]. Added in G4X 6.27.6 / G5 7.4.6; ethanol, gear and shifter position in G4X
6.28.1 / G5 7.5.1 [help: ecu_firmware_version_information]. All rows [help: device_specific_can_informatio].

| ID hex (dec) | Hz | Link value sent |
| --- | --- | --- |
| 0x360 (864) | 50 | Engine Speed, MAP, TPS (Main) |
| 0x361 (865) | 50 | Fuel Pressure, Oil Pressure, Load (Abs) as "Engine Demand", Dome Pressure as "Wastegate Pressure" |
| 0x362 (866) | 50 | Injector Duty Cycle, Injector Duty Cycle (Sec), Ignition Angle |
| 0x363 (867) | 20 | Slip, Wheel Diff (driving minus driven wheel speed), Launch Control RPM |
| 0x364 (868) | 50 | Injector Actual PW, (Sec), (Ter) |
| 0x368 (872) | 25 | Lambda 1-4 |
| 0x369 (873) | 25 | Trig1 Err Counter |
| 0x36A (874) | 25 | Knock Level Global, same value in both knock fields |
| 0x36B (875) | 25 | Brake Pressure, Nitrous Pressure, Turbo Speed, Lateral (X) Acceleration (now `Lateral (Y)`) |
| 0x36C (876) | 25 | LF, RF, LR, RR Wheel Speed |
| 0x36D (877) | 25 | Exhaust Bank 1 Position, Exhaust Bank 2 Position |
| 0x36E (878) | 25 | Launch Ignition Trim, Launch Fuel Trim, Longitudinal (Y) Acceleration (now `Longitudinal (X)`) |
| 0x36F (879) | 25 | WGate DC |
| 0x370 (880) | 25 | Driven Wheel Speed (unpowered wheels) as "Vehicle Speed", Inlet Bank 1 Position, Inlet Bank 2 Position |
| 0x371 (881) | 10 | Inst. Fuel Consumption |
| 0x372 (882) | 10 | Batt Voltage (dash seems to use its own), Boost Target, BAP |
| 0x373, 0x374, 0x375 (883-885) | 10 | CAN TC 1-4, 5-8, 9-12 |
| 0x376 (886) | 10 | Ambient Temperature |
| 0x3E0 (992) | 5 | ECT, IAT, Fuel Temperature, Oil Temperature |
| 0x3E1 (993) | 5 | Ethanol % |
| 0x3E2 (994) | 5 | Fuel Level (must be configured in litres) |
| 0x3E3 (995) | 5 | CL Lambda Fuel Corr., Corr. 2, LT Corr., LT Corr. 2 |
| 0x3E4 (996) | 5 | Neutral Sw, Overrun Fuel Cut, Brake NC/NO, Clutch, Oil Pressure Light, Launch Control Status and Switch, Torque Management Status, Traction Status, AC Request, AC Clutch, Engine Fan 1-3, GP Rotary Switch 1-3, Check Engine Light |
| 0x3E5 (997) | 50 | Ignition Sw, Steering Position |
| 0x3E9 (1001) | 25 | AFR/Lambda Target |
| 0x3EA (1002) | 50 | Injector Duty Cycle (Ter) |
| 0x3EB (1003) | 50 | Race Timer, Ignition Angle |
| 0x3EE, 0x3EF (1006, 1007) | 25 | Lambda 5-8, Lambda 9-12 |
| 0x469 (1129) | 5 | ECU Temperature (vendor: does not display correctly) |
| 0x470 (1136) | 25 | Lambda Avg, Gear, Gear Shifter Position |
| 0x471 (1137) | 50 | Differential Fuel Pressure, APS (Main), Exhaust Pressure |
| 0x472 (1138) | 25 | Cruise Set Speed |
| 0x477 (1143) | 10 | RPM Limit value, Cut Percentage |
| 0x6F6 (1782) | 5 | Accumulated Distance, Accumulated Fuel Consumption |
| 0x6F7 (1783) | 10 | Charge Temperature |

- Listed as **not sent**: 0x3E6, 0x3E7, 0x3E8, 0x3EC, 0x3ED, 0x3F0, 0x3F1, 0x473 to 0x476, 0x6F0 to 0x6F4, 0x6F8,
  0x700 [help: device_specific_can_informatio].
- Vendor notes on the dash side: negative launch ignition and fuel trims were not received properly, and both
  accelerations appear as absolute values [help: device_specific_can_informatio].

## 2. Haltech IC7 to the ECU

One `.lcs` file per message, all normal format, 1 Mbit/s [help: device_specific_can_informatio].

| ID | Content | Mapped to in the shipped file |
| --- | --- | --- |
| 0x340 (832) | AVI 1-4 voltages | CAN Analog 1-4 |
| 0x341 (833) | AVI 5-8 voltages | CAN Analog 5-8 |
| 0x342 (834) | AVI 9-10 voltages | "CAN Analog 9-12" for "AVI 9-12" in the help, only 9-10 exist |
| 0x343 (835), IC-10 only | SPI 1-4 states | CAN DI 1-4 |
| 0x344 (836), IC-10 only | SPI 1-4 frequencies | CAN Freq 1-4 |
| 0x683 (1667), IC-7 only | six buttons, DPI 1-3 status and frequency | see below |

0x683: Up, Down, Cross, Plus, Minus, Circle = CAN DI 1 to 6; DPI1, DPI2, DPI3 status = CAN DI 7, 8, 9; DPI1, DPI2,
DPI3 frequency = CAN Freq 7, 8, 6 (this order) [help: device_specific_can_informatio]. A button or DPI that has a
function in the dash software is sent as "not available"; a "generic condition" is the exception
[help: device_specific_can_informatio].

## 3. Link CAN-Lambda, module to ECU

ID = 950 + device identifier 0-7 (0x3B6 to 0x3BD), normal format, module default 1 Mbit/s. Data 0 is a frame index
and tells two packets apart; high byte first [help: device_specific_can_informatio], [pdf: can-lambda-manual p14].

| Data 0 | Bytes | Field | Decode |
| --- | --- | --- | --- |
| 50 | 1 | Error Code | number; **1 = Ok** on the wire [pdf: can-lambda-manual p17], others in [can-devices.md](can-devices.md) |
| 50 | 2-3 | Lambda | raw / 1000 |
| 50 | 4-5 | Temperature | raw, deg C |
| 50 | 6 | Status | 0 Off, 1 Disabled, 2 Initialising, 3 Diagnostics, 4 Calibration, 5 Heating, 6 Operating |
| 50 | 7 | unused | - |
| 51 | 1 | unused | - |
| 51 | 2-3 | Pump Current | raw / 1000 mA |
| 51 | 4-5 | Battery Voltage | raw / 100 V |
| 51 | 6-7 | Heater Voltage | raw / 100 V, average |

- Identifier 0 is Lambda 1, 7 is Lambda 8. In the ECU only Lambda 1 and 2 also get temperature, status and error
  runtimes [pdf: can-lambda-manual p14].
- **Lambda is sent as 0 whenever the module is not operating correctly** [pdf: can-lambda-manual p17]. A decoder
  must treat 0, or Status other than 6, as no reading.
- After a fault in operation the module goes back to Initialising and stops at Diagnostics if the fault stays.
  Status 1 means enabled, but rpm is zero [pdf: can-lambda-manual p17]. The help words it "Disabled / Diagnostics"
  [help: device_specific_can_informatio].
- Pump current of a wideband cell is negative when rich [assumed]. Neither source says signed; treat it as signed
  16 bit [assumed].
- Range 0.67 to 10 lambda [pdf: can-lambda-manual p5]: a reading at 0.67 may be richer.
- Example `32 01 03 73 03 0C 06 00`: 0x32 = 50, error 1 = Ok, lambda 0x0373 = 883 -> 0.883, 0x030C = 780 deg C,
  operating.
- 780 deg C is the correct operating temperature of an LSU 4.9 [help: analog_runtimes].

## 4. Link CAN-Lambda, ECU to module

Engine data go to **all** modules on ID 958 (0x3BE) [pdf: can-lambda-manual p15]. The help also writes "958 +
Index" [help: device_specific_can_informatio]; the manual uses that form only for programming one module.

| Data 0 | Bytes | Field | Encode |
| --- | --- | --- | --- |
| 85 | 1 | unused | - |
| 85 | 2-3 | Engine Speed | rpm, big endian |
| 85 | 4-5 | Absolute Exhaust Pressure | kPa x 10, big endian: 1100 = 110.0 kPa |
| 85 | 6 | use exhaust pressure | 0 = no correction [pdf: can-lambda-manual p15]; the help says "Set >1" for correction |
| 85 | 7 | unused | - |

- The sensor is enabled above 400 rpm and disabled below 10 rpm. If nothing arrives within 2 seconds of power up
  the module switches it on by itself [pdf: can-lambda-manual p15].
- Compensation range 50 to 250 kPa. The packet carries **absolute** pressure [pdf: can-lambda-manual p15]; the
  PCLink runtime `Exhaust Pressure` is a **gauge** value [help: analog_runtimes]. The transmitted value was wrong
  before G4X 6.22.8 [help: ecu_firmware_version_information].
- `Run When Stalled` set to `Yes` makes the built-in stream send at least 500 rpm [help: lambda_wideband,
  device_specific_can_informatio].

Programming one module (for identifier 0 this is also ID 958; Data 0 tells 24 from 85): send on 958 + its
**present** identifier, reply on 950 + the old identifier, active after a power cycle [pdf: can-lambda-manual
p15-16].

| Byte | Command | Reply |
| --- | --- | --- |
| 0 | 24 | 24 |
| 1 | new identifier 0-7 | 0 OK, 255 error (the help writes -1) |
| 2 | 0 100 kbit/s, 1 125 kbit/s, 2 250 kbit/s, 3 500 kbit/s, 4 1 Mbit/s | 0 OK, 255 error |

IDs 100, 101 and 959 to 966 must stay free for programming [help: device_specific_can_informatio].

## 5. Link Razor PDM, ECU to PDM

Channel mode `Link Razor PDM`. Base ID = the ID in the CAN Setup window (500 in the vendor example); 16 frames on
that ID, Data 0 = frame number 0-15 = CAN Aux number minus 1 [help: link_razor_pdm_can].

| Bytes | Field | Decode |
| --- | --- | --- |
| 0 | frame number n | CAN Aux n + 1 |
| 1 | CAN Aux status | 0 Inactive, 1 Active, 2 Off |
| 2-3 | CAN Aux Frequency | Hz, unsigned, big endian |
| 4-5 | CAN Aux Duty Cycle | raw / 100 %, unsigned, big endian |
| 6-7 | unused | - |

CAN Aux 9 to 16 were not transmitted properly before G4X 6.24.370 / G5 7.1.370
[help: ecu_firmware_version_information].

## 6. Link Razor PDM, IO status to ECU

ID = base + 1 (PDM 1), + 3 (PDM 2), + 5 (PDM 3), + 7 (PDM 4). Data 0 = frame number [help: link_razor_pdm_can].

| Data 0 | Byte 1 | Bytes 2-3 | Bytes 4-5 | Bytes 6-7 |
| --- | --- | --- | --- | --- |
| 0 to 3 | HP Output 1 to 4 status | frequency, Hz, unsigned | duty cycle, raw / 100 %, **signed** | current, raw / 100 A, signed |
| 4 to 11 | ADIO 1 to 8 status | frequency, Hz, unsigned | duty cycle, raw / 100 %, unsigned | voltage, raw / 100 V, signed |
| 50 | PDM Temperature, raw - 50 deg C | byte 2: PDM Voltage, raw / 10 V | - | - |

- All 16 bit fields are big endian. Status: 0 Inactive, 1 Active, 2 Off, 3 Fault [help: link_razor_pdm_can].
- Only ADIO 5 to 8 can be used as frequency inputs [help: link_razor_pdm_can], so the frequency of ADIO 1 to 4 is
  not an input measurement [assumed].
- In frame 50 the temperature is byte 1 and the voltage byte 2, both unsigned [help: link_razor_pdm_can].
- Negative current means current flowing into the pin [help: can_runtimes].
- `PDM n Fault` and `PDM n Status` flag words in the ECU are not on the bus as words; the ECU builds one bit per
  pin: bits 0-3 High Power Output 1-4, bits 4-11 ADIO 1-8 [help: can_runtimes].

## 7. Link Razor PDM, keypad functions to ECU

ID = base + 2 (PDM 1), + 4 (PDM 2), + 6 (PDM 3), + 8 (PDM 4) [help: link_razor_pdm_can].

| Data 0 | Bytes 1-5 | Byte 6 | Byte 7 |
| --- | --- | --- | --- |
| 0 | Keypad Function 1 to 5 value | unused | unused |
| 1 | Keypad Function 6 to 10 value | unused | unused |
| 2 | Keypad Function 11 to 15 value | Keypad Function 16 value | unused |

Feeding a keypad function into a `CAN DI`: 1 or more counts as active [help: link_razor_pdm_can].

## 8. Link DI Driver

Channel mode `Link DI Driver`. ID = the ID in the CAN Setup window for driver 1 (1100 in the vendor example), + 1
for driver 2, + 2 for driver 3; the three IDs must be free [help: di_driver_can].

| Byte | Field | Decode |
| --- | --- | --- |
| 0 | Number of Faults | count of distinct faults |
| 1 | Inj1A/B Faults | bits below |
| 2 | Inj2A/B Faults | bits below |
| 3 | not used | - |
| 4 | FP Faults | bits below |
| 5 | DCDC% | raw % |
| 6 | Battery Voltage | raw / 10 V |
| 7 | Temperature | raw - 50 deg C |

- Injector fault bits: 0 LS Short A, 1 LS Short B, 2 Timeout A, 3 Timeout B, 4 HS Short, 5 Wiring Fault
  [help: can_runtimes].
- FP fault bits: 0 Short, 1 Timeout, 2 Wiring Fault [help: can_runtimes].
- Over temperature and DCDC% faults raise only the count, not a fault bit. At 100% DCDC the injectors stop
  operating [help: can_runtimes].
- PCLink's parameter list also has an `Inj 5 and 6 Fault Word` per driver [pclink: DefaultParameterConfig.rtcr];
  the frame table shows no byte for it (byte 3 is marked "-").

## 9. DYNOLYZE dyno

500 kbit/s, big endian, from the vendor's specification image [img: hmfile_hash_ffbc3f8f.png].

| ID | Bytes 0-1 | Bytes 2-3 | Bytes 4-5 | Bytes 6-7 |
| --- | --- | --- | --- | --- |
| 0x7E0 (2016) | Power, raw / 10 **hp** | Torque, raw / 10 Nm | Air temp, raw / 100 deg C | Baro, raw / 10 mbar |
| 0x7E1 (2017) | RPM0, raw / 10 | RPM1, raw / 10 | RPM2, raw / 10 | RPM3, raw / 10 |
| 0x7E2 (2018) | PID P, raw / 100 % | PID I, raw / 100 % | PID D, raw / 100 % | Engine RPM, divider not stated |
| 0x7E3 (2019) | HUB0 torque, raw / 10 Nm | HUB1, raw / 10 Nm | HUB2, raw / 10 Nm | HUB3, raw / 10 Nm |

- Hub numbers: 0 = Hub1 right, 1 = Hub1 left, 2 = Hub2 right, 3 = Hub2 left [img: hmfile_hash_ffbc3f8f.png].
- The bus carries hp, the ECU runtime `Dyno Power` is in kW [help: can_runtimes]. The shipped stream must convert;
  check its multiplier and divider in the `Streams` tab.
- `Dyno` runtimes exist from G4X 6.31.2 / G5 7.8.2 [help: ecu_firmware_version_information].

## 10. ID map of the built-in streams

Decimal IDs. "Fixed" means the entry in the window does not change them. [help: device_specific_can_informatio]
unless marked.

| IDs | Used by |
| --- | --- |
| 16, 20 | MicroTech LTC Dash (16 in the window, 20 for a custom Aux stream) |
| 32 | KMS UEGO |
| 40 | KMS Display |
| 49 | KMS EGT |
| 49 to 55 | Link CAN Gauge Extra |
| 56 | Generic Dash for the Link 52mm gauge |
| 100, 101, 959 to 966 | Link CAN-Lambda programming |
| 240 | MoTeC E888 |
| 384 + Node Id | CAN keypad (405 with the default Node Id 21) [help: can_keypads] |
| 500, 524, 528, 532, 536, 548, 628 to 634, 684 | CAN Aerospace (fixed, see [can-stream.md](can-stream.md)) |
| 500 to 508 | Link Razor PDM in the vendor example, free choice [help: link_razor_pdm_can] |
| 716, 717, 730, 731 | Haltech TCA thermocouple boxes. TCA4 box B: the setup step says 716, the file name `Haltech_TCA4_B_id717.lcs` says 717. The page also gives 716 for TC 1-4 and 717 for TC 5-8, and box B fills TC 5-8, so 717 is likely [assumed]; read the ID on the bus |
| 832 to 836, 1667 | Haltech IC7 to ECU |
| 864 to 886, 992 to 997, 1001 to 1003, 1006, 1007, 1129, 1136 to 1143, 1776 to 1792 | Haltech IC7 broadcast (fixed); the IDs it leaves out are in section 1 |
| 950 to 958 | Link CAN-Lambda (fixed) |
| 1000 | Generic Dash (DisplayLink, Mainline, RacePak, MoTeC dash with Link's file; MoTeC's own standard is 1520); `Transmit Link AIM MXS Strada Dash` (AiM, a mode of its own); DASH2PRO uses 1000 to 1003 |
| 1100 to 1102 | Link DI Driver in the vendor example, free choice [help: di_driver_can] |
| 1120, 1121 | MoTeC LTC, LTCD |
| 1500, 1501 | Toucan dash |
| 1536 | EFI Technology Xw4 Lambda |
| 1552, 1553 | ECUMaster 8Ch EGT to CAN |
| 1600, 1601, 1603 | ECUMaster CAN Switch Board V3 |
| 1728, 1729 | Mainline dyno to ECU |
| 1797 to 1799 | CANchecked TCCxx |
| 2016 to 2019 | DYNOLYZE dyno |
| 218038273, 218038274 (extended) | Ecotrons ALM |
| 383 + gauge ID (extended) | AEM X-Series UEGO gauge: 384 for ID 1, 385 for ID 2 |
| 47616, 47617 (extended) | AEM EGT 30-2224 |
| not given | DIYAutoTune CAN-EGT: fixed IDs, the entry in the window (1 to 2047) is not used |

## Flaws to look for

- IC7 mode and `DASH2PRO` at 1000 on one bus: both send 1001, 1002 and 1003 (sections 1 and 10).
- Gauge Extra at 49 with a KMS EGT box, also 49.
- PDM base ID chosen so that base + 1 to + 8 overlaps another device, or PDM streams set to base + 1 and base + 2
  on every PDM: PDM 2 needs + 3 and + 4 (sections 6 and 7).
- CAN Aerospace on a bus with a PDM at 500: ID 500 is sent by both.
- Lambda 0.000 averaged into a mixture: the module was heating or in fault (section 3).
- Built-in `Link CAN-Lambda` mode and the custom `Link CAN Lambda 1 Receive.lcs` active together: the help says the
  built-in stream must be off [help: device_specific_can_informatio].

## Not documented

- Byte layout of the IC7 broadcast, E888, KMS, MicroTech, AiM, keypad (CANopen) and Xw4 messages.
- Signedness of the lambda module's pump current, and its transmit rate.
- The time without a PDM or DI Driver message after which the ECU treats their values as lost.

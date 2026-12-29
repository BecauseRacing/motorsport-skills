# Link G4X and G5: fault codes

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How codes are shown
- 2. Flash patterns
- 3. Masking codes from the light
- 4. Clearing, and what clearing does not do
- 5. Analog input codes 10-53, 101-114, 142-155
- 6. ADIO codes 126-141
- 7. Sensor signal and value codes
- 8. Electronic throttle and supply codes
- 9. Fuel, DI pump, H-bridge and other codes
- 10. Numbers without an entry
- 11. Link Lambda error codes
- 12. G5 status LEDs that go with codes
- 13. How to read codes together
- 14. Flaws to look for
- 15. Not documented

Source of the code tables: [help: ecu_fault_codes]. For a number that is not listed, the help says to contact a Link dealer.

## 1. How codes are shown

- PCLink: `ECU Status` runtimes `Fault Codes (Status)` and `Fault Code Count` [help: ecu_fault_codes, ecu_status_runtimes].
- PCLink event log: `View > Event Log`, key `E`. Red lines are important events, for example
  `ECU Fault Code 22: An Volt 5 above Error High value`, with a time stamp; limits appear there too, for example
  `MAP Limit Activated` [help: event-log-menu] [img: hmfile_hash_c417d641.png]. A stored code keeps coming back in the event log
  until it is cleared in the ECU [help: event-log-menu].
- **In a log**, the channel `Fault Codes` holds one number at a time and shows several codes in turn: 29 and 59 in ECU Log
  2024-02-8, 60 and 61 in ECU Log 2024-03-22, each for about 2 s (one G5 Voodoo Pro, 7.2.5) [web: sample-ecu-log-llg5].
  Collect all values of the channel; a change there is not a fault that comes and goes. `Fault Code Count` tells how many.
- Check engine light output, or a dash [help: ecu_fault_codes].
- Case LED: G4X wire-in ECUs have an LED in the front; one of the two LEDs of a plug-in ECU does the same; G5 wire-in ECUs use
  one of the LEDs on top. All flash `Long Tens` [help: ecu_fault_codes].
- OBD: PID 01 gives the number of CE codes [help: obd_on_board_diagnostics].
- The generic dash CAN stream carries one code, 0-255 [help: device_specific_can_informatio].
- The tune file (`.pclx`, `.pcl5`) stores fault codes too [help: file_types].

## 2. Flash patterns

Source of sections 2 and 3: [help: checkenginelight]. Several codes repeat in a list with a long pause between codes.

| Flash Mode | Pattern | 12 | 24 | 30 |
| --- | --- | --- | --- | --- |
| Long Tens | long = ten, short = one | 1 long, 2 short | 2 long, 4 short | 3 long |
| Short Tens | short flashes for the tens, a gap, short flashes for the ones | 1, gap, 2 | 2, gap, 4 | 3 |

- Codes of 100 and above follow the same rule: 122 = 12 long + 2 short [assumed: the help gives no example].
- `Short Tens`: 30 is three flashes with no second group, so 3 would look the same [assumed: the help shows 30
  only]. `Long Tens` avoids this.

| Setting | Options |
| --- | --- |
| Engine running | `On When Fault Codes` steady light; `Flash Fault Codes` flashes the codes |
| Flash Mode | `Long Tens`, `Short Tens` |
| Key On with No Faults | `ON` light on with the key, engine stopped; `OFF` |
| Mask | Table, see section 3 |

A note under Long Tens says the light stays on and does not flash with the engine running; the setting `Engine running` =
`Flash Fault Codes` says it does. Read codes with the key on and the engine stopped, where both agree.
On the front LED that some wire-in ECUs have, only `Flash Mode` and `Mask` have an effect.

## 3. Masking codes from the light

- `Mask` table of the Check Engine Light function: cell number = fault number. 1 hides the code from the light, 0 shows it.
  Example: 1 in cell 10 hides `An Volt 1 above Error High Value`.
- Masked codes still appear in PCLink. A dark light on the dash is therefore no proof of a clean ECU: ask for the
  `Fault Code Count`.
- Masking came with G4X 6.21.12 [help: ecu_firmware_version_information].

## 4. Clearing, and what clearing does not do

Three ways [help: ecu_fault_codes]:

1. `ECU Controls > Clear Fault Codes` (the event log has the button `Clr ECU Fault Codes` [img: hmfile_hash_c417d641.png]).
2. Hold the throttle (the pedal with an E-throttle) above 80% for 10 s after ignition on, engine stalled. Press it before
   powering the ECU.
3. A digital input as `Fault Code Clear Switch`. Hold it at least 1 s, it is polled slowly. It clears the ECU and the
   light, not the list in PCLink [help: switch-functions].

- **Clearing does not restart the E-throttle.** After an E-throttle fault the ECU needs a power cycle
  [help: electronic_throttle_control_tr], or a change of the E-throttle mode [help: electronic_throttle_safety_fea].
- A GP H-bridge restarts by a power cycle, its enable input, a stopped engine (`When Stalled` = `Off`) or a mode change
  [help: auxiliary_output_runtimes].
- Storage over a power cycle: one page calls the codes permanently stored [help: e-throttle_first_time]. A G4X 6.19.37
  release note says it "Fixed Fault Codes being stored in the ECU between power cycles", which can mean that they were
  wrongly kept or wrongly not kept [help: ecu_firmware_version_information]. Ask for the codes before the ignition is
  turned off.

## 5. Analog input codes 10-53, 101-114, 142-155

Text: `An Volt n above Error High Value`, `An Volt n below Error Low Value`, `An Temperature n above Error High Value`,
`An Temperature n below Error Low Value`.

| Input | High | Low | Input | High | Low | Input | High | Low |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| An Volt 1 | 10 | 11 | An Volt 10 | 37 | 38 | An Volt 19 | 146 | 147 |
| An Volt 2 | 13 | 14 | An Volt 11 | 40 | 41 | An Volt 20 | 148 | 149 |
| An Volt 3 | 16 | 17 | An Volt 12 | 101 | 102 | An Volt 21 | 150 | 151 |
| An Volt 4 | 19 | 20 | An Volt 13 | 104 | 105 | An Volt 22 | 152 | 153 |
| An Volt 5 | 22 | 23 | An Volt 14 | 107 | 108 | An Volt 23 | 154 | 155 |
| An Volt 6 | 25 | 26 | An Volt 15 | 110 | 111 | An Temperature 1 | 43 | 44 |
| An Volt 7 | 28 | 29 | An Volt 16 | 113 | 114 | An Temperature 2 | 46 | 47 |
| An Volt 8 | 31 | 32 | An Volt 17 | 142 | 143 | An Temperature 3 | 49 | 50 |
| An Volt 9 | 34 | 35 | An Volt 18 | 144 | 145 | An Temperature 4 | 52 | 53 |

| | High code | Low code |
| --- | --- | --- |
| Cause | Pin above `Error High` for more than 1 s | Pin below `Error Low` for more than 1 s |
| Unplugged sensor | On a **Temp** channel | On a **Volt** channel |
| Other checks from the help | Faulty sensor; wrong `Error High`; sensor that normally reaches 5 V while high detection is on | Faulty sensor; wrong `Error Low`; sensor that normally reaches 0 V while low detection is on |

## 6. ADIO codes 126-141

Text: `ADIO n above Error High Value`, `ADIO n below Error Low Value`. Only when the pin is an analog input; 1 s as above.

| ADIO | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| High | 126 | 128 | 130 | 132 | 134 | 136 | 138 | 140 |
| Low | 127 | 129 | 131 | 133 | 135 | 137 | 139 | 141 |

Checks: faulty sensor; disconnected sensor (low); wrong error setting; pin set as analog but wired to something other than a
0-5 V sensor; sensor that normally reaches the rail while that detection is on.

## 7. Sensor signal and value codes

Signal error codes 57-61 and 63-67 for an analog input come with the matching An Volt or An Temperature code, which
names the pin.

| Code | Text | Cause | Fix in the help |
| --- | --- | --- | --- |
| 0 | No Fault | Everything is OK | None |
| 3 | Ethanol Sensor Fault | `Ethanol Sensor Status` is in Fault: ethanol % out of range | Sensor faulty or disconnected, wiring |
| 56 | MAP Above Fault Code Value | MAP above the user fault value: over-boost or damaged sensor | Raise `MAP Fault Code Value` if set too low; check sensor, wiring, wastegate plumbing |
| 57 | MAP Signal Error | MAP input voltage out of range | Sensor or wiring; read the An Volt code |
| 58 | Fuel Pressure Signal Error | Input out of range | As 57 |
| 59 | Oil Pressure Signal Error | Input out of range | As 57 |
| 60 | Lambda 1 Signal Error | Analog: voltage out of range. CAN: the device reported an error | Analog: An Volt code. CAN: `Lambda 1 Error`, section 11 |
| 61 | Lambda 2 Signal Error | The same for lambda 2 | The same for lambda 2 |
| 62 | ECT Above Fault Code Value | ECT above the user fault value: overheating or damaged sensor | Raise `ECT Fault Code Value` if set too low; check sensor, wiring, cooling |
| 63 | ECT Signal Error | Input out of range | Sensor or wiring; read the An Volt or Temp code |
| 64 | IAT Signal Error | Input out of range | As 63 |
| 65 | Fuel Temperature Signal Error | Input out of range | As 63 |
| 66 | Oil Temperature Signal Error | Input out of range | As 63 |
| 67 | TPS Signal Error | TPS (Main) input out of range | As 63. Differs from 78, which exists only with an E-throttle |
| 68 | Low Oil Pressure | `Oil Pressure Switch` active **and** running time above `Fault Code Startup Lockout` **and** engine speed at or above `Min RPM` | Switch: check wiring, real oil pressure, the switch. Math block or GP output as source: check the logic |

Codes 56-66 and 122 came with G4X 6.21.12 (the note does not name the TPS code 67); 68 with G4X 6.31.2 / G5 7.8.2
[help: ecu_firmware_version_information]. 68 follows
the **switch** function, not the `Oil Pressure` sensor, unless logic links them [help: switch-functions].

## 8. Electronic throttle and supply codes

With `E-Throttle Mode` = `ON`, an E-throttle fault shuts the throttle down **and** applies an 1800 rpm limit until a power
cycle or mode change. In `Setup Mode` the same codes appear, without shutdown and without the limit
[help: electronic_throttle_safety_fea]. "FD" = `Fault Delay Time`; its counter rises while the fault is present and falls when it is
not, so short repeated faults can add up. `Fault Delay` defaults to 1 s [help: e-throttle_first_time]. A fault time
below 1 s did not work properly before G4X 6.29.5 / G5 7.6.5 [help: ecu_firmware_version_information].

| Code | Text | Cause | Fix in the help |
| --- | --- | --- | --- |
| 69 | E-Throttle 1 Max %DC Limit | Duty at or above `Max Clamp DC` for more than FD | Plate movement restricted, or motor wiring open |
| 70 | E-Throttle 1 Min %DC Limit | Duty at or below `Min Clamp DC` for more than FD | As 69 |
| 71 | Internal H-Bridge Supply Error | Bridge supply 7.0 V or less for more than FD. Affects both bridges [help: electronic_throttle_safety_fea] | Measure the supply, check fuses |
| 72 | Analog 5V Supply Error - E-Throttle (E-Throttle Sensor Supply Voltage) | External 5 V at 4.9 V or less for more than FD | None given besides the power cycle |
| 74 | Analog 5V Supply Error | `5V Out` not as expected | Wiring fault that loads the 5 V pin; should read about 4.9 to 5.1 V. The help calls the runtime "Analog Output Supply" here |
| 75 | E-Throttle 1 TPS /Target Error | `TPS/Target Error Accumulator` at 100% | Redo TPS calibration, check tuning, check the actuator mechanically |
| 76 | TPS(main) /TPS(sub) tracking Error | `TPS Error Accumulator` at 100% | Test sensor, recalibrate, check the TPS (Sub) 100% setting |
| 77 | APS(main) /APS(sub) tracking Error | `APS Error Accumulator` at 100% | Test sensor, recalibrate, check the APS (Sub) 100% setting |
| 78 | TPS(Main) Fault - E-Throttle. | Input is or was in fault | Wiring: input went past its error low or high |
| 79 | TPS(Sub) Fault - E-Throttle | Input is or was in fault | As 78 |
| 85 | APS(Main) Fault - E-Throttle. | Input is or was in fault | As 78; with a CAN analog: no value for 2 s or more |
| 86 | APS(Sub) Fault - E-Throttle | Input is or was in fault | As 85 |
| 93 | E-Throttle 2 Max %DC Limit | As 69 for throttle 2 | As 69 |
| 94 | E-Throttle 2 Min %DC Limit | As 70 for throttle 2 | As 69 |
| 95 | E-Throttle 2 TPS 2 /Target Error | `TPS 2/Target Error Accumulator` at 100% | As 75 |
| 96 | TPS 2 (Main) Fault - E-Throttle 2 | Input is or was in fault | As 78 |
| 97 | TPS 2 (Sub) Fault - E-Throttle 2 | Input is or was in fault | As 78 |
| 98 | TPS 2 (Main) / TPS 2 (Sub) tracking Error | `TPS 2 Error Accumulator` at 100% | As 76, with the TPS 2(Sub) 100% setting |
| 116 | Analog 5V Supply Error - E-Throttle 2(E-Throttle 2 Sensor Supply Voltage) | As 72 for throttle 2 | As 72 |
| 120 | Ethrottle Control Error | Control loop runs slower than expected | Processor may be at its limit: count the functions that are on; tech support |
| 121 | Ethrottle No Relay Selected | Relay output not set; either throttle's relay can cause it [help: electronic_throttle_safety_fea] | Set the `E-Throttle Relay` |

- Accumulators rise while the difference is above 6% **of full travel** (not 6% of the present position) and fall at or below 6%.
  `Fault Delay` sets the time to 100%. The sub sensor is compared after its 100% setting.
- APS faults 77, 85 and 86 stop **both** throttles [help: electronic_throttle_safety_fea].
- The fault list says "shut down until power cycle" for 69-72, 75-79, 93-98 and 116, but not for 85, 86, 120 and 121; the safety
  page lists 85, 86 and 121 among the shutdown faults [help: electronic_throttle_safety_fea].

## 9. Fuel, DI pump, H-bridge and other codes

| Code | Text | Cause | Fix in the help |
| --- | --- | --- | --- |
| 84 | Internal H-Bridge 1 Fault | Bridge 1 in fault | Read `Internal H-Bridge 1 Fault`, [log-channels-5.md](log-channels-5.md) section 8 |
| 87 | Internal H-Bridge 2 Fault | Bridge 2 in fault | Read `Internal H-Bridge 2 Fault` |
| 118 | DI Fuel Pump Control Low Pressure Fault | Rail below target by more than `Low Pressure Margin` for `Fault Blanking Time` | DI pump setup and tuning |
| 119 | DI Fuel Pump Control High Pressure Fault | Rail above target by more than `High Pressure Margin` for `Fault Blanking Time` | DI pump setup and tuning |
| 122 | Maximum Injector Duty Cycle Reached | Injector duty limit reached, see below | More fuel pressure or bigger injectors; badly tuned accel fuel can cause it |
| 123 | DI Driver Fault | A CAN DI driver reports a fault. From G4X 6.26.11 / G5 7.3.11 [help: ecu_firmware_version_information] | Read the DI Driver runtimes, [log-channels-5.md](log-channels-5.md) section 13 |
| 124 | GP H-Bridge 1 Fault | `Error Accumulator` at 100% | PC log of the accumulator; `Fully Open` / `Fully Closed` values or PID |
| 125 | GP H-Bridge 2 Fault | The same for bridge 2 | The same |

**Code 122 has two descriptions.** The fault list says 100% duty was reached [help: ecu_fault_codes]. The setting page says the
threshold is the user value `Injector Duty Cycle Fault Value` (typical 90 to 100%), exceeded for 200 ms without a break, by the primary or
secondary **requested** duty, and calls it "Injector Duty Cycle above Error High Value" [help: injdc_fault]. Ask for the setting before you
say that the injectors were at 100%.

The DI pump tuning page warns that driving DI injectors over 50% duty misfires and sets "a warning fault code", with
no number [help: di_pump_control_tuning]; whether that is code 122 is open.

GP H-bridges: `Closed Loop - ON` throws the code and stops the bridge; `Closed Loop - Setup` only moves the accumulator
[help: gphbridge].

## 10. Numbers without an entry

The help has no entry for: 1, 2, 4-9, 12, 15, 18, 21, 24, 27, 30, 33, 36, 39, 42, 45, 48, 51, 54, 55, 73, 80-83, 88-92, 99, 100, 103,
106, 109, 112, 115, 117, and 156 and above. Do not guess a meaning by pattern.

## 11. Link Lambda error codes

`Lambda 1 Error`, `Lambda 2 Error`: from an internal controller or a Link CAN Lambda. These are **not** ECU fault codes; the numbers
overlap (13 here is not fault 13) [help: ecu_fault_codes, analog_runtimes]. "Distributor" = the help says the user cannot fix it, report it.

| Code | Description | Cause | Fix in the help |
| --- | --- | --- | --- |
| OFF | Control off, or no CAN Lambda on this channel | - | Check settings and wiring if one should be there |
| OK | No errors | - | - |
| 2-8 | Internal control error | - | Distributor |
| 9 | Heater Control Failure | - | Distributor |
| 10-11 | Calibration Error | - | Distributor |
| 12 | Internal control error | - | Distributor |
| 13 | Calibration Resistor Error | Open or short in the calibration resistor measurement | Wiring |
| 14 | Internal Error | Possible hardware issue | Distributor |
| 15 | Calibration Error | - | Distributor |
| 16 | Heated Too Long | Heating without reaching temperature | Heater or wiring; watch the sensor temperature. On a CAN Lambda typically a poor supply: 22 uF capacitor across the supply at its 4 pin plug |
| 17-18 | Invalid Pump Current | Protection against too much pump current | Exhaust very rich or lean, or failing sensor. **Lambda invalid meanwhile** |
| 19-25 | Internal control error | - | Distributor |
| 26 | Battery Under Voltage | Below 10.8 V while operating | Wiring, battery; can happen while cranking |
| 27-32 | Internal control error | - | Distributor |
| 33 | Open Circuit APE-IPE | Pump cell loop open or high resistance | Wiring, sensor |
| 34 | Open Circuit RE-IPE | Nernst cell loop open or high resistance | Wiring, sensor |
| 35 | Open Circuit RComp | Calibration resistor open | Wiring, connector. Typical with no sensor connected |
| 36 | RComp Invalid | Calibration resistor too high or low | Wiring, sensor |
| 37 | IPE Short to Gnd | Short or high resistance short | Wiring, sensor |
| 38 | RE Short to Gnd | Short or high resistance short | Wiring, sensor |
| 39 | APE Short to Gnd | Short or high resistance short | Wiring, sensor |
| 40 | IPE or APE Error | Short, open or high resistance short | Wiring, sensor |
| 41 | MES Under Voltage | Low or negative (short to ground) | Wiring, sensor |
| 42 | MES Over Voltage | Above 9 V | Wiring, sensor |
| 43 | RE Under Voltage | Low or negative | Wiring, sensor |
| 44 | RE Over Voltage | Above 9 V | Wiring, sensor |
| 45 | IPE Under Voltage | Low or negative | Wiring, sensor |
| 46 | IPE Over Voltage | Above 9 V | Wiring, sensor |
| 47 | APE Under Voltage | Low or negative | Wiring, sensor |
| 48 | APE Over Voltage | Above 9 V | Wiring, sensor |
| 49 | Overheat Or Pump Cell Resistance Too Low | Sensor very hot, or low cell resistance; failing sensor | Check sensor and its temperature |
| 50 | Overheat Or Nerst Cell Resistance Too Low | The same for the other cell | Check sensor and its temperature |
| 51 | Can't Read Switch On | Internal control error | Distributor |
| 52 | Can't Read Diagnostics | Internal control error | Distributor |
| 53 | Controller Not Found! | Possible ECU hardware issue | Distributor |
| 54 | Excess Pump Current | Reads more oxygen than air has | Inspect the sensor, probably faulty |

The CAN Lambda manual calls all of codes 2-15 and 17-25 internal errors (contact Link) [pdf: can-lambda-manual p17],
where the help gives 9-11, 13-15 and 17-18 separate meanings.

## 12. G5 status LEDs that go with codes

Three LEDs on Voodoo Pro, Neo 4, Neo 6, Pro V2 and Core plug-ins [help: ecu_fault_codes]. LED 1 (far left):

- solid blue: powered, no faults
- flashing blue: fault codes, long tens
- flashing red: no link between communication board and ECU, normal during a firmware upgrade; otherwise update with the latest
  Link Firmware Package
- solid red: communication board or ECU in boot mode

LED 3 (far right), logging against GPS:

| Logging | GPS Off | GPS Enabled | GPS Locked | GPS Error |
| --- | --- | --- | --- | --- |
| Off | off | flashing blue | solid blue | flashing purple |
| Armed | flashing green | flashing white | alternating blue/white | flashing purple |
| Running | solid green | alternating green/white | solid white | flashing purple |
| Error | flashing yellow | flashing yellow | flashing yellow | flashing red |

LED 2 (connection) is described in [hardware.md](hardware.md).

## 13. How to read codes together

- Signal code 57-61, 63-67 or 78, 79, 85, 86, 96, 97 plus an An Volt, An Temperature or ADIO code: one wiring problem on that pin. The help states the pairing for the signal
  codes only; for the E-throttle codes it is [assumed].
- Several An Volt low codes plus 72 or 74: the shared 5 V supply first, not the sensors [assumed].
- 69 or 70 plus 75: the plate did not follow, the controller went to its clamp [assumed]. Compare `E-Throttle 1 Motor DC` with TPS.
- 84 or 87 with an E-throttle code: read the bridge fault text before changing the throttle tuning [assumed].
- An engine that will not pass 1800 rpm: look for an E-throttle code [help: electronic_throttle_safety_fea].

## 14. Flaws to look for

- E-throttle still dead after "clear codes": the power cycle is missing (section 4).
- Car driven with `E-Throttle Mode` in `Setup Mode`: codes show but nothing shuts down (section 8).
- `Error High` at the rail or detection off on a sensor that is used for protection: an open wire on a Temp channel gives no code
  (section 5).
- `Mask` cells set for important codes such as 56, 62, 68, 77 (section 3).
- Code 68 expected from an oil pressure **sensor** without a source set for `Oil Pressure Switch` (section 7).
- Code 122 threshold at 100%: with a threshold of 90% the code warns before the limit (section 9).
- Lambda error 35 read as ECU fault 35 (`An Volt 9 below Error Low Value`) (section 11).

## 15. Not documented

- Fuel, ignition or boost reaction to a sensor code. The page gives the reaction only for the E-throttle; fallback values belong to
  the input settings, see [sensors.md](sensors.md).
- The order in which several codes flash, and which one the single CAN value carries.
- Whether an inactive code stays until it is cleared. `Fault Code Count` is described as "currently active", the event log page
  speaks of stored codes. Observed: in ECU Log 2024-03-22 code 60 is still shown 24 s after `Lambda 1 Status` reached 6,
  to the end of the usable log [web: sample-ecu-log-llg5]. A code in a log does not prove that the fault is present.
- Whether 120 shuts the throttle down.

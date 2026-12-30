# Link G4X and G5: electronic throttle control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Hardware: which ECU and which pins
- 2. Power supply and relay
- 3. Modes
- 4. How the target is formed
- 5. Target tables
- 6. Position control loop
- 7. Pedal sensors (APS)
- 8. Throttle sensors (TPS)
- 9. Automatic TPS calibration
- 10. Fault detection
- 11. Fault codes
- 12. Recovery after a fault
- 13. Second throttle
- 14. Values the help gives per throttle body
- 15. Plug-in ECUs
- 16. Setup order from the help
- 17. Runtime values to log
- 18. Reading a log
- 19. Flaws to look for
- 20. Firmware changes
- 21. Not documented

Idle through the throttle: [idle.md](idle.md). Torque requests: [torque.md](torque.md). Blips: [gearshift.md](gearshift.md).
Limits: [protection.md](protection.md). All fault codes: [fault-codes.md](fault-codes.md).
Wiring: [wiring.md](wiring.md), [wiring-outputs.md](wiring-outputs.md). Plug-in pins: [plugin-pinouts.md](plugin-pinouts.md).

## 1. Hardware: which ECU and which pins

| ECU | Internal H-bridge | Pairs for an external controller |
| --- | --- | --- |
| G4X and GT86/BRZ plug-in | Aux 9/10 (not on Storm X, Monsoon X, Atom X) | Aux 1/2, Aux 3/4 |
| G5 Voodoo Pro, G5 Core plug-ins | Aux 9/10 (bridge 1), Aux 11/12 (bridge 2) | Aux 1/2, Aux 3/4 |
| G5 Voodoo Neo 4, Neo 6 | Aux 3/4 (bridge 1), Aux 5/6 (bridge 2) | Aux 1/2, ADIO 1/2 |
| G5 Voodoo Pro V2 | Aux 1/2 (bridge 1), Aux 3/4 (bridge 2) | ADIO 1/2, ADIO 3/4 |

[help: auxiliary_outputs, ecu_status_runtimes]

- **Storm X has no internal bridge, although tables say so.** The output and status pages list Aux 9/10 for "All G4X" and
  for Storm [help: auxiliary_outputs, ecu_status_runtimes]. Against that: the header drawing has no Aux 9/10 pins
  [img: hmfile_hash_e5795e70.png], the guide lists Aux 1 to 8 only [pdf: stormx-quickstart-guide-2020-02-05 p3], the
  E-Throttle page wants an external controller on Monsoon and Storm [help: e-throttle], and two throttles need two external
  bridges on Storm, one on Xtreme or Fury [help: ecu_firmware_version_information]. The E-Throttle page omits Atom X.
- ADIO 1/2 on Neo 4 and Neo 6 works for an external throttle since G5 7.7.2 [help: ecu_firmware_version_information].
- Required: two throttle position and two pedal signals, 5V supplied, with different spans [help: e-throttle].
- The actuator must be a DC motor that drives the plate over its whole range. Some throttles can only be driven closed
  (traction control types) [help: e-throttle].
- Link external controller: three Aux outputs. `Signal 1` to the first of the pair, `Signal 2` to the second,
  `Enable` to the E-Throttle relay output; power from the main relay. LED: green enabled, red fault, off = no power
  or not enabled; newer units have none [help: external_electronic_throttle_c]. `Enable` is a signal: wire it straight to
  that output, without the relay of section 2 [img: hmfile_hash_bdc9194a.png]. It needs no high side output [assumed].
- Do not use a `GP H-Bridge` function for the intake throttle: one feedback signal, fewer checks [help: gphbridge].

## 2. Power supply and relay

- `E-Throttle Relay 1` (or `2`) selects the output that switches the bridge supply. The ECU drops this relay as part of
  its fault reaction, so it is part of the control, not an accessory [help: e-throttle_first_time].
- G4X: the `+14V Aux 9/10` pin must be fed through an external relay driven by that output; the wiring example uses a
  15 amp fuse [help: 14v_in] [img: hmfile_hash_60c5b931.png].
- G5: an internal circuit can cut the `V Ethrottle` supply. The pin may then be fed constantly, and the relay setting is
  `Internal` in the recommended scheme 1, or an output in scheme 2 [help: 14v_in, power_supplies].
- Vendor's order: no power on the bridge supply until the ECU is configured, because an unconfigured bridge can drive the
  plate hard open or closed [help: e-throttle].
- No relay output selected gives fault 121 and blocks both throttles [help: electronic_throttle_safety_fea].
- Toyota and Lexus bodies with a clutch: the clutch ground goes to an auxiliary output. Either that output is the
  `E-throttle Relay`, or it runs `Test (PWM)` at 250 Hz [help: e-throttle_first_time]: 50% duty
  [help: auxiliary_pin_settings], a permanent setting here, not a forgotten test. The body page asks for a native
  auxiliary channel (not an injection or ignition one) and switched 12V [help: toyota_clutched_e-throttle_wiring].
- Nissan VQ35: drive the relay from an output without a flywheel diode (spare ignition or injection), to prevent back
  feeding [help: nissan_vq35_e-throttle_wiring].

## 3. Modes

`E-Throttle Mode` [help: e-throttle_first_time]

| Option | Control | Fault reaction |
| --- | --- | --- |
| `OFF` | off | none; settings hidden |
| `ON` | on | full: shutdown and RPM limit |
| `Setup Mode` | on | codes are shown, but no shutdown and no RPM limit |
| `Disabled` | off | off; tables stay allocated and settings visible |

[help: e-throttle_first_time, electronic_throttle_safety_fea]

- Most settings can be changed only in `Setup Mode` or `Disabled` [help: e-throttle_first_time].
- `Setup Mode` is for an engine that is not running. A throttle that works there proves little, because the mode uses only
  a minimum of feedback signals [help: electronic_throttle_control_tr]. A tune shown with `Setup Mode` is not finished.
- Codes in `Setup Mode` exist since G4X 6.19.37 [help: ecu_firmware_version_information]. The text for the older
  behaviour ("safety features disabled") still stands in the help.
- `When Stalled`: `Run Throttle` controls at 0rpm; `Quiet Throttle` does not operate at 0rpm. Shown on E-Throttle 1,
  valid for both [help: e-throttle_first_time]. With `Quiet Throttle` a pedal test with the engine off shows no
  movement, which is not a fault.

## 4. How the target is formed

`E-Throttle 1 Target` = table value plus trims [help: ethrottle_runtimes]. What acts on the throttle:

| Source | Action |
| --- | --- |
| Target table (active one) | base |
| Torque management | `Trq. Red. Ethrottle Trim` reduces the target after boost has reached its minimum duty [help: torque_management] |
| Idle control on the throttle | overrides the target; the runtime still shows table plus trims [help: ethrottle_runtimes]. One log differs, see below |
| Anti-lag or cyclic idle with `ISC Override` ON | the override table alone sets the position [help: antilag_with_electronic_throt] |
| Gear shift blip, `Blip Output` = `E-Throttle` | the blip table value is the target, not a trim; 0% has no effect [help: gear_shift_control_settings, gear_shift_runtimes] |
| Cruise control | controls the plate to hold speed [help: cruise_control] |

- Idle, observed in ECU Log 2024-02-8 (Voodoo Pro, 7.2.5), pedal at 0.1%: the target holds 21.0% for almost 2 s after
  400 RPM, then falls at 2.5%/s (16.6% at the stall) and is 21.0% again at the next cranking; the plate follows
  [web: sample-ecu-log-llg5]. It looks like the idle startup offset and decay inside the target [assumed].
- Fuel, ignition and limiter functions see `TPS (Main)`. Overrun fuel cut uses `APS (Main)`, and both when cruise is
  used [help: overrun_fuel_cut_settings, analog_inputs]. The idle lockout uses `APS (Main)` [help: idle_lockouts].

## 5. Target tables

- Up to three tables: `Active Tables`. `Table2 Activation` and `Table3 Activation` choose the inputs. With both active,
  table 3 is used [help: e-throttle_first_time]. No interpolation between tables is documented, unlike boost.
- Axes: usually `APS (Main)` on Y and engine speed on X; any parameter is possible. Cells 0% (closed) to 100% (open)
  [help: e-throttle_first_time].
- With RPM columns 7000 and 7200, everything up to 7000 uses the first column, and between them values are interpolated
  [help: e-throttle_first_time]. Holding the last column above 7200 is [assumed].
- The help's example has only the columns 7000 and 7200, 100% falling to 10% at full pedal
  [img: hmfile_hash_be634b15.png]. It softens the approach to the rev limit; the help notes that it can add turbo lag
  [help: e-throttle_first_time].
- The 0% APS row should be 0% when idle uses the throttle ([idle.md](idle.md) section 11) [help: e-throttle_first_time].
- Start with a 1:1 table until the position loop is tuned [help: e-throttle_first_time].
- Torque based setup: `APS (Main)` goes on the driver torque request table, and `Overall Torque Request` (Nm) replaces
  `APS (Main)` on the target table axis. Torque increases (downshift blips from a TCU) only work this way
  [help: torque_management, torque_management_setup]. In such a tune the axis is in Nm; do not read it as pedal.

## 6. Position control loop

| Setting | Meaning | Vendor's typical |
| --- | --- | --- |
| `PWM Output` | the output pair; marked `Internal` or `External` | - |
| `PWM Frequency` | no effect with an external controller | 500Hz to 1kHz |
| `Proportional Gain` | on the error | 7.00 |
| `Integral Gain` | on the accumulated error | 0.145 |
| `Derivative Gain` | on the change of error | 25.00 |
| `Max Clamp` | highest motor duty | 90% |
| `Min Clamp` | lowest motor duty (closing) | -90% |
| `Deadband` | below this error P and I do not act; D still does | default 0 |
| `E-Throttle X Feed Forward Table` | duty added from the target position | - |

[help: e-throttle_first_time]

- Motor duty is signed: positive opens, negative closes [help: ethrottle_runtimes].
- **Clamps are also fault thresholds.** Duty at or beyond a clamp for the `Fault Delay` raises 69 or 70
  [help: ecu_fault_codes]. A tight clamp makes a slow throttle and an earlier fault.
- Feed forward: move the throttle to several positions, note the holding duty, set the axis, enter the values. It helps
  most around the spring's rest point and with strong return springs. Battery voltage changes the duty needed, so
  values taken with the engine off are high for running [help: e-throttle_first_time]; the direction (less duty at
  higher voltage) is [assumed].
- Direction: change the `Active State` of the **first** output of the pair, or swap the motor wires, not both
  [help: e-throttle_first_time, electronic_throttle_tps_setup].
- The external controller sets its own PWM frequency [help: e-throttle_first_time].
- The PID terms can be watched live: `PID Setup` view, `E-Throttle 1`. E-Throttle 2 is not in its list [help: pid_setup].

## 7. Pedal sensors (APS)

- `APS (Main)` is the request, `APS (Sub)` only verifies it [help: e-throttle_aps_setup].
- `APS (Main) Source` must be the signal that changes over the full travel. A sub signal may stop changing early
  (Toyota, Lexus). Swapping them is wrong [help: e-throttle_aps_setup].
- `APS (Sub) 100%`: the **main** percent at which the sub stops rising, typically 60 to 70% for those sensors; 100% for
  linear sensors [help: e-throttle_aps_setup].
- Calibration: `APS Calibration` with `E-Throttle 1` in `Setup Mode`, or typed volts in `APS (Main) Closed`,
  `APS (Main) Open`, `APS (Sub) Closed`, `APS (Sub) Open` [help: e-throttle_aps_setup].
- CAN Analog or Math Block source: the value is used directly and must run 0 to 100; the voltage settings have no
  effect. For 0.1% steps send 0 to 1000 with a divider of 10 [help: e-throttle_aps_setup].
- Voltage limits per channel: `Error Low` and `Error High`, typical 0.1 V and 4.9 V. They may sit closer to the working
  range: for a 1.0 to 4.2 V sensor, about 0.8 V and 4.4 V [help: e-throttle_aps_setup]. A CAN Analog faults after 2s or
  more without a value [help: ecu_fault_codes].
- Pedal volts from the help: Bosch 0 280 755 051 main 0.67 to 3.99 V, sub 0.34 to 2.21 V, sub 100% = 100%
  [help: bosch_e-throttle_wiring]; Toyota (3S-GTE, 1UZ-FE) main 0.55 to 4.26 V, sub 2.30 to 4.99 V
  [help: toyota_clutched_e-throttle_wiring].
- **Toyota sub tracks end above the typical 4.9 V `Error High`**: 4.99 V on pedal and plate of the clutched body,
  about 5 V on the 3UR-FE plate [help: toyota_clutched_e-throttle_wiring] [img: hmfile_hash_df30fe1c.png]. The sub
  is flat from `TPS (Sub) 100%` on, so it stays over 4.9 V for the last third of travel: code 79 (plate) or 86
  (pedal), shutdown, 1800rpm. The help gives no value; above 4.99 V only 5.00 V is left, the sensor supply, and then
  that input has no high detection ([sensors.md](sensors.md) section 5) [assumed].

## 8. Throttle sensors (TPS)

- `TPS (Main)` is the position; `TPS (Sub)` verifies it. Throttle 2 uses `TPS 2 (Main)` and `TPS 2 (Sub)`
  [help: electronic_throttle_tps_setup].
- Settings mirror the pedal: `Source`, `Closed`, `Open` for each, and `TPS (Sub) 100%` with the same meaning
  [help: electronic_throttle_tps_setup].
- A falling signal is normal: enter a closed voltage above the open voltage (see section 14).
- `Error Value`: the TPS percent used while the input is in fault. It matters for fuel and ignition only; the throttle is
  shut off at once in that state [help: electronic_throttle_tps_setup].
- With an E-Throttle the TPS settings sit in the E-Throttle folder, not in the analog inputs [help: analog_inputs].

## 9. Automatic TPS calibration

About 15 seconds; `TPS Calibration` in the Throttle Position Sensor window, or `ECU Controls`, `TPS Setup`
[help: electronic_throttle_tps_setup]. Needs `Setup Mode`; one page also allows `Disabled`
[help: electronic_throttle_tps_setup, tps_setup]. The engine must be at 0 rpm (error 17) [help: ethrottle_runtimes].

Sequence: check settings; raise closing duty until the plate moves; extra push; store closed values; release; the same
for open; release and watch where the spring brings the plate [help: electronic_throttle_tps_setup].

| `TPS Cal Status` | Cause |
| --- | --- |
| `Error 1` | relay output not set |
| `Error 2` / `Error 3` | TPS (Main) / TPS (Sub) source not set |
| `Error 5: No TPS (Main) movement` | a duty clamp was reached without movement: sensor, motor wiring, error limits, reversed polarity against the stop, or clamps too small |
| `Error 6` / `Error 7` | main / sub moved less than 1V between closed and open |
| `Error 10` / `Error 11` | TPS (Sub) / TPS (Main) analog input in fault |
| `Error 14` | `PWM Output` not set |
| `Error 15` | bridge configuration problem |
| `Error 16: H-Bridge polarity is reversed` | rest position is nearer to open than to closed |
| `Error 17` | engine running |

[help: ethrottle_runtimes, electronic_throttle_tps_setup]

- These numbers belong to the calibration only; they are not ECU fault codes [help: electronic_throttle_tps_setup].
- Error 16 judges by the sprung position. A body that really rests nearer to open would be reported wrongly [assumed].
- `TPS (Sub) 100%` is set by the routine since G4X 6.20.15 [help: ecu_firmware_version_information].

## 10. Fault detection

- Active all the time in `ON`. Any E-Throttle fault shuts the system down and applies a **1800rpm limit**
  [help: electronic_throttle_safety_fea]. The plate returns to its sprung position [help: electronic_throttle_tps_setup].
- Comparison faults use counters. The three accumulators rise while the difference is **greater than 6%** and fall when it
  is 6% or less. 100% trips the code. 6% means percent of full travel, not of the present value
  [help: ecu_fault_codes, ethrottle_runtimes].

| Accumulator | Compares | Code |
| --- | --- | --- |
| `APS Error Accumulator (%)` | `APS (Main)` and `APS (Sub)` | 77 |
| `TPS Error Accumulator (%)` | `TPS (Main)` and `TPS (Sub)` | 76 |
| `TPS/Target Error Accumulator (%)` | `TPS (Main)` and `E-Throttle 1 Target` | 75 |
| `TPS 2 Error Accumulator (%)` | `TPS 2(Main)` and `TPS 2(Sub)` | 98 |
| `TPS 2/Target Error Accumulator (%)` | `TPS 2(Main)` and `E-Throttle 2 Target` | 95 |

[help: ethrottle_runtimes, ecu_fault_codes]

- `Fault Delay` (default 1s) sets how fast they rise, for both throttles [help: e-throttle_first_time, ethrottle_runtimes].
  The delay of codes 69 to 72 also counts up in fault and down out of it [help: ecu_fault_codes], so repeated short errors
  add up and can trip sooner than one full delay [assumed: stated for the GP H-bridge counter, help page `gphbridge`].
- Fault delays below 1s did not work properly before G4X 6.29.5 / G5 7.6.5 [help: ecu_firmware_version_information].
- A peak of 40% in an accumulator is a warning with no code set: the tune or the sensor pair is close to a shutdown.
- Two bad sensors with equal errors, or one calibration error that shifts both, do not show in the comparison.

## 11. Fault codes

| Code | Name | Condition |
| --- | --- | --- |
| 69 / 70 | E-Throttle 1 Max / Min %DC Limit | duty at or beyond the clamp longer than `Fault Delay` |
| 71 | Internal H-Bridge Supply Error | bridge supply 7.0V or less longer than `Fault Delay` |
| 72 / 116 | Analog 5V Supply Error - E-Throttle / E-Throttle 2 | sensor supply 4.9V or less longer than `Fault Delay` |
| 75 / 95 | E-Throttle 1 / 2 TPS / Target Error | accumulator 100% |
| 76 / 98 | TPS / TPS 2 main and sub tracking Error | accumulator 100% |
| 77 | APS(main) / APS(sub) tracking Error | accumulator 100%; stops both throttles |
| 78 / 79 | TPS(Main) / TPS(Sub) Fault | input is or was outside its error limits |
| 84 / 87 | Internal H-Bridge 1 / 2 Fault | see the bridge status |
| 85 / 86 | APS(Main) / APS(Sub) Fault | input outside its limits, or CAN Analog silent for 2s; stops both |
| 93 / 94 | E-Throttle 2 Max / Min %DC Limit | as 69 / 70 |
| 96 / 97 | TPS 2 (Main) / (Sub) Fault | as 78 / 79 |
| 120 | Ethrottle Control Error | control loop runs slower than expected; processor load |
| 121 | Ethrottle No Relay Selected | relay output not set, on either throttle |

[help: ecu_fault_codes, electronic_throttle_safety_fea]

- 71 with two internal bridges affects both throttles [help: electronic_throttle_safety_fea].
- 67 (TPS Signal Error) is the same input fault without an E-Throttle; 78 appears only with one
  [help: ecu_fault_codes]. An analog channel code (An Volt x above or below its error value) normally comes with 78, 79,
  85, 86 and names the pin; that channel code needs more than one second [help: ecu_fault_codes].
- 5V: the normal range is about 4.9 to 5.1 volts [help: ecu_fault_codes], so the trip point of 72 is at its edge. A
  loaded sensor supply can shut the throttle down with healthy sensors [assumed].
- 120 is missing from the safety page's list, which does not say if it shuts the throttle down.
- `Internal H-Bridge 1 Fault` / `2 Fault` texts: `Over-temperature shutdown`, `Thermal Warning`,
  `Over-current - current limit has been activated`, `Open load`, short circuit to ground or power per output
  [help: ecu_status_runtimes].

## 12. Recovery after a fault

- A shutdown lasts until the ECU power is cycled **or the mode is changed** [help: electronic_throttle_safety_fea]. The
  fault code and troubleshooting pages name only the power cycle [help: ecu_fault_codes, electronic_throttle_control_tr].
- Clearing the codes does **not** restart the throttle, by design [help: electronic_throttle_control_tr].
- Codes are stored permanently until cleared [help: e-throttle_first_time]. So a code in PCLink may be old, and a missing
  code after clearing does not mean that the throttle runs again. Check `E-Throttle 1 Motor DC`.
- Pedal above 80% for 10s after ignition on, engine stopped, clears the codes [help: ecu_fault_codes]. A long pedal check
  at key-on can therefore erase evidence.

## 13. Second throttle

- Since G4X 6.20.15 [help: ecu_firmware_version_information].
- `Target Table` on E-Throttle 2: `E-Throttle 1 Target` follows throttle 1; `E-Throttle 2 Target` uses own tables, with the
  same count and activation inputs as throttle 1 [help: e-throttle_first_time].
- **With its own tables throttle 2 gets no trims**: idle, gear shift, torque management and cruise do not move it
  [help: e-throttle_first_time]. For a V engine with two bodies use `E-Throttle 1 Target`.
- `Active Tables`, activations, `When Stalled`, `Fault Delay` are shown only on throttle 1 and apply to both
  [help: e-throttle_first_time].

## 14. Values the help gives per throttle body

Vendor's starting points, clamps are +/- duty. The Hz column has no effect with an external controller (section 6).

| Body | P | I | D | Deadband | Clamp | Hz |
| --- | --- | --- | --- | --- | --- | --- |
| Bosch 0 280 750 473 (82 mm), 474 (74 mm), 150 (54 mm) | 4.00 | 0.080 | 50.00 | - | - | 10,000 |
| GM | 7.00 | 0.051 | 35.00 | 0.1% | 90 | 500 |
| BMW M52 (VDO) | 8.00 | 0.102 | 30.00 | 0.2 | 90 | 500 |
| Dodge Ram (VDO) | 7.00 | 0.137 | 30.00 | 0.1 | 100 | 500 |
| Ford BA Falcon | 7.00 | 0.148 | 35.00 | 0.2 | 90 | 500 |
| Honda K20 (GMB6A) | 8.00 | 0.031 | 60.00 | 0.1 | 80 | 500 |
| Honda L15A (GMD5D) | 7.00 | 0.031 | 40.00 | 0.1 | 80 | 500 |
| Mazda RX8 | 7.00 | 0.031 | 40.00 | 0.1 | 100 | 500 |
| Mitsubishi EVO X | 8.00 | 0.142 | 35.00 | 0.2 | 90 | 500 |
| Toyota clutched (3S-GTE, 1UZ-FE) | 8.00 | 0.121 | 60.00 | 0.2 | 95 | 500 |

[help: bosch_e-throttle_wiring, gm_throttle_body, bmw_m52_vdo_e-throttle_wiring, dodge_ram_vdo_e-throttle_wiring,
ford_ba_falcon_e-throttle_wiring, honda_k20_e-throttle_wiring, honda_l15a_e-throttle_wiring, mazda_rx8_e-throttle,
mitsubishi_evo_x_e-throttle_wiring, toyota_clutched_e-throttle_wiring]

| Body | Main closed / open V | Sub closed / open V | `TPS (Sub) 100%` |
| --- | --- | --- | --- |
| Bosch, as above | 0.55 / 4.40 | 4.44 / 0.59 | 100% |
| BMW M52 (VDO) | 4.52 / 0.29 | 0.48 / 4.70 | 100% |
| Ford BA Falcon | 3.80 / 1.65 | 1.38 / 3.84 | 67% |
| Mazda RX8 | 1.442 / 4.238 | 0.552 / 4.018 | 100% |
| Mitsubishi EVO X | 0.53 / 4.42 | 4.47 / 0.52 | 100% |
| Toyota clutched | 0.29 / 3.92 | 1.93 / 4.99 | 68.5% |

[help: bosch_e-throttle_wiring, bmw_m52_vdo_e-throttle_wiring, ford_ba_falcon_e-throttle_wiring, mazda_rx8_e-throttle,
mitsubishi_evo_x_e-throttle_wiring, toyota_clutched_e-throttle_wiring]

## 15. Plug-in ECUs

| Plug-in | Outputs | `E-Throttle Relay` |
| --- | --- | --- |
| Audi TT | Aux 9/10 | Aux 8 |
| BMW Mini R53 | Aux 9/10 | none in hardware; sample map uses unconnected Aux 7 |
| Nissan 350Z | Aux 9/10 | Aux Ignition 7 |
| Nissan Patrol Y61 TB48 | Aux 9/10 (second: Aux 11/12) | Aux Ignition 8 |
| Subaru WRX V10 | Aux 9/10 | Aux Ignition 8 |
| Toyota Altezza SXE10 | Aux 9/10 | Aux 7 |
| Toyota GT86 / BRZ | Aux 9/10 | Aux 11 |
| Honda DC5, JZX90, MX5 NB | Aux 9/10, expansion | Aux 16 |
| JZX100 | Aux 9/10, expansion | Aux 15 |
| Honda S2000 AP1 | Aux 9/10, expansion | Aux 6 |
| Nissan GTS/GTR board V1.7 on, SR short header V1.8 on | Aux 9/10, expansion | Aux 12 |
| Subaru V5-6 board V1.4 on | Aux 9/10, own plug | not stated |
| Subaru V7-9, EVO 4-8, EVO 9, Supra | Aux 9/10, expansion | any output; it has no effect |

[help: audi_tt_e-throttle, bmw_mini_cooper_s_r53_e-throttle, nissan_350z_e-throttle, tb48_pnp_e-throttle,
subaru_v102_e-throttle, toyota_altezza_sxe10_e-throttle, gt86_e-throttle, k20dc5_e-throttle, jzx90_ethrottle,
mx5nb1_mx5nb2_ethrottle, jzx100_e-throttle, s2000ap1_e-throttle, nissan_gtsgtr_e-throttle,
nissan_sr_short_header_e-throttle, subaru_v5-6_e-throttle, subaru_v7-9_e-throttle, mitsubishi_evolution_iv_-_viii_e-throttle,
mitsubishi_evolution_ix_e-throttle, toyota_supra_e-throttle]

- In the last row the bridge supply comes from the ECU's own power, so a shutdown cannot remove motor power through a relay
  [assumed: from the statement that the relay output has no effect]; the Mini has no relay either. Plug-ins without exposed
  Aux 9/10 need an external controller on Aux 1/2 or 3/4; the help has one page per ECU [help: ethrottle_output_plugin].

## 16. Setup order from the help

Menu: `Electronic Throttle`, `E-Throttle 1`, `E-Throttle 1 Setup` [help: tps_calibration].

1. Remove the bridge supply relay before the first power up. Set `Setup Mode`, `PWM Output`, relay output, clamps.
2. Target table; APS sources and calibration; TPS sources. Fit the relay and watch the plate.
3. `TPS Calibration`. Fix polarity through the active state if error 16 appears.
4. Tune the loop. Set `ON`, clear the codes, check that none return. Store with F4.

[help: e-throttle_first_time, tps_calibration]

## 17. Runtime values to log

`APS (Main)`, `APS (Sub)`, `TPS (Main)`, `TPS (Sub)`, `E-Throttle 1 Target`, `E-Throttle 1 Active Table`,
`E-Throttle 1 Motor DC`, `TPS Cal Status`, the accumulators of section 10; for a second body `TPS 2(Main)`, `TPS 2(Sub)`,
`E-Throttle 2 Target`, `E-Throttle 2 Motor DC` [help: ethrottle_runtimes].

- Add `Idle Position`, `Idle Status`, `Trq. Red. Ethrottle Trim`, `5V Out`, `Batt Voltage`, `MAP`,
  `Internal H-Bridge Supply` (in logs `Aux 9/10 Supply`), `Pre-Throttle Pressure`, `Throttle Differential Pressure` (since G4X 6.30.2 / G5 7.7.2) and `E-Throttle Limit`
  [help: ecu_status_runtimes, analog_runtimes, limit_runtimes, ecu_firmware_version_information].
- The TPS runtime text speaks of a pedal; the value is the plate. There is no E-Throttle status runtime with text states
  in the help [help: ethrottle_runtimes].

## 18. Reading a log

- 1800rpm ceiling with cuts and `E-Throttle Limit` active: shutdown. Find the accumulator or duty that reached its limit
  in the second before; the first event is the cause and later codes are results [assumed].
- `Motor DC` at a clamp with the plate short of target: jammed plate, open motor circuit, low supply, or a clamp too low.
- Target moves, plate lags by more than 6% on fast pedal steps: accumulator pulses. Raise the gains or feed forward.
- Plate fine, target too low at full pedal: active table, RPM column, torque request axis or torque trim, not the motor.
- `TPS (Main)` differs from `E-Throttle 1 Target` only at idle: normal with idle on the throttle by the help (section 4).
- Sub and main agree low and part above about 65%: `TPS (Sub) 100%` or `APS (Sub) 100%` is wrong.
- High pressure difference across the plate can load the motor on boost lift-off [assumed]; compare
  `Throttle Differential Pressure` with `Motor DC`.

## 19. Flaws to look for

- `Setup Mode` left in a tune that is driven.
- Works in `Setup Mode`, shuts down in `ON`: sub signals, 5V supply or relay (sections 3 and 10).
- `Error High` at 4.9 V with a Toyota sub track of 4.99 V (section 7), or limits so wide that a broken wire is not seen.
- `TPS (Sub) 100%` at 100% on a Toyota type sensor, or main and sub swapped.
- Clamps at 80% on a stiff throttle: codes 69 and 70 in place of slow movement.
- Target above 0% at 0% APS with idle on the throttle.
- Throttle 2 of a V engine on its own tables: at idle, blips and torque cuts only one bank moves.
- `Overall Torque Request` on the axis with torque management off: the driver request is 0Nm and the throttle stays in
  the lowest row [help: torque_management_runtimes].
- Typical gains kept on a body that needs others: the Bosch entry runs P 4.00, D 50.00 at 10,000Hz.

## 20. Firmware changes

| Version | Change |
| --- | --- |
| G4X 6.19.37 | error accumulators; codes shown in `Setup Mode` |
| G4X 6.20.15 | second throttle; `TPS (Sub) 100%` in the automatic calibration |
| G4X 6.21.12, 6.22.13 | fixes: target dip on entering anti-lag or cyclic override; anti-lag setting throttle to 0% |
| G4X 6.24.370 / G5 7.1.370 | feed forward tables |
| G4X 6.25.5 / G5 7.2.5 | `Deadband` |
| G4X 6.29.5 / G5 7.6.5 | fault delay below 1s fixed |
| G5 7.7.2 | external throttle on ADIO 1&2 of Neo 4 and Neo 6 |

[help: ecu_firmware_version_information]

## 21. Not documented

- Priority between idle, anti-lag, blip, cruise and torque trim. Test: log `TPS (Main)` with two sources active.
- Which value the TPS/Target accumulator uses while idle or an override holds the plate: the text says
  `E-Throttle 1 Target`, which would count an idle opening over 6% as an error. Test: log it at a high idle.
- Units of the gains, loop rate, integral limit, ranges of settings.
- Cut type of the 1800rpm limit and whether it can be changed.

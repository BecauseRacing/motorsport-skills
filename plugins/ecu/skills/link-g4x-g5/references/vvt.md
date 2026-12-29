# Link G4X and G5: continuously variable valve timing

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents

- 1. Conditions and wiring
- 2. Cam Control Mode: preset or User Defined
- 3. Position and target: sign and reference
- 4. Lockouts and when control is off
- 5. Target tables
- 6. Cam sensor input and tooth calibration
- 7. Cam Angle Test
- 8. Solenoid output
- 9. PID and duty limits
- 10. Dual solenoid (VANOS)
- 11. User Defined setup order
- 12. Status texts
- 13. Diagnosis
- 14. Runtime values to log
- 15. Flaws to look for
- 16. Firmware changes that matter
- 17. Not documented

Settings per engine: [engines.md](engines.md), [engines-n-z.md](engines-n-z.md). On and off cam switching (VTEC
and similar) is a plain output: [outputs.md](outputs.md).

## 1. Conditions and wiring

- Closed loop PID control of up to four cams: inlet and exhaust on two banks [help: vvt_control, vvt_settings].
  "Selected" ECUs have it [help: vvt_control]; the generic wiring page says it does not apply to the **Atom**
  [help: generic_vvt_wiring].
- Before any VVT work: sensors wired with the right polarity, and `Trigger Offset` set with a timing light
  [help: vvt_settings]. Cam angles are measured against cylinder 1 TDC, so an offset error moves every cam reading.
- Cam sensors can only go to **`DI1` to `DI4` or `Trigger 2`** [help: vvt_settings, digital-inputs].

| Cam | Sensor (convention) | Solenoid (convention) |
| --- | --- | --- |
| Bank 1 inlet | `Trigger 2`, or `DI1` if sync comes from a separate sensor | Aux 1 |
| Bank 2 inlet | `DI2` | Aux 2 |
| Bank 1 exhaust | `DI3` | Aux 3 |
| Bank 2 exhaust | `DI4` | Aux 4 |

[help: vvt_settings, generic_vvt_wiring]. It is a convention for base maps and drawings; any pairing works.

- The ECU switches the solenoid **to ground**; the other side needs an ignition switched supply. Factory systems
  that switch 12 V must be rewired. No relay in the circuit, because it is fast PWM
  [help: vvt_settings, generic_vvt_wiring].
- Shielded cable to the cam sensors, wired like a trigger sensor [help: digital_input_wiring].
- Monsoon V3: `DI4` shares its pin with the knock input [help: monsoon_ecu_header_pinout].
- Aux 1 to 4 are half bridge pins on Voodoo Pro V2, and Aux 3 to 6 on Neo 4 and Neo 6 [help: output_limitations].
  The convention table is older than these ECUs: check the pin's drive type in [outputs.md](outputs.md).

## 2. Cam Control Mode: preset or User Defined

`VVT Control > VVT Setup > Cam Control Mode`: [help: user_defined_vvt_mode, vvt_settings]

- A **preset** fixes the banks and the variable cams and hides the tuning values. Cams that are not variable from
  the factory are hidden. The vendor strongly recommends a preset if one exists [help: vvt_control].
- `User Defined` opens everything, section 11.
- `PID Setup` (presets only): default values, or `Custom` to edit. In User Defined it is always custom and hidden
  [help: vvt_settings].

Presets named on the engine pages: `Holden V6 VVTi`, `Toyota 2NZ-FE`, `Toyota 1JZ`, `Toyota 1ZZ`,
`Toyota 1UZFE VVT`, `Toyota 2GR-FE`, `Toyota 1GR-FE`, `Toyota 3SGE`, `Toyota 3UR-FE VVTi`, `BMW S85 V10` (also on the S65
page), `BMW Dual Vanos S52`, `BMW S54 Dual Vanos`, `Honda K20 VTC`, `Nissan VQ35`, `Ford Raptor 6.2 V8`,
`Ford BA XR6 VTC`, `Ford Duratec VTC`, `MX5 VVTi`, `EVO 9 VVT`, `EVO 10 VVT`, `Renault Clio 3`, `Subaru AVCS EJ20`,
`Subaru AVCS EJ25`, `Subaru Quad AVCS`, `Subaru AVCS EZ30/36`, `Suzuki Swift VTC`. The pages are cited in
[engines.md](engines.md) and [engines-n-z.md](engines-n-z.md). The list in PCLink may be longer. Engine pages
call the setting `Cam Control System`. The Nissan VK56 (VVT) page uses `Holden V6 VVTi` [help: nissan_vk56_vvt];
the BMW S50B30 page leaves the mode blank [help: bmws50b30euro].

## 3. Position and target: sign and reference

- Position and target are degrees **advanced**. With both reference settings at 0: 0 = rest position, positive =
  advanced, negative = retarded [help: vvt_settings].

| Cam | Rest position | Usual target numbers |
| --- | --- | --- |
| Inlet | fully retarded | 0 to positive |
| Exhaust | fully advanced (typical) | 0 to **negative** |

[help: vvt_settings]

- More overlap = inlet number up **and** exhaust number further below zero.
- Crank or cam degrees: the cam angle test reads crankshaft degrees [help: vvt_settings]; the target tables are
  taken as crankshaft degrees too [assumed: compare with the known travel of the phaser].
- `Inlet Fully Retard Position` and `Exhaust Fully Advance Position` shift the numbers so that tables show the
  **lobe centre** [help: vvt_settings]:

| Setting | Enter | Table then shows |
| --- | --- | --- |
| `Inlet Fully Retard Position` | lobe centre at full retard, for example 108 deg ATDC | inlet lobe centre in deg **ATDC** |
| `Exhaust Fully Advance Position` | lobe centre at full advance, for example 109 deg BTDC | exhaust lobe centre in deg **BTDC** |

- The lobe centre must be measured on the engine, not taken from the cam card [help: vvt_settings].
- Exhaust numbers with an offset are consistent: 109 BTDC with 30 deg retard is 109 - 30 = 79, both as a sum and as a
  lobe centre. A **smaller** number is more retard.
- **Inlet numbers with an offset are contradictory in the help** [help: vvt_settings]. Example: setting 108, cam
  advanced 30 deg. Read as "lobe centre ATDC" the table holds 108 - 30 = **78** and a smaller number advances.
  Read as "an offset to the relaxed position", "positive is advance", it holds 108 + 30 = **138** and a larger
  number advances. Do not pick one: ask for the setting and one `Position` reading against `Cam Angle #` or a
  measured lobe centre. The rest position reads 108 in both. Targets all at or above the setting point to the
  sum, all at or below to the lobe centre [assumed].
- Two tunes with different reference settings cannot be compared by their target tables. Convert first.

## 4. Lockouts and when control is off

| Lockout | Condition for control | Vendor's typical value |
| --- | --- | --- |
| `RPM Lockout` | speed above the value; has hysteresis (size not given) | 500 (on at idle) to 1500 rpm (off at idle) |
| `ECT Lockout` | coolant above the value | 20 to 50 deg C |
| `Startup Lockout` | engine has run (> 400 rpm) longer than the value | 5 s |

[help: vvt_settings]

- During a lockout the cams are not controlled and sit in the relaxed position. The target table has no effect,
  whatever it shows [help: vvt_settings].
- Some engines cannot run VVT below about 1500 rpm [help: vvt_control]: oil pressure and, with reluctors, the
  signal are too low.
- Control also stops on a cam signal error and during the cam test [help: vvt_control_runtimes]. With control off
  the cam should fall back to rest [assumed: the help says so for lockouts only], so fuel and timing tables tuned
  with cam movement no longer fit. The help lists no fault code for cam errors [help: ecu_fault_codes].
- The step at the `RPM Lockout` should fall where the target is still 0, or the airflow jumps when control starts.

## 5. Target tables

- Up to **3 inlet and 3 exhaust** tables: `Active Inlet Tables`, `Active Exhaust Tables` set the number;
  `Inlet Table 2 (or 3) Activation` and `Exhaust Table 2 (or 3) Activation` select the switching input
  [help: vvt_settings].
- One inlet and one exhaust target serve **both** banks. There is no target per bank in the help.
- `Active Inlet/Exhaust Table` shows the table in use [help: vvt_control_runtimes].
- Which table wins if both activations are true is not stated.
- Axis rules: [tables.md](tables.md). If the VVT tables use another load axis than the fuel table, a cam step can
  meet a fuel cell that was tuned with a different cam position. With a second table active, the fuel table needs
  its own correction.

## 6. Cam sensor input and tooth calibration

| Setting | Meaning |
| --- | --- |
| `Cam Sensor Input` | `DI1` to `DI4` or Trigger 2, per cam. OFF for a cam that is not variable |
| pull-up of the DI | typically ON for Hall, OFF for reluctor |
| `Active Edge` | reluctor: **always `Falling`**; Hall: either. A wrong edge shifts the tooth offsets |
| `Tooth Count` | teeth on the cam wheel; filled by `Calibrate` |
| `Tooth Offsets` table (inlet or exhaust, bank 1 or 2) | absolute angle of each tooth against cylinder 1 TDC, filled by `Calibrate` |
| `Inlet/Exhaust Advance/Retard Tooth Tolerance` | User Defined only: range around rest in which a tooth is accepted; outside it the `Signal` status shows an error |
| `Filter` | smooths the position; recommended **4 to 6**. More filter = more delay, can make the loop unstable |

[help: vvt_settings]

- Reluctors on a DI may not work well at low speed [help: vvt_settings]. A DI switches on at 1.8 V and off at 1 V
  [help: digital-inputs] and has no arming table, so `RPM Lockout` must stay above the speed where the signal is
  large enough.
- The Toyota 2GR-FE cam sensor often needs an external 2.2 kohm pull-up to +5 V, with the ECU pull-up OFF
  [help: toyota_2gr-fe_cam].
- A cam on Trigger 2 gets trigger arming and filtering from the trigger settings: [trigger.md](trigger.md).
- `Tooth Count` 0 is allowed since G4X 6.15.14, and up to 16 teeth since G4X 6.16.15
  [help: ecu_firmware_version_information].
- No tooth of a VVT cam may cross the trigger 1 `Sync Tooth` over its travel [help: trigger_setup].
- Example Subaru without exhaust AVCS on a map for four cams: set the exhaust `Cam Sensor Input` to OFF and
  `PWM Output` to None, otherwise errors appear [help: wrx11_baseconfig].

## 7. Cam Angle Test

`Cam Angle Test` shows each tooth angle of one cam, or calibrates all [help: vvt_settings]:

- **`Calibrate`** measures all cams and fills `Tooth Count` and `Tooth Offsets`. Recommended over manual entry.
- A single cam option shows the tooth positions in crankshaft degrees **ATDC** of cylinder 1 as `Cam Angle #1`
  and up.
- It runs only above `RPM Lockout` and `ECT Lockout`; below them the status is `CAM Test - Hold RPM or ECT`
  [help: vvt_settings, vvt_control_runtimes].
- During the test cam control is off (`OFF: CAM Test Running`) [help: vvt_control_runtimes], so the cams should
  rest at their base position and the offsets are taken there [assumed]. A phaser that does not return fully
  (worn lock pin, sticking solenoid) spoils the calibration.
- Repeat it (`Calibrate`) after: a change of `Trigger Offset`, trigger mode, cam sensor edge, cam belt or chain
  work, cam wheel change.
- Turn the test off after use, or control stays off.
- The tooth angles spread over the 720 deg cycle, but the default display range in PCLink is only -50 to 50 for
  `Cam Angle #1` and 0 to 100 for `#9` to `#16` [pclink: DefaultParameterConfig.rtcr]. Read the number, not the
  bar.

## 8. Solenoid output

| Setting | Notes |
| --- | --- |
| `PWM Output` | the auxiliary output for the cam |
| `PWM Close Output` | only with `Valve Type` = `Dual Solenoid`: the solenoid that returns the cam |
| `PWM Frequency` | typically 250 to 300 Hz [help: vvt_settings]. Engine pages: 250 or 300 Hz for the rest; BMW S52 and S54 50 Hz, BMW S62 100 Hz [help: bmws52, bmws54, bmws62] |
| `Voltage Compensation` | corrects duty for battery voltage away from **14 V**, still inside the DC clamps [help: vvt_settings]; On/Off since G4X 6.18.8 [help: ecu_firmware_version_information] |

- With voltage compensation switched on or off, the duty that holds the cam changes at any voltage other than 14
  V: check `Base Duty Cycle` again.

## 9. PID and duty limits

Visible with `PID Setup` = `Custom` or in User Defined [help: vvt_settings]:

| Setting | Meaning |
| --- | --- |
| `Control Algorithm` | which cam's values this cam uses. Pair both inlets to `Inlet Bank 1` and both exhausts to `Exhaust Bank 1`; the bank 2 values are then hidden and without effect. Each cam is still controlled on its own |
| `Base Duty Cycle` | duty before any gain; only `Single Solenoid` |
| `Proportional Gain`, `Integral Gain`, `Derivative Gain` | larger number = more gain |
| `Min & Max DC Clamp` tables | lowest and highest duty over **coolant temperature** |
| `Cold Temperature Gain Compensation` | adds % of the P gain per deg C below **80 deg C**: 1 %/deg C at 40 deg C = +40 % |

- `Base Duty Cycle` should be the duty at which the cam holds its position. If it is wrong, the integral must
  carry the error, and the cam moves at the moment control starts.
- The cold compensation text names the proportional gain only [help: vvt_settings].
- The clamp is the hard limit: a `Solenoid` value that sits at the clamp while `Position` is off target means no
  control reserve. Look at the clamp for that coolant temperature first, then at oil pressure and the solenoid.
- `PID Setup` in PCLink (a separate tuning window, not the setting) shows live values for one cam:
  `Feed Forward`, `Proportional`, `Integral`, `Derivative`, `Max Integral`, `Min Integral` [help: pid_setup].

Tuning order (general method [assumed]; the effect of each gain agrees with [help: pid_control]; single
solenoid): hold steady warm speed, find `Base Duty Cycle` that keeps the cam still with zero I and D; raise P
until it just oscillates, then halve; add I until steady error goes; D only if a step overshoots. Then set clamps
a little outside the duties seen, per temperature.

## 10. Dual solenoid (VANOS)

`Valve Type`: single solenoid (most engines) or `Dual Solenoid` with one valve to advance and one to retard:
[help: vvt_settings]

- Two auxiliary outputs per cam. `PWM Output` works while the calculated duty is positive; `PWM Close Output`
  when it falls **below 0**. So the `Min DC Clamp` table must hold **negative** values, or the cam can never be
  driven back [help: vvt_settings].
- `Base Duty Cycle` does not exist here [help: vvt_settings].
- Since G4X 6.24.370 and G5 7.1.370 dual solenoid systems go to "full bleed" in lockout with the engine running
  [help: ecu_firmware_version_information]. The duty of each solenoid in that state is not given.
- BMW S50: the plugs of the solenoids contain diodes; replace the plugs. S54: remove the four diodes in the VANOS
  module, and pins 2 and 5 of its connector must get 12 V key-on instead of ground [help: bmw_vanos_solenoids].
- S62: also has diodes; the test car kept them and used a Link Razor PDM for high side PWM over CAN [help: bmws62].
- VANOS came with G4X 6.16.15 [help: ecu_firmware_version_information].

## 11. User Defined setup order

[help: user_defined_vvt_mode]

1. `Cam Control Mode` = `User Defined`; `Number of Banks` 1 or 2; `Variable Cams Bank 1` / `2` = `Inlet`,
   `Exhaust` or `Inlet & Exhaust`.
2. Sensor input and PWM output with frequency per cam.
3. `RPM Lockout` and `ECT Lockout`.
4. **All target tables to 0.**
5. Reference positions now, if you want lobe centre numbers.
6. Tooth tolerance = the end points of the cam travel.
7. `Calibrate`.
8. Fill the targets; adjust base duty and PID.

The page says it works only with **one solenoid per cam**, but the BMW S62 page sets `User Defined` together with
`Dual Solenoid` [help: user_defined_vvt_mode, bmws62]. The S62 page belongs to the newest firmware, so the older
sentence is probably out of date.

## 12. Status texts

`Inlet/Exhaust Bank 1/2 Signal`: [help: vvt_control_runtimes]

| Text | Meaning | Look at |
| --- | --- | --- |
| `Ok` | no fault | |
| `No Signal` | no cam pulses | wiring, pull-up, input |
| `Error: N Cam Pulse` | pulse N not at the expected angle | offsets, edge, tolerance, jumped belt |
| `Error: Missing Pulses` | fewer than `Tooth Count` | weak signal, count |
| `Error: Extra Pulses` | more than expected | noise, wrong count, both edges |
| `Error: Cannot Sync` | first pulse after TDC not where expected | calibration, trigger offset |
| `NA RPM Lockout` | off by rpm lockout | normal at low speed |
| `Error: Configuration` | settings do not fit | input, output, count |
| `Exhaust Retard Tooth Tolerance` | cam outside the allowed range | tolerance settings, real travel |

`Inlet/Exhaust Bank 1/2 Sys Status`: `OFF or RPM Zero`, `Active`, `RPM Lockout`, `ECT Lockout`,
`OFF: CAM Signal Error`, `OFF: CAM Test Running`, `CAM Test - Error`, `CAM Test - Hold RPM or ECT`,
`Startup Lockout` [help: vvt_control_runtimes].

The help names N as 1 to 8 and `Cam Angle #1-8`, while up to 16 teeth are possible and the parameter file has
`Cam Angle #1` to `#16` [help: vvt_control_runtimes] [pclink: DefaultParameterConfig.rtcr].

## 13. Diagnosis

1. `Sys Status` first. Not `Active`: the lockout or error named there is the cause.
2. `Signal` = `Ok` and `Err Counter` still? One or two errors at start are common; a rise while running is a
   fault, often the DI setup [help: vvt_control_runtimes].
3. `Position` at rest with target 0 must read 0 (or the reference value). If not: calibrate again after a check
   of the trigger offset.
4. Position good but target not reached: solenoid, oil or control numbers [help: vvt_control].

The patterns below are inference from how the loop works, not from the help [assumed].

| Pattern | Likely |
| --- | --- |
| position stays at rest, duty at max clamp | solenoid not wired or no supply, wrong output, no oil pressure, cam locked |
| position runs to the end stop and stays | base duty too high, or duty direction reversed (advance and retard ports) |
| slow approach, no overshoot | low P, max clamp too low, cold oil |
| steady oscillation around target | P or I too high, `Filter` too high (delay), air in oil |
| good warm, poor cold | clamp table cells for low ECT, cold compensation |
| one bank off by a constant, both `Ok` | belt or chain one tooth off, calibration done with a cam not at rest |
| all cams off by the same amount | `Trigger Offset` changed after calibration |
| errors only at high rpm | `Active Edge`, unshielded cable, too much filter on Trigger 2 |

- If one bank works and the other does not, and both use the same `Control Algorithm`, the numbers are the same: look
  at wiring, output, solenoid, oil supply and tooth offsets, not at the gains.
- MX5 NB2 plug-in with bottom board 04 or older: VVT does not work correctly, a hardware fault [help: mx5nb2_issues].

## 14. Runtime values to log

| Help name | Name in [pclink: DefaultParameterConfig.rtcr] |
| --- | --- |
| `Inlet Bank 1 Position`, `Target`, `Solenoid` | `Cam Inlet Bank 1 Position`, `Cam Inlet Bank 1 Target`, `Cam Inlet Bank 1 Solenoid` (same for bank 2 and exhaust) |
| `Inlet Bank 1 Signal`, `Sys Status`, `Err Counter` | `Inlet / LH Signal`, `Inlet / LH Sys Status`, `Inlet / LH Err Counter` |
| the same, bank 2 | `Inlet RH Signal`, `Inlet RH Sys Status`, `Inlet RH Err Counter` |
| the same, exhaust | `Exh / LH ...`, `Exh RH ...` |
| `Active Inlet/Exhaust Table` | `VVT Active Inlet Table`, `VVT Active Exh Table` |
| `Cam Angle #1` and up | `Cam Angle #1` to `#16` |

So LH = bank 1 and RH = bank 2 in older names [assumed from the pairing]. In one G4X CSV sample the names are
`Inlet Bank 1 Position` and so on, unit `deg Adv`, solenoid `%DC` [web: sample-pc-log-csv].

Units: position and target in degrees, solenoid in % duty [help: vvt_control_runtimes]. Add `Engine Speed`, load,
`ECT`, `Oil Pressure`, `Oil Temperature`, `Batt Voltage`, `Trig1 Err Counter`.

## 15. Flaws to look for

- Positive exhaust targets, or negative inlet targets, with both reference settings at 0: the cam is asked past
  its stop, the duty goes to the clamp, the integral winds up.
- Target beyond the phaser's travel.
- Large step between neighbouring target cells, or a target just above `RPM Lockout` that is far from 0.
- `RPM Lockout` below the speed where the reluctor on a DI gives a clean signal.
- `Min DC Clamp` not negative with `Dual Solenoid`.
- `Control Algorithm` of bank 2 set to itself with untuned default values.
- Reluctor cam input with `Rising` edge, or with the pull-up on.
- `Cam Angle Test` left on.
- `Trigger Offset` corrected without a new `Calibrate`.
- DI fuel pump driven by a variable cam with `VVT Cam Position` = `OFF` in the pump settings: the pump angle is
  then wrong whenever the cam moves [help: di_pump_control_settings]. See [fuel-extra-2.md](fuel-extra-2.md).
- Fuel table tuned before the cam targets were final.

## 16. Firmware changes that matter

[help: ecu_firmware_version_information]

| Firmware | Change |
| --- | --- |
| G4X 6.16.15 | VANOS; 16 teeth instead of 8 |
| G4X 6.17.8 | inlet table switching fixed; Subaru V7-10 VVT fixed |
| G4X 6.18.8 | voltage compensation On/Off |
| G4X 6.19.37 | interpolation of the min and max DC tables fixed |
| G4X 6.20.15 | Nissan 360 Opto mode works with inlet VVT (HKS V Cam); MX5 VVTi sync fixed |
| G4X 6.20.33 | Renault and EVO 10 VVT fixed |
| G4X 6.22.8 | `Startup Lockout` added |
| G4X 6.24.370, G5 7.1.370 | dual solenoid full bleed in lockout |

## 17. Not documented

- List of ECUs with VVT, and whether the Atom V3 has it. The wiring page only excludes "the Atom".
- Axes and value limits of the target tables; precedence of tables 2 and 3.
- Direction of table numbers with a non-zero inlet reference (section 3).
- Hysteresis of the RPM lockout; whether ECT lockout has one.
- What the ECU does on a failed coolant sensor: `ECT` then takes its error value, which decides the lockout and
  the clamp cell ([sensors.md](sensors.md)).
- Units of the PID gains.

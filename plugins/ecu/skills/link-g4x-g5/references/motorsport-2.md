# Link G4X and G5: nitrous, race timer and power management

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Nitrous: which ECUs and what it can drive
- 2. Nitrous: global settings and lockouts
- 3. Nitrous: stage settings
- 4. Nitrous: stage lockout tables
- 5. Nitrous: fuel for a dry stage
- 6. Nitrous: progressive duty cycle
- 7. Nitrous: trims, delays and lambda
- 8. Nitrous: bottle pressure
- 9. Race Timer
- 10. Power Management: when it is active
- 11. Power Management: tables and signs
- 12. Runtime values to log
- 13. Changes by firmware version
- 14. Flaws to look for
- 15. Not documented

Launch and anti-lag: [motorsport.md](motorsport.md). Limits: [protection.md](protection.md). Slip-based control:
[traction.md](traction.md).

## 1. Nitrous: which ECUs and what it can drive

- Feature since G4X 6.24.370 and G5 7.1.370, but "added to G4X Storm, Xtreme & Fury" only in 6.26.11
  [help: ecu_firmware_version_information]. The notes do not say which G4X had it before, or name Atom and Monsoon;
  the nitrous page lists no model limits [help: nitrouscontrol]. Look for the `Nitrous Control` folder in the tuner's ECU.
- Four stages: stage 0 is `Spool`, then stages 1, 2, 3. Each is wet or dry, on/off or progressive
  [help: nitrouscontrol].

| Stage `Mode` | Solenoids | Who adds the fuel |
| --- | --- | --- |
| `OFF` | - | - |
| `Wet` | Nitrous and fuel solenoid on one output, switched together | Hardware (jets) |
| `Dry` | Nitrous solenoid, switched. Constant mass flow is assumed | ECU, through the injectors |
| `Wet Progressive` | Two PWM solenoids, one duty | Hardware (jets) |
| `Dry Progressive` | PWM nitrous solenoid | ECU, in proportion to the duty |

## 2. Nitrous: global settings and lockouts

All must pass or every stage is off [help: nitrouscontrol, nitrouscontrol_runtimes]:

| Setting | Rule | `Nitrous Control` status when it blocks |
| --- | --- | --- |
| `Nitrous Control` | `On` | `OFF` |
| `Enable Input` | Must be active. `Always ON` for none. Usually the arming switch | `Disabled` |
| `Max RPM` | Off above this RPM: solenoids off, trims removed | `RPM Lockout` |
| `Min ECT Lockout`, `Max ECT Lockout` | ECT must be at or above min and not above max | `ECT Lockout` |
| `Min Nitrous Pressure` | Pressure must be at or above this | `Pressure Low Lockout` |
| - | All passed | `Active` |

- `Active` for the global status means "no global lockout", not "nitrous is flowing". Flow is shown by the stage
  statuses and the outputs [help: nitrouscontrol_runtimes].
- `Max RPM` on a wet system: the help suggests a value a little below the RPM limit, so that nitrous and fuel in the
  manifold are used up before a cut occurs [help: nitrouscontrol]. Remember that the RPM limit ramp starts
  `Limit Control Range` below the limit value [help: limiting_system].

## 3. Nitrous: stage settings

| Setting | Meaning [help: nitrouscontrol] |
| --- | --- |
| `Mode` | Section 1 |
| `Voltage Compensation` | Progressive only. Duty as in the table at 14.0 V, lower above, higher below |
| `Disable During Limiting` | Stage off whenever `% Fuel Cut` or `% Ignition Cut` is above 0% [help: nitrouscontrol_runtimes] |
| `Enable Input` | Must be active for this stage. `Always On` for none |
| `Output` | Pin of the solenoid. Progressive modes show PWM capable outputs only |
| `Frequency` | Progressive only. From the solenoid data |
| `Nitrous Stage X Ignition Trim` | GP table, degrees |
| `Nitrous Stage X Fuel` | GP table, dry modes only. Unit depends on the fuel equation, section 5 |
| `Nitrous Stage X DC` | GP table, progressive modes only, % |

- `Disable During Limiting` reacts to **any** cut from any function: gear shift cut, traction, launch limiter,
  power management. The setting is per stage so that the spool stage can run together with launch control
  [help: nitrouscontrol].
- With the option on, a spool stage on the launch limiter switches off at the first cut event.

## 4. Nitrous: stage lockout tables

One table per limit; column 0 = stage 0 (spool), column 1 = stage 1 and so on [help: nitrouscontrol]. All
conditions of a column must pass. Order in this list is not an order of evaluation.

| Table | Stage may run when | 0 means | Stage status when it blocks |
| --- | --- | --- | --- |
| `Stage Min RPMs`, `Stage Max RPMs` | min <= Engine Speed <= max | 0 as max: never runs [assumed] | `RPM Lockout` |
| `Stage Min MAPs`, `Stage Max MAPs` | min <= MAP <= max (absolute) | 0 as max: never runs [assumed] | `MAP Lockout` |
| `Stage Min TPSs` | `TPS (Main)` >= value | No limit [assumed] | `TPS Lockout` |
| `Stage Race Time Activation` | Race Timer >= value | Ignored | `Race Timer` |
| `Stage Min Gears`, `Stage Max Gears` | min <= Gear <= max | See below | `Gear Lockout` |
| `Stage Max Slip` | Slip <= value | Ignored | `Slip Lockout` |

Other stage statuses: `OFF`, `Active`, `Disabled` (stage `Enable Input` inactive), `Limiter Active`,
`Nitrous Control Lockout` (a global lockout blocks) [help: nitrouscontrol_runtimes].

- Gears P, R, N, D, L and "no gear" count as 0 [help: nitrouscontrol]. With RPM/Speed gear detection the gear can
  read 0 for a moment during a shift or with clutch slip. With min gear 0 or 1 this decides whether a stage fires or
  drops. The help warns that a stage can activate when not expected, and advises an extra lockout such as race
  time [help: nitrouscontrol].
- `Stage Max Slip` uses the `Slip` runtime, so it needs a driving and a driven speed source
  [help: percent_slip_calculation].

## 5. Nitrous: fuel for a dry stage

**The trim is a constant fuel mass flow, not a percentage on top of the base fuel.** It stays right when base pulse
width changes with load [help: nitrouscontrol].

| Fuel Equation Mode | Unit of `Nitrous Stage X Fuel` | Meaning |
| --- | --- | --- |
| Traditional | `%InjDC` | Percent of the maximum injector flow per cylinder. 10% with 1000 cc/min injectors = 100 cc/min per cylinder |
| Modelled | `g/s` | Grams of fuel per second |

A change of the fuel equation mode changes the unit, so the same number means something else [assumed: follows from
the table].

Calculation from the help [help: nitrouscontrol]:

1. Nitrous flow at 100% duty: kit power (hp) x 3.6 = lb/hr. Or weigh the bottle before and after 5 s of flow:
   loss in lb x 720 = lb/hr. Bottle at its working pressure.
2. Fuel (lb/hr) = nitrous (lb/hr) / NFR.
3. Modelled: g/s = lb/hr / 7.94.
4. Traditional: %InjDC = fuel lb/hr / total injector flow lb/hr x 100.

Example: 100 hp x 3.6 = 360 lb/hr; / 12 = 30 lb/hr of fuel = 3.78 g/s. With four 80 lb/hr injectors:
30 / 320 = 9.4% [help: nitrouscontrol].

- In g/s the number is for the **whole engine**: the 3.78 is the total for the kit. `%InjDC` is the same share of
  every injector, per cylinder [help: nitrouscontrol].

| Fuel | Suggested starting NFR, by mass, vendor value [help: nitrouscontrol] |
| --- | --- |
| Gasoline | 12:1 |
| E85 | 7.9:1 |
| E100 | 7.2:1 |
| Methanol | 6.4:1 |

- Kit makers in the USA often quote gasoline-equivalent NFR and injector flow, without fuel density. The values
  above include density and differ from theirs [help: nitrouscontrol].
- Injector room: the trim adds to the duty. 9.4% trim on 85% base duty is 94.4% [assumed: arithmetic]. Fault
  code 122 comes when the requested duty stays above `Injector Duty Cycle Fault Value` for 200 ms, typically set to 90 to
  100% [help: injdc_fault]; the fault list says 100% [help: ecu_fault_codes].
- Progressive stage: put the stage's output duty on the axis, so that the fuel follows the duty. Vendor table in
  g/s: 0.00 at 0%, 0.42 per 10% up to 3.36 at 80%, 3.78 at 90 and 100% [img: hmfile_hash_be1f7355.png]. In %InjDC:
  0.0 to 7.5 at 80%, 9.4 at 90 and 100% [img: hmfile_hash_56627a83.png].
- On/off dry stage: a single cell is enough [img: hmfile_hash_bed1914d.png].

## 6. Nitrous: progressive duty cycle

- Most solenoids are very non-linear below about 15% and above about 90% duty. The help starts the ramp at 15% and
  treats 90% as fully open [help: nitrouscontrol].
- For drag racing the axis is the `Race Timer` [help: nitrouscontrol]. Vendor example with
  `Stage Race Time Activation` 1.00 s [img: hmfile_hash_f70f3195.png]:

| Race Timer (s) | 0 | 1 | 2 | 3 | 5 | 7 |
| --- | --- | --- | --- | --- | --- | --- |
| DC (%) | 0.0 | 15.0 | 57.5 | 90.0 | 100.0 | 100.0 |

- **0% duty does not remove the trims.** The output shows inactive, but the ignition and fuel trims still follow
  their own tables while the stage is active [help: nitrouscontrol]. A dry stage with 0% duty and a fuel table
  that is not on the duty axis runs rich. Lock the stage out instead, or put duty on the fuel axis.
- With `Voltage Compensation` the output duty differs from the table value away from 14.0 V [help: nitrouscontrol].
  If the fuel table uses the output duty as axis, the fuel moves with battery voltage too, although the flow is
  meant to be constant [assumed]. Check both in a log.

## 7. Nitrous: trims, delays and lambda

| Setting | Effect [help: nitrouscontrol] |
| --- | --- |
| `Delay Units` | Seconds or engine cycles, for the four delays |
| `Ignition Retard Delay`, `Fuel Trim On Delay` | Linear ramp from 0 to full trim, starting when the solenoid turns on |
| `Ignition Advance Delay`, `Fuel Trim Off Delay` | Linear ramp from full trim to 0, starting when the stage stops |
| `Stage Lambda Trim` | Change of the lambda target while the stage is active; uses the fuel on and off delays |

- They are ramps, not dead times: with 0.2 s, half of the fuel is there after 0.1 s [help: nitrouscontrol].
- The four delays are common to all stages. They run per stage for stage lockouts and for all stages for global
  lockouts [help: nitrouscontrol].
- Tuning from the help: start at 0. A short rich spike when the stage starts means nitrous arrives after the fuel:
  raise the on delay until it is gone. Set the retard delay to about the same. The off delays cover the nitrous
  still in the pipes after the solenoid closes [help: nitrouscontrol].
- Trims of all active stages **add up**: `Nitrous Fuel Trim`, `Nitrous Ignition Trim` and `Nitrous Lambda Trim`
  show the totals [help: nitrouscontrol_runtimes].
- `Stage Lambda Trim` changes the fuel of wet and dry stages, but only with a modelled fuel equation or with
  `Open Loop Lambda Correction` on [help: nitrouscontrol]. On a dry stage it acts on top of the mass trim.

## 8. Nitrous: bottle pressure

- `Nitrous Pressure Source` and calibration feed the `Nitrous Pressure` runtime. Without it neither
  `Min Nitrous Pressure` nor the heater control works [help: nitrouscontrol].
- Heater (`Output` not `Off`): on when pressure is below `Target Pressure` minus `Hysteresis`, off when pressure
  is above `Target Pressure`. `User Defined Lockout`: heater stays off while this input is **active**
  [help: nitrouscontrol].
- The page gives no lockout for a failed pressure sensor. The runtime then takes its `Error Value`
  [help: analog_pin_settings]. A low error value keeps the heater on; a high one passes `Min Nitrous Pressure`
  [assumed].

## 9. Race Timer

| Setting | Meaning [help: racetimer] |
| --- | --- |
| `Mode` | `Off`; `Release of Switch` (starts when the input goes from active to inactive, usual for drag racing); `Press of Switch` (starts on inactive to active) |
| `Activation Input` | Start input: transbrake, clutch, launch, GP output or virtual aux |
| `Pause Input` | Timer holds its value while active, for example when the driver pedals the throttle |
| `Reset Input` | While active the timer goes to 0 and to `Armed`. If `off`, the `Activation Input` resets it |
| `Max Time` | Timer stops here, status `Finished`. Set it a little above the longest run |

- Without a `Reset Input` the timer goes to 0 **whenever the activation input is back in its start position**:
  active for `Release of Switch`, inactive for `Press of Switch` [help: racetimer]. With a clutch switch and
  `Release of Switch`, each clutch press in the run resets the timer, and everything on the race time axis starts
  again [assumed].
- When the timer reaches `Max Time`, power management becomes inactive [help: racetimer].
- Statuses: `Armed`, `Active`, `Finished`, `Paused`, `Off` [help: racetimerrt]. A sample log with the timer at 0 s
  shows 4 [web: sample-pc-log-csv], which fits `Off` in this order from 0 [assumed: only 4 was seen].
- The help suggests race time as an axis for the RPM limit, fuel and power tables [help: racetimer].

## 10. Power Management: when it is active

Reduces power when a wheel or driveshaft turns faster than a target curve. For drag racing where slip-based
control is not allowed or the front wheels are off the ground [help: powermanagement]. Since G4X 6.22.8
[help: ecu_firmware_version_information].

- **Race Timer on:** active only while the timer is `Active` or `Paused` and the `Disable Input` is not active.
- **Race Timer off:** active whenever the `Disable Input` is not active [help: powermanagement].

| Setting | Meaning [help: powermanagement] | Status when it blocks [help: powermanagementrt] |
| --- | --- | --- |
| `Mode` | `Off`, `ON` | `Off` |
| `Speed Source` | Wheel speed, VSS, GP speed, or a `GP RPM` input for driveshaft speed | - |
| `On Delay` | No reduction until the race timer reaches this. Visible only with race timer on. 0 = none | `On Delay` |
| `Max Gear Lockout` | Off above this gear. 0 = not used | `Max Gear Lockout` |
| `Max Speed Lockout` | Off above this speed. 0 = not used | `Max Speed Lockout` |
| `Disable Input` | Off while active | `Disabled` |
| `Cut Mode` | Ignition or fuel cut | - |
| `Open Loop Power Reduction` | Adds two tables that act without a speed error | - |
| - | Waiting for the race timer to start or to be reset | `Inactive` |

- Units follow the source: driveshaft RPM with a `GP RPM` source, km/h or mph with speed. That applies to the
  target table, the target error and `Max Speed Lockout` [help: powermanagement].
- `GP RPM` calibrations made on G4X firmware before 6.21.12 are wrong by a factor of 60 after an update
  [help: ecu_firmware_version_information].

## 11. Power Management: tables and signs

`Power Management Speed Target Error = Speed Target - Speed`. **Negative = too fast** [help: powermanagementrt].

| Table | Unit | Sign |
| --- | --- | --- |
| `Speed Target Table` | RPM, km/h or mph | - |
| `Speed Error Cut Table` | % | Values belong in the rows with negative error |
| `Speed Error Ign Trim Table` | Degrees | Negative = retard, positive = **advance**. Both allowed |
| `Open Loop Cut Table` | % | Always applied while active |
| `Open Loop Ign Trim Table` | Degrees | Negative = retard, positive = advance |

Vendor example with driveshaft RPM [img: powermanagement_cut.png][img: powermanagement_ign.png]:

| Error (RPM) | -500 | -400 | -300 | -200 | -100 | -50 | 0 | 300 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cut (%) | 30 | 20 | 10 | 0 | 0 | - | 0 | - |
| Ign trim (degrees) | - | - | - | -30 | -10 | 0 | 0 | 0; +5 from 5 s on |

- Result: no action up to 50 RPM over target, retard only up to 200 RPM over, then full retard plus rising cut
  [help: powermanagement].
- There is no PID and no integral. The reduction is only what the tables give for the present error, so the shaft
  settles above the target, not on it [assumed].
- Max cut in the table: usually no more than about 30%. With wet nitrous or another engine that does not accept
  cuts, fill the cut tables with zeros and use retard [help: powermanagement].
- Axes are free. Typical: race timer, error; a rotary switch on the Y axis of the target table to shift the curve;
  ride height on the open loop tables for wheelie control [help: powermanagement].
- Open loop use: reduce power in a part of the track known to be slippery, so that the closed loop has less to
  correct [help: powermanagement].
- Any cut from here switches off nitrous stages with `Disable During Limiting` (section 3).
- It has its own cut and trim runtimes [help: powermanagementrt], and no page says that it needs or uses torque
  management.

## 12. Runtime values to log

| Runtime | Unit or states |
| --- | --- |
| `Nitrous Control Status` | Section 2 |
| `Nitrous Control Spool Stage Status`, `Nitrous Control Stage 1 Status` to `Stage 3 Status` | Section 4 [pclink: DefaultParameterConfig.rtcr] |
| `Nitrous Fuel Trim` | `%InjDC` or `g/s`, total of all stages |
| `Nitrous Ignition Trim`, `Nitrous Lambda Trim` | Totals of all stages |
| `Nitrous Pressure` | Bottle pressure. The help page has the heading `Nitrous Lambda Trim` twice; the second one is this value [help: nitrouscontrol_runtimes] |
| Duty of the solenoid output | For example `Aux 1 Duty` with the stage name |
| `Race Timer` (status), `Race Timer` (s) | Section 9 |
| `Power Management` (status) | Section 10 |
| `Power Management Speed Target`, `Power Management Speed Target Error` | Unit of the source |
| `Power Management Cut`, `Power Management Ign Trim` | %, degrees |
| `% Fuel Cut`, `% Ignition Cut`, `Injector Duty Cycle` (`.rtcr`: `Inj Duty Cycle`), `Lambda Avg`, `AFR/Lambda Target`, `Ignition Angle`, `Gear`, `Slip` | Context |

## 13. Changes by firmware version

| Version | Change [help: ecu_firmware_version_information] |
| --- | --- |
| G4X 6.21.12 | `GP RPM` calibration corrected (factor 60) |
| G4X 6.22.8 | Power Management added |
| G4X 6.24.370, G5 7.1.370 | Nitrous Control added (G4X models not named) |
| G4X 6.26.11 | Nitrous Control added to G4X Storm, Xtreme and Fury |

## 14. Flaws to look for

- Dry stage fuel entered as percent on top of the base fuel (section 5).
- Fuel table of a `Dry Progressive` stage with one fixed value: too much fuel at low duty (section 5).
- `%InjDC` figures left in the table after a change to a modelled fuel equation (section 5).
- NFR from a US kit sheet used with the mass-based formula for E85 or methanol (section 5).
- Power management table with the cut in the positive error rows: it cuts when the car is too slow (section 11).
- Positive values in the ignition trim tables by mistake: advance (section 11).
- `Disable During Limiting` on and power management cut in the same run: nitrous drops out at each cut (section 3).
- `Stage Max RPMs` or `Stage Max MAPs` left at 0 in a used stage: status stays `RPM Lockout` or `MAP Lockout`
  (section 4).
- Stage max gear below the top gear, or gear detection that reads 0 in shifts (section 4).
- Race timer without `Reset Input` on a switch that moves again in the run (section 9).
- `Max Time` shorter than the run: power management ends early (section 9).
- Power management with the race timer `Off`: it works in the pits and in the burnout too, unless the
  `Disable Input` blocks it (section 10).
- Rich spike at stage start, lean spike at stage stop: delays (section 7).

## 15. Not documented

| Open point | What would settle it |
| --- | --- |
| Nitrous on G4X Atom and Monsoon | Look in PCLink with the ECU type selected |
| How nitrous retard combines with launch, limit and torque trims | Log all trims and `Ignition Angle` |
| How the power management cut combines with other cuts | Log both |
| What stage fuel does while base fuel is cut (`Fuel %Cut`) | Log injector duty in a cut |
| Hysteresis of the nitrous RPM, MAP and TPS lockouts: none is described | Log a stage at the edge of its window |
| Default values of all tables | Read in PCLink |

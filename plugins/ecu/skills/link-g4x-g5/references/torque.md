# Link G4X and G5: torque management

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What it does and who asks
- 2. The torque values and how they combine
- 3. Estimated Torque
- 4. Driver Torque Request tables
- 5. How a reduction is carried out
- 6. Settings
- 7. Setup procedure
- 8. Torque increase and rev matching
- 9. Two ways to build the throttle tables
- 10. Vehicle CAN modes that need it
- 11. Runtime values to log
- 12. Old and new names
- 13. Changes by firmware version
- 14. Flaws to look for
- 15. Not documented

Users of this function: traction control ([traction.md](traction.md)), automatic transmission control
([transmission.md](transmission.md)) and vehicle CAN modes ([can-vehicle.md](can-vehicle.md)). Gear shift control
for manual and sequential gearboxes makes its own cuts and does not use it ([gearshift.md](gearshift.md)).

## 1. What it does and who asks

It compares the torque that the engine is estimated to make with the lowest maximum that anyone asks for, and
reduces the engine to that value [help: torque_management].

| Request | Type | Sent by |
| --- | --- | --- |
| `Torque Reduction Request` (Nm) | Reduce by an amount, relative to `Driver Torque Request` | CAN |
| `Torque Reduction % Request` | Reduce by a percentage of `Driver Torque Request` | CAN; Nissan 350Z mode for shifts [help: torque_management_runtimes] |
| `DSC Maximum Torque Request` (Nm) | Absolute maximum | CAN |
| `Transmission Maximum Torque Request` (Nm) | Absolute maximum | CAN, or the Link Automatic Control function |
| Traction control | Absolute maximum, no runtime of its own | Inside the ECU |
| `DSC Minimum Torque Request`, `Transmission Minimum Torque Request`, `Other Minimum Torque Request` (Nm) | Absolute minimum, asks for more torque | CAN |

[help: torque_management, torque_management_runtimes]

- **0 Nm in the DSC or transmission maximum is ignored.** It means "no request". The smallest real request is 1 Nm
  [help: torque_management_runtimes]. A module that asks for zero torque by sending 0 gets no reduction at all.
- Minimum requests can range from -500 to 6000 Nm; the combined value never goes below 0
  [help: torque_management_runtimes].

## 2. The torque values and how they combine

    Max from Nm request = Driver Torque Request - Torque Reduction Request
    Max from % request  = Driver Torque Request x (1 - Torque Reduction % Request x 0.01)
    Combined Minimum Torque Request = largest of the three minimum requests, not below 0
    Lowest maximum = lowest of: both values above, DSC max, transmission max, traction control

[help: torque_management_runtimes]

Rules for `Overall Torque Request` [help: torque_management_runtimes]:

| Driver request compared with minimum | Compared with lowest maximum | Overall Torque Request |
| --- | --- | --- |
| Above | Below | Driver request |
| Below | Below | Combined minimum |
| Above | Above | Lowest maximum |
| Minimum above maximum | - | Lowest maximum: maximum requests override minimum requests |

The help prints the condition of the fourth case with the same words as the first, which cannot be right. Its
remark in brackets, that maximum values override the minimum, gives the meaning used in the table
[help: torque_management_runtimes].

`Modified Possible Torque` = the smaller of `Estimated Torque` and the lowest maximum request
[help: torque_management_runtimes]. So:

- `Modified Possible Torque` = `Estimated Torque`: no request is limiting.
- `Modified Possible Torque` < `Estimated Torque`: a reduction is asked for and not reached yet.

Example: driver request 300 Nm, reduction request 100 Nm, estimated torque 180 Nm. The maximum is 200 Nm. The
engine makes less than that, so nothing is reduced [assumed: arithmetic]. The help warns of exactly this: when the
driver request is higher than the estimated torque, a relative request may have little or no effect
[help: torque_management_runtimes].

## 3. Estimated Torque

Inputs: `Load (Abs)`, `Load (Abs) at Idle`, `Estimated Torque multiplier`; reduced by `Limit Ignition Trim` and by
`% Fuel Cut` and `% Ignition Cut` [help: torque_management, torque_management_runtimes]. The formula is not given.

- `Load (Abs)` is right only with a modelled fuel equation, the correct engine capacity and a calibrated MAP
  sensor [help: fuel_runtimes]. The setup guide recommends modelled fuel with `Equation Load Source` =
  `Load= MAP`, and calls injector data, MAP, fuel pressure and lambda calibration the inputs that must be trusted
  [help: torque_management_setup]. Enable and calibrate torque management only on a well tuned engine
  [help: torque_management_setup]. A VE change in a modelled fuel table moves `Load (Abs)` and so
  `Estimated Torque`: check the torque calibration again after a larger change [assumed].
- The estimate assumes ignition at MBT. On an engine that is knock limited, the reduction from retard alone is less
  accurate [help: torque_management_setup].
- Only `Limit Ignition Trim` counts as retard. Launch, anti-lag, gear shift, knock, IAT and power management trims
  are not in the list of inputs [help: torque_management_runtimes]. The estimate reads too high while one of those
  is active [assumed].
- It shows 0 Nm when torque management is off [help: torque_management_runtimes].
- `Load (Abs)` does not change with lambda or with fuel quality: a rich or a lean engine reads the same torque
  [assumed].

## 4. Driver Torque Request tables

`Driver Torque Request Table` selects how many tables there are and how they combine [help: torque_management]:

| Option | `Driver Torque Request` |
| --- | --- |
| `Off` | 0 Nm |
| `1 Table` | Table 1 |
| `2 Tables` | Table 2 while `Request Table 2 Activation` is active, otherwise table 1 |
| `3 Tables` | Table 3 while its input is active (it beats table 2), then table 2, otherwise table 1 |
| `2 Table Additive` | Table 1 + table 2 |
| `Table 2 Limits` | Table 1, with table 2 as a ceiling |

- At least one table must be set up for the two relative requests to work [help: torque_management]. With `Off`
  the driver request is 0, so a relative request has nothing to subtract from. What the ECU then does with one is
  not stated [assumed: log `Overall Torque Request`].
- When no reduction is active, `Driver Torque Request` should always match `Estimated Torque`
  [help: torque_management_runtimes]. This is the main check of the calibration.
- `Driver Torque Request Active Table`: `Off`, `Table 1`, `Table 2`, `Table 3`, `Table 1&2`
  [help: torque_management_runtimes].

Vendor example of a finished table, small naturally aspirated engine, Nm [img: hmfile_hash_4bd7b9f9.png]:

| `APS (Main)` \ RPM | 1000 | 2000 | 3000 | 4000 | 5000 | 6000 |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 10 | 41.3 | 43.2 | 29.8 | 22.4 | 23.8 | 23.7 |
| 20 | 115.6 | 123.0 | 106.7 | 76.2 | 51.9 | 44.1 |
| 30 | 136.1 | 162.4 | 171.1 | 164.4 | 156.6 | 143.6 |
| 40 | 138.6 | 169.6 | 188.3 | 188.3 | 188.3 | 182.5 |
| 100 | 155.5 | 185.1 | 210.0 | 211.7 | 221.9 | 221.9 |

(Rows 60 and 80 left out.) The help calls the steep first 20% common for low power NA engines. A strong or
responsive engine gets a flatter, more linear shape [help: torque_management_setup].

## 5. How a reduction is carried out

Order [help: torque_management]:

1. **Ignition** retard, at once, up to `Trq. Red. Max Ignition Trim`.
2. **Cuts** of type `Cut Mode`, when retard at its maximum is not enough.
3. **Boost** target goes down from the start, in parallel, at `Boost Trim Rate`, until the wastegate duty is at
   its minimum. Only with closed loop boost control.
4. **E-throttle** target goes down after boost is at its minimum, at `E-Throttle Trim Rate`.
5. As boost and throttle take over, cuts and retard are removed. The steady state is throttle and boost only.

- So a short event (gear change, short slip) shows retard and cut; a long one ends on throttle and boost trim
  [help: torque_management].
- Without e-throttle and closed loop boost, retard and cuts stay on for the whole reduction
  [help: torque_management]. That means hot exhaust and a rough engine in a long reduction [assumed].
- A trim rate of 0 switches off the boost or throttle path. The setup guide uses this during calibration
  [help: torque_management_setup]. If the rates were not raised afterwards, the ECU holds the reduction with
  retard and cuts.
- `E-Throttle Deadband`: torque error that is accepted before the throttle moves again [help: torque_management].
  Too small gives a hunting throttle [assumed].
- Torque management does not trim `E-Throttle 2 Target` when that throttle uses its own target table
  [help: e-throttle_first_time].
- The torque trim is fed into `Limit Ignition Trim`, together with the trims of the limiters
  [help: torque_management_runtimes].

## 6. Settings

| Setting | Meaning [help: torque_management] |
| --- | --- |
| `Torque Management Mode` | `ON`, `OFF`, `Disabled` (off, tables stay allocated) |
| `Load (Abs) at Idle` | The `Load (Abs)` value of the warm idling engine; the settings page writes `load (Abs) at Idle` |
| `Estimated Torque multiplier` | Scales the estimate to the dyno |
| `Trq. Red. Max Ignition Trim` | Largest retard before cuts start |
| `Cut Mode` | Fuel, ignition or no cuts |
| `Boost Trim Rate`, `Boost Recovery Rate` | Speed of boost target reduction and return |
| `E-Throttle Deadband`, `E-Throttle Trim Rate`, `E-Throttle Recovery Rate` | Section 5 |
| `Driver Torque Request Table`, `Request Table 2 Activation`, `Request Table 3 Activation` | Section 4 |

## 7. Setup procedure

From [help: torque_management_setup]. Needs a finished tune and a dyno or another steady torque measurement.

| Step | Do |
| --- | --- |
| 1 | Tune the engine with torque management off and the e-throttle target table on `APS (Main)` |
| 2 | Turn it on. `Load (Abs) at Idle` = `Load (Abs)` at warm idle |
| 3 | `Cut Mode` off, boost and e-throttle trim rates 0, `Trq. Red. Max Ignition Trim` 0, so that nothing interferes |
| 4 | On the dyno, set `Estimated Torque multiplier` so that `Estimated Torque` matches the dyno. Flywheel torque is the reference; on a chassis dyno add an estimated loss |
| 5 | Log a full throttle sweep and note the highest `Estimated Torque` |
| 6 | Driver table: Engine Speed against `APS (Main)`, from 0 Nm at 0% to that maximum at 100% |
| 7 | E-throttle target: Engine Speed against `Overall Torque Request`, about 8 breakpoints from 0 to the maximum, first filled in a straight line |
| 8 | Hold each cell of the e-throttle table on the dyno. Change it until `Estimated Torque` = `Overall Torque Request` |
| 9 | Shape the driver table for the pedal feel. Keep it smooth |

Then set `Cut Mode`, the trim rates and the maximum ignition trim to working values. The guide does not state this
last step [assumed: it follows from step 3]. A tune left at step 3 shows `Active` but does nothing.

Vendor example of a finished e-throttle table for a 220 Nm engine, % throttle, part of the rows
and columns [img: hmfile_hash_e1dde60f.png]:

| Overall Torque Request (Nm) \ RPM | 1000 | 2000 | 3000 | 4000 | 5000 | 7000 |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 60 | 6.5 | 10.5 | 13.0 | 14.0 | 13.0 | 13.0 |
| 120 | 13.5 | 15.0 | 18.5 | 22.0 | 24.5 | 24.5 |
| 180 | 19.5 | 29.0 | 28.0 | 38.0 | 35.0 | 35.0 |
| 220 | 19.5 | 29.0 | 70.2 | 82.0 | 83.3 | 83.3 |

- Cells for torque that the engine cannot make at that RPM get the last useful value copied down the column. In
  the example 19.5% throttle is all that 1000 RPM needs, and 83.3% is enough everywhere
  [help: torque_management_setup].
- A throttle that stops at 83% at full pedal is therefore normal in this layout, not a fault.

## 8. Torque increase and rev matching

- Torque management has **no actuator for more torque**. A minimum request only removes existing reductions and
  shows in `Overall Torque Request` [help: torque_management].
- It works only when `Overall Torque Request` is on the axis of the e-throttle target table (and of the boost target
  table), and the pedal acts only through `Driver Torque Request` [help: torque_management].
- Overrun fuel cut and minimum requests: the fuel cut pages say that it is disabled while
  `Combined Minimum Torque Request` is above 0 [help: overrun_fuel_cut_settings, overrunfuelcut,
  torque_management_runtimes]. The release notes of G4X 6.31.2 and G5 7.8.2 say `Overall Torque Request` above 0
  [help: ecu_firmware_version_information]. These are different: a driver table that gives more than 0 Nm at
  closed pedal would block overrun fuel cut under the second reading. Check with `Overrun Fuel Cut Status`.

## 9. Two ways to build the throttle tables

| | Pedal on the throttle table | Torque request on the throttle table |
| --- | --- | --- |
| E-throttle target axis | `APS (Main)` | `Overall Torque Request` |
| Driver table is | A model of what the engine makes | The command from the driver |
| Reduction | Works by trims | Faster and more exact, because the target itself goes down |
| Increase (rev match) | Does not work | Works |
| Effort | Driver table only | Both tables, every cell on a dyno |

[help: torque_management]. To see which one a tune uses, ask for the axis of the e-throttle target table. The same
choice exists for the boost target table, with `Overall Torque Request` in place of `TPS (Main)`
[help: torque_management_runtimes].

Risk of the second layout: when `Driver Torque Request Table` or torque management is switched off, the driver
request is 0 Nm [help: torque_management_runtimes]. The e-throttle table is then read in its 0 Nm row and the
throttle stays closed [assumed]. Do not switch torque management off "to test" without changing the axis back.

## 10. Vehicle CAN modes that need it

| Mode | What it uses |
| --- | --- |
| Toyota GT86 / BRZ | Sends `Estimated Torque` and `Driver Torque Request`; receives transmission maximum and minimum and the DSC maximum. Driver table must be set up. Rev match needs `Overall Torque Request` on the throttle table [help: toyota_gt86_can_mode] |
| Nissan 350Z, Patrol TB48 | Automatic gearbox requests arrive as `Torque Reduction % Request`; driver table needed [help: nissan_350z_can_mode, nissan_tb48_can_mode] |
| GM transmission control | Transmission maximum and minimum; `Load (Abs) at Idle` set in Park or Neutral [help: can_gmtransmission] |
| Mini R56, Porsche 9x7 | Send `Estimated Torque` and `Driver Torque Request`; function on and driver table needed [help: mini_r56_canmode, porsche_9x7_vehiclecanmode] |
| Subaru WRX V11 and 2015 | Use `Estimated Torque` [help: subaru_wrx_v11_can_mode, subaru_wrx_2015_can_mode] |

Link's own Automatic Control writes its `Shifting Max Torque` table into the transmission maximum during a shift,
after `Shifting Torque Delay` [help: autocontrol_shifting].

## 11. Runtime values to log

| Runtime | Meaning |
| --- | --- |
| `Torque Management Status` | `Off`, `Inactive` (on, not adjusting), `Active` |
| `Estimated Torque`, `Driver Torque Request`, `Overall Torque Request`, `Modified Possible Torque` | Section 2 |
| `Combined Minimum Torque Request` and the three minimum requests | Requests for more |
| `DSC Maximum Torque Request`, `Transmission Maximum Torque Request`, `Torque Reduction Request`, `Torque Reduction % Request` | Requests for less |
| `Torque Reduction Ignition Trim` | Retard from this function, degrees |
| `Torque Management Cut %` | Cut from this function. The help says "Ignition cut", but the type follows `Cut Mode` |
| `Torque Management Boost Trim`, `Trq. Red. Ethrottle Trim` | Slow actuators |
| `Load (Abs)`, `Limit Ignition Trim`, `% Fuel Cut`, `% Ignition Cut`, `Traction Status` | Inputs and context |

[help: torque_management_runtimes]

Checks: with no reduction at steady state `Driver Torque Request` = `Estimated Torque`. With a reduction,
`Estimated Torque` should fall to `Modified Possible Torque`, first by retard and cut, then those go to 0 as the
throttle and boost trims grow.

## 12. Old and new names

G4X 6.31.2 and G5 7.8.2 renamed maximum torque runtimes to say "Maximum" and renamed driver torque request
settings and runtimes; the release notes list no pairs [help: ecu_firmware_version_information]. Older logs, tunes
and forum posts use the old names.

| Old | New | Evidence for the old name |
| --- | --- | --- |
| `Torque Request` | `Driver Torque Request` | [web: sample-pc-log-csv] [pclink: DefaultParameterConfig.rtcr] |
| `Torque Request Table` | `Driver Torque Request Table` | [help: nissan_tb48_can_mode] |
| `Modified Torque Request` | `Modified Possible Torque` | [web: sample-pc-log-csv] |
| `DSC Torque Request` | `DSC Maximum Torque Request` | [help: ecu_firmware_version_information] |
| `Transmission Torque Request` | `Transmission Maximum Torque Request` | [help: ecu_firmware_version_information] |

The CSV is from 2023, so logs from firmware before G4X 6.31.2 / G5 7.8.2 use the old names; no log of the newer firmware
was available to check its headings. The pairing is [assumed: by name and meaning].
Some help pages still use old names, for example
`Transmission Torque Request` in [help: autocontrol_shifting].

## 13. Changes by firmware version

| Version | Change [help: ecu_firmware_version_information] |
| --- | --- |
| G4X 6.17.8 | Torque Management added |
| G4X 6.20.15 | "Fixed Requested Torque issue" |
| G4X 6.24.370, G5 7.1.370 | Torque runtimes can be used on table axes |
| G4X 6.25.5, G5 7.2.5 | DSC and transmission torque requests |
| G4X 6.30.2, G5 7.7.2 | `Torque Reduction % Request`; 350Z mode changed from Nm to % |
| G4X 6.31.2, G5 7.8.2 | Minimum requests, `Overall Torque Request`, more driver table options, renames, overrun cut blocked by torque requests. GM mode: the old minimum torque method was removed and its CAN inputs moved |

Before 6.31.2 / 7.8.2 there is no `Overall Torque Request`, so the second layout of section 9 is not possible in
this form.

## 14. Flaws to look for

- Trim rates 0, `Cut Mode` off or maximum ignition trim 0 left from calibration (section 7).
- `Driver Torque Request` far above `Estimated Torque`: relative requests do nothing (section 2).
- Traditional fuel equation with torque management on: `Load (Abs)` is not valid (section 3).
- `Load (Abs) at Idle` never set, or set with the engine cold.
- Multiplier set to wheel torque in a car whose gearbox computer expects engine torque (section 7).
- Driver table built on `TPS (Main)` in an e-throttle car: when torque management closes the throttle, the request
  falls with it [assumed].
- `Overall Torque Request` axis that ends below the highest request: full pedal does not give full throttle.
- External CAN module sends 0 Nm to ask for zero torque (section 1).
- `Boost Trim Rate` set, but boost control is open loop: no effect (section 5).
- Torque management set to `OFF` with `Overall Torque Request` on the throttle table (section 9).

## 15. Not documented

| Open point | What would settle it |
| --- | --- |
| Formula of `Estimated Torque`, and torque lost per degree of retard | Log a timing sweep on a dyno |
| Units of the trim and recovery rates | Read the settings in PCLink |
| Which cut wins when a limiter and torque management both cut | Log both |
| Time-out when CAN requests stop arriving | Unplug the module and watch the request runtime |
| Behaviour on MAP sensor failure: `Load (Abs)` follows the MAP `Error Value` [assumed] | Bench test |

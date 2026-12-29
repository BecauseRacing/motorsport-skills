# Link G4X and G5: speed sources, slip and gear detection

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Speed sources
- 2. Driving, Driven and Slip
- 3. Gear detection: modes
- 4. Gear ratios and calibration
- 5. Who uses the gear value
- 6. Runtime values to log
- 7. Flaws to look for
- 8. Contradictions in the help
- 9. Firmware changes
- 10. Not documented

All functions are under `ECU Tuning Functions > Chassis and Body`. AC, alternator, starter, anti theft, cruise
control and virtual fuel tank: [chassis-2.md](chassis-2.md). Automatic gearboxes:
[transmission.md](transmission.md). Sequential gearboxes: [gearshift.md](gearshift.md). State numbers in a CSV
export: [log-channels.md](log-channels.md) section 3.

## 1. Speed sources

`LF`, `RF`, `LR`, `RR` wheel speed each have `Source DI`, `Calibration` and, if used, `Alternative Calibration`
[help: speed_sources].

- `Calibration` = pulses per 100 m. **0 passes the input frequency through as the speed**; this is the usual value
  for a CAN frequency that already carries kph. A non-zero value also scales a CAN speed [help: speed_sources].
- From tooth count: teeth / wheel diameter in m x 31.83, or teeth / diameter in inches x 1253.19
  [help: speed_sources]. Example: 48 teeth, 0.64 m gives 2387.
- For a sensor on the gearbox output or cardan shaft multiply by the final drive ratio [assumed: arithmetic].
- To correct a wrong speed: new calibration = old calibration x shown speed / true speed
  [assumed: more pulses per 100 m means less speed per Hz].
- `Wheel Speed Alternative Calibration` selects an input; while it is active all four wheels use the alternative
  value. The second set is visible only when an input is selected [help: speed_sources].
- GP Speed 1-4 use the same calibration rule. GP RPM uses teeth per revolution; 0 passes the frequency through
  [help: gp_speed]. GP Speeds are set up under `Digital Inputs > GP Speed/RPM Input/GP Frequency` [help: gp_speed].
- CAN wheel speeds: built-in vehicle modes usually give CAN DI Freq 1 to 4 = LF, RF, LR, RR. Select them as
  `Source DI` [help: speed_sources]. Check the page of the vehicle mode: [can-vehicle.md](can-vehicle.md).

`Driving Wheel Speed Source` and `Driven Wheel Speed Source` options [help: speed_sources].

| Group | Options |
| --- | --- |
| Single wheel | `LF`, `RF`, `LR`, `RR Wheel Speed` |
| Axle | `Average`, `Min`, `Max` or `Outside`, each `Front Speed` and `Rear Speed` |
| All | `Average Four Wheels` |
| Other | `GP Speed 1` to `4`, `GPS Speed`, `OFF` |

- `Outside Front Speed` and `Outside Rear Speed` need lateral acceleration. Below `Blend Acceleration` the value is
  a blend of both sides, more to the outside wheel as acceleration rises; at or above it only the outside wheel
  counts [help: speed_sources].
- `Driving Wheel Speed Correction`: percent on the driving speed only [help: speed_sources].
- `Slip Filter`: corner frequency of a second order low pass on slip. Lower = smoother and later
  [help: speed_sources].
- `Acceleration Source`: Driving, Driven or GPS speed; unit km/h/s [help: speed_sources].

| Vehicle | Driving | Driven | Slip |
| --- | --- | --- | --- |
| FWD, four sensors | `Average Front Speed` | `Average Rear Speed` | yes |
| RWD, four sensors | `Average Rear Speed` | `Average Front Speed` | yes |
| One speed signal | that wheel or `GP Speed 1` | `OFF` | no |
| 4WD, four sensors | `Average Four Wheels` | `OFF` | no |

[help: speed_sources]. On 4WD a `GPS Speed` as Driven source is possible by the option list, but its update rate and
dropouts limit it [assumed].

## 2. Driving, Driven and Slip

| Runtime | Wheels | Usually called |
| --- | --- | --- |
| **`Driving Wheel Speed`** | **powered** by the engine | the driven axle |
| **`Driven Wheel Speed`** | **unpowered**, rolling freely: the true vehicle speed | the undriven axle |

"Driven" does **not** mean the driven axle [help: speed_sources, chassis_and_body_runtimes]. PCLink's parameter
file has older names: DataId 1462 "Driven Wheel Speed" and 1463 "Non Driven Wheel Speed"
[pclink: DefaultParameterConfig.rtcr]. There 1462 "Driven" means the **powered** wheels (today's `Driving`) and
1463 "Non Driven" the free ones [assumed: matched in [log-channels.md](log-channels.md) section 4].

- `Slip` = (Driving - Driven) / Driven x 100% [help: percent_slip_calculation].

| Slip | Meaning |
| --- | --- |
| 0% | same speed |
| 10% | driving wheels 10% faster |
| 100% | driving wheels twice as fast |
| -100% | driving wheels locked, car rolling |

- It is relative to the driven wheels, not to the driving wheels as in the tyre slip ratio of some tools: 100% here
  is 50% there.
- Both sources must be set, or there is no slip value [help: percent_slip_calculation].
- `Slip` can be a table axis, for example on a `GP RPM Limit` table or a boost table
  [help: percent_slip_calculation]. The traction function also uses it: [traction.md](traction.md).
- At very low driven speed the division blows up small errors. The help does not say what the ECU shows at driven
  speed 0. Use a speed lockout in every function that reads slip.
- `Clutch/TC Slip` is a different value: engine speed against gearbox speed (section 4).

Which functions read which speed:

| Function | Speed used |
| --- | --- |
| RPM / Speed gear detection, cruise control, starter speed lockout | Driving [help: gear_detection, cruise_control, starter_control] |
| Accumulated distance, fuel per distance | Driven [help: fuel_usage_runtimes] |
| Engine fan speed lockout | Driven [help: enginefan] |
| Traction control `Speed Lockout` | Driven [help: traction_control] |
| Idle speed lockout | selectable, also `In Driving Gear` or GPS [help: idle_lockouts] |
| Automatic gearbox | its own `Speed Source` [help: autocontrol_settings] |

With `Driven Wheel Speed Source` `OFF`, distance stays at 0 and the fan speed lockout never acts [assumed: value 0].

## 3. Gear detection: modes

`Gear Detection Mode` [help: gear_detection].

| Mode | How | Writes |
| --- | --- | --- |
| `Off / CAN` | nothing, or a CAN mode writes the gear | `Gear` from CAN |
| `RPM / Speed` | engine speed / `Driving Wheel Speed` compared with the ratio table | `Gear` |
| `Analog Position Sensor` | voltage of a gear barrel sensor | `Gear` |
| `Auto Digital`, `Auto Analog`, `Auto Digital/Analog`, `Auto GM 3 Switch` | shifter lever | `Gear Shifter Position`, not `Gear` |

Selections are `Gear A` to `J`, plus `K` from G4X 6.31.2 / G5 7.8.2 (not in `Auto GM 3 Switch`)
[help: gear_detection, ecu_firmware_version_information].

The Auto modes only make sense with the automatic control function: [transmission.md](transmission.md) section 3.
With an Auto mode and automatic control `Off`, nothing calculates `Gear` [assumed: from the "writes" column].

**RPM / Speed:**
- If no ratio matches, the ECU assumes neutral or clutch pressed [help: gear_detection]. So gear 0 appears for a
  short time in every shift and with clutch slip; functions with a minimum gear can switch then
  [help: nitrouscontrol].
- Not reliable with a torque converter. It returns only numbered gears [help: gear_detection].
- With `Number Gears` = 1 the ECU shows 1st while `Gear Ratio Calc.` is below 1.1 x the first cell
  [help: gear_detection].
- Slipper clutches can cause wrong gears on overrun downshifts [help: gear_detection].
- The width of the match window is not documented.

**Analog Position Sensor:** `Source` (An Volt, also math block or CAN analog since G4X 6.22.8
[help: ecu_firmware_version_information]), pairs `Gear A` / `Volt A` and so on, `Volt Tolerance (+/-)`. A gear is
detected from Volt - tolerance to Volt + tolerance: 1.5 V with 0.20 gives 1.3 to 1.7 V [help: gear_detection].
Tolerance must be below half of the smallest voltage step between two gears, or windows overlap. The same settings
serve gear shift control with barrel position [help: gear_shift_control_settings].

A voltage outside all windows shows as `-` (Unknown Gear) or `0`; the help lists both states without saying which
one applies [help: chassis_and_body_runtimes].

## 4. Gear ratios and calibration

Gear ratio logic: `Gear Ratio Calc.` = engine rpm / speed in kph. The table cell times `Gear Normalise Ratio` must
equal it [help: gear_detection, chassis_and_body_runtimes].

| Way to fill the table | `Gear Ratio Table` | `Gear Normalise Ratio` |
| --- | --- | --- |
| Raw (all tunes before G4X 6.30.2 / G5 7.7.2) | rpm per kph, for example 120, 75, 52 | 1 |
| Gearbox ratios | 3.60, 2.25, 1.56 | rpm per kph in the 1.000 gear = 5.305 x final drive / tyre diameter in m |

The constant 5.305 is 1000 / 60 / pi [assumed: arithmetic]. The value `1` for "not used" is an assumption; the help
gives no default.

- Older text on the same page says manufacturer ratios must not be entered. That holds only if the normalise value
  does not carry final drive and tyre size [help: gear_detection].
- `Current Gear Ratio` shows the table cell without the normalise value [help: chassis_and_body_runtimes].
- `Gear Ratio Calc.` is non-zero only in `RPM / Speed` mode [help: chassis_and_body_runtimes].
- Without speed sensor, gear shift control may use the maker's ratios as they are, with or without final drive: it
  only uses the relation between gears [help: gear_shift_control_settings].
- `Clutch/TC Slip` with automatic control off = `Gear Ratio Calc.` against (ratio x normalise), in percent; positive
  = engine too fast [help: chassis_and_body_runtimes]. On a manual car this is a **clutch slip channel**: in a fixed
  gear under full load it must stay near 0.

Calibration by driving, `RPM / Speed` mode only [help: gear_detection].
1. Set `Number Gears` (3 or more, else the calculation does not work).
2. Drive in the gear. Set `Gear Calibration` to that gear while driving; this starts the process.
3. `Gear Ratio Status`: `KPH < 15` = too slow; `Calculating nth Gear` = hold a steady speed; `Finished`. Needs a
   stable ratio for 3 s within 12 s, else `Error Try Again` (the runtime
   page spells it `Error - try again`). `No Speed Input` above about 10 kph = speed sensor
   fault.
4. Repeat for each gear, then set `Gear Calibration` to `OFF`.

From a log it is faster: plot `Gear Ratio Calc.`; it forms one flat step per gear; the largest value is 1st gear
[help: gear_detection]. Use parts with a closed clutch: clutch slip falsifies the ratio. Wheelspin does not while
the speed comes from the powered wheels, because it rises with the engine.

## 5. Who uses the gear value

- `Gear`: shift light, boost control, gear shift control, `In Driving Gear` [help: chassis_and_body_runtimes];
  nitrous stage gear lockouts, where P, R, N, D, L count as 0 [help: nitrouscontrol_runtimes]; power management
  maximum gear [help: powermanagement].
- `In Driving Gear` = `Yes` when `Gear` is R, D, H, L or 1 to 8 and neither the clutch switch nor the Neutral/Park
  switch is active [help: chassis_and_body_runtimes]. It drives `Gear/Drive Offset` and `Gear/Drive Idle Up`
  [help: idle_correction_settings] and can be the idle speed lockout [help: idle_lockouts]. See [idle.md](idle.md).
- `Neutral/Park` status: active if its input is active. With its source `Off` it is active when `Gear` is N or P
  [help: digital_input_runtimes]. `Gear` 0 does not count as neutral here.

## 6. Runtime values to log

| Function | Runtimes |
| --- | --- |
| Speed | `Driving Wheel Speed`, `Driven Wheel Speed`, the four wheels, `GP Speed 1-4`, `Slip`, `Acceleration`, `DI n Frequency` for raw pulses |
| Gear | `Gear`, `Gear Ratio Calc.`, `Current Gear Ratio`, `Gear Ratio Status`, `Clutch/TC Slip`, `In Driving Gear`, `Gear Shifter Position` |

[help: chassis_and_body_runtimes]. `Gear Ratio Status` states: `OFF`, `KPH < 15`, `Calculating 1st Gear` to `8th`,
`Finished`, `No Speed Input`, `Error - try again` [help: chassis_and_body_runtimes].

Steering position and the four tyre pressures can only be written by CAN [help: chassis_and_body_runtimes].

## 7. Flaws to look for

- `Driving` and `Driven` swapped because "driven" was read as "powered": slip has the wrong sign, traction control
  does nothing (section 2).
- Calibration 0 on a pulse sensor: the speed shows Hz. A wheel diameter in inches used with the 31.83 constant: 39.4
  times off (section 1).
- Wheelspin moves the gear detection: driving speed taken from the free axle (section 4).
- Gearbox ratios in the table but no final drive and tyre size in `Gear Normalise Ratio`: gear stays 0 or neutral
  (section 4).
- Gear dependent boost, nitrous or limiter that jumps in every shift: gear 0 during the shift (section 3).
- Overlapping voltage windows of the barrel sensor, or a tolerance so small that noise gives an unknown gear
  (section 3).

## 8. Contradictions in the help

- The gear ratio page says the table "can be the actual gear ratios" (with `Gear Normalise Ratio`) and further down
  that maker ratios must not be used [help: gear_detection]. The older text predates the normalise setting
  [assumed].
- That page also names a setting `Gear Detection Type` with `ECU Calculated` and `User Defined`, which is not in the
  mode list [help: gear_detection]. Remains of an older version [assumed].
- Gear selections: the pages describe A to J, the release notes add K
  [help: gear_detection, ecu_firmware_version_information].

## 9. Firmware changes

For this file and [chassis-2.md](chassis-2.md) [help: ecu_firmware_version_information, pclink_version_information]

| Firmware | Change |
| --- | --- |
| G4X 6.31.2, G5 7.8.2 | cruise `CAN Vehicle Mode`, Euro `Cancel`, gear selection K, cruise acceleration in mph/s with mph units |
| G4X 6.30.2, G5 7.7.2 | `Gear Normalise Ratio`, Auto gear modes, clutch/converter slip runtime, `Neutral/Park` from `Gear` when its source is `Off` |
| G4X 6.27.6, G5 7.4.6 | two extra analog gear selections |
| G4X 6.24.370, G5 7.1.370 | Euro cruise types, `Current Gear Ratio` |
| G4X 6.22.8 | alternator control, reset setting for accumulated fuel, math block and CAN analog as gear source |
| G4X 6.21.14 | accumulated distance calculation fixed |
| G4X 6.21.12 | `Subaru 3 Wire` cruise; **GP RPM calibration fixed, older values are off by a factor of 60** |
| G4X 6.20.33 / 6.19.37 | virtual fuel tank bug fixed / function added |
| G4X 6.17.8 | starter clutch and speed lockouts |
| G4X 6.16.15 | cruise control; AC clutch output no longer required; slip calculation fixed |

## 10. Not documented

- Defaults and ranges of most settings; match window of `RPM / Speed` gear detection; display of `Slip` at driven
  speed 0.
- Which of `0` and `-` is shown for a barrel sensor voltage outside all windows.

# EMU PRO: ignition angle, coils, dwell and spark cut

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Units, signs and id map
- 2. Engine geometry: cylinders, firing order, odd fire
- 3. Coils, outputs, control method, trailing spark
- 4. Dwell
- 5. Ignition load and the base table
- 6. How the final angle is built
- 7. Corrections, one by one
- 8. Limits, lock, latency
- 9. Spark cut and the RPM limiter's ignition part
- 10. Base maps as observations
- 11. Changes by firmware version
- Flaws to look for

Scope: from the TDC reference to the spark. Trigger, First TDC angle and the strobe check:
[trigger.md](trigger.md). Knock retard: [knock.md](knock.md). Idle ignition control: [idle.md](idle.md).
Launch, anti-lag, rolling launch, nitrous, pit limiter: [motorsport.md](motorsport.md). Gear shift and RPM
matching: [gearshift.md](gearshift.md). Traction control: [traction.md](traction.md). Limiters
and protections beyond the ignition part: [protection.md](protection.md). Output driver limits:
[hardware.md](hardware.md), [pinouts.md](pinouts.md).

## 1. Units, signs and id map

- Absolute angles use the unit `°BTDC`: positive = before TDC, negative = after TDC. Examples:
  `ignition/angle` channel, `ignition/angle/base`, `cranking/ignitionAngle`, `ignition/angle/lockValue`
  [def: ignition/angle].
- Corrections use `°ADV`: positive adds advance, negative retards. Examples: `ignition/corrections/*`,
  `engine/rpmLimiter/ignAngleCorrectionBase`, `ignition/trailingSpark/delay` [def: ignition/corrections].
- Knock retard uses `°RTD`: a positive number is retard (`knock/action/retardCylinder$`) [def: knock/action].
- Most angle values are stored raw with divider 10 (raw 100 = 10.0°). Exceptions with divider 1:
  `ignition/angle/limitMax`, `limitMin`, `overrun/ignAngleOverride`, `idle/ignition/angleMax`, `angleMin`
  [def: ignition/angle/limitMax, overrun/ignAngleOverride].
- Scopes: `ignition/angle`, `ignition/corrections`, `ignition/coils`, `ignition/trailingSpark`,
  `ignition/latency` [def: ignition]. Use `emupro_project.py explain <id>` for any id.

## 2. Engine geometry: cylinders, firing order, odd fire

| Setting (id) | Range, options | Notes |
| --- | --- | --- |
| Type (`engine/type`) | 0 "Four stroke", 1 "Two stroke", 2 "Rotary" [enum: eEngineType] | |
| Count (`engine/cylindersCount`) | 1 to 12, default 4 | same limit on PRO-8 and PRO-16 [def: engine/cylindersCount] |
| Firing order # (`engine/firingOrder`, 12 entries) | `eFiringCylinder`: 0 "None", 1 "Cylinder 1" ... 12 "Cylinder 12" | 1-based; entry #1 should normally be cylinder 1 [enum: eFiringCylinder] [help: trigger#firstTdcAngle] |
| TDC spacing (`engine/tdcSpacing`) | 0 "Even fire", 1 "Odd fire" [enum: eEngineTdcSpacing] | |
| Custom TDC positions (`engine/tdcPositions`, 12 entries) | divider 10, 0 to 720.0° | shown only for Odd fire [def: engine/tdcPositions] |

- Firing order example from the help, inline 4 1-3-4-2: #1 Cylinder 1, #2 Cylinder 3, #3 Cylinder 4,
  #4 Cylinder 2 [help: engine#Firingorder].
- Even fire: equal TDC spacing, 720° / cylinder count on a 4-stroke [help: engine#tdcSpacing].
- Odd fire: one entry per firing-order position, in crank degrees from the First TDC angle reference.
  Entry 1 must be 0.0, the values must rise, and the last must be below the cycle (720°). Help example,
  odd-fire V6 1-6-3-4-2-5: 0, 90, 240, 330, 480, 570 [help: engine#tdcPositions0].
- Base maps store the firing order 1-based, for example LT1/LT4 1,8,7,2,6,5,4,3 and B58 1,5,3,6,2,4
  [maps: Camaro Gen6 LT1 LT4, BMW B58TU Gen 2].

## 3. Coils, outputs, control method, trailing spark

| Setting (id) | Options | Default |
| --- | --- | --- |
| Type (`ignition/coils/type`) | 0 "Active" (built-in or external ignition module), 1 "Passive" (no module) [enum: eCoilType] [help: ignition#coils/type] | 0 |
| Control method (`ignition/coils/controlMethod`) | 0 "Sequential": each coil once per cycle; 1 "Wasted spark": each coil twice per cycle, fired with the cylinder 360° away [enum: eIgnitionCtrlMethod] [help: ignition#coils/controlMethod] | 0 |
| Assignment, Cylinder 1..12 (`ignition/coils/cylinderOutputs`) | `eIgnitionOutputIdx`: 0 "None", 1..10 "Ignition 1..10", 55 "Ignition 11", 56 "Ignition 12" [enum: eIgnitionOutputIdx] | 0 |

- The array is indexed by cylinder number, not firing position. The vendor recommends: wire output n to
  cylinder n, assign output n to cylinder n, and put the firing order in Engine / Cylinders
  [help: ignition#coils/Assignment].
- Ignition 9, 10, 11 and 12 are PRO-16 only (`hardware="PRO16"`). Ignition 11 and 12 are stored as 55 and
  56, not 11 and 12 [enum: eIgnitionOutputIdx].
- PRO-16: 12 active or 10 passive coils; Ignition 11 and 12 drive active coils only and share pins with
  H-bridge 4A/4B [pdf: manual p5] [pdf: pinout16 p3]. PRO-8: 8 outputs, active or passive [pdf: pinout8 p3].
  Drive levels and currents: [hardware.md](hardware.md).
- Wasted spark with a secondary trigger configured: fueling still runs fully sequential (since 96.0)
  [pdf: changelog p43]. The Scope TDC/fuel/knock rows were changed for wasted spark in the same release.
- Output test: Tools / Test outputs includes per-cylinder test sequences for ignition outputs
  [pdf: guide p10].

Trailing spark (`ignition/trailingSpark`): a second spark per chamber, described for Wankel engines
[help: ignition#trailingSpark]; since 115.0 also for 4-stroke and 2-stroke [pdf: changelog p26].
- Delay (`delay`): °ADV relative to the primary spark, -120.0 to 0, default -10.0; X Ignition load,
  Y RPM [def: ignition/trailingSpark/delay] [help: ignition#trailingSpark/delay]. Negative = later.
- Coils assignment (`trailingSpark/cylinderOutputs`): output per chamber, same `eIgnitionOutputIdx`.
- 219.0 fixed misfire-type problems at high RPM with long dwell on rotary engines, and the ignition
  intervention counter rising with every trailing spark [pdf: changelog p18].

Multi-spark: no setting for it exists in the 261.5 definition.

## 4. Dwell

`ignition/coils/dwellTime` (struct `eIgnitionDwellTime`) [def: ignition/coils/dwellTime]:

| Element (id) | Unit, scaling | Notes |
| --- | --- | --- |
| Value (channel) | ms, raw divider 1000 | desired final charge time [help: ignition#coils/dwellTime] |
| Base (`base`) | ms, divider 1000, 0 to 20.000, default 1.000; X `ecu/batteryVoltage` 6, 8, 10, 12, 14, 16 V | [help: ignition#coils/dwellTime/base] |
| RPM correction (`engRpmCorr`) | %, -100 to 500, default 0; X `engine/rpm` | correction of the desired dwell vs RPM [help: ignition#coils/dwellTime/engRpmCorr] |
| Error / Max (`errorMax`) | ms, unsigned | largest difference between desired and executed dwell of all cylinders in the last cycle |
| Error / Cylinder n (`errorCyl$`) | ms | per cylinder |

- How the RPM correction combines with Base is not documented. Unit % suggests
  dwell = Base × (1 + corr / 100); check `ignition/coils/dwellTime` in a log at two RPMs.
- Dwell error comes from crank speed changes during charging: if the crank speeds up, the spark point
  arrives early, charging must end sooner and dwell is short. The help then says dwell is shortened "at
  the expense of ignition timing accuracy", which leaves open whether the spark keeps its angle; not
  documented beyond that. Any trigger-wheel irregularity shows up as dwell error, and the wrong edge on a
  gapped wheel gives large errors in the cylinders near the gap [help: ignition#coils/dwellTime/errorCylS].
- Ignition intervention: a timeout that switches off an output left on too long (counter
  `trigger/ignInterventions`) [help: trigger#ignInterventions]. See [trigger.md](trigger.md) section 6.
- 99.3 fixed a dwell fault during spark cut at high RPM with long base dwell, and interventions on
  outputs 11 and 12 [pdf: changelog p39].
- The vendor gives no per-coil dwell values.

## 5. Ignition load and the base table

- Base (`ignition/angle/base`): °BTDC, divider 10, -120.0 to 80.0, default 10.0, 17 × 17. By default X axis
  `engine/ignitionLoad`, Y axis `engine/rpm` [def: ignition/angle/base]: load on the X (column) axis,
  RPM on the Y (row) axis. In the project file values run row by row: all loads for the first RPM, then the
  next RPM [maps: Camaro Gen6 LT1 LT4].
- Axis channels are stored per table and can be changed: the B48 map uses `engine/efficiencyLoad` on X
  [maps: BMW B48B20A Gen 1]. Read the `<x channel=...>` of the file, not the definition default.
- Since 96.0 the base table can be a 4D table [pdf: changelog p43].
- Ignition Load (`engine/ignitionLoad`, %, divider 10) is computed by Type (`engine/ignitionLoadType`,
  `eEngineLoadType`, default 3) [def: engine/ignitionLoadType] [help: engine#ignitionLoadType]:

| Value | Option | Load |
| --- | --- | --- |
| 0 | MAP / Standard pressure | MAP / 100 kPa × 100: load % equals MAP in kPa |
| 1 | MAP / BARO | MAP / barometric pressure × 100 |
| 2 | TPS | throttle position % |
| 3 | Air mass / Standard mass | intake air mass / mass of a cylinder full at 100 kPa and 0 °C × 100 |

- Ignition load type is separate from Efficiency load type (`engine/efficiencyLoadType`, default 0) used
  by the VE table [def: engine/efficiencyLoad]. A project can run VE on MAP and timing on air mass.
  Air-mass source and VE: [fuel.md](fuel.md).

## 6. How the final angle is built

From the help schematic [help: ignition#angle] (image `ignition/Ignition_schematic.png`):

1. Base table value plus the summed corrections: Coolant temperature, Intake charge temperature, Down-shift
   RPM matching, PIT limiter, Traction control, Gear shift, Custom. The sum of all applied corrections is
   the channel `ignition/corrections/angle` and is added to Base [help: ignition#corrections/angle].
2. A selector replaces that result with the angle of an active strategy: Launch control, Anti-lag,
   Cranking, Idle, Overrun. The selected source is `ignition/angle/source` (`eIgnitionAngleSource`:
   0 "Ignition table", 1 "Overrun", 2 "Idle", 3 "Cranking", 4 "Anti-lag", 5 "Launch control",
   6 "Ignition lock") [enum: eIgnitionAngleSource]. Per the drawing, the summed corrections do not pass
   through when an override source is selected; confirm with Source and `corrections/angle` in a log.
3. Ramping smooths the transition, then the result is `ignition/angle`: the final angle without
   per-cylinder trim and knock retard [help: ignition#angle].
4. Per cylinder: plus Per cylinder trim, plus Per cylinder Knock Action, giving `ignition/angle/cylinder$`,
   which includes both [help: ignition#angle/cylinderS]. The drawing marks both nodes "+", but the knock
   channel `knock/action/retardCylinder$` is unsigned °RTD (positive = retard) [def: knock/action], so it
   must be subtracted in effect; the help gives no formula.
5. Ignition lock bypasses all of it and sets every cylinder to Lock value [help: ignition#angle].

- Which corrections are active is in `ignition/corrections/source`, a bitfield `eIgnitionCorrectionSource`:
  bit 0 "Ramping", 1 "Coolant temperature", 2 "Intake charge temperature", 3 "Knock detection",
  4 "Nitrous", 5 "Traction control", 6 "Pit limiter", 7 "Max Speed limiter", 8 "Gear shift",
  9 "Down-shift RPM matching", 10 "RPM limit", 11 "VVT switched", 12 "Custom",
  13 "Rolling launch Control" [enum: eIgnitionCorrectionSource].
- Nitrous, Max speed limiter, RPM limit, VVT switched and Rolling launch are in the bitfield but not on the
  schematic, so where they enter is not documented. Their names suggest the corrections sum.
- The help does not give the order of the additions; all are sums, so order matters only around the
  limits and the selector.
- Different fuels: the 261.5 definition, help and Software Guide have no octane, RON or fuel quality setting and
  no switchable table set or map switch function (searched for those terms). Only trace: the guide's CAN stream
  bit OUTFLAGS4 bit 6 "BOOST MAP SET", "Current set of boost parameters" [pdf: guide p80]; no setting in the
  definition selects such a set, so what drives that bit is not documented. What exists:
  - Fuel side: `fuel/rail1/fuelType` plus ethanol content, fixed or from the flex sensor, and the %
    correction `fuel/corrections/ethanolContent` ([fuel.md](fuel.md) section 4); boost target correction
    `boost/target/corrFlexFuel` ([boost.md](boost.md)).
  - Ignition: no correction vs ethanol exists. Use Custom with `sensors/flexFuel/ethanolContent` or a switch
    channel on an axis [def: ignition/corrections/custom] [help: ignition#corrections/custom], or make Base 4D
    (Ignition Angle Base, Lambda target Base and Boost Target Base were converted for 4D in 96.0)
    [pdf: changelog p43]. A 4D Z axis on a discrete channel (for example a rotary switch, `switches/customRotarySwitch`,
    4 of them) returns one slice without interpolation; a continuous one such as ethanol % interpolates between
    slices [pdf: guide p31] [def: switches/customRotarySwitch].
  - Knock: no fuel or ethanol setting; the threshold table defaults to ignition load x RPM
    [def: knock/detection/threshold] ([knock.md](knock.md)).

## 7. Corrections, one by one

| Correction (id) | Unit, range | Default axes | Source bit |
| --- | --- | --- | --- |
| Coolant temperature (`ignition/corrections/engCoolantTemp`) | °ADV, -120.0 to 80.0 | X `sensors/clt`, 0 and 120 °C | 1 |
| Intake charge temperature (`ignition/corrections/intakeChargeTemp`) | °ADV, -120.0 to 80.0 | X `engine/intakeChargeTemp` (not IAT) | 2 |
| Custom (`ignition/corrections/custom`) | °ADV, -120.0 to 80.0 | none; user picks X/Y/Z [help: ignition#corrections/custom] | 12 |
| Per cylinder, Cylinder 1..12 (`ignition/corrections/cylinder1` ...) | °ADV, -12.5 to 12.5 | none; scalar or 2D/3D/4D since 111.0 [pdf: changelog p28] | not in bitfield |
| RPM limiter (`engine/rpmLimiter/ignAngleCorrectionBase`) | °ADV, -120.0 to 0 | X `engine/rpmLimiter/error` | 10 |
| Pit limiter (`sport/pitLimiter/ignAngleCorrectionBase`) | °ADV, -120.0 to 0 | X `sport/pitLimiter/speedLimitError` | 6 |
| Max speed limiter (`vehicle/speedLimiter/ignAngleCorrectionBase`) | °ADV, -120.0 to 0 | X `vehicle/speedLimiter/targetError` | 7 |
| Down-shift RPM matching (`drivetrain/gearbox/rpmMatchingIgnCorrectionBase`) | °ADV, -120.0 to 0 | X RPM-target error | 9 |
| Traction / Gear shift torque reduction (`tractionCtrl/torqueReduction/ignCorrection`, `drivetrain/gearbox/torqueReduction/ignCorrection`) | °ADV, -120.0 to 0 | X torque reduction % | 5, 8 |
| Nitrous (`sport/nitrous/ignitionCorrection/base`) | °ADV, -120.0 to 20.0 | X efficiency load, Y RPM | 4 |
| Rolling launch (`sport/rollingLC/ignAngleCorrection/base`) | °ADV, -80.0 to 0 | | 13 |
| VVT switched (`vvt/switched/ignAngleCorr`) | °ADV, -120.0 to 80.0 | X ignition load | 11 |

Ranges and axes from the definition [def: ignition/corrections, engine/rpmLimiter, sport/pitLimiter,
vehicle/speedLimiter, drivetrain/gearbox, struct eTorqueReduction, sport/nitrous, sport/rollingLC,
vvt/switched]. All limiter-type tables are capped at 0, so they can only retard. Details of the
motorsport ones: [motorsport.md](motorsport.md), [gearshift.md](gearshift.md), [traction.md](traction.md);
VVT switched: [vvt.md](vvt.md).

- CLT and charge temperature tables default to two points with 0 (no correction) [def: ignition/corrections].
- Per cylinder trims use the cylinder number, not the firing position [help: ignition#corrections/Percylinder].
- Override sources and their angles (absolute °BTDC, they replace the table, section 6): Cranking
  `cranking/ignitionAngle` ([trigger.md](trigger.md) section 7); Idle `idle/ignition/angleTarget`,
  `angleMin`, `angleMax` ([idle.md](idle.md)); Overrun `overrun/ignAngleOverride`, -120 to 80, default
  -5 vs RPM, with Enter rate and Exit rate in °/s (interplay with idle: [idle.md](idle.md) section 7); Launch control
  `sport/launchControl/ignAngle/base`, default -8.0; Anti-lag `sport/als/ignAngle`, default -5.0, X RPM,
  Y APS ([motorsport.md](motorsport.md)) [def: overrun/ignAngleOverride, sport/launchControl/ignAngle,
  sport/als/ignAngle].
- Strategy transition ramping for the gearbox: `drivetrain/gearbox/ignAngleAdvanceRate` and
  `ignAngleRetardRate`, °/rev, divider 10, default 12.0 [def: drivetrain/gearbox].

## 8. Limits, lock, latency

| Setting (id) | Unit, range, default | Meaning |
| --- | --- | --- |
| Limit max (`ignition/angle/limitMax`) | °BTDC, whole degrees, 0 to 80, default 60 | most advance allowed; final angle clamped [help: ignition#angle/limitMax] |
| Limit min (`ignition/angle/limitMin`) | °BTDC, -120 to 0, default -60 | most retard allowed (-60 = 60° ATDC) [help: ignition#angle/limitMin] |
| Lock (`ignition/angle/lock`) | bool, default 0 | replaces all strategy angles [help: ignition#angle/lock] |
| Lock value (`ignition/angle/lockValue`) | °BTDC, -120.0 to 80.0, default 10.0 | fixed angle while locked |
| Latency (`ignition/latency`) | µs, 0 to 200, default 40 | help text is a placeholder ("This is a variable") [help: ignition#latency] |

- Whether the clamp applies before or after per-cylinder trim and knock retard is not documented.
- Lock is for setting First TDC angle and checking coil assignment with a strobe; switch it off after.
  Procedure: [trigger.md](trigger.md) section 10. 93.0 fixed lock with the Idle strategy [pdf: changelog p44].
- Latency: added in 212.0 [pdf: changelog p23]; default 40 µs for new projects since 216.0
  [pdf: changelog p20]. The Scope
  draws theoretical spark timing including latency when "Show ignition output timing" is off
  [pdf: guide p40]. A fixed time is worth 6 × RPM × t degrees: 40 µs = 1.44° at 6000 rpm.

## 9. Spark cut and the RPM limiter's ignition part

Cylinder cut is shared by many strategies. The engine channel `engine/cylinderCut` (%) shows the active
cut, `cylinderCutSource` the winner (`eCylindersCutSource`), and `cylinderCutCandidates` the bitfield of
requesters (`eCylindersCutCandidates`); the strategy asking for the most cut wins
[help: engine#cylinderCutCandidates] [enum: eCylindersCutSource, eCylindersCutCandidates].

- Sources [enum: eCylindersCutSource]: 0 None, 1 Down-shift RPM matching, 2 Gear shift, 3 Traction
  control, 4 Pit limiter, 5 Launch control, 6 Anti-lag, 7 Max speed limiter, 8 Cranking, 9 RPM limiter,
  10 Overboost protection, 11 Rolling launch control, 12 Injector duty cycle high, 13 Overrun.
  The help file still carries an older list with other numbers (`eCylinderCutSource`); use the log
  paramlist.
- Cut type, per strategy (`eCylindersCutType`): 0 "Ignition and fuel", 1 "Only fuel", 2 "Only ignition"
  [enum: eCylindersCutType]. Only ignition: fuel events are still executed [help: engine#rpmLimiter/cylinderCutType].
- Executed per-cylinder flags: `trigger/executedSparkCut`, `trigger/executedFuelCut` (bit 0 = cylinder 1)
  [def: trigger].

RPM limiter (`engine/rpmLimiter`) ignition-related elements [def: engine/rpmLimiter] [help: engine#rpmLimiter]:

| Element (id) | Unit, scaling, default | Meaning |
| --- | --- | --- |
| Target base (`targetBase`) | rpm vs CLT; default 3500, 5000, 5000, 3500 at 70.0, 71.0, 104.0, 105.0 °C | limit target |
| Target correction (`targetCorrection`) | rpm, -2000 to 2000, user axes | offset added to target |
| Error (channel `error`) | rpm | see note below |
| Min RPM error (`minError`) | rpm, -2000 to 0, default -500 | strategy enabled above this error |
| Ignition angle correction base (`ignAngleCorrectionBase`) | °ADV, -120.0 to 0, X error; default X -500, -200, 0, 200 | retard vs error |
| Retard rate max / Advance rate max (`ignAngleCorrRetardRateMax`, `ignAngleCorrAdvanceRateMax`) | °/rev, divider 100, default 3.00 | slew limits of that correction |
| Cylinders cut mode (`cylinderCutMode`) | 0 "Percent", 1 "Automatic" [enum: eFuelSparkCutMode] | Percent uses the Base table; Automatic cuts while RPM is above target and hides Base and Rate max [help: engine#rpmLimiter/cylinderCutMode] |
| Cylinders cut base (`cylinderCutBase`) | %, divider 2, 0 to 100, X error | |
| Cylinders cut type (`cylinderCutType`) | `eCylindersCutType`, default 0 | |
| Cylinders cut rate max (`cylinderCutRateMax`) | %/rev, divider 100, default 3.00 | |
| Hard fuel cut target (`hardFuelCutTarget`) | rpm, default 4000 | full fuel cut above this RPM |

- Error sign, contradiction between sources, not settled:
  - The help writes Error = RPM Limiter Target − Engine RPM [help: engine#rpmLimiter/error].
  - Against it [def: engine/rpmLimiter]: Min RPM error is limited to -2000 to 0 (default -500) and enables
    the strategy "above" it; the default error axes run -500 to +200 with ignition correction capped at 0.
    Under the help's sign the strategy would be enabled at every RPM below target + 500.
  - Against it [maps]: every map has no retard and no cut at its most negative error point; B48,
    B58, LT and N14 then retard and cut steadily more toward positive error (LT: 0 at -300 to -6.0° at
    +100; B48 cut 0% at -250 to 100% at +200). S54 and S65 are not monotonic (S65 retard returns to 0 at
    +50). That reads as Error = Engine RPM − Target, negative below the limit.
  - Unsettled until a log shows it, as in [protection.md](protection.md) section 3. Test: log `engine/rpm`,
    `engine/rpmLimiter/target` and `error`; when RPM passes the target the error turns positive
    (RPM − Target) or negative (Target − RPM). Judge no limiter table before that.
- `engine/rpmLimiter/state` (`eRpmLimiterState`): 0 "Inactive", 1 "Active - base table target source",
  2 "Active - injector DC protection target source", 3 "Active hard limit", 4 "Restore" [enum: eRpmLimiterState].
- "Automatic" cut for RPM limiter, launch, rolling launch and RPM matching arrived in 230.5
  [pdf: changelog p10]. DBW target limit and fuel parts: [protection.md](protection.md).

## 10. Base maps as observations

Not recommendations [maps]:

| Map | Coils | Load type | Limits max/min | Latency | Dwell Base (6 V ... 16 V) | Cranking angle |
| --- | --- | --- | --- | --- | --- | --- |
| BMW B48B20A Gen 1 | Passive, Sequential | 0 MAP/Std (table X re-axised to efficiency load) | 60 / -60 | 40 | 9.899 ... 2.651 ms | 7.0 flat |
| BMW B58TU Gen 2 | Passive, Sequential | 0 | 60 / -60 | 40 | 3.000 flat | 7.0 flat |
| BMW S54B32 | Passive, Sequential | 2 TPS | 60 / -110 | 0 | 3.500 at 6 V ... 1.200 at 17 V | 20 / 10 vs CLT |
| BMW S65B40 | Passive, Sequential | 2 TPS | 60 / -40 | 0 | 2.000 flat (6 to 30 V axis) | 20 / 10 vs CLT |
| Camaro, Corvette LT1/LT4 | Active, Sequential | 0 | 60 / -60 | 40 | 9.359 ... 2.593 ms | 2.0 at 0 rpm, 7.0 at 500 rpm |
| Mini R56 N14 | Passive, Sequential | 0 | 60 / -60 | 40 | 10.000 ... 1.973 ms, 1.136 at 25 V | 2.0 to 7.0 over 0 to 500 rpm |

- Coil assignment is output n = cylinder n in all maps. RPM correction of dwell is 0 everywhere.
- Charge temperature correction: B48 0 to -6.0° from 50 to 120 °C; LT4 -1.0° at 60 °C to -8.0° at
  100 °C; N14 -1.0 at 60 to -4.0 at 90 °C; S54 uses IAT (`sensors/iat`) on the axis, down to -3.0°.
  CLT correction is 0 in all maps.
- RPM limiter ignition: LT maps -1.0, -2.0, -4.0, -6.0° at error -200, -100, 0, +100 with Automatic cut,
  Only ignition, Rate max 20 %/rev; S54 -6.0° at -100 to -20.0° at +50, Only fuel, no cut mode stored
  (default 0 "Percent").

## 11. Changes by firmware version

| Version | Change | Source |
| --- | --- | --- |
| 93.0 | ignition lock works with the Idle strategy | [pdf: changelog p44] |
| 96.0 | 4D/scalar tables, Ignition Angle Base converted; wasted spark with secondary = sequential fuel | [pdf: changelog p43] |
| 110.0 | Custom correction table; EvoX decoder change (2 cylinders were 10° retarded) | [pdf: changelog p30] |
| 111.0 | per-cylinder trims as scalar or 2D/3D/4D maps | [pdf: changelog p28] |
| 115.0 | trailing spark for 4-stroke and 2-stroke | [pdf: changelog p26] |
| 212.0, 216.0 | Ignition Latency added; default 40 µs for new projects | [pdf: changelog p23, p20] |
| 219.0 | rotary high RPM long dwell fix; intervention counter with trailing spark fixed | [pdf: changelog p18] |
| 230.5 | Automatic cylinder cut mode | [pdf: changelog p10] |

## Flaws to look for

- `ignition/angle/lock` = 1, or `ignition/angle/source` = 6 in a log.
- Control method 0 "Sequential" with `trigger/secondary/pattern` 0: no phase, so sequential spark cannot work.
- Assignment that follows the firing order (cylinder 3 on Ignition 2 on a 1-3-4-2 engine) while wiring is
  output n to cylinder n, or the reverse; prove with Test outputs and the lock.
- Ignition 9 to 12 (values 9, 10, 55, 56) assigned in a PRO-8 project; Ignition 11/12 with Type
  "Passive".
- Coil Type "Active" on coils without an igniter, or "Passive" on smart coils.
- Dwell Base with a flat or high value at low voltage copied from another coil; RPM correction nonzero
  without a reason.
- Large `ignition/coils/dwellTime/errorCyl$` on the cylinders near the gap: wrong trigger edge.
- Odd fire with `tdcPositions` not starting at 0, not rising, or reaching 720.
- Ignition load type changed after the base table was tuned (axis meaning changes; values stay).
- Base table X axis channel differs from `engine/ignitionLoad` without a note (B48 map pattern).
- Charge temperature correction axis on `sensors/iat` instead of `engine/intakeChargeTemp`, or the reverse,
  against what the tuner believes.
- Limit max below the highest table cell plus corrections, so the table is silently clipped.
- Positive values in a limiter or torque reduction ignition table: impossible (range ends at 0); a script
  writing them is clamped.
- Per-cylinder trim filled in firing-position order instead of cylinder order.
- Latency 0 in an old project carried to new firmware while the strobe was set with 40 (or the reverse).
- RPM limiter tables shaped for the other error sign than the base maps use (retard or cut growing toward
  negative error); see the sign note in section 9.

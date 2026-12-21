# EMU Black: knock sensing and knock action
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Overview and what counts as knock
- Sensor inputs and wiring
- Sensor parameters
- Sampling
- Engine noise table
- Gear correction table
- Action
- Log channels and statuses
- Calibration as the vendor documents it
- Related settings elsewhere
- V2 and Classic differences
- Flaws to look for

## Overview and what counts as knock

- Menu `Knock sensors` has three blocks, two tables and a log group: `Sensor parameters`, `Sampling`, `Action`, tables
  `Engine noise` and `Gear correction`, log group `Knock Sensing` [menu: Knock sensors].
- Per cylinder, the ECU integrates the band-pass filtered sensor voltage during the knock window and compares the
  result with the reference from the Engine noise table. Above the reference means knock; the larger the difference,
  the more severe [help: Knocksensors#Knocksensors, Knocksensors#Enginenoise].
- Sign of knock level, a contradiction in the V3 help: it defines `Knock Level Peak` as Engine noise minus Knock voltage
  peak cyl, yet says 0 = no knock, above 0 = knock, and knock = peak above noise [help: Knocksensors#Knocksensors,
  Knocksensors#logGroup_KnockSensing]. V2 help gives sensor value minus noise [help2: Knocksensors_Action.html]. The
  channel is unsigned (ubyte /51) [logdef: knockLevel], so read it as max(peak minus noise, 0); the printed formula is
  the outlier.
- Every engine cycle with knock increments `Knock count` (saturates at 65535) [help: Knocksensors#Knocksensors].
- Detection (log channels, window, noise table) works whether or not the Action strategy is on. `knockActionActive`
  defaults to 0 and `knockMaxIgnRetard` to 0, so a fresh project detects but never retards [def: knockActionActive,
  knockMaxIgnRetard].
- The only action in V3 is ignition retard. V3 has no knock fuel enrichment and no knock boost reduction setting
  (the V2 and Classic ones are listed under differences) [menu: Knock sensors/Action]. `F.Knock correction` exists as
  a flag in the Fuel active corr. list with nothing in the V3 menu to drive it: not documented [help: MiscElements#log_Fuelactivecorr_].
- Per-cylinder retard needs full sequential ignition (cam sync). Otherwise the correction applies to all cylinders at
  once [help: Knocksensors#Knocksensors, Knocksensors#Action; enum: knockIgnRetardType].
- The knock correction is not in the `Ignition angle` channel (final angle without knock and cylinder trims); read the `Knock ign retard cyl`
  channels. The ignition log flag `I.KS Correction` marks it active [help: Knocksensors#Knocksensors, Ignition#Corrections;
  pdf: migration p10].

## Sensor inputs and wiring

| Item | Fact |
| --- | --- |
| Inputs | 2 knock sensor inputs [pdf: manual-black p4; pdf: booklet p5] |
| Pins | pin 3 `Knock Sensor in #1`, pin 16 `Knock Sensor in #2` (sensor ground on pins 29, 38, 39) [pdf: pinout-black p1] |
| Input selector names | `Disable` 0, `Knock sensor input 1` 1, `Knock sensor input 2` 2 [enum: knockInput] |
| Filter, older booklet | 1-20 kHz, 3rd order anti-alias filter, sampling driven by ignition events [pdf: booklet p5] |

- The V3 help and guide3 give no wiring diagram or shielding rule for the sensors. The V2 help says two-wire sensors
  need a ground wire, one-wire sensors ground through the block, cable must be shielded with the shield grounded at one
  end only, and that the EMU is designed for flat-response (wideband) sensors [help2: Knocksensors.html]. Treat as
  carried over to V3: [assumed], confirm in the hardware manual section of [hardware.md](hardware.md).
- The check engine light output can report knock: `Engine protection` > `Report knocking` (`failReportKnocking`, default 0)
  [def: failReportKnocking; menu: Engine protection/Check engine light]. See [protection.md](protection.md).
- CAN stream error flags include `KNOCKING` (bit 7, "Knock detected") [pdf: manual-black p12; help: CANSerial].

## Sensor parameters

Menu `Knock sensors/Sensor parameters` [menu: Knock sensors/Sensor parameters].

| Display name | Variable | Storage / default | Notes |
| --- | --- | --- | --- |
| Knock frequency | `knockFrequency` | ubyte index 0..63, default 0 | list of 64 texts below |
| Integrator | `knockIntegrator` | ubyte index 0..31, default 16 | list of 32 texts below |
| Cylinder 1 gain .. Cylinder 8 gain | `knockSensorGainCyl1`..`8` | ubyte index 0..63, default 29 | list of 64 gain texts below |
| Use TPS for noise table | `knockNoiseUseTPS` | bool, default 0 | Y axis of the noise table becomes TPS |

[def: knockFrequency, knockIntegrator, knockSensorGainCyl1, knockNoiseUseTPS]

Stored number versus displayed text. All three lists are `paramList`: the project file holds the index (the number
before the text), the client shows the text. The mapping is not linear in the gain and integrator lists, so never
scale the stored number [enum: knockFrequency, knockIntegrator, knockSensorGain].

### Knock frequency (`knockFrequency`, stored 0..63)

The text is the band-pass centre frequency. Steps are roughly proportional (3 to 7 % per step): 0..15 run 1.22 to
2.31 kHz, 16..31 run 2.46 to 4.66 kHz, 32..47 run 4.95 to 9.5 kHz, 48..63 run 10.12 to 19.98 kHz [enum: knockFrequency].

| Stored | Text | Stored | Text | Stored | Text | Stored | Text |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 1.22 kHz | 16 | 2.46 kHz | 32 | 4.95 kHz | 48 | 10.12 kHz |
| 1 | 1.26 kHz | 17 | 2.54 kHz | 33 | 5.12 kHz | 49 | 10.46 kHz |
| 2 | 1.31 kHz | 18 | 2.62 kHz | 34 | 5.29 kHz | 50 | 10.83 kHz |
| 3 | 1.35 kHz | 19 | 2.71 kHz | 35 | 5.48 kHz | 51 | 11.22 kHz |
| 4 | 1.40 kHz | 20 | 2.81 kHz | 36 | 5.68 kHz | 52 | 11.65 kHz |
| 5 | 1.45 kHz | 21 | 2.92 kHz | 37 | 5.9 kHz | 53 | 12.1 kHz |
| 6 | 1.51 kHz | 22 | 3.03 kHz | 38 | 6.12 kHz | 54 | 12.6 kHz |
| 7 | 1.57 kHz | 23 | 3.15 kHz | 39 | 6.37 kHz | 55 | 13.14 kHz |
| 8 | 1.63 kHz | 24 | 3.28 kHz | 40 | 6.64 kHz | 56 | 13.72 kHz |
| 9 | 1.71 kHz | 25 | 3.43 kHz | 41 | 6.94 kHz | 57 | 14.36 kHz |
| 10 | 1.78 kHz | 26 | 3.59 kHz | 42 | 7.27 kHz | 58 | 15.07 kHz |
| 11 | 1.87 kHz | 27 | 3.76 kHz | 43 | 7.63 kHz | 59 | 15.84 kHz |
| 12 | 1.96 kHz | 28 | 3.95 kHz | 44 | 8.02 kHz | 60 | 16.71 kHz |
| 13 | 2.07 kHz | 29 | 4.16 kHz | 45 | 8.46 kHz | 61 | 17.67 kHz |
| 14 | 2.18 kHz | 30 | 4.39 kHz | 46 | 8.95 kHz | 62 | 18.76 kHz |
| 15 | 2.31 kHz | 31 | 4.66 kHz | 47 | 9.5 kHz | 63 | 19.98 kHz |

- Vendor formula: F (kHz) = 900 / (pi x R), R = cylinder radius in mm. Example: 82.5 mm bore, R 41.25, F 6.95 kHz,
  nearest text 6.94 kHz = stored 41 [help: Knocksensors#Knocksensors, Knocksensors#Sensorparameters; enum: knockFrequency].
- The vendor warns the computed value may be useless because valvetrain and pistons excite the same band; then the
  only route is spectrum analysis of the raw sensor signal on good combustion and on knock, on a PC [help: Knocksensors#Knocksensors].
- Default 0 is 1.22 kHz: in a fresh project the frequency is untuned. Base map Audi A3 R32 uses 40 (6.64 kHz) [maps: AUDIA3_R32_BUB_FW_3_057_V1].

### Integrator (`knockIntegrator`, stored 0..31)

The text is the integrator time constant Tc. Output voltage: Vout = Vin x Gain x (knock window duration in ms / Tc),
Gain being the cylinder gain text [help: Knocksensors#Sensorparameters]. Bigger Tc gives a lower Vout.

| Stored | Text | Stored | Text | Stored | Text | Stored | Text |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 40 uSec | 8 | 80 uSec | 16 | 160 uSec | 24 | 320 uSec |
| 1 | 45 uSec | 9 | 90 uSec | 17 | 180 uSec | 25 | 360 uSec |
| 2 | 50 uSec | 10 | 100 uSec | 18 | 200 uSec | 26 | 400 uSec |
| 3 | 55 uSec | 11 | 110 uSec | 19 | 220 uSec | 27 | 440 uSec |
| 4 | 60 uSec | 12 | 120 uSec | 20 | 240 uSec | 28 | 480 uSec |
| 5 | 65 uSec | 13 | 130 uSec | 21 | 260 uSec | 29 | 520 uSec |
| 6 | 70 uSec | 14 | 140 uSec | 22 | 280 uSec | 30 | 560 uSec |
| 7 | 75 uSec | 15 | 150 uSec | 23 | 300 uSec | 31 | 600 uSec |

[enum: knockIntegrator]. Default 16 = 160 uSec [def: knockIntegrator]. Base map Audi uses 25 (360 uSec) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
V2 help advice (100 to 200 uS; higher gives better noise immunity but can hide light knock) is not repeated in V3 help
[help2: Knocksensors_Sensorparameters.html].

### Cylinder gain (`knockSensorGainCyl1`..`8`, stored 0..63)

The text is the analogue gain factor. Stored number up means gain down. Texts by stored value [enum: knockSensorGain]:

| Stored | Text | Stored | Text | Stored | Text | Stored | Text |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 2.00 | 16 | 0.89 | 32 | 0.42 | 48 | 0.21 |
| 1 | 1.88 | 17 | 0.85 | 33 | 0.4 | 49 | 0.2 |
| 2 | 1.77 | 18 | 0.81 | 34 | 0.38 | 50 | 0.19 |
| 3 | 1.68 | 19 | 0.77 | 35 | 0.36 | 51 | 0.182 |
| 4 | 1.60 | 20 | 0.74 | 36 | 0.35 | 52 | 0.174 |
| 5 | 1.52 | 21 | 0.71 | 37 | 0.33 | 53 | 0.167 |
| 6 | 1.45 | 22 | 0.68 | 38 | 0.32 | 54 | 0.16 |
| 7 | 1.39 | 23 | 0.65 | 39 | 0.308 | 55 | 0.154 |
| 8 | 1.33 | 24 | 0.63 | 40 | 0.296 | 56 | 0.148 |
| 9 | 1.28 | 25 | 0.61 | 41 | 0.286 | 57 | 0.143 |
| 10 | 1.23 | 26 | 0.59 | 42 | 0.276 | 58 | 0.138 |
| 11 | 1.18 | 27 | 0.57 | 43 | 0.267 | 59 | 0.133 |
| 12 | 1.14 | 28 | 0.55 | 44 | 0.258 | 60 | 0.129 |
| 13 | 1.06 | 29 | 0.50 | 45 | 0.25 | 61 | 0.125 |
| 14 | 1.00 | 30 | 0.47 | 46 | 0.236 | 62 | 0.118 |
| 15 | 0.94 | 31 | 0.44 | 47 | 0.22 | 63 | 0.111 |

- Default 29 = 0.50 for all eight [def: knockSensorGainCyl1]. Base map Audi keeps 29 except cylinder 4 = 32 (0.42) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Vendor aim: gain such that the voltage for normal combustion stays at or below 2 to 3 V over the whole RPM range, and
  per-cylinder gain to bring all cylinders to similar voltage (sensor placement differences) [help: Knocksensors#Sensorparameters; pdf: migration p10].
- Per-cylinder gains that differ are valid only in full sequential mode (cam sync). Otherwise set all eight equal [help: Knocksensors#Sensorparameters].
- The gains carry `cylindersDependent="1"` in the definition, so presumably only `numCylinders` of them are shown
  [def: knockSensorGainCyl1]; [assumed], unused ones keep 29.

## Sampling

Menu `Knock sensors/Sampling` [menu: Knock sensors/Sampling].

| Display name | Variable | Raw / displayed | Default | Bounds in definition |
| --- | --- | --- | --- | --- |
| Knock window start | `knockWindowStart` | raw / 2, unit `°ATDC` | raw 20 = 10 °ATDC | raw 0..50 = 0..25 ° |
| Knock window duration | `knockWindowDurationEx` | raw / 2, unit `°` | raw 120 = 60 ° | raw 20..120 = 10..60 ° |
| Cylinder 1 input .. Cylinder 8 input | `ksInputCylinder1`..`8` | index | 0 `Disable` | list 0..2 |

[def: knockWindowStart, knockWindowDurationEx, ksInputCylinder1]

- Reference angle: crankshaft degrees after TDC of the cylinder whose event is sampled. The figure shows start measured
  from TDC and duration from the window start. The help puts knock typically at about 10 to 12 degrees ATDC
  [help: Knocksensors#Knocksensors, Knocksensors#Sampling; client: Resources/Help/EN/Images/Knock/knockWindow.png].
- Definition min/max are file values, so displayed bounds are half (column above). Base map Audi stores 20 and 120
  (10 deg, 60 deg) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Sensor to cylinder: each cylinder is assigned `Disable`, `Knock sensor input 1` or `Knock sensor input 2`
  [enum: knockInput]. V and some inline engines use both sensors [help: Knocksensors#Knocksensors]. The symbol's min 1
  is not a bound (drop-downs are bounded by their list); default is 0, so a cylinder left at `Disable` is never
  sampled (no voltage, no knock) [def: ksInputCylinder1].
- Base map Audi (6 cyl, two sensors): cylinders 1 to 3 on input 1, 4 to 6 on input 2, 7 and 8 at 0
  [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Window length is in degrees, so its duration in time changes with RPM; the integrator formula uses the window in ms
  (Vout scales with window ms / Tc) [help: Knocksensors#Sensorparameters].

## Engine noise table

Menu `Knock sensors/Engine noise` (`knockNoiseTable`) [menu: Knock sensors; def: knockNoiseTable].

- Size 8 x 6, ubyte, unit V, raw / 51 (255 = 5.00 V), default raw 100 = 1.96 V in every cell [def: knockNoiseTable].
- Axes per help: X = RPM [rpm], Y = MAP sensor [kPa] [help: Knocksensors#Enginenoise]. Definition: X bins
  `rpmBinsKnock` (8, default 1000..8000 step 1000), Y bins `mapKnockBin` (6 values, default 50, 75, 100, 125, 150,
  175 kPa) [def: rpmBinsKnock, mapKnockBin]. `data` runs along X first (confirmed by the Audi map: each row rises
  with RPM) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- `Use TPS for noise table` forces the Y axis to TPS [help: Knocksensors#Sensorparameters]. The Y bin symbol is MAP in
  kPa; whether the bins are reinterpreted as % is not documented. Test: toggle it in the client and read the axis label.
- Meaning: the table is the sensor voltage expected for sound combustion. Cells above real noise hide knock; cells
  below it cause false knock and retard [help: Knocksensors#Enginenoise].
- Base map Audi: bins RPM 1000 to 6000 (8 points) and MAP 50 to 157 kPa; every row identical: 0.61, 0.71, 0.90, 0.94,
  1.20, 1.29, 1.63, 1.96 V from low to high RPM [maps: AUDIA3_R32_BUB_FW_3_057_V1] (hex 1F 24 2E 30 3D 42 53 64 / 51).

## Gear correction table

`Knock sensors/Gear correction` (`knockGainScaleByGear`) [menu: Knock sensors; def: knockGainScaleByGear].

- 10 bins on `gearSensorBins` (gear -1 to 8), sbyte, unit %, range -50 to 50, default 0 for all [def: knockGainScaleByGear, gearSensorBins].
- Scales the knock signal gain by gear to compensate for different vibration levels: 0 no correction, positive raises
  the sensor voltage, negative lowers it [help: Knocksensors#Gearcorrection]. Which gear value drives it is not
  stated; the shared axis points to log channel `gear` (from the gear detection in [gearbox.md](gearbox.md)).

## Action

Menu `Knock sensors/Action` [menu: Knock sensors/Action].

Each engine cycle, per cylinder (or for all):

    if knock level > 0:
        retard = retard + knock level x Ignition retard rate
        if retard > Max ignition retard: retard = Max ignition retard
    else, every "Restore rate" engine cycles:
        retard = retard - 1

[help: Knocksensors#Action]. Retard is a positive number of degrees taken off the advance. The log shows it positive,
0 to 31.875 [logdef: knockIgnCorrCyl1].

| Display name | Variable | Raw / displayed | Default | Bounds |
| --- | --- | --- | --- | --- |
| Active | `knockActionActive` | bool | 0 (off) | |
| Min RPM | `knockActionMinRPM` | rpm | 2000 | 500..20000 |
| Max RPM | `knockActionMaxRPM` | rpm | 6000 | 2000..20000 |
| Min TPS | `knockActionMinTps` | % | 0 | 0..100 |
| Fuel/spark cut delay | `kscutDelay` | ms | 300 | 0..1000 |
| Ignition control type | `knockIgnitionRetardControlType` | index | 0 `All cylinders` | |
| Ignition retard rate | `knockIgnRetardRate` | raw / 4, `°/V` | raw 4 = 1.0 °/V | raw 0..40 (0 to 10 °/V) |
| Max ignition retard | `knockMaxIgnRetard` | `°` | 0 | 0..30 |
| Restore rate | `knockRestoreRate` | `cycle/°` | 10 | 1..255 |

[def: knockActionActive, knockActionMinRPM, knockActionMaxRPM, knockActionMinTps, kscutDelay,
knockIgnitionRetardControlType, knockIgnRetardRate, knockMaxIgnRetard, knockRestoreRate]

- Ignition control type texts: `All cylinders` 0, `Per cylinder (only when full seq. ign)` 1 [enum: knockIgnRetardType].
- All fields except `Active` are greyed when `Active` is off. The menu vetoes Min RPM >= Max RPM [menu: Knock sensors/Action].
- Active only when RPM is between Min and Max and TPS is at or above Min TPS [help: Knocksensors#Action]. Whether Max
  RPM is inclusive is not documented.
- Fuel cut and spark cut suspend the strategy. It resumes after `Fuel/spark cut delay` ms from the end of the cut
  [help: Knocksensors#Action].
- Restore: after the stated number of knock-free cycles, one degree is removed [help: Knocksensors#Action]. Unit text in
  the definition is `cycle/°`; V2 and Classic use "revolutions" (see differences); one engine cycle is two crankshaft
  revolutions in a four-stroke, so the same number is not the same time in V2 [def: knockRestoreRate; def2: knockRestoreRate].
- Retard accumulates from knock level: rate in degrees per volt per engine cycle. Example: level 0.5 V, rate 1.0 °/V,
  adds 0.5 deg per knocking cycle [help: Knocksensors#Action].
- Interaction with ignition: the correction is outside the base ignition angle and outside any ignition trims, applied
  per cylinder in sequential mode [help: Knocksensors#Knocksensors, Ignition#Corrections, MiscElements#log_Ignition].
  See [ignition.md](ignition.md).
- A function can switch to a more conservative ignition table when `Knock count` exceeds a threshold [help:
  Knocksensors#Knocksensors, Tablesswitching#Tablesswitching]. See [functions.md](functions.md).
- Base map Audi: `Active` 0, Max ignition retard 0, rate 4, restore 10, control type 0, `kscutDelay` 0 (not the
  default 300): strategy shipped off [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## Log channels and statuses

Group `Knock Sensing`; log preset `Knock` holds RPM, MAP, IgnAngle, status, count, cylinders, level, noise and the
eight retard channels [logdef: Knock Sensing; logdef: Knock]. Channel names are as in the log definition.

| Channel (user name) | Variable | Storage, scaling | Meaning |
| --- | --- | --- | --- |
| Knock Level Peak | `knockLevel` | ubyte, /51, V | Max knock level since the last log sample; 0 = no knock |
| Knock Engine Noise | `engineNoise` | ubyte, /51, V | Reference from the noise table (whether the gear correction scales it is not documented) |
| Knock voltage peak cyl 1..8 | `knockVoltagePeakCyl1`..`8` | ubyte, /51, V | Integrated sensor voltage per cylinder |
| Knock ign retard cyl 1..8 | `knockIgnCorrCyl1`..`8` | ubyte, /8, deg | Current correction per cylinder |
| Knocking cylinders | `knockCylinders` | ubyte bitfield | Cylinders with knock since last sample |
| Knock count | `knockCount` | word | Engine cycles with knock; stops at 65535 |
| Knock action status | `knockActionsStatus` | ubyte enum | See below |
| Knock ign corection | `unused22` | ubyte, /8, deg | Legacy slot in the same group; relation to the per-cylinder channels not documented |

[logdef: knockLevel, engineNoise, knockVoltagePeakCyl1, knockIgnCorrCyl1, knockCylinders, knockCount,
knockActionsStatus, unused22; help: Knocksensors#logGroup_KnockSensing]

- `Knocking cylinders` bit values: CYL 1 = 1, CYL 2 = 2, CYL 3 = 4 .. CYL 8 = 128 [help: Functions]. The log definition
  lists `NO KNOCK` 0 and CYL 1..8 as bitfield entries [enum: knockCylindersBits].
- `Knock action status` values: `Disabled` 0, `Inactive - conditions not met` 1, `Inactive - no knock` 2, `Active` 3
  [enum: knockActionStauts; help: Functions].
- A log sample is a snapshot: `Knock Level Peak` and `Knocking cylinders` hold what happened since the previous
  sample, so brief knock still shows at a low log rate; `Knock voltage peak cyl` is the per-cylinder value to
  compare with `Knock Engine Noise` [help: Knocksensors#Knocksensors].
- When Action control type is `All cylinders`, which retard channel carries the value is not documented. Test: log
  with a forced knock and compare cylinders 1..8.

## Calibration as the vendor documents it

No step-by-step procedure exists in guide3 (it only lists the menu) [pdf: guide3 p12]. The V3 help gives these
elements, in this order of dependency [help: Knocksensors]:

1. Set `Knock frequency` from F = 900 / (pi x R); if no usable signal, record the raw sensor on a PC and pick the
   frequency from the spectrum of good combustion versus knock.
2. Assign sensors to cylinders (`Sampling`), set the window start and duration to cover where knock occurs.
3. Set cylinder gains so normal-combustion voltage stays at or below 2 to 3 V over the full RPM range, and similar
   across cylinders. Integrator trades noise immunity against sensitivity (V2 help: 100 to 200 uS suggested).
4. Fill the `Engine noise` table with the normal-combustion voltage (log `Knock voltage peak cyl` in a known clean
   sweep); `Knock Level Peak` should stay 0 on clean combustion. Use `Gear correction` if voltage varies by gear.
5. Enable `Action`, set rpm/TPS gates, rate, max retard and restore rate; check `Knock action status` and the
   per-cylinder retard channels, not `Ignition angle`.

The text sequence is the vendor's content; the numbering is a summary, not a documented procedure.

## Related settings elsewhere

- `Engine protection/Check engine light`: `Report knocking` [menu: Engine protection/Check engine light]. [protection.md](protection.md).
- Nitrous ignition correction delay is a separate knock-avoidance setting, not part of this strategy [help: Nitrous].
  See [nitrous.md](nitrous.md).
- Functions can use `Knocking cylinders` and `Knock action status` as inputs [help: Functions]. [functions.md](functions.md).

## V2 and Classic differences

V2 (`.emub`, 2.175) and Classic (`.emu`, 1.227) have a different strategy layout [menu2: Knock sensors; menu1: Knock sensors].

| Topic | V3 | V2 | Classic |
| --- | --- | --- | --- |
| Gain | 8 per-cylinder `knockSensorGainCyl1..8`, index 0..63, default 29 | one `knockSensorGain`, same 64-text list (symbol max 31), default 0 (text 2.00) [def2: knockSensorGain; enum2: knockSensorGain] | same, default 0 [def1: knockSensorGain; enum1: knockSensorGain] |
| Sensor to cylinder | `Cylinder N input`, 8 cylinders (`ksInputCylinderN`) | `Ignition event N knock input`, 12 events (`knockSensorIgnEvent1..12`), list text `No sampling` for 0 [def2: knockSensorIgnEvent1; enum2: knockInput] | 12 events [def1: knockSensorIgnEvent1] |
| Window duration | `knockWindowDurationEx` default raw 120 | `knockWindowDuration` default raw 100 [def2: knockWindowDuration] | same, 100 [def1: knockWindowDuration] |
| Noise table | 8 x 6 (RPM x MAP) | 20 x 4, X `rpmBins` (20), Y `mapKnockBin` 50, 80, 110, 125 kPa [def2: knockNoiseTable, mapKnockBin] | 20 x 1, RPM only [def1: knockNoiseTable] |
| Gear correction, TPS-as-Y | present | absent [menu2: Knock sensors] | absent [menu1: Knock sensors] |
| Ignition retard | per cylinder or all | all events | all |
| Fuel enrichment | none | `Fuel enrich rate` (`knockFuelEnrichRate`, raw/4 %/V, default raw 4) and `Max fuel enrich` (0..30 %, default 0) [def2: knockFuelEnrichRate, knockMaxFuelEnrich] | same two [def1: knockFuelEnrichRate, knockMaxFuelEnrich] |
| Boost reduction | none | `Boost corr. rate` (`knockBoostLowerRate`, raw/2 %/V) and `Max boost correction` (`knockBoostCorrLimit`, raw/2 %), defaults 0 [def2: knockBoostLowerRate, knockBoostCorrLimit] | same [def1: knockBoostLowerRate, knockBoostCorrLimit] |
| Cut delay | one `kscutDelay`, ms, default 300 | `Gearcut delay` (`ksGearcutDelay`) and `Spark cut delay` (`ksSparkCutDelay`), ms, default 0 [def2: ksGearcutDelay, ksSparkCutDelay] | `Spark cut delay` only, ubyte 0..255 ms [def1: ksSparkCutDelay] |
| Action gates | RPM, TPS min | RPM, TPS min [menu2: Knock sensors/Action] | RPM, MAP min/max, TPS min/max (`knockActionMinMAP/MaxMAP/MinTPS/MaxTPS`) [def1: knockActionMinMAP, knockActionMaxMAP, knockActionMaxTPS] |
| Restore rate | `cycle/°`, default 10 | `revolutions`, default 10; per restore step 1% fuel and 1 deg [def2: knockRestoreRate; help2: Knocksensors_Action.html] | `revolutions` [def1: knockRestoreRate] |
| Retard rate range | raw 0..40 | raw 0..100 [def2: knockIgnRetardRate] | raw 0..100 [def1: knockIgnRetardRate] |
| Retard log | `knockIgnCorrCyl1..8`, `knockCylinders` | `knockIgnRetard` (`Knock Action Ign. Retard`), `knockFuelEnrich` (`Knock Action Fuel Enrich.`), `knockBits` (`Knock ignition event`), `knockValue` (`Knock Sensor value`), `knockLevel`, `engineNoise` [logdef2: knockValue, knockIgnRetard, knockFuelEnrich, knockBits] | same set [logdef1: knockValue, knockIgnRetard, knockFuelEnrich, knockBits] |
| Knock level | `Knock Level Peak` | `Knock Level` = knock sensor value minus engine noise [help2: Knocksensors.html] | same names [logdef1: knockLevel] |

- Migration: a V2 project loses the fuel enrichment and boost reduction settings and the 12-event sensor map; the V3
  strategy corrects only ignition. The V2 single gain must be copied to the per-cylinder gains by hand
  (same index: the gain, frequency and integrator lists are identical in all three lines), but V2 default 0 (2.00) is
  not V3 default 29 [enum2: knockSensorGain, knockFrequency, knockIntegrator].
- In V2 the knock frequency formula in the help is 1800/(pi x D), D the bore in mm, equal to V3 with R = D/2 [help2: Knocksensors_Sensorparameters.html].

## Flaws to look for

- `knockActionActive` 0 or `knockMaxIgnRetard` 0 on an engine with sensors fitted: detection is logged, nothing is
  retarded [def: knockActionActive, knockMaxIgnRetard].
- `knockFrequency` still 0 (1.22 kHz) or gains still 29 on all cylinders with no sign of tuning [def: knockFrequency].
- All cylinders on one input with a two-sensor layout, or a cylinder left at `Disable` (0): that cylinder never
  reports voltage [enum: knockInput].
- `Per cylinder` control with different cylinder gains but no cam sync or no full sequential ignition: gains must be
  equal and retard applies to all cylinders [help: Knocksensors#Sensorparameters, Knocksensors#Action].
- Noise table left at default 1.96 V flat: low-load cells are far above real noise, so light knock is not seen; or
  a table set below real noise at an RPM: constant retard [def: knockNoiseTable].
- `Knock Level Peak` above 0 while `Knock voltage peak cyl` is below the table noise, or the reverse: table axes
  or `Use TPS for noise table` do not match what was calibrated [help: Knocksensors#Sensorparameters].
- Retard channels non-zero while `Ignition angle` is clean: expected, the correction is not in that channel [pdf: migration p10].
- `Knock count` sitting at 65535: saturated, cannot be used to compare sessions [help: Knocksensors#Knocksensors].
- `Min RPM` above the RPM where knock matters, or `Min TPS` above part-throttle: status stays `Inactive - conditions
  not met` (1) during the knock event [enum: knockActionStauts].
- `Fuel/spark cut delay` large with launch or gear cut in use: status stays inactive after each cut [def: kscutDelay].
- Compare the cycles needed to reach Max ignition retard (from the retard rate) with `Restore rate` (cycles per degree): a
  restore of 10 cycles per degree is slow next to a retard built in a few cycles [def: knockRestoreRate].
- A V2 project opened in V3 with fuel enrichment or boost correction values: those settings do not exist in V3 [def2: knockFuelEnrichRate].

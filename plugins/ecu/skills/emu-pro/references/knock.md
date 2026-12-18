# EMU PRO: knock detection and knock action

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Hardware, PRO-8 versus PRO-16
- 2. Signal chain
- 3. Detection settings
- 4. Channels, states and flags
- 5. Action: retard, enrichment, boost cut
- 6. Base maps as observations
- 7. Calibration
- 8. Changes by firmware version
- Flaws to look for

Scope `knock` [def: knock]. Spark angle path and where knock retard enters: [ignition.md](ignition.md)
section 6. Knock windows on the Scope: [trigger.md](trigger.md) section 8. Boost target and fuel
correction context: [fuel.md](fuel.md), [protection.md](protection.md). Log channels: [logging.md](logging.md).

## 1. Hardware, PRO-8 versus PRO-16

- Both models: two knock inputs, Knock sensor 1 on pin B16 and Knock sensor 2 on B17, wired between the
  input and analog ground; gain and filter frequency configurable; maximum input 14 V
  [pdf: pinout16 p2, p5] [pdf: pinout8 p2, p5] [pdf: manual p5].
- The knock settings carry no `hardware` attribute, and cylinder count is 1 to 12 on both models, so the
  knock strategy is the same on PRO-8 and PRO-16 [def: knock, engine/cylindersCount]. A PRO-8 has only
  8 ignition outputs.
- Wiring example: Knock 1 on B16 with a shield [pdf: wiring-4cyl p1]. LT1/LT4 adapter: B16 = knock sensor
  bank 1, B17 = bank 2 [pdf: lt1-adapter p7].
- Chip health: `ecu/knockChipState` (`eKnockChipState`): -2 "Chip error", -1 "SPI error", 0 "OK"
  [def: ecu/knockChipState] [enum: eKnockChipState].

## 2. Signal chain

A dedicated two-channel chip processes the sensor signals [help: knock#detection] (drawing
`knock/detection.png`):

1. Amplification by Gain / Sensor (`sensorGain1`, `sensorGain2`).
2. Third-order anti-aliasing filter, then a band-pass filter at the selected Frequency.
3. Full-wave rectification.
4. Integration over the integrator time constant. The integrator resets at the start of each knock window.
5. Multiplication by Gain / Cylinder (`cylGain`), giving the per-cylinder value. 100% = integrator
   saturated.

Then, per cylinder [help: knock#Grouplevel, knock#detectedCylinders]:

- Signal (`knock/detection/signalCylinder$`) is compared with Threshold (`knock/detection/threshold`).
- Level (`knock/levelCylinder$`) = Signal − Threshold.
- Detected (`knock/detectedCylinders`) bit = 1 when Signal > Threshold.

The help text for "Level" in one place says level is a percentage of sensor saturation
[help: knock#levelCylinderS]; in the group text it is Signal minus Threshold [help: knock#Grouplevel].
Both use the unit % with the same scaling (raw × 100 / 1024) [def: knock/levelCylinder$].

## 3. Detection settings

| Setting (id) | Scaling, range, default | Meaning |
| --- | --- | --- |
| Enable (`knock/enable`) | bool, default 0 | whole knock strategy [help: knock#enable] |
| Engine runtime min (`detection/engineRuntimeMin`) | s, divider 10, 0 to 25.5, default 2.0 | detection off before this runtime (232.0) |
| Engine RPM min (`detection/engineRpmMin`) | rpm, 0 to 22000, default 500 | detection off below (232.0) [pdf: changelog p7] |
| Frequency (`detection/frequency`) | index 0 to 63 into `eKnockFrequencyType`, kHz, default 0 = 1.22 kHz | band-pass centre; set to the engine's knock frequency, a function of bore, calculated or measured [help: knock#detection/frequency] |
| Gain Sensor 1, Sensor 2 (`detection/sensorGain1`, `sensorGain2`) | index 0 to 63 into `eKnockGainType`, default 0 = 2.00 | amplifier gain per sensor; index 0 is the highest gain [help: knock#detection/sensorGain1] |
| Gain Cylinder 1..12 (`detection/cylGain`) | %, raw divider 2, 80 to 120, default 100 | per-cylinder multiplier; cylinders far from a sensor usually need more [help: knock#detection/Gain] |
| Assignment Cylinder 1..12 (`detection/sensorInputs`) | `eKnockSensorInput`: 0 "None", 1 "Knock sensor 1", 2 "Knock sensor 2"; default 0 | sensor per cylinder [enum: eKnockSensorInput] |
| Window Start (`detection/windowStart`) | °ATDC, divider 10, 0 to 40.0, default 10.0 | listening starts this many degrees after TDC [help: knock#detection/windowStart] |
| Window Duration (`detection/windowDuration`) | crank °, divider 10, 10.0 to 100.0, default 50.0 | length of the window [help: knock#detection/windowDuration] |
| Integrator Type (`detection/integratorType`) | 0 "Knock window length factor", 1 "Fixed", 2 "Table" [enum: eKnockIntegratorType] | how the time constant is chosen |
| Knock window factor (`detection/integrationFactor`) | %, divider 10, 25.0 to 250.0, default 100.0 | Type 0: time constant = window time × factor |
| Fixed value (`detection/integratorTimeConstFixed`) | µs, raw × 5, 40 to 600, default 160 | Type 1 |
| Base (`detection/integratorTimeConstBase`) | µs, raw × 5, 40 to 600, default 160 at 1000 and 6000 rpm; X RPM | Type 2; sampled once per engine cycle [help: knock#detection/integratorTimeConstBase] |
| Threshold (`detection/threshold`) | %, raw × 100 / 1024, 0 to 100, default raw 410 = 40.0%; 12 × 8, X ignition load, Y RPM | signal above it counts as knock [help: knock#detection/threshold] |

Scalings and ranges [def: knock/detection]. All values are per the definition; the client shows the
converted numbers.

- Frequency options, index = kHz [enum: eKnockFrequencyType]: 0 1.22, 1 1.26, 2 1.31, 3 1.35, 4 1.40,
  5 1.45, 6 1.51, 7 1.57, 8 1.63, 9 1.71, 10 1.78, 11 1.87, 12 1.96, 13 2.07, 14 2.18, 15 2.31, 16 2.46,
  17 2.54, 18 2.62, 19 2.71, 20 2.81, 21 2.92, 22 3.03, 23 3.15, 24 3.28, 25 3.43, 26 3.59, 27 3.76,
  28 3.95, 29 4.16, 30 4.39, 31 4.66, 32 4.95, 33 5.12, 34 5.29, 35 5.48, 36 5.68, 37 5.90, 38 6.12,
  39 6.37, 40 6.64, 41 6.94, 42 7.27, 43 7.63, 44 8.02, 45 8.46, 46 8.95, 47 9.50, 48 10.12, 49 10.46,
  50 10.83, 51 11.22, 52 11.65, 53 12.10, 54 12.60, 55 13.14, 56 13.72, 57 14.36, 58 15.07, 59 15.84,
  60 16.71, 61 17.67, 62 18.76, 63 19.98.
- Gain options, index = gain [enum: eKnockGainType]: 0 2.00, 1 1.88, 2 1.77, 3 1.68, 4 1.60, 5 1.52,
  6 1.45, 7 1.39, 8 1.33, 9 1.28, 10 1.23, 11 1.18, 12 1.14, 13 1.06, 14 1.00, 15 0.94, 16 0.89,
  17 0.85, 18 0.81, 19 0.77, 20 0.74, 21 0.71, 22 0.68, 23 0.65, 24 0.63, 25 0.61, 26 0.59, 27 0.57,
  28 0.55, 29 0.50, 30 0.47, 31 0.44, 32 0.42, 33 0.40, 34 0.38, 35 0.36, 36 0.35, 37 0.33, 38 0.32,
  39 0.308, 40 0.296, 41 0.286, 42 0.276, 43 0.267, 44 0.258, 45 0.250, 46 0.236, 47 0.220, 48 0.210,
  49 0.200, 50 0.190, 51 0.182, 52 0.174, 53 0.167, 54 0.160, 55 0.154, 56 0.148, 57 0.143, 58 0.138,
  59 0.133, 60 0.129, 61 0.125, 62 0.118, 63 0.111.
- The stored value is the index. A script must map it through the paramlist; raw 40 is 6.64 kHz, not 40.
- Integrator time constant: the chip accepts 40 to 600 µs in fixed steps and picks the nearest step.
  Channels: Requested value (`knockIntegratorTimeRequested`, µs), Set in chip value
  (`knockIntegratorTimeSetInChip`, µs), Error (`knockIntegratorCorrection`, %, requested / set)
  [help: knock#detection/Integratortimeconstant, knock#detection/knockIntegratorCorrection].
  Shorter constants react faster and raise Signal, also on noise; longer ones resist noise but can miss
  light knock [help: knock#detection/Integratortimeconstant].
- Window-factor example from the help: 6000 rpm, 36° window, 50%: 36/360 × 10 ms × 0.5 = 500 µs. The
  result is clamped to 40 to 600 µs [help: knock#detection/integrationFactor]. Window time scales with
  1/RPM, so with Type 0 the constant falls as RPM rises.
- Name mismatch: the definition calls `integrationFactor` "Knock window factor", the help "Integration
  factor" [def: knock/detection/integrationFactor].
- The Threshold axes, like all table axes, are stored per table in the project; one base map swaps them
  (section 6).

## 4. Channels, states and flags

| Channel (id) | Unit, scaling | Meaning |
| --- | --- | --- |
| Detected (`knock/detectedCylinders`) | bitfield `eAllCylinders`, bit 0 = cylinder 1 | knock flag per cylinder |
| Level Max, Cylinder n (`knock/levelMax`, `knock/levelCylinder$`) | %, raw × 100 / 1024, unsigned (u16) | Signal − Threshold; negative values cannot be shown (presumably 0) |
| Signal Max, Cylinder n (`knock/detection/signalMax`, `signalCylinder$`) | %, same | processed sensor value per cylinder |
| Action Active (`knock/action/active`) | bool | action strategy running |
| Retard Max, Cylinder n (`knock/action/retardMax`, `retardCylinder$`) | °RTD, divider 10 | retard per cylinder; positive = retard |
| Fuel Correction (`knock/action/fuelCorrection`) | %, divider 10 | enrichment, all cylinders |
| Boost target Correction (`knock/action/boostCorrection`) | %, divider 10, ≤ 0 | boost target change |
| Integrator channels | see section 3 | |

[def: knock] [help: knock]

Other places knock shows up:

- `ignition/corrections/source` bit 3 "Knock detection" [enum: eIgnitionCorrectionSource]. The knock
  retard is applied per cylinder after `ignition/angle`, so it appears in `ignition/angle/cylinder$`
  and not in `ignition/angle` [help: ignition#angle, ignition#angle/cylinderS].
- Fuel correction source bit 8 "Knock detection" (`eFuelCorrectionSource`); boost target correction
  source bit 5 "Knock detection" (`eBoostTargetCorrectionsSource`) [enum: eFuelCorrectionSource,
  eBoostTargetCorrectionsSource].
- Check light: `engine/checkLightKnock` ("Knocking", default on); `engine/checkLightSource` value
  5 "Knocking" [def: engine/checkLightKnock] [enum: eCheckLightSource]. It lights when the knock system
  takes action; the help links the word "action" to the Action settings [help: engine#checkLightKnock]. Whether
  detection alone, with Action Enable off, lights it is not documented.
- Log header counter `ecu.errorFlags` bit 7 "knocking" [logdef: header/counters/ecu.errorFlags].
- EMU Black-compatible CAN stream: Error Flag bit 7 KNOCKING "Knock Detected" [pdf: manual p12].
- Scope: `knk#` rows show each cylinder's knock window [pdf: guide p40].

No knock learning or adaptive table exists in the 261.5 knock scope [def: knock].

## 5. Action: retard, enrichment, boost cut

Enable (`knock/action/enable`, default 0) turns on the response; its groups are hidden until then
[def: knock/action] [help: knock#action/enable].

Activation [def: knock/action] [help: knock#action]:

| Setting (id) | Range, default | Meaning |
| --- | --- | --- |
| Min RPM (`minRPM`) | 600 to 22000, default 2000 | action only above |
| Max RPM (`maxRPM`) | 1600 to 22000, default 6000 | action only below |
| Min accelerator position (`minAPS`) | %, divider 10, 0 to 100, default 30.0 | action only above |
| Ignition cut delay (`ignCutDelay`) | ms, 0 to 1000, default 0 | action paused after a cylinder cut until `engine/cylinderCutTimeFromLastCut` exceeds it; the vendor notes it should be named Cylinder Cut Delay [help: knock#action/ignCutDelay] |
| Custom channel (`customChannel`) | channel | custom activation condition (232.0) [pdf: changelog p7] |

Ignition, per cylinder [help: knock#action/ignTrimRate, knock#action/ignTrimLimit, knock#action/ignTrimRestoreRate]:

| Setting (id) | Unit, scaling, range, default | Meaning |
| --- | --- | --- |
| Trim rate (`ignTrimRate`) | °RTD/%, divider 10, 0 to 25.0, default 1.0 | retard per % of knock level |
| Trim limit (`ignTrimLimit`) | °RTD, divider 10, 0 to 25.0, default 10.0 | most retard |
| Trim restore rate (`ignTrimRestoreRate`) | °/rev, divider 20, 0 to 12.75, default 1.00 | return speed when knock stops or falls |

Fuel, all cylinders [help: knock#action/Groupfuel]:

| Setting (id) | Unit, scaling, range, default | Meaning |
| --- | --- | --- |
| Correction rate (`fuelCorrRate`) | %/%, divider 10, 0 to 100.0, default 1.0 | enrichment per % of knock level |
| Correction limit (`fuelCorrLimit`) | %, divider 10, 0 to 50.0, default 10.0 | most enrichment |
| Correction restore rate (`fuelCorrRestoreRate`) | %/rev, divider 10, 0 to 250.0, default 5.0 | decay |

Boost target [help: knock#action/Groupboost]:

| Setting (id) | Unit, scaling, range, default | Meaning |
| --- | --- | --- |
| Correction rate (`boostCorrRate`) | %/%, divider 10, -100.0 to 0, default -2.0 | boost target change per % of knock level |
| Correction limit (`boostCorrLimit`) | %, divider 10, -100.0 to 0, default -30.0 | largest reduction |
| Correction restore rate (`boostCorrRestoreRate`) | %/rev, divider 10, 0 to 500.0, default 5.0 | decay |

- The rate units say the response is proportional to Level (% over Threshold). Whether the correction equals Rate × Level
  (and falls back as Level drops) or Rate × Level is added again on every knock event up to the limit is not
  documented [help: knock#action/fuelCorrRate]; a log of `levelCylinder$`
  against `retardCylinder$` settles it.
- Defaults are not off: the Fuel and Boost target groups have no enable of their own (Action Enable shows
  all groups) and default to fuel 1.0 %/% up to 10% and boost -2.0 %/% down to -30% [def: knock/action].
  [assumed] Rate 0 (or limit 0) disables a response; the B48 and B58 maps do it that way [maps].
- Restore rates are per crank revolution, so recovery time in seconds shrinks as RPM rises.

## 6. Base maps as observations

Not recommendations. Values converted from raw [maps]:

| Map (cyl) | Freq kHz | Sensor gain | Window start / length | Integrator | Threshold % | Action |
| --- | --- | --- | --- | --- | --- | --- |
| B48B20A (4) | 6.64 | 0.33 | 5.0 / 30.0 | Table 240 to 300 µs | 35.0 to 55.0, X efficiency load | 1000 to 7000 rpm, APS 30%, 0.5 °/%, limit 8.0°, restore 0.10 °/rev, no fuel, no boost |
| B58TU (6) | 11.65 | 0.47 | 10.0 / 50.0 | Window factor 100% | 27.1 to 72.5 | 1800 to 8000 rpm, APS 20%, cut delay 50 ms, 0.5 °/%, limit 5.0°, restore 2.0; fuel 0.2 %/% to 5.0% |
| S54B32 (6) | 6.64 | 0.36 | 10.0 / 50.0 | Window factor 170.8% | 14.1 to 70.0; axes swapped (X RPM, Y load) | 2000 to 7500 rpm, 0.5 °/%, limit 5.0°, restore 5.0 |
| S65B40 (8) | 6.12 | 2.00 | 10.0 / 50.0 | Window factor 122.0% | 39.1 flat | Action off |
| LT1 (8) | 10.83 | 0.40 | 10.0 / 40.0 | Table 220 / 400 / 450 µs at 1000 / 6000 / 6500 rpm | 25.0 to 60.0 | 1000 to 7000 rpm, 0.5 °/%, limit 8.0°, restore 0.05; fuel 1.0 %/% to 10%; boost -2.0 %/% to -30% |
| LT4 (8) | 10.83 | 0.40 | 10.0 / 40.0 | as LT1 | 35.0 to 63.0 | as LT1; fuel limit 5.0%, restore 0.5; boost 0 |
| N14 (4) | 7.27 | S1 0.250, S2 1.00 | 5.0 / 20.0 | Window factor 100% | 24.0 to 67.0 | 1200 to 7000 rpm, APS 40%, cut delay 100 ms, 0.8 °/%, limit 10.0°, restore 1.0; fuel 0.5 %/% to 10% |

- Thresholds rise with RPM in every map except S65 (flat 39.1%); most are flat across load; B58 also
  rises with load [maps].
- Assignment: BMW 4-cylinder 1,1,2,2; BMW 6-cylinder 1,1,1,2,2,2; S65 1,1,1,1,2,2,2,2; LT1/LT4 1,2,1,2,...
  (odd cylinders on sensor 1); N14 all on sensor 1 [maps].
- Cylinder gain: B58 94, 80, 100, 100, 80, 90%; LT4 110, 110, 100, 100, 90, 90, 80, 80%; N14 90% all;
  other maps store an empty array (default 100% presumably applies) [maps].
- The N14 map sets a gain for sensor 2 although no cylinder uses it [maps: Mini R56 N14].

## 7. Calibration

The vendor documents no step-by-step knock calibration. Documented guidance: frequency from bore size,
calculated or measured [help: knock#detection/frequency]; more cylinder gain far from the sensor
[help: knock#detection/Gain]; integrator trade-off [help: knock#detection/Integratortimeconstant];
Threshold as the knock boundary [help: knock#detection/threshold]. A method built from those channels,
[assumed] as a whole:

1. Check `ecu/knockChipState` = 0 "OK" and the Assignment for every cylinder.
2. Confirm the window on the Scope (`knk#`) sits after TDC where combustion happens, and that
   Start + Duration stays clear of other cylinders' valve and injector events for that engine.
3. Action off. Log `knock/detection/signalCylinder$` at 50 Hz or more over the RPM and load range,
   knock-free. Adjust Sensor gain so no cylinder is near 100% (saturation) at high RPM and quiet cylinders
   still move at low RPM.
4. Even out cylinders with Gain / Cylinder (80 to 120%) so knock-free Signal is similar across cylinders.
5. Set Threshold per cell above the knock-free Signal with margin; Level should stay at 0 when clean
   (the channel is unsigned, so the margin is read from Signal against Threshold, not from Level).
6. Confirm detection with a controlled event (small timing step in one cell) and watch Level and Detected.
7. Turn Action on; set Trim rate, Limit and Restore rate; decide whether fuel and boost responses stay.

Logging channels and rates: [logging.md](logging.md).

## 8. Changes by firmware version

| Version | Change | Source |
| --- | --- | --- |
| 115.0 | integrator time constant: Fixed and Table modes added | [pdf: changelog p26] |
| 232.0 | Engine RPM min and Engine runtime min for detection; custom activation channel for Action | [pdf: changelog p7] |

## Flaws to look for

- `knock/enable` 1 with `sensorInputs` all 0 "None", or a cylinder left at 0 on a multi-cylinder engine.
- Frequency or gain written as kHz or gain number instead of the paramlist index (for example 7 meant as
  7 kHz is really 1.57 kHz).
- Sensor 2 assigned to cylinders but nothing wired to B17, or a gain set for an unused sensor.
- `signalCylinder$` near 100% in a log: saturated, gain too high; or flat near 0: gain too low.
- Threshold flat across RPM while Signal rises with RPM: false knock at high RPM or missed knock at low.
- Threshold axes not the ones assumed (one base map has RPM on X).
- `levelCylinder$` positive in a cylinder with no retard because the action window (Min/Max RPM, Min
  accelerator position, Ignition cut delay, Custom channel) excludes that state.
- Action enabled with default fuel and boost rates nobody meant to use (section 5).
- Trim restore rate very small (0.05 °/rev) with Trim limit high: retard stays for hundreds of revolutions.
- Window Start + Duration long enough to reach the next cylinder's event on high cylinder counts.
- Integrator "Error" channel far from 100%: the requested constant is outside or between chip steps.
- `ecu/knockChipState` negative.

# EMU Black: flat shift, gear shift (cut and blip), rev matching, paddle shift
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Reading the tables
- Flat shift
- Gear shifts (sequential gear cut and blip)
- Help groups "Gearbox" and "Gearbox shifts" (stubs)
- Rev matching
- Cut sources in the log
- V2 and Classic differences
- Flaws to look for

DSG transmissions and active differential control are in [gearbox-dsg.md](gearbox-dsg.md). Gear detection, gear ratios, gear
lever, gear position sensor, paddle switches, clutch and brake switches: [inputs-switches.md](inputs-switches.md). Output
(aux, injector, H-bridge) pins and PWM setup: [outputs.md](outputs.md). Launch control and ALS:
[motorsport-als-launch.md](motorsport-als-launch.md); pit limiter, trans-brake: [motorsport.md](motorsport.md).

## Reading the tables

- Project files hold raw values. Displayed = raw / divider; the definition's min, max and default are raw numbers
  [def: flatShiftTPSLimit]. Tables below show displayed values.
- A negative divider multiplies: displayed = raw x |divider|. `engineTorqueNm` (divider -5, raw max 248) gives 1240 Nm, the
  DQ500 limit the DSG help names [def: engineTorqueNm; help: DSGGearbox#DSGGearbox]. The timeout and recovery tables of this
  file use -2: the base map's raw C8 (200) in every `upshiftTimeout` cell is 400 ms, as is the definition default
  [maps: AUDIA3_R32_BUB_FW_3_057_V1; def: upshiftTimeout].
- Table `data` runs along X (width) first, then Y (rows) [maps: AUDIA3_R32_BUB_FW_3_057_V1; def: dsgBlipLevel].
- Axis bins and table defaults in the definition are hex words [def: gearBins].
- Menu names keep vendor spelling ("Igntion corr.", "Ouptut to"); the help also writes "DWB" for DBW.

## Flat shift

Menu: Sport / Flat shift [menu: Sport/Flat shift]. Keeps RPM at a set limit while the pedal is flat and the clutch is
pressed. The clutch switch (or a user function) is the activation input [help: Sport#Flatshift].

| Parameter | Symbol | Unit | Range | Default |
| --- | --- | --- | --- | --- |
| Activation input | `flatShiftInput` | list | switches without functions (56 entries; 0=None, switches, user switches, MUX, CAN switches, 253=Rx switch) | 0 |
| PPS limit | `flatShiftTPSLimit` | % | 0..100 (divider 2) | 45 |
| Vss limit | `flatShiftVssLimit` | km/h | 0..500 | 0 |
| Deactivation delay | `flatShiftDeactivationDelay` | s | 0..1 (divider 250) | 0 |
| RPM limit | `flatShiftCutOffRPM` | rpm | 1100..20000 | 5500 |
| Control range | `flatShiftControlRange` | rpm | 1..1000 | 300 |
| Cut type | `flatShiftCutType` | list | 0=Spark; 1=Fuel | 0 |
| Cut percent | `flatShiftCutPercent` | % | 0..100 | 90 |
| Ign. retard | `flatShiftIgnRetard` | deg | 0..50 (divider 2) | 0 |
| Fuel correction | `flatShiftFuelCorrection` | % | -50..120 | 0 |
| Override throttle | `flatShiftOverrideThrottle` | bool | 0/1 | 0 |
| Throttle position | `FlatShiftThrottlePos` | % | 10..100 | 50 |

[def: flatShiftInput, flatShiftTPSLimit, flatShiftVssLimit, flatShiftDeactivationDelay, flatShiftCutOffRPM,
flatShiftControlRange, flatShiftCutType, flatShiftCutPercent, flatShiftIgnRetard, flatShiftFuelCorrection,
flatShiftOverrideThrottle, FlatShiftThrottlePos; enum: fsLimiterCutType, switchesWithoutFunctions]

- Meaning: PPS limit is the pedal position above which the strategy arms (the help suggests values near 90 % in practice; the
  definition default displays as 45 %). RPM limit is the cap while active. Control range is the band below the limit in which
  the cut percentage is interpolated up to Cut percent. Throttle position applies only when Override throttle = 1 (electronic
  throttle) and reduces airflow to help hold revs. Deactivation delay keeps the strategy on after the activation input
  drops [help: Sport#Flatshift].
- The order in which ignition retard, fuel correction, cut and throttle override act is not
  documented.
- Log channels: `flatShiftActive` "Flat Shift Active" (0/1), `flatShiftCutSpark` "Flat shift cut %" (cut currently applied,
  spark or fuel according to Cut type), `fuelCorrFS` "F.Flat shift correction" (a yes/no flag in group "Fuel active corr.",
  not a % value) [logdef: flatShiftActive, flatShiftCutSpark, fuelCorrFS]. The help's Flat shift log list adds RPM,
  "Fuel cut percent" `fcProbability` and "Spark cut percent" `sparkCutPercent` (both summed over all active strategies)
  [help: MiscElements#log_Flatshift; logdef: fcProbability, sparkCutPercent].
- The base map ships it unassigned: `flatShiftInput` 0 and `flatShiftTPSLimit` raw 0, `flatShiftCutOffRPM` 5500
  [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- With Override throttle the DBW target source reads "Flat shift" (value 10) [enum: dbwTargetSource].

## Gear shifts (sequential gear cut and blip)

Menu: Sport / Gear shifts [menu: Sport/Gear shifts]. One strategy with two halves: upshift torque reduction ("gear cut") and
downshift throttle blip. It also runs the cut and blip for the Paddle shift strategy ([gearbox-paddle.md](gearbox-paddle.md)) [help: Sport#Gearshifts].

### Inputs and control type

- Shift request source: the gear lever setup (type Load cell, Switches or Gearbox sensor) sets log channel
  `gearLeverLoadCellState` "Gear lever action" to No action / Up shift request / Down shift request / Error / Unassigned;
  an external controller or the internal paddle strategy can request instead. Lever, gear position sensor and Gear-in
  settings: [inputs-switches.md](inputs-switches.md) [help: Sport#Gearshifts; enum: gearLeverState; menu: Sensors and inputs/VSS and Gearbox/Gear lever].
- `gearBoxShiftControl` "Control type": 0=Open loop; 1=Gear sensor closed loop; 2=External controller [enum: shiftType].
  - Open loop: cut or blip lasts the time in the Timeout table of the gear [help: Sport#Gearshifts].
  - Closed loop: the phase ends when the target gear is physically engaged, read from the gear position sensor voltage; it
    also ends at the Timeout, or when the voltage shows an undefined gear or a fault. Needs the Min and Max voltage of each
    gear calibrated (tables "Gear-in lower voltage", "Gear-in upper voltage" [def: gearSensorCalLower, gearSensorCalUpper]).
    The help calls it the fastest and preferred mode. Connect the gear sensor to analog input 4 (logged at 250 Hz; all
    analog inputs are sampled at 500 Hz or more) [help: Sport#Gearshifts].
  - External controller: two switches ("Ext. controller up shift", "Ext. controller down shift") hold the phase for as long
    as they are active, capped at Timeout; at the cap the strategy aborts and enters recovery [help: Sport#Gearshifts].
- Barrel position: only the gear position sensor above is documented as closed-loop feedback; no separate "barrel position"
  input is documented.

### Parameters (Sport / Gear shifts / Parameters)

| Parameter | Symbol | Unit | Range | Default |
| --- | --- | --- | --- | --- |
| Enable | `gearBoxEnable` | bool | 0/1 | 0 |
| Control type | `gearBoxShiftControl` | list | see above | 0 |
| Min RPM | `gearBoxShiftMinRPM` | RPM | 200..3000 | 1000 |
| Min VSS | `gearBoxShiftMinVSS` | km/h | 0..250 | 5 |
| Min TPS to cut | `gearShiftMinTPSToCut` | % | 5..100 | 5 |
| Max TPS to blip | `gearShiftMaxTPSToCut` | % | 0..100 | 10 |
| Reject if clutch pressed | `gearBoxRejectIfClutchPressed` | bool | 0/1 | 0 |
| Reject if gear unknown | `gearBoxRejectIfGearUnknown` | bool | 0/1 | 0 |
| Arming time | `gearShiftArmingTime` | ms | 50..1000 | 300 |
| Ext. controller up shift / down shift | `gearShiftExternalControllerUp` / `Down` | list | switches (95 entries) | 0 |
| Use TPS for torque red. tbl. | `gearCutUseTPS` | bool | 0/1 | 0 |

[def: gearBoxEnable, gearBoxShiftControl, gearBoxShiftMinRPM, gearBoxShiftMinVSS, gearShiftMinTPSToCut, gearShiftMaxTPSToCut,
gearBoxRejectIfClutchPressed, gearBoxRejectIfGearUnknown, gearShiftArmingTime, gearShiftExternalControllerUp,
gearShiftExternalControllerDown, gearCutUseTPS; menu: Sport/Gear shifts/Parameters]

- Arming time is the minimum time between two activations. Min TPS to cut: an upshift attempted with the throttle below it
  is rejected ("Rejected - upshift tps too low"); Max TPS to blip: a downshift with the throttle above it is rejected
  ("Rejected - downshift tps too high"). The help says throttle position, not pedal [help: Sport#Gearshifts/Parameters].
- Reject if gear unknown rejects while log channel `gearUnknown` "Gear unknown" is 1
  [help: Sport#Gearshifts/Parameters; logdef: gearUnknown].
- What `gearCutUseTPS` does is not in the help. The torque table's Y axis is defined with logdep MAP
  [def: upshiftTorqRedMAPBins], so the option presumably swaps it to TPS (as `psPreloadYAxis` does for paddle preload).
  [assumed]
- All items are grayed while Enable = 0; the Ext. controller switches are also grayed unless Control type = External controller
  [menu: Sport/Gear shifts/Parameters].

### Torque reduction (Sport / Gear shifts / Torque reduction)

Upshift chain: table "Up shift - cut / Torque reduction" gives a torque reduction request in % (0..100) from gear (X) and MAP
(Y); that request is the X axis (10 bins) of three tables that turn it into actions [help: Sport#Gearshifts/Torquereduction].

| Table | Symbol | Unit | Size | Range | Default |
| --- | --- | --- | --- | --- | --- |
| Cut | `gearShiftTqRedCut` | % | 10x1 | 0..100 | 0 |
| Igntion corr. | `gearShiftTqRedIgnCorr` | deg | 10x1 | -40..20 (divider 2) | 0 |
| DBW target corr. | `gearShiftTqRedDBWCorr` | none given | 10x1 | -100..0 | 0 |

[def: gearShiftTqRedCut, gearShiftTqRedIgnCorr, gearShiftTqRedDBWCorr, binTCTrqRed]

- X axis `binTCTrqRed` "Torq red. req." [%], default bins 0 11 22 33 44 56 67 78 89 100 (hex 0 B 16 21 2C 38 43 4E 59 64)
  [def: binTCTrqRed].
- Parameter `gearShiftTorqueCutType` "Cut type" (0=Spark cut; 1=Fuel cut) selects what the Cut table cuts
  [enum: alsCutType; help: Sport#Gearshifts/Torquereduction/Parameters].
- Sign of "Igntion corr." (negative = retard?) and the unit of the DBW correction are not documented; the DBW table range is
  -100..0, so it only closes the throttle. Test: log the ignition angle and DBW target source during a shift.

### Upshift tables (Sport / Gear shifts / Up shift - cut)

| Table | Symbol | Unit | Size (X x Y) | Range | Default |
| --- | --- | --- | --- | --- | --- |
| Timeout | `upshiftTimeout` | ms | 8x1 (gear) | 40..500 | 400 |
| Torque reduction | `upshiftTorqueReduction` | % | 8x4 (gear x MAP) | 0..100 | 0 |
| Torque recovery time | `upshiftRecoveryTime` | ms | 8x1 (gear) | 0..500 | 200 |

[def: upshiftTimeout, upshiftTorqueReduction, upshiftRecoveryTime, gearBins, upshiftTorqRedMAPBins]

- Column = the gear you leave: a 2 to 3 shift reads column 2, 3 to 4 reads column 3
  [help: Sport#Gearshifts/Upshift_cut/Timeout].
- Y bins `upshiftTorqRedMAPBins` default hex 14 47 7B AE = 20, 71, 123, 174 kPa; the definition labels the unit "RPM"
  (vendor error; logdep MAP) [def: upshiftTorqRedMAPBins].
- Timeout = maximum length of the cut phase; Torque recovery time = time over which torque is restored afterwards. Both
  tables use divider -2 (raw x 2 ms) [help: Sport#Gearshifts/Upshift_cut/Torquerecoverytime; def: upshiftRecoveryTime].

### Downshift (Sport / Gear shifts / Down shift - blip)

| Item | Symbol | Unit | Range | Default |
| --- | --- | --- | --- | --- |
| Control type | `gearBoxShiftBlipControlType` | list | 0=DBW; 1=Throttle kicker | 0 |
| Throttle kicker output | `gearBoxShiftThrottleKickerOutput` | list | auxOutputsIgnitionCanDash (24 entries, 0=None, 99=CAN-Bus) | 0 |
| Blip level (table 8x3: gear x RPM) | `downshiftBlipLevel` | % | 0..100 | 60 |
| Timeout (table 8x1) | `downshiftTimeout` | ms | 40..510 | 400 |
| Post shift cut: Cut type | `downshiftPostshiftCutType` | list | 0=Spark cut; 1=Fuel cut | 0 |
| Cut | `downshiftPostshiftCutPercent` | % | 0..100 | 0 |
| Cut time | `downshiftPostshiftRecoveryCutTime` | ms | 0..250 | 0 |
| Cut recovery time | `downshiftPostshiftRecoveryTime` | ms | 0..1000 | 0 |
| Cut min RPM | `downshiftPostshiftCutMinRPM` | RPM | 500..15000 | 1000 |
| Cut max PPS | `downshiftPostshiftMaxAccPedalPos` | % | 0..100 (divider 2) | 5 |

[def: gearBoxShiftBlipControlType, gearBoxShiftThrottleKickerOutput, downshiftBlipLevel, downshiftBlipRPMBin, downshiftTimeout,
downshiftPostshiftCutType, downshiftPostshiftCutPercent, downshiftPostshiftRecoveryCutTime, downshiftPostshiftRecoveryTime,
downshiftPostshiftCutMinRPM, downshiftPostshiftMaxAccPedalPos; menu: Sport/Gear shifts/Down shift - blip]

- Blip level is added to the current DBW target (DBW control type) by gear; Y bins `downshiftBlipRPMBin` default hex
  3E8 BB8 1388 = 1000, 3000, 5000 rpm. Not usable with a throttle kicker (an external device that opens the mechanical
  throttle when powered) [help: Sport#Gearshifts/Downshift_blip/Bliplevel, Sport#Gearshifts/Downshift_blip/Parameters;
  def: downshiftBlipRPMBin].
- `downshiftPostshiftMaxAccPedalPos` is defined twice in 3_061; the memory map copy is used: divider 2, raw 0..200, default
  raw 10 = 5 %. The second copy in `<configuration>` (divider 1, max 100) is ignored [def: downshiftPostshiftMaxAccPedalPos].
  The base map holds raw 10 = 5 % [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Timeout column = the gear you leave: 3 to 2 reads column 3 [help: Sport#Gearshifts/Downshift_blip/Timeout].
- Post shift cut: after the blip the controller enters a cut phase to remove the push felt when the target gear engages;
  Cut min RPM stops or prevents it below that speed, Cut max PPS above that pedal position
  [help: Sport#Gearshifts/Downshift_blip/Postshiftcut]. With defaults (Cut 0 %, Cut time 0) it does nothing. Mind the
  symbol names: "Cut time" (cut duration) is `downshiftPostshiftRecoveryCutTime`, "Cut recovery time" is
  `downshiftPostshiftRecoveryTime` [menu: Sport/Gear shifts/Down shift - blip/Post shift cut].

### Order of events

1. A request arrives (lever action, external switch or paddle strategy) while the state is "Not active".
2. Gates are checked: Min RPM, Min VSS, clutch (if Reject if clutch pressed), gear known (if Reject if gear unknown), gear
   neutral/reverse, sensor errors, Min TPS to cut (up) or Max TPS to blip (down); a failure sets a "Rejected - ..." state
   and nothing is done. Which setting gives "Rejected - downshift high RPM" is not documented for Gear shifts.
3. Upshift: state "Upshift - shift". Torque reduction request from the gear/MAP table drives cut, ignition correction and
   DBW correction until the gear is engaged (closed loop), the switch drops (external) or Timeout elapses (all modes; open
   loop always runs the full Timeout).
4. "Upshift - recovery": torque returns over the recovery time of that gear.
5. Downshift: "Downshift - shift" (blip by DBW or kicker, same end conditions with the downshift Timeout), then
   "Downshift - recovery"; the post-shift cut phase follows the blip (which state value covers it is not documented).
6. "Rearm" until Arming time has passed, then "Not active".
[help: Sport#Gearshifts, Sport#Gearshifts/Upshift_cut, Sport#Gearshifts/Downshift_blip; enum: gearShiftState]

### Log channels

- `gearShiftState` "Gear shift state" (ubyte): 0=Disabled; 1=Not active; 2=Rejected - clutch engaged; 3=Rejected - gearbox
  sensor error; 4=Rejected - leaver sensor error; 5=Rejected - low RPM; 6=Rejected - downshift high RPM; 7=Rejected - gear
  unknown; 8=Rejected - gear neutral; 9=Rejected - gear reverse; 10=Rejected - VSS too low; 11=Rejected - upshift tps too low;
  12=Rejected - downshift tps too high; 13=Upshift - shift; 14=Upshift - recovery; 15=Downshift - shift; 16=Downshift -
  recovery; 17=Rearm [enum: gearShiftState]. The help writes state 5 as "Rejected - upshift low RPM", and its channel
  "Gear shift state torque reduction" is `gearShiftTorqueReduction` "Gear shift torque reduction" [%]
  [logdef: gearShiftState, gearShiftTorqueReduction; help: Sport#Gearshifts].
- `gearLeverLoadCellState` "Gear lever action", `gearLeverSwitchShiftUp` / `Down`, `gearLeverLoadCell` (V, divider 51),
  `gearLeverLoadCellStatus`, `gearBoxPosSensorStatus`, `gear`, `gearUnknown`
  [logdef: gearLeverLoadCellState, gearLeverLoadCell, gearBoxPosSensorStatus, gearUnknown].
- Status bar flag "Gear cut (GC)" reads "Gear cut strategy active"; which strategies set it is not documented
  [pdf: guide3 p18]. The help warns that some log channels are 25 Hz, so phases under 40 ms are hard to resolve
  [help: Sport#Paddleshift]. "Gear shift" appears in `injCutSrc` and `sparkCutSrc` as option 9 (bit-field: mask 256) and
  in `dbwTargetSource` as value 15 (plain list) [enum: injCutSrc, sparkCutSrc, dbwTargetSource].

## Help groups "Gearbox" and "Gearbox shifts" (stubs)

- "Gearbox" (4 items) and "Gearbox shifts" (28 items) hold only placeholder text; every item has edited="0". Several list
  the launch control parameter `lcActivationInput` "Activation input" by copy-paste [help: Sport#Gearbox, Sport#Gearboxshifts].
- "Gearbox shifts" names tables that have no counterpart in the 3_061 menu ("Upshift timeout", "Downshift post-shift torq.
  reduction", "Post down shift torq. reduction", "Post shift torque reduction", "Post shift torque recovery time", a
  "Torque recovery time" on a Torq red. req. axis), and some of its axis notes contradict the definition. Nothing in these
  stubs is a fact about 3_061: use "Gear shifts" and the definition [help: Sport#Gearboxshifts; menu: Sport/Gear shifts].
- Three items of "Gear shifts" are stubs too: "DWB target corr." (an edited "DBW target corr." item exists beside it),
  "Post shift torque reduction", "Post shift torque recovery time"; the last two name tables absent from the 3_061 menu.
  The 16 edited items are the source above [help: Sport#Gearshifts].

## Rev matching

Menu: Sport / Rev matching [menu: Sport/Rev matching]. Raises RPM on downshifts of an H-pattern manual gearbox through the
electronic throttle (DBW required). Clutch and brake pedal switches must be wired. It arms when the brake is pressed during a
downshift (PPS below 2.5 %), and acts after the clutch is released. For several gears press the clutch again after each
shift [help: Sport#Revmatching].

| Parameter | Symbol | Unit | Range | Default |
| --- | --- | --- | --- | --- |
| Enable input | `revMatchEnableInput` | list | switches (95; 255=Always active, 251=Brake pedal, 252=Clutch pedal) | 0 |
| Type | `revMatchType` | list | 0=Fixed RPM target; 1=Calculated RPM target; 2=Calculated RPM target forced | 0 |
| RPM target | `revMatchTargetRPM` | rpm | 1000..15000 | 1000 |
| Max matched RPM | `revMatchMaxRPM` | rpm | 1000..15000 | 5000 |
| Throttle blip ref level | `revMatchThrottleBlipRefLvl` | % | 5..50 | 12 |
| Max blip duration | `revMatchMaxBlipDuration` | s | 0.01..2.5 (divider 100) | 0.1 |
| Max ign retard | `revMatchMaxIgnRetard` | deg | 10..50 (divider 2) | 25 |
| Max gear | `revMatchMinGear` | gear | 2..8 | 3 |
| Min VSS | `revMatchMinVSS` | km/h | 10..200 | 20 |
| Delay to activate | `revMatchDelayToActivate` | s | 0.01..1 (divider 100) | 0.1 |
| Delay to deactivate | `revMatchDelayToDeactivate` | s | 0.01..1 | 0.1 |
| Fuel correction | `revMatchFuelCorrection` | % | -50..120 | 0 |

[def: revMatchEnableInput, revMatchType, revMatchTargetRPM, revMatchMaxRPM, revMatchThrottleBlipRefLvl, revMatchMaxBlipDuration,
revMatchMaxIgnRetard, revMatchMinGear, revMatchMinVSS, revMatchDelayToActivate, revMatchDelayToDeactivate, revMatchFuelCorrection;
enum: revMatchType]

- Fixed target: same RPM for every gear. Calculated: target = expected RPM in the gear after the shift from the Gear to
  Speed ratios of the VSS setup (recommended). Calculated forced: activates as soon as the Enable input is 1, ignoring clutch
  and brake switches (e.g. for an external gearbox controller) [help: Sport#Revmatching].
- Throttle blip ref level is the throttle position the strategy modifies to reach the target; it must be able to reach Max
  matched RPM with the engine unloaded. Max blip duration limits how long the strategy controls the throttle; Max ign retard
  is the retard it may use for fine RPM control; the Delays compensate for the clutch switch position [help: Sport#Revmatching].
- The parameter is labelled "Max gear" but the symbol is `revMatchMinGear` and the help says "the gear below which" the
  strategy is not active; which reading is right is not documented. Test: downshift into gear 2 and into 3 and watch
  `revMatchEnable`.
- Log: `revMatchEnable` "Rev. match active", `revMatchArmed` "Rev. match armed", `revMatchGear` "Rev. match gear target",
  `revMatchTargetRPM` "Rev. match RPM target" (ubyte, divider -100: read as raw x 100 rpm [assumed], supported only by its
  gauge range 1000..15000), plus yes/no flags `fuelCorrRevMatch`
  "F.Rev matching" and `ignRevMatching` "I.Rev Matching"; DBW target source value 11 "Rev matching"
  [logdef: revMatchEnable, revMatchArmed, revMatchGear, revMatchTargetRPM, fuelCorrRevMatch, ignRevMatching;
  enum: dbwTargetSource; help: MiscElements#log_Revmatching].
- Base map: `revMatchEnableInput` 0 (off) [maps: AUDIA3_R32_BUB_FW_3_057_V1].

Moved to [gearbox-paddle.md](gearbox-paddle.md): Paddle shift.

## Cut sources in the log

`sparkCutSrc` "Spark cut source" and `injCutSrc` "Fuel cut source 1" are bit-fields (option N = mask 2^(N-1)); several
sources can be set at once. Flat shift is option 5 (mask 16) and Gear shift option 9 (mask 256) in both; `sparkCutSrc` also
has DSG, option 12 (mask 2048); neither has Paddle shift [enum: sparkCutSrc, injCutSrc]. The traction control status
"Inactive - gear shift" (4, a plain list) shows TC held off during shifts [enum: tcStatus].

## V2 and Classic differences

- V2 has Flat shift, Gear Cut, Paddle shift, Rev matching, Shift light, Diff control in Sport and a separate "Automatic
  gearbox" item [menu2: Sport, Automatic gearbox]. Classic Sport has Flat shift and Gear Cut (plus Shift light, Launch
  control, ALS, Pit limiter, 2nd engine TR, Rolling antilag): no rev matching, no paddle shift, no diff control [menu1: Sport].
- Flat shift V2/Classic: parameters Activation input, Cut off RPM (default 5500), Cut Spark (bool, default 1), Spark cut
  percent (10..100, default 100), Cut Fuel (bool), Fuel enrichment 0..100 %, Ignition retard (divider 2), Vss to activate,
  TPS limit (divider 2, default 0), Gear cut time (ms, 0..1000): above 0 it gives a timed spark cut after activation and
  Cut Spark / Cut Fuel are ignored [def2: flatShiftCutOffRPM, flatShiftCutSpark, flatShiftCutSparkPercent,
  flatShiftCutFuel, fsFuelEnrichment, fsIgnitionRetard, flatShiftGearCutTime, flatShiftTPSLimit;
  def1: flatShiftTPSLimit, flatShiftGearCutTime; help2: sport_flatshift.html]. Classic `flatShiftCutOffRPM` max is 12000
  (V2 and V3: 20000) [def1: flatShiftCutOffRPM]. V3 replaced the Cut Spark/Cut Fuel booleans by a Cut type list and added
  Control range, Deactivation delay, Cut percent, Fuel correction, Override throttle; default PPS limit 0 in V2/Classic
  against displayed 45 % in V3 [def: flatShiftCutType, flatShiftControlRange; def2: flatShiftTPSLimit].
- Gear Cut V2 is a time-based spark-cut strategy, not the V3 closed-loop strategy: Enable bool, Signal source 0=Switch;
  1=Load cell; 2=Analog in. (ext. controller); 3=Paddle shift staretgy; 4=DSG gearbox; Activation level (0=Active low;
  1=Active high), Blip signal input, Gear force up/down (V, divider 51; defaults raw 50 = 0.98 V and 178 = 3.49 V), TPS Min
  20 %, RPM Min 3000, Min VSS, Max TPS for blip (0..50, default 20 %), Min RPM for blip 2000, Arm time (divider 2: default
  raw 600 = 300 ms), Cut delay (divider 2: default raw 10 = 5 ms), Ignition retard + time + restore rate. Tables by gear
  (`gearSensorBins`, 9 columns: -1, 0, 1..7): Blip duration (ms), Blip level (%), Level (cut %), Duration (divider 2:
  default raw 200 = 100 ms), Fuel correction (%, 100 = no change); MAP correction is by MAP (8 bins)
  [def2: gearCutEnable, gearCutSignalSrc, gearCutSignalActiveLevel, gearForceUp, gearForceDown, gearCutMaxTPSForBlip,
  gearCutArmTime, gearCutCutDelay, gearSensorBins, gearCutBlipDuration, gearCutBlipLevel, gearCutGearCutLevel,
  gearCutGerCutDuration, gearCutMAPMultiplier, gearCutFuleMultipler; menu2: Sport/Gear Cut]. No closed loop, no
  torque-reduction tables, no post-shift cut. The V2 help calls it a time-defined spark cut for a dogbox; it still
  describes a "Strategy" list instead of the Enable bool [help2: sport_gearparameters.html].
- Gear Cut Classic: `gearCutStrategy` 0=Disable; 1=Basic cut; 2=Advanced cut (tables "Gear cut level", "Gear cut time" by
  gear); Signal source 0=Switch; 1=Load cell; 2=External controller; 3=CAN BUS (`gearCutCANID` default 300, byte index
  0..7); Blip throttle % (default 50) and Blip time (ms, default 200) as plain parameters; Cut level (%), Cut time (divider
  2: default raw 100 = 50 ms), Fuel multiplier (%, 100 = no change) [def1: gearCutStrategy, gearCutSignalSrc, gearCutCANID,
  gearCutCANIDByteIdx, gearCutBlipPercent, gearCutBlipTime, gearCutLevel, gearCutTime, gearCutFuelMultiplier,
  gearCutGearCutLevel, gearCutGerCutDuration; help1: sport_gearcut.html].
- Rev matching V2 exists with the same parameter names; Type has only 0=Fixed RPM target / 1=Calculated RPM target (no
  "forced"); `revMatchFuelCorrection` is ubyte 50..200 default 100 (100 = no change) against V3 sbyte -50..120 default 0;
  `revMatchMaxIgnRetard` raw 50..200 (displayed 25..100 deg) against V3 10..50 deg [def2: revMatchType,
  revMatchFuelCorrection, revMatchMaxIgnRetard; enum2: revMatchType]. The V2 help has no page on it.
- Paddle shift V2: no preload/timeout tables or neutral/first/reverse groups. Parameters: Paddle up/down input, Paddle
  up/down solenoid out, solenoid delay (ms, default 200) and hold off (ms, default 200), Enable R and 1 gear sw input,
  Number of gears (excl. N and R) default 7, and Max RPM to shift N->R, 1->N, 2->1 ... 8->7 (default 6000)
  [def2: psSolenoidUpDelay, psSolenoidUpHoldOff, psNumGears, psShiftDownRPMLimitN, psShiftDownRPMLimit1,
  psRAnd1EnableSwitchInput; menu2: Sport/Paddle shift]. V2 has no paddle shift help page. V3 added XAP CAN output, 1-N-2
  layout and closed-loop integration; the migration guide describes the closed-loop Gear Cut + Blip and the paddle strategy
  built on it as new in V3 [pdf: migration p14].
- Logs: V2 and Classic have `gcActive` "Gear cut active", `flatShiftActive`, `flatShiftCutSpark` "Flat Shift Ign. Cut",
  `flatShiftCutFuel` "Flat Shift Fuel Cut"; no `gearShiftState`, no `paddleShiftStates` [logdef2: gcActive,
  flatShiftCutSpark, flatShiftCutFuel; logdef1: gcActive, flatShiftCutSpark, flatShiftCutFuel]. V3 has no `gcActive` and no
  `flatShiftCutFuel`; its flat shift cut is one channel, "Flat shift cut %" [logdef: flatShiftCutSpark].

## Flaws to look for

- `gearBoxEnable` 0 while `gearBoxShiftControl` or the tables are filled in: the strategy is off, `gearShiftState` =
  0 Disabled [def: gearBoxEnable; enum: gearShiftState].
- Closed loop with uncalibrated gear-in voltage tables or the sensor not on analog input 4: shifts end by Timeout only or
  are rejected "gearbox sensor error" [help: Sport#Gearshifts; def: gearSensorCalLower].
- `gearShiftMinTPSToCut` above the throttle used for shifting: constant "Rejected - upshift tps too low";
  `gearShiftMaxTPSToCut` below the throttle on downshift: "Rejected - downshift tps too high" [help: Sport#Gearshifts].
- Post shift cut with Cut > 0 but Cut time 0 does no cut, since Cut time is the duration of the cut phase; both 0 is the
  default [def: downshiftPostshiftCutPercent, downshiftPostshiftRecoveryCutTime;
  help: Sport#Gearshifts/Downshift_blip/Postshiftcut].
- All-zero `upshiftTorqueReduction` (default 0): the request is 0 %, so the Cut, ignition and DBW tables act at their 0 %
  column only [def: upshiftTorqueReduction, binTCTrqRed; help: Sport#Gearshifts/Torquereduction].
- Open loop Timeout shorter than the gear change: torque returns before the dog engages; a recovery time longer than needed
  slows the shift. Compare `gearShiftTorqueReduction` and `gearShiftState` durations in a log
  [help: Sport#Gearshifts/Upshift_cut].
- Timeout tables read as if divider -2 divided (raw 200 taken as 100 ms): every timeout is off by a factor of 4
  [def: upshiftTimeout].
- `revMatchEnableInput` 0 on a car that expects rev match; brake or clutch switch unassigned (the strategy never arms;
  `revMatchArmed` stays No) [help: Sport#Revmatching].
- Paddle shift: `psUpActuatorOutput` / `psDownActuatorOutput` None while `psOutputType` = EMU outputs; Reject if clutch
  switch inactive left at the default 1 with no clutch switch; `psMinRPMForUpshift` above the RPM at which the driver
  shifts [def: psOutputType, psUpActuatorOutput, psNeutralRejectClutchIfInactive; help: Sport#Paddleshift/Parameters].
- Flat shift: `flatShiftInput` 0 (never active), `flatShiftTPSLimit` raw 0 (arms at any pedal) as in the shipped base map
  [maps: AUDIA3_R32_BUB_FW_3_057_V1].

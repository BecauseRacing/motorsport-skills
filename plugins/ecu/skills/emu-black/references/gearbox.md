# EMU Black: flat shift, gear shift (cut and blip), rev matching, paddle shift
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Reading the tables (raw, displayed, defaults)
- Flat shift
- Gear shifts (sequential gear cut and blip): inputs, parameters, tables, order of events, log channels
- Help groups "Gearbox" and "Gearbox shifts" (stubs)
- Rev matching
- Paddle shift: parameters, tables, order of events, log channels
- Cut sources in the log
- V2 and Classic differences
- Flaws to look for

DSG transmissions and active differential control are in [gearbox-dsg.md](gearbox-dsg.md). Gear detection, gear ratios, gear
lever, gear position sensor, paddle switches, clutch and brake switches: [inputs-switches.md](inputs-switches.md). Output
(aux, injector, H-bridge) pins and PWM setup: [outputs.md](outputs.md). Launch control, ALS, pit limiter, trans-brake:
[motorsport.md](motorsport.md).

## Reading the tables

- Project files hold raw values. Displayed = raw / divider; the definition's min, max and default are raw numbers [def: flatShiftTPSLimit].
  Tables below show displayed values (raw divided by divider). Check: base map holds raw 200 in `upshiftTimeout`, equal to the
  definition default 200 [maps: AUDIA3_R32_BUB_FW_3_057_V1; def: upshiftTimeout].
- A negative divider is read here as a multiplier (raw x |divider|). Evidence: `engineTorqueNm` divider -5, raw max 248, equals
  the 1240 Nm that the DSG help names as the DQ500 limit [def: engineTorqueNm; help: DSGGearbox#DSGGearbox]. The timeout tables
  of this file use -2, so their displayed ms are twice the raw byte (default raw 200 = 400 ms). [assumed]. Test: open the same
  table in the client and compare with the raw `data` in the project.
- Table `data` runs along X (width) first, then Y (rows) [maps: AUDIA3_R32_BUB_FW_3_057_V1; def: dsgBlipLevel].
- Axis bins and table defaults in the definition are hex words [def: gearBins].
- Menu names keep vendor spelling ("Igntion corr.", "Ouptut to", "DWB").

## Flat shift

Menu: Sport / Flat shift [menu: Sport/Flat shift]. Keeps RPM at a set limit while the pedal is flat and the clutch is pressed.
The clutch switch (or a user function) is the activation input [help: Sport#Flatshift].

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
[def: flatShiftInput, flatShiftTPSLimit, flatShiftVssLimit, flatShiftDeactivationDelay, flatShiftCutOffRPM, flatShiftControlRange,
flatShiftCutType, flatShiftCutPercent, flatShiftIgnRetard, flatShiftFuelCorrection, flatShiftOverrideThrottle, FlatShiftThrottlePos;
enum: fsLimiterCutType]

- Meaning: PPS limit is the pedal position above which the strategy arms (the help suggests values near 90 % as practice; the
  definition default is displayed 45 %). RPM limit is the cap while active. Control range is the band below the limit in which
  the cut percentage is interpolated up to Cut percent. Throttle position applies only when Override throttle = 1 (electronic
  throttle) and reduces airflow to help hold revs. Deactivation delay keeps the strategy on after the activation input drops [help: Sport#Flatshift].
- Order of events beyond that (which of ignition retard, fuel correction, cut and throttle override act first) is not documented.
- Log channels: `flatShiftActive` "Flat Shift Active" (0/1), `flatShiftCutSpark` "Flat shift cut %" (cut currently applied,
  spark or fuel according to Cut type), `fuelCorrFS` "F.Flat shift correction", plus RPM, `sparkCutPercent`, `fcProbability` in the same
  log group [logdef: flatShiftActive, flatShiftCutSpark, fuelCorrFS; help: MiscElements#log_Flatshift].
- The base map ships it unassigned: `flatShiftInput` 0 and `flatShiftTPSLimit` raw 0, `flatShiftCutOffRPM` 5500 [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- With Override throttle the DBW target source reads "Flat shift" (value 10) [enum: dbwTargetSource].

## Gear shifts (sequential gear cut and blip)

Menu: Sport / Gear shifts [menu: Sport/Gear shifts]. One strategy with two halves: upshift torque reduction ("gear cut") and
downshift throttle blip. It is also the engine of the Paddle shift strategy below [help: Sport#Gearshifts].

### Inputs and control type

- Shift request source: the gear lever setup (type Load cell, Switches or Gearbox sensor) sets log channel `gearLeverLoadCellState`
  "Gear lever action" to No action / Up shift request / Down shift request / Error / Unassigned; an external controller or the internal paddle
  strategy can request instead. Lever, gear position sensor and Gear-in settings: [inputs-switches.md](inputs-switches.md)
  [help: Sport#Gearshifts; enum: gearLeverState; menu: Sensors and inputs/VSS and Gearbox/Gear lever].
- `gearBoxShiftControl` "Control type": 0=Open loop; 1=Gear sensor closed loop; 2=External controller [enum: shiftType].
  - Open loop: cut or blip lasts the time in the Timeout table of the gear [help: Sport#Gearshifts].
  - Closed loop: the phase ends when the target gear is physically engaged, read from the gear position sensor voltage; it
    also ends at the Timeout, or when the voltage shows an undefined gear or a fault. Needs the Min and Max voltage of each gear
    calibrated ("Gear-in lower voltage", "Gear-in upper voltage"). The help calls it the fastest and preferred mode.
    Connect the gear sensor to analog input 4 (logged at 250 Hz; all analog inputs sampled at 500 Hz at least) [help: Sport#Gearshifts].
  - External controller: two switches ("Ext. controller up shift", "Ext. controller down shift") hold the phase for as long as
    they are active, capped at Timeout; at the cap the strategy aborts and enters recovery [help: Sport#Gearshifts].
- Barrel position: only the gear position sensor above is documented as closed-loop feedback. No separate "barrel position" input is documented.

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

- Arming time is the minimum time between two activations. Min TPS to cut: an upshift attempted with the pedal below it is
  rejected ("Rejected - upshift tps too low"); Max TPS to blip: a downshift with the pedal above it is rejected
  ("Rejected - downshift tps too high") [help: Sport#Gearshifts/Parameters].
- Reject if gear unknown relates to log channel `gearUnknown` "Gear unknown" [help: Sport#Gearshifts/Parameters; logdef: gearUnknown].
- What `gearCutUseTPS` does is not in the help. The torque table's Y axis is defined with logdep MAP [def: upshiftTorqRedMAPBins],
  so the option presumably swaps it to TPS (as `psPreloadYAxis` does for paddle preload). [assumed]
- Config items grayed while Enable = 0, and Ext. controller switches grayed unless Control type = External controller [menu: Sport/Gear shifts/Parameters].

### Torque reduction (Sport / Gear shifts / Torque reduction)

Upshift chain: table "Up shift - cut / Torque reduction" gives a torque reduction request in % (0..100) from gear (X) and MAP
(Y); that request is the X axis (10 bins) of three tables that turn it into actions [help: Sport#Gearshifts/Torquereduction].

| Table | Symbol | Unit | Size | Range | Default |
| --- | --- | --- | --- | --- | --- |
| Cut | `gearShiftTqRedCut` | % | 10x1 | 0..100 | 0 |
| Igntion corr. | `gearShiftTqRedIgnCorr` | deg | 10x1 | -40..20 (divider 2) | 0 |
| DBW target corr. | `gearShiftTqRedDBWCorr` | none given | 10x1 | -100..0 | 0 |
[def: gearShiftTqRedCut, gearShiftTqRedIgnCorr, gearShiftTqRedDBWCorr, binTCTrqRed]

- X axis `binTCTrqRed` "Torq red. req." [%], default bins 0 11 22 33 44 56 67 78 89 100 (hex 0 B 16 21 2C 38 43 4E 59 64) [def: binTCTrqRed].
- Parameter `gearShiftTorqueCutType` "Cut type" (Spark cut / Fuel cut) selects what the Cut table cuts [enum: alsCutType; help: Sport#Gearshifts/Torquereduction/Parameters].
- Sign of "Igntion corr." (negative = retard?) and the unit of the DBW correction are not documented; the DBW table range is -100..0, so it only
  closes the throttle. Test: log the ignition angle and DBW target source during a shift.

### Upshift tables (Sport / Gear shifts / Up shift - cut)

| Table | Symbol | Unit | Size (X x Y) | Range | Default |
| --- | --- | --- | --- | --- | --- |
| Timeout | `upshiftTimeout` | ms | 8x1 (gear) | 40..500 | 400 |
| Torque reduction | `upshiftTorqueReduction` | % | 8x4 (gear x MAP) | 0..100 | 0 |
| Torque recovery time | `upshiftRecoveryTime` | ms | 8x1 (gear) | 0..500 | 200 |
[def: upshiftTimeout, upshiftTorqueReduction, upshiftRecoveryTime, gearBins, upshiftTorqRedMAPBins]

- Column = the gear you leave: a 2 to 3 shift reads column 2, 3 to 4 reads column 3 [help: Sport#Gearshifts/Upshift_cut/Timeout].
- Y bins `upshiftTorqRedMAPBins` default hex 14 47 7B AE = 20, 71, 123, 174 kPa; the definition labels the unit "RPM" (vendor error; logdep MAP) [def: upshiftTorqRedMAPBins].
- Timeout = maximum length of the cut phase. Recovery = time over which torque is restored afterwards [help: Sport#Gearshifts/Upshift_cut/Torquerecoverytime].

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
| Cut max PPS | `downshiftPostshiftMaxAccPedalPos` | % | 0..100 (see note) | 5 or 10 |
[def: gearBoxShiftBlipControlType, gearBoxShiftThrottleKickerOutput, downshiftBlipLevel, downshiftBlipRPMBin, downshiftTimeout,
downshiftPostshiftCutType, downshiftPostshiftCutPercent, downshiftPostshiftRecoveryCutTime, downshiftPostshiftRecoveryTime,
downshiftPostshiftCutMinRPM, downshiftPostshiftMaxAccPedalPos; menu: Sport/Gear shifts/Down shift - blip]

- Blip level is added to the current DBW target (DBW control type) by gear; Y bins `downshiftBlipRPMBin` default hex 3E8 BB8 1388 = 1000, 3000, 5000 rpm.
  Not usable with a throttle kicker (a mechanical throttle opener powered through the chosen output) [help: Sport#Gearshifts/Downshift_blip/Bliplevel, Parameters; def: downshiftBlipRPMBin].
- `downshiftPostshiftMaxAccPedalPos` is defined twice in 3_061: divider 2, raw max 200, default raw 10 (displayed 5 %) in the memory map, and divider 1, raw max 100, default 10 in the Sport item. Which one the client uses is not documented; compare a raw project value with the displayed value [def: downshiftPostshiftMaxAccPedalPos].
- Timeout column = gear you leave: 3 to 2 reads column 3 [help: Sport#Gearshifts/Downshift_blip/Timeout].
- Post shift cut: after the blip the controller enters a cut phase to remove the push felt when the clutch re-engages;
  Cut min RPM stops or prevents it below that speed, Cut max PPS above that pedal position [help: Sport#Gearshifts/Downshift_blip/Postshiftcut].
  With defaults (Cut 0 %, Cut time 0) it does nothing. The help text for "Cut time" and "Cut recovery time" uses the
  names the other way round from the symbols (`...RecoveryCutTime` is the cut duration) [help: Sport#Gearshifts/Downshift_blip/Postshiftcut].

### Order of events

1. Request arrives (lever action, external switch or paddle strategy) while state is "Not active".
2. Gates are checked: Min RPM, Min VSS, clutch (if Reject if clutch pressed), gear known (if Reject if gear unknown), gear neutral/reverse,
   sensor errors, Min TPS to cut (up) or Max TPS to blip (down); a failure sets a "Rejected - ..." state and nothing is done.
3. Upshift: state "Upshift - shift". Torque reduction request from the gear/MAP table drives cut, ignition correction and DBW correction until
   the gear is engaged (closed loop), the switch drops (external) or Timeout elapses (all modes; open loop always runs the full Timeout).
4. "Upshift - recovery": torque returns over the recovery time of that gear.
5. Downshift: "Downshift - shift" (blip by DBW or kicker, same end conditions with the downshift Timeout), then "Downshift - recovery"; the post-shift cut
   phase follows the blip (which state value covers it is not documented).
6. "Rearm" until Arming time has passed, then "Not active".
[help: Sport#Gearshifts, Sport#Gearshifts/Upshift_cut, Sport#Gearshifts/Downshift_blip; enum (Log): gearShiftState]

### Log channels

- `gearShiftState` "Gear shift state" (ubyte): 0=Disabled; 1=Not active; 2=Rejected - clutch engaged; 3=Rejected - gearbox sensor error;
  4=Rejected - leaver sensor error; 5=Rejected - low RPM; 6=Rejected - downshift high RPM; 7=Rejected - gear unknown; 8=Rejected - gear neutral;
  9=Rejected - gear reverse; 10=Rejected - VSS too low; 11=Rejected - upshift tps too low; 12=Rejected - downshift tps too high;
  13=Upshift - shift; 14=Upshift - recovery; 15=Downshift - shift; 16=Downshift - recovery; 17=Rearm [enum: gearShiftState (Log definition)].
  The help writes state 5 as "Rejected - upshift low RPM" and the help channel "Gear shift state torque reduction" is `gearShiftTorqueReduction` "Gear shift torque reduction" [%] [logdef: gearShiftState, gearShiftTorqueReduction; help: Sport#Gearshifts].
- `gearLeverLoadCellState` "Gear lever action", `gearLeverSwitchShiftUp` / `Down`, `gearLeverLoadCell` (V, divider 51), `gearLeverLoadCellStatus`,
  `gearBoxPosSensorStatus`, `gear`, `gearUnknown` [logdef: gearLeverLoadCellState, gearLeverLoadCell, gearBoxPosSensorStatus, gearUnknown].
- Status bar flag "Gear cut (GC)" reads "Gear cut strategy active"; which strategies set it is not documented [pdf: guide3 p18]. The help warns that some log channels are 25 Hz, so phases under 40 ms are not resolvable [help: Sport#Paddleshift]. Source tags `Gear shift` appear in
  `injCutSrc` (9), `sparkCutSrc` (9) and `dbwTargetSource` (15) [enum: injCutSrc, sparkCutSrc, dbwTargetSource].

## Help groups "Gearbox" and "Gearbox shifts" (stubs)

- "Gearbox" (Gearbox, Parameters, Up shift - cut, Down shift - blip) and "Gearbox shifts" (28 items) carry only placeholder text and
  no explanations; every item has edited="0". "Gearbox" items list a copy-pasted parameter (`lcActivationInput` "Activation input", launch control) [help: Sport#Gearbox, Sport#Gearboxshifts].
- "Gearbox shifts/Parameters" lists the same six names as Gear shifts (Enable, Control type, Min RPM, Min VSS, Reject if clutch pressed, Arming time). Its table stubs
  name tables that do not exist in 3_061 ("Post shift torque reduction", "Post shift torque recovery time", "Downshift post-shift torq. reduction", "Post down shift torq. reduction",
  "Torque recovery time" with a Torq red. req. axis): an earlier design. Use "Gear shifts" for facts [help: Sport#Gearboxshifts/Parameters, Sport#Gearboxshifts/Downshift_blip/Postshifttorquereduction; def: absence of these as symbols].
- Three items of "Gear shifts" are stubs too: "DWB target corr.", "Post shift torque reduction", "Post shift torque recovery time". The 16 edited ones are the source above [help: Sport#Gearshifts].

## Rev matching

Menu: Sport / Rev matching [menu: Sport/Rev matching]. Raises RPM on downshifts of an H-pattern manual gearbox through the electronic
throttle (DBW required). Clutch and brake pedal switches must be wired. It arms when the brake is pressed during a downshift (pedal
below 2.5 %), and acts after the clutch is released. For several gears press the clutch again after each shift [help: Sport#Revmatching].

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

- Fixed target: same RPM for every gear. Calculated: target = expected RPM in the gear after the shift from the Gear to Speed ratios of the VSS setup
  (recommended). Calculated forced: activates as soon as the Enable input is 1, ignoring clutch and brake switches (e.g. for an external gearbox controller)
  [help: Sport#Revmatching].
- Throttle blip ref level is the throttle position the strategy works around; it must be able to reach Max matched RPM with the engine unloaded.
  Max blip duration limits throttle control; Max ign retard trims overshoot; Delays compensate the clutch switch position [help: Sport#Revmatching].
- The parameter is labelled "Max gear" but the symbol is `revMatchMinGear` and the help says "the gear below which" the strategy is not active; which reading is right is not documented.
  Test: command a downshift into gear 2 and into 3 and watch `revMatchEnable`.
- Log: `revMatchEnable` "Rev. match active", `revMatchArmed` "Rev. match armed", `revMatchGear` "Rev. match gear target", `revMatchTargetRPM` "Rev. match RPM target"
  (divider -100: raw x 100 rpm), plus `fuelCorrRevMatch` "F.Rev matching", `ignRevMatching` "I.Rev Matching"; DBW target source value 11 "Rev matching"
  [logdef: revMatchEnable, revMatchArmed, revMatchGear, revMatchTargetRPM, fuelCorrRevMatch, ignRevMatching; enum: dbwTargetSource; help: MiscElements#log_Revmatching].
- Base map: `revMatchEnableInput` 0 (off) [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## Paddle shift

Menu: Sport / Paddle shift [menu: Sport/Paddle shift]. Drives the gear solenoids of a sequential box and calls the Gear shifts strategy for
the cut or blip. Switch assignments (Paddle up/down, N switch, R switch, debouncing, hold time) are under Sensors and inputs / VSS and Gearbox / Paddle shifters:
[inputs-switches.md](inputs-switches.md) [help: Sport#Paddleshift; menu: Sensors and inputs/VSS and Gearbox/Paddle shifters].
Strategy runs at 500 Hz (2 ms); some logged channels at 25 Hz [help: Sport#Paddleshift].

### Parameters

| Parameter | Symbol | Unit | Range | Default |
| --- | --- | --- | --- | --- |
| Enabled | `psEnable` | bool | 0/1 | 0 |
| Gears layout | `gearsLayout` | list | 0=R-N-1; 1=1-N-2 (motorcycle) | 0 |
| Ouptut to | `psOutputType` | list | 0=EMU outputs; 1=XAP CAN stream (ID 0x400) | 0 |
| XAP high power | `psXAPHighPower` | bool | 0/1 (XAP only) | 0 |
| Up / Down shift actuator output | `psUpActuatorOutput` / `psDownActuatorOutput` | list | auxOutputs (17: None, Aux 1-6, Injector 1-6, HBRIDGE1/2 A/B) | 0 |
| Upshift preload Y axis | `psPreloadYAxis` | list | 0=TPS; 1=MAP | 0 |
| Min RPM for upshift | `psMinRPMForUpshift` | RPM | 0..9000 | 1500 |
[def: psEnable, gearsLayout, psOutputType, psXAPHighPower, psUpActuatorOutput, psDownActuatorOutput, psPreloadYAxis, psMinRPMForUpshift; enum: paddleOutputs, gearsLayout, auxOutputs]

Selecting R, N and 1 (shifts handled without the Gear shifts strategy; solenoid time = Pulse time):

| Group | Request method (list) | Max vehicle speed | Max RPM | Reject if clutch switch inactive | Pulse time |
| --- | --- | --- | --- | --- | --- |
| Neutral selection (R or 1 to N) `psNeutral...` | 0=N switch; 1=N switch with paddle; 2=Hold N switch; 3=Hold paddle | 1..100 km/h, 10 | 0..10000 RPM, 2500 | default 1 | 50..510 ms, 500 |
| First gear selection (N to 1) `psFirst...` | 0=Paddle up; 1=N switch with paddle up; 2=Hold paddle up | same | same | 1 | same |
| Reverse gear selection (N to R) `psReverse...` | 0=R switch; 1=R switch with paddle down; 2=Hold R switch; 3=Hold paddle down | same | same | 1 | same |
[def: psNeutralRequestMode, psNeutralMaxVehicleSpeed, psNeutralMaxRPM, psNeutralRejectClutchIfInactive, psNeutralPulseTime, psFirstRequestMode,
psFirstMaxVehicleSpeed, psFirstMaxRPM, psFirstRejectClutchIfInactive, psFirstPulseTime, psReverseRequestMode, psReverseMaxVehicleSpeed,
psReverseMaxRPM, psReverseRejectClutchIfInactive, psReversePulseTime; enum: requestModeN, requestMode1St, requestModeR]

Neutral selection extras for the 1-N-2 layout: `psNeutralShiftMethod` "Shift method" 0=Single pulse / 1=Multiple pulses; multiple pulses repeat and lengthen the solenoid
pulse until neutral is found: Pulse start time 100..1000 ms (100), Pulse off time 100..500 ms (500), Pulse step 10..250 ms (100), Max num pulses 2..10 (4); at the limit
the strategy aborts. Pulse time applies to single pulse only [def: psNeutralShiftMethod, psNeutralPulseStartTime, psNeutralPulseOffTime, psNeutralPulseStep,
psNeutralNumPulses; help: Sport#Paddleshift/Neutralselection].

### Tables (gear axis `gearBinsPS` = 2..8, 7 columns)

| Table | Symbol | Unit | Size | Range | Default |
| --- | --- | --- | --- | --- | --- |
| Up shift preload | `psUpShiftPreload` | ms | 7x3 (gear x TPS or MAP: 0, 50, 100) | 10..255 | 100 |
| Up shift timeout | `psUpShiftTimeout` | ms | 7x1 | 20..510 | 500 |
| Down shift preload | `psDownShiftPreload` | ms | 7x1 | 2..255 | 100 |
| Down shift timeout | `psDownShiftTimeout` | ms | 7x1 | 20..510 | 500 |
| Down shift RPM limits | `psDownShiftLimits` | RPM | 7x1 | 500..15000 | 4000 |
[def: psUpShiftPreload, psUpShiftTimeout, psDownShiftPreload, psDownShiftTimeout, psDownShiftLimits, gearBinsPS, psLoad]

- Timeouts use divider -2 (displayed = raw x 2, assumed as above); preloads are raw ms.
- Preload = time after the solenoid is powered at which the Gear shifts strategy starts its cut (up) or blip (down). Timeout = maximum solenoid on time; the solenoid
  drops as soon as the gear has changed [help: Sport#Paddleshift/Upshiftpreload, Sport#Paddleshift/Upshifttimeout].
- Column rule: 2 to 3 uses column 2; 4 to 3 downshift uses column 4. The help also says upshift timing "from 1 to 2" comes from the table, but the gear bins start at 2, so the 1 to 2 shift has no
  column. Not documented; test: log `paddleShiftStates` on a 1 to 2 shift [help: Sport#Paddleshift; def: gearBinsPS].
- The help's axis note for these five tables says "X axis: VSS [km/h]" for four of them and "Gear" for Down shift preload; the definition uses gears for all [help: Sport#Paddleshift/Upshifttimeout; def: gearBinsPS].
- Down shift RPM limits: maximum engine speed at which a downshift is still accepted [help: Sport#Paddleshift/DownshiftRPMlimits]. A duplicate stub item "Dwon shift RPM limits" exists.

### Order of events

1. Upshift: paddle up pressed and Min RPM for upshift, vehicle speed and (from N or R) clutch conditions met: up solenoid on.
2. After Up shift preload (gear, load) ms the Gear shifts strategy runs the torque reduction. If the gear changes before Up shift timeout the solenoid drops at once, else at timeout.
3. From N or R: the Pulse times of the neutral/first/reverse groups apply and Gear shifts is not used.
4. Downshift: paddle down plus conditions (clutch for 1 and N) and RPM below Down shift RPM limits: down solenoid on; after Down shift preload the blip runs; same drop rule. From 1 or N: the group pulse times, no blip.
[help: Sport#Paddleshift]

### Log channels

- `paddleShiftStatus` "Paddle shift status" (word:4): 0=OK; 1=Rejected - RPM; 2=Rejected - VSS; 3=Rejected - clutch; 4=Rejected - gear out of range; 5=Rejected - gear unknown [enum: psStatus].
  The help lists only 0 to 4 and calls VSS "too high" [help: Sport#Paddleshift].
- `paddleShiftStates` "Paddle shift states" (ubyte, 100 Hz): 0=Inactive; 1=Preload; 2=Solenoid up; 3=Solenoid down; 4=Performing upshift; 5=Performing downshift [enum: paddleShiftStates].
- `paddlePerformingUpShift` / `paddlePerformingDownShift` ("Performing upshift" / "Performing downshift"), `paddleShiftUp` "Paddle up", `paddleShiftDown` "Paddle down",
  `nSwitch` "N switch", `rSwitch` "R switch", `paddleHoldSwitches` (1=Paddle up; 2=Paddle down; 3=N switch; 4=R switch) [logdef: paddleShiftStatus, paddleShiftStates, paddlePerformingUpShift, paddleHoldSwitches, nSwitch, rSwitch; enum: paddleHoldSwitches].
- The Gear shifts strategy during a paddle shift reports through `gearShiftState` above.

## Cut sources in the log

`sparkCutSrc` and `injCutSrc` bitfields name which strategy cuts: Flat shift 5, Gear shift 9 in both; `sparkCutSrc` also has DSG 12; neither has Paddle shift [enum: sparkCutSrc, injCutSrc]. The traction control status "Inactive - gear shift" (4) shows TC blanks during shifts [enum: tcStatus].

## V2 and Classic differences

- V2 has Flat shift, Gear Cut, Paddle shift, Rev matching, Shift light, Diff control in Sport and a separate "Automatic gearbox" item [menu2: Sport; menu2: Automatic gearbox]. Classic has Flat shift and Gear Cut only (plus Launch, ALS, pit limiter, 2nd engine TR, rolling antilag): no rev matching, no paddle shift, no diff control, no DSG [menu1: Sport].
- Flat shift V2/Classic: parameters Activation input, Cut off RPM (default 5500), Cut Spark (bool, default 1), Spark cut percent (10..100, default 100), Cut Fuel (bool), Fuel enrichment 0..100 %, Ignition retard (divider 2), Vss to activate, TPS limit (divider 2, default 0), Gear cut time (ms): when above 0 it replaces spark/fuel cut (time-based cut) [def2: flatShiftCutOffRPM, flatShiftCutSpark, flatShiftCutSparkPercent, flatShiftCutFuel, fsFuelEnrichment, fsIgnitionRetard, flatShiftGearCutTime, flatShiftTPSLimit; help2: sport_flatshift.html]. V3 replaced Cut Spark/Cut Fuel booleans by a Cut type list, added Control range, Deactivation delay, Cut percent, Fuel correction, Override throttle; default PPS limit 0 in V2/Classic against displayed 45 in V3 [def: flatShiftCutType, flatShiftControlRange; def2: flatShiftTPSLimit].
- Gear Cut V2 is a time-based spark-cut strategy, not the V3 closed-loop strategy: Enable bool, Signal source 0=Switch; 1=Load cell; 2=Analog in. (ext. controller); 3=Paddle shift staretgy; 4=DSG gearbox; Activation level (active low/high), Blip signal input, Gear force up/down (V, divider 51; defaults raw 50 and 178), TPS Min 20 %, RPM Min 3000, Min VSS, Max TPS for blip, Min RPM for blip 2000, Arm time 600 ms, Cut delay, Ignition retard + time + restore rate, and tables Blip duration, Blip level, Level, Duration (ms, divider 2), MAP correction, Fuel correction (by gear, 9 columns: -1, 0, 1..7) [def2: gearCutEnable, gearCutSignalSrc, gearForceUp, gearForceDown, gearCutBlipDuration, gearCutBlipLevel, gearCutGearCutLevel, gearCutGerCutDuration, gearCutMAPMultiplier, gearCutFuleMultipler; menu2: Sport/Gear Cut]. No closed loop, no torque-reduction tables, no post-shift cut. V2 help: it works by a time-defined spark cut for a dogbox [help2: sport_gearparameters.html].
- Gear Cut Classic: `gearCutStrategy` 0=Disable; 1=Basic cut; 2=Advanced cut (tables "Gear cut level", "Gear cut time" by gear); Signal source 0=Switch; 1=Load cell; 2=External controller; 3=CAN BUS (`gearCutCANID` default 300, byte index); Blip throttle % and Blip time as plain parameters; Cut level, Cut time, Fuel multiplier [def1: gearCutStrategy, gearCutSignalSrc, gearCutCANID, gearCutBlipPercent, gearCutBlipTime, gearCutLevel, gearCutTime, gearCutFuelMultiplier; help1: sport_gearcut.html].
- Rev matching V2 exists with the same parameter names; Type has only Fixed RPM target / Calculated RPM target (no "forced"); `revMatchFuelCorrection` is ubyte 50..200 default 100 (a percent multiplier) against V3 sbyte -50..120 default 0; `revMatchMaxIgnRetard` raw 50..200 (displayed 25..100 deg) against V3 10..50 deg [def2: revMatchType, revMatchFuelCorrection, revMatchMaxIgnRetard; enum2: revMatchType]. No V2 help page for it was found in `Help/EN`.
- Paddle shift V2: no preload/timeout tables or neutral/first/reverse groups. Parameters: Paddle up/down input, Paddle up/down solenoid out, solenoid delay (ms, default 200) and hold off (ms, default 200), Enable R and 1 gear sw input, Number of gears (excl. N and R) default 7, and Max RPM to shift N->R, 1->N, 2->1 ... 8->7 (default 6000) [def2: psSolenoidUpDelay, psSolenoidUpHoldOff, psNumGears, psShiftDownRPMLimit1, psRAnd1EnableSwitchInput; menu2: Sport/Paddle shift]. V3 added XAP CAN output, 1-N-2 layout and closed-loop integration; the migration guide describes the closed-loop Gear Cut + Blip and paddle strategy as new in V3 [pdf: migration p14].
- Logs: V2 and Classic have `gcActive` "Gear cut active", `flatShiftActive`, `flatShiftCutSpark` "Flat Shift Ign. Cut", `flatShiftCutFuel` "Flat Shift Fuel Cut"; no `gearShiftState`, no `paddleShiftStates` [logdef2: gcActive, flatShiftCutFuel; logdef1: gcActive, flatShiftCutFuel]. V3 has no `gcActive` and no `flatShiftCutFuel`; its flat shift cut is one channel.

## Flaws to look for

- `gearBoxEnable` 0 while `gearBoxShiftControl` or the tables are filled in: the strategy is off, state `gearShiftState` = 0 Disabled [def: gearBoxEnable; enum: gearShiftState].
- Closed loop with default gear-in voltage tables (gear sensor not calibrated) or the sensor not on analog input 4: shifts end by Timeout only or are rejected "gearbox sensor error" [help: Sport#Gearshifts; def: gearSensorCalLower].
- `gearShiftMinTPSToCut` above the pedal used for shifting: constant "Rejected - upshift tps too low"; `gearShiftMaxTPSToCut` below the pedal used on downshift: "Rejected - downshift tps too high" [help: Sport#Gearshifts].
- Post shift cut Cut > 0 with Cut time 0: no cut occurs; both zero is the default [def: downshiftPostshiftCutPercent, downshiftPostshiftRecoveryCutTime].
- Tables with all-zero `upshiftTorqueReduction` (default 0): the request is 0 %, so Cut, ignition and DBW tables do nothing no matter what they hold [def: upshiftTorqueReduction; help: Sport#Gearshifts/Torquereduction].
- Timeout shorter than the gear change in open loop: torque returns before the dog engages; recovery time longer than needed raises shift time. Compare `gearShiftTorqueReduction` and `gearShiftState` durations in a log.
- `revMatchEnableInput` 0 on a car that expects rev match; brake or clutch switch unassigned (the strategy never arms; `revMatchArmed` stays NO) [help: Sport#Revmatching].
- Paddle shift: `psUpActuatorOutput` / `psDownActuatorOutput` None while `psOutputType` = EMU outputs; Neutral selection Reject if clutch switch inactive left at 1 with no clutch switch; `psMinRPMForUpshift` above the RPM at which the driver shifts [def: psOutputType, psNeutralRejectClutchIfInactive].
- Flat shift: `flatShiftInput` 0 (never active), `flatShiftTPSLimit` raw 0 (arms at any pedal) as in the shipped base map [maps: AUDIA3_R32_BUB_FW_3_057_V1].

# EMU Black: log diagnosis, gear shift, launch, ALS, rolling start, traction

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Gear shift cut or blip not happening
- 2. Launch control, ALS, rolling start not arming
- 3. Traction control intervention
- V2 and Classic differences
- Flaws to look for

Split from [log-diagnosis.md](log-diagnosis.md) (sections 3.7 to 3.9 there); read its sections 1 and 2 first (order of
work, cut sources and the bit-mask rule). V3 (3.061) channel names are the Log definition symbols. Tested formats:
`.emublog` (V2) only, fitted layout; `.emublog3`, `.emulog`, CSV untested ([log-diagnosis.md](log-diagnosis.md)
section 1). `events` lists cut episodes and state changes.

## 1. Gear shift cut or blip not happening

- Look at: `gearShiftState`, `gearShiftTorqueReduction`, `gearLeverLoadCellState`, `gearLeverLoadCell`,
  `gearLeverLoadCellStatus`, `gearLeverSwitchShiftUp`/`Down`, `gearBoxPosSensorStatus`, `gearUnknown`, `gear`,
  `clutchPedal`, `TPS`, `vssSpeed`, `injCutSrc`, `sparkCutSrc`, `dbwTargetSource`; paddle shift: `paddleShiftStatus`,
  `paddleShiftStates`, `paddleShiftUp`, `paddleShiftDown`; flat shift: `flatShiftActive`, `flatShiftCutSpark`.
- States: `gearShiftState` 0 Disabled, 1 Not active, 2 Rejected - clutch engaged, 3 Rejected - gearbox sensor error,
  4 Rejected - leaver sensor error, 5 Rejected - low RPM, 6 Rejected - downshift high RPM, 7 Rejected - gear unknown,
  8 Rejected - gear neutral, 9 Rejected - gear reverse, 10 Rejected - VSS too low, 11 Rejected - upshift tps too low,
  12 Rejected - downshift tps too high, 13 Upshift - shift, 14 Upshift - recovery, 15 Downshift - shift,
  16 Downshift - recovery, 17 Rearm [enum: gearShiftState]. `paddleShiftStatus` 0 OK, 1 Rejected - RPM, 2 Rejected -
  VSS, 3 Rejected - clutch, 4 Rejected - gear out of range, 5 Rejected - gear unknown [enum: psStatus].
  `gearLeverLoadCellState` 0 No action, 1 Up shift request, 2 Down shift request, 3 Error, 4 Unassigned
  [enum: gearLeverState].
- Tell apart:
  - The rejected state names the blocking condition: 11 = TPS under Min TPS to cut, 12 = TPS over Max TPS to blip
    [help: MiscElements#log_Gearshift]. `gearShiftState` is logged at 4x rate, so a short rejection still shows
    [logdef: gearShiftState].
  - No request at all (`gearLeverLoadCellState` stays 0): check the load cell threshold or the switch input. 3 "Error"
    or 4 "Unassigned": check the sensor [help: MiscElements#log_Gearshift].
  - 7 with `gearUnknown` YES: the gear sensor voltage is outside every gear window [help: MiscElements#log_Gearshift].
  - 13 reached but no power cut: check `injCutSrc`/`sparkCutSrc` "Gear shift" and `gearShiftTorqueReduction`;
    blip: `dbwTargetSource` 15 "Gear shift" [enum: dbwTargetSource] ([gearbox.md](gearbox.md)).
  - Paddle shift "Rejected - RPM" covers both too low and too high; "Rejected - VSS" = speed too high
    [help: MiscElements#log_Paddleshift].

## 2. Launch control, ALS, rolling start not arming

- Look at: `lcState`, `lcRPMTarget`, `lcSparkCut`, `lcIgnRetard`, `lcBoostTarget`, `vssSpeed`, `TPS`, `PPS`, `CLT`,
  `Egt1`, `Egt2`; ALS: `alsStatus`, `alsSparkCut`, `alsIgnAngle`, `alsFuelCorr`, `alsTablesSet`; rolling start:
  `ralState`, `ralTarget`; `activeRevLimiter`, `revLimiterTargetSource`.
- States: `lcState` 0 Inactive, 1 Wait for activation, 2 Active prestage, 3 Active, 4 Wait for exit, 5 Exit
  [enum: lcState]. `alsStatus` 0 Disable, 1 Not armed, 2 Armed, 3 Active, 4 Exit, 5 Inactive above CLT, 6 Inactive
  below CLT, 7 Inactive above EGT, 8 Inactive below VSS [enum: alsStatus]. `ralState` 0 Inactive, 1 Conditions not
  met, 2 Active, 3 Exit [enum: ralState].
- Tell apart:
  - Launch stays 0: activation needs the vehicle stationary (VSS 0) and throttle over the set value, plus the switch
    if one is assigned [help: Sport#Launchctrl_]. A VSS input reading above 0 when stopped blocks it. 1 lasts for
    Activation delay; 4 for Deactivation delay; an operating condition failing (CLT, EGT) sends it to 4
    [help: Sport#Launchctrl_].
  - Launch active: `activeRevLimiter` 4 and `revLimiterTargetSource` 9 "Launch control" [help: Ignition#Revlimiters].
  - ALS 1 "Not armed": RPM must pass Armed above RPM and pedal pass Arming above PPS; 2 "Armed" goes to 3 when the
    pedal drops under Activate below PPS [help: Sport#ALS]. 5 to 8 name the blocking condition (EGT uses the highest
    EGT sensor) [help: Sport#ALS]. 0 "Disable": the user switch is off.
  - Rolling start 1 "Conditions not met": switch active, but CLT, VSS or EGT outside limits
    [help: Sport#Rollingstart].
- Settings: [motorsport-als-launch.md](motorsport-als-launch.md), [motorsport.md](motorsport.md).

## 3. Traction control intervention

- Look at: `tcStatus`, `tcIntervention`, `tcTorqueReduction`, `tcSlip`, `tcSlipTarget`, `drivenSpeed`,
  `undrivenSpeed`, `wheelSpeedFL`/`FR`/`RL`/`RR`, `tcdRPM`, `tcdRPMRaw`, `tcAdjPos`, `ignRTCCorr`, `injCutSrc`,
  `sparkCutSrc` "TC", `gear`.
- States: `tcStatus` 0 Disabled, 1 Inactive - switch off, 2 Inactive - below RPM, 3 Inactive - below VSS, 4 Inactive -
  gear shift, 5 Inactive - ESP, 6 Active - differential, 7 Active - percent, 8 Active - RPM based, 9 Active - ESP
  [enum: tcStatus].
- Tell apart:
  - Intervention with `tcSlip` above `tcSlipTarget`: working as set; check the target (user rotary `tcAdjPos`, gear
    scale) ([traction.md](traction.md)).
  - Intervention without real slip: a wheel speed dropping out makes `tcSlip` jump [assumed]; check raw speeds first.
  - RPM-based mode (8): `tcdRPM` is the change in RPM after all corrections, `tcdRPMRaw` the raw change over the
    Sensitivity time [help: MiscElements#log_Tractioncontrol]. Any fast RPM rise (clutch kick, a missed shift) looks
    like wheelspin to this mode [assumed].
  - 4 "Inactive - gear shift": TC paused by the gear shift strategy [help: MiscElements#log_Tractioncontrol].

## V2 and Classic differences

- No state channels: V2 and Classic have no `gearShiftState`, `paddleShiftStatus`, `lcState`, `alsStatus`,
  `ralState` or `tcStatus` [logdef: gearShiftState, lcState, tcStatus]. They log only YES/NO flags: `gcActive` (Gear
  cut active), `lcActive`, `alsActive`, `ralActive`; V2 also `tcActive`, `tcIntervention`, `tcSlip`
  [logdef2: gcActive, lcActive, alsActive, ralActive, tcActive, tcSlip; logdef1: gcActive, lcActive, alsActive,
  ralActive]. A flag shows that a strategy acted, not why it did not arm.
- Fuel cut reason in V2: `fcrGearCut`, `fcrFlatShift`, `fcrLC` flags instead of `injCutSrc`; spark cut only as
  `ignGearCutSparkCutActive`, `ignSparkCutActive`, `sparkCutPercent` [logdef2: fcrGearCut, fcrFlatShift, fcrLC,
  ignGearCutSparkCutActive]. Settings and further differences: [gearbox.md](gearbox.md),
  [motorsport-als-launch.md](motorsport-als-launch.md), [traction.md](traction.md).

## Flaws to look for

- A shift, launch or ALS complaint judged without its state channel, when the state names the blocking condition.
- `lcState` stuck at 0 with `vssSpeed` above 0 while stopped: the VSS input blocks launch.
- An ALS "Inactive above EGT" read against one EGT sensor: the strategy uses the highest one.
- TC intervention blamed on grip while a wheel speed channel drops out.
- A V2 or Classic flag (`lcActive`, `gcActive`) at NO read as a fault in the strategy rather than as "conditions not
  met": the V2 and Classic logs do not say why.

# EMU Black: DSG gearbox strategy and differential control
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- DSG Gearbox: gearboxes, CAN, coding, torque
- DSG parameters and tables (menu: DSG Gearbox / Parameters)
- DSG order of events
- DSG emulation, paddles, gear selector (PQ35 only)
- DSG log channels (group DSG)
- DSG in the Audi R32 base map
- Differential control
- V2 and Classic differences
- Flaws to look for

Sequential gear cut, flat shift, rev matching: [gearbox.md](gearbox.md); paddle shift: [gearbox-paddle.md](gearbox-paddle.md) (gearbox.md also explains raw versus
displayed values: displayed = raw / divider, a negative divider multiplies). Plug-in ECU pins and harness:
[plug-in-ecus.md](plug-in-ecus.md). VW CAN stream, CAN switches and keypad: [can.md](can.md),
[shared-can-io.md](shared-can-io.md). Gear detection and clutch/brake switches: [inputs-switches.md](inputs-switches.md).

## DSG Gearbox: gearboxes, CAN, coding, torque

Menu: DSG Gearbox [menu: DSG Gearbox]. The help states support for DSG DQ250 and DQ500 on the PQ35 and MQB platforms
[help: DSGGearbox#DSGGearbox]. The `dsgEnable` "DSG Type" list also holds a ZF "6HP19 AUDI A8" entry (13), which the help
text does not mention [enum: dsgTypeList].

`dsgEnable` "DSG Type" (ubyte:5) [enum: dsgTypeList]: 0=Disabled; 1=DQ250 VW Golf 5 R32; 2=DQ500; 3=DQ250 VW Golf 5 GTI;
4=DQ250 VW Golf 6 GTI; 5=DQ250 VW Golf 6R; 6=DQ250 VW Golf 6R UK; 7=DQ250 Seat Leon; 8=DQ250 Seat Leon Cupra; 9=DQ250 Skoda
Octavia; 10=DQ250 Audi TT; 11=DQ250 Audi S3 8P; 12=DQ250 VW Polo WRC; 13=6HP19 AUDI A8; 15=Custom coding; 16=MQB DQ250 Leon
Cupra 3 (experimental); 17=MQB DQ250 custom coding (experimental). Choosing a type sets the matching coding. For a car not in
the list use 15 (PQ35) or 17 (MQB) and enter the OEM coding; the three coding fields are enabled only for 15 and 17
[help: DSGGearbox#Parameters; menu: DSG Gearbox/Parameters].

- Any type other than Disabled turns on the matching VW CAN data stream (PQ35 and MQB differ) automatically; the CAN setup
  can still select another vehicle stream. This works only if the CAN IDs of EMU frames, gearbox and car do not collide
  [help: DSGGearbox#DSGGearbox, DSGGearbox#Parameters; pdf: migration p13].
- Coding: record the stock ECU's CAN traffic first (help: Ecumaster USB2CAN or Peak System CAN USB, saved to disk; guide:
  USBtoCAN interface and Light Client), then Tools / Decode VW coding extracts CAN version, engine version, gearbox code, MDI
  torque, cylinder count, engine type and others and, on YES, writes them to the DSG options. Coding that does not match the
  other modules can make systems misbehave or raise communication errors [help: DSGGearbox#DSGGearbox; pdf: guide3 p71, p72].
- Tools / Vehicle VIN writes a VIN into a dedicated ECU memory area for OBD scanners; it is not part of the project file, so
  it never appears in a project or base map [pdf: guide3 p71].
- Torque interface: the gearbox needs accurate engine torque. PQ35: torque is sent as a percentage of `dsgMDNorm` "VAG MDI
  torque"; the maximum sent is 620 Nm for DQ250 and 1240 Nm for DQ500. MQB: maximum 509 Nm sent, and the maximum engine
  torque is again set by VAG MDI torque. Wrong torque causes jerks, clutch slip and long-term adaptation trouble
  [help: DSGGearbox#DSGGearbox, DSGGearbox#Parameters].
- Brake pedal: the EMU must report brake status to the gearbox (CAN on VAG cars; a direct EMU input otherwise); check the
  `brakeSwitch` "Brake pedal switch" channel. On MQB the brake switch must be set up with a CAN source
  [help: DSGGearbox#DSGGearbox; logdef: brakeSwitch].
- Start block: the engine gets no fuel unless the brake pedal is pressed or the gearbox is in N or P; `dsgEngineStartBlock`
  "DSG block engine start" reads Yes while blocking [help: DSGGearbox#DSGGearbox; logdef: dsgEngineStartBlock].
- Adaptation needs a stable idle; if engine speed drops too much during adaptation it is interrupted
  [help: DSGGearbox#DSGGearbox]. Idle has two PQ35 creep parameters in Idle / Target / Parameters:
  `dsgIdleTargetCreepIncrease` "DSG(PQ35) creep target increase" (0..500, default 200, no unit given) and
  `dsgIdleTargetCreepMaxTarget` "DSG(PQ35) creep max target RPM" (800..2500, default 1300), see [idle.md](idle.md)
  [def: dsgIdleTargetCreepIncrease, dsgIdleTargetCreepMaxTarget; menu: Idle/Target/Parameters].
- Verifying: the help asks for a diagnostic tool (VCDS) to compare "Engine actual torque" with the torque the gearbox reads,
  and to check all modules [help: DSGGearbox#DSGGearbox, DSGGearbox#Enginetorque].

### Connector facts from the help

| Platform | Gearbox | Pin: function |
| --- | --- | --- |
| MQB | DQ250 | 10 CAN-H, 15 CAN-L, 11/13/18 +12 V, 16/19 GND, 17 engine speed signal |
| PQ35 | DQ250 | 10 CAN-H, 15 CAN-L, 11/13/18 +12 V, 16/19 GND |
| PQ35 | DQ500 | 6 CAN-H, 7 CAN-L, 2/9 +12 V, 16 GND |
[help: DSGGearbox#DSGGearbox]

- MQB needs a frequency signal equal to engine speed in Hz, produced by the EMU on output HBRIDGE 2 A
  (`mqbEnableRPMSignal`); without it the gearbox shifts badly and goes to emergency mode. Enabling it disables EWG
  (electronic wastegate) support. The parameter text says to wire it to pin 7 of the MQB 250 connector while the pinout
  table above lists the speed signal on pin 17: contradiction, not resolved in the help
  [help: DSGGearbox#DSGGearbox, DSGGearbox#Parameters].
- MQB DQ250 used outside an MQB car needs its component protection removed in the gearbox software
  [help: DSGGearbox#DSGGearbox].
- CAN switch assignments, MQB: Launch control = CAN switch 18; ESP switch = 19; ASR switch = 20; brake switch = brake pedal
  switch with CAN source; gearbox oil temperature must stay unassigned. PQ35: CC Up = 8; CC Down = 9; CC On/Off = 10;
  CC Set = 11; CC Resume = 12; Tip up = 13; LC = 14; ESP switch = 15; CC Cancel = 16 [help: DSGGearbox#DSGGearbox].

## DSG parameters and tables (menu: DSG Gearbox / Parameters)

| Parameter | Symbol | Unit | Range | Default |
| --- | --- | --- | --- | --- |
| VAG MDI torque | `dsgMDNorm` | Nm | 300..1240 | 400 |
| Enable MQB RPM signal (HBRIDGE 2A) | `mqbEnableRPMSignal` | bool | 0/1 (grayed for type below 15) | 0 |
| Use combined load | `dsgUseCombinedLoad` | bool | 0/1 | 0 |
| Up shift torque reduction | `dsgUpshiftTqRedStrategy` | list | 0=Basic, igntion retard only; 1=Advanced, use tables | 0 |
| Up shift maximum ign. retard | `dsgTrqRedMaxIgnReatrd` | deg | 2..40 (divider 2) | 20 |
| Up shift fuel enrichment | `dsgFuelEnrichment` | % | 0..100 (divider 2) | 5 |
| Up shift fuel sustain rate | `dsgFuelEnrichSusatainRate` | % per rev | 0..99 | 80 |
| Up shift num spark cuts(M,S) | `dsgNumCutIgnEvents` | events | 0..100 | 0 |
| Up shift spark cut min RPM | `dsgSportCutMinRPM` | RPM | 0..15000 | 3000 |
| Up shift spark cut min TPS | `dsgSportCutMinTPS` | % | 1..100 (divider 2) | 15 |
| Down shift blip time | `dsgBlipTime` | ms | 50..255 | 120 |
| Down shift fuel enrichment | `dsgBlipFuelEnrichment` | % | 0..255 | 0 |
| Down shift rev match max. ign. retard | `dsgBlipMaxIgnRetard` | deg | 2..40 (divider 2) | 25 |
| Down shift rev match min dbw pos | `dsgRevMatchMinDBWPos` | % | 0..10 | 4 |
| Reverse lights output | `dsgReverseOutput` | list | auxOutputs (17) | 0 |
| Kickdown switch enable | `dsgKickdownEnable` | bool | 0/1 | 1 |
| Kickdown above PPS | `dsgKickdownLimit` | % | 60..100 | 80 |
| CAN version (HEX) | `dsgCCCanVer` | radix 16 | 0..63 | 12 |
| Engine version (HEX) | `dsgCCMotCode` | radix 16 | 0..63 | 51 |
| Gearbox code (HEX) | `dsgGearboxCode` | radix 16 | 0..63 | 11 |
[def: dsgMDNorm, mqbEnableRPMSignal, dsgUseCombinedLoad, dsgUpshiftTqRedStrategy, dsgTrqRedMaxIgnReatrd, dsgFuelEnrichment,
dsgFuelEnrichSusatainRate, dsgNumCutIgnEvents, dsgSportCutMinRPM, dsgSportCutMinTPS, dsgBlipTime, dsgBlipFuelEnrichment,
dsgBlipMaxIgnRetard, dsgRevMatchMinDBWPos, dsgReverseOutput, dsgKickdownEnable, dsgKickdownLimit, dsgCCCanVer, dsgCCMotCode,
dsgGearboxCode; enum: dsgUpshiftTqRedStrategy, auxOutputs]

- Torque reduction on upshift: Basic retards ignition by up to `dsgTrqRedMaxIgnReatrd`, proportional to the gearbox request
  (that parameter is shown only in Basic); Advanced reads the two tables below by request and load (MAP, TPS or combined
  load). Too aggressive reduction gives harsh shifts [help: DSGGearbox#Parameters, DSGGearbox#DSGGearbox;
  menu: DSG Gearbox/Parameters].
- Fuel enrichment on upshift decays by the sustain rate once per crankshaft revolution (80 % = each revolution keeps 80 % of
  the previous enrichment). The downshift enrichment decays at the same rate [help: DSGGearbox#Parameters].
- Spark cuts (Manual and Sport modes only): the given number of ignition events is cut on upshift above Min RPM and Min TPS,
  for the exhaust sound [help: DSGGearbox#Parameters].
- Blip time: suggested 80 to 120 ms depending on engine response. Rev match max ign retard and min DBW position bound the
  post-blip control. Reverse lights output drives an output when reverse is engaged. Kickdown switch emulation: when PPS
  exceeds Kickdown above PPS the EMU signals kickdown pressed [help: DSGGearbox#Parameters].
- The three coding fields carry `radix="16"` and HEX labels, so the client presumably shows them in hex (file 12 = 0x0C)
  [assumed]; confirm by comparing a value decoded with Decode VW coding against the project file. Fill them with that tool
  [def: dsgCCCanVer, dsgCCMotCode, dsgGearboxCode; pdf: guide3 p71].
- `dsgMaxEngineTorque` (100..1270 Nm, default 300) and `dsgAutoNmodeEnable` exist in the definition and in the base map
  (640 and 0) but no menu item shows them in 3_061 [def: dsgMaxEngineTorque, dsgAutoNmodeEnable;
  maps: AUDIA3_R32_BUB_FW_3_057_V1].

### Tables

| Table (menu: DSG Gearbox) | Symbol | Size | X axis | Y axis | Range | Default |
| --- | --- | --- | --- | --- | --- | --- |
| Engine torque | `engineTorqueNm` | 16x12 | MAP kPa `eTqMapBins8` (TPS in Alpha-N; combined load if enabled) | RPM `eTqRpmBins8` | 0..1240 Nm (raw x 5) | 100 Nm |
| Engine torque losses | `dsgTorqueLosses` | 4x5 | coolant temp C `dsgTorqueLossesCLTBins` | RPM `dsgTorqueLossesRPMBins` | 0..200 (unit Nm; the log channel is %) | 0 |
| Combined load | `dsgCombinedLoad` | 8x5 | pedal % `dsgCombinedLoadTPSBin8` (divider 2) | MAP kPa `dsgCombinedLoadMAPBin5` | 0..100 % (divider 2) | ramp 0..100 |
| Blip level cal. | `dsgBlipLevel` | 5x6 | RPM Target error `dsgBlipRPMError` (unit %, default 100 325 550 775 1000) | Gear target `dsgBlipGear` 1..6 | 0..100 % | 25 |
| Post blip level cal. | `dsgPostBlipLevel` | 5x1 | RPM Target `dsgBlipRPMTarget` (2000 3000 4000 5000 6000) | | 0..100 % | 12 |
| Ign. torque reduction | `dsgTorqueReductionIgn` | 5x4 | request % `torqueReductionRequestBin` (0 25 50 75 100) | MAP kPa `torqueReductionLoadBin` (25 50 75 100) | 0..50 deg (divider 2) | 20 |
| Cut torque reduction | `dsgCutReduction` | 5x4 | same | same | 0..100 (unit shown deg in definition, % in help) | 0 |
[def: engineTorqueNm, eTqMapBins8, eTqRpmBins8, dsgTorqueLosses, dsgTorqueLossesCLTBins, dsgTorqueLossesRPMBins,
dsgCombinedLoad, dsgCombinedLoadTPSBin8, dsgCombinedLoadMAPBin5, dsgBlipLevel, dsgBlipRPMError, dsgBlipGear,
dsgPostBlipLevel, dsgBlipRPMTarget, dsgTorqueReductionIgn, dsgCutReduction, torqueReductionRequestBin,
torqueReductionLoadBin; help: DSGGearbox#Enginetorque, DSGGearbox#Bliplevelcal_]

- Engine torque: fill from dyno data; its X axis is TPS (Alpha-N), MAP (speed density) or the combined load when
  `dsgUseCombinedLoad` = 1. Wrong values cause driveability and TCU adaptation problems
  [help: DSGGearbox#Enginetorque, DSGGearbox#Combinedload]. Divider -5: displayed = raw x 5 Nm; raw 0..248 = 0..1240 Nm,
  default raw 20 = 100 Nm [def: engineTorqueNm]. Bins are hex in the definition (MAP 0x14 = 20 kPa up to 0x17C = 380 kPa;
  RPM 0x2EE = 750 up to 0x2134 = 8500 for the 12 rows) [def: eTqMapBins8, eTqRpmBins8].
- Engine torque losses: the help recommends setting the whole table to 0 [help: DSGGearbox#Enginetorquelosses].
- Combined load: lets the torque table's X axis blend TPS and MAP, for finer torque definition at low load (speed density
  only) [help: DSGGearbox#Combinedload].
- Blip level cal.: throttle position during the blip phase; determine experimentally so the engine reaches `dsgBlipTarget`
  "DSG blip rpm target" quickly; the help shows logged blips too weak or too strong and an ideal one
  [help: DSGGearbox#Bliplevelcal_]. Post blip level cal.: throttle in the post-blip phase, which the rev-match control may
  change when RPM exceed target; calibrate so the unloaded engine reaches each X-axis RPM
  [help: DSGGearbox#Postbliplevelcal_].
- Ign. torque reduction and Cut torque reduction are used only when Up shift torque reduction = Advanced. The help says
  their load axis follows the fueling strategy (MAP, TPS or combined load); the definition labels it MAP kPa
  [help: DSGGearbox#Ign_torquereduction, DSGGearbox#Cuttorquereduction; def: torqueReductionLoadBin].

## DSG order of events

1. Upshift: gearbox sends a torque reduction request (`dsgGearboxTorqueRedRqst`, %). The EMU retards ignition (Basic) or
   uses the two tables (Advanced), adds fuel enrichment, and in M or S mode may cut a few sparks. Flags `dsgShiftUp` and
   `dsgTorqueRed` show it.
2. Downshift: gearbox requests a target RPM (`dsgBlipTarget`); the EMU opens the throttle by Blip level cal. for Down shift
   blip time, with fuel enrichment, then controls throttle and ignition retard (post blip) toward the target; the gear
   change occurs when engine speed matches the request. Flags `dsgShiftDown`, `dsgBlip`.
3. Start: brake or N/P required, else fuel blocked and `dsgEngineStartBlock` = Yes.
[help: DSGGearbox#DSGGearbox, DSGGearbox#Parameters]. Log tags: `sparkCutSrc` option 12 "DSG" (bit-field, mask 2048);
`dbwTargetSource` value 4 "DSG blip" (plain list) [enum: sparkCutSrc, dbwTargetSource].

## DSG emulation, paddles, gear selector (PQ35 only)

All three groups work only with the PQ35 platform
[help: DSGGearbox#Emulation, DSGGearbox#Paddleshifters, DSGGearbox#Gearselector].

- Emulation (menu: DSG Gearbox / Emulation): `espEmulationEnable` "Modules emulation enable" (default 0) is the master and
  grays the items while 0; the items default to 1: `dsgEmulationABSESP` "ESP / ABS" (brake switch, wheel speeds, brake
  pressure; IDs 0x1a0, 0x5a0, 0x4a0, 0x2a0, 0x4a8, 0x1ac, 0xae, 0x3a0), `dsgEmulationEPS` "Steering wheel angle sensor"
  (angle 0; ID 0x0C2), `dsgEmulationGateway` "Gateway" (IDs 0x320, 0x390, 0x420), `dsgEmulationAirbag` "Air bag" (ID 0x50);
  `dsgEmulationDisableABS2` "Disable ABS 0x5A0" defaults to 0 and has no help text [def: espEmulationEnable,
  dsgEmulationABSESP, dsgEmulationEPS, dsgEmulationGateway, dsgEmulationAirbag, dsgEmulationDisableABS2;
  help: DSGGearbox#Emulation; menu: DSG Gearbox/Emulation].
- Paddle emulation: `dsgEnablePaddleShift`, `dsgPsUpInput` "Paddle UP (TT+) input", `dsgPsDownInput` "Paddle DOWN (TT-)
  input" (list `switchesPaddle`, 75 entries incl. CAN and BT switches); sends upshift/downshift requests on CAN. Not for a car
  that already has a paddle module (CAN bus conflict) [help: DSGGearbox#Paddleshifters; def: dsgPsUpInput;
  enum: switchesPaddle].
- Gear selector emulation `dsgEnableSelectorEmulation`: 0=Do not emulate; 1=Emulate using keypad; 2=Emulate using rotary
  switch [enum: selectorEmulation]. Emulation blocks leaving P without the brake and entering P or R while VSS > 0; the help
  wording on how this applies to the rotary switch is unclear. Rotary switch (`dsgSelectorRotary`, set up in Sensors and
  inputs): positions 0 to 4 = P, R, N, D, S; values above 4 count as 4 (no M position). Keypad (the help recommends it):
  a radio group of 5 keys with key function "DSG selector emulation" (value 199 in `spCANSW`), then `dsgSelectorGear1..6`
  map P, R, N, D, S, M to Key 1..15 (defaults Key 1..6). The state shows in `dsgEmulatedSelectorPos` (P, R, N, D, S)
  [help: DSGGearbox#Gearselector; enum: spCANSW, dsgSelector, keypadKeys; def: dsgSelectorGear1, dsgSelectorGear6].

## DSG log channels (group DSG)

`dsgMode` "DSG mode": 0=UNKNOWN; 2=P; 3=R; 4=N; 5=D; 6=S; 7=M; 8=TT_PL; 9=TT_MI; 10=FAULT [enum: atModeList].
`dsgEmulatedSelectorPos`: 0=P; 1=R; 2=N; 3=D; 4=S [enum: dsgSelector]. `dsgClutchEngaged`: 1=Engaged, 0=Disengaged
[enum: disengagedEngaged].

| Symbol | Name | Type, unit |
| --- | --- | --- |
| `actualTorque` | Engine torque % | sbyte, % |
| `engineTorqueNm` | Engine actual torque | ubyte, Nm (divider -5, see below) |
| `engineTorqueLosses` | Engine torque losses | ubyte, % |
| `dsgTorqueLosses` | DSG torque losses | ubyte, % (divider 2) |
| `dsgLoad` | DSG combined load | ubyte, % (divider 2) |
| `dsgGearboxTorqueRedRqst` | DSG gearbox torque red. request | ubyte, % |
| `dsgBlipTarget` | DSG blip rpm target | word, rpm |
| `dsgMode`, `dsgEmulatedSelectorPos`, `dsgNextGear` | DSG mode, DSG emulated selector pos, DSG next gear | list / list / ubyte:4 |
| `dsgClutchEngaged`, `dsgClutchError` | DSG clutch, DSG clutch error | list, YES/NO |
| `dsgBlip`, `dsgTorqueRed`, `dsgLaunchControl`, `dsgFault`, `dsgShiftUp`, `dsgShiftDown`, `dsgEngineStartBlock` | DSG blip, DSG torque reduction, DSG LC, DSG fault, DSG shift up, DSG shift down, DSG block engine start | YES/NO flags |
| `dsgIgnCorr`, `fuelCorrDSG` | I.DSG correction, F.DSG correction | YES/NO, ignition and fuel correction active |
[logdef: actualTorque, engineTorqueNm, engineTorqueLosses, dsgTorqueLosses, dsgLoad, dsgGearboxTorqueRedRqst,
dsgBlipTarget, dsgMode, dsgNextGear, dsgClutchEngaged, dsgBlip, dsgEngineStartBlock, dsgIgnCorr, fuelCorrDSG;
help: MiscElements#log_DSG]

The log `engineTorqueNm` also has divider -5. Read it as raw x 5 Nm [assumed]: for log channels the negative-divider
rule is supported only by gauge ranges (this one alarms above 100), not by a decoded V3 log [logdef: engineTorqueNm].

## DSG in the Audi R32 base map

`AUDIA3_R32_BUB_FW_3_057_V1` (note: "DQ 250 Gearbox with OEM program", 400 kPa MAP) has `dsgEnable` 11 = DQ250 Audi S3 8P;
`dsgMDNorm` 320 Nm; the highest value in `engineTorqueNm` is raw 0x40, which at x5 is 320 Nm, equal to `dsgMDNorm` (peak
torque = MDI torque). `dsgUseCombinedLoad` 1; Basic upshift reduction with `dsgTrqRedMaxIgnReatrd` raw 20 (10 deg),
`dsgFuelEnrichment` raw 10 (5 %), sustain 80, `dsgNumCutIgnEvents` 6, spark cut min RPM 2000, min TPS raw 30 (15 %),
`dsgBlipTime` 222 ms, blip fuel 5 %, `dsgBlipMaxIgnRetard` raw 40 (20 deg), min DBW 6 %, kickdown on at 91 %, coding file
values 12 / 51 / 11 (the defaults). `espEmulationEnable` 0 (module emulation off; item flags 1), paddle and selector
emulation off. `dsgBlipLevel` every gear row 10, 13, 18, 21, 23 %; `dsgPostBlipLevel` 5, 5, 10, 14, 18 %;
`dsgTorqueLosses` all 0; `dsgTorqueReductionIgn` raw 40 (20 deg) everywhere; `dsgCutReduction` 7 everywhere (unused in
Basic). Values are what ECUMaster shipped for one car, not recommendations [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## Differential control

Menu: Sport / Diff control [menu: Sport/Diff control]. Manages active center differentials driven by a PWM valve (EVO X,
Haldex 2nd generation; a Haldex needs the module modified so the EMU drives the internal solenoid directly). The valve is on
PWM output 1 or 2 (function, output pin and frequency set in the PWM outputs, see [outputs.md](outputs.md)). Control is by
vehicle speed and throttle; three table sets (for example gravel, tarmac, snow), each with acceleration and braking tables
[help: Sport#Diffcontrol]. `diffControlType` "Valve control type" offers one entry only: 0=PWM (EVO X, Haldex 2nd gen)
[enum: diffControlType].

| Parameter | Symbol | Unit | Range | Default |
| --- | --- | --- | --- | --- |
| Enable switch | `diffCtrlEnableInput` | list | switches (95; 255=Always active) | 0 |
| Control input | `diffCtrlCtrlInput` | list | 0=Disable; Rotary switch 1-5; Rotary switch CAN 1-4; Rotary switch BT 1-4; Latching switch 1-4 | 0 |
| Handbrake input | `diffCtrlHandbrakeInput` | list | switches (95) | 0 |
| Disable handbrake when brake pressed | `diffCtrlDisableHandBrakeWhenBrakes` | bool | 0/1 | 0 |
| DC when position 0 | `diffCtrlWhenTableZero` | % | 0..100 | 0 |
| DC when table entry 0% / 100% | `diffCtrlDCFor0` / `diffCtrlDCFor100` | % | 0..100 | 0 / 100 |
| Enable LC fixed DC | `diffCtrlLCEnableFixedDC` | bool | 0/1 | 0 |
| LC fixed DC | `diffCtrlLCFixedDC` | % | 0..100 | 100 |
| Fixed DC sustain time | `diffCtrlLCFixedDCSustain` | s | 0..10 (divider 4) | 1 |
| Pump output | `diffCtrlOilPumpOutput` | list | auxOutputs (17) | 0 |
| Pump ctrl type | `diffCtrlOilPumpCtrlType` | list | 0=Pressure based; 1=Haldex | 0 |
| Oil pressure min / max | `diffCtrlOilPumpPressMin` / `diffCtrlOilPumpPressMax` | bar | 0.125..31.875 (divider 8) | 8 / 13.75 |
| Oil pump timeout | `diffCtrlOilPumpTimeout` | s | 1..50 | 5 |
| Max diff. oil temp. | `diffControlMaxOilTemp` | none given | 0..255 | 120 |
| X axis for DC table | `diffControlXAxis` | list | 0=VSS; 1=Boost | 0 |
| Y axis for DC table | `diffControlYAxis` | list | 0=TPS; 1=TC slip | 0 |
[def: diffCtrlEnableInput, diffCtrlCtrlInput, diffCtrlHandbrakeInput, diffCtrlDisableHandBrakeWhenBrakes,
diffCtrlWhenTableZero, diffCtrlDCFor0, diffCtrlDCFor100, diffCtrlLCEnableFixedDC, diffCtrlLCFixedDC,
diffCtrlLCFixedDCSustain, diffCtrlOilPumpOutput, diffCtrlOilPumpCtrlType, diffCtrlOilPumpPressMin, diffCtrlOilPumpPressMax,
diffCtrlOilPumpTimeout, diffControlMaxOilTemp, diffControlXAxis, diffControlYAxis; enum: rotaryAndMSW,
diffCtrlOilPumpCtrlType]

Tables `diffCtrlDCTbl1Acc` ... `3Acc` ("DC Acc 1".."3") and `diffCtrlDCTbl1Brk` ... `3Brk` ("DC Brk 1".."3"): 8x5,
0..100 %; X axis `diffCtrlVSSBin` default 0 32 64 96 128 160 192 224 km/h, Y axis `diffCtrlTPSBin` default 0 20 40 60 80 %
(divider 10) [def: diffCtrlDCTbl1Acc, diffCtrlVSSBin, diffCtrlTPSBin]. The bin symbols stay VSS and TPS even when the axis
parameters select Boost or TC slip; how the bins are re-labelled is not documented [def: diffControlXAxis].

- Acceleration tables apply when accelerating, braking tables when braking
  [help: Sport#Diffcontrol/DCAcc1, Sport#Diffcontrol/DCBrk1]. Table entry 0 to 100 % maps to the solenoid DC between
  `diffCtrlDCFor0` and `diffCtrlDCFor100` (the help calls them the minimum and maximum DC of the solenoid)
  [help: Sport#Diffcontrol/Parameters]; a linear mapping is [assumed].
- Control input: rotary or latching switch selects the table set. The V3 help says position 1 gives a constant DC ("DC when
  table 1") and positions 2, 3, 4 read the tables, while the `diffCtrlWhenTableZero` item is labelled "DC when position 0"
  and described for position 0, with only three table sets existing. The V2 help gives position 0 = constant DC, positions
  1 to 3 = table sets [help: Sport#Diffcontrol/Parameters; help2: sport_diffcontrolparameters.html]. Test: log
  `difCtrlActiveTable` and `pwmOutputDC` against switch positions.
- Handbrake: with the handbrake switch active the differential is released (V2 help: DC 0 %); the brake-pressed option
  makes the handbrake input ignored while braking [help: Sport#Diffcontrol/Parameters; help2: sport_diffcontrolparameters.html].
- Launch control: with Enable LC fixed DC the solenoid gets LC fixed DC while launch control is active and for the sustain
  time after [help: Sport#Diffcontrol/Parameters].
- Oil pump: Pressure based = on/off with hysteresis (on below Oil pressure min, off above max); Haldex = continuous pump
  control with current limited by PWM. Oil pump timeout: pump on-time limit (V2 help: if the pressure target is not reached
  in time, the controller disables and a check engine code is set). Max diff. oil temp.: above it control is disabled;
  needs the diff oil temperature sensor [help: Sport#Diffcontrol, Sport#Diffcontrol/Parameters;
  help2: sport_diffcontrolparameters.html]. Check engine code "DIFF CTRL" = differential control error (oil pressure pump
  issue) [pdf: guide3 p18]. V2 help: diff control disables the PWM output table because both use the same resources
  [help2: sport_diffcontrolparameters.html].
- Log: `difCtrlActive` "Diff ctrl active", `difCtrlPumpActive` "Diff ctrl oil pump active", `difCtrlPumpError` "Diff. ctrl
  pump error", `difCtrlActiveTable` "Diff ctrl active table" (2 bits), `pwmOutputDC` "PWM1 DC" or `pwm2OutputDC` "PWM2 DC"
  (%), `diffOilTemp` (degC, offset -40), `diffOilPressure` (bar, divider 8); log scaling with an offset is read as raw /
  divider + offset [assumed] [logdef: difCtrlActive, difCtrlPumpActive, difCtrlPumpError, difCtrlActiveTable, pwmOutputDC,
  pwm2OutputDC, diffOilTemp, diffOilPressure; help: MiscElements#log_Diffcontrol].
- Diff. oil bleed (Tools menu): runs the diff pump with the engine off for a short fixed period (example 3 s), then stops
  so the bleed screw can be closed; number of cycles and the off time are set in the window, no auxiliary output assignment
  required [pdf: guide3 p9, p71].
- The help group has two stub items "DC Acc #1" and "DC Brk #1" (edited="0") besides the real "DC Acc 1" / "DC Brk 1"
  [help: Sport#Diffcontrol/DCAcc_1].

## V2 and Classic differences

- DSG, V2 (2_175): menu item "Automatic gearbox" (not "DSG Gearbox") with a `dsgEnable` list of 15 entries (the V3 list
  without 16 and 17: no MQB) [menu2: Automatic gearbox; enum2: dsgTypeList]. No gear-selector keypad option: selector
  emulation is a bool with `dsgSelectorAnalogInput` (analog or CAN analog input) and a "Gear selector cal." table. Extra
  items: "Select N at lowspeed brake" (`dsgAutoNmodeEnable`), "Allow start on P w/o brake" (`dsgAllowStartWhenP`), "Use
  shift RPM tables" with "Up shift target RPM" / "Down shift target RPM" tables by gear (divider -25: file x 25; raw 30..254
  = 750..6350 rpm; defaults raw 200 = 5000 rpm up, 120 = 3000 rpm down). Kickdown is labelled "Kickdown above TPS"
  [def2: dsgEnableSelectorEmulation, dsgSelectorAnalogInput, dsgAutoNmodeEnable, dsgAllowStartWhenP,
  dsgUseGearShiftTables, dsgUpShiftTargetRpm, dsgDownShiftTargetRpm; menu2: Automatic gearbox].
- V2 lacks `dsgUpshiftTqRedStrategy` (the menu has only the "Ign. torque reduction" table, no Cut table and no
  Basic/Advanced switch), `mqbEnableRPMSignal`, `dsgTorqueLosses` and the emulation sub-switches (one `espEmulationEnable`
  "ABS/LWS/GATEWAY/SRS emulation"); the combined-load MAP axis has 4 bins instead of 5 [def2: espEmulationEnable,
  dsgCombinedLoad, dsgTorqueReductionIgn; menu2: Automatic gearbox]. V2 "Engine Torque" in 2_175 is 12x10, sbyte, divider
  -10: file x 10, raw -30..127 = -300..1270 Nm, default raw 20 = 200 Nm (V3: 16x12, ubyte, x 5, default 100 Nm)
  [def2: engineTorqueNm].
- V2 has no help page for the automatic gearbox. V2 log names use "AT" (AT clutch, AT blip, AT mode, AT shift up) where V3
  says "DSG"; V2 `atModeList` FAULT = 15 against V3 10 [logdef2: dsgClutchEngaged, dsgMode; enum2: atModeList]. The V2
  log has no `engineTorqueLosses`, `dsgEmulatedSelectorPos` or `dsgEngineStartBlock`; it has `dsgLoad`, `dsgTorqueLosses`,
  `dsgBlipTarget`, `dsgLaunchControl` and `dsgBlipActive` (userName "D7", group Debug)
  [logdef2: dsgBlipActive, dsgLoad, dsgBlipTarget].
- Diff control V2: the PWM-mode symbols exist, plus `diffControlType` 1=STEPPER MOTOR (Haldex 1st gen), `diffCtrlCtrlType`
  0=Multistate / 1=Rotary switch with a "Rotary cal." table, and `diffCtrlBrakeInput`; the enable, control and brake inputs
  use V2 analog-input lists; no X/Y axis choice (VSS/TPS only); `diffCtrlTPSBin` is ubyte, divider 2, width 5 but six
  default values. Names differ: "DC when table #0", tables "DC Acc #1" (V3 "DC Acc 1") [def2: diffControlType,
  diffCtrlCtrlType, diffCtrlRotarySwitchCal, diffCtrlBrakeInput, diffCtrlCtrlInput, diffCtrlTPSBin; enum2: diffControlType,
  diffCtrlCtrlType; menu2: Sport/Diff control]. V2 help: base PWM frequency 200 Hz, aux 3 to 6 or H-bridge outputs
  [help2: sport_diffcontrolparameters.html].
- Classic (1_227): no DSG and no diff control; the definition has no `dsg...` or `diffCtrl...` symbols and Sport has no
  Diff control item [menu1: Sport].

## Flaws to look for

- `dsgEnable` set but `dsgMDNorm` left at 400 while `engineTorqueNm` peaks at another value: on PQ35 the torque percentage
  sent is wrong (help: MDI torque = maximum engine torque); jerks, clutch slip, bad adaptation. The R32 map keeps MDI torque
  equal to the table peak [help: DSGGearbox#Parameters; maps: AUDIA3_R32_BUB_FW_3_057_V1].
- `engineTorqueNm` left at the default 100 Nm (raw 20) everywhere [def: engineTorqueNm].
- `engineTorqueNm` read with the divider dividing (raw 64 taken as 12.8 Nm): torque off by a factor of 25 [def: engineTorqueNm].
- `dsgUseCombinedLoad` 1 with Alpha-N fueling: the help ties the combined-load axis to speed density
  [help: DSGGearbox#Combinedload].
- `dsgUpshiftTqRedStrategy` 0 (Basic) while the Ign./Cut torque reduction tables were edited: the tables are unused
  [help: DSGGearbox#Parameters].
- `dsgEnable` 15 or 17 with coding fields at defaults (12, 51, 11) never decoded from the car; MQB with
  `mqbEnableRPMSignal` 0 (gearbox emergency mode); `mqbEnableRPMSignal` 1 together with an electronic wastegate (EWG
  support is disabled) [def: dsgCCCanVer; help: DSGGearbox#Parameters, DSGGearbox#DSGGearbox].
- `dsgEnable` non-zero and the brake switch not CAN-sourced (MQB) or not wired: wrong brake status; `dsgEngineStartBlock`
  = Yes at cranking in a log means fuel was blocked [help: DSGGearbox#DSGGearbox].
- Emulation items set while `espEmulationEnable` 0 (they are grayed); emulation on a car whose ESP/ABS, gateway or airbag
  still talk on the bus (duplicate IDs) [menu: DSG Gearbox/Emulation; help: DSGGearbox#Emulation].
- DSG paddle, selector or module emulation on an MQB type: the help says these work only on PQ35
  [help: DSGGearbox#Emulation, DSGGearbox#Paddleshifters, DSGGearbox#Gearselector].
- `dsgEnablePaddleShift` 1 while the car has its own paddle module [help: DSGGearbox#Paddleshifters].
- Diff: `diffCtrlOilPumpOutput` None with Pressure based pump control; Oil pressure min above max; Max diff. oil temp. with no
  diff oil temperature sensor; enable switch None (never enabled) [def: diffCtrlOilPumpOutput, diffCtrlOilPumpPressMin,
  diffControlMaxOilTemp; help: Sport#Diffcontrol/Parameters].
- A VIN is not in the project: do not report it missing [pdf: guide3 p71].

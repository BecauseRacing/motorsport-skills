# EMU Black: variable valve timing (VVT, Double Vanos, VTEC)
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Overview and where things live
- Cam inputs and position measurement
- Control types and solenoid outputs
- CAM parameters
- Target tables
- PID
- Configuration procedure as the vendor documents it
- Two-cam, V-engine and Double Vanos setups
- VTEC control
- Log channels and statuses
- Base maps and presets
- V2 and Classic differences
- Flaws to look for

## Overview and where things live

- Menu `VVT` holds everything: `VTEC Control` block, group `CAM 1` (blocks `Parameters`, `PID`, tables `CAM1 angle 1`,
  `CAM1 angle 2`), group `CAM 2` (same), log group `VVT` [menu: VVT].
- Up to two cams are phased (cam 1 and cam 2), each with its own sensor, solenoid output(s), PID and target table.
  Spec sheet: VVT "up to 2" [help: VVT#VVT; pdf: manual-black p5].
- The VTEC on/off strategy (a switched valve-lift or cam profile solenoid) is in the same menu, not under Outputs; its
  output is chosen in `VVT/VTEC Control/VTEC output` from the same output list [menu: VVT/VTEC Control; def: vtecOutput].
- The cam position sensor patterns (CAM1 and CAM2 inputs) are configured in the trigger section, not here: see
  [trigger.md](trigger.md). Table switching of the cam tables is under `Tables switching`: see [functions.md](functions.md)
  and [ignition.md](ignition.md) for the same mechanism on ignition tables.

## Cam inputs and position measurement

- Position sensors are on the `CAM1` and/or `CAM2` inputs. VVT for cam 1 needs a working CAM1 pattern and for cam 2
  the CAM2 pattern (`Do not use` for CAM2 means no cam 2 angle) [help: VVT#VVT; enum: cam2Types2].
- `CAM2` pattern choices (`cam2Pattern`): `Do not use` 0, `Primary teeth window` 1, `Mazda MX5 3 teeth` 2, `Honda F20C second
  CAM (fast start)` 3, `1JZ, 2JZ second CAM (fast start)` 4, `Audi trigger CAM` 5 [enum: cam2Types2]. CAM1 pattern list
  `secTrigerPattern` includes `2JZ VVTi` 8, `1UZ-FE VVTi` 16, `3UZ-FE VVTi` 9 [enum: secTrigerPattern].
- Cam angle log channels `VVT CAM1 angle` and `VVT CAM2 angle` are the angle of the cam relative to the crankshaft,
  stored sword, raw / 2 (0.5 deg steps), unit deg [help: VVT#logGroup_VVT; logdef: cam1Angle, cam2Angle].
- `CAM1 signal present` and `CAM2 signal present` channels tell whether the cam signal is seen [logdef: camSyncPresent, cam2Present].
- The Scope (F5) shows primary, CAM1 and CAM2 pulses and the cam offsets and is the documented aid for VVTi setup
  [pdf: guide3 p52, p56; help: VVT#VVT].

## Control types and solenoid outputs

`Control type` (`vvtCam1ControlType`, `vvtCam2ControlType`), default 0 [def: vvtCam1ControlType; enum: vvtControlType]:

| Stored | Text | Meaning |
| --- | --- | --- |
| 0 | None | VVT control of this cam off |
| 1 | VVTi | one solenoid, PWM duty moves the cam either way around the steady position |
| 2 | Double Vanos | two solenoids on one cam |

[help: VVT#CAM1/Parameters]. Rules: `None` greys both output fields; `VVTi` enables `Solenoid output 1` only; `Double
Vanos` enables output 1 and 2 [menu: VVT/CAM 1/Parameters].

- Output fields: `Solenoid output 1` (`vvtCam1Output1`), `Solenoid output 2` (`vvtCam1Output2`, the second Double
  Vanos solenoid), `Invert output` (`vvtCam1InvertOutput`) [def: vvtCam1Output1, vvtCam1Output2, vvtCam1InvertOutput].
- Output choices (list `auxOutputs`): `None` 0; `Aux 1 (5A, G21)` 1; `Aux 2 (5A, G13)` 2; `Aux 3 (5A, G5)` 3;
  `Aux 4 (5A, G20)` 4; `Aux 5 (5A, G12)` 5; `Aux 6 (5A, G4)` 6; `Injector 1 (5A, G7)` 7; `Injector 2 (5A, G15)` 8;
  `Injector 3 (5A, G23)` 9; `Injector 4 (5A, G6)` 10; `Injector 5 (5A, G14)` 11; `Injector 6 (5A, G22)` 12;
  `HBRIDGE1 A (6A, G2)` 13; `HBRIDGE1 B (6A, G10)` 14; `HBRIDGE2 A (6A, G3)` 15; `HBRIDGE2 B (6A, G11)` 16
  [enum: auxOutputs]. The symbol bounds in the definition (0..2) are stale: the list has 17 entries [def: vvtCam1Output1].
- Low-side outputs (`INJ`, `AUX`) have no built-in flyback diodes on `INJ` and `AUX1`/`AUX2`: external diodes are
  required for VVT solenoids there [help: VVT#VVT]. V2 help states `AUX3` to `AUX6` and the H-bridges have built-in
  flyback [help2: vvt_solenoid_wiring.html].
- H-bridge outputs drive high-side (+12 V) solenoids, the usual case for OEM Double Vanos and VTEC solenoids
  [help: VVT#VVT, VVT#VTECControl; help2: vvt_solenoid_wiring.html].

## CAM parameters

Menu `VVT/CAM 1/Parameters` and `VVT/CAM 2/Parameters`; the variable name has `Cam1` or `Cam2` in place of `CamN`
[menu: VVT/CAM 1/Parameters].

| Display name | Variable | Raw / displayed | Default | Bounds | Meaning |
| --- | --- | --- | --- | --- | --- |
| CAM offset | `vvtCamNTriggerOffset` | deg (word) | 0 | 0..800 | Offset that makes the cam angle read 0 with the solenoid unpowered |
| Maximum retard/advance | `vvtCamNMaxAdvance` | deg | 30 | 0..60 | Largest cam move allowed |
| Control type | `vvtCamNControlType` | list | None | | see above |
| Solenoid output 1, 2, Invert output | see above | | None | | |
| Output frequency | `vvtCamNOutputFrequency` | raw / 2, Hz | raw 200 = 100 Hz | raw 25..800 | PWM frequency |
| Min solenoid DC | `vvt1MinDC`, `vvt2MinDC` | % | 20 | 1..90 | Lower clamp of the PWM duty |
| Max solenoid DC | `vvt1MaxDC`, `vvt2MaxDC` | % | 80 | 10..100 | Upper clamp of the PWM duty |
| Override DC | `vvtCamNOverride` | bool | 0 | | Forces the duty |
| Overriden DC | `vvtCamNDCOverridedDC` | % | 0 | 0..100 | Duty used when Override DC is on; Min/Max DC ignored |
| Override target | `vvtCamNOverrideTarget` | bool | 0 | | Forces a cam angle target |
| Overriden target | `vvtCamNDCOverridedTarget` | raw / 2, deg | 0 | raw -100..100 | Target used when override target is on |
| Steady pos DC | `vvtCamNSteadyPosDC` | % | 50 | 20..80 | Duty at which the cam holds still (direction reverses) |
| Higher DC | `vvtCamNdirection` | list | 0 | | `increases cam angle` 0, `decreases cam angle` 1 |
| Min coolant temp | `vvtCamNMinCoolantTemp` | deg C (sbyte) | 70 | -40..90 | Below this the strategy is inactive |
| Min RPM | `vvtCamNMinRPM` | rpm | 1500 | 400..20000 | Below this the strategy is inactive |
| Min oil temp | `vvtCamNMinOilTemp` | deg C (sbyte) | -40 | -40..120 | Oil temperature gate; help text empty |
| Start delay | `vvtCAMNCtrlDelay` | s | 0 | 0..30 | Time after cranking ends before the strategy starts |
| Use angle tbl. from CAM 1 | `vvtiUseTableFromCAM1` | bool | 0 | | CAM 2 group only |

[def: vvtCam1TriggerOffset, vvtCam1MaxAdvance, vvtCam1OutputFrequency, vvt1MinDC, vvt1MaxDC, vvtCam1Override,
vvtCam1DCOverridedDC, vvtCam1OverrideTarget, vvtCam1DCOverridedTarget, vvtCam1SteadyPosDC, vvtCam1direction,
vvtCam1MinCoolantTemp, vvtCam1MinRPM, vvtCam1MinOilTemp, vvtCAM1CtrlDelay, vvtiUseTableFromCAM1; enum: vvtCamDirection;
help: VVT#CAM1/Parameters]

- Frequency is displayed raw / 2: a project file value 400 is 200 Hz; min/max are file values too, so 12.5..400 Hz
  [def: vvtCam1OutputFrequency; maps: AUDIA3_R32_BUB_FW_3_057_V1].
- `Overriden DC` replaces both clamps while `Override DC` is on; `Override target` is not described in the V3 help
  (fields have empty descriptions) and the matching status is `Active - Target override` [help: VVT#CAM1/Parameters;
  enum: vvtStatus].
- `Min oil temp`: the source is presumably the oil temperature sensor ([sensors.md](sensors.md)) [assumed]. No status text
  for "below oil temp" exists in the status list, so a block from this gate is not distinguishable in `VVT CAMn
  status`: not documented. Test: raise `Min oil temp` above the real value and read the status.
- Min/Max solenoid DC clamp the PID output around Steady pos DC; hold duty is `Steady pos DC` (there is no separate
  hold-duty setting) [help: VVT#CAM1/PID].
- In the V3 help the Double Vanos section gives no steady duty rule. V2 help says it should be 50 % for Double Vanos
  [help2: vvt_cam_1parameters.html].

## Target tables

Four tables: `CAM1 angle 1`, `CAM1 angle 2`, `CAM2 angle 1`, `CAM2 angle 2` (`cam1AdvTbl`, `cam1AdvTblB`, `cam2AdvTbl`,
`cam2AdvTblB`) [menu: VVT/CAM 1; def: cam1AdvTbl, cam1AdvTblB, cam2AdvTbl, cam2AdvTblB].

- Size 10 x 10, sbyte, unit deg, raw / 2 (0.5 deg steps), range -60 to 60 deg (raw -120..120), default 0 [def: cam1AdvTbl].
  This shape holds from definition 3_023; 3_000 to 3_022 use 12 x 12 on `mapBins8` x `rpmBins8`, and cam 2 has its own
  RPM axis only from 3_026 (3_023 to 3_025 share `vvtiRpmBins10`). Name the version before reading an older `.emub3`.
- X axis: MAP sensor, kPa, 10 bins `vvtiMapBins10` (default 20, 43, 65, 88, 111, 134, 156, 179, 202, 225 kPa)
  [help: VVT#CAM1/CAM1angle1; def: vvtiMapBins10]. Absolute MAP, as bins reach 225 kPa [def: vvtiMapBins10].
- Y axis: RPM, 10 bins. Cam 1 uses `vvtiRpmBins10` (default 500, 1000, 1500, 2000, 2500, 3000, 4000, 5000, 6000, 7000
  rpm); cam 2 uses its own `vvtiRpmBins10_2` (same default) [def: vvtiRpmBins10, vvtiRpmBins10_2]. `data` runs along X first.
- A TPS bin set `vvtiTPSBins10` (0 to 100 %) exists in the definition and the draft help item mentions throttle position
  as a selectable X axis, but no variable selects it and the checked help item says X = MAP only [def: vvtiTPSBins10;
  help: VVT#CAM_1/CAM1angle_1, VVT#CAM1/CAM1angle1]. Not documented how or whether the client offers it.
- Table 1 vs table 2: `Tables switching` > `Switch CAM 1 tables` / `Switch CAM 2 tables` (`tblsCAM1`, `tblsCAM2`) picks the
  table from a switch, user switch, function (`Fn 1..12`), or `VTEC` (254); default `None` 0 uses table 1
  [enum: switchesTbl; menu: Tables switching; def: tblsCAM1]. Current table: `VVT CAM1 table index`, `VVT CAM2
  table index`: `Table 1` 0, `Table 2` 1 [logdef: cam1Idx; enum: tableIdx].
- `Use angle tbl. from CAM 1` (cam 2 group) lets cam 2 follow `CAM1 angle` tables, for V engines with two intake
  cams [help: VVT#CAM1/Parameters].
- Sign: the target is the cam angle relative to the crank [help: VVT#logGroup_VVT]. `Maximum retard/advance` is the
  largest cam angle; that it clips the target is [assumed] [help: VVT#CAM1/Parameters]. The help never says which sign
  is advance. Base map Audi R32: table 1 for cam 1 holds 0 to +36.5 deg, table 1 for cam 2 holds 0 to -18 deg, with `Higher DC` 0 for cam 1 and 1 for cam 2
  [maps: AUDIA3_R32_BUB_FW_3_057_V1]. So sign and cam role are per project; the log channel `VVT CAMn angle` is in the
  same sign as the table. Test: move the cam by override and see the angle channel.

## PID

Menu `VVT/CAM 1/PID` and `VVT/CAM 2/PID` [menu: VVT/CAM 1/PID].

| Display name | Variable | Scale and unit | Default | Bounds (raw) |
| --- | --- | --- | --- | --- |
| Proportional gain | `vvtCamNKP` | raw / 1024, %/deg | 1024 (1.0) | 0..50000 |
| Integral gain | `vvtCamNKI` | raw / 1024, %/(deg*s) | 0 | 0..50000 |
| Derivative gain | `vvtCamNKD` | raw / 1024, %/(deg/s) | 0 | 0..50000 |
| Integral term limit min | `vvtCamNIntegralLimitMin` | % | -5 (cam 1), -20 (cam 2) | -100..0 |
| Integral term limit max | `vvtCamNIntegralLimitMax` | % | 5 (cam 1), 20 (cam 2) | 0..100 |
| Output min | `vvtCamNtOutputMin` | % (variable name has the typo `tOutputMin`) | -15 | -100..0 |
| Output max | `vvtCamNOutputMax` | % | 15 | 0..100 |
| Deadband | `vvtCamNDeadband` | raw / 2, deg | raw 1 = 0.5 deg | raw 0..5 |

[def: vvtCam1KP, vvtCam1KI, vvtCam1KD, vvtCam1IntegralLimitMin, vvtCam1IntegralLimitMax, vvtCam1tOutputMin,
vvtCam1OutputMax, vvtCam1Deadband, vvtCam2IntegralLimitMin]

- The PID modifies `Steady pos DC` to make the solenoid duty; Min/Max solenoid DC bound the duty [help: VVT#CAM1/PID,
  VVT#CAM1/Parameters]. The help text of Output min/max copies the integral-limit sentence, so what they clamp (the
  PID sum added to Steady pos DC is the likely reading) is not documented.
- No update while |error| <= Deadband [help: VVT#CAM1/PID].
- Vendor guidance: most VVT systems need mainly the proportional term; set the PID with RPM above 2000 for oil
  pressure [help: VVT#VVT]. The monitor `Other` > `PID monitor` > `PID controller` (`pidDebug`) can select `vvtCam1`
  (7) or `vvtCam2` (8) and logs `Monitored P term`, `Monitored I term`, `Monitored D term` (sword, raw / 256) [enum: pidDebug;
  menu: Other/PID monitor; logdef: pidPTerm, pidITerm, pidDTerm].
- Base map Audi: KP 1536 (1.5) and 2048 (2.0), KI 512 (0.5), KD 0, output +-20 and +-15 [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## Configuration procedure as the vendor documents it

[help: VVT#VVT]

1. Configure the CAM1 and CAM2 patterns in the trigger section first ([trigger.md](trigger.md)).
2. Start the engine with solenoids unpowered. Read the cam offsets from the scope; they should equal the log channels
   `VVT CAM1 angle` and `VVT CAM2 angle`. Enter them in `CAM offset` so the angle channel reads 0.
3. Select `Override DC` and change `Overriden DC` to find the duty at which the cam changes direction (watch the angle
   channel). That value is `Steady pos DC`. If more duty increases the angle set `Higher DC` to `increases cam angle`,
   otherwise `decreases cam angle`. Check the angle is right over the whole range and ignition stays clean (a wrong cam
   trigger setup shows as ignition problems). Keep RPM high enough during this; moving the cam can stall the engine
   at low rpm.
4. Set the PID (RPM above 2000), then the angle tables.
5. `VVT CAMn status` shows the strategy state during setup.

## Two-cam, V-engine and Double Vanos setups

- Two variable cams (for example VVT-i intake and exhaust): do not put both solenoids on one H-bridge, they interfere.
  Use low-side outputs (`INJ`, `AUX`) with external flyback diodes, or one solenoid on `H-Bridge 1` and one on `H-Bridge 2`
  [help: VVT#VVT].
- BMW Dual VANOS: supported through the built-in H-bridges, an external low-side to high-side module, or by changing
  solenoid wiring and removing protective diodes. The help example puts the Double Vanos solenoids on `H-Bridge 2`
  [help: VVT#VVT]. Per cam: `Control type` `Double Vanos`, `Solenoid output 1` and `2`.
- V engines with two intake cams: `Use angle tbl. from CAM 1` on cam 2 lets one table drive both [help: VVT#CAM1/Parameters].
- Trigger presets with cam offsets exist for BMW and other engines (see Base maps and presets).

## VTEC control

Block `VVT/VTEC Control` drives an on/off output (typically an H-bridge, 12 V high side) from two condition sets
[help: VVT#VTECControl; menu: VVT/VTEC Control].

- The output is active when all the conditions of either set 1 or set 2 are true [help: VVT#VTECControl]. Each set has
  RPM Min/Max/Hist, MAP Min/Max/Hist, TPS Min/Max/Hist, VSS Min and VSS Hist (no VSS max).
- Defaults: RPM 5000 to 7500 (500..20000), hysteresis 300 (50..1000); MAP 50 to 115 kPa (min 5..400, max 20..400),
  hysteresis 10 (1..50); TPS 50 to 100 %, hysteresis 50 (5..50); VSS min 0 km/h (0..500), hysteresis 5 (1..100) [def:
  vtecRPMMin1, vtecRPMMax1, vtecRPMHist1, vtecMAPMin1, vtecMAPMax1, vtecMAPHist1, vtecTPSMin1, vtecTPSMax1,
  vtecTPSHist1, vtecVSSMin1, vtecVSSHist1].
- Hysteresis: how far below Min or above Max the value must move to turn the output off [help: VVT#VTECControl].
- Other fields: `VTEC output` (list `auxOutputs`, default `None`), `Invert output` (also useful for testing),
  `Always active above RPM` (`vtecRPMAboveVTECAlwaysOn`, default 15000, regardless of other conditions), `VTEC Off
  Delay` (`vtecOffDelay`, ms, 0..5000, default 0), `Min. oil temperature` (`vtecMinOilTemp`, deg C, default -40) [def:
  vtecOutput, vtecInvertOutput, vtecRPMAboveVTECAlwaysOn, vtecOffDelay, vtecMinOilTemp].
- Table switching on VTEC: choose `VTEC` as the switch in `Tables switching` (value 254 in the switch lists) to change VE,
  ignition or cam tables when the VTEC output is on [help: VVT#VTECControl, Ignition#Ign_tables; enum: switchesTbl,
  switchesTblFF]. Channel `VTEC active` (yes/no) shows the output state [logdef: vtecOn].

## Log channels and statuses

Group `VVT` [logdef: VVT]. All on the log frame; scaling from the log definition.

| User name | Variable | Storage, scale | Notes |
| --- | --- | --- | --- |
| VVT CAM1 angle / CAM2 angle | `cam1Angle`, `cam2Angle` | sword, /2, deg | measured |
| VVT CAM1 angle target / CAM2 angle target | `cam1AngleTarget`, `cam2AngleTarget` | sword, /2, deg | from table, or override target |
| VVT CAM1 solenoid DC / CAM2 solenoid DC | `cam1ValveDC`, `cam2ValveDC` | ubyte, %, whole percent | commanded duty |
| VVT CAM1 status / VVT CAM 2 status | `vvt1Status`, `vvt2Status` | 3-bit enum | below |
| VVT CAM1 table index / CAM2 table index | `cam1Idx`, `cam2Idx` | bool | Table 1 or Table 2 |
| VTEC active | `vtecOn` | bool | |

[logdef: cam1Angle, cam1AngleTarget, cam1ValveDC, vvt1Status, vvt2Status, cam1Idx, vtecOn; help: VVT#logGroup_VVT]

Status values (`vvtStatus`): `Disabled` 0, `Inactive - start delay` 1, `Inactive - below RPM` 2, `Inactive - below CLT` 3,
`Active - DC override` 4, `Active` 5, `Active - Target override` 6 [enum: vvtStatus; help: VVT#VVT]. The help lists
the first six only; value 6 appears in the log definition only.

Preset `VVT` in the log definition holds angle, target, DC and status channels for both cams [logdef: VVT].
The `Active` status means the PID is working; `Active - DC override` means the duty is forced [help: VVT#VVT].
A log read for tuning ([assumed]): target minus angle over time, DC against `Steady pos DC`, status stays 5. A DC
pinned at Min or Max DC with an error points at the clamp or the direction.

## Base maps and presets

- Audi A3 R32 (BUB, 3.057): cam 1 and cam 2 both `VVTi`; cam 1 output `Aux 2`, cam 2 output `Aux 1`; frequency raw
  400 (200 Hz); Steady DC 35 and 27; Min/Max DC 20 and 60; min CLT 30 deg C, min RPM 1200; offsets 447 and 141;
  `Higher DC` cam 1 = 0, cam 2 = 1; VTEC output `None`; table 2 for cam 1 is all zero [maps: AUDIA3_R32_BUB_FW_3_057_V1].
  The client also ships `AUDIA3_R32_BUB_FW_3_047_V1`, an encrypted zip that cannot be read [client: Base maps].
- Trigger wizard presets that carry cam offsets, `vvtCam1TriggerOffset` / `vvtCam2TriggerOffset` [client: XML/triggers]:

| Preset | Cam 1 offset | Cam 2 offset |
| --- | --- | --- |
| 2JZ VVTI | 414 | not set |
| BMW E36 M52B20 | 0 | 0 |
| BMW E46 N42B18 | 409 | 315 |
| BWM E46 M54B30 | 278 | 136 |
| FORD FOCUS MK2 ST225 B5254 | 370 | 89 |
| LEXUS IS200 1G-FE | 406 | 0 |
| LOTUS ELISE CUP 2ZR-FE | 413 | 531 |
| MAZDA MX-5 NC | 517 | 0 |
| NISSAN VQ35 | 409 | 315 |
| VW R32 BUB BFH | 447 | 141 |

- The M52B20 preset stores 0 for both offsets; whether that is a measured value or a placeholder is not stated
  [client: XML/triggers].
- The `2JZ VVTI` preset uses CAM1 pattern `2JZ VVTi` (8) and CAM2 `Do not use`; the V3 change log lists `2JZ VVTi`
  added to the trigger wizard (3.061) and the CAM decoder tooth range changed in 3.060 and restored in 3.061
  [client: XML/triggers; pdf: changelog3 p1].

## V2 and Classic differences

V2 (2.175) and Classic (1.227) menu `VVT` exists in both, with the same overall layout [menu2: VVT; menu1: VVT].

| Topic | V3 | V2 | Classic |
| --- | --- | --- | --- |
| Group names | `CAM 1`, `CAM 2` | `CAM #1`, `CAM #2`; tables `CAM1 angle #1` etc. [menu2: VVT] | `CAM 1 Control`, `CAM 2 Control` blocks [menu1: VVT] |
| Min/Max solenoid DC | `vvt1MinDC`/`vvt1MaxDC` default 20 / 80 | `vvtCam1MinDC`/`MaxDC` default 30 / 70, bounds 5..90 / 15..90 [def2: vvtCam1MinDC, vvtCam1MaxDC] | same as V2 [def1: vvtCam1MinDC, vvtCam1MaxDC] |
| PID | KP/KI/KD in %/deg style, raw / 1024; limits min/max; Output min/max | `kP` raw/2, `kI` raw/4, `kD` raw/4, single `Integral limit` (default 5), no output min/max [def2: vvtCam1PTerm, vvtCam1ITerm, vvtCam1DTerm, vvtCam1IntegralLimit] | same as V2 [def1: vvtCam1PTerm] |
| Deadband | raw / 2 deg, default 1, 0..5 | raw / 2 deg, default 0, 0..20 [def2: vvtCam1Deadband] | same [def1: vvtCam1Deadband] |
| Override DC / target, Min oil temp | present | absent: only `Steady pos DC`, `Max DC`, `Min DC` [menu2: VVT/CAM #1] | absent [menu1: VVT] |
| Invert output | present | present [def2: vvtCam1InvertOutput] | absent in the menu [menu1: VVT] |
| Min coolant temp | -40..90 | -30..90 [def2: vvtCam1MinCoolantTemp] | -30..90 [def1: vvtCam1MinCoolantTemp] |
| Table | 10 x 10 (`vvtiMapBins10` x `vvtiRpmBins10`) | 12 x 12 on `mapBins8` x `rpmBins8` (12 bins each); one shared RPM axis for both cams [def2: cam1AdvTbl, mapBins8, rpmBins8] | 12 x 12 from 1_007; 8 x 8 in 0_994 to 1_006 [def1: cam1AdvTbl, mapBins8] |
| Table switching | `Switch CAM 1 tables` list incl. VTEC | bool `tblSwitchVVT1`, `tblSwitchVVT2` (menu `Switch CAM#1 Table`) plus `VTEC override VE table switch` (`tblSwitchVtecVeOverride`) [def2: tblSwitchVVT1, tblSwitchVtecVeOverride] | bool `tblSwitchVVT1/2` [def1: tblSwitchVVT1] |
| VTEC conditions | same sets; plus `Min. oil temperature` | same sets, no oil temperature [menu2: VVT/VTEC Control] | same sets; `RPM Min/Max` bounds to 18000, TPS Hist 2 default 100 [def1: vtecRPMMin1, vtecTPSHist2] |
| Log | `VVT CAMn status`, `table index`, `VVT` labels | `CAM1 angle`, `CAM1 angle target`, `CAM1 valve DC`, `VTEC Active`; no status or table-index channel [logdef2: cam1Angle, cam1AngleTarget, cam1ValveDC, vtecOn] | same four [logdef1: cam1Angle, cam1ValveDC, vtecOn] |
| Solenoid wiring note | INJ and AUX1/AUX2 need external diode | same, `AUX3..6` and H-bridges have flyback [help2: vvt_solenoid_wiring.html] | diode always required; Double Vanos solenoids are high side, EMU switches low side, so the connector diodes must be reversed [help1: vvt_solenoid_wiring.html] |
| Steady pos DC for Double Vanos | not stated | "should be 50%" [help2: vvt_cam_1parameters.html] | same 50 % rule [help1: vvt_CAM1Control.html] |

- The V2 secondary trigger list `secTrigerType` (V3 name `secTrigerPattern`) names VVT patterns differently
  (`2JZ VVT 3 teeth` 4, `1UZ-fe vvt-i` 22, `3UZ-fe vvt-i` 14, `Subaru EJ20 vvt 3 cam sensors` 18) [enum2:
  secTrigerType]. A V2 to V3 migration of cam tables must resample 12 x 12 to 10 x 10 and map duty clamp defaults:
  [migration-v2-v3.md](migration-v2-v3.md).
- V2 and Classic help: in Double Vanos each solenoid moves the cam in one direction [help2: vvt_cam_1parameters.html;
  help1: vvt_CAM1Control.html].
- V2 and Classic PID gains are not numerically comparable with V3: V2 `kP` raw 8 shows 4.0, V3 `kP` raw 1024 shows 1.0
  with a different unit [def2: vvtCam1PTerm; def: vvtCam1KP]. Do not copy numbers across; re-tune.

## Flaws to look for

- `Control type` None while an output and table are filled: strategy off [def: vvtCam1ControlType].
- `CAM offset` left 0 (or the preset value) with `VVT CAMn angle` not near 0 at rest: offset not calibrated [help: VVT#VVT].
- `Steady pos DC` at the default 50 without a measured value; or `Higher DC` wrong: angle moves away from target and
  `VVT CAMn solenoid DC` pins at Min or Max DC [help: VVT#VVT].
- Both solenoids of a two-cam engine on the same H-bridge, or a solenoid on `INJ` / `AUX1` / `AUX2` without flyback
  diode [help: VVT#VVT].
- Table targets beyond `Maximum retard/advance` (30 default): probably clipped [assumed] [def: vvtCam1MaxAdvance].
- Target tables left at 0 in table 2 while `Switch CAM n tables` selects a switch that is on: cam goes to 0 [def: cam1AdvTblB].
- `Min RPM` above the idle speed: status `Inactive - below RPM` at idle is normal; above cruise RPM means VVT never runs [enum: vvtStatus].
- Large `Start delay` or low `Min coolant temp` gate vs actual warm-up in a log: status `Inactive - start delay` / `Inactive - below CLT`.
- PID `Integral gain` high with a low integral limit has little effect; a high limit with deadband 0 invites hunting
  [assumed] [def: vvtCam1KI, vvtCam1IntegralLimitMax].
- `Override DC` or `Override target` still on in a delivered project: status `Active - DC override` / `Active - Target override` [enum: vvtStatus].
- VTEC set 1 edited but set 2 left at defaults: set 2 defaults equal set 1 defaults (RPM 5000..7500, MAP 50..115 kPa,
  TPS 50..100 %) and either set turns the output on [def: vtecRPMMin2, vtecMAPMin2; help: VVT#VTECControl].
- V2 `kP`/`kI` values carried into V3 without conversion [def2: vvtCam1PTerm].

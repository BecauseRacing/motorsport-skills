# EMU Black: other strategies, timers, table switching and output tools

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Other: delayed turn off, buzzer, start/stop, dyno, debug, PID monitor, project comment
- Timers
- Tables switching
- Output tools and User names
- V2 and Classic differences
- Flaws to look for

Physical outputs, fan, pump, PWM and the output lists are in [outputs.md](outputs.md). User functions (Fn 1 to Fn 12) that
trigger timers and switch tables are in [functions.md](functions.md). Cruise control (menu Other) is in [dbw-cruise.md](dbw-cruise.md).

## Other: delayed turn off, buzzer, start/stop, dyno, debug, PID monitor, project comment

All under menu Other [menu: Other]. Help `Other.xml` also repeats Tables switching items with empty parameter texts; the real text is
in Tablesswitching.xml [help: Other#Tablesswitching/Parameters; help: Tablesswitching#Parameters].

**Delayed turn off** [help: Other#Delayedturnoff]: keeps the ECU powered after ignition-off, for an electric water pump relay
or the fan. It drops the hold if system voltage falls below 10 V. Wiring: Battery +12 V direct to the battery, Ignition +12 V
to the key switch.
- `Enable` (`dtoEnable`, 0), `Minimum time to turn off` (`dtoMinTime`, 1 s, 0..60), `Turn off condition` (`dtoTurnOffCondition`,
  list `timerTrigger`: "None" 0, "Fn 1".."Fn 12" = 1..12): power hold continues while the function is true [def: dtoEnable,
  dtoMinTime, dtoTurnOffCondition; enum: timerTrigger]. ECU State log value 5 = "DELAYED TURN OFF" [help: Functions#Fn1].

**Internal buzzer** [help: Other#Internalbuzzer]: `Enable buzzer on startup` (`enableBuzzerOnStartup`, default 1), `Enable buzzer
on make permanent` (`enableBuzzerOnMkPerm`, 0; the F2 key), `Enable buzzer with function` (`buzzerFunction`, list
`outputsOnlyFunctions`: "None" 0, "Fn 1".."Fn 12" = 1..12; buzzer sounds while the function is 1) [def: enableBuzzerOnStartup, enableBuzzerOnMkPerm, buzzerFunction].

**Start/Stop switch** [help: Other#StartStopswitch]: starts and stops the engine from buttons; a starter relay goes on an
output.
- `Enable start switch` (`startSwitchEnable`, 0), `Start switch input` (`startInput`, `switches`), `Starter output`
  (`starterOutput`, `auxOutputsCanDash`), `Autostart time` (`autoStartTime`, divider 50, s, 0..5.1 s; 0 = relay on while the
  button is held or until the EMU leaves cranking, otherwise for that time), `Start delay` (`startDelay`, divider 100, s, 0..2 s),
  `Enable stop switch` (`stopSwitchEnable`, 0), `Stop switch input` (`stopInput`), `Stop switch timeout` (`stopSwitchTimeout`,
  divider 50, default raw 5 = 0.1 s, 0..4 s, hold time that prevents accidental stops) [def: startSwitchEnable, startInput, starterOutput, autoStartTime, startDelay, stopSwitchEnable, stopInput,
  stopSwitchTimeout].
- With only a start button, pressing it again stops the engine by cutting the injectors; with a stop button enabled, only the
  stop button stops it [help: Other#StartStopswitch]. The cut shows as "Start / stop" (4096) in Fuel cut source 1 [help:
  Functions#Fn1]. The menu greys the dependent fields until the enable box is ticked [menu: Other/Start/Stop switch].

**Dyno** [help: Other#Dyno]: power and torque from a logged road run in one gear: select a steady RPM rise in the log window,
right-click, "Create dyno graph". Parameters (variable, default): Coefficient of drag (`dynoCoefOfDrag`, raw 29 = 0.29),
Frontal area (`dynoFrontalArea`, raw 220 = 2.20 m2), Car mass (`dynoCarMass`, 1200 kg, 250..3000), Drivetrain efficiency
(`dynoDriveTrainEff`, raw 90 = 0.90, 0.80..0.95), Vehicle speed (`dynoVSSType`: "Use vehicle speed" 0, "Calculate vehicle
speed" 1), Vehicle speed at 3000 RPM (`dynoVSSAt3000`, raw 1000 = 100.0 km/h, only active when speed is calculated), Show
mixture (`dynoShowMixture`: "No" 0, "Show lambda" 1, "Show AFR" 2; default 1), Show pressure (`dynoShowPressure`: "No" 0, "Show
boost" 1, "Show MAP" 2; default 1), Show IAT (0), Min RPM (2000), Max RPM (7000) [def: dynoCoefOfDrag, dynoFrontalArea, dynoCarMass, dynoDriveTrainEff, dynoVSSType, dynoVSSAt3000, dynoShowMixture,
  dynoShowPressure, dynoShowIAT, dynoMinRPM, dynoMaxRPM; enum: dynoVssType, dynoMixture,
dynoPressure; menu: Other/Dyno]. Accuracy depends on the vehicle parameters and a single gear without wheelspin [help: Other#Dyno].

**Debug and PID monitor**:
- `PID controller` (`pidDebug`) picks the loop whose terms are logged as "Monitored P term", "Monitored I term", "Monitored D term"
  (divider 256): "No debug" 0, "wboHeater" 1, "wboPump" 2, "idle ignition" 3, "idle airflow" 4, "idle cut" 5, "egoFeedback" 6,
  "vvtCam1" 7, "vvtCam2" 8, "boost" 9, "DBW" 10, "Alternator" 11, "tractionControl" 12, "EWG" 13, "DBW Autotune" 14, "Cruise
  control" 15 [enum: pidDebug; logdef: pidPTerm, pidITerm, pidDTerm; help: Other#PIDmonitor]. The R32 map stores 4 [maps].
- Debug variables (`debugSwitch1`, `debugSwitch2`, `debugValue1` word, `debugValue2` sword, `variablesChecksum`, `tablesChecksum`,
  hex) are developer fields, not for tuning [help: Other#Debugvariables; def: debugValue1, tablesChecksum]. The two checksums
  are stored in the project in decimal (R32 map: variablesChecksum 27918, tablesChecksum 10233) [maps]; when the client
  recomputes them is not documented.

**Project comment** [help: Other#Projectcomment; pdf: guide3 p41]: up to 64 characters, stored in the ECU and in the project
(symbol `commentData`, 64 bytes, ASCII bytes in hex in `<tables>`) [def: commentData; maps: AUDIA3_R32_BUB_FW_3_057_V1].

## Timers

Menu Timers [menu: Timers]. A timer runs while its trigger function is 1 and resets when it goes to 0; corrections to fuel,
ignition and boost target are applied only while the trigger is 1 and follow the timer value through a 10-point table
[help: Timers#Timers]. Typical use: enrich and retard during a long wide-open-throttle hold [help: Timers#Timers].

| Display name | Variable | Default | List |
| --- | --- | --- | --- |
| Drag race timer trigger | `dragRaceTrigger` | None | "None" 0, "Clutch" 100, "Trans-brake" 101, "Fn 1".."Fn 12" = 1..12 |
| Drag race timer activation switch | `dragRaceTimerActSwitch` | None | `switches` |
| Timer 1 trigger / Timer 2 trigger | `timer1Trigger` / `timer2Trigger` | None | `timerTrigger`: "None" 0, "Fn 1".."Fn 12" = 1..12 |
| Fuel corr. timer | `fuelCorrTimer` | None | `timersList`: "None" 0, "Timer 1" 1, "Timer 2" 2, "Drag race time" 3 |
| Fuel corr. modify | `customTimerCorrectionModify` | "Lambda target" 0 | "Lambda target" 0, "Injectors PW" 1 |
| Ign. corr. timer / Boost corr. timer | `ignCorrTimer` / `boostCorrTimer` | None | `timersList` |

[def: dragRaceTrigger, dragRaceTimerActSwitch, timer1Trigger, timer2Trigger, fuelCorrTimer, customTimerCorrectionModify,
ignCorrTimer, boostCorrTimer; enum: dragRaceTrigger, timerTrigger, timersList, fuelCorrectionModify]

- Drag race timer: needs both the trigger and the activation switch. "Clutch" starts it when the clutch pedal is released,
  "Trans-brake" when the transbrake is released (the help writes "Transbrake"). If the clutch is pressed or the trigger drops
  while running, it resets and stops; it can restart only after the activation switch has gone off [help: Timers#Timers].
- Tables (10 points, X = time, default bins 0.0 to 3.6 s in 0.4 s steps, divider 10, bins 0..25.0 s) [def: timer1Bins,
  timer2Bins, timer3Bins]:

| Table (menu name) | Variable | Unit, scaling | Default |
| --- | --- | --- | --- |
| Fuel correction | `timerFuelCorrection` | % , 0 = no correction, offset -100, -100..+155 | 0 |
| Ignition correction | `timerIgnCorrection` | ° , sbyte divider 2, -32..+32; positive = advance | 0 |
| Boost correction | `timerBoostCorrection` | % , 0 = no correction, offset -100, -75..+100 (min 25, max 200 bound value + 100) | 0 |

  [def: timerFuelCorrection, timerIgnCorrection, timerBoostCorrection; help: Timers#Fuelcorrection, Timers#Ignitioncorrection, Timers#Boostcorrection]. Fuel correction acts on Lambda target or Injectors PW per "Fuel corr. modify"; the help recommends
  Lambda target [help: Timers#Parameters].
- The help says a timer stops counting at 12.5 s; the bins allow up to 25.0 s and the log channel holds up to 25.5 s
  [help: Timers#Timers; def: timer1Bins; logdef: timer1]. Contradiction, not resolved: set bins within 12.5 s.
- A timer value of 0 in the project means "no correction" because V3 uses 0 % for none; V2 used 100 (V2 section) [pdf:
  migration p8].
- Log: "Timer 1", "Timer 2", "Drag race timer" (s), "Timer fuel corr.", "Timer boost corr." (%), "Timer ign. corr." (°), "Active
  timers" bitfield (Timer 1 active 1, Timer 2 active 2, Drag timer active 4), flags "F.Timer correction", "I.Timer correction"
  [logdef: timer1, timer2, dragRaceTimer, timerFuelEnrich, timerBoostCorr, timerIgnCorr, activeTimers, fuelTimerCorr,
  ignTimerCorr].
- Timer triggers are user functions: build the trigger in [functions.md](functions.md).
- Timers V3 project data: the R32 map holds 0 in all three tables and all selectors at None [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## Tables switching

Menu Tables switching [menu: Tables switching]. Each table family with a second set has a selector; a selector is either a
hard switch (the table in use is 1 or 2) or, where the list offers "Flex Fuel", a blend of both sets [help:
Tablesswitching#Tablesswitching].

| Selector (display name) | Variable | Switches between | Flex Fuel? |
| --- | --- | --- | --- |
| Switch VE  tables (two spaces) | `tblsVE` | VE table 1 / 2 (`veTable`, `veTable2`) | yes |
| Switch IGN tables | `tblsIGN` | Ign. table 1 / 2 (`ignTable`, `ignTable2`) | yes |
| Switch Lambda tables | `tblsLambda` | Lambda trgt. 1 / 2 (`lambdaTable`, `lambdaTable2`) | yes |
| Switch Cranking tables | `tblsCranking` | Cranking fuel 1 / 2 (`crankingCorrTbl`, `crankingCorrTbl2`) | yes |
| Switch ASE tables | `tblsASE` | ASE table 1 / 2 (`aseTbl`, `aseTbl2`) | yes |
| Switch Warmup tables | `tblsWarmup` | Warmup 1 / 2 (`warmupTbl`, `warmupTbl2`) | yes |
| Switch Overrun tables | `tblsOverrun` | Overrun Ignition angle, Fuel corr., Spark cut, DBW override 1 / 2 | no |
| Switch CAM 1 tables | `tblsCAM1` | CAM1 angle 1 / 2 (`cam1AdvTbl`, `cam1AdvTblB`) | no |
| Switch CAM 2 tables | `tblsCAM2` | CAM2 angle 1 / 2 (`cam2AdvTbl`, `cam2AdvTblB`) | no |

[def: tblsVE, tblsIGN, tblsLambda, tblsOverrun, tblsCranking, tblsASE, tblsWarmup, tblsCAM1, tblsCAM2; menu: Fueling/Fuel
tables, Ignition/Ign. tables, Engine start/Cranking, Engine start/Afterstart, Engine start/Warmup, Overrun, VVT/CAM 1,
VVT/CAM 2]

- Selector lists: `switchesTblFF` (93 entries) and `switchesTbl` (92) are the `switches` list without "Always active", "Clutch
  pedal", "Brake pedal" and "Rx switch", plus "VTEC" 254 (both) and "Flex Fuel" 253 (FF list only). Default "None" 0. Entries
  include Switch 1 (B10), Switch 2 (B23), Switch 3 (B36), User switch 1..8, Fn 1..12 (= 20..31), MUX switch 1..3, BT switch
  1..8, CAN switch 1..20 and inverted, Latching switch 1..4 A to D [enum: switchesTblFF, switchesTbl, switches].
  Value 253 is "Flex Fuel" in `switchesTblFF` but "Rx switch" in `switches`: decode it with the list of the field.
- Which switch state selects table 2 is not documented for switches; the "VE table index" log channel and its siblings read "Table 1" 0 / "Table 2"
  1, so toggle the input and watch that channel [enum: tableIdx; help: Functions#Fn1]. "VTEC" selects by VTEC solenoid
  activity [help: VVT#VTECControl].
- Flex Fuel blend: Blending % = FF blend table value at the current Ethanol content; final value = table 1 x Blending % +
  table 2 x (100 % minus Blending %). Tables (all 9 points, X = Ethanol content, bins 0 11.5 22.5 34 45 56.5 67.5 79 90 %,
  divider 2, value 0..100 %, default 100 87 75 62 50 37 25 12 0): `FF VE blend` (`tblsVEBlend`), `FF Ign blend`
  (`tblsFFIgnBlend`), `FF Lambda target blend` (`tblsFFLambdaBlend`), `FF Crank. fuel blend` (`tblsFFCrankingBlend`), `FF ASE
  blend` (`tblsFFASEBlend`), `FF Warmup blend` (`tblsFFWarmupBlend`) [def: tblsVEBlend, tblsFFIgnBlend, tblsFFLambdaBlend, tblsFFCrankingBlend, tblsFFASEBlend, tblsFFWarmupBlend,
  flexFuelEthanolContentBins; help: Tablesswitching#FFIgnblend]. 100 % blend = table 1, so the defaults give table 1 on pure gasoline and table 2 at
  90 % ethanol and above. The sensor and its fail-safe are in [fuel.md](fuel.md) and [inputs-switches.md](inputs-switches.md).
- With a switch or Fn chosen, the FF blend channels read only 100 (table 1) or 0 (table 2) [help: Tablesswitching#logGroup_Tables].
- The ALS, DBW and Boost sets are switched elsewhere: Boost/Parameters `Tables switch mode` (`boostSwitchMode`:
  "Blend tables" 0, "Switch tables" 1) with `Tables switch`; DBW/Parameters `Characteristic switch type`
  (`dbwCharacteristicSwitchType`: "Disable" 0, "Switch" 1, "Blend" 2) with `Switch source`; Sport/ALS/Parameters `Tables
  switch` (`alsTblSwitch`) [def: boostSwitchMode, boostSwitch, dbwCharacteristicSwitchType, dbwSwtichInput, alsTblSwitch; enum: boostSwitchMode, dbwCharacteristicSwitchType]. See [boost.md](boost.md), [dbw.md](dbw.md), [motorsport-als-launch.md](motorsport-als-launch.md).
  Which selector drives "Lambda target corr. 1/2" under Warmup is not documented.
- Log: "VE table index", "VVT CAM1 table index", "VVT CAM2 table index", "Overrun tables index" and the six "FF Blend" channels
  [logdef: veTableIdx, cam1Idx, cam2Idx, overrunIdx, ffBlendVE, ffBlendIgn, ffBlendAFR, ffBlendCrankingFuel, ffBlendASE,
  ffBlendWarmup]. The R32 map has every selector at "None" and the default blend curves [maps].

## Output tools and User names

- Outputs assignment (toolbar or Tools): lists every EMU output with the function assigned and its pin. Green = used, yellow =
  unused, red = more than one function on the same output [pdf: guide3 p68-69; help: GeneralHelp#outputs_assignment]. The
  inputs window works the same way [pdf: guide3 p68].
- Test outputs (toolbar or Tools): pulses a chosen output by hand. Parameters Output, Num cycles, Cycle on time (ms), Cycle off
  time (ms). On a coil output the polarity follows the ignition coil type setting and dwell is limited to 20 ms per cycle;
  timing is approximate and not representative of normal operation [pdf: guide3 p69]. Log "Outputs test state" shows it is
  active [logdef: outputTestActive]. The fuel-pump `Test pump` option is separate.
- User names (Tools): free names, up to 16 characters, for outputs, analog inputs, CAN switches and standard switches; shown
  in the assignment windows and in logs [pdf: guide3 p41]. Stored in the project as `<userNames>` with `<userName id default
  name>`; the 3.057 R32 file has 87 entries (ids 0..86) and all `name` fields empty. Order: Injector 1..6 (0..5), Aux 1..6
  (6..11), HBRIDGE1 A, HBRIDGE1 B, HBRIDGE2 A, HBRIDGE2 B (12..15), Ignition output 1..6 (16..21), Analog input 1..6 (22..27),
  Analog input CAN 1..12 (28..39), Switch 1..3 (40..42), MUX switch 1..3, User switch 1..8, Latching switch 1..4, Rotary switch
  1..5 (58..62), CAN switch 1..20 (63..82), Rotary switch CAN 1..4 (83..86) [maps]. Function names (8 characters) live in the
  function record, not here ([functions.md](functions.md)).

## V2 and Classic differences

User functions do not exist in V2 or Classic; their triggers are parametric and virtual outputs ([functions.md](functions.md)).

- Timers: V2 and Classic trigger from `timerTrigger` (Virtual output #1..3, Param. output #1..5 in V2); two timers only, no
  Drag race timer, no "Fuel corr. modify"; tables default 100 = no correction (V3: 0) [enum2: timerTrigger, timersList; def2:
  timerFuelCorrection; help2: timers_Parameters.html; pdf: migration p8].
- Tables switching: one `Tables switch mode` ("Do not switch tables" 0, "Switch with user input" 1, "VTEC Switch" 2, "FlexFuel
  blend" 3) and one `Tables switch input` for all, plus on/off flags per family: VE, IGN, AFR, CAM#1, CAM#2, cranking fuel, warmup
  enrichment; V2 adds "VTEC override VE table switch". No ASE or Overrun sets [def2: tblSwitchMode, tblSwitchInput,
  tblSwitchVE, tblSwitchVtecVeOverride; enum2: tblSwitchMode; menu2: Other; def1: tblSwitchMode; help2: other_tablesSwitch.html].
  The V2 status bar shows the active set as "TBL SET" [help2: other_tablesSwitch.html]. Boost tables switch in Boost/Parameters
  [help2: other_tablesSwitch.html].
- Other: V2 Other holds Debug functions, Cruise control (different parameters), Delayed turn off, Dyno (older parameters: RPM ratio, Filter
  power, Aero correction, Show AFR/MAP/IAT), Internal buzzer (two flags, no function), Start/Stop, Password protection, Tables
  switch [menu2: Other]. Classic Other holds Tables switch, Protection (password), Oil press. cut, Check engine, Engine
  protection, Stuck throttle, EGT Alarm, Dyno, Debug functions; no Delayed turn off, buzzer or Start/Stop [menu1: Other].

## Flaws to look for

- A function used as a trigger (PWM, timer, buzzer, delayed turn off) stored as 20..31 instead of 1..12, or the reverse in a
  `switches` field: the lists number Fn differently [enum: fuelCorrTrigger, timerTrigger, switches].
- Timer or boost correction tables holding 100 (V2 habit) in a V3 file: that is +100 %, not "none" [pdf: migration p8].
- Timer bins above 12.5 s (the help says the timer stops there).
- Flex Fuel selected for a table family but the blend table left at defaults with no ethanol sensor, or a blend table not
  monotonic in ethanol content.

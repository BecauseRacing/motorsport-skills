# MaxxECU: tables and settings index

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Where names, limits and meanings come from
- 2. How a tune file is organised
- 3. Partial files, versions and renamed fields
- 4. Tables: axes, sizes, 4D, placeholders
- 5. How numbers are stored: the traps
- 6. Main tables by subject
- 7. Main settings by subject
- 8. Option numbers known so far
- 9. Channel IDs
- 10. Flaws to look for

What is inside a `.MaxxECU-save`, how to read it, and which names a tuner checks first. The
machine-readable form is `scripts/maxxecu_names.json`: 327 setting patterns, all 376 tables and 200
channels, each with an MTune label, help page, unit and a `basis`. The parser is
`scripts/maxxecu_save.py`; the MTune definition files are read by `scripts/maxxecu_defs.py`.
Subject detail lives in [fuel.md](fuel.md), [ignition.md](ignition.md), [trigger.md](trigger.md),
[idle.md](idle.md), [airpath.md](airpath.md), [protection.md](protection.md),
[motorsport.md](motorsport.md), [can.md](can.md) and [log-channels.md](log-channels.md).

## 1. Where names, limits and meanings come from

MTune installs plain data files next to `MaxxECU.exe`. They are to a MaxxECU tune what the `.ini` is
to a TunerStudio tune, with one large gap: no option texts.

| File | Holds | Does not hold |
| --- | --- | --- |
| `ecuSettingsDefinitions.xml` | Every setting and table name, min, max, `scale` (one step), `type`, `unitClass`, first firmware `version`, maximum table size (`length="22,22"`), `spec` flags, Swedish group comments | Labels, menus, drop-down option texts, defaults |
| `pdmSettingsDefinitions.xml` | The same for the PDM | |
| `helpDef.eng.xml` | The MTune tooltip of about 1,800 settings, often newer than the help pages | Option numbers |
| `ecuRealtimeDataDefinitions.xml` | Every channel: ID, name, unit or unit class, scale, range, `lookup` text for state and reason channels | |
| `default.MaxxECU-save`, `default2.MaxxECU-save` | A full 1.162 tune at defaults (`default2` for GEN2) | |
| `BaseMaps/**` | 172 vendor tunes | Any promise that a value is right |

[mtune: ecuSettingsDefinitions.xml, helpDef.eng.xml, ecuRealtimeDataDefinitions.xml, default.MaxxECU-save]

Consequences:
- The number a drop-down stores (for example `Ign Method` = 1) has no text in any of these files.
  The help lists the options as words, often not in number order. Every option number in this skill is
  therefore inferred from base maps of named engines and from the default tune, and is marked so
  (`values_basis: inferred` in the JSON). Confirm in MTune before you change one.
- `min`/`max` are not an option count. `Trigger Wheeltype` has max 2 in the definitions while base maps
  hold 34 and 126 [mtune: ecuSettingsDefinitions.xml] [maps: Trigger Wheeltype]. Use min/max for numeric
  settings only.
- When the user has MTune, run the scripts with `--mtune <MTune folder>`: limits, units, versions,
  tooltips and channel lookups then come from their own version. Without it, the scripts fall back to
  `maxxecu_names.json`, which holds no limits.
- The definitions carry about 10,100 setting entries; a 1.162 default tune holds 13,799 items and 371
  tables, because indexed names expand [mtune: default.MaxxECU-save].

## 2. How a tune file is organised

- XML, root `MaxxECUSettingsFile`, declared UTF-16 but stored as single-byte text with CRLF [maps].
- `<Fileinfo>`: `Softwareversion` (MTune), `ECUFWVersion`, `ECUHWVersion`, `EcuHWType` (RACE, PRO, ...),
  `ECUSerial`, `Edittime` [maps].
- `<ECUSettingsItem name="...">value</ECUSettingsItem>`: one setting. A list (curve) is comma separated.
- `<DynamicTable name="... data">`: one table, axes `X`, `Y`, `Z`, then one `<DynamicTableData>` block per Z
  value. Our text drops the ` data` ending: `VE Table 1` means `VE Table 1 data`.
- `<MiniScript>` and user script elements: source text plus compiled bytecode; see [scripting.md](scripting.md).
- The file also stores ECU memory addresses (`AxisPageMemAddr`, `DynamicMemoryAddress`), so a table
  cannot be resized by editing text; resize in MTune.

Name families. A name is `<Group> <Thing>` with no fixed grammar. Indexed groups put the number in
different places: `VVT1 Enable`, `CamPos 1 Enable`, `Engine Fireorder 1`, `WarnSys CH1 Level2`,
`CANOutVal 3 2 ValSrcIndex` (message 3, field 2), `GPO PinFunc AUX 7`. The JSON writes these as
`{n}` patterns. Main groups [maps]:

| Prefix | Subject |
| --- | --- |
| `Engine`, `Inhibit` | Engine block, test switches |
| `Trigger`, `Trig`, `AdvTrigger`, `CamPos` | Decoder, arming voltages, cam position for VVT |
| `Fuel`, `MainFuel`, `Primary Injector*`, `Secondary Injector*`, `SecFuel`, `Inj`, `FuelInjCtrl`, `Fuelcyladj`, `Fuelpressure` | Fuel model, injectors, staging |
| `Lambdareg`, `Lambda`, `LambdaReact`, `O2Sensor`, `O2`, `UserWBO`, `CANLambda` | Closed loop and sensors |
| `Ign`, `Ignition`, `IgnOffset`, `IgnOut`, `IgnAccCorr`, `Knock`, `KnockCtrl` | Ignition, dwell, knock |
| `Idle`, `IdleCtrl`, `Stepper`, `AC`, `ACClutch` | Idle |
| `Revlimit`/`RevLimit`, `BoostCut`, `LeanPowerCut`, `Leancut`, `OilPressureCut`, `EGTCut`, `GP RPM Limit {n} *`, `User Cut {n} *`, `WarnSys`, `Warning` | Limits and protection |
| `BoostCtrl`, `ClosedBoost`, `AirBleed*`, `EWastegate` | Boost |
| `DBW`, `ThrottleCtrl`, `ThrottleLimiter`, `Cruise` | E-throttle |
| `VVT{n}` | Cam control |
| `Launchctrl`, `Launch`, `Antilag`, `Trac`, `PwrMgm`, `TrqMgm`, `Shiftcut`, `N2O` | Motorsport |
| `GPO`, `DIN`, `USERAIN`, `TPS AIN {n} *`, `GPPWM`, `GPPID`, `UserTable` | I/O and user functions |
| `CAN`, `CANInVal`, `CANOutVal`, `DefaultCANProtocol` | CAN |
| `PDM{n}` | PDM settings stored in the ECU tune (166 patterns) |

## 3. Partial files, versions and renamed fields

- Partial files are normal. The six "Load in tunes" files hold 63 to 861 CAN settings and no tables
  [maps: Load in tunes]; MTune merges them into the open tune. A script that checks a tune must not
  report missing settings as errors when the file is partial.
- 148 of the 172 base maps are MTune 1.157 files, the rest 1.112 to 1.162; the default tunes are 1.162 [maps]
  [mtune: default.MaxxECU-save].
  A setting newer than the file's version is absent from it. The `version` attribute gives the first
  version: `RevLimit Method` and the rpm-regulator limiter are 1.161, the per-cylinder knock tables
  1.162, `VE Table 2` 1.149 [mtune: ecuSettingsDefinitions.xml].
- Old and new fields live side by side. `Revlimit IgnAdjust` (1.92) and `Revlimit IgnAdjust New` (1.93),
  `Lambdareg Max TPS Delta` and `Lambdareg Max TPSRate New` (1.148), `Revlimit` and `RevLimit` prefixes
  [mtune: ecuSettingsDefinitions.xml]. Base maps hold both; 70 maps carry -20 deg in the old
  field while the new one is 0 [maps: Revlimit IgnAdjust]. Read the field that matches the firmware.
- Rescaled fields: `DBW P Gain`, `DBW I Gain` and `DBW D Gain` changed scale in 1.103 (`rescaleVersion`) [mtune: ecuSettingsDefinitions.xml].
  Gains copied by hand between tunes of different ages can be off by a factor.
- Some comments in the definitions mark fields as unused (`OverrunFuelCut RPM RPMpt` "not used in 1.124",
  "BORT", "NOT USED") [mtune: ecuSettingsDefinitions.xml]. Values there do nothing on current firmware.

## 4. Tables: axes, sizes, 4D, placeholders

- Each axis has `AxisDataSource`: the real-time channel ID it follows, the number in brackets in a log
  header (61 RPM, 20 MAP, 19 TPS, 18 CLT, 246 ethanol) [maps] [log]. Any table axis can be re-pointed in MTune.
- Row 0 of a data block is the first Y value, normally the lowest. Each row holds X values.
- `size` in the JSON is rows x columns (Y x X), the most common in the base maps. The definitions give
  the maximum: 22 x 22 for `VE Table {n}`, `IgnAdv Table {n}`, `Lambda Table {n}` (1 and 2); 12 x 12 for extra
  fuel/ignition tables and user PWM; 8 x 8 for most others [mtune: ecuSettingsDefinitions.xml].
- 4D: any table can get a Z axis since MTune 1.109; ethanol is the default Z source when one is added
  [help: mtune-true_4d]. A table is only 4D when Z has more than one value. Many base maps keep Z
  source 246 with one Z value: that is 3D [maps: VE Table 1]. Of all tables only `DCT Torque Table`
  uses a real Z axis in more than a handful of maps [maps].
- A 1D table (curve) has Y and Z of one value; X carries the curve: `Fuel Crank Table` is 8 points over CLT.
- Placeholders. A feature never set up keeps 1 x 1 or 2 x 2 axes filled with 0 or -1 and source 61.
  About 170 of the 376 tables are placeholders in every base map [maps]. Do not read meaning into them.
- A stale source. `InjDeadTime Primary Table` X holds 8 to 16 V while its source says 61 (RPM) in 124 base maps;
  31 maps and both default tunes say 21 (battery) [maps] [mtune: default.MaxxECU-save]. All of those 124 use the
  dead-time list, not the table; the one map in table mode has 21. Whether the firmware follows the source field
  is not documented: set X to 21 before switching `Primary Injectors Deadtime Type` to table.
- Main tables are not used until their mode switch selects them: `RevLimit Table` needs
  `Revlimit Rpm Type`, `IdleLockAngle Table` needs `IdleLockAngle Table Enable`, `OverrunFuelCut RPM Table`
  needs `Overrun TableMode` = 1 [help: settings-limits-rev_limit] [mtune: helpDef.eng.xml] [maps]. Tables of a disabled feature
  still hold default numbers in every map.

## 5. How numbers are stored: the traps

- Display units, metric. Settings and tables are written as shown in MTune with metric units: `Revlimit RPM`
  7000, `Fan Ctrl Temp` 86 (C), `BoostCut MAP level` 200 (kPa absolute) [maps]. `unitClass` marks values
  MTune converts for display (temp, abspressure, relpressure, speed) [mtune: ecuSettingsDefinitions.xml].
  Whether a log stores converted units is not documented [assumed: metric unless the user changed units].
- Raw values (`spec="noscalesave"`, 471 entries). These hold the channel's raw integer, not the shown
  value: warning system levels, user output compare values and hysteresis, user PWM and pulse
  compare values, bit-builder compares, tach/speedo monitor limits, and fuel trim table axes
  [mtune: ecuSettingsDefinitions.xml]. Divide by the channel scale: `WarnSys CH1 Level1` = 1020 on
  CLT (scale 0.1) means 102.0 C; 600 on IAT means 60.0 C; 7000 on RPM (scale 1) means 7000 rpm
  [maps: WarnSys CH1 Level1] [mtune: ecuRealtimeDataDefinitions.xml].
- `Fuel StoichAFR` is AFR x 10 (definition range 20-220): 147 petrol, 97 or 102 ethanol blends, 90 for E100;
  1 in four flex or ethanol maps, outside the range [maps: Fuel StoichAFR] [mtune: ecuSettingsDefinitions.xml]; detail in [fuel.md](fuel.md).
  `MainFuel Fuel AFR Table` holds plain AFR (14.7) [maps].
- Lambda is lambda everywhere in the tune (`Lambda Table 1` 0.7 to 1.25 in the maps) [maps].
- Firing order is zero based: cylinder 1 is stored as 0. 1-3-4-2 is `0,2,3,1`; RB26 1-5-3-6-2-4 is
  `0,4,2,5,1,3`; GM LS 1-8-7-2-6-5-4-3 is `0,7,6,1,5,4,3,2`. Slots past the cylinder count hold 255
  [maps: Engine Fireorder {n}]. Also SBC 1-8-4-3-6-5-7-2 is `0,7,3,2,5,4,6,1`, Viper V10 `0,9,8,3,2,5,4,7,6,1`.
  The GM LS7 map stores `0..7` in order and the ZX14 map `0,1,2,3` (engine 1-2-4-3): that only fits if the
  outputs are wired in firing order; check such a tune against the wiring. V6 maps with `0..5` (VQ35, 1GR,
  6G72) are right: those engines fire 1-2-3-4-5-6.
- 255 means "none" or "not set" in many byte fields: firing-order slots, `DIN PinFunc {n}` (255 on every input
  of the default tune), CAN input pin functions, `Overrun TableMode` in 19 old maps
  [mtune: default.MaxxECU-save] [maps].
- Unwritten 16-bit values show as 65535 x scale or -1 x scale: 6553.5, 65.535, -0.1, -1 [maps:
  Trigger Adv Crank Tolerance, IgnOffset Offset 1, UserWBO Lambda1]. They are memory never written by
  that firmware, not settings. A list of six -0.1 values is an unused curve.
- `Ign Idle Max Retard` is the lowest idle ignition angle, not a retard amount: -40 means 40 ATDC is
  allowed [mtune: helpDef.eng.xml] [maps].
- Retard sign differs by field. `Revlimit IgnAdjust New` (-50..0) and the `Antilag IgnAdjust` table (-120..0)
  take retard as a negative number; the `N2O Stage {n} RetardTable` (0..50) and `Shiftcut Retard Angle` (0..100)
  tables take it as a positive one [mtune: ecuSettingsDefinitions.xml]. Read the range before assuming a sign.
- Pressure: `unitClass` `abspressure` is absolute, `relpressure` gauge or a difference. Boost cut level,
  `BoostLimiter Table`, activation MAPs and the MAP channel (20) are absolute; fuel pressure (499, 500), oil
  pressure (804), the boost spool/control thresholds and deadband are gauge or differences. The
  `ClosedBoost Target{n} Table` cells are tagged `relpressure`, yet their meaning follows
  `ClosedBoost BoostTablePressureMode`: target MAP (absolute; the tooltip's 250 = 1.5 bar boost), above
  sea-level ambient, or above current baro. Every map but one holds 0 and targets of 100 to 300, so mode 0
  is absolute MAP [inferred] [mtune: ecuSettingsDefinitions.xml, helpDef.eng.xml, ecuRealtimeDataDefinitions.xml] [maps].
- CAN IDs are decimal: `CANInVal 1 MsgID` 1792 is 0x700 [maps: Load in tunes].
- Some settings scale by another setting (`scaleLink`, 284 entries, for example user analog inputs by
  `USERAIN {n} Scale`) [mtune: ecuSettingsDefinitions.xml]. Read those with the linked setting.
- A value can be outside the definition range in a vendor map (`Ign Idlelock MaxSpeed` 6538 against max
  1000) [maps]. MTune clamps or rejects on load [assumed].

## 6. Main tables by subject

Axes listed are the most common real ones in the base maps; units from the help, the tooltips and the values.
"Typ." is rows x columns. All names drop the ` data` ending.

| Table | Help page | Y (rows) x X (cols) | Typ. | Unit |
| --- | --- | --- | --- | --- |
| `VE Table 1`, `VE Table 2` | settings-tuning-main_fuel_table | MAP (or TPS) x RPM | 11 to 14 x 16 | % VE, values to about 390 seen |
| `Lambda Table 1`, `Lambda Table 2` | settings-tuning-lambda_table | MAP x RPM | 12x15 | lambda |
| `IgnAdv Table 1`, `IgnAdv Table 2` | settings-tuning-ignition_angle_table | MAP x RPM | 11x15 | deg BTDC |
| `Extra Fuel Table {n}` (1-9), `Extra Ign Table {n}` (1-6) | settings-tuning-extra_fuel_tables / extra_ignition_tables | user; mostly TPS x RPM | 8x10 fuel, 6x5 ign | by function |
| `Fuel Crank Table` | settings-fuel-fuel_start_warmup_ase | CLT | 8 | not stated in help |
| `Fuel Warmup Table` | same | CLT | 8 | % added, last cell 0 |
| `Fuel ASE Table` | same | CLT x engine run time (69) | 6x6 | % added, last column 0, X ends at 60 s |
| `Primepulse Fuel Table` | settings-fuel-fuel_prime | CLT | 8 | |
| `AccEnrichment Table` | settings-fuel-fuel_acc_enrich | TPS rate (103) x RPM | 6x6 | % |
| `Fuel IATCorr Table` | settings-fuel-fuel_iat_trim | IAT | 12 | % |
| `InjDeadTime Primary Table`, `InjDeadTime Secondary Table` | settings-fuel-fuel_inj_general | fuel pressure (499/500, kPa gauge) x battery V | 6x5 | ms |
| `Primary Injector Flow Flow Table` | same | fuel pressure (kPa gauge) | 6 | cc/min |
| `Fuel PW Adder Table` | same | effective pulse (568) | 29 | ms |
| `Lambda max corr Table`, `Lambda min corr Table` | settings-fuel-lambda_control | MAP x RPM | 6x6 | % (min negative) |
| `Ign CLTCorr Offset Table`, `Ign IATCorr Offset Table` | settings-ignition-angle_correction | CLT / IAT | 12 | deg added |
| `Ign CrankAngle Table` | settings-ignition-ignition_settings | CLT | 6 | deg BTDC |
| `Dwell Table` | same | MAP x battery V | 5x5 | ms |
| `IdleLockAngle Table` | settings-ignition-idle_control | idle RPM error | 9 | deg BTDC |
| `KnockCtrl Sens` | settings-ignition-knock_sensing | MAP x RPM | 6x8 | threshold |
| `KnockCtrl RetRange`, `KnockCtrl AdvRate` | settings-ignition-knock_retard | MAP x RPM | 8x8 / 6x8 | max retard deg / advance-back rate |
| `Idle ClosedloopTargetTable` | settings-idle_control_target_rpm | CLT | 8 | rpm |
| `Idle OpenloopDutyTable`, `Afterstart IdleDutyTable` | settings-idle_control-settings | CLT (x run time) | 8 / 5x6 | % |
| `RevLimit Table` | settings-limits-rev_limit | TPS x CLT | 5x6 | rpm |
| `BoostLimiter Table` | settings-limits-boost_cut | boost target MAP (280) x RPM | 4x5 | kPa abs |
| `BoostCtrl New DC Table {n}` (1-3) | settings-boost_control-open_loop | MAP x RPM | 9x11 | % duty |
| `ClosedBoost Target{n} Table` (1-3) | settings-boost_control-closed_loop_targets | TPS x RPM | 5x4 | kPa, per pressure mode (section 5) |
| `ClosedBoost Duty Table` | settings-boost_control-closed_loop_solenoids | boost target MAP (280) x RPM | 8x8 | % |
| `DBW PedalToThrottleTable Table` | settings-ethrottle-pedal_to_throttle_table | pedal (206) x RPM | 8x8 | % |
| `VVT Intake Target Table`, `VVT Exhaust Target Table` | settings-vvt-vvt_control_intake_or_exhaust_cam | MAP x RPM | 8x8 | deg |
| `Trac Target Slip Table` | settings-wheel_transmission_speed-traction_control_setup | TPS x undriven wheel speed (254) | 7x8 | slip |
| `TrqMgm Target Table` and siblings | settings-motorsport-power_management | tune selector (503) x time after launch (260) | 4x21 | speed |
| `Antilag IgnAdjust`, `Antilag FuelAdjust`, `Antilag IgnDrop`; `Antilag AirTable` | settings-motorsport-anti_lag | TPS x RPM; AirTable MAP x CLT | 4x4 | deg / % |
| `ShiftCut TimeTable` | settings-motorsport-shiftcut | CLT x RPM | 4x4 | s |
| `Cylinder Fuel Trim {n} Table`, `Cylinder Ign Trim {n} Table` | settings-fuel-cylinder_adjustment, settings-ignition-cylinder_angle_trim | MAP x RPM | 2x5 | % / deg |

[maps] [help pages as listed] [mtune: ecuSettingsDefinitions.xml] for ranges

## 7. Main settings by subject

Exact names; the JSON adds label, page and unit for each. Subject files explain them.

- Engine: `Engine Type`, `Engine Cylcount`, `Engine Volume`, `Engine Crank RPM` (default 300),
  `Engine Fireorder {n}` (1-12), test switches `Inhibit Fuel`, `Inhibit Ignition`, `Ign Enable Lock Angle`
  [help: settings-configuration-engine_settings] [mtune: default.MaxxECU-save].
- Trigger: `Trigger Wheeltype`, `Trigger Toothcount` (includes missing teeth), `Trigger Missingtoothcount`,
  `Trigger Firsttoothangle`, `Trigger Input Type`, `Trigger Polarity`, `Trigger Cam Window`,
  `Trig voltage *Pt` arming lists, `CamPos {n} *` for VVT cams [help: settings-inputs-triggers]. See [trigger.md](trigger.md).
- Fuel: `Fuel InjectorPredef` (predef file number, 0 = user), `Fuel Injflow` (cc/min at 3 bar; a preset writes its own value),
  `Fuel pressureadj`, `Fuel StoichAFR`, `Fuel Injdeadtime *Pt`, `Primary Injectors Deadtime Type`,
  `Fuel Injmethod`, `Inj Event Edge`, `Inj Event Ref`, `MainFuel Injectors Per Cylinder`,
  `MainFuel Injectors Per Output`, `SecFuel *`
  [help: settings-fuel-fuel_inj_general] [mtune: predef].
- Lambda control: `Lambdareg Type`, `Lambdareg WB Gain`, `Lambdareg MinCLT`, `Lambdareg MinRuntime`,
  `Lambdareg ReactTimer`, `Lambdareg Rate Type` with the old delta or new rate fields, `O2Sensor Type {n}`
  [help: settings-fuel-lambda_control].
- Ignition and dwell: `Ign Method`, `Ign Dwellmode`, `Ign Dwelltime` (at 14 V), `Ign Dwell BattcorrPt`,
  `Ign Minsparktime`, `Ign Delay` (unit not stated), `Ign Crank Angle`, `Ignition AngleLimit *` (default 80 BTDC / 50 ATDC),
  `IgnOffset *` [help: settings-ignition-ignition_settings].
- Knock: `KnockCtrl Enable`, `KnockCtrl Diameter` (bore, mm), `KnockCtrl CylMap{n}`, `KnockCtrl Retard *`,
  `Knock CylinderAdjust {n}` [help: settings-ignition-knock_sensors].
- Idle: `Idle ClosedLoop Enable`, `Idle closedloop *` gains and windows, `Idle Crank Duty`,
  `Idle CloseAboveMap`, `Ign Idlelock *` [help: settings-idle_control-settings, settings-ignition-idle_control].
- Rev limit and cuts: `Revlimit Rpm Type`, `Revlimit RPM`, `Revlimit Ctrlrange` (full cut at RPM + range),
  `Revlimit Type`, `Revlimit Cut Type` (applies to every cut), `RevLimit Method` (1.161),
  `BoostCut *`, `LeanPowerCut *`, `OilPressureCut *`, `EGT Cut *`, `GP RPM Limit {n} *`, `User Cut {n} *`,
  `WarnSys *` [help: settings-limits-rev_limit]. See [protection.md](protection.md).
- Boost: `BoostCtrl Mode`, `BoostCtrl Predef Solenoid` (20101 MAC, 20102 Pierburg file numbers),
  `ClosedBoost Mode`, `ClosedBoost Activation MAP`, `ClosedBoost Spool Threshold`, `ClosedBoost Control Threshold`, PID gains
  [help: settings-boost_control-closed_loop_pid] [mtune: predef].
- E-throttle: `DBW Enable`, `DBW PID Predef`, sensor voltages `DBW TPS Main Voltage *`, `DBW TPS Sub Voltage *`,
  `DBW FPS Main Voltage *`, `DBW FPS Sub Voltage *`,
  error delays and thresholds [help: settings-ethrottle-throttle_control].
- VVT: `VVT{n} Enable`, `VVT{n} Direction`, `VVT{n} Min Target Angle`, `VVT{n} Max Target Angle`, gains, `CamPos {n} Offset` [help: settings-vvt-vvt_control_intake_or_exhaust_cam].
- Motorsport: `Launchctrl *`, `Antilag *`, `Trac Ctrl *`, `PwrMgm *`, `Shiftcut *` [help: settings-motorsport-launch_control].
- Logging: `Logging Enable`, `Logging Source`, `Logging Frequency`, `LogStart RPM`, `LogStart MAP` [help: settings-configuration-ecu_logging_settings].
- Sensors: `TPS Voltage Closed`, `TPS Voltage Open`, `IATSensor Predef`, `CLTSensor Predef` (sensor file number),
  offsets, `USERAIN {n} Class` (input function) and `USERAIN {n} Predef` [help: settings-inputs-sensors].
- I/O: `GPO PinFunc AUX {n}`, `GPO PinFunc INJ {n}`, `GPO PinFunc IGN {n}` (output function), `DIN PinFunc {n}`,
  `DIN PinLevel {n}` [help: settings-outputs-config].
- CAN: `CAN Protocol MaxxECU`, `DefaultCANProtocol ID Offset`, `CANInVal {n} *` (value = raw x ValMult /
  ValDiv + ValOffset), `CANOutVal {n} {m} ValSrcIndex` (a channel ID) [help: settings-can-inputs, settings-can-outputs]. See [can.md](can.md).

## 8. Option numbers known so far

All inferred: base maps of named engines, the default tunes, the option order in the help or tooltip,
screenshots and wiring sheets. None is stated by the vendor as a number. "Strong" means engine evidence
agrees with the order; "order" means only the list order supports it [maps] [mtune: default.MaxxECU-save].

| Setting | Number = meaning | Evidence |
| --- | --- | --- |
| `Engine Type` | 0 4-stroke, 1 2-stroke, 2 Wankel | strong for 0 and 2 (RX7); 1 by order only |
| `Ign Method` | 0 distributor, 1 wasted spark, 2 coil on plug, 3 dual distributor, 4 manual distribution, 6 Wankel leading wasted / trailing sequential | strong: Volvo/SBC distributor maps 0; maps named wasted spark 1; RB26/2JZ/LS 2; M119 V8 (two distributors) 3; both Viper maps 4 with an edited event-to-output map; RX7 6. Help order differs; 5 (COP 2-stroke) unseen |
| `Trigger Wheeltype` | 0 distributor, 1 missing tooth, 2 multitooth + home; engine IDs in [trigger.md](trigger.md) | strong for 1 (91 maps with 60-2/36-1) and 2 (2JZ, 1JZ, 1UZ, M104, RX7); 0 one Volvo map |
| `Trigger Input Type` | 0 digital, 1 VR zero crossing | strong: hall M54/LS/Nissan CAS 0, VR 2JZ/M50 1; 10 in two maps unknown |
| `Lambdareg Type` | 0 off, 2 wide band | strong: 137 maps with 2 let the loop correct at boost with targets below 0.9; 1 (narrow band) by elimination |
| `Revlimit Cut Type` | 0 random, 1 sequential | order; sequential added in 1.113 |
| `BoostCtrl Mode` (open loop only) | 0 disabled, 1 enabled, 2 enabled by input | order; default 1 |
| `ClosedBoost Mode` | 0 open loop, 1 closed loop, 2 wastegate back pressure | order; default 0 |
| `BoostCut Enable` | 0 disabled, 1 fuel cut, (2 ignition cut) | order; 2 not in any map |
| `DBW Enable` | 0 disabled, 1 enabled, (2 test mode) | strong for 1 (every e-throttle map); 2 by order |
| `Primepulse Enable` | 0 off, 1 on first trigger signal, 2 on sync | order; default 1 |
| `Trigger MissingTooth StartWithoutCam` | 0 off, 1 stop if no cam in 6 s (3 s before 1.144), 2 keep running | order; see [trigger.md](trigger.md) |
| `Overrun TableMode` | 0 fixed list, 1 table, 255 unwritten | strong: 6 of 7 maps with 1 have a shaped table |
| `GPO PinFunc AUX {n}` | 10 not used; 31 VVT 1, 35 VVT 2, 33 VVT 3, 37 VVT 4; 91 internal lambda heater 1; 158 E-throttle motor 1 +, 159 motor 1 - | strong: see below |
| `GPO PinFunc INJ {n}`, `GPO PinFunc IGN {n}` | 0 injector / ignition output, 10 not used | default tunes; 10 sits past the cylinder count |
| `DIN PinFunc {n}` | 255 no function | default tunes |

Output functions: `VVT{n} Enable` and the VVT numbers agree in 40+ maps. 32, 36, 34 and 38 pair with
31, 35, 33 and 37 on BMW double VANOS (S50, S54, S62), but the Barra map drives its cams with 32 and 36
alone, so their exact role is open. 91 sits on AUX 9 in the GEN1 default tune and in 159 maps, the pin the
RACE sheet names WBO2 heater / GP OUT 9 [pdf: race p1] [pdf: v1 p49], and on AUX 7 in the GEN2 default,
the LAMBDA 1 HEATER pin [pdf: race-gen2 p10]; 92 (on AUX 10 or AUX 8) is then probably heater 2. In the help
screenshot AUX 11 is "E-Throttle motor 1 -" and AUX 12 "motor 1 +" [help: wirings-engine_specifics-bmw_s54];
50 of 53 maps with `DBW Enable` 1 put 159 on AUX 11 and 158 on AUX 12. The dual-throttle Viper map adds
175/176, probably motor 2.

Not resolved: `Fuel Injmethod` (default 2, maps 3 and 4), `Revlimit Type`, `Revlimit Rpm Type`,
`Idle ClosedLoop Enable` (0, 1, 3), `AccEnrichment Enable` (1 and 2), extra table functions (111, 113,
121), AIN and DIN function numbers [maps] [mtune: default.MaxxECU-save].

## 9. Channel IDs

The ID in a log header `RPM [61]`, in `AxisDataSource`, in `WarnSys CH{n} Index`, in
`CANOutVal {n} {m} ValSrcIndex` and in user output inputs is one number space
[log] [maps] [mtune: ecuRealtimeDataDefinitions.xml]. The JSON keeps 200 useful channels; with MTune
present, `maxxecu_defs.py` reads all of them.

- Scale: each channel has a raw integer and a scale (MAP 0.1, lambda 0.001, battery 0.01). The log
  shows scaled values; raw-value settings (section 5) use the integer.
- `lookup` text applies to the raw number. Lambda (5): raw 0 "---", 1 warm-up, 2 error, so a logged
  0.001 or 0.002 is a sensor state, not a mixture [mtune: ecuRealtimeDataDefinitions.xml].
- Fuel cut reason (584) and ignition cut reason (585) are bit fields: 1 rev limit, 2 antilag,
  4 traction, 8 blip/rev-match, 16 speed limiter, 32 launch, 64 boost cut, 128 EGT cut, 256 warning
  system, 512 lean cut, 1024 shift cut, 2048 throttle safety, 4096 commanded stop, 8192 GP limit,
  16384 overrun, 32768 other. Retard reason (590) has its own bits (2048 knock, 4096 crank)
  [mtune: ecuRealtimeDataDefinitions.xml]. See [log-channels.md](log-channels.md).

## 10. Flaws to look for

- A test switch left on: `Inhibit Fuel`, `Inhibit Ignition`, `Ign Enable Lock Angle` not 0.
- Firing order read as one based, or a duplicate or missing cylinder number in `Engine Fireorder {n}`.
- `Fuel StoichAFR` hand-edited as AFR (14.7 written where the file holds 147); a value of 1 with no
  explanation.
- Old fields edited instead of the `New` ones (`Revlimit IgnAdjust` vs `Revlimit IgnAdjust New`).
- Warning levels written in shown units (102 for 102 C on CLT means 10.2 C raw x 0.1): the channel
  fires all the time.
- An edited table whose mode switch is off, or a 4D Z axis with one value taken for a real 4D table.
- `InjDeadTime Primary Table` with dead times that do not fall with voltage along X.
- 6553.5, 65.535 or -0.1 in a setting the tune relies on: unwritten memory, set it.
- A drop-down number changed by hand from this table without checking in MTune: every number in section 8 is inferred.
- Boost cut, boost targets or warning MAP written as gauge boost while the field is absolute kPa.

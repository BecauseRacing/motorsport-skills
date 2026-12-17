# MaxxECU: ignition, dwell, coils

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Conventions and map of the settings
- 2. Ignition system type and output wiring
- 3. Dwell and coils
- 4. Polarity, output voltage, manual distribution, CDI
- 5. Timing offset check with a timing light
- 6. Angle limits, lock angle, cranking angle
- 7. Main angle table and corrections
- 8. Extra ignition tables
- 9. Cylinder trims and acceleration correction
- 10. Trailing ignition and rotary
- 11. Cut and retard reasons
- 12. Flaws to look for

Scope: everything between the trigger and the spark plug except knock. Knock sensing, knock retard
and external knock: [knock.md](knock.md). Trigger decoding and the first tooth angle: [trigger.md](trigger.md). Rev limiter and cut logic: [protection.md](protection.md).
Idle ignition control: [idle.md](idle.md). Table basics: [tables.md](tables.md).

## 1. Conventions and map of the settings

- Angles are degrees before TDC. Positive = advance, negative = retard. Ignition angle [60] has the unit
  "BTDC" [mtune: ecuRealtimeDataDefinitions.xml]. The default angle limits are 80 deg BTDC and 50 deg ATDC
  [help: settings-ignition-ignition_settings]. The 166 base maps hold main table values from -17 to 53.4
  [maps: IgnAdv Table 1]. Negative main-table cells are therefore after TDC [assumed from the limits].
- Corrections are added in degrees. A negative correction retards. Vendor screenshot: IAT correction -6
  and CLT correction -4 are listed as "CLT corr, IAT corr" in the Retard reason channel
  [help: mtune-engine_cut_and_retard_reasons]. In the sample log Total ignition correction [80] stays
  between -0.1 and -1.2 with a hot engine and 23 to 39 C IAT [log].
- The first page of Ignition in MTune lists these pages, in tree order: Ignition settings,
  Ignition correction, Ignition lock/idle control, Ignition acc correction, Cylinder angle trim,
  Trailing ignition, Knock sensors, Knock sensing, Knock control
  [help: settings-ignition, settings-ignition-knock_control]. Tuning has the Ignition angle table
  and Extra ignition tables. The help page for the Ignition angle table is empty
  [help: settings-tuning-ignition_angle_table].
- Main table in tunes: `IgnAdv Table 1`, X axis RPM (channel 61), Y axis MAP (20) in 136 of 166
  maps, TPS (19) in 28, main throttle position (204) in 2 [maps: IgnAdv Table 1]. Typical size 11 to 14 rows by 14 to 16 columns.
  `IgnAdv Table 2` exists only in the 15 maps that carry the dual bank settings [maps].
- Real-time channels seen in a log: Ignition angle [60], Total ignition correction [80],
  Ignition cut reason [585], Fuel cut reason [584], Knock Count [488], Knock Detected [669],
  Knocklevel All Peak [656], Knock Sensitivity [815] [log].
- Option values in a tune are bare integers. Meanings below marked "inferred" come from
  base maps of known engines, not from the vendor.

## 2. Ignition system type and output wiring

Menu: Ignition --> Ignition settings --> Ignition system type (`Ign Method`).

| Option in MTune | Value | What it does |
| --- | --- | --- |
| Distributor | 0 | One output drives all cylinders; no HOME/cam sensor needed |
| Wasted spark | 1 | Two coils fire together; works without cam sync; also usable with individual coils |
| Coil on plug (sequential) | 2 | Each coil fires alone; needs a HOME/cam sensor |
| Dual distributor | 3 | Needs HOME/cam; output 1 = cylinder 1; alternates outputs 1 and 2 regardless of firing order |
| Manual ignition distribution | 4 | You define what each event fires; "do not use if you don't know what you are doing" |
| Coil on plug, 2-stroke/wankel/rotary | 5 | Fires every 360 deg, one spark per revolution; value 5 not seen in any map |
| Wankel wasted spark leading, sequential trailing | 6 | Leading pair as wasted spark, trailing coils sequential |

Descriptions [help: settings-ignition-ignition_settings]. Values are inferred, not documented:
the base maps use 2 for sequential (96 maps: N54, LS, Coyote, 2JZ VVTi), 1 for wasted spark (59,
including "Ford Barra ... FG-coils wastespark" and "Rover 620T (wasted spark)"), 0 for distributor
(7: Volvo B18/B20, distributor small-block Chevrolet, M30 E28), 3 for the Mercedes M119 V8 (two
distributors), 4 for the two Dodge Viper V10 maps that carry manual distribution events, 6 for the
Mazda RX7 [maps: Ign Method]. 5 is left by elimination. The help lists the options in a different
order than the numbers imply. The definitions file still caps the setting at 2, so ignore its range
[mtune: ecuSettingsDefinitions.xml]. A new tune starts at 1, wasted spark, so set it before the first
start on a coil-on-plug engine [mtune: default.MaxxECU-save, default2.MaxxECU-save].

Wasted spark on a 1-cylinder engine is refused (tune warning since 1.157). The vendor fix: cylinder
count 2, wasted spark, only IGN output 1 assigned; the KTM450 base map is set up this way
[help: settings-diagnostics-tune_problem-1cyl_wastedspark, software_releases-1_157][maps].

For 2-stroke and wankel, the note says: fire angle calculation = Automatic, and COP 2-stroke fires
every 360 degrees. Manual or odd-fire angle calculation does not work for them
[help: settings-ignition-ignition_settings].

Output functions. Menu: Output --> Output config.
- "Ignition output" is the automatic mode. It expects IGN n wired to cylinder n and the right
  firing order [help: output_functions-ignition_output].
- "Ignition output cylinder x" (renamed from "Ign. out X mirror (CDI modules)" in MTune 1.122) binds
  an output to one cylinder. Use it on a GPO that sinks to ground, for modules that trigger
  on ground such as MSD boxes and some old Toyota/Honda modules
  [help: output_functions-ignition_output_cylinder, output_functions-ign_out_x_mirror_cdi_modules].
- Test whether a module wants ground: with the module powered and the ECU unplugged, measure
  its input. 3 V or more on that pin means it needs a ground trigger and must go on a GPO, not an
  IGN output [help: output_functions-ignition_output].
- Output test: Diagnostics --> Output test fires ignition outputs, up to 100 Hz [help: software_releases-1_154].
- Wiring rule: IGN n goes to cylinder n, and the firing order is entered in Configuration --> Engine
  settings. The text lists on both output pages are garbled (one shows IGN 2 as cylinder 3), but the
  screenshots are clear: cylinder-order wiring = "Ignition output" on IGN 1..4, or "Ignition output
  cylinder 1..4" on IGN 1..4 [help: output_functions-ignition_output, output_functions-ignition_output_cylinder,
  solutions_and_faq-troubleshooting] (screenshots on both pages). Only "Ignition output" follows the firing order
  by itself. Coils wired in firing order (1-3-4-2 engine): firing order set to 1,2,3,4 and IGN 1..4 =
  cylinder 1, 3, 4, 2 (screenshot on the second page); the vendor calls this a bad workaround. Prove the wiring with the output test.
- Firing order in the tune: `Engine Fireorder 1..12`, stored 0-based, 255 = unused. A 2JZ (1-5-3-6-2-4)
  holds 0,4,2,5,1,3; an LS (1-8-7-2-6-5-4-3) 0,7,6,1,5,4,3,2; the Viper V10 0,9,8,3,2,5,4,7,6,1 [maps].
  Add 1 to every entry before you compare with a workshop manual. The GM LS7 Turbo base map holds
  0..7 in plain order: either its coils are wired in firing order or it is wrong; check before reuse.

Electrical. MINI/STREET/SPORT/V1/RACE/PRO IGN outputs are +5 V through 100 ohm, 50 mA maximum,
and are either +5 V or floating. They cannot be used as a ground output
[help: wirings-ignition_outputs]. GEN2 outputs are set in MTune to 5 V or 12 V push-pull (100 mA
limit) or ground-switching (1 A limit) [pdf: race-gen2 p6]. MTune 1.133 added a per-output mode (`IgnOut 1..12 Mode`: 5/12 V push-pull, or switch to ground; default push-pull, "recommended
for almost all applications"). `Ign Output Voltage` (1.114, menu "Output voltage") picks 5 V (default) or 12 V for all push-pull outputs at once;
"only use 12 V with coils designed for it". Which stored number is which is inferred from the defaults (0) [mtune: helpDef.eng.xml, default.MaxxECU-save].
An IGBT driver (store ID 1972) or any 5 V-triggered SSR on a spare IGN output gives a switch
for loads such as nitrous solenoids [help: wirings-ignition_outputs].

## 3. Dwell and coils

Menu: Ignition --> Ignition settings --> dwell settings.

| Setting (tune name) | Meaning | Note |
| --- | --- | --- |
| Dwell mode (`Ign Dwellmode`) | "Time (dwell time + adjustments)", Duty %, and a 3D table since MTune 1.107 | default 0 = time (158 maps). 2 = table, inferred: all 8 maps holding 2 carry edited dwell tables. 1 = Duty % by elimination; no map holds it. The definitions file caps it at 1 |
| Dwell time (`Ign Dwelltime`) | Charge time in ms at 14 V, 0.2 to 10 | default 2.0; typical 2 to 2.4 in base maps |
| Min discharge time (`Ign Minsparktime`) | Shortest coil rest between charges, ms, 0.1 to 5 | default 1.0 |
| Dwell duty (`Ign Dwellduty`) | Percent of the signal that is high, 10 to 90 | not for inductive coils/modules; default 50 |
| Dwell voltage adjustment | % of normal dwell vs battery volts | maps: 150% at 8 V, 130% at 10, 110% at 12, 100% at 14 and above (`Ign Dwell VBattPt`, `Ign Dwell BattcorrPt`) |
| Dwell MAP adjustment | % of normal dwell vs MAP | "boost the coils at high load, use with caution"; max 1000% since 1.133 (`Ign Dwell MAPcorr MAPPt`, `CorrPt`) |
| Dwell table | `Dwell Table`, X battery volts (channel 21), Y MAP (channel 20), cells in ms; axes selectable (one map uses RPM) | default 3.33 ms at 8 V falling to 2.31 ms at 16 V (148 maps); EVO 8 map: 7.35 ms at 8 V to 2.1 ms at 16 V |

Sources: [help: settings-ignition-ignition_settings, software_releases-1_107, software_releases-1_133], [maps: Ign Dwelltime, Ign Minsparktime, Ign Dwell VBattPt, Dwell Table].

- Min discharge time matters at high RPM on distributors, where the gap between sparks gets
  short. Below 0.5 ms the help warns of spark overlap and misfire. Values under 0.5 ms became
  enterable in 1.136 [help: settings-ignition-ignition_settings, software_releases-1_136].
- Dwell is defined at 14 V. The voltage adjustment scales it as battery volts change.
  Check the 8 to 12 V points on any tune that cranks on a weak battery or runs a PDM.
- Real dwell is a real-time value. In versions before 1.160 it showed wrong numbers during
  ignition cuts while actual dwell was right [help: software_releases-1_160].

Recommended dwell per coil [help: wirings-connector_pinouts-ignition_coils]. Enter it as Dwell time,
which is defined at 14 V:

| Coil | Dwell |
| --- | --- |
| LS2 (with built-in amplifier) | 3 ms |
| Mototron | 2 to 7 ms |
| VAG short | 2.5 ms |
| VAG normal and long | 2.5 ms |
| Bosch/Huco 4-cylinder wasted spark pack | 2.5 ms |
| Bosch 6-cylinder pack (0221 503 002) | 2.5 ms |

For any other coil, take the datasheet figure and confirm on a scope with the real dwell
channel; the help gives no method.

## 4. Polarity, output voltage, manual distribution, CDI

- Output polarity (`Ign Invert`): normal or inverted. Inverted is only for some CDI systems. An
  inductive system is damaged if inverted is selected. A change needs an ECU power cycle. A Honda
  OEM distributor with internal coil runs an inverted signal; K20 coil on plug is normal
  [help: settings-ignition-ignition_settings]. 165 maps hold 0 and one holds 123
  [maps: Ign Invert]. Fixed in 1.143: inverted outputs misbehaved at ECU power-up
  [help: software_releases-1_143].
- Duty % mode plus inverted polarity is the setup shown for M&W CDI; the MSD DIS CDI example
  shows Duty % with normal polarity, and "MSD also requires GPO ignition mirroring", meaning
  the "Ignition output cylinder x" function on ground-switching outputs
  [help: settings-ignition-ignition_settings].
- Manual ignition distribution (the 4A-GZE example) adds a page with: Output entry method,
  Max dwell angle, and Event 1..n output number (`IgnOutCtrl E2O EntryMethod`,
  `IgnOutCtrl E2O Dwell`, `IgnOutCtrl E2O 1..12`).
  - Output number mode: the number is the logical output (as printed on the wire).
  - Bit field mode: add 1 (Ign1), 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048 (Ign12). 3 fires
    outputs 1 and 2 together; outputs 3 and 6 = 4 + 32 = 36.
  - Event numbers run 1, 2, 3 ... in logical order and are not changed by the firing order, so
    enter outputs that already account for it.
  - Max dwell angle is the longest charge window in crank degrees. Four cylinders on one
    distributor coil: 720/4 = 180. A 90 degree odd-fire V6 on one coil: 120 minus 30 split = 90.
    Sequential coil on plug: 720.
  - Example: bit fields, events 3, 1, 3, 1 fire outputs 1+2, 1, 1+2, 1; the screenshot shows IGN 1
    pulsing alone and then together with IGN 2 [help: settings-ignition-ignition_settings].
- `IgnOutCtrl E2O Dwell` (Max dwell angle) holds 180 in 165 maps and 30 in the Mazda RX7 tune [maps].

## 5. Timing offset check with a timing light

The ECU's idea of TDC comes from the trigger first tooth angle plus the ignition system delay.
Both must be right or every table value is shifted.

1. Menu: Inputs --> Trigger/Home inputs --> trigger angle options. Turn on "Lock ignition angle" and
   set "Ignition lock angle". The same pair exists in Ignition --> Ignition settings. Pick a known
   value such as 10 deg BTDC [help: settings-ignition-ignition_settings, settings-inputs-triggers].
2. While locked, all other timing is discarded: cranking angle and every correction too
   [help: settings-inputs-triggers]. The lock holds from cranking on, so one lock value covers both
   checks. Set it back after the check; a locked angle left in a race tune is a flaw (section 12).
3. Crank or run the engine at low RPM with a timing light. Compare the angle on the crank marks
   with the locked value. If they differ, correct "First tooth angle" (the sensor position from
   engine TDC); the help says it must be synced with the spark advance seen with a timing light
   once there is cranking RPM [help: settings-inputs-triggers]. The help does not say which
   direction to move the value for a given error. Change it by a small amount and read again.
4. Raise RPM. If the spark "travels away" by a few degrees as RPM climbs, the fault is the
   delay, not the tooth angle. Adjust Ignition system delay (`Ign Delay`, microseconds per the screenshot, 0 to 250, default 40) until the
   light shows a steady angle at high RPM [help: settings-ignition-ignition_settings]. Base maps hold 40
   in 140 of 166 files, then 80 in six, 0 in five and 100 in one [maps: Ign Delay].
5. In sequential mode the spark can be 360 degrees off; fix with Cam signal position in the
   trigger decoder [help: solutions_and_faq-troubleshooting].
6. Unlock, then compare the light with the Ignition angle channel [60] [log]. The delay is a time offset, so its
   angular effect grows with RPM: 40 us is 1.4 deg at 6000 RPM. Ignition delay angle [183] shows it
   [mtune: ecuRealtimeDataDefinitions.xml].

## 6. Angle limits, lock angle, cranking angle

- Ign angle range: max angle BTDC and max angle ATDC (0 to 800 deg each) clip the final firing angle. Defaults 80 and
  50. Custom limits are needed for some distributors (`Ignition AngleLimit Use Custom`, `Ignition AngleLimit Max Before`,
  `Ignition AngleLimit Max After`; 164 maps hold the defaults) [help: settings-ignition-ignition_settings, software_releases-1_149, software_releases-1_140][maps].
- Cranking ignition angle: fixed value (`Ign Crank Angle`, -20 to 60, default 10; 12 in 23 maps,
  up to 30) or table (`Ign CrankAngle UseTable`, `Ign CrankAngle Table`, X axis coolant temp
  channel 18). The table was added in 1.110. Cranking applies up to Engine max crank RPM in
  Configuration --> Engine settings [help: settings-ignition-ignition_settings, software_releases-1_110][maps].
  Example base-map table: 30 deg at -20 C falling to 10 deg at 80 C [maps: Ign CrankAngle Table].
- Lock ignition angle exists twice, in Trigger and in Ignition settings (`Ign Enable Lock Angle`,
  `Ign Angle Lock`). Every base map has it off [maps]. It was added to the trigger page in 1.129.
- `Ign Angle Trim` is a global offset, -60 to 60 deg, in every map (all 0). The help does not describe
  it [mtune: ecuSettingsDefinitions.xml].

## 7. Main angle table and corrections

- IAT correction (`Ign IATCorr Offset Table`, X = IAT channel 17) and CLT correction (`Ign CLTCorr
  Offset Table`, X = CLT channel 18) add degrees to the main table value. Cell range -20 to 20
  [mtune: ecuSettingsDefinitions.xml]. Range seen in base maps: IAT -14 to 14, CLT -12 to 18; 12 points
  typical [help: settings-ignition-angle_correction][maps]. Vendor screenshot: IAT -6 at -40 to 0 C, 0 at
  20 C, falling to -6 at 120 C; CLT +6 at -20 C, 0 from 50 to 100 C, -2 at 110 C, -4 at 120 C
  [help: mtune-engine_cut_and_retard_reasons].
- The help does not state the order in which corrections combine. Read Total ignition correction [80] in a log.
- `Ign UserAdj on idle` ('apply adjustments when idle ign active'): whether IAT/CLT corrections still apply
  while idle ignition control is active. See [idle.md](idle.md).
- Other contributors to final angle live elsewhere: launch control (retard, or a direct ignition angle
  table since 1.123), anti-lag (retard, or a direct final angle option, 1.123), shift cut retard, nitrous
  retard and its ramp back, rev limit retard, overrun retard (1.162), torque management retard. 1.122 also
  added a setting that lets the power management system "add overall ignition advance". Tune names:
  `Launchctrl Ign Trim`, `Launch Ctrl MainIgnition Table`, `Antilag IgnAdjust`, `Shiftcut Retard Angle`,
  `N2O Stage n RetardTable`, `Revlimit IgnAdjust`, `TrqMgm Retard Table`
  [maps][help: software_releases-1_122, software_releases-1_123, software_releases-1_162]. `ShiftCut Drop Ign
  Table` is a cut % table, not an angle.
- These retards do not share one sign. Launch and anti-lag store retard as negative numbers; rolling launch,
  shift cut, traction and nitrous store it as positive numbers. Proof table: [motorsport.md](motorsport.md)
  section 1. Copying a value from one function to another without flipping the sign adds timing.

## 8. Extra ignition tables

Menu: Tuning --> Extra ignition table 1 to 6 (tables 4 to 6 added in 1.154; names `Extra Ign Table n`).
Each has a 2D and a 3D tab [help: settings-tuning-extra_ignition_tables, software_releases-1_154].

Function (`Ign Extra table func`, then `Ign extra table 2 func` and up):
1. No function.
2. Add +/- degrees to main ignition table. Always on.
3. Add +/- degrees when the input is active. Input: "Extra ignition x table activation
   switch" or "Extra fuel/ign table activation switch (all selected tables)".
4. Add +/- degrees with a blending table. The blend is a percentage of the extra table value.
   Example: the extra cell asks +10, blend 50% gives +5.
5. Blend main ignition table to extra table X with blending table. The extra table is a full
   timing map and the blend interpolates between it and the main table. Use it for a non-linear
   transition; True 4D is linear [help: settings-tuning-extra_ignition_tables, mtune-true_4d].

- The blending table can use any axis source. 162 base maps use channel 246, Ethanol concentration in %
  [mtune: ecuRealtimeDataDefinitions.xml], with a 6-point 0 to 100 percent curve (0, 25.7, 51.4, 73.6, 89.3, 100 in one map)
  [maps: Extra Ign Table 1 Blend].
- Extra table 1 alone has ramping, in and out, on any axis source. Tunes store it as `Extra Ign
  Table 1 Pos Ramp Table` and `Extra Ign Table 1 Neg Ramp Table` [help: settings-tuning-extra_ignition_tables][maps].
  Ramp back speed arrived in 1.109.
- Value range was widened in 1.124. Base maps hold -39 to +3 in table 1 cells [maps].
- Vendor examples: ethanol compensation, retard on a Bluetooth switch via the internal output system,
  external knock level as Y axis ([knock.md](knock.md) section 4), lumpy idle ([idle.md](idle.md)).

## 9. Cylinder trims and acceleration correction

Cylinder angle trim (Ignition --> Cylinder angle trim, MTune 1.107, table option 1.109):
- Individual adjustment from fixed offsets (`IgnOffset Enable`, `IgnOffset Offset 1..12`, -10 to 10 deg; one map
  enables it, four hold -0.1) or from a table per cylinder (`Cylinder Ign Trim n Table`, X RPM, Y MAP, -20 to 20 deg)
  [help: settings-ignition-cylinder_angle_trim, software_releases-1_107][mtune: ecuSettingsDefinitions.xml][maps].
- Before 1.129 the trim was applied in event order, not cylinder order. Re-check any tune built on an
  older version; MTune raises a tune problem for it [help: software_releases-1_129,
  settings-diagnostics-tune_problems-ignition_cylinder_angle_trim]. Fixed in 1.143: trims logged to wrong channels.
- Real-time values for individual cylinder trims exist since 1.136 (channels 1136 to 1147, degrees) [mtune: ecuRealtimeDataDefinitions.xml].
- Sign: the tooltip calls each value an "ignition advance offset", so positive adds advance
  [mtune: helpDef.eng.xml]. Confirm on Cyl n Ign Trim channels before trusting a large trim.

Ignition acc correction (Ignition --> Ignition acc correction, added 1.146):
- Pulls timing on rapid throttle opening. Settings: Enable (`IgnAccCorr Enable`), min TPS rate
  (`IgnAccCorr MinTPSRate`, 10 to 2000 %/s, 25 in 162 maps), hold time in firing events (`IgnAccCorr Hold`, 0 to 60),
  decay rate in degrees per event (`IgnAccCorr Decay`, 0.1 to 100) [help: settings-ignition_acc_correction]
  [mtune: ecuSettingsDefinitions.xml][maps].
- Correction table `IgnAccCorr Correction Table` (-20 to 20 deg): X RPM, Y TPS rate channel 103 (%/s) from -1000 to
  1000. N54 example: 0 at zero and falling rates, -2 at +100, -5 at +500 and +1000, same at all RPM [maps]. Cells from -15 to
  +8 appear across base maps; negative = retard [maps].

## 10. Trailing ignition and rotary

Trailing ignition (Ignition --> Trailing ignition) is for engines with two coils per cylinder
[help: settings-ignition-trailing_ignition].
- Mode (`IgnitionSplit Enable`): 0 disable (no spark on trailing coils), 1 fire primary and trailing
  at the same time, 2 use the table for the trailing delay. 1 and 2 are confirmed by the RX7 map
  (2, table) and the Alfa Romeo TwinSpark map (1) [maps: IgnitionSplit Enable].
- Table (`IgnitionSplit Table`, X RPM, Y MAP): degrees after primary firing. Trailing fires only after
  the primary. RX7 table: 10 deg at 300 RPM, 5 to 8 deg above 1000 RPM [maps]. Screenshot values
  run 5 to 10 [help: wirings-engine_specifics-wankel].
- Trailing outputs are separate output functions, "Trailing ignition output 1..", assigned in Output
  config next to "Ignition output cylinder 1/2". Two more were added in 1.113.

Wankel setup order from the vendor page [help: wirings-engine_specifics-wankel]:
1. Output config: ignition outputs and trailing outputs (screenshot: IGN 1 and 2 = ignition output
   cylinder 1 and 2, IGN 3 and 4 = trailing ignition output 1 and 2).
2. Injector outputs in Output config.
3. Injection method Sequential 360 (2-stroke/wankel) and enable staged injection.
4. Fuel --> Staged injection mode.
5. Ignition system type: the right rotary mode (section 2).
6. Tune the trailing table. The vendor offers a base tune on the downloads page.
- Rotary and 2-stroke modes arrived in 1.113. 1.146 added "wasted spark leading, sequential
  trailing". 1.122 fixed injector duty and staging on wankel/2-stroke. 1.152 fixed the knock
  system reporting twice the cylinder count on wankel/2-stroke. TDC pulse output spacing fixed in
  1.161.1 (now 360 deg, not 720) [help: software_releases-1_113, software_releases-1_146, software_releases-1_152, software_releases-1_161_1].

## 11. Cut and retard reasons

MTune 1.116 added three real-time values: Fuel cut reason, Ignition cut reason, Retard reason, plus
Fuel cut % and Ignition cut %. Ignition cut reason [585] and Fuel cut reason [584] are in the sample log
[log]. The retard reason text can list several causes, for example "CLT corr, IAT corr" when CLT correction
is -4 and IAT correction -6 [help: mtune-engine_cut_and_retard_reasons].
- Vendor examples: rev limit by ignition cut, fuel cut from boost cut. Lean power cut: the caption says fuel and
  ignition cut, but the screenshot shows fuel cut only with ignition cut reason None (see [protection.md](protection.md)).
  Boost cut can be fuel or ignition cut since 1.152 [help: software_releases-1_152].
- 1.118 fixed the logger showing the live reason instead of the logged one, and a wrong reason with nitrous.
- Read these first when power or timing is missing without an obvious cause.
- Bit values, so several can be set at once. Cut reasons (channels 584 fuel, 585 ignition): 1 Revlimit, 2 Antilag, 4 Traction,
  8 Blip/Revmatch, 16 Speed limiter, 32 Launch, 64 Boost-cut, 128 EGT-cut, 256 Warning Sys cut, 512 Leancut, 1024 Shiftcut,
  2048 Throttle Safety, 4096 Commanded Engine Stop, 8192 GP Limit, 16384 Overrun, 32768 Other. Retard reason (channel 590): 1 Antilag,
  2 Extra table, 4 CLT corr, 8 IAT corr, 16 Launch, 32 Rolling, 64 Revlimit, 128 Traction, 256 Shiftcut, 512 Nitrous, 1024 Idle,
  2048 Knock, 4096 Crank, 8192 Locked, 16384 Acc, 32768 Overrun [mtune: ecuRealtimeDataDefinitions.xml].
- Other channels: Target dwell 104, Real dwell 105 (ms), Ignition cut 101 and Fuel cut 100 (%), Ignition delay angle 183, Main Ignition Table 1368,
  Extra Ignition Table 1 to 6 contributions 514, 515, 516, 1365 to 1367 [mtune: ecuRealtimeDataDefinitions.xml].

## 12. Flaws to look for

- Lock ignition angle on (Trigger page or Ignition settings): all other timing is gone.
- `Ign Method` left at the new-tune default 1 (wasted spark) on a coil-on-plug engine with cam sync, or 2
  (sequential) with no cam signal.
- Firing order typed 1-based into the tune file by a script (`Engine Fireorder 1..12` is 0-based), or coils wired
  in firing order while "Ignition output" assumes cylinder order.
- Wasted spark with cylinder count 1 (refused since 1.157); use the dummy 2-cylinder setup.
- Dwell above the coil's rating, or voltage points that push dwell to 150% at low volts on a coil that does not
  need it. Dwell mode 2 (table) with the stock default table on a coil that needs other values.
- Inverted output polarity on an inductive system; 12 V output voltage on 5 V coils on GEN2.
- An ignition system delay changed without a timing-light check at high RPM.
- Cylinder trims from a tune made before 1.129 (applied in event order then).
- Extra table "when input active" with no switch assigned; blend table on the wrong axis source.
- Knock flaws: [knock.md](knock.md) section 5.

# MaxxECU: knock sensing and knock control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Knock hardware and detection
- 2. Knock settings, one by one
- 3. Knock tuning procedure
- 4. External knock control
- 5. Flaws to look for

Scope: built-in knock sensing, knock retard and the knock trim table, and external knock units.
Spark tables, dwell and the other ignition corrections: [ignition.md](ignition.md). Retard reason
bits: [ignition.md](ignition.md) section 11.

## 1. Knock hardware and detection

- Built-in knock: RACE and GEN2 RACE; PRO REV10 and later (PRO REV9 and earlier have none and
  need external knock). MINI, STREET, SPORT, V1: external only [help: advanced-built_in_knock_control,
  advanced-external_knock_control]. The GEN2 SPORT sheet lists a dual knock sensor input, and the GEN2
  RACE/SPORT/TRACK wiring pages show two knock inputs with shields [pdf: sport-gen2 p3, race-gen2 p10]. The help
  knock pages name only GEN2 RACE; the PDFs say more. Do not assume GEN2 SPORT or TRACK lack it.
- Sensor: Bosch 0261 231 046 or similar 2-wire. One-wire Nissan, Toyota, GM sensors are not
  supported. Sensors are not polarity sensitive. Leave the spare shield unterminated
  [help: advanced-built_in_knock_control][pdf: race-gen2 p10].
- Detection: the ECU compares the gated second overtone intensity of the sensor with a threshold
  table you tune. There is no noise floor averaging. The window starts at the ignition event and ends
  at TDC or the next ignition event, depending on cylinder and sensor count. The intensity is the
  integrated second overtone of the fundamental knock frequency over the last combustion event
  [help: advanced-built_in_knock_control].
- Knock frequency falls with bore. About 11 to 12 kHz at 50 mm, 2.8 to 3 kHz at 200 mm. The ECU picks the
  band-pass filter from the cylinder diameter. Figure: roughly 9.5 kHz at 60 mm, 7.2 at 80 mm, 5.7 at 100 mm
  [help: advanced-built_in_knock_control]. A wrong bore setting mistunes the filter.
  Filters for 125 to 200 mm were fixed in 1.148 [help: software_releases-1_148].
- Response delay: 1 to 3 ignition events, by cylinder count [help: advanced-built_in_knock_control].
- Two values per cylinder: "FAST" updates every combustion cycle and is what the ECU compares with the
  sensitivity table. "Peak" is the maximum over the last 200 ms and is for you
  [help: advanced-built_in_knock_control]. The vendor text mixes them up in the table-fill step ("peak
  higher than these values") and then states the ECU uses FAST. Log both when tuning thresholds.
- Internal logging runs up to 1 kHz; 25 Hz with Knock Count and Peak is enough for knock tuning.
- All knock functions pause during launch control and while ignition cut or fuel cut exceeds 20%, for a
  further 200 ms (MTune 1.157). 1.160 added knock retard hold at shift cuts [help: software_releases-1_157, software_releases-1_160].
- Single sensor: cam sync optional (results may land on the wrong cylinder). Two sensors: cam sync strongly recommended.

## 2. Knock settings, one by one

**Knock sensors** (Ignition --> Knock sensors)
- Knock sensors enable (`KnockCtrl Enable`, 37 of 166 maps on).
- Cylinder diameter in mm (`KnockCtrl Diameter`, 30 to 200, default 86, also 86 in 136 maps). "Extremely important."
- Input sensitivity, GEN2 only (`Knock GEN2 Normalize`; definitions say 1.151, release notes 1.160): GEN2 inputs read about 20 times
  more than GEN1. "GEN1 Equivalent Readings" scales down to old calibrations; "GEN2 Higher Sensitivity"
  uses full gain. MTune's tooltip names it "Knock GEN1 Normalize". The GEN1 default tune holds 0 and the GEN2 default tune holds 204
  (5 base maps hold 204, 7 hold 0), so it is not a plain flag; do not decode [help: settings-ignition-knock_sensors][mtune: helpDef.eng.xml, default2.MaxxECU-save].
  A GEN1 sensitivity table moved to a GEN2 unit at full gain triggers knock everywhere.
- Cylinder x knock sensor (`KnockCtrl CylMap1..12`): which sensor listens to each cylinder. Maps hold 0
  and 1, one holds 255. A 6-cylinder map uses 0,0,0,1,1,1 [maps]. Inferred: 0 = sensor 1, 1 = sensor 2, 255 = not used, the same
  0-based style as the firing order. "Not used" cylinders stopped updating values in 1.159 [help: software_releases-1_159].
- Individual cylinder adjustments (`Knock CylinderAdjust Enable`, `Knock CylinderAdjust 1..12`, 0 to 400%, defined from 1.127, announced
  in 1.129): 100% = no change. Both vendor texts say to raise the % on a cylinder whose sensor signal is weak. The help says 110% raises
  the knock values the ECU sees on that cylinder by 10%; the tooltip calls it a % of the sensitivity table value
  [help: settings-ignition-knock_sensors, software_releases-1_129][mtune: helpDef.eng.xml, ecuSettingsDefinitions.xml]. Arithmetic: if the % scaled
  the threshold, raising it for a weak cylinder would make that cylinder detect less, the opposite of the stated aim. Only the
  help's reading (a gain on the measured level) fits the advice [inferred]. Check on the engine: if Knocklevel Cyl n peak moves when
  you change that cylinder's %, it is a gain on the signal. 3 base maps enable it; one holds 400% on cylinder 1 [maps].
- Sensitivity scaling option `KnockCtrl EmulateTaperResponse` (tooltip only; no tune carries it): with the new behaviour a knock event of equal
  strength reads the same at all RPM, so the table needs higher values at higher RPM. "Less sensitivity at high rpm" keeps old tunes working
  [mtune: helpDef.eng.xml]. Check which one an inherited tune uses.

**Knock sensing** (Ignition --> Knock sensing)
- Sensitivity table (`KnockCtrl Sens`; X RPM, Y MAP in 154 maps; raw knock level 0 to 32000, base maps 0 to 600; default 60 at low
  load rising to 140 at high RPM and load) [mtune: ecuSettingsDefinitions.xml, default2.MaxxECU-save][maps]. A level above the cell
  is a knock. The per-cylinder option (`KnockCtrl CylinderSens Enable`, `KnockCtrl CylinderSens Cyl n Table`) came in 1.162.
- Transient hold (1.162): enable, hold time (s), TPS rate threshold and RPM rate threshold
  (`KnockCtrl TransientHold Enable/Time/TPSRate/RPMRate`). Detection is off for the hold time after a fast
  TPS or RPM change. Time 0 to 10 s, TPS rate 100 to 3000 (channel 103 is %/s), RPM rate 100 to 30000; defaults 0 s, 500, 5000
  [help: settings-ignition-knock_sensing][mtune: ecuSettingsDefinitions.xml].
- Knock window (1.162): length table (`KnockCtrl KnockWindow Enable/Table`, values 10 to 180, unit not stated; degrees [assumed]).
  The window always starts at the ignition event.
- Temporary knock: Time and Ignition angle (`Knock Induce Time`, `Knock Induce Angle`). The ECU forces that
  angle for that time to produce knock for finding sensitivity at idle. Added 1.110. Defaults 1 s and 0 deg (range 0.1 to 30 s,
  0 to 60 deg); 60 appears in four base maps, 10 in five [help: settings-ignition-knock_sensing][maps]. The angle acts only while
  the function is triggered [assumed]; the help does not show the trigger.
- Channels: Knock correction 479 (degrees, -20 to 20; sign not documented) and Knock correction accumulated 486 (0 to 20 degrees,
  unsigned, so a positive number is retard), Knocklevel Cyl n peak 475/476/962..971 and fast 477/478/972..981,
  Last knock cylinder 655, Knock Control Active 1620 (1.162), Knock Sensitivity 815 (1.124), Knock Detected 669 (1.133; back to 0 fixed in 1.135);
  second-bank variants 1384 and 1383 [mtune: ecuRealtimeDataDefinitions.xml].

**Knock control** (Ignition --> Knock control)
- Enable (`KnockCtrl Retard Enable`): Disabled, "enable, single accumulator (old system)", "enable, trim table". 12 maps hold 1 and
  2 hold 2; 0, 1, 2 in list order is inferred [help: settings-ignition-knock_control][maps].
  Without the sensor enable above, control has no input.
- Max accumulated retard (`KnockCtrl Retard MaxRet`, 0 to 30 deg, default 10): the absolute cap. The retard range
  table can never exceed it. 21 base maps hold 0 [maps].
- Retard step size (`KnockCtrl Retard RetStep`, 0 to 10 deg per detected knock, default 0.5; 1 in 119 base maps).
- Retard step mode (`KnockCtrl Retard Mode`): fixed size, or progressive. Progressive shrinks the step
  for frequent knocks, minimum 20% of the step size. Default 1, and 160 base maps hold 1, so 1 = progressive is inferred
  [mtune: default.MaxxECU-save].
- Retard range table (`KnockCtrl RetRange`; X RPM, Y MAP; 0 to 30 degrees retard): the allowed retard at each point.
  Default: 5 deg in low-load rows, 25 in boost rows; with Max accumulated 10 the 25 is never used
  [help: settings-ignition-knock_control][mtune: default2.MaxxECU-save].
- Advance rate table (`KnockCtrl AdvRate`, degrees per second, 0 to 3): the speed at which retard is
  recovered while no knock. 1 deg/s recovers 10 deg of retard in 10 s. 0.010 means 100 s per degree.
  The default table runs 0.010 to 0.050 deg/s, and 145 base maps top out at 0.05: after a 10 deg pull the engine needs over
  3 minutes to recover. The vendor suggests about 5 at idle and low areas during testing, above the current editor limit of 3
  [help: settings-ignition-knock_control][mtune: ecuSettingsDefinitions.xml, default2.MaxxECU-save][maps].
- Trim table (mode 2): a 6 by 6 table, updated by the ECU, holding the knock correction as long term trim.
  Its axes can differ from the main table; values are interpolated and edge values used outside
  the range. The ECU uses these values live in the angle calculation. Base maps: X channel 61 (1000 to 6000), Y channel 20,
  all zero [maps: Trim Ignition Table]. Reset: digital input "Ignition trim table, reset" (1.154)
  [help: input_functions-ignition_trim_table_reset]. The tune stores it as a positive number, range 0 to 30 deg,
  written by the ECU, so a cell is the amount of retard [mtune: ecuSettingsDefinitions.xml]. One of the two maps using mode 2 holds
  Max retard 0 and step 0, the other 10 and 1; whether they apply in mode 2 is not documented. 1.160 fixed glitches when MTune wrote
  to the ECU while the ECU updated the trim table [help: software_releases-1_160].
- Dual Bank Control (1.158, Ignition settings): "Dual knock trim" uses one main table with separate knock
  trim per bank. "Dual knock trim + dual main ignition tables" gives each bank its own main table and trim.
  "Cylinder x table" assigns each cylinder to a bank table. Tunes: `Use Dual Bank Ignition` (15 maps, all
  0), `Dual Bank Ignition Table Cyl 1..12`, `IgnAdv Table 2`, `Trim Ignition2 Table` [help: settings-ignition-ignition_settings][maps].
- Knock correction = retard in use now; accumulated = stored retard, never above max [help: advanced-built_in_knock_control].
- Version warnings: knock control did not work properly before 1.118 (fixed there, "critical bug"), accumulated value was wrong until 1.120,
  peak did not reset until 1.129, odd-fire V6 knock sensing was broken until 1.154, rotary/2-stroke reported twice the cylinder
  count until 1.152, and knock control and Time After Shift failed in reverse until 1.161 [help: software_releases-1_118,
  software_releases-1_120, software_releases-1_129, software_releases-1_152, software_releases-1_154, software_releases-1_161].

## 3. Knock tuning procedure

From the vendor method [help: advanced-built_in_knock_control]:
1. Activate sensors, set cylinder diameter, assign sensors to cylinders.
2. Put Knock correction, Knock correction accumulated, Knocklevel peak and FAST on the live logger.
3. Dyno run with timing you are sure is safe; read the peak level at each load and speed.
4. Raise timing until the peak level moves or you hear detonation (or use Temporary knock at idle).
5. Fill the sensitivity table with the level the engine shows just at the onset of knock, per RPM and
   load. Never copy another engine's table.
6. Set Max accumulated retard, step size and step mode, retard range table, advance rate table.
7. Check for false retard at throttle and RPM transitions; transient hold exists from 1.162.

## 4. External knock control

For ECUs without the built-in input, or any MaxxECU [help: advanced-external_knock_control].
- Electronics: a 0 to 5 V output such as Phormula KS-4 or Plex knock monitor V2 (optional CAN).
- Wire to an analog input, calibrate 0 V = 0% and 5 V = 100% in Inputs --> AIN.
- Direct use: an extra ignition table "Add +/- degrees" with the knock % as Y axis. Vendor example retards
  -0.6 at 10% to -6 to -8 at 90 to 100% across RPM. Negative cells retard.
- Warnings: the advanced warning system (Limits) can warn at 30% and cut the engine above 80% in the example.
- Counter strategy (all through Advanced --> Internal outputs): count +1 each time level exceeds 20%;
  a second internal output counts -1 after 10 s with no level above 5% (turn-on delay); the extra
  ignition table uses Counter 1 as the Y axis (example: -2 deg at 0 up to -8 at 100). More knocks mean
  more retard; quiet time means less.
- No accumulated cap exists here except the table values; set them to the most retard you will accept.

## 5. Flaws to look for

- Max accumulated retard 0 with knock control on: control does nothing.
- Retard range table cells above Max accumulated retard that look protective but never act.
- Knock sensitivity copied from another engine, or flat where noise differs by RPM.
- A GEN1 sensitivity table on a GEN2 ECU with Input sensitivity at full GEN2 gain (about 20 times higher readings).
- Cylinder diameter left at 86 on another bore; the filter is then wrong.
- Advance rate left at the default 0.01 to 0.05 deg/s: one 10 deg event takes minutes to recover.
- Knock sensors enabled but `KnockCtrl Retard Enable` 0: the ECU logs knock and does not pull timing.
- Trim table mode with an empty trim table: it learns nothing until the engine knocks, and a reset input
  can erase learned retard.
- Individual cylinder adjustment far from 100% (400% seen in one base map) without a logged reason.
- Dual bank with Cylinder x table unset; sensor assignment all 0 on a two-sensor engine.
- Firmware older than 1.118 with knock control on, or older than 1.154 on an odd-fire V6 (section 2 version warnings).

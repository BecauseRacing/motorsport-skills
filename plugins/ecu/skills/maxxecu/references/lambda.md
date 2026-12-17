# MaxxECU: lambda sensors, closed loop, adaptation and autotune

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Lambda sensor setup
- 2. Closed-loop lambda control
- 3. Fuel adaptation (long-term trim)
- 4. Autotune
- 5. Correcting VE by hand from a log
- 6. Flaws to look for

Scope: measuring lambda and acting on it. The fuel model, the lambda target table, extra tables and EGT correction are in [fuel.md](fuel.md). Lambda wiring and heater outputs: [hardware.md](hardware.md). CAN lambda modules: [can.md](can.md). Lean power cut: [protection.md](protection.md). MTune 1.162.1 unless a version is named. Limits and defaults below are from the definitions file and the 1.162 default tune [mtune: ecuSettingsDefinitions.xml] [mtune: default.MaxxECU-save].

Channels [mtune: ecuRealtimeDataDefinitions.xml]: Lambda [5] (average of all sensors), Lambda A/B [110]/[111], WBO2 Lambda [34] (internal, raw), Lambda target [81], Lambda target error [589], Lambda corr A/B [102]/[112], Lambda corr C-H [1200]-[1205], Lambda corr state [670] (0 Off, 1 Active, 2 Hold), Long term trim 1/2 [123]/[1317] (%, +/-30), Fueling Target Error bank A/B [664]/[665], Total Fueling Target Error [806] (%), TPS Rate [103] (%/s), MAP Rate [1314] (kPa/s), Engine runtime [69] (s). On every lambda channel the raw values 1 and 2 (shown 0.001 and 0.002) mean "Warmup" and "ERROR", not a reading. Filter them out before any statistics.

## 1. Lambda sensor setup

Inputs > Lambda sensor [help: settings-inputs-lambda_sensor]:
- **Lambda sensors**: single or 2 sensors (`O2 Dual bank`; 2 sensors in 15 maps) [maps: O2 Dual bank].
- **Lambda sensor X** (`O2Sensor Type N`):
  - none, internal wideband, MaxxECU CAN lambda module ID x (up to 8 extra);
  - narrowband ("do not use"), user-defined analog 0-5 V;
  - named analog controllers (AEM, ECM AFM1000 A-D, Haltech methanol, Innovate, PLX, Tech Edge, Zeitronix);
  - user-defined CAN and named CAN controllers (AEM X, Haltech 1/2 ch, HV Electronics, Link, MoTeC LTC/LTCD and PLM, ECUMaster). The help lists their CAN IDs.
- Many features need a wideband sensor.
- Analog controller: set the AIN function to "lambda sensor bank A", then select the controller. User-defined analog takes 2 points (`UserWBO Volt1`/`UserWBO Lambda1`, `UserWBO Volt2`/`UserWBO Lambda2`) [maps: UserWBO Volt1].
- MoTeC LTC faults clear 60 s after the fault is gone. Fault bits are in External Lambda status 1/2 [784]/[785].
- External lambda error/valid digital inputs and error code 47 exist since 1.121 [help: software_releases-1_121].
- CH1/CH2 can be assigned freely since 1.150. Correction covers banks C-H since 1.155 [help: software_releases-1_150, software_releases-1_155]. Since 1.149 the average ignores sensors with no bank assignment [help: software_releases-1_149].
- **Dual bank cylinder assignment** `O2 Cyl N Lambdabank`: bank A is always the cylinder-1 side. A wrong assignment corrects the wrong bank, or none. In dual VE it also picks each cylinder's VE table [help: settings-inputs-lambda_sensor, settings-fuel-fuel_inj_general].
- **Sensor warmup** `O2 Warmup Start`:
  - ECU startup: fastest, accurate in 10-15 s.
  - Engine startup: for plug-in harnesses that power the LSU from the OEM pump relay.
  - Delayed: waits `WBO2 StartupDelay Table` seconds after start (0-1000, 10 in maps and the default). It also delays error detection (since 1.133) [help: software_releases-1_133] [maps: WBO2 StartupDelay Table].
  - Stored 0 in 142 maps, default 1; codes not mapped.
- **Sensor shutdown** `O2 Shutdown Type`: 120 s after the engine stops (default) or stay on (since 1.148).
- **Internal wideband**:
  - Sensor type: LSU 4.2 (default, recommended) or LSU 4.9 ("not as sustainable"). The tooltip says not to change the type with a sensor connected [mtune: helpDef.eng.xml].
  - Calibration: automatic from the sensor's factory resistor, or manual free-air for a worn sensor (`O2 Cal Mode`). For free air, the sensor is out of the exhaust and has seen no exhaust gas for an hour.
- **Calibration curve** `Use New LambdaCal`: legacy (all units until 2021-06) or new (2021, accurate over a wider range).
  - Changing it on a finished tune moves lambda a little in places.
  - Stored 56746 in 152 maps and in the 1.162 default tune; 0 in 13. The help says the new curve is used for new tunes, so 56746 = new (inferred) [maps: Use New LambdaCal] [mtune: default.MaxxECU-save].
- **Broken sensor lean error** (since 1.146): leaner than the threshold for longer than the delay while running sets error 112 and disables lambda control.
  - `LeanError Enable`, `LeanError Threshold`, `LeanError Delay` (1-60 s).
  - On in 3 maps (1.2-1.25, 3 s) [help: software_releases-1_146] [maps: LeanError Threshold].
- **Overheat**: `Lambdareg IgnoreOverheat` ignores lambda-sensor overheating. The definitions date it 1.135; the release notes 1.142 [help: software_releases-1_142].
- **Lambda filter** (Filters/error codes, since 1.158, `Lambda Filter`): averages several samples to remove noise and short spikes. Filtered channel: WBO2 Lambda Filter [27] [mtune: helpDef.eng.xml].
- **Pressure correction** (since 1.145; any channel since 1.162) [help: settings-inputs-lambda_sensor, software_releases-1_162]:
  - Needs an exhaust back-pressure sensor. Use it for pre-turbo sensors or back-pressure above 0.5 bar.
  - `Lambda Pressurecorrection Enable`. Per sensor (`Lambda Pressurecorrection Sensor N`): none, user table 1 (% on lambda), or built-in LSU tables.
  - The LSU option needs the matching input ("Exhaust Backpressure" or "... Post Turbo") in kPa absolute and a smooth, damped signal.
  - Lambda A/B/... are corrected. WBO2 Lambda stays raw.
  - User table `Lambda Pressurecorrection Table` (-60 to +200 %): Exhaust Backpressure [1230] (kPa abs, 50-230) by lambda (0.9/1.1). The default runs from about -27 % at 50 kPa to +12 to +15 % at 230 kPa. Off in all maps [maps: Lambda Pressurecorrection Table] [mtune: default.MaxxECU-save].

## 2. Closed-loop lambda control

Fuel > Lambda Control [help: settings-fuel-lambda_control]:

**Controller type** `Lambdareg Type` (0-2, default 2): disabled, wideband or narrowband. Wideband steers to the lambda target table. Narrowband always steers to lambda 1. Maps: 2 in 142, 0 in 24. That 2 = wideband fits the default but is inferred [maps: Lambdareg Type].

**Feedback conditions**:
- Min CLT `Lambdareg MinCLT`: C, default 10.
- Min run time `Lambdareg MinRuntime`: 2-600 s, default 15.
- Transient deactivation rate type `Lambdareg Rate Type` (since 1.148): "change per cycle (old)" or "rate/sec (recommended)". Default 1 (rate/sec by option order; inferred).
- Max TPS rate `Lambdareg Max TPSRate New` (%/s) and Max MAP rate `Lambdareg Max MAPRate New` (kPa/s): 10-3000, defaults 25 and 40 [help: settings-fuel-lambda_control].
- The old per-cycle limits are `Lambdareg Max TPS Delta` and `Lambdareg Max MAP Delta`.
- Up to 20 % engine cut is tolerated before closed loop pauses (1.125). Shift-cut handling improved in 1.108 [help: software_releases-1_125, software_releases-1_108].

**Reactivation delay** (fixed, or 4D table since 1.147; split by cause since 1.161) [help: settings-fuel-lambda_control, software_releases-1_147, software_releases-1_161]:
- Fuel/ign cuts (fuel and ignition cuts, launch, overrun):
  - Fixed delay `Lambdareg ReactTimer`: 0.01-10 s, default 0.4. The tooltip ties it to cuts [mtune: helpDef.eng.xml].
  - Table `LambdaReact Time Table`: 0-5 s, default 0.5. Enable with `LambdaReact Table Enable`.
  - Type `Lambdareg PauseMode Cut`: default 1.
- Throttle changes:
  - Delay `LambdaReact Time Transient`: 0-10 s, default 0.1 s.
  - Type `Lambdareg PauseMode Transient`: default 0.
- Types are off or hold (0/1). By option order the defaults are off on throttle changes and hold on cuts (inferred). Four maps store 132 for the transient type, outside the 0-1 range [maps: Lambdareg PauseMode Transient].
- Hold freezes the correction until closed loop resumes; off disables it. Watch Lambda corr state [670].
  - The page also says a paused controller always holds and never resets to 0 %. That note predates the choice.
  - 1.161.2 fixed "held instead of disabled" on throttle changes [help: software_releases-1_161_2].
- Fixed bugs: the range did not update while holding (1.162); bad settings after a firmware update gave HOLD instead of off (1.162.1) [help: software_releases-1_162, software_releases-1_162_1].
- Vendor tip: if decel causes unwanted corrections, use overrun fuel cut, which takes the cut path.

**Regulator**:
- Controller frequency, in corrections per second:
  - "rpm based": list `Lambdareg NB Freq RPMPt` / `Lambdareg NB Freq FreqPt`; 3, 4, 5, 6, 6, 6 at 1000-6000 rpm in 128 maps.
  - "user table": `Lambda Freq Table`, 1-100, since 1.152 [help: software_releases-1_152] [maps: Lambdareg NB Freq FreqPt].
- Narrowband step size `Lambdareg NB StepSize`: 0.2-5.0, default 1.
- Wideband regulator gain `Lambdareg WB Gain`: 0-1000, default 20 (16 in 40 maps). The unit is not documented [maps: Lambdareg WB Gain].
- Max positive `Lambda max corr Table` (0-100 %) and max negative `Lambda min corr Table` (-50 to 0 %), by RPM x MAP [maps: Lambda min corr Table]:
  - The default positive table is +30 % everywhere, up to 300 kPa.
  - The default negative table is -35 % at 30 kPa and 1000-3000 rpm, -10 % at 130 kPa, and 0 from 200 kPa or 5000 rpm.
  - The help warns against large limits at high load: a failed sensor gets full authority. With a narrowband sensor, no correction at load.

## 3. Fuel adaptation (long-term trim)

Fuel > Fuel Adaptation, since 1.129 [help: settings-fuel-adaptation, software_releases-1_129]. It learns closed-loop correction into a stored trim table and applies it (Long term trim [123]). It is meant as long-term trim after a finished tune, not as autotune.

The tune names start with "Fuel Trim". The match is inferred: the defaults (start CLT 70, rate table) equal the help screenshot.

| MTune setting | Tune name | Default / maps |
|---|---|---|
| Fuel adaptation: disable / enabled / by digital input (1.143) | `Fuel Trim Enable` | 0 in default.MaxxECU-save, **1 in the GEN2 default2**; on in 6 maps |
| Table edge: update and apply edge (recommended) / apply edge / no correction | `Fuel Trim TableEdgeMode` | 0 |
| Adaptation start CLT (learns above) | `Fuel Trim Min CLT` | 70 C |
| Adaptation max CLT (1.143), max IAT and min runtime (1.149) | `Fuel Trim Max CLT`, `Fuel Trim Max IAT`, `Fuel Trim Min Runtime` | 102 C, 100 C, 30 s |
| Correction range: lambda-control limits, or own tables (1.143) | `Fuel Trim MinMaxTables Enable`, `Fuel Trim Max Table`, `Fuel Trim Min Table` | 0; +/-20 % |
| Adaptation rate, % per second, RPM x MAP | `Fuel Trim Rate Table` (0-5) | 0.10 at low load to 0.70 at high |

[mtune: default2.MaxxECU-save] [maps: Fuel Trim Enable, Fuel Trim Rate Table]

- **A GEN2 tune started from the stock default learns trims unless someone switched adaptation off.**
- Trim table: at most 6 x 6, +/-30 %, axes free and different from VE. In the file it is items, not a DynamicTable: `Trim Fuel Table X axis` (RPM 1000-6000), `Trim Fuel Table Y axis` (200-1200 against MAP [20]; inferred tenths of kPa) and `Trim Fuel Table data` [maps: Trim Fuel Table Y dataitem]. `Trim Fuel2 Table` serves bank 2 in dual VE.
- Learned trims apply whenever the table holds values. Enable and the CLT/IAT/runtime conditions only gate learning.
- It applies with 4D or nested VE tables too. Only the trim table's two axes are learned.
- Rate: slow at low load where the engine lives, faster at high load. The vendor's starting point is below 1 %/s. Large learned values point to a poor tune or a hardware fault.
- "Apply correction to VE-table" folds the trim into VE and resets it. "Reset trim" clears it [help: settings-fuel-adaptation].
- Fixed bugs: undo (1.133); the table kept growing with a limited range (1.134) or beyond +/-32.7 % (1.135); glitches when writing during learning (1.160) [help: software_releases-1_134, software_releases-1_135, software_releases-1_160].

## 4. Autotune

Autotune compares lambda with the lambda target and rewrites the main VE table [help: mtune-autotune_local, mtune-autotune_from_logfile]:
- Needs correct base data and Multiply lambda on; otherwise it does nothing.
- It folds active closed-loop correction into VE, so the correction returns to about 0.
- "Internal max correction limit of 30 %". The help does not say per run or in total; a cell further off needs repeated passes [assumed]. Do not run it during acceleration enrichment.
- It ignores 4D axes. Since 1.136 the log autotuner works on the active 4D page, not page 1 [help: software_releases-1_136].
- Bank 1 only in dual VE [help: settings-fuel-fuel_inj_general].
- Skips locked cells (since 1.116). The log autotuner honours locks only since 1.160 [help: mtune-tuning_operations_cell_locking, software_releases-1_116, software_releases-1_160].
- No autotune on a password-protected VE (1.123) [help: software_releases-1_123].

**Local**: on the fuel table hold CTRL, press and release T; it acts on release. In 3D, holding CTRL (or "Force follow") tracks the engine. Since 1.116 only the closest cell changes [help: mtune-autotune_local, software_releases-1_116]. Help example: 800 rpm / 60 kPa, lambda 1.022 against 1.000, cell 48.0 became 49.1. Tuned cells turn blue; right-click "Clear tuned markers".

**From a log**: pause the live logger after a pull, SHIFT+click the start and the end, then right-click Selection > Autotune VE. Changes go straight to the ECU [help: mtune-autotune_from_logfile].

Old bugs: repeats on one area (1.119), wrong VE in some cases (1.122), work without valid lambda (1.126) [help: software_releases-1_119, software_releases-1_122, software_releases-1_126].

## 5. Correcting VE by hand from a log

Fuel scales with VE and with 1/target ([fuel.md](fuel.md) section 1). Lambda corr [102] is a fuel correction: positive adds fuel, limited by the "max positive" table [help: settings-fuel-lambda_control]. For one steady sample:

    VE_new = VE_old x (Lambda / Lambda target) x (1 + Lambda corr/100) x (1 + Long term trim/100)

- Direction: measured over target. Lean (measured above target) raises VE. The help's autotune example fits it: 48.0 x 1.022/1.000 = 49.06, shown as 49.1 [help: mtune-autotune_local].
- The correction factors are [assumed]: the help says autotune folds active correction in ("zeroes" a 5 % correction), not how [help: mtune-autotune_local]. Long term trim as a fuel % is [assumed] too.
- Closed loop off, or corr [102] = 0 and no trim: only the ratio remains.
- Multiply lambda off: fuel ignores the target, so use the lambda you want instead of [81].
- Worked example: VE 60.0, target 0.85, measured 0.88, Lambda corr +4.0 %, trim 0. 0.88/0.85 = 1.0353; x 1.04 = 1.0767; VE_new = 64.6 (+7.7 %). Check: fuel with the old VE was 1.04 units and gave 0.88; 0.85 needs 1.04 x 0.88/0.85 = 1.0767 units, which VE 64.6 gives with the correction back at 0. Ratio alone (62.1) runs 0.884 once the correction is back at 0. The inverted ratio (target/measured, 57.9) runs about 0.95.
- Use the logged Lambda target [81]: the final target after extra tables, EGT correction and limits [log].
- Lambda target error [589]: the help defines it as target minus measured (positive = rich) [help: advanced-realtime_data]. Its autotune screenshot shows +0.020 beside a lean 1.022 reading and target 1.000, which fits measured minus target [help: mtune-autotune_local]. Check the sign against [5] and [81] in a log before using it.
- Total Fueling Target Error [806] (%, since 1.122; per bank [664]/[665] since 1.131) is the "sum" of lambda/target and the current correction, "how far off the VE table is" [help: software_releases-1_122, software_releases-1_131]. Read as a sum it gives +7.5 % in the example (3.5 + 4.0) against 7.7 % multiplied: VE_new about VE x (1 + [806]/100). The exact formula and sign are not documented; compare a few samples first.
- Keep only steady samples:
  - Fuel cut reason [584] = 0 (bit field: 16384 is overrun) and Lambda corr state [670] not Hold.
  - TPS Rate [103] below the AE threshold; Acc enrichment [106] = 0.
  - CLT trim [67] and ASE trim [68] = 0.
  - Lambda not 0.001/0.002 (warmup/error) and not pinned at a sensor limit.
  - RPM and load close to the cell.
- Pair each sample with the lambda read one transport delay later. Measure it from a tip-in step in the same log. "Log Timestamp" [498] is the time since the previous sample; sum it [log].
- Extra table that multiplies VE there: the ratio still holds for the main VE. One that adds %: the ratio applies to Adjusted VE 1 [93]; new VE = Adjusted VE x ratio - extra %.
- Dual VE: correct VE 2 from Lambda B, Lambda corr B and Long term trim 2.
- The public sample log has Lambda, Lambda target, fuel duty and fuel cut reason, but no lambda correction or trim [log]. Log [102], [123] and [670] before correcting with closed loop on.

## 6. Flaws to look for

- Closed loop at the default +30 % positive limit up to 300 kPa: a sensor that reads falsely lean adds up to 30 % fuel under boost. The default negative limit is 0 from 200 kPa up, so a false rich reading removes none there [mtune: default.MaxxECU-save].
- Narrowband controller with correction at load or when cold.
- Min CLT near 0 or min run time at the 2 s floor on an internal LSU.
- Transient rate limits at the 10 floor (pauses on noise) or huge (never pauses); per-cycle values copied into rate/sec.
- Cut reactivation delay near 0: corrections chase post-cut lean spikes on launch and shift cuts.
- Wrong or missing `O2 Cyl N Lambdabank` on a V engine.
- Lean-error detection off on an engine that leans on closed loop. Calibration curve changed after the tune.
- Pre-turbo sensor or high back-pressure with no pressure correction: lambda reads lean at boost and closed loop adds fuel.
- Non-zero `Trim Fuel Table data`: hidden corrections even with adaptation off. GEN2 tune from default2 with adaptation still on during VE tuning. Rate above 1 %/s at low load.
- Adaptation range taken from wide lambda limits (trim can reach the same +30 %). Firmware older than 1.135 with adaptation on.
- Hand VE corrections that use target/measured, ignore an active Lambda corr, or trust the sign of [589] unchecked (section 5).
- Autotune with 4D VE pages, during AE, on a dual VE (VE 2 untouched), or log autotune with locked cells before 1.160.

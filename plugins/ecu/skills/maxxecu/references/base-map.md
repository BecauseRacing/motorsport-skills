# MaxxECU: base map from a described engine

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Intake questionnaire
- 2. Choosing the starting tune
- 3. What must change, in order
- 4. Fuel model, injector sizing and duty
- 5. Axes and tables
- 6. First-start checklist
- 7. Worked example
- 8. Command sheet
- 9. Flaws to look for

How to turn "here is my engine" into a tune that cranks, syncs, fires and idles. MaxxECU ships
166 full base maps, so the job is: find the nearest one, list what differs, write a changes file,
apply it, check it, then start the engine step by step. `scripts/maxxecu_basemap.py` does the
ranking, the numbers and the changes file; `scripts/maxxecu_tune.py` applies and checks it. Setting
names and storage traps: [tables.md](tables.md). Named engines and their base maps:
[engines.md](engines.md), [engines-n-z.md](engines-n-z.md). The result is for the first start and
light load only. Spark errs retarded and lambda rich. No load or boost tuning before knock can be
detected ([ignition.md](ignition.md)).

## 1. Intake questionnaire

Ask in this order. An unknown in the last column stops the job until the user answers.

| Ask | Feeds | May assume | Never assume |
| --- | --- | --- | --- |
| ECU model and generation (MINI ... PRO, GEN2 SPORT/RACE/TRACK), MTune version | outputs, MAP range, sequential limit | | yes |
| The user's current tune, or the MTune program folder | base map ranking, limits, default tune | | |
| Engine code, cylinders, displacement, firing order, 4-stroke / 2-stroke / rotary, even or odd fire | `Engine Cylcount`, `Engine Volume`, `Engine Fireorder n`, `Engine Type` | | firing order |
| Crank wheel and decoder, cam/HOME sensor, VR or Hall | `Trigger Wheeltype` first, then teeth | | the decoder |
| Injectors: part number, flow and the pressure it was rated at, dead time vs volts, impedance, count per cylinder | `Fuel Injflow`, `Fuel Injdeadtime TimePt`, `Fuel Injdrv Use PHDriver` | rating at 3 bar if the sheet says nothing | flow |
| Fuel pressure (gauge), regulator referenced to MAP or returnless | `Fuel pressureadj`, pressure tracking | | returnless or not |
| Fuel | `Fuel StoichAFR` | pump gasoline | ethanol content when E85 is possible |
| Aspiration, peak boost, MAP sensor (internal or external) | MAP axis, `BoostCut MAP level` | | peak boost |
| Throttle: cable, e-throttle, ITBs | `DBW Enable`, VE load axis | | ITB or not |
| Coils: COP, wasted, distributor; driver in the coil or external; dwell | `Ign Method`, `Ign Dwelltime` | 2-2.4 ms for a smart COP coil | a coil without a driver on an IGN output |
| CLT, IAT, TPS parts; wideband sensor type | sensor pages | | wideband type before it is plugged in |
| Rev limit, target power, use | `Revlimit RPM`, injector size | | rev limit |

The quick start lists the same core items: cylinders, firing order and volume (Configuration > Engine
settings), dwell and ignition system (Ignition > Ignition settings), injector and fuel type
(Fuel > Fuel Inj General), trigger system (Inputs > Trigger / Home inputs), TPS calibration and
CLT/IAT sensor types (Inputs > Sensors), and outputs (Outputs > Output config) [pdf: quickstart p10] [pdf: race-gen2 p7].

## 2. Choosing the starting tune

**Base maps.** The MTune install holds 172 files under `BaseMaps`; 166 are full tunes and the 6 in
`Load in tunes` are partial CAN files [maps: folder counts]. MTune loads a base map with the yellow
Open icon; GEN2 manuals say this works from inside MTune with no download [pdf: quickstart p10]
[pdf: race-gen2 p7]. A base map is one car's tune, saved on one ECU model and MTune version
(148 of 172 with 1.157) [maps: Fileinfo Softwareversion]. Engine pages: [engines.md](engines.md).

**Ranking.** `maxxecu_basemap.py --mtune DIR` reads every full base map and scores it as a donor of
VE, spark and lambda tables, from what the file holds [assumed weights]. Each candidate line shows what
fits and what differs:

| Fact | Read from | Weight |
| --- | --- | --- |
| Words of `--engine` in the file name | file name; `K20A2` half-matches `K20`, `K20Z4` | up to 30 |
| Cylinder count | `Engine Cylcount` | 40, minus 10 per cylinder off |
| Displacement | `Engine Volume` | up to 20 (0 beyond 1.5x) |
| Boosted engine: load axis | VE Y axis: MAP above 125 kPa or boost cut on / MAP NA only / TPS (19, 204) | +25 / -15 / -30 |
| NA engine: load axis | TPS axis wanted for ITBs, MAP otherwise | +15 or +10; -5 for the other |
| Ignition mode | `Ign Method` vs `--ignition` | +10, -5 |
| E-throttle | `DBW Enable` vs `--throttle` (set up from its own pages either way) | +5, -5 |
| Trigger decoder (with `--trigger-id` or a missing-tooth `--trigger`) | `Trigger Wheeltype`; teeth only when it is 1 | +15, +5 same wheel, -5 other |
| Injector flow | `Fuel Injflow` | up to 5 |
| Fuel | `Fuel StoichAFR` | +5; -10 for an alcohol map on a petrol engine |
| ECU model | `EcuHWType` | +5 |

The decoder weighs little because the trigger can come from another map (`--trigger-from`, below).

Rank the trigger by the decoder, not by the tooth fields. `Trigger Toothcount` and
`Trigger Missingtoothcount` describe the wheel only when `Trigger Wheeltype` is 1 (missing tooth,
inferred). 64 base maps with other decoders still store the idle default 60-2 there [maps: Trigger
Wheeltype, Trigger Toothcount] (see [engines.md](engines.md) section 3). With a non-missing-tooth
engine, give the decoder number of a map of the same engine with `--trigger-id`.

The best candidate becomes the base unless `--base` names one. Read the candidate list: a map with
the right block but cable throttle, or the right decoder but another fuel, can still be the better
start. A same-engine map is the best shape reference for VE, spark and VVT. The script warns when the
base map is boosted and the engine NA (or the reverse), and cuts spark when the base map is not petrol
and the engine is (section 5).

**Trigger from another map.** Tables and trigger often have different best donors: the K20 maps hold
decoders 21 (K20 NA), 22 (K20Z4 Turbo) and 30 (K20_24 NA), and only the turbo map has boost tables
[maps: Trigger Wheeltype]. `--trigger-from MAP` (a path, or words of a base map name) copies every
setting of Inputs > Trigger/Home inputs and of the cam position inputs: names starting with
`Trigger ` (decoder, teeth, first tooth angle, cam window, advanced tolerances, filters, arming
levels), `Home ` (HOME/cam input type, pull-up, polarity, pulse filter), `Trig voltage ` (arming
voltage curves) and `CamPos n ` (cam position sensors: source, teeth, offset, filter) [maps]
[mtune: ecuSettingsDefinitions.xml]. Fields the source's decoder ignores and never-written values are
skipped. Not copied: `Cylinder TDC n` (engine block) and VVT control (targets, PID, outputs), which
stay the base map's. The copied first tooth angle is a different car's sensor and wheel position:
the changes file marks it CHECK WITH A TIMING LIGHT (section 6 step 6). The script warns when the
decoder of the base (or of `--trigger-from`) differs from `--trigger-id`, or from the best name match,
and when maps of the same engine disagree. Decoder numbers are not documented: confirm the wheel with
the trigger logger ([trigger.md](trigger.md)).

**Base map leftovers the script reports.** Z axes on VE, spark or lambda: blocks switched by a user
output, internal output or input. The K20Z4 Turbo VE table has two blocks on channel GPO out 3 [411] (Z 0
and 10), while its user output 3 has no conditions and output 1 is the one named "Vtec" [maps: VE
Table 1, GPO 1 Textname]. A user output reads 0 % when off, so the first block runs [inferred]
[mtune: ecuRealtimeDataDefinitions.xml]; between Z values blocks blend [help: mtune-true_4d]. Also
reported: dual VE (`Fuel Inj Type` not 0), active extra fuel and ignition tables (function numbers
111, 113, 121 not resolved), user outputs the base tuner named or changed from the default tune,
`VVT1 Enable Testmode` on (27 maps; VVT2 16) [maps: VVT1 Enable Testmode], and `Inhibit Fuel`/`Inhibit Ignition`
(0 in all 165 vendor maps that hold them: the tune fires coils and injectors as written).

**The default tune.** `--base default` uses `default.MaxxECU-save` (GEN1) or `default2.MaxxECU-save`
(GEN2) from the MTune folder [mtune: default.MaxxECU-save]. Its values are placeholders for a 2.0 L
four with 60-2: firing order 1-3-4-2, wasted spark, 819 cc/min user-defined injector, rev limit
5000 rpm, boost cut off at 200 kPa, VE 68-82 % at 100 kPa, spark 26-28 deg at 100 kPa and high
RPM, lambda target 0.98 to 80 kPa, 0.96 at 100, 0.90 at 120 and 0.84 from 180 kPa
[mtune: default.MaxxECU-save, default2.MaxxECU-save]. 0.96 at full load is lean for a first run;
the script richens every base map's lambda table to the limit in section 5.

**The user's own tune.** When the ECU already holds a tune for this engine (new injectors, new
turbo), use it as `--base`. Nothing then changes but what the facts change.

## 3. What must change, in order

Work top to bottom; the script writes the items marked W and lists the rest as "set by hand".

1. **Engine** (Configuration > Engine settings). W `Engine Cylcount` (rotors on a Wankel),
   W `Engine Volume` in cc, W `Engine Fireorder 1..12`: stored zero based, 255 in unused slots
   (1-5-3-6-2-4 is 0,4,2,5,1,3) [maps: Engine Fireorder 1] [help: settings-configuration-engine_settings].
   `Engine Cylcount` has min 4 in the definitions file, yet base maps hold 2 and 3: apply with
   `--ignore-limits` for those [mtune: ecuSettingsDefinitions.xml] [maps: Engine Cylcount].
   Odd-fire engines need the manual TDC angles (0-720, cylinder 1 at 0, ascending, restart the ECU
   after a change) [help: settings-configuration-engine_settings]. W `Engine Type` 0/1/2 =
   4-stroke/2-stroke/Wankel [inferred: maps].
2. **Trigger** (Inputs > Trigger/Home inputs): decoder, HOME/cam type and polarity, sensor type,
   first tooth angle. By hand, with the trigger logger: [trigger.md](trigger.md). Sequential
   operation needs a HOME/cam sensor [pdf: race-gen2 p5].
3. **Outputs** (Outputs > Output config): injector and coil outputs in cylinder order, fuel pump,
   fan, idle, boost, VVT, e-throttle. Ignition outputs give a 5 V signal and need a coil with a
   driver or an igniter [pdf: quickstart p9]. US plug-in variants swap motor polarity
   ([engines.md](engines.md) section 2).
4. **Ignition** (Ignition > Ignition settings): W `Ign Method` 0/1/2 = distributor/wasted/COP
   [inferred: maps], W `Ign Dwelltime` in ms at 14 V, 0.2-10 [mtune: helpDef.eng.xml,
   ecuSettingsDefinitions.xml]. Dwell table, polarity and system delay: [ignition.md](ignition.md).
5. **Injectors and fuel** (Fuel > Fuel Inj General): `--injector-preset` reads a preset (below).
   W `Fuel InjectorPredef` 0 (user defined) when
   the injector differs from the base, W `Fuel Injflow` in cc/min **at 3 bar**, W `Fuel pressureadj`
   (bar, 2.0-7.0; returnless: the gauge rail pressure, section 4), W `Fuel Injdeadtime TimePt` on the base list's volts, W `Fuel Injdrv Use PHDriver`
   (on below 8 ohm), W `Fuel StoichAFR` (AFR x 10) [help: settings-fuel-fuel_inj_general]
   [mtune: ecuSettingsDefinitions.xml]. By hand: injection method (`Fuel Injmethod` numbers are not
   resolved, [fuel.md](fuel.md) section 6), flow tracking, pressure tracking (returnless: "Fixed
   value, fixed pressure" or a fuel pressure sensor), flex fuel.
   **Presets.** The MTune program folder holds `predef/NNNNN - name.xml`: 98 injector files (index
   10101-10199), plus e-throttle PID and PWM solenoid files [mtune: predef]. An injector file holds
   `Fuel Injflow` (at 3 bar), peak and hold current (mA), the P&H flag and dead time: a list on
   battery volts, or in 4 files (10196-10199) a table of battery volts by fuel pressure, with a pulse
   width adder table by pressure. `--injector-preset 10196` or `--injector-preset ID1050X` writes
   flow, currents and the dead-time list; a volts x pressure table gives its row at the pressure
   across the injector at idle (the row axis read as that pressure [assumed]). A preset table of the
   same size as the base's is written whole and switched on (`Primary Injectors Deadtime Type` 1,
   `Fuel PW Adder Enable` 1); a one-row base table gets the row; otherwise the script says so.
   `Fuel InjectorPredef` stays 0: the tune holds the values. Flags given explicitly win.
   **Nearly listed.** Match by part number, not by the size in the name: `10192 ID 1050` holds
   928 cc/min, `10196 ID1050XDS` (the ID1050X) 1077 [mtune: predef]. Same part at another
   pressure (`Bosch 440cc@5.0bar`): use the 3-bar file or convert. Same family, other size: take flow
   and the dead-time curve from the data sheet (`--injector-flow`, `--deadtime`), not from the
   neighbour. Vendor flows are E85-bench figures [help: settings-fuel-fuel_inj_general].
6. **Sensors** (Inputs > Sensors): CLT and IAT types (`CLTSensor Predef`, `IATSensor Predef` name
   the base car's sensors) [maps]. TPS closed and open with "Get current voltage"; W `TPS Voltage
   Closed/Open` only when measured values are given [mtune: helpDef.eng.xml]. With e-throttle the
   TPS value is the pedal; calibrate in the e-throttle pages [pdf: quickstart p10] [pdf: race-gen2 p7].
   MAP: internal sensor up to 3 bar boost on GEN1 (400 kPa on V1), 550 kPa on GEN2; above that an
   external sensor on a 0-5 V input [pdf: quickstart p3, quickstart p7, v1 p28, race-gen2 p3].
   Wideband type must be set before the sensor is connected [pdf: quickstart p7].
7. **Limits**: W `Revlimit RPM` (cut starts there; full cut at RPM + `Revlimit Ctrlrange`)
   [mtune: helpDef.eng.xml]. Boosted: W `BoostCut Enable` 1 (fuel cut, the value in all 127 maps
   that use it [inferred: maps]) and W `BoostCut MAP level` in **kPa absolute**, 120-2000
   [mtune: ecuSettingsDefinitions.xml]. The script writes peak MAP + 20 kPa [assumed], capped 10 kPa
   under the MAP sensor top. Oil pressure, lean and EGT cuts by hand: [protection.md](protection.md).
8. **Tables**: VE, spark and lambda from the base map, rescaled (section 5). Cranking, warm-up, ASE
   and priming stay as in the base map for the first start ([fuel.md](fuel.md) section 8). Idle:
   [idle.md](idle.md).

## 4. Fuel model, injector sizing and duty

**What VE % means here.** The ECU computes "fuel load" in percent of the fuel a theoretically ideal
engine needs: VE x MAP x corrections / lambda target. Fuel load becomes a pulse through
displacement, fuel type and injector flow, then dead time is added
[help: information-fuel_calc_model]. VE numbers are "real" VE only with Multiply lambda on, and MAP
multiplies fuel whatever the VE axis is while "Use MAP-sensor" is on [help: settings-fuel-fuel_inj_general].
The MAP reference for 100 % and the air temperature behind it are not documented; the script uses
100 kPa and 20 C [assumed]. No IAT density term is documented ([fuel.md](fuel.md) section 1).

The script's pulse for one event at Sequential 720:

    air g    = cylinder volume x MAP / (287.05 x (273.15 + 20)) x VE/100
    fuel cc  = air / (stoich x lambda) / 0.75
    dP kPa   = set pressure (referenced), or set pressure - MAP + baro (returnless)
    open ms  = fuel cc / (flow at dP / 60000) / injectors per cylinder
    pulse    = open ms + dead time;  duty = pulse / (120000 / rpm)

0.75 g/cc is the density the ECU assumes unless density correction is on (offered only with the
Custom stoich setting) [help: settings-fuel-fuel_inj_general]. E85 at about 0.785 g/cc then delivers about 5 % more mass
than the model thinks, so VE settles about 5 % lower than on gasoline [assumed]. Two-stroke and
rotary use a 360 deg cycle in the duty sum [assumed].

**Injector flow at 3 bar.** `Fuel Injflow` is cc/min at 3 bar; with fixed flow the ECU corrects for
the real pressure itself [help: settings-fuel-fuel_inj_general] [mtune: helpDef.eng.xml]. So an
injector rated at another pressure is converted to its 3-bar figure (square-root law, flow x
sqrt(300 / rated kPa) [assumed]; the vendor calls its own curve only "theoretical"). The running
pressure goes into `Fuel pressureadj`. Fuel pressure tracking "Fixed value" assumes that pressure
across the nozzle at every MAP (1:1 referenced regulator). "Fixed value, fixed pressure" is for a
returnless rail: the ECU assumes set pressure - MAP + baro, more flow in vacuum, less in boost
[help: settings-fuel-fuel_inj_general]. Its stored number is only inferred (3 in
`Primary Injectors FuelPressure Source`, [fuel.md](fuel.md)), so the script leaves it: set it by hand. Vendor preset flows come from an E85 bench and can differ
5-10 % from heptane data sheets [help: settings-fuel-fuel_inj_general].

**Replacing injectors leaves VE alone.** Injector flow enters only after fuel load %, at the
load-to-pulse step, so VE does not hold injector size [help: information-fuel_calc_model]. The
base maps agree. Across 120 MAP-load maps with Multiply lambda on, injector flow per cc of
cylinder spans 13 times (0.34 to 4.4 cc/min per cc). On a log-log fit, VE at 100 kPa moves only
-0.11 against it. A "required fuel" model, where VE carries injector size, would give -1
[maps: VE Table 1, Fuel Injflow, Engine Volume]. Idle cells at 35 kPa move more (-0.30); maps with
very large injectors (Subaru EJ207, Chevrolet 350, BMW M50 and M54 E85
maps) hold idle VE of 3-15. Dead-time and small-pulse errors end up in the
low-load cells. After a swap: enter flow at 3 bar, pressure and the full dead-time curve, keep VE,
and expect to retouch idle and light-load cells only. Note
that turbo, cam and fuel differ between those maps too, so this is consistent evidence, not a
measurement.

**Sizing.** Target power x BSFC (0.50 lb/hp/h NA, 0.60 boosted, scaled by 14.7 / stoich)
[assumed], divided by injectors and 85 % duty, converted to 3 bar from the pressure across the
nozzle at peak MAP (returnless, 4 bar set, 1 bar boost: 3 bar). The script also gives the VE the
target needs at the rev limit and peak MAP (air = hp x BSFC x 14.7 x lambda) and warns above 130 %:
then the target, the boost or the rev limit is wrong [assumed]. The help says flow stops being
linear at 75-90 % duty [help: information-fuel_calc_model]. The script also checks duty from
airflow at the rev limit and peak MAP, using VE and lambda from the base tables. A finding above
85 % is a warning; above 95 % it is an error.

**Small pulses.** With idle opening under 1 ms beyond dead time, fill the pulsewidth adder from the
injector data (`Fuel PW Adder Table`, since 1.113; enabled in 7 maps) [help: settings-fuel-fuel_inj_general]
[maps: Fuel PW Adder Table]. MINI and STREET drive high-impedance injectors only; low impedance
needs about 4.7 ohm series resistors [pdf: quickstart p9].

## 5. Axes and tables

Table sizes cannot change outside MTune: the file stores memory addresses, so `apply` changes axis
values and cells, never counts [maps: VE Table 1] (see `maxxecu_save.py`). The script rescales
`VE Table 1`, `IgnAdv Table 1` and `Lambda Table 1` on their own axes (each table has its own):

- **RPM (X, channel 61).** Left alone when it already ends between the rev limit and 1000 rpm above.
  Else bins up to idle + 500 rpm stay; the rest are spread evenly up to rev limit + 200 rpm, rounded
  to 50 [assumed]. Only when a rev limit is given.
- **MAP (Y, channel 20).** NA: left alone when the top is 95-130 kPa, else ends at 105. Boosted:
  left alone when the top covers peak MAP + 10 % (and the boost cut) with less than 35 % to spare;
  else bins up to 100 kPa stay (thinned evenly if needed), about one bin per 40 kPa of boost up to
  peak MAP + 10 %, never below the boost cut [assumed]. A TPS axis (19, 204) is left as it is.
- **Cells.** A stretched axis is not just relabelled: every Z block is re-interpolated from the old
  cells at the new breakpoints, holding the edges (past the old top RPM the last column repeats). Above the base map's last MAP row, spark drops 0.15 deg per kPa (about 1 deg per psi) and
  lambda 0.001 per kPa, down to a fuel floor (0.76 gasoline, 0.78 ethanol, 0.72 methanol) [assumed].
  VE is held flat there [assumed].
- **Lambda limit**, on every base map even when no axis changes: no target leaner than 1.00 at
  70 kPa, 0.95 at 85, 0.86 at 100 (0.80 methanol), then 0.001 richer per kPa of boost to the floor
  above [assumed]. The default tune's 0.96 at 100 kPa becomes 0.86. With Multiply lambda off the
  target adds no fuel: richen the WOT and boost VE cells by hand.
- **Spark vs fuel.** A base map whose `Fuel StoichAFR` is not 147 (E85, E75, E100, flex) used on a
  petrol or flex engine loses 4 deg at 100 kPa, none at 60 kPa or below, plus 0.05 deg per kPa of
  boost (9 deg at 200 kPa), floor 0 [assumed]; alcohol spark on petrol knocks as soon as load comes
  in. A petrol map on an ethanol engine keeps its spark. Compression is not stored in a tune: above
  the base engine's, take about 1 deg of WOT spark per point [assumed].
- **`--generate-tables`** replaces all three with a conservative shape, tagged [assumed]: VE about
  55 % of peak at 20 kPa and 88 % peak at 65 % of the rev limit; lambda 1.00 to 70 kPa, 0.86 at
  100 kPa (0.80 methanol), then richer with boost; spark 10-36 deg by RPM and load, WOT 20-24 deg
  less 1 deg per point of compression above 10, minus 0.15 deg/kPa of boost, floor 5. Prefer a
  same-engine base map: its shape is real.

Lambda targets: MaxxECU stores lambda only, range 0.2-2.4 [help: settings-tuning-lambda_table]
[mtune: ecuSettingsDefinitions.xml]. VE and spark ranges: 0-2500 % and -20 to 80 deg
[mtune: ecuSettingsDefinitions.xml].

## 6. First-start checklist

Coils and injectors stay disconnected (connectors off, or their supply fuse or relay out) until fuel
and ignition are disabled and the output functions are checked: a vendor tune holds `Inhibit Fuel` and
`Inhibit Ignition` 0 (all 165 maps that hold them), so writing it with them connected and the key on can fire coils and inject fuel
[maps: Inhibit Fuel]. Fuel stays disabled until step 7, ignition until step 6. "Disable fuel" stops
injectors and pump, "Disable ignition" stops coils; both are under Inputs > Trigger/Home inputs, Trigger angle options
(`Inhibit Fuel`, `Inhibit Ignition`) [help: settings-inputs-triggers] [pdf: quickstart p11].
The engine settings page now only points there [help: settings-configuration-engine_settings]; the
screenshot on the engine start page still shows the old place [help: solutions_and_faq-engine_start].
The script does not write these switches: the number MTune stores for "on" is not established.
Tick them in MTune.

1. **Write with coils and injectors disconnected.** Open the new tune in MTune, key on, laptop on
   USB, write it. Tick Disable fuel and Disable ignition at once. In Outputs > Output config check
   every injector and coil output, and the user outputs the base car left (section 2), against your
   wiring. Key off, then reconnect coils and injectors. Battery voltage [21] matches a meter. Error
   code 29 at power-on means MAP read 40 kPa or less with the engine off [help: information-error_codes-29].
2. **Sensors at key-on** (RealTime Data): CLT [18] and IAT [17] near ambient on a cold engine, MAP
   [20] near local baro, TPS [19] 0 % closed and 100 % open (pedal with e-throttle) [pdf: quickstart p10].
   A lambda reading of 0.001 or 0.002 is a sensor state (warm-up, error), not a mixture
   [mtune: ecuRealtimeDataDefinitions.xml].
3. **Output test** (Diagnostics > Output test): each coil and injector on its cylinder, pump, fan,
   idle valve. Outputs must be configured as injector/coil to be testable [pdf: quickstart p10].
   Disable fuel and Disable ignition block the output test too [help: settings-inputs-triggers], so
   untick the one you test, with plugs out or the rail unpressurised.
4. **Fuel pressure**: gauge at key-on prime (`Pump Prime Time`, 3 s in 150 maps) [maps: Pump Prime Time].
5. **Crank with fuel and ignition disabled.** Steady RPM [61], In Sync [38] = 1, no rising trigger
   errors [help: settings-inputs-triggers]. Check trigger polarity on Diagnostics > Trigger
   oscilloscope and tooth times on the trigger logger [pdf: quickstart p11]. Capture both when in
   doubt ([trigger.md](trigger.md) sections 9-11).
6. **Timing light, cranking.** Enable ignition (fuel still off), tick "Lock ignition angle" at for
   example 10 BTDC, crank, and adjust First tooth angle until the light agrees
   [pdf: quickstart p11] [help: settings-inputs-triggers]. Which way to move the value is not settled
   by the sources: run the 5-degree test in [trigger.md](trigger.md) section 8.
7. **Enable fuel and start**, throttle closed, lock still on. The lock overrides cranking spark and
   every correction too [help: settings-inputs-triggers]. Below `Engine Crank RPM` (default 300) the
   engine counts as cranking [mtune: helpDef.eng.xml, default.MaxxECU-save].
8. **Timing light, running, before any load.** Light at idle and at about 3000 rpm without load:
   still on the lock angle. Drift with RPM means the ignition system delay
   [help: settings-ignition-ignition_settings] ([ignition.md](ignition.md)). Then untick the lock.
9. **Lambda and idle.** Wideband warm, closed loop off or narrow while VE is checked
   ([lambda.md](lambda.md)). Log from the first crank. Load and boost only after this and once knock
   can be detected ([ignition.md](ignition.md)).

**Key off at once when:** In Sync drops or RPM jumps while cranking; the light does not match the
lock angle or drifts with RPM; lambda leaner than 1.05 or richer than 0.75 for more than a few
seconds after start [assumed]; oil pressure does not rise within a few seconds; fuel duty [64]
above 85 %; idle MAP far from what the engine should pull.

## 7. Worked example

BMW M54 3.0 turbo, 1.2 bar peak, E85, 1000 cc/min injectors rated at 3 bar on 4 bar referenced,
high impedance, dead time 2.4 ms at 8 V to 0.8 ms at 16 V, 450 hp target, 60-2 with cam, COP at
2.2 ms, e-throttle, rev limit 7000:

```
python scripts/maxxecu_basemap.py --engine "BMW M54" --cylinders 6 --displacement 2979cc \
  --firing-order 1-5-3-6-2-4 --rev-limit 7000 --aspiration turbo --max-boost 1.2bar --fuel e85 \
  --injector-flow 1000cc --injector-pressure 3bar --fuel-pressure 4bar --injector-impedance high \
  --deadtime 8:2.4,10:1.6,12:1.2,14:0.95,16:0.8 --target-power 450hp --trigger 60-2 --cam yes \
  --ignition cop --dwell 2.2 --throttle ethrottle --mtune "<MTune folder>" --out m54.json
```

Output, run against MTune 1.162.1:

- Top candidates: `BMW M54 Turbo (VANOS 1800cc E85)`, `BMW M54 turbo (VANOS 2200cc E85)`, `BMW N54
  (E-Throttle, VANOS, E100, 1300cc)`. The first is the base. It is a cable-throttle map, so the
  script warns. The N54 map has e-throttle but another engine.
- Peak 7000 rpm at 221 kPa, base VE 82, lambda 0.78 (the base map's 0.83 richened to the E85
  floor, section 5): 10.75 ms, 63 % duty. The 450 hp target needs about 669 cc/min at 3 bar per
  injector at 85 %, and VE about 94 % at 7000 rpm and 221 kPa.
- Idle 900 rpm at 40 kPa: base VE 16 gives 1.22 ms, only 0.27 ms beyond dead time. That VE was tuned
  around 1642 cc injectors (section 4): expect to raise the idle cells, and fill the pulsewidth adder.
- Boost cut 241 kPa absolute; internal MAP 400 kPa is enough.
- 12 changes: `Engine Volume` 2979, `Fuel InjectorPredef` 0, `Fuel Injflow` 1000,
  `Fuel Injdeadtime TimePt` 2.4 ... 0.8, `Fuel Injdrv Use PHDriver` 0, `Fuel pressureadj` 4.0,
  `Revlimit RPM` 7000, `BoostCut MAP level` 241, `Ign Dwelltime` 2.2, and the three tables on RPM to
  7200 and MAP to 250 kPa. Cylinders, firing order, `Ign Method` and boost cut on already matched.

- Leftovers reported: user output 1 "Termostat", the VVT1 and VVT2 solenoid tests enabled, and
  `Inhibit Fuel`/`Inhibit Ignition` 0, so the tune is written with coils and injectors disconnected.

`maxxecu_tune.py apply` wrote the new tune and `check` gave 0 errors and two informational
findings: E85 stoich (tables made for that fuel) and knock, oil and EGT cuts off. The script was also run on all 172 base map files with two
fact sets (petrol NA four; petrol returnless six at 1.8 bar), and `apply` accepted every resulting
file; the 6 partial files are refused as a base.

## 8. Command sheet

Python 3.9 or later, from the skill folder. Nothing here talks to the ECU.

```
# 1. Rank base maps and preview the numbers (no file written).
python scripts/maxxecu_basemap.py --engine-file engine.json --mtune "<MTune folder>"
# 2. Same with a chosen base, writing the changes file (never overwrites).
python scripts/maxxecu_basemap.py --engine-file engine.json --mtune "<MTune folder>" \
    --base "<MTune folder>/BaseMaps/Engine/<map>.MaxxECU-save" --out changes.json
# 3. Write a NEW tune from it; the base stays untouched. Add --ignore-limits for 2-3 cylinders.
python scripts/maxxecu_tune.py apply base.MaxxECU-save changes.json -o new.MaxxECU-save --mtune "<MTune folder>"
# 4. Lint and compare.
python scripts/maxxecu_tune.py check new.MaxxECU-save --mtune "<MTune folder>"
python scripts/maxxecu_tune.py diff base.MaxxECU-save new.MaxxECU-save --only "Trigger,VE Table*"
# Someone else's tune: which vendor file it started from, then what changed since.
python scripts/maxxecu_tune.py origin their.MaxxECU-save --mtune "<MTune folder>"
# 5. Open new.MaxxECU-save in MTune, set the "by hand" list, then section 6.
```

`engine.json` keys are the flag names with underscores, for example
`{"cylinders": 4, "displacement": "2.0l", "firing_order": "1-3-4-2", "rev_limit": 7200,
"aspiration": "turbo", "max_boost": "1bar", "fuel": "gasoline", "injector_flow": "550cc"}`.
Every pressure needs a unit (`1bar`, `14.5psi`, `100kpa`); `max_boost` is gauge, `map_sensor`
absolute. Exit codes: 0 ok, 1 a check found an error, 2 bad input.

## 9. Flaws to look for

- A base map loaded as is: firing order, decoder, injector preset and sensor types of another car.
- The trigger judged by `Trigger Toothcount` on a map whose `Trigger Wheeltype` is not 1.
- `Fuel Injflow` entered at the rated pressure instead of converted to 3 bar, or a preset left in
  `Fuel InjectorPredef` after the flow was typed in.
- VE rescaled after an injector swap. The idle cells may need work; the rest should not.
- Dead-time list from the base map's injector kept with new injectors.
- Boost cut written as gauge boost (100 for 1 bar) while the field is absolute.
- MAP axis ending below peak MAP: every boost cell reads the last row.
- The default tune's 0.96 WOT lambda target left in, or a rich target with Multiply lambda off
  (it adds no fuel).
- An E85 or flex base map's spark run on petrol: knock from the first load.
- Returnless rail with pressure tracking left on "Fixed value": the ECU assumes constant pressure
  across the nozzle, so it runs rich in vacuum and lean in boost.
- Disable fuel or Disable ignition still ticked, or the lock angle still on, after the first start.
- A tune written with coils and injectors connected before fuel and ignition were disabled.
- A VE or spark table with a Z axis on a user output (VTEC) whose output has no conditions or drives
  no pin: one block is never used, or the wrong one always is.
- First tooth angle taken from another map and never checked with a light.
- A GEN1 map on GEN2 hardware (or the reverse): outputs the ECU lacks stay assigned.
- 2-3 cylinder tune refused by the limits check: the limit is stale, not the value.

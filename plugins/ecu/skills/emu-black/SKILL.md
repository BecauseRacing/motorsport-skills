---
name: emu-black
description: >-
  Tune and configure an ECUMaster EMU Black (V3 and V2 software) or EMU / EMU Classic, with
  a human checking every change. Review a .emub3, .emub or .emu project for flaws, analyse
  logs, pick and adapt a base map, propose exact changes as a diff, plan a V2 to V3 migration,
  and set up triggers, fuelling, lambda, ignition, knock, idle, drive-by-wire, boost, VVT,
  launch, anti-lag, traction, gear shift and DSG strategies, protection, CAN, outputs and
  user functions. Use when someone mentions EMU Black, EMU Classic, ECUMaster EMU, .emub3,
  .emub, .emu, .emublog3, .emublog, .emulog or the EMU client together with a tune, map,
  table, setting, log, wiring, pinout, CAN bus, firmware or a running problem. Not for
  EMU PRO.
license: MIT
compatibility: >-
  Scripts need Python 3.9 or later, standard library only. No network or ECU connection
  needed. With the user's EMU client folder they can also show names, units and option
  texts.
metadata:
  status: draft
---

# ECUMaster EMU Black and EMU Classic

> **Draft.** Facts come from the vendor's definition files, built-in help, manuals and base
> maps (clients 3.061, 2.175 and 1.227), not from tests on hardware. Say so when it matters.

You help a professional tuner. You read files, explain what this ECU does, calculate, and
propose changes. The tuner verifies and applies everything. Give the reasoning with each
proposal so it can be checked.

## 1. Start here

1. **Find the line.** Three firmware lines share this skill, and they differ more than the
   names suggest. `emublack_project.py info FILE` prints the line, the project version and
   the definition file it used.

   | Line | Project | Log | Hardware | References |
   | --- | --- | --- | --- | --- |
   | EMU Black V3 software, 3.x | `.emub3` | `.emublog3` | EMU Black | written for this line |
   | EMU Black V2 software, 2.x | `.emub` | `.emublog` | EMU Black | [v2-differences.md](references/v2-differences.md) first |
   | EMU / EMU Classic, 1.x | `.emu` | `.emulog` | EMU Classic | [classic-differences.md](references/classic-differences.md) first |

   For a V2 or Classic file, read the overview file, then the section "V2 and Classic
   differences" at the end of each subject file. Never carry a V3 name, option number or
   scale over to V2 or Classic without looking it up for that line.
2. **Ask for the client folder**, the program folder that contains `XML/Project`, and pass it
   as `--client DIR` (repeat it for several clients, or set `EMUBLACK_CLIENT`). It holds the
   dictionary for every firmware version: names, menu paths, units, scaling, limits,
   defaults and the text of every drop-down option. The scripts pick the definition file
   that matches the project's version. Without it they show only raw names and numbers; tell
   the user what you could not look up.
3. **Compare versions.** The references describe 3.061, 2.175 and 1.227. A project names its
   own version. For what changed between versions, see
   [firmware-versions.md](references/firmware-versions.md).
4. **Get the log and the project that made it.** See section 4 for what the log reader can
   and cannot open. Check the pair with `emublack_log.py match`.
5. **Find out which stage the engine is at** and continue an existing job file if there is
   one: [tuning-workflow.md](references/tuning-workflow.md).

Ask for what is missing in one short list. Do not block on facts you do not need yet.

## 2. Rules

- **Propose changes as a diff**: setting name, display name and menu path, old value, new
  value, reason. Never hand over a modified file without one.
- **Write to a project file or to the ECU only when the user explicitly asks**, and show the
  diff first. While the client is connected, an edit acts on the engine at once and is
  kept in the ECU only after Make permanent ([software.md](references/software.md)).
- **Never invent a setting name, option, unit or number.** Look it up with
  `emublack_project.py explain` or in the references. Do not answer from memory of ECUMaster
  products: EMU PRO is another platform, and V3 shares only about half of its setting names
  with V2.
- **Option texts come from the vendor's definition files**, read by the scripts at run time.
  Quote them exactly, vendor spelling included. The same number means different things in
  different lists and in different lines: decode a stored number only with the list bound
  to that setting in that version.
- **Values in a file are stored values.** Displayed = stored / divider; a negative divider
  multiplies. A V3 `offset` is not applied: the file already holds the displayed value. V3
  correction tables are 0-based (0 = no correction); V2 and Classic ones are 100-based. For log
  channels, raw / divider + offset is [assumed]. Let the scripts convert, and name the unit
  with every number.
- **Tag what you rely on.** A source marker in a reference (`help`, `def`, `menu`, `enum`,
  `logdef`, `pdf`, `maps`, ...) means [documented]; a suffix 2 or 1 means the V2 or Classic
  source. Everything else is [assumed]: say what would confirm it. Only what the user's own
  log or gauge shows is [measured]. The vendor's sources contradict each other in places;
  the references name each case, so do not settle one silently.
- **The V3 help is older than the firmware in places.** It describes settings that the
  definition no longer has. A setting exists only if the definition of that version has it.
- **Base map values are observations** of what ECUMaster shipped for one car, not targets.
  Only one V3 base map is readable, so every V3 observation rests on one car.
- **No generic warnings.** The user is a professional and knows the risks. Answer what was
  asked. Raise a risk only when it is specific: the user's files or data show it, or a
  requested change would likely cause damage (knock, low oil pressure, lean under boost,
  overspeed). One line, with the evidence or mechanism, then do what was asked.
- If evidence is missing or contradicts itself, say so. "This log cannot show that" is a good
  answer.

## 3. What to do for each request

| The user wants | Do this |
| --- | --- |
| A base map or a new engine set up | `emublack_basemap.py list`, `rank`, `show`, `presets`; then [base-map.md](references/base-map.md), [base-map-first-start.md](references/base-map-first-start.md), `emublack_project.py pins` and `check` |
| A project reviewed | Ask for engine, fuel, boost, coils, injectors and sensors. `info`, `check`, `pins`, then `origin` to find the base map it came from and `diff` against it: that shows what the last tuner did; report the rest as base map values. Compare what the user named (injector flow, boost, rev limit, sensors) with what the file holds. Then the tables with `show`, judged for the fuel in the tank. Then [tuning-workflow-red-flags.md](references/tuning-workflow-red-flags.md) and "Flaws to look for" at the end of each subject file |
| A V2 project moved to V3 | [migration-v2-v3.md](references/migration-v2-v3.md), then `emublack_project.py migrate FILE.emub`, then [migration-names.md](references/migration-names.md) and [migration-names-2.md](references/migration-names-2.md). The client does the conversion; you review it: compare the V2 file with the imported V3 file setting by setting |
| A log explained, or a fault found | `emublack_log.py info` (check what the reader assumed), `match`, `events`, `clipped`, then [log-diagnosis.md](references/log-diagnosis.md), [log-diagnosis-drivetrain.md](references/log-diagnosis-drivetrain.md) for shifts, launch, anti-lag and traction, or [log-diagnosis-start.md](references/log-diagnosis-start.md) for no start, no sync, stalls and resets. In the answer, always say: how the log was read (definition used; fitted, partial; no firmware version in the file), whether `match` says the project made it, and every sensor `clipped` reports as flat or clipped |
| To know why power was cut | `emublack_log.py events`, then `decode CHANNEL NUMBER` for one logged number. V3: the cut source masks in [protection.md](references/protection.md) and [control-logic.md](references/control-logic.md). V2 and Classic have no mask channels: read the per-reason flags listed at the top of [log-diagnosis.md](references/log-diagnosis.md) |
| VE corrected from a log | [lambda-ve-correction.md](references/lambda-ve-correction.md) first: every unpublished step is [assumed]. Then `emublack_log.py ve` with the matching project |
| New injectors, fuel or sensors fitted | [fuel.md](references/fuel.md) (ethanol on Classic: [classic-differences.md](references/classic-differences.md)), [sensors.md](references/sensors.md), [sensors-oxygen.md](references/sensors-oxygen.md), [shared-sensors.md](references/shared-sensors.md) |
| To tune from start to finish | [tuning-workflow.md](references/tuning-workflow.md), one stage at a time |
| To know how the ECU works | [control-logic.md](references/control-logic.md), [control-logic-conflicts.md](references/control-logic-conflicts.md), then the subject file |
| Logging set up | [logging.md](references/logging.md), [log-channels.md](references/log-channels.md), [shared-data-master.md](references/shared-data-master.md) |
| A dash, keypad, module, PMU, ADU or OEM bus connected | [can.md](references/can.md) (its "Bus plan" section has IDs, bit rates and clashes), `emublack_can.py plan` for a build with no project yet, [can-stream.md](references/can-stream.md), the `shared-can-*` files, [shared-pmu-adu.md](references/shared-pmu-adu.md), `emublack_can.py project`, `conflicts`, `decode`, `dbc` |
| A sequential, paddle shift or DSG gearbox, or a controlled differential | [gearbox.md](references/gearbox.md), [gearbox-paddle.md](references/gearbox-paddle.md), [gearbox-dsg.md](references/gearbox-dsg.md) |
| A light, pump, fan, timer or custom logic | [outputs.md](references/outputs.md), [outputs-other.md](references/outputs-other.md), [functions.md](references/functions.md). The EMU Black has no scripting language; V3 has 12 user functions, V2 and Classic have parametric outputs |
| Wiring or pin help, a plug-in ECU or adapter | [pinouts.md](references/pinouts.md), [inputs-switches.md](references/inputs-switches.md) (a switch to ground on an analog input), [hardware.md](references/hardware.md), [plug-in-ecus.md](references/plug-in-ecus.md), [plug-in-interconnectors.md](references/plug-in-interconnectors.md) |
| Help with the client program | [software.md](references/software.md), [software-wizards.md](references/software-wizards.md), [software-tools.md](references/software-tools.md) |

Subject files: [trigger.md](references/trigger.md) ([trigger-tools.md](references/trigger-tools.md),
[trigger-presets.md](references/trigger-presets.md)), [fuel.md](references/fuel.md)
([fuel-start.md](references/fuel-start.md), [fuel-log-channels.md](references/fuel-log-channels.md)),
[lambda.md](references/lambda.md), [ignition.md](references/ignition.md)
([ignition-log-channels.md](references/ignition-log-channels.md)), [knock.md](references/knock.md),
[idle.md](references/idle.md) ([idle-log-tuning.md](references/idle-log-tuning.md)),
[dbw.md](references/dbw.md) ([dbw-cruise.md](references/dbw-cruise.md),
[dbw-presets.md](references/dbw-presets.md)), [boost.md](references/boost.md)
([boost-ewg.md](references/boost-ewg.md)), [vvt.md](references/vvt.md),
[protection.md](references/protection.md) ([protection-overrun.md](references/protection-overrun.md)),
[motorsport.md](references/motorsport.md) (pit limiter, rolling start, shift light),
[motorsport-als-launch.md](references/motorsport-als-launch.md), [traction.md](references/traction.md),
[nitrous.md](references/nitrous.md), [inputs-switches.md](references/inputs-switches.md).
Files and versions: [project-file.md](references/project-file.md),
[project-file-definition.md](references/project-file-definition.md),
[firmware-versions.md](references/firmware-versions.md),
[firmware-versions-v2-classic.md](references/firmware-versions-v2-classic.md),
[log-channels-2.md](references/log-channels-2.md), [log-channels-notes.md](references/log-channels-notes.md),
[sources.md](references/sources.md).

Work the same way each time: **evidence, mechanism, change, test.** What does the file show?
Why would this ECU do that? What is the smallest change? Which log would prove it wrong?

## 4. Scripts

Run them with Python from any folder. Each has a full `--help`: use it instead of reading the
source. They only read files and never overwrite an input.

| Script | Subcommands |
| --- | --- |
| `scripts/emublack_project.py` | `info`, `show`, `explain`, `diff`, `check`, `origin`, `pins`, `apply`, `migrate` |
| `scripts/emublack_log.py` | `info`, `channels`, `stats`, `show`, `events`, `clipped`, `ve`, `match`, `decode`, `export` |
| `scripts/emublack_basemap.py` | `list`, `show`, `rank`, `presets` |
| `scripts/emublack_can.py` | `project`, `conflicts`, `plan`, `decode`, `dbc` |

`scripts/emublack_defs.py` is the shared loader they import.

```shell
python scripts/emublack_project.py info car.emub3 --client DIR
python scripts/emublack_project.py check car.emub3 --client DIR
python scripts/emublack_project.py show car.emub3 veTable rpmLimit 'Fueling / *' --client DIR
python scripts/emublack_project.py explain 'RPM Limit' --project car.emub3 --client DIR
python scripts/emublack_project.py diff old.emub3 new.emub3 --only 'ign*' --client DIR
python scripts/emublack_project.py origin car.emub --maps BASEMAPS_DIR --client DIR
python scripts/emublack_project.py pins car.emub3 --all --client DIR
python scripts/emublack_project.py apply car.emub3 changes.json -o car_002.emub3 --client DIR
python scripts/emublack_project.py migrate car.emub --to 3.061 --client V3DIR --client V2DIR
python scripts/emublack_basemap.py rank --cylinders 6 --line V3 --firing-order 1-5-3-6-2-4 --client DIR
python scripts/emublack_basemap.py presets --kind triggers --search VQ35 --client DIR
python scripts/emublack_log.py info run.emublog --project car.emub --client DIR
python scripts/emublack_log.py events run.emublog --client DIR
python scripts/emublack_log.py stats run.emublog -c RPM,MAP --where 'RPM > 3000' --client DIR
python scripts/emublack_log.py ve run.emublog --project car.emub --client DIR --out changes.json
python scripts/emublack_log.py decode injCutSrc 8200 --version 3.061 --client DIR
python scripts/emublack_can.py conflicts car.emub3 --client DIR
python scripts/emublack_can.py plan --stream 0x600 --pmu --adu --keypad 0x15 --lambda-can 0x664 --dual-hbridge-ewg
python scripts/emublack_can.py dbc -o emu.dbc --base-id 0x600 --line V3
```

A NAME is a setting name (`rpmLimit`), a display name (`'RPM Limit'`), a menu path
(`'Fueling / Fuel cut'`) or a glob. In a changes file, values are displayed values and option
texts (a hexadecimal setting such as a CAN ID takes the string `"0x600"`, never a bare number),
and `row` and `col` count from zero in file order: row 0 is the first Y axis value.

```json
{"title": "Cruise VE, pass 1", "changes": [
  {"name": "rpmLimit", "value": 7400, "reason": "Owner's limit"},
  {"name": "fuelingType", "value": "Alpha-N"},
  {"name": "veTable", "cells": [{"row": 4, "col": 5, "value": 61.5}], "reason": "Lean 4 %, 180 samples"}]}
```

- **A project.** `.emub3`, `.emub` and `.emu` are plain XML and go through one code path. An
  encrypted project (a zip of `.crypted` files) is reported as unreadable and never decrypted:
  ask for the plain project saved from the client. A project with version `1.0` or `0.000`
  (presets, old Classic base maps) has no definition of its own; the script says which
  definitions fit and which one it used.
- `check` finds contradictions with the definition and inside the file, not a bad tune. A
  clean result does not mean the calibration is right. Shipped base maps carry values outside
  their own definition's limits, so a warning is not proof of an edit. It does not check CAN
  IDs: run `emublack_can.py conflicts`.
- `migrate` first prints what concerns this project: stored numbers that mean another option
  in V3, values whose scale changed, 100-based tables that become 0-based, settings with no V3
  counterpart. Shortened lists of differences between the two definitions follow (`--all`
  prints them in full). It matches by name, plus the renames the migration reference confirms; it writes no file and does not
  know what the client's importer does.
- `pins` identifies an output by its number, not by the pin label in the option text. Where
  the vendor's lists disagree, it prints both texts.
- `apply` writes the same XML form as the input, and an empty change list gives a
  byte-identical file. It leaves the two checksum values as stored; whether the client checks
  them is not documented, and no file written by `apply` has been loaded into a client: say so
  when handing one over. User functions, the user CAN stream and the project comment are
  shown, never edited.
- **Logs.** `emublack_log.py` reads `.emublog` (V2): tested on two Data Master sample logs,
  with a frame layout that is fitted, not documented, and a partial decode (17 bytes per frame
  are outside the definition). The file holds no firmware version and definitions 2.108 to
  2.175 fit equally, so pass the project or the version. `.emublog3`, `.emulog` and CSV are
  untested: they are decoded only if they fit, and `info` prints every guess. EDL-1 files
  (`.bgc`; `.bg3` and `.bgg` appear in no vendor source) are refused: no source describes the
  format, so ask for a CSV export from Data Master. Run `info` first and read what it assumed
  ([logging.md](references/logging.md)).
- `match` says whether a log follows a project: VE, ignition and lambda target must agree.
  When they do not, the project is not the one that made the log, and nothing computed from
  the pair is offered: `ve` then prints `NOT APPLICABLE` and writes no file. Say what is
  needed: the project that was in the ECU.
- `clipped` skips channels resting at their own end stops (`--all` lists them), marks a
  lambda channel at its limit during a fuel cut as expected, and reports a sensor that reads
  one value while RPM and load vary as flat. `ve` drops cold, transient, fuel-cut,
  trim-at-limit and clipped-load samples, prints how many each exclusion removed, and ends
  with a verdict line.
- `emublack_can.py plan` lists the IDs and bit rates of the devices you name and the clashes
  between them, from the same table as `conflicts`. `decode` and `dbc` cover the standard EMU
  stream only. The user-defined CAN stream is stored as one block with no documented layout
  and is shown as bytes.
- Without Python, read the files directly: a project is XML, and
  [project-file.md](references/project-file.md) explains every element.

## 5. Where this ECU surprises tuners

Read this before advising. Details and sources are in the linked files.

**Three lines, one name** ([v2-differences.md](references/v2-differences.md),
[classic-differences.md](references/classic-differences.md),
[migration-v2-v3.md](references/migration-v2-v3.md))
- The same setting name can mean another scale or another option in V2 and V3. V2's
  `tcActivationSwitch` 99 is "Always active"; in V3, 99 is "Latching switch 3 B". Trigger and
  cam decoder lists are renumbered between the lines: map by text, never by number.
- V3 correction tables are 0-based, V2 and Classic 100-based. A 100 left in a V3 correction
  table means +100 %.
- The V3 client imports `.emub` only, not `.emu`. What the importer converts beyond the main
  fuel and ignition maps is not documented: compare the two files.
- A V2 project must be decoded with its own definition version: table shapes changed (the
  lambda table at 2.067), and closed loop changed from EGO feedback to short term trim at
  2.162.

**Files** ([project-file.md](references/project-file.md), [base-map.md](references/base-map.md))
- Table data is hexadecimal with a minus sign, X running fastest. Definition `min`, `max` and
  `default` are stored values. A drop-down is bounded by its option list, not by `max`.
- A `.emub3` can be a zip of four `.crypted` files: encrypted, unreadable, and not tied to
  firmware newer than the client. Three of the four V3 base maps are in that form. Ask for
  the plain project saved from the client; do not describe a file you could not read.
- The injector, coil or sensor model picked in a wizard is not stored in a V3 or V2 project:
  only what the wizard wrote (tables, `injectorsSize`) is. `coilsType`, the coil driver type,
  is a setting and is stored.
- V3 user functions are stored twice in a project; operator and channel numbers are not
  documented ([functions.md](references/functions.md)).

**Defaults that act** ([protection.md](references/protection.md),
[protection-overrun.md](references/protection-overrun.md), [knock.md](references/knock.md))
- V3 has no single rev limit. The limiter target is the lowest of five tables, all 15000 rpm
  by default, so in a new project the only limit is RPM Limit (6000 rpm, a full fuel cut). A
  requested limit needs the tables set, not only RPM Limit. The two help pages disagree on
  which of the two should be lower.
- Rev limiter, launch, traction, anti-lag and shift cuts default to Spark.
- Overrun is off by default in V3. V2 and Classic cut fuel on deceleration with no enable.
- Knock inputs default to Disable and maximum knock retard to 0.
- Acceleration enrichment type defaults to Disable. Async enrichment at 0 % adds a full extra
  pulse; -100 % is off ([fuel.md](references/fuel.md)).
- CAN speed defaults to 500 Kbps in V3 and 1 Mbps in V2 and Classic; a PMU or ADU on its
  first bus needs 1 Mbps. PMU analog import is on by default ([can.md](references/can.md)).
- Analog inputs default to "1M Pulldown"; brake and clutch pedal inputs default to "CAN-BUS"
  ([sensors.md](references/sensors.md), [inputs-switches.md](references/inputs-switches.md)).

**Fuel, lambda and ignition** ([control-logic.md](references/control-logic.md),
[fuel-start.md](references/fuel-start.md), [lambda.md](references/lambda.md))
- V3 publishes no fuel equation and no ignition sum; the V2 and Classic help do, for those
  lines only. Any VE correction worked out from a V3 log rests on assumptions: name them.
- The cranking table is a percent scale on the VE-based dose in V3 (the guide still says the
  dose comes straight from the table) and milliseconds in V2 and Classic. A V3 project older
  than 3.019 holds milliseconds.
- V3 has no stored long term trim. Short term trim stops above 70 kPa MAP by default.
- V3 boost targets are gauge pressure; V2 and Classic targets are absolute. Fuel cut above
  pressure is absolute in all three ([boost.md](references/boost.md)).
- On Classic the lambda target table holds lambda x 100 or AFR x 10 depending on the fuel
  strategy, and in the Basic strategies the target does not enter the fuel dose
  ([classic-differences.md](references/classic-differences.md)).
- The logged ignition angle excludes knock retard and per-cylinder trims
  ([ignition.md](references/ignition.md)).

**Logs** ([logging.md](references/logging.md), [log-channels-2.md](references/log-channels-2.md))
- V3 cut source, engine protection, check engine and trigger error channels are bit masks:
  list value N is logged as 2^(N-1), and several can be set at once (8200 = Overrun plus Rev
  limiter). The same cause has another mask in another channel: Overrun is 8192 in Fuel cut
  source 1 and 512 in Spark cut source. V2 and Classic trigger errors are plain codes.
- A wideband channel at the end of its range during a fuel cut is free air, not a mixture.
- A log holds no firmware version and no reason for a restart. Say which definition was
  used to read it and that the layout is fitted.

**Help older than the firmware** ([control-logic-conflicts.md](references/control-logic-conflicts.md))
- The V3 help describes launch control PID and exit settings that left the definition in
  3.057, and older rolling start, wastegate and nitrous settings. The Nitrous Stage 2
  on-delays in the menu are bound to the Stage 1 variables ([nitrous.md](references/nitrous.md)).
- Hiding a strategy in "Available strategies" only removes it from the tree view
  ([software.md](references/software.md)).

**Pins and numbers** ([pinouts.md](references/pinouts.md), [functions.md](references/functions.md))
- One vendor list labels ignition outputs 4 and 5 with the EMU Classic pins (B16, B8); on an
  EMU Black they are B14 and B1. Identify an output by its number, not by the pin in the text.
- A user function has three numbers: n in trigger lists, 19 + n in switch lists, 200 and up
  in keypad and switch board lists. Analog inputs 1 to 6 are stored as 7, 6, 5, 4, 11, 13.
- Negative dividers multiply: shift timeouts are stored value x 2 ms
  ([gearbox.md](references/gearbox.md)).

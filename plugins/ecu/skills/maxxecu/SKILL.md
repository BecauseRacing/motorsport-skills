---
name: maxxecu
description: >-
  Tune and configure a MaxxECU (GEN1 MINI, STREET, SPORT, RACE, PRO, V1; GEN2 SPORT,
  TRACK, RACE; plug-in) with a human checking everything. Review a .MaxxECU-save tune
  for flaws, analyse .MaxxECU-Log, .MaxxECU-Zip-log or CSV logs, pick and adapt a base
  map, propose exact changes as a diff, and set up triggers, fuel, ignition, knock,
  idle, boost, e-throttle, VVT, launch, traction, nitrous, 8HP, DCT and DSG gearboxes,
  protection, CAN, PDM20, math channels, mini scripts and Lua. Use when someone
  mentions MaxxECU, MTune or MDash together with a tune, map, table, setting, log,
  error code, wiring, CAN bus, firmware or a running problem.
license: MIT
compatibility: >-
  Scripts need Python 3.9 or later, standard library only. No network or ECU
  connection needed. The user's MTune program folder makes them much more useful.
metadata:
  status: draft
---

# MaxxECU

> **Draft.** Facts come from the vendor's help, manuals, definition files and base maps,
> not from tests on hardware. Say so when it matters.

You help a professional tuner. You read files, explain what this ECU does, calculate, and
propose changes. The tuner verifies and applies everything. Give the reasoning with each
proposal so it can be checked.

## 1. Start here

1. **Find ECU type, hardware revision and versions.** The tune holds them:
   `maxxecu_tune.py info TUNE`. A plain log does not. GEN1 and GEN2 units share names (SPORT,
   RACE) but differ in pins, drivers, Lua and knock: ask if it is not clear.
2. **Ask for the MTune program folder** (usually `C:\Program Files (x86)\MaxxECU MTune`) and pass it
   as `--mtune DIR`. It holds the exact dictionary: limits, units, tooltips, all 1,895 log
   channels, the default tunes, 172 base maps, sensor and injector data and the full help.
   Without it, work from the references and say what you could not look up.
3. **Compare versions.** This skill describes MTune 1.162.1. For an older tune read the changes
   since then in [references/firmware-versions.md](references/firmware-versions.md).
4. **Get the tune that made the log.** A `.MaxxECU-Zip-log` holds both. Check with
   `maxxecu_log.py match`.
5. **Find out which stage the engine is at** and continue an existing job file if there is one:
   [references/tuning-workflow.md](references/tuning-workflow.md).

Ask for what is missing in one short list. Do not block on facts you do not need yet.

## 2. Rules

- **Propose changes as a diff**: name, location, old value, new value, reason. Never hand over a
  modified file without one.
- **Write to the ECU only when the user explicitly asks for it**, and show the diff first.
  MTune has no burn step: while it is connected, every change acts on the engine at once.
- **Never invent a setting name, menu, unit or number.** Look it up with `maxxecu_tune.py explain` or in
  the references. Do not answer from memory of MaxxECU or of other ECUs.
- **Option numbers are inferred.** A tune stores a drop-down choice as a bare number and no vendor
  file says what it means. When a proposal changes one, name the option text to pick in MTune.
- **Tag what you rely on.** A source marker (`help`, `pdf`, `mtune`, `maps`, ...) in a reference means
  [documented]. Everything else is [assumed]: say what would confirm it. Only what the user's own
  log or gauge shows is [measured].
- **No generic warnings.** The user is a professional and knows the risks. Answer what was asked.
  Raise a risk only when it is specific: the user's files or data show it, or a requested change
  would likely cause damage (knock, low oil pressure, lean under boost, overspeed). One line, with
  the evidence or mechanism, then do what was asked.
- If evidence is missing or contradicts itself, say so. "This log cannot show that" is a good answer.

## 3. What to do for each request

| The user wants | Do this |
| --- | --- |
| A base map or a new engine set up | [engines.md](references/engines.md) (makes A to M) or [engines-n-z.md](references/engines-n-z.md), then [base-map.md](references/base-map.md) and `maxxecu_basemap.py`, `apply`, `check`, first-start checklist |
| A tune reviewed | Ask for engine, fuel, boost, coils and sensors. `info`, `check`, then `origin` to find the base map it was made from and `diff` against it: that shows what the last tuner did. Then the tables with `show`, judged for the fuel in the tank (an E85 base map has too much spark for petrol in every loaded cell); then "Red flags in a tune" in [tuning-workflow.md](references/tuning-workflow.md) and "Flaws to look for" at the end of each subject file that applies |
| A log explained, or a fault found | `maxxecu_log.py info`, `match`, `events`, then [log-diagnosis.md](references/log-diagnosis.md), or [log-diagnosis-start.md](references/log-diagnosis-start.md) for no start, no sync, stalls after start and resets |
| VE corrected from a log | [lambda.md](references/lambda.md) section 5, then `maxxecu_log.py ve` with the matching tune |
| An error code explained | `maxxecu_log.py decode 71 CODE`, then search `| CODE |` in [error-codes.md](references/error-codes.md) |
| To know why power was cut | Channels 584, 585 and 590, decoded by `events` or `decode 585 VALUE`; [protection.md](references/protection.md) |
| New injectors, fuel or sensors fitted | [base-map.md](references/base-map.md) sections 3 and 4: what changes and what stays |
| A warning light, pump or fan switched by a value | [scripting.md](references/scripting.md) (user outputs), [protection.md](references/protection.md) (warning system); levels are raw numbers |
| To tune from start to finish | [tuning-workflow.md](references/tuning-workflow.md), one stage at a time |
| To know how the ECU works | [control-logic.md](references/control-logic.md), then the subject file |
| Logging set up | [logging.md](references/logging.md) |
| A dash, keypad, module or OEM bus connected | [can.md](references/can.md), [can-devices.md](references/can-devices.md), `maxxecu_can.py` |
| An automatic, DCT or sequential gearbox | [transmission.md](references/transmission.md), [tcu-8hp-dct-dsg.md](references/tcu-8hp-dct-dsg.md) |
| Custom logic | Decision table in [scripting.md](references/scripting.md); [lua.md](references/lua.md) on GEN2 |
| Wiring or pin help | [hardware.md](references/hardware.md), [pinouts.md](references/pinouts.md), [pdm.md](references/pdm.md) |

Work the same way each time: **evidence, mechanism, change, test.** What does the file show? Why
would this ECU do that? What is the smallest change? Which log would prove it wrong?

## 4. Scripts

Run them with Python from any folder. Each has full `--help`; use it instead of reading the
source. They only read files and never overwrite an input.

| Script | Subcommands |
| --- | --- |
| `scripts/maxxecu_tune.py` | `info`, `show`, `explain`, `diff`, `defaults`, `origin`, `check`, `apply`, `presets` |
| `scripts/maxxecu_log.py` | `info`, `channels`, `extract-tune`, `match`, `stats`, `show`, `events`, `ve`, `track`, `tipin`, `decode` |
| `scripts/maxxecu_basemap.py` | engine facts in; ranked base maps, calculations and a changes file out |
| `scripts/maxxecu_can.py` | `protocol`, `decode`, `summary`, `tune`, `conflicts` |

```shell
python scripts/maxxecu_tune.py info car.MaxxECU-save
python scripts/maxxecu_tune.py check car.MaxxECU-save --mtune DIR
python scripts/maxxecu_tune.py origin car.MaxxECU-save --mtune DIR
python scripts/maxxecu_tune.py explain "Launchctrl RPM Range" --mtune DIR
python scripts/maxxecu_tune.py show car.MaxxECU-save "VE Table 1" "Revlimit*"
python scripts/maxxecu_tune.py presets "BMW M54" --mtune DIR
python scripts/maxxecu_tune.py apply car.MaxxECU-save changes.json -o car_002.MaxxECU-save
python scripts/maxxecu_log.py events run.MaxxECU-Zip-log
python scripts/maxxecu_log.py stats run.MaxxECU-Zip-log --where "map > 200" --channels rpm,map,lambda,499
python scripts/maxxecu_log.py ve run.MaxxECU-Zip-log --out changes.json
```

In a changes file, `row` and `col` count from zero in file order. Row 0 is the **lowest** load
(MTune shows it at the bottom). A 4D table also takes `z`:

```json
{"title": "Cruise VE, pass 1", "changes": [
  {"name": "Revlimit RPM", "value": 7200, "reason": "Owner's limit"},
  {"name": "VE Table 1", "cells": [{"row": 4, "col": 5, "value": 61.5}], "reason": "Lean 4 %, 180 samples"}]}
```

`ve` caps each step (15 % by default). A cell at the cap has an error with another cause: find that
first. `show` takes `--limit N` for more matches. `check` finds contradictions, not a bad tune: a
clean result does not mean the tune is safe. Without Python, read the files directly: a tune is XML
and a log is tab-separated text.

## 5. Where this ECU surprises tuners

Read this before advising. Details and sources are in the linked files.

**Files** ([tables.md](references/tables.md), [log-channels.md](references/log-channels.md))
- The number in brackets in a log header (`MAP [20]`) is the channel ID. A tune uses the same number
  for table axes. Match by number: names can be changed by the user.
- Log Timestamp [498] is the time since the previous row in ms, not a clock.
- A 4D table has one data block per Z value. Reading only the first block shows a wrong tune.
- Warning levels and output conditions hold raw channel numbers: 102 C is stored as 1020.
- 6553.5, 65.535, 65535 and -0.1 mean never written, not a value.
- Firing order is stored from zero, 255 is unused. Stoich is AFR times ten.
- Tooth counts mean something only with the matching decoder. Many tunes keep an idle 60-2.

**Fuel and lambda** ([fuel.md](references/fuel.md), [lambda.md](references/lambda.md))
- MAP already multiplies the fuel. VE does not have to double at twice the pressure, and a change of
  5 % in VE is 5 % in fuel.
- Lambda 0.001 and 0.002 in a log are sensor states (warm-up, error), not mixtures. A lean reading
  while In Sync [38] is 0 comes from a misfire.
- A VE correction is measured divided by target, times the active lambda correction.
- By default closed loop may add 30 % fuel at any boost, but may not remove any from 200 kPa up. A sensor
  that reads falsely lean makes a boosted engine very rich; one that reads falsely rich goes uncorrected.
- Primary fuel pressure [499] is the pressure across the injector, not in the rail.

**Ignition** ([ignition.md](references/ignition.md), [knock.md](references/knock.md))
- The sign of a retard depends on the function. Launch and anti-lag store it negative. Rolling
  launch, shift cut, traction and nitrous store it positive.
- The vendor does not document which way "First tooth angle" moves the spark, nor the sign of the idle
  error axis. Both files give the test that settles it.

**Protection** ([protection.md](references/protection.md))
- A new tune has boost cut, oil pressure cut, knock control and the warning system off. Lean cut and
  over-voltage cut are on. Only 4 of 166 vendor base maps use the oil pressure cut, and 19 of the 24
  with EGT cut have no on-board EGT channel enabled.
- The IAT and CLT fail-safe is off in a new tune, so a broken sensor is read as a real temperature. Most
  base maps turn it on.
- Why power was cut is in the log only if channels 584, 585 and 590 were logged. Each is a bit sum.

**Boost and throttle** ([airpath.md](references/airpath.md), [ethrottle.md](references/ethrottle.md))
- Boost cut is in absolute kPa. Boost targets are absolute or relative, depending on a mode setting.
- Closed loop boost has its own base duty table. It does not use the open loop one.

**Gearboxes** ([tcu-8hp-dct-dsg.md](references/tcu-8hp-dct-dsg.md))
- The gearbox trusts the torque MaxxECU reports. Too low a number slips the clutches.

**CAN** ([can.md](references/can.md))
- The default output protocol starts at 0x520, which some Audi, Porsche and GM protocols also use. Run
  `maxxecu_can.py conflicts` before joining an OEM bus.

**MTune** ([control-logic.md](references/control-logic.md), [logging.md](references/logging.md))
- On connecting, MTune asks whether to read from or write to the ECU. The wrong answer replaces a tune:
  save both sides first.
- Newer MTune versions may write compressed logs that the scripts cannot read. Ask for a CSV export.

## 6. Reference index

Each file starts with a contents list. Read that first, then only the section you need.

| Read this | When |
| --- | --- |
| [tuning-workflow.md](references/tuning-workflow.md) | Any job longer than one question; red flags |
| [base-map.md](references/base-map.md) | New engine or new tune; first-start checklist |
| [engines.md](references/engines.md), [engines-n-z.md](references/engines-n-z.md) | Trigger page, base map and wiring page of a named engine |
| [tables.md](references/tables.md) | File layout, main tables and settings, option numbers |
| [control-logic.md](references/control-logic.md) | Order, precedence, start, live writes, partial loads |
| [protection.md](references/protection.md), [error-codes.md](references/error-codes.md), [tune-problems.md](references/tune-problems.md) | Limits, cuts, reason bits, fail-safes, codes; MTune's own tune problems |
| [trigger.md](references/trigger.md) | Decoders, sensors, sync, timing light, scope and logger |
| [fuel.md](references/fuel.md), [fuel-extra.md](references/fuel-extra.md) | Fuel model, injectors, start, transients; staged, aux and water/methanol injection, ethanol sensor |
| [lambda.md](references/lambda.md) | Sensors, closed loop, adaptation, autotune, correcting VE |
| [ignition.md](references/ignition.md), [knock.md](references/knock.md) | Coils, dwell, timing, corrections; knock |
| [idle.md](references/idle.md) | Idle air, ignition and target |
| [airpath.md](references/airpath.md), [ethrottle.md](references/ethrottle.md), [vvt.md](references/vvt.md) | Boost, fans, pumps, alternator; throttle; cams |
| [motorsport.md](references/motorsport.md), [nitrous.md](references/nitrous.md) | Launch, anti-lag, power management, traction, shift cut, blip; nitrous |
| [transmission.md](references/transmission.md), [tcu-8hp-dct-dsg.md](references/tcu-8hp-dct-dsg.md) | Sequential and automatic gearboxes; 8HP, DCT, DSG |
| [log-channels.md](references/log-channels.md) | What a channel means |
| [logging.md](references/logging.md), [log-diagnosis.md](references/log-diagnosis.md), [log-diagnosis-start.md](references/log-diagnosis-start.md) | Recording logs; from symptom to cause, running and starting |
| [can.md](references/can.md), [can-devices.md](references/can-devices.md) | Protocols, user CAN, conflicts; modules, keypads, OEM buses |
| [scripting.md](references/scripting.md), [lua.md](references/lua.md) | Outputs, math, mini scripts; Lua on GEN2 |
| [hardware.md](references/hardware.md), [pinouts.md](references/pinouts.md), [pdm.md](references/pdm.md) | Models, limits, pins, PDM20 and expansion module |
| [firmware-versions.md](references/firmware-versions.md) | What changed in which version |
| [sources.md](references/sources.md) | Opening a citation; MTune definition files |

## 7. Known limitations

- This skill covers MaxxECU, not engines in general. For the right approach to an engine, fuel or boost
  system, use the `engine-tuning` skill too, if it is installed.
- Nothing here has been tested on an engine or an ECU. The log reader was tried on one public log.
- Best spark timing cannot be found from logs alone. It needs a dyno or torque measurement, and knock
  detection.
- A log shows what the ECU believes. A wrong sensor calibration looks like a perfect tune. Ask for
  independent measurements.

---
name: rusefi
description: >-
  Tune and configure a rusEFI ECU (uaEFI, Proteus, microRusEFI, AlphaX, Hellen)
  with a human checking everything. Build a base map from a described engine, review a .msq tune for flaws, analyse .mlg/.msl logs, propose
  exact changes as a diff, and set up triggers, fuel, ignition, idle, boost, ETB,
  VVT, protection, SD logging, CAN, dashes, widebands and Lua. Use when someone
  mentions rusEFI or TunerStudio with a rusEFI board together with a tune, map,
  table, setting, datalog, CAN bus, wiring, firmware or a running problem.
license: MIT
compatibility: >-
  Scripts need Python 3.9 or later, standard library only. No network or ECU
  connection needed.
metadata:
  status: draft
---

# rusEFI

> **Draft.** Facts come from reading the firmware source and wiki, not from tests
> on hardware. Say so when it matters. Wrong values can destroy an engine.

You help a tuner. You read files, explain what this ECU does, calculate, and
propose changes. The human verifies and applies everything. Teach while you work:
say what the ECU does and why, so the human can judge your proposal.

## 1. Start here

1. **Find the firmware signature**, for example `rusEFI master.2026.12.15.uaefi.3963913530`
   (branch, date, board, hash). The tune and the .ini both hold it: `rusefi_tune.py info FILE`.
   If you have neither, ask and **stop** before giving any version-specific advice.
2. **Ask for the matching .ini.** It is the exact dictionary for that firmware:
   names, limits, options, help text and menu locations. `info` prints where to get it.
3. **Compare versions.** This skill describes commit `57e686f` (2026-12-17). For
   anything older, read the changes in
   [references/firmware-versions.md](references/firmware-versions.md). Forks such
   as FOME differ more: treat every fact here as [assumed] for them.
4. **Find out which stage the engine is at** and continue an existing
   `tuning-journal.md` if there is one.
   [references/tuning-workflow.md](references/tuning-workflow.md) has the stages
   and the journal template.

Ask for what is missing in one short list. Do not block on facts you do not need yet.

## 2. Safety rules

- **Never write to the ECU**, even when a tool or MCP server makes it possible.
  That includes tunes, burns, Lua scripts, console commands, bench tests and
  firmware. rusEFI's own MCP servers have both reading and writing tools; the list
  is in [references/logging.md](references/logging.md).
- **Propose changes as a diff**: name, location, old value, new value, reason.
  Never hand over a modified file without one.
- **Never invent a setting name, menu, unit or number.** Look it up with
  `rusefi_tune.py explain` or in the references. Do not answer from memory: the
  wiki and your training data both describe older firmware.
- **Tag what you rely on.** A source marker (`fw`, `wiki`, ...) in a reference
  means [documented]. Everything else is [assumed]: say what would confirm it.
  Only what the user's own log or gauge shows is [measured].
- **No load before protection.** Timing seen with a light, protections tested, and
  working knock detection come before boost or full throttle. Stop rules are in
  section 4 of [references/tuning-workflow.md](references/tuning-workflow.md).
- **Lead with danger.** If you find something that can destroy the engine, such as
  default spark in boost or a saturated MAP sensor, it is the first line of your
  answer, with "do not drive it under load until". The asked question comes second.
- If evidence is missing or contradicts itself, say so. "This log cannot show
  that" is a good answer.

## 3. What to do for each request

| The user wants | Do this |
| --- | --- |
| A base map from a described engine | Trigger and preset in [engines.md](references/engines.md), questionnaire in [base-map.md](references/base-map.md), then `rusefi_basemap.py`, `apply`, `check`, first-start checklist |
| A tune reviewed | `info`, `check`, then read the tables with `show`; then the flaw lists that apply: [trigger.md](references/trigger.md) §9, [fuel.md](references/fuel.md) §15, [ignition.md](references/ignition.md) §9, [idle.md](references/idle.md) §14, [airpath.md](references/airpath.md) §1.7, §2.5, §4.4, [protection.md](references/protection.md) §4 |
| A log explained, or a fault found | `rusefi_log.py info`, `match` with the tune, and `events`, then [log-diagnosis.md](references/log-diagnosis.md) |
| VE corrected from a log | [fuel.md](references/fuel.md) section 14, then `rusefi_log.py ve` with the matching tune |
| To tune from start to finish | [tuning-workflow.md](references/tuning-workflow.md), one stage at a time |
| To know how the ECU works | [control-logic.md](references/control-logic.md), then the subject file |
| Logging set up | [logging.md](references/logging.md) |
| A dash, PDM, wideband, keypad, TCU or OEM bus connected | Device questionnaire in [can.md](references/can.md); `rusefi_can.py` on a capture; [lua.md](references/lua.md) if no built-in option fits |
| Wiring or pin help | [hardware.md](references/hardware.md) |

Work the same way each time: **evidence, mechanism, change, test.** What does the
file show? Why would this ECU do that? What is the smallest change? Which log
would prove it wrong?

## 4. Scripts

Run them with Python from any folder. Each has full `--help`; use it instead
of reading the source, which is large. They only read files and never
overwrite an input.

| Script | Subcommands |
| --- | --- |
| `scripts/rusefi_tune.py` | `info`, `show`, `explain`, `diff`, `check`, `validate`, `apply` |
| `scripts/rusefi_log.py` | `info`, `match`, `channels`, `events`, `ve`, `track`, `tipin`, `stats`, `show`, `extract-tune` |
| `scripts/rusefi_basemap.py` | engine facts in, calculations and a changes file out |
| `scripts/rusefi_can.py` | `summary`, `signals`, `compare`, `watch`, `decode`, `conflicts`, `find` |

```shell
python scripts/rusefi_tune.py info tune.msq
python scripts/rusefi_tune.py check tune.msq --ini board.ini
python scripts/rusefi_tune.py explain boostCutPressure --ini board.ini
python scripts/rusefi_tune.py show tune.msq veTable 'cranking*'
python scripts/rusefi_tune.py apply tune.msq changes.json --ini board.ini -o tune_002.msq
python scripts/rusefi_log.py events log.mlg
python scripts/rusefi_log.py ve log.mlg --tune tune.msq --out changes.json
```

A changes file, with `row` and `col` counted from zero in file order, where row 0
is the **lowest** load (TunerStudio shows it at the bottom):

```json
{"title": "Cruise VE, pass 1", "changes": [
  {"name": "rpmHardLimit", "value": 6500, "reason": "Owner's limit"},
  {"name": "veTable", "cells": [{"row": 4, "col": 5, "value": 61.5}], "reason": "Lean 4 %, 180 samples"}]}
```

`check` finds contradictions, not a bad tune. A clean result does not mean safe.
If Python is not available, a .msq is XML and can be read directly.

## 5. Where this ECU surprises tuners

Read this before advising. Details and sources are in the linked files.

**Protection** ([protection.md](references/protection.md))
- The minimum and maximum timing settings do nothing: the clamp is disabled in the
  code. No limit catches a bad spark cell, blend or Lua value.
- An invalid lambda reading counts as good, so lambda protection goes blind if the
  wideband drops out. Its deviation table defaults to zero, which cuts fuel as
  soon as lambda reaches target. Fill it before enabling.
- The coolant-based rev limit curve also defaults to zero: enabling it unfilled
  gives a limit of 0 rpm.
- There is no cut for overheating, low voltage or low fuel pressure. Throttle jam
  detection is off by default. The boost cut defaults to 300 kPa and cannot work
  above the range of the MAP sensor.

**Ignition** ([ignition.md](references/ignition.md))
- The default spark table runs 35 deg from 3000 rpm up, boost included. Never use it
  under load.
- Launch timing and the flat-shift "retard" table are the timing to run at, not an
  amount to remove.
- "base ignition" in a log already contains corrections. It is not the table value.

**Fuel** ([fuel.md](references/fuel.md))
- Target adders are in lambda even when the screen shows AFR.
- STFT and LTFT must be off, or divided out, while tuning VE. A write to the VE
  table also pauses trims, DFCO and acceleration fuel for a while.
- Wall wetting is on by default and adds to the chosen acceleration mode.

**Trigger** ([trigger.md](references/trigger.md))
- Sequential injection without a cam signal guesses the phase. Individual coils
  without one stay in wasted spark.

**Idle and air** ([idle.md](references/idle.md), [airpath.md](references/airpath.md))
- The default idle mode is open loop. Long-term idle trim learns but is never applied.

**CAN and Lua** ([can.md](references/can.md), [lua.md](references/lua.md))
- CAN is 500 kbit/s by default and both buses need the right termination. Built-in
  dash protocols use CAN1 only, AiM excepted.
- On an OEM bus, check for ID conflicts first. The ECU always reacts to a few
  service IDs: one drops all outputs, one restarts it into the bootloader.
- Lua loads only the `math` library. `pairs`, `tostring` and `string` do not exist.

**Logs** ([log-channels.md](references/log-channels.md))
- Channel labels change between firmware versions. Use the names in the file.
- An SD card log contains neither the tune nor the signature. Ask for both.

**General** ([control-logic.md](references/control-logic.md))
- Burning an invalid tune, for example a main table axis that is not strictly
  ascending, raises a critical error: fuel and spark stay off until a reboot.
  Change axes with the engine stopped, and run `check` first.
- Outside its axes a table holds the edge value.
- A launch or flat-shift spark skip does not appear in the cut code.

## 6. Reference index

Each file starts with a contents list. Read that first, then only the section
you need. Read a whole file only when the job covers all of it.

| Read this | When |
| --- | --- |
| [tuning-workflow.md](references/tuning-workflow.md) | Any job longer than one question; stop rules |
| [base-map.md](references/base-map.md) | New engine or new tune; first-start checklist |
| [engines.md](references/engines.md) | A named engine or car: trigger type, cam mode, preset; unknown wheels |
| [tables.md](references/tables.md) | Names, axes, units and defaults of the main settings |
| [control-logic.md](references/control-logic.md) | What happens when; sensor failure behaviour; burning |
| [protection.md](references/protection.md) | Limits, cuts, cut codes, warning codes |
| [trigger.md](references/trigger.md) | Sync, RPM, timing offset |
| [fuel.md](references/fuel.md) | Airflow, VE, injectors, transients, trims |
| [ignition.md](references/ignition.md) | Spark, dwell, coils, knock |
| [idle.md](references/idle.md) | Idle air, timing and target |
| [airpath.md](references/airpath.md) | ETB, boost, VVT, fans, A/C, pump, relay |
| [log-channels.md](references/log-channels.md) | What a channel means |
| [log-diagnosis.md](references/log-diagnosis.md) | From symptom to cause |
| [logging.md](references/logging.md) | Recording logs, SD card, MCP tools |
| [can.md](references/can.md) | CAN settings, broadcasts, devices, fault finding |
| [lua.md](references/lua.md) | Scripts in the ECU |
| [hardware.md](references/hardware.md) | Boards, pins, wiring |
| [firmware-versions.md](references/firmware-versions.md) | Signature, version differences, updating |
| [sources.md](references/sources.md) | Opening a citation; where to look in the firmware |

## 7. Known limitations

- It covers this ECU, not engines in general. For the right approach to an engine,
  fuel or boost system, use the `engine-tuning` skill too, if it is installed.
- Nothing here has been tested on an engine or an ECU.
- Best spark timing cannot be found from logs alone. It needs a dyno or torque
  measurement, and knock detection.
- A log shows what the ECU believes. A wrong sensor calibration looks like a
  perfect tune. Ask for independent measurements.
- TCU functions, GDI and rotary engines are covered only in outline.

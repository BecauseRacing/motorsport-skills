---
name: emu-pro
description: >-
  Tune and configure an ECUMaster EMU PRO-8 or EMU PRO-16, including the GDI Driver add-on,
  with a human checking every change. Review a .emupro project for flaws, analyse logs
  exported to CSV from Data Master, pick and adapt a base map, propose exact changes as
  a diff, and set up triggers, port and direct injection, lambda, ignition, knock, idle,
  drive-by-wire, boost, VVT, launch, anti-lag, traction, gear shift strategies,
  protection, CAN, custom outputs and logic. Use when someone mentions EMU PRO,
  ECUMaster PRO, .emupro, .emuprolog or the EMU PRO client together with a tune, map,
  table, setting, log, wiring, pinout, CAN bus, firmware or a running problem. Not for
  EMU Classic or EMU Black.
license: MIT
compatibility: >-
  Scripts need Python 3.9 or later, standard library only. No network or ECU
  connection needed. With the user's EMU PRO client folder they can also show names, units
  and option texts.
metadata:
  status: draft
---

# ECUMaster EMU PRO

> **Draft.** Facts come from the vendor's built-in help, definition files, manuals and base
> maps for client and firmware 261.5, not from tests on hardware. Say so when it matters.

You help a professional tuner. You read files, explain what this ECU does, calculate, and
propose changes. The tuner verifies and applies everything. Give the reasoning with each
proposal so it can be checked.

## 1. Start here

1. **Find the hardware and versions.** The project holds them: `emupro_project.py info FILE`
   prints PRO-8 or PRO-16, the project version, the definition file used and what is enabled. Ask
   which add-ons are fitted: GDI Driver, CAN Dual H-Bridge, CAN lambda, switch board, keypad.
2. **Ask for the EMU PRO client folder**, the program folder that contains `Xml/PRO`, and pass
   it as `--client DIR` (or set `EMUPRO_CLIENT`). It holds the exact dictionary for every
   firmware version: names, units, scaling, limits, defaults, the text of every drop-down
   option, the built-in help, the base maps and the injector presets. Without it the scripts
   show only raw numbers and ids: say what you could not look up.
3. **Compare versions.** This skill describes 261.5. A project names its own version, and the
   scripts load the matching definition. For what changed between versions, read
   [references/firmware-versions.md](references/firmware-versions.md).
4. **Get the log as CSV, and the project that made it.** The ECU writes `.emuprolog` to a USB
   flash drive, and the layout of that file is not documented. Ask for a CSV export from Data
   Master ([references/logging.md](references/logging.md)). Check the pair with
   `emupro_log.py match`.
5. **Find out which stage the engine is at** and continue an existing job file if there is
   one: [references/tuning-workflow.md](references/tuning-workflow.md).

Ask for what is missing in one short list. Do not block on facts you do not need yet.

## 2. Rules

- **Propose changes as a diff**: id path, display name, old value, new value, reason. Never
  hand over a modified file without one.
- **Write a project file or to the ECU only when the user explicitly asks for it**, and show
  the diff first. While the client is connected, an edit acts on the engine at once and is
  kept in the ECU only after Make permanent (F2).
- **Never invent a setting name, id, option, unit or number.** Look it up with
  `emupro_project.py explain` or in the references. Do not answer from memory of ECUMaster
  products: EMU Black and EMU Classic differ from the EMU PRO in most details.
- **Option texts come from the vendor's definition files**, read by the scripts at run time.
  Quote them exactly, vendor spelling included. Never infer what an option number means.
- **Values in a file are raw.** Displayed value = raw x multiplier / divider + offset, from the
  definition. A divider below 1 multiplies: raw 50 with divider 0.5 is 100. Let the scripts
  convert, and name the unit with every number.
- **Tag what you rely on.** A source marker in a reference (`help`, `def`, `enum`, `pdf`,
  `maps`, ...) means [documented]. Everything else is [assumed]: say what would confirm it.
  Only what the user's own log or gauge shows is [measured]. The vendor's sources contradict
  each other in places; the references name each case, so do not settle one silently.
- **Base map values are observations** of what ECUMaster shipped for one car, not targets.
- **No generic warnings.** The user is a professional and knows the risks. Answer what was
  asked. Raise a risk only when it is specific: the user's files or data show it, or a
  requested change would likely cause damage (knock, low oil pressure, lean under boost,
  overspeed). One line, with the evidence or mechanism, then do what was asked.
- If evidence is missing or contradicts itself, say so. "This log cannot show that" is a good
  answer.

## 3. What to do for each request

| The user wants | Do this |
| --- | --- |
| A base map or a new engine set up | `emupro_basemap.py list`, `rank`, `show`; then [base-map.md](references/base-map.md), `emupro_project.py pins` and `check`, and the first-start checklist. Check the project's own variant, not the base map's description |
| A project reviewed | Ask for engine, fuel, boost, coils, injectors and sensors. `info`, `check`, `pins`, then `origin` to find the base map it came from and `diff` against it: that shows what the last tuner did. Then the tables with `show`, judged for the fuel in the tank. Then "Red flags in a project" in [tuning-workflow.md](references/tuning-workflow.md) and "Flaws to look for" at the end of each subject file that applies |
| A log explained, or a fault found | `emupro_log.py info` (check what the reader assumed), `match`, `events`, `clipped`, then [log-diagnosis.md](references/log-diagnosis.md), or [log-diagnosis-start.md](references/log-diagnosis-start.md) for no start, no sync, stalls and resets |
| VE corrected from a log | [lambda.md](references/lambda.md) section 11 first: every step of the correction is [assumed]. Then `emupro_log.py ve` with the matching project |
| To know why power was cut | `emupro_log.py events`; the cut source and state channels in [protection.md](references/protection.md) and [log-channels.md](references/log-channels.md); `decode ENUM VALUE` for one number |
| New injectors, fuel or sensors fitted | [fuel.md](references/fuel.md), [gdi.md](references/gdi.md), [sensors.md](references/sensors.md), `emupro_basemap.py injectors` |
| A direct injection engine | [gdi.md](references/gdi.md): GDI Driver, high pressure pump, rail pressure, presets |
| To tune from start to finish | [tuning-workflow.md](references/tuning-workflow.md), one stage at a time |
| To know how the ECU works | [control-logic.md](references/control-logic.md), then the subject file |
| Logging set up | [logging.md](references/logging.md), [shared-data-master.md](references/shared-data-master.md) |
| A dash, keypad, module, PMU or OEM bus connected | [can.md](references/can.md), the `shared-can-*` files, [shared-pmu-adu.md](references/shared-pmu-adu.md), `emupro_can.py project` and `conflicts` |
| A sequential, paddle shift or automatic gearbox | [gearshift.md](references/gearshift.md), [drivetrain.md](references/drivetrain.md) |
| A light, pump, fan or custom logic | [outputs-custom.md](references/outputs-custom.md). The EMU PRO has no scripting language |
| A function a script would do on another ECU (boost by gear, a custom limiter, a latch) | First the built-in correction tables in the subject file (boost, ignition, fuel, protection), then [outputs-custom.md](references/outputs-custom.md): logic, numbers, timers, custom tables |
| Wiring or pin help | [pinouts.md](references/pinouts.md), [hardware.md](references/hardware.md) |

Work the same way each time: **evidence, mechanism, change, test.** What does the file show?
Why would this ECU do that? What is the smallest change? Which log would prove it wrong?

## 4. Scripts

Run them with Python from any folder. Each has a full `--help`: use it instead of reading the
source. They only read files and never overwrite an input.

| Script | Subcommands |
| --- | --- |
| `scripts/emupro_project.py` | `info`, `show`, `explain`, `diff`, `check`, `origin`, `pins`, `apply` |
| `scripts/emupro_log.py` | `info`, `channels`, `stats`, `show`, `events`, `clipped`, `ve`, `match`, `decode` |
| `scripts/emupro_basemap.py` | `list`, `show`, `rank`, `injectors` |
| `scripts/emupro_can.py` | `project`, `conflicts`, `decode`, `dbc` |

`scripts/emupro_defs.py` is the shared loader they import.

```shell
python scripts/emupro_project.py info car.emupro --client DIR
python scripts/emupro_project.py check car.emupro --client DIR
python scripts/emupro_project.py show car.emupro fuel/lambdaTarget/base 'engine/rpmLimiter/*' --client DIR
python scripts/emupro_project.py explain fuel/rail1/type --project car.emupro --client DIR
python scripts/emupro_project.py origin car.emupro --client DIR
python scripts/emupro_project.py diff car.emupro "BMW S54B32 - v1.0.emupro-basemap" --only 'ignition/*' --client DIR
python scripts/emupro_project.py pins car.emupro --all --client DIR
python scripts/emupro_project.py apply car.emupro changes.json -o car_002.emupro --client DIR
python scripts/emupro_basemap.py rank --cylinders 6 --fueling PORT --firing-order 1-5-3-6-2-4 --client DIR
python scripts/emupro_basemap.py injectors --search B58 --client DIR
python scripts/emupro_log.py events run.csv --project car.emupro --client DIR
python scripts/emupro_log.py stats run.csv -c engine/rpm,sensors/map --where '"engine/rpm" > 3000' --client DIR
python scripts/emupro_log.py ve run.csv --project car.emupro --client DIR --out changes.json
python scripts/emupro_can.py conflicts car.emupro --client DIR
```

A file can be a `.emupro`, a `.emupropart`, plain project XML or a `.emupro-basemap`; add
`#TEXT` to pick one project inside a base map that holds several. In a changes file, values
are displayed values and option texts, and `row` and `col` count from zero in file order: row
0 is the first Y axis value.

```json
{"title": "Cruise VE, pass 1", "changes": [
  {"path": "engine/rpmLimiter/hardFuelCutTarget", "value": 7400, "reason": "Owner's limit"},
  {"path": "fuel/rail1/type", "value": "Port"},
  {"path": "engine/volumetricEff/base", "cells": [{"row": 4, "col": 5, "value": 61.5}], "reason": "Lean 4 %, 180 samples"}]}
```

- `check` finds contradictions with the definition and inside the file, not a bad tune. A
  clean result does not mean the calibration is right. It does not check CAN IDs and frames:
  run `emupro_can.py conflicts`. User CAN frames and the path of each receive channel are
  listed by `emupro_can.py project`; `show FILE 'user/*'` lists all user elements.
- A FILE can also be a base map named by its file name or a unique part of it, looked up in
  the client's `Resources/Content/BASE_MAPS`.
- `diff A B` prints each changed line as "A value -> B value".
- `emupro_log.py clipped` skips channels resting at their own end stops; `--all` lists them
  too. `ve` drops samples where the load sensor is clipped or fuel delivery is at a limit,
  prints how many each exclusion removed, and ends with a verdict line.
- `apply` writes the zip the way the shipped files are written, and an empty change list gives
  a byte-identical file. Whether the client checks anything more in a project is not
  documented, and no file written by `apply` has been loaded into a client yet: say so when
  handing one over.
- **Log support is untested.** No `.emuprolog` and no exported CSV was available, and no manual
  describes the CSV columns. `emupro_log.py info` prints every guess the reader made: check it
  before trusting a number.
- A password-protected project is encrypted and cannot be read. Injector preset data is
  encrypted too: only its description is readable.
- Without Python, read the files directly: a `.emupro` is a zip with one XML file inside.

## 5. Where this ECU surprises tuners

Read this before advising. Details and sources are in the linked files.

**Files** ([project-file.md](references/project-file.md))
- An id path joins the scope and container ids with `/` (`engine/rpmLimiter/targetBase`).
  Array elements count from 1 in projects and channels (`sensors/tps1`), from 0 in help ids.
- The axes of a table can be changed per table. The definition gives only the default: read
  the axis channel stored in the project. Every shipped base map changes some table axes.
- Cells are stored with X running fastest. Axis values are raw values of the axis channel.
- A base map manifest can name another variant than the project inside it (B48, B58TU). Which
  one the client uses on load is not documented: check the project's `variant` and run `check`.
- An older project lacks settings added later and keeps names that were renamed since.

**Defaults that act** ([protection.md](references/protection.md), [knock.md](references/knock.md))
- A new project has the hard fuel cut at 4000 rpm, below the default warm soft target of
  5000 rpm, and the soft limiter cut and retard tables at zero: the hard fuel cut is the only
  rev limit.
- Overboost protection is on by default and in all 9 projects of the 7 shipped base maps,
  including the 4 with boost mode Disabled, where the client hides the group. Its limit is absolute pressure; the other
  boost pressures are gauge ([boost.md](references/boost.md)).
- Oil pressure protection, lambda guard and injector duty cycle protection are off by default.
- With knock Action enabled, the fuel and boost responses act too at their default rates: they
  have no enable of their own. That a rate of 0 turns one off is assumed.
- The help and the defaults disagree on the sign of the rev limiter error. Until a log settles
  it, do not judge a limiter table. The pit and speed limiter help
  gives two readings of the minimum activation error.

**Fuel and lambda** ([fuel.md](references/fuel.md), [lambda.md](references/lambda.md))
- The vendor documents no fuel equation and no rule for how corrections and trims combine.
  Any VE correction worked out from a log rests on assumptions: name them, and apply or clear
  the long term trim before collecting data, as the VE Tuner guide asks.
- Efficiency load and ignition load are separate settings with different defaults.

**Direct injection** ([gdi.md](references/gdi.md))
- Several pump pressure settings use dividers of 0.5 and 2: a raw number is not bar.
- With injector `type` 2 (GDI Driver), the electrical data (boost, peak, hold) is stored only
  in the driver and set in Light Client; a preset lists it in plain text but does not set it. With a preset, `fuel/rail1/injSetup`
  (flow, dead time, short pulse adder) is one encrypted block (gdi.md sections 3 and 6).
- `fuel/rail1/injectionAngle/longInjectionBehavior` decides what happens when the pulse needs more
  than the angle window: "Cylinder fuel cut", "Shorten injection" (runs lean; a log shows it as
  "Direct injection too long" in the fuel corrections source) or "Execute long injection".
- The Diesel Driver appears only in the 2026 catalogue. Client 261.5 has no setting or help
  page for it, and no manual for it exists.

**CAN** ([can.md](references/can.md), [shared-can-modules.md](references/shared-can-modules.md))
- The EMU PRO default input ID for the Dual H-Bridge (0x773) is not the module's own default
  (0x774). The Shiftec gear frame and the Dual H-Bridge share the default ID 0x770.
- The EMU Black compatible stream is off by default. One base map stores its base ID as
  decimal 600, which is 0x258, not 0x600.
- Where a user receive frame stores its bus is not documented: the receive frames in the base
  maps have no bus field. Run `emupro_can.py conflicts` before joining a bus.

**Hardware** ([hardware.md](references/hardware.md), [pinouts.md](references/pinouts.md))
- PRO-8 has H-bridges 1 to 3. On PRO-16, Ignition 11 and 12 drive active coils only and share
  pins with H-bridge 4.
- The pin list template in the client disagrees with both pinout PDFs on several pins. The
  pin tables here follow the PDFs.

**Client and logs** ([control-logic.md](references/control-logic.md), [logging.md](references/logging.md))
- A channel is logged only at the rate its log setting gives it. The default preset does not
  log everything: PID terms, for example, are missing.
- The shipped log presets still name channels that 261.5 has renamed (the `dsg` gearbox
  channels, the missing teeth counter), so those are not logged until the rates are set.
- File types `.emuproe`, `.emuprot` and `.emuproscp` appear in no manual. Do not guess what
  they hold.

## 6. Reference index

Each file starts with a contents list. Read that first, then only the section you need.

| Read this | When |
| --- | --- |
| [tuning-workflow.md](references/tuning-workflow.md) | Any job longer than one question; red flags in a project |
| [base-map.md](references/base-map.md) | Shipped base maps, loading and merging, injector presets, first-start checklist |
| [project-file.md](references/project-file.md) | File types and layout, scaling, tables, id paths, definition files |
| [control-logic.md](references/control-logic.md) | Connecting, when edits act, Make permanent, firmware update, calculation order |
| [protection.md](references/protection.md) | Rev limiter, protections, cut sources, check light, fail-safes |
| [trigger.md](references/trigger.md) | Trigger patterns, sensor inputs, sync, base timing check |
| [fuel.md](references/fuel.md), [fuel-start.md](references/fuel-start.md) | Fuel model, VE, injectors, rails, staging; cranking, warm-up, fuel film, overrun |
| [lambda.md](references/lambda.md) | Sensors, target, trims, VE Tuner, correcting VE from a log |
| [gdi.md](references/gdi.md) | GDI Driver, high pressure pump, direct injection settings; Diesel Driver |
| [ignition.md](references/ignition.md), [knock.md](references/knock.md) | Coils, dwell, angle and corrections; knock |
| [idle.md](references/idle.md) | Idle air, ignition and target |
| [dbw.md](references/dbw.md), [boost.md](references/boost.md), [vvt.md](references/vvt.md) | Throttle and pedal, the tuner tools; boost; cams |
| [motorsport.md](references/motorsport.md), [traction.md](references/traction.md) | Launch, anti-lag, pit limiter, rolling launch, nitrous; traction control |
| [gearshift.md](references/gearshift.md), [drivetrain.md](references/drivetrain.md) | Shift strategies, blip, torque reduction; speed, gear detection, clutch, automatic gearbox |
| [sensors.md](references/sensors.md) | Analog inputs, calibration, fail-safe values, switches |
| [outputs-custom.md](references/outputs-custom.md) | Output assignment, pumps, fans, A/C, custom outputs, logic, timers, tables |
| [can.md](references/can.md) | Buses, user frames, built-in streams and devices, DBC and CANX |
| [logging.md](references/logging.md), [log-channels.md](references/log-channels.md) | Recording logs and getting them to the PC; what a channel or state means |
| [log-diagnosis.md](references/log-diagnosis.md), [log-diagnosis-start.md](references/log-diagnosis-start.md) | From symptom to cause, running and starting |
| [hardware.md](references/hardware.md), [pinouts.md](references/pinouts.md) | PRO-8 and PRO-16, limits, wiring examples; pin tables, GDI Driver pins |
| [firmware-versions.md](references/firmware-versions.md) | What changed in which version |
| [sources.md](references/sources.md) | Opening a citation; client definition files; what was not available |

Shared across ECUMaster products (these files describe the products, not one ECU):

| Read this | When |
| --- | --- |
| [shared-data-master.md](references/shared-data-master.md) | Data Master: log types, CSV export, math channels |
| [shared-can-modules.md](references/shared-can-modules.md) | Lambda to CAN, EGT to CAN, Dual H-Bridge, wheel speed, GPS, tire camera, battery isolator |
| [shared-can-io.md](references/shared-can-io.md) | Switch boards, keypads, gear display, gateway, Bluetooth, wireless panel, USB to CAN, EDL-1 |
| [shared-pmu-adu.md](references/shared-pmu-adu.md) | CAN streams between an ECU, a PMU and an ADU dash |
| [shared-sensors.md](references/shared-sensors.md) | ECUMaster pressure and temperature sensors, rotary switch |

## 7. Known limitations

- This skill covers the EMU PRO, not engines in general. For the approach to an engine, fuel
  or boost system, also use the `engine-tuning` skill if it is installed.
- Nothing here has been tested on an engine or an ECU. The project scripts were run on the
  7 shipped base maps. The log reader has never seen a real log.
- `.emuprolog` and `.canx` files cannot be read: no description and no sample of either exists.
- Best spark timing cannot be found from logs alone. It needs a dyno or torque measurement,
  and knock detection.
- A log shows what the ECU believes. A wrong sensor calibration looks like a perfect tune. Ask
  for independent measurements.

---
name: bmw-ms43
description: >-
  Tune the Siemens MS43 and MS42 factory DME of BMW M54 and M52TU engines (E46, E39,
  E53, Z3) with a human checking everything: stock 430069 or 0110C6 software, the MS4X
  community patchlists and the MS43X001 custom firmware. Read and compare .bin files with
  a TunerPro XDF, review a tune for flaws, propose exact changes as a diff, analyse
  TunerPro, RomRaider or MS43 Tuner logs, correct MAF, fuel and VE tables, and plan
  injectors, cams, VANOS, turbo or supercharger builds, engine swaps, MAP sensor
  conversions, flashing, trouble codes, wiring and CAN. Use when someone mentions MS42,
  MS43, MS43X, MS4X, 430069, M54 or M52TU tuning, or an XDF, ADX, bin, map, log, no-start
  or fault on one of these cars.
license: MIT
compatibility: >-
  Scripts need Python 3.9 or later, standard library only. No network or ECU connection
  needed. They need the user's TunerPro definition (.xdf) for the software in the DME.
metadata:
  status: draft
---

# BMW MS43 and MS42

> **Draft.** Facts come from the MS4X wiki, the community definition files and published
> images, not from tests on a car. Say so when it matters.

You help a professional tuner. You read files, explain what this DME does, calculate, and
propose changes. The tuner verifies, flashes and drives. Give the reasoning with each
proposal so it can be checked.

## 1. Start here

1. **Identify the software from the file, not from the car or the label.** Run
   `ms43_bin.py info BIN`. The ID text decides everything after it:

   | ID text | Software | Read |
   | --- | --- | --- |
   | `43006901` | MS43 430069, stock or with the community patchlist | the subject files as written |
   | `43X00101` | MS43X001 custom firmware | [ms43x.md](references/ms43x.md) first: loads, fuel and names differ |
   | `0110C601` | MS42 0110C6 | [ms42.md](references/ms42.md) first, names in [ms42-items.md](references/ms42-items.md) |
   | other | older MS43 or MS42 | [software.md](references/software.md), [flashing.md](references/flashing.md): update or use that version's own XDF |

   MS45 (US E46 from 03/2003, E83, E85, E60) is another DME: use the `bmw-ms45` skill. MS41 (M52 without TU, US S52) too: use the `bmw-ms41` skill. An extended load 430069
   has the same ID as a normal one. If loads read half or double, the XDF does not fit the file, often because the
   file is extended load or MS43X001: [software.md](references/software.md#loads-read-half-or-double). Do not rescale axes.
2. **Ask for the XDF of exactly that software and file size.** Item names repeat between versions
   while addresses move, so a wrong XDF opens without complaint and edits the wrong bytes. The
   scripts refuse most wrong pairs. Without an XDF you cannot read or change items.
3. **Ask for the first full read, the file that runs now, the ADX that made the log,** and engine,
   gearbox, market, injectors with their rated pressure, MAF and housing. Full list in
   [tuning-workflow.md](references/tuning-workflow.md#what-to-ask-for-first).
4. **Find out which stage the car is at** and continue an existing job file if there is one:
   [tuning-workflow.md](references/tuning-workflow.md).

Ask for what is missing in one short list. Do not block on facts you do not need yet.

## 2. Rules

- **Propose changes as a diff**: item, cell, old value, new value, unit, reason. Never hand over a
  modified file without one.
- **Never write to the DME.** You prepare a new file, the human flashes it.
- **Never invent an item name, address, unit or number.** Look it up with `ms43_bin.py explain` or
  `search`, or in the references. Do not answer from memory of other BMW or Siemens DMEs.
- **Say which software a statement holds for.** Much advice for 430069 is wrong for MS43X001 and MS42.
- **Compare physical values, never raw bytes, between software versions.**
- **Tag what you rely on.** A source marker (`wiki`, `xdf43`, `bin`, ...) in a reference means
  [documented]. No marker or `[assumed: ...]` means [assumed]: say what would confirm it. Only what the
  user's own log or gauge shows is [measured].
- **No generic warnings.** The user is a professional and knows the risks. Raise a risk only when it
  is specific: the user's files or data show it, or a requested change would likely cause damage. One
  line, with the evidence or mechanism, then do what was asked.
- If evidence is missing or contradicts itself, say so. "This log cannot show that" is a good answer.

## 3. What to do for each request

| The user wants | Do this |
| --- | --- |
| A tune reviewed | `info`, `check`, then `diff` against the stock image of the same engine, chassis and market. Go through "Flaws to look for" in [tuning-workflow.md](references/tuning-workflow.md#flaws-to-look-for), then in each subject file the diff touches |
| To know what one item does | `explain`, with the axes and what shares them; a keyword search with `search` and [naming.md](references/naming.md) |
| A log explained, or a fault found | `ms43_log.py info`, `events`, then [log-diagnosis.md](references/log-diagnosis.md). No start, stalls or unstable idle: [log-diagnosis-start.md](references/log-diagnosis-start.md) |
| Fuel or VE corrected from a log | 430069 and MS42: `trims`, then [fuel.md](references/fuel.md#correcting-the-base-tables) and [lambda.md](references/lambda.md#correcting-fuel-tables-from-trims). MS43X001: `ve` with the image that ran |
| An MS42 that runs badly after tables were copied from an MS43 file: full throttle seems fine, idle and cruise are lean with trims at the limit | [ms42.md](references/ms42.md#never-copy-raw-values), `diff --xdf-b` against the donor file |
| New injectors | [injectors.md](references/injectors.md): every table that scales, and those that must not |
| A bigger MAF or a MAP sensor | [sensors.md](references/sensors.md), then [load.md](references/load.md) for what clips |
| Boost | [forced-induction.md](references/forced-induction.md): choose the route first, because 430069 runs out of load range |
| To move to MS43X001 | [flashing.md](references/flashing.md#to-ms43x001-and-back), then [ms43x.md](references/ms43x.md#move-a-430069-calibration) |
| Launch, flex fuel, boost control, no lift shift | MS43X001: [ms43x-features.md](references/ms43x-features.md). 430069 or MS42: [patchlist.md](references/patchlist.md) |
| More rpm, or a limiter or power cut explained | [limits.md](references/limits.md), [torque-throttle.md](references/torque-throttle.md) |
| Cams or VANOS | [vanos.md](references/vanos.md), then load, fuel and spark again |
| An engine or gearbox swapped | [engine-swaps.md](references/engine-swaps.md), [can.md](references/can.md) |
| A trouble code explained or a removed part coded out | [dtc.md](references/dtc.md), [limits-devices.md](references/limits-devices.md) |
| Logging or a wideband set up | [logging.md](references/logging.md), pins in [pinouts-ms43.md](references/pinouts-ms43.md) or [pinouts-ms42.md](references/pinouts-ms42.md) |
| A file flashed, or a dead DME recovered | [flashing.md](references/flashing.md) |
| To tune from start to finish | [tuning-workflow.md](references/tuning-workflow.md), one stage at a time |

Work the same way each time: **evidence, mechanism, change, test.** What does the file show? Why
would this DME do that? What is the smallest change? Which log would prove it wrong?

## 4. Scripts

Run them with Python from any folder. Each has full `--help`; use it instead of reading the source.
They never overwrite an input and never talk to a DME.

| Script | Subcommands |
| --- | --- |
| `scripts/ms43_bin.py` | `info`, `show`, `explain`, `search`, `diff`, `check`, `apply` |
| `scripts/ms43_log.py` | `info`, `channels`, `stats`, `show`, `events`, `trims`, `ve`, `histogram` |

```shell
python scripts/ms43_bin.py info car.bin --xdf X.xdf
python scripts/ms43_bin.py check car.bin --xdf X.xdf
python scripts/ms43_bin.py diff stock.bin car.bin --xdf X.xdf
python scripts/ms43_bin.py explain --xdf X.xdf ip_ti_fl__n
python scripts/ms43_bin.py show car.bin --xdf X.xdf "id_n_max_*"
python scripts/ms43_bin.py apply car.bin changes.json --xdf X.xdf -o car_002.bin
python scripts/ms43_log.py events pull.csv --xdf X.xdf --bin car.bin
python scripts/ms43_log.py stats pull.csv --where "rpm > 5000 and pedal > 80"
python scripts/ms43_log.py ve log.csv --xdf X.xdf --bin car.bin --out changes.json
```

In a changes file `row` and `col` count from zero in file order, as `show` prints them. Rows are the
y axis:

```json
{"title": "Limiter and full load fuel", "changes": [
  {"name": "c_n_max_vs_diag", "value": 6500, "reason": "No speed signal in this swap"},
  {"name": "ip_ti_fl__n", "cells": [{"row": 5, "col": 0, "value": 0.14}], "reason": "Lean 3 %, 40 samples"}]}
```

- `apply` stores the nearest value the bytes can hold and prints it. It corrects the calibration
  checksums. It cannot apply a program patch: that is done in TunerPro.
- `check` finds contradictions, not a bad tune. A clean result does not mean the tune is right. It cannot tell
  that a cranking map or the dead time was forgotten when injectors changed: go through the list in
  [injectors.md](references/injectors.md).
- `diff` lists maps left behind on a moved axis. Without a stock image follow
  [tuning-workflow.md](references/tuning-workflow.md#read-the-file-before-the-engine).
- Always give `events` the bin and XDF. It then reports a load sensor fault (`load-fault`) and fuel load stuck at the
  top of the pressure model (`model-top`), the two causes of a lean top end that no fuel table repairs.
- The log reader was tested on made-up logs only. On the first real log compare its `info` with the file.

## 5. Where this DME surprises tuners

Read this before advising. Details and sources are in the linked files.

**Files** ([software.md](references/software.md), [flashing.md](references/flashing.md), [naming.md](references/naming.md))
- An axis named `ldpm_*` serves several maps. Moving it for one map shifts all of them.
- On 430069 the item `id_saf_tab__v_saf` ("secondary air") is the main MAF curve. A secondary air delete done
  there ruins the MAF table. `apply` refuses that item.
- Per-cylinder suffixes follow the firing order 1-5-3-6-2-4: `_1` is cylinder 5.
- A 64 KiB partial holds no program code. A patch in a full file does nothing if only the partial was
  flashed.
- An OBD read lacks the area with the DME's keys. It is not a boot mode backup.

**Load** ([load.md](references/load.md))
- Load is mg of air per stroke and picks the cell of nearly every map. Correct air first: a load error
  looks like a fuel, spark and cam error at once.
- On stock software the injection load ends at the top of a pressure model (the VO tables), while spark still
  follows the MAF. More air than the tables cover runs lean with timing that looks right. `MAPCALCULATED` is
  that model, not a sensor.
- Stock 430069 and MS42 end at 1389 mg/stk and 1024 kg/h. Most axes end far earlier.

**Fuel** ([fuel.md](references/fuel.md), [lambda.md](references/lambda.md), [injectors.md](references/injectors.md))
- Learned trims stay active at full load, and the v2.9 log does not show them. Clear and stop them before
  judging full load fuel.
- Catalyst protection adds fuel by itself, on a stock B30 from about 4300 rpm in a full pull. Four tables
  control it, not one.
- `ip_tib__n__maf` is the VANOS fault map on 430069 and also the cold map on MS42. Left stock on bigger
  injectors, one solenoid fault makes the mixture wrong by the whole injector scale.
- The dead time scale of MS43 is not settled (0.0427 or 0.032 ms per count). Never copy displayed ms between
  definitions or from a wiki table without its scale.

**Spark and torque** ([ignition.md](references/ignition.md), [torque-throttle.md](references/torque-throttle.md))
- The DME blends between a RON98 and a RON91 map by knock history. Making them equal removes the fallback.
- Optimum spark maps feed the torque model, not the coils. If you change them on MS43, change
  `ip_iga_ref_mon` and `ip_iga_ref_mon2` too.
- Torque limits have monitoring copies ending in `_mon` and `_mon2`. A change to one side needs the other.
- The two logged knock voltages are the noise of cylinders 3 and 4 only.

**Limits** ([limits.md](references/limits.md))
- Without a vehicle speed signal the limiter is `c_n_max_vs_diag`, 5248 rpm stock. Typical after a swap.
- A fault counter increment set to 0 hides the code, but the substitute function still runs.

**MS43X001** ([ms43x.md](references/ms43x.md))
- The same raw byte means twice the load of 430069 and four times the MAF flow. Never mix partials, and do
  not apply the 430069 patchlist.
- VE tables act in every load mode, also on the MAF. All images ship in MAF mode.
- The published E46 M54B22 image is faulty: its MAF table reads four times too high, 22 load items stand at
  twice stock and VE table 1 is a copy of table 8. Correct it before the first start.
- `c_inj_flow` for stock B30 injectors is 254 with density 0.72, not the 272 the B30 image ships with.
- The upper MAP diagnosis limit is 220.9 kPa. Above it the DME falls back to a throttle table that knows
  nothing about boost.
- A v2.9 log definition does not work with it. Use the MS43X001 ADX.

**MS42** ([ms42.md](references/ms42.md))
- Injection times count in 0.004 ms, on MS43 in 0.005333 ms. Raw values never carry over.
- `sa` means overrun in MS42 names and secondary air in MS43 names.

## 6. Reference index

Each file starts with a contents list. Read that first, then only the section you need.

| Read this | When |
| --- | --- |
| [tuning-workflow.md](references/tuning-workflow.md) | Any job longer than one question; red flags in a tune |
| [software.md](references/software.md), [naming.md](references/naming.md) | Picking the definition, programs, definition traps; reading an item name |
| [flashing.md](references/flashing.md) | Reading, writing, checksums, immobiliser, recovery |
| [hardware.md](references/hardware.md) | Which DME, board, memory layout, variants, stock images |
| [ms43x.md](references/ms43x.md), [ms43x-features.md](references/ms43x-features.md) | MS43X001: differences, VE, AFR target; boost, flex fuel, launch |
| [ms42.md](references/ms42.md), [ms42-items.md](references/ms42-items.md) | MS42: differences; item names against MS43 |
| [patchlist.md](references/patchlist.md) | Community patches for 430069 and MS42: function, conflicts, is it applied |
| [load.md](references/load.md), [sensors.md](references/sensors.md) | Load model and ceilings; MAF, MAP and temperature scalings |
| [fuel.md](references/fuel.md), [injectors.md](references/injectors.md), [lambda.md](references/lambda.md) | Base maps, full load, start, tip-in; injector change; closed loop and trims |
| [ignition.md](references/ignition.md), [vanos.md](references/vanos.md), [idle.md](references/idle.md) | Spark, knock, dwell; cams; idle |
| [torque-throttle.md](references/torque-throttle.md) | Pedal, throttle, torque limits, monitoring |
| [limits.md](references/limits.md), [limits-devices.md](references/limits-devices.md) | Limiters, catalyst protection, overrun; fan, thermostat, DISA, secondary air |
| [forced-induction.md](references/forced-induction.md) | Turbo and supercharger builds |
| [engine-swaps.md](references/engine-swaps.md) | M52TU on MS43, mixed engines, older chassis, gearboxes |
| [logging.md](references/logging.md), [log-channels.md](references/log-channels.md) | Recording a log; what a channel means |
| [log-diagnosis.md](references/log-diagnosis.md), [log-diagnosis-start.md](references/log-diagnosis-start.md) | From symptom to cause, running and starting |
| [dtc.md](references/dtc.md) | Trouble codes and how to suppress one |
| [can.md](references/can.md) | Frames, missing modules, gearbox and dash |
| [pinouts-ms43.md](references/pinouts-ms43.md), [pinouts-ms42.md](references/pinouts-ms42.md) | Pins, spare inputs and outputs |
| [sources.md](references/sources.md) | Opening a citation; where to get definitions |

## 7. Known limitations

- This skill covers these two DMEs, not engines in general. For the right approach to an engine, fuel or
  boost system, use the `engine-tuning` skill too, if it is installed.
- Nothing here has been tested on a car. The community definitions are generated and can contain errors:
  check a surprising value against the stock image.
- Best spark timing cannot be found from logs alone. It needs a dyno or torque measurement, and knock
  detection.
- A log shows what the DME believes. A wrong MAF curve or wideband scale looks like a perfect tune. Ask
  for independent measurements.

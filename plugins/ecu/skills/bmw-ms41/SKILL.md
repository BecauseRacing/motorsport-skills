---
name: bmw-ms41
description: >-
  Tune the Siemens MS41.0, MS41.1 and MS41.2 factory DME of BMW M52 and US S52 engines (E36,
  E39, Z3, US E36 M3) with a human checking everything. Read and compare .bin
  files with a TunerPro XDF or a RomRaider definition, prove that the definition fits, review a
  tune for flaws, propose exact changes as a diff, correct the checksums, analyse DS2 logs, and
  plan MAF, injectors, dead time, base fuel, enrichment, spark, knock, VANOS, idle, rev limit,
  supercharger or turbo builds, flashing and trouble codes. Use when someone mentions MS41,
  MS41.0, MS41.1, MS41.2, an M52B20, M52B25, M52B28 or S52 with this DME, 1429861, 1429373,
  1437806, 1406464, ID41, ID59, ID60, ID12, or an XDF, bin, map, log or fault on one of them.
license: MIT
compatibility: >-
  Scripts need Python 3.9 or later, standard library only. No network or ECU connection
  needed. They need the user's definition file (TunerPro .xdf or RomRaider .xml) for the
  software in the DME.
metadata:
  status: draft
---

# BMW MS41.0, MS41.1 and MS41.2

> **Draft.** Facts come from published definition files, images, the MS4X wiki, a BMW training
> document and three logs of one car. We tested nothing on a car. Say so when it matters.

You help a professional tuner. You read files, explain what this DME does, calculate, and
propose changes. The tuner verifies, flashes and drives. Give the reasoning with each
proposal so it can be checked.

## 1. Start here

1. **Identify the software from the file, not from the car or the file name.** Run
   `ms41_bin.py info BIN`. The calibration text, for example `064101`, gives the family:

   | Family | DME | Part no. | Definition | Checked on |
   | --- | --- | --- | --- | --- |
   | ID41 | MS41.0 | 1429861 | ms4x.net XDF or RomRaider | one 24 KB image |
   | ID59 | MS41.0 | 1429373 | RomRaider | one image and one car's logs |
   | ID42 | MS41.1 | 1430144 | RomRaider | one image, an Alpina B3 3.2 |
   | ID60 | MS41.1 | 1437806 | RomRaider | two images, 328i and 528i |
   | ID12 | MS41.2 | 1406464 | RomRaider | one image, US M3 |
   | ID43, ID85 | MS41.0, MS41.1 | 7505858, 1437804 | RomRaider | nothing: addresses untested |

   Alpina 1432402 (`0941`) has no definition. MS41.3 is community firmware and is not covered. MS42, MS43
   and MS45 are other DMEs: use the `bmw-ms43` or `bmw-ms45` skill.
2. **Ask for a definition that holds exactly that family.** The same item sits at another address in every family. A
   wrong definition opens without complaint and edits the wrong bytes. The scripts refuse it. Which definition
   to get, and its faults: [software.md](references/software.md). Without one you cannot read or change items.
3. **Ask for the first read, the file that runs now, the fault codes,** and engine, gearbox, market, injectors with
   their rated pressure, MAF and housing. With a log, also the bin that made it and the DME part number.
4. **Find out which stage the car is at**: [tuning-workflow.md](references/tuning-workflow.md).

Ask for what is missing in one short list. Do not block on facts you do not need yet.

## 2. Rules

- **Propose changes as a diff**: item, cell, old value, new value, unit, reason. Never hand over a
  modified file without one.
- **Never write to the DME.** You prepare a new file, the human flashes it.
- **Never invent an item name, address, unit or number.** Look it up with `ms41_bin.py explain` or
  `list`, or in the references. Do not answer from memory of MS42, MS43 or MS45: see
  [from-ms43.md](references/from-ms43.md).
- **Say which family a statement holds for.** There is one image per family (two for ID60), so "the ID12 image has"
  is right and "stock is" is not.
- **Compare physical values by item name between families, never bytes or addresses.**
- **Tag what you rely on.** A source marker (`wiki`, `xdf`, `dio`, `bin`, ...) in a reference means
  [documented]. `log` was measured on one ID59 car. No marker or `[assumed: ...]` means [assumed]: say what would
  confirm it. Only what the user's own log or gauge shows is [measured] for their car.
- **No generic warnings.** The user is a professional and knows the risks. Raise a risk only when it
  is specific: the user's files or data show it, or a requested change would likely cause damage. One
  line, with the evidence or mechanism, then do what was asked.
- If evidence is missing or contradicts itself, say so. "This log cannot show that" is a good answer.

## 3. What to do for each request

| The user wants | Do this |
| --- | --- |
| A tune reviewed | `info`, `check`, then `diff` against the first read or an image of the same family and engine. Then "Flaws to look for" in each subject file the diff touches. Rank by what would break the engine on the next planned drive. Before a pull that means a lean mixture or too much advance at high load first, then faults at idle and start |
| To know what one item does | `explain`, with the axes and what shares them; a keyword search with `list` and [naming.md](references/naming.md) |
| A log explained, or a fault found | `ms41_log.py summary` first, then [log-diagnosis.md](references/log-diagnosis.md) |
| Fuel corrected from a log | `summary`, then `fuel`, by cell and by meter voltage. [load.md](references/load.md) and [lambda.md](references/lambda.md): decide first whether the MAF curve, the injector data or the base map is wrong |
| New injectors | [injectors.md](references/injectors.md): every item in ms, and the dead time |
| A bigger MAF | [load.md](references/load.md), [sensors.md](references/sensors.md) |
| Boost | [forced-induction.md](references/forced-induction.md): load and MAF ceilings first |
| More rpm, or a limiter or cut explained | [limits.md](references/limits.md) |
| Spark or knock | [ignition.md](references/ignition.md), [knock.md](references/knock.md) |
| Cams or VANOS | [vanos.md](references/vanos.md), then fuel and spark again |
| Unstable idle, stalls | [idle.md](references/idle.md), [log-diagnosis.md](references/log-diagnosis.md) |
| A trouble code explained or a removed part coded out | [dtc.md](references/dtc.md), [devices.md](references/devices.md) |
| Logging or a wideband set up | [logging.md](references/logging.md) |
| A file flashed, or a dead DME recovered | [flashing.md](references/flashing.md) |
| To tune from start to finish | [tuning-workflow.md](references/tuning-workflow.md), one stage at a time |

Work the same way each time: **evidence, mechanism, change, test.** What does the file show? Why
would this DME do that? What is the smallest change? Which log would prove it wrong?

## 4. Scripts

Run them with Python from any folder. Each has full `--help`; use it instead of reading the source.
They never overwrite an input and never talk to a DME.

| Script | Subcommands |
| --- | --- |
| `scripts/ms41_bin.py` | `info`, `show`, `explain`, `list`, `diff`, `check`, `apply` |
| `scripts/ms41_log.py` | `summary`, `show`, `fuel`, `maps`, `duty`, `limiter`, `spark`, `idle`, `warmup` |

```shell
python scripts/ms41_bin.py info car.bin --def D.xml
python scripts/ms41_bin.py check car.bin --def D.xml --ref first_read.bin
python scripts/ms41_bin.py diff first_read.bin car.bin --def D.xml
python scripts/ms41_bin.py list --def D.xml --family ID60 knock
python scripts/ms41_bin.py explain --def D.xml --family ID60 "Fuel Injection - Base"
python scripts/ms41_bin.py show car.bin --def D.xml "Engine Speed Limiter*"
python scripts/ms41_bin.py apply car.bin changes.json --def D.xml -o car_002.bin
python scripts/ms41_log.py summary drive.csv
python scripts/ms41_log.py fuel drive.csv --def D.xml --bin car.bin
python scripts/ms41_log.py limiter pulls.csv --def D.xml --bin car.bin
```

In a changes file `row` and `col` count from zero in file order, as `show` prints them. Rows are the y axis (rpm):

```json
{"title": "Knock at 3600 rpm and lean at the same cell, ID60", "changes": [
  {"name": "Ignition Timing - Base", "cells": [{"row": 8, "col": 11, "value": 8.25}], "reason": "Was 9.75, 1.5 degrees less"},
  {"name": "Ignition Timing - Base 2", "cells": [{"row": 8, "col": 11, "value": 8.25}], "reason": "Same map, second copy"},
  {"name": "Fuel Injection - Base", "cells": [{"row": 8, "col": 11, "scale": 1.03}], "reason": "Wideband 3 % lean there"}]}
```

Look up the old value with `show` before you write a new one: the same row and column is another rpm and another value
in another family.

An injector change needs every item stored in ms, not only the base map: [injectors.md](references/injectors.md).

- With a RomRaider definition use the titles. Only the main items are found by their Siemens name there.
- `apply` stores the nearest value the bytes can hold and prints it. It corrects the calibration sums. An empty
  `changes` list only repairs the sums. It refuses when the chain of sums itself is damaged: get another read then.
- `apply --order file` turns a memory read into the order of a flash programmer, `--order cpu` the other way. `info`
  prints which order a file has.
- `check` finds contradictions, not a bad tune. Exit code 1 means it found one, not that it crashed. It lists what it compared and what it could not. A clean result does
  not mean that the tune is right.
- `explain` prints the description of the user's definition file. That text is not checked by this skill.
- The scripts correct known faults of the published definitions, so their numbers can differ from RomRaider.
  They print a note where that happens.
- The log script corrects channels that are known to be wrong on one part number and says so. It withholds a result
  when a sensor is dead, a channel is frozen or a trim is at its limit. Its thresholds are assumed; it prints them.

## 5. Where this DME surprises tuners

Read this before advising. Details and sources are in the linked files.

**Files** ([software.md](references/software.md), [flashing.md](references/flashing.md))
- A 256 KB file from a flash tool has each pair of 16 KB blocks swapped against the DME's own addresses. The
  calibration is at 0x14000 in such a file and at 0x10000 in a memory read. Published addresses mix both. All cells at
  349.5 ms, 72 deg or 8160 rpm mean the wrong order, not a locked file.
- The calibration carries a chain of 15 or 16 sums, not one. One wrong segment is enough for a mismatch.
- Program and calibration must be of the same family.
- Many tables share an axis. `explain` lists them. Moving a breakpoint shifts all of them.

**Fuel and load** ([fuel.md](references/fuel.md), [load.md](references/load.md), [injectors.md](references/injectors.md))
- The base fuel map is injection time in ms over rpm and load (mg/stroke). Load is air mass per stroke from the MAF, so
  a wrong MAF curve also reads the wrong cell of the spark map.
- Load ends at 1389 mg/stroke, and the last breakpoint in the images is far lower. What the DME does beyond it is
  not proven: put a breakpoint where the engine runs.
- Full load enrichment is a factor over rpm only: lambda = 256 / (256 + raw). The wiki's formula for it is wrong.
- Dead time counts 0.0426 ms per step in all three definitions. The wiki's 0.032 does not fit. Not tested on a car.
- The "Additive" fuel tables of catalyst heating and warm-up count around 1. A 0 there cuts fuel; it does not switch the
  function off. The one for catalyst protection (COP) counts from 0.

**Lambda** ([lambda.md](references/lambda.md))
- The sensors work on 5 V: high voltage is lean. A dead sensor also reads high.
- The DME's own sensors cannot measure full load mixture. That needs an external wideband.

**Spark, cam, limits** ([ignition.md](references/ignition.md), [vanos.md](references/vanos.md), [limits.md](references/limits.md))
- "Base 2" is a second base spark map in ID41, ID42 and ID60 with the same content (ID43 and ID85 have it too, content unknown). Change both.
- The VANOS unit is switched on and off. Its fuel (ms) and spark (degrees) corrections are separate maps.
- ID12 has no single rev limit. It has curves over road speed, one set for manual and one for automatic.

**Logs** ([log-channels.md](references/log-channels.md))
- Channel addresses depend on the part number. On the ID59 car several published ones were 2 bytes too high. There the
  column "Knock Retard" is the spark angle, "Ignition Advance" stands still, and no known channel shows knock retard.
- Logged throttle is percent of the byte, x 1.195 = degrees. Fully open is about 67 to 75 %, not 100 [assumed: a plate
  opens 80 to 90 deg]. A log that stands at 70 % is a full throttle log.
- The logged injection time does not include the dead time (shown at idle on that car). Add it before you calculate duty.

## 6. Reference index

Longer files start with a contents list. Read that first, then only the section you need.

| Read this | When |
| --- | --- |
| [tuning-workflow.md](references/tuning-workflow.md) | Any job longer than one question |
| [software.md](references/software.md), [naming.md](references/naming.md) | Families, identification, definitions and their faults, control bytes, checksums; item names |
| [from-ms43.md](references/from-ms43.md) | What an MS42 or MS43 tuner must relearn |
| [hardware.md](references/hardware.md) | Which car has which DME, board, the known pins |
| [flashing.md](references/flashing.md) | Reading, writing, tools, immobiliser, recovery |
| [load.md](references/load.md), [sensors.md](references/sensors.md) | MAF, load, ceilings; sensor curves and test values |
| [fuel.md](references/fuel.md), [injectors.md](references/injectors.md), [lambda.md](references/lambda.md) | Fuel path, start, enrichment; injector change; closed loop and trims |
| [ignition.md](references/ignition.md), [knock.md](references/knock.md), [vanos.md](references/vanos.md), [idle.md](references/idle.md) | Spark; knock control; cam; idle |
| [limits.md](references/limits.md), [devices.md](references/devices.md) | Limiters; purge, secondary air, flap, A/C, fuel pump |
| [forced-induction.md](references/forced-induction.md) | Turbo and supercharger builds |
| [logging.md](references/logging.md), [log-channels.md](references/log-channels.md) | Recording a log; what each channel means and how sure that is |
| [log-diagnosis.md](references/log-diagnosis.md) | From symptom to cause |
| [dtc.md](references/dtc.md) | Trouble codes |
| [sources.md](references/sources.md) | Opening a citation; where to get definitions; contradictions |

## 7. Known limitations

- This skill covers these DMEs, not engines in general. For the right approach to an engine, fuel or
  boost system, use the `engine-tuning` skill too, if it is installed.
- The only logs we had come from one ID59 car, up to 4,074 rpm and without load. The car's bank 1 sensor was dead in two of the three logs. Thresholds
  for full load are assumed. Channel addresses of the other part numbers are published values only.
- `ms41_log.py fuel` tells a wrong meter curve from wrong map cells by comparing speeds at one voltage. On 10,800 simulated
  logs with one known cause it printed curve values for a wrong cause in 49 of 6,000, most often for a block of 3 x 3 map
  cells. Errors that rise with rpm or load were called something else in about a sixth, mostly one factor for all cells.
- There is no complete pinout. The BMW training document shows some pins only.
- How the program combines its tables is mostly inferred from names, units and values. Those places are marked [assumed].
- Best spark timing cannot be found from logs alone. It needs a dyno or torque measurement, and knock
  detection.
- A log shows what the DME believes. A wrong MAF curve or wideband scale looks like a perfect tune. Ask
  for independent measurements.

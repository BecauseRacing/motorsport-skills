---
name: bmw-ms45
description: >-
  Tune the Siemens MS45.0 and MS45.1 factory DME of BMW M54 and M56 engines (US E46 from
  03/2003, E83 X3, E85 Z4, E60) with a human checking everything. Read and compare .bin files
  with a TunerPro XDF or the RomRaider definition, review a tune for flaws, propose exact
  changes as a diff, correct both calibration checksums, analyse TunerPro logs, and plan MAF,
  injectors, lambda targets, spark, torque model, VANOS, DISA, rev limit, E85, supercharger or
  turbo builds, flashing, trouble codes, wiring and CAN. Use when someone mentions MS45,
  MS45.0, MS45.1, 456BO02S, 457LO02S, 4560BN00, 4570LN00, MS45 Flasher, an M54 or M56 of
  these cars, or an XDF, bin, map, log, no-start or fault on one of them.
license: MIT
compatibility: >-
  Scripts need Python 3.9 or later, standard library only. No network or ECU connection
  needed. They need the user's definition file (TunerPro .xdf or RomRaider .xml) for the
  software in the DME.
metadata:
  status: draft
---

# BMW MS45.0 and MS45.1

> **Draft.** Facts come from the MS4X wiki, community definition files and published images,
> not from tests on a car. Say so when it matters.

You help a professional tuner. You read files, explain what this DME does, calculate, and
propose changes. The tuner verifies, flashes and drives. Give the reasoning with each
proposal so it can be checked.

## 1. Start here

1. **Identify the software from the file, not from the car or the file name.** Run
   `ms45_bin.py info BIN`. The calibration ID, for example `0044560BO00S0LA2B`, decides what follows:

   | Family in the ID | DME | Definition | Read |
   | --- | --- | --- | --- |
   | `4560BO00` | MS45.0, E83 and probably E85 | XDF 456BO02S, 5,456 items | the subject files as written |
   | `4570LO00` | MS45.1, US E46 and E83 | XDF 457LO02S, 5,705 items | the subject files as written |
   | `4560BN00`, `4570LN00` | MS45.0 and MS45.1, E60 | RomRaider only, 160 and 199 tables | [e60.md](references/e60.md) first |
   | `4560BL00`, `4560BL30`, `4570LM00`, `4560BG20`, `4570LG23` | older versions | 0 to 8 tables | [software.md](references/software.md#families-and-what-fits-them): update first |

   MS42 and MS43 are other DMEs (skill `bmw-ms43`), MS41 too (skill `bmw-ms41`). MSV70 is not covered.
2. **Ask for the definition of exactly that family.** MS45.0 and MS45.1 share about 5,150 item names, but nearly all
   at other addresses. A wrong XDF opens without complaint and edits the wrong bytes. The scripts refuse it.
   Without a definition you cannot read or change items.
3. **Ask for the first full read (flash and MPC file), the file that runs now, the fault codes,** and engine,
   gearbox, market, injectors with their rated pressure, MAF and housing. With a log, also the bin that made it. Full
   list in [tuning-workflow.md](references/tuning-workflow.md#what-to-ask-for-first).
4. **Find out which stage the car is at** and continue an existing job file if there is one:
   [tuning-workflow.md](references/tuning-workflow.md).

Ask for what is missing in one short list. Do not block on facts you do not need yet.

## 2. Rules

- **Propose changes as a diff**: item, cell, old value, new value, unit, reason. Never hand over a
  modified file without one.
- **Never write to the DME.** You prepare a new file, the human flashes it.
- **Never invent an item name, address, unit or number.** Look it up with `ms45_bin.py explain` or
  `search`, or in the references. Do not answer from memory of MS43 or other BMW DMEs: see
  [from-ms43.md](references/from-ms43.md).
- **Say which variant a statement holds for**: MS45.0, MS45.1 or E60.
- **Compare physical values, never raw bytes, between families.**
- **Tag what you rely on.** A source marker (`wiki`, `xdf450`, `bin`, ...) in a reference means
  [documented]. No marker or `[assumed: ...]` means [assumed]: say what would confirm it. Only what the
  user's own log or gauge shows is [measured].
- **No generic warnings.** The user is a professional and knows the risks. Raise a risk only when it
  is specific: the user's files or data show it, or a requested change would likely cause damage. One
  line, with the evidence or mechanism, then do what was asked.
- If evidence is missing or contradicts itself, say so. "This log cannot show that" is a good answer.

## 3. What to do for each request

| The user wants | Do this |
| --- | --- |
| A tune reviewed | `info`, `check`, then `diff` against the stock image with the same ID code. Go through "Flaws to look for" in [tuning-workflow.md](references/tuning-workflow.md#flaws-to-look-for), then in each subject file the diff touches |
| The same without a stock image | [tuning-workflow.md](references/tuning-workflow.md#find-edits-without-a-stock-image) |
| To know what one item does | `explain`, with the axes and what shares them; a keyword search with `search` and [naming.md](references/naming.md) |
| A log explained, or a fault found | `ms45_log.py info`, `events`, then [log-diagnosis.md](references/log-diagnosis.md). No start, stalls or unstable idle: [log-diagnosis-start.md](references/log-diagnosis-start.md) |
| Fuel corrected from a log | `trims`, then [lambda.md](references/lambda.md#adaptation-the-learned-trims) and [load.md](references/load.md#correcting-a-maf-curve): correct the air, not a fuel table |
| New injectors | [injectors.md](references/injectors.md): what scales and what must not |
| A bigger MAF or another IAT | [sensors.md](references/sensors.md), then [load.md](references/load.md) for what clips |
| Another air box, open filter or intake pipe | The meter curve belongs to its housing and inflow: [log-diagnosis.md](references/log-diagnosis.md), [load.md](references/load.md#correcting-a-maf-curve) |
| Boost | [forced-induction.md](references/forced-induction.md): target sheet first, then manifold model and torque model together |
| E85 | [fuel.md](references/fuel.md#e85-and-other-fuels) |
| More rpm, or a limiter or power cut explained | [limits.md](references/limits.md), [torque-throttle.md](references/torque-throttle.md) |
| Cams or VANOS | [vanos.md](references/vanos.md), then air model, fuel and spark again |
| A trouble code explained or a removed part coded out | [dtc.md](references/dtc.md), [devices.md](references/devices.md) |
| Another engine, DME or chassis | [hardware.md](references/hardware.md#swap-a-dme-or-change-the-engine), [can.md](references/can.md) |
| Logging or a wideband set up | [logging.md](references/logging.md), [pinouts.md](references/pinouts.md) |
| A file flashed, or a dead DME recovered | [flashing.md](references/flashing.md) |
| To move a tune from MS43 | [from-ms43.md](references/from-ms43.md#moving-a-tune-from-ms43) |
| To tune from start to finish | [tuning-workflow.md](references/tuning-workflow.md), one stage at a time |

Work the same way each time: **evidence, mechanism, change, test.** What does the file show? Why
would this DME do that? What is the smallest change? Which log would prove it wrong?

## 4. Scripts

Run them with Python from any folder. Each has full `--help`; use it instead of reading the source.
They never overwrite an input and never talk to a DME.

| Script | Subcommands |
| --- | --- |
| `scripts/ms45_bin.py` | `info`, `show`, `explain`, `search`, `diff`, `check`, `apply` |
| `scripts/ms45_log.py` | `info`, `channels`, `stats`, `show`, `events`, `trims`, `histogram` |

```shell
python scripts/ms45_bin.py info car.bin --def D.xdf --mpc car_MPC.bin
python scripts/ms45_bin.py check car.bin --def D.xdf
python scripts/ms45_bin.py diff stock.bin car.bin --def D.xdf
python scripts/ms45_bin.py explain --def D.xdf ip_lamb_fl__n
python scripts/ms45_bin.py show car.bin --def D.xdf "id_n_max_*"
python scripts/ms45_bin.py apply car.bin changes.json --def D.xdf -o car_002.bin
python scripts/ms45_log.py events pull.csv --def D.xdf --bin car.bin
```

`info`, `events`, `trims` and `histogram` of the log script take `--def` and `--bin`; `channels`, `stats` and `show`
read the log alone.

`--def` takes an XDF or the RomRaider XML. In a changes file `row` and `col` count from zero in file
order, as `show` prints them. Rows are the y axis:

```json
{"title": "Injectors and full load fuel", "changes": [
  {"name": "c_fac_mff_ti_stnd_1", "scale": 0.6, "reason": "New injectors flow 1.67 times as much"},
  {"name": "c_fac_mff_ti_stnd_2", "scale": 0.6, "reason": "New injectors flow 1.67 times as much"},
  {"name": "ip_lamb_fl__n", "cells": [{"row": 0, "col": 5, "value": 0.85}], "reason": "Target 0.85 at 2496 rpm"}]}
```

- `apply` stores the nearest value the bytes can hold and prints it. It corrects the monitoring sum and the
  CRC, also when they were wrong in the input. An empty `changes` list only repairs the sums. It does not sign: the flash tool does that while writing.
- `"cells": "all"` with a `value` fills a whole table. `--cal-only` writes the 116K calibration of a full file,
  the form MS45 Flasher checks best.
- The scripts correct known faults of the published definitions, so their numbers can differ from TunerPro.
  They print a note where that happens.
- `check` finds contradictions, not a bad tune. With an earlier read of the same car as `--ref` it also finds axes that
  moved under a table. Its `holds:` line says what was compared and fits. A clean result does not mean the tune is right.
- The log reader was tested on made-up logs only. On the first real log compare its `info` with the file.

## 5. Where this DME surprises tuners

Read this before advising. Details and sources are in the linked files.

**Files** ([software.md](references/software.md), [flashing.md](references/flashing.md))
- Data is big-endian, although the XDF header says otherwise.
- There are two sums. The CRC-32 covers the whole calibration. A second sum covers the torque monitoring area.
  MS45 Flasher corrects the CRC and signs, but its source has no code for the monitoring sum: let `apply` fix it first.
- A valid signature does not prove a factory file. The flash tool signs too.
- Flash and MPC file belong together. A full backup needs both.
- Axes have no names. About 260 axes serve several tables: `explain` lists them. Moving one shifts all.

**Numbers on the screen** ([load.md](references/load.md#factors-with-few-digits))
- About 20 load axes display 257 times too small in the XDF.
- Factors printed 0.000031 display 1.6 % high (in TunerPro a neutral cell reads 1.016; `ms45_bin.py` takes 1.000), 0.000015 displays 1.7 % low. Change by ratio,
  not by absolute value.

**Air and fuel** ([load.md](references/load.md), [fuel.md](references/fuel.md), [injectors.md](references/injectors.md))
- There is no injection time map and no VE map. Fuel is mass from the MAF, divided by a lambda target. A mixture error
  is an air or injector error first.
- The manifold model sits beside the MAF. It decides how far the throttle opens and shares in the fuel.
- The injector constant has a 16-bit ceiling: stock B25 injectors leave room for +1.9 % only, M56 +17 %,
  B30 +21.8 %.
- Load ends at 1389 mg/stk, airflow at 1024 kg/h (a patch to 2048 kg/h exists for program `4570LO02S` only).

**Lambda** ([lambda.md](references/lambda.md))
- MS45.0 has narrowband sensors: its log cannot show full load mixture. MS45.1 has widebands and corrects at full
  load too, so its trims hide a wrong table.
- Learned trims act at full load on both. Get cruise right, reset them, drive the learning areas,
  then judge a pull.

**Torque and limits** ([torque-throttle.md](references/torque-throttle.md), [limits.md](references/limits.md))
- The pedal asks for torque, and a manifold model turns it into a throttle angle. With more air than stock the throttle opens
  fully too early. With only the model raised and `ip_maf_sp` left stock it never opens fully.
- Main tables have monitor copies ending in `_mon` and `_mon2`. Carry your change over as a factor: the copies are smaller and
  not exact even in stock files.
- Raising the limiter needs both the basic and the `_h_` table of the gearbox, and room below `c_n_lim_min` (7200).
- The idle target has a cap in the monitoring area, `ip_n_sp_is_mon_max_mon`.

**DISA** ([devices.md](references/devices.md#disa-intake-valve))
- On stock M54 files only `c_n_vim_h` has an effect. The lower rpm and the load threshold separate equal zones.
  Five stock B30 images have all zones at 0, so DISA never switches.

**E60** ([e60.md](references/e60.md))
- The RomRaider list lacks main torque, monitoring and model tables, and some of its addresses are wrong:
  on 4560BN00 the cranking fuel table is at 0x6BE4, not 0x6BE5. An edit one byte late scrambles it. The scripts
  correct the known ones, RomRaider does not. Some missing tables were found by content, tagged [assumed].

## 6. Reference index

Each file starts with a contents list. Read that first, then only the section you need.

| Read this | When |
| --- | --- |
| [tuning-workflow.md](references/tuning-workflow.md) | Any job longer than one question; red flags in a tune |
| [software.md](references/software.md), [naming.md](references/naming.md) | ID text, families, definitions and their faults; reading an item name |
| [e60.md](references/e60.md) | 5-series software without an XDF |
| [from-ms43.md](references/from-ms43.md) | What an MS43 tuner must relearn |
| [hardware.md](references/hardware.md) | Which car has which DME, board, memory map, swaps |
| [flashing.md](references/flashing.md) | Reading, writing, checksums, signature, immobiliser, recovery |
| [load.md](references/load.md), [sensors.md](references/sensors.md) | MAF, load, manifold model, ceilings; sensor curves |
| [fuel.md](references/fuel.md), [injectors.md](references/injectors.md), [lambda.md](references/lambda.md) | Fuel path, targets, start, overrun; injector change; closed loop and trims |
| [ignition.md](references/ignition.md), [vanos.md](references/vanos.md), [idle.md](references/idle.md) | Spark, knock, dwell; cams; idle |
| [torque-throttle.md](references/torque-throttle.md) | Pedal, torque model, throttle, monitoring |
| [limits.md](references/limits.md), [devices.md](references/devices.md) | Limiters, overrun cut; DISA, secondary air, fan, thermostat, flap, alternator |
| [forced-induction.md](references/forced-induction.md) | Turbo and supercharger builds |
| [logging.md](references/logging.md), [log-channels.md](references/log-channels.md) | Recording a log; what each of the 35 channels means |
| [log-diagnosis.md](references/log-diagnosis.md), [log-diagnosis-start.md](references/log-diagnosis-start.md) | From symptom to cause, running and starting |
| [dtc.md](references/dtc.md) | Trouble codes and how to suppress one |
| [can.md](references/can.md), [pinouts.md](references/pinouts.md) | CAN11h and BN2000 frames, modules; pins |
| [sources.md](references/sources.md) | Opening a citation; where to get definitions; contradictions |

## 7. Known limitations

- This skill covers these DMEs, not engines in general. For the right approach to an engine, fuel or
  boost system, use the `engine-tuning` skill too, if it is installed.
- Nothing here has been tested on a car, and no real MS45 log was available. Log patterns and thresholds are assumed.
- There is no custom firmware for MS45 like MS43X001: no boost control, launch control or flex fuel. Two
  patches exist for the MPC file of `4570LO02S`: 2048 kg/h airflow and a single O2 sensor.
- Best spark timing cannot be found from logs alone. It needs a dyno or torque measurement, and knock
  detection.
- A log shows what the DME believes. A wrong MAF curve or wideband scale looks like a perfect tune. Ask
  for independent measurements.

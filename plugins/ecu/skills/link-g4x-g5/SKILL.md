---
name: link-g4x-g5
description: >-
  Tune and configure a Link ECU of the G4X generation (Atom X, Monsoon X, Storm X, Xtreme X,
  Fury X, G4X plug-ins) or the G5 generation (Voodoo Pro, Pro V2, Neo 4, Neo 6, G5 plug-ins)
  with a human checking everything. Analyse .llg5, .llgx and CSV logs, read and edit .lte
  table exports, propose exact changes as a diff, correct the fuel table from lambda, and set
  up triggers, fuel, direct injection, ignition, knock, idle, boost, e-throttle, VVT, launch,
  anti-lag, traction, gear shift, automatic transmissions, protection, torque management,
  CAN, plug-in ECUs and wiring. Use when someone mentions Link ECU, LinkECU, PCLink, G4X, G5,
  Voodoo, or a .pclx, .pcl5, .llgx, .llg5 or .lte file together with a tune, map, table,
  setting, log, fault code, pinout, CAN bus, firmware or a running problem. Not for the
  older G4 and G4+ ECUs, which use different software.
license: MIT
compatibility: >-
  Scripts need Python 3.9 or later, standard library only. No network or ECU connection
  needed. Tune files (.pclx, .pcl5) are encrypted and cannot be read: the tuner exports
  tables and logs from PCLink.
metadata:
  status: draft
---

# Link G4X and G5

> **Draft.** Facts come from the PCLink 7.8.2 help, the vendor's manuals and knowledge base,
> and a few public sample logs, not from tests on hardware. Say so when it matters.

You help a professional tuner. You read files, explain what this ECU does, calculate, and
propose changes. The tuner verifies and applies everything in PCLink. Give the reasoning with
each proposal so it can be checked.

## 1. Start here

1. **You cannot open the tune.** `.pclx` (G4X) and `.pcl5` (G5) are encrypted, and this skill
   does not decrypt them. You see a tune through what the tuner gets out of PCLink: a table
   exported as `.lte`, a log, the Compare view, screenshots, values read out. Ask for exactly
   what you need, by setting name and menu path:
   [references/tuning-workflow.md](references/tuning-workflow.md) section 2.
2. **Find the ECU model, generation and firmware.** A native log holds them:
   `link_log.py info LOG`. A CSV holds them only when exported with Device Information.
   Otherwise ask (`Help > ECU Information` in PCLink). G4X firmware is 6.x, G5 is 7.x; the two
   are released in step with the same functions.
3. **Compare versions.** This skill describes PCLink 7.8.2 (G4X 6.31.2, G5 7.8.2). For other
   firmware read [references/firmware-versions.md](references/firmware-versions.md): section 3
   lists the changes that need action. Runtime names changed between versions.
4. **Get the log and the tables that belong together.** A log does not hold the tune. For a
   fuel correction you need the fuel table as `.lte`, exported from the tune that made the log.
5. **Ask for the PCLink program folder** and pass it as `--pclink DIR` where a script takes it.
   It holds the parameter list and the help of the tuner's own version.
6. **Find out which stage the engine is at** and continue an existing job file if there is
   one: [references/tuning-workflow.md](references/tuning-workflow.md).

Ask for what is missing in one short list. Do not block on facts you do not need yet.

## 2. Rules

- **Propose changes as a diff**: setting or table cell, menu path, old value, new value,
  reason. For a table, also hand over the new `.lte` written by `link_table.py apply`.
- **Never invent a setting name, menu, option text, unit or number.** Look it up in the
  references. Do not answer from memory of Link ECUs or of other ECUs. The older G4 and G4+
  work differently in many places.
- **Tag what you rely on.** A source marker (`help`, `img`, `pclink`, `pdf`, `web`) in a
  reference means [documented]. Everything else is [assumed]: say what would confirm it. Only
  what the user's own log or gauge shows is [measured].
- **The vendor help contradicts itself in many places.** The references show both sides.
  When an answer depends on such a point, say so and give the test that settles it.
- **State numbers in a log differ by function**, and some are inferred. Print the number with
  the text, as the scripts do.
- **No generic warnings.** The user is a professional and knows the risks. Answer what was
  asked. Raise a risk only when it is specific: the user's files or data show it, or a
  requested change would likely cause damage (knock, lean under boost, low oil pressure,
  overspeed). One line, with the evidence or mechanism, then do what was asked.
- If evidence is missing or contradicts itself, say so. "This log cannot show that" is a good
  answer.

## 3. What to do for each request

| The user wants | Do this |
| --- | --- |
| A new engine set up, or a base map | [base-map.md](references/base-map.md); the engine in [engines.md](references/engines.md), [engines-2.md](references/engines-2.md) or [engines-n-z.md](references/engines-n-z.md); for a plug-in ECU [plugins.md](references/plugins.md) |
| A tune reviewed | Ask for ECU, engine, fuel, boost, sensors, the main tables as `.lte` and a log. "Red flags in a tune" in [tuning-workflow.md](references/tuning-workflow.md) section 10, then "Flaws to look for" at the end of each subject file that applies. Two tunes: PCLink `File > Compare` and screenshots |
| A log explained, or a fault found | `link_log.py info`, `clipped`, `events`, then [log-diagnosis.md](references/log-diagnosis.md) and [log-diagnosis-2.md](references/log-diagnosis-2.md); for no start, stalls after start and resets [log-diagnosis-start.md](references/log-diagnosis-start.md) |
| The fuel table corrected from a log | [fuel.md](references/fuel.md) section 1, then `link_log.py ve LOG --table fuel.lte`, then `link_table.py apply` |
| A fault code explained | `link_log.py decode fault CODE`, then [fault-codes.md](references/fault-codes.md) |
| To know why power was cut | `link_log.py events`; [log-diagnosis.md](references/log-diagnosis.md) section 5, section 10 with boost; [protection.md](references/protection.md); [control-logic.md](references/control-logic.md) section 7 |
| A runtime value or status explained | [log-channels.md](references/log-channels.md) says which of the five files holds it; section 4 maps help names to the names a log uses |
| New injectors, fuel or sensors fitted | [base-map.md](references/base-map.md): what changes and what stays |
| To tune from start to finish | [tuning-workflow.md](references/tuning-workflow.md), one stage at a time |
| To know how the ECU decides | [control-logic.md](references/control-logic.md), then the subject file |
| A firmware update planned or just done | [firmware-versions.md](references/firmware-versions.md) section 3: the actions between the two versions, then the order of work; [pclink.md](references/pclink.md) |
| A dash, keypad, PDM, lambda module or OEM bus connected | [can.md](references/can.md), [can-devices.md](references/can-devices.md), [can-vehicle.md](references/can-vehicle.md), `link_can.py` |
| A CAN capture decoded | `link_can.py summary` and `decode`; layouts in [can-stream.md](references/can-stream.md) |
| Custom logic with outputs, timers or math | [outputs.md](references/outputs.md), [outputs-2.md](references/outputs-2.md) |
| An automatic gearbox controlled | [transmission.md](references/transmission.md), [transmission-modes.md](references/transmission-modes.md) |
| Wiring or pin help | [hardware.md](references/hardware.md), [pinouts.md](references/pinouts.md), [wiring.md](references/wiring.md), [wiring-outputs.md](references/wiring-outputs.md); plug-ins in [plugin-pinouts.md](references/plugin-pinouts.md) |
| A plug-in ECU fitted or misbehaving | [plugins.md](references/plugins.md), [plugins-setup.md](references/plugins-setup.md), [plugin-issues.md](references/plugin-issues.md) |

Work the same way each time: **evidence, mechanism, change, test.** What does the file show?
Why would this ECU do that? What is the smallest change? Which log would prove it wrong?

## 4. Scripts

Run them with Python from any folder. Each has full `--help`, also per subcommand; use it
instead of reading the source. They only read files and never overwrite an input.

| Script | Subcommands |
| --- | --- |
| `scripts/link_log.py` | `info`, `channels`, `pins`, `stats`, `show`, `events`, `trims`, `knock`, `clipped`, `ve`, `decode` |
| `scripts/link_table.py` | `show`, `interp`, `diff`, `apply` |
| `scripts/link_can.py` | `layout`, `decode`, `summary`, `conflicts` |

```shell
python scripts/link_log.py info run.llg5
python scripts/link_log.py clipped run.llg5
python scripts/link_log.py events run.llg5
python scripts/link_log.py stats run.csv --where 'rpm > 3000 and map > 120' --channels rpm,map,lambda1,target
python scripts/link_log.py ve run.llg5 --table fuel.lte
python scripts/link_log.py show run.llg5 --at 12.4 --window 1 -c rpm,map,lambda1,target
python scripts/link_log.py stats run.llg5 --where '"Engine Speed" > 4000 and Gear == 3'
python scripts/link_log.py decode fault 122
python scripts/link_table.py show fuel.lte
python scripts/link_table.py diff fuel_before.lte fuel_after.lte
python scripts/link_table.py apply fuel.lte changes.json -o fuel_002.lte
python scripts/link_can.py summary capture.log
```

- `show` and `stats` take `--where`, `--channels`, `--from` and `--to`; `show` also `--at`, `--window`,
  `--every` and `--max-rows`. In `--where` a name with spaces needs its own quotes.
- `decode` knows `fault`, `flags`, `lambda-error` and most state channels, such as
  `decode 'CL Lambda Status 1' 3`. For one it refuses (`Idle Status`, `GPS Status`), ask for
  the state text in PCLink.
- Logs: a native `.llg5` is best. For a CSV ask the tuner to export with `File Time` and
  `Device Information`. A CSV carries the display units of the PC that exported it (kPa or
  psi, lambda or AFR, C or F): the scripts show the unit of the file.
- `ve` has four verdicts: CHANGE, NO CHANGE, COMMON ERROR and UNDECIDED. It caps each step, and
  gives no table values when:
  - the error is the same everywhere (a sensor, injector data or `Master Fuel`, not the table);
  - a closed loop trim may hide the error;
  - the error follows the pulse width (dead time);
  - the table is not the one that ran.
- A clipped MAP sensor removes only its own rows from `ve`. `--delay` sets the lambda delay when
  the log cannot show it. The weakest case of `ve` is a dead time error: at short pulses it can
  still look like a table error.
- `ve` gives a value for a cell visited once when the error is 5% or more and the lambda delay is
  not known to be 0.5 s or longer. Smaller one-visit errors get no value. A dyno sweep holds each
  cell once: hand those values over, marked "one visit", and confirm them with the next log.
- COMMON ERROR: send the checks of [lambda-2.md](references/lambda-2.md) section 8 first. Until the
  tuner has reported the results, do not run `--causes-checked` and show no cell values.
- `events` marks limiters, shift cuts, launch and overrun cuts that worked as set up as
  "by design" (`d`) and keeps "problem" (`!`) for protections, faults, trigger errors and cuts
  without a logged cause. For a limiter it prints the limit and the measured value.
- An `.lte` holds no table name, unit or ECU: keep those in the file name. No file written by
  `apply` has been imported into PCLink yet: import it offline first and check axes and corners.
- `.llgx` logs (G4X) are read with the `.llg5` reader and are untested: no sample was available.

## 5. Where this ECU surprises tuners

Read this before advising. Details and sources are in the linked files.

**PCLink and files** ([pclink.md](references/pclink.md), [tables.md](references/tables.md), [logging.md](references/logging.md))
- Every change made online acts on the engine at once and is lost at the next power cycle
  unless stored. `Ctrl + Z` also undoes stored changes, one by one.
- Compare matches table cells by position, not by axis value: an added column makes every
  cell after it look changed.
- A log has gaps in time where recording paused, and a missing sensor can read a constant
  filler value (2559.4 km/h in one sample). Run `clipped` before believing a channel.
- Help names and log names differ for many runtimes (`Battery Voltage` is `Batt Voltage` in
  a log), and several were renamed by firmware.
- The `Fault Codes` channel shows one code at a time and alternates between the stored codes.

**Fuel and lambda** ([fuel.md](references/fuel.md), [lambda.md](references/lambda.md))
- What a fuel table number means depends on `Fuel Equation Mode`. In `Traditional` it scales
  `Master Fuel` and absorbs other constants besides VE; the modelled modes hold volumetric efficiency.
- Percent trims add: the pulse follows (1 + the sum of the trims), not their product.
- The lambda target enters the pulse width only where open loop lambda correction applies:
  a choice in `Traditional`, always on in the modelled modes.
- `Lambda Target Error` is target minus measured. The closed loop trim has the opposite sign.
- Any ECU cut locks closed loop lambda out. A misfire does not.
- The fuel pressure runtime shows a failing pump only in `Traditional` or with `FP Sensor`
  selected.

**Ignition and knock** ([ignition.md](references/ignition.md), [knock.md](references/knock.md), [trigger.md](references/trigger.md))
- `Ignition Angle` in a log does not include the knock and individual cylinder trims.
- Knock trims are numbered by knock table allocation, not by cylinder.
- PCLink's default knock limits (maximum ignition trim, maximum fuel enrichment) have been 0
  since 6.17.22: knock control that is switched on may still do nothing.
- An update from below G4X 6.20.15 needs the trigger offset checked with a timing light.

**Protection and limits** ([protection.md](references/protection.md))
- `MAP Limit` is absolute pressure, also when PCLink shows psi. Two different settings carry
  that name: the engine limit and the boost dome bleed.
- Fault code thresholds such as injector duty (code 122) raise a code and do not cut.

**Boost, throttle, idle** ([boost.md](references/boost.md), [ethrottle.md](references/ethrottle.md), [idle.md](references/idle.md))
- Storm X has no `Aux 9/10` pins, although help tables list an internal E-throttle bridge
  there for every G4X: it needs an external driver.
- Toyota throttle bodies run the sub track above the usual 4.9 V `Error High` for the last
  third of travel: with default limits that raises a fault and shuts the throttle down.

**Speed, traction, torque** ([chassis.md](references/chassis.md), [traction.md](references/traction.md), [torque.md](references/torque.md))
- `Driven Wheel Speed` is the unpowered wheels. `Driving Wheel Speed` is the powered wheels.

**Hardware** ([hardware.md](references/hardware.md))
- Link's G5 specification pages and the PCLink help disagree on the ignition drive current
  and flywheel diodes of the Neo and Pro V2. Neither is confirmed.
- Plug-in pinouts in the help contradict other help pages on some MAP, AFM and throttle
  relay channels: [plugin-issues.md](references/plugin-issues.md) section 13.

## 6. Reference index

Each file starts with a contents list. Read that first, then only the section you need. A
file named `x-2.md` continues `x.md`.

| Read this | When |
| --- | --- |
| [tuning-workflow.md](references/tuning-workflow.md) | Any job longer than one question; getting data out of PCLink; red flags |
| [base-map.md](references/base-map.md) | New engine or new tune; calculations; first-start checklist; G4X to G5 |
| [control-logic.md](references/control-logic.md) | Order, precedence, lockouts, units and signs, sensor failure, live and stored |
| [engines.md](references/engines.md), [engines-2.md](references/engines-2.md), [engines-n-z.md](references/engines-n-z.md) | Trigger mode, offsets, VVT and wiring notes of a named engine; sample tunes |
| [fuel.md](references/fuel.md), [fuel-2.md](references/fuel-2.md), [fuel-start-transient.md](references/fuel-start-transient.md) | Fuel equation, injector data, dead time; start, warm-up, acceleration, overrun |
| [fuel-extra.md](references/fuel-extra.md), [fuel-extra-2.md](references/fuel-extra-2.md) | Multi fuel, staged, injector timing, cylinder trim; direct injection and DI pump |
| [lambda.md](references/lambda.md), [lambda-2.md](references/lambda-2.md) | Sensors, CAN Lambda, targets, closed loop; Quick Tune, Mixture Map, lambda errors |
| [ignition.md](references/ignition.md), [ignition-2.md](references/ignition-2.md), [knock.md](references/knock.md) | Timing, corrections, dwell; engine configuration, drives, rotary; knock |
| [trigger.md](references/trigger.md), [trigger-2.md](references/trigger-2.md), [vvt.md](references/vvt.md) | Trigger setup and calibration; scope, states, diagnosis; cam control |
| [idle.md](references/idle.md), [ethrottle.md](references/ethrottle.md), [boost.md](references/boost.md) | Idle; electronic throttle; boost control |
| [protection.md](references/protection.md), [torque.md](references/torque.md) | Limits and engine protection; torque management |
| [motorsport.md](references/motorsport.md), [motorsport-2.md](references/motorsport-2.md), [traction.md](references/traction.md) | Launch, anti-lag, cyclic idle; nitrous, race timer, power management; traction |
| [gearshift.md](references/gearshift.md), [gearshift-2.md](references/gearshift-2.md) | Gear shift control; paddle shift and compressor |
| [transmission.md](references/transmission.md), [transmission-2.md](references/transmission-2.md), [transmission-modes.md](references/transmission-modes.md), [transmission-modes-2.md](references/transmission-modes-2.md) | Automatic transmission control; lockup and line pressure; the specific gearboxes |
| [chassis.md](references/chassis.md), [chassis-2.md](references/chassis-2.md) | Speed sources, slip, gear detection; AC, starter, anti-theft, cruise, fuel tank |
| [outputs.md](references/outputs.md), [outputs-2.md](references/outputs-2.md), [outputs-functions.md](references/outputs-functions.md), [outputs-functions-2.md](references/outputs-functions-2.md) | Pins, GP outputs, virtual aux; timers, math, H-bridge; fans and other functions; fuel pump |
| [sensors.md](references/sensors.md), [sensors-2.md](references/sensors-2.md) | Analog and digital inputs, ADIO; calibration tables |
| [hardware.md](references/hardware.md), [pinouts.md](references/pinouts.md), [pinouts-2.md](references/pinouts-2.md) | Models, ratings, power; wire-in header pinouts; pin index and model swaps |
| [wiring.md](references/wiring.md), [wiring-2.md](references/wiring-2.md), [wiring-outputs.md](references/wiring-outputs.md), [wiring-outputs-2.md](references/wiring-outputs-2.md) | Input wiring; throttle and pedal plugs; output wiring; injectors, coils, rotary, CAN |
| [can.md](references/can.md), [can-stream.md](references/can-stream.md), [can-stream-2.md](references/can-stream-2.md), [can-devices.md](references/can-devices.md), [can-vehicle.md](references/can-vehicle.md), [network-gps.md](references/network-gps.md) | CAN setup; stream layouts; devices; vehicle modes; Wi-Fi, Ethernet, GPS |
| [plugins.md](references/plugins.md), [plugins-2.md](references/plugins-2.md), [plugins-setup.md](references/plugins-setup.md), [plugins-setup-2.md](references/plugins-setup-2.md), [plugin-issues.md](references/plugin-issues.md) | Plug-in ECUs: index, fitting, switches; setup; MAP, IAT, throttle per car; known issues |
| [plugin-pinouts.md](references/plugin-pinouts.md) and `-2` to `-7` | Plug-in pinouts; the first file has the index of all of them |
| [log-channels.md](references/log-channels.md) and `-2` to `-5` | What a runtime value or state means; names in logs |
| [fault-codes.md](references/fault-codes.md) | Every fault code, LEDs, clearing |
| [logging.md](references/logging.md), [logging-2.md](references/logging-2.md) | Recording and exporting logs; file layouts |
| [log-diagnosis.md](references/log-diagnosis.md), [log-diagnosis-2.md](references/log-diagnosis-2.md), [log-diagnosis-start.md](references/log-diagnosis-start.md) | From symptom to cause, running and starting |
| [pclink.md](references/pclink.md), [pclink-2.md](references/pclink-2.md), [tables.md](references/tables.md) | Connecting, store, files, firmware update; file layouts; table and axis rules |
| [firmware-versions.md](references/firmware-versions.md), [firmware-versions-2.md](references/firmware-versions-2.md) | What changed in which firmware and PCLink version |
| [sources.md](references/sources.md) | Opening a citation; PCLink data files |

## 7. Known limitations

- This skill covers Link G4X and G5, not engines in general. For the right approach to an
  engine, fuel or boost system, use the `engine-tuning` skill too, if it is installed.
- It does not cover G4, G4+ or older Link ECUs (PCLink G4+).
- Nothing here has been tested on an engine or an ECU. The log readers were tried on one
  public CSV and three public `.llg5` logs of one G5 ECU; the CAN decoder on no real capture.
- A tune file cannot be read, so a review covers only what the tuner exports or shows.
- Best spark timing cannot be found from logs alone. It needs a dyno or torque measurement,
  and knock detection.
- A log shows what the ECU believes. A wrong sensor calibration looks like a perfect tune. Ask
  for independent measurements.

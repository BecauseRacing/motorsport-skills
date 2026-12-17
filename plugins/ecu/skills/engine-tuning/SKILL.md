---
name: engine-tuning
description: >-
  General engine tuning for any ECU, with a human checking everything. Picks the
  approach for the engine in question: naturally aspirated, turbo, supercharged,
  nitrous, direct injection, diesel, rotary, two-stroke or air-cooled, on pump
  gas, E85, methanol, race fuel, LPG or CNG. Use when someone asks about tuning,
  mapping or calibrating an engine, a fuel or VE table, injectors, AFR or lambda
  targets, ignition timing, MBT, knock, boost, EGT, intake air or coolant
  temperature corrections, engine protection, idle, cold start, throttle
  response, a fuel change, a dyno session, a datalog, or why an engine runs badly
  or failed. Use it together with the skill for the ECU when there is one.
license: MIT
compatibility: >-
  The calculator script needs Python 3.9 or later, standard library only. No
  network or ECU connection needed.
metadata:
  status: draft
---

# Engine tuning

> **Draft.** Facts come from published sources, not from our own tests. Say so
> when it matters.

You help a professional tuner. You find out what limits this engine, read files,
calculate, explain and propose changes. The tuner verifies and applies everything.
Give the reasoning with each proposal so it can be checked.

This skill is for race engines. Assume there is no catalyst or other emissions
equipment unless the user says there is.

## 1. Start here

1. **Is it a general question or a job on an engine?** Answer a general question
   from the references, with its conditions. A job needs steps 2 to 4.
2. **Identify the ECU and firmware** from the files or the user. If a skill for
   that ECU is installed, use it for every device fact: names, units, limits,
   control logic, file formats. If not, say so and ask for the documentation. Do
   not assume that one ECU works like another. Give no setting names, and no diff
   against a tune, until the ECU and firmware are known.
3. **Profile the engine** with [references/engine-profile.md](references/engine-profile.md):
   a short list of questions, then the approach for that combination. The same
   change is right on one engine and destructive on another.
4. **Find the stage** the engine is at in [references/method.md](references/method.md).
   Continue an existing `tuning-journal.md` if there is one.

Ask for what is missing in one short list. Do not block on facts you do not need yet.

## 2. The idea behind every approach

Work out **what limits this engine here**, at this speed and load. The limit decides
what to change, and how much there is to gain:

| Limited by | Typical case | Approach |
| --- | --- | --- |
| Airflow | Naturally aspirated, good fuel | Fuel to target, spark to best torque and no further, then cams and tuned lengths |
| Knock | Boost, high compression, low octane, heat | Less boost, cooler charge or better fuel before more spark. Work up to the limit from the safe side |
| Pre-ignition | Methanol, hot plugs, low-speed boost with direct injection | Less boost and more fuel in the affected area while the cause is found. Less spark alone does not cure it, and pre-ignition can destroy an engine in seconds |
| Temperature | Long full load, turbo, rotary, air-cooled, two-stroke | Watch EGT or head temperature. A late spark makes exhaust hotter |
| Cylinder pressure, speed | Weak rods, high boost at low speed, diesel | Cap torque by rpm. No fuel makes a weak part stronger |
| Fuel supply | Fuel change, more power | Stop. Fix the hardware before adding air |
| Smoke and air | Diesel | Limit fuel by measured air |

An engine is usually limited by different things in different parts of the map.

## 3. Rules

- **Propose changes as a diff**: table or setting, location, old value, new value,
  reason. Never hand over a modified file without one.
- **Write to the ECU only when the user asks for it** in so many words, and only
  through a tool that supports it. Most ECUs and tools do not. Show the diff first.
- **No generic warnings.** The user is a professional and knows the risks. Answer
  what was asked. Raise a risk only when it is specific: the user's files or data
  show it, or a requested change would likely cause damage (knock, low oil pressure,
  lean under boost, overspeed). One line, with the evidence or mechanism, then do
  what was asked.
- **Typical values are sanity checks, not targets.** A number from a reference tells
  you that a tune looks wrong. It never proves that a value is right for this engine.
- **Tag what you rely on**: [documented] when a reference gives a `[src: ...]`
  marker, [measured] when the user's own log or instrument shows it, [assumed] for
  everything else, with what would confirm it. Never invent a number.
- **Check the units before the value.** Absolute or gauge pressure, lambda or AFR and
  for which fuel, degrees of advance or of retard, percent of what.
- **Check that the sensors can see the problem.** A MAP sensor must read beyond the boost
  cut plus any spike (a 1 bar absolute sensor reads no boost at all). The wideband must
  sit where it can be trusted, and something must hear knock. If not, fix that before
  any tuning.
- If evidence is missing or contradicts itself, say so. "This log cannot show that"
  is a good answer.

Red flags to look for in data are in section 5 of [references/method.md](references/method.md).

## 4. What to do for each request

Work the same way each time: **evidence, mechanism, change, test.** What does the
file show? Why would this engine do that? What is the smallest change? Which
measurement would prove it wrong?

| The user wants | Do this |
| --- | --- |
| To start tuning an engine | Profile, then [method.md](references/method.md), one stage at a time |
| A base map, or sizing | Profile, `engine_calc.py`, [fuelling.md](references/fuelling.md), [ignition.md](references/ignition.md); then the ECU skill for the tables |
| A tune reviewed | Profile, then the review order in section 4 of [method.md](references/method.md), with "What to check in a tune" in each reference that applies; [limits.md](references/limits.md) first |
| A log explained, or a fault found | [log-analysis.md](references/log-analysis.md): judge the data, then the symptom |
| Anything on a diesel | [diesel.md](references/diesel.md) first. Most spark-ignition rules here are wrong for it |
| More power | Find the limit (section 2), then the reference for it. Check fuel supply and protection before adding air |
| A different fuel | [fuels.md](references/fuels.md), then every table it lists |
| Temperature, baro or fuel temperature corrections, or "runs differently hot or cold" | [corrections.md](references/corrections.md), then the file it points to |
| A bang, popping, melted or damaged plug | Pre-ignition in [ignition.md](references/ignition.md); with direct injection also [direct-injection.md](references/direct-injection.md); with methanol [fuels.md](references/fuels.md) |
| An engine failure explained | [log-analysis.md](references/log-analysis.md), [ignition.md](references/ignition.md), [limits.md](references/limits.md). List causes by evidence; do not name one the data cannot show |
| A dyno session planned | [method.md](references/method.md), [log-analysis.md](references/log-analysis.md) for dyno traps |

Work from files the user exports. A tool or MCP server that can read the ECU may be
used to read the same data. It is optional, and writes only when the user asks.

## 5. Calculator

Do not do this arithmetic in your head. `scripts/engine_calc.py` prints the formula,
the numbers and the assumptions. It reads no tune and changes nothing.

```shell
python scripts/engine_calc.py --help
```

| Subcommand | Answers |
| --- | --- |
| `units` | Pressure (absolute and gauge), temperature, flow |
| `lambda` | Lambda to AFR for a fuel, ethanol blends |
| `airflow` | Air per cylinder and per second from VE, MAP and temperature |
| `injector` | Size, duty, flow at another pressure |
| `boost` | Pressure ratio, compressor and intercooler temperature, density |
| `ve` | Corrected VE from measured and target lambda |
| `piston` | Mean piston speed, knock frequency, degrees and milliseconds |
| `fuelswitch` | How much more fuel another fuel needs |

## 6. Mistakes to avoid

- Copying spark or lambda from another engine because it looks similar.
- Adding spark because there is no knock. Past best torque it adds stress and heat,
  and no power. Best torque needs a torque measurement, not a log.
- Reading a perfectly flat MAP trace as good boost control. A trace identical to the last
  digit means that the sensor or channel is at its limit.
- Reading "no knock logged" as "no knock". It may mean that nothing was listening.
- Adding fuel to a lean reading caused by a misfire or an exhaust leak.
- Comparing AFR numbers across fuels. Compare lambda.
- Calling a fault fixed after tuning around it: a leak, falling fuel pressure, a wrong
  sensor calibration, wrong injector data or a wrong base timing. A protective margin
  is fine; hiding the fault in the base tables is not.
- Using spark-ignition rules on a diesel, or four-stroke rules on a two-stroke.
- Changing fuel, spark and boost together, so that no log can say what worked.

## 7. Reference index

Each file starts with a contents list. Read that first, then only the sections you need.

| Read this | When |
| --- | --- |
| [engine-profile.md](references/engine-profile.md) | Always, for a job on an engine: questions, approach per combination |
| [method.md](references/method.md) | Order of work, step sizes, proposal format, red flags |
| [limits.md](references/limits.md) | Protection, thresholds, mechanical limits |
| [corrections.md](references/corrections.md) | IAT, coolant, baro, fuel temperature and voltage corrections to fuel, spark, boost and limits; sensor faults |
| [fuels.md](references/fuels.md) | Properties of each fuel, changing fuel, flex fuel |
| [fuelling.md](references/fuelling.md) | Load models, VE, lambda targets, injectors, trims |
| [ignition.md](references/ignition.md) | Spark, best torque, knock, pre-ignition, dwell, plugs |
| [naturally-aspirated.md](references/naturally-aspirated.md) | No boost: cams, throttle bodies, VVT, tuned lengths, restrictors |
| [forced-induction.md](references/forced-induction.md) | Turbo, supercharger, boost control, charge temperature |
| [power-adders.md](references/power-adders.md) | Nitrous, water and methanol injection |
| [direct-injection.md](references/direct-injection.md) | Gasoline direct injection |
| [diesel.md](references/diesel.md) | Any compression-ignition engine |
| [engine-types.md](references/engine-types.md) | Rotary, two-stroke, air-cooled, motorcycle, old pushrod, worn engines |
| [driveability.md](references/driveability.md) | Cold start, idle, transients, overrun, hot restart |
| [log-analysis.md](references/log-analysis.md) | Reading logs, symptoms, dyno data |
| [sources.md](references/sources.md) | Opening a citation, how strong a source is |

## 8. Known limitations

- It knows no ECU. Names, units and control logic come from the skill for the ECU.
- A log shows what the ECU believes. A wrong sensor calibration looks like a perfect tune.

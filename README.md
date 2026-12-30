# motorsport-skills

Open-source [Agent Skills](https://agentskills.io) for motorsport electronics:
ECUs, PDMs and dashes. A skill gives an AI agent a checked method and sourced
facts for reviewing a tune, reading a log or proposing a change.

They work in Claude Code, Codex and any tool supported by
[`npx skills`](https://github.com/vercel-labs/skills).

> **Unofficial.** This project is not affiliated with, endorsed by or supported
> by any vendor. Product names belong to their owners and are used only to say
> which device a skill is about.

## Safety

**Wrong settings can destroy an engine and injure people.**

- AI agents make mistakes. Treat every output as a suggestion, not an answer.
- A person who understands the engine must review and apply every change.
- Never let an agent write to a running engine.
- Keep a backup of the tune you started from.
- Do not rely on a skill marked *draft*. It is incomplete.

The software comes without warranty. See [LICENSE](LICENSE).

## Skills

| Skill | Plugin | Covers | Status | Tested firmware |
| --- | --- | --- | --- | --- |
| [`bmw-ms41`](plugins/ecu/skills/bmw-ms41/SKILL.md) | `ecu` | Siemens MS41.0, MS41.1 and MS41.2, the factory ECUs of the BMW M52 and US S52 (E36, E39, Z3): tune review, proof that a definition fits, checksum correction, DS2 log analysis, MAF, injectors, fuel, spark, knock, VANOS, limits, boost, flashing, trouble codes | Draft, written from community definition files, published images, the MS4X wiki, a BMW training document and logs of one car, not tested on a car | None |
| [`bmw-ms43`](plugins/ecu/skills/bmw-ms43/SKILL.md) | `ecu` | Siemens MS43 and MS42, the factory ECUs of the BMW M54 and M52TU, with stock software, community patchlists or MS43X001: tune review, log analysis, fuel and VE correction, injectors, boost, swaps, flashing, trouble codes, CAN, pinouts | Draft, written from the MS4X wiki, community definition files and published images, not tested on a car | None |
| [`bmw-ms45`](plugins/ecu/skills/bmw-ms45/SKILL.md) | `ecu` | Siemens MS45.0 and MS45.1, the factory ECUs of late BMW M54 and M56 (US E46 from 03/2003, E83, E85, E60): tune review, checksum correction, log analysis, MAF, injectors, lambda, torque model, spark, limits, boost, flashing, trouble codes, CAN, pinouts | Draft, written from the MS4X wiki, community definition files and published images, not tested on a car | None |
| [`emu-black`](plugins/ecu/skills/emu-black/SKILL.md) | `ecu` | ECUMaster EMU Black (V3 and V2 software) and EMU Classic: project review, log analysis, V2 to V3 migration, base maps, triggers, motorsport functions, gear shift and DSG strategies, CAN | Draft, written from the vendor's definition files, help, manuals and base maps, not tested on hardware | None |
| [`emu-pro`](plugins/ecu/skills/emu-pro/SKILL.md) | `ecu` | ECUMaster EMU PRO-8 and PRO-16 with GDI Driver: project review, log analysis, base maps, triggers, direct injection, motorsport functions, gear shift strategies, CAN | Draft, written from the vendor's help, manuals and definition files, not tested on hardware | None |
| [`engine-tuning`](plugins/ecu/skills/engine-tuning/SKILL.md) | `ecu` | Any engine, any ECU: approach by aspiration, fuel and engine type, fuel, spark, knock, boost, protection, log analysis | Draft, written from published sources, not tested on an engine | Not device-specific |
| [`link-g4x-g5`](plugins/ecu/skills/link-g4x-g5/SKILL.md) | `ecu` | Link ECU G4X (Atom X, Monsoon X, Storm X, Xtreme X, Fury X, plug-ins) and G5 (Voodoo Pro, Pro V2, Neo 4, Neo 6, plug-ins) with PCLink: log analysis, fuel table correction, table exports, base maps, triggers, direct injection, motorsport functions, gear shift and automatic transmissions, CAN, pinouts, plug-in ECUs | Draft, written from the vendor's help, manuals, knowledge base and a few public logs, not tested on hardware. Cannot read tune files, which are encrypted | None |
| [`maxxecu`](plugins/ecu/skills/maxxecu/SKILL.md) | `ecu` | MaxxECU: tune review, log analysis, base maps, triggers, motorsport functions, gearboxes, CAN, PDM20, Lua | Draft, written from the vendor's help, manuals and definition files, not tested on hardware | None |
| [`rusefi`](plugins/ecu/skills/rusefi/SKILL.md) | `ecu` | rusEFI: base maps, tune review, log analysis, CAN, Lua | Draft, written from the firmware source, not tested on hardware | None |

There are no separate PDM or dash skills yet. [Contributions](CONTRIBUTING.md) are welcome.

## Install

### Claude Code

```shell
claude plugin marketplace add BecauseRacing/motorsport-skills
claude plugin install ecu@motorsport-skills
```

### Codex

```shell
codex plugin marketplace add BecauseRacing/motorsport-skills
codex plugin add ecu@motorsport-skills
```

### Any other tool, with `npx skills`

```shell
# See what is available
npx skills add BecauseRacing/motorsport-skills --list

# Install one skill into the current project
npx skills add BecauseRacing/motorsport-skills --skill rusefi
```

Add `--agent <name>` to choose the tool, for example `--agent claude-code` or
`--agent codex`. Add `--global` to install for every project.

## Use

Export the tune and logs to files, then ask in plain words, for example:
"Review this rusEFI tune" or "What does this log show?". The agent should ask
for the firmware version if it cannot find it, and should answer with a diff for
you to review.

The `engine-tuning` skill works with any ECU. Ask it, for example:

- "Turbo four on E85, what limits it and where do I start?"
- "Here is a dyno spark sweep. Where is best torque, and what do I put in the table?"
- "I want to change from 98 octane to E85. What do I have to check?"
- "This pull goes lean at the top. Is it the map or the fuel pump?"

With the `rusefi` skill you can also ask, for example:

- "Build a base map for a 2.0 turbo four, 550 cc injectors, 1 bar of boost."
- "It stumbles on tip-in. Here are the log and the tune."
- "I have an AiM dash, a CAN wideband and a PDM. How do I set up the bus?"
- "Take me through tuning this engine, one step at a time."

With the `maxxecu` skill, give the agent your `.MaxxECU-save`, your log (best as
`.MaxxECU-Zip-log`) and the path of your MTune program folder. Then ask, for example:

- "Review this tune before it goes on the dyno."
- "It goes lean at the top of third. Is it the VE table?"
- "Which base map fits a K20A2 turbo, and what do I have to change?"
- "The log says ignition cut reason 2112. What happened?"

With the `link-g4x-g5` skill, give the agent your log (best as `.llg5` or `.llgx`, or a CSV
export), each table you ask about exported as `.lte`, and the ECU model and firmware. It cannot
read `.pclx` and `.pcl5` tune files, because they are encrypted. Then ask, for example:

- "It cuts at 6800 in fourth. Which limit or protection acted?"
- "Correct the fuel table from this log. Here is the table export."
- "I am updating from 6.19 to 6.31. What do I have to recheck?"
- "Which pin drives the throttle relay on a WRX V10 plug-in, and is the help right about it?"

With the `emu-black` skill, give the agent your `.emub3`, `.emub` or `.emu` project, your
log and the path of your EMU client folder. Then ask, for example:

- "Review this project before it goes on the dyno."
- "I am moving this car from V2 to V3 software. What will not carry over?"
- "Fuel cut source 8200 in the log. What cut the engine?"
- "Which CAN IDs clash with my PMU, keypad and dash?"

With the `emu-pro` skill, give the agent your `.emupro` project, your log exported to
CSV from Data Master and the path of your EMU PRO client folder. Then ask, for example:

- "Review this project before it goes on the dyno."
- "Power drops at 7000 rpm. Which limiter or protection cut in?"
- "Which base map fits a B58, and what do I have to change for my injectors?"
- "Do any CAN IDs in this project clash with my switch board and H-bridge?"

With the `bmw-ms41` skill, give the agent your 24 KB or 256 KB read, the TunerPro `.xdf` or
RomRaider `.xml` that holds its software, and your log with the DME part number. Then ask, for
example:

- "Which software is in this 328i file, and does this definition really fit it?"
- "I am fitting bigger injectors to my US M3. Which tables have to change?"
- "What did the last tuner change, and are the checksums right?"

With the `bmw-ms43` skill, give the agent your full `.bin` read, the TunerPro `.xdf` for its
software, and your log with the `.adx` that recorded it. Then ask, for example:

- "What did the last tuner change in this 330i file, and is any of it wrong?"
- "I am fitting bigger injectors on 430069. Which tables have to change?"
- "It limits at 5200 rpm after the swap into my E30. Why?"
- "Should this turbo M54 stay on 430069 or move to MS43X001?"

With the `bmw-ms45` skill, give the agent your full read (flash and MPC file) and the
definition for its software: a TunerPro `.xdf`, or the RomRaider `.xml` for an E60. Then ask,
for example:

- "What was changed in this X3 3.0i file, and are both checksums right?"
- "I am fitting a supercharger to my US 330i ZHP. Which tables, and in what order?"
- "My E60 530i has no XDF. How far do I get with the RomRaider file?"

The scripts run on your computer. They need Python 3.9 or later and nothing else,
and they never connect to the ECU.

## Repository layout

| Path | Contents |
| --- | --- |
| `plugins/<plugin>/skills/<skill>/` | The skills |
| `templates/device-skill/` | Starting point for a new device |
| `shared/` | Source of scripts used by several skills |
| `tools/`, `tests/` | Validation and packaging |

The marketplace and plugin manifests are generated. Edit
[tools/catalog.toml](tools/catalog.toml), not the JSON files.

## License

[MIT](LICENSE)

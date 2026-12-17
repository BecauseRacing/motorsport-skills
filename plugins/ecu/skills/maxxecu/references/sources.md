# MaxxECU: sources

Every source used by this skill, and how to open a citation.

Contents (read only the section you need):

- Citation markers
- Sources
- MTune definition files
- What the base maps and the sample log can show
- Looking further

## Citation markers

| Marker | Means | Open it at |
| --- | --- | --- |
| `[help: settings-fuel-lambda_control]` | A page of the MaxxECU help | `https://www.maxxecu.com/webhelp/settings-fuel-lambda_control.html` |
| `[pdf: race-gen2 p12]` | A page of a PDF manual, by key | the table below |
| `[dbc: 0x520]` | The official DBC for the default CAN protocol 1.3, by message ID | the download in the table below |
| `[maps: VE Table 1]` | Observed in the base maps that MTune installs: names, sizes, values | `BaseMaps` in the MTune program folder |
| `[mtune: ecuSettingsDefinitions.xml]` | A data file or folder that MTune installs, see the list below | the MTune program folder |
| `[log]` | Observed in one public log from a RACE-type ECU | the table below |

A fact with a marker is [documented]. `[maps]` and `[log]` facts show what those files
hold, not what the vendor promises. A technical statement without a marker is [assumed],
whether or not it says so. Nothing here is [measured]: no fact in this skill has been
checked on an ECU or an engine.

The help describes MTune 1.162.1 but keeps older notes. Screenshots are often older still.

## Sources

| Key | Source | Link | Revision | Accessed |
| --- | --- | --- | --- | --- |
| `help` | MaxxECU online documentation, also installed with MTune as `webhelp` | [webhelp](https://www.maxxecu.com/webhelp/) | MTune 1.162.1 | 2026-12-17 |
| `mtune`, `maps` | MTune 1.162.1 installer: definition files, 172 base maps, sensor and injector files | [downloads](https://www.maxxecu.com/downloads) | 1.162.1 | 2026-12-17 |
| `dbc` | Default CAN protocol, DBC file | [version 1.3](https://www.maxxecu.com/files/Documentation/Mixed/MaxxECU_Default_CAN_protocol_v1.3.zip) | 1.3 | 2026-12-17 |
| `race-gen2` | GEN2 RACE quick guide and wiring (REV2) | [PDF](https://www.maxxecu.com/files/Documentation/Manuals/MaxxECU%20GEN2%20RACE%20quickguide%20and%20wiring%20(REV2)-en.pdf) | REV2 | 2026-12-17 |
| `sport-gen2` | GEN2 SPORT quick guide and wiring (REV2) | [PDF](https://www.maxxecu.com/files/Documentation/Manuals/MaxxECU%20GEN2%20SPORT%20quickguide%20and%20wiring%20(REV2)-en.pdf) | REV2 | 2026-12-17 |
| `track-gen2` | GEN2 TRACK quick guide and wiring (REV2) | [PDF](https://www.maxxecu.com/files/Documentation/Manuals/MaxxECU%20GEN2%20TRACK%20quickguide%20and%20wiring%20(REV2)-en.pdf) | REV2 | 2026-12-17 |
| `quickstart` | Quick start guide, MINI, STREET, SPORT, RACE, PRO | [PDF](https://www.maxxecu.com/files/Documentation/Manuals/MaxxECU%20Quickstart%20Guide%20(MINI-STREET-SPORT-RACE-PRO)-en.pdf) | | 2026-12-17 |
| `mini` | MINI (REV10+) wiring | [PDF](https://www.maxxecu.com/files/Documentation/Wirings/MaxxECU%20MINI%20(REV10+)%20-%20Wiring-en.pdf) | REV10+ | 2026-12-17 |
| `street` | STREET (REV9+) wiring | [PDF](https://www.maxxecu.com/files/Documentation/Wirings/MaxxECU%20STREET%20(REV9+)%20-%20Wiring-en.pdf) | REV9+ | 2026-12-17 |
| `sport` | SPORT (REV9+) wiring | [PDF](https://www.maxxecu.com/files/Documentation/Wirings/MaxxECU%20SPORT%20(REV9+)%20-%20Wiring-en.pdf) | REV9+ | 2026-12-17 |
| `race` | RACE (REV9+) wiring | [PDF](https://www.maxxecu.com/files/Documentation/Wirings/MaxxECU%20RACE%20(REV9+)%20-%20Wiring-en.pdf) | REV9+ | 2026-12-17 |
| `pro` | PRO (REV10+) wiring | [PDF](https://www.maxxecu.com/files/Documentation/Wirings/MaxxECU%20PRO%20(REV10+)%20-%20Wiring-en.pdf) | REV10+ | 2026-12-17 |
| `expansion` | Expansion module wiring | [PDF](https://www.maxxecu.com/files/Documentation/Wirings/MaxxECU%20Expansion%20Module%20-%20Wiring-en.pdf) | | 2026-12-17 |
| `pdm20` | PDM20 wiring | [PDF](https://www.maxxecu.com/files/Documentation/Wirings/MaxxECU%20PDM20%20-%20Wiring-en.pdf) | | 2026-12-17 |
| `pwm-can` | PWM CAN module manual | [PDF](https://www.maxxecu.com/files/Documentation/Manuals/MaxxECU%20PWM%20CAN%20module%20-%20Manual-en.pdf) | | 2026-12-17 |
| `v1` | V1 handbook (discontinued ECU) | [PDF](https://www.maxxecu.com/files/Documentation/Discontinued/MaxxECU%20V1%20Handbook-en.pdf) | | 2026-12-17 |
| `log` | `ArmyBase3Cylinder.MaxxECU-Log`, 32 channels, 11,528 samples | [telemetry-visualizer](https://github.com/yalukaiwo/telemetry-visualizer/tree/main/public/sample-data) | | 2026-12-17 |

The manuals, help, definition files, base maps and sensor files are Maxxtuning AB's. This skill restates facts
in its own words and contains no vendor text, base map or sensor file.

## MTune definition files

MTune installs plain data files that describe every setting and channel. They are to a
MaxxECU tune what the .ini is to a TunerStudio tune. Ask the user for their MTune program
folder and pass it to the scripts as `--mtune DIR`.

| File | Holds |
| --- | --- |
| `ecuSettingsDefinitions.xml`, `pdmSettingsDefinitions.xml` | Limits, scale, unit class, first firmware version of each setting |
| `helpDef.eng.xml` | The tooltip of a setting, often newer than the help page |
| `ecuRealtimeDataDefinitions.xml` | ID, name, unit, range of each log channel; meaning of cut reasons, error codes and states |
| `luaPreProcessor.lut` | Lua names of the channel IDs |
| `default.MaxxECU-save`, `default2.MaxxECU-save` | All settings at their defaults; the second is for GEN2 |
| `sensors`, `predef` | Sensor curves and injector data |
| `BaseMaps`, `webhelp` | The base maps and the help |

The option texts of drop-down lists are in none of them.

## What the base maps and the sample log can show

- A tune stores most options as a bare number, and no file lists what each number means. Where this skill names the meaning of a
  number, it was worked out from base maps of known engines together with the option list
  in the help. It is marked as inferred. Confirm it in MTune before relying on it.
- A base map value shows what Maxxtuning shipped for one car. It is not a recommendation.
- The log has ten samples per second and one engine. It shows the file format and some
  channel IDs, not all channels.

## Looking further

The user's MTune program folder holds the help for the installed version (`webhelp/*.html`),
the base maps and the sensor and injector files. Read those before guessing. Online, every
help page is at the address in the first table; `software_releases` lists all versions.

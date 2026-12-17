# rusEFI: sources

Every source used by this skill, and how to open a citation.

Contents (read only the section you need):

- Citation markers
- Sources
- Looking further

## Citation markers

| Marker | Means | Open it at |
| --- | --- | --- |
| `[fw: controllers/x.cpp:123]` | Firmware source, path under `firmware/`, line 123 | `https://github.com/rusefi/rusefi/blob/57e686f0e732d246455c7c465178100580d9feec/firmware/controllers/x.cpp#L123` |
| `[repo: docs/x.md]` | Any other file in the firmware repository, path from its root | `https://github.com/rusefi/rusefi/blob/57e686f0e732d246455c7c465178100580d9feec/docs/x.md` |
| `[lib: util/x.h:12]` | The `libfirmware` submodule used by that commit | `https://github.com/rusefi/libfirmware/blob/b460157a97986aa4d3571cab37dac5b00f0bc63d/util/x.h#L12` |
| `[wbo: for_rusefi/x.h:12]` | The wideband controller repository used by that commit | `https://github.com/rusefi/wideband/blob/f96da648d6308b5e80f386ff64111c0bd61ce457/for_rusefi/x.h#L12` |
| `[ini: dialogName]` | The generated TunerStudio definition, by section or dialog name | search `firmware/tunerstudio/generated/rusefi_uaefi.ini` at the same commit |
| `[wiki: Page-Name]` | rusEFI wiki | `https://wiki.rusefi.com/Page-Name` |
| `[changelog: August 2026]` | That release in the firmware change log | [CHANGELOG.md](https://github.com/rusefi/rusefi/blob/57e686f0e732d246455c7c465178100580d9feec/firmware/CHANGELOG.md) |

A fact with a marker is [documented]. A technical statement without one is
[assumed], whether or not it says so. Nothing here is [measured]: no fact in this
skill has been checked on hardware.

When code and wiki disagree, this skill follows the code, because the wiki often
describes older firmware. Line numbers are valid only for the pinned commit. On
other firmware the behaviour may differ: check the same file at that version.

## Sources

| Source | Publisher | Link | Revision | Accessed |
| --- | --- | --- | --- | --- |
| Firmware source | rusEFI project | [rusefi/rusefi](https://github.com/rusefi/rusefi/tree/57e686f0e732d246455c7c465178100580d9feec) | `57e686f`, 2026-12-17, development branch after the August 2026 release | 2026-12-17 |
| Helper library | rusEFI project | [rusefi/libfirmware](https://github.com/rusefi/libfirmware/tree/b460157a97986aa4d3571cab37dac5b00f0bc63d) | `b460157` | 2026-12-17 |
| Wideband controller | rusEFI project | [rusefi/wideband](https://github.com/rusefi/wideband/tree/f96da648d6308b5e80f386ff64111c0bd61ce457) | `f96da64` | 2026-12-17 |
| Wiki | rusEFI project | [wiki.rusefi.com](https://wiki.rusefi.com) | `98e553e`, 2026-12-16 | 2026-12-17 |

The firmware and wiki are GPL-3.0. This skill restates facts in its own words and contains no
rusEFI code or wiki text.

## Looking further

If this skill does not answer a question and you have network access or a local
copy of the firmware, read the source instead of guessing:

| Looking for | Where, under `firmware/` |
| --- | --- |
| A setting, its comment, unit and limits | `integration/rusefi_config.txt` |
| Default values | `controllers/algo/defaults/` |
| How a log channel is computed | the `.txt` file next to the matching `.cpp` |
| Fuel | `controllers/algo/fuel_math.cpp`, `controllers/algo/airmass/`, `controllers/algo/fuel/` |
| Ignition | `controllers/algo/ignition/`, `controllers/engine_cycle/spark_logic.cpp` |
| Cuts and limits | `controllers/limp_manager.cpp` |
| Idle | `controllers/actuators/idle_thread.cpp` |
| Trigger | `controllers/trigger/` |
| CAN | `controllers/can/` |
| Lua functions | `controllers/lua/lua_hooks.cpp` |
| Board pin names | `config/boards/<board>/connectors/` |

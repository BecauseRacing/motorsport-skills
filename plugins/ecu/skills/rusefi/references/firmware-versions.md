# rusEFI: firmware versions

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. The signature
- 2. Where the version shows
- 3. Getting the matching .ini
- 4. Release, snapshot, development, LTS
- 5. Tested versions
- 6. Changes that affect tunes, control logic and logs
- 7. Updating firmware and what survives

Read this first in every session. Nothing in this skill is tied to a tested firmware build: no facts were checked on hardware. They were read from source at commit 57e686f (2026-12-17). That is a development tree after the August 2026 release, with an "Unreleased" changelog section. For any other build, every behaviour below is [assumed] until you check the changelog rows in section 6.

## 1. The signature

Format, built at compile time by `gen_signature.sh` [wiki: INI-lookup-logic]:

    <label> <branch>.<YYYY.MM.DD>.<board>.<hash>
    example: rusEFI master.2026.12.15.uaefi.3963913530

| Part | Meaning |
|---|---|
| label | `rusEFI`, or a custom board's white label |
| branch | git branch of the build: `master` is development. LTS builds come from an `lts` branch (the MCP `download_bundle` tool accepts names like `lts-26`) [repo: java_console/mcp_ecu/README.md] |
| date | build date, Europe/London time. It is not the commit date |
| board | short board name, for example `uaefi`, `proteus_f7`, `alphax-4chan` |
| hash | a number derived from the configuration layout [wiki: INI-lookup-logic] |

Consequences:
- The hash changes when the layout changes (a setting added, moved or resized). It does not prove which code is running. Two builds with the same layout and board but different logic may share a hash. Use date + hash + board together. [assumed] Confirm by comparing two builds.
- A tune (`.msq`) and an `.ini` belong together only if the signature matches. A near date is not good enough: offsets can differ.
- The firmware has no git commit hash in the signature. The numeric version in the console is the build date as a number, for example 20261216 [fw: controllers/engine_controller.cpp:897].
- Files inside a source tree can be out of step. In the pinned tree, `rusefi_uaefi.ini` says 2026.12.15 while the generated header says 2026.12.16 [fw: tunerstudio/generated/rusefi_uaefi.ini:47]. Do not use such files as the `.ini` for a real ECU. Use the `.ini` that came with the build.

## 2. Where the version shows

| Place | What you see |
|---|---|
| `.msq` tune | `<versionInfo firmwareInfo="20261213" signature="rusEFI master...." />` near the end of the file. The channel `byFirmwareVersion` (units "index") holds the build date of the firmware that last loaded the tune. This can differ from the signature if the tune was loaded by a newer build and saved by TS later [fw: controllers/flash_main.cpp:258] |
| `.ini` | `signature = "..."` in the `[TunerStudio]` section [fw: tunerstudio/generated/rusefi_uaefi.ini:47] |
| Host `.mlg` (console, MCP) | the embedded `.msq` (`LogStart_MAIN_TUNE`) carries the signature. Extract with the MCP tool `extract_tune_from_log` [repo: java_console/mcp_ecu/README.md] |
| SD card `.mlg` | no signature, no embedded tune. Header timestamp is zero [repo: docs/AI/sd_card_logging.md]. Ask the human for the tune and signature |
| `.teeth` / `.teethbin` | none |
| TunerStudio | the title bar uses the `V` command: `rusEFI v<date>@<hash>` [fw: console/binary/tunerstudio.cpp:1003]. Project properties show the signature the `.ini` expects |
| rusEFI tuner console | Messages tab at start: "rusEFI v<date>@<hash> now=..." [fw: console/eficonsole.cpp:59]. The `ecu_info` MCP tool returns the signature |
| Live data | channel `firmwareVersion` ("ECU: Software Version") [fw: tunerstudio/generated/rusefi_uaefi.ini:3449] |
| USB drive | the ECU shows an "INI Drive" holding the matching `.ini` [fw: hw_layer/mass_storage/mass_storage_init.cpp:123] |

If the human cannot supply a signature, stop and ask. Do not analyse a tune or log against a guessed layout.

## 3. Getting the matching .ini

In order of trust:
1. The USB "INI Drive" of the ECU itself (compressed as 7z since February 2026) [changelog: February 2026].
2. The bundle the firmware came from (`rusefi.ini`) [wiki: rusEFI-bundle].
3. The online store. Replace the dots and the space of the signature with slashes and lower-case the label: `rusEFI master.2024.02.02.alphax-4chan.1293678056` becomes `https://rusefi.com/online/ini/rusefi/master/2024/02/02/alphax-4chan/1293678056.ini` [wiki: INI-lookup-logic]. Custom and unreleased boards return 404.
4. The console cache `~/.rusEFI/ini_database/<hash>.ini` [repo: README-mcp.md].

The console and the TS cache normally download the right file by themselves.

## 4. Release, snapshot, development, LTS

| Channel | What it is | When to use |
|---|---|---|
| Release | tested build from the board's page | default for a car that must run [wiki: Release-Snapshot-Latest-firmware] |
| LTS | a branch named `lts_yyyymmXXX`, cut from a release tag; maintainers cherry-pick fixes from master and update the changelog [wiki: Internal-Technical-Document-Long-Term-Support-LTS]. A bundle can receive later builds from its branch | long-lived vehicles; stay on it unless you need a feature |
| Snapshot / development (`master`) | latest build with all new work. The standard universal installer follows the snapshot channel by default | if you need a fix that is not released, or you help test |
| Pre-release (GitHub) | automatic nightly builds | testers |

Rules that follow:
- A snapshot can change tune layout and behaviour between two days. Never update right before an event: the wiki says at least a week before.
- "Update application" updates the PC program. "Update ECU firmware" updates the ECU. They are separate [wiki: HOWTO-Update-Firmware].
- The installed universal tuner uses snapshots even if the ECU runs a Release. To stay on Release or LTS, start the tuner from the matching bundle.
- Older releases stay available on GitHub for going back.

## 5. Tested versions

| Firmware | Tested on (date) | What was checked | Tag | Source |
|---|---|---|---|---|
| none | none | No firmware was run on hardware for this skill. All facts were read from source | n/a | firmware at commit 57e686f (2026-12-17), wiki at 98e553e (2026-12-16) |

Rule for the agent: if the signature date is older than the August 2026 release, read the rows below that are newer than the user's build before trusting any other reference file. Every other file describes the 57e686f tree.

## 6. Changes that affect tunes, control logic and logs

Newest first. Release names are the changelog headings. "Act" is what a tuner must do. Items marked "(code only)" are in the source at 57e686f but not in `CHANGELOG.md`.

### Unreleased (after August 2026 "Day 1631")

| Change | Act |
|---|---|
| New optional features, all added in this section: engine state machine and state-based short-term trim regions, advanced VVT (oil-pressure base duty, signed-error P-gain, integral limits), state-aware DFCO (Overrun, Decel, Both), time-based WOT enrichment with an AFR offset curve, burst knock retard, TPS1/TPS2 smoothing, rolling launch, output-shaft speed input, clutch-aware gear detection, transmission slip, A/C-pressure fan mode | After an update, confirm each new feature is off or neutral in the tune. New fields in an old tune start at 0; the firmware only repairs some of them [repo: docs/calibration-compatibility.md] |
| Injector dead time: when compensation is None, or rail pressure is missing or invalid, lag is read at the configured reference pressure, also before the first pressure update (#10463). Invalid fuel pressure uses nominal pressure and skips HPFP mass correction | Check `injectorCompensationMode` and `injector_battLagCorrTable` pressure bins. Lag values in the table's first pressure row no longer apply by accident |
| Zero-delay fuel protections cut only when lambda, oil pressure or injector duty is really over the limit | A protection with delay 0 that used to trip at the limit edge now needs the limit exceeded. Re-test protections. See [protection.md](protection.md) |
| Max oil-pressure protection starts its timeout when the engine begins running | Re-test oil-pressure cuts |
| TPS accel enrichment clears on engine stop. Predictive MAP caps the event duration across TPS retriggers | Expect less fuel on restart; re-check transient fuel |
| Closed-loop VVT output stops when cam feedback is missing or stale. VVT activation delay honours fractions of a second | Check VVT behaviour after a cam sensor fault |
| Launch: invalid vehicle speed no longer enables the hard spark cut. Disabling launch clears the cached cut | Re-check launch setup |
| Failed A/C pressure sensor no longer re-enables the compressor after a pressure cut. Boost fuel cut stays on when the MAP sensor fails. Anti-lag stops after its timeout (0 = unlimited) | Review these failure modes |
| Priming skips injection when fuel is disabled, flood clear is active or the engine already started. Kick-start cranking respects Lua ignition cuts and phase sync. Invalid ethanol reading uses the primary stoichiometric ratio | Re-check start-up behaviour |
| Ignition schedule rebuilds discharge the coil charged under the old output mapping | None |
| Host logs get an embedded tune (MLVLG v2) | Use `extract_tune_from_log`. See [logging.md](logging.md) |
| Conditional SD logging (`sdCardConditionalLogging` and `sdLog*` settings) and the `.teeth` / `.teethbin` split (code only) | Older firmware always logs and has one `.teeth` extension |
| Triggers: 36-2-2 Suzuki, Nissan VK56DE, new firing orders (Ferrari flat-plane V8, XR10 selectable) | None unless you use them |

### August 2026 "Day 1631"

| Change | Act |
|---|---|
| Breaking: Dodge Neon 2003 crank now really uses the crank decoder (#8977) | Re-check trigger offset on that engine |
| Breaking: uaEFI, uaefi121, super-uaefi, huge, 121vag pedal sensor 2 (PPS2) calibration changed (#9549, #9551) | Re-check pedal calibration and the pedal 1/2 agreement on those boards |
| Idle VE table with an electronic throttle uses the accelerator pedal, like the main idle logic | Re-check idle fuelling on drive-by-wire |
| `launchTpsThreshold` must be above a minimum | Check launch settings |
| Fan control PWM, per-cylinder knock gain, ETB bench test button, new firing order 1-6-2-5-3-4 | None |
| SD card access over USB made reliable (#9664). USB serial stability (#9860) | Older builds may drop the SD or console link |

### February 2026 "Day 1458"

| Change | Act |
|---|---|
| Breaking: CAN bit rate 666k (#8784) | If a device uses 666 kbit/s, re-check. See [can.md](can.md) |
| ETB calibration had a 3 percent scale error (#8863) | Re-run ETB calibration after updating |
| Settings could corrupt option bytes if power was cut during a save (#8926). The wiki says builds between October 2025 and January 2026 were fragile in poor power [wiki: HOWTO-Update-Firmware] | Keep stable power during updates and burns |
| FatFS R0.16, flash writes abort on undervoltage, INI on the USB drive as 7z | None |

### October 2025 "Day 1333"

| Change | Act |
|---|---|
| Long-term fuel trim stored on the SD card (#6223) | Needs the card in ECU mode. See [fuel.md](fuel.md) |
| Fahrenheit option (#4788) | Check units when comparing values |
| Predictive MAP accel enrichment blend duration is a curve (#8579) | Re-enter the old single value as a curve |
| Fixes: ETB PID reset caused accel enrichment and an AFR dip (#8392). Clutch-up-switch torque reduction was inverted (#8447). TPS accel fuel during cranking (#8500). Migration failed on a large diff (#8524) | Re-check transient fuel and clutch inputs |
| Lua: `LUA_USER_HEAP` no longer used | See [lua.md](lua.md) |

### June 2025 "Day 1210"

| Change | Act |
|---|---|
| SD mode selection does not wait for USB when battery voltage is present (#7424) | See [logging.md](logging.md) |
| Injector lag is a table (#7522) | Old single lag values must be moved into `injector_battLagCorrTable` |
| Boost open-loop axis separated from the closed-loop axis (#7580) | Re-check boost tables |
| MAP window averaging was broken from April 20 2025 until this fix (#7867, #7869) | Treat MAP, fuel and VE data from builds in that window as suspect. Re-check MAP-based tuning |
| Lua default tick rate 10 Hz to 200 Hz | Scripts that count ticks change speed |
| Fractional tach ratio, modern Chrysler VVT cam decoder, GMLAN slow baud | None |

### February 2025 "Day 1075"

| Change | Act |
|---|---|
| Breaking: Lua `onCanRx` parameter uses Lua (1-based) indexing (#7110) | Fix all CAN receive scripts |
| Breaking: after-start enrichment engine-cycles axis is U16 | Re-check `postCrankingDurationBins` |
| Boost open-loop with MAP Y axis could raise a critical error (#7093) | Update if you hit it |
| SD card bit data points (#7227), SD management (#7327), built-in watchdog F7/H7 | Log channel set changed |

### November 2024 "Day 998"

| Change | Act |
|---|---|
| Breaking: secondary injectors use `secondaryInjectorCompensationMode` and `secondaryInjectorFuelReferencePressure` instead of the primary ones (#6972) | Re-enter secondary injector compensation |
| Wasted spark on odd cylinder counts; can run without a cam | None |
| Boost control load axis range renamed (#6840). `alphaNUseIat` calculation fixed (#6907). DFCO MAP hysteresis (#6915) | Re-check boost axes and alpha-N |
| I-term bounds for alternator control (#6988). Knock fuel trim (#7017) | None |

### August 2024 "Day 898"

| Change | Act |
|---|---|
| Breaking: "60/2 VW" renamed "60-2 Wrong Polarity" (#988). Trigger "1+16" removed (#6418) | Re-select the trigger if your tune used them |
| Breaking: exhaust VVTs have their own edge select (`invertExhaustCamVVTSignal`) | Re-check exhaust cam edge |
| Breaking: open-loop boost vertical axis must be configured (`boostOpenLoopYAxis`, #4778) | Set it, then re-check boost |
| Breaking: cranking cycle multiplier is a map with a coolant axis (#6584, `crankingCycleBaseFuel`) | Re-enter cranking fuel |
| Breaking: alternator target is now `alternatorVoltageTargetTable`, not a single value (#6523) | Fill the table |
| Breaking: console writes `current_configuration.binary_image` in a new format (#6863) | Old backups may not open |
| Breaking: critical error for an unneeded second channel (#6419) | Fix the trigger channel setup |
| New: percent-adder TPS accel mode, launch ignition cut before the hard cut, `set_sensor_mock` takes names | None |
| Fixes: knock logic did not start until a TS change (#6462). VE table Y-axis unit (#6479). Ignition scheduling errors after 40+ hours of uptime (#6451). DFCO without a MAP sensor (#6771) | Update if affected |

### April 2024 "Day 785" and March 2024 "Day 740"

| Change | Act |
|---|---|
| Breaking (April): wrong trigger names for missing-tooth wheels fixed (#6258) | Check the trigger type still matches your wheel |
| Breaking (April): `timing_offset_cylinder` direction flipped (#6095) | Re-check cylinder offsets on odd-fire engines |
| Breaking (April): clutch and flex inverted options renamed (#2808) | Re-check input polarity |
| Breaking (March): trigger edge options renamed from true/false to Falling/Rising | Check `invertPrimaryTriggerSignal` and cam edges after the update |
| Fixes (April): negative timing display (#5250), knock retard lookup (#6370), noisy trigger could cause overdwell (#6349), EGO renamed "O2 sensor" | None |
| March: injector duty above 100 percent allowed with configurable limits (#4798). Staged injection (#5247). Narrow-to-wideband approximation removed. Boosted VE can be logged above 127 | Re-check injector duty limits and staging |

### December 2023 "Day 677" and October 2023 "Day 591"

| Change | Act |
|---|---|
| Breaking (Dec): `acIdleRpmBump` is now `acIdleRpmTarget`, an absolute target, not an added bump (#5628) | Enter the absolute RPM |
| Breaking (Dec): after-cranking enrichment is a table (#5632, `postCrankingFactor`) | Re-enter the old value as a table |
| Dec: log channel "Fuel: Injection timing SOI" shows correct values | Older logs mislead on SOI |
| Breaking (Oct): VVT single-tooth cam modes merged to "single tooth"; "Single Tooth" renamed "Half Moon" (#5488) | May need new trigger and VVT offsets |

Older entries in `CHANGELOG.md` (before October 2023) are not summarised here. For a build from before December 2023, read them directly.

## 7. Updating firmware and what survives

The rusEFI tuner's "Update ECU firmware" does this [wiki: HOWTO-Update-Firmware] [repo: java_console/mcp_ecu/README.md]:
1. Back up the tune and `.ini`.
2. Flash by OpenBLT (or DFU where needed).
3. Read the new configuration, copy compatible settings into the new layout, write and burn.
4. Report fields that could not be migrated. They stay at the new firmware defaults.

"Try to keep my current tune" tries; it does not promise. Without the migration step, the firmware itself decides at boot [fw: controllers/flash_main.cpp:188]:

| Stored data state | Result |
|---|---|
| CRC and layout version and size match | tune used as is. `applyDefaultsOrFixAfterBurn` seeds some new fields that are 0 [repo: docs/calibration-compatibility.md] |
| Layout version or size differs | reset to defaults, keeping only the engine type [fw: controllers/flash_main.cpp:245] |
| CRC fails on both copies, or blank | full defaults (a "flash CRC failed" warning on a CRC fail) |

The layout version is `FLASH_DATA_VERSION` (261214 in this tree). Two copies are stored and the second is used if the first fails.

After every update, the human re-checks:
1. The signature matches the `.ini` in use. Reload the project in TS if not.
2. Read the update report and every migration warning. Re-enter listed fields.
3. Compare the new tune against the saved backup field by field, with the diff tools of this skill. Pay most attention to: trigger type and edges, injector flow and lag, injector compensation modes, idle targets, boost axes, cranking and after-start fuel, alternator, VVT edges and offsets, CAN settings, Lua scripts, pin assignments.
4. Fields added since the old version: check that they are off or neutral.
5. Every row of section 6 that is newer than the old build.
6. Bench tests before the engine runs: sensor readings, injector and coil outputs, pedal and throttle calibration, fan and relay tests.
7. Logging settings: `isSdCardEnabled`, `sdLoggerMode`, `sdCardLogFrequency`, main relay delay. Log a first drive and compare it with a log from the old firmware.
8. Lua scripts: tick rate and CAN indexing changed in 2025. Retest.
9. Keep the old tune, the old log and the old firmware file. Do not delete them for a week after a clean run.

Do not update at the track, on poor power or over a weak USB cable, and never flash while the engine runs. Recovery and DFU can erase the tune [wiki: HOWTO-Update-Firmware]. The agent flashes or writes only when the user asks for it. See [tuning-workflow.md](tuning-workflow.md).

# rusEFI: logging

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Ways to log
- 2. SD card: when logging starts, rotates and stops
- 3. Conditional logging (start/stop rules)
- 4. File names, index file, time
- 5. Rate, size, limits
- 6. What is lost at power-off, and the main relay
- 7. Status channels and console commands
- 8. Trigger, composite and sniffer logs
- 9. CAN logging
- 10. MCP servers shipped with rusEFI
- 11. Recommended logging setup per job
- 12. Handing a case to the agent
- 13. Troubleshooting

Nothing here was tested on hardware. Facts were read from the firmware source at the pinned commit.

Channel meanings are in [log-channels.md](log-channels.md). Reading a log is in [log-diagnosis.md](log-diagnosis.md). CAN settings are in [can.md](can.md). Version differences are in [firmware-versions.md](firmware-versions.md).

## 1. Ways to log

| Way | Where the file lands | Rate | Fields | Needs |
|---|---|---|---|---|
| rusEFI tuner (Java console) "Logging > Start / Start As..." | PC, `.mlg` v2 | the connection poll rate, no separate rate setting | profile: Full, Trigger, Idle or custom | PC plugged in, matching `.ini` [repo: java_console/mcp_ecu/README.md] [wiki: Logging-Guide] |
| TunerStudio "Data Logging > Start Logging" | PC, TS `.mlg` | `defaultRuntimeRecordPerSec = 100` in the `.ini`; user can raise to "Max reads per second" | the `.ini` `[Datalog]` list, user-selectable in TS | PC plugged in [fw: tunerstudio/generated/rusefi_uaefi.ini:57] [wiki: HOWTO-upload-log] |
| ECU SD card, "Full MLG" | card, `.mlg` v2 | `sdCardLogFrequency`, 1..250 Hz | fixed at build time, not selectable | card in the slot, `isSdCardEnabled`, ECU owns the card |
| ECU SD card, "Trigger bin" / "Trigger CSV" | card, `.teethbin` / `.teeth` | one record per trigger event | fixed | same, plus RPM below `engineSnifferRpmThreshold` |
| ECU SD card, "DTC Freeze Frame" | card, one-frame MLG plus short CSV per DTC | event driven | fixed | needs the DTC manager module in the build [fw: hw_layer/mmc_card.cpp:1007] |
| MCP server `:mcp_ecu` host logging | PC, `.mlg` | poll rate of the connection | all recordable `.ini` channels | see section 10 |
| CAN bus capture | PC, via SLCAN or PCAN | every frame | raw frames | see section 9 |
| Android app | remote tuning only. No log feature found in the repo or wiki | n/a | n/a | [wiki: rusEFI-Android] |

Which to choose: the SD card is the only way that needs no laptop. A PC log has the choice of rate and sees the whole `.ini` list. The SD log has a stable field list for a given firmware build, so two SD logs from the same build compare cleanly.

Wiki conflict: the wiki says the SD default is 20 Hz and 20 MB/hour. The code default is `sdCardLogFrequency = 50` [fw: controllers/algo/engine_configuration.cpp:402]. The size figure is also stale, see section 5.

## 2. SD card: when logging starts, rotates and stops

One thread owns the card ("SD Card Logger"). It runs only if `isSdCardEnabled` is on at boot and the SPI device and CS pin are set (SPI boards). Changing `isSdCardEnabled` needs a power cycle [fw: tunerstudio/generated/rusefi_uaefi.ini:4745] [fw: hw_layer/mmc_card.cpp:1509].

Boot sequence [fw: hw_layer/mmc_card.cpp:1334]:
1. Wait for the board to power the card.
2. Read the "unsafe power-off" counter from backup RAM [fw: hw_layer/mmc_card.cpp:264].
3. Initialise the card. If it fails, the thread gives up until the next reboot ("SD logger has died!"). Status `SD_STATUS_NOT_INSERTED`. Reinserting a card needs a reboot.
4. Skip init if a critical error is already set, except the watchdog-reset error [fw: hw_layer/mmc_card.cpp:711].
5. Mount once, handle `past-codes.csv` and crash report files, unmount.
6. Enter the mode loop.

Mode selection runs every loop pass [fw: hw_layer/mmc_card.cpp:1105]. Order of priority:

| Priority | Condition | Mode |
|---|---|---|
| 1 | The human pressed a button in the TS SD dialog ("Mount to PC", "Mount to ECU", "Unmount", "Format") or used console `sdmode` | that mode, kept until power-off. `sdmode auto` clears it |
| 2 | No USB and no ignition voltage | UNMOUNT (power-off is assumed to be coming) |
| 3 | `alwaysWriteSdCard` ("Always start in Logging mode") is on | ECU (logs even with USB connected) |
| 4 | USB connected | PC (card shown to the computer as mass storage, no logging) |
| 5 | otherwise | ECU (logging) |

What "USB connected" means: the USB device went to the configured state. The flag is cleared on reset, unconfigure or suspend [fw: hw_layer/ports/stm32/serial_over_usb/usbcfg.cpp:714].

Wiki conflict: the wiki says "powered by the car first, USB plugged in later: logging mode". The code re-evaluates every pass and has no memory of which came first. With `alwaysWriteSdCard` off, plugging in USB moves the card to PC mode and closes the file. The TS dialog text says USB "not connected for 15 seconds"; no 15 s timer was found in `mmc_card.cpp`. Treat both as unreliable and read `sdCardMode`.

Ignition voltage test [fw: controllers/ignition_controller.cpp:12]: if `ignitionKeyDigitalPin` is set, its level decides. Otherwise the `IgnKeyVoltage` sensor if present. Otherwise battery voltage above 6 V. So with no key-sense wiring and a permanent 12 V feed, the "no ignition" branch never fires and the card is never unmounted by this rule.

Every mode change goes through IDLE: stop the logger, close the file, unmount, then mount the new mode. Switching PC to ECU can drop the USB console connection because the console and mass storage share one USB device. Eject the drive on the PC first [repo: docs/AI/sd_card_logging.md].

In ECU mode, on each pass [fw: hw_layer/mmc_card.cpp:1197]:
1. Service `past-codes.csv`.
2. Start or switch the logger if `sdLoggerMode` changed (it is read each pass, no reboot needed).
3. If the console `sdsuppresslogging` was used (until reboot) or the logger failed, do nothing. `sdLoggingState` reads 1 (suppressed) or 2 (failed).
4. Ask the conditional-logging module whether to write (section 3).
5. Write one line at the paced rate.

A file is created on the first line after logging is allowed. No file exists while the module waits for its trigger. A new file is created at: boot into ECU mode, each trigger start, after a PC to ECU switch, and each 32 MiB rollover.

Rollover: before a write that would cross 32 MiB, the file is closed and a new one opened. The header is written again and the rolling counter restarts [fw: hw_layer/mmc_card.cpp:940]. Trigger tooth files have no such cap [repo: docs/AI/sd_card_logging.md].

Stop: any switch away from ECU mode, trigger end, a write error (the file is closed and the logger stays dead until reboot), or `sdLoggerMode` changed to Off.

`sdLoggerMode` has no default set in the firmware code (none found by grep in `controllers/` or `config/`), so a fresh or reset tune may have it at 0 = "Off" and write nothing. Check this first when "SD card present but no file". [assumed] Confirm in the tune; board presets may set it.

## 3. Conditional logging (start/stop rules)

Dialog "SD Conditional Logging". Evaluated in the slow callback [fw: controllers/modules/sd_log_trigger/sd_log_trigger.cpp:23]. Added in the unreleased section after August 2026 [changelog: Unreleased]; older firmware always logs.

| Setting | Meaning | Default |
|---|---|---|
| `sdCardConditionalLogging` | off = always log (state 3) | off [fw: controllers/algo/engine_configuration.cpp:253] |
| `sdLogStartRpm` | start at or above this RPM | 800 |
| `sdLogStopRpm` | stop below this RPM. If not below start, it is set equal to start (no hysteresis) | 700 |
| `sdLogStopDelay` | seconds the RPM must stay below stop before logging ends | 30 s |
| `sdLogMinTps`, `sdLogMinMap`, `sdLogMinVss` | extra conditions that gate the START only. 0 = ignore | 0 |
| `sdLogTriggerPin`, `sdLogTriggerPinMode` | toggle button. If a pin is set it replaces all RPM rules. Rising edge flips on/off. 100 ms debounce | none |

The extra conditions are not checked once logging is running. TPS uses `Tps1`, MAP is the MAP sensor (kPa), speed is vehicle speed (kph).

Readout `sdLoggingState` ("SD: Logging state"): 0 not in ECU mode, 1 suppressed, 2 failed, 3 unconditional, 4 active, 5 stop delay, 6 waiting for RPM, 7 waiting for TPS/MAP/VSS, 8 button off [fw: controllers/algo/engine_types.h:430].

Choosing start and stop RPM for track sessions. The rule is evaluated every slow-callback pass on "RPM"; start latches at `rpm >= sdLogStartRpm`, and stop needs RPM below `sdLogStopRpm` for `sdLogStopDelay` seconds without interruption (any reading at or above stop restarts the delay) [fw: controllers/modules/sd_log_trigger/sd_log_trigger.cpp:65].
- The defaults 800/700 sit at a typical idle. An engine that idles at 750 after a cold start or with a low `cltIdleRpm` target never starts a log until revved, and an idle dipping under 700 for 30 s in the pits ends the file. Put start below the lowest idle you expect and above cranking speed, about 60 to 70 % of the idle target (for an 850 rpm idle: start 500, stop 300). [assumed] Check the cranking RPM in a log first: if start is below cranking speed, every failed crank makes a file.
- `sdLogStopDelay` (0..255 s): use 60 to 120 s for track days, so a stall or a pit restart stays in one file and a slow pit lane at idle is kept. Use 5 to 10 s only for short dyno or road pulls. [assumed]
- Stop at 0 means RPM is never below it: the file runs until the card leaves ECU mode or power goes, which risks an unclosed file (section 6). Start at 0 makes the rule always true, the same as unconditional logging but with state 4.
- Do not use `sdLogMinVss` for track logging unless vehicle speed is valid at the pit exit; it only gates the start.

Each session is its own file. For a WOT pull: set start RPM near the pull start, stop delay 5 to 10 s, and `sdLogMinTps` 90. [assumed] Check on the bench with `sdLoggingState`.

## 4. File names, index file, time

Name [fw: hw_layer/mmc_card.cpp:424]:
- RTC valid: `re_YYMMDD_HHMMSS.mlg`, for example `re_261217_093045.mlg`. Extensions: `.mlg`, `.teeth`, `.teethbin`.
- RTC not valid: `re_<n>.mlg`. `n` comes from `index.txt` on the card, starts at 10, and goes up by one per file. Delete or reformat the card and the numbers restart, so names can repeat across cards.
- RTC valid means year 2016 to 2030 [fw: hw_layer/rtc_helper.cpp:127]. The check is on the year only. A wrong but in-range date gives wrong names without warning.
- `index.txt` is updated for every new file even when the name uses the date [fw: hw_layer/mmc_card_util.cpp:18]. The repo doc says `rusefi.ind`; the code says `index.txt`.
- An existing file with the same name is overwritten (`FA_CREATE_ALWAYS`).

Where time comes from. Only the RTC counts for names. It is set by:
1. The rusEFI tuner (Java console) when it connects: it sends console command `set date <ISO local time>` with the PC clock, unless remote relay is in use [fw: controllers/settings.cpp:710] [repo: java_console/ui/src/main/java/com/rusefi/ui/console/MainFrame.java:1418]. The RTC is treated as UTC by the epoch conversion, but the value sent is the PC local time. So the date in names is PC local time.
2. The console command `set date YYYY-MM-DDTHH:MM:SS` typed by hand (same function).
3. GPS: the code exists (`EFI_UART_GPS`), but the F4 default is FALSE [fw: config/stm32f4ems/efifeatures.h:507] and the code calls RTC functions with signatures that do not match `rtc_helper.h` [fw: hw_layer/sensors/gps_uart.cpp:63]. Treat GPS time as not available. [assumed] Confirm in the board's `efifeatures.h`.
4. CAN: no code found that sets the RTC from a CAN frame. The ECU only sends its RTC time out in a dash message [fw: controllers/can/can_dash.cpp:434].
5. TunerStudio does not set the RTC (no TS command found).

The RTC keeps time only while a backup supply (battery or capacitor) is present. [assumed] Boards without one start from the default date, so names fall back to `re_<n>`. Confirm: read `rtcUnixEpochTime` ("Epoch Time" gauge) after power-up without a PC; a small number means unset.

Inside the file: the header timestamp is always zero [repo: docs/AI/sd_card_logging.md]. Use the `Time` channel (seconds since the ECU booted, 1 ms steps), not the header, for timing. The 16-bit per-row stamp wraps every 655.36 ms, so long stalls hide in it.

File-system time stamps come from FatFS `get_fattime`. No implementation was found in the firmware tree. Do not trust the file date shown by the PC. [assumed]

## 5. Rate, size, limits

- Rate: `sdCardLogFrequency` ("MLG logger rate"), clamped 1..250 Hz, default 50. The logger sleeps until the next window; it does not catch up if a write is slow [fw: hw_layer/mmc_card.cpp:1445].
- Sync: `f_sync` runs every 10 lines (every 0.2 s at 50 Hz), plus the 512-byte write buffer [fw: hw_layer/mmc_card.cpp:59]. Data after the last sync can be lost on power cut.
- Row size: one row holds every field in `log_fields_generated.h` (about 1030 entries in the generated list). The output-channel block is 2252 bytes (`ochBlockSize`) [fw: tunerstudio/generated/rusefi_uaefi.ini:3356]. [assumed] A row is therefore up to about 2 KB. At 50 Hz that is up to about 100 KB/s, 360 MB/h, and a 32 MiB file rolls about every 5 minutes. The wiki figure of 20 MB/h does not match. Confirm: file size divided by duration on the first real log.
- Time is not sampled at a hard real-time rate. Gaps appear when the SD write blocks (slow card, FatFS busy). Check the `Time` column deltas.
- Fields: fixed at build time from the generated list, one per output channel, with the `.ini` scale applied in the descriptor. The user cannot choose them. Some groups exist only if `FULL_SD_LOGS` is true: default TRUE on F7 [fw: config/stm32f7ems/efifeatures.h:47], FALSE in the F4 default [fw: config/stm32f4ems/efifeatures.h:482], so F4 boards log fewer fields. Board files may override. Labels follow the same human names as the `.ini` `[Datalog]` list, for example "SD: Present". If a channel you need is absent, the build lacks it: compare with the `.ini` and see [log-channels.md](log-channels.md).
- Enum fields are stored as numbers. The log does not carry the names. Use the `.ini` that matches the build [repo: docs/AI/sd_card_logging.md].
- Embedded tune: SD logs do NOT embed a tune and carry no signature. Host logs from the Java console and `:mcp_ecu` do (section 10). Always ask for the tune and the firmware signature separately for an SD log.

Card and file system:
- microSD over SPI on most boards, SDIO on some. A small share of cards do not support SPI mode [wiki: User-Support-SD-card].
- FatFS with exFAT enabled and long file names; sector size fixed at 512 [fw: ext/FatFS/ffconf.h:253]. Format from the TS "Format" button (sdFormat, label "rusEFI logs") or from a PC. [assumed] FAT32 for cards up to 32 GB is the safest choice from a PC; confirm on your board.
- Pre-allocation: each log is expanded to 32 MiB at creation, then truncated at close [fw: hw_layer/mmc_card.cpp:490]. This keeps FAT updates out of the write path and protects the file system on power cut. It fails (non-fatal) when no contiguous 32 MiB run exists, for example on a fragmented or nearly full card; logging continues without that protection. Keep several hundred MB free and format after many files.
- A log not closed cleanly can stay 32 MiB with a zero tail. An all-zero row passes the additive checksum, so a viewer may show a flat zero stretch at the end. Cut the log where the `Time` channel stops.
- Unsafe power-offs are counted in backup RAM and printed by `sdinfo` as "total unsafe power offs" [fw: hw_layer/mmc_card.cpp:264]. A rising count means the unmount branch never ran.
- LTFT data can also live on the card (SD storage backend) and needs ECU mode [changelog: October 2025]. Mounting the card to the PC pauses it.

## 6. What is lost at power-off, and the main relay

When key voltage drops (no USB): the SD thread goes to UNMOUNT on its next pass, closes the file (truncate to real size, close) and unmounts. That needs the ECU to stay powered long enough. A pass is at most about 100 ms plus the close time. [assumed] Measure on the bench: pull key power and look for "SD card unmounted" in the console.

The main relay keeps the ECU alive after the key drops. `mainRelayDisableTime` ("Main Relay Disable Time", 1..60 s, default 1) holds the relay while ignition voltage was present within that many seconds [fw: controllers/actuators/main_relay.cpp:30]. Set it to a few seconds for logging. It only helps if the ECU sees the key drop: that needs `ignitionKeyDigitalPin` or an `IgnKeyVoltage` input, because the fallback test is battery voltage. [assumed] Through a relay-held supply that voltage stays high, so the ECU would never see the key drop; confirm by watching `sdCardMode` after key-off. Needs a board with main relay control.

Without a clean unmount: data since the last `f_sync` and the buffer are lost, at most a fraction of a second at the default settings. The pre-allocation keeps the file system valid. After a crash, the file keeps its 32 MiB size.

Settings storage and logging are independent: burn the tune in TS, not by power cycling.

## 7. Status channels and console commands

| Channel / label | Meaning |
|---|---|
| `sd_present` "SD: Present" | card initialised at boot |
| `sdCardMode` "SD: Mount mode" | 0 idle, 1 ECU, 2 PC, 3 unmounted, 4 format |
| `sd_logging_internal` "SD: Logging" | a file is open and being written |
| `sdLoggingState` "SD: Logging state" | section 3 |
| `sd_error` | last FatFS result code (FRESULT, 0 = OK). Meanings in `getFatFsErrorDescription` [fw: hw_layer/mmc_card.cpp:334] |
| `sd_formating` | format in progress |
| `sd_active_wr`, `sd_active_rd` | block device busy now |
| `hasFaultReportFile` | `*_fail_*.txt` crash reports exist on the card |

Console (Messages tab): `sdinfo` (status, SPI clocks, current file name and size, field count, users), `sdmode pc|ecu|off|unmount|auto|format`, `sdsuppresslogging`, `sd_test_write1mb` (throughput), `del <file>`, `delreports`. The agent runs commands that change state only when the user asks for it.

Other files on the card: `index.txt`, `past-codes.csv` (up to 8 unique DTC numbers with first-seen Unix time, empty time if the RTC is invalid), `*_fail_*.txt`, `test1mb.bin`.

USB mass storage has two drives: "INI Drive" with the matching `.ini` (compressed since February 2026) and the SD card [fw: hw_layer/mass_storage/mass_storage_init.cpp:123] [changelog: February 2026]. This is the safest way to get an `.ini` that matches the firmware on the ECU.

## 8. Trigger, composite and sniffer logs

| Log | How | Limits |
|---|---|---|
| SD "Trigger CSV" / "Trigger bin" | `sdLoggerMode`; one file created when tooth data arrives; closes after 3 s without data and the next burst starts a new file | records only while RPM is below `engineSnifferRpmThreshold` (default 2500) [fw: controllers/algo/engine.cpp:232] |
| TS / console composite ("tooth") logger | host polls the ECU buffers; the console writes `.vcd`, `.logicdata` or `.csv` | the console stops polling above 700 RPM after 10 s |
| Digital sniffer | text chart, bounded snapshot | not continuous; see `chartsize`, `reset_engine_chart` |

`.teeth` CSV columns after the time: `Phase` (degrees after cylinder 1 TDC, -1 while RPM unknown), primary, cams, sync, TDC, coil/injector bits, then VBatt, CLT, MAP, TPS at event time. Older firmware lacks `Phase` [repo: docs/AI/engine_sniffer.md]. The `.teeth` extension can hold either format on firmware before the split; check the header.

`isEngineSnifferEnabled` is a runtime flag, not a tune setting. A trigger log made above the threshold is empty. Operating logs (MLG) are far too slow for trigger faults: the wiki asks for at least 100 Hz and prefers the maximum rate for cranking and sync faults [wiki: HOWTO-upload-log]. See [trigger.md](trigger.md).

Perf trace (`TS_PERF_TRACE_BEGIN`) is a developer timing tool. It exists on F4, F7 and H7 builds. On a build without it, the firmware raises a critical error when it receives the command [fw: console/binary/tunerstudio.cpp:1280]. Do not ask a human to run it for tuning.

## 9. CAN logging

- The ECU can send its own channels on CAN: `enableVerboseCanTx` (custom rusEFI broadcast) with `verboseCanBaseAddress`, plus dash protocols. Details in [can.md](can.md).
- An external logger can record the broadcast. Its time stamps and file names are its own.
- CAN sniffer: `canSniffer1_read` / `canSniffer2_read` per bus enable received traffic in the sniffer. With defaults only the ECU's own frames may show. `canSnifferIncludeBus` adds bus identity (CAN1 none, CAN2 `&`, CAN3 `$` prefixes); turn it off for standard SLCAN tools. Reconnect after changing it [fw: integration/rusefi_config.txt:1870].
- Tuning over CAN uses fixed IDs 0x710 (to ECU) and 0x720 (from ECU) at 500 kbit/s [repo: docs/tuning-via-canbus.md].
- `verboseCan` prints frames in the console (heavy; for debug only).

## 10. MCP servers shipped with rusEFI

Source: [repo: README-mcp.md], [repo: java_console/mcp_ecu/README.md], [repo: java_console/mcp_can/README.md]. Both servers (`:mcp_ecu` and `:mcp_can`) run over stdio and need Java. One tool process per ECU connection; do not run beside the console on the same port. `Tools > Switch to MCP mode` in the console releases the port and shows a client config.

An `.ini` that matches the ECU signature hash is needed first. Search order: console cache `~/.rusEFI/ini_database/<hash>.ini`; download from rusefi.com; local `rusefi*.ini` in the current or parent directory; the JVM property `extra_local_ini_file_name`. Custom boards 404 online [repo: README-mcp.md].

`:mcp_ecu` tools. The skill rule: the agent uses write tools only when the user asks for it, and shows the diff first ([SKILL.md](../SKILL.md), section 2).

| Class | Tools |
|---|---|
| Read only | `ecu_info`, `read_output_channel`, `read_messages`, `wait_for_message`, `get_lua`, `capture_engine_sniffer`, `data_logging_status`, `read_tune` (saves ECU tune to a host file, no ECU write), offline: `convert_log_to_csv`, `extract_tune_from_log` |
| Host-side write only | `start_data_logging`, `stop_data_logging` (new `.mlg` on the PC, plus `.msq` beside it), `import_ini_to_cache`, `download_bundle` |
| WRITES to the ECU or changes its state: only when the user asks | `set_lua`, `lua_reset`, `write_tune`, `update_firmware`, `reboot`, `reboot_to_blt`, `send_command` / `command` (any text command, including `set` and `burn`), `mount_to_ecu`, `mount_to_pc` |

Treat `send_command` as a write even for "harmless" commands, because the tool cannot tell.

Host logging from MCP or the console:
- Fields: every recordable numeric and enum `.ini` channel, in `[Datalog]` order and label. Expression channels are not included.
- One row per completed poll. The rate is the poll rate, not an SD rate.
- `saveTune` (default on): the tune at the start is read, saved as `YYYY-MM-DD.msq` (or `_1`, `_2` if the tune changed) and embedded in the log as `LogStart_MAIN_TUNE`. Edits made during the log are not recorded. Tuner Console behaves the same ("Save tune" default on).
- Recover the embedded tune with `extract_tune_from_log`. It needs no ECU and no `.ini`.
- Console logging profiles: Full, Trigger, Idle, custom. A reduced profile always keeps `RPMValue` [repo: java_console/ecu_shared/src/main/java/com/rusefi/sensor_logs/LoggingProfile.java:30]. Check the profile before you trust that a log has your channel.
- Reconnecting stops the old recording.

`:mcp_can`: read-only CAN capture via SLCAN (the ECU's second USB serial port) or PCAN. Tools `connect`, `read_packets`, `wait_for_packet`, `status`. No transmit tool exists. Host timestamps are PC time, not ECU time.

## 11. Recommended logging setup per job

| Job | Where | Rate | Notes |
|---|---|---|---|
| First start, cranking | PC, TS or console, plus trigger tooth capture | max rate; tooth log below the sniffer RPM limit | RPM, sync state, trigger error counters, VBatt. Tune embedded. See [trigger.md](trigger.md) |
| Idle tuning | PC or SD | 20 to 50 Hz | idle target, IAC/ETB position, CLT, lambda, spark. Console "Idle" profile. See [idle.md](idle.md) |
| VE and fuel tuning | PC or SD | 50 Hz | lambda and target, MAP, TPS, RPM, CLT, trims. Steady-state points and slow sweeps; one log per tune version. See [tuning-workflow.md](tuning-workflow.md) |
| WOT pull | SD with conditional logging, or PC at 50 to 100 Hz | 50 Hz or higher | 3rd gear or dyno, steady ramp; include timing, knock, boost, injector duty |
| Intermittent fault | SD, unconditional, all fields, long drive; note the clock time of the event | 20 to 50 Hz | Make sure `mainRelayDisableTime` and key sense give a clean close. Also keep `past-codes.csv` and any `*_fail_*.txt` |
| Long race stint | SD, unconditional or conditional with low start RPM | 10 to 20 Hz | Expect roll-over files (size from section 5). Check free space. Do not update firmware within a week of an event [wiki: Release-Snapshot-Latest-firmware] |

[assumed] Rates are rules of thumb. They are limited by section 5 and the card speed; check the `Time` deltas.

## 12. Handing a case to the agent

Ask the human for, in one folder, never edited:
1. The log (`.mlg`, `.msl`, `.teeth`, `.teethbin`) as written.
2. The tune `.msq` saved at the same time as the log (the file the log was recorded with, not a later one).
3. The `.ini` that matches the firmware, or the firmware signature (section 1 of [firmware-versions.md](firmware-versions.md)).
4. Facts the files do not show: engine, fuel, sensors, what was done during the log and the clock time of the event.

For host logs, extract the embedded tune with `extract_tune_from_log` and compare its signature with the `.ini`. For SD logs, there is no embedded tune: a tune read after the event may differ from the one that ran.

## 13. Troubleshooting

| Symptom | Check, in order |
|---|---|
| No file | `isSdCardEnabled` on and power cycled. `sd_present`. `sdLoggerMode` not Off. `sdCardMode` = 1. `alwaysWriteSdCard` if USB is plugged in. `sdLoggingState` (1 suppressed, 2 failed, 6/7 waiting). Console `sdinfo`. Card not seen after boot needs a reboot |
| File exists, 0 bytes or very small | Power cut before the first sync or before unmount. Key never dropped, so no unmount. Check `sdinfo` unsafe power-off count |
| File is exactly 32 MiB with zeros at the end | Not closed cleanly; cut the tail by the `Time` channel |
| Empty file after a trigger log | RPM above `engineSnifferRpmThreshold`, or no tooth data |
| Corrupted card, "FR_NO_FILESYSTEM" in `sd_error` | Reformat (human action, TS "Format" or a PC), use a smaller or better card, avoid fragmentation |
| Wrong or odd name `re_10.mlg` | RTC not valid. Connect the console once to set the date, or check the backup supply |
| Wrong date in the name | PC clock was wrong at connect, or an old RTC value in 2016..2030 |
| Gaps in the log | Slow card, other SD users (settings or LTFT writes, `past-codes.csv`), rate above what the card sustains. Look at `sd_active_wr` and `Time` deltas. Lower `sdCardLogFrequency` |
| Log stops mid-drive | Write error (`sd_error`, state 2), a mode switch (USB plugged in), conditional logging stop delay, or a firmware reset (check `Time` restarting) |
| Cannot read the card on the PC | Mode is not PC. Plug in USB with ignition off, or use "Mount to PC". Windows 10 or newer [wiki: User-Support-SD-card] |
| USB console drops when mounting | Normal: shared USB device. Eject the drive first, reconnect after |
| MCP says "Failed to locate .ini" | Section 10 resolution order; copy the board `.ini` into the cache as `<hash>.ini` |
| Channels you expect are missing | The `.ini` and firmware differ, a reduced console profile, or the SD build lacks the group. Compare the log header with the `.ini` |
| "Error report on SD" indicator | Crash reports on the card. Keep and share the `*_fail_*.txt` files before deleting |

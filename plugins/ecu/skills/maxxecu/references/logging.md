# MaxxECU: logging

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Ways to get data out
- 2. PC live logger
- 3. Internal ECU logging
- 4. Download
- 5. File formats and export
- 6. Log viewer functions
- 7. MDash logging
- 8. Trigger logger and oscilloscope
- 9. Channel sets by job
- 10. Flaws to look for

How to record data from this ECU and get it into a form `scripts/maxxecu_log.py` can read. What
each channel means is in [log-channels.md](log-channels.md); from symptom to cause in
[log-diagnosis.md](log-diagnosis.md); trigger set-up in [trigger.md](trigger.md).

## 1. Ways to get data out

| Tool | Where | Rate | Use it for |
| --- | --- | --- | --- |
| PC live logger | MTune, with the laptop connected | about 25 Hz, all channels always | dyno, tuning sessions [help: mtune-live_logger, settings-ignition-knock_control] |
| Internal ECU logging | Configuration, ECU Logging settings | set by you, up to 1000 Hz | road and track runs, no laptop [help: settings-configuration-ecu_logging_settings] |
| MDash live log | Android MDash 1.60.8 and newer | not stated | quick look on a tablet, exports a file for MTune [help: mdash-live_log] |
| Trigger logger | Diagnostics, Trigger logger | per edge | wheel pattern, missed teeth [help: settings-diagnostics-trigger_logger] |
| Trigger oscilloscope | Diagnostics, Trigger oscilloscope | time window | voltage, polarity, arming [help: settings-diagnostics-trigger_oscilloscope] |

Rule of thumb: events shorter than one log step (a single misfire, one dropped tooth, a spark
blown out) are invisible at 10 or 25 Hz. Use 1000 Hz internal logging with few channels, or the
trigger logger.

## 2. PC live logger

- It records every available channel whether shown or not, so channels can be added to the view
  after a pull [help: mtune-live_logger].
- Auto start: while paused it starts above 80% TPS. To re-arm it, TPS must go below 20% and RPM below
  2000 [help: mtune-live_logger]. Key P starts and pauses it from anywhere (1.122); the live-logger page says SPACE, but SPACE in a
  table jumps to the current cell [help: software_releases-1_122, mtune-keyboard_shortcuts, mtune-live_logger].
  With an e-throttle, check which of TPS [19] or throttle position [204] the 80% refers to: the sample
  log holds 0 in [19] on an e-throttle engine [log].
- Save: the record button writes a file until you press stop. "Save last log data" writes the last
  10 minutes of the live buffer [help: mtune-live_logger]; the buffer length is settable since 1.122 [help: software_releases-1_122]. Since 1.158 live-log saving is up to 10 times faster
  [help: software_releases-1_158]. Since 1.140 the live logger can be cleared, and CTRL+SPACE sets a marker
  [help: software_releases-1_140]. Y sets time reference zero, CTRL+Y clears it, C clears the selection (1.157)
  [help: software_releases-1_157].
- Log setup (1.157): channel presets for the live logger; 1.160 makes tabs at the bottom from saved log
  configurations [help: software_releases-1_157, software_releases-1_160]. Presets are for the view, not
  for what is recorded.
- A paused logger shows a red cursor in the open table at the logged operating point, so you can find
  the cell to edit [help: mtune-live_logger].
- The live logger records no tune. Open the matching tune in MTune before viewing, because units and
  scaling come from it [help: mtune-live_logger]. Use the zip format (section 5) to keep the pair.

## 3. Internal ECU logging

Menu: Configuration, ECU Logging settings [help: settings-configuration-ecu_logging_settings].

### 3.1 Settings

| MTune label | Tune name | Notes |
| --- | --- | --- |
| Enable logging | `Logging Enable` | 1 in 148 base maps, 0 in 18 [maps: Logging Enable] |
| Logging start | `Logging Source` | stored 0 in 134 maps, 1 in 21, 4 in 11; the list is Always on, By switch input, By launch ctrl switch, By launch ctrl activation, At set RPM and MAP, so 0 to 4 in that order is inferred [maps: Logging Source] |
| Logging frequency | `Logging Frequency` | defined 1 to 100; 10 in 127 maps, 25 in 18, also 20, 50, 75, 100; GEN2 default tune 25 [mtune: ecuSettingsDefinitions.xml, default2.MaxxECU-save] [maps: Logging Frequency] |
| Number of channels | `Logging CH Count` | 1 to 118; 41 in the GEN2 default tune [mtune: default2.MaxxECU-save] |
| logged values | `Logging Everything Enable` | selected values (up to 170) or all values, since 1.139; GEN2 TRACK and RACE. 1 in both default tunes and 97 maps, 0 in 68; 1 = all values is inferred from the list order [help: settings-configuration-ecu_logging_settings] [mtune: ecuSettingsDefinitions.xml, default2.MaxxECU-save] [maps: Logging Everything Enable] |
| Log channel n | `Logging CH1` to `CH44`, `LoggingV2 CH1` to `CH170` | channel IDs; V2 since 1.64, 170 slots since 1.139. The definition caps V2 at 1023, yet base maps store IDs up to 1368, so the cap is stale [mtune: ecuSettingsDefinitions.xml] [maps: LoggingV2 CH137] [help: software_releases-1_139] |
| Logging speed per channel | `LoggingV2 RateLimit CH1` to `CH170` | Full, Limit to 10Hz, Limit to 100Hz (screenshot clip1256), since 1.139 [mtune: ecuSettingsDefinitions.xml] |
| Start above RPM, MAP | `LogStart RPM`, `LogStart MAP` | 600 to 18000 rpm, 20 to 2000 kPa; 600 and 20 in nearly all maps, so "At set RPM and MAP" starts at 600 rpm [mtune: ecuSettingsDefinitions.xml] [maps: LogStart RPM, LogStart MAP] |
| logging off delay | `LogStart Time` | seconds kept logging after both fall below the set points; 30 to 3000, 30 in 162 maps [mtune: helpDef.eng.xml] [maps: LogStart Time] |

The stored frequency does not equal Hz above 100: the vendor quotes up to 1000 Hz [pdf: quickstart p3], the logging page
screenshot shows "1000 Hz" chosen in the drop-down (clip1256), while the setting is defined 1 to 100. Three base maps store
101, 102 or 103 (two Toyota 1NZ-FE maps, BMW N52), so values above 100 code the faster rates; which code is which rate is not documented
[help: settings-configuration-ecu_logging_settings] [mtune: ecuSettingsDefinitions.xml] [maps: Logging Frequency]. Do not infer the
rate from the setting: sum the timestamp channel [498] in the file ([log-channels.md](log-channels.md) section 2).

### 3.2 Start conditions

- Always on: logging while the ECU is powered; a new file at every ECU reset.
- By switch input: digital input function "Logging run" (the input must be active) [help: input_functions-logging_run].
  A second input function, "Logging, reset and start new file", closes the file and opens a new one
  [help: input_functions-logging_reset_and_start_new_file].
- By launch control switch: logs 60 s, counted from when the button is released. If the switch is used again during
  the log, time is added. By launch control activation: 60 s from when all launch criteria are met
  [help: settings-configuration-ecu_logging_settings].
- At set RPM and MAP: both conditions must hold to start, and both must drop below to begin the off delay.
- A switch can be a physical input or the internal output system, which gives timers, off delays and
  combinations (for example log only while boost is above X and the clutch is in)
  [help: settings-configuration-ecu_logging_settings, settings-advanced-internal_output_system].

### 3.3 Memory, files, channels per model

- The ECU writes in 4 kB blocks. A short log at a slow rate with few channels can produce no file: run
  it a few seconds longer, or add an off delay [help: settings-configuration-ecu_logging_settings].
- Up to 16 files are kept (8 on V1). When memory is full the oldest file is deleted before a new one is written. Always
  on with a long session on a full memory can erase the run you wanted. For a test day use a switch start
  and a "start new file" input per run [help: settings-configuration-ecu_logging_settings].
- Only changed values are stored and gaps are filled when you download, so a file with a 500 Hz wheel speed
  and a slow CLT costs little [help: settings-configuration-ecu_logging_settings]. Memory use is therefore
  hard to predict; the download dialog lists length, rate and size per log (example: 6553 s, 10 Hz, 41
  channels, 5247 kB, about 0.8 kB per second) [help: settings-configuration-ecu_logging_settings] (screenshot clip0676).
  The settings page shows an "Estimated logging time" (V1 [pdf: v1 p19]; GEN2 screenshot clip1256: 7 minutes at 1000 Hz, 41 channels).
- Memory and channels by model:
  - V1: 4 MB before REV7, 8 MB from REV7, up to 100 Hz [pdf: v1 p4].
  - Earlier units 44 channels; REV7 and newer 118 [help: settings-configuration-ecu_logging_settings].
  - GEN2 TRACK and RACE: up to 170 selected channels, or all values [help: settings-configuration-ecu_logging_settings].
  - GEN2 SPORT: 4 GB internal log capacity, 1000 Hz, "all 2000+ channels" [pdf: sport-gen2 p3]. The help says the
    all-values option exists only on TRACK and RACE. The two disagree.
  - The quick start table says 1000 Hz and "max 144 channels" for MINI to PRO [pdf: quickstart p3]. The
    sources give 44, 118, 144 and 170; the tune stores 44 slots, a `Logging CH Count` of up to 118, and 170 V2 slots.
    Count the channels in the downloaded file.
  - The memory size of the other GEN2 models is not stated in the sources.
- A per-channel speed limit ("Full", "Limit to 10Hz", "Limit to 100Hz") keeps a slow channel from using
  the full rate [help: settings-configuration-ecu_logging_settings].
- Since 1.146 the timestamp [498] is added automatically if it is not in the list. Log it anyway when
  checking an old tune [help: software_releases-1_146].
- Tune the list to the job (section 9): too many channels at a high rate with a heavy engine load can make the logger run behind
  the target rate; it is a low-priority task [help: settings-configuration-ecu_logging_settings]. Logger health
  channels: Log Overrun Cnt [469], Log Fail Counter [118], Log Status [158]; their meaning is not documented
  [mtune: ecuRealtimeDataDefinitions.xml].
- Log Start nr [157] counts log starts; a bug that mis-reset the numbering was fixed in 1.140
  [help: software_releases-1_140].

## 4. Download

- MTune: Configuration, ECU Logging settings, "Download logs...", also a shortcut on the main screen
  since 1.122 [help: settings-configuration-ecu_logging_settings]. The dialog lists Log #, CH count, Length, Rate, Size; buttons
  "Download selected", "Download all", "Remove all", and a tick "Open file when done" (screenshot clip0676).
- Since 1.162 the list is sorted by time stamp, and there is an option to name the file from the ECU creation time stamp
  [help: software_releases-1_162]. MDash 1.71 and newer sets the ECU date and time when connected, which makes the
  internal files sortable (1.154) [help: software_releases-1_154]. A 1.162.1 fix: files were sometimes given the wrong name
  [help: software_releases-1_162_1].
- The saved file offers the formats in section 5. A zip log from a download holds the tune read right after the
  download, which can differ from the tune that ran [help: mtune-file_formats].
- Fixes that affect logs from old firmware: log length capped at 65 s (fixed 1.142); pulse width over 65 ms
  logged wrong (1.144); static values zero in very long logs (1.145); output duty spikes that did not exist (1.146)
  [help: software_releases-1_142, software_releases-1_144, software_releases-1_145, software_releases-1_146].
  1.154 fixed a failure to restart logging when the ECU lost power with the download window open
  [help: software_releases-1_154].

## 5. File formats and export

| Format | What it is |
| --- | --- |
| `.MaxxECU-Log`, `.maxxlog` | the same tab-separated text; the second name only avoids mail filters [help: mtune-file_formats] |
| `.csv` | the same header and rows with commas; since 1.122 [help: mtune-file_formats, software_releases-1_122] |
| `.MaxxECU-Zip-log` | a zip with the log and the tune from the ECU when the log started (PC log) or right after download (ECU log) [help: mtune-file_formats] |
| `.MaxxECU-save` | the tune, XML [help: mtune-file_formats] |

- Text layout from the sample log: header cells `Name [ID]`, tab separated, CRLF line ends, a trailing tab on every row
  [log]. The CSV screenshot shows the same `Name [ID]` header with commas and a trailing comma
  [help: mtune-file_formats] (screenshot clip1179).
- Export CSV: open the log in the log viewer, save it and pick the CSV format in the file type list
  [help: mtune-file_formats, software_releases-1_122]. Since 1.148 an option writes localized (display)
  units instead of metric [help: software_releases-1_148]. Prefer the metric export for scripts, and note which one a CSV is.
  The exact menu entry is not described in the help.
- Units: since 1.146 the ECU logs metric data and MTune converts for display; older files may hold imperial values
  [help: software_releases-1_146, software_releases-1_147].
- Extract the tune: rename `.MaxxECU-Zip-log` to `.zip` and unpack it [help: mtune-file_formats], or run
  `maxxecu_log.py extract-tune`. 1.160 added support for the standalone `.maxxlog` that comes out of a zip log
  [help: software_releases-1_160].
- Newer compressed format, version trail [help: software_releases-1_154, software_releases-1_158, software_releases-1_160]:
  - 1.154: "new compression format with compression ratio option" in the log viewer, and a changed default compression level
    when downloading logs from the ECU. An exception when downloading in the new format was fixed in the same release.
  - 1.158: live logs save in "the new log format", up to 10 times faster; the log package format changed to stop mail
    services flagging it.
  - 1.160: standalone `.maxxlog` from zip logs supported.
  - 1.161.3: saving a PC log as `.MaxxECU-Log` wrote a wrong extension; fixed [help: software_releases-1_161_3].
  The byte layout of the new format is not documented. The script reads text and standard zip containing text; for
  anything else it stops with "binary data". Then open the file in MTune and export CSV, which any build can read.
  An unchanged sample file shows the text layout [log].
- Treat a log and its tune as a pair. A plain log carries no tune and no units [help: mtune-log_viewer]; confirm the pair with
  VE table 1 [70] logged, or `maxxecu_log.py match`.

## 6. Log viewer functions

Same viewer for live, downloaded and saved logs; the saved-log menu has more entries [help: mtune-log_viewer].

- Selection: SHIFT+click sets the start, a second SHIFT+click the end; hovering a channel then shows min, max and average
  of the range. Right click on the selection for range actions.
- Select channels, channel setup (scale and colour), channel presets, zoom, colour scheme, extra plot areas,
  always on top. Click a channel name to hide it temporarily (1.160) [help: software_releases-1_160].
- Time reference: right click at the launch point, "set time reference 0", optionally enter time slip data. Needs
  "Time after launch" [260] or "Engine runtime" [69] in the log. Compare to another log: load a second file; if both have
  a time reference they line up, CTRL+left/right moves the overlay. 1.146 improved axis and comparison accuracy
  [help: mtune-log_viewer, software_releases-1_146].
- Table link: moving the cursor puts a red marker on the active table cell, so you can find the spot to tune.
- Tabs: all logged data (labels), scatter plot (three variables, such as RPM against Total lambda error against Lambda; needs
  many points), notes and time slip, log info (1.140). Search: a condition such as RPM above 1500 marks matching spots.
- Autotune from a log file: [lambda.md](lambda.md) section 4 [help: mtune-autotune_from_logfile].
- The viewer needs the matching tune open (not for zip logs) [help: mtune-log_viewer].

## 7. MDash logging

- MDash 1.60.8 added a live log page: pause, highlight a value, and an export of the log file for MTune
  [help: mdash-live_log, mdash-software_changelog]. The sampling rate and channel set are not described; check [498] in the exported file.
- MDash 1.71 and newer writes date and time to the ECU so internal files sort correctly (MTune 1.154)
  [help: software_releases-1_154]. Phone GPS speed is a vehicle speed source option; the help says not to use it with DCT
  [help: software_releases-1_154, settings-wheel_transmission_speed-speed_gear].
- Whether MDash can log faster than the ECU sends over Bluetooth is not documented. For rate-critical work use the ECU log.

## 8. Trigger logger and oscilloscope

Full use and reading is in [trigger.md](trigger.md) sections 9 and 10. Points for logging work:

- The trigger logger plots microseconds between edges on one selected input (TRIGGER, HOME/CAM or any DIN). It logs only that input. A blank gap in
  the plot is USB bandwidth at high RPM, not a fault [help: settings-diagnostics-trigger_logger].
- The scope shows only physical TRIGGER and HOME pins. Start at 200 ms when cranking (about one turn); a sample time that is
  too long gives marks that do not sit on the waveform [help: settings-diagnostics-trigger_oscilloscope].
- Capture the failing RPM, not only idle: start on "Trigger error" in the scope. The logger history slider only works when the
  logger is stopped.
- Their data is a picture in MTune, not a file in the log format. Take screenshots with RPM noted. Channels `Datapack triggerlogger`
  [11] and `Datapack triggerosc` [12] exist [mtune: ecuRealtimeDataDefinitions.xml]; their use in a log is not documented.
- Send a trigger capture of an unsupported wheel with a photo of the wheel [help: solutions_and_faq-capture_trigger_signals].

## 9. Channel sets by job

IDs from [mtune: ecuRealtimeDataDefinitions.xml]. Always add 498 Log Timestamp, 61 RPM, 69 Engine runtime, 21 Battery
voltage, 71 Last error code and 108 Error code count. Rate: 25 Hz covers fuel work; use 100 Hz or more for knock, dwell, boost
control and launch. Drop channels that do not apply (a second bank, a second throttle).

| Job | Channels (ID) | Rate and notes |
| --- | --- | --- |
| First start | 61, 38 In Sync, 36 Trigger counter, 37 Home counter, 39 Lost sync count, 40 Last sync error, 82/83 Trig voltage max/min, 405 Trig arm voltage, 21, 16 5V ref, 18, 17, 20, 19 (or 204, 206), 63 Fuel pulse, 64, 499, 1217 Fuel pump state, 60, 104/105 dwell, 584, 585, 100, 101, 5, 81 | 100 Hz or the live logger; start the log before cranking; save the keyed-on crank |
| VE | 61, 20 (or the table's axis channel), 5, 81, 102 Lambda corr A, 670, 123 long term trim, 106 Acc enrichment, 103 TPS Rate, 1314 MAP Rate, 100, 584, 18, 17, 70 VE table 1 (proof of tune), 93 Adjusted VE, 806 Total fuelling target error, 501 deadtime, 63, 568 effective pulse, 64, 499 and 557 fuel pressure and its error, 21, 95 | 25 Hz; add 110/111, 112 and 1371 for two banks or dual VE |
| Spark and knock | 61, 20, 60, 1368 Main ignition table, 80, 479, 486, 488, 656, 475/476 and cylinder peaks (962..971), 477/478 and fast (972..981), 669, 815, 1620, 590, 585, 104, 105, 17, 18, 5, 21 | 25 Hz for peak and count; fast levels need 1000 Hz [help: settings-ignition-knock_control] |
| Boost | 20, 280 target, 496 error, 119 duty, 801 open-loop duty, 281 stage, 73 active table, 385/386/387 PID terms, 61, 19 (or 204), 90 gear, 89, 95, 5, 81, 584, 585, 214 dome pressure if used | 50 to 100 Hz; a pull plus a roll-on from low RPM |
| Launch | 61, 487 limit in force, 1110 Launch RPM, 288 stage, 260 time after launch, 553 launch correction, 100, 101, 584, 585, 590, 19 or 206, 20, 119, 280, 256 wheel slip, 254/255 undriven and driven speed, 248..251 wheel speeds, 89, 90, 662 clutch, 663 brake, 5, 81, 479, 1620, 21 | 100 Hz; log from before the stage-in until after launch ends |
| Idle | 818 target, 562 error, 564 fast error, 61, 72 duty ign, 563 duty air, 77 step position, 151/152/153 PID terms, 18, 20, 19 (or 204), 60, 590, 5, 63, 21, plus output-state channels of fan and A/C | 25 Hz; 60 s of warm idle with loads cycled |
| E-throttle | 206/207 pedal, 212/213 pedal volts, 208 target, 204/205 throttle, 489 target error, 388 motor duty, 373/374 sensor errors, 510 overload counter, 16, 21, 71 (second throttle 408, 481, 482, 490, 480) | 100 Hz; key-on pedal sweeps, then idle and blips |
| Trigger faults | 61, 819 RPM FAST, 38, 36, 37, 39, 40, 120 Cnt at sync loss, Tick at sync loss channels (121, 126, 127, 182, 277..279), 50 Home position, 41/42/751 Lasttooth, 82..85, 405, 406, 1247, 497, 209, 561, 811, 21, 16 | 1000 Hz if available, plus the trigger logger at the failing RPM |
| Transmission | 90, 252 input RPM, 253 driveshaft RPM, 259 clutch slip, 379 transmission slip, 1253 line pressure, 1331 converter pressure, 1004 oil temp, 1262 estimated torque, 1260 target torque, 289 shiftcut active, 511 time after shift, 1149 shift cut RPM drop, 268 commanded gear, 271 target gear, 61, 19 or 206, 584, 585, 590, 662, 663 | add the TCU's own: DCT 713, 714, 720, 777, 778; Dodge 8HP 902, 904, 906, 918, 920; DSG 1011, 1013 [mtune: ecuRealtimeDataDefinitions.xml] |

Notes:

- `maxxecu_log.py` finds channels by ID. The IDs in the sample log are those of the definition file [log].
- Channels that the sample log lacks and a VE or knock analysis needs: 102, 123, 670, 806 [log].
- The selected list of the default GEN2 tune (41 channels) lacks cut reasons, VE, lambda target error and knock. It matters
  on every unit without "all values" (and on TRACK or RACE set to selected values); add them before a test day
  ([log-channels.md](log-channels.md) section 2) [mtune: default2.MaxxECU-save].
- Transmission channel availability depends on the TCU type; unused ones read 0 [assumed].

## 10. Flaws to look for

- "Always on" logging with a full memory and no new-file trigger: the run before the fault is deleted first.
- A log that was too short, with a slow rate and few channels: no file (4 kB rule).
- No timestamp [498] in an old tune: time is invented.
- Logging rate 10 Hz for knock, launch or sync work.
- Channel list left from the default tune on selected-values logging: no cut reasons, no VE proof.
- Log list with more channels than the ECU stores; the list is truncated at the model limit
  [help: settings-configuration-ecu_logging_settings].
- A zip log from a download taken as proof of the tune that ran.
- A CSV from an export with display units read as metric.
- `LogStart RPM` at 600 and `LogStart MAP` at 20 treated as a launch trigger: the log starts at 600 rpm.
- Viewing a plain log with the wrong tune open: axes and units from the wrong file.

# EMU PRO: logging

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What exists and what does not
- 2. Ways to get data out
- 3. USB flash drive logging
- 4. eFlashDriveState
- 5. PC logging in the client
- 6. Per-channel log rates and bandwidth
- 7. Log presets
- 8. The .emuprolog file
- 9. Data Master and CSV
- 10. Log format versions and compatibility
- 11. Logger help and channels
- 12. Flaws to look for

Which channel means what: [log-channels.md](log-channels.md). Project file elements (`<channel id base custom>`):
[project-file.md](project-file.md). Data Master details: [shared-data-master.md](shared-data-master.md).

## 1. What exists and what does not

- No `.emuprolog` file and no exported CSV were available when this file was written. Everything about
  file contents and CSV column layout below comes from manuals and definition XML only. It is untested.
- Not documented anywhere in the sources: the internal layout of `.emuprolog`, the columns, header row,
  separators or time column of a CSV written by the client's Export to CSV, and the file extension used by
  the client's Save log. Do not assume them; read the first lines of a real export and let the log script
  report what it finds.
- Data Master (not the client) documents its CSV export options; see section 9.

## 2. Ways to get data out

| Route | Where the data is written | Rate limit | Source |
| --- | --- | --- | --- |
| USB flash drive in the ECU | `.emuprolog` files in the drive root, later read on the PC | up to 500 Hz per channel | [pdf: howto-usblog p2] |
| Live to the PC client | Graph Log in memory, saved by hand or by "Auto save logs" | same rates as the USB log | [pdf: guide p73] |
| Flash drive moved to the PC | File / Load log / Browse PC connected flash drive (Shift+F4) in the client | n/a | [pdf: guide p8] |

- PC link is a USB to CAN interface (Ecumaster USBtoCAN, Peak PCAN-USB, Kvaser) [pdf: manual p9].
- The "Logged Channels" rates are one setting for both routes: the same frequencies serve the USB log and
  the PC log via USBtoCAN [pdf: guide p73].
- Shift+F4 is listed twice in the guide as "Load log > Browse PC connected flash drive..." (File menu, p8)
  and "Browse PC connected flash drive..." (Devices menu, p10) [pdf: guide p10]. Which menu holds
  it was not checked in the running client.

## 3. USB flash drive logging

Settings are in the Smart Grid, category Logger [pdf: howto-usblog p4]. All three are project variables.

| Setting | id | Unit | Range | Default | Meaning |
| --- | --- | --- | --- | --- | --- |
| Enable channel | `logger/enableChannel` | channel | | `1` = constant channel `one` (help default 'one'; base maps store `one`) | logging runs while the channel is not zero [def: logger/enableChannel] [help: logger#enableChannel] |
| Custom profile enable channel | `logger/customProfileEnableChan` | channel | | `2`: no list or help names this code; base maps store an empty value (no channel) [maps] | while non-zero, the Custom profile rates replace the Base rates [def: logger/customProfileEnableChan] [help: logger#customProfileEnableChan] |
| Single file length max | `logger/singleFileLenMax` | min | 1 to 300 | 60 | a new file starts after this time [def: logger/singleFileLenMax] [pdf: howto-usblog p4] |
| User marker channel | `logger/userMarkerChannel` | channel | | `2`, stored empty like the row above [maps] | `logger/userMarker` is 1 while this channel is non-zero, else 0; the marker is a logged channel (5 Hz) [def: logger/userMarker] [help: logger#userMarker] |

- The Custom profile condition is evaluated 25 times per second [pdf: guide p73].
- Start: logging starts by itself when a drive is detected (default Enable channel `one`) [pdf: howto-usblog p6].
- Stop or interruption: Enable channel at zero, drive removed, `Memory full`, `Memory too slow` (section 4).
  Behaviour of an open file when power is lost is not documented. Firmware 215.0 and 216.1 fixed random log
  corruption on USB logging; 261.3 added reliability work and a USB reset after a communication drop
  [pdf: changelog p21] [pdf: changelog p19] [pdf: changelog p1].
- The only documented split is by time (`singleFileLenMax`, default 60 min); a split by size or by engine event is not
  mentioned anywhere [pdf: howto-usblog p6] [def: logger/singleFileLenMax].
- Base maps keep the defaults: Enable channel `one`, Custom profile enable channel empty, file length 60
  (all 7 maps, checked in each project) [maps: BMW S54B32] [maps: Camaro Gen6 LT1/LT4] [maps: Mini R56 N14]. With
  the custom enable empty, the Custom column of the rates is never used there.

Drive and wiring (as documented):

| Item | Requirement | Source |
| --- | --- | --- |
| File system | FAT32 only; exFAT and NTFS are not compatible | [pdf: howto-usblog p7] |
| Formatting over 32 GB | Windows may not offer FAT32; third-party tool with MBR, Large FAT32, non-bootable, no extended label | [pdf: howto-usblog p7] |
| Size | 8 GB to 32 GB advised; about 11 h of logging per 1 GB (the channel set behind this is not stated) | [pdf: howto-usblog p8] |
| Content | empty, freshly formatted; other files may interfere | [pdf: howto-usblog p8] |
| Location and name | drive root, `YYYYMMDD_HHmm_ss` from the ECU real-time clock | [pdf: howto-usblog p8] |
| Clock | Devices / Set Real Time Clock copies the PC time; set it at first setup, after a time zone or daylight saving change, after long power loss (over six months given as an example) | [pdf: howto-usblog p6] [pdf: guide p10] |
| Shield | best: shield to a power ground at the EMU PRO side, no internal shield to ground link; test continuity first; Ecumaster drives and connectors have no internal link | [pdf: howto-usblog p3] |
| Cable | twisted pair for D+ and D-, short cable | [pdf: howto-usblog p2] |
| Stick | short, compact; low-quality or physically large drives risk disconnections from vibration; unstable supply can interrupt logging or corrupt files | [pdf: howto-usblog p10] |
| Drive quality | status bar "USB buffer usage" shows a grade A to F; A or B recommended, C or lower may be unstable | [pdf: howto-usblog p9] |

- Extension conflict: the naming line in both the how-to and the guide reads `YYYYMMDD_HHmm_ss.adulog` while
  the example directly under it is `20250617_1458_32.emuprolog` and the text elsewhere says ".EMUPROLOG format"
  [pdf: howto-usblog p8] [pdf: guide p142] [pdf: howto-usblog p6]. `.emuprolog` is the extension to expect;
  `.adulog` is the ADU log type (the Data Master how-to uses `*.adulog` as its wildcard example) [pdf:
  datamaster-export p3].
- The ECU needs the correct clock for sensible names; a wrong clock gives misleading names [pdf: howto-usblog p8].
- The log time of the first sample is not documented. Data Master applies an automatic timing correction to
  all EMU PRO logs since 2026.3 [pdf: datamaster-changelog p1].

## 4. eFlashDriveState

Channel `logger/flashDrive/state`, type `s8`, default rate 10 Hz [def: logger/flashDrive/state]
[enum: eFlashDriveState]. Number = text; the explanation is the vendor help condensed.

| Number | Text | Meaning |
| --- | --- | --- |
| -3 | Memory too slow | drive write speed too low for the configured rates; logging is interrupted [help: logger#flashDrive/state] |
| -2 | Memory is full | no space; delete files or use another drive |
| -1 | Unrecognized file system | not FAT32; reformat |
| 0 | Disconnected | no drive detected; check insertion and D+/D- wiring |
| 1 | Accessing USB | device reading or writing the drive |
| 2 | Testing memory | device runs a test on the drive |
| 3 | Memory not ready | drive not ready for logging |
| 4 | Mounting file system | file system being initialised |
| 5 | Waiting | idle, waiting for logging activity |
| 6 | Saving | logs are being written |
| default | Unknown | any other number |

- The guide's status-bar list names only Disconnected, Accessing USB, Saving, Memory Is Full, Memory Too Slow
  and Unrecognized File System; it capitalises three differently from the enum (Memory Is Full, Memory Too Slow,
  Unrecognized File System) [pdf: howto-usblog p9]. The states 2 to 5 are not mentioned there.
- Healthy start-up per the guide: Disconnected, Accessing USB, Saving. D+ and D- swapped gives Disconnected,
  Accessing USB, Disconnected, and then no change [pdf: howto-usblog p9].
- Related channels in scope `logger/flashDrive` [def: logger/flashDrive]: `bufferUsageMax` (u8, shown as
  % = raw x 100 / 256, 10 Hz), `memoryPresent`, `memoryFull`, `memoryTooSlow` (bool), plus 20 diagnostic
  channels (`file`, `sectorHi`, `sectorLo`, `diagState`, `sequence`, `usedMilis`, `usedMilisMax`,
  `deviceSample`, `writeSectorCount`, `readSectorCount`, `writeSectorTime` ms, `readSectorTime` ms,
  `bufferDistance` B, `bufferUsage` %, `overruns`, `clusterSize` kB, `sectorsPerFlush`, `database` (hex),
  `stallsCount`, `cacheState`). The help says the diagnostic group is for the EMU PRO developers and does
  not explain individual values [help: logger#flashDrive/Diagnostics].
- Overload symptoms to read in a log: `bufferUsageMax` near 100, `memoryTooSlow` = 1, state -3 [help: logger#flashDrive/bufferUsageMax]
  [help: logger#flashDrive/memoryTooSlow]. That `overruns` rising belongs to the same picture is [assumed]: the help
  gives no meaning for it. Thresholds are not documented.

## 5. PC logging in the client

- The Graph Log panel plots channels against time. Toolbar: Open log (append data or replace data), Save log
  (writes the log together with the user bookmarks), Export to CSV, zoom, Clear log, Pause/Resume
  [pdf: guide p34].
- While connected, the log must be paused to inspect past data; otherwise the cursor stays on the newest
  point [pdf: guide p34].
- Export to CSV: the guide says only "exporting to CSV file". It documents no options, no column layout,
  no separator, no decimal mark and no resampling. For options see Data Master (section 9).
- General Options has "Auto save logs" (automatic saving of logs to disk); the status bar shows "Saving log in
  progress" [pdf: guide p13] [pdf: guide p15].
- Graph Log samples are time-aligned even when channels have different rates (client 91.0) [pdf: changelog p48].
- In Smart Grid, Text Log and Variables Inspector a `?` instead of a number means logging of that channel is
  off; Set log frequency turns it on, and the log must not be paused [pdf: guide p72]. From 225.0 Smart Grid, Text Log
  and Tune Display show "No data" or "Log off" instead of `?` [pdf: changelog p15].

## 6. Per-channel log rates and bandwidth

Rates are chosen per channel from a fixed list, set by the Logged Channels panel (F8), the right-click
"Set log frequency" in Graph Log, Smart Grid, Text Log, or the keys [pdf: guide p74] [pdf: howto-usblog p5]:

| Key | Alt+` | Alt+1 | Alt+2 | Alt+3 | Alt+4 | Alt+5 | Alt+6 | Alt+7 | Alt+8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rate | off | 1 Hz | 5 Hz | 10 Hz | 25 Hz | 50 Hz | 100 Hz | 250 Hz | 500 Hz |

- On a group row the key applies to every channel in the group [pdf: guide p74].
- Two columns exist, Base profile and Custom profile (project `base` and `custom` attributes). Custom is used
  while `logger/customProfileEnableChan` is non-zero [pdf: guide p73].
- The panel footer shows bandwidth used per profile in % and in bytes, the number of logged parts and the
  size [pdf: guide p73] [pdf: howto-usblog p5]. The how-to gives "maximum buffer size 1024 B" as the shared
  budget; what 100 % is in bytes per second is not documented.
- When the requested rate does not fit: the client refuses the change, shows the channel, the wanted rate and the
  rate that stays active, and does not take rate from other channels [pdf: guide p74]. Raising one rate
  therefore requires lowering others first.
- Cost per channel (bytes per sample from the type, header bytes) is not documented. The definition gives
  each channel a `type` (u8, u16, u32, s16, ...) which presumably sets the size [def: engine/rpm].
- Definition attributes per channel [def: engine/rpm]: of the 718 `<channel>` elements, 647 carry `freq` (the default rate in
  Hz of a new project: `engine/rpm` 50, `engine/state` 10), 75 of them `freq="0"` (off by default), 71 carry none;
  30 carry `minFreq`, the lowest rate the client allows. The `minFreq` meaning is [assumed] from the how-to sentence
  that critical channels such as engine rpm have a minimum rate [pdf: howto-usblog p4]; no shipped preset or base
  map breaks it.
- `minFreq` values [def: engine/rpm] [def: boost/pressure] [def: ecu/resetCause]: 25 Hz for engine/rpm, rpmRate,
  efficiencyLoad, ignitionLoad, volumetric efficiency (average, bank 1, bank 2), ignition/angle, the dwell-time
  channel, fuel/lambdaTarget, injector pulse width average and effective, dbw/target, sensors aps, lambda1 to 4,
  map, tps1, tps2, VVT positions and targets; 10 Hz for engine/state, trigger/syncState, dbw/errorFlags; 5 Hz for
  engine/checkLight and its source; 1 Hz for boost/pressure, boost/target/pressure and the ecu reset channels.
- Sampling of fast events: a single misfire, dropped tooth or knock event shorter than the log step is not
  visible at 10 or 25 Hz. The 500 Hz maximum applies per channel and costs the most bandwidth. The Scope panel
  records trigger edges directly [pdf: guide p39].

Base maps and rates [maps: BMW S54B32] [maps: BMW S65B40] [maps: Camaro Gen6 LT1/LT4]:

| Map | `rpm` base / custom | channel rows | rows with a rate / rows without |
| --- | --- | --- | --- |
| BMW S54B32 | 100 / 25 | 1503 | 1011 / 492 |
| BMW S65B40 | 250 / 250 | 1503 | 820 / 683 |
| BMW B48B20A | 50 / 50 | 1532 | 1275 / 257 |
| BMW B58TU | 250 / 250 | 1532 | 1414 / 118 |
| Camaro / Corvette LT1 and LT4 | 50 / 50 | 1542 | 971 / 571 |
| Mini R56 N14 | 50 / 50 | 1535 | 1406 / 129 |

- An empty `base` is stored for channels that are not logged [maps: Camaro Gen6 LT1/LT4]; that empty means
  "off" is [assumed] from the `?` rule above.
- Counts are `<channel id= base= custom=>` rows in the project, a different count from the 718 `<channel>`
  elements in the definition because tables, sensors and resources add rows (see log-channels.md).

## 7. Log presets

A preset carries only the rate columns, not the project [pdf: guide p73]. Toolbar: Load logging preset,
Export logging preset (client 225.0) [pdf: changelog p15]. Import can apply all or selected entries; channels
that do not exist in the project (for example a user Number from another project) are reported and skipped;
other project content is untouched [pdf: guide p74].

Files shipped in `Resources/LogPresets/` [client: Resources/LogPresets/default.emuprologpreset]:

| File | Root attribute | Groups | Rows | Content |
| --- | --- | --- | --- | --- |
| `default.emuprologpreset` | projectVersion 0.225, documentVersion 1.0 | 22 | 1536 | the standard rates: 713 channels at 5 Hz, 579 at 10, 59 at 1, 51 at 25, one at 50 (`engine/rpm`), one at 500 (`ecu/cpuLoad`), 132 empty |
| `sequential_gearbox.emuprologpreset` | projectVersion 0.224, documentVersion 1.0 | 22 | 1535 | same ids; moves bandwidth to shift channels, see below |

XML shape: `<logPreset projectVersion documentVersion>` with one `<group id="engine">` per scope id (engine,
trigger, cranking, ignition, fuel, idle, overrun, vvt, knock, boost, tractionCtrl, sport, drivetrain, vehicle,
dbw, outputs, sensors, switches, communication, logger, ecu, resources) and `<channel id="engine/rpm"
base="50" custom="50"/>` rows. The id is the full path (`engine/rpm`), not relative to the group. Rows per
group in the default file: fuel 218, sensors 292, resources 128, drivetrain 118, switches 117, ecu 92,
outputs 82, sport 72, boost 56 [client: Resources/LogPresets/default.emuprologpreset].

- In both files `base` equals `custom` on every row.
- About 1460 of the 1536 default ids resolve in the 261.05 definition tree (1455 with the bundled resolver); the rest are mostly `ecu/spc*`,
  `cl.*` (client-side link statistics), `drivetrain/gearbox/dsg/*` and a few ids from older firmware.
- `sequential_gearbox` against default [client: Resources/LogPresets/sequential_gearbox.emuprologpreset]:
  - Rate off (empty) for 479 rows: fuel 82, drivetrain 87, sensors 87, switches 36, sport 35, vvt 29,
    boost 29, tractionCtrl 26, knock 25, vehicle 18, ignition 12, dbw 12, outputs 1.
  - Raised: `engine/rpm` 50 to 100, `engine/efficiencyLoad` 25 to 100, `engine/cylinderCutSource` 10 to 500,
    `sensors/aps` and `sensors/tps1` and `sensors/lambda1` 25 to 100, `dbw/target` 25 to 100,
    `drivetrain/gearbox/state` 10 to 500, `drivetrain/gearbox/torqueReduction` 10 to 500,
    `drivetrain/gearbox/rpmMatchingState` 10 to 500, `switches/paddleShiftUp` and `paddleShiftDown`
    5 to 250, `sensors/gear` 10 to 250, `sensors/gear/gearPos` and its voltage 10 to 500, knock level and
    signal channels (cylinders 1 to 6) 5 to 100, idle state, target and air flow 5 to 50.
  - Lowered: `boost/pressure` and `boost/target/pressure` 25 to 1, `ecu/cpuLoad` 500 to 25, RTC fields.
  - 570 rows differ, counting the one row (`engine/revolutionsAfterDelay`) that exists only in the default file.
    No other preset exists.
- A preset that turns boost pressure to 1 Hz is valid for a gearbox session and wrong for a boost session.

## 8. The .emuprolog file

- Created by the ECU on the USB drive; opened by the client (Open log, Shift+F4 browse) and by Data Master
  [pdf: howto-usblog p6] [pdf: guide p8] [pdf: datamaster p4].
- Contents are binary or at least undocumented: no source describes the layout. No sample file exists.
  The definitions that the client needs to read a log are the `project0_<ver>.xml` and `log0_<ver>.xml`
  in `Xml/PRO/`; `log0_261_05.xml` holds enum paramlists (105) and a `<header>` with counters
  (`CAN1`, `CAN2`, `User`, `ecu.errorFlags` bit names) and four variables (`RPM max`, `IAT max` s16 div 10,
  `CLT max` s16 div 10, `EGT max`) [logdef: header].
- Which firmware family a log belongs to and whether the file embeds the channel list is not documented.
  The client changelog says loading a log from a different firmware configuration crashed the client until 110.0
  and that the internal log format rose to V23 (91.0) and V24 (98.0) [pdf: changelog p31]
  [pdf: changelog p48] [pdf: changelog p42].
- Integrity: the file is not described as checksummed. Random corruption fixes are in firmware 215.0 and
  216.1 [pdf: changelog p21] [pdf: changelog p19].
- Do not read the binary in a script; export through Data Master or the client and read the CSV.

## 9. Data Master and CSV

Data Master reads EMU PRO logs from version 90.0 upwards [pdf: datamaster-changelog p11]; log format V24
(firmware 98.0) needs Data Master 2023.4 [pdf: changelog p42]. For all EMU PRO logs it applies an automatic time
correction since 2026.3 [pdf: datamaster-changelog p1]. EMU PRO enum channels get text labels in Data Master
since firmware 98.0.1 [pdf: changelog p41].

GUI export, Graph Log toolbar "Export to CSV" [pdf: datamaster p41]:

| Option | Values | Effect |
| --- | --- | --- |
| Export frequency | Same as channel, or 1, 5, 10, 25, 50, 100, 125, 250, 500 Hz | "Same as channel" keeps each channel's logged rate; a number gives one rate to all |
| Interpolate | on/off | if the export rate is higher than a channel's rate, fill gaps by the previous value or by interpolation |
| Separator | "system / `;`" or "`.` / `,`" | first: decimal mark from system settings, column separator `;`; second: decimal `.`, column `,` |
| Preview | Tables, Raw output | shows the result before saving |

- The column layout (names, units, order, time column) of the written file is not described in the manual.
  The script reading it must detect the header at run time.
- How a "Same as channel" file lines up channels of different rates in rows is not documented. State the
  export setting when reporting numbers from a CSV.

Command line [pdf: datamaster-export p3] [pdf: datamaster p69]:

```
DATA_MASTER.exe -csv-export "<config_file>" "<log_files>"
```

- The config file is made in Data Master: Graph Log, "..." (More Commands), Auto Export Wizard; it holds
  export frequency, interpolation, decimal separator, "Attached maths file" and whether to export all
  channels or only those in the Graph Log [pdf: datamaster-export p2].
- `<log_files>`: one path, `*`, `*.<extension>` (their example is `*.adulog`; for EMU PRO this is `*.emuprolog`),
  or several paths. Names go in double quotes. Output files take the log name with `.csv` and an existing
  CSV of that name is overwritten [pdf: datamaster-export p3].
- Data Master once showed wrong values in log and CSV export for EMU PRO user-defined channels; fixed in a
  release listed in its changelog [pdf: datamaster-changelog p7].
- Data Master EMU PRO aliases (`@RPM`, `@MAP`, ...) can point at EMU PRO channels, up to five per alias
  [pdf: datamaster p20].

## 10. Log format versions and compatibility

| Client / firmware | Change | Source |
| --- | --- | --- |
| 91.0 (client) | internal log format raised to V23; Graph Log time-aligns channels of different rates; custom element rates stored in the project | [pdf: changelog p48] |
| 98.0 | new log format V24; Data Master 2023.4 required | [pdf: changelog p42] |
| 100.0 (firmware) | analog sensors sourced from custom channels use the physical value, not the raw value (old projects are converted on load) | [pdf: changelog p38] |
| 110.0 (client) | crash when loading a log from a different firmware configuration fixed | [pdf: changelog p31] |
| 215.0 (client) | pressure values of baro, pre-throttle, exhaust, wastegate dome shown correctly in logs from firmware below 200.0 | [pdf: changelog p21] |
| 212.0 (firmware) | more precise baro, pre-throttle, exhaust and dome pressure; TPS main max range 110 % | [pdf: changelog p23] |
| 261.2.2 (client) | logs holding Fuel Volume cylinder 7 to 12 channels did not load correctly; fixed | [pdf: changelog p2] |

- A log is read with the definition of its own family; the client picks `Xml/PRO/Log/log0_<ver>.xml` by
  version [def: family] (file naming only; the selection rule is not documented).
- Channel renames across versions change CSV headers: `trigger/primary/unexpectedMissingTeeth` became
  `trigger/syncLostCount` ("Trigger Sync lost count") and "Rejected spikes" became "Rejected pulses" in 232.0;
  "Trigger Diagnostics Angle" and "Tooth" were removed [pdf: changelog p8]. Trigger Sync state "Fully synced" was renamed "Synced" in
  client 98.0.1 [pdf: changelog p42]; the guide's status-bar text still says "Fully synced" [pdf: guide p15].

## 11. Logger help and channels

Help family 261, file `logger.xml` [help: logger]: items `logger`, `enableChannel`, `customProfileEnableChan`,
`singleFileLenMax`, `userMarker`, `userMarkerChannel`, `flashDrive`, `flashDrive/state` (the eFlashDriveState
texts) and the 20 diagnostic items. The `eLogCondition` enum (0 = Base, 1 = Cond 2) belongs to the
profile columns of the rates [enum: eLogCondition]. The help for scope `logger` in family 262 is an unfinished
draft (items marked `edited="0"`, text "This is a channel") and is not used by any definition [client:
Resources/Help/Content/262/logger.xml].

## 12. Flaws to look for

- `flashDrive/state` not 6 for long stretches in a field log: no data was written; read `memoryTooSlow`,
  `memoryFull`, state -1 [enum: eFlashDriveState].
- A drive formatted exFAT or NTFS (Windows may not offer FAT32 above 32 GB): state -1 [pdf: howto-usblog p7].
- `Enable channel` set to anything but `one` without a reason: logging only while that channel is non-zero
  [help: logger#enableChannel].
- A Custom profile enable channel set while the Custom column holds the old defaults or empty cells: rates jump
  or vanish at the condition [pdf: guide p73].
- `engine/rpm` or `sensors/map` below 25 Hz in a project: below `minFreq` [def: engine/rpm].
- `boost/pressure` or `engine/cylinderCutSource` rates copied from a preset built for another job
  (`sequential_gearbox`: boost 1 Hz) [client: Resources/LogPresets/sequential_gearbox.emuprologpreset].
- RTC never set: file names with a wrong date; sorting by name misorders sessions [pdf: howto-usblog p8].
- Rates all reset to defaults after an Import Part or Merge Project in a client older than 232.0.1: the fix
  is listed in that release [pdf: changelog p9].
- A CSV exported with "Same as channel" compared with another exported at a fixed rate: row counts differ;
  never compare cell by cell.
- `logger/singleFileLenMax` below the length of a pull: the pull is split over two files [pdf: howto-usblog p6].

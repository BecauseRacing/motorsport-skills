# EMU Black: logging, log files and log definitions

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. File types and where they live
- 2. Graph Log in the V3 client
- 3. Text Log, Logbook, status bar
- 4. Logging to the PC versus the EDL-1 logger
- 5. Which extension does the EDL-1 write
- 6. CSV and text export
- 7. Files to send to support
- 8. The Log definition file (`XML/Log/versionN_NNN.xml`)
- 9. Which definition a log needs
- 10. Data Master `log.xml` versus the client definition
- 11. The two sample `.emublog` files
- 12. Untested
- V2 and Classic differences
- Flaws to look for

Channel names, units, scaling and state texts are in [log-channels.md](log-channels.md) and
[log-channels-2.md](log-channels-2.md). Reading a log for faults: [log-diagnosis.md](log-diagnosis.md). Data Master:
[shared-data-master.md](shared-data-master.md). EDL-1 wiring and SD card: [shared-can-io.md](shared-can-io.md).

## 1. File types and where they live

| File | Written by | Source |
| --- | --- | --- |
| `.emub3` project, `.emublog3` log, `.emubscp3` scope, `.emublayout` layout | V3 client | [pdf: guide3 p6] |
| `.emub` project, `.emublog` log, `.emubscp` scope | V2 client | [pdf: howto-files p2-4] |
| `.emu` project, `.emulog` log, scope `.emuscope` (manual) or `.emuscp` (change log) | Classic client | [pdf: manual-classic p14; changelog1 p13] |
| EDL-1 log | EDL-1 on SD card | extension: section 5 |

- The client creates a sub-folder named after the device in `My Documents / EMU_BLACK_V3`; configurations, projects and
  logs of that device are stored there [pdf: guide3 p6]. `quicksave` inside it holds the working copies made by F2
  (Make permanent) [pdf: guide3 p6].
- Changing a parameter sends it to the ECU at once but stores it only in a temporary copy of the project until Make
  permanent is used [pdf: guide3 p6]. A log does not contain the project; the project holds the settings and the log the
  channels, so send both [pdf: howto-files p2].

## 2. Graph Log in the V3 client

Open it from the tree (Log / Graph 1), the toolbar icon, or Tools / Loggraph (F6, V3 only) [pdf: howto-files p3;
guide3 p47].

- **What is recorded.** The ECU streams every channel continuously; the window shows only the channels chosen in its tabs,
  but all of them are recorded and can be shown later [pdf: guide3 p47; howto-files p2]. "All channels are saved" means
  the whole frame of the log definition, not the visible channels [pdf: howto-files p2].
- **Data is temporary until saved.** Samples live in PC memory; a log that is not saved by hand is lost [pdf: howto-files
  p2]. General Options has Auto save logs (automatic saving to the hard drive); the status bar shows `SL` while an auto
  save is running [pdf: guide3 p51, p19]. The file name pattern of auto saved logs is not documented.
- **Log frequency.** Each channel has a fixed rate, shown next to its name in the channel list: 25, 50, 100 or 200 Hz
  [pdf: guide3 p47; help: MiscElements#log_Graph_1]. The migration guide says the same thing differently: V2 logged all
  channels at 25 Hz; V3 logs RPM, MAP, TPS, PPS and some others at 50 Hz, Analog 1, 2, 3, 5, 6 at 100 Hz and Analog 4 at
  250 Hz [pdf: migration p5]. The guide says 200 Hz as the top rate; the migration guide and the definition say 250 Hz
  (section 8, `logFreqMult`). Discrete state channels such as the INJ and AUX output states are logged at 25 Hz, so PWM
  activity in them is not reliable [help: MiscElements#log_Outputs].
- **Tabs.** 12 independent tabs with their own names and channels; a chart shows at most two channels (left and right
  axis) [pdf: guide3 p47, p49].
- **Toolbar** [pdf: guide3 p47-48]: Save log, Open log (also opens logs recorded by the EDL device), Append log (adds a
  file to the log in memory), Export to CSV, zoom controls, Clear log, Pause / Resume, Logged parameters (Select logged
  parameters), Log presets, Channels config, Log condition (opens the Conditional log window), cursor read-outs C, S, L.
- **Pause** only stops the display. The ECU keeps sending and the paused span is drawn on resume [pdf: guide3 p48].
  General Options "Stop logging when paused", when disabled, keeps recording in the background [pdf: guide3 p51].
- **Markers.** Key `M` places a flag marker (red dot on the time axis) at the current moment, only while logging is
  active [pdf: guide3 p51]. Flags also exist inside the file as the bitfield `flags1` (`Was reset` = 1, `Fuel cut` = 2)
  in the log definition [logdef: flags1]; the client behaviour for it is not documented.
- **Context menu** [pdf: guide3 p49]: Set log channel, Setup channel, Change preset, Zoom, Crop to selection (the cropped
  log can be saved), line style, Hide, Create dyno graph (needs a selection).
- **Channel config** [pdf: guide3 p50]: min, max, redline, condition (Greater / Lower), enable alarm, alarm value,
  autoscale. The Log definition carries defaults for these as `gaugeMin`, `gaugeMax`, `redStart`, `alarm`, `alarmCond`
  (`gt`, `lt`) [logdef: RPM, Batt]. The mapping is by name only [assumed].
- **Log presets**: user-editable channel layouts (rename, reorder, delete, restore) [pdf: guide3 p48, p50]. The shipped
  ones are the 16 `<preset>` blocks of the definition: ALS, Short term trim, Fuel, Ignition, DBW, Knock, Boost, VVT,
  Idle, Launch control, WBO, Traction control, AutoTrans, Rev. matching, Engine torque, Cruise control [logdef: Cruise control].
- **Conditional logging**: only the icon, the status bar flag `CL` and the V3 "Log condition" button are mentioned;
  what the condition can be is not documented in guide, help or V2 / Classic help [pdf: guide3 p19, p48].
- **Scope** (trigger waveforms) is a separate window and file, see [trigger.md](trigger.md). In V3 scope is always
  enabled and also shows ignition and injection output signals [pdf: howto-files p4-5].

## 3. Text Log, Logbook, status bar

- **Text Log** (Tree view, per group): a table of channel, value, unit, grouped by function (for example Idle control).
  It shows live data when the cursor is outside the Graph Log and values at the Graph Log cursor, in italics, when the
  cursor is on a log point. Right-click Add to Custom puts a channel in one of three Custom lists (Custom 1 to 3), which
  can be reordered [pdf: guide3 p57-58]. The Text Log groups correspond to the `group` attribute of the Log definition
  [assumed] (see [log-channels.md](log-channels.md)).
- **Logbook** (Tools / Logbook, toolbar): selected values kept in the ECU's internal flash, independent of the project:
  maximum RPM, MAP, CLT, IAT, EGT, VSS, time on full throttle, error codes since last reset, watchdog reset count, WBO
  calibration value, date of the last Make permanent [pdf: guide3 p70, p9, p45]. Useful after an engine failure [pdf:
  guide3 p70]. It holds maxima and counters, not time series.
- **Status bar** flags `CL` (conditional logging enabled) and `SL` (auto save log in progress) [pdf: guide3 p19]. The
  bar also shows the check engine code (CEL) and engine protection code (EP) lists [pdf: guide3 p18]; the same texts are
  the enums `checkEngine` and `engineProtection` of the log definition [enum: checkEngine, engineProtection].

## 4. Logging to the PC versus the EDL-1 logger

- The EMU Black has no logging memory for time series. Its spec lists "real time logging to PC, logging to the SD card
  with external logger EDL-1" [pdf: manual-black p5]. The only internal store found is the Logbook (section 3).
- The EDL-1 records "all channels available when logging to a PC", over a serial link, on an SDHC card; it is not
  compatible with EMU PRO [pdf: edl1 p3]. Enable it in the EMU Black CAN menu, Serial / Serial, Device "Ecumaster
  logger" [pdf: edl1 p6]. A new file starts each time either device is power cycled [pdf: edl1 p5]. Files go in one
  folder per date and only the SD card moves them to a PC [pdf: edl1 p5-6]. Recording time per GB: V3 20 h, V2 35 h,
  Classic 40 h [pdf: edl1 p6]; card and wiring in [shared-can-io.md](shared-can-io.md).
- V3 makes the link two-way (Rx and Tx both wired): the log gets EDL status channels `edlIsConnected`, `edlSDCardState`,
  `edlBTState`, `edlWriteBlockErrors`, `edlReadBlockErrors` [pdf: migration p5; logdef: edlIsConnected, edlSDCardState,
  edlBTState, edlWriteBlockErrors, edlReadBlockErrors]. `edlSDCardState`: 0=No card, 1=Mounting, 2=Idle, 3=Recording,
  4=Card error; `edlBTState`: 0=Not connected, 1=Initialisation, 2=Working, 3=Error [enum: edlSDCardState, edlBTState].
- Tools / Set EDL-1 datalogger time copies the PC clock to the logger [pdf: guide3 p70; edl1 p8]. Without it the
  logger clock is unset [assumed]; V2 2.123 fixed EDL logs showing the right time when "Display system time" is on
  [pdf: changelog2 p8].
- Open an EDL file with Graph Log / Open log; on V2 and Classic also Files / Import log / Ecumaster log [pdf: edl1 p6;
  guide3 p47]. V2 added opening EDL-1 files in 2.027 and in the Open log function in 2.047b [pdf: changelog2 p21, p25];
  the EDL-1 protocol V2 (needs EDL firmware 1.08) came in 2.083 [pdf: changelog2 p16].

## 5. Which extension does the EDL-1 write

Nothing in the local sources names it for EMU Black. Exactly what each says:

| Source | States |
| --- | --- |
| EDL-1 manual, EDL-1 SD card note | no extension; says to open the file "as with a normal log file" [pdf: edl1 p6; edl1-sd p1-8] |
| V3 guide, V3 help | "including logs recorded with the EDL device"; no extension [pdf: guide3 p47; help: MiscElements#log_Graph_1] |
| EMU Classic change log 1.200 | "Log files from EDL1 (`*.bgc`) are associated with EMU client"; BGC files open from Graph Log [pdf: changelog1 p3] |
| Data Master change log 2022.8 | "support of EMU Classic log files (`.emulog`, `.bgc`)" [pdf: datamaster-changelog p13] |
| Data Master manual | EDL log files supported, no extension [pdf: datamaster p4] |
| `.bg3`, `.bgg` | not found in any PDF text, client XML or help, or Data Master data file |

So `.bgc` is documented as the Classic-era EDL-1 format; `.bg3` and `.bgg` are unconfirmed. No EDL file exists locally.

## 6. CSV and text export

- **Client (V3):** Graph Log toolbar icon "Export to CSV" [pdf: guide3 p48, p50-51; howto-files p3]. No menu item is
  documented; the icon is the only path. If a range is selected only that range is written. The window has Export (Only
  visible or All channels), Frequency, and an estimated size; about 5 MB per minute of logging. Channels whose native
  rate is at or above the chosen frequency (RPM, analog inputs) are written at that rate, all others at 25 Hz
  [pdf: guide3 p50-51]. The help lists 50 Hz and 100 Hz as the frequency options [help: MiscElements#log_Graph_1].
  Separator and decimal character options are not documented for the client.
- **V2:** exports visible channels; the limit rose from 8 to 16 channels in 2.084; a CSV export bug was fixed in 2.109
  [pdf: changelog2 p16, p11]. **Classic:** exports visible channels, separator `;` [pdf: changelog1 p17;
  manual-classic p27].
- **Data Master:** Export to CSV in Graph Log, same-as-channel or fixed frequency (1 to 500 Hz), interpolation, system or
  fixed separators, and a command-line batch export; details in [shared-data-master.md](shared-data-master.md)
  [pdf: datamaster p41, p68-69; datamaster-export p2-3]. It reads `.emublog` and V3 logs [pdf:
  datamaster-changelog p1, p3, p5].
- Time series in a CSV are the way to give the whole log to a script when `.emublog3` cannot be decoded; the export
  holds a header row of display names, not symbol names [assumed].

## 7. Files to send to support

[pdf: howto-files p2-6] (software 2.169 or later, V2 and V3): the project (`.emub` / `.emub3`, File / Ctrl+S), the log
(`.emublog` / `.emublog3`, Save icon in Graph Log), and when the issue is crank or cam sync the scope file
(`.emubscp` / `.emubscp3`). Scope data: V2 needs "Enable scope" in Ignition / Triggers / Primary trigger parameters;
V3 always has it. The Primary trigger signal must exist or the cam signals do not show. Scope capture: configure the
trigger, click the blue arrow, crank.

## 8. The Log definition file (`XML/Log/versionN_NNN.xml`)

Root `<log>` with three children: `<frameData>`, `<presets>`, `<logGroups>` (V2 and Classic have no `<logGroups>`)
[logdef: flags1; logdef2: flags1; logdef1: flags1].

| Element | Content in 3_061 |
| --- | --- |
| `<frameData><bitfields name="flags1">` | 2 bitfields: `Was reset` 1, `Fuel cut` 2 |
| `<frameData><variables>` | 564 `<symbol>` (channels, in frame order) and 58 `<paramlist>` (state texts) |
| `<presets>` | 16 `<preset name>` each a list of `<symbol name>` |
| `<logGroups>` | 57 `<group name>`, each a list of `<item name color>`; 649 items |

- **Frame order is the XML order of the `<symbol>` elements**; `<paramlist>` elements sit among them and take no space.
  Checked on the V2 sample: the first channels of `version2_004.xml` decode in order (section 11).
- **Symbol attributes** present in 3_061 [logdef: frameStamp, analogIn4, tpsVoltage]: `name` (all), `storage`, `type`,
  `divider`, `unit`, `group`, `guid` (564 each), `gauge` (561), `color` (560), `userName` (554), `gaugeMin`/`gaugeMax`
  (about 474), `priority` (461), `tick` (429), `gaugeDiv`/`interpolate` (79), `offset` (64), `channel` (44),
  `logFreqMult` (26), `precision` (21), `alarm`/`alarmCond` (20), `redStart` (19), `maxLimit` (7), `minLimit` (4).
- `storage`: `ubyte`, `sbyte`, `word`, `sword`, `percent7`, and `ubyte:N`, `word:N` forms (N = 1 to 12 in the client file). The sizes of
  `ubyte`, `sbyte` = 1, `word`, `sword` = 2 are what the V2 sample frame confirms; `:N` is a bit width of a packed
  field and `percent7` a 7-bit percent [assumed]. Whether `:N` fields share bytes is not settled (section 11).
- `type`: `value`, `bool`, or `paramList:<name>` (state, text from the `<paramlist>` of that name) [logdef: lcSparkCut,
  tcStatus]. Displayed value = raw / `divider` is consistent with the sample (`Batt` raw 498 / 37 = 13.5 V);
  a negative `divider` (V2 `canEGT1` -4, V3 `canEGT1` -2) and `offset` (-40, -100, -1600, 1) are undocumented; offset
  as "add after dividing" is assumed from -40 on temperatures and -100 on percent corrections [assumed].
- `logFreqMult`: absent = 25 Hz. Present on 26 channels: `analogIn4` 10, `analogIn1,2,3,5,6` 4, 15 channels with 2
  (`RPM`, `MAP`, `TPS`, `PPS`, `TPSRate`, `tpsVoltage`, `ppsVoltage`, `tpsCheckError`, `ppsCheckError`, `dbwOutputDC`,
  `dbwTarget`, `IgnAngle`, `camSyncPrimTooth`, `cpuLoad`, `riADC`), `gearShiftState`, `gearShiftTorqueReduction`,
  `paddleShiftStates` 4, `knockLevel`, `engineNoise` 1 [logdef: analogIn4, RPM, knockLevel]. With a 25 Hz base this gives
  250, 100, 50 Hz, matching the migration guide's list [pdf: migration p5]; the base value is [assumed].
- `priority` (0 to 255), `channel`, `guid`, `interpolate`, `precision`, `export`, `bitfield` (on paramlists) and
  `color`: no source explains them. `gaugeDiv` and `tick` are gauge scale steps [assumed].
- **`group`** is a comma list of Text Log group names; a `!` prefix (for example `RPM`: `Basic, !Launch control, ...`)
  has no documented meaning. `<logGroups>` are the Graph Log channel groups (for example "Engine basic", "Sensors
  status"), with membership by symbol name, so one channel sits in several groups. Two items name no symbol
  (`internalMAPVoltage`, `Gear`) and the symbol `internalMapVoltage` is in no group [logdef: Engine basic].
- Each preset names symbols; 38 entries in 7 presets name nothing in `<variables>` (for example Boost `boost`,
  Idle `ignAngle`, Rev. matching empty names) [logdef: Cruise control].

## 9. Which definition a log needs

- The log file has no readable version string in its first 12 bytes (section 11). The channel `fwVersion` ("Firmware
  version") carries the firmware: "3.xx, with xx the value in the channel" [logdef: fwVersion; help:
  MiscElements#log_Other]. Which definition the client then opens is not documented; the client folder holds
  `version3_000` to `version3_061` plus `version2_156` [client: XML/Log/version2_156.xml] (byte-identical to the V2
  client's `version2_156.xml`), the V2 client holds `version2_000` to `version2_175`, the Classic client `version0_256`
  to `version1_227` (218 files).
- A log needs the definition of the firmware that wrote it, because the frame is a plain concatenation: one added or
  removed channel moves every channel after it. V2 2.068 changed the log format so that older clients cannot open the
  file [pdf: changelog2 p19]. Data Master 2025.1 added V3 logs, 2025.5 "from 3.057", 2026.3 "from 3.064 or later"
  [pdf: datamaster-changelog p1, p3, p5]; see shared-data-master.md.

## 10. Data Master `log.xml` versus the client definition

Same schema, not same content. Compared by symbol name [dm: Xml/EMU_BLACK_V3/log.xml, Xml/EMU_BLACK/log.xml,
Xml/EMU/log.xml]:

| Data Master file | Compared with | Result |
| --- | --- | --- |
| `EMU_BLACK_V3` 581 symbols | 3_061, 564 | 18 only in DM: `lamikTCUFlags2`, `lamikTCUFlags`, `fuelRevLimitCorr`, `idleRPMError`, `edlVersion`, `engineNoiseCyl1` to `8`, `brakePressure`, `brakePressureSensorStatus`, `canNumFree11bitsIds`, `reserved8`, `canNumFree29bitsIds`; 1 only in the client: `unused22`; `mainRelayStatus` is `word:1` in DM and `ubyte:1` in the client; common symbols keep their order; paramlists `lamikTCUFlagsPL`, `lamikTCUFlags2PL` added; `injCutSrc2` gets 5=Engine kill, `sparkCutSrc` gets 13=Engine kill |
| `EMU_BLACK` 384 | 2_175, 384 | same count; DM has `reserved1`, `reserved2`, `reserved8`, client has `airFlow`, `dsgTorqueReductionRequest`, `dsgLoad`; `egoCorrection` userName differs |
| `EMU` 207 | 1_227, 208 | DM has `reserved1b`; client has `btSwitches`, `edlVersion`; `fcProbability` storage differs |

- The DM V3 file is newer than the 3.061 client (its extra channels are firmware additions) and is **not frame
  compatible** with 3_061: inserts at positions 478, 563 and 565 to 580, and `unused22` missing, shift offsets
  (plain size 700 against 680 bytes, `percent7` counted as 1). The DM version it matches is not documented.
- DM-only attributes: `blackOnly` (25 symbols); `channel` differs on 45 symbols [dm: Xml/EMU_BLACK_V3/log.xml].

## 11. The two sample `.emublog` files

`datamaster-sample/EXAMPLES/Drag/Drag.emublog` and `Dyno/Dyno.emublog` (V2). Verified by decompressing:

- gzip stream. Inflated: 4,252,876 bytes (Drag) and 5,144,844 bytes (Dyno) [sample: Drag.emublog, Dyno.emublog].
- Header 12 bytes, little endian: `82 60 44 22` (magic), uint32 `5`, uint32 frame count (Drag 13,808; Dyno 16,704). Then
  fixed frames of **308 bytes**: (4,252,876 - 12) / 308 = 13,808 exactly, and the same for Dyno.
- The first word of each frame is `frameStamp`; it rises by 1 per frame, except one jump per file (Drag +54341, Dyno
  +22881 modulo 65536). At 25 Hz (V2 fixed rate [pdf: migration p5]) the logs last 552 s and 668 s, and the jump marks a
  gap (ECU restart or appended segment) [assumed].
- The first 80 symbols of `version2_004.xml` laid out with plain storage sizes give sane values (frameStamp, RPM, MAP,
  TPS, IAT, Batt 498 / 37 = 13.5 V, wboLambda raw 126 / 128, idleTarget 1000).
- **No shipped V2 definition has a plain size of 308.** `version2_000` to `002` = 242, `003` = 268, `004` to `007` =
  312, `021` to `025` = 352, `2_156` and `2_175` = 432 (counting every `ubyte:N` as one byte, `percent7` as one). A model
  that packs consecutive `ubyte:N` fields into bytes gives 255 for 2_003 to 2_081 and 291 for 2_116 onwards; none is 308.
  The fitting definition was not found; do not assume 2_175 for these files. Decoding them needs the right layout first.

## 12. Untested

No `.emublog3`, `.emulog`, CSV or EDL-1 file (`.bg3`, `.bgg`, `.bgc`) exists locally. Everything on those formats in
this skill comes from definitions and documents, not from a file. The decoder script has only seen the two V2 samples.

## V2 and Classic differences

- File names `.emublog` (V2) and `.emulog` (Classic); the V2 Graph Log help still prints `*.emulog` in its toolbar
  table [help2: graphLog.html; help1: graphLog.html]. V2 and Classic show at most 8 channels at once, all are recorded
  [help2: graphLog.html].
- V2 and Classic definitions have no `<logGroups>`; V2 has 12 presets and Classic 8 (V3 16). Missing in V2: ALS, Short term
  trim, Knock, Cruise control; Classic has only Fuel, Ignition, DBW, Boost, VVT, Idle, Launch control, WBO [logdef2: Fuel;
  logdef1: Fuel].
- V2 logs all channels at a fixed 25 Hz [pdf: migration p5]. Classic rate is not documented.
- Classic Graph Log has a Conditional logging button [help1: graphLog.html]; the V2 help text does not list it
  [help2: graphLog.html].
- Per-channel descriptions exist in `logChannels.html`, byte-identical in the V2 and Classic help [help2:
  logChannels.html; help1: logChannels.html].
- The EDL file in Classic is `.bgc` (section 5). Classic EDL logs gained the proper time with "Display System Time" in
  1.216 [pdf: changelog1 p2].
- Counts, renamed channels, scaling and state-text differences: [log-channels-2.md](log-channels-2.md).

## Flaws to look for

- A `.emublog` whose size minus 12 is not a multiple of the definition's frame size, or whose header frame count
  disagrees with that quotient: wrong definition or truncated copy (section 11).
- A V3 log from firmware 3.064 or later decoded with the 3_061 definition: channels after the first inserted symbol are
  shifted, values look random (section 10).
- `frameStamp` not rising by one between frames: dropped frames, ECU reset or appended segments; check
  `ecuResetCause` and `Was reset` (flags1) before trusting time-based maths [logdef: ecuResetCause, flags1].
- A V2 log (fixed 25 Hz) compared with V3 logs at 50 to 250 Hz for RPM or analog inputs: the samples are coarser by design.
- PWM output states read from `injOutputs` or `auxOutputs`: sampled at 25 Hz, duty cannot be read from them.
- Conclusions from a CSV that was exported "Only visible" while the question needs another channel.
- EDL logs without `Set EDL-1 datalogger time` done once: the logger clock may be unset (section 4, assumed).
- Autosave on and no `SL` / saved file: the log in memory is the only copy until it is saved (section 2).

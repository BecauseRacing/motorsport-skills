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
- 11. The `.emublog` container and the fitted layout
- 12. Status of each format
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

- The client creates a sub-folder named after the device in `My Documents / EMU_BLACK_V3`; configurations, projects
  and logs of that device are stored there [pdf: guide3 p6]. `quicksave` inside it holds the working copies made by F2
  (Make permanent) [pdf: guide3 p6].
- Changing a parameter sends it to the ECU at once but stores it only in a temporary copy of the project until Make
  permanent is used [pdf: guide3 p6]. A log does not contain the project; the project holds the settings and the log
  the channels, so send both [pdf: howto-files p2].

## 2. Graph Log in the V3 client

Open it from the tree (Log / Graph 1), the toolbar icon, or Tools / Loggraph (F6, V3 only) [pdf: howto-files p3;
guide3 p47].

- **What is recorded.** The ECU streams every channel continuously; the window shows only the channels chosen in its
  tabs, but all of them are recorded and can be shown later [pdf: guide3 p47; howto-files p2]. Reading "all
  channels" as every channel of the log definition, not only the visible ones, is [assumed].
- **Data is temporary until saved.** Samples live in PC memory; a log that is not saved by hand is lost [pdf:
  howto-files p2]. General Options has Auto save logs (automatic saving to the hard drive); the status bar shows `SL`
  while an auto save is running [pdf: guide3 p51, p19]. The file name pattern of auto saved logs is not documented.
- **Log frequency.** Each channel has a fixed rate, shown next to its name in the channel list [pdf: guide3 p47]. The
  top rate is contradicted: guide3 p47 and help `MiscElements#log_Graph_1` give 25, 50, 100 or 200 Hz; the migration
  guide, help `Sensorsandinputs#Analoginputs` and `Sensorsandinputs#VSSandGearbox/Gearpositionsensor` give 250 Hz for
  Analog 4 [pdf: guide3 p47, migration p5; help: MiscElements#log_Graph_1, Sensorsandinputs#Analoginputs,
  Sensorsandinputs#VSSandGearbox/Gearpositionsensor]. `logFreqMult` 10 on `analogIn4` with a 25 Hz base (section 8)
  also gives 250 Hz [logdef: analogIn4]. The sample count of a V3 log of known length would settle it. The migration
  guide also says V2 logged all channels at 25 Hz and V3 logs RPM, MAP, TPS, PPS and some others at 50 Hz, Analog 1,
  2, 3, 5, 6 at 100 Hz [pdf: migration p5]. The INJ and AUX output state channels are logged at 25 Hz, so PWM activity
  in them is not resolved [help: MiscElements#log_Outputs].
- **Tabs.** 12 independent tabs with their own names and channels; a chart shows at most two channels (left and right
  axis) [pdf: guide3 p47, p49].
- **Toolbar** [pdf: guide3 p47-48]: Save log, Open log (also opens logs recorded by the EDL device), Append log (adds
  a file to the log in memory), Export to CSV, zoom controls, Clear log, Pause / Resume, Logged parameters (Select
  logged parameters), Log presets, Channels config, Log condition (opens the Conditional log window), cursor read-outs
  C, S, L.
- **Pause** only stops the display. The ECU keeps sending and the paused span is drawn on resume [pdf: guide3 p48].
  With General Options "Stop logging when paused" disabled, recording continues in the background [pdf: guide3 p51].
- **Markers.** Key `M` places a flag marker (red dot on the time axis) at the current moment, only while logging is
  active [pdf: guide3 p51]. The log definition also has a bitfield block `flags1` (`Was reset` = 1, `Fuel cut` = 2)
  [logdef: flags1]; where it sits in the file and how the client uses it are not documented.
- **Context menu** [pdf: guide3 p49]: Set log channel, Setup channel, Change preset, Zoom, Crop to selection (the
  cropped log can be saved), line style, Hide, Create dyno graph (needs a selection).
- **Channel config** [pdf: guide3 p50]: min, max, redline, condition (Greater / Lower), enable alarm, alarm value,
  autoscale. The Log definition carries defaults for these as `gaugeMin`, `gaugeMax`, `redStart`, `alarm`, `alarmCond`
  (`gt`, `lt`) [logdef: RPM, Batt]. The mapping is by name only [assumed].
- **Log presets**: user-editable channel layouts (rename, reorder, delete, restore) [pdf: guide3 p48, p50]. The
  shipped ones are the 16 `<preset>` blocks of the definition: ALS, Short term trim, Fuel, Ignition, DBW, Knock,
  Boost, VVT, Idle, Launch control, WBO, Traction control, AutoTrans, Rev. matching, Engine torque, Cruise control
  [logdef: Cruise control].
- **Conditional logging**: only the icon, the status bar flag `CL` and the V3 "Log condition" button are mentioned;
  what the condition can be is not documented in the guide, the help or the V2 / Classic help [pdf: guide3 p19, p48].
- **Scope** (trigger waveforms) is a separate window and file, see [trigger-tools.md](trigger-tools.md). In V3 scope is always
  enabled and also shows ignition and injection output signals [pdf: howto-files p4-5].

## 3. Text Log, Logbook, status bar

- **Text Log** (Tree view, per group): a table of channel, value, unit, grouped by function (for example Idle
  control). It shows live data when the cursor is outside the Graph Log and values at the Graph Log cursor, in
  italics, when the cursor is on a log point. Right-click Add to Custom puts a channel in one of three Custom lists
  (Custom 1 to 3), which can be reordered [pdf: guide3 p57-58]. The Text Log groups correspond to the `group`
  attribute of the Log definition [assumed] (see [log-channels.md](log-channels.md)).
- **Logbook** (Tools / Logbook, toolbar): selected values kept in the ECU's internal flash, independent of the
  project: maximum RPM, MAP, CLT, IAT, EGT, VSS, time on full throttle, error codes since last reset, watchdog reset
  count, WBO calibration value, date of the last Make permanent [pdf: guide3 p70, p9, p45]. Useful after an engine
  failure [pdf: guide3 p70]. It holds maxima and counters, not time series.
- **Status bar** flags `CL` (conditional logging enabled) and `SL` (auto save log in progress) [pdf: guide3 p19]. The
  bar also shows the check engine code (CEL) and engine protection code (EP) lists [pdf: guide3 p18]; the same texts
  are the enums `checkEngine` and `engineProtection` of the log definition [enum: checkEngine, engineProtection].

## 4. Logging to the PC versus the EDL-1 logger

- The EMU Black has no logging memory for time series. Its spec lists "real time logging to PC, logging to the SD card
  with external logger EDL-1" [pdf: manual-black p5]. The only internal store found is the Logbook (section 3).
- The EDL-1 records "all channels available when logging to a PC", over a serial link, on an SDHC card; it is not
  compatible with EMU PRO [pdf: edl1 p3]. Enable it in `CAN, Serial / Serial`, `Device` (manual: "Ecumaster logger"
  [pdf: edl1 p6]; option text per line: [shared-can-io.md](shared-can-io.md) section 9). A new file starts each time either device is power cycled [pdf: edl1 p5]. Files go in one
  folder per date and only the SD card moves them to a PC [pdf: edl1 p5-6]. Recording time per GB: V3 20 h, V2 35 h,
  Classic 40 h [pdf: edl1 p6]; the same manual also says about 11 h per GB without naming a line [pdf: edl1 p3]. Card
  and wiring in [shared-can-io.md](shared-can-io.md).
- V3 makes the link two-way (Rx and Tx both wired): the log gets EDL status channels `edlIsConnected`,
  `edlSDCardState`, `edlBTState`, `edlWriteBlockErrors`, `edlReadBlockErrors` [pdf: migration p5; logdef:
  edlIsConnected, edlSDCardState, edlBTState, edlWriteBlockErrors, edlReadBlockErrors]. They are valid only with both
  Tx and Rx connected; the two error counters stop at 255 [help: MiscElements#log_EDL]. `edlSDCardState`: 0=No card,
  1=Mounting, 2=Idle, 3=Recording, 4=Card error; `edlBTState`: 0=Not connected, 1=Initialisation, 2=Working, 3=Error
  [enum: edlSDCardState, edlBTState].
- The EDL-1 has a battery-backed real-time clock [pdf: edl1 p3, p8]. Tools / Set EDL-1 datalogger time copies the PC
  clock to it [pdf: guide3 p70; edl1 p8]. V2 2.123 fixed EDL logs showing the right time when "Display system time" is
  on [pdf: changelog2 p8].
- Open an EDL file with Graph Log / Open log; on V2 and Classic also Files / Import log / Ecumaster log [pdf: edl1 p6;
  guide3 p47]. V2 added opening EDL-1 files in 2.027 and in the Open log function in 2.047b [pdf: changelog2 p21,
  p25]; the EDL-1 protocol V2 (needs EDL firmware 1.08) came in 2.083 [pdf: changelog2 p16].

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
  documented; the icon is the only path. If a range is selected, only that range is written. The window has Export
  (Only visible or All channels), Frequency, and an estimated size; about 5 MB per minute of logging. Channels whose
  native rate is at or above the chosen frequency (RPM, analog inputs) are written at that rate, all others at 25 Hz
  [pdf: guide3 p50-51]. The help lists 50 Hz and 100 Hz as the frequency options [help: MiscElements#log_Graph_1].
  Separator and decimal character options are not documented for the client.
- **V2:** exports visible channels; the limit rose from 8 to 16 channels in 2.084; a CSV export bug was fixed in 2.109
  [pdf: changelog2 p16, p11]. **Classic:** exports visible channels, separator `;` [pdf: changelog1 p17;
  manual-classic p27].
- **Data Master:** Export to CSV in Graph Log, same-as-channel or one fixed frequency (1, 5, 10, 25, 50, 100, 125, 250
  or 500 Hz), interpolation, system or fixed separators, and a command-line batch export; details in
  [shared-data-master.md](shared-data-master.md) [pdf: datamaster p41, p68-69; datamaster-export p2-3]. It reads
  `.emublog` and V3 logs [pdf: datamaster-changelog p1, p3, p5].
- To give `emublack_log.py` a log it cannot decode (EDL-1, or a `.emublog3` / `.emulog` that does not fit,
  section 12), export it to CSV. Whether the header holds display names or symbol names is not documented; the
  reader matches both, and its CSV reading is untested.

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

- **Frame order and packing.** Not documented. The two V2 samples fit this layout (section 11): the `<symbol>`
  elements in XML order, the `<paramlist>` elements between them taking no space, little endian; consecutive bit
  fields (`ubyte:N`, `word:N`, `percent7` as 7 bits) of one base storage share a byte or word, low bits first. For V3
  and Classic the same layout is [assumed]: no sample exists.
- **Symbol attributes** present in 3_061 [logdef: frameStamp, analogIn4, tpsVoltage]: `name` (all), `storage`, `type`,
  `divider`, `unit`, `group`, `guid` (564 each), `gauge` (561), `color` (560), `userName` (554), `gaugeMin`/`gaugeMax`
  (473/474), `priority` (461), `tick` (429), `gaugeDiv`/`interpolate` (79), `offset` (64), `channel` (44),
  `logFreqMult` (26), `precision` (21), `alarm`/`alarmCond` (20), `redStart` (19), `maxLimit` (7), `minLimit` (4),
  `gaugeDive` (2, vendor typo).
- `storage`: `ubyte`, `sbyte`, `word`, `sword`, `percent7`, and `ubyte:N` (N = 1 to 5), `word:N` (N = 3, 4, 10, 12)
  [logdef: canEGT1, effectiveFuelPressure]. `ubyte`, `sbyte` take 1 byte, `word`, `sword` 2, `:N` is a bit width,
  `percent7` 7 bits (fitted on the V2 samples). Packed that way a frame is **436 bytes for 3_061, 291 for 2_175, 256
  for Classic 1_227**; counting every field as whole bytes would give 680, 432 and 256.
- `type`: `value`, `bool`, or `paramList:<name>` (state, text from the `<paramlist>` of that name) [logdef:
  lcSparkCut, tcStatus]. Scaling is not documented. The reading displayed = raw / `divider` + `offset`, with a
  negative divider multiplying (as in the project definition), fits the gauge ranges the definition gives: `Warmup`
  ubyte, offset -100, gauge -100 to 155; `revMatchTargetRPM` ubyte, divider -100, gauge to 15000 rpm; `engineTorqueNm`
  ubyte, divider -5, gauge to 1250 Nm [logdef: Warmup, revMatchTargetRPM, engineTorqueNm]. On the V2 samples (fitted
  layout) `lambdaErrorMult` (sbyte, divider 200, offset 1) reads 0.93 to 1.03 (5th to 95th percentile) in steady rows
  [sample: Dyno.emublog; logdef2: lambdaErrorMult], which supports the rule for V2. It stays [assumed]. V3
  `shorTermTrim` (word, divider 16, offset -1600) reads either raw / 16 - 1600 or (raw - 1600) / 16; only a V3 log
  settles which [logdef: shorTermTrim].
- `logFreqMult`: absent = 25 Hz. Present on 26 channels: `analogIn4` 10, `analogIn1,2,3,5,6` 4, 15 channels with 2
  (`RPM`, `MAP`, `TPS`, `PPS`, `TPSRate`, `tpsVoltage`, `ppsVoltage`, `tpsCheckError`, `ppsCheckError`, `dbwOutputDC`,
  `dbwTarget`, `IgnAngle`, `camSyncPrimTooth`, `cpuLoad`, `riADC`), `gearShiftState`, `gearShiftTorqueReduction`,
  `paddleShiftStates` 4, `knockLevel`, `engineNoise` 1 [logdef: analogIn4, RPM, knockLevel]. With a 25 Hz base
  [assumed] this gives 250, 100 and 50 Hz, as the migration guide lists [pdf: migration p5]; the top rate is
  contradicted (section 2).
- `bitfield="1"` on a `<paramlist>` (15 lists in 3_061, for example `checkEngine`, `injCutSrc`, `sparkCutSrc`) marks a
  bit set: value 0 = none, option N = bit 2^(N-1), several at once. The V3 help prints these masks for 14 of the 15
  lists (all but the unused `muxSwitch`), for example Fuel cut source 1 Overrun 8192 (option 14) [help: Functions#Fn1;
  enum: injCutSrc]. Lists of channels: [log-channels-2.md](log-channels-2.md).
- `priority` (0 to 255), `channel`, `guid`, `interpolate`, `precision`, `export` (on paramlists) and `color`: no
  source explains them. `gaugeDiv` and `tick` are gauge scale steps [assumed].
- **`group`** is a comma list of Text Log group names; a `!` prefix (for example `RPM`: `Basic, !Launch control, ...`)
  has no documented meaning. `<logGroups>` are the Graph Log channel groups (for example "Engine basic", "Sensors
  status"), with membership by symbol name, so one channel sits in several groups. Two items name no symbol
  (`internalMAPVoltage`, `Gear`) and the symbol `internalMapVoltage` is in no group [logdef: Engine basic].
- Each preset names symbols; 38 entries in 7 presets name nothing in `<variables>` (for example Boost `boost`, Idle
  `ignAngle`, Rev. matching empty names) [logdef: Cruise control].

## 9. Which definition a log needs

- The firmware version is not in the file header (section 11). V3 logs have the channel `fwVersion` ("Firmware
  version"): "3.xx, with xx the value in the channel" [logdef: fwVersion; help: MiscElements#log_Other]; V2 and Classic
  logs have no such channel. Which definition the client then opens is not documented. The client folder holds
  `version3_000` to `version3_061` plus `version2_156` [client: XML/Log/version2_156.xml] (byte-identical to the V2
  client's `version2_156.xml`); the V2 client holds `version2_000` to `version2_175`; the Classic client holds
  `version0_256` to `version1_227` (218 files).
- A log needs the definition of the firmware that wrote it: the channels sit in definition order (fitted, section
  11), so one added or removed channel moves every channel after it. On the samples, every definition from 2.108 to 2.175 fits, so give
  the reader the project the log was recorded with. V2 2.068 changed the log format so that older
  clients cannot open the file [pdf: changelog2 p19]. Data Master 2025.1 added V3 logs, 2025.5 "from 3.057", 2026.3
  "from 3.064 or later" [pdf: datamaster-changelog p1, p3, p5]; see shared-data-master.md.

## 10. Data Master `log.xml` versus the client definition

Same schema, not same content. Compared by symbol name [dm: Xml/EMU_BLACK_V3/log.xml, Xml/EMU_BLACK/log.xml,
Xml/EMU/log.xml]:

| Data Master file | Compared with | Result |
| --- | --- | --- |
| `EMU_BLACK_V3` 581 symbols | 3_061, 564 | 18 only in DM: `lamikTCUFlags2`, `lamikTCUFlags`, `fuelRevLimitCorr`, `idleRPMError`, `edlVersion`, `engineNoiseCyl1` to `8`, `brakePressure`, `brakePressureSensorStatus`, `canNumFree11bitsIds`, `reserved8`, `canNumFree29bitsIds`; 1 only in the client: `unused22`; `mainRelayStatus` is `word:1` in DM and `ubyte:1` in the client; `tablesSet` is `paramList:tblSet` in DM, `value` in the client; common symbols keep their order; paramlists `lamikTCUFlagsPL`, `lamikTCUFlags2PL` added; `injCutSrc2` gets 5=Engine kill, `sparkCutSrc` gets 13=Engine kill |
| `EMU_BLACK` 384 | 2_175, 384 | same count; DM has `reserved1`, `reserved2`, `reserved8`, client has `airFlow`, `dsgTorqueReductionRequest`, `dsgLoad`; userNames of `egoCorrection`, `fuelCorrEGO`, `reserved3` differ |
| `EMU` 207 | 1_227, 208 | DM has `reserved1b`; client has `btSwitches`, `edlVersion`; `fcProbability` is `ubyte` /1 in DM, `percent7` /2 in the client; `reserved2` storage differs; `channel` differs on 17 |

- The DM V3 file looks newer than the 3.061 client (extra channels) [assumed] and is **not frame compatible** with
  3_061: inserts at positions 478, 563 and 565 to 580 and the missing `unused22` shift offsets (packed frame 452 against
  436 bytes). The DM version it matches is not documented.
- DM-only attributes: `blackOnly` (25 symbols); `channel` differs on 45 symbols [dm: Xml/EMU_BLACK_V3/log.xml].
- Data Master 2026.3 added "Bitfield support for EMU Black / Classic logs" [pdf: datamaster-changelog p1]; older Data
  Master versions may show bit-set channels such as `cel` as plain numbers [assumed].

## 11. The `.emublog` container and the fitted layout

`datamaster-sample/EXAMPLES/Drag/Drag.emublog` and `Dyno/Dyno.emublog` (V2) are the only log samples. What
`emublack_log.py info` finds in them [sample: Drag.emublog, Dyno.emublog]:

- gzip stream. Inflated: 4,252,876 bytes (Drag) and 5,144,844 bytes (Dyno).
- Header 12 bytes, little endian: `82 60 44 22` (magic), uint32 `5`, uint32 frame count (Drag 13,808; Dyno 16,704).
  Then fixed frames of **308 bytes**: (4,252,876 - 12) / 308 = 13,808 exactly, and the same for Dyno. The firmware
  version is nowhere in the file.
- **Fitted, not documented.** The 2_175 definition packed as in section 8 covers 291 bytes. Bytes 291 to 303 are 0 in
  every frame; bytes 304 to 305 are a counter that rises once per 25.15 frames (read as seconds at 25 Hz [assumed]);
  bytes 306 to 307 are a constant `00 01`, meaning unknown. 17 bytes per frame are outside the definition, so the
  decode is "fitted, partial". Without bit-field packing no V2 definition fits.
- **Definition.** 68 of the 176 V2 Log definitions, 2.108 to 2.175, pass the size rule and the plausibility checks;
  the data cannot tell them apart. The reader uses the newest unless the project or version is given.
- **Evidence.** `frameStamp` rises by 1 per frame; RPM 0 to 6531 (Dyno) and 666 to 7230 (Drag); battery 13.4 to
  14.5 V (5th to 95th percentile); CLT 75 to 87 °C; in steady rows of Dyno `wboLambda` averages 0.78 against
  `lambdaTarget` 0.79; `fuelUsed` restarts from 0 at the frame-stamp jump.
- **Length and restarts.** Drag 1023.4 s, Dyno 1214.1 s at 25 Hz [pdf: migration p5]. Each file has one `frameStamp`
  jump (Drag 717 s, Dyno 1072 s). Both are ECU restarts: `wasReset` steps to 10 and counts down, and after the Dyno
  jump `EMUState` runs INACTIVE, CRANKING, AFTERSTART, RUNNING; Drag goes from RUNNING straight to AFTERSTART (engine
  still turning).
- **Limits.** Fitted on two files from one family of V2 definitions; channels that never change in the samples are
  not checked by the fit.

## 12. Status of each format

| File | `emublack_log.py` |
| --- | --- |
| `.emublog` (V2) | tested on the two samples; layout fitted, decode partial (section 11) |
| `.emublog3` (V3), `.emulog` (Classic) | untested, no sample: decoded with the same rule only if the file fits it, else refused |
| `.bgc`, `.bg3`, `.bgg` (EDL-1) | refused: no format description and no sample; export CSV from the client or Data Master |
| CSV (client or Data Master) | untested, no sample; separator, decimal mark, header and time column are guessed and printed |

Commands: `info` (container, definition choice, evidence, assumptions; run it first), `match` (log against project),
`channels`, `stats`, `show`, `events`, `clipped`, `ve`, `decode` (a state or bit value), `export` (to CSV).

## V2 and Classic differences

- File names `.emublog` (V2) and `.emulog` (Classic); the V2 Graph Log help still prints `*.emulog` in its toolbar
  table [help2: graphLog.html; help1: graphLog.html]. V2 and Classic show at most 8 channels at once, all are recorded
  [help2: graphLog.html].
- V2 and Classic definitions have no `<logGroups>`; V2 has 12 presets and Classic 8 (V3 16). Missing in V2: ALS, Short
  term trim, Knock, Cruise control; Classic has only Fuel, Ignition, DBW, Boost, VVT, Idle, Launch control, WBO
  [logdef2: Fuel; logdef1: Fuel].
- V2 logs all channels at a fixed 25 Hz [pdf: migration p5]. Classic rate is not documented.
- Classic Graph Log has a Conditional logging button [help1: graphLog.html]; the V2 help text does not list it [help2:
  graphLog.html].
- Per-channel descriptions exist in `logChannels.html`, byte-identical in the V2 and Classic help [help2:
  logChannels.html; help1: logChannels.html].
- The EDL file in Classic is `.bgc` (section 5). Classic EDL logs gained the proper time with "Display System Time" in
  1.216 [pdf: changelog1 p2].
- Counts, renamed channels, scaling and state-text differences: [log-channels-2.md](log-channels-2.md).

## Flaws to look for

- A `.emublog` whose inflated size minus 12 is not the header frame count times a whole frame size: truncated or not
  this container (section 11). A frame shorter than the packed definition: wrong definition.
- A V3 log from firmware 3.064 or later decoded with the 3_061 definition: channels after the first inserted symbol
  are shifted, values look random (section 10).
- `frameStamp` not rising by one between frames: dropped frames, ECU reset or appended segments. `wasReset` (ECU
  Reset) jumps to 20 at each power-on or reset and counts down to 0 per the V3 help, and `ecuResetCause` gives the
  reason [help: MiscElements#log_Enginebasic, MiscElements#log_ECU; logdef: wasReset, ecuResetCause]; in the V2
  samples it steps to 10 [sample: Dyno.emublog] (section 11).
- V2 `wboLambda` flat at 1.9922 (ubyte /128, storage end) during overrun fuel cut: free air, not a mixture reading
  [logdef2: wboLambda; sample: Dyno.emublog].
- A V2 log (fixed 25 Hz) compared with a V3 log for RPM or analog inputs: V3 samples these at 50 Hz or more (top rate
  200 or 250 Hz, section 2), so V2 traces are coarser by design.
- PWM output states read from `injOutputs` or `auxOutputs`: sampled at 25 Hz, duty cannot be read from them.
- V3 `cel`, `engineProtection`, `injCutSrc`, `injCutSrc2`, `sparkCutSrc`, `ignError` read as one code: they are bit
  sets (section 8; V2 and Classic `ignError` is a plain list), so a value such as 8200 on Fuel cut source 1 is Rev
  limiter (8) plus Overrun (8192) [help: Functions#Fn1].
- EDL status channels (`edlIsConnected`, `edlSDCardState`, error counts) judged on an install with only Tx wired: they
  are valid only with Tx and Rx connected [help: MiscElements#log_EDL].
- Conclusions from a CSV that was exported "Only visible" while the question needs another channel.
- EDL file dates or times wrong: the logger clock was never set with Set EDL-1 datalogger time, or its backup battery
  is flat [assumed] (section 4).
- Auto save logs off and the log not saved by hand: the samples in PC memory are lost (section 2).

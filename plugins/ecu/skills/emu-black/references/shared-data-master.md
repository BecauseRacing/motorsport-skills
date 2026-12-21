# ECUMaster shared: Data Master

Citations: see [sources.md](sources.md). No marker means [assumed].

Shared file: identical in every ECUMaster skill of this repository. It describes ECUMaster products in general, not one ECU.

Contents (read only the section you need):

- 1. What it is, version, install folder
- 2. File types
- 3. Projects, loading logs, packing
- 4. Desktops and `.dmlayout`
- 5. Channel names and aliases
- 6. Math channels and `.dmmath`
- 7. Reports and bookmarks
- 8. CSV export from the GUI
- 9. Command-line export
- 10. Laps, track map, reference track
- 11. Video
- 12. Panels useful for calibration work
- 13. Changelog items that affect files
- 14. Not documented, untested
- Flaws to look for

PDF keys used here: `datamaster` (DataMasterManual, document 2026.4), `datamaster-changelog`, `datamaster-export`
(How-to_Automate_Log_Export_in_Data_Master), `guide`, `howto-usblog`, `changelog` (EMU PRO), `adu` (adu_manual_en),
`pmu` (PMU_Manual), `pmu-changelog` (PMU_ChangeLog_122_3), `adu-changelog` (ADU_ChangeLog_120_2_2), `edl1`
(EDL1_Manual), `guide3` (EMU_BLACK_V3_Software_Guide). `[client: ...]` here means a file of the Data Master install, path relative to its `app/` folder.

## 1. What it is, version, install folder

- PC log analysis program for ECUMaster logging devices: ADU, PMU, EMU PRO, EMU Black, EMU Classic, EDL1
  [pdf: datamaster p4]. The EMU PRO guide names it as the free analysis tool for EMU PRO logs [pdf: guide p143].
- Manual 2026.4 is for software 2026.4 or later, published 27 November 2026 [pdf: datamaster p1].
- User-defined channels of a log load without the device project file [pdf: datamaster p4].
- Two modes: the GUI, and a command-line mode that exports logs to CSV without opening the GUI
  [pdf: datamaster p4, p68].
- The install folder examined for this file holds `DATA_MASTER.exe`, `Xml/defaultMath.dmmath`,
  `Xml/colourBehaviour.xml`, one `log.xml` per device folder (`Xml/EMU`, `Xml/EMU_BLACK`, `Xml/EMU_BLACK_V3`,
  `Xml/PRO/log`), four default layouts in `Xml/PRO`, `Resources/Satellite/` (track images plus `Tracks.xml`) and
  `Documentation/Help/Manual.chm` [client: Xml, Resources/Satellite/Tracks.xml]. Beside it was a user documents folder
  `DATA_MASTER/` with `EXAMPLES/`, `PROJECTS/` and `TRACKS/` (holding `poznan.adureftrack`).
- `Xml/PRO/log/log.xml` (`<log version="68">`) has an empty `<frameData>`, a units table (section 6), CAN error
  counter names and an `ecu.errorFlags` list (`cltSensor` 0 to `fprError` 10) [client: Xml/PRO/log/log.xml]. The
  EMU PRO channel list itself is not in it, so Data Master takes EMU PRO channel names from the log file [assumed].

## 2. File types

| Extension | What | Written by | Source |
| --- | --- | --- | --- |
| `.emuprolog` | EMU PRO log on the USB drive root, split by time (default 1 h) | EMU PRO | [pdf: guide p140, p142] |
| `.adulog` | ADU log, USB drive or ADU client, same format both ways | ADU, ADU client | [pdf: adu p170] |
| `.pmulog` | PMU log; DL memory and PMU client use the same format | PMU DL, PMU client | [pdf: pmu p134] |
| `.emublog` | EMU Black log; the EMU Black V3 guide names it beside `.emublog3` | EMU Black client | [pdf: guide3 p73]; samples |
| `.emublog3` | EMU Black V3 log | EMU Black V3 client | [pdf: guide3 p6, p73] |
| `.emulog`, `.bgc` | EMU Classic logs | EMU Classic | [pdf: datamaster-changelog p13] |
| EDL1 log | the EDL-1 manual names no extension (`.bgc` above is the Classic one); EDL1 works with EMU Classic and Black only | EDL1 | [pdf: edl1 p3] |
| `.dmproj` | Data Master project (opens from the desktop) | Data Master | [pdf: datamaster-changelog p13] |
| `.dmarchive` | packed project: everything except videos | Data Master | [pdf: datamaster p6] |
| `.dmlayout` | exported desktops (tabs) | Data Master | [pdf: datamaster p11] |
| `.dmdata` | per-log bookmarks, manual lap split, excluded laps | Data Master | [pdf: datamaster p13, p49] |
| `.dmmath` | math file: channels, constants, aliases, groups | Data Master | [client: Xml/defaultMath.dmmath] |
| `.adureftrack` | reference track | ADU, Data Master | observed (`TRACKS/poznan.adureftrack`) |
| `.csv` | export, same base name as the log | Data Master | [pdf: datamaster p41, p69] |
| `.mp4 .mov .wmv .avi`, `.LRV` | video | camera | [pdf: datamaster p62; datamaster-changelog p9] |
| export config | made by the Auto Export Wizard; extension not documented | Data Master | [pdf: datamaster p68] |

- On EMU PRO, `.emuprolog` naming is `YYYYMMDD_HHmm_ss` from the ECU real-time clock; the EMU PRO guide and the USB
  how-to both print the pattern as `YYYYMMDD_HHmm_ss.adulog` and the example as `20250617_1458_32.emuprolog`
  [pdf: guide p142; howto-usblog p8]. PMU client downloads of DL memory go to `Logs\` with the same date pattern,
  `.pmulog` [pdf: pmu-changelog p25].
- Observed: `.emublog`, `.adulog` and `.adureftrack` samples are gzip streams; inside is binary, not text. The
  `.adulog` gzip header carries the original file name. No `.emuprolog`, `.pmulog`, `.dmproj` or `.csv` sample
  exists locally, so their inner layout is not known here; the emu-black skill's log reader decodes `.emublog` with a
  layout fitted on the two `.emublog` samples (not documented by ECUMaster).
- `.dmmath` and `.dmlayout` are plain XML (sections 4 and 6) [client: Xml/defaultMath.dmmath, Xml/PRO].
- Sample logs shipped with Data Master: `EXAMPLES/Circuit/Outing 1|2/*.adulog`, `EXAMPLES/Drag/Drag.emublog`,
  `EXAMPLES/Dyno/Dyno.emublog` (also in `DataMasterSampleData.zip` from the download page). None is an EMU PRO log.

## 3. Projects, loading logs, packing

- A project stores logs, videos, reference tracks, math channels and desktops, but holds logs and videos by path,
  not by content [pdf: datamaster p4]. Channel properties (colour, filtering) are saved in the project
  [pdf: datamaster-changelog p12].
- A log that cannot be found stays in the project marked Error and is retried at the next open
  [pdf: datamaster p12]. Exit saves the project [pdf: datamaster p8].
- Opening: desktops first, then logs one by one in the Loading logs window (status Waiting, In progress, Loaded,
  Error, Skipped); videos and reports run after all logs load. Cancel finishes the current log and skips the rest.
  Select an Error row to see the reason [pdf: datamaster p5, p6-7].
- Project types differ in default desktops and in how logs are split [pdf: datamaster p5-6]:

| Type | Split unit | Split method |
| --- | --- | --- |
| Circuit | Lap | start/finish: from ADU, a GPS point, `@SPEED`, or manual |
| Rally | Stage | start and finish: ADU hillclimb timing, two GPS points, or manual |
| Drag | Run | no GPS; start and finish from `@TPS` and `@SPEED`; sectors 60 ft, 330 ft, 1/8 mile, 1000 ft, 1/4 mile |
| Dyno | Pull | no GPS; split from `@TPS` |

- Pack project (Ctrl+Shift+P) writes `.dmarchive` with every project component except videos; the menu text says the
  logs used in the project go into it. On import the user picks the video files and the sync is restored
  [pdf: datamaster p6, p8]. Import project is Ctrl+Shift+I [pdf: datamaster p8].
- General Options: auto-sync video, auto-generate reference track, evaluate reports after loading, Graph Log label
  behaviour and width, mouse wheel zoom [pdf: datamaster p10].

## 4. Desktops and `.dmlayout`

- Desktops are tabs of panels; right-click a tab for New, Duplicate, Delete, Rename, Move. Desktops belong to the
  project and export to `.dmlayout` for use in another project (Desktops, Export/Import desktops template)
  [pdf: datamaster p8-9, p11].
- Panels: Bookmark Overview, Channel Report, GPS / Track map, Graph Log, Histogram, Log Manager, Run Chart,
  Scatter Plot, Table Builder, Table Report, Track Overlay, Video; any configured panel can be saved as Favourite
  [pdf: datamaster p2-3, p65].
- The default EMU PRO layouts are `Xml/PRO/programDefault{Circuit,Rally,Drag,Dyno}.dmlayout`, XML
  `<layout version="2.1">` with `<desktops>`, `<desktop name>`, `<window type>` and panel state as `s.*` attributes, a
  `<graphLog>` with `<tab>/<group>/<axis unit>/<graph id>`, `<graphColors>` and `<customLogGroupWindows>`
  [client: Xml/PRO/programDefaultDyno.dmlayout]. Graph ids are mostly aliases (`@RPM`, `@MAP`, `@TPS`, `@GEAR`,
  `@OIL_PRESSURE`; Circuit, Rally and Drag add `@SPEED`; Circuit and Rally add `@LAT_G`, `@LONG_G`,
  `math.CombinedG`, `cl.timeSlip`) [client: Xml/PRO/*.dmlayout].
- The Dyno layout's `customLogGroupWindow` lists EMU PRO channel ids with `|` as separator, for example
  `engine|rpm`, `sensors|map`, `ignition|angle`, `fuel|rail1|injPulseWidthCyl1`, `ecu|batteryVoltage`
  [client: Xml/PRO/programDefaultDyno.dmlayout]. The aliases in section 5 spell the same channels with `/`.

## 5. Channel names and aliases

- An alias is a placeholder that resolves to the first available channel of its list, up to five entries:
  Custom 1, Custom 2 (any source, including math channels), then ADU, EMU BLACK, EMU PRO slots. The EMU BLACK slot
  also takes EMU Classic and EDL channels. A device slot can only be edited while a log of that device is loaded
  [pdf: datamaster p20-21].
- Standard aliases live in group "default", cannot be deleted, and only Custom 1 and 2 are editable
  [pdf: datamaster p21]. Defining `@GPS_LATITUDE`, `@GPS_LONGITUDE` and `@SPEED` enables Lap Editor GPS mode and
  the reference track for non-ADU logs [pdf: datamaster p21; datamaster-changelog p6].
- `@SPEED` used as the distance source must be in km/h [pdf: datamaster p41].
- Default device channels per alias, as stored in `<alias>` text (semicolon list, first two fields empty = Custom
  slots) [client: Xml/defaultMath.dmmath]:

| Alias | ADU | EMU Black | EMU PRO |
| --- | --- | --- | --- |
| `@CLT` | `ecu.clt` | `CLT` | `sensors/clt` |
| `@IAT` | `ecu.iat` | `IAT` | `sensors/iat` |
| `@GEAR` | `ecu.gear` | `gear` | `sensors/gear` |
| `@KNOCK_LEVEL` | `ecu.knockLvl` | `knockLevel` | `knock/levelMax` |
| `@LAMBDA` | `ecu.lambda1` | `wboLambda` | `sensors/lambda1` |
| `@MAP` | `ecu.map` | `MAP` | `sensors/map` |
| `@BOOST` | `ecu.boost` | `math.CalculatedBoost` | `boost/pressure` |
| `@OIL_PRESSURE` | `ecu.oilPress` | `oilPressure` | `sensors/oilPress` |
| `@RPM` | `ecu.rpm` | `RPM` | `engine/rpm` |
| `@TPS` | `ecu.tps` | `TPS` | `sensors/tps1` |
| `@BRAKE` | `ecu.brakePress` | `brakeSwitch` | `sensors/brakePress` |
| `@LAT_G` | `adu.latG` | (none) | `sensors/accelerometer/latG` |
| `@LONG_G` | `adu.longG` | (none) | `sensors/accelerometer/longG` |
| `@GPS_LATITUDE` | `gps.latitude` | (none) | `sensors/gps/latitude` |
| `@GPS_LONGITUDE` | `gps.longitude` | (none) | `sensors/gps/longitude` |
| `@SPEED` | `ecu.speed`, `gps.speed` | `vssSpeed` | `sensors/vehicleSpeed` |

- Irregular rows in the file: `@SPEED` has six fields (two in the ADU position), `@LAT_G` has four (no empty Black
  field) [client: Xml/defaultMath.dmmath]. Whether Data Master maps fields by position or by device is not
  documented; the table follows channel naming.
- On EMU PRO 261.5 there is no channel `sensors/brakePress`: the brake pressure channels are `brakePressAvg`,
  `brakePressFront` and `brakePressRear` under `sensors` [def: sensors/brakePressAvg], so `@BRAKE` needs its Custom
  slot set for an EMU PRO log [assumed].
- The manual's oil example names the same three oil channels (ADU `ecu.oilPress`, EMU Black `oilPressure`,
  EMU PRO `sensors / oilPress`) [pdf: datamaster p22].
- Prefixes seen: `ecu.`, `adu.`, `gps.` (ADU), `math.` (math channels), `cl.` (`cl.timeSlip`, computed lap channel),
  `ttc.` (tyre temperature), `btc.` (brake temperature cameras) [client: Xml/defaultMath.dmmath, Xml/PRO/*.dmlayout;
  pdf: datamaster-changelog p3, p12]. GoPro metadata fills GoPro speed, latitude, longitude channels
  [pdf: datamaster p62].

## 6. Math channels and `.dmmath`

Maths Editor: F7 or Tools / Maths Editor; holds channels, constants, aliases, reports, in groups; import and export
of a math file [pdf: datamaster p16].

Channel fields: Name, Comment, Quantity, Unit, Decimal places, Frequency (rate at which it is calculated). The Unit
field is display only; to get a correct result unit, give the input unit in brackets [pdf: datamaster p17-18].

Syntax [pdf: datamaster p18]:

- Channel names in apostrophes: `'ecu.speed'`. Unit override in square brackets after the name:
  `'ecu.speed[km/h]'`. Function arguments in round brackets, separated by commas.
- Operators `+ - * / ^`; logic `and`, `or`, `not`; comparisons such as `>` appear in the manual example
  [pdf: datamaster p17, p19]. Usable inputs: logged channels, math channels, aliases, constants. The default file quotes
  aliases too: `integratePerLap('@TPS')` [client: Xml/defaultMath.dmmath].
- A Test formula button checks the expression [pdf: datamaster p17].

| Function | Behaviour per manual [pdf: datamaster p18-20] |
| --- | --- |
| `sin`, `cos`, `tan` | argument in degrees |
| `arcsin`, `arccos`, `arctan` | result in degrees; `arctan` may pick the wrong quadrant |
| `rad2deg`, `deg2rad` | angle conversion |
| `add`, `subtract`, `multiply`, `divide`, `pow` | same as the operators; `divide` returns 0 when y = 0 |
| `sqrt` | listed as `sqrt(x,y)`, returns the root of x; returns 0 for x < 0 |
| `abs`, `sign` | absolute value, sign |
| `and`, `or`, `not` | logic |
| `getTemperatureElement` | (tyre or brake temperature channel, index 1 to 16) |
| `derivative` | time derivative |
| `integratePerLap`, `integratePerFile` | rectangular time integral, reset each lap, each log |
| `integratePerTotal` | same, never reset; all three gain accuracy with higher frequency |
| `choose` | (condition, value if true, value if false); any positive condition counts as true |
| `smooth` | (value, number of samples), moving average |
| `gate` | (value, min, max), clamp |
| `timeShift` | (channel, shift in ms) |

- Constants: name, quantity, unit; used to keep one value in many formulas [pdf: datamaster p20].
- Unit names that exist (per quantity) are listed in `Xml/PRO/log/log.xml`, for example Pressure `kPa`, `bar`,
  `psi`, `mbar`; Gauge pressure `kPa g`, `bar g`, `psi g`; Temperature `°C`, `°F`, `K`; Velocity `km/h`, `m/s`,
  `mph`; Acceleration `m/s²`, `g`; Time `s`, `ms`, `us`; Mass flow `g/s`, `kg/h`; Volume flow `L/min`, `cm³/min`;
  Ignition advance `°BTDC`, `°ADV`; Ignition retard `°ATDC`, `°RTD`; Lambda `λ`; Ratio `%`
  [client: Xml/PRO/log/log.xml]. That these are the names accepted in brackets is [assumed]; the manual shows only
  `[km/h]` and the default file `[g]` [pdf: datamaster p19; client: Xml/defaultMath.dmmath].

`.dmmath` layout as seen in the default file [client: Xml/defaultMath.dmmath]:

```xml
<math version="1">
  <channels>
    <channel name="CalculatedBoost" isLocked="1" freq="25" decimal="-1" unit="" ...>
      gate('MAP' - 100, 0, 10000) /**/</channel>
  </channels>
  <constants><constant name="pi" value="3.14159..." unit="" isLocked="1"/></constants>
  <aliases><alias name="@MAP" isLocked="1">;;ecu.map;MAP;sensors/map;</alias></aliases>
  <groups><group name="default" channels="..." constants="pi," aliases="@CLT,..." isLocked="1"/></groups>
</math>
```

- Channel text is the formula, then `/**/`, then the comment (`TotalTPS` comment: time on throttle per lap).
- Default channels: `CombinedG` = `sqrt('adu.latG[g]'^2 + 'adu.longG[g]'^2)` at 25 Hz; `TotalTPS` =
  `integratePerLap('@TPS')`; `FirstFLTemp` = `getTemperatureElement('ttc.tireTempFL', 1)` at 5 Hz;
  `CalculatedBoost` = `gate('MAP' - 100, 0, 10000)`, which uses the EMU Black `MAP` name and feeds `@BOOST` for EMU
  Black. The file stores numbers such as `gaugeMin="0,000000"` with a comma decimal separator.

## 7. Reports and bookmarks

- A report has up to three conditions (channel, comparison Greater Than, Less Than, Greater Than or Equal To,
  Less Than or Equal To, Equal To, not Equal to, value) joined by And or Or; Name must not contain `.` `,` `/` `\`
  or space; Threshold [s] drops shorter events; Severity applies when a bookmark is moved to User
  [pdf: datamaster p22-23].
- Each hit creates a bookmark as long as the event. Report bookmarks are not saved; they vanish when the report
  is edited or deleted and on exit, unless moved to User [pdf: datamaster p22, p24, p33].
- Manual example: `@OIL_PRESSURE` Less than 2.2 And `@RPM` Greater than 3000, threshold 0.1 s
  [pdf: datamaster p24-26].
- User bookmarks: title up to 30 characters, text, severity Information, Warning, Error, start and end time,
  lap attachment [pdf: datamaster p48].
- User bookmarks and non-automatic lap splits go into `<logname>.dmdata` next to the log, written on clear,
  log delete, project save and exit. Renaming a log requires renaming its `.dmdata` too. The file is written on the
  drive the log was opened from [pdf: datamaster p49].

## 8. CSV export from the GUI

Graph Log toolbar, Export to CSV. Options [pdf: datamaster p41]:

| Option | Values |
| --- | --- |
| Export frequency | Same as channel (each channel at its own logged rate), or one rate for all |
| (fixed rates) | 1, 5, 10, 25, 50, 100, 125, 250, 500 Hz |
| Interpolate | when export rate exceeds a channel's rate, gaps are filled with the previous value or by interpolation |
| Separator Decimal / Column, `system / ";"` | decimal comma or dot per Windows settings, column separator semicolon |
| Separator Decimal / Column, `"." / ","` | decimal dot, column separator comma |
| Preview | Tables (grid view) or Raw output (file text) |

- Since 2023.5 all channels can be exported [pdf: datamaster-changelog p9]. Whether the GUI export writes all
  channels or only Graph Log channels is not stated on the manual page; the wizard (section 9) offers both.
- CSV layout (header rows, time column name and unit, unit row, enum text versus number, empty cells under
  Same as channel) is not documented, and no exported CSV was available to check. The manual says only that Raw
  output shows the contents of the resulting `.csv` [pdf: datamaster p41].
- A parser must accept both separator styles: with `system / ";"` on a European locale, numbers carry a comma.

## 9. Command-line export

Added in 2025.2 [pdf: datamaster-changelog p5]; documented in the manual appendix and a how-to
[pdf: datamaster p68-69; datamaster-export p2-3].

1. Make the configuration in the GUI: Graph Log, `...` (More Commands), Auto Export Wizard. Settings: open or create
   the file, Export Frequency, interpolation on or off, decimal separator, Attached maths file (stores the math
   channels and aliases loaded in the project at that moment; without it they are not exported), Export all
   channels or only the channels currently in the Graph Log [pdf: datamaster p68].
2. Run: `DATA_MASTER.exe -csv-export "<config_file_path>" "<log_files>"` [pdf: datamaster p69].

- Paths can be absolute or relative. `<log_files>` may be one file, `*` (all logs in the folder), `*.extension` (for
  example `*.adulog`), or a list of files. Config and log names must be in double quotes [pdf: datamaster p69].
- Output: one `.csv` per log, same name as the log; an existing file of that name is overwritten
  [pdf: datamaster p69].
- The export configuration file's extension and contents are shown only as a screenshot; not documented as text.
- The how-to says software 2025.3 or later; the changelog dates the feature 2025.2 [pdf: datamaster-export p1;
  datamaster-changelog p5].
- Running it on Linux, exit codes, and whether the column separator is set in the wizard (only the decimal separator
  is listed) are not documented.

## 10. Laps, track map, reference track

- Log Manager (side panel, Ctrl+L): laps with ID, No, Time (best green), Delta (yellow if over 3% from best);
  base lap red (Ctrl+B), compare lap white (Ctrl+C); exclude lap Ctrl+E; per-log include, exclude, reorder,
  delete [pdf: datamaster p12-13]. Lap names are the log letter plus a number (A1, B2) [pdf: datamaster p53].
- Lap Editor (F5): Graph Log mode (no reference track) with Remove lap start, Insert lap start, Move lap start,
  Move lap end; GPS mode needs `@GPS_LATITUDE`, `@GPS_LONGITUDE` and `@SPEED` and lets you drag the start/finish
  or type its coordinates (finish too in Rally) [pdf: datamaster p13-16]. Manual splits are stored in `.dmdata`
  [pdf: datamaster p13]. Laps generated from the reference track cannot be split or deleted
  [pdf: datamaster-changelog p13].
- Reference track wizard: Reference lap (best by default), Lateral G for corners (default 0.3 G), Min straight
  length (default 80 m); result is segments (straight white, left orange, right blue) and three sectors by default
  [pdf: datamaster p37, p39]. The reference track is saved with the project on close and can be saved to file
  [pdf: datamaster p40].
- Satellite backgrounds for about 70 tracks ship with the program (Appendix A); others can be loaded as an image and
  positioned by hand, then reused when the track is recognised [pdf: datamaster p36-37, p66-67;
  client: Resources/Satellite/Tracks.xml].
- Table Report shows per-segment or per-sector values and lap times with Virtual best and Rolling best
  [pdf: datamaster p58-59]. Run Chart: one point per lap (time, or min, max, average of a channel)
  [pdf: datamaster p52]. Track Overlay colours the track by a channel; in Drag projects it works without a
  reference track [pdf: datamaster p60-61].

## 11. Video

- Formats `.mp4`, `.mov`, `.wmv`, `.avi`; several files per log play in sequence, one of them synchronised
  [pdf: datamaster p62]. `.LRV` added 2023.5 [pdf: datamaster-changelog p9].
- Automatic sync needs GPS in the log and a GoPro Hero5 Black or newer recording with GPS on; it lists the ten best
  offsets [pdf: datamaster p63]. GPS from GoPro Hero 13 and Mission 1 is supported since 2026.3
  [pdf: datamaster-changelog p1].
- Manual sync: Synchronize Video, place the log cursor on an event, step the video with -1 sec, +1 sec, Next Frame,
  then Accept Offset [pdf: datamaster p63-64].
- Overlays: fixed layouts Track or Simple; data shown is driven by the default aliases [pdf: datamaster p64-65].
- Videos are not packed into `.dmarchive` [pdf: datamaster p6].

## 12. Panels useful for calibration work

- Table Builder: map-like grid of a channel over X and Y channels; shows mean, variance, sample count, max, min,
  range per cell; settings for discard above/below, minimal number of samples, axis by Step or Linear
  interpolation (number of points) [pdf: datamaster p56-57]. Selected cells copy with Ctrl+C and paste into a
  spreadsheet or the EMU Black / EMU PRO software [pdf: datamaster p58].
- Scatter Plot: X, Y, colour axis, each with Autoscale or Manual range; Table Builder and Scatter Plot can create
  each other with the same axes [pdf: datamaster p54-55].
- Histogram: channel X with a filter channel and discard limits, bins, Percent or Time on Y
  [pdf: datamaster p50].
- Channel Report: values at the cursor plus min and max over all logs, the selection or each compared lap;
  Channel properties hold Filter samples [0=off] and an alarm (Greater or Lower than a value) [pdf: datamaster
  p33-35].
- Graph Log: channels sharing a unit share an axis; T toggles time and distance in lap comparison; M and Shift+M
  jump to min and max; Shift+S toggles line, dots, connected dots [pdf: datamaster p30, p43-46]. In Dyno projects
  two time axes appear when pulls are compared, and the upper one can be shifted [pdf: datamaster p43].

## 13. Changelog items that affect files

- 2026.4: Loading logs window; automatic timing correction for ADU logs from firmware 127.0 [pdf: datamaster-changelog
  p1]
- 2026.3: automatic log timing correction applied to all EMU PRO logs and to ADU logs with `gps.logTimeStamp` at 25 Hz
  or more; EMU Black V3 logs from 3.064; bitfields for EMU Black / Classic; derivative fix [pdf: datamaster-changelog
  p1]
- 2026.1: PMU bitfields longer than 16 bits handled [pdf: datamaster-changelog p2]
- 2025.5: EMU Black V3 logs from 3.057; better handling of missing data [pdf: datamaster-changelog p3]
- 2025.4.2: wrong values for some Graph Log channels fixed (bug from 2025.2); reference track unit fix [pdf:
  datamaster-changelog p3]
- 2025.4: units and decimals of ADU user elements (ADU firmware 120.0+); PMU 122 and ADU 120 changelogs state the same
  for their user elements [pdf: datamaster-changelog p4; pmu-changelog p3; adu-changelog p3]
- 2025.2: command-line CSV export [pdf: datamaster-changelog p5]
- 2025.1: EMU Black V3 logs; crash on EMU PRO log bookmarks fixed [pdf: datamaster-changelog p5]
- 2024.7: EMU PRO logs version 115.0; GPS aliases follow native EMU PRO GPS [pdf: datamaster-changelog p5]
- 2024.5: EMU PRO logs 111.0; excluded laps saved in `.dmdata`; EMU PRO enum drawing fixed [pdf: datamaster-changelog
  p6]
- 2024.4: GPS via aliases for any log; wrong values in log and CSV for EMU PRO user-defined channels fixed; distance
  source changed to `@SPEED` [pdf: datamaster-changelog p6-7]
- 2023.6: PMU 92.0 logs; bitfield channels exported wrongly to CSV fixed [pdf: datamaster-changelog p8]
- 2023.5: all channels exportable to CSV; `.LRV`; ADU hill climb logs [pdf: datamaster-changelog p9]
- 2023.4: EMU PRO logs 98.0 [pdf: datamaster-changelog p10]
- 2023.2: EMU Black logs from 2.162B [pdf: datamaster-changelog p10]
- 2023.1: EMU PRO logs from 90.0; older EMU PRO logs dropped; CSV preview and large-file CSV crash fixed [pdf:
  datamaster-changelog p11]
- 2022.12: `.dmdata` for custom split and bookmarks; `timeShift` [pdf: datamaster-changelog p11-12]
- 2022.10: default aliases editable, not compatible with older versions; older user aliases unsupported [pdf:
  datamaster-changelog p12-13]
- 2022.8: EMU Classic `.emulog`, `.bgc`; `.dmproj` and `.dmarchive` open from the desktop [pdf: datamaster-changelog
  p13]

- On EMU PRO, firmware 98.0 introduced log file format V24, which needs Data Master 2023.4 or newer
  [pdf: changelog p42]. Logging set-up on the ECU side is in the logging reference of the ECU skill (`logging.md`).

## 14. Not documented, untested

- Inner format of `.emuprolog`, `.pmulog`, `.dmproj`, `.dmdata` and the export configuration file.
- Exact CSV layout from Data Master (section 8); a script that reads it must treat the header layout as untested until a
  real export is seen. Columns at mixed rates with Same as channel and no interpolation may leave empty cells
  [assumed].
- Whether the command-line export runs under Wine or needs a display.
- `Manual.chm` was not read; the PDF manual 2026.4 covers the same version.

## Flaws to look for

- A `.dmdata` file not renamed with its log: bookmarks and manual lap splits are lost (section 7).
- CSV read with the wrong separator: `system / ";"` on a comma-decimal locale gives `1,5` values that split into two
  columns if parsed as comma-separated (section 8).
- Distance-based lap comparison with `@SPEED` mapped to a channel not in km/h gives wrong distances (section 5).
- Math channels missing from a command-line export: Attached maths file was off when the config was made
  (section 9).
- An EMU PRO log older than firmware 90.0 does not load in Data Master 2023.1 or newer (section 13).

# EMU Black: client windows, Tools menu, options and shortcuts (V3)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- 1. Visualization windows
- 2. Tools menu items and Alarms
- 3. General options, default shortcuts, default desktop
- 4. V2 and Classic differences
- 5. Flaws to look for

Connection, projects, Make permanent, password, tables, wizards, Autotune: [software.md](software.md), [software-wizards.md](software-wizards.md). Log files and
channels: [logging.md](logging.md); Scope reading: [trigger-tools.md](trigger-tools.md).

## 1. Visualization windows

- Text Log: channel, value, unit per row, grouped by function. Shows live values; while the pointer is on the Graph Log it
  shows the values at the cursor, in italics. Three user groups `Custom 1` to `Custom 3` (`Add to Custom`); Alt+Up and
  Alt+Down reorder rows [help: GeneralHelp#text_log].
- Tune Display (Tools, toolbar, F7): a grid of channels you choose; live values green, cursor values blue; context menu
  `Grid size`, `Set log channel`, `Channel` (properties); shows the lambda target beside the lambda sensor reading as a
  graphic; shows alarms [pdf: guide3 p58-59, p72; help: MiscElements#log_TuneDisplay].
- Gauge: Round (270 degree needle plus digits), Value, Bar; sizes Small 128, Medium 196, Big 256 px; round styles Standard,
  Deep Ocean, Amber Gold; live values green (Value and Bar), cursor values blue; `Channel properties` [help: GeneralHelp#gauge].
- Scatter Plot: X and Y are any log channels, Z is colour; per axis a moving-average `filter samples`; `Point size`. It plots
  the Graph Log selection, or the whole log when nothing is selected; big logs slow it [help: MiscElements#log_Scatter_1].
- Dyno: road estimate. Fill the Other / Dyno parameters [menu: Other/Dyno], log a full-throttle pull in one gear, select the
  steady-RPM part (no wheel slip or shift), right-click `Create dyno graph` (needs a selection); power and torque curves open
  in a Dyno window with optional overlays [help: Other#Dyno; pdf: guide3 p62-63].

| Parameter | Variable | Default and range in the definition |
| --- | --- | --- |
| `Coefficient of drag` | `dynoCoefOfDrag` | raw 29, divider 100 (0.29); 0.10 to 20.00 |
| `Frontal area` | `dynoFrontalArea` | raw 220, divider 100 (2.20 m2); 0.50 to 5.00 |
| `Car mass` | `dynoCarMass` | 1200 kg; 250 to 3000 |
| `Drivetrain efficiency` | `dynoDriveTrainEff` | raw 90, divider 100 (0.90); 0.80 to 0.95 |
| `Vehicle speed` | `dynoVSSType` | 0 `Use vehicle speed`, 1 `Calculate vehicle speed` [enum: dynoVssType] |
| `Vehicle speed at 3000 RPM` | `dynoVSSAt3000` | raw 1000, divider 10 (100.0); 30.0 to 300.0; no unit given |
| `Min RPM`, `Max RPM` | `dynoMinRPM`, `dynoMaxRPM` | 2000 (1000 to 20000), 7000 (3000 to 20000) |
| `Show mixture` | `dynoShowMixture` | 0 No, 1 Show lambda (default), 2 Show AFR [enum: dynoMixture] |
| `Show pressure` | `dynoShowPressure` | 0 No, 1 Show boost (default), 2 Show MAP [enum: dynoPressure] |
| `Show IAT` | `dynoShowIAT` | off |

  All from [def: dynoCoefOfDrag, dynoFrontalArea, dynoCarMass, dynoDriveTrainEff, dynoVSSType, dynoVSSAt3000, dynoMinRPM,
  dynoMaxRPM, dynoShowMixture, dynoShowPressure, dynoShowIAT]. The guide's dyno table (p63-64) still lists `Filter power`,
  `Aero correction`, `Show AFR`, `Show MAP`, `RPM ratio`; none exists in the V3 definition (V2 settings).
- Scope (Tools, toolbar, F5): captures Primary trigger, CAM1 and CAM2 pulses plus ignition (dwell, real and expected spark
  angle) and injection (opening time, start, end angle before TDC) [help: MiscElements#log_Scope; pdf: guide3 p52-56].
  - Capture: configure the trigger, press the blue arrow, crank; a progress bar fills with the buffer; Cancel shows what was
    captured; a bar that does not move means no pulses on the three inputs.
  - Always enabled in V3; grey pulses (skipped edges of multitooth wheels) need `Take skipped edges on scope` in Primary trigger
    [def: scopeTakeSkippedEdges; pdf: guide3 p55, p75].
  - Title bar: number of teeth, first tooth, trigger angle, cylinders, phase inversion, firing order, ignition angle at capture,
    file path. Keys Q or Up zoom in, A or Down zoom out, Z zoom to selection. Files `.emubscp3` [pdf: guide3 p75]. Shortcut F5 [pdf:
    migration p4].
- Graph Log (Tools, toolbar, F6, tree Log / Graph 1) [help: MiscElements#log_Graph_1; pdf: guide3 p47-51]:
  - The device logs every channel at 25, 50, 100 or 200 Hz per channel (shown beside the name); 12 tabs, each named with its own
    channels; one chart shows at most two channels (left and right axis). The migration guide says 50 Hz for selected channels,
    100 Hz for Analog inputs 1, 2, 3, 5, 6 and 250 Hz for Analog input 4 [pdf: migration p5]: the top rates disagree (200 or 250).
  - Toolbar: save, open (also EDL logs), append, export CSV, zoom in, out, full out, to selection, clear, resume, pause, logged
    parameters, presets, channels config, conditional logging.
  - Pause stops only the display; the device keeps sending and the data appears on resume. `Stop logging when paused` changes
    that [help: GeneralHelp#general_options]. Log data not saved by hand is lost [pdf: guide3 p73]; `Auto save logs` is a General option.
  - CSV: about 5 MB per minute; only the selection when one exists; `Export` Only visible or All channels; `Frequency`: at 50 or
    100 Hz, channels logged at that rate or faster export at it, all others at 25 Hz.
  - Context menu: Set log channel, Setup channel, Change preset, Zoom, `Crop to selection`, Change line style (Shift+S, lines or
    dots), Hide, `Create dyno graph`. Channel config: min, max, `Redline`, alarm `Condition` (Greater, Lower), `Enable alarm`,
    `Alarm value`, `Autoscale`.
  - Keys: 0 to 9 or Ctrl+Left/Right tabs, Q or Up, A or Down, Z, M (flag marker while logging), Home, End, arrows (Shift = large
    step). The window shows `C=` cursor time, `S=` selection start, `L=` selection length.

## 2. Tools menu items and Alarms

All from [help: GeneralHelp#menu_bar] plus the item named in each line.
- `Inputs assignment`, `Outputs assignment`: every digital, analog and precision-analog input (or every output) with function
  and pin. Green used, yellow unused, red more than one function on one pin [help: GeneralHelp#inputs_assignment,
  GeneralHelp#outputs_assignment].
- `Test outputs`: pulses one output with `Output`, `Num cycles`, `Cycle on time`, `Cycle off time` (ms). Coil polarity follows the
  coil type setting; coil dwell is capped at 20 ms per cycle; timing is approximate and not normal operation [help:
  GeneralHelp#test_outputs].
- `Logbook`, kept in ECU flash: Maximum RPM, MAP (kPa), CLT (C), IAT (C), Time on full throttle (s), Maximum EGT, Maximum VSS,
  Error codes since last reset, `WDR cntr` (watchdog resets), `WBO cal`, `Last make permanent`. The place to look after an
  engine failure [help: GeneralHelp#logbook].
- `Set EDL-1 datalogger time`: copies the PC time into the EDL-1 clock [help: GeneralHelp#datalogger_time].
- `Diff. oil bleed`: engine off, runs the differential pump for a short fixed time (example 3 s), then a set number of cycles
  with an off time; no assigned output needed [help: GeneralHelp#diff_oil_bleed].
- `Vehicle VIN...`: VIN for OBD scanners; own memory area, not in the project [help: GeneralHelp#vehicle_vin].
- `Decode VW coding...` (PQ35, MQB): reads CAN traffic recorded from the stock ECU with USBtoCAN and Light Client, extracts CAN
  version, engine version, gearbox code, MDI torque configuration, cylinder count, engine type, and can fill the VW CAN Stream
  parameters [help: GeneralHelp#decode_vw_coding].
- `Calibrate WBO circuit`: unplug the sensor and run it; it improves accuracy near lambda 1, recommended for PCBs older than revision "O";
  the value is kept in the Logbook, independent of project and firmware [help: GeneralHelp#calibrate_wbo_circuit].
- `User names...`: names of up to 16 characters for Outputs, Analog inputs, CAN switches, Switches; shown in the assignment
  windows and in logs [help: GeneralHelp#user_names].
- `Project comment...`: 64 characters, in device and project [help: Other#Projectcomment]. `Customize keys`: pick a function, press
  `Assign`, press the new keys [help: GeneralHelp#customize_keys]. `Device password`, `DBW calibration tool`, `Autotune`,
  `User defined CAN stream`: [software.md](software.md).
- Alarms: in Graph Log or Tune Display open a channel's properties, tab Alarm, tick `Enable alarm`, set condition and value. The
  alarm shows on the main toolbar and in Tune Display and is tested against the channel value at the cursor position [pdf:
  guide3 p50, p72].

## 3. General options, default shortcuts, default desktop

General options (Tools or toolbar) [help: GeneralHelp#general_options]: Appearance (light or dark), Units (Metric or Imperial),
Parameters panel size, Show toolbar, `Mark modified cells`, `Load ECU desktops`, `New 2D table size`, `Tables colour`, `Color
scheme` (the guide says 3D tables [pdf: guide3 p64]), `Load on Y axis`, `Display square tables`, `New 3D table appearance`, `New
3D table size`, `Cubic 3D graph`, `Stop logging when paused`, `Auto save logs`, `Display system time`, min and max value marks,
default gauge size, type and style, the three RTA settings, `Don't ask at app exit`. Schemes: Standard, Blue-Violet,
Blue-Green-Red. Whether Imperial changes only the display is not documented; stored values keep the definition's units [assumed].

Default shortcuts. No source has one table; this is compiled from the guide and the help [pdf: guide3 p8-9, p14-15, p19,
p24-25, p28-29, p48-53, p58; help: GeneralHelp#menu_bar, GeneralHelp#table_2d, GeneralHelp#table_3d,
GeneralHelp#tree_view_panel, Fueling#Autotune]. `Customize keys` edits them.

| Key | Function |
| --- | --- |
| F1 | General Help window [help: GeneralHelp#help_panel] |
| F2 | Make permanent |
| F5, F6, F7 | Scope, Graph Log, Tune Display [pdf: guide3 p52, p47, p58] |
| F9, Shift+F9 | Show or hide Tree view panel, Event log |
| Ctrl+O, Ctrl+S, Ctrl+F, Alt+X | Open project, save project (the help also gives Ctrl+S to Save as XML), full screen, exit |
| Ctrl+Shift+P, Ctrl+Shift+O | Next, previous desktop |
| Ctrl+1..0 or Ctrl+0 to 9 | Desktop by number; the desktop help prints `Ctrl + 1..0`, the menu help `Ctrl + 0 - 9` |
| Ctrl+Shift+C | Close all windows on the desktop |
| Tab, Ctrl+\ | Switch Tree view and workspace, collapse all tree categories |
| Arrow Up/Down, Left/Right, Enter | Tree: move, collapse or expand, expand or open the window |
| Ctrl+Z, Ctrl+Y | Undo, redo |
| `=`, `-` | Cell value up, down (also `+` in the 2D help) |
| Shift+`=`, Shift+`-`; Alt+`=`, Alt+`-` | Coarse step up, down; fine step up, down |
| Ctrl+C, Ctrl+V, Ctrl+A | Copy, paste, select all cells |
| Ctrl+arrows | Copy the cell value to the neighbour in that direction |
| Shift+arrows | Select an area (3D table; the 2D help does not list it) |
| Ctrl+H | Interpolate horizontally (2D and 3D) |
| Ctrl+L, Ctrl+D | Interpolate vertically, diagonally (3D only) |
| E | Equalize selection |
| F, D | 3D table: toggle cursor tracking, toggle auto-modification of cells above |
| S, Alt+S | Autotune: apply selection 100 %, 50 % |
| Alt+Up, Alt+Down | Text Log Custom panel: move the row up, down |
| 0 to 9 or Ctrl+Left/Right | Graph Log tabs |
| Up/Down or Q/A | Graph Log and Scope: zoom in, zoom out |
| Z | Graph Log and Scope: zoom to selection |
| Shift+S | Graph Log line style, lines or dots |
| M | Graph Log: flag marker at the current moment, only while logging |
| Left/Right, Shift+Left/Right | Graph Log: shift the graph by a small, large step; Home, End: start, end of the log |
| Shift+arrows (with a selection) | Graph Log: move the selection along the time axis, width unchanged |

Default desktop `XML/programDefault.emublayout` [client: XML/programDefault.emublayout]:
- 12 desktop tabs: logs, cranking, triggers, ignition, fuel, idle, boost, Extra 1, Extra 2, outputs, test, LOG. Ctrl+0 to 9
  reaches ten of them; the last two need the next-desktop keys.
- No pre-placed windows. 6 Graph Log tabs named Graph 1 to Graph 6 (the guide says 12 tabs).
- 6 `logGraphWindow` entries with 16 channel slots each (`-1` empty): 8, 4, 4, 2, 2, 2 channels set. The ids are numeric; their
  link to the Log definition is not documented.
- 3 custom log group windows.

## 4. V2 and Classic differences

Per window and per menu item: [software.md](software.md) section 8. Short list for this file: Scope needs `Enable scope` and has
no ignition or injection lanes, Dyno has `RPM ratio`, `Filter power`, `Aero correction` and no efficiency parameter, Graph Log
logs at a fixed 25 Hz in V2, only 8 channels per view in the old help, the V2 and Classic Tools menu is shorter, and the
default desktops arrive pre-filled (V2 29 windows, Classic 34) [help2: scope.html, other_dyno.html, graphLog.html; client2:
XML/programDefault.emublayout; client1: XML/programDefault.emulayout].

## 5. Flaws to look for

- Dyno run with `dynoVSSType` = Calculate and `dynoVSSAt3000` still at 100.0, or `dynoDriveTrainEff` 0.90 treated as measured.
- Scope capture of a multitooth wheel without `Take skipped edges on scope`: grey pulses missing, tooth count looks wrong.
- `Test outputs` used on a coil output while the coil type setting is wrong: polarity follows that setting.
- Alarm set on a channel and expected to act on the engine: it only draws on the toolbar and Tune Display.
- Log never saved before closing, or CSV exported at 25 Hz for channels logged faster, then used for fast-signal analysis.
- Logbook `WBO cal` unchanged on a unit with PCB older than "O" whose lambda reads off near 1.

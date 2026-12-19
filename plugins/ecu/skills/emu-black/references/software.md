# EMU Black: the Windows client (V3), connection, project and tune handling

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- 1. Files, connection, project in ECU versus on disk
- 2. Make permanent, Quick save, what is not saved
- 3. File menu functions that change the tune or the device
- 4. Device password and encrypted packages
- 5. Toolbar, status bar
- 6. Tree view, available strategies, parameters, rules
- 7. Tables: 2D, 3D, axes, X/Y layout
- 8. Wizards
- 9. Autotune
- 10. V2 and Classic differences
- 11. Flaws to look for

Visualization windows (Graph Log, Scope, Dyno ...), Tools menu items, General options, shortcuts and the default
desktop: [software-tools.md](software-tools.md). Behind the windows: Autotune strategy [lambda.md](lambda.md), trigger and
Scope reading [trigger.md](trigger.md), log files [logging.md](logging.md), Functions [functions.md](functions.md),
User defined CAN [can.md](can.md), DBW [dbw.md](dbw.md), raw values and project XML [project-file.md](project-file.md),
V2 import [migration-v2-v3.md](migration-v2-v3.md).

## 1. Files, connection, project in ECU versus on disk

- The client runs and edits projects with no device connected; such a project can be sent to the ECU later
  [help: GeneralHelp#connection_projects_files; pdf: guide3 p6]. How the upload is triggered is not documented; the
  File menu has no upload item [help: GeneralHelp#menu_bar].
- First connection: a window asks for the device name (default the unique serial number, free text). A sub-folder of
  that name is created in `My Documents / EMU_BLACK_V3`; the device's configurations, projects and logs live there
  [help: GeneralHelp#connection_projects_files; pdf: guide3 p6].
- Per device a `quicksave` sub-folder receives the working copy of the calibration when F2 is pressed [pdf: guide3 p6].
- Desktops per device: `desktops.emublayout` in the device folder (`DEFAULT` when no device was ever connected); loaded on
  connect, written on exit [help: GeneralHelp#desktop_workspace_area].

| Type | V3 | V2 | Source |
| --- | --- | --- | --- |
| Project | `.emub3` | `.emub` | [help: GeneralHelp#connection_projects_files; pdf: guide3 p73] |
| Data log | `.emublog3` | `.emublog` | kept only in memory until saved by hand [pdf: guide3 p73] |
| Scope | `.emubscp3` | `.emubscp` | [pdf: guide3 p75] |
| Layout | `.emublayout` | `.emublayout` | [client2: XML/programDefault.emublayout] |

- Documented connect-time events: a V2-firmware device makes the V3 client offer an upgrade to V3; a V3 device opened
  with a V2 client (2.163 or later) offers a downgrade [pdf: migration p3]. A protected device asks for the password
  (section 4). Comparing the client project with the ECU project and choosing one is not documented for V3. Classic
  changelog 1.166 EXP8 describes such a choice when the client calibration differs from the device [pdf: changelog1].
  Test on V3: edit one cell offline, connect, run File / Compare current project.
- What the client holds: edits go to the device at once but only into a temporary copy [help:
  GeneralHelp#connection_projects_files]. Not in the project file: VIN [help: GeneralHelp#vehicle_vin], Logbook and the
  WBO calibration value [help: GeneralHelp#calibrate_wbo_circuit], desktops, General options; the base map has no
  "available strategies" variable [maps: AUDIA3_R32_BUB_FW_3_057_V1]. In the project: the 64-character project comment
  (`commentData`, width 64) [help: Other#Projectcomment; def: commentData] and `<userNames>` [maps:
  AUDIA3_R32_BUB_FW_3_057_V1].
- Folder conflict: the File menu row of Make permanent names `MyDocuments/EMU_BLACK/DeviceName/QuickSave`, the connection
  chapter `EMU_BLACK_V3`. Which is real is not documented; look after pressing F2 [help: GeneralHelp#menu_bar,
  GeneralHelp#connection_projects_files].
- The client ships `Firmware/emuBlack_3_019.bin` to `emuBlack_3_061.bin` (12 files) [client: Firmware]. Client and firmware
  are released together; the client talks to older firmware, an older client does not work with newer firmware [help:
  GeneralHelp#software_and_firmware].

## 2. Make permanent, Quick save, what is not saved

| Item | Behaviour |
| --- | --- |
| Command | File / `Make permanent / Clear modified cells mark`, F2, toolbar `Make tables permanent` |
| Online | Writes all changes to device Flash and stores a settings file in the device's QuickSave folder |
| Offline | Only removes the modified-cell highlights |
| Before it | Edits live in a temporary copy; to keep them after the PC is disconnected, Make permanent is required |
| Evidence | Logbook `Last make permanent` holds date and time of the last run |
| Protected device | Quick save is disabled during Make permanent; the Flash write is not described as disabled |

Sources: [help: GeneralHelp#menu_bar, GeneralHelp#toolbar, GeneralHelp#connection_projects_files,
GeneralHelp#logbook, GeneralHelp#device_password].
- Whether a power cycle with the PC still connected reverts unsaved edits: the sources only say changes are kept "after
  disconnecting the PC". Treat unsaved edits as lost at power-off; test: edit a cell, power-cycle the ECU, read it back.
- Quick save file format, extension and number of kept copies: not documented.
- Option `Mark modified cells` shows a yellow triangle on changed table cells [help: GeneralHelp#general_options];
  Make permanent, online or offline, clears the marks.
- Edit / `Show undo list` lists operations; Undo Ctrl+Z, Redo Ctrl+Y [help: GeneralHelp#menu_bar].

## 3. File menu functions that change the tune or the device

- `Open project..` Ctrl+O opens a `.emub3`; `Save project as..` Ctrl+S saves one; `Save project as XML..` saves XML. The
  help gives Ctrl+S to both save entries, so one of them is wrong [help: GeneralHelp#menu_bar]. Effect of opening a
  project while connected (overwrite the ECU, compare): not documented.
- `Import EMU BLACK V2 project..` reads a `.emub`. The importer is limited because many strategies were rewritten: fuel and
  ignition maps migrate, all else must be checked against the importer messages; check ignition timing with a timing
  light after the first start [pdf: migration p3, p4]. The client holds one V2 definition, `XML/Project/V2/version2_174.xml`,
  while the V2 client is 2.175 [client: XML/Project/V2/version2_174.xml]; handling of a 2.175 file: not documented.
- `Compare current project..` opens the Project Comparator: a project file on disk against the project in client memory;
  variables and tables compared separately. For a differing variable, right-click offers to write the file's value into
  memory (stated for variables only). Use: sync between team members, restoring single settings [help:
  GeneralHelp#project_comparator; pdf: guide3 p46].
- `Upgrade firmware...`: choose a firmware file; disconnect all injectors and ignition coils, save the project first, do not
  interrupt, do not start with unstable communication or power; after a failure restart the device and repeat [help:
  GeneralHelp#software_and_firmware].
- `Restore to defaults`: device back to default settings, all settings deleted [help: GeneralHelp#menu_bar].
- Block and table windows have their own open, save and (parameters, 2D) `Restore to defaults` icons: a block or table
  moves between projects as a file or resets alone [help: GeneralHelp#parameters, GeneralHelp#table_2d, GeneralHelp#table_3d].

## 4. Device password and encrypted packages

- Set in Tools / `Device password`; a padlock then appears in the status bar [help: GeneralHelp#device_password].
- After a device restart the client needs the password to connect; the right one unlocks until the next restart. The
  client remembers it for the program run, so later power cycles need no entry [help: GeneralHelp#device_password].
- The calibration encryption is cryptographic: a lost password cannot be recovered, only a factory reset remains [pdf:
  migration p6].
- Connecting to a protected device offers four options [help: GeneralHelp#device_password; pdf: guide3 p42]:
  1. `Quit`: exit the program.
  2. `Enter password`.
  3. `Load package`: loads an encrypted settings package; accepted only if the password it was saved with equals the ECU's,
     then firmware and calibration are written to the device. Purpose: send a customer a new calibration without
     revealing it. The guide (1.1, 2025-11-17) says the function is not yet available.
  4. `Restore to default`: factory reset, removes all data and the password.
- Observed: `Ford_Focus_ST225_MK2_FL_FW_3_066_V1` and `Lexus_is200_1GFE_3_069_V1` are zip archives named `.emub3` holding
  `projectemublackv3.crypted`, `variables.crypted`, `tables.crypted`; the plain base map is XML [maps:
  Lexus_is200_1GFE_3_069_V1, AUDIA3_R32_BUB_FW_3_057_V1]. That they are the guide's "packages" is not documented.
  They cannot be read or compared here; ask for an unprotected project.
- No symbol with `passw` or `crypt` in its name exists in `version3_061.xml` (searched): protection is a device state,
  not a project setting.

## 5. Toolbar, status bar

Toolbar (left to right in the help picture): `Make tables permanent`, `Open project`, `Save project`, `Restore desktops`,
`Store desktops`, `Outputs test`, `Show assigned outputs`, `Show assigned inputs`, `Customize keys`, `Available
strategies`, `Logbook`, `Autotune`, `General Options`, `Scope`, `Graph log`, `Tune display` [help: GeneralHelp#toolbar].
Channel alarms also show on the toolbar ([software-tools.md](software-tools.md)).

Status bar [help: GeneralHelp#status_bar; pdf: guide3 p17]:

| Field | Values and meaning |
| --- | --- |
| Connection | DISCONNECTED (no communication), CONNECTED |
| IS | NO SYNC, SYNCHRONIZING, SYNCHRONIZED (ignition sync) [enum: emuIgnStatus; logdef: ignSyncStatus] |
| STATE | UNKNOWN, INACTIVE, CRANKING, AFTERSTART, RUNNING, DELAYED TURN OFF [logdef: EMUState] |
| CAN Bus | BUS OK, BUS ERROR; the log enum adds MODULE DISCONNECTED [logdef: canBusState] |
| TERR | trigger error text, see below [logdef: ignError] |
| CEL | NONE, CLT, IAT, MAP, WBO, EGT1, EGT2, EGT ALARM, KNOCK, FF SENSOR, DBW, FPR, DIFF CTRL, EWG, OILP [logdef: cel] |
| EP | NONE, CLT, EGT, FPRD, OILTL, OILTH, OVEB, STT, OILP [logdef: engineProtection] |
| LC FC SC ALS#1 GC KS RAL IDL | launch control, fuel cut, spark cut, ALS, gear cut, knock, rolling anti-lag, idle control |
| FP CF AC F1-F12 | fuel pump, coolant fan, AC clutch, each function 1 to 12 (on or off) |
| CL SL | conditional logging enabled, auto save of the log running |
| T: FV: | ECU board temperature (rated -40 to +105 C), firmware version |

- STATE: INACTIVE = no fuel or ignition calculation; CRANKING = fuel straight from the Cranking fuel table and angle from
  the Cranking ignition angle parameter; AFTERSTART = afterstart enrichment present.
- CAN Bus: BUS ERROR = wrong speed, wiring or termination. If CAN bus 1 or 2 is not "OK", the bus has errors.
- TERR texts in the help: NO ERROR, TOOTH OUT OF RANGE, UNEXPECTED MISSING TOOTH, CAM SYNC ERROR, CAM SYNC ERROR with TOOTH OUT
  OF RANGE, FALSE SEC TRIGGER FILTERED, FALSE PRIM TRIGGER FILTERED, FALSE CAM2 TRIGGER FILTERED. The log enum `ignError`
  has values 0, 1, 2, 5, 6, 7 only: the two CAM SYNC texts have no entry in 3_061 [logdef: ignError].
- CEL meanings: EGT ALARM = exhaust temperature above a limit; FPR = effective fuel pressure outside limits; DIFF CTRL =
  differential oil pump problem; EWG = electronic wastegate position sensor; OILP = oil pressure below 0.25 bar. Value 13
  is unused in the log list.
- The numbers in bitfield lists are not masks (OILP is 8 in a one-byte channel), so probably 1-based bit positions;
  several codes can be active at once. Channel details: [log-channels.md](log-channels.md).

## 6. Tree view, available strategies, parameters, rules

- Top-level items in 3_061: Sensors and inputs, Engine start, Fueling, Ignition, Overrun, Knock sensors, Idle, Functions,
  Outputs, Boost, DBW, Traction control, VVT, Sport, Nitrous, Tables switching, Engine protection, Timers, DSG Gearbox,
  Other, CAN, Serial [menu: Sensors and inputs, Engine start, Fueling, Ignition, Overrun, Knock sensors, Idle, Functions,
  Outputs, Boost, DBW, Traction control, VVT, Sport, Nitrous, Tables switching, Engine protection, Timers, DSG Gearbox,
  Other, CAN, Serial]. The help picture adds `Log` and `Gauges`, which are not in the definition [help:
  GeneralHelp#tree_view_panel].
- Element types: Wizard, Parameters, Table 2D, Table 3D, Text Log, Graph Log, Gauge, Dyno, Scope, Tune Display, Autotune,
  DBW Autotune, Scatter Plot, Project comment, User defined CAN stream, Functions. Double-click opens it in the workspace
  [help: GeneralHelp#tree_view_panel].
- The search bar filters by item name and by the parameters inside items. Category context menu: Collapse subitems, Collapse
  all, Open all windows on desktop, Close all windows on desktop. F9 hides the panel, Tab switches panel and workspace,
  Ctrl+\ collapses all, arrows and Enter navigate [help: GeneralHelp#tree_view_panel].
- Help panel: text of the selected setting, its tree path as a link, history buttons, language selector (automatic
  translation, seven languages) [help: GeneralHelp#help_panel; pdf: migration p4]. F1 opens General Help.
- `Available strategies` (Tools, toolbar): a list; "when the strategy is unchecked, it disappears from the parameters tree
  view", to simplify navigation for unused strategies [help: GeneralHelp#available_strategies; pdf: guide3 p67]. The
  documented effect is the tree only. Neither source says the strategy is disabled or that its settings are ignored:
  assume a hidden strategy keeps running on whatever its parameters say. The choice is not stored in the project
  (section 1). Test: hide Boost with boost control enabled and watch the boost channels.
- Parameters window: two columns, name and value; a value is a drop-down, a tick or typed [help: GeneralHelp#parameters].
- Rules in `<configuration>`: 281 `<rule>` elements (counted with a script). Conditions: `eq` 215, `neq` 38, `true` 9,
  `false` 8, `lte` 4, `gte` 4, `lt` 2, `gt` 1. Actions: `disable` 124, `enable` 85, `gray` 35, `control` 27, `veto` 10.
  Examples: Oxygen Sensor / Parameters, `Sensor type` = 0 enables `Use WBO Heater for NBO sensor`, any other value
  disables it; `MUX Switch enabled` = 0 grays the MUX inputs; Engine start / Cranking / Parameters vetoes `Cranking
  threshold` <= `Engine stall rev limit` and the reverse [menu: Sensors and inputs/Oxygen Sensor/Parameters; Engine
  start/Cranking/Parameters; Sensors and inputs/Switches/MUX Switch].
  - A disabled or grayed row is not used by the firmware in that mode, so an odd stored value there is harmless
    [assumed]; `veto` refuses an inconsistent pair [assumed]; `control` (for example `Trigger edge` when `Trigger type` is
    not 14) is not documented.
- `initMask` on 136 parameters (ignition 36, canBus 26, vss 16, knock 15, eventQueueAndFuel 13, sensors 8, tpsPpsDbw 6,
  others fewer) [menu: Ignition/Triggers/Primary trigger] probably names the firmware subsystem restarted when the value
  changes [assumed]; trigger, CAN and VSS edits are the likeliest to disturb a running engine.

## 7. Tables: 2D, 3D, axes, X/Y layout

Editing, 2D and 3D [help: GeneralHelp#table_2d, GeneralHelp#table_3d]:
- Type a value into a selected range. `=` raises, `-` lowers; Alt is the fine step, Shift the coarse step. Each table
  symbol carries `step`, `stepFine`, `stepCoarse` (VE 10, 1, 50 at divider 10; ignition 2, 1, 10 at divider 2) [def:
  veTable, ignTable]; whether they are raw counts is not documented (VE 10 = 1 % would fit).
- A value followed by an operator edits the whole selection: `5+` adds 5, `0.5*` halves. Operators `+ - * / %`; what `%`
  does is not documented.
- Ctrl+C copy, Ctrl+V paste, Ctrl+Z, Ctrl+Y, Ctrl+A select all, `Ctrl+arrow` copies the value to the neighbour in that
  direction, Shift+arrows select. Interpolate horizontally Ctrl+H, vertically Ctrl+L (3D), diagonally Ctrl+D (3D: bilinear
  between the four corners, horizontal then vertical); Equalize selection E (smoothing).
- 2D table: the upper row is the graph's vertical axis (values), the lower row the bins. Horizontal interpolation only. Menu on
  the lower row: `X Axis bins wizard`, `Axes usage info`.
- 3D toolbar: open, save, only table, only graph, split vertically, split horizontally, `Follow cursor` (F), `Automodify
  above` (D: raises cells above the edited one, marked with a white checker, if they are lower; for VE shaping), help.
  Left-drag rotates the 3D graph, double-click resets. The open dialog's `.emu` file mask for loading a table from a
  project is stale text; V3 projects are `.emub3`.
- Axis wizard (`X Axis bins wizard` in 2D; `X Axis wizard` and `Y Axis wizard` in 3D): `min value`, `max value`,
  `Interpolation type` (Linear interpolation; Exponential interpolation #1 with exponent 1.4, #2 with 1.6, denser at the
  start), number of points. Inputs beyond the end bins give the end value. The help says the wizard sets a new number of
  columns or rows, but the definition fixes `width` and `height` per table [def: veTable]: whether the count can change is
  not documented.
- Shared axes: a bins symbol can serve several tables; a change in one changes all; `Axes usage info` lists them. In 3_061
  `rpmBins` serves `ignTable`, `dwellRPMCorr`, `veTable`; `mapBins` serves `ignTable`, `veTable`, `veTable2`, `ignTable2`,
  `dwellMAPCorr` [def: rpmBins, mapBins]. Whether cell values are resampled when bins move is not documented; assume not,
  and re-check every sharing table.

X/Y layout. `veTable` is width 16 with `xBins` = `mapBins` (load, kPa) and height 20 with `yBins` = `rpmBins` [def: veTable,
mapBins, rpmBins]. The first 16 data words of a base map rise 0x1AC to 0x383 (42.8 to 90 %): the load axis runs fastest,
one row per RPM bin [maps: AUDIA3_R32_BUB_FW_3_057_V1]. The help picture of `VE table 1` has load (MAP, kPa) along the
horizontal axis and RPM up the vertical axis, 750 at the bottom [help: GeneralHelp#table_3d] (image `General_help/3Dtable_1.png`). The option `Load on Y axis` "sets the load axis direction in VE, AFR and IGN tables" [help:
GeneralHelp#general_options]; `XML/config.xml` ships `loadOnYAxis="1"` and `colorScheme="0"` [client: XML/config.xml]. Which
flag value gives which orientation is not documented (the picture has load horizontal); test: toggle the option and look at
`VE table 1`. Scripts and arithmetic use the definition's `xBins`/`yBins`, whatever the window shows.

## 8. Wizards

Eleven `<wizard>` entries in 3_061 [menu: Sensors and inputs/IAT, CLT/IAT sensor wizard; Sensors and inputs/IAT, CLT/CLT
sensor wizard; Sensors and inputs/Pressure/Sensor wizard; Sensors and inputs/Temperature/Sensor wizard; Fueling/Autotune;
Fueling/Injectors/Injectors wizard; Ignition/Trigger wizard; Ignition/Coils/Coils dwell wizard; DBW/DBW autotune;
Other/Project comment; CAN, Serial/User defined CAN]. Wizards only generate values; none remembers the choice, the sensor or
part must be picked again on every run [help: Sensorsandinputs#IATCLT/IATsensorwizard, Ignition#Coils/Coilsdwellwizard].

| Wizard | Writes |
| --- | --- |
| IAT sensor wizard | `iatTbl`, IAT calibration: 14 points, signed byte, C, bins `voltage5VIATBin` [def: iatTbl] |
| CLT sensor wizard | `cltTbl`, 14 points [def: cltTbl] |
| Sensor wizard (Temperature) | The table picked in `Sensor cal. table` |
| Sensor wizard (Pressure) | The `xxxx pressure cal.` table picked in `Sensor cal. table`; predefined sensor or 2 voltage/bar pairs |
| Injectors wizard | `Injectors cal.` = `injOpeningTimeTbl`, 12 x 4, ms, divider 32, bins `vbattVBins` and `effectiveFuelPressureBins` [def: injOpeningTimeTbl] |
| Trigger wizard | Trigger parameters, firing order, coil and injector assignment from a preset [help: Ignition#Triggerwizard] |
| Coils dwell wizard | `Coil dwell time` = `dwellTime`, 12 points, ms, divider 20, x = battery voltage [def: dwellTime] |
| Autotune | Opens the Autotune tool (section 9) |
| DBW autotune | See below |
| Project comment | `commentData`, 64 characters |
| User defined CAN | Custom frames, up to 8 [pdf: guide3 p38]; [can.md](can.md) |

- Temperature wizards take three resistance and temperature points (X values optimised against quantisation), the pull-up
  `Rx` (default 2200 ohm), then a second screen for the voltage and temperature span. A wrong pull-up can make 0 to 5 V miss
  part of the span [help: Sensorsandinputs#IATCLT/IATsensorwizard]. The base map stores `iatSensorCal` only as a struct with
  value 0, no sensor choice [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Injectors wizard: `injectorsSize` (cc/min, default 240) is handed to the wizard; whether it is written is not documented
  [def: injectorsSize]. The wizard's `Sensor type` field (`injectorsType`) and the coil wizard's (`coilType`) have no symbol in
  the memory map (searched), so they are not stored [menu: Fueling/Injectors/Injectors wizard/Sensor type;
  Ignition/Coils/Coils dwell wizard/Sensor type].
- Trigger wizard presets are 11 files in `XML/triggers`: 2JZ VVTI, BMW E36 M52B20, BMW E46 N42B18, BWM E46 M54B30, FORD
  FOCUS MK2 ST225 B5254, LEXUS IS200 1G-FE, LOTUS ELISE CUP 2ZR-FE, MAZDA MX-5 NC, MINI COOPER R50 R53, NISSAN VQ35, VW R32
  BUB BFH [client: XML/triggers]. Detail: [trigger.md](trigger.md).
- DBW calibration tool (Tools menu or the wizard; engine off) [help: DBW#DBWautotune; pdf: guide3 p43-45]:
  - Before: set TPS check and PPS check inputs to None for the run, enable DBW, set the motor PWM frequency (DBW Parameters /
    Output Frequency, default 4000 Hz), pick `Standard throttle` or `BMW S54 ITB`. Check the motor first with DBW /
    Overrides, `Override DC`: the TPS channel must follow the DC Value.
  - Writes: DBW / Parameters `Enable`, `Disable when no RPM`, `TPS limp position voltage`, `Integrator reset threshold`,
    `Throttle plate speed limit`, `Invert motor direction`; Sensors and inputs / TPS, PPS `Voltage for 0%`, `Voltage for
    100%`; DBW `PID above limp position` and `PID below limp position` (P, I, D, Friction factor); tables `Spring DC
    reference`, `Friction characteristic`.
  - Progress channel `dbwCalibrationToolState` (TPS sensor dir, Find 10%, Find 90%, PID tuning, Write data to ECU ...)
    [logdef: dbwCalibrationToolState]. Error messages: [dbw.md](dbw.md).

## 9. Autotune

Turns a log into a proposed VE table. Strategy and lambda target: [lambda.md](lambda.md).
- Conditions for the log: steady state at as many load and RPM points as possible (transients are discarded), coolant at
  normal temperature, Short term trim may stay on, a Lambda target table must exist, the calibration used for the log is
  loaded (or the ECU holding it connected), varied gears and throttle positions [help: Fueling#Autotune; pdf: guide3 p30-31].
- Open: Tools / Autotune, the toolbar icon or Fueling / Autotune; result also under Log / Autotune. Dialog options:
  `Min./Max. RPM`, `Min./Max. TPS`, `Min./Max. MAP` (valid sample ranges), `Transients delay` (data ignored after fuel
  resume or acceleration or deceleration enrichment), `VE table` (table to modify; must be the one used while logging)
  [help: Fueling#Autotune].
- Views: proposed VE (cells with data clear, the rest hatched), actual lambda, number of samples, lambda difference (target
  against measured), VE difference (proposed against current). Selected cells are selected in the VE table too.
  `Apply selection 100%` (key S) copies proposed values; `Apply selection 50%` (Alt+S) averages current and proposed
  [help: Fueling#Autotune].
- Procedure in the help: a VE that runs the engine and is rich at high load, lambda target, drive, run the tool, apply,
  fix unvisited cells by hand (Equalize, E), clear the log, repeat [help: Fueling#Autotune].
- Rejected samples are explained by `autoTuneRejectionReason`: Accepted, Rejected RPM, MAP, TPS, transient, overrun, fuel
  cut, spark cut, acc enrich, WBO [enum: autotuneRejection; logdef: autoTuneRejectionReason].
- Real-time autotune: General options `RTA algorithm`, `RTA delay(ms)` (time between lambda re-evaluations of the cell),
  `RTA power factor(%)` (share of the computed VE change applied: VE 40, target 50, factor 50 % gives 45) [help:
  GeneralHelp#general_options]; channel `realTimeAutoTune` [logdef: realTimeAutoTune]. How it is started: not documented.

## 10. V2 and Classic differences

The V2 and Classic help HTML is dated 2014 and partly stale [help2: menu.html; help1: menu.html]. Windows of the client
(Graph Log, Scope, Dyno, Tools): see also [software-tools.md](software-tools.md), which lists V3 behaviour.
- Menus: V2 `menu.html` lists File: Open project, Save project as (both `*.emu`), Show full screen, Upgrade firmware, Restore
  to default, Make permanent, Exit; Tools: only Show assigned outputs and Customize keys. Yet V2 `autotune.html` says Menu /
  Tools / Autotune and `CANuserDefinedStream.html` Tools / User defined CAN stream, so the V2 menu help is incomplete [help2:
  menu.html, autotune.html, CANuserDefinedStream.html]. Classic `menu.html` Tools: assigned outputs and inputs, Customize
  keys, Configuration, `Available strategies`, Logbook, Autotune [help1: menu.html]; the Classic manual (firmware 1.1) shows two
  Tools items [pdf: manual-classic p16]. Neither has Import V2, Compare project, Save as XML or Show pinout; their Desktops
  menu says "Switch to desktop 1-7".
- Classic `Available strategies`: "unused strategies could be disabled and will not displayed in parameter panel", stronger
  wording than V3; the effect is not documented [help1: menu.html].
- Make permanent: help text "store all parameters inside EMU device data flash", toolbar icon, key F2 [help2: menu.html,
  mainToolbar.html; pdf: manual-classic p14]. QuickSave is old: Classic 1.000 EXP1 "saves current project into QuickSave
  directory of current device", 1.007 added a sound [pdf: changelog1]. V2 2.165 and 2.166: F2 clears changed-cell marks without
  a connected ECU [pdf: changelog2]. V2 changelog 2.042 mentions a connect-time difference between PC calibration and ECU
  calibration [pdf: changelog2]. Folders and files: Classic `My documents / EMU`, project `*.emu`, log `*.emulog`, scope
  `*.emuscope` (but `*.emuscp` on p29 and in help), layouts `*.emulayout`, per device `desktops.xml` [pdf: manual-classic p14,
  p29; help1: scope.html]; V2 folder name not documented.
- Password: no Tools item and no padlock. Parameter block `Other / Password protection` (V2) or `Other / Protection` (Classic):
  `Enable password protection` (`passwdEnabled`), `Copyrights` (`copyrightsStr`, string32), `Contact info` (`contactStr`,
  string32), `Password` (`password`, string16), `Enable log when protected`, `Logging level when protected` (`Log all`, `Log
  limited`) [def2: passwdEnabled, copyrightsStr, contactStr, password, enableLogWhenProtected, loggingLevel; def1: passwdEnabled,
  password; enum2: loggingLevel]. The password is needed to access any data and log; if lost, factory restore and total data
  loss [help2: other_passwordprotection.html]. Limited log drops ignition angle, injector PW and DC, targets, cam angles, VE
  [pdf: changelog1]. The six V2 base maps contain no `password` or `passwdEnabled` symbol [maps:
  Ford_Focus_ST_RS_Mk2_B5254T]. No encrypted package and no Quick save restriction is documented. Importer handling: not
  documented.
- Wizards: V2 has IAT, CLT, Pressure sensor, Temperature sensor, Injectors, Coils dwell, DBW wizards; Classic IAT, CLT, Injectors,
  Coils dwell, DBW; neither has Trigger wizard, Project comment or an Autotune tree item [menu2: Sensors setup/IAT, CLT/IAT sensor
  wizard; DBW/DBW wizard; menu1: Sensors setup/IAT sensor wizard; DBW/DBW wizard]. Classic wizard drop-downs include "User
  defined" [pdf: manual-classic p19].
- Tables: V2 and Classic `2dTables.html`, `3dTables.html` hold the same keys; 2D horizontal interpolation only, 3D three
  interpolations; the 3D toolbar has a `Tables configuration` icon with `Color scheme`, `Load on Y axis`, `Display square
  tables` (V3 moved them to General options); Equalize E, Ctrl+L, Ctrl+D are not listed; Classic's 3D help omits the operator set
  that V2's lists [help2: 2dTables.html, 3dTables.html; help1: 3dTables.html]. Classic axis wizards: `X axis bins wizard` (Load
  min, Load max, Interpolation type Linear, Exponential 1, Exponential 2) and `RPM bins wizard` for Y [pdf: manual-classic p25].
  `loadOnYAxis="1"` is in both `XML/config.xml` [client2: XML/config.xml; client1: XML/config.xml].
- Status bar: V2 shows (V3 does not) `TBL SET`, `OT` (outputs test), `PO1-PO5`, `VO1 - VO3`, `BST#`, `FW VER` and the CAN state
  `MODULE DISCONNECTED` (CAN module absent from the extension port); Classic `PO1-PO4`, `VO1 - VO2`, `CF`, `FP`. Neither has
  `TERR`, `T:`, F1-F12 [help2: statusBar.html; help1: statusBar.html; pdf: manual-classic p30].
- Scope: needs `Enable scope` in Primary trigger [def2: primTriggerEnableScope; def1: primTriggerEnableScope]; trace fetched
  with the blue arrow or Ctrl+Space; selection readout `t`, `ts`, `te`, `dt`, `RPM`, `NE`; no ignition or injection lanes; no F5
  or Tools entry (V3 only) [help2: scope.html; pdf: guide3 p75-77].
- Graph Log: V2 and Classic help: 8 channels shown at once, Space pauses, arrows, Page Up and Down, Home, End, Q, A; export of
  visible channels only; Classic help adds conditional logging and channel config with alarm. V2 changelog: 16 channels on the
  log (2.015), tabs with keys 1 to 6 (2.041), Scope, Graph and Quick tune toolbar icons (2.167). V2 logs at a fixed 25 Hz [help2:
  graphLog.html; help1: graphLog.html; pdf: changelog2, migration p5]. Files `.emublog` and `.emulog`; EDL1 `*.bgc` logs are
  associated with the Classic client [pdf: changelog1].
- Autotune and Dyno help are word for word the same in V2 and Classic. Their Dyno parameters: `RPM ratio` (raw 200, divider 100,
  speed divided by RPM times 100), `Filter power` (1 to 32, default 2), `Aero correction` (default on), `Show AFR`, `Show MAP`,
  `Show IAT`, `Min RPM`, `Max RPM`; no drivetrain efficiency [def2: dynoRPMRatio, dynoFilerPower, dynoEnableAeroCorr,
  dynoShowAFR, dynoShowMAP; def1: dynoRPMRatio; help2: other_dyno.html]. The V2 help says the dyno estimates power at the wheels.
- Firmware upgrade: the Classic manual adds that parameters and tables are imported automatically afterwards and the device
  is then switched off and on [pdf: manual-classic p13]. Classic versions: a third digit marks a client-only change [pdf:
  manual-classic p12]. Classic client 1.227 detects Classic V3 firmware for downgrade [pdf: changelog1].
- Desktops: Classic manual: ten desktops, Ctrl+1 to Ctrl+7 [pdf: manual-classic p18]. Default layouts ship with windows placed:
  V2 29, Classic 34, V3 none [client2: XML/programDefault.emublayout; client1: XML/programDefault.emulayout].
- User defined CAN stream (V2): needs `CAN-Bus dashboard` = User Defined; up to 8 messages, 3 of them RX; per message up to 15
  channels, 32 in total [help2: CANuserDefinedStream.html]. V3 works alongside other CAN options [pdf: migration p5].

## 11. Flaws to look for

- Online edits with no Make permanent: Logbook `Last make permanent` older than the session, no new QuickSave file (sections 1, 2).
- Project file and ECU disagree after offline edits: no Compare project run, table differences left unresolved (section 3).
- An imported V2 project used without reading the importer messages; trigger angle and firing order unchecked, no timing light
  check (section 3, [migration-v2-v3.md](migration-v2-v3.md)).
- A strategy missing from the tree assumed off, though it may still run (section 6).
- `rpmBins` or `mapBins` edited without re-checking `veTable`, `ignTable`, `dwellRPMCorr`: cells now sit at other points
  (section 7).
- Autotune applied to a `VE table` other than the logged one, without a Lambda target, or on a log mostly rejected by
  `autoTuneRejectionReason` (section 9).
- A sensor table from a wizard whose pull-up `Rx` does not match the wiring (section 8).
- A `.emub3` that is a zip of `.crypted` files: firmware newer than the client; unreadable here (section 4).
- Status bar or log codes the help lists but the Log definition lacks (`ignError` 3 and 4) (section 5).
- Windows-side flaws (dyno, scope, logging): see [software-tools.md](software-tools.md).

# EMU Black: project files and the definition XML

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- 1. File types
- 2. The project XML: root, variables, tables
- 3. Values: raw, divider, offset, radix
- 4. Tables: hex data, cell order, axes
- 5. User names, user functions, comment, checksums
- 6. Encrypted projects and the device password
- 7. Partial files, presets and other client files
- 8. The definition XML: memorymap
- 9. The definition XML: configuration
- 10. Versions: which definition, 1.0 and 0.000
- 11. Projects older than the client
- 12. Reading a file without the scripts
- 13. V2 and Classic differences
- 14. Flaws to look for

`emublack_project.py show <name>` prints values, `emublack_project.py explain <name>` the definition entry and
help. Migration of a `.emub` to V3: [migration-v2-v3.md](migration-v2-v3.md). Log formats: [logging.md](logging.md).

## 1. File types

| Extension | What | Format |
| --- | --- | --- |
| `.emub3` | V3 project [pdf: guide3 p6, p8] | Plain XML (section 2) or a zip of four `.crypted` members (section 6) [maps: AUDIA3_R32_BUB_FW_3_057_V1, Lexus_is200_1GFE_3_069_V1] |
| `.emub` | V2 project; V3 opens it only through File / Import EMU BLACK V2 project [pdf: guide3 p8, p73] | Plain XML, same schema [maps: Honda_Civic_K20A2] |
| `.emu` | Classic project [pdf: manual-classic p14] | Plain XML, same schema [maps: Honda S2000 F20C] |
| `.emublog3`, `.emublog`, `.emulog` | Logs of V3, V2, Classic [pdf: guide3 p6, p73; manual-classic p14] | See [logging.md](logging.md) |
| `.bgc` | Classic log, read by Data Master [pdf: datamaster-changelog p13] | Not documented here; [logging.md](logging.md) |
| `.csv` | Graph Log export (only visible or all channels, chosen rate; channels slower than the rate at 25 Hz) [pdf: guide3 p50, p51] | Text |
| `.emubscp3`, `.emubscp`, `.emuscp` | Scope trace V3, V2, Classic [pdf: guide3 p6, p75; howto-files p4] [help1: scope.html] | Not documented; no sample |
| `.emublayout` | V3 and V2 desktops [pdf: guide3 p6, p19, p21] | XML `<desktops version="1.0">` with `<windows>`, `<tabs>`, `<logTabs>`, `<logGraphWindows>` [client: XML/programDefault.emublayout] |
| `.emulayout` | Classic desktops [pdf: manual-classic p14] | Same root [client1: XML/programDefault.emulayout] |
| `.emut` | Not named in any guide, help or manual | A partial project holding one table (section 7) [maps: Oil_temp_sensor_calibration_pack] |
| `autotune.definition` | Input of the DBW autotune, in `XML/dbw/` | A partial project, `version="2.113"`, 24 symbols [client: XML/dbw/autotune.definition] |

The Classic manual names the Classic scope file `*.emuscope` [pdf: manual-classic p14]; the Classic and V2
help name it `*.emuscp` [help1: scope.html] [help2: scope.html]. The V2 help still names `*.emu` and
`*.emulog` for the V2 client [help2: menu.html, graphLog.html]; the V2 base maps are `.emub`.

Client folders: a folder per device under My Documents / EMU_BLACK_V3, named after the serial number
unless renamed, holding configurations, projects and logs; a QuickSave subfolder receives a copy of
the calibration on every Make permanent (F2) [pdf: guide3 p6] [help: GeneralHelp#connection_projects_files].
The File menu table gives the QuickSave path as MyDocuments/EMU_BLACK/DeviceName/QuickSave [pdf: guide3 p8].
Not part of any project: the Vehicle VIN, kept in its own ECU memory area [pdf: guide3 p71].

## 2. The project XML: root, variables, tables

From the V3 base map [maps: AUDIA3_R32_BUB_FW_3_057_V1]:

    <?xml version="1.0" encoding="UTF-8"?>
    <project version="3.057">
      <variables>
        <symbol name="variablesChecksum" value="27918" storage="word" type="value"/>
        <symbol name="rpmLimit" value="6600" storage="word" type="value"/>
        <symbol name="iatSensorCal" value="0" storage="eTmpSensorCal" type="struct"/>
        ...
      </variables>
      <tables>
        <symbol name="veTable" storage="u12" width="16" height="20" data="1AC 1C9 1EC ..."/>
        ...
      </tables>
      <userNames> <userName id="0" default="Injector 1" name=""/> ... </userNames>
      <userFunctions ver="1"> <function .../> ... <operator .../> ... </userFunctions>
    </project>

- `version`: firmware/definition version, three decimals (section 10).
- Every symbol of the definition is written, in definition order, settings at default included: the
  3.057 map has 1336 variables and 428 tables, the same names and order as `version3_057.xml` [maps:
  AUDIA3_R32_BUB_FW_3_057_V1]
  [client: XML/Project/version3_057.xml].
- Variable `<symbol>`: `name`, `value` (decimal integer, negative with a minus sign: `ignitionTrim4`
  `-3`), `storage`, `type` (`value`, `bool`, `paramList`, `struct`) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- In the project, `storage` loses the bit width: a definition `ubyte:1` is written `ubyte` (`enableBaro`)
  [maps: AUDIA3_R32_BUB_FW_3_057_V1] [def: enableBaro]. `type` loses the list name: `paramList:switches` is written
  `paramList` [maps: AUDIA3_R32_BUB_FW_3_057_V1].
  Read storage and option texts from the definition, not from the project.
- Struct symbols (`iatSensorCal`, `cltSensorCal`, `genericTempSensorCal`: `eTmpSensorCal`;
  `genericPressSensorCal`: `ePressureSensorCal`) are written with `value="0"` and no fields, in every
  V3, V2 and Classic base map [maps: AUDIA3_R32_BUB_FW_3_057_V1, Honda_Civic_K20A2, Honda S2000 F20C]. The struct
  fields (sensor wizard choice, bins, resistances
  [def: struct eTmpSensorCal]) are therefore not in the file; the calibration itself is in tables.
- Table `<symbol>`: `name`, `storage`, `width`, `height`, `data` (section 4). No divider, unit or axis
  names: all from the definition.

## 3. Values: raw, divider, offset, radix

Displayed value = file value / `divider` for plain symbols [assumed: consistent with every check below]:
`rpmLimit` 6600, divider 1, rpm [def: rpmLimit]; `veTable` cell 0x190 = 400, divider 10, shows 40.0 %
[def: veTable]; `lambdaTable` cell 0x62 = 98, divider 100, λ 0.98 [def: lambdaTable] [maps: AUDIA3_R32_BUB_FW_3_057_V1].

Storage types in the three definitions (size and sign follow from the name and the declared ranges;
the definition states no byte sizes):

| Storage | Meaning | Evidence |
| --- | --- | --- |
| `ubyte`, `sbyte` | 8 bit unsigned, signed | ranges 0..255, -120..120 (`ignTable`) [def: ignTable] |
| `word`, `sword` | 16 bit unsigned, signed | `variablesChecksum` max 65535; `cltBinsCranking` -40..250 [def: variablesChecksum, cltBinsCranking] |
| `u12` | 12 bit unsigned, tables only (8 in V3: `veTable`, `veTable2`, `accCLTFactor`, `crankingCorrTbl`...) | max 4000 or 900 [def: veTable] |
| `ubyte:1` .. `ubyte:6` | Bit field of N bits, variables only | `ubyte:6` max 63 (`vwEngineCode`) [def: vwEngineCode] |
| `eTmpSensorCal`, `ePressureSensorCal` | Struct, 7 or 6 fields | [def: struct eTmpSensorCal, struct ePressureSensorCal] |
| `string16`, `string32` | Text, V2 and Classic only (section 13) | [def2: password, copyrightsStr] |

V3 counts: variables `ubyte` 749, `ubyte:1` 211, `word` 245, `sbyte` 69, `ubyte:2` 31, `ubyte:4` 12,
`ubyte:3` 9, `sword` 6, `ubyte:6` 5, `ubyte:5` 2, structs 4; tables `ubyte` 231, `word` 90, `sbyte` 52,
`sword` 47, `u12` 8 [client: XML/Project/version3_061.xml]. Byte order, bit packing and padding in ECU
memory: not documented. The summed symbol sizes do not equal `variableSize`/`tablesSize` in any of the
three lines, so the memory layout cannot be rebuilt from the definition.

`offset` (40 symbols `-100`, 10 `-40`, 2 `0` in V3) [client: XML/Project/version3_061.xml]. The file
already holds the shifted value: `TPSScaleTbl` (`ubyte`, offset -100) holds `-32 -64` in the map, which
no unsigned byte can be; the help reads -100 % at full throttle as full fuel cut and 0 % as no
correction, which matches the file numbers as displayed percent [def: TPSScaleTbl] [maps: AUDIA3_R32_BUB_FW_3_057_V1]
[help: Enginestart#Cranking/FuelTPScorrection]. Likewise `warmupTbl` (offset -100): map cells `0x32` = 50
read as +50 %, with 0 % meaning no change [help: Enginestart#Warmup/Warmup1] [maps: AUDIA3_R32_BUB_FW_3_057_V1]. So:
displayed =
file value / divider; the ECU byte is file value minus offset [assumed from these two tables].
`min`/`max` of offset symbols are not on one scale: `TPSScaleTbl` 0..100 and `fuelIATCorr` 50..200 are
byte values (displayed -100..0 %, -50..+100 %), `customTemperatureFailSafe1` -40..250 is displayed
[def: TPSScaleTbl, fuelIATCorr, customTemperatureFailSafe1].

`radix="16"`: shown in hex, stored decimal in the file: `canFrame600` `value="1536"` = 0x600
[def: canFrame600] [maps: AUDIA3_R32_BUB_FW_3_057_V1]. `cylindersDependent="1"` (58 symbols, per-cylinder settings
such as
`knockSensorGainCyl1`) [def: knockSensorGainCyl1]: meaning not documented. `prec` (decimal places shown)
on 38 tables [def: lambdaTable]. One symbol has the typo `divide="1"` instead of `divider`
[def: egtAlarmInvOutput].

Paramlists: `type="paramList"` uses the `<paramlist>` of the same name, `type="paramList:X"` the list `X`
(all 190 references resolve in 3_061) [client: XML/Project/version3_061.xml]. `<list name value>` order is
display order, not value order (`canBUSDash`: 0, 17, 61, 4, 63...) [enum: canBUSDash]. `max` does not bound
a paramlist: `fuelingType` has `max="1"` but options 0 to 4 [def: fuelingType] [enum: fuelingType]. Look
options up by value. `export` on 123 paramlists (`1` or `0`): meaning not documented.

## 4. Tables: hex data, cell order, axes

- `data` is space-separated **hexadecimal** without prefix, negative with a minus sign (`-32`, `-A0`),
  not two's complement [maps: AUDIA3_R32_BUB_FW_3_057_V1] [client2: XML/DBW/BOSCH 0 280 750 474.emub].
- Cell order: row-major, X (`width`, `xBins`) runs fastest, one row per Y bin (`height`, `yBins`).
  Evidence: `crankingCorrTbl` 8 x 5 (`xBins="cltBinsCranking"`, `yBins="crankRevCntBins"`); the map data
  falls along each 8-cell row (warmer coolant) and from row to row (100, 88, 48, 20, 7 in column 1 as
  crank revolutions 1, 2, 3, 10, 32 pass) [def: crankingCorrTbl] [maps: AUDIA3_R32_BUB_FW_3_057_V1]. `veTable` 16 x
  20: each 16-cell
  row rises with `mapBins` [def: veTable] [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Main tables: `veTable`, `ignTable` X = `mapBins` (16), Y = `rpmBins` (20); `lambdaTable` X = `mapBinsL8`,
  Y = `rpmBins10` [def: veTable, ignTable, lambdaTable]. The X axis carries the load; which channel it
  is (MAP or TPS) depends on the load strategy, see [fuel.md](fuel.md). "Load on Y axis" in the options
  only turns the display of VE, AFR and IGN tables [pdf: guide3 p29, p64]; `loadOnYAxis="1"` is the
  shipped default [client: XML/config.xml]. File order is unaffected.
- A bins table has `bins="1"`; `logdep` names the log channel that moves the cursor (`RPM`, `MAP`, `TPS`,
  `CLT`...) [def: rpmBins]. A 2D table has `height="1"` (4 V3 tables omit `height`) and only `xBins`.
- Definition defaults: one value is decimal and fills every cell (`ignTable2` default `20`, unused in
  the map, file cells `14` = 20; `veTable2` `400`, file `190`); a list is hex in cell order, whether or not
  `defHex="1"` is set (`rpmBins10` `75E 997 ...`, no `defHex`, equals the map data) [def: ignTable2,
  veTable2, rpmBins10] [maps: AUDIA3_R32_BUB_FW_3_057_V1]. `crankRevCntBins` mixes in `0xa 0x20` [def: crankRevCntBins].
- `step`, `stepFine`, `stepCoarse`: edit increments [def: veTable]. `isReadOnly="1"`: only
  `fprDeltaCorrection` [def: fprDeltaCorrection]. `desc`: axis or value label.
- `commentData` (64 bytes, `ubyte`) holds the project comment [def: commentData]; menu Other/Project comment, a
  wizard `eComment` [menu: Other/Project comment]. The comment is kept in ECU and project, max 64 characters
  [help: Other#Projectcomment] [pdf: guide3 p41]. Character encoding: not documented.

## 5. User names, user functions, comment, checksums

`<userNames>`: 87 `<userName id default name>` (V3 3.057), ids 0 to 86 from "Injector 1" through outputs,
H-bridges, ignition outputs, analog inputs, CAN analog inputs, switches, user switches, latching,
rotary, CAN switches to "Rotary switch CAN 4" [maps: AUDIA3_R32_BUB_FW_3_057_V1]. `name=""` means the default is
used. Up to 16
characters; names show in the Assigned Outputs and Inputs window and in logs; set in Menu / Tools
[help: GeneralHelp#user_names].

`<userFunctions ver="1">`: 12 `<function id name output value opStartIdx numOps action invert>`, then 32
`<operator id value channelIdx timeOn timeOff flags operator orGroup>` [maps: AUDIA3_R32_BUB_FW_3_057_V1]. A function
uses `numOps`
operators from the shared pool starting at `opStartIdx` ("intake f": 0, 2; "Launch": 2, 1) [maps:
AUDIA3_R32_BUB_FW_3_057_V1]. 12
functions and 32 operators, AND within a group, OR between groups; name max 8 characters
[help: Functions#Functions]. Codes of `operator`, `channelIdx`, `flags`, `action`: see
[functions.md](functions.md). The same content is also in the table `userFunctions` (380 bytes, desc
"User CAN Stream" copied by the vendor) [def: userFunctions]: in the map it decodes as 12 records of 13
bytes (8 name bytes in ASCII, so "intake f" is cut at 8, then `output`, two bytes, `opStartIdx`,
`numOps`) and 32 operator records of 7 bytes (value as 16-bit little endian, then `channelIdx`) [maps:
AUDIA3_R32_BUB_FW_3_057_V1].
Which copy the client reads when they disagree: not documented. `userCANStream` (315 bytes) has no
expanded element [def: userCANStream].

`variablesChecksum`, `tablesChecksum` (`word`, shown hex) are the first two variables [def:
variablesChecksum, tablesChecksum]. Algorithm, and whether the client checks them on load: not
documented. A script that edits values leaves them unchanged; test by loading the edited file in
the client.

## 6. Encrypted projects and the device password

Three V3 base maps are a zip, not XML, each with the same four members (unzip -l only):

| Map | `projectemublackv3.crypted` | `variables.crypted` | `tables.crypted` | `data.crypted` |
| --- | --- | --- | --- | --- |
| `AUDIA3_R32_BUB_FW_3_047_V1` (shipped in the 3.061 client) | 170456 | 1440 | 9744 | 800 |
| `Ford_Focus_ST225_MK2_FL_FW_3_066_V1` | 178152 | 1456 | 10016 | 800 |
| `Lexus_is200_1GFE_3_069_V1` | 178104 | 1456 | 10016 | 800 |

So encryption is not tied to firmware newer than the client: the 3.047 map ships with 3.061 next to
the plain 3.057 map of the same car [client: Base maps/AUDIA3_R32_BUB_FW_3_047_V1.emub3]. For 3.047 the
`variables` and `tables` members match `variableSize`/`tablesSize` of `version3_047.xml` (1440, 9744)
[client: XML/Project/version3_047.xml]; 10016 is larger than 3.061's 9904, so 3.066 and 3.069 have a
bigger table area than any shipped definition. The scripts cannot read these files; never decrypt.

What the sources say: Tools / Device password locks the ECU (padlock in the status bar); after a
restart the password is needed to connect; QuickSave on Make permanent is off while protected. On
connecting to a protected ECU: Quit, Enter password, Load package (an encrypted settings package,
accepted if saved with the same password as in the ECU; "not yet available"), Restore to default
(erases data and password) [pdf: guide3 p42] [help: GeneralHelp#device_password]. The protection is
cryptographic and a lost password leaves only a factory reset [pdf: migration p6]. Which save path
writes the zipped `.crypted` form (Save project as, a protected ECU, base map export): not documented.
Save project as XML exists beside Save project as [pdf: guide3 p8]; what differs: not documented.

## 7. Partial files, presets and other client files

A partial file uses the project schema with only some symbols, usually `version="1.0"`:

- Trigger wizard presets, 11 files, 71 to 77 variables each (`primTrigSensorType`, `numCylinders`,
  `firingOrder1`...) [client: XML/triggers/VW R32 BUB BFH.xml]. The Trigger wizard sets trigger, firing
  order, coils and injectors [help: Ignition#Triggerwizard]. See [trigger.md](trigger.md).
- V2 and Classic throttle presets, `XML/DBW/*.emub` and `*.emu` (both extensions in both clients):
  `etc*` PID values and tables [client2: XML/DBW/BMW M3 E46.emu] [client1: XML/DBW/bosch_0280750030.emu].
  A Classic preset repeats symbols (`etcNegativekP`, `etcIdleRange` twice) and table sizes differ from
  the V2 ones (`etckPTbl` 15 x 10 against 15 x 16) [client1: XML/DBW/bosch_0280750030.emu]. The V3 client
  has no `XML/DBW` folder, only `XML/dbw/autotune.definition`. See [dbw.md](dbw.md).
- `.emut`: one `oilTempCal` table, 16 cells, `version="1.0"` [maps: Oil_temp_sensor_calibration_pack]. 16
  cells fit the V2 and Classic `oilTempCal`; V3 has 10 [def: oilTempCal] [def2: oilTempCal]. That it is
  the file of the table toolbar's Save 2D table [pdf: guide3 p22] is [assumed]. A table can also be
  loaded from a project by switching the open dialog mask to `.emu` [pdf: guide3 p26]. The extension of
  Save parameters (parameter block) files [pdf: guide3 p22]: not documented.
- `XML/Sensors.xml`: `<tempSensors>` (23, three temperature/resistance points), `<pressureSensors>`,
  `<injectors>` (127, 12 hex values), `<coils>` (14, 12 hex values) [client: XML/Sensors.xml]; used by the
  wizards [pdf: guide3 p30]. Units of the injector and coil values: see [sensors.md](sensors.md).
- `XML/config.xml`: `colorScheme`, `loadOnYAxis` [client: XML/config.xml].
- The V2 client has a stray copy of `version2_087.xml` in `XML/` (same content as in `XML/Project`)
  [client2: XML/version2_087.xml].

## 8. The definition XML: memorymap

`XML/Project/versionN_NNN.xml` has the root `<project>` with `<memorymap>` and `<configuration>`; in 3_061
[client: XML/Project/version3_061.xml] the memorymap holds:

- `<tablesSize value>` 9904, `<variableSize value>` 1456 (3_057 to 3_061; 3_047: 9744, 1440).
- `<structures>`: `<struct name>` with field `<symbol>`s.
- `<variables>`: 1343 `<symbol>`, 190 `<paramlist>`, one `<description>`.
- `<tables>`: 428 `<symbol>`.

Variable attributes: `name storage type divider unit default min max`, sometimes `radix`, `offset`,
`cylindersDependent`, `initMask` (once: `nitrousToFuelRatio` `initMask="fuel"`). Table attributes:
`name storage width height divider unit min max default desc`, plus `xBins yBins bins logdep defHex step
stepFine stepCoarse prec offset isReadOnly` (sections 3, 4) [client: XML/Project/version3_061.xml].

`<paramlist name export>` with `<list name value>`; `fuelingType` options also carry `initMask="fuel"`
[enum: fuelingType]. `<description paramValue0="Volkswagen" paramValue1="Golf R32" paramValue2="Audi"
paramValue3="Audi A3 2006">` holds `<list name="CAN switch 1" userName="BRAKE_SWITCH"/>` to "CAN switch 8"
(`ESP_SWITCH`), after the `canBUSDash` list [client: XML/Project/version3_061.xml]. Its use is not
documented; it reads as default names of CAN switches for the VW/Audi dash streams [assumed].

## 9. The definition XML: configuration

The menu tree. Elements and attributes in 3_061 [client: XML/Project/version3_061.xml]:

| Element | Attributes | Use |
| --- | --- | --- |
| `<item>` | `name icon` | 21 top menus (Sensors and inputs, Fueling, Other, Functions, Outputs...) |
| `<group>` | `name` | Folder |
| `<paramblock>` | `name`, `windowName` | One parameters window |
| `<param>` | `name variable color initMask scolor` | Display name of a variable |
| `<table>` | `name variable wndClass wndParam1 wndParam2 windowName` | Display name of a table; `wndClass` picks a special editor (`eTable3DWithLoad` for VE, `eTable3DIgnition`, `eRotarySwitchTable`...) |
| `<wizard>` | `name wndClass wndParam1..3` | 11 tools: sensor, injector, coil, trigger wizards, Autotune, DBW autotune, Project comment, User defined CAN. `wndParam` names the tables and struct it writes (`iatTbl`, `iatSensorCal`) |
| `<rule>` | `arg1 cond1 arg2 action atrgt1..N` | 281, all inside paramblocks |
| `<function name>` | | `Fn 1` to `Fn 12` under Functions |
| `<logGroup name>` | | 19 log channel groups; help has a matching item (`Cruisecontrol/logGroup_Cruisecontrol`) [help: Other] |
| `<symbol>` | as in memorymap | 15, inside configuration |

Menu paths are the `name`s from `<item>` down to the paramblock: `rpmLimit` is "RPM Limit" in
Fueling/Fuel cut [menu: Fueling/Fuel cut; def: rpmLimit]; `veTable` is "VE table 1" in
Fueling/Fuel tables [menu: Fueling/Fuel tables; def: veTable].

Rules: `arg1` is the display name of a param in the same paramblock; `cond1` one of `eq` (215), `neq`
(38), `true`, `false`, `gt`, `gte`, `lt`, `lte`; `arg2` a raw value or, for `veto`, another param's
display name; `action` `disable` (124), `enable` (85), `gray` (35), `control` (27), `veto` (10); `atrgtN`
the display names acted on [client: XML/Project/version3_061.xml]. Example: Sensor type `neq` 3 disables
"AFR at 0V", "AFR at 5V", "Ext. controller input". `veto` pairs compare two params ("Cranking threshold"
`lte` "Engine stall rev limit"). Exact semantics of `gray`, `control` and `veto`: not documented.
A greyed or disabled param still has its value in the project.

`initMask` on 136 params (`ignition` 36, `canBus` 26, `vss` 16, `knock` 15, `eventQueueAndFuel` 13, `fuel` 9,
`sensors` 8, `tpsPpsDbw` 6...) [client: XML/Project/version3_061.xml]: meaning not documented; it names the
firmware subsystem tied to the setting [assumed]. `color` (1265 params): meaning not documented.

The log channel definition (`XML/Log/versionN_NNN.xml`) is a separate file: [log-channels.md](log-channels.md).

## 10. Versions: which definition, 1.0 and 0.000

`version="3.057"` selects `XML/Project/version3_057.xml`; V2 `2.100` selects `version2_100.xml`, Classic
`1.168` `version1_168.xml`. Checked by symbol sets: each map's names and table sizes equal its definition
(V2 and Classic: except `passwdEnabled`, `password`, section 13) [maps: AUDIA3_R32_BUB_FW_3_057_V1,
Honda_Civic_K20A2, Honda S2000 F20C] [client: XML/Project]. Shipped:
V3 `version3_000` to `3_061` and `V2/version2_174.xml` for the V2 importer [client: XML/Project]; V2
`version2_000` to `2_175` (176) [client2: XML/Project]; Classic `version0_256`, `0_972` to `0_999`,
`1_000` to `1_227` [client1: XML/Project]. Neighbouring versions often share the symbol set but not
scaling (section 11).

`version="1.0"` is not a firmware: every partial preset carries it (triggers, DBW, `.emut`) [client:
XML/triggers] [client2: XML/DBW], and three Classic base maps (`Nissan S13 CA18DET`, `Toyota Aristo 2JZ-GTE
VVT-i`, `Toyota Celica ST205 3S-GTE idle only`) [maps: Nissan S13 CA18DET, Toyota Aristo 2JZ-GTE VVT-i].
`version="0.000"` is on eight Classic base maps
[maps: Toyota Supra Mk4 2JZ-GTE, GM LS7 idle only]. Neither names a definition file. By symbol set they match: S13
1_037/1_038, Aristo 1_053, Celica
1_015/1_016, Supra Mk4 (0.000) 1_167 to 1_169, Supra Mk3 1_161, Audi RS4 1_163/1_164, LS7 1_119/1_120,
Evo IX 1_171 to 1_173, Evo IV-VIII 1_114 to 1_117, S54B32 1_185 to 1_188 [maps: Mitsubishi Lancer Evo IX 4G63 idle
only, BMW E46 M3 S54B32 partially mapped]. For such a file pick the
definition by matching names and table sizes, and treat scaling as unconfirmed when the candidates
differ. Why the client wrote these values: not documented.

## 11. Projects older than the client

A project lacks every symbol added after its version: 3.057 to 3.061 adds 7 (`coolantFanForceOnInput`,
`dsgEmulationDisableABS2`, `evoXICSprayIdnicator`, `vvtCam1OverrideTarget`, `vvtCam1DCOverridedTarget`,
`vvtCam2OverrideTarget`, `vvtCam2DCOverridedTarget`) and rebinds two lists (`flatShiftInput` to
`switchesWithoutFunctions`, `mainRelayControlOutput` to `auxOutputsCanDash`) [client: XML/Project/version3_057.xml,
XML/Project/version3_061.xml]. 3.047 to 3.061: 58 added, 30 removed (the `lc*` launch PID set, `dyno*` options), 13
changed, among them `failSafeCLTValue` `sbyte` to `sword`, `diffCtrlTPSBin` `ubyte` divider 2 to `word`
divider 10, `idleIgnitionTargetTbl` 4 x 1 to 4 x 4 [client: XML/Project/version3_047.xml]. V2 2_174
(in the V3 client) and 2_175 differ in one bit width (`mavericProductionYear`) [client:
XML/Project/V2/version2_174.xml] [client2: XML/Project/version2_175.xml].

What value the client gives an added symbol when it opens an older project or upgrades firmware: not
documented; the definition `default` is the likely candidate [assumed]. Always decode a file with its
own version's definition, never the newest.

## 12. Reading a file without the scripts

1. Check the first bytes: `PK` is the encrypted zip (section 6), `<?xml` is readable.
2. Read `<project version>`; open the definition of that version from the matching client
   (`XML/Project/versionX_YYY.xml`); for `1.0`/`0.000` match symbol sets (section 10).
3. For a variable, find its `<symbol>` in `<memorymap><variables>`: storage, divider, unit, offset; for
   `paramList` look up `value` in the list (section 3).
4. For a table, find width, height, `xBins`, `yBins`; split `data`, parse each item as signed hex, divide
   by the divider; row r, column c is item r x width + c; read the bins tables the same way.
5. For the display name and menu path, search `variable="<name>"` in `<configuration>`.
6. For help, search the display name in `Resources/Help/EN/*.xml` (V3) or `Help/EN/*.html` (V2, Classic).

## 13. V2 and Classic differences

- Root and sections: V2 has `<variables>`, `<tables>`, `<userNames>` with 17 `<outputName id name>` and 85
  `<inputName id name>` (no defaults; input ids are not consecutive: 60 to 65, 7, 6...); no
  `<userFunctions>` [maps: Honda_Civic_K20A2]. Classic has only `<variables>` and `<tables>`: none of 25
  base maps has `<userNames>` [maps: Honda S2000 F20C, GM LS2]. No checksum symbols in V2 or Classic definitions
  [client2: XML/Project/version2_175.xml; client1: XML/Project/version1_227.xml].
- V2 definitions 2_000 to 2_152 start with a `word` symbol `dummy` (in the 2.100 map); 2_175 has none
  [client2: XML/Project/version2_100.xml,
  XML/Project/version2_175.xml].
- Strings: `string16`/`string32` symbols are written `storage="char"` with the text in `value`, padded
  with spaces in Classic (`copyrightsStr` "mc" plus spaces) and empty in V2 [maps: Honda S2000 F20C,
  Honda_Civic_K20A2]. V2 has `po1Name` to `po8Name` (User name of parametric outputs, Outputs/Parametric)
  [def2: po1Name; menu2: Outputs/Parametric/Param. output 1].
- Password: V2 and Classic define `passwdEnabled` and `password` (`string16`) with Copyrights and Contact
  info, under Other/Password protection (V2) and Other/Protection (Classic) [def2: passwdEnabled, password;
  menu2: Other/Password protection; def1: password; menu1: Other/Protection]. The projects never contain
  these two symbols [maps: Honda_Civic_K20A2, Honda S2000 F20C]. The V2 help: the password guards all data and logs;
  without it only a factory
  reset [help2: other_passwordprotection.html]. No encrypted V2 or Classic project exists in the sources.
- Schema extras: `movable="0"` on 8 V2 variables (`scndFRAssignInj1`...) [def2: scndFRAssignInj1];
  `reinterpolationType` on one table in V2 and Classic; a V2 table with a `data` attribute in the
  definition (`etcPosBins`) [def2: etcPosBins]; struct `ePIDParameters` (kP, kI, kD, divider 4)
  [def1: struct ePIDParameters]; V2 `boostTarget1`/`2` use `divider="-2"` with `offset="50"`, meaning not
  documented (V2 maps hold `32` in unused cells) [def2: boostTarget1] [maps: Honda_Civic_K20A2]. V2 `<configuration>`
  has no
  `<function>` or `<logGroup>`; Classic has no `<group>` either [client2: XML/Project/version2_175.xml]
  [client1: XML/Project/version1_227.xml]. V2 has a param attribute typo `olor`
  [client2: XML/Project/version2_175.xml].
- V2 has `offset` on only 4 tables (`boostTarget1`/`2`, two temperature calibrations); Classic has
  none: `oilTempCal` (16 cells, no offset) holds plain °C, `C8` = 200 °C in the calibration pack
  screenshot [def1: oilTempCal] [maps: Oil_temp_sensor_calibration_pack].
  Recheck every scaling against the line's own definition.
- Sizes: V2 2_175 `tablesSize` 10200, `variableSize` 1520; Classic 1_227 10185, 1538 [client2:
  XML/Project/version2_175.xml; client1: XML/Project/version1_227.xml].

## 14. Flaws to look for

- A `.emub3` that starts with `PK`: encrypted, cannot be read or diffed (section 6).
- `version` decoded with a newer definition: wrong scaling where storage or divider changed
  (`failSafeCLTValue`, `diffCtrlTPSBin` between 3.047 and 3.061) (section 11).
- `1.0` or `0.000` project read as the newest Classic definition: several candidates, scaling unchecked.
- Table data parsed as decimal or as two's complement: `-32` is -50, `14` is 20 (section 4).
- Rows and columns swapped because the display had "Load on Y axis" set: file order is X fastest.
- Offset tables read as raw bytes: `warmupTbl` 50 means +50 %, `TPSScaleTbl` -100 means fuel cut.
- A paramlist value checked against `max`, or an option text taken from the list position instead of
  `value` (`fuelingType`, `canBUSDash`).
- Function names longer than 8 characters or more than 32 operators in total (section 5).
- A preset or `.emut` merged whose table size differs from the target definition (16-cell `oilTempCal`
  into V3's 10, `etckPTbl` 15 x 10 against 15 x 16).
- Checksums left stale after a script edit; client behaviour not documented (section 5).
- A V2 `.emub` expected to carry its password or a Classic `.emu` expected to carry user names: neither
  is in the file.

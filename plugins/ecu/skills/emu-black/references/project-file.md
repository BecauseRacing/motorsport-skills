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
- 8. Projects older than the client
- 9. Reading a file without the scripts
- 10. V2 and Classic differences
- 11. Flaws to look for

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

- `version`: firmware/definition version, three decimals ([project-file-definition.md](project-file-definition.md) section 3).
- Every symbol of the definition is written, in definition order, settings at default included: the
  3.057 map has 1336 variables and 428 tables, the same names and order as `version3_057.xml` [maps:
  AUDIA3_R32_BUB_FW_3_057_V1] [client: XML/Project/version3_057.xml].
- Variable `<symbol>`: `name`, `value` (decimal integer, negative with a minus sign: `ignitionTrim4`
  `-3`), `storage`, `type` (`value`, `bool`, `paramList`, `struct`) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- In the project, `storage` loses the bit width: a definition `ubyte:1` is written `ubyte` (`enableBaro`)
  [maps: AUDIA3_R32_BUB_FW_3_057_V1] [def: enableBaro]. `type` loses the list name: `paramList:switches` is written
  `paramList` [maps: AUDIA3_R32_BUB_FW_3_057_V1].
  Read storage and option texts from the definition, not from the project.
- Struct symbols (`iatSensorCal`, `cltSensorCal`, `genericTempSensorCal`: `eTmpSensorCal`;
  `genericPressSensorCal`: `ePressureSensorCal`) are written with `value="0"` and no fields, in every
  V3, V2 and Classic base map [maps: AUDIA3_R32_BUB_FW_3_057_V1, Honda_Civic_K20A2, Honda S2000 F20C]. The struct fields (sensor
  wizard choice, bins, resistances [def: struct eTmpSensorCal]) are therefore not in the file; the calibration itself is in tables.
- Table `<symbol>`: `name`, `storage`, `width`, `height`, `data` (section 4). No divider, unit or axis
  names: all from the definition.

## 3. Values: raw, divider, offset, radix

Scaling rules, settled on all readable base maps (204 project files) with the definitions:

- Displayed = file value / `divider`. A **negative divider multiplies**: `engineTorqueNm` (divider -5,
  max 248) reaches 1240 Nm [def: engineTorqueNm]. Divider 0 counts as 1.
- `min`, `max` and `default` in a definition are **file values**, not displayed ones: `veTable` default
  400 at divider 10 is 40.0 % [def: veTable].
- `offset` on a project symbol is **not applied** to the display (below).

Examples: `rpmLimit` 6600, divider 1, rpm [def: rpmLimit]; `veTable` cell 0x190 = 400, divider 10, shows
40.0 % [def: veTable]; `lambdaTable` cell 0x62 = 98, divider 100, λ 0.98 [def: lambdaTable] [maps:
AUDIA3_R32_BUB_FW_3_057_V1]. For log channels, raw / divider + offset is [assumed]: supported for V2 by the two samples
under the fitted layout and by gauge ranges ([logging.md](logging.md) sections 11, 12).

Storage types in the three definitions (size and sign follow from the name and the declared ranges;
the definition states no byte sizes):

| Storage | Meaning | Evidence |
| --- | --- | --- |
| `ubyte`, `sbyte` | 8 bit unsigned, signed | ranges 0..255, -120..120 (`ignTable`) [def: ignTable] |
| `word`, `sword` | 16 bit unsigned, signed | `variablesChecksum` max 65535; `cltBinsCranking` -40..250 [def: variablesChecksum, cltBinsCranking] |
| `u12` | 12 bit unsigned, tables only (8 in V3: `veTable`, `veTable2`, `accCLTFactor`, `crankingCorrTbl`...) | max 4000 or 900 [def: veTable] |
| `ubyte:1` .. `ubyte:6` | Bit field of N bits, variables only | `ubyte:6` max 63 (`vwEngineCode`) [def: vwEngineCode] |
| `eTmpSensorCal`, `ePressureSensorCal` | Struct, 7 or 6 fields | [def: struct eTmpSensorCal, struct ePressureSensorCal] |
| `string16`, `string32` | Text, V2 and Classic only (section 10) | [def2: password, copyrightsStr] |

V3 counts: variables `ubyte` 749, `ubyte:1` 211, `word` 245, `sbyte` 69, `ubyte:2` 31, `ubyte:4` 12,
`ubyte:3` 9, `sword` 6, `ubyte:6` 5, `ubyte:5` 2, structs 4; tables `ubyte` 231, `word` 90, `sbyte` 52,
`sword` 47, `u12` 8 [client: XML/Project/version3_061.xml]. Byte order, bit packing and padding in ECU
memory: not documented. The summed symbol sizes do not equal `variableSize`/`tablesSize` in any of the
three lines, so the memory layout cannot be rebuilt from the definition.

`offset` occurs on 52 V3 symbols, 47 tables and 5 variables (`oilTempFailSafe`,
`customTemperatureFailSafe1` to `4`): 40 with `-100`, 10 with `-40`, 2 with `0` [client:
XML/Project/version3_061.xml]. The file already holds the displayed value: `TPSScaleTbl` (`ubyte`, offset
-100) holds `-32 -64` (-50, -100) in the map, which no unsigned byte can be [def: TPSScaleTbl] [maps:
AUDIA3_R32_BUB_FW_3_057_V1]; the help calls it an anti-flood table that suspends fuel at open throttle
[help: Enginestart#Cranking/FuelTPScorrection]. `overrunFuel` holds -100 (`-64`) [def: overrunFuel]
[maps: AUDIA3_R32_BUB_FW_3_057_V1]. `warmupTbl` (offset -100) holds 0 to 57 % in its default (`0`..`39`) and
0 to 50 % in the map (`0x32` = +50 %); 0 = no correction, 100 % = twice the fuel [help: Enginestart#Warmup/Warmup1] [maps:
AUDIA3_R32_BUB_FW_3_057_V1]. So V3 correction tables are 0-based (0 = no correction).
`min`/`max` bound file value minus offset: `TPSScaleTbl` 0..100 and `fuelIATCorr` 50..200 mean displayed
-100..0 % and -50..+100 % [def: TPSScaleTbl, fuelIATCorr]. Exception: `customTemperatureFailSafe1`
(`ubyte`, offset -40) declares -40..250, which reads as displayed °C [def: customTemperatureFailSafe1].

`radix="16"`: shown in hex, stored decimal in the file: `canFrame600` `value="1536"` = 0x600
[def: canFrame600] [maps: AUDIA3_R32_BUB_FW_3_057_V1]. In a changes file for `apply`, give such a
setting as the string `"0x600"`; a bare number is refused. `cylindersDependent="1"` (58 symbols, per-cylinder
settings such as `knockSensorGainCyl1`) [def: knockSensorGainCyl1]: meaning not documented. `prec` (decimal places shown)
on 38 tables [def: lambdaTable]. One symbol has the typo `divide="1"` instead of `divider`
[def: egtAlarmInvOutput].

Paramlists: `type="paramList"` uses the `<paramlist>` of the same name, `type="paramList:X"` the list `X`
(all 498 references to 176 lists resolve in 3_061; 14 of the 190 lists are unused) [client:
XML/Project/version3_061.xml]. `<list name value>` order is display order, not value order (`canBUSDash`:
0, 17, 61, 4, 63...) [enum: canBUSDash]. The list decides validity, not `max`: 263 V3 drop-downs declare a
`max` below their own highest option, for example `fuelingType` `max="1"` with options 0 to 4 [def: fuelingType]
[enum: fuelingType]. Look options up by value. `export` on 123 paramlists (`1` or `0`): meaning not documented.

## 4. Tables: hex data, cell order, axes

- `data` is space-separated **hexadecimal** without prefix, negative with a minus sign (`-32`, `-A0`),
  not two's complement [maps: AUDIA3_R32_BUB_FW_3_057_V1] [client2: XML/DBW/BOSCH 0 280 750 474.emub].
- Cell order: row-major, X (`width`, `xBins`) runs fastest, one row per Y bin (`height`, `yBins`).
  Evidence: `crankingCorrTbl` 8 x 5 (`xBins="cltBinsCranking"`, `yBins="crankRevCntBins"`); the map data
  falls along each 8-cell row (warmer coolant) and from row to row (100, 88, 48, 20, 7 in column 1 as
  the map's `crankRevCntBins` 1, 3, 6, 8, 10 revolutions pass) [def: crankingCorrTbl] [maps: AUDIA3_R32_BUB_FW_3_057_V1].
  `veTable` 16 x 20: each 16-cell row rises with `mapBins` [def: veTable] [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Main tables: `veTable`, `ignTable` X = `mapBins` (16), Y = `rpmBins` (20); `lambdaTable` X = `mapBinsL8`,
  Y = `rpmBins10` [def: veTable, ignTable, lambdaTable]. The X axis carries the load; which channel it
  is (MAP or TPS) depends on the load strategy, see [fuel.md](fuel.md). "Load on Y axis" in the options
  only rotates the display of VE, AFR and IGN tables [pdf: guide3 p29, p64]; `loadOnYAxis="1"` is the
  shipped default [client: XML/config.xml]. File order is unaffected [assumed: the map data above fits
  X fastest; confirm by saving one project with the option on and off].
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
used. Names are up to 16 characters; they show in the Assigned Outputs and Inputs window and in logs; set in Menu / Tools
[help: GeneralHelp#user_names].

`<userFunctions ver="1">`: 12 `<function id name output value opStartIdx numOps action invert>`, then 32
`<operator id value channelIdx timeOn timeOff flags operator orGroup>` [maps: AUDIA3_R32_BUB_FW_3_057_V1]. A function
uses `numOps` operators from the shared pool starting at `opStartIdx` ("intake f": 0, 2; "Launch": 2, 1) [maps:
AUDIA3_R32_BUB_FW_3_057_V1]. 12 functions and 32 operators, AND within a group, OR between groups; name max 8 characters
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
Ask the user for the plain project saved from the client; which menu item produces it is not documented beyond the
guide's File menu: `Save project as..` "Save current project to a new file *.emub3", `Save project as XML..` "Save
current project as XML" [pdf: guide3 p8].

## 7. Partial files, presets and other client files

A partial file uses the project schema with only some symbols, usually `version="1.0"`:

- Trigger wizard presets, 11 files, 67 to 77 variables each (`primTrigSensorType`, `numCylinders`,
  `firingOrder1`...) [client: XML/triggers/VW R32 BUB BFH.xml]. The Trigger wizard sets trigger, firing
  order, coils and injectors [help: Ignition#Triggerwizard]. See [trigger.md](trigger.md).
- V2 and Classic throttle presets, `XML/DBW/*.emub` and `*.emu` (both extensions in both clients):
  `etc*` PID values and tables [client2: XML/DBW/BMW M3 E46.emu] [client1: XML/DBW/bosch_0280750030.emu].
  A Classic preset repeats symbols (`etcNegativekP`, `etcNegativekD`, `etcIdleRange` twice) and has
  `etckPTbl` 15 x 10, where both the V2 2_175 and the Classic 1_227 definitions have 15 x 16
  [client1: XML/DBW/bosch_0280750030.emu] [def2: etckPTbl] [def1: etckPTbl]. The V3 client
  has no `XML/DBW` folder, only `XML/dbw/autotune.definition` (the V2 client has one in
  `XML/DBW` too) [client2: XML/DBW/autotune.definition]. See [dbw.md](dbw.md).
- `.emut`: one `oilTempCal` table, 16 cells, `version="1.0"` [maps: Oil_temp_sensor_calibration_pack]. 16
  cells fit the V2 and Classic `oilTempCal`; V3 has 10 [def: oilTempCal] [def2: oilTempCal]. That it is
  the file of the table toolbar's Save 2D table [pdf: guide3 p22] is [assumed]. A table can also be
  loaded from a project by switching the open dialog mask to `.emu` [pdf: guide3 p26]. The extension of
  Save parameters (parameter block) files [pdf: guide3 p22]: not documented.
- `XML/Sensors.xml`: `<tempSensors>` (19, three temperature/resistance points), `<pressureSensors>`,
  `<injectors>` (127, 12 hex values), `<coils>` (14, 12 hex values) [client: XML/Sensors.xml]; used by the
  wizards [pdf: guide3 p30]. Units of the injector and coil values: see [sensors.md](sensors.md).
- `XML/config.xml`: `colorScheme`, `loadOnYAxis` [client: XML/config.xml].
- The V2 client has a stray copy of `version2_087.xml` in `XML/` (same content as in `XML/Project`)
  [client2: XML/version2_087.xml].

Moved to [project-file-definition.md](project-file-definition.md): The definition XML: memorymap; The definition XML: configuration; Versions: which definition, 1.0 and 0.000.

## 8. Projects older than the client

A project lacks every symbol added after its version: 3.057 to 3.061 adds 7 (`coolantFanForceOnInput`,
`dsgEmulationDisableABS2`, `evoXICSprayIdnicator`, `vvtCam1OverrideTarget`, `vvtCam1DCOverridedTarget`,
`vvtCam2OverrideTarget`, `vvtCam2DCOverridedTarget`), rebinds two lists (`flatShiftInput` to
`switchesWithoutFunctions`, `mainRelayControlOutput` to `auxOutputsCanDash`), lowers `accAsyncMaxRPM` min from
2000 to 500 and changes the `dsgTorqueLosses` default [client: XML/Project/version3_057.xml,
XML/Project/version3_061.xml]. 3.047 to 3.061: 58 added, 30 removed (the `lc*` launch PID set, `ral*`, `dyno*`
options), 46 changed, among them `lgGearCutDelay` and two other `lg*` delays `ubyte` to `word`,
`failSafeCLTValue` `sbyte` to `sword`, `diffCtrlTPSBin` `ubyte` divider 2 to `word` divider 10,
`idleIgnitionTargetTbl` 4 x 1 to 4 x 4 [client: XML/Project/version3_047.xml]. V2 2_174 (in the V3 client) and
2_175 differ only in `mavericProductionYear` (2 to 3 bits, option 4 "2021 Max" added) and the text of `canBUSDash`
option 53 [client: XML/Project/V2/version2_174.xml] [client2: XML/Project/version2_175.xml].

What value the client gives an added symbol when it opens an older project or upgrades firmware: not
documented; the definition `default` is the likely candidate [assumed]. Always decode a file with its
own version's definition, never the newest.

## 9. Reading a file without the scripts

1. Check the first bytes: `PK` is the encrypted zip (section 6), `<?xml` is readable.
2. Read `<project version>`; open the definition of that version from the matching client
   (`XML/Project/versionX_YYY.xml`); for `1.0`/`0.000` match symbol sets ([project-file-definition.md](project-file-definition.md) section 3).
3. For a variable, find its `<symbol>` in `<memorymap><variables>`: storage, divider, unit, offset; for
   `paramList` look up `value` in the list (section 3).
4. For a table, find width, height, `xBins`, `yBins`; split `data`, parse each item as signed hex, divide
   by the divider; row r, column c is item r x width + c; read the bins tables the same way.
5. For the display name and menu path, search `variable="<name>"` in `<configuration>`.
6. For help, search the display name in `Resources/Help/EN/*.xml` (V3) or `Help/EN/*.html` (V2, Classic).

## 10. V2 and Classic differences

- Root and sections: V2 has `<variables>`, `<tables>`, `<userNames>` with 17 `<outputName id name>` and 85
  `<inputName id name>` (no defaults; input ids are not consecutive: 60 to 65, 7, 6...); no
  `<userFunctions>` [maps: Honda_Civic_K20A2]. Classic has only `<variables>` and `<tables>`: none of 25
  base maps has `<userNames>` [maps: Honda S2000 F20C, GM LS2]. No checksum symbols in V2 or Classic
  definitions [client2: XML/Project/version2_175.xml; client1: XML/Project/version1_227.xml].
- V2 definitions 2_000 to 2_152 start with a `word` symbol `dummy` (in the 2.100 map); 2_175 has none
  [client2: XML/Project/version2_100.xml, XML/Project/version2_175.xml].
- Strings: `string16`/`string32` symbols are written `storage="char"` with the text in `value`, padded
  with spaces in Classic (`copyrightsStr` "mc" plus spaces), unpadded in V2 (empty, or `po8Name`
  "EHPS pump") [maps: Honda S2000 F20C, Honda_Civic_K20A2]. V2 has `po1Name` to `po8Name` (User name of parametric outputs, Outputs/Parametric)
  [def2: po1Name; menu2: Outputs/Parametric/Param. output 1].
- Password: V2 and Classic define `passwdEnabled` and `password` (`string16`) with Copyrights and Contact
  info, under Other/Password protection (V2) and Other/Protection (Classic) [def2: passwdEnabled, password;
  menu2: Other/Password protection; def1: password; menu1: Other/Protection]. The projects never contain
  these two symbols [maps: Honda_Civic_K20A2, Honda S2000 F20C]. The V2 help says the password guards all
  data and logs; without it, only a factory reset remains [help2: other_passwordprotection.html]. No encrypted V2 or Classic project exists in the sources.
- Schema extras: `movable="0"` on 8 V2 variables (`scndFRAssignInj1`...) [def2: scndFRAssignInj1];
  `reinterpolationType="1"` on one table in V2 and Classic (`etcPosBins`) [def2: etcPosBins]
  [def1: etcPosBins]; a V2 table with a `data` attribute in the definition (`dsgSelectorRotarySwitchCal`)
  [def2: dsgSelectorRotarySwitchCal]; struct `ePIDParameters` (kP, kI, kD, divider 4)
  [def1: struct ePIDParameters]; V2 `boostTarget1`/`2` use `divider="-2"` with `offset="50"`: file
  value x 2 = kPa and the offset only shifts the bounds, so the V2 maps' `32` (50) in unused cells is
  100 kPa [def2: boostTarget1] [maps: Honda_Civic_K20A2]. V2 `<configuration>` has no `<function>` or
  `<logGroup>`; Classic has no `<group>` either [client2: XML/Project/version2_175.xml]
  [client1: XML/Project/version1_227.xml]. V2 has a param attribute typo `olor`
  [client2: XML/Project/version2_175.xml].
- V2 2_175 has `offset` on only 4 tables (`boostTarget1`/`2` above; `powerSteeringFluidTempCal` and
  `preIntercoolerAirTempCal`, `sbyte`, offset 60, -100..127) [def2: powerSteeringFluidTempCal,
  preIntercoolerAirTempCal]; Classic has none. V2 and Classic correction tables are 100-based (100 = no
  correction), V3 ones 0-based (section 3): `warmupTbl`, `TPSScaleTbl`, `fuelIATCorr` have no offset in
  V2 and Classic and defaults around 100 (`fuelIATCorr` 100, 50..150) [def2: warmupTbl, TPSScaleTbl,
  fuelIATCorr] [def1: fuelIATCorr]. `oilTempCal` (16 cells, no offset in V2 and Classic; V3: 10 cells,
  offset -40) holds plain °C: `C8` = 200 °C in the calibration pack's screenshot [def1: oilTempCal]
  [def: oilTempCal] [maps: Oil_temp_sensor_calibration_pack]. Recheck every scaling against the line's
  own definition.
- V2 table shapes change with the definition: `lambdaTable` 16 x 20 up to 2_066, 8 x 10 from 2_067;
  `warmupTbl` 16 x 1, then 16 x 4 from 2_067 [client2: XML/Project/version2_066.xml,
  XML/Project/version2_067.xml]. The 2.035 and 2.056 base maps misread with the 2_175 shape.
- Sizes: V2 2_175 `tablesSize` 10200, `variableSize` 1520; Classic 1_227 10185, 1538 [client2:
  XML/Project/version2_175.xml; client1: XML/Project/version1_227.xml].

## 11. Flaws to look for

- A `.emub3` that starts with `PK`: encrypted, cannot be read or diffed (section 6).
- `version` decoded with a newer definition: wrong scaling where storage or divider changed
  (`failSafeCLTValue`, `diffCtrlTPSBin` between 3.047 and 3.061) (section 8).
- `1.0` or `0.000` project read as the newest Classic definition: several candidates, scaling unchecked.
- Table data parsed as decimal or as two's complement: `-32` is -50, `14` is 20 (section 4).
- Rows and columns swapped because the display had "Load on Y axis" set: file order is X fastest.
- Offset tables read as raw bytes: `warmupTbl` 50 means +50 %, `TPSScaleTbl` -100 means fuel cut.
- A V2 or Classic correction table copied into V3 by number: 100 (no correction there) becomes +100 %.
- A paramlist value checked against `max`, or an option text taken from the list position instead of
  `value` (`fuelingType`, `canBUSDash`).
- Function names longer than 8 characters or more than 32 operators in total (section 5).
- A preset or `.emut` merged whose table size differs from the target definition (16-cell `oilTempCal`
  into V3's 10, the Classic preset's `etckPTbl` 15 x 10 against 15 x 16).
- Checksums left stale after a script edit; client behaviour not documented (section 5).
- A V2 `.emub` expected to carry its password or a Classic `.emu` expected to carry user names: neither
  is in the file.

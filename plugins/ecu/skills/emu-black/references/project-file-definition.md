# EMU Black: project file, the definition XML and versions

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [project-file.md](project-file.md); the sections below were moved here unchanged.

## 1. The definition XML: memorymap

`XML/Project/versionN_NNN.xml` has the root `<project>` with `<memorymap>` and `<configuration>`; in 3_061
[client: XML/Project/version3_061.xml] the memorymap holds:

- `<tablesSize value>` 9904, `<variableSize value>` 1456 (3_057 to 3_061; 3_047: 9744, 1440).
- `<structures>`: `<struct name>` with field `<symbol>`s.
- `<variables>`: 1343 `<symbol>`, 190 `<paramlist>`, one `<description>`.
- `<tables>`: 428 `<symbol>`.

Variable attributes: `name storage type divider unit default min max`, sometimes `radix`, `offset`,
`cylindersDependent`, `initMask` (once: `nitrousToFuelRatio` `initMask="fuel"`). Table attributes:
`name storage width height divider unit min max default desc`, plus `xBins yBins bins logdep defHex step
stepFine stepCoarse prec offset isReadOnly` ([project-file.md](project-file.md) sections 3, 4) [client: XML/Project/version3_061.xml].

`<paramlist name export>` with `<list name value>`; `fuelingType` options also carry `initMask="fuel"`
[enum: fuelingType]. `<description paramValue0="Volkswagen" paramValue1="Golf R32" paramValue2="Audi"
paramValue3="Audi A3 2006">` holds `<list name="CAN switch 1" userName="BRAKE_SWITCH"/>` to "CAN switch 8"
(`ESP_SWITCH`), after the `canBUSDash` list [client: XML/Project/version3_061.xml]. Its use is not
documented; it reads as default names of CAN switches for the VW/Audi dash streams [assumed].

## 2. The definition XML: configuration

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

Rules: `arg1` is the display name of a param in the same paramblock; `cond1` is one of `eq` (215), `neq`
(38), `true`, `false`, `gt`, `gte`, `lt`, `lte`; `arg2` a raw value or, for `veto`, another param's
display name; `action` `disable` (124), `enable` (85), `gray` (35), `control` (27), `veto` (10); `atrgtN`
the display names acted on [client: XML/Project/version3_061.xml]. Example: Sensor type `neq` 3 disables
"AFR at 0V", "AFR at 5V", "Ext. controller input". `veto` pairs compare two params ("Cranking threshold"
`lte` "Engine stall rev limit"). Exact semantics of `gray`, `control` and `veto`: not documented.
A greyed or disabled param still has its value in the project.

`initMask` on 135 params (`ignition` 36, `canBus` 26, `vss` 16, `knock` 15, `eventQueueAndFuel` 13, `sensors` 8,
`tpsPpsDbw` 6, `fuel` 3...; `fuel` also on the five `fuelingType` options and `nitrousToFuelRatio`) [client:
XML/Project/version3_061.xml]: meaning not documented; it names the firmware subsystem tied to the setting
[assumed]. `color` (1265 params): meaning not documented.

The log channel definition (`XML/Log/versionN_NNN.xml`) is a separate file: [log-channels.md](log-channels.md).

## 3. Versions: which definition, 1.0 and 0.000

`version="3.057"` selects `XML/Project/version3_057.xml`; V2 `2.100` selects `version2_100.xml`, Classic
`1.168` `version1_168.xml`. Checked by symbol sets: each map's names and table sizes equal its definition
(V2 and Classic: except `passwdEnabled`, `password`, [project-file.md](project-file.md) section 10) [maps: AUDIA3_R32_BUB_FW_3_057_V1,
Honda_Civic_K20A2, Honda S2000 F20C] [client: XML/Project]. Shipped:
V3 `version3_000` to `3_061` and `V2/version2_174.xml` for the V2 importer [client: XML/Project]; V2
`version2_000` to `2_175` (176) [client2: XML/Project]; Classic `version0_256`, `0_972` to `0_999`,
`1_000` to `1_227` with gaps (no `1_013`, `1_073` to `1_099`, `1_191` to `1_199`, `1_201`, `1_214`; 218 files
in all) [client1: XML/Project]. Neighbouring versions often share the symbol set but not
scaling ([project-file.md](project-file.md) section 8).

`version="1.0"` is not a firmware: every partial preset carries it (triggers, DBW, `.emut`) [client:
XML/triggers] [client2: XML/DBW], and three Classic base maps (`Nissan S13 CA18DET`, `Toyota Aristo 2JZ-GTE
VVT-i`, `Toyota Celica ST205 3S-GTE idle only`) [maps: Nissan S13 CA18DET, Toyota Aristo 2JZ-GTE VVT-i].
`version="0.000"` is on seven Classic base maps [maps: Toyota Supra Mk4 2JZ-GTE, GM LS7 idle only]. Neither
value names a definition file. By symbol set they match: S13 1_037/1_038, Aristo 1_053, Celica 1_015/1_016, Supra Mk4
(0.000) 1_167 to 1_169, Supra Mk3 1_161, Audi RS4 1_163/1_164, LS7 1_119/1_120, Evo IX 1_171 to 1_173, Evo IV-VIII
1_114 to 1_117, S54B32 1_185 to 1_189 [maps: Mitsubishi Lancer Evo IX 4G63 idle only, BMW E46 M3 S54B32 partially
mapped]. For such a file, pick the definition by matching names and table sizes, and treat scaling as unconfirmed when
the candidates differ. Why the client wrote these values: not documented.

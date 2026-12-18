# EMU PRO: project files and the definition XML

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- 1. File types
- 2. The .emupro project: zip, root, scopes
- 3. Elements inside a scope and id paths
- 4. Raw values and displayed values
- 5. Tables: storage, axis order, sizes
- 6. Log rates stored in the project
- 7. Pin assignments and resources
- 8. Channel references and sentinel values
- 9. Project Tree elements (scope custom)
- 10. Part files, base maps, presets, layouts
- 11. The definition XML
- 12. Versions: which definition, help, log and units file
- 13. Most used ids
- 14. Flaws to look for

`emupro_project.py show <id>` prints values, `emupro_project.py explain <id>` the definition entry
and help. When changes take effect, Make permanent, conversion: [control-logic.md](control-logic.md).

## 1. File types

| Extension | What it is | Format |
| --- | --- | --- |
| `.emupro` | Full project: all settings, tables, resources, Project Tree, log rates | Zip holding one `project.emupro` (XML) [maps: BMW S54B32] |
| `.emupropart` | Part of a project, same structure as `.emupro`, only the selected items (File / Export part) [pdf: howto-merge p2] | The base map part files are plain XML, not zipped [maps: Camaro Gen6 LT1 LT4]. Whether Export part zips them: not documented |
| `.emupro-basemap` | Base map: project, firmware and peripheral projects [pdf: guide p162] | Zip with `manifest.xml`, `description.td`, one or more `.emupro` (a zip in a zip), optional `.emupropart`, peripheral `.bin` and `.ltc-<device>` files, images [maps] |
| `.emuprologpreset` | Logging rates only (Logged Channels: Export logging preset) [pdf: guide p74] | XML `<logPreset projectVersion=... documentVersion="1.0">`, `<group id>`, `<channel id="engine/rpm" base custom>` [client: Resources/LogPresets/default.emuprologpreset] |
| `.emuprolayout` | Desktops and panels; default copy in `MyDocuments / EMU_PRO/DEFAULT / desktops.emuprolayout` [pdf: guide p9] | XML `<layout version="2.1" projectVersion="0.26101">`, `<desktop>`, `<window type="SmartGrid"/GraphLog/TextLog/HelpPanel...>` [client: Xml/PRO/programDefault.emuprolayout] |
| `.emupropreset-Injector` | Injector preset for the struct `eFuelInjectorSetup` | XML: readable `<description pn manufacturer model engineCode car>` with `<equivalents>`; the settings are in `<encrypted data>`. Use the description only [preset: 0261500109] |
| `.emuprolog` | Log written by the ECU to a USB drive. Guide and USB how-to print the pattern as `YYYYMMDD_HHmm_ss.adulog` and the example as `20250617_1458_32.emuprolog` [pdf: guide p142; howto-usblog p8] | Not documented; no sample exists. Untested |
| `.emuproe`, `.emuprot`, `.emuproscp` | Not named in the Software Guide, the How-to PDFs or any client data file | Not documented. The Scope panel has Save scope / Open scope [pdf: guide p39] and Graph Log has Save log [pdf: guide p34], but no extension is given |

Password: once a password is set, every project file the client saves is encrypted, including
QuickSave files and firmware update backups, and needs the password to open [pdf: howto-password p2, p4].
Such a file cannot be read by the scripts. Whether it keeps the `.emupro` extension: not documented.

## 2. The .emupro project: zip, root, scopes

Root element, from shipped maps [maps: BMW S54B32, Camaro Gen6 LT1 LT4]:

```
<project version="0.261.5" family="0.261" minimumClientVersion="0.090" clientVersion="0.261.5"
         format="3" platform="EMUPRO" variant="16" serialNumber="" firmwareVersion="">
  <comment></comment>
  <scopes> <scope id="engine"> ... </scope> ... </scopes>
  <loggedGroups/>
</project>
```

- `version`: project (firmware) version, maps to one definition file (section 12). Older maps use
  two-part versions (`0.216`, `0.225`, `0.232`), 261.x uses three parts (`0.261.5`) [maps].
- `family`: matches `<family value>` of that definition (`0.200` for 216, `0.223` for 225, `0.230`
  for 231 and 232, `0.261` for 261.5) [maps] [client: Xml/PRO/Project].
- `variant`: `8` or `16` (EMU PRO-8 or PRO-16). Offline the target is chosen with File / Change
  target device [pdf: guide p8].
- `<comment>`: the project comment (Tools / Set project comment, up to 200 bytes); only the 261.5
  projects have the element [maps] [pdf: guide p75].
- `serialNumber`, `firmwareVersion`: empty in base map projects; filled (`1991-0017`, `0.261.5`)
  in one part file, `Transmission_Automatic8_v1.2` [maps: Camaro Gen6 LT1 LT4]. That they are
  filled when saving from a connected ECU is [assumed].
- `<loggedGroups/>` is empty in every sample; its use is not documented.
- Settings at their default are written too (for example `ignition/angle/limitMax` = 60, the
  default, in all 9 base projects) [maps].

Top-level scopes, in file order. Each is also one help file `<scope>.xml` [client: Xml/PRO/Project/project0_261_05.xml].

| Scope id | Name in definition | Holds |
| --- | --- | --- |
| `engine` | Engine | State, RPM, limiter (`rpmLimiter`), loads, displacement, cylinders, firing order, VE (`volumetricEff`), intake air mass and charge temp, protection (oil pressure, lambda guard, injector duty) |
| `trigger` | Trigger | Primary and secondary trigger, setup, sync state, diagnostics |
| `cranking` | Cranking | State, start delay, running threshold, brake/clutch conditions, cranking VE, idle air, ignition angle, prime pulse, fuel and lambda target |
| `ignition` | Ignition | `angle` (base table, limits, lock), `corrections`, `coils` (type, dwell, assignment), `trailingSpark`, latency |
| `fuel` | Fuel | `volume`, `lambdaTarget`, `corrections`, `rail1`-`rail3` (injectors, fuel, regulator, high pressure), staged injection, film, short and long term trim, lambda sweep, consumption |
| `idle` | Idle | Activation, target, idle ignition, air flow |
| `overrun` | Overrun | Activation thresholds, ignition angle, fuel correction, cylinder cut, DBW target override |
| `vvt` | VVT | `timing` (continuous cams), `switched` |
| `knock` | Knock | Level, detection, action |
| `boost` | Boost | Pressure, target, control, actuator, overboost protection |
| `tractionCtrl` | Traction control | Mode, activation limits, slip targets (differential, relative), torque reduction |
| `sport` | Sport | `als`, `pitLimiter`, `launchControl`, `rollingLC`, `nitrous` |
| `drivetrain` | Drivetrain | `gearbox`, `gearSelector`, `torqueEstimation`, `centerDiff`, `rearAxle` |
| `vehicle` | Vehicle | `ac`, `canStream` (OEM CAN), `speedLimiter`, `cruiseControl` |
| `dbw` | DBW | Target, accelerator translation, throttles, APS/TPS error behaviour, error flags, BMW S65 module |
| `outputs` | Outputs | Main and starter relay, fuel pump, start lock, oil pressure regulator, fans, tacho, speedometer, alternator, shift light, water pump, wipers, thermostat, custom outputs A-J, stepper and DC motor |
| `sensors` | Sensors | All sensor sources and calibrations (CLT, IAT, MAP, lambda, TPS, APS, pressures, EGT, speeds, gear, IMU) |
| `switches` | Switches | Vehicle, driver, custom, rotary and latching switches |
| `communication` | Communication | EMU Black and BT CAN streams, GPS, CAN switch board, CAN1, CAN2, LIN, SENT over CAN |
| `logger` | Logger | USB logging enable, custom profile channel, file length, flash drive diagnostics |
| `ecu` | ECU | Battery voltage, RTC, performance, resets, hardware, buzzer, delayed turn-off, `security`, `meters` |
| `resources` | Resources | Per-pin settings of inputs and outputs (section 7) |
| `custom` | Custom | Project Tree elements (section 9) |

## 3. Elements inside a scope and id paths

| Element | Meaning | Example |
| --- | --- | --- |
| `<variable id value type>` | One setting, `value` raw. `type` is a base type or a paramlist (enum) name | `<variable id="displacement" value="3200" type="u16"/>` [maps: BMW S54B32] |
| `<variable id type="e...">` with children | A container. Nested definition scopes and struct-typed settings are written this way. For scopes the type name (`eEngineRpmLimiter`, `eFuelRail1`) is made up by the client and not in the definition; for structs it is the struct name (`eFuelInjectorSetup`) | `rpmLimiter`, `volumetricEff`, `injSetup` [maps: BMW S54B32] |
| `<arrayVariable id type>` + `<item value>` or `<item>` children | Counted settings (`count` in the definition), item 1 first. An empty element means no items written | `firingOrder` items `1 5 3 6 2 4`, `injOutputs` [maps] |
| `<table id type>` with `<x>`, `<y>`, `<z>`, `<v>` | A table (section 5) | `ignition/angle/base` |
| `<channel id base custom>` | Log rates of one channel (section 6) | `<channel id="state" base="10" custom="10"/>` |
| `uvariable`, `uchannel`, `uarrayVariable`, `utable` | Client-side properties of user elements: name, factor, offset, signedness, decimal places, unit, the element's own channel and table [maps] | Only inside `custom` items (section 9) |

Plain `variable` children inside user elements are firmware struct fields defined in the
definition (`eCanbusReceiveFrame`, `eBlock`, `eLogicalOperation`...), the `u*` ones are not
[client: Xml/PRO/Project/project0_261_05.xml].

Id path rules, checked against the maps and the log presets:
- Only scopes and struct-typed variables add a path segment (`fuel/rail1/injSetup/deadTime`).
  Groups do not, even with an `id` (`fuel/rail1/fuelType`, not `.../fuelGroup/fuelType`);
  channels do not either (`rpmLimiter` sits inside the `rpm` channel in the definition but its
  path is `engine/rpmLimiter/...`; `targetBase` sits inside the `target` channel and is stored
  as `engine/rpmLimiter/targetBase`) [maps: BMW S54B32] [def: engine/rpmLimiter].
- A plain variable nested inside another plain variable adds no segment either: the definition
  has `lockValue` inside `lock`, the project stores both side by side as
  `ignition/angle/lock` and `ignition/angle/lockValue` [maps: BMW S54B32]; same for
  `usePrimimgPressMax`/`primingPressMax` (vendor spelling) in `outputs/fuelPump` [maps: BMW B58TU Gen 2].
  The help nests them (`angle/lock/lockValue`) [help: ignition#angle/lock/lockValue], so a help
  id is not always the project path.
- `id="^"` is the value channel of its scope or struct; the path is the scope itself
  (`engine/intakeAirMass`, `fuel/lambdaTarget`, `sensors/clt`) [client: Resources/LogPresets/default.emuprologpreset].
- `$` in an id or name expands per index: `injPulseWidthCyl$`, `Cylinder $`, limited by
  `countLimitId="engine/cylindersCount"` [def: fuel/rail1/injPulseWidthCyl$].
- Numbered items in channel paths are 1-based: `resources/digitalInputs1` to `digitalInputs10`,
  `sensors/lambda1` to `lambda4` [client: Resources/LogPresets/default.emuprologpreset]. The help
  numbers the same items from 0 (`analogInputs0`) [help: resources#analogInputs0].

## 4. Raw values and displayed values

All numbers in a project are raw integers. The definition entry of the same id path gives the scaling.

| Attribute | Meaning |
| --- | --- |
| `type` | Storage: `u8`, `u12`, `u16`, `u32`, `s8`, `s12`, `s16`, `s32`, `bool` (stored `0`/`1`), `float`, `s32a2`, `channel` (a channel path), `string10`, `string32`, `name`, `unitx` (`Quantity|unit`, for example `Pressure|kPa`), or a paramlist name [def] [maps] |
| `divider` | Displayed = raw / divider; missing or empty means 1. Common: 1, 2, 5, 10, 100, 1000, 819 (all 156 uses have unit V: 4095 counts = 5.00 V). Rare: 20, 25, 50, 128, 254, 256, 500, 1024, 2455, 3600 (s to h), 4095, 4096, 32767, 10000000 [def] |
| divider below 1 | 0.5 (41 uses), 0.2 (1), 0.1 (12): the same rule, so the shown value is raw x 2, x 5, x 10 (checked below) [def] |
| `multiplier` | Displayed = raw x multiplier / divider (knock level: divider 1024, multiplier 100, unit %; knock threshold default 410 = 40.0 %) [def: knock/levelMax, knock/detection/threshold]. Also used alone: `upTorqRecoveryDuration` multiplier 10, automatic gearbox `changeDuration` multiplier 2 (ms) [def: drivetrain/gearbox] |
| `offset` | Board temperature: divider 1024, multiplier 125, offset -50 [def: ecu/boardTemperature]; LIN alternator chip temperature: offset -40, no divider [def: outputs/alternator/alternatorLinChipTemperature] |
| `min`, `max`, `default` | Raw units. VE base: min 10, max 2000, default 600, divider 10, so 1.0 to 200.0 %, default 60.0 % [def: engine/volumetricEff/base] |
| `gaugeMin`, `gaugeMax`, `maxLimit` | Displayed units (lambda target channel gaugeMin `0.5`, divider 1000) [def: fuel/lambdaTarget] |
| `unit` | Display unit, from the Units XML: quantities `Pressure` (`kPa`), `Gauge pressure` (`kPa g`), `Differential pressure` (`ΔkPa`), `Ignition advance` (`°BTDC`, `°ADV`), `Ignition retard` (`°ATDC`, `°RTD`); `!kPa` is a client-only "Hidden Pressure" [client: Xml/PRO/Units/units0_261_05.xml]. Sensor channels use `kPa` for absolute and `kPa g` for gauge values (`absolute`/`gauge` sub-channels) [def: sensors]; for settings in plain `kPa` the reference is not always stated (injector `refPressure`, default 300, is only "the nominal pressure" [help: fuel#rail1/injSetup/refPressure]) |
| `precision` | Decimals shown |
| `step`, `stepFine`, `stepCoarse` | Raw step of `-`/`+`, `[`/`]` and Shift with `-`/`+` [pdf: guide p25] |

Dividers below 1, checked on base map values against their meaning:
- `fuel/rail1/highPressPump/pressureMax` (u8, `bar`, divider 0.5, "maximum absolute pressure"
  [help: fuel#rail1/highPressPump/pressureMax]): B58 185 = 370 bar against a highest rail target of
  3400 / 10 = 340 bar g; B48 115 = 230 bar against 200 bar g; LT4 150 = 300 bar against 200 bar g [maps].
- `cranking/engineRpmMax` (u8, divider 0.1, the speed above which the engine counts as running
  [help: cranking#engineRpmMax]): 50 = 500 rpm (S54, B48), 25 = 250 rpm (LT1, LT4) [maps].
- Switch debounce times (divider 0.5): 5 = 10 ms [def: struct eSwitchWithSensor] [maps].

The order (multiply, divide, then add the offset) is [assumed]: no sample value confirms it; a live
board temperature next to its raw value would. A table axis is stored raw in the axis channel's
divider: VE `x` data `10 ... 1100` on `engine/efficiencyLoad` (divider 10) means 1.0 to 110.0 %
[maps: BMW S54B32]. User elements use their own `factor`, `offset` and `decimalPlaces` (section 9).

Drop-downs: the stored value is the paramlist `value`, not the position. Example `eEngineLoadType`:
0 `MAP / Standard pressure`, 1 `MAP / BARO`, 2 `TPS`, 3 `Air mass / Standard mass` [enum: eEngineLoadType].
Option texts come only from the paramlist of the user's definition file; never guess them.

## 5. Tables: storage, axis order, sizes

```
<table id="base" type="u12">
  <x size="16" signed="0" channel="engine/efficiencyLoad" data="10 15 25 ... 1100"/>
  <y size="18" signed="0" channel="engine/rpm" data="0 500 1000 ... 8500"/>
  <v data="182 205 256 ... (288 values)"/>
</table>
```
[maps: BMW S54B32]

- `<v>` is row by row, x fastest: value index = row x (x size) + column, both 0-based. Row 1 is the
  first `y` value, column 1 the first `x` value; the axes in the maps rise, so row 1 is the lowest
  `y` and column 1 the lowest `x` [maps]. Checked on three tables, where only this order gives
  smooth rows and columns:
  - S54 VE (x load 16, y rpm 18): values 1-16 rise with load (182 to 728) on the 0 rpm row,
    value 17 (185) starts the 500 rpm row [maps: BMW S54B32].
  - B58 high pressure target (x `engine/rpm` 6, y load 8): row 1 (load 50.0 %) is `500 500 1000
    1500 2000 2406`, rising with rpm [maps: BMW B58TU Gen 2].
  - LT4 high pressure target, axes swapped against the definition (x load 11, y rpm 8): row 3
    (1000 rpm) is `500 500 500 600 700 ... 1000`, rising with load [maps: Camaro Gen6 LT1 LT4].
- Definition defaults: VE, lambda target and ignition base use `x` = load, `y` = `engine/rpm`
  [def: engine/volumetricEff/base, fuel/lambdaTarget/base, ignition/angle/base]; the high pressure
  target is the other way round, `x` = `engine/rpm`, `y` = `engine/efficiencyLoad`
  [def: fuel/rail1/highPressTarget/base].
- The axis channel of any table can be changed in the axis wizard, and Swap axes swaps the x and y
  channels and transposes the values [pdf: guide p24, p29, p58]. The maps do this: the LT1/LT4
  high pressure target has x = load, y = rpm; the B48 ignition base has x = `engine/efficiencyLoad`
  instead of `engine/ignitionLoad` [maps]. Read `channel` of each axis in the project, never the
  definition.
- The project stores the axis channel and the size (`size`, `channel`, `signed`). The definition's
  `xBins`, `yBins`, `zBins` and `width`/`height` are defaults only: VE is 17 x 17 in the definition,
  16 x 18 in the S54 map, 19 x 21 in the B48 map (x by y) [def] [maps]. Some `width` values do not match
  the definition's own axis data (`ignAngleCorrectionBase` width 11, 4 points), so treat them as hints.
- Kinds [pdf: guide p23-p33] [maps]: scalar (no axis element, one `v` value), 2D (`x`), 3D (`x`,
  `y`), 4D (`x`, `y`, `z`). Shipped maps hold all four. The 4D order (slices along z after each
  other) is assumed; every 4D table in the maps is all zeros, so it could not be checked.
- Outside the axis range the edge value is used (the X min / X max rule) [pdf: guide p25]. 4D
  interpolates between slices for a continuous z channel and picks the slice for a discrete one [pdf: guide p31].
- `autochannel="1"` on a table: the table's current output is a log channel with the same id and
  `channelFreq` as its default rate. The project then holds a `<channel id="base" ...>` next to the
  table [def: engine/volumetricEff/base] [maps: BMW S54B32].
- `<x size="2" channel="" data="0 1">` occurs in older maps for a correction table without an axis
  channel [maps: BMW S54B32].

## 6. Log rates stored in the project

- Every logged channel has `<channel id base custom>` in its scope: `base` = Hz in the Base profile,
  `custom` = Hz in the Custom profile [pdf: guide p73] [maps].
- Values seen: 1, 5, 10, 25, 50, 100, 250, 500, and empty [maps]. These match the client choices
  1 to 500 Hz and "off" [pdf: guide p74]. Empty is taken as not logged in that profile [assumed];
  a channel with logging off shows `?` in the Variables Inspector [pdf: guide p72].
- The definition gives `freq` (default rate) and `minFreq` (lowest allowed, `engine/rpm` minFreq 25)
  [def: engine/rpm]. The guide says some channels such as RPM have a minimum rate [pdf: guide p138].
- The same rates feed the USB drive log and the live log on the PC [pdf: guide p73]. Buffer 1024 B
  shared by all channels [pdf: guide p138].
- The Custom profile is active while the channel in `logger/customProfileEnableChan` is non-zero,
  checked 25 times per second [pdf: guide p73] [help: logger#customProfileEnableChan].
- User (Project Tree) channels carry their rate in `<uchannel id="^" base custom>`; stored in the
  project since client 91.0 [pdf: changelog p48].

## 7. Pin assignments and resources

- A function stores the chosen pin as a paramlist value: `fuel/rail1/injOutputs` items `11 12 ... 18`
  = `Injector 1` ... `Injector 8` [enum: eInjectorOutputIdx] [maps: Camaro Gen6 LT1 LT4];
  `trigger/primary/sensorInput` uses `ePrimaryDigitalInputIndex`; analog sensors use
  `eAnalogInputIdx` (11 = `Analog 1`) [enum: eAnalogInputIdx]. Ignition outputs
  (`eIgnitionOutputIdx`): `Ignition 1`-`10` = 1-10, `Ignition 11` = 55, `Ignition 12` = 56; 9 to 12
  are PRO-16 only [enum: eIgnitionOutputIdx].
- Value ranges per resource kind (start = first item) [def: resources]:

| Resource group | Kind | First value |
| --- | --- | --- |
| Digital | input | 1 |
| Analog | input | 11 |
| Precision analog | input | 31 |
| Lambda controllers | input | 39 |
| CAN I/O switch inputs / analog inputs | input | 55 / 63 |
| SENT Channels A / B / Messages | input | 81 / 85 / 89 |
| Injector outputs | output | 11 |
| Auxiliary outputs | output | 27 |
| H-bridge outputs A / B / full | output | 43 / 47 / 51 |
| CAN I/O outputs | output | 57 |

- Some paramlists are unions of others (`eStandardOutputIdx` = auxiliary, injector and single
  H-bridge outputs) through `base="..."` [enum: eStandardOutputIdx].
- Options with `hardware="PRO16"` exist only on EMU PRO-16 (for example `Digital 9`, `Digital 10`,
  `Analog 17` to `Analog 20`) [enum: eDigitalInputIndex, eAnalogInputIdx].
- Scope `resources` holds the per-pin settings (pull-up, filter, sensor type, test mode, current
  channel) as arrays: `digitalInputs`, `analogInputs`, `precisionAnalogInputs`, `lambdaControllers`,
  `sent`, `sentCh1`, `sentCh2`, `injectors`, `auxes`, `hbridgesA`, `hbridgesB`, `hbridges` [maps: BMW S54B32].
  Analog pull-ups differ per pin (`override-item` gives 10k, 2k2, 1k, 330R, 100R options) [def: resources].
- Physical pin numbers are in the pinout PDFs, not in the project. The client fills
  `Xml/PRO/pinoutTemplate.html` for a pin list [client: Xml/PRO/pinoutTemplate.html].
- Tools / Assigned outputs and Assigned inputs list what uses each pin [pdf: guide p10-p11].

## 8. Channel references and sentinel values

| Stored | Meaning |
| --- | --- |
| `engine/rpm` | A system channel path |
| `swBrd_A6`, `t_BaroMAF` | A user channel, by its Project Tree name [maps: BMW S65B40, Camaro Gen6 LT1 LT4] |
| `one`, `zero` | Constant channels. `one` is the default of activation inputs such as `logger/enableChannel` [help: logger#enableChannel] |
| `""` | Not set |
| `deleted` | The referenced channel no longer exists. Found in `blipLevelBase` x axis, `customChannel`, `customFreqChannel`, `activationChannel` of shipped maps [maps: Camaro Gen6 LT1 LT4, Corvette C7 LT1 LT4, Mini R56 N14, BMW B58TU Gen 2] |

In the definition a channel-type default is a number, not a name: `logger/enableChannel` has
`default="1"`, which the help calls `one`; `customProfileEnableChan` has `default="2"`
[def: logger/enableChannel, logger/customProfileEnableChan]. The numbering is not documented.
Negative values mark error states in several enums (`eFlashDriveState` -3 to -1) [enum: eFlashDriveState].
Voltage settings at 4095 (= 5.00 V) are upper bounds, not sentinels [maps]; no other sentinel is documented.

## 9. Project Tree elements (scope custom)

The `custom` scope holds `uarrayVariable`s: `canbusReceiveFrames`, `canbusKeyboards`, `Timer`,
`program`, `canbusTransmitFrames`, `groups` [maps]. `program` lists Tables, Numbers and Logical
functions in processing order, with `<uvariable id="type" value="Table|Number|Logical" type="eBlockType">`
[maps] [pdf: guide p56]. Each item has `name`, `factor`, `offset`, `isSigned`, `decimalPlaces`,
`unitx` and its channel `<uchannel id="^">`. A user table is a `<utable>` with the same `x`/`y`/`v`
layout; `t_BaroMAF`: x on `resources/analogInputs15/voltage` raw 0 to 4095, factor 0.1, 1 decimal,
unit kPa [maps: Camaro Gen6 LT1 LT4]. Struct fields are raw: CAN frame `timeout` divider 100,
`canbusID` shown in hex (radix 16), logic `time1`/`time2` divider 100 [def: eCanbusReceiveFrame, eLogicalOperation].
The operation `type` numbers of Logical and Number blocks have no paramlist: not documented.
Channel pool: the definition gives 200 x 8-bit, 100 x 16-bit, 20 x 32-bit user channels
(`unified8Channels$` ...) [def: custom], as firmware 111.0 raised 8-bit to 200 [pdf: changelog p28]; the
older guide page says 100 x 8-bit [pdf: guide p69]. CAN details: see the CAN reference of this skill.

## 10. Part files, base maps, presets, layouts

- Part files: same root and scopes, only the selected items. In the LT1/LT4 kits every part file is
  `0.231` except `Transmission_Automatic8_v1.2` (`0.261.5`), while the base projects are `0.261.5`;
  some say `variant="8"` inside a PRO-16 kit [maps: Camaro Gen6 LT1 LT4, Corvette C7 LT1 LT4]. That
  the client converts them on import is [assumed].
- Base map `manifest.xml` [maps]:
  - `<file name version requiresClient productCode fueling createdAt>`; `fueling` = `PORT` or `GDI`.
  - `<category name priority>`: `Engines`, `Vehicles`, `Kits`.
  - `<masterDevice id="EMU_PRO" variants>` with `<firmware version>` and
    `<project>`/`<file name folder projectName partFiles>`.
  - `<option name subfolder help>` with one `<file name partFiles>` per choice: a kit variant
    adds part files (Transmission, Rail pressure sensor, Fuel pump, Oil sump).
  - `<lightDevice id="GDIDriver"|"gatewayLite">` with its firmware `.bin` and `.ltc-<device>` project.
- `variants` in the manifest is not always the project's `variant`: B48 and B58 manifests say `8`,
  their projects say `16` [maps: BMW B48B20A Gen 1, BMW B58TU Gen 2].
- Base maps live in `Documents/EMU_PRO/CONTENT` [pdf: guide p162]. Their values show one car; they
  are not recommendations.
- Log preset import changes only the listed channel rates; a channel missing in the project or
  a rate that does not fit the bandwidth is reported and left unchanged [pdf: guide p74].
- `Xml/PRO/sensors.xml`: temperature, pressure and MAF sensor presets, 127 injectors, 14 coils
  [client: Xml/PRO/sensors.xml]. Subject detail is in the sensor and fuel references.

## 11. The definition XML

`Xml/PRO/Project/project0_<ver>.xml`, root `<project>` [client: Xml/PRO/Project/project0_261_05.xml]:

| Child | Content |
| --- | --- |
| `<family value="261"/>`, `<help value="261"/>`, `<bvt value="223"/>`, `<build value="1"/>` | Family, help folder, two undocumented markers |
| `<quotas>` | `variableQuota 5K768`, `uberBufferQuota 23K768`, `uberBufferUserLimit 11K240`. Not documented; the user-element memory rose 10 % in 116.2 [pdf: changelog p24] and `uberBufferQuota` went from 20K (115) to 22K (116), so it is likely that memory |
| `<configuration>` | 23 top-level `<scope>`s (section 2) |
| `<structures>` | 109 `<struct name>`: reusable blocks (sensor types, injector setup, resources, user elements). `base=` inherits another struct; `assetType="Injector"` links presets |
| `<paramlists>` | 230 enums: `<paramlist name type scopeId export>` with `<item value name id>` |

Elements and attributes:
- `scope` (path segment), `group` (display only), `channel`, `variable`, `table` as above.
  `variable` with a struct type takes that struct's children.
- `override-variable|table|channel id=...` inside a variable changes one struct member for this
  instance (rail 2 dead time uses `fuel/rail2/injDiffPressure` as y) [def: fuel/rail2/injSetup].
  `override-item` does it per array item.
- `<control>cond: ids</control>`: show and hide rules. `!id` hides, operators `==`, `!=`, `≻=`,
  `≺=`, `≻`, `≺` (used for `>=`, `<=`, `>`, `<`), `@@` and `||`, `../` for the parent, option ids
  (`PWM`, `N_PLUS_1`, `DISABLED`) [def: trigger/primary]. Example: `bank2Mode == 0: !bank1 !bank2
  !bankAssignment` [def: engine/volumetricEff]. `ruleEvaluation="showNotHidden"` on 38 scopes and
  structs. One rule is spelled `<cotrnol>` (vendor typo, gearbox blip) and is probably ignored.
- Paramlist extras: `removed-item` (old value kept for conversion), `no-item` (option hidden,
  value reserved), `<clear/>`, `bitfield="1"` (bits, not values), `hardware="PRO16"`,
  `experimental="1"` (`CAM N-1` ...) [enum: ePrimaryTriggerPattern]; in the Log XML also
  `value="default"` (fallback text) [client: Xml/PRO/Log/log0_261_05.xml].
- Other attributes: `initMask` (subsystems from paramlist `eInitMask`, for example
  `trigger|engine|knock|fuel`, see [control-logic.md](control-logic.md) section 3), `count`,
  `countLimitId`, `ghost`, `hidden`, `transient`, `hideInSlave`, `radix`, `color`, `assetSelector`.
  Their exact behaviour is not documented.

The Log XML `Xml/PRO/Log/log0_<ver>.xml` holds `<frameData><paramlists>` for channel enums
(engine state, sync state, cut and correction sources, error bits) and a `<header>` with
`<counters>` (CAN1/CAN2 error counters, `ecu.errorFlags` bits) and `<variables>` (`RPM max`,
`IAT max`, `CLT max`, `EGT max`) [logdef: header]. Enums used by channels, such as `eEngineState`,
live here, not in the Project XML [enum: eEngineState].
The Units XML `units0_<ver>.xml`: 52 `<quantity>` blocks of `<unit name exponent multiplier offset
default displayName imperial>`; metric pressure units are powers of ten of Pa
(`psi` uses a multiplier), temperature uses multiplier and offset [client: Xml/PRO/Units/units0_261_05.xml].
Imperial display needs firmware 102.0 or later [pdf: guide p13].

## 12. Versions: which definition, help, log and units file

- File name from `version`: drop `0.`; for three-part versions add the third part as two digits
  (`0.216` to `project0_216.xml`, `0.261.5` to `project0_261_05.xml`), same suffix for `log0_`
  and `units0_`. Not documented; inferred from file names, and each sample project's `family`
  equals the `<family>` of that file:

| Project `version` (where seen) | Definition | `family` | Help folder |
| --- | --- | --- | --- |
| `0.216` (S54B32, S65B40) | `project0_216.xml` | 200 | 200 |
| `0.225` (Mini R56 N14) | `project0_225.xml` | 223 | 223 |
| `0.231` (LT1/LT4 part files) | `project0_231.xml` | 230 | 227 |
| `0.232` (B48B20A, B58TU) | `project0_232.xml` | 230 | 227 |
| `0.261.5` (LT1/LT4 base projects, one part file) | `project0_261_05.xml` | 261 | 261 |

- Sources for the table: [maps] [client: Xml/PRO/Project]. Client 261.5 ships 50 definition
  files, `090` to `232` (with gaps) and `261_00` to `261_05`
  [client: Xml/PRO/Project].
- Help folder: `<help value>` when present (227 for 227 to 232, 261 for 261.x), else the family
  (90, 95, 100, 101, 115, 200, 223, 226). Folder 262 has no definition yet [client: Resources/Help/Content].
- The manifest firmware is not the project version: B48 and B58 manifests name firmware 261.0 for
  `0.232` projects, S54/S65 name 216.6, Mini 225.4 [maps].
- `masters.xml` lists 102.0, 110.6, 116.2, 216.7, 225.7, 226.7, 261.5; the firmware folder holds
  `emupro_<ver>.bin` for these plus 261.2 [client: Xml/PRO/masters.xml, Resources/Firmware/EMU_PRO].
  What "master" means to the client is not documented.
- Always explain a project with the definition of its own version; ids and options change.

Help: `Resources/Help/Content/<folder>/<scope>.xml`, `<item id name edited>` with `headerTD`
(breadcrumb links `help://scope/id`) and `bodyTD` (markdown-like text, `{1}` = link, `{#1}` = the
option list). Ids are relative to the scope file (`fuel.xml` item `lambdaTarget/base`). Items with
`edited="0"` hold placeholder text ("This is a channel"). Images: `Content/Images/<subject>/`.
`meta.xml`: `minimumProjectVersion="98"`. `custom.xml` has one placeholder item [client: Resources/Help/Content/261].

## 13. Most used ids

Definition 261.05. Raw / divider = shown value [def: <id> per row]. Axes are the definition
defaults; the project's own axis channels win (section 5).

| Id path | Kind, type | Unit, divider | Range (shown), default | Default axes |
| --- | --- | --- | --- | --- |
| `engine/rpm` | channel u16 | rpm, 1 | | |
| `engine/efficiencyLoad` | channel u16 | %, 10 | | |
| `engine/ignitionLoad` | channel u16 | %, 10 | | |
| `engine/efficiencyLoadType` | eEngineLoadType | | default 0 | |
| `engine/ignitionLoadType` | eEngineLoadType | | default 3 | |
| `engine/displacement` | u16 | ccm, 1 | 10 to 20000, 1999 | |
| `engine/cylindersCount` | u8 | | 1 to 12, 4 | |
| `engine/firingOrder` | array eFiringCylinder | | 12 items | |
| `engine/volumetricEff/base` | table u12 | %, 10 | 1.0 to 200.0, 60.0 | x efficiencyLoad, y rpm |
| `engine/volumetricEff` | channel u16 | %, 10 | | |
| `fuel/lambdaTarget/base` | table u12 | λ, 1000 | 0.500 to 6.000, 1.000 | x efficiencyLoad, y rpm |
| `fuel/lambdaTarget` | channel u16 | λ, 1000 | | |
| `fuel/volume` | channel u32 | uL, 100 | | per cylinder per cycle, before per-cylinder corrections [help: fuel#volume] |
| `ignition/angle/base` | table s12 | °BTDC, 10 | -120.0 to 80.0, 10.0 | x ignitionLoad, y rpm |
| `ignition/angle` | channel s16 | °BTDC, 10 | | |
| `ignition/angle/limitMax` / `limitMin` | u8 / s8 | °BTDC, 1 | 0 to 80, 60 / -120 to 0, -60 | |
| `ignition/coils/dwellTime/base` | table u16 | ms, 1000 | 0 to 20.000, 1.000 | x ecu/batteryVoltage |
| `engine/rpmLimiter/targetBase` | table u16 | rpm, 1 | 1000 to 20000; data 3500, 5000, 5000, 3500 (attribute `default` 4000) | x sensors/clt 70.0, 71.0, 104.0, 105.0 °C |
| `engine/rpmLimiter/hardFuelCutTarget` | u16 | rpm, 1 | 1000 to 20000, 4000 | |
| `fuel/rail1/injSetup/refFlow` | u16 | mL/min, 10 | 10.0 to 6553.5, 350.0 | used when `refFlowUnit` = 0, else `refFlowL` (L/min, 10, default 125.0) |
| `fuel/rail1/injSetup/refPressure` | u16 | kPa, 1 | 100 to 50000, 300 | |
| `fuel/rail1/injSetup/deadTime` | table u16 | ms, 1000 | 0 to 65.000, 1.000 | x ecu/batteryVoltage, y fuel/rail1/injDiffPressure |
| `fuel/rail1/injSetup/shortPulseAdder` | table s16 | ms, 1000 | -1.000 to 10.000, 0 | x fuel/rail1/injPulseWidthEffective |
| `fuel/rail1/injOutputs` | array eInjectorOutputIdx | | | |
| `ignition/coils/cylinderOutputs` | array eIgnitionOutputIdx | | | |
| `fuel/rail1/injPulseWidthAvg` | channel u16 | ms, 1000 | | |
| `fuel/rail1/injDutyCycleMax` | channel u16 | %, 10 | | |
| `sensors/clt`, `sensors/iat` | struct, value s16 | °C, 10 | | |
| `sensors/map` | value u16 | kPa, 10 | | |
| `ecu/batteryVoltage` | channel u16 | V, 100 | | |

## 14. Flaws to look for

- A value read without its divider: a VE cell of 600 is 60.0 %, a lambda of 1000 is 1.000, an
  ignition cell of 100 is 10.0 °BTDC (section 4).
- Rows and columns swapped: a table read with the definition's axes instead of the project's
  `channel` attributes (the LT1/LT4 high pressure target and the B48 ignition base differ from
  the definition) (section 5).
- A divider below 1 applied the wrong way: `pressureMax` 150 with divider 0.5 is 300 bar, not 75
  (section 4).
- A help id used as a project path for a nested variable (`angle/lock/lockValue` is stored as
  `ignition/angle/lockValue`) (section 3).
- Axis data that does not rise, or an axis channel `deleted` or `""` on a table that should vary
  (section 8). Four of the seven shipped maps already contain `deleted` references.
- A pin used by two functions, or a `hardware="PRO16"` option in a project with `variant="8"`
  (section 7).
- A project explained with the wrong definition file: check `version` first (section 12).
- `engine/rpm` or other channels with a `base` rate below their `minFreq`, or empty rates on
  channels needed for log review (section 6).
- `engine/efficiencyLoadType` = 3 (`Air mass / Standard mass`) without a MAF sensor set up, since
  air mass then comes from the MAF [help: engine#intakeAirMass].
- A base map loaded as is: manifest `variants` and project `variant` can disagree (section 10).

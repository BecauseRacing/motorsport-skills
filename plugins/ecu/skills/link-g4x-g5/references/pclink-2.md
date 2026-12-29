# Link G4X and G5: readable PCLink file layouts

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. The .lte file layout
- 2. Layout files (.llf5, .llfx)
- 3. DefaultParameterConfig.rtcr and LoggingOptions.xml

What each file type is for, how to export a table and how to compare tunes: [pclink.md](pclink.md). Log files:
[logging-2.md](logging-2.md).

## 1. The .lte file layout

Read from the four boost solenoid dead time tables that Link ships [pclink: Calibrations]. XML, one element:

```xml
<LinkStorage Version="100" Type=".lte">
	<LinkTableImportExportInfoV2 XAxisFunction="1081" YAxisFunction="0" ColumnCount="16"
		CellValues="20.000000949949,..." XAxisValues="7,8,9,..." YAxisValues="" TableLockedToFocused="false"/>
</LinkStorage>
```

| Attribute | Meaning |
| --- | --- |
| `XAxisFunction` | `DataId` of the X axis parameter: 1081 is `Batt Voltage` in the parameter config, and the axis runs 7 to 22 [pclink: DefaultParameterConfig.rtcr, Calibrations] |
| `YAxisFunction` | The same for Y; `0` = no Y axis, one row [assumed: 0 with empty `YAxisValues` in all four files] |
| `ColumnCount` | Number of columns in use |
| `CellValues` | All cells, row after row, X fastest [assumed: fits the shipped and two third-party files] |
| `XAxisValues`, `YAxisValues` | Column and row centres |
| `TableLockedToFocused` | View option, also in layout files; no effect on values [assumed] |

Common axis ids [pclink: DefaultParameterConfig.rtcr]: 1000 `Engine Speed`, 1001 `MAP`, 1091 `MGP`, 1004 `ECT`, 1011
`IAT`, 1078 TPS (Main), 1650 APS (Main), 1081 `Batt Voltage`. Section 3 explains the odd names in that file.

Reading rules:

- Rows = number of cells / `ColumnCount`. Cell of row r, column c (from 0) = `CellValues[r * ColumnCount + c]`.
- **The axis lists can be longer than the table.** In two third-party fuel tables both lists have the full 22 X and 20
  Y entries, with repeated or zero filler after the used ones (19 columns, 20 rows; 17 columns, 11 rows)
  [web: sample-lte]. Use only the first `ColumnCount` X values and the first (cells / `ColumnCount`) Y values. 22
  columns and 20 rows is the documented maximum of the fuel table [help: fueltable].
- Example: 7 columns ending at 7000 RPM with 11 numbers in the X list means that the last 4 repeat 7000 or are 0. The
  first 7000 is a real column with its own cells. `link_table.py show` prints only real columns and rows.
- The first row is the first Y value, the lowest load in those files, which is also the top row on screen
  [img: hmfile_hash_f7da9d8f.png].
- Values carry tiny float noise (20.000000949949 is 20.0): round to the table's displayed decimals.
- **No table name, no unit, no firmware version, no serial number.** Values look like ECU base units (kPa, °C, lambda)
  whatever the display unit [assumed: export one pressure table with psi selected to check].
- PCLink's own import of a file written by a script has not been tested. If the agent produces an `.lte`, the tuner
  should import it offline first and check axes and corner cells.

Worked example, the 500 kPa table [pclink: Calibrations/Boost Solenoid Deadtime 500kpa.lte]: `XAxisFunction` 1081, so
X is battery voltage in V; `YAxisFunction` 0 and `ColumnCount` 16, so one row of 16 cells. Cell 8 (counted from 1)
belongs to X value 14 and holds 4.00000018998981: 4.0 ms at 14 V. The table name comes from the file name only.

Python to read one (tested on the shipped and the two third-party files):

```python
import xml.etree.ElementTree as ET
def read_lte(path):
    e = ET.parse(path).getroot().find(".//LinkTableImportExportInfoV2")
    num = lambda k: [float(v) for v in e.get(k).split(",") if v]
    cells, n = num("CellValues"), int(e.get("ColumnCount"))
    rows = [cells[i:i + n] for i in range(0, len(cells), n)]
    return (int(e.get("XAxisFunction")), num("XAxisValues")[:n],
            int(e.get("YAxisFunction")), num("YAxisValues")[:len(rows)], rows)
```

## 2. Layout files (.llf5, .llfx)

XML: `LinkStorage` > `ViewLayout` > `Pages` > `Page Name="..."` > `Views` > `View Type="..."` with position, size and
a type-specific block [pclink: Layouts]. View types in the shipped files: `Auto Settings` (settings or table panel),
`Runtime Value List`, `Digital Gauge`, `Bar Gauge`, `Dial Gauge`, `Target Gauge`, `Time Plot`, `Navigator`,
`Parameter List`, `Statistics`, `Value List`, `XY Plot`, `Mixture Map`, `Help Browser`, `Time Plot 2`, `XY Plot 2`
[pclink: Layouts].

- Parameters are given by id only: `LogParameterViewInfo DataID="1000" DisplayGroup="0"` in log views,
  `RuntimeViewDataIDGroup DataIDs="1004,1011"` in runtime views [pclink: Layouts]. The ids are those of section 3.
- The shipped `New Tuning Layout` files have one page per subject (Injectors, Main Fuel Tuning, Flex Fuel, Closed Loop
  Fuel Tuning, Knock, E-throttle, Limits and more) [pclink: Layouts]: a quick way to screenshot a whole tune.
- The layout is saved at every PCLink exit unless `Automatically Save Layout` is off [help: options, layouts].

## 3. DefaultParameterConfig.rtcr and LoggingOptions.xml

`DefaultParameterConfig.rtcr`: 1,148 `Parameter` elements with `DataId` and `Name`; inside, `Properties` holds
`<Property Name="HighError" Value="280"/>` elements (plus `Type`) [pclink: DefaultParameterConfig.rtcr].

- `DisplayMin` / `DisplayMax` are the gauge range. `LowWarning` / `HighWarning` are the soft warnings (usually
  orange), `LowError` / `HighError` the hard warnings (usually red), `LogAutoScaling` the log plot scaling
  [help: parameters_menu] [assumed: name match with the Parameter Properties window].
- **These are gauge colours, not ECU limits.** `Engine Speed` turns red at 8000 and `Oil Pressure` below 100 kPa by
  default [pclink: DefaultParameterConfig.rtcr] whatever the engine. Never quote them as protection settings. A value
  outside the display range switches a warning off [help: parameters_menu], for example `LowWarning` -1.
- **Names are internal and differ from those on screen and in logs.** Id 1650 is `FP (Main)` here
  [pclink: DefaultParameterConfig.rtcr] and `APS (Main)` in a log [web: sample-ecu-log-llg5]. Match by `DataId`, not
  by name. Sixteen names occur more than once, for example `Oil Pressure` 1012 (pressure) and 1796 (a status, range 0
  to 4).
- The values are in base units: `MAP` hard warning 280 is kPa.

Ids with their name in G5 logs [web: sample-ecu-log-llg5] and in the config file
[pclink: DefaultParameterConfig.rtcr]. The log names are from PCLink 7.2.

| Id | Name in logs | Name in the file, if different |
| --- | --- | --- |
| 1000, 1001, 1091 | `Engine Speed`, `MAP`, `MGP` | |
| 1004, 1011, 3001 | `ECT`, `IAT`, `Charge Temperature` | 3001 `Charge Temp Estimate` |
| 1012, 1014 | `Oil Pressure`, `Oil Temperature` | 1014 `Oil Temp.` |
| 1013, 1015 | `Fuel Pressure`, `Fuel Temperature` | 1015 `Fuel Temp` |
| 1078, 1646 | `TPS (Main)`, `TPS (Sub)` | `TP (Main)`, `TP (Sub)` |
| 1650, 1654 | `APS (Main)`, `APS (Sub)` | `FP (Main)`, `FP (Sub)` |
| 1653, 1659, 1702 | `E-Throttle 1 Target`, `E-Throttle 1 Motor DC`, `E-Throttle 1 Active Table` | `E-Throttle Target`, `Motor Duty Cycle`, `E-Throttle Active Table` |
| 1676, 1708, 1712 | `APS Error Accumulator`, `TPS Error Accumulator`, `TPS/Target Error Accumulator` | with the prefix `EThrottle` or `EThrottle 1` |
| 1064, 1203 | `Ignition Angle`, `Dwell Time` | 1064 `Ign Angle` |
| 1680, 1681 | `% Fuel Cut`, `% Ignition Cut` | `Percentage FCut`, `Percentage ICut` |
| 2967, 2968 | `Injection Actual PW`, `Injection Effective PW` | `Injector Actual PW`, `Injector Effective PW` |
| 3038, 2936 | `Accel Fuel`, `AFR/Lambda Target` | 2936 `Lambda Target` |
| 3040, 3041, 3042 | `Lambda 1`, `Lambda 2`, `Lambda Avg` | 3042 `Lambda Average RTV` |
| 1892, 1896 | `Lambda 1 Status`, `Lambda 2 Status` | |
| 1081, 2144 | `Batt Voltage`, `Aux 9/10 Supply` | 2144 `E-Wire Supply` |
| 1157, 1159, 1160, 1385 | `Trig1 Err Counter`, `Trig1 Signal`, `Trig2 Signal`, `Trigger 1 State` | 1385 `Trigger 1 State RTS` |
| 1437 to 1440 | `LF`, `LR`, `RF`, `RR Wheel Speed` | |
| 1162, 1223 | `Fault Codes`, `GP Pressure 1 - <label>` | 1223 `GP Pressure 1 RTV` |

Names can change with the PCLink version (torque runtimes in 7.8.2 [help: pclink_version_information]); the ids of the
common channels are the same in the old G4+ sample [assumed: seen in one public G4+ log].

`LoggingOptions.xml` holds the PC logging setup [pclink: LoggingOptions.xml], attributes matched to the setup window
[img: hmfile_hash_1562498f.png] [assumed: name and value match]:

| Attribute (shipped value) | Setting |
| --- | --- |
| `PlayBackInterval` (0.025) | `Rate`, 40 Hz |
| `SaveAllDataPoints` (false) | `Save unchanged points` |
| `AutoRecordDataID` (0), `AutoRecordValue` (50) | Automatic start: parameter (0 = `Manual`) and `Greater Than` value |
| `AddHistoryToStartOfLog` (true), `MaxSampleHistorySize` (100) | `Add to Start of PC Log`, `Samples` |
| `RecordDisplayRange` (40), `OpenLogFileOptions` (0) | Display time range in seconds; 0 = `Zoom All` |
| `RecordIDs` | The logged parameters by id, in the column order of a CSV export: 1,056 ids by default |

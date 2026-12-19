# EMU PRO: sources

Every source used by this skill, and how to open a citation.

Contents (read only the section you need):

- Citation markers
- Sources
- Client definition files
- What the base maps can show
- What was not available
- Looking further

## Citation markers

| Marker | Means | Open it at |
| --- | --- | --- |
| `[help: fuel#lambdaTarget/base]` | Built-in help, family 261: file `fuel.xml`, `<item id="lambdaTarget/base">` | `Resources/Help/Content/261/` in the client folder |
| `[help: ignition#eCoilType]` | A `<variableEnum id>` or `<channelEnum id>` block (per-option help of a drop-down or channel state) in a help file | same folder |
| `[help: logger]` | A whole help file (`logger.xml`), no single item | same folder |
| `[def: engine/rpmLimiter/targetBase]` | An id path in `project0_261_05.xml`: scope id, then nested ids, joined by `/`. A bare scope (`[def: ecu]`) means that whole scope | `Xml/PRO/Project/` |
| `[def: struct eCanbusReceiveFrame]` | A `<struct>` in the `<structures>` block of that file (user elements are built from these) | same file |
| `[def: quotas]`, `[def: family]` | The `<quotas>` block, or the `<family>`, `<help>`, `<bvt>` and `<build>` header elements of that file | same file |
| `[enum: eEngineState]` | A `<paramlist>` in the Project or Log definition XML: the option texts and numbers | `Xml/PRO/Project/`, `Xml/PRO/Log/` |
| `[logdef: header]` | Something in `log0_261_05.xml` other than a paramlist | `Xml/PRO/Log/` |
| `[client: Xml/PRO/sensors.xml]` | Another data file in the client folder, by path relative to it, including the help images (`Resources/Help/Content/Images/...`). In `shared-data-master.md` the path is under the Data Master program folder | the client or Data Master folder |
| `[black: XML/Sensors.xml]` | A data file in the EMU Black or EMU Classic client folder (used in the shared files only) | that client's program folder |
| `[maps]` | Observed across the base maps shipped with the client; the sentence says which maps when not all | `Resources/Content/BASE_MAPS/` |
| `[pdf: guide p142]` | Page 142 of a PDF, by key: the page a PDF viewer shows (1-based), not the number printed on the page. `p3, p5`, `p3-5` and `p3 to p5` are lists | the table below |
| `[maps: BMW S54B32]` | Observed in a base map shipped with the client; the name may be the base map or a project inside it (`LT1_Base_v1.3`) | `Resources/Content/BASE_MAPS` |
| `[preset: 0261500109]` | The description part of an injector preset, by part number | `Resources/Content` |

A marker may hold several items of one kind (`[pdf: guide p12, p14]`), change PDF key after a semicolon
(`[pdf: pmu p38; adu p25]`) or change kind inside one marker (`[pdf: datamaster p19; client: Xml/defaultMath.dmmath]`).
`[def: <id> per row]` above a table means the id path of each row is its own `def` marker.

`[assumed]` marks an inference; `[assumed: reason]` or `[assumed, ...]` gives the reason or what would confirm it.
A fact with a marker is [documented]. `[maps]` and `[preset]` facts show what those files hold, not what
the vendor promises. A technical statement without a marker is [assumed]. Nothing here is
[measured], because no fact in this skill has been checked on an ECU or an engine.

The help, the definition files and the PDFs are written for different versions (software guide 261.2.2,
hardware manual for firmware 216.1 and later, client 261.5). Where they disagree, the reference file says so.

## Sources

Page counts and text come from `pdftotext -layout`. Revision is the "Document version" the PDF states
on its first pages; empty means the PDF states none. Links are the addresses listed on
`https://www.ecumaster.com/downloads/`.

| Key | Title | Link | Revision | Accessed |
| --- | --- | --- | --- | --- |
| `guide` | EMU PRO software guide | [PDF](https://www.ecumaster.com/files/EMU_PRO/EMU_PRO_Software_Guide.pdf) | 261.2.2 | 2026-12-18 |
| `manual` | EMU PRO hardware manual | [PDF](https://www.ecumaster.com/files/EMU_PRO/EMU_PRO_Manual.pdf) | 1.1 | 2026-12-18 |
| `pinout8` | EMU PRO 8 pinout | [PDF](https://www.ecumaster.com/files/EMU_PRO/EMU_PRO_8_Pinout_v1.0.pdf) |  | 2026-12-18 |
| `pinout16` | EMU PRO 16 pinout | [PDF](https://www.ecumaster.com/files/EMU_PRO/EMU_PRO_16_Pinout_v1.1.pdf) |  | 2026-12-18 |
| `changelog` | EMU PRO change log, firmware 261.5 | [PDF](https://www.ecumaster.com/files/EMU_PRO/EMU_PRO_ChangeLog_261_5.pdf) |  | 2026-12-18 |
| `howto-fuelfilm` | How to configure fuel film | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Configure_Fuel_Film_in_EMU_PRO.pdf) | 1.0 | 2026-12-18 |
| `howto-vvt` | How to configure VVT | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Configure_VVT_in_EMU_PRO.pdf) | 1.1 | 2026-12-18 |
| `howto-merge` | How to import and merge projects | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Import_Merge_Projects_in_EMU_PRO.pdf) | 1.0 | 2026-12-18 |
| `howto-basemaps` | How to load base maps | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Load_Base_Maps_in_EMU_PRO.pdf) | 1.2 | 2026-12-18 |
| `howto-usblog` | How to log data to a USB drive | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Log_Data_to_a_USB_Drive_in_EMU_PRO.pdf) | 1.1 | 2026-12-18 |
| `howto-gdi` | How to tune the GDI engine | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Tune_the_GDI_Engine_in_EMU_PRO.pdf) | 1.4 | 2026-12-18 |
| `howto-aps` | How to use the APS tuner | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Use_APS_Tuner_in_EMU_PRO.pdf) | 1.0 | 2026-12-18 |
| `howto-dbw` | How to use the DBW tuner | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Use_DBW_Tuner_in_EMU_PRO.pdf) | 1.0 | 2026-12-18 |
| `howto-password` | How to use password protection | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Use_Password_Protection_in_EMU_PRO.pdf) | 1.1 | 2026-12-18 |
| `howto-ve` | How to use the VE tuner | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Use_VE_Tuner_in_EMU_PRO.pdf) | 1.3 | 2026-12-18 |
| `wiring-4cyl` | Wiring diagram example, 4 cylinders | [PDF](https://www.ecumaster.com/files/EMU_PRO/Wiring_Diagram_Example_4_cylinders_EMU_PRO.pdf) |  | 2026-12-18 |
| `wiring-gdi8` | Wiring diagram example, GDI 8 cylinders | [PDF](https://www.ecumaster.com/files/EMU_PRO/Wiring_Diagram_Example_GDI_8_cylinders_EMU_PRO.pdf) |  | 2026-12-18 |
| `wiring-gdi-sent4` | Wiring diagram example, GDI SENT 4 cylinders | [PDF](https://www.ecumaster.com/files/EMU_PRO/Wiring_Diagram_Example_GDI_SENT_4_cylinders_EMU_PRO.pdf) |  | 2026-12-18 |
| `gdi-driver` | GDI Driver manual | [PDF](https://www.ecumaster.com/files/devices/GDIDriver/GDIDriverManual.pdf) | 1.8 | 2026-12-18 |
| `gdi-pinout` | GDI Driver pinout | [PDF](https://www.ecumaster.com/files/devices/GDIDriver/GDI_Driver_Pinout.pdf) | 1.1 | 2026-12-18 |
| `lt1-adapter` | LT1/LT4 adapter manual | [PDF](https://www.ecumaster.com/files/LT1_LT4_PnP_KIT/LT1_LT4_Adapter_Manual.pdf) | 1.0 | 2026-12-18 |
| `lt1-camaro` | How to install the Camaro Gen6 LT1/LT4 PnP kit | [PDF](https://www.ecumaster.com/files/LT1_LT4_PnP_KIT/How-to/How_to_Install_Camaro_Gen6_LT1_LT4_PnP_Kit.pdf) | 1.0 | 2026-12-18 |
| `lt1-corvette` | How to install the Corvette C7 LT1/LT4 PnP kit | [PDF](https://www.ecumaster.com/files/LT1_LT4_PnP_KIT/How-to/How_to_Install_Corvette_C7_LT1_LT4_PnP_Kit.pdf) | 1.0 | 2026-12-18 |
| `datamaster` | Data Master manual | [PDF](https://www.ecumaster.com/files/DataMaster/DataMasterManual.pdf) | 2026.4 | 2026-12-18 |
| `datamaster-changelog` | Data Master change log | [PDF](https://www.ecumaster.com/files/DataMaster/DataMasterChangelog.pdf) |  | 2026-12-18 |
| `datamaster-export` | How to automate log export in Data Master | [PDF](https://www.ecumaster.com/files/DataMaster/How-to/How-to_Automate_Log_Export_in_Data_Master.pdf) | 1.0 | 2026-12-18 |
| `catalogue` | ECUMASTER catalogue 2026 | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2026/08/ECUMASTER_CATALOGUE_2026_WEB.pdf) |  | 2026-12-18 |
| `comparison` | EMU comparison table | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2024/09/emu_comparison_np_v2-2.pdf) |  | 2026-12-18 |
| `guide3` | EMU Black V3 software guide; file `EMU_BLACK_V3_Software_Guide.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK_V3/EMU_BLACK_V3_Software_Guide.pdf) | 1.1, software 3.059 or later | 2026-12-19 |
| `migration` | Migration guide to EMU Black V3 software; file `EMU_BLACK_Migration_Guide_to_V3_Software.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK/EMU_BLACK_Migration_Guide_to_V3_Software.pdf) | 1.1, software 3.059 or later | 2026-12-19 |
| `changelog1` | EMU Classic change log, up to 1.227; file `EMU_Classic_changeLog.pdf` | [PDF](https://www.ecumaster.com/files/EMU/changeLog.pdf) |  | 2026-12-19 |
| `hbridge` | H-Bridge module manual | [PDF](https://www.ecumaster.com/files/devices/h-bridge/h-bridgeManual.pdf) | 8.1 | 2026-12-18 |
| `hbridge-dwg` | CAN H-Bridge drawing | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/CanBridge10A.pdf) |  | 2026-12-18 |
| `lambda-can` | Lambda to CAN manual | [PDF](https://www.ecumaster.com/files/devices/lambda/lambdaManual.pdf) | 1.1 | 2026-12-18 |
| `egt-can` | EGT to CAN manual | [PDF](https://www.ecumaster.com/files/EGT2CAN/EgtToCanManual.pdf) | 2.1 | 2026-12-18 |
| `wheelspeed` | Wheel Speed to CAN manual | [PDF](https://www.ecumaster.com/files/devices/wheelSpeed/wheelSpeedManual.pdf) | 3.0 | 2026-12-18 |
| `wheelspeed-dwg` | Wheel Speed to CAN drawing | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/WheelSpeedModule4.pdf) |  | 2026-12-18 |
| `gps` | GPStoCAN manual | [PDF](https://www.ecumaster.com/files/devices/gps/gpsManual.pdf) |  | 2026-12-18 |
| `gpsv2` | GPStoCAN V2 manual | [PDF](https://www.ecumaster.com/files/devices/gps/gpsV2Manual.pdf) |  | 2026-12-18 |
| `gps2` | GPStoCAN manual for V2 firmware 2.0 or later | [PDF](https://www.ecumaster.com/files/devices/gps2/gps2Manual.pdf) | 3.4 | 2026-12-18 |
| `gps-dwg` | GPStoCAN drawing | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/CanGPS.pdf) |  | 2026-12-18 |
| `tiretemp` | Tire temperature camera manual | [PDF](https://www.ecumaster.com/files/devices/tireTempCam/tireTempCamManual.pdf) | 1.0 | 2026-12-18 |
| `thermalcam-dwg` | CAN thermal camera drawing | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/WheelTemp.pdf) |  | 2026-12-18 |
| `battisol` | Battery isolator manual | [PDF](https://www.ecumaster.com/files/devices/battIsol2/battIsol2Manual.pdf) | 3.3 | 2026-12-18 |
| `switchboard` | CAN Switch Board manual | [PDF](https://www.ecumaster.com/files/devices/switchboard/switchboardManual.pdf) | 2.1 | 2026-12-18 |
| `switchboard-old` | CAN Switch Board manual, older | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2018/08/canSwitchBoard.pdf) |  | 2026-12-18 |
| `keypad` | CAN keyboard manual, 21.09.2021 | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2021/09/canKeyboard-21.09.2021.pdf) |  | 2026-12-18 |
| `geardisplay` | Gear display manual | [PDF](https://www.ecumaster.com/files/devices/gearDisplay/gearDisplayManual.pdf) | 5.0 | 2026-12-18 |
| `gateway` | CAN Gateway Lite manual | [PDF](https://www.ecumaster.com/files/devices/gatewayLite/gatewayLiteManual.pdf) | 1.1 | 2026-12-18 |
| `bt-can` | BT CAN manual | [PDF](https://www.ecumaster.com/files/Manuals/BT_CAN_Manual.pdf) | 1.1 | 2026-12-18 |
| `bt-module` | BT module manual | [PDF](https://www.ecumaster.com/files/Manuals/BT_Module_Manual.pdf) | 1.1 | 2026-12-18 |
| `wireless-panel` | Wireless Racing panel manual | [PDF](https://www.ecumaster.com/files/WIRELESS_RACING_PANEL/Wireless_Racing_Panel_Manual.pdf) | 1.4 | 2026-12-18 |
| `wireless-kit` | Wireless Racing kit manual | [PDF](https://www.ecumaster.com/files/WIRELESS_RACING_KIT/Wireless_Racing_Kit_Manual.pdf) | 1.4 | 2026-12-18 |
| `wireless-changelog` | Wireless Racing change log | [PDF](https://www.ecumaster.com/files/WIRELESS_RACING_PANEL/Wireless_Racing_ChangeLog.pdf) |  | 2026-12-18 |
| `usb-can` | USB to CAN manual | [PDF](https://www.ecumaster.com/files/USBtoCAN/USBtoCAN_Manual.pdf) | 2.1 | 2026-12-18 |
| `usb2can` | USB2CAN | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/USB2CAN.pdf) |  | 2026-12-18 |
| `usb2can-dwg` | USB2CAN (second key, same file) | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/USB2CAN.pdf) |  | 2026-12-18 |
| `edl1` | EDL-1 manual | [PDF](https://www.ecumaster.com/files/EDL/EDL1_Manual.pdf) | 2.8 | 2026-12-18 |
| `edl1-sd` | EDL-1 supported SD cards | [PDF](https://www.ecumaster.com/files/EDL/EDL_1_SD_Cards.pdf) | 1.0 | 2026-12-18 |
| `lightclient` | Light Client manual | [PDF](https://www.ecumaster.com/files/LightClient/LightClientManual.pdf) | 2.3 | 2026-12-18 |
| `lightclient-changelog` | Light Client change log | [PDF](https://www.ecumaster.com/files/LightClient/LightClientChangelog_2_5.pdf) |  | 2026-12-18 |
| `pmu` | PMU manual | [PDF](https://www.ecumaster.com/files/PMU/PMU_Manual.pdf) |  | 2026-12-18 |
| `pmu-changelog` | PMU change log | [PDF](https://www.ecumaster.com/files/PMU/PMU_ChangeLog_122_3.pdf) |  | 2026-12-18 |
| `pmu-can` | PMU control over CAN bus | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/PMU_control_over_CAN_BUS_rev1.pdf) |  | 2026-12-18 |
| `pmu-checksum` | How to calculate CAN checksums in PMU | [PDF](https://www.ecumaster.com/files/PMU/How-to/How-to_Calculate_CAN_Checksums_in_PMU.pdf) | 1.2 | 2026-12-18 |
| `pmu-keyboard` | How to set up keyboards with encoders in PMU | [PDF](https://www.ecumaster.com/files/PMU/How-to/How-to_Set_Up_Keyboards_with_Encoders_in_PMU.pdf) | 1.0 | 2026-12-18 |
| `adu` | ADU manual | [PDF](https://www.ecumaster.com/files/ADU/adu_manual_en.pdf) |  | 2026-12-18 |
| `adu-changelog` | ADU change log | [PDF](https://www.ecumaster.com/files/ADU/ADU_ChangeLog_120_2_2.pdf) |  | 2026-12-18 |
| `adu-pmu` | How to configure the PMU CAN stream in ADU | [PDF](https://www.ecumaster.com/files/ADU/HowTo/How_to_Configure_PMU_CAN_Stream_in_ADU.pdf) | 1.0 | 2026-12-18 |
| `adu-keyboard` | How to set up keyboards with encoders in ADU | [PDF](https://www.ecumaster.com/files/ADU/HowTo/How_to_Set_Up_Keyboards_with_Encoders_in_ADU.pdf) | 1.0 | 2026-12-18 |
| `map400` | MAP-400 datasheet | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/08/MAP-400__ds.pdf) |  | 2026-12-18 |
| `5bar` | 5 Bar sensor datasheet | [PDF](https://www.ecumaster.com/files/SENSORS/5Bar_sensor_ds.pdf) | 1.0 | 2026-12-18 |
| `exhaust-temp` | Exhaust temperature sensor manual | [PDF](https://www.ecumaster.com/files/SENSORS/Exhaust_Temperature_Sensor_Manual.pdf) | 1.0 | 2026-12-18 |
| `rotary12` | 12-position rotary switch datasheet | [PDF](https://www.ecumaster.com/files/ROTARY_SWITCH/12-Position_Rotary_Switch_Datasheet.pdf) | 1.1 | 2026-12-18 |
| `presscal-en` | Oil and fuel pressure sensor manual, English PDF `oil fuel sensor manual en ver02.pdf` inside `pressure-sensors-calibrations.zip` | [ZIP](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/pressure-sensors-calibrations.zip) | ver02 | 2026-12-18 |

Keys that point to one file: `usb2can` and `usb2can-dwg` are both `USB2CAN.pdf`. The `*-dwg` keys are
dimension drawings of the module named before the dash; `CanSwitchBoardV3.pdf` and `dbw_en.pdf` are in the
download folder but no reference cites them.

The manuals, help, definition files and base maps belong to ECUMASTER. This skill restates facts in its own
words and contains no vendor text, base map or preset.

## Client definition files

The EMU PRO client installs plain data files that describe every setting and channel. They are to a
project what the .ini is to a TunerStudio tune. Ask the user for the client program folder (the one that
holds `Xml` and `Resources`) and pass it to the scripts as `--client DIR`; the scripts read the files
below at run time and copy nothing from them.

| Path under the client folder | Holds |
| --- | --- |
| `Xml/PRO/Project/project0_<ver>.xml` | Every setting, table and channel of one project version: id, name, type, unit, divider, min, max, default, axes, structs, quotas and the `<paramlist>` drop-downs. 50 versions, `090` to `261_05`; `261_05` is current |
| `Xml/PRO/Log/log0_<ver>.xml` | The log frame definition and more `<paramlist>`s (states, error flags). Same version keys |
| `Xml/PRO/Units/units0_<ver>.xml` | Units and conversions. Same version keys |
| `Xml/PRO/sensors.xml` | Sensor and calibration presets (temperature, pressure and MAF) |
| `Xml/PRO/masters.xml`, `Resources/Firmware/EMU_PRO` | Firmware versions the client can flash (102.0 to 261.5) and the `.bin` files |
| `Xml/PRO/pinoutTemplate.html` | Pin list template |
| `Xml/PRO/programDefault.emuprolayout` | Default desktop layout |
| `Xml/PRO/buildVersion.xml` | Build type of the client |
| `Resources/Help/Content/<family>/*.xml` | The built-in help, one folder per firmware family (`90` to `262`; `261` is cited here), 24 subject files in `261`; items keyed by id path, plus `<variableEnum>` option help |
| `Resources/Help/Content/Images/<subject>/` | Images of the help (schematics, state diagrams), cited as `[client: ...]` by file |
| `Resources/Content/BASE_MAPS/*.emupro-basemap` | The 7 base maps, see below |
| `Resources/Content/*.emupropreset-Injector` | 15 injector presets |
| `Resources/LogPresets/*.emuprologpreset` | Two logging presets, XML: which channels are logged at which rate |

The `.exe`, `.dll` and firmware `.bin` files are not a source for any fact. The option texts of
drop-downs come only from the `<paramlist>`s and the help; this skill never infers one.

A `.emupro` project holds raw integers, not the displayed values. Displayed value is raw times
multiplier over divider, plus offset; the attributes sit on the definition element
(`scripts/emupro_defs.py` documents the rule it applies).

## What the base maps can show

- 7 base maps hold 9 projects: BMW S54B32, BMW S65B40, BMW B48B20A Gen 1, BMW B58TU Gen 2 and Mini R56 N14
  with one project each; Camaro Gen6 LT1 LT4 and Corvette C7 LT1 LT4 with an LT1 and an LT4 project each.
- A base map is a zip with `manifest.xml`, `description.td` and the project (a zip inside the zip). The two
  GM maps also carry `.emupropart` files (vehicle, transmission, rail sensor, fuel pump, oil sump), GDI Driver
  and Gateway Lite firmware, and Help `.td` files.
- A value in a base map shows what ECUMASTER shipped for one car. It is not a recommendation.
- The manifest states the firmware a project was made for (216.6 for the S54B32), so a map can predate
  the definition version 261.5 of the client.
- The injector presets keep their data in an `<encrypted>` element. Only the description (part number,
  manufacturer, model, engine code, car, equivalents) is readable; the skill uses nothing else and does not
  try to decrypt.

## What was not available

- No `.emuprolog` file and no CSV exported by Data Master or the client. Everything about the content of log
  files is untested.
- No `.canx` or `.dbc` sample file, and no `.pmulog`, `.dmproj`, `.ltc-*` or Light Client `.trace` sample.
- No Diesel Driver manual: only the 2026 catalogue mentions it.
- The extensions `.emuproe`, `.emuprot` and `.emuproscp` appear in no document and no file the client ships.
- Nothing was tested on an ECU or an engine. The Data Master sample logs are `.emublog` (EMU Black) and
  `.adulog` (ADU) only.

## Looking further

The user's client folder holds the help of the installed version, the definition files for every version
the client supports, the base maps and the presets. Read those before guessing. The PDFs are listed on
`https://www.ecumaster.com/downloads/`; the change log (`changelog`) lists what each firmware version
changed. A project from another client version needs the definition file of its own version, which the
scripts pick from `--client` by the project's version number.

# EMU Black: sources

Every source used by this skill, and how to open a citation.

Contents (read only the section you need):

- Citation markers
- Sources
- Client definition files
- What the base maps can show
- What was not available
- Looking further

## Citation markers

No suffix means EMU Black V3, the main target: client 3.061, definition `version3_061.xml` (byte-identical to
`version3_060.xml` and `version3_059.xml`, Project and Log). Suffix `2` means V2: client 2.175, `version2_175.xml`.
Suffix `1` means Classic: client 1.227, `version1_227.xml`.

| Marker | Means | Open it at |
| --- | --- | --- |
| `[help: Fueling#Acceleration/Parameters]` | V3 help: file `Fueling.xml`, `<item id="Acceleration/Parameters">`; `[help: Fueling]` is the whole file | `Resources/Help/EN/` in the V3 client |
| `[help2: Fuelling_EGOFeedbackparameters.html]` | V2 help file; `file.html#a` also matches an `id` or `name` anchor `a` | `Help/EN/` in the V2 client |
| `[help1: file.html]` | Classic help file, same form | `Help/EN/` in the Classic client |
| `[def: rpmLimit]` | A `<symbol name>` under `<variables>` or `<tables>` of `version3_061.xml`; the text gives the display name and menu path. `def2` and `def1` read `version2_175.xml` and `version1_227.xml` | `XML/Project/` |
| `[def: struct eTmpSensorCal]` | A `<struct name>` of that file. Members of a struct are not names of their own | same file |
| `[menu: Fueling/General]` | A chain of `name` attributes in `<configuration>`: a top-level `<item>`, then `<item>`, `<group>` or `<paramblock>` levels, ending on a `<param>`, `<table>`, `<wizard>` or `<function>`. `<rule>` adds no level. `menu2` and `menu1` likewise | same file |
| `[enum: fuelingType]` | A `<paramlist name>` in the Project or the Log definition of that line: option texts and numbers. `enum2`, `enum1` likewise | `XML/Project/`, `XML/Log/` |
| `[logdef: analogIn4]` | Any element with that `name` in `XML/Log/version3_061.xml` (channel, bitfield, group, preset). `logdef2` (`2_175`), `logdef1` (`1_227`) likewise | `XML/Log/` |
| `[client: XML/Sensors.xml]` | Another file or folder of that client, by path relative to the client program folder, case-sensitive; `*` is a glob. `client2`, `client1` likewise | the client folder |
| `[dm: Xml/EMU_BLACK_V3/log.xml]` | A path in the Data Master program folder | Data Master folder |
| `[pdf: guide3 p42]` | Page 42 of a PDF, by key (table below). The page is the one a PDF viewer shows (1-based, `pdftotext -f 42 -l 42`), not the number printed on the page. `p3, p5`, `p3-5` and `p3 to p5` are lists or ranges | `pdf` folder |
| `[maps: AUDIA3_R32_BUB_FW_3_057_V1]` | Observed in a base map, by file name without extension (client `Base maps/` or the downloaded base maps) | see "What the base maps can show" |
| `[sample: Dyno.emublog]` | Observed in a Data Master sample log, by file name | Data Master `EXAMPLES` |

A marker may hold several items of one kind (`[pdf: guide3 p12, p14]`, `[def: a, b]`). A semicolon starts a new kind
(`[pdf: guide3 p12; def: rpmLimit]`) or a new PDF key (`[pdf: guide3 p12; migration p5]`); a bare page after a comma
or semicolon belongs to the last key. A version other than the current one is written in the text ("added in 3.047")
and the marker is checked against 3_061 only. Menu names that contain commas are matched whole before any split.

`[assumed]` marks an inference; `[assumed: reason]` or `[assumed, ...]` gives the reason or what would confirm it. A fact
with a marker is [documented]: the cited item exists and the sentence is the author's reading of it. `[maps]` and
`[sample]` facts show what those files hold, not what the vendor promises. A technical statement without a marker is
[assumed]. Nothing here is [measured]: no fact in this skill has been checked on an ECU or an engine.

`tools/check_emublack_sources.py` resolves the markers of `SKILL.md` and of every reference file against local copies
of the sources: definition symbols, structs, menu paths, paramlists, help files and item ids, client paths, Data Master
paths, base map and sample names, PDF keys and page ranges. The key table of this file is read by that tool: a row
counts when its first cell holds only keys in backticks and a later cell names the PDF, by link or by file name; the
tool maps the key to the text file of the same name. It does not check that a sentence agrees with its source. The five
`shared-*.md` files are checked only for being byte-identical to the emu-pro copies. This file is checked only for the
rule that no line starts with a marker followed by a colon.

The help, the definition files and the PDFs are written for different versions (V3 guide for software 3.059 or later,
hardware manual for firmware 2.169 or later, clients 3.061, 2.175 and 1.227). Where they disagree, the reference file says so.

## Sources

Page counts and text come from `pdftotext -layout`. Revision is what the PDF states on its first pages ("Document
version" and the software or firmware version); empty means the PDF states none. Links are the addresses listed on
`https://www.ecumaster.com/downloads/`. A key that points to two files names both.

| Key | Title | Link | Revision | Accessed |
| --- | --- | --- | --- | --- |
| `adu-black` | ADU application note, EMU Black; file `ADU_AN_emuBlack.pdf` | [PDF](https://www.ecumaster.com/files/ADU/AN/emuBlack.pdf) | 1.01 | 2026-12-19 |
| `adu-classic-can` | ADU application note, EMU Classic over CAN; file `ADU_AN_emuClassicCAN.pdf` | [PDF](https://www.ecumaster.com/files/ADU/AN/emuClassicCAN.pdf) | 1.01 | 2026-12-19 |
| `adu-classic-serial` | ADU application note, EMU Classic over serial; file `ADU_AN_emuClassicSerial.pdf` | [PDF](https://www.ecumaster.com/files/ADU/AN/emuClassicSerial.pdf) | 1.2 | 2026-12-19 |
| `booklet` | EMU Black booklet; file `black_booklet.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/black_booklet.pdf) |  | 2026-12-19 |
| `bt-android` | Bluetooth modules for Android: `Bluetooth-CAN-BUS` (CAN module, page 1) and `bluetooth-manual` (serial module, pages 1 to 4); files `Bluetooth-CAN-BUS.pdf` and `bluetooth-manual.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/Bluetooth-CAN-BUS.pdf); [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2021/10/bluetooth-manual.pdf) |  | 2026-12-19 |
| `can-classic` | EMU CAN bus extension port note; file `emuCanBusManual.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/emuCanBusManual.pdf) |  | 2026-12-19 |
| `catalogue` | ECUMASTER catalogue 2026 | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2026/08/ECUMASTER_CATALOGUE_2026_WEB.pdf) |  | 2026-12-19 |
| `changelog1` | EMU Classic change log, up to 1.227; file `EMU_Classic_changeLog.pdf` | [PDF](https://www.ecumaster.com/files/EMU/changeLog.pdf) |  | 2026-12-19 |
| `changelog2` | EMU Black V2 change log, up to 2.169; file `EMU_BLACK_V2_changeLog_2_169.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK/changeLog_2_169.pdf) |  | 2026-12-19 |
| `changelog3` | EMU Black V3 change log, 3.059 to 3.061; file `EMU_BLACK_V3_changeLog.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK_V3/changeLog.pdf) |  | 2026-12-19 |
| `comparison` | EMU comparison table | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2024/09/emu_comparison_np_v2-2.pdf) |  | 2026-12-19 |
| `datamaster` | Data Master manual | [PDF](https://www.ecumaster.com/files/DataMaster/DataMasterManual.pdf) | 2026.4 | 2026-12-19 |
| `datamaster-changelog` | Data Master change log | [PDF](https://www.ecumaster.com/files/DataMaster/DataMasterChangelog.pdf) |  | 2026-12-19 |
| `datamaster-export` | How to automate log export in Data Master | [PDF](https://www.ecumaster.com/files/DataMaster/How-to/How-to_Automate_Log_Export_in_Data_Master.pdf) | 1.0 | 2026-12-19 |
| `dbw-en` | DBW module note, English; file `dbw_en.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2019/08/dbw_en.pdf) |  | 2026-12-19 |
| `dbw-module` | DBW module note, Polish; file `dbwManual.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/dbwManual.pdf) |  | 2026-12-19 |
| `edl1` | EDL-1 manual | [PDF](https://www.ecumaster.com/files/EDL/EDL1_Manual.pdf) | 2.8 | 2026-12-19 |
| `edl1-sd` | EDL-1 supported SD cards | [PDF](https://www.ecumaster.com/files/EDL/EDL_1_SD_Cards.pdf) | 1.0 | 2026-12-19 |
| `guide3` | EMU Black V3 software guide; file `EMU_BLACK_V3_Software_Guide.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK_V3/EMU_BLACK_V3_Software_Guide.pdf) | 1.1, software 3.059 or later | 2026-12-19 |
| `howto-files` | How to prepare files in EMU Black; file `How-to_Prepare_Files_in_EMU_BLACK.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK/How-to/How-to_Prepare_Files_in_EMU_BLACK.pdf) | 1.0, software 2.169 or later | 2026-12-19 |
| `howto-trigger` | How to configure the trigger in EMU Black; file `How-to_Configure_Trigger_in_EMU_BLACK.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK/How-to/How-to_Configure_Trigger_in_EMU_BLACK.pdf) | 1.0, software 2.169 or later | 2026-12-19 |
| `manual-black` | EMU Black hardware manual; file `EMU_BLACK_manual.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK/EMU_BLACK_manual.pdf) | 1.4, firmware 2.169 or later | 2026-12-19 |
| `manual-classic` | EMU Classic manual (installed with the client as Manual/MANUAL_EN.pdf; same document as emu_manual.pdf); file `EMU_Classic_MANUAL_EN.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/emu_manual.pdf) | firmware 1.1 | 2026-12-19 |
| `migration` | Migration guide to EMU Black V3 software; file `EMU_BLACK_Migration_Guide_to_V3_Software.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK/EMU_BLACK_Migration_Guide_to_V3_Software.pdf) | 1.1, software 3.059 or later | 2026-12-19 |
| `mux-black` | Analog multiplexer wiring, EMU Black; file `black_mux_wiringv1.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2018/05/black_mux_wiringv1.pdf) |  | 2026-12-19 |
| `mux-classic` | Analog multiplexer wiring, EMU Classic; file `classic_mux_wiringv1.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2018/05/classic_mux_wiringv1.pdf) |  | 2026-12-19 |
| `pinout-black` | EMU Black pinout; file `EMU_Black_pinout.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2020/05/EMU_Black_pinout.pdf) |  | 2026-12-19 |
| `pinout-classic` | EMU Classic pinout; file `EMU_Classic_pinout.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2020/05/EMU_Classic_pinout.pdf) |  | 2026-12-19 |
| `pnp-3sgte` | P&P adapter 3S-GTE; file `manuaL_3sgte_II.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/manuaL_3sgte_II.pdf) |  | 2026-12-19 |
| `pnp-aan` | P&P adapter Audi 2.2 turbo (AAN, 3B); file `manual_AUDI_AAN_3B.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/manual_AUDI_AAN_3B.pdf) |  | 2026-12-19 |
| `pnp-abarth` | P&P adapter Fiat 500 Abarth; file `manual_abarth500.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/manual_abarth500.pdf) |  | 2026-12-19 |
| `pnp-bam` | BAM plug-in ECU extension plug pinout; file `BAM-pp-extension-plug-pinout.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2022/01/BAM-pp-extension-plug-pinout.pdf) |  | 2026-12-19 |
| `pnp-bfh` | VW BFH plug-in ECU pinout spreadsheet; file `BFH-pinout-spreadsheet-v2.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2022/01/BFH-pinout-spreadsheet-v2.pdf) |  | 2026-12-19 |
| `pnp-bub` | VW BUB plug-in ECU pinout spreadsheet; file `BUB-Pinout-spreadsheet-v2.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2022/01/BUB-Pinout-spreadsheet-v2.pdf) |  | 2026-12-19 |
| `pnp-evo` | P&P adapter Mitsubishi Evolution 4 to 8; file `manual_evo4-8.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/manual_evo4-8.pdf) |  | 2026-12-19 |
| `pnp-ext` | 2ZR extension wiring pinout; file `Extension-wiring-pinout.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2022/01/Extension-wiring-pinout.pdf) |  | 2026-12-19 |
| `pnp-nissan76` | Nissan 76 pin interconnector for RB20, RB25, RB26 and SR20; file `Nissan_76_Pin_Interconnector_RB20_25_26_SR20_Manual.pdf` | [PDF](https://www.ecumaster.com/files/Manuals/Nissan_76_Pin_Interconnector_RB20_25_26_SR20_Manual.pdf) | 2.0 | 2026-12-19 |
| `pnp-r53` | Mini Cooper R53 plug-in ECU application note; file `miniR53_pnp_manual.pdf` | [PDF](https://www.ecumaster.com/files/Manuals/miniR53_pnp_manual.pdf) | 1.0 | 2026-12-19 |
| `pnp-r53-old` | P&P adapter Mini Cooper S R50-R53; file `manual_R53.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/manual_R53.pdf) |  | 2026-12-19 |
| `pnp-sr20` | P&P adapter Nissan SR20DET EU; file `manuaL_sr20det_EU.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/manuaL_sr20det_EU.pdf) |  | 2026-12-19 |
| `spec-black` | EMU Black dimension drawing; file `EMU-Black.pdf` | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2021/11/EMU-Black.pdf) |  | 2026-12-19 |
| `wiring-black` | Wiring diagram example, 4 cylinders, EMU Black V2; file `Wiring_Diagram_Example_4_cylinders_EMU_BLACK.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK/Wiring_Diagram_Example_4_cylinders_EMU_BLACK.pdf) | ver. 1.4 | 2026-12-19 |

No key is in the table without a use in `SKILL.md` or a reference file other than the shared ones. The
`edl1`, `edl1-sd`, `catalogue`, `comparison`, `datamaster`, `datamaster-changelog` and `datamaster-export` rows
repeat the emu-pro rows (same files).

### Keys of the shared files

The five `shared-*.md` files (`shared-data-master.md`, `shared-can-modules.md`, `shared-can-io.md`,
`shared-pmu-adu.md`, `shared-sensors.md`) are byte-identical copies from the emu-pro skill and keep its marker
meanings, not those above. In them `def`, `enum`, `help` and `client` point into the EMU PRO client 261.5
(`Xml/PRO/Project/project0_261_05.xml`, `Resources/Help/Content/261/`), `client` in `shared-data-master.md` points into
the Data Master program folder, and `black` points into the EMU Black or EMU Classic client folder. Their PDF keys are
these; `guide`, `manual`, `changelog`, `pinout8` and `pinout16` are the EMU PRO documents, never the EMU Black ones.
The rows are copied from the emu-pro skill, including its access date.

| Key | Title | Link | Revision | Accessed |
| --- | --- | --- | --- | --- |
| `5bar` | 5 Bar sensor datasheet | [PDF](https://www.ecumaster.com/files/SENSORS/5Bar_sensor_ds.pdf) | 1.0 | 2026-12-18 |
| `adu` | ADU manual | [PDF](https://www.ecumaster.com/files/ADU/adu_manual_en.pdf) |  | 2026-12-18 |
| `adu-changelog` | ADU change log | [PDF](https://www.ecumaster.com/files/ADU/ADU_ChangeLog_120_2_2.pdf) |  | 2026-12-18 |
| `adu-keyboard` | How to set up keyboards with encoders in ADU | [PDF](https://www.ecumaster.com/files/ADU/HowTo/How_to_Set_Up_Keyboards_with_Encoders_in_ADU.pdf) | 1.0 | 2026-12-18 |
| `adu-pmu` | How to configure the PMU CAN stream in ADU | [PDF](https://www.ecumaster.com/files/ADU/HowTo/How_to_Configure_PMU_CAN_Stream_in_ADU.pdf) | 1.0 | 2026-12-18 |
| `battisol` | Battery isolator manual | [PDF](https://www.ecumaster.com/files/devices/battIsol2/battIsol2Manual.pdf) | 3.3 | 2026-12-18 |
| `bt-can` | BT CAN manual | [PDF](https://www.ecumaster.com/files/Manuals/BT_CAN_Manual.pdf) | 1.1 | 2026-12-18 |
| `bt-module` | BT module manual | [PDF](https://www.ecumaster.com/files/Manuals/BT_Module_Manual.pdf) | 1.1 | 2026-12-18 |
| `catalogue` | ECUMASTER catalogue 2026 | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2026/08/ECUMASTER_CATALOGUE_2026_WEB.pdf) |  | 2026-12-18 |
| `changelog` | EMU PRO change log, firmware 261.5 | [PDF](https://www.ecumaster.com/files/EMU_PRO/EMU_PRO_ChangeLog_261_5.pdf) |  | 2026-12-18 |
| `changelog1` | EMU Classic change log, up to 1.227; file `EMU_Classic_changeLog.pdf` | [PDF](https://www.ecumaster.com/files/EMU/changeLog.pdf) |  | 2026-12-19 |
| `datamaster` | Data Master manual | [PDF](https://www.ecumaster.com/files/DataMaster/DataMasterManual.pdf) | 2026.4 | 2026-12-18 |
| `datamaster-changelog` | Data Master change log | [PDF](https://www.ecumaster.com/files/DataMaster/DataMasterChangelog.pdf) |  | 2026-12-18 |
| `datamaster-export` | How to automate log export in Data Master | [PDF](https://www.ecumaster.com/files/DataMaster/How-to/How-to_Automate_Log_Export_in_Data_Master.pdf) | 1.0 | 2026-12-18 |
| `edl1` | EDL-1 manual | [PDF](https://www.ecumaster.com/files/EDL/EDL1_Manual.pdf) | 2.8 | 2026-12-18 |
| `edl1-sd` | EDL-1 supported SD cards | [PDF](https://www.ecumaster.com/files/EDL/EDL_1_SD_Cards.pdf) | 1.0 | 2026-12-18 |
| `egt-can` | EGT to CAN manual | [PDF](https://www.ecumaster.com/files/EGT2CAN/EgtToCanManual.pdf) | 2.1 | 2026-12-18 |
| `exhaust-temp` | Exhaust temperature sensor manual | [PDF](https://www.ecumaster.com/files/SENSORS/Exhaust_Temperature_Sensor_Manual.pdf) | 1.0 | 2026-12-18 |
| `gateway` | CAN Gateway Lite manual | [PDF](https://www.ecumaster.com/files/devices/gatewayLite/gatewayLiteManual.pdf) | 1.1 | 2026-12-18 |
| `geardisplay` | Gear display manual | [PDF](https://www.ecumaster.com/files/devices/gearDisplay/gearDisplayManual.pdf) | 5.0 | 2026-12-18 |
| `gps` | GPStoCAN manual | [PDF](https://www.ecumaster.com/files/devices/gps/gpsManual.pdf) |  | 2026-12-18 |
| `gps-dwg` | GPStoCAN drawing | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/CanGPS.pdf) |  | 2026-12-18 |
| `gps2` | GPStoCAN manual for V2 firmware 2.0 or later | [PDF](https://www.ecumaster.com/files/devices/gps2/gps2Manual.pdf) | 3.4 | 2026-12-18 |
| `gpsv2` | GPStoCAN V2 manual | [PDF](https://www.ecumaster.com/files/devices/gps/gpsV2Manual.pdf) |  | 2026-12-18 |
| `guide` | EMU PRO software guide | [PDF](https://www.ecumaster.com/files/EMU_PRO/EMU_PRO_Software_Guide.pdf) | 261.2.2 | 2026-12-18 |
| `guide3` | EMU Black V3 software guide; file `EMU_BLACK_V3_Software_Guide.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK_V3/EMU_BLACK_V3_Software_Guide.pdf) | 1.1, software 3.059 or later | 2026-12-19 |
| `hbridge` | H-Bridge module manual | [PDF](https://www.ecumaster.com/files/devices/h-bridge/h-bridgeManual.pdf) | 8.1 | 2026-12-18 |
| `hbridge-dwg` | CAN H-Bridge drawing | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/CanBridge10A.pdf) |  | 2026-12-18 |
| `howto-usblog` | How to log data to a USB drive | [PDF](https://www.ecumaster.com/files/EMU_PRO/How-to/How-to_Log_Data_to_a_USB_Drive_in_EMU_PRO.pdf) | 1.1 | 2026-12-18 |
| `keypad` | CAN keyboard manual, 21.09.2021 | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2021/09/canKeyboard-21.09.2021.pdf) |  | 2026-12-18 |
| `lambda-can` | Lambda to CAN manual | [PDF](https://www.ecumaster.com/files/devices/lambda/lambdaManual.pdf) | 1.1 | 2026-12-18 |
| `lightclient` | Light Client manual | [PDF](https://www.ecumaster.com/files/LightClient/LightClientManual.pdf) | 2.3 | 2026-12-18 |
| `lightclient-changelog` | Light Client change log | [PDF](https://www.ecumaster.com/files/LightClient/LightClientChangelog_2_5.pdf) |  | 2026-12-18 |
| `map400` | MAP-400 datasheet | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/08/MAP-400__ds.pdf) |  | 2026-12-18 |
| `migration` | Migration guide to EMU Black V3 software; file `EMU_BLACK_Migration_Guide_to_V3_Software.pdf` | [PDF](https://www.ecumaster.com/files/EMU_BLACK/EMU_BLACK_Migration_Guide_to_V3_Software.pdf) | 1.1, software 3.059 or later | 2026-12-19 |
| `pinout16` | EMU PRO 16 pinout | [PDF](https://www.ecumaster.com/files/EMU_PRO/EMU_PRO_16_Pinout_v1.1.pdf) |  | 2026-12-18 |
| `pinout8` | EMU PRO 8 pinout | [PDF](https://www.ecumaster.com/files/EMU_PRO/EMU_PRO_8_Pinout_v1.0.pdf) |  | 2026-12-18 |
| `pmu` | PMU manual | [PDF](https://www.ecumaster.com/files/PMU/PMU_Manual.pdf) |  | 2026-12-18 |
| `pmu-can` | PMU control over CAN bus | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/PMU_control_over_CAN_BUS_rev1.pdf) |  | 2026-12-18 |
| `pmu-changelog` | PMU change log | [PDF](https://www.ecumaster.com/files/PMU/PMU_ChangeLog_122_3.pdf) |  | 2026-12-18 |
| `pmu-checksum` | How to calculate CAN checksums in PMU | [PDF](https://www.ecumaster.com/files/PMU/How-to/How-to_Calculate_CAN_Checksums_in_PMU.pdf) | 1.2 | 2026-12-18 |
| `pmu-keyboard` | How to set up keyboards with encoders in PMU | [PDF](https://www.ecumaster.com/files/PMU/How-to/How-to_Set_Up_Keyboards_with_Encoders_in_PMU.pdf) | 1.0 | 2026-12-18 |
| `presscal-en` | Oil and fuel pressure sensor manual, English PDF `oil fuel sensor manual en ver02.pdf` inside `pressure-sensors-calibrations.zip` | [ZIP](https://www.ecumaster.com/wp/wp-content/uploads/2016/11/pressure-sensors-calibrations.zip) | ver02 | 2026-12-18 |
| `rotary12` | 12-position rotary switch datasheet | [PDF](https://www.ecumaster.com/files/ROTARY_SWITCH/12-Position_Rotary_Switch_Datasheet.pdf) | 1.1 | 2026-12-18 |
| `switchboard` | CAN Switch Board manual | [PDF](https://www.ecumaster.com/files/devices/switchboard/switchboardManual.pdf) | 2.1 | 2026-12-18 |
| `switchboard-old` | CAN Switch Board manual, older | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2018/08/canSwitchBoard.pdf) |  | 2026-12-18 |
| `thermalcam-dwg` | CAN thermal camera drawing | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/WheelTemp.pdf) |  | 2026-12-18 |
| `tiretemp` | Tire temperature camera manual | [PDF](https://www.ecumaster.com/files/devices/tireTempCam/tireTempCamManual.pdf) | 1.0 | 2026-12-18 |
| `usb-can` | USB to CAN manual | [PDF](https://www.ecumaster.com/files/USBtoCAN/USBtoCAN_Manual.pdf) | 2.1 | 2026-12-18 |
| `usb2can` | USB2CAN | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/USB2CAN.pdf) |  | 2026-12-18 |
| `usb2can-dwg` | USB2CAN (second key, same file) | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/USB2CAN.pdf) |  | 2026-12-18 |
| `wheelspeed` | Wheel Speed to CAN manual | [PDF](https://www.ecumaster.com/files/devices/wheelSpeed/wheelSpeedManual.pdf) | 3.0 | 2026-12-18 |
| `wheelspeed-dwg` | Wheel Speed to CAN drawing | [PDF](https://www.ecumaster.com/wp/wp-content/uploads/2023/01/WheelSpeedModule4.pdf) |  | 2026-12-18 |
| `wireless-changelog` | Wireless Racing change log | [PDF](https://www.ecumaster.com/files/WIRELESS_RACING_PANEL/Wireless_Racing_ChangeLog.pdf) |  | 2026-12-18 |
| `wireless-kit` | Wireless Racing kit manual | [PDF](https://www.ecumaster.com/files/WIRELESS_RACING_KIT/Wireless_Racing_Kit_Manual.pdf) | 1.4 | 2026-12-18 |
| `wireless-panel` | Wireless Racing panel manual | [PDF](https://www.ecumaster.com/files/WIRELESS_RACING_PANEL/Wireless_Racing_Panel_Manual.pdf) | 1.4 | 2026-12-18 |

The manuals, help, definition files and base maps belong to ECUMASTER. This skill restates facts in its own words and
contains no vendor text, base map or preset.

## Client definition files

Each client installs plain data files that describe every setting and channel. They are to a project what the .ini
is to a TunerStudio tune. Ask the user for the client program folder (the one that holds `XML`) and pass it to the
scripts as `--client DIR`, once per line; the scripts read the files at run time and copy nothing from them. A project's
`version` attribute selects the definition: `<project version="3.057">` reads `version3_057.xml`. Some shipped
presets and old base maps carry `version="1.0"` or `"0.000"`, which match no V3 or V2 file [maps: Honda S2000 F20C].

| Path under the client folder | V3 (3.061) | V2 (2.175) | Classic (1.227) |
| --- | --- | --- | --- |
| `XML/Project/version<N>_<NNN>.xml` | 62 files, `3_000` to `3_061`; also `V2/version2_174.xml`, a V2 definition (that the V2 importer reads it is inferred from the folder name, not documented) | 176 files, `2_000` to `2_175` | 218 files: 29 named `0_256`, `0_972` to `0_999`, then 189 named `1_000` to `1_227` |
| `XML/Log/version<N>_<NNN>.xml` | 62 files, `3_000` to `3_061`, plus `version2_156.xml` (its use is not documented) | 176 files, `2_000` to `2_175` | 218 files, same names as Project |
| `XML/Sensors.xml` | sensor and calibration presets | same | same |
| Help | `Resources/Help/EN/`: 23 subject XML files, `TOC.xml`, `meta.xml`, an `Images` folder (134 files); other languages in `DE ES FR IT JA PL`; `help.chm` is not a source | `Help/EN/`: 307 files, mostly `<Subject>_<Item>.html`; `Help/IMAGES` | `Help/EN/`: 227 files, mostly `.html`; `Help/IMAGES` |
| Throttle presets | `XML/dbw/autotune.definition` only | `XML/DBW/`: 86 `.emu` and `.emub` projects plus `autotune.definition` | `XML/DBW/`: 77 `.emu` and `.emub` projects |
| Trigger presets | `XML/triggers/`: 11 XML files, one per engine | none | none |
| Base maps | `Base maps/`: 2 maps with a `.txt` note each | none | none |
| Other | `XML/config.xml`, `XML/programDefault.emublayout`, `Firmware/` (`.bin`, not a source) | `XML/config.xml`, `XML/programDefault.emublayout`, `XML/version2_087.xml`, `Firmware/` | `Manual/MANUAL_EN.pdf` (see `manual-classic`), `XML/programDefault.emulayout`, `Firmware/` |

- Project definition: `<memorymap>` with `<structures>`, `<variables>` (`<symbol name storage type divider unit default
  min max>`), `<paramlist>` drop-downs and `<tables>`; then `<configuration>`, the menu tree that gives each setting its
  display name and menu path. V3, V2 and Classic share this schema. Setting names are not shared alike: Classic and V2
  match for most names, V2 and V3 for about half.
- Log definition: every channel in frame order (`<symbol name storage type divider unit ...>`), bitfields, paramlists and
  `<presets>`: 16 presets in V3, 12 in V2, 8 in Classic. V3 also has
  `<logGroups>`; V2 and Classic have none.
- Data Master (2026.4) holds three log definitions beside the EMU PRO ones: `Xml/EMU/log.xml` (Classic),
  `Xml/EMU_BLACK/log.xml` (V2) and `Xml/EMU_BLACK_V3/log.xml` (V3) [dm: Xml/EMU/log.xml, Xml/EMU_BLACK/log.xml,
  Xml/EMU_BLACK_V3/log.xml]. Which of them a given log file needs is not documented in the sources.

The `.exe`, `.dll`, `.chm` and firmware `.bin` files are not a source for any fact. Option texts of drop-downs come only
from the `<paramlist>`s and the help; this skill never infers one.

A project holds file values, not always the displayed ones. Rules settled on all readable base maps
([project-file.md](project-file.md) sections 3 and 4; `scripts/emublack_defs.py` applies them): displayed = file value /
`divider`, a negative divider multiplies, divider 0 counts as 1; `min`, `max` and `default` in a definition are file
values; an `offset` on a V3 project symbol is not applied, because the file already holds the displayed value (V2
has offsets on four tables only, Classic on none; V2 `boostTarget1`/`2` read file value x 2 kPa). Table data is hexadecimal words with a minus sign, X
fastest. A single definition default is decimal unless `defHex="1"`; a list default is hex either way. For log
channels, raw / divider + offset is [assumed]: supported for V2 by the two samples under the fitted layout and by gauge
ranges in the definitions ([logging.md](logging.md) sections 11, 12).

## What the base maps can show

- Base maps come from `https://www.ecumaster.com/base-maps` (V3 3, V2 6, Classic 25 and plug-in ECU start maps) and
  from the V3 client `Base maps/` folder (2, both of one car).
- V3: the web site has 3 maps. Only `AUDIA3_R32_BUB_FW_3_057_V1.emub3` is plain XML; `Ford_Focus_ST225_MK2_FL_FW_3_066_V1`
  and `Lexus_is200_1GFE_3_069_V1` are zip archives with four `.crypted` members, as is the client's second map
  `AUDIA3_R32_BUB_FW_3_047_V1` (the 3.057 file is byte-identical to the web copy). Encrypted maps are not read and never
  decrypted. So every "observed in a base map" for V3 rests on one car, an Audi A3 R32 with a BUB engine
  [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- V2: 6 plain `.emub` maps (Ford Focus ST RS Mk2, GM LS3 idle only, Honda Civic K20A2, Opel Astra OPC, Subaru Impreza STI
  EJ20 with 4 triggers, Toyota Supra Mk4 2JZ-GTE), project versions 2.035 to 2.100. Five plug-in ECU start maps (`.emub`)
  hold versions 2.075 to 2.153 and a sensor calibration pack (a `.emut` preset and a PDF) [maps:
  Ford_Focus_ST_RS_Mk2_B5254T, GM_LS3_idle_only, Honda_Civic_K20A2, Opel_Astra_OPC_Z20LEH,
  Toyota_Supra_Mk4_2JZ-GTE, 2zzdbwstart_pnpECU, BAM_pnp_startup_135, MiniR53_PNP_ECU].
- Classic: 25 plain `.emu` maps, several of them marked "idle only" or "partially mapped" in the file name; their project versions are `0.000`, `1.0`
  or 1.062 to 1.183 [maps: Toyota Supra Mk4 2JZ-GTE, Honda S2000 F20C].
- A value in a base map shows what ECUMASTER shipped for one car. It is not a recommendation or a target.
- A map can predate or postdate the definition of the client: the V3 maps for 3.066 and 3.069 postdate client 3.061.

## What was not available

- No `.emublog3`, `.emulog`, EDL-1 (`.bgc`, `.bg3`, `.bgg`) or CSV sample. Everything on those formats comes from
  definitions and documents. `emublack_log.py` reads `.emublog3` and `.emulog` only if a file fits the rule fitted on
  the V2 samples (untested), reads CSV untested, and refuses the EDL-1 files.
- Two V2 `.emublog` samples only (`Drag.emublog`, `Dyno.emublog`) [sample: Drag.emublog, Dyno.emublog]. They decode
  with a fitted layout, not a documented one: gzip, a 12-byte header, 308-byte frames; the packed channels of every V2
  Log definition from 2.108 to 2.175 fit (the data cannot tell them apart; 2.116 and later fill 291 bytes), and the
  frame tail is described by no definition. So `.emublog` support is tested on two files, fitted and partial
  ([logging.md](logging.md), section 11).
- No fuel equation for V3: the V3 help names the inputs but gives no formula ([fuel.md](fuel.md)). The V2 help has one.
- No documentation of the project checksums (`variablesChecksum`, `tablesChecksum`), of the byte layout of
  `userCANStream`, or of the numbers of user function operators beyond what one base map shows
  ([project-file.md](project-file.md), [can.md](can.md), [functions.md](functions.md)).
- Encrypted maps (three V3 maps) were not read. The guide documents the device password, not how a `.crypted` file is
  made or opened.
- Nothing was tested on an ECU or an engine, and no project written by the scripts was loaded in a client.
- Client 3.061 is older than the firmware 3.066 and 3.069 of the newest web base maps, so a project from that firmware
  has no definition here ([firmware-versions.md](firmware-versions.md)).
- Data Master was not run; its three `log.xml` files were read as data only.

## Looking further

- Help: V3, open `Resources/Help/EN/<File>.xml` and find `<item id="...">`. V2 and Classic, open `Help/EN/<file>.html`.
- Definitions: search `<symbol name="x"` in `XML/Project/version3_061.xml` (`version2_175.xml`, `version1_227.xml`); a
  menu path is the chain of `name` attributes under `<configuration>`.
- A PDF page: `pdftotext -f 42 -l 42 -layout file.pdf -`. Page numbers in markers are viewer pages.
- A project: `scripts/emublack_project.py explain <name>` prints a setting with its display name,
  scaling and drop-down texts.
- Check every citation against local copies:

```
python3 tools/check_emublack_sources.py --black3 DIR --black2 DIR --classic DIR --pdf TXTDIR \
    --datamaster DIR --maps DIR --samples DIR
```

  Every option is optional; a marker kind whose source was not given is reported as not checked, not failed. `--pdf`
  takes the folder of `pdftotext -layout` text files named like the PDFs.
- The user's client folder holds the help and definitions of the installed version. Read those before guessing. The
  change logs (`changelog3`, `changelog2`, `changelog1`) list what each firmware version changed.

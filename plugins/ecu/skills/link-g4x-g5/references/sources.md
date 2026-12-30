# Link G4X and G5: sources

Every source used by this skill, and how to open a citation.

Contents (read only the section you need):

- Citation markers
- Sources
- PCLink data files
- What the sample logs can show
- What was not available
- Looking further

## Citation markers

| Marker | Means | Open it at |
| --- | --- | --- |
| `[help: fuelsetup]` | A page of the PCLink help, by file name without `.htm`. `[help: fuelsetup, injector_setup]` cites two pages | PCLink, Help menu, or `Help_File_ENG.chm` in the PCLink program folder (unpack it with `7z x` to get one `.htm` per page) |
| `[img: hmfile_hash_71394c42.png]` | An image of that help, by file name: pinouts, diagrams, screenshots | the unpacked help |
| `[pclink: DefaultParameterConfig.rtcr]` | A file or folder that PCLink installs, by path relative to the program folder | the PCLink program folder |
| `[pdf: neo4-quickstart-guide p3]` | Page 3 of a PDF, by key: the page a PDF viewer shows (1-based). `p3, p5` and `p3-5` are lists | the table below |
| `[web: sample-pc-log-csv]` | A file or page on the web, by key | the table below |
| `[assumed]`, `[assumed: reason]` | An inference, with the reason or what would confirm it | |

A marker may hold several items of one kind, and may change kind after a semicolon
(`[help: can; pdf: can-lambda-manual p4]`). A fact with a marker is [documented]. A `[web]`
fact taken from a sample file shows what that one file holds, not what the vendor promises.
A technical statement without a marker is [assumed], whether or not it says so. Nothing here
is [measured]: no fact in this skill has been checked on an ECU or an engine.

The help describes PCLink 7.8.2 (G4X firmware 6.31.2, G5 firmware 7.8.2, dated 29/04/2026)
but keeps older text and screenshots; several pages contradict each other, and the subject
files say where.

## Sources

| Key | Source | Link | Revision | Accessed |
| --- | --- | --- | --- | --- |
| `help`, `img`, `pclink` | PCLink installer `PCLink-EN-7.8.2.exe`: help file, data files, sample tune names | [downloads](https://linkecu.com/pages/downloads) | 7.8.2 | 2026-12-29 |
| `pclink-7.8.2-release-notes` | PCLink and firmware release notes | [PDF](https://downloads.linkecu.com/software/pclink/7.8.2/pclink-7.8.2-release-notes.pdf) | 7.8.2 | 2026-12-29 |
| `atomx-quickstart-guide` | Atom X quick start guide | [PDF](https://downloads.linkecu.com/docs/wire-in-ecus/atomx-quickstart-guide.pdf) | | 2026-12-29 |
| `monsoonx-quickstart-guide` | Monsoon X quick start guide | [PDF](https://downloads.linkecu.com/docs/wire-in-ecus/monsoonx-quickstart-guide.pdf) | | 2026-12-29 |
| `stormx-quickstart-guide-2020-02-05` | Storm X quick start guide | [PDF](https://downloads.linkecu.com/docs/wire-in-ecus/stormx-quickstart-guide-2020-02-05.pdf) | 2020-02-05 | 2026-12-29 |
| `furyx-quickstart-guide` | Fury X quick start guide | [PDF](https://downloads.linkecu.com/docs/wire-in-ecus/furyx-quickstart-guide.pdf) | | 2026-12-29 |
| `xtremex-quickstart-guide` | Xtreme X quick start guide | [PDF](https://downloads.linkecu.com/docs/wire-in-ecus/xtremex-quickstart-guide.pdf) | | 2026-12-29 |
| `g5-voodoo-pro-quickstart-guide` | G5 Voodoo Pro quick start guide | [PDF](https://downloads.linkecu.com/docs/g5-voodoo-pro/g5-voodoo-pro-quickstart-guide.pdf) | | 2026-12-29 |
| `g5-voodoo-pro-v2-quickstart-guide` | G5 Voodoo Pro V2 quick start guide | [PDF](https://downloads.linkecu.com/docs/g5-voodoo-pro-v2/g5-voodoo-pro-v2-quickstart-guide.pdf) | | 2026-12-29 |
| `neo4-quickstart-guide` | G5 Voodoo Neo 4 quick start guide | [PDF](https://downloads.linkecu.com/docs/g5-voodoo-neo/neo4-quickstart-guide.pdf) | | 2026-12-29 |
| `neo6-quickstart-guide-2025-06` | G5 Voodoo Neo 6 quick start guide | [PDF](https://downloads.linkecu.com/docs/g5-voodoo-neo/neo6-quickstart-guide-2025-06.pdf) | 2025-06 | 2026-12-29 |
| `can-lambda-manual` | CAN Lambda manual | [PDF](https://downloads.linkecu.com/docs/accessories/can-lambda-manual.pdf) | | 2026-12-29 |
| `can-lambda-quickstart-guide` | CAN Lambda quick start guide | [PDF](https://downloads.linkecu.com/docs/accessories/can-lambda-quickstart-guide.pdf) | | 2026-12-29 |
| `hc20x` | Plug-in manual: Honda Integra DC5 / Civic | [PDF](https://downloads.linkecu.com/docs/plugin-ecus/dc5/hc20x.pdf) | | 2026-12-29 |
| `taltx` | Plug-in manual: Toyota Altezza | [PDF](https://downloads.linkecu.com/docs/plugin-ecus/taltx.pdf) | | 2026-12-29 |
| `ts2jzx` | Plug-in manual: Toyota Supra 2JZ | [PDF](https://downloads.linkecu.com/docs/plugin-ecus/ts2jzx.pdf) | | 2026-12-29 |
| `ngtrx` | Plug-in manual: Nissan GTR | [PDF](https://downloads.linkecu.com/docs/plugin-ecus/ngtrx.pdf) | | 2026-12-29 |
| `kb-first-start` | Link knowledge base: working to first start | [page](https://support.linkecu.com/learn/latest/get-started/getting-running/working-to-first-start) | | 2026-12-29 |
| `kb-configuring-a-tune` | Link knowledge base: configuring a tune | [page](https://support.linkecu.com/learn/latest/get-started/getting-running/configuring-a-tune) | | 2026-12-29 |
| `kb-fuel-systems` | Link knowledge base: fuel systems | [page](https://support.linkecu.com/learn/latest/get-started/getting-running/fuel-systems) | | 2026-12-29 |
| `kb-cold-start-lambda` | Link knowledge base: cold start lambda | [page](https://support.linkecu.com/learn/latest/tech-tips/cold-start-lambda) | | 2026-12-29 |
| `kb-logging-downloads` | Link knowledge base: logging downloads | [page](https://support.linkecu.com/learn/latest/tech-tips/logging-downloads) | | 2026-12-29 |
| `kb-table-hotkeys` | Link knowledge base: PCLink table hotkeys | [page](https://support.linkecu.com/learn/latest/tech-tips/pclink-table-hotkeys) | | 2026-12-29 |
| `kb-runtime-views` | Link knowledge base: runtime views and logging views | [page](https://support.linkecu.com/learn/latest/tech-tips/pclink-runtime-views-and-logging-views) | | 2026-12-29 |
| `kb-new-settings-views` | Link knowledge base: opening new ECU settings views | [page](https://support.linkecu.com/learn/latest/tech-tips/opening-new-ecu-settings-views) | | 2026-12-29 |
| `kb-di-information` | Link knowledge base: information needed for tuning direct injection | [page](https://support.linkecu.com/di-kb/latest/working-with-direct-injection/information-needed-for-tuning-direct-injection) | | 2026-12-29 |
| `kb-di-driver-4-installation` | Link knowledge base: DI Driver 4 installation | [page](https://support.linkecu.com/di-kb/latest/di-driver-4-user-manual/installation) | | 2026-12-29 |
| `kb-di-driver-4-configuration` | Link knowledge base: DI Driver 4 configuration | [page](https://support.linkecu.com/di-kb/latest/di-driver-4-user-manual/configuration) | | 2026-12-29 |
| `kb-di-characterisations` | Link knowledge base: published DI characterisations | [page](https://support.linkecu.com/di-kb/latest/di-driver-4-faq/current-published-characterisations) | | 2026-12-29 |
| `kb-di-2ur-gse` | Link knowledge base: DI characterisation, Toyota 2UR-GSE | [page](https://support.linkecu.com/di-kb/latest/di-driver-4-faq/current-published-characterisations/toyota-2ur-gse) | | 2026-12-29 |
| `kb-lsu-lifespan` | Link knowledge base: LSU 4.9 sensor lifespan | [page](https://support.linkecu.com/acc-kb/latest/sensors/oxygen-sensors/lsu-4-9-sensor-lifespan) | | 2026-12-29 |
| `kb-g5-whats-new` | Link knowledge base: G5 Voodoo, what is new | [page](https://support.linkecu.com/ecu-kb/latest/g5-voodoo-knowledge-base/g5-voodoo-what-s-new) | | 2026-12-29 |
| `kb-g5-neo-specification` | Link knowledge base: G5 Voodoo Neo technical specification | [page](https://support.linkecu.com/ecu-kb/latest/g5-voodoo-knowledge-base/g5-voodoo-neo-technical-specification) | | 2026-12-29 |
| `kb-g5-pro-v2-specification` | Link knowledge base: G5 Voodoo Pro V2 technical specification | [page](https://support.linkecu.com/ecu-kb/latest/g5-voodoo-knowledge-base/g5-voodoo-pro-v2-technical-specification) | | 2026-12-29 |
| `kb-g5-pro-v1-pinouts` | Link knowledge base: G5 Voodoo Pro V1 pinouts | [page](https://support.linkecu.com/ecu-kb/latest/g5-voodoo-knowledge-base/g5-voodoo-pro-v1-pinouts) | | 2026-12-29 |
| `kb-g5-neo4-io-table` | Link knowledge base: G5 Neo 4 installer I/O table (PDF) | [page](https://support.linkecu.com/__attachments/a_7cda1c735eb1e05c07339bdf159223017cd30cc1ded8267f46f974f0ae13ea51/G5%20Neo4%20Installer%20IO%20Table.pdf?cb=9d00f3398d129ba414b5f023c8a765d2) | | 2026-12-29 |
| `kb-g5-neo6-io-table` | Link knowledge base: G5 Neo 6 installer I/O table (PDF) | [page](https://support.linkecu.com/__attachments/a_0862b08d3fdbeb5f3e18bdc0d52588fea3f83315d23a907845d68bafba0a1429/G5%20Neo6%20Installer%20IO%20Table.pdf?cb=d7eceef823e08c2a29e35b6022b86b95) | | 2026-12-29 |
| `kb-g5-pro-v1-io-table` | Link knowledge base: G5 Voodoo Pro V1 installer I/O table (PDF) | [page](https://support.linkecu.com/__attachments/a_2297c3ec083890d4e164cb397b56788e637835aabd62a1dd1f38ab680c3ef2b5/G5%20Voodoo%20Pro%20V1%20Installer%20IO%20Table.pdf?cb=e4479b589b76ce1e9201bf492041734a) | | 2026-12-29 |
| `kb-g5-pro-v2-io-table` | Link knowledge base: G5 Voodoo Pro V2 installer I/O table (PDF) | [page](https://support.linkecu.com/__attachments/a_12f64806484bb1c4f7457e2c2247400d040cb170e053cb38332d3b6b52f8ae6e/G5%20Voodoo%20Pro%20V2%20Installer%20IO%20Table.pdf?cb=e9dbab1cf0eb8304b7521d4185bb7e60) | | 2026-12-29 |
| `kb-legacy-software` | Link knowledge base: legacy software | [page](https://support.linkecu.com/pclink/latest/legacy-software) | | 2026-12-29 |
| `new-pclink-features-nov-2026` | Link news: new PCLink features, 10 November 2026 | [page](https://linkecu.com/blogs/news/new-pclink-features-nov-2026) | | 2026-12-29 |
| `linkecu-g4x` | Link product page: G4X | [page](https://linkecu.com/pages/g4x) | | 2026-12-29 |
| `product-gt86-g5` | Link product page: G5 plug-in for GT86, BRZ, FR-S | [page](https://linkecu.com/products/g5-ecu-plug-in-gt86-subaru-brz-scion-fr-s-lhd) | | 2026-12-29 |
| `product-rx8-g5` | Link product page: RX-8 plug-in | [page](https://linkecu.com/products/rx8-plug-in-ecu-mazda-rx-8-series-1) | | 2026-12-29 |
| `product-tjet-g5` | Link product page: T-Jet plug-in | [page](https://linkecu.com/products/t-jet-plug-in-ecu-fiat-alfa-romeo) | | 2026-12-29 |
| `forum-mlvhd-export` | Link forum topic 17428 on exporting logs, archived copy of 2024-09-15 | [page](https://web.archive.org/web/20240915011041/https://forums.linkecu.com/topic/17428-exporting-logs-to-megalogviewer-hd/) | | 2026-12-29 |
| `sample-pc-log-csv` | One PC log exported to CSV by PCLink, 754 columns, dated 2023-11-13, posted by a third party as `test.csv`; ECU model not stated in the file | [CarDataGrapher](https://github.com/OneGreatGuy/CarDataGrapher/tree/HEAD/code) | | 2026-12-29 |
| `sample-ecu-log-llg5` | Three ECU logs (`.llg5`) of one G5 Voodoo Pro, firmware 7.2.5, posted by a third party; the same folder holds one G4+ PC log (`linklog.llg`) | [UltraLog example logs](https://github.com/ClassicMiniDIY/UltraLog/tree/main/exampleLogs/link) | | 2026-12-29 |
| `sample-lte` | Two table exports (`.lte`) posted by a third party | [open-trim sample tables](https://github.com/dzt/open-trim/tree/HEAD/sample_data/tables) | | 2026-12-29 |

The help, manuals, data files and sample tunes are Link Engine Management's. This skill
restates facts in its own words and contains no vendor text, tune, table or log file.

## PCLink data files

Ask the user for their PCLink program folder and pass it to the scripts as `--pclink DIR`.

| File or folder | Holds | Readable |
| --- | --- | --- |
| `Help_File_ENG.chm` | The help: 1,017 pages | Yes, after unpacking |
| `DefaultParameterConfig.rtcr` | 1,148 runtime parameters: `DataId`, `Name`, display range, warning and error levels | Yes, XML |
| `LoggingOptions.xml` | Default PC logging options and the list of logged `DataId` numbers | Yes, XML |
| `Layouts/*.llf5` | Screen layouts: pages, views, the `DataId` of each gauge and table | Yes, XML |
| `Calibrations/*.lte` | Four boost solenoid dead time tables in the table export format | Yes, XML |
| `Sample Maps/*.pclx`, `*.pcl5` | 67 sample tunes | Names only: the content is encrypted |
| `CAN/*.lcs` | 53 CAN stream files | Names only: the content is encrypted |
| `ECU.cfgr`, `Languages.cfgr` | Setting definitions and texts | No: encrypted |
| `Firmware/firmware_package_1.9.2.lfp` | Firmware package | No |

A tune (`.pclx`, `.pcl5`) cannot be read outside PCLink, and this skill does not try. What a
tune holds reaches the agent through table exports (`.lte`), logs, PCLink's Compare view,
screenshots and values the tuner reads out.

## What the sample logs can show

- The CSV sample shows the layout of one export and which numbers stand for states. It is one
  car and one PCLink version. State numbers taken from it are inferred, not documented.
- The `.llg5` samples show the binary layout of an ECU log of one G5 ECU on firmware 7.2.5.
  No `.llgx` (G4X) log has been seen; third-party tools report the same layout.
- The `.lte` samples and the four vendor files show the table export layout for 2D and 3D tables.

## What was not available

- No log together with the tune that made it, and no log of a known fault.
- No CAN capture from an ECU: the stream layouts are as documented, not observed.
- No file written by this skill's scripts has been imported into PCLink.
- The Link forum blocks automated reading. One archived topic is cited; other staff answers there are not used.

## Looking further

The help installed with the user's PCLink is the description of their version: read the page
named in a citation before guessing. The release notes list what changed in each firmware;
see [firmware-versions.md](firmware-versions.md). Manuals for plug-in ECUs, accessories and
older versions are on the vendor's downloads page.

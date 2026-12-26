# BMW MS41: sources

Collected between 2026-12-23 and 2026-12-26. None of it is shipped with the skill.

Contents (read only the section you need):

- Citation markers
- How to open each kind
- What is a source and what is not
- Wiki and BMW training document
- Definition files
- Logger definitions
- Firmware images
- Car captures
- Repositories
- Web keys
- Known errors in the sources
- Not available
- Excluded

## Citation markers

A fact with a marker is [documented]. A technical statement without one is [assumed]. Inferences are written `[assumed: why / what would confirm it]`. A fact with a `log` marker is [measured], on one car only: see "Car captures".

| Marker | Means |
| --- | --- |
| `[wiki: Siemens MS41#Ignition]` | ms4x.net page title, optional heading |
| `[xdf: ip_igab__n__maf]` | item of the TunerPro definition for 1429861 (family ID41) |
| `[dio: ID60/Ignition Timing - Base]` | table of that family in Diolum's RomRaider definition: address, shape, scaling, unit and axes only |
| `[rr: ID12/Ignition Timing - Base]` | table of that family in Rustle's RomRaider definition; `SHINDE1` is MS41.3 |
| `[bin: ID12-M3]` | observed in the image with that key, see "Firmware images" |
| `[train: 27]` | PDF page of the BMW training document; `27-29` is a range |
| `[log: car-coldstart.csv]` | capture file of the one logged car |
| `[ldef: Engine Load]` | parameter name in the BimmerStein logger definition |
| `[repo: owner/repo/path]` | file in a repository below |
| `[web: key]` | key under Web keys |

One bracket holds one kind. Several items of one kind are separated by commas. `*` is a wildcard for item names, tables, image keys, captures, parameters and paths.

## How to open each kind

| Kind | Open |
| --- | --- |
| wiki | `https://www.ms4x.net/index.php?title=<Page_Title>`, spaces as underscores |
| xdf | Load the XDF in TunerPro with a 1429861 bin and search the title, or search the file for `<title>name</title>` |
| dio, rr | Load the XML in RomRaider with a bin of that family, or search it for `name="Table name"` inside the `<rom>` of that family |
| bin | Open the image with the definition of its family |
| train | The PDF named under "Wiki and BMW training document" |
| log | `https://github.com/jjshoots/e36cli`, folder `car/captures/` |
| ldef | `logger_definitions/BimmerStein MS41 Logger Definitions.xml` in `CAATZ/BimmerStein-ECU-Tool` |
| repo | `https://github.com/<owner>/<repo>`, then the path |
| web | the URL in the table |

The skill repository's `tools/check_ms41_sources.py --sources <folder>` checks that each marker resolves. It does not check that the source says what the text says. Its `--help` describes the folder.

## What is a source and what is not

- Names, addresses, shapes, scalings, units, axes and state names from openly published definition files are used.
- Diolum's definition was built from the decompiled program, as its README says. [repo: Diolum/Siemens-MS41-definitive-definitions/README.md] Its `<description>` texts explain program logic read from that code. They are not used here, neither quoted nor paraphrased. If you open the file yourself and find a function explained there, that explanation is outside this skill.
- Code comments and function names that come from a disassembly are not used, whatever repository they are in.
- How a function works comes from the wiki, the training document, item names with their units and axes, the descriptions in the XDF and in Rustle's file, the values in the images, and the car captures. What is inferred from names and values is marked [assumed].

## Wiki and BMW training document

| Source | URL | Date | Licence | Used for |
| --- | --- | --- | --- | --- |
| ms4x.net articles, MediaWiki text | https://www.ms4x.net/ | read 2026-12-23, revision dates not kept | no licence stated in the collected text | how functions work, memory layout, names |
| BMW training document ST055 "MS41.1/MS41.2", 111 PDF pages | https://archive.org/details/BMWTechnicalTrainingDocuments, file `ST055 Engine Electronics (Archive 1)/2 MS41-1 MS41-2.pdf` | read 2026-12-26; PDF made 2001-06-06, cars built 1996-1999 | BMW document, no licence stated | sensors, actuators, pins, diagnosis |

- The wiki has no licence or date per statement. Its article on MS41 is community work: names and numbers from it were compared with the definitions.
- The wiki page for the DS2 protocol holds no content, and the MS41 section of its logger definition page is empty. [wiki: BMW DS2 Serial Protocol, Logger Definition Files#Siemens MS41]
- The training document covers US cars (E36, E39 and Z3 with MS41.1, E36 M3 with MS41.2). It is not evidence for MS41.0. [train: 2] It calls the M3 engine S50B32; the wiki says S52. [train: 2] [wiki: Siemens MS41]

## Definition files

| Source | Where | Version | Licence | Used for |
| --- | --- | --- | --- | --- |
| TunerPro XDF for 1429861, 24K and 256K, English and German | `ms4x-net/ms41`, `definitions/` | v1.0, 2026-09-11, commit `c3763f8` | GPL-3.0 | Siemens names, addresses and descriptions, family ID41 |
| MS41_Diolum_Definitions.xml (RomRaider) | `Diolum/Siemens-MS41-definitive-definitions` | 2026-11-18, `0beec86` | no licence stated | addresses, shapes, scalings and axes of ID41, ID59, ID43, ID42, ID60, ID85, ID12 |
| MS41 ECU Definitions.xml (RomRaider) | `Rustle333/Siemens-MS41` | 2023-07-14, `43e25f1` | no licence stated; its README asks for credit to the forum user MRF582 | second opinion on addresses and scalings, descriptions |

- An `xdf` marker means the English 24K file.
- The XDF has 674 items that are no axis, Diolum's file 691 tables for the same family. All 674 sit on a Diolum table with the same axes. The two probably share ancestry [assumed: identical odd choices / a statement by the authors], so their agreement is not independent proof.
- Independent proof of the axis addresses is in the images: each axis of a Diolum table has its point count stored directly before it, in all five families that have an image. [bin: *] See [software.md](software.md).
- Siemens names exist for ID41 only. For the other families they are carried over by equal Diolum title.

## Logger definitions

| Source | Where | Version | Licence | Used for |
| --- | --- | --- | --- | --- |
| BimmerStein MS41 Logger Definitions.xml, RomRaider logger format | `CAATZ/BimmerStein-ECU-Tool`, `logger_definitions/` | 2026-12-05, `761cefe` | GPL-3.0 | RAM addresses per part number, scalings |
| Profiles `data/profiles/ms41*.toml` | `jjshoots/e36cli` | 2026-11-18, `adc19df` | GPL-3.0 | the same addresses in another form, and what the author checked on the car |

The profiles are taken from the BimmerStein file, so the two are one source. [repo: jjshoots/e36cli/research/profile-scrape.md] Corrections for 1429373: [log-channels.md](log-channels.md).

## Firmware images

Read to decode values. Never shipped, never quoted as whole tables. One image per family, two calibrations for ID60: nothing here shows what all factory files have in common.

| Key | Family | Variant | Part no. | Size | Origin |
| --- | --- | --- | --- | --- | --- |
| `ID41-328i` | ID41 | MS41.0 | 1429861 | 24K partial | OpenMS41 public folder |
| `ID59` | ID59 | MS41.0 | 1429373 | 256K | OpenMS41 public folder |
| `ID42-alpina` | ID42 | MS41.1 | 1430144 | 256K | file list of ms4x.net, Alpina B3 3.2 |
| `ID60-328i` | ID60 | MS41.1 | 1437806 | 256K | OpenMS41 public folder |
| `ID60-528i` | ID60 | MS41.1 | 1437806 | 256K | OpenMS41 public folder |
| `ID12-M3` | ID12 | MS41.2 | 1406464 | 256K | OpenMS41 public folder; the test image of `OpenMS41/pyms41` is the same |
| `0941-alpina` | `0941`, no definition fits | MS41.1 | 1432402 | 256K | file list of ms4x.net |

- Downloaded on 2026-12-26. No licence is stated for any of them. The OpenMS41 folder is linked from its site. [web: openms41]
- Engine labels come from the collectors' file names.
- "Stock" is a collector's word. Valid checksums prove only that a tool corrected them. In `0941-alpina` all 16 calibration sums are wrong. [bin: 0941-alpina]
- The file names of the two Alpina images hold a vehicle identification number. Use the keys above.

## Car captures

`jjshoots/e36cli` holds the only measurements used in this skill. GPL-3.0.

- One car: E36 with an M52B25 engine and a 1429373 DME (ID59) from another car, no catalytic converters, no rear lambda sensors. [repo: jjshoots/e36cli/car/README.md]
- `car-coldstart.csv`: ignition on, start and 50 s of idle from 30 deg C. `car-revtest.csv`: 29 s of throttle blips in neutral, highest logged speed 4074 rpm. In both, the bank 1 lambda sensor is dead. `car-b1fixed.csv`: 47 s of idle at 63 to 66 deg C after its repair. [log: car-coldstart.csv, car-revtest.csv, car-b1fixed.csv]
- The `.jsonl` files hold the bytes on the wire. `car/research/data/` holds memory reads of three address windows, taken at warm idle. [repo: jjshoots/e36cli/car/research/data/1429373-ram-sweeps.json, jjshoots/e36cli/car/research/data/1429373-validate-rounds.json]
- There is no driving, no load and no full throttle in them.
- The CSV files keep the names and scalings the tool had on that day. Several are wrong, see [log-channels.md](log-channels.md).
- [measured] facts on that page were recomputed from the raw bytes for this skill, twice and by different scripts.
- The relation of the trim words and that of the injection time rest on ten memory reads of one warm idle; the CSV logs of other days support both, all at idle or in neutral.

## Repositories

| Repository (https://github.com/...) | Last commit read | Licence | Used for |
| --- | --- | --- | --- |
| ms4x-net/ms41 | 2026-09-11 `c3763f8` | GPL-3.0 | XDF |
| ms4x-net/ms4x_flasher | 2026-10-27 `142a717` | GPL-3.0 | what the flasher does |
| Diolum/Siemens-MS41-definitive-definitions | 2026-11-18 `0beec86` | no licence stated | definition, list of software versions |
| Rustle333/Siemens-MS41 | 2023-07-14 `43e25f1` | no licence stated | definition |
| CAATZ/BimmerStein-ECU-Tool | 2026-12-05 `761cefe` | GPL-3.0 | logger definition, manual, EEPROM notes |
| CAATZ/bimmerstein-tuning-suite | 2026-12-20 `701ea3e` | GPL-2.0 | manual, log format, MAF curve catalog |
| CAATZ/MS41-BSL-Unbricker | 2026-11-18 `dfc77a4` | MIT | checksum rules, recovery |
| OpenMS41/pyms41 | 2020-06-26 `c51887c` | BSD-2-Clause | file order, checksums, test image |
| gbeaty/ms41-checksum | 2015-04-19 `c4e1468` | no licence stated for its own code | checksum rule |
| kimfreding/Siemens_MS41_Checksum | 2017-05-28 `77bc7fd` | no licence stated | checksum rule |
| kimfreding/Siemens-MS41-Converter | 2017-05-28 `172a15a` | no licence stated | file order of `.bin` and `.mem` |
| jjshoots/e36cli | 2026-11-18 `adc19df` | GPL-3.0 | DS2 notes, profiles, fault codes, car captures |
| VAMOTORSPORT/MS41-Updates | 2026-12-25 `c937671` | no licence stated | holds a version number only, no facts taken |

`research/` in e36cli is a compilation of forum posts and code of other projects. A `repo` marker to it means "reported there". Its list of DS2 commands comes from a disassembly and is not used.

## Web keys

| Key | URL | What it gave | Read |
| --- | --- | --- | --- |
| `openms41` | https://sites.google.com/site/openms41/ | mass air flow meter limits, part numbers that cannot be flashed over the diagnosis line, memory map, fault code list, public folder with images. No licence stated | 2026-12-26 |

The site marks some of its own mass air flow figures with question marks. Its fault code list mixes MS41, MS42 and MS43. [web: openms41]

## Known errors in the sources

| Point | Sources | How the skill treats it |
| --- | --- | --- |
| Axes 2 bytes too early | Rustle, ID59: the load and speed axes of `Fuel Injection - Base`, `Ignition Timing - Base` and its VANOS correction, the speed axis of `Fuel Injection - Open Loop Enrichment` and `Detection - Open Loop Enrichment` | use Diolum's addresses [rr: ID59/Fuel Injection - Base, ID59/Ignition Timing - Base] [dio: ID59/Fuel Injection - Base, ID59/Ignition Timing - Base] |
| Axis 1 byte too early | Rustle, ID41: `Fuel Restore - RPM`, with and without A/C | the same [rr: ID41/Fuel Restore - RPM] [dio: ID41/Fuel Restore - RPM] |
| Wrong start address | Rustle, ID41: `Knock Detection Window - Start - Cylinder 2` and `- Cylinder 3` | the same [rr: ID41/Knock Detection Window - Start - Cylinder 2, ID41/Knock Detection Window - Start - Cylinder 3] |
| Load and speed axes swapped | Rustle, ID41 and ID60: `Ignition Retard - ASC` | use Diolum's axes [rr: ID41/Ignition Retard - ASC, ID60/Ignition Retard - ASC] |
| Wrong table under a title | Rustle, ID41 and ID60: `Fuel Enrichment - Increasing TPS - Initial` is the deactivation duration in segments | use Diolum's address [rr: ID60/Fuel Enrichment - Increasing TPS - Initial] [dio: ID60/Fuel Enrichment - Increasing TPS - Deactivation Duration] |
| Another axis | Rustle, ID12: `Ignition Retard - Fast Decreasing TPS (Closed)` has 0x1488 | 0x149A [rr: ID12/Ignition Retard - Fast Decreasing TPS (Closed)] [dio: ID12/Ignition Retard - Fast Decreasing TPS (Closed)] |
| Cylinder labels of the knock tables | Rustle names other cylinders than Diolum and the XDF at the same addresses | Diolum's order [rr: ID60/Knock Detection*] [dio: ID60/Knock Detection*] |
| 7 values shown as a 7 x 5 table | Rustle, `VANOS - On/Off (Heavy Throttle) (MS41.1/MS41.0)` in ID41, ID42, ID59 and ID60 | 7 values [rr: ID60/VANOS - On/Off (Heavy Throttle) (MS41.1/MS41.0)] [dio: ID60/VANOS - On/Off (Heavy Throttle) (MS41.1/MS41.0)] |
| VANOS corrections labelled "Multiplier" | Rustle, fuel and ignition | they are ms and degrees, added [rr: ID59/Fuel Injection - Base - VANOS Correction] [dio: ID59/Fuel Injection - Base - VANOS Correction] |
| Percent with 100/255 | Rustle, many factors | factor of 1/256: Rustle's reading is 0.4 % off |
| Full load lambda | wiki: `1-(0.0039058823*X-0.5)`; XDF view: the same without the 0.5 | lambda = 256/(256 + X). The wiki reads 0.5 too lean, the XDF view is an approximation: see [fuel.md](fuel.md) [wiki: Siemens MS41#Full Load Enrichment] [xdf: ip_ti_fl__n (Lambda)] |
| Dead time step | the wiki's dead time page 0.032 ms, all three MS41 definitions 0.0426 | 0.0426, not tested on a car: see [injectors.md](injectors.md) [wiki: Fuel Injector Deadtimes] [xdf: ip_ti_add_dly__vb] |
| Injector scaling list | the wiki names only part of the items in ms | the full list is in [injectors.md](injectors.md) [wiki: Siemens MS41#Aftermarket Injector Scaling] |
| Rev limit of the M3 | training document 7600 rpm, ID12-M3 image 6720 at most | the image: see [limits.md](limits.md) [train: 34] [bin: ID12-M3] |
| Variant names | Rustle calls ID42 and ID85 MS41.0, Diolum MS41.1 | MS41.1 |
| Part number 1405854 | e36cli calls it MS41.0, Diolum ID12 index 01, MS41.2 | MS41.2 [repo: jjshoots/e36cli/data/profiles/ms41.0-1405854.toml] [repo: Diolum/Siemens-MS41-definitive-definitions/README.md] |
| RAM addresses of 1429373 | BimmerStein's tool uses the 1429861 column for it | wrong by 2 bytes for load, battery voltage and all fuel trims: see [log-channels.md](log-channels.md) |
| Ignition angle and knock retard | BimmerStein: 0xE989 and 0xE98D | on the logged car 0xE98D is the angle: see [log-channels.md](log-channels.md) |
| Load address of 1406464 | logger definition 0xFC52, wiki's Logger.S example 0xE8E4 | unsettled: see [log-channels.md](log-channels.md) |
| Address column of 1438137 | BimmerStein's tool uses the 1429861 column (MS41.0), Diolum opens the number with ID85 (MS41.1) | doubtful, test it first: see [log-channels.md](log-channels.md) |
| K-line pin of the 20-pin connector | e36cli's README says 20, the training document draws the DME on 17 [repo: jjshoots/e36cli/README.md] [train: 90] | 17 first: see [logging.md](logging.md) |
| Stop bits | BimmerStein's code says 2, its logger definition 1 | 1, see [logging.md](logging.md) |
| File order | the wiki lists the calibration at 0x10000, a normal 256K file has it at 0x14000 | both are right, one is CPU order: see [software.md](software.md) |

The full list of Rustle's errors with addresses, and how to test an axis: [software.md](software.md).

## Not available

- A log with load, full throttle, knock or road speed. A log from any part number but 1429373.
- The RomRaider forum threads that most tools refer to: the site did not answer.
- Images of ID43 and ID85. Their addresses are untested here.
- Siemens documentation of the software.
- The meanings of the bits in the switch state block (0x0B 0x04) and of the status bits in a fault record: the only tables seem to come from vendor diagnostic files or a disassembly, so they are left out.
- No downloaded program was run. What a tool does is as its files and manual describe it. Nothing was tested on a car for this skill.

## Excluded

| What | Why |
| --- | --- |
| `<description>` texts of Diolum's definition, `Diolum/MS41-Simulator-M52` | explanations taken from decompiled code |
| `temoprime-dev/torquex` | holds vendor diagnostic files |
| `EscoModz/FREE-BMW-TOOLS` | archive of programs of unknown origin |
| `KingAiCodeForge` repositories | AI-written, with errors |
| `Emina1993/repo-ms41t1ic` | one text file without content of use |
| A2L, DAMOS and SGBD files, disassembly listings | vendor files or decompiled firmware |
| Binaries, definition files | not copied into the skill. Bring your own bin and definition |

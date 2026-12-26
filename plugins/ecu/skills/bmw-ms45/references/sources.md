# BMW MS45: sources

Everything below was collected on 2026-12-23. None of it is shipped with the skill.

Contents (read only the section you need):

- Citation markers
- How to open each kind
- Wiki
- Definition files
- Log definitions
- Firmware images
- Repositories
- Web keys
- Contradictions between sources
- Not available
- Excluded

## Citation markers

A fact with a marker is [documented]. A technical statement without one is [assumed]. Inferences are written `[assumed: why / what would confirm it]`. Nothing in this skill is [measured].

| Marker | Means |
| --- | --- |
| `[wiki: Siemens MS45#Idle Speed]` | ms4x.net page title, optional heading |
| `[xdf450: name]` | item in the MS45.0 definition 456BO02S |
| `[xdf451: name]` | item in the MS45.1 definition 457LO02S |
| `[rr: 4560BN00/Table name]` | table of that software family in the RomRaider definition |
| `[adx: PVS]` | value id or title in the two TunerPro log definitions |
| `[bin: 4560BO00S0LA2B]` | observed in the image with that calibration id |
| `[pdf: MS45.X_Pinout_v1.0]` | file from the wiki, name without `.pdf` |
| `[repo: owner/repo/path]` | file in a repository below |
| `[web: key]` | key under Web keys |

`*` is a wildcard in the item, table, value id, image and path markers: `[bin: 4560BO00*]` means all images of that family. Several items of one kind are separated by commas, kinds by semicolons.

A calibration id is written without its leading `004`. The file holds `0044560BO00S0LA2B` at the start of the calibration area + 0x10: 0x10 in a 116K partial, 0x40010 in a 1024K file. [bin: 4560BO00S0LA2B]

## How to open each kind

| Kind | Open |
| --- | --- |
| wiki | `https://www.ms4x.net/wiki/<Page_Title>`, spaces as underscores |
| xdf450, xdf451 | Load the XDF in TunerPro with a bin of the same family and search for the item title. The file is XML, so a text search for `<title>name</title>` also works. Read data as big-endian, whatever the header says: see [software.md](software.md) |
| rr | Load the XML in RomRaider with a bin of that family, or search it for `name="Table name"` inside the `<rom>` with that `<xmlid>` |
| adx | Load the ADX in TunerPro, or search it for `id="PVS"` |
| bin | Open the image with the definition of its family |
| pdf | `https://www.ms4x.net/wiki/File:MS45.X_Pinout_v1.0.pdf` |
| repo | `https://github.com/<owner>/<repo>`, then the path |
| web | the URL in the table |

The repository's `tools/check_ms45_sources.py --sources <folder>` checks that each marker resolves. It does not check that the source says what the text says. Its `--help` describes the folder: `wiki/`, `wikifiles/`, `git/`.

## Wiki

| Source | URL | Version or date | Licence as stated |
| --- | --- | --- | --- |
| ms4x.net articles, 118 pages as MediaWiki text | https://www.ms4x.net/ | read 2026-12-23; revision dates not kept | none found in the collected text |
| MS45.X pinout, PDF | https://www.ms4x.net/wiki/File:MS45.X_Pinout_v1.0.pdf | v1.0, uploaded 2023-02-14 | none stated |

The main MS45 article is much shorter than the MS43 one and has errors: it often shortens item names (`ip_ti_add_dly` is complete, `ip_pv_max_fl` is not), and it gives values without naming the image. Every number and name taken from it was compared with the definitions. Pages about MS42 and MS43 are cited for MS45 only where the page itself is about the tool or the cable.

## Definition files

| Source | Where from | Version or date | Licence as stated |
| --- | --- | --- | --- |
| MS45.0 XDF 456BO02S, 116K and 1024K | https://www.ms4x.net/wiki/File:Siemens_MS450_456BO02S_1024K.xdf | v1.0, uploaded 2023-09-19; 5,456 items | none stated |
| MS45.1 XDF 457LO02S, 116K and 1024K | https://www.ms4x.net/wiki/File:Siemens_MS451_457LO02S_1024K.xdf | v1.0, 2023-09-19; 5,705 items | none stated |
| The same four XDFs, newer copies | `pazi88/Siemens_ms45_RR-definitions` `Other files/XDF definitions/`; byte-identical in `aybGhzz/BMW_ECUs` `MS45_data/` | repository 2026-10-15 | none |
| MS45 ECU Definitions (RomRaider) | `pazi88/Siemens_ms45_RR-definitions` `RR-definitions/` | repository 2026-10-15; families 4560BO00, 4570LO00, 4560BN00, 4570LN00, 4560BL00, 4560BL30, 4570LG23 | none |

- The XDF headers name the MS4X Dev Group as author and say that the file was converted from an A2L. The skill cites the published XDF only: names, addresses, scalings and descriptions.
- The markers mean the wiki's 1024K files. The copies in the repository (1024K files compared) have the same items, units, addresses and factors, but for three: `c_ti_min` and `c_ti_min_thd` are swapped in 457LO02S, and `c_vs_fac` has its full factor in both. See Contradictions.
- Each XDF fits one family. There is no public XDF for E60 software; the wiki says so too. [wiki: Definition Files#Siemens MS45.0]
- `aybGhzz/BMW_ECUs` has a folder `e60_XDFss`. Its `MS45.xdf` is no E60 definition: the image next to it is the prototype `45200D30S10000`. Not used.
- Older RomRaider definitions are on the wiki (v0.1, v0.3, 11042023) and in the pazi88 repository (v0.1 to v0.3.1, and conversions of the 457LO XDF). No facts are taken from them; the scripts only correct their known wrong addresses.

## Log definitions

| Source | Where from | Version or date | Licence as stated |
| --- | --- | --- | --- |
| BMW MS45 - 125000 baud.adx | `Rustle333/Siemens-MS45.1` | 1.0, written 2021-08-16, repository 2021-08-19 | none |
| BMW MS45 - 125000 baud - periodic.adx | the same | the same day, four hours later | none |

Both name Murray of BTS (Bavarian Tuning Solutions) as author. Byte-identical copies are in `pazi88/Siemens_ms45_RR-definitions` `Other files/ADX/` and `aybGhzz/BMW_ECUs` `MS45_data/MS45_definitions/`. The two hold the same 35 values with the same scalings and differ only in how they connect, see [logging.md](logging.md).

## Firmware images

Read to decode values and compare calibrations. Never shipped, never quoted as whole tables.

| Family | Images | Where |
| --- | --- | --- |
| 4560BO00, MS45.0 E83 and probably E85 [assumed: see [software.md](software.md#ms450-4560bo-code-letters)] | 39 | `pazi88/Siemens_ms45_RR-definitions` `Stock ROMs/` |
| 4570LO00, MS45.1 E46 and E83 | 33 | the same; 25 of them also as 116K files in `aybGhzz/BMW_ECUs` `MS45_data/`, in the wiki archive https://www.ms4x.net/wiki/File:Siemens_MS451_457LO02S_Partials.zip (2020-04-14) and as 1024K files in the `_Full.zip` next to it (2020-04-15) |
| 4570LN00, MS45.1 E60 family | 7 | `Stock ROMs/` |
| 4560BN00, MS45.0 E60 | 5 | `Stock ROMs/`; one of them (`4560BN00S0EA0F`) also in `aybGhzz/BMW_ECUs` `MS45_data/`, as 116K, 1024K and MPC file |
| 4560BL30, 4560BL00 | 3, 2 | `Stock ROMs/` |
| 4570LG23, 4570LM00, 4560BG20 | 1 each | `Stock ROMs/` |

- Counted by content of the calibration area: the same calibration in several files counts once.
- "Stock" is the folder name of the collector. The RSA signature is valid in all 92 production calibrations, but the flashing tool signs too, so a valid signature does not prove a factory file.
- The seven digits in the file names are BMW assembly numbers. The wiki lists them with engine, chassis and gearbox notes for MS45.1 457LO02S, and for three European E60 cars with MS45.0 4560BN02S. It has no list for 4560BO00. [wiki: Firmware Files#Siemens MS45.1, Firmware Files#Siemens MS45.0]
- One further image, id `45200D30S10000` (twice in `aybGhzz/BMW_ECUs`), is prototype software with another layout. It is not covered.

## Repositories

| Repository (https://github.com/...) | Last commit read | Licence as stated | Used for |
| --- | --- | --- | --- |
| pazi88/Siemens_ms45_RR-definitions | 2026-10-15 `d7efaf0` | none | RomRaider definition, images |
| Rustle333/Siemens-MS45.1 | 2021-08-19 `08fa2e0` | none | log definitions |
| terraphantm/MS45-Flasher | 2019-02-04 `cdc74a7` | GPL-3.0 (LICENSE file) | what the flasher does |
| aybGhzz/BMW_ECUs | 2025-06-22 `e53e24c` | none | duplicate images, copies of the ADX files |

`Rustle333/Siemens-MS45.1` also holds an old RomRaider definition (v0.1). Not used.

## Web keys

None yet: no web page was read for this skill. Add rows in this form, with the URL in the second column.

| Key | URL | What it gave | Read |
| --- | --- | --- | --- |

## Contradictions between sources

| Point | Sources | How the skill treats it |
| --- | --- | --- |
| `c_ti_min` and `c_ti_min_thd` in MS45.1 | the wiki's XDF puts them at +0x5E0A and +0x5E0E, the newer copy in the repository swaps them | unsettled, see [injectors.md](injectors.md) |
| Byte order | XDF header says little-endian; the axes are only monotonic as big-endian | big-endian, see [software.md](software.md) |
| `c_vs_fac` | shows 0 in the wiki's XDF, because its factor is written with too few digits | read the raw value |
| Throttle step in a log | ADX 1.867 deg per count; the XDFs have 0.4686 deg in one byte, 0.007294 deg in two, whose high byte is 1.867 | see [log-channels.md](log-channels.md) |
| AFR channels on MS45.0 | the ADX offers them for every MS45; the wiki says that MS45.0 has narrowband sensors, and the pinout has the extra wideband pins on MS45.1 only | see [log-channels.md](log-channels.md) |
| `01R2R`, `03R2R` | the wiki lists E83 automatic; the content is E46 B30 manual, final drive 2.9295 | content, see [software.md](software.md#ms451-4570lo-codes-and-the-assembly-list) |
| Leak test (DMTL) pins | the pinout marks them MS45.1 only; nine MS45.0 images have `c_conf_dmtl` 1; the partial MS45.0 pinout names other functions | ring out, see [pinouts.md](pinouts.md) |
| `c_conf_cat` = 0 | the wiki once drops only the rear sensors, once the front widebands too | see [dtc.md](dtc.md) |
| Direction of `lc_inh_*_man_deac` | descriptions and community use disagree | open, see [dtc.md](dtc.md) |

[xdf450: c_vs_fac, c_conf_dmtl, c_conf_cat, lc_inh_*_man_deac; xdf451: c_ti_min, c_ti_min_thd; adx: THROTTLEPOSITI, AFR-BANK1; wiki: Siemens MS45#Fuel Injection Maps; pdf: MS45.X_Pinout_v1.0]

## Not available

- Siemens or BMW documentation of the software. Item meanings come from the published definitions and the wiki.
- A log recorded from a car, and any measurement. No ECU, car or log was used.
- Wiki revision dates, and pictures that hold wiring or settings.
- The OBD standard (SAE J1979). Where a page uses its numbering, the statement is marked [assumed].
- No downloaded program was run. What TunerPro, RomRaider and the flashers do is as their files and pages describe it.
- An XDF for 4560BN00, 4570LN00 and the older families.

## Excluded

| What | Why |
| --- | --- |
| A2L, DAMOS, `.DR`, `.DRH`, `.S19` files, some of them in the repositories above | vendor files of unknown origin |
| `KingAiCodeForge` repositories | AI-written, with errors |
| Disassembly and facts taken from it | decompiled firmware |
| Prototype images and definitions | another memory layout |
| `CharlesDerek` and `ghostsrreal/bmw-ms45-dme-unlock` | look like re-uploads of MS45-Flasher; not downloaded |
| Binaries, definition files | not copied into the skill. Bring your own bin and definition |

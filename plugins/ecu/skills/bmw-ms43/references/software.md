# BMW MS43: files, software and definitions

Contents (read only the section you need):

- File types
- Programs
- Pick the definition
- Loads read half or double
- Definition traps
- Software versions 430037 to 430069
- Flaws to look for

## File types

| File | What it is | Notes |
| --- | --- | --- |
| `.bin` | flash image, full or partial | no metadata beyond the ID strings ([hardware.md](hardware.md)) |
| `.xdf` | TunerPro definition: item names, addresses, conversions, axes | one software version each |
| patchlist `.xdf` | XDF with `XDFPATCH` entries (program byte changes) and extra items | 430069 and 0110C6 |
| `.adx` | TunerPro log definition, XML (`ADXFORMAT`): commands, packet offsets, conversions | match software and logging patch |
| `.adl`, `.xdl` | TunerPro log recordings | keeps raw packets, so conversions can be changed later |
| RomRaider `.xml` | RomRaider ECU definitions, one file for several versions | see coverage below |

[xdf43: *; patch43: *; patch42: *; adx43: *; wiki: TunerPro Data Logging#Record A Logfile; repo: handmade0octopus/ms43x-ve-auto-tuner/README.md]

The wiki calls TunerPro's recording format ADL; a third-party tool reads "TunerPro XDL
v3". Look at the extension you were given. Ask for a CSV export if unsure.
[wiki: TunerPro Data Logging#Record A Logfile; repo: handmade0octopus/ms43x-ve-auto-tuner/README.md]

## Programs

| Program | Reads | Writes | Use |
| --- | --- | --- | --- |
| TunerPro 5 / TunerPro RT | XDF, ADX, bin | bin, log files | editing, logging, history tables |
| TunerPro 6 (6.0.556.0, 17 Dec 2026) | as above, beta A2L and DAMOS import | as above | installs beside V5 |
| RomRaider 1.2.0 (9 Dec 2026) | own XML, XDF conversion, bin | bin, logs | logs MS41/MS42/MS43 over DS2 |
| MS43 Tuner | XDF, 512 KiB bin | bin (keeps `.bak` and an edit log), CSV logs | logging, editing, compare; no flash writing on desktop |
| MS43X VE auto-tuner | XDF, bin, CSV or XDL logs | VE-only changed bin, change report | MS43X001 speed density only |
| MS4x Flasher | bin, DME | DME, bin with corrected checksums | flashing ([flashing.md](flashing.md)) |
| WinKFP | BMW factory data sets by ZUSB | DME | factory software; no XDF editing |

[web: tunerpro-dl, romraider-rel; wiki: TunerPro Data Logging; repo: raph559/MS43_TUNER/README.md, handmade0octopus/ms43x-ve-auto-tuner/README.md; wiki: MS4x Flasher; wiki: Firmware Finder]

- A definition saved with a new TunerPro 6 feature does not open in V5. Keep the
  original XDF and save V6 work under another name. [web: tunerpro-dl]
- The MS4x definitions are generated automatically and their header says they can
  contain errors. Check a surprising value against the stock image. [repo: ms4x-net/ms43/definitions/*_v1.16.xdf]

## Pick the definition

| File in hand | Definition |
| --- | --- |
| MS43 ID `43006901`, stock or 2.9.2 patched | 430069 XDF v1.16, plus patchlist 2.9.2 for patched functions |
| MS43 430037, 0055, 0056, 0064, 0066 | the XDF of exactly that version; no patchlist |
| extended load 430069 | the ExtendedLoad XDF, its own patchlist and ADX |
| `43X00101` | MS43X001 XDF and ADX from the same release; no patchlist |
| MS42 `0110C601` | 0110C6 XDF v1.3, patchlist v1.7.1 |
| 64 KiB (MS42 32 KiB) file | the partial ("64K"/"32K") XDF |
| 512 KiB file | the full ("512K") XDF |

[repo: ms4x-net/ms43/definitions/README.md; wiki: Definition Files; wiki: Siemens MS43 Extended Load Limit; wiki: MS43X Custom Firmware#Downloads; patch43: *; patch42: *]

Check the pick: open a fuel map such as `ip_tib__n__maf`. Smooth values and rising axes
mean the version fits; jumps and ragged axes mean it does not.
[wiki: First steps and requirements]

## Loads read half or double

First suspect the pair of file and definition, not the tune. Change no axis until the pair is right.

1. Read the ID text at 0x70008 (partial: 0x08). `43X00101` is MS43X001: open it with the MS43X001
   XDF and stop here. [bin: MS43_MS43X001_*]
2. `43006901` is normal **or** extended load 430069: the text does not separate them.
   [bin: MS43_MS430069_*] [assumed for extended load: no such image was in the sources]
3. Then compare the last point of the spark axis `ldpm_maf_iga_2` and the last cell of
   `id_maf_tab__v_maf`. B30 values, not modified:

| File | 430069 XDF | ExtendedLoad XDF | MS43X001 XDF |
| --- | --- | --- | --- |
| normal 430069 | **700 / 1024** | 1400 / 1024 | 1400 / 4096 |
| extended load | 350 / 512 | **700 / 512**, true flow 1024 | 700 / 2048 |
| MS43X001 | 350 / 256 | 700 / 256 | **700 / 1024** |

Axis end in mg/stk / MAF end in kg/h, bold = the right definition. [xdf43: ldpm_maf_iga_2, id_maf_tab__v_maf; xdf43ext: ldpm_maf_iga_2, id_maf_tab__v_maf; xdf43x: ldpm_maf_iga_2, id_maf_tab__v_maf; bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS43X001_E46_M54B30_EU4_LHD]
[assumed: wrong pairs calculated from the factors, extended load row for a file that keeps the B30 curve / open one]

- Other engines, right pair: B25 600 / 778, B22 550 / 778. The published MS43X001 B22 image reads
  3112 because the image is wrong. [bin: MS43_MS430069_E46_M54B2*, MS43_MS43X001_E46_M54B22_EU4_LHD]
- A tuned axis or a MAF hack moves these numbers. A load factor of 2 **with** a MAF factor of 4
  points to MS43X001, with a MAF factor of 2 to extended load.
- Full file with ID `43006901`: byte 0x3B4E3 is FE in normal 430069 and 3E (4096 hack: 2E) in
  extended load. [bin: MS43_MS430069_E46_M54B30_EU4_LHD; patch43: MAF Sensor Hack 4096kg/h]
  [assumed: 3E is the base byte in the load-extend patchlist / read it in such an image]
- The byte shows the program only. A normal calibration on the extended load program looks right in
  the normal XDF and runs at double load in the car. [wiki: Siemens MS43 Extended Load Limit]

## Definition traps

### Wrong software version

Item names mostly repeat across versions while addresses differ, so a wrong XDF opens
without complaint and edits the wrong bytes. A 430055 file read with the 430056 XDF
looks only slightly off. Example, `ip_tib__n__maf` in a full file: 0x7D178 (0037),
0x7D764 (0055, 0056), 0x7DBD4 (0064), 0x7DCE4 (0066, 0069).
[wiki: First steps and requirements; xdf37: ip_tib__n__maf; xdf55: ip_tib__n__maf; xdf56: ip_tib__n__maf; xdf64: ip_tib__n__maf; xdf66: ip_tib__n__maf; xdf43: ip_tib__n__maf]

Matching addresses on a few items proves nothing about the rest. [assumed]

### Full or partial definition

The 512K XDF has a base offset of 0x70000 (MS42: 0x48000); the 64K/32K XDF has 0. A
full-file XDF on a partial points past the end; a partial XDF on a full file reads the
boot section. Patchlists have offset 0 and full-file addresses: they work on full files
only. [repo: ms4x-net/ms43/definitions/*_v1.16.xdf; patch43: *]

### Byte order

CPU data is little-endian. The stock MS43 XDF says "MSB first" in its defaults and sets
the LSB-first flag (`mmedtypeflags` 0x02; 0x01 = signed) on each item. The MS42,
MS43X001 and patchlist XDFs set LSB first as the default. A reader script must honour
both. An item you add by hand to the stock XDF gets the MSB default: check the flag on
16-bit items. [xdf43: *; xdf43x: *; xdf42: *; patch43: *]

### Shared axes

Axes are separate items that maps link to. In the 430069 XDF 212 axis items serve more
than one table. `ldpm_*` marks a shared axis and `ldp_*` a private one, with exceptions:
six `ldp_*` axes serve two tables ([naming.md](naming.md)). Re-scaling a shared
axis moves every map on it without changing their cells. Example: `ldpm_maf_8` and
`ldpm_n_11` carry the four part load fuel maps `ip_ti_tco_1_pl_ivvt_1__n__maf`,
`ip_ti_tco_1_pl_ivvt_2__n__maf`, `ip_ti_tco_2_pl_ivvt_1__n__maf`,
`ip_ti_tco_2_pl_ivvt_2__n__maf` and `ip_tib__n__maf`, among others.
[xdf43: ldpm_maf_8, ldpm_n_11, ip_ti_tco_*_pl_ivvt_*, ip_tib__n__maf]

Before editing an axis, list every table that links to it, then decide whether each one
needs its cells interpolated onto the new breakpoints.

### Hidden visibility levels

Items are tagged with level 1 (described) or a higher level (10 in these files). In
430069, 1,027 items are level 1 and 2,686 are level 10. With TunerPro set to level 1
most of the DME is invisible. Set it to show all levels before concluding that an item
does not exist. [wiki: Definition Files; xdf43: *]

### Same item seen twice

Some entries are two views of the same bytes, such as `id_maf_tab__v_maf` (256x1) and
`id_maf_tab__v_maf_1__v_maf_2` (16x16). Editing one changes the other. The patchlist adds
`ip_ti_fl__n__maf` views in factor, AFR and lambda units on one map.
[xdf43: id_maf_tab__v_maf, id_maf_tab__v_maf_1__v_maf_2; patch43: ip_ti_fl__n__maf*]

### Overlapping items that mislead

All items of the three main definitions were compared by address range. Most overlaps are
two views of one table, two entries with one name, or flags in separate bits of one word.
These are not harmless:

| Definition | Item | What it really edits |
| --- | --- | --- |
| 430069, extended load | `id_saf_tab__v_saf` (0x70EC6), "secondary air" | the main MAF curve `id_maf_tab__v_maf`. The secondary air curve is `id_saf_tab__v_saf_1__v_saf_2` (0x710C6) |
| MS43X001 | `id_map_tab__v_saf` (0x710C6) | the MAP sensor curve, same bytes as `id_map_tab__v_map_1__v_map_2`, despite "saf" in the name |
| MS43X001 | `ldpm_map_1` (0x75252) | the flex sensor axis `ldp_ff__v_ff` (0x75251). No table uses `ldpm_map_1` any more. The VE map axis is `ldpm_ve_map` |
| MS43X001 | `ldp_toil__toil_pl_mres` (0x746FC) | the axis `ldp_fac_pvs_mdres_pl__mres_pvs`. It reads -48 to 33 °C, stock 10 to 90 °C. The oil axis itself is at 0x749D2, see [ms43x.md](ms43x.md#errors-in-the-published-images) |
| MS42 | `id_maf_tab (MAF Hack 2048kg/h)` and its 16x16 view | the stock MAF curve, at twice the factor. Right only after the MAF hack |

[xdf43: id_saf_tab__v_saf, id_saf_tab__v_saf_1__v_saf_2; xdf43ext: id_saf_tab__v_saf; xdf43x: id_map_tab__v_saf, ldpm_map_1, ldp_ff__v_ff, ldp_toil__toil_pl_mres, ldp_fac_pvs_mdres_pl__mres_pvs; xdf42: id_maf_tab*; bin: MS43_MS43X001_E46_M54B30_EU4_LHD]

An axis with values that do not rise, or with an impossible unit range, is a sign of such
an entry. Compare its address with the other items before you edit it.

### Same name, other conversion

| Definition | Against stock 430069 |
| --- | --- |
| ExtendedLoad XDF | 152 load and airflow items have double the factor |
| MS43X001 XDF | 163 common items convert differently ([flashing.md](flashing.md)) |
| patchlist MAF hack | its own `id_maf_tab` items at 2 or 4 times the factor |

[xdf43: *; xdf43ext: *; xdf43x: *; patch43: id_maf_tab*]

- The extended load binary already contains the 2048 kg/h MAF change, but its stock
  `id_maf_tab__v_maf` entry keeps the 1024 kg/h factor. Edit the MAF curve through the
  `id_maf_tab__v_maf (2048kg/h)` item of the load-extend patchlist.
  [wiki: Siemens MS43 Extended Load Limit; xdf43ext: id_maf_tab__v_maf; patch43: id_maf_tab__v_maf (2048kg/h)]
  [assumed: from the factors; an extended load image would confirm]
- After a MAF sensor hack patch on standard 430069, the stock MAF entries are wrong in
  the same way. [wiki: TunerPro MS43 Community Patchlist#MAF Sensor Hack]

### Versions of the definition itself

The ExtendedLoad XDF in the repository is named v1.16 but states version 1.15 inside.
Record the XDF file and version with every tune. [repo: ms4x-net/ms43/definitions/*ExtendedLoad*_v1.16.xdf]

### RomRaider coverage

| RomRaider definition | Tables defined for it |
| --- | --- |
| 430069 partial | 295 |
| 430069 extended load partial | 305 |
| 430056 partial | 260 |
| 430056 full | 172 |
| 430069 full | 2 (patch switches only) |

The XDF has 3,744 item names for 430069. The RomRaider author maintains 430069 partials
only. Use TunerPro XDFs or the XDF conversion for anything missing, and spot-check
converted addresses and factors against the XDF. [repo: Rustle333/Siemens-MS43/MS43*ECU*Definitions.xml, Rustle333/Siemens-MS43/README.md; xdf43: *]

## Software versions 430037 to 430069

Comparison of the six definition sets. It shows what the definitions list, not what the
program does: an item can be missing because nobody defined it.
[xdf37: *; xdf55: *; xdf56: *; xdf64: *; xdf66: *; xdf43: *]

| Version | Item names |
| --- | --- |
| 430037 | 3,405 |
| 430055 | 3,598 |
| 430056 | 3,608 |
| 430064 | 3,656 |
| 430066 | 3,734 |
| 430069 | 3,744 |

| Step | Added | Removed | Common items that moved |
| --- | --- | --- | --- |
| 0037 to 0055 | 208 | 15 | 2,937 of 3,390 |
| 0055 to 0056 | 11 | 1 | 1,615 of 3,597 |
| 0056 to 0064 | 54 | 6 | 2,820 of 3,602 |
| 0064 to 0066 | 85 | 7 | 3,372 of 3,649 |
| 0066 to 0069 | 12 | 2 | 3,297 of 3,732 |

Between 0037 and 0069 only 331 of 3,387 common items sit at the same address.

What arrives at each step:

| Version | New items (examples) |
| --- | --- |
| 0055 | per-gear pedal and throttle smoothing (`ip_pvs_cor_rpl_lgrd_1__npvscor`, `ip_tps_req_ltc_min_1__n__maf_mmv`) replacing single maps; pencil coil items (`ip_td_pc__vb`); ambient sensor detection (`c_v_var_amp`); automated manual and SSG items (`ip_pvs_fac_shift_ssg__vs_fil__pv`); power steering idle and ignition (`ip_n_sp_add_pste__ang_pste__toil`); `lc_dhp_ltc` |
| 0056 | crank and cam synchronisation (`c_t_sync_lock`, `lc_sync_lock_cam_activ`) |
| 0064 | torque reserve (`ip_mres_pl__n__pvs_av`, `c_vs_pl_mres`); lambda heater power items (`c_fac_pow_lsh`) |
| 0066 | ambient and intake temperature plausibility, radiator outlet diagnosis (`c_tco_ex_dif_plaus_min`), fuel level over CAN, `ip_load_clc__amp_mes` |
| 0069 | reworked intake air temperature plausibility (`c_tco_es_plaus`, `id_t_is_min_tia_plaus_diag__tam`) |

[xdf37: ip_td__vb; xdf55: ip_td_pc__vb, c_v_var_amp, lc_dhp_ltc; xdf56: c_t_sync_lock, lc_sync_lock_cam_activ; xdf64: ip_mres_pl__n__pvs_av, c_vs_pl_mres, c_fac_pow_lsh; xdf66: c_tco_ex_dif_plaus_min, ip_load_clc__amp_mes; xdf43: c_tco_es_plaus, id_t_is_min_tia_plaus_diag__tam]

- 430037 has no pencil coil or Infineon ambient sensor items. Check the DME hardware
  before moving it onto newer hardware. [xdf37: ip_td__vb] [assumed: no items means no support]
- Disable-checksum and switch addresses differ per version: `lc_swi_cal_mon_cks` is at
  0x70CE3, 0x70D7C, 0x70D7E, 0x70DA0, 0x70E0A, 0x70E07 (0037 to 0069).
  [xdf37: lc_swi_cal_mon_cks; xdf43: lc_swi_cal_mon_cks; wiki: Siemens MS43#Disabling Calibration Checksums]

## Flaws to look for

- XDF version does not match the ID in the bin: compare 0x70008 first.
- The MAF curve changed through `id_saf_tab__v_saf`, for example by a secondary air delete.
  [xdf43: id_saf_tab__v_saf]
- A shared axis re-scaled and only the intended map re-interpolated.
  [xdf43: ldpm_maf_8, ldpm_n_11]
- Bytes changed outside every defined item: a patch, another definition, or a wrong one.
  Diff against the stock image and account for every range. [assumed]
- 16-bit values that look byte swapped (for example 256 times too large): byte order flag.
  [xdf43: *]
- Load items at half or double the stock physical value: extended load, MS43X001 and stock
  definitions or files mixed. [xdf43ext: *; xdf43x: *]
- A MAF curve that reads half or a quarter of stock after a MAF hack or MS43X001 move.
  [patch43: id_maf_tab*; xdf43x: id_maf_tab__v_maf]

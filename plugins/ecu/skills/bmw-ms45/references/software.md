# BMW MS45: software, calibrations and definitions

Contents (read only the section you need):

- Identify a file
- Anatomy of the id text
- Families and what fits them
- Program version against calibration version
- MS45.0 4560BO: code letters
- MS45.1 4570LO: codes and the assembly list
- E60 and older images
- XDF: what it gives and its traps
- RomRaider: what it gives and its traps
- XDF and RomRaider scale the same bytes differently
- Update to 456BO02S or 457LO02S
- Use an image as a stock reference
- Flaws to look for

## Identify a file

Both MS45.0 and MS45.1. Size first, then the id text.

| Size (bytes) | What it is | Calibration id at |
| --- | --- | --- |
| 1,048,576 | full external flash ("1024K") | 0x40010 |
| 118,784 | calibration only ("tune", "partial", "116K") = 0x40000-0x5CFFF of the full file | 0x10 |
| 458,752 | MPC file: flash inside the CPU | none, holds a 10-digit number at 0x100 |

[bin: 4560BO00S0LA2B, 4570LO00S01J2R]; [repo: terraphantm/MS45-Flasher/README.md]

1. Read 17 characters at the calibration id: `0044560BO00S0LA2B`.
2. Digits 4 to 7 give the hardware: `4560` = MS45.0, `4570` = MS45.1.
3. The next four give the program family: `BO00`. This decides which definition fits.
4. In a full file read the program id at 0x6031C too, for example `0044570LO02S`. It must be of the same family as the calibration.
5. The bytes decide, not the file name. Collector names are wrong in places, see E60 and older images.

A file of 131,072 bytes can hold the same calibration plus filler: MS45 Flasher accepts tune files from 0x1D000 to 0x20000 bytes [repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs].

`python scripts/ms45_bin.py info FILE` in this skill reads the ids and checks the sums.

## Anatomy of the id text

Both. Example `0044560BO00S0LA2B` [bin: 4560BO00S0LA2B]:

| Part | Example | Meaning | How sure |
| --- | --- | --- | --- |
| hardware | `0044560` | MS45.0; `0044570` = MS45.1. The DME reports the same number as its hardware reference | [repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs] |
| family | `BO` | software family. First letter B on every MS45.0 image, L on every MS45.1 image. The second letter names the family | [assumed: holds in all 92 production images / Siemens documentation] |
| level | `00` | version inside the family. Programs count up (`BO02S`), calibrations stay at `00` | [assumed: pattern of the images / Siemens documentation] |
| `S` | `S` | the same in every production image | meaning unknown |
| code | `0LA2B` | car variant: engine, chassis, market, revision | see the code sections; [assumed] where no list confirms it |

The first 16 characters of the calibration area say the same in short form: family and code, then a name such as `456O0B00` or `457O0L00` [bin: 4560BO00S0LA2B, 4570LO00S01J2R]. The wiki uses that short name. It lists 456L0B, 456L3B, 456M0B, 456N0B, 456O0B for MS45.0 and 457L0L, 457L3L, 457M0L, 457N0L, 457O0L, 457G2L for MS45.1, and prints 456O0B and 457O0L in bold [wiki: First steps and requirements].

| Short name | Id family | Image here |
| --- | --- | --- |
| 456O0B | `4560BO00` | yes, 39 |
| 456N0B | `4560BN00` | yes, 5 |
| 456L3B, 456L0B | `4560BL30`, `4560BL00` | yes, 3 and 2 |
| 456M0B | `4560BM00` | no |
| 457O0L | `4570LO00` | yes, 33 |
| 457N0L | `4570LN00` | yes, 7 |
| 457M0L | `4570LM00` | yes, 1 |
| 457L0L, 457L3L | `4570LL00`, `4570LL30` | no |
| 457G2L | `4570LG2x` | yes, `4570LG23` |

Rows without an image are read from the pattern only [assumed: same letter order as the others / an image of that family].

## Families and what fits them

| Family | Hardware | Cars in the images | XDF | RomRaider tables |
| --- | --- | --- | --- | --- |
| `4560BO00` | MS45.0 | E83 and Z4 | 456BO02S, 5,456 items | 192 |
| `4570LO00` | MS45.1 | US E46 and E83 | 457LO02S, 5,705 items | 225 |
| `4560BN00` | MS45.0 | E60 | none | 160 |
| `4570LN00` | MS45.1 | E60 | none | 199 |
| `4560BL00`, `4560BL30` | MS45.0 | mixed, E83 | none | 2 each |
| `4570LG23` | MS45.1 | M56, E46 by its file name | none | 8 |
| `4560BG20`, `4570LM00` | MS45.0, MS45.1 | Z4, E46 | none | none |

"Cars in the images" is [assumed: file names, assembly list and values / the car's assembly number], except `4570LO00`, which the wiki lists. Counts are from [xdf450: *]; [xdf451: *]; [rr: 4560BO00/*, 4570LO00/*, 4560BN00/*, 4570LN00/*, 4560BL00/*, 4560BL30/*, 4570LG23/*]. Most items in an XDF are diagnosis thresholds; the RomRaider file is a hand-picked tuning subset.

- One XDF fits one family. With the right one 90 to 94 % of all axes rise or fall steadily. With any other family it is about 30 % [assumed: own fit test over all images / repeat it with `scripts/ms45_defs.py`]. That is the quickest test for a wrong pair: look at five axes.
- MS45.0 and MS45.1 share 5,159 item names, but only 429 have the same address. 297 names exist only in MS45.0, 546 only in MS45.1 [xdf450: *]; [xdf451: *]. Copy values by name through both definitions, never bytes by address.
- Four of the shared names differ in form. `c_o2_cat_mv_dif_max`, `c_cat_max_diag` and `id_t_min_lscl` have another factor, `id_crlc_vls_down_t_dly` has 6 cells in MS45.0 and 4 in MS45.1 [xdf450: c_o2_cat_mv_dif_max, c_cat_max_diag, id_t_min_lscl, id_crlc_vls_down_t_dly]; [xdf451: c_o2_cat_mv_dif_max, c_cat_max_diag, id_t_min_lscl, id_crlc_vls_down_t_dly].
- For E60 software see [e60.md](e60.md).

## Program version against calibration version

Both. The calibration keeps `00` while the program counts up. These pairs are normal, seen in full reads:

| Calibration | Program |
| --- | --- |
| `4560BO00` | 456BO02S, by the definition's name |
| `4570LO00` | `4570LO02S` |
| `4560BN00` | `4560BN00S` |
| `4570LN00` | `4570LN00S` |
| `4560BL00` | `4560BL00S`, `4560BL01S` |
| `4560BL30` | `4560BL30S` |
| `4570LM00` | `4570LM01S` |
| `4570LG23` | `4570LG23S` |
| `4560BG20` | `4560BG23S` |

[bin: 4570LO*, 4560BN*, 4570LN*, 4560BL*, 4570LM*, 4570LG*, 4560BG*]; [wiki: Definition Files#Siemens MS45.0]. All 39 `4560BO00` files are partials, so no MS45.0 BO program was seen. The wiki names the E60 program 4560BN02S [wiki: Firmware Files#4560BN02S]; every full E60 read here says `BN00S`.

## MS45.0 4560BO: code letters

No source lists these codes. The file names carry a 7-digit number before the id, for example 7561488 for `0LA2B`. It looks like a BMW assembly number and is the quickest way to check a row. The table groups the 39 images by content. Chassis and engine are [assumed: from the values shown / the BMW assembly number in the parts catalogue].

| Code | Read as (Z4 = E85) | Injector constant | Final drive | V-max | Sport switch |
| --- | --- | --- | --- | --- | --- |
| `0A..O` (5) | Z4 M54B22 | 0.38584 | 3.3787 | 238 | 1 |
| `0B..O` (6) | Z4 M54B25 | 0.38584 | 3.2303 (`0BK2O` 3.4568) | 238 | 1 |
| `0C..R` (7) | Z4 M54B30 | 0.32294 | 3.1521 | 254 | 1 |
| `0K..B` (7) | E83 M54B25 | 0.38584 | 3.9099 | 206 | 0 |
| `0L..B` (7) | E83 M54B30 | 0.32294 | 3.6404 | 206 | 0 |
| `0N..B` (7) | E83 M54B30, high speed version | 0.32294 | 3.6404 | 255 | 0 |

Items: `c_fac_mff_ti_stnd_1` (ms per mg/stk), `c_gr_rax_sp`, `c_vs_max` (km/h), `lc_var_sof_swi` [xdf450: c_fac_mff_ti_stnd_1, c_gr_rax_sp, c_vs_max, lc_var_sof_swi]; [bin: 4560BO*].

- Why Z4: the sport button input exists only on the Z4 with MS45.0 [wiki: Siemens MS45 Pinout], and the 456BO02S file is for E83 and E85 [wiki: Definition Files#Siemens MS45.0]. The collector's folder calls all 39 "e83 tunes" [repo: pazi88/Siemens_ms45_RR-definitions/Stock ROMs/ms45.0 456BO00S e83 tunes/*]. That is probably wrong for the 18 images of groups A, B and C.
- **The injector constant does not separate B22 from B25.** Groups A and B both hold 0.38584. Tell them apart by the final drive, the load axis and the volumetric efficiency tables. In group A the load axis of the ignition maps is the one of the E60 520i image, and the slope and offset tables are closer to that image than those of group B [bin: 4560BO00S0AA2O, 4560BN00S0QA0G].
- L against N: 3 items differ, speed limit and cruise limit among them [bin: 4560BO00S0LA2B, 4560BO00S0NA2B]. The same letters mean "without" and "with S840A high speed" in the MS45.1 list [wiki: Firmware Files#457LO02S].

The second letter is the market and equipment. The last digit is the revision.

| 2nd letter | Differs from `A` in | Read as |
| --- | --- | --- |
| `A` | base | Europe, left-hand drive |
| `B` | 4 exhaust temperature tables | exhaust variant |
| `E` | 4 exhaust temperature tables, 2 catalyst load limits and 23 error classes, 29 items | exhaust variant, likely right-hand drive |
| `F` | `c_conf_mil` 1 instead of 6, `c_obd_req` 5 instead of 6, 124 items | market with reduced OBD |
| `G` | `F` with the temperature tables and load limits of `E` | the same, exhaust variant |
| `K`, `H` | `c_conf_cat` 2, `c_conf_dmtl` 1, `c_obd_req` 1, 286 items | USA |
| `N` | A, B and C groups only; close to `E` | exhaust variant |
| `O` | `0CO0R` against `0CH2R`: 8 items, DISA duty 0 instead of 100 % | DISA switched off |

Counts are for the L group, cells only; K also differs by axis in 4 tables (`0LA2B` against `0LB0B`, `0LE2B`, `0LF2B`, `0LK2B`) [bin: 4560BO00S0L*, 4560BO00S0CO0R, 4560BO00S0CH2R]. Market names are [assumed: from the switches / the parts catalogue]. The wiki says left- and right-hand drive files differ in the exhaust temperature model [wiki: Firmware Files].

Revision `K2` to `K4` changes 3 items in the K and L groups, 4 in the N group, all for the leak test [bin: 4560BO00S0LK2B, 4560BO00S0LK4B, 4560BO00S0NK2B, 4560BO00S0NK4B].

## MS45.1 4570LO: codes and the assembly list

The wiki lists 25 BMW assembly numbers (ZSB) with chassis, engine and dates, all USA, left-hand drive [wiki: Firmware Files#457LO02S]. The images carry the same numbers in their file names. Dates are the wiki's own; its text was not dated.

| ZSB | Code | Car | Dates |
| --- | --- | --- | --- |
| 7561514 | `0HJ2R` | E46 B30 manual | 03/2003-07/2004 |
| 7561516 | `01J2R` | E46 B30 manual | 07/2004-09/2005 |
| 7562328 | `01Q3R` | E46 B30 manual | from 09/2005 |
| 7561518, 7562330 | `02J2R`, `02Q3R` | E46 B30 automatic | 07/2004-09/2005, from 09/2005 |
| 7561520 | `0SJ2R` | E46 B30 performance package | 03/2003-07/2004 |
| 7561522, 7562334 | `03J2R`, `03Q3R` | the same | 07/2004-09/2005, from 09/2005 |
| 7561524, 7562336 | `04J2R`, `04Q3R` | performance package, automatic | 03/2003-07/2004, from 09/2005 |
| 7561526 | `0GJ2R` | E46 B25 manual | 03/2003-07/2004 |
| 7561528, 7562340 | `05J2R`, `05Q3R` | E46 B25 manual | 07/2004-09/2005, from 09/2005 |
| 7561532, 7562342 | `06J2R`, `06Q3R` | E46 B25 automatic | 07/2004-09/2005, from 09/2005 |
| 7577218, 7562344 | `0OI3N`, `0OP3N` | E46 M56 coupe, sedan | to 09/2005, from 09/2005 |
| 7577220, 7562346 | `0PI3N`, `0PP3N` | E46 M56 touring | to 09/2005, from 09/2005 |
| 7561538, 7582052 | `0LJ2B`, `0LQ4B` | E83 B30 automatic | 08/2004-09/2005, from 09/2005 |
| 7561540, 7582054 | `0NJ2B`, `0NQ4B` | the same, high speed version S840A | the same |
| 7582048, 7582050 | `01R2R`, `03R2R` | **wiki: E83. Content: E46 B30**, see below | 09/2005-09/2007 |

"Manual" is the wiki row without the S205A automatic note.

How far apart the variants are, counted over all 5,705 items [bin: 4570LO*]. "By axis only" = the cells are equal but an axis differs, so the table still acts differently. Always compare axes too. `ms45_bin.py diff` reports one or two items fewer, because it lists the stored monitoring sum apart:

| Pair | Items that differ | What |
| --- | --- | --- |
| `0HJ2R`-`01J2R`, `0SJ2R`-`03J2R`, `0GJ2R`-`05J2R` | 0 | only id and sums |
| `01J2R`-`03J2R` | 12 | performance package: limiters 6520 to 6800 rpm, `c_vs_max` 206 to 250, `c_add_n_max_fcut` 140 to 100 |
| `01J2R`-`02J2R` | 99, and 6 by axis only | automatic: lambda and catalyst diagnosis |
| `01J2R`-`01Q3R` | 38 | 09/2005 update: thermostat and coolant sensor diagnosis, `lc_ena_ect_mec_diag_new` 0 to 1 |
| `01J2R`-`01O0R` | 8 | DISA duty 100 to 0 % |
| `01Q3R`-`01R2R` | 12, and 3 by axis only | knock and ignition items |
| `01J2R`-`05J2R` | 682, and 35 by axis only | B30 against B25 |
| `01J2R`-`0LJ2B` | 477, and 39 by axis only | E46 against E83, same engine |
| `01J2R`-`0OI3N` | 1061, and 36 by axis only | M54B30 against M56 |

- **`01R2R` and `03R2R` are E46 manual calibrations by content.** The wiki lists them as E83 automatic. They differ from `01Q3R` and `03Q3R` in 12 items each (15 with axes), hold the E46 final drive 2.9295, and differ from the E83 `0LQ4B` in 487 and 497 items. E83 files hold 3.6404. The chassis and gearbox in the wiki list are wrong, or the number belongs to another file [bin: 4570LO00S01R2R, 4570LO00S03R2R, 4570LO00S0LQ4B]; [wiki: Firmware Files#457LO02S].
- Eight images are not in the wiki list: `01O0R`, `03O0R`, `01R1R`, `03R1R`, `0LQ3B`, `0NQ3B`, `0OI2N`, `0PI2N`. They are in the folder "ms45.1 mystery partials" [repo: pazi88/Siemens_ms45_RR-definitions/Stock ROMs/ms45.1 mystery partials/*]. `0LQ3B` differs from `0LQ4B` in 1 item, `0OI2N` from `0OI3N` in 1.
- Engine in this family: `c_fac_mff_ti_stnd_1` 0.32294 = M54B30, 0.38584 = M54B25, 0.33605 = M56B25 [bin: 4570LO*]; [wiki: Firmware Files#457LO02S]. Final drive: 2.9295 E46 B30, 3.1482 E46 B25, 3.6404 E83, 1.9999 M56 [xdf451: c_gr_rax_sp].
- M56 only: `c_conf_swi_efp_out` = 1. `lc_var_eac` = 1 only in `0OP3N` and `0PP3N` [bin: 4570LO*].

## E60 and older images

| Id | Program | Read as | Basis |
| --- | --- | --- | --- |
| `4560BN00S0EA0F`, `0EE0F` | BN00S | E60 M54B25 | file names, B25 values |
| `4560BN00S0FA0N`, `0FE0N` | BN00S | E60 M54B30 | the same, B30 values |
| `4560BN00S0QA0G` | BN00S | E60 M54B22 | file "520ir.bin" |
| `4570LN00S0EJ1F`, `0TJ1F`, `0UJ1F` | LN00S | E60 family M54B25 | injector constant |
| `4570LN00S00J1N`, `0FJ1N`, `0FO0N`, `0XJ1N` | LN00S | E60 family M54B30 | injector constant |
| `4560BL30S0KE1B`, `0KK1B`, `0LA1B` | BL30S | E83 2.5, 2.5, 3.0 | file name of the first, letters K and L |
| `4560BL00S0QE1G` | BL00S | B22 data, E60 | code letter Q; the file name says 525i |
| `4560BL00S0LA3B` | BL01S | E83 3.0 by its code letters | the file name says X5 |
| `4570LM00S06J4R` | LM01S | E46 B25 | code 06 = automatic in the LO list; the file name says manual |
| `4570LG23S0OI6M` | LG23S | E46 M56 | file name, code O |
| `4560BG20S0CA7Z` | BG23S | Z4 B30 | file name, code C |

[bin: 4560BN*, 4570LN*, 4560BL*, 4570LM*, 4570LG*, 4560BG*]; [repo: pazi88/Siemens_ms45_RR-definitions/Stock ROMs/*]. "Read as" is [assumed: file name and values / the car's assembly number].

A file in a folder "522i" holds `0EA0F`, which is B25 data [repo: aybGhzz/BMW_ECUs/MS45_data/MS45_bins/e60_bins/522i/*]. So check the values, not the name.

## XDF: what it gives and its traps

Both. Files 456BO02S and 457LO02S, each as 116K and 1024K [wiki: Definition Files]. The 1024K file adds 0x40000 to each address. Use the one that matches the file size.

- **Byte order.** The header says low byte first. The data is high byte first. Read little-endian, axes jump at random. Your own reader must ignore the header flag. In TunerPro: open `ip_lamb_bas_1` and look at the rpm axis. Plausible is about 700 to 6000, rising. If it is not, the program follows the flag: set high byte first in the XDF header [assumed: not run in TunerPro / open the file once].
- **Unique ids are all 0.** Items can only be addressed by title. Patches or scripts that use the id hit the wrong item.
- **Axes have no name and are shared.** An axis is embedded by address in every table that uses it. 259 axes in MS45.0 and 268 in MS45.1 serve more than one table. Edit one and every other table on it is re-scaled without notice. List the users first: `python scripts/ms45_bin.py explain --def D.xdf <item>`.
- **The same name sits at another address** in the other hardware, see Families.
- **Factors have only 6 decimals.** Small factors are cut off:

| Effect | Items |
| --- | --- |
| always shows 0 | `c_vs_fac`, `c_fac_tq_is_ad_conv`, `c_fac_tq_is_ad_conv_max`, `c_fac_tq_is_ad_conv_min`, `ip_fac_conv__toil`, `ip_fac_conv_dri__toil`, `ip_fac_conv_mon`, `ip_maf_egr_con_1__teg_egr`, `ip_maf_mdl_con_1__tia` |
| one digit left, value can be off by several percent | `c_mff_fac` (0.000002), `c_fac_mff_ti_stnd_1` and `c_fac_mff_ti_stnd_2` (0.000006), `ip_ar_red_p_rel_2__n__pq`, `c_fil_aj_inp_0` to `c_fil_aj_inp_2`; MS45.1 only: `ip_lam_d`, `ip_lam_d_ctl_gain_swi`, `ip_lamb_delta_i_lam_adj`, `ip_lamb_delta_i_lam_adj_diag` |

  [xdf451: c_vs_fac, c_fac_tq_is_ad_conv*, ip_fac_conv*, c_mff_fac, c_fac_mff_ti_stnd_*, ip_ar_red_p_rel_2__n__pq, ip_lam_d, ip_lamb_delta_i_lam_adj]. Change these by ratio: new raw = old raw x wanted change. The ratio is right whatever the factor is. Typing a value into an item that shows 0 cannot work.
- **Two rounded factors shift the screen value.** 0.000031 (true 1/32768) reads 1.6 % high, so a neutral 1.000 shows as 1.016. 0.000015 (true 1/65536) reads 1.7 % low. Items: [load.md](load.md#factors-with-few-digits).
- **Wiki copy against pazi88 copy.** Same names, addresses and scalings, except: `c_vs_fac` has a usable factor only in the pazi88 copy; in 457LO02S `c_ti_min` and `c_ti_min_thd` are swapped. Wiki: +0x5E0A and +0x5E0E; pazi88: the reverse. Which is right is open, see [injectors.md](injectors.md). Set both items to the same value [repo: pazi88/Siemens_ms45_RR-definitions/Other files/XDF definitions/Siemens_MS451_457LO02S_1024K.xdf]; [xdf451: c_ti_min, c_ti_min_thd].
- **`ip_td_mpl` shows its voltage axis 3.6 times too high.** It uses the same bytes as the axis of `ip_td__vb`. That one reads 0 to 24.9 V (0.028 per count), `ip_td_mpl` 0 to 90.8 V (0.101961). The first is right. Edit the axis only through `ip_td__vb`: both dwell tables move [xdf450: ip_td_mpl, ip_td__vb]; [xdf451: ip_td_mpl, ip_td__vb].
- **Four fault records have a wrong address.** The `.dtc[0]` items of `rly_accout`, `ecf_el`, `tecu` and `ecu_ram` point 8 bytes too far in both XDFs. An edit there damages the next record. Right addresses: [dtc.md](dtc.md).
- **x and y can be swapped against the name.** In 4 of 116 two-axis tables in MS45.0 and 2 of 111 in MS45.1 the order in the suffix (`__n__maf`) is not the order of the axes. Trust the units shown [xdf450: *]; [xdf451: *].
- `c_maf_max_diag` and `c_maf_min_diag` carry each other's description [xdf450: c_maf_max_diag, c_maf_min_diag]; [xdf451: c_maf_max_diag, c_maf_min_diag].
- About 320 items have no description, only the name [xdf450: *]; [xdf451: *]. See [naming.md](naming.md).

## RomRaider: what it gives and its traps

One XML covers seven families, each as a 116K and a 1024K entry. RomRaider picks the entry by the id text in the file: offset 13 or 0x40013 [repo: pazi88/Siemens_ms45_RR-definitions/RR-definitions/MS45 ECU Definitions.xml].

- It uses English names. The XDF name of the same address is what other files of this skill use.
- The wiki's copy of 11042023 is older: fewer tables and no `4570LN00` at all [wiki: Definition Files#RomRaider]. Take the repository version.
- Older files (v0.1 to v0.3.1, 11042023, and Rustle333's v0.1 for MS45.1) put some items at wrong addresses. The scripts correct the known ones and print a note; RomRaider itself does not. "Fits" is judged by the family name and the axes, not by each address.
- Car labels are partly wrong. Both entries of `4570LG23` and `4560BL00` and the full entry of `4560BL30` say E60, the base entry names a C167 processor. MS45 has an MPC555 [wiki: Siemens MS45 PCB Components].
- **The air mass curve `id_maf_tab` is listed twice.** "MAF Sensor Scaling" (raw / 64, ends at 1024) and "MAF Sensor Scaling (2048 kg/hr)" (raw / 32) are the same bytes. A stock program needs raw / 64, as in the XDF [xdf450: id_maf_tab]; [xdf451: id_maf_tab]. The other view is only right after the matching program patch, see [flashing.md](flashing.md). A value typed into it on a stock program arrives as half the air mass. In the 116K entries of `4570LO00` and `4570LN00` the 2048 view stands first, so a script that takes the first match gets the wrong one.
- The driver torque tables use 0.000031 too, so they read 1.6 % high as in the XDF [rr: 4570LO00/Requested torque at clutch from driver].
- Address errors found by comparing neighbouring data. Fix them in the XML before use:

| Entry | Table | File says | Right |
| --- | --- | --- | --- |
| `4570LN00` | Engine speed limiter (AT) | 0x6014 | 0x6012 |
| `4570LN00` | Increased engine speed limiter (AT) | 0x6038 | 0x6036 |
| `4560BN00` | Cranking fuel mass flow | 0x6BE5 | 0x6BE4 |
| `4560BN00` | Fuel system monitoring supported | 0x16DF | 0x16DD |
| `4570LN00` | Oil Temp Sensor Scaling, voltage axis | 0x502D | 0x50D2 |
| `4570LN00`, 1024K | Knock Factor - Cylinder 3 | 0x429B4 | 0x429BF |
| `4570LN00`, 1024K | Knock Factor - Cylinder 4, rpm axis | 0x45BD5 | 0x452F5, see the axis table |
| `4570LN00`, 1024K | Global injection time correction, all and per cylinder | swapped | 0x41883 all, 0x41884 cylinders |
| `4560BL30` | Basic ignition angle for RON 98, load axis | 0x8540 | 0x8542 |

[rr: 4570LN00/Engine speed limiter (AT), 4560BN00/Cranking fuel mass flow]; [bin: 4570LN*, 4560BN*, 4560BL30*]. "Right" is [assumed: values and spacing of the neighbours fit only there / change one cell and watch the car]. All `4560BO00` and `4570LO00` table addresses hit an XDF item. Their axes do not all fit.

**Wrong axis addresses.** The cells of these tables are right. The screen shows another axis, and an edit of it moves another table while this one stays. Add 0x40000 for the 1024K entry.

| Entry | Tables | Axis | File says | It belongs to | Right |
| --- | --- | --- | --- | --- | --- |
| `4570LO00` | VANOS targets `ip_cam_sp_1_in_pl__n__maf_ivvt`, `ip_cam_sp_1_ex_pl__n__maf_ivvt`, `ip_cam_sp_2_in_pl__n__maf_ivvt`, `ip_cam_sp_2_ex_pl__n__maf_ivvt` | rpm | 0x7EE8 | `ip_mff_cor_1` | 0x8A0C |
| `4570LO00` | Knock Factor, cylinders 1 to 6 | rpm | 0x4C46 | `id_maf_min_knk_ad_2__n_32` | 0x5395 |
| `4570LO00` | Mass Fuel Flow Correction - Bank 2 | rpm, load | 0x7EE8, 0x7C24 | bank 1 | 0x7F0A, 0x7C3E |
| `4560BO00` | Mass Fuel Flow Correction - Bank 2 | rpm, load | 0x7C7E, 0x7966 | bank 1 | 0x7CA0, 0x7980 |
| `4560BO00` | `ip_vol_im_is`, `ip_vol_im_is_neg` | rpm | 0x5502 | `ip_vol_im` | 0x550B |
| `4560BO00` | `ip_maf_mff_ad_fac_l_max` | rpm | 0x4D95 | its own length byte | 0x4D96 |

[xdf450: ip_mff_cor_2, ip_vol_im_is, ip_vol_im_is_neg, ip_maf_mff_ad_fac_l_max]; [xdf451: ip_cam_sp_*_pl__n__maf_ivvt, ip_fac_thd_knk_*, ip_mff_cor_2, id_maf_min_knk_ad_2__n_32]; [rr: 4570LO00/Intake VANOS target - Warm Engine, 4570LO00/Knock Factor - Cylinder 1, 4570LO00/Mass Fuel Flow Correction - Bank 2, 4560BO00/Mass Fuel Flow Correction - Bank 2]

- How it hides: in B30 files the wrong axis often holds the same numbers. In B25 files it differs: the VANOS axis reads 500 to 6500 rpm at the wrong address and 600 to 6500 at the right one [bin: 4570LO00S01J2R, 4570LO00S05J2R].
- To move both banks of the fuel correction, edit both pairs of axes. RomRaider's bank 2 entry reaches only bank 1.
- The number stored just before an axis is its count of points. It catches a wrong length, but not another axis of the same length.
- The E60 entries have the same faults, see [e60.md](e60.md#definition-errors-to-fix-first).

## XDF and RomRaider scale the same bytes differently

Both. Compare raw bytes when two people report different values.

| Item | XDF | RomRaider |
| --- | --- | --- |
| `c_mff_fac` | 0.07053, a fuel to air factor (1/14.18) | 14.693, as an air to fuel ratio |
| `c_toil_min_ect`, `c_toil_max_ect` | raw - 40 degC | raw x 0.75 - 48 degC |
| `c_mff_ad_add_min` | signed mg/stk | labelled ms, but the numbers are mg/stk, one count (0.02) higher |

[xdf451: c_mff_fac, c_toil_min_ect, c_toil_max_ect, c_mff_ad_add_min]; [rr: 4570LO00/Stoichiometric air to fuel ratio, 4570LO00/Minimum oil temperature threshold for e-thermostat activation]. The stock oil threshold `c_toil_min_ect` (raw 138) is 98 degC in the XDF and 55.5 degC in RomRaider. Use raw - 40: the oil sensor curve has that scale in both files [assumed: the threshold is compared with that temperature / log oil temperature when the thermostat target changes]. For `c_mff_fac` the raw value is 35265 in [bin: 4570LO00S01J2R]. RomRaider's 14.69 is the plausible reading for petrol; the XDF factor has one digit left, so its 14.18 is a rounding error.

## Update to 456BO02S or 457LO02S

Both. The wiki asks for 457LO02S as the only supported MS45.1 version, through WinKFP or MS45 Flasher [wiki: Definition Files#Siemens MS45.1]; [wiki: Firmware Files#457LO02S].

- Reason: only these two have an XDF. An older family (`LG23`, `LM00`, `BL00`, `BL30`, `BG20`) has 0 to 8 known tables. There is nothing to tune with.
- The program and the calibration change together. An old calibration does not run on the new program, because every map has another address [wiki: First steps and requirements].
- Pick the target calibration by assembly number, engine, gearbox and chassis from the tables above. For MS45.0 use the group letters.
- Values of an old tune move by name and scaling, table by table. RomRaider covers too little of the old families to do that. Take the new stock calibration and repeat the changes.
- The hardware number stays: `4560` files for MS45.0 and `4570` for MS45.1. MS45.0 lacks the wideband parts, see [hardware.md](hardware.md).
- How it is written: [flashing.md](flashing.md). E60: [e60.md](e60.md).

## Use an image as a stock reference

Both.

- "Stock" in a file name is a claim. A valid signature shows only that nothing changed since somebody signed. MS45 Flasher signs its own writes [repo: terraphantm/MS45-Flasher/README.md].
- Best proof: a second image of the same code from another source with the same bytes.
- Next best: a sister code. `01J2R` and `0HJ2R` are equal in every item. `03J2R` differs in 12 known items. A customer file that differs elsewhere was edited.
- Compare decoded values by item, axes included, not bytes. The id, the CRC at +0x100 and the signature at +0x174 always differ.
- Never compare across families by address.
- Always name the image you compared with, for example "stock = 4570LO00S01J2R".

## Flaws to look for

- XDF and file of different families: axes not steady, absurd limits. Everything edited that way is damage.
- 116K definition on a 1024K file, or the reverse: every value is 0x40000 away.
- Calibration family and program family differ in a full file. The engine will not start.
- An axis was changed for one table and its other users were not.
- B25 calibration in a B22 car: the injector constant looks right in both.
- E46 calibration in an E83, or the reverse: `c_gr_rax_sp`, `c_vs_max` and 400 to 500 other items are off.
- A US car (`c_conf_dmtl` 1, `c_obd_req` 1) with a European MS45.0 calibration, or the reverse: leak test and catalyst monitoring do not match the parts fitted.
- `c_ti_min` changed but `c_ti_min_thd` not.
- An LN limiter edited at the RomRaider address: the values sit one cell off.

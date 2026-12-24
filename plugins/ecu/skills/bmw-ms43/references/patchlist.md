# BMW MS43: community patchlists for 430069 and MS42

Two TunerPro XDF files that hold code patches and the items those patches use. MS43 list v2.9.2 fits only 430069. MS42 list v1.7.1 fits 0110C6 and 0110C7. MS43X001 has these functions built in. [wiki: TunerPro MS43 Community Patchlist; wiki: TunerPro MS42 Community Patchlist]

Contents (read only the section you need):

- Rules for every patch
- MS43 patches: what they do
- MS43 patches: is it applied
- MS43 patch items and defaults
- MS43 conflicts
- Extended load version
- MS42 patches
- MS42 conflicts
- Why MS43X001 replaces the list
- What a log shows
- Flaws to look for

## Rules for every patch

- Patches change **program code**, so work on the full 512 KB file. A 64 KB partial cannot carry them. Entries marked [DATA] in TunerPro only change calibration bytes. [wiki: TunerPro MS43 Community Patchlist]
- The program checksum must be corrected afterwards. MS4x Flasher does all checksums while writing. The wiki names a program checksum bug in the Chipster MSS5X flasher. [wiki: TunerPro MS43 Community Patchlist] See [flashing.md](flashing.md).
- TunerPro can only apply or remove a patch cleanly when the bytes in the file match its stock or its patched state. Any third state means an older version, another patch or another firmware.
- The stock bytes in both lists match every published image: 18 of 430069 and 16 of 0110C6. So an unmatched state in your file is a change that someone made. Two entries expect another patch instead of stock: Remove Deprecated Launch Control (the old launch control) and the MS42 OLM Boost Gauge (M Cluster LED Support). [bin: MS43_MS430069_*, MS42_0110C6_*]
- A calibration partial flashed later keeps the code patches but replaces all patch **data**. Launch control settings, a rescaled MAF table and the checksum bypass flag go back to that partial's values.
- The normal 430069 XDF does not show patch items. Load the patchlist as a second definition.

## MS43 patches: what they do

| Patch | Effect | Needs or replaces |
| --- | --- | --- |
| Immobilizer Bypass | Engine starts without EWS release. Also sets `c_abc_inc_tout_imob` to 0 | |
| Immobilizer Bypass DTC Fix | Removes DTC 128 with the bypass | The bypass |
| Clear Immobilizer Data | Empties the ECU's immobiliser data for a new alignment with an EWS module | Boot mode write |
| Checksum Bypass | Calibration checksums are not checked. Program checksums still are | Program **and** calibration part |
| DS2 Baudrate Switch Engine Stopped Bypass | Fast logging can be started with the engine running | |
| DS2 Logging Feature Enhancement | Adds log command 0B B0: load per subsystem, calculated MAP, six ignition angles, spare inputs | Its ADX |
| DS2 Speed Increase | The ECU handles serial requests more often | |
| Remove Deprecated Launch Control | Restores stock code where the launch control of list v2.5 and older sat | Only for a file that has the old one, before the new one: [below](#ms43-conflicts) |
| M Cluster LED Support | Warm-up and shift lights in an M3 or M5 cluster | M3 Cluster Default Values |
| MAF Sensor Hack 2048kg/h, 4096kg/h | Range of the MAF table x2 or x4. Load stays at 1389 mg/stk | Rescaled MAF table |
| Boost Control | Open loop boost duty over rpm and load on the canister purge output, 10 Hz | Purge function is lost |
| Map Reduction | Always uses the `tco_1` (cold) fuel, ignition and VANOS maps | Tune only those |
| Ignition Cut Limiter | Hard limiter cuts coil dwell instead of fuel | `c_conf_n_max_max_td` |
| Alpha/N | Load from `ip_maf_1_diag__n__tps_av`, MAF ignored, no DTC | That table tuned first |
| MIL Knock Indicator | Knock events light the MIL | Its data |
| Daniel_F. 430056 Update Fix | Only when, after an update from the modified 430056 file by Daniel_F, the engine does not start (the sources say both "won't crank" and "non starting"). Other way out: [flashing.md](flashing.md#updating-old-software) | |
| E3x Vehicle Speed Sensor Accuracy Improvement | Speed input for a differential sensor (E30, E34 swaps). `c_vs_fac` without the patch: 1096 to 1100. With the patch the sources disagree: the patch text says about 1096, the wiki about 4384. Set 4384 and check against GPS, a wrong choice reads 4 times off. See [engine-swaps.md](engine-swaps.md) | |
| Fuel Cut Table Switch Over Cruise Control | Overrun maps chosen by the cruise light instead of the AC relay | |
| Launch Control & Rolling Anti Lag | Limiter with clutch down below a speed; anti lag on the cruise "-" button | LC & RAL Default Values |
| MAF Based Full Load Enrichment | Full load by load instead of pedal, enrichment table over rpm and load | Its data (M54B30 values) |
| Custom CAN - OLM Boost Gauge | Calculated MAP on the oil level display of Bosch E46 clusters, through CAN 0x545 | Cluster coding |

[patch43: *; wiki: TunerPro MS43 Community Patchlist; xdf43: c_abc_inc_tout_imob, ip_maf_1_diag__n__tps_av, c_vs_fac]

- Stock `c_vs_fac` is 6248 on the E46 B30, for the ABS signal. The 1096 to 1100 is from [wiki: Siemens MS43#Differential Vehicle Speed Sensor Mod For E30/E34]. [bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- **There is no "no lift shift" in the MS43 list.** The names contain "nls" and the wiki has the title, but the XDF marks the category as not implemented. It exists only in MS43X001. [patch43: c_pvs_min_lc_nls]
- The Boost Control patch uses load, not pressure, and has no overboost cut. Its load axis `ldpm_maf_1` ends at 539 mg/stk in the B30 file. All higher loads use the last column. [xdf43: ldpm_maf_1; bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- `ldpm_maf_1` and `ldpm_n_32_7` are shared axes. Moving them for boost also moves the other maps on them. Look at the list in the item description first. [xdf43: ldpm_maf_1, ldpm_n_32_7]
- The boost gauge shows the ECU's modelled pressure. It is as good as the VO tables. [patch43: Custom CAN - OLM Boost Gauge]

## MS43 patches: is it applied

Read the first bytes at the file offset in a full image. Stock on the left, patched on the right.

| Patch | Offset | Stock | Patched |
| --- | --- | --- | --- |
| Immobilizer Bypass | 0x600D8 | DA 0A 6C DD | anything else |
| Immobilizer Bypass DTC Fix | 0x2E2F0 | C2 FE B9 0A | C2 FE 6E 0A |
| Checksum Bypass, calibration | 0x70E07 | 01 | A5 |
| Checksum Bypass, program | 0x6FFB0 and 0x63595 | 00 and 84 | A8 and 94 |
| DS2 Baudrate Switch | 0x25B84 | 9A 16 09 70 | CC 00 CC 00 |
| DS2 Logging | 0x25CC0 | EA 20 16 6A | EA 20 28 6A |
| DS2 Speed Increase | 0x30016 | E0 45 | E0 15 |
| M Cluster LED Support | 0x55924 | F3 F8 AE FD | DA 0B BA FC |
| MAF Sensor Hack | 0x3B4C3 and 0x3B4E7 | 4E | 3E = 2048, 2E = 4096 |
| Boost Control | 0x20320 | 9A 5C 05 30 | CC 00 CC 00 |
| Map Reduction | 0x76A98, 64 bytes | mixed | all A0 |
| Ignition Cut Limiter | 0x58528 | 9A 19 10 30 | 9A 56 0B 80 |
| Alpha/N | 0x3B5E2 | 9A 21 10 60 | CC 00 CC 00 |
| MIL Knock Indicator | 0x55830 | F3 F8 AE FD | DA 0B 20 FD |
| E3x Speed Sensor | 0x607F8 | 7C 25 | CC 00 |
| Fuel Cut Table Switch | 0x2A3F2 | 9A 4E 05 D0 | 9A 0C 05 10 |
| Launch control, any version | 0x58C14 | 9A 4E 24 00 | 9A 4E 0F 00 |
| Launch control, new version | 0x2C75A | F7 F8 D0 81 | DA 0C 60 AB |
| MAF Based Full Load, data | 0x75D6F, 40 bytes | pedal bytes | 37 repeated |
| OLM Boost Gauge | 0x5594A | F6 8E CC EF | DA 0C 00 E0 |

[patch43: *; bin: MS43_MS430069_*]

- Old launch control (v2.5): 0x58C14 is patched, 0x2C75A is stock.
- Checksum Bypass must be found in both parts. Bypassed program with an unpatched calibration gives a permanent checksum fault and a car that does not start. [wiki: TunerPro MS43 Community Patchlist]
- The method was run on two modified images of a public collection. Both show Immobilizer Bypass, the DTC fix, both halves of Checksum Bypass and the E3x speed patch. A file named "immo off" can therefore hold more than its name says, here a changed speed signal. [repo: aybGhzz/BMW_ECUs/MS43_data/binaries/MS43 M54B30 IMMO OFF.bin, aybGhzz/BMW_ECUs/MS43_data/binaries/MS43 M54 BYPASS.bin]

## MS43 patch items and defaults

| Item | Address | Default after the data patch |
| --- | --- | --- |
| `c_tco_max_lc_nls_ral_iga_rtd` | 0x71316 | 114 C, no ignition retard above it |
| `c_iga_rtd_lc_nls_ral` | 0x71317 | -21 degrees |
| `c_pvs_min_lc_nls` | 0x71318 | 67.5 degrees |
| `c_conf_lc` | 0x71319 | 1 (clutch); 2 = clutch and cruise light |
| `c_conf_lc_iga_rtd` | 0x7131A | 0 |
| `c_n_max_lc` | 0x7131B | 3520 rpm |
| `c_vs_max_lc` | 0x7131C | 20 km/h |
| `c_conf_n_max_max_td` | 0x71320 | 0, set to 1 for ignition cut |
| `c_conf_ral` | 0x71322 | 0 |
| `c_pvs_min_ral` | 0x71323 | 67.5 degrees |
| `lv_mil_knk_lv_1`, `lv_mil_knk_lv_2` | 0x707D0, two bits | both on |
| `c_t_max_knk_mil` | 0x707D1 | 1.5 s |
| `c_maf_fl_accin`, `id_maf_fl_ivvt__n`, `id_maf_fl_vim__n_vim` | 0x70C3E, 0x75D7F, 0x75D8F | 300 mg/stk |
| `ip_ti_fl__n__maf` | 0x7BEE4 | 0 at low load to 0.17 at high rpm |
| `ip_cppwm_min__n__maf`, `ip_cppwm_min_cat_var__n__maf` | 0x7969C, 0x7978C | not changed by the patch |
| `c_tco_min_cp` | 0x70CFA | 65.25 C, no boost control below it |

[patch43: c_tco_max_lc_nls_ral_iga_rtd, c_iga_rtd_lc_nls_ral, c_pvs_min_lc_nls, c_conf_lc, c_conf_lc_iga_rtd, c_n_max_lc, c_vs_max_lc, c_conf_n_max_max_td, c_conf_ral, c_pvs_min_ral, c_t_max_knk_mil, lv_mil_knk_lv_1, lv_mil_knk_lv_2, c_maf_fl_accin, id_maf_fl_ivvt__n, id_maf_fl_vim__n_vim, ip_ti_fl__n__maf, ip_cppwm_min__n__maf, ip_cppwm_min_cat_var__n__maf, c_tco_min_cp, LC & RAL Default Values, MIL Knock Indicator, MAF Based FL Default Values - M54B30; bin: MS43_MS430069_E46_M54B30_EU4_LHD]

- The wiki names c_tco_max_iga_rtd_lc_nls_ral and c_pvs_min_lc. The MS43 definition has the first one in the spelling above and does not have the second.
- For a steady launch limiter set `c_n_max_hys` and `c_n_max_hys_max` to 32 rpm. For ignition cut the wiki also sets the hard limit below the soft limit. [wiki: TunerPro MS43 Community Patchlist; xdf43: c_n_max_hys, c_n_max_hys_max]
- `c_conf_cat` decides which duty table the boost patch uses: `ip_cppwm_min_cat_var__n__maf` with 0 or 1, otherwise `ip_cppwm_min__n__maf`. Fill both. [wiki: TunerPro MS43 Community Patchlist; xdf43: c_conf_cat]
- LED values: 112 lights the whole M3 row, each 16 less starts the red line 500 rpm higher. The M5 scale differs, see the wiki table. [wiki: TunerPro MS43 Community Patchlist]

## MS43 conflicts

Computed from the address ranges of all entries in v2.9.2. No other pair overlaps. [patch43: *]

| Pair | Shared bytes | Result and order |
| --- | --- | --- |
| Remove Deprecated Launch Control and DS2 Logging | 0x4AACA to 0x4AAF5, 44 bytes | "Remove" writes FF over the last 44 bytes of the logging patch, which is then incomplete. **Remove first, then logging** |
| Remove Deprecated Launch Control and new Launch Control | 0x58C14 to 0x58C83, 112 bytes | "Remove" writes the stock bytes back over this part of the new version. Remove first, then the new one |
| Their two data patches | 0x71316 to 0x7131A, 5 bytes | Same order |
| MAF 2048 and MAF 4096 | both bytes | One or the other. Undo the first before the second |

**Remove Deprecated Launch Control on a car that never had the old launch control: do not apply it.**

- What it writes *is* the stock code, and FF where stock has FF. On such a file it gains nothing, and with the logging patch or the new launch control present it destroys part of them. Test first: old launch control is there only when 0x58C14 is patched and 0x2C75A is stock. [patch43: Remove Deprecated Launch Control; bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- TunerPro may show it as already applied on a clean file, because the bytes match its patched state. Do not "un-apply" it: its base bytes are the **old launch control code**, so that would install it. [patch43: Remove Deprecated Launch Control] [assumed: TunerPro compares the bytes / look at the patch state on a stock file]
- It ran over the logging patch: the first 498 bytes of the patch code (from 0x4A8D8) still stand, 0x4AACA to 0x4AAF5 are FF, and the changed bytes at 0x25CC0 and 0x26A10 still call it. Send no 0B B0 request to a DME in this state. [patch43: DS2 Logging Feature Enhancement] [assumed: the code then runs into FF bytes]
- Repair, best first: go back to the file from before the removal. Or apply the logging patch again. If TunerPro refuses the mixed state, apply the patch to an untouched 430069 full file and copy 0x4AACA to 0x4AAF5 from there. The same way for the new launch control with 0x58C14 to 0x58C83. Then compare the ranges, correct the checksums, write the **full** file over OBD. [assumed: the patch bytes are the same in every 430069 file / the patch shows as applied afterwards]

Conflicts that no address overlap shows:

- **LC & RAL Default Values writes 0 to 0x71320**, which is `c_conf_n_max_max_td`. Applied after the ignition cut set-up it turns the ignition cut off. [patch43: LC & RAL Default Values, c_conf_n_max_max_td]
- The new launch control expects stock code. Over the old version TunerPro refuses it, since old and new differ in a few bytes. Remove the old one first. [patch43: Launch Control & Rolling Anti Lag, Remove Deprecated Launch Control]
- MAF Based Full Load data overwrites the pedal thresholds `id_pvs_fl__n`, `id_pvs_fl_ivvt__n`, `id_pvs_fl_vim__n_vim` and `c_pvs_fl_accin`. The stock XDF then shows the load bytes as pedal degrees. Edit them through the patchlist only. [patch43: MAF Based FL Default Values - M54B30; xdf43: id_pvs_fl__n, id_pvs_fl_ivvt__n, id_pvs_fl_vim__n_vim, c_pvs_fl_accin]
- Its data is for the M54B30. On a B25 or B22 300 mg/stk is a larger share of full load, so lower it.
- Map Reduction makes the `tco_2` maps dead, and also both octane maps `ip_iga_ron_98_pl_ivvt__n__maf` and `ip_iga_ron_91_pl_ivvt__n__maf`. Part and full load spark comes from `ip_iga_tco_1_pl_ivvt__n__maf`, so tune that one with a knock margin for your fuel: there is no RON91 map left to fade to. The fault maps `ip_tib__n__maf`, `ip_igab__n__maf` and `ip_igab_is__n__maf` can still be used and need values too. [patch43: Map Reduction; wiki: Siemens MS43#Map Reduction; xdf43: ip_iga_ron_98_pl_ivvt__n__maf, ip_iga_ron_91_pl_ivvt__n__maf, ip_iga_tco_1_pl_ivvt__n__maf, ip_tib__n__maf, ip_igab__n__maf, ip_igab_is__n__maf] [assumed: the lost fade follows from the map list / log the angle during a knock event]
- Alpha/N makes the MAF hack pointless. Alpha/N with boost has no pressure information at all.
- Launch control and Alpha/N patches do not collide in memory, but launch at 3500 rpm with retard runs at throttle and load areas that a road-tuned substitute table never saw.

## Extended load version

A separate 430069 program with loads up to 2778 mg/stk, only as an E46 M54B30 EU4 LHD file. It has its own XDF, ADX and patchlist. [wiki: Siemens MS43 Extended Load Limit]

- 152 items have twice the load factor. Names and addresses stay the same. The ECU does not check this. A normal partial flashed onto it makes every load axis and threshold count double. [xdf43ext: *; wiki: Siemens MS43 Extended Load Limit]
- The 2048 kg/h MAF change is built in. Its patchlist only offers 4096, with the second byte at 0x3B4E3 instead of 0x3B4E7. Use only the list named "Load_Extend". The main XDF still shows the MAF table at half value; view it with factor 0.03125. Reasons in [ms43x.md](ms43x.md#checked-in-the-bytes). [xdf43ext: id_maf_tab__v_maf; wiki: Siemens MS43 Extended Load Limit]
- It has one extra patch, injection calculation: pulse width from load, injector flow, stoichiometric AFR and fuel density. Defaults 252 cm3/min, 14.7 and 0.72. The six `ip_ti_tco_*` maps become percent corrections, 0 % after the data patch. With the normal XDF they then look like nonsense times. [wiki: TunerPro MS43 Community Patchlist]
- Without its data patch the old times are read as percent corrections. Always apply both. [assumed: both use the same addresses / compare the pulse width before and after]

## MS42 patches

| Patch | Offset | Stock | Patched |
| --- | --- | --- | --- |
| Immobilizer Bypass (DTC fix included) | 0x283BA | 88 90 | anything else |
| Checksum Bypass | 0x5002C | 00 | A8 |
| M Cluster LED Support, adds oil temperature to CAN | 0x13FF0 | E7 F8 48 00 | E7 F8 88 00 |
| DS2 Baudrate Switch | 0x1D0A6 | 9A 1E 09 00 | CC 00 CC 00 |
| DS2 Logging | 0x20950 | DA 01 26 D2 | FA 06 00 0E |
| DS2 Speed Increase | 0x29E1C | E0 45 | E0 15 |
| MAF Sensor Hack 2048kg/h | 0x75161 and 0x75185 | 4E | 3E |
| Map Reduction Force Cold Maps | 0x4D2CD, 64 bytes | mixed | all A0 |
| Ignition Cut Limiter | 0x26454 and 0x1F6FC | F6 F4 E0 FB | DA 06 20 10 |
| Alpha/N (beta) | 0x36334 | 9A 03 10 C0 | CC 00 CC 00 |
| MIL Knock Indicator (beta) | 0x1402C | F3 F8 36 FD | DA 06 68 0D |
| Launch Control & Rolling Anti Lag | 0x2707E | F7 F8 50 C4 | DA 06 44 0C |

Also in the list: Clear Immobilizer Data, M3 and M5 LED default values, Deceleration Maps Over Cruise Switch, LC & RAL Default Values, OLM Boost Gauge (beta), and two helpers for flash emulators: Checksum Bypass (Full) and Force Bank 1 Injection Tables. [patch42: *; bin: MS42_0110C6_*]

Differences from MS43:

- **No 4096 kg/h, no extended load, no boost control patch, no full load patch.**
- The ignition cut works below the fuel limiter: at `id_n_max_mt__nvs` minus `c_n_max_td_ofs` (128 rpm by default). The switch is `c_conf_n_max_td`; the wiki uses the MS43 name. [patch42: Ignition Cut Limiter, c_conf_n_max_td, c_n_max_td_ofs; xdf42: id_n_max_mt__nvs; wiki: TunerPro MS42 Community Patchlist]
- Launch item spelling: `c_tco_max_iga_rtd_lc_nls_ral`. [patch42: c_tco_max_iga_rtd_lc_nls_ral]
- The default values switch **both** functions on: launch 1, anti lag 1. On MS43 anti lag stays off. [patch42: LC & RAL Default Values; patch43: LC & RAL Default Values]
- For Map Reduction on a warm engine see [ms42.md](ms42.md).

## MS42 conflicts

- M3 and M5 LED default values write the same addresses. Use the one for your cluster. [patch42: M3 Cluster LED Mod Default Values, M5 Cluster LED Mod Default Values]
- OLM Boost Gauge changes the tail of the M Cluster code (0x60D4A to 0x60D53). Apply M Cluster LED Support first. Applying it again later removes the boost gauge. [patch42: Custom CAN - OLM Boost Gauge, M Cluster LED Support]

## Why MS43X001 replaces the list

- The authors put all new functions into MS43X001. [wiki: MS43X Custom Firmware]
- It has load 2778 mg/stk, MAF 4096 kg/h, a MAP sensor as load source, pressure-based boost control with overboost cut, flex fuel, no lift shift and logging in one program. No patch order, no byte conflicts.
- Stay with patches for MS42 hardware, for an engine without an MS43X001 image (M52TUB28, E53; the Z3 image is on the wiki only), and for a naturally aspirated car that only needs logging and a limiter change.
- The published E46 M54B22 MS43X001 image is faulty: MAF table four times too high, 22 load items at twice the stock load, VE table 1 a copy of table 8. Correct it before use: [ms43x.md](ms43x.md#errors-in-the-published-images).

| Patch | In MS43X001 |
| --- | --- |
| Immobilizer Bypass | No immobiliser code |
| Logging, baud rate, speed | Built in, other ADX |
| MAF hacks, extended load | Fixed scales |
| Boost Control | `c_conf_bc`, other pin |
| Alpha/N | `c_conf_load` = 2 |
| Ignition cut | `c_conf_n_max` = 1 |
| Launch, anti lag | `c_conf_lc`, `c_conf_ral`, plus `c_conf_nls` |
| M cluster, MIL knock | `c_conf_icl`, `lv_mil_ind_knk_lv_1`, `lv_mil_ind_knk_lv_2` |
| Full load by load | Built in |
| Injection calculation | Built in |
| Map Reduction | RON98 and E85 sets instead of warm and cold |

[xdf43x: c_conf_bc, c_conf_load, c_conf_n_max, c_conf_lc, c_conf_ral, c_conf_nls, c_conf_icl, lv_mil_ind_knk_lv_1, lv_mil_ind_knk_lv_2]

The E3x speed sensor, overrun switch and OLM gauge patches have no named switch in the MS43X001 definition. [xdf43x: *] See [ms43x.md](ms43x.md).

## What a log shows

- Baud rate switches, then no data: ADX does not match the software, logging patch missing, or its end overwritten by "Remove Deprecated Launch Control".
- Logged MAF is half or a quarter of what the wideband and injectors suggest: MAF patch applied, table not rescaled, or the reverse. See [load.md](load.md).
- MAF signal moves but logged load does not: Alpha/N patch active.

[assumed: from what each patch changes / undo the patch and log again]
- Rpm limited to about 3520 with the clutch down: launch defaults.

## Flaws to look for

- 0x3B4C3 and 0x3B4E7 hold different values: half-applied MAF patch.
- 0x3B4C3 = 3E and the last MAF cell still raw 65535 (B30) or 49786 (B25): the table was not rescaled.
- Logging patch present and FF bytes from 0x4AACA.
- Launch code patched but 0x71318 to 0x71323 still FF (stock filler): `c_conf_lc` reads 255 and `c_n_max_lc` 8160 rpm. Apply the data patch.
- Checksum bypass in only one half.
- Ignition cut code present, `c_conf_n_max_max_td` = 0.
- Patches present in an MS43X001 image (ID `43X00101`): wrong program, restore the image.

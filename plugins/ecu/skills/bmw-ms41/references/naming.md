# BMW MS41: item names, titles and units

Contents (read only the section you need):

- How Siemens names are built
- Abbreviations
- Titles to Siemens names
- Units and factor traps
- Flaws to look for

## How Siemens names are built

Siemens names come from the XDF for software 1429861 (ID41), generated from the original DAMOS listing [repo: ms4x-net/ms41/README.md]. Diolum and Rustle use descriptive titles. For other families a name is carried over by equal title; that is a label, not proof the code is the same: [assumed: the XDF covers ID41 only; a comparison of the program code would confirm it].

The prefix is the part before the first underscore.

| Prefix | Meaning | Count in the XDF |
|---|---|---|
| `c` | single constant | 420 |
| `id` | table without interpolation | 65 |
| `ip` | table with interpolation | 187 |
| `ldp` | axis used by one table | 113 |
| `ldpm` | axis shared by several tables | 70 |

Meanings: [wiki: Siemens Keyword Translation] [repo: ms4x-net/ms41/README.md]. Counts: [xdf: *]. The XDF also has two DTC increment and maximum tables without a Siemens prefix.

- After the prefix comes the quantity, then its inputs after a double underscore. `ip_tib__n__maf` is base injection time over engine speed and air mass. On that table engine speed is the rows and load the columns [wiki: Siemens MS41#Injection].
- `_1`, `_2` or `_0` ... `_5` are instance numbers, often bank or firing-order slot. Which slot is which cylinder: [software.md](software.md), use: [knock.md](knock.md).
- `_cat_var` marks the variant without lambda control; Diolum writes "(No Lambda)" in the title [dio: ID60/Ignition Timing - Base - ECT/IAT Compensation - Nominal (No Lambda) (new)].
- An axis belongs to every table that links it. Editing a shared (`ldpm`) axis moves all of them.

## Abbreviations

Those that occur often in MS41 names [wiki: Siemens Keyword Translation]:

| Token | Meaning | Token | Meaning |
|---|---|---|---|
| n | engine speed | maf | air mass per stroke |
| tco | coolant temperature | tia | intake air temperature |
| pvs | throttle / pedal position | vs | vehicle speed |
| vb | battery voltage | t | time |
| ti | injection time | iga | ignition angle |
| fac | factor | add | additive |
| cor | correction | dif | difference |
| min, max | limits | hys | hysteresis |
| grd | gradient | lgrd | gradient limit |
| sp | setpoint | av | actual value |
| is | idle speed | isa | idle speed actuator |
| lam | lambda controller | vls | oxygen sensor voltage |
| lsh, lshpwm | sensor heater, heater duty | ad | adaptive |
| st | starting | cst | cold start |
| cast | cold after start | ast | after start |
| ch | catalyst heating | cop | catalyst overheating protection |
| fl | full load | pl | part load |
| puc | fuel cut on overrun | pu | overrun |
| pur | load reduction | ae | acceleration enrichment |
| tra | transient | knk | knock control |
| knkwb, knkwe | knock window begin, end | igc | ignition coil |
| igcfb | ignition current feedback | ivvt | variable cam timing (VANOS) |
| cp, cppwm, cps | canister purge, its duty, its valve | efp | electric fuel pump |
| aj | anti-jerk | accin | A/C compressor request |
| tqr | torque reduction | msr | engine drag torque control |
| diag | diagnosis | sub | substitute value |
| abc | anti-bounce (debounce) counter | mmv | moving mean value |
| crlc | correlation constant (used as filter constant) | tol, bol | top limit, bottom limit |

Composed tokens the list does not carry: `isapwm` idle actuator duty, `igab` base ignition angle, `cycnr` cycle count, `plug_cln` spark plug cleaning: [assumed: read from the parts and the matching titles; the FR or A2L would confirm them].

## Titles to Siemens names

Addresses are calibration offsets (file mapping: [software.md](software.md)). Titles are Diolum's [dio: ID41/*] [dio: ID59/*] [dio: ID42/*] [dio: ID60/*] [dio: ID12/*]; Rustle mostly uses the same title without "(new)" and lacks many of these on ID59 and ID42. Names: [xdf: *]. "-" means Diolum has no such item for that family. ID43 and ID85 are not listed; take their addresses from Diolum.

### Fuel

| Title | Siemens name | ID41 | ID59 | ID42 | ID60 | ID12 |
|---|---|---|---|---|---|---|
| Fuel Injection - Base | `ip_tib__n__maf` | 0x09F8 | 0x09CA | 0x0B22 | 0x0B44 | 0x0B14 |
| Fuel Injection - Base - VANOS Correction | `ip_ti_ivvt__n__maf` | 0x0BCC | 0x0B9E | 0x0CF6 | 0x0D18 | 0x0CE8 |
| Fuel Injection - Open Loop Enrichment | `ip_ti_fl__n` | 0x0D4E | 0x0D20 | 0x0E78 | 0x0E9A | 0x0E6A |
| Fuel Injector - Dead Time / Latency | `ip_ti_add_dly__vb` | 0x059C | 0x0578 | 0x06C6 | 0x06E8 | 0x06C2 |
| MAF | `id_maf_tab__v_maf_1__v_maf_2` | 0x2B4A | 0x2892 | 0x2C74 | 0x2DB6 | 0x2AD6 |
| Fuel Injection - Cranking - Initial | `ip_tipr_cst__tco` | 0x1B92 | 0x19E4 | 0x1CBC | 0x1CDE | 0x1BB0 |
| Fuel Injection - Cranking | `ip_ti_cst__n__tco` | 0x1B56 | 0x19A8 | 0x1C80 | 0x1CA2 | 0x1B74 |
| Fuel Injection - After-Start Enrichment (ECT vs IAT) (new) | `ip_ti_cast__tia__tco` | 0x1B42 | 0x1994 | 0x1C6C | 0x1C8E | 0x1B60 |
| Fuel Injection - After-Start Enrichment Decay (ECT at Start vs Cycles) (new) | `ip_ti_cr_cast__cyc__tco` | 0x1AE8 | 0x1944 | 0x1C12 | 0x1C34 | 0x1B06 |
| Fuel Injection - Warmup Enrichment | `ip_ti_wup__n__maf` | 0x1810 | 0x1680 | 0x193A | 0x195C | 0x17DA |
| Fuel Injection - Warmup Enrichment (ECT Compensation) | `ip_ti_tco_wup__tco__tco_st` | 0x17F4 | 0x1664 | 0x191E | 0x1940 | 0x17BE |
| CH - Fuel Enrichment - Nominal | `ip_ti_ch__n__maf` | 0x179C | 0x160C | 0x18C6 | 0x18E8 | 0x1766 |
| COP - Fuel Enrichment - Nominal | `ip_ti_cop__n__maf` | 0x22E6 | 0x2092 | 0x2410 | 0x250E | 0x22D6 |
| COP - Minimum Load | `ip_maf_min_cop__n__iga_dif` | 0x2218 | 0x1FDC | 0x2342 | 0x2440 | 0x2208 |
| Fuel Enrichment - Increasing Load - Initial | `ip_ti_fac_ae__n__maf` | 0x1648 | 0x14B8 | 0x1772 | 0x1794 | 0x1612 |
| Fuel Enrichment - Increasing Load - Nominal | `ip_ti_fac_tra_ae__maf_quo__tco` | 0x1684 | 0x14F4 | 0x17AE | 0x17D0 | 0x164E |
| Fuel Enrichment - Increasing TPS | `ip_ti_fac_pvs_ae__tco__pvs_grd` | 0x165C | 0x14CC | 0x1786 | 0x17A8 | 0x1626 |
| Fuel Enleanment - Decreasing TPS | `ip_ti_fac_pur__n__maf` | 0x1788 | 0x15F8 | 0x18B2 | 0x18D4 | 0x1752 |

### Lambda and trims

| Title | Siemens name | ID41 | ID59 | ID42 | ID60 | ID12 |
|---|---|---|---|---|---|---|
| Lambda Integrator - Minimum Limit | `c_lam_min` | 0x0086 | 0x0082 | 0x00CA | 0x00DE | 0x00CA |
| Lambda Integrator - Maximum Limit | `c_lam_max` | 0x0084 | 0x0080 | 0x00C6 | 0x00DA | 0x00C6 |
| Adaptation Multiplicative - Minimum Limit | `c_ti_ad_fac_min` | 0x00D6 | 0x00CC | 0x014C | 0x0162 | 0x014C |
| Adaptation Multiplicative - Maximum Limit | `c_ti_ad_fac_max` | 0x00D4 | 0x00CA | 0x014A | 0x0160 | 0x014A |
| Adaptation Additive - Minimum Limit | `c_ti_ad_add_min` | 0x00D2 | 0x00C8 | 0x0148 | 0x015E | 0x0148 |
| Adaptation Additive - Maximum Limit | `c_ti_ad_add_max` | 0x00D0 | 0x00C6 | 0x0146 | 0x015C | 0x0146 |
| Closed Loop - Minimum RPM | `c_lam_n_min` | 0x01A9 | 0x0193 | 0x0293 | 0x02AF | 0x0291 |

### Ignition and knock

| Title | Siemens name | ID41 | ID59 | ID42 | ID60 | ID12 |
|---|---|---|---|---|---|---|
| Ignition Timing - Base | `ip_igab__n__maf` | 0x0E26 | 0x0D34 | 0x0F50 | 0x0F72 | 0x0E7E |
| Ignition Timing - Base 2 | `ip_igab_cat_var__n__maf` | 0x0D62 | - | 0x0E8C | 0x0EAE | - |
| Ignition Timing - Base - VANOS Correction | `ip_iga_ivvt__n__maf` | 0x11C8 | 0x105E | 0x12F2 | 0x1314 | 0x11A8 |
| Ignition Timing - Idle - Base | `ip_igab_is__n__maf` | 0x1F30 | 0x1D54 | 0x205A | 0x207C | 0x1F20 |
| Ignition Timing - Base - ECT/IAT Compensation - Nominal | `ip_iga_maf_n__n__maf` | 0x107C | 0x0F12 | 0x11A6 | 0x11C8 | 0x105C |
| Ignition Timing - Base - ECT/IAT Compensation - Multiplicative | `ip_fac_tia_tco__tco__tia` | 0x0852 | 0x0824 | 0x097C | 0x099E | 0x096E |
| Ignition Timing - Idle - ECT Compensation | `ip_iga_tco_is__tco` | 0x1F56 | 0x1D7A | 0x2080 | 0x20A2 | 0x1F46 |
| Ignition Timing - Cranking | `ip_iga_st__n` | 0x1BAA | 0x19FC | 0x1CD4 | 0x1CF6 | 0x1BC8 |
| Ignition Retard - Decreasing TPS | `ip_iga_pu__n__tco` | 0x18EC | 0x175C | 0x1A16 | 0x1A38 | 0x18B6 |
| Ignition Retard - ASC | `ip_iga_tcs__n__maf` | 0x0F1E | 0x0E2C | 0x1048 | 0x106A | 0x0F76 |
| Max. Knock Retard (Lambda) (new) | `ip_iga_max_knk__n__maf` | 0x2402 | 0x2188 | 0x252C | 0x266E | 0x23CC |
| Max. Knock Retard | `ip_iga_max_knk_cat_var__n__maf` | 0x23DE | - | 0x2508 | 0x264A | - |
| Max. Knock Retard (ECT) | `ip_iga_tco_fac_knk__tco` | 0x2424 | 0x21AA | 0x254E | 0x2690 | 0x23EE |
| Knock Detection - Min. Load | `ip_maf_min_knk__n__tco` | 0x23B0 | 0x215A | 0x24DA | 0x261C | 0x239E |
| Multi-Spark - Dwell Time (vs Battery Voltage) (new) | `ip_td_ign_mpl__vb` | 0x0538 | 0x0514 | 0x0662 | 0x0684 | 0x065E |
| Ignition Timing - Dwell Time (new) | `ip_td__vb` | 0x054A | 0x0526 | 0x0674 | 0x0696 | 0x0670 |
| Ignition Dwell - Target Ignition Current (vs RPM/Load) (new) | `ip_cur_igc_sp__n__maf` | 0x05BA | 0x0596 | 0x06E4 | 0x0706 | 0x06E0 |

### Idle, VANOS and air

| Title | Siemens name | ID41 | ID59 | ID42 | ID60 | ID12 |
|---|---|---|---|---|---|---|
| VANOS - Min. Load (Light Throttle) (MT) | `ip_maf_min_ivvt__n__tco` | 0x15CA | 0x143A | 0x16F4 | 0x1716 | 0x1594 |
| Nominal Idle Speed | `ip_n_sp_is__tco` | 0x1D8A | 0x1BD6 | 0x1EB4 | 0x1ED6 | 0x1DA2 |
| IACV - ECT (M/T or A/T in Neutral) | `ip_isapwm__tco` | 0x1EE4 | 0x1D08 | 0x200E | 0x2030 | 0x1ED4 |
| IACV - TPS | `ip_isapwm_pvs__n__pvs_av` | 0x0994 | 0x0966 | 0x0ABE | 0x0AE0 | 0x0AB0 |
| IACV - Latency | `ip_fac_isapwm_vb__vb` | 0x056E | 0x054A | 0x0698 | 0x06BA | 0x0694 |
| IACV - Cranking | `ip_isapwm_fac_st__n__tco` | 0x1ABA | 0x1916 | 0x1BE4 | 0x1C06 | 0x1AD8 |
| ISR - Proportional | `ip_isapwm_p_is__n_dif_cor` | 0x1EC2 | 0x1CE6 | 0x1FEC | 0x200E | 0x1EB2 |
| Dashpot - Nominal | `ip_isapwm_dhp__n__pvs_av` | 0x09BC | 0x098E | 0x0AE6 | 0x0B08 | 0x0AD8 |
| AlphaN - TPS | `ip_maf_diag_1__n__pvs_av` | 0x0366 | 0x0342 | 0x0490 | 0x04B2 | 0x048C |
| AlphaN - IAT Compensation | `ip_maf_add_tia_fac__tia` | 0x1D50 | 0x1B9C | 0x1E7A | 0x1E9C | 0x1D68 |

### Limits and sensors

| Title | Siemens name | ID41 | ID59 | ID42 | ID60 | ID12 |
|---|---|---|---|---|---|---|
| Engine Speed Limiter (Hard Limiter) | `c_n_max` | 0x01CA | 0x01B0 | 0x02B5 | 0x02D2 | - |
| Engine Speed Limiter (Immediate) | `c_n_max_max` | 0x01D3 | 0x01B9 | 0x02BE | 0x02DB | - |
| Engine Speed Limiter (Hysteresis A) | `c_n_max_hys_max` | 0x01D2 | 0x01B8 | 0x02BD | 0x02DA | 0x02BA |
| Engine Speed Limiter (Hysteresis B) | `c_n_max_hys` | 0x01D1 | 0x01B7 | 0x02BC | 0x02D9 | 0x02B9 |
| Engine Speed Limiter (VSS Error) | `c_n_max_vs_diag` | 0x01CE | 0x01B4 | 0x02B9 | 0x02D6 | 0x02B6 |
| Intercept - RPM | `c_n_max_stall` | 0x01CB | 0x01B1 | 0x02B6 | 0x02D3 | 0x02B3 |
| Vehicle Speed Limit | `c_vs_max` | 0x0272 | 0x024E | 0x039A | 0x03BB | 0x0395 |
| Muffler Flap Solenoid | `ip_pvs_min_ef__n__tco` | 0x153A | 0x13AA | 0x1664 | 0x1686 | 0x1504 |
| ECT Sensor Scaling | `ip_tco__v_tco` | 0x05A6 | 0x0582 | 0x06D0 | 0x06F2 | 0x06CC |
| IAT Sensor Scaling | `ip_tia__v_tia` | 0x0578 | 0x0554 | 0x06A2 | 0x06C4 | 0x069E |
| Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Manual (new) | none | - | - | - | - | 0x1956 |
| Engine Speed Limiter (Immediate) vs Vehicle Speed - Manual (new) | none | - | - | - | - | 0x194E |
| Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Automatic (new) | none | - | - | - | - | 0x193E |
| Engine Speed Limiter (Immediate) vs Vehicle Speed - Automatic (new) | none | - | - | - | - | 0x1946 |

Title traps:

- "Max. Knock Retard" in Diolum is the no-lambda variant; the map that applies with lambda control is "Max. Knock Retard (Lambda) (new)". Rustle's "Max. Knock Retard" on ID60 sits on the latter's address, 0x266E [rr: ID60/Max. Knock Retard].
- ID12 has no `c_n_max` or `c_n_max_max`: its hard and immediate limiters are the four tables against vehicle speed. Rustle calls them "Engine Speed Limiter (MT)", "(AT)" and "(High Load)" [rr: ID12/Engine Speed Limiter (MT)].
- "MAF" and "MAF (1024 kg/hr Mode) (256x1)" are one table at one address [dio: ID60/MAF].
- Rustle's "Fuel Enrichment - Increasing TPS - Initial" on ID41 and ID60 is a duration, not the enrichment. Its knock tables per cylinder carry other cylinder numbers. Both: [software.md](software.md).

## Units and factor traps

The same bytes can show different numbers in different definitions. Never copy a displayed value between them; go through raw counts. x = raw.

| Item | Diolum | Rustle | What goes wrong |
|---|---|---|---|
| injection times ("Fuel Injection - Base", cranking) | x*349.52/65535 ms | x*0.0053 ms | Rustle reads 0.6 % low |
| percent scalings | x/256 | x*100/255 % | 0.4 % apart |
| "Fuel Injection - Base - VANOS Correction" | ms, (x-32768)*349.52/65535 | "Multiplier", (x-32768)*0.001526 | numbers differ 3.5 times; it is a time added, not a multiplier |
| "Ignition Timing - Base - VANOS Correction" | (x-128)*0.375 °CRK | "Multiplier", (x-128)*0.392 | 4.5 % apart |
| knock window start and end | x*6 °CRK | x*0.375 (+12 on End) | 16 times apart ([knock.md](knock.md)) |
| knock retard step sizes | positive | negative | sign flipped |
| "Ignition Timing - Base - ECT/IAT Compensation - Nominal" | (x-128)*0.375 | (128-x)*0.375 | sign flipped |
| the matching "Multiplicative" table | x/256 | (-x)*0.00392 | sign flipped |
| decreasing TPS detection thresholds | positive | negative | sign flipped |
| "Fuel Enleanment - Decreasing TPS" | factor x/256 | x*(-100/255) % | factor against negative percent |
| "Fuel Enrichment - Increasing TPS" | x/128 | x*4/256 | 2 times apart |
| "AlphaN - IAT Compensation" | factor x/128 | -(x-128)*200/255 % | Rustle's sign is reversed |
| "IACV - Cranking" | factor x/64 | x*100/255 % | about 4 times apart |
| "IACV - Latency" | factor x/128 | (x-128)*200/255 % | factor against percent offset |
| "MAF" on ID12 | x*0.015625 kg/h | raw x in the 16x16 view | 64 times apart; Rustle's 256x1 view is right |
| "Fuel Economy Gauge - Scaling Factor" | x/128 | x*0.007509 | 4 % apart |
| "Secondary Air Duration vs ECT (new)" | x*0.1 s | x | 10 times |
| "Misfire - Detection Min RPM (new)" | x*32 rpm | "Error Count", x | wrong unit |

Rows: [dio: ID60/*] [rr: ID60/*]; the misfire and MAF rows [dio: ID12/Misfire - Detection Min RPM (new), ID12/MAF] [rr: ID12/MAF, ID12/Misfire Detection].

On ID41 the XDF agrees with Diolum's addresses and scaling [xdf: *] [dio: ID41/*].

**Lambda view of `ip_ti_fl__n` (full load).** The table is an added fuel factor x/256. Three formulas are around:

| Formula | Raw 20 | Raw 24 | Raw 55 | Raw 69 | Raw 83 |
|---|---|---|---|---|---|
| wiki, 1-(0.0039058823*x - 0.5) | 1.42 | 1.41 | 1.29 | 1.23 | 1.18 |
| XDF, 1-(0.0039058823*x) | 0.92 | 0.91 | 0.79 | 0.73 | 0.68 |
| 1/(1 + x/256) | 0.93 | 0.91 | 0.82 | 0.79 | 0.75 |

The images hold raw 24-55 (ID41, ID59), 14-46 (ID42), 24-69 and 29-59 (ID60), 20-83 (ID12) [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3].

- The wiki formula reads 0.5 lambda too lean: zero enrichment shows 1.5, and every cell of every image would be lean [wiki: Siemens MS41#Full Load Enrichment].
- The XDF view is an approximation. It is close at small values and reads too rich at large ones, by 0.06 at raw 69 [xdf: ip_ti_fl__n (Lambda)].
- Use 1/(1 + x/256), the same as 256/(256 + x). It gives lambda only where the base map alone gives lambda 1 [assumed: no log at full load / wideband on one pull]. Worked use: [fuel.md](fuel.md).

## Flaws to look for

- A name treated as valid for a family just because the title matches.
- An ID41 (XDF) address used on another family.
- A value carried from Rustle to Diolum or back as a displayed number.
- A shared axis edited for one table.
- A limiter edit on ID12 searched for as `c_n_max`.
- A full load value entered through the wiki's lambda formula: far too much fuel.

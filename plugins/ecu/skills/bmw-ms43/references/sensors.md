# BMW MS43: sensors and sensor scalings

Contents (read only the section you need):

- How the inputs are scaled
- MAF sensor table
- MAF conversions
- Intake air temperature
- Coolant temperature
- Oil temperature
- Ambient pressure
- MAP sensor retrofit
- Rear O2 inputs and wideband signals
- Other aftermarket sensors
- Flaws to look for
- What a log shows

## How the inputs are scaled

Holds for stock 430069, MS43X001, MS42. Addresses are in the 512K image; data is little-endian.

- ADC: 0-5 V, volts = count * 0.0048828125. [wiki: Aftermarket Upgrade Sensor Data]
- Every curve has a values item and a voltage axis item. Change both when the new sensor's points do not fall on the old voltages. [wiki: Aftermarket Upgrade Sensor Data#Sensor Data Temperature]
- Internal pull-ups: 2.49 kohm on intake air temperature, 828 ohm on coolant and oil temperature. A resistance curve gives different volts per pull-up. [wiki: Aftermarket Upgrade Sensor Data#Temperature Sensors]

## MAF sensor table

The table is 256 words with **no interpolation**: the 10-bit reading is cut to 8 bits and the high and low nibbles index a 16x16 grid. One step is 19.5 mV. [wiki: Siemens MS43#MAF Sensor Scalar Adjustments]

| Software | Items (same bytes, two views) | Address | kg/h per count | Top of range |
|---|---|---|---|---|
| stock 430069 | `id_maf_tab__v_maf` (256x1), `id_maf_tab__v_maf_1__v_maf_2` (16x16) | 0x70EC6 | 0.015625 | 1024 |
| MS43X001 | same names | 0x70EC6 | 0.0625 | 4096 |
| MS42 | `id_maf_tab`, `id_maf_tab__v_maf_1__v_maf_2` | 0x497A6 | 0.015625 | 1024 |

[xdf43: id_maf_tab__v_maf, id_maf_tab__v_maf_1__v_maf_2; xdf43x: id_maf_tab__v_maf; xdf42: id_maf_tab, id_maf_tab__v_maf_1__v_maf_2]

Index = count / 4 = 16 * row + column, so row is the 16x16 y axis (0, 16, ... 240), column is 0-15, and volts = index * 5/256. [xdf43: ldp_id_maf_tab_1, ldp_id_maf_tab_2; wiki: Siemens MS43#MAF Sensor Scalar Adjustments]

- The M54B30 curve has three versions: E46 and Z3, E39, E53. They differ by 1 to 2 % (463.7, 458.5 and 453.8 kg/h at 4 V). Take the one for the fitted housing. [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E39_M54B30_EU4_LHD, MS43_MS430069_E53_M54B30_EU4]
- Stock M54B30 table tops at 1024.0 kg/h; M54B22, B25 and M52TUB28 at 777.9. [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS42_0110C6_E46_M52TUB28_EU3_LHD]
- Diagnostic window: `c_maf_min_diag`, `c_maf_max_diag` (16 bit, 0.25 kg/h). Stock max 890 on M54B30, 750 on B22, B25 and M52TUB28; min 4 on MS43. Raise the max above the new sensor's real airflow. [xdf43: c_maf_min_diag, c_maf_max_diag; bin: MS43_MS430069_E46_M54B*_EU4_LHD, MS42_0110C6_E46_M52TUB28_EU3_LHD; wiki: Audi RS4 MAF Sensor Conversion]

### Secondary air table that points at the MAF table

In the 430069 and extended load definitions `id_saf_tab__v_saf` (256x1, "secondary air") has the address 0x70EC6. That is the main MAF table, so **editing it overwrites the MAF curve**. Use the 16x16 view `id_saf_tab__v_saf_1__v_saf_2`, which points at the real secondary air table at 0x710C6. [xdf43: id_saf_tab__v_saf, id_saf_tab__v_saf_1__v_saf_2, id_maf_tab__v_maf; xdf43ext: id_saf_tab__v_saf, id_saf_tab__v_saf_1__v_saf_2]

- MS43X001 has no such fault: 0x710C6 is its MAP curve, `id_map_tab__v_saf`, in kPa. [xdf43x: id_map_tab__v_saf]
- MS42 has no secondary air table. Its two MAF views share an address on purpose. [xdf42: id_maf_tab, id_maf_tab__v_maf_1__v_maf_2]
- The other MS43 definitions (430037, 055, 056, 064, 066) place both secondary air views correctly, 0x200 after the MAF table. [xdf37: id_saf_tab__v_saf_1__v_saf_2; xdf55: id_saf_tab__v_saf_1__v_saf_2; xdf56: id_saf_tab__v_saf_1__v_saf_2; xdf64: id_saf_tab__v_saf_1__v_saf_2; xdf66: id_saf_tab__v_saf_1__v_saf_2]

### Above 1024 kg/h

The limit is in program code, not only in the table. [wiki: 2048kg h MAF Sensor Switch]

| Range | Byte at both locations (stock 4E) | Table factor |
|---|---|---|
| 2048 kg/h | 3E | 0.03125 |
| 4096 kg/h (no MS42 patchlist entry) | 2E | 0.0625 |

Locations: 430069 and 430066 0x3B4C3, 0x3B4E7; MS42 0110C6 0x75161, 0x75185. Other versions are on the wiki page. [wiki: 2048kg h MAF Sensor Switch; patch43: MAF Sensor Hack 2048kg/h, MAF Sensor Hack 4096kg/h; patch42: MAF Sensor Hack 2048kg/h]

- Rewrite the whole table through the matching definition. The same counts read 2 or 4 times higher after the patch.
- Correct the program checksum ([flashing.md](flashing.md)). [wiki: 2048kg h MAF Sensor Switch]
- Engine load still ends at 1389 mg/stk on stock code; see [load.md](load.md). [wiki: Siemens MS43#MAF Sensor Scalar Adjustments]
- MS43X001 already uses the 4096 range; do not patch it. [wiki: MS43X Changelogs; xdf43x: id_maf_tab__v_maf]

## MAF conversions

Full tables are on [wiki: Aftermarket Upgrade Sensor Data#Mass Air Flow Sensors]. kg/h at four voltages, to identify which table is in a bin:

| Sensor | 1 V | 2 V | 3 V | 4 V | Table max |
|---|---|---|---|---|---|
| BMW M54B30 (stock) | 23 | 76 | 200 | 464 | 1024 |
| BMW N52 | 11 | 65 | 254 | 697 | 1024 |
| Audi S4 0280218038, 73 mm | 0 | 57 | 190 | 508 | 1207 |
| Audi RS4 0280218067, 82 mm | 0 | 76 | 270 | 735 | 1796 |
| HPX MH95B-2600 | 43 | 226 | 660 | 1467 | 3151 |
| HPX MH95B-3000 | 53 | 264 | 742 | 1724 | 3602 |

The columns are table indexes 51, 102, 153, 204. Anything above 1024 needs the range patch or MS43X001. The HPX tables come in 2048 and 4096 versions (the 2048 one clips) and the page calls them untested. [wiki: Aftermarket Upgrade Sensor Data#Audi S4 MAF Sensor, Aftermarket Upgrade Sensor Data#Audi RS4 MAF Sensor, Aftermarket Upgrade Sensor Data#BMW M54B30 MAF Sensor, Aftermarket Upgrade Sensor Data#BMW N52 MAF Sensor, Aftermarket Upgrade Sensor Data#HPX MH95B-2600, Aftermarket Upgrade Sensor Data#HPX MH95B-3000]

Wiring
- RS4: pin 2 12 V, pin 3 ground, pin 5 signal, pin 4 needs a stable 5.00 V (tap X60003.7); pin 1 IAT is not used by the DME. The signal scales with the 5 V supply. [wiki: Audi RS4 MAF Sensor Conversion]
- HPX: needs 12 V, ground and signal. [wiki: Aftermarket Upgrade Sensor Data#HPX MH95B-2600]; adapter wiring is on [wiki: PMAS HPX MAF Sensor Conversion]

A table from a sensor page is valid only for that sensor in that housing diameter. A different tube needs trimming from logs. [assumed: mass flow reading follows duct area; confirm with fuel trims against MAF voltage, see [lambda.md](lambda.md)]

## Intake air temperature

`ip_tia__v_tia` (16 points, 8 bit, C = raw * 0.75 - 48) with axis `ldp_v_tia__tia` (8 bit, about 19.55 mV per count). Same names on MS43X001 and MS42. [xdf43: ip_tia__v_tia, ldp_v_tia__tia; xdf42: ip_tia__v_tia, ldp_v_tia__tia]

| Sensor (2.49 kohm) | 90 C | 60 C | 30 C | 0 C |
|---|---|---|---|---|
| M52/M52TU/M54 (stock) | 0.782 V | 1.662 | 3.089 | 4.341 |
| M50, Bosch 0280130026 (M50 manifold) | 0.445 V | 0.966 | 2.034 | 3.515 |
| BMW B58 TMAP (13628637900) | 0.469 V | 0.978 | 2.033 | 3.559 |

[wiki: Aftermarket Upgrade Sensor Data#BMW M52 / M52TU / M54 IAT, Aftermarket Upgrade Sensor Data#BMW M50 IAT, Aftermarket Upgrade Sensor Data#Sensor Data Temperature]

- M50 sensor with the stock curve reads about 20 C too hot (its volts are lower), so the DME applies hot-air fuel and ignition corrections to cold air. Rewrite values and axis with the 2.49 kohm column of the page (-30 to 130 C). The page voltages are already scaled from the M50 pull-up to this one. [wiki: Aftermarket Upgrade Sensor Data#BMW M50 IAT]
- B58 TMAP: temperatures stay, only the axis voltages change. [wiki: Aftermarket Upgrade Sensor Data#Sensor Data Temperature]
- HPX, RS4, M54 MAF-integrated and Bosch TMAP curves are on the same page. [wiki: Aftermarket Upgrade Sensor Data#Temperature Sensors]
- Diagnostics: `c_tia_max_diag` 138 C, `c_tia_min_diag` -38.25 C stock. [xdf43: c_tia_max_diag, c_tia_min_diag; bin: MS43_MS430069_E46_M54B30_EU4_LHD]

## Coolant temperature

| Software | Values | Axis |
|---|---|---|
| 430069, MS43X001 | `ip_tco_raw__v_tco` | `ldp_v_tco__tco` |
| MS42 | `ip_tco__v_tco` | `ldp_v_tco__tco` |

16 points, values raw * 0.75 - 48, axis 16 bit. Stock points (828 ohm): 0.283 V = 142.5 C, 1.001 = 90, 2.021 = 60, 4.497 = 0. M52, M52TU and M54 share the sensor curve. [xdf43: ip_tco_raw__v_tco, ldp_v_tco__tco; xdf42: ip_tco__v_tco; bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS42_0110C6_E46_M52TUB28_EU3_LHD; wiki: Aftermarket Upgrade Sensor Data#BMW M52 / M52TU / M54 CLT]

The radiator outlet sensor (X60004.38/.39) is a second coolant sensor, used by the thermostat and fan logic. [wiki: Siemens MS43 Pinout#X60004 - Vehicle]

## Oil temperature

`ip_toil__v_toil` (16 points, raw * 0.79607843 - 48, tops at 155 C) with `ldp_v_toil__toil` (8 bit, 0.0196 V). Stock points: 0.196 V = 155 C, 0.784 = 100.1, 2.02 = 60.3, 4.216 = 10.1, 4.490 = -0.2. Same on MS42. [xdf43: ip_toil__v_toil, ldp_v_toil__toil; xdf42: ip_toil__v_toil; bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS42_0110C6_E46_M52TUB28_EU3_LHD]

- Fault handling: `c_toil_max_diag` 135.1 C, `c_toil_min_diag` -38.45 C, substitute `c_toil_sub_diag` 144.7 C. A log stuck at 144.7 C is the substitute, not the oil. [xdf43: c_toil_max_diag, c_toil_min_diag, c_toil_sub_diag; bin: MS43_MS430069_E46_M54B30_EU4_LHD] [assumed: that the log shows the substitute follows from the item name; confirm by unplugging the sensor]
- The Bosch 0261230340 oil pressure and temperature sensor has a ready curve for this item. Pressure: bar = V * 2.5 - 1.25 on a free analog input. [wiki: Aftermarket Upgrade Sensor Data#Bosch PT Liquid Sensor 10bar 140°C (0261230340)]

## Ambient pressure

Holds for 430069 and MS43X001. The MS42 definition has no sensor table. [xdf42: c_maf_max_diag]

| Item | Sensor | Unit and factor |
|---|---|---|
| `ip_amp_raw_1__v_amp` | Motorola (early) | stock hPa, 0.082921489; MS43X001 kPa, 0.0082921489 |
| `ip_amp_raw_2__v_amp` | Infineon (later) | same |

8 points, 16 bit, axes `ldp_v_amp__amp_raw_1` and `ldp_v_amp__amp_raw_2`. The Infineon curve runs 400 hPa at 0.498 V to about 1056 hPa at 3.999 V. [xdf43: ip_amp_raw_1__v_amp, ip_amp_raw_2__v_amp, ldp_v_amp__amp_raw_1, ldp_v_amp__amp_raw_2; xdf43x: ip_amp_raw_1__v_amp; bin: MS43_MS430069_E46_M54B30_EU4_LHD]

The sensor type is detected once (threshold `c_v_var_amp`, 1.001 V) and stored in the boot sector at 0x3EEC-0x3EF1 (A5.. Motorola, 5A.. Infineon). A board with a transplanted flash or sensor keeps the old choice until that area is erased to FF by a boot mode write. [wiki: Siemens MS43#Ambient Pressure Sensor Detection; xdf43: c_v_var_amp]

## MAP sensor retrofit

### Stock 430069

No factory MAP sensor, and a retrofitted one is for logging only: it feeds no calculation. [wiki: Siemens MS43 Retrofit MAP Sensor]

- Wire: +5 V to X60004.6 (made by bridging X60004.9), ground X60004.5, signal X60004.15. [wiki: Siemens MS43 Retrofit MAP Sensor#Connection To ECU]
- Log `SAPMAFINPUTVOL` (volts) and convert with the sensor equation below. [adx43: SAPMAFINPUTVOL]
- The input has a 4.7 kohm pull-down; BMW B-series TMAP outputs need more than 20 kohm there. [wiki: Additional Analog Inputs For Logging With MS43#Additional Inputs Available Without Modification]
- The `MAPCALCULATED` channel is the DME's model, not your sensor. [adx43: MAPCALCULATED]

### MS43X001

The sensor is the load input when `c_conf_load` = 0 (1 MAF, 2 alpha-N); same wiring. [wiki: MS43X Custom Firmware#Load Acquisition; xdf43x: c_conf_load]

- Curve: `id_map_tab__v_saf` (256x1) or `id_map_tab__v_map_1__v_map_2` (16x16), same bytes at 0x710C6, 16 bit, kPa = raw * 0.0082921489, indexed like the MAF table. The wiki calls the first one `..__v_map`; the definition says `__v_saf`. [xdf43x: id_map_tab__v_saf, id_map_tab__v_map_1__v_map_2; wiki: MS43X Custom Firmware#Sensor Definitions]
- The shipped curve is the Bosch 0261230119 (300 kPa) table. [bin: MS43_MS43X001_E46_M54B30_EU4_LHD; wiki: Aftermarket Upgrade Sensor Data#Bosch MAP Sensor 20-300kPa (0261230119)]
- Fault window `c_map_min_diag` 8.0 kPa, `c_map_max_diag` 220.9 kPa. Above the max the DME sets the load sensor fault and drops to alpha-N: raise it above the highest boost target and overshoot. Keep `c_abc_inc_load` above 0 or the fallback never happens. [wiki: MS43X Custom Firmware#Sensor Diagnostics; xdf43x: c_map_max_diag, c_map_min_diag, c_abc_inc_load; bin: MS43_MS43X001_E46_M54B30_EU4_LHD]
- VE axes and boost tables must cover the new range: [ms43x.md](ms43x.md), [forced-induction.md](forced-induction.md).

### Sensor equations

kPa from volts. [wiki: Aftermarket Upgrade Sensor Data#Pressure Sensors]

| Sensor | Range | kPa = | Use |
|---|---|---|---|
| Bosch 0261230119 | 20-300 | V * 65.88 - 6.35 | MAP, hose mounted |
| Bosch 0281002177 (TMAP) | 20-260 | V * 53.93 - 1.57 | MAP or boost |
| Bosch 0281006059 (TMAP) | 50-400 | V * 87.5 + 6.25 | boost only, no vacuum |
| BMW 13628637900 (TMAP) | 20-250 | V * 57.5 - 8.75 | B58/S58 manifolds |
| BMW 13628637897 (TMAP) | 25-425 | V * 87.5 + 6.25 | B38/B48 |
| BMW 13628570936 | 60-500 | V * 114.29 - 14.29 | exhaust pressure |

Do not paste the page's 16x16 block for 13628637897: it is identical to the 250 kPa sensor's block and reads about a third low at the top. Build the table from the equation. [wiki: Aftermarket Upgrade Sensor Data#BMW TMAP Sensor 25-425kPa (13628637897)]

## Rear O2 inputs and wideband signals

Holds for MS43 and MS42 (X60002 pins 16 and 18); MS43X001 as analog channels.

The post-cat inputs take any 0-5 V signal. Free them with `c_conf_cat` = 1, on MS43X001 better 6 (forced). That is right for every M54 and M52TU with its two pre-cat sensors. Use 0, or 5, only if the exhaust was rebuilt to one pre-cat sensor, see [lambda.md](lambda.md#sensor-layout-switch). Also set `c_abc_inc_vls_down` = 0, `c_abc_inc_vls_down_t` = 0, then clear variant adaptations. [wiki: Additional Analog Inputs For Logging With MS43#Additional Inputs Available With Software Modification; xdf43: c_conf_cat, c_abc_inc_vls_down, c_abc_inc_vls_down_t]

- Signal X60002.16 / .18, sensor ground .22 / .24. Never ground on the heater pins .7 / .19. [wiki: Use Rear O2 Inputs For Analog Sensors]
- Stock `c_conf_cat` is 4 on M54 (learns post-cat presence) and 3 on M52TUB28 MS42. [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS42_0110C6_E46_M52TUB28_EU3_LHD]
- **MS42: log only bank 1 (X60002.16).** The v1.7 packet has 69 data bytes, and `VOLTAGEDLS2` takes bytes 68 and 69. Byte 69 is the checksum, so the low byte is noise of up to 1.25 V. Bank 2 (.18) cannot carry a logged sensor. The MS43 v2.9 log has room for both. [adx42: VOLTAGEDLS1, VOLTAGEDLS2; adx43: VOLTAGEDLS2; patch42: DS2 Logging Feature Enhancement]
- Stock logs read volts as raw * 0.00488 (`VOLTAGEDLS1`, on MS43 also `VOLTAGEDLS2`); MS43X001 as raw * 0.01953125, a coarser step: about 0.04 AFR on a 2 AFR/V signal. [adx43: VOLTAGEDLS1, VOLTAGEDLS2; adx43x: LSDOWNINPUT1, LSDOWNINPUT2]
- The DME does not close the loop on this signal; pre-cat narrowbands still do. See [lambda.md](lambda.md).

Factory output scalings, V = volts at the DME pin [wiki: Aftermarket Upgrade Sensor Data#Wideband O2 Sensors]

| Controller | AFR | Lambda |
|---|---|---|
| 14point7 Spartan 2 | V * 2 + 10 | V * 0.136 + 0.68 |
| AEM UEGO X | V * 2.375 + 7.3125 | V * 0.1621 + 0.499 |
| Innovate MTX-L (default) | V * 3.01 + 7.35 | V * 0.2 + 0.5 |

Check the controller's own setting; outputs are programmable on some. Compare gauge and log at two points to find ground offset.

## Other aftermarket sensors

- Flex fuel (MS43X001 only): `ip_ff__v_ff` turns sensor volts into blend percentage, input X60002.2; limits `c_ff_v_min_diag`, `c_ff_v_max_diag`. Details in [ms43x-features.md](ms43x-features.md). [xdf43x: ip_ff__v_ff, c_ff_v_min_diag, c_ff_v_max_diag; wiki: MS43X Custom Firmware#Flex Fuel]
- Fuel pressure, logging only: VAG 06E906051E kPa = V * 247 - 111.5. BMW 13537622231 is 0.5 V = 100 kPa, 4.5 V = 1100 kPa, so kPa = V * 250 - 25 (the page leaves the equation blank). [wiki: Aftermarket Upgrade Sensor Data#VAG Fuel Pressure Sensor 1-10bar (06E906051E), Aftermarket Upgrade Sensor Data#BMW Fuel Pressure Sensor 1-11bar (13537622231)]
- Connector part numbers and pinouts for all of the above are on the same page. [wiki: Aftermarket Upgrade Sensor Data]

## Flaws to look for

- MAF table rescaled through the wrong factor: values exactly 2x or 4x off, or range bytes patched but table left stock (or the reverse).
- Range patch without a program checksum fix.
- `c_maf_max_diag` still 750 or 890 with a larger sensor.
- MAF curve that looks like secondary air data on 430069: someone edited `id_saf_tab__v_saf`, which is the MAF table. [xdf43: id_saf_tab__v_saf]
- MS42 wideband wired to bank 2: the logged value jumps by up to 1.25 V with a steady gauge. Move it to bank 1.
- MAF table with steps or a dip: it is not interpolated, so each bad cell is a fuel step at that voltage.
- IAT values changed without the axis, or M50 sensor on a stock curve.
- MS43X001: `c_map_max_diag` left at 220.9 kPa on a build that boosts past it; MAP curve not matching the fitted sensor (key-on reading should equal ambient).
- 425 kPa TMAP loaded with the copied 250 kPa table.
- Post-cat inputs reused but diagnostics left on.

## What a log shows

- Engine off, key on: MAF about 0 kg/h; coolant, oil and intake temperature equal on a cold engine; MAP (MS43X001 `MAP`) equal to ambient (`AMP`). [adx43x: MAP, AMP]
- MAF channel pinned at a round value (1024, 2048): clipped range. Compare with `c_maf_max_diag` for the fault. [adx43: MAF]
- Fuel trim error that changes with MAF voltage and not with rpm points at the MAF curve. [wiki: Siemens MS43#MAF Sensor Scalar Adjustments]
- Stock ambient pressure channel `HPA` should match local pressure. [adx43: HPA]

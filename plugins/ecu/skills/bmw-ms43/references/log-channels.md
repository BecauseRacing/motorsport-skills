# BMW MS43: log channels

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Which definition
- Differences between the three
- Engine, load and air
- Fuel and lambda
- Ignition and knock
- VANOS, torque and idle
- Temperatures, voltages and vehicle
- Analog inputs
- State bits
- History tables and helper channels
- Flaws to look for

## Which definition

| Short name here | File | Software |
| --- | --- | --- |
| v2.9 | MS43 Extended Log v2.9, M54B22, B25 or B30 | stock 430069 with the logging patch |
| X001 | MS43X001 Logging, 1.0.0 | MS43X001 |
| v1.7 | MS42 Extended Log v1.7, M52TUB25 or TUB28 | MS42 0110C6 with the logging patch |

[adx43: *; adx43x: *; adx42: *; wiki: Logger Definition Files]

In the tables the first three columns are ADX value ids; "-" means not in that file. A CSV header may carry the id or the longer title. Map names are for stock 430069 unless the cell says X001 or MS42. How to connect and record: [logging.md](logging.md).

## Differences between the three

| Point | v2.9 | X001 | v1.7 |
| --- | --- | --- | --- |
| Load resolution and factor | 0.021194781 mg/stk | 0.04239, byte order also differs | 0.021194781 |
| Manifold pressure | `MAPCALCULATED` in hPa, model | `MAP` in kPa, sensor or model | `MAPCALCULATED` in hPa |
| Ambient pressure | `HPA` in hPa | `AMP` in kPa | `HPA` in hPa |
| Pedal and throttle step | 0.0018 deg | 0.47 deg | 0.0018 deg |
| Short-term trim step | 0.0015 % | 0.39 % | 0.0015 % |
| Long-term trim | not logged | logged, both kinds | not logged |
| Knock correction per cylinder | not logged; noise levels of cylinders 3 and 4 instead | `IGAKNK1` to `IGAKNK6` | `ovigaknk1` to `ovigaknk6` |
| Gear, battery voltage | `GEAR`, `BATTERYVOLTAGE` | `GEAR`, `VB` | neither |
| Cam overlap map | `ACTIVEVALVEOVE` (VO) | `ACTIVEVE` (VE) | `ACTIVEVALVEOVE` (VO) |

[adx43: LOADMG/STK, MAPCALCULATED, HPA, TPS, LAMBDA1%, KNOCK1VOLT, GEAR, BATTERYVOLTAGE, ACTIVEVALVEOVE; adx43x: MAFMES, MAP, AMP, TPS, LAM1, TIADFAC1, TIADADD1, IGAKNK1, GEAR, VB, ACTIVEVE; adx42: LOADMG/STK, MAPCALCULATED, HPA, ovigaknk1, ACTIVEVALVEOVE]

- X001 load values use a different factor. A v2.9 factor applied to them gives half. The v2.9 Extended_Load file uses 0.04239 too. [assumed: read in the ADX files / compare idle load with a stock log]
- Fine pedal steps matter for tip-in detection: with 0.47 deg steps, rate of change on X001 is noisier.

## Engine, load and air

| v2.9 | X001 | v1.7 | Unit | Meaning | Map or limit it belongs to |
| --- | --- | --- | --- | --- | --- |
| `RPM` | `N` | `RPM` | rpm | engine speed | rpm axis of most maps; limiter `id_n_max_mt__gear`, `id_n_max_at__gear` (MS42 `id_n_max_mt__nvs`, `id_n_max_at__nvs`) |
| `MAF` | `MAF` | `MAF` | kg/h | air flow | `id_maf_tab__v_maf` (MS42 `id_maf_tab`), `c_maf_max_diag` |
| `LOADMG/STK` | `MAFMES` | `LOADMG/STK` | mg/stk | measured load | input of the three loads below; `ip_maf_ign_crlc__n__maf_mes`, `ip_vol_im__n__maf_mes` |
| `ENGINELOADTI` | `MAFTI` | `ENGINELOADTI` | mg/stk | injection load | load axis of `ip_ti_tco_2_pl_ivvt_1__n__maf`, `ip_tib__n__maf` |
| `ENGINELOADIGA` | `MAFIGA` | `ENGINELOADIGA` | mg/stk | ignition load | `ip_iga_ron_98_pl_ivvt__n__maf`, `ip_iga_ron_91_pl_ivvt__n__maf`; X001 `ip_iga_ron98_pl__n__maf`; `c_maf_iga_hys`, `c_maf_iga_pas` |
| `ENGINELOADIVVT` | `MAFIVVT` | `ENGINELOADIVVT` | mg/stk | VANOS load | cam setpoints `ip_cam_sp_tco_2_in_pl__n__maf_iv` (MS42 `ip_cam_sp_tco_2_in_pl__n__maf_ivvt`; X001 `ip_cam_sp_ron98_in_pl__n__maf_ivvt`) |
| `ENGINELOADMMV` | `MAFMMV` | `ENGINELOADMMV` | mg/stk | moving mean of load | overrun cut delay `ip_t_puc_deacc_1__n__maf_mmv` and other `maf_mmv` items |
| `MAPCALCULATED` | `MAP` | `MAPCALCULATED` | hPa / kPa | manifold pressure | stock: result of `ip_maf_vo_1__map__n` to 8. X001: MAP axis `ldpm_ve_map`, `c_map_max_diag` |
| - | `MAPREQ` | - | kPa | boost target | `ip_bc_map_req_ron98__gear__n` |
| `HPA` | `AMP` | `HPA` | hPa / kPa | ambient pressure | altitude corrections |
| `TPS` | `TPS` | `TPS` | deg | throttle angle | `ip_maf_1_diag__n__tps_av` (failsafe load) |
| `ACCELERATORPED` | `PVS` | `ACCELERATORPED` | deg | pedal | `ip_tqi_pvs__n__pvs`, wall film `ip_ti_pvs__pvs__n` |
| `ACTIVEVALVEOVE` | - | `ACTIVEVALVEOVE` | 1 to 8 | VO table in use, fractional: 4.25 = 75 % table 4, 25 % table 5 | `ip_nr_ip_maf__vo`, `ip_maf_vo_1__map__n` to 8 |
| - | `ACTIVEVE` | - | 1 to 8 | VE table in use, fractional as above | `ip_nr_ip_ve__vo`, `ip_map_ve_1__map__n` to 8 |

[adx43: RPM, MAF, LOADMG/STK, ENGINELOADTI, ENGINELOADIGA, ENGINELOADIVVT, ENGINELOADMMV, MAPCALCULATED, HPA, TPS, ACCELERATORPED, ACTIVEVALVEOVE; adx43x: N, MAF, MAFMES, MAFTI, MAFIGA, MAFIVVT, MAFMMV, MAP, MAPREQ, AMP, TPS, PVS, ACTIVEVE; adx42: RPM, MAF, LOADMG/STK, ENGINELOADTI, ENGINELOADIGA, ENGINELOADIVVT, ENGINELOADMMV, MAPCALCULATED, HPA, TPS, ACCELERATORPED, ACTIVEVALVEOVE]

[xdf43: id_n_max_mt__gear, id_maf_tab__v_maf, ip_ti_tco_2_pl_ivvt_1__n__maf, ip_iga_ron_98_pl_ivvt__n__maf, ip_cam_sp_tco_2_in_pl__n__maf_iv, ip_t_puc_deacc_1__n__maf_mmv, ip_tqi_pvs__n__pvs, ip_nr_ip_maf__vo; xdf43x: ip_iga_ron98_pl__n__maf, ip_cam_sp_ron98_in_pl__n__maf_ivvt, ip_map_ve_1__map__n, ip_nr_ip_ve__vo, ldpm_ve_map, ip_bc_map_req_ron98__gear__n; xdf42: id_maf_tab, id_n_max_mt__nvs, ip_cam_sp_tco_2_in_pl__n__maf_ivvt]

Loads differ in transients. Bin a log on the load that addresses the map being corrected. See [load.md](load.md#the-four-load-signals).

## Fuel and lambda

| v2.9 | X001 | v1.7 | Unit | Meaning | Map or limit it belongs to |
| --- | --- | --- | --- | --- | --- |
| `FUELPULSE1`, `FUELPULSE2` | `TIBANK1`, `TIBANK2` | `FUELPULSE1`, `FUELPULSE2` | ms | injection time bank 1, 2 | stock `ip_ti_tco_2_pl_ivvt_1__n__maf`, `ip_ti_tco_2_pl_ivvt_2__n__maf`; dead time `ip_ti_add_dly__vb`, floor `c_ti_min_iv` |
| `FUELPULSEAVG` | `TIAVG` | `FUELPULSEAVG` | ms | mean of the banks | computed by the ADX |
| `DUTYCYCLE%` | `INJDC` | `DUTYCYCLE%` | % | injector duty, computed from time and rpm | injector headroom |
| `LAMBDA1%`, `LAMBDA2%` | `LAM1`, `LAM2` | `LAMBDA1%`, `LAMBDA2%`, `LAMBDAAVG%` | % | short-term integrator; positive adds fuel | `c_lam_min`, `c_lam_max` |
| - | `TIADFAC1`, `TIADFAC2` | - | % | long-term multiplicative | `c_ti_ad_fac_min`, `c_ti_ad_fac_max` |
| - | `TIADADD1`, `TIADADD2` | - | ms | long-term additive | `c_ti_ad_add_min`, `c_ti_ad_add_max` |
| - | `AFTARGET` | - | AFR | commanded mixture | `ip_af_target_ron98__maf__n`, `ip_af_target_e85__maf__n` |
| - | `FFBLEND` | - | % | ethanol blend | `ip_ff__v_ff` |

[adx43: FUELPULSE1, FUELPULSE2, FUELPULSEAVG, DUTYCYCLE%, LAMBDA1%, LAMBDA2%; adx43x: TIBANK1, TIBANK2, TIAVG, INJDC, LAM1, LAM2, TIADFAC1, TIADFAC2, TIADADD1, TIADADD2, AFTARGET, FFBLEND; adx42: FUELPULSE1, DUTYCYCLE%, LAMBDA1%, LAMBDAAVG%]

[xdf43: ip_ti_add_dly__vb, c_ti_min_iv, c_lam_min, c_lam_max, c_ti_ad_fac_min, c_ti_ad_add_min; xdf43x: ip_af_target_ron98__maf__n, ip_af_target_e85__maf__n, ip_ff__v_ff; wiki: Siemens MS43#Lambda Regulation]

- Duty in the ADX is `ti x rpm / 1200` for this four-stroke: one injection per two revolutions. [adx43x: INJDC]
- **Unsettled: the scale of MS42 logged injection time.** The v1.7 ADX uses 0.00533 ms per count, the MS42 XDF 0.004 ms for the injection maps. If the XDF is right, logged time and duty read a third too high. For the XDF speaks that `c_ti_min_iv` is 0.624 ms in the M52TUB25 and M54B25 files only with 0.004 on MS42. Until measured, compare MS42 pulses with each other, not with the map in ms. MS43 uses 0.00533 in both. [adx42: FUELPULSE1; xdf42: ip_ti_tco_2_pl_ivvt_1__n__maf, c_ti_min_iv; xdf43: ip_ti_tco_2_pl_ivvt_1__n__maf, c_ti_min_iv; bin: MS42_0110C6_E46_M52TUB25_EU3_LHD, MS43_MS430069_E46_M54B25_EU4_LHD] [assumed: only compared / measure the pulse at idle with a scope]
- `TIADADD1` uses 0.004 ms per count, like `c_ti_ad_add_max`, while injection time uses 0.00533. The true value may be a third larger, see [lambda.md](lambda.md). [adx43x: TIADADD1, TIBANK1; xdf43x: c_ti_ad_add_max]
- The stock files log no commanded lambda. Target comes from the tune or from what you want at that load. See [lambda.md](lambda.md).
- `AFTARGET` is an AFR number. Divide by the stoich value the calibration uses (14.7 petrol, 9.8 E85 in the X001 B30 image) to get lambda. Where it differs from stoich, narrowband control is off and `LAM1`, `LAM2` say nothing about the mixture. [adx43x: AFTARGET; xdf43x: ip_af_target_ron98__maf__n; xdf43x: c_af_stoich_ron98, c_af_stoich_e85; bin: MS43_MS43X001_E46_M54B30_EU4_LHD]

## Ignition and knock

| v2.9 | X001 | v1.7 | Unit | Meaning | Map or limit it belongs to |
| --- | --- | --- | --- | --- | --- |
| `IGNITION1` to `IGNITION6` | `IGA1` to `IGA6` | `IGNITION1` to `IGNITION6` | deg CRK | final angle per cylinder | `ip_iga_ron_98_pl_ivvt__n__maf`; X001 `ip_iga_ron98_pl__n__maf` |
| `IGNITIONAVG` | `IGAAVG` | `IGNITIONAVG` | deg CRK | mean of six | computed |
| - | `IGAKNK1` to `IGAKNK6`, `IGAKNKAVG` | `ovigaknk1` to `ovigaknk6`, `ovigaknkavg` | deg CRK | knock correction per cylinder, 0.375 deg steps, retard is negative | `c_iga_knk_ad_max` |
| `KNOCK1VOLT`, `KNOCK2VOLT` | - | - | V | averaged noise levels `nl_2` and `nl_5`: cylinder 3 and cylinder 4 only, see below | detection threshold factors such as `ip_fac_knk_0__n__maf` |
| `RONADFACTOR` | `RONADFAC` | `RONADFACTOR` | see below | octane adaptation between RON98 and RON91 maps | `ip_fac_ron_ad_max__tia__tco` |

[adx43: IGNITION1, IGNITION6, IGNITIONAVG, KNOCK1VOLT, KNOCK2VOLT, RONADFACTOR; adx43x: IGA1, IGA6, IGAAVG, IGAKNK1, IGAKNK6, IGAKNKAVG, RONADFAC; adx42: IGNITION1, ovigaknk1, ovigaknk6, ovigaknkavg, RONADFACTOR; xdf43: c_iga_knk_ad_max, ip_fac_knk_0__n__maf, ip_fac_ron_ad_max__tia__tco]

- `KNOCK1VOLT` is `nl_2` and `KNOCK2VOLT` is `nl_5` in the ADX. The wiki numbers the noise levels per cylinder `nl_0` to `nl_5`; in firing order 1-5-3-6-2-4 these are cylinders 3 and 4. They are not sensor voltages and show nothing about the other four. [adx43: KNOCK1VOLT, KNOCK2VOLT; wiki: Siemens MS43#Knock Detection] [assumed: same index order as the per-cylinder items / log both while one coil or injector of cylinder 3 is off] More in [ignition.md](ignition.md#knock-retard).
- `RONADFACTOR` scales to 0 to 100. `RONADFAC` scales to 0 to 1 although its unit says %. [adx43: RONADFACTOR; adx43x: RONADFAC]
- 0 means the RON98 map, a high value the RON91 map: `ip_fac_ron_ad_max__tia__tco` is described as the most the factor may reach before the ECU is fully on RON91. [xdf43: ip_fac_ron_ad_max__tia__tco] [assumed: which end is which / compare the logged angle with both maps at a steady point]
- Knock correction is 0 with no knock and negative when timing is pulled: its limit `c_iga_knk_ad_max` is -12 (M52TUB28 -10.5). [adx43x: IGAKNK1; xdf43x: c_iga_knk_ad_max; bin: MS43_MS43X001_E46_M54B30_EU4_LHD, MS42_0110C6_E46_M52TUB28_EU3_LHD] [assumed: sign taken from the limit / log a warm cruise, all six should read 0]
- The wiki reports small retard on stock engines even on RON99. [wiki: Siemens MS43#Fuel Octane Adaptation]

## VANOS, torque and idle

| v2.9 | X001 | v1.7 | Unit | Meaning | Map or limit it belongs to |
| --- | --- | --- | --- | --- | --- |
| `VANOSINTAKE` | `CAMAVIN` | `VANOSINTAKE` | deg CRK | intake cam angle | `ip_cam_sp_*` intake setpoints |
| `VANOSEXHAUST` | `CAMAVEX` | `VANOSEXHAUST` | deg CRK | exhaust cam angle, reads negative | `ip_cam_sp_*` exhaust setpoints |
| `ENGINETORQUE` | `TQITQR` | `ENGINETORQUE` | Nm | torque the ECU indexes, not measured | `ip_tqi_maf__n__maf` |
| `IDLEDUTY%` | `ISAPWMIS` | `IDLEDUTY%` | % | idle valve duty | `ip_isapwm_*` |
| `IDLEACTUATOR%` | `ISAPWMISA` | `IDLEACTUATOR%` | % | idle valve duty, actuator side | `ip_isapwm_*` |
| - | `BCDC` | - | % | boost solenoid duty | `c_conf_bc`, `ip_bc_pwm_pilot__map_req__n` |

[adx43: VANOSINTAKE, VANOSEXHAUST, ENGINETORQUE, IDLEDUTY%, IDLEACTUATOR%; adx43x: CAMAVIN, CAMAVEX, TQITQR, ISAPWMIS, ISAPWMISA, BCDC; adx42: VANOSINTAKE, VANOSEXHAUST, ENGINETORQUE, IDLEDUTY%; xdf43: ip_tqi_maf__n__maf; xdf43x: c_conf_bc, ip_bc_pwm_pilot__map_req__n]

Intake is logged as 0.375 x raw + 60, exhaust as -0.375 x raw - 60. Compare them with the setpoint map of the same cam. See [vanos.md](vanos.md). [adx43: VANOSINTAKE, VANOSEXHAUST]

## Temperatures, voltages and vehicle

| v2.9 | X001 | v1.7 | Unit | Meaning | Map or limit it belongs to |
| --- | --- | --- | --- | --- | --- |
| `INTAKEAIRTEMP` | `TIA` | `INTAKEAIRTEMP` | C | intake air | `ip_fac_tia_tco__tco__tia`, `ip_maf_add_tia_fac__tia` |
| `COOLANTTEMP` | `TCO` | `COOLANTTEMP` | C | engine coolant | `ip_maf_tco_cor__tco`, `c_tco_ti_ad_min` |
| `COOLANTTEMPEX` | `TCOEX` | `COOLANTTEMPEX` | C | radiator outlet | `c_tco_ex_max_ect` |
| `OILTEMP` | `TOIL` | `OILTEMP` | C | oil; 144.7 is the substitute value | `c_toil_sub_diag` |
| `BATTERYVOLTAGE` | `VB` | - | V | battery | `ip_ti_add_dly__vb` |
| `VOLTIGNITIONKE` | - | `VOLTIGNITIONKE` | V | ignition key terminal | supply check |
| `ENGINECOOLINGF` | - | `ENGINECOOLINGF` | % | electric fan duty | fan control |
| `GEAR` | `GEAR` | - | - | gear calculated by the ECU; X001: take the whole number | `id_n_max_mt__gear`, gear-dependent items |
| `VEHICLESPEED` | `VS` | `VEHICLESPEED` | km/h | road speed | speed limits such as `c_vs_max_at_1` |

[adx43: INTAKEAIRTEMP, COOLANTTEMP, COOLANTTEMPEX, OILTEMP, BATTERYVOLTAGE, VOLTIGNITIONKE, ENGINECOOLINGF, GEAR, VEHICLESPEED; adx43x: TIA, TCO, TCOEX, TOIL, VB, GEAR, VS; adx42: INTAKEAIRTEMP, VOLTIGNITIONKE, ENGINECOOLINGF, VEHICLESPEED]

[xdf43: ip_fac_tia_tco__tco__tia, ip_maf_add_tia_fac__tia, ip_maf_tco_cor__tco, c_tco_ex_max_ect, c_toil_sub_diag, c_vs_max_at_1; bin: MS43_MS430069_E46_M54B30_EU4_LHD]

X001 `GEAR` is the byte divided by 32. The low bits belong to rpm, so third gear reads 3.0 to 3.97. [adx43x: GEAR, N]

## Analog inputs

Raw pin voltages. v2.9 and v1.7 use 0.00488 V per count, X001 0.01953125 V.

| v2.9 | X001 | v1.7 | Pin | Input |
| --- | --- | --- | --- | --- |
| `VOLTAGEDLS1`, `VOLTAGEDLS2` | `LSDOWNINPUT1`, `LSDOWNINPUT2` | `VOLTAGEDLS1`, `VOLTAGEDLS2` | X60002.16, .18 | rear O2 bank 1, 2. On v1.7 only bank 1 is usable |
| `DTMLINPUTVOLTA` | `DTMLINPUT` | - | X60004.20 | tank leak diagnosis signal. The logging article says X60003.51, in the pinout the DMTL heater output |
| `SAPMAFINPUTVOL` | - | - | X60004.15 | secondary air MAF; MAP sensor on X001 |
| `FUELCAPVOLTAGE` | `FUCINPUT` | - | X60004.34 | fuel cap switch |
| `VEGTUP1` | - | - | X60002.02 | EGT pre-cat bank 1; flex sensor on X001 |
| `VEGTUP2` | `TEGUPINPUT2` | - | X60002.05 | EGT pre-cat bank 2 |
| `VEGTDOWN2` | `TEGDOWNINPUT2` | - | X60002.17 | EGT post-cat bank 2 |

[adx43: VOLTAGEDLS1, DTMLINPUTVOLTA, SAPMAFINPUTVOL, FUELCAPVOLTAGE, VEGTUP1, VEGTUP2, VEGTDOWN2; adx43x: LSDOWNINPUT1, DTMLINPUT, FUCINPUT, TEGUPINPUT2, TEGDOWNINPUT2; adx42: VOLTAGEDLS1; wiki: Additional Analog Inputs For Logging With MS43, Siemens MS43 Pinout; wiki: MS43X Custom Firmware#Designated I/O]

Two packet errors in the files:

- v1.7: `VOLTAGEDLS2` is 2 bytes starting at the last byte of the 69-byte packet, so it takes in the checksum. Do not use it, and put a single wideband on bank 1. [adx42: VOLTAGEDLS2] [assumed: offsets 68 to 69 read from both v1.7 files / log a known voltage on pin 18]
- v2.5 and before: `DTMLINPUTVOLTA` and `FUELCAPVOLTAGE` lie past the stated 72-byte packet. [assumed: the reply header gives 76 bytes and the packet size 72 / check that the two columns follow their pins]

The older v2.5-and-before MS43 files have no EGT channels. Wiring and set-up: [logging.md](logging.md#wideband-and-analog-inputs).

## State bits

v1.7 uses the same ids as v2.9.

| State | v2.9 and v1.7 | X001 |
| --- | --- | --- |
| Engine start, idle | `FD2C.5`, `FD2C.6IDLE` | `STSTATE`, `ISSTATE` |
| Part load, full load | `FD2C.7PARTLOAD`, `FD42.2` | `PLSTATE`, `FLSTATE` |
| Trailing throttle, overrun fuel cut | `FD2C.8`, `FD2C.9` | `PUSTATE`, `PUCSTATE` |
| Brake, brake test switch, clutch | `BRAKELIGHTSWIT`, `BRAKELIGHTTEST`, `CLUTCHSWITCH` | `BLSSTATE`, `BTSSTATE`, `CSSTATE` |
| Cruise, A/C compressor | `CRU_MAIN_SWI`, `AIRCONCOMPRESS` | `CRUSWISTATE`, `ACCINSTATE` |
| Automatic in gear | `CHECKFORATATDR` | `DRISTATE` |
| Catalyst heating, warm-up | `FD96.5`, - | `CHSTATE`, `WUPSTATE` |
| Closed-loop control bank 1, 2 | `LAMBDACONTROL1`, `LAMBDACONTROL2` | `LAMCTRL1`, `LAMCTRL2` |
| Misfire, cylinder cut | - | `MISSTATE`, `MISSTATEOFFIV` |
| VANOS | `VANOSPASSIVE`, `VANOSREADY`, `VANOSACTIVE` | the same and `VANOSLIMPHOME` |
| Fuel pump, exhaust flap, intake flap | `FDC8.5`, `FD1C4&FDC8.6`, `DISA` | `EFPRLYSTATE`, `EFSTATE`, `VIMSTATE` |
| Check engine, EML, overheat lamp | `CHECKENGINELIG`, `EMLLIGHT`, `lv_teng_state` | `MILSTATE`, `EMLSTATE`, `TENGSTATE` |
| Torque intervention | `STATE_TQ_INTV`, `tqi_etcu_can` | `TQINTVASR`, `TQINTVMSR`, `TQINTVLIMIT`, `TQINTVGEAR`, `TQINTVAMT` |
| Flex fuel limp, overboost | - | `FFERRSTATE`, `OBPROTSTATE` |

`ms43_log.py` takes the full load bit as the sign of full load enrichment. Without it, it falls back on the pedal or throttle: keep the bit in a CSV export.

[adx43: FD2C.5, FD2C.9, FD42.2, CHECKFORATATDR, FD96.5, LAMBDACONTROL1, VANOSACTIVE, FDC8.5, DISA, STATE_TQ_INTV; adx43x: STSTATE, PUCSTATE, DRISTATE, WUPSTATE, MISSTATE, VANOSLIMPHOME, VIMSTATE, TQINTVASR, OBPROTSTATE; adx42: FD2C.5, FD2C.9, DISA]

Stock files also carry heater bits for four O2 sensors (`UP_1` to `DOWN_2`), secondary air, evaporation and tank leak outputs, steering wheel buttons (`MSWBIT0` to `MSWBIT7`), CAN status and segment adaptation (`lv_seg_ad_stat`). [adx43: UP_1, DOWN_2, MSWBIT0, MSWBIT7, lv_seg_ad_stat]

## History tables and helper channels

TunerPro history tables collect a channel over two axes while logging.

| Collects, over | v2.9, v1.7 | X001 | Use |
| --- | --- | --- | --- |
| Air flow, throttle x rpm | `MAFHISTORY` | `MAFHISTORY` | air flow seen at each throttle point |
| Load, throttle x rpm | `ENGINELOAD8X8`, `ENGINELOAD16X1` | `MAFHISTORY8`, `MAFHISTORY16` | v2.9 names `ip_maf_sub_mon` and `ip_maf_1_diag__n__tps_av` |
| Average ignition angle, ignition load x rpm | `IGNITIONADVANC` | `IGAAVGHISTORY` | ignition maps |
| Knock retard, ignition load x rpm | `KNOCKRETARD` (v1.7 only) | none | ignition maps |
| Cam angles, part-load VANOS load x rpm | `VANOSINHIST`, `VANOSEXHIST` | `CAMINHISTORY`, `CAMEXHISTORY` | cam setpoint maps |
| Injection time, injection load x rpm | `INJECTIONAVG`, `INJPWBANK1`, `INJPWBANK2`, `INJECTIONIDLE` | `TIAVGHISTORY`, `TI1HISTORY`, `TI2HISTORY`, `TIIDLEHISTORY` | fuel maps |
| Injection time, rpm x pedal | `ALPHANINJ` | none | wall film `ip_ti_pvs__pvs__n` |
| Trims, injection load x rpm | `LAMBDA1`, `LAMBDA2`; v1.7 also `LAMBDAIDLE` | none | MAF curve and fuel maps |
| Load, rpm x manifold pressure | `LOADVO1` to `LOADVO8` | none | VO tables |
| Bank 1 short-term trim, rpm x MAP | none | `VECORR1` to `VECORR8` | VE tables |

[adx43: *; adx43x: *; adx42: *]

History axes differ between the v2.9 engine files, for example B25 against B30. Take the file for the engine. [assumed: compared those two / open the tables in TunerPro]

Helper channels such as `IDLELOAD`, `PARTLOAD`, `FULLLOAD`, `MAPVO1`, `MAPVE1` and `LUTVE1` only feed these tables: they are the value while a state bit or table number matches. Ignore them in a CSV. `ms43_log.py` does not decode the lookup-based ones from `.xdl`.

## Flaws to look for

- Columns matched by position, or by a title from another ADX version.
- `MAPCALCULATED` taken for a sensor on stock software. It is a model.
- X001 `MAP` in MAF mode taken for the sensor reading. It is calculated there too. [xdf43x: c_conf_load]
- `RONADFAC` compared with `RONADFACTOR` without the factor of 100.
- Bank 2 never looked at: the `VECORR` tables and a single wideband both show one bank only.
- Average timing watched instead of the six cylinders.

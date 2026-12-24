# BMW MS45: log channels

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- How to read the tables
- Engine, load and air
- Fuel and lambda
- AFR channels on MS45.0 and MS45.1
- Ignition and knock
- VANOS
- Temperatures, voltages and vehicle
- Channels without a sensor behind them
- Where ADX and XDF disagree
- What one byte hides
- Checks between channels
- Not in the log
- Flaws to look for

## How to read the tables

Holds for MS45.0 and MS45.1. Both ADX files define the same 35 values with the same scalings. [adx: *] How the packet is requested: [logging.md](logging.md).

- "Id" is the ADX value id; a CSV header may carry the id or the title. "Local" is the identifier the ADX asks the DME for, one per value.
- "At" is the byte position in the data, then 1 or 2 bytes. Two-byte values are high byte first. [adx: *]
- The step is the value of one count. The range is what the bytes can hold, not what the sensor can read.
- The quantity behind an identifier comes from the ADX title alone. The scaling was compared with the XDF items of the same quantity. Nothing was compared with a car.

## Engine, load and air

| Id | Title | Local | At | Scaling | Step | Range | Map or limit it belongs to |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `ENGINESPEED` | Engine Speed | 4111 | 8, 1 | 32 x | 32 rpm | 0 to 8160 | rpm axis of every map; `id_n_max_mt`, `id_n_max_at` |
| `LOAD(MG/STK)` | Load (mg/stk) | 4118 | 32, 2 | 0.021194458 x | 0.021 mg/stk | 0 to 1389 | load axis of `ip_iga_bas_ron_98__n__maf`, `ip_lamb_bas_1`, `ip_mff_cor_1`, `ip_tqi_ref__n__maf` |
| `MASSAIRFLOW` | Mass Air Flow | 4112 | 30, 2 | 0.03125 x | 0.031 kg/h | 0 to 2048; the stock curve ends at 970 to 1024 | output of `id_maf_tab`; `c_maf_max_diag` |
| `MAFVOLTAGE` | MAF Voltage | 414F | 28, 1 | 0.01953 x | 19.5 mV | 0 to 4.98 V | input of `id_maf_tab` |
| `CALCULATEDLOAD` | Calculated Load | 4104 | 3, 1 | 0.3922 x | 0.39 % | 0 to 100 | none found; by title and scaling the OBD load figure [assumed] |
| `RELATIVELOAD` | Relative Load | 4113 | 35, 1 | 0.75 x | 0.75 % | 0 to 191 | none found |
| `AMP` | Ambient Pressure | 4134 | 1, 1 | 21.2265625 x | 21.2 hPa | 0 to 5413 | `ip_amp_raw_1__v_amp`, `ip_amp_raw_2__v_amp`; altitude thresholds such as `c_amp_min_fsd` |
| `MANIFOLDPRESSU` | Manifold Pressure | 410B | 29, 1 | x | 1 kPa | 0 to 255 | see Channels without a sensor |
| `PVS` | Accelerator Pedal | 4114 | 0, 1 | 0.390625 x | 0.39 % | 0 to 99.6 | full load recognition `ip_pv_max_fl__n` |
| `THROTTLEPOSITI` | Throttle Position | 4126 | 39, 1 | 1.8671875 x | 1.87 deg | 0 to 476 | `c_tps_max`; `ip_tps_sp_mdl_bas` |

[adx: ENGINESPEED, LOAD(MG/STK), MASSAIRFLOW, MAFVOLTAGE, CALCULATEDLOAD, RELATIVELOAD, AMP, MANIFOLDPRESSU, PVS, THROTTLEPOSITI; xdf450: id_n_max_mt, id_n_max_at, ip_iga_bas_ron_98__n__maf, ip_lamb_bas_1, ip_mff_cor_1, ip_tqi_ref__n__maf, id_maf_tab, c_maf_max_diag, ip_amp_raw_1__v_amp, ip_amp_raw_2__v_amp, c_amp_min_fsd, ip_pv_max_fl__n, c_tps_max, ip_tps_sp_mdl_bas]

- There is one load channel. Which load of the DME it is (measured, from the manifold model, or the one that addresses the ignition map) is not stated. In a transient, do not read a map cell from it closer than a column. [assumed: the ADX title says only load / compare with the logged angle in a steady ramp]
- `id_maf_tab` is a 256-value curve, written as 16 x 16: row = high half of the voltage byte, column = low half. The logged voltage byte is that index if both use 5 V over 256 counts. B30 images read about 205 kg/h at 3 V, 510 at 4 V, 830 at 4.5 V; B25 about 157, 422, 693. [xdf450: id_maf_tab; bin: 4560BO00S0LK2B, 4560BO00S0KK2B, 4570LO00S04J2R] The curve is stored in 1/64 kg/h, the channel in 1/32. [xdf450: id_maf_tab; adx: MASSAIRFLOW] A flat top at the last value of the curve is a clipped air meter: load and trims in those rows are wrong. [assumed: that the index is the voltage byte / compare `MAFVOLTAGE` and `MASSAIRFLOW` at two steady points]
- Full load is recognised from pedal: 80.1 % from 2000 rpm up, down to 57 % at 600 rpm in the B30 images opened. [xdf450: ip_pv_max_fl__n; bin: 4560BO00S0LK2B, 4570LO00S04J2R]

## Fuel and lambda

| Id | Title | Local | At | Scaling | Step | Range | Map or limit it belongs to |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `INJECTIONTIME-` | Injection Time - Cyl 1 | 4115 | 14, 2 | 0.004 x | 0.004 ms | 0 to 262 ms | `c_fac_mff_ti_stnd_1`, dead time `ip_ti_add_dly`, floor `c_ti_min` |
| `STFTBANK1` | STFT Bank 1 | 4106 | 37, 1 | 0.78125 x - 100 | 0.78 % | -100 to 99.2 | MS45.0 `c_lam_min`, `c_lam_max`; MS45.1 `c_lam_out_min`, `c_lam_out_max` |
| `STFTBANK2` | STFT Bank 2 | 4108 | 38, 1 | 0.78125 x - 100 | 0.78 % | -100 to 99.2 | the same |
| `AFR-BANK1` | AFR - Bank 1 | 4189 | 24, 2 | 0.0000305176 x 14.7 | 0.00045 AFR | 0 to 29.4 | see the next section |
| `AFR-BANK2` | AFR - Bank 2 | 418A | 26, 2 | the same | 0.00045 AFR | 0 to 29.4 | the same |
| `FUELPRESSURE` | Fuel Pressure | 410A | 10, 1 | 3 x | 3 kPa | 0 to 765 | see Channels without a sensor |

[adx: INJECTIONTIME-, STFTBANK1, STFTBANK2, AFR-BANK1, AFR-BANK2, FUELPRESSURE; xdf450: c_fac_mff_ti_stnd_1, ip_ti_add_dly, c_ti_min, c_lam_min, c_lam_max; xdf451: c_lam_out_min, c_lam_out_max]

- Injector duty is not logged. Compute it: `duty % = ms x rpm / 1200`, one injection per cylinder in two revolutions. 100 % is 17.1 ms at 7000 rpm. [assumed: arithmetic; whether the logged time includes the dead time is not stated / measure the pulse with a scope at idle]
- Only cylinder 1's injection time is logged, so bank 1. A bank 2 difference shows in `STFTBANK2` only. Cylinder 1 on bank 1 is [assumed: usual BMW six-cylinder split, cylinders 1 to 3].
- STFT: positive adds fuel. [assumed: OBD convention, whose scaling the channel uses / pinch a vacuum leak open at idle, the value must rise]
- MS45.0 limits: `c_lam_min` -28.0 % in all images, `c_lam_max` +28.0 or +30.0 %. MS45.1 limits: `c_lam_out_max` +28.0 % in all images, `c_lam_out_min` -28.0 %, but **-25.0 % in the images ending 02J2R, 02Q3R, 04J2R, 04Q3R, 06J2R, 06Q3R**. With the tank vent active `c_lam_out_max_cp` +30.0 and `c_lam_out_min_cp` -40.0 %. A trim that rests at one of these is not a measured error, the true one is larger. [xdf450: c_lam_min, c_lam_max; xdf451: c_lam_out_max, c_lam_out_min, c_lam_out_max_cp, c_lam_out_min_cp; bin: 4560BO00*, 4570LO00*]
- The learned trims are not in the log. Their limits are `c_mff_ad_fac_l_min` to `c_mff_ad_fac_l_max` and `c_mff_ad_fac_h_min` to `c_mff_ad_fac_h_max`, mostly -8 to +12 %, and `c_mff_ad_add_max` 1.21 mg/stk. STFT near 0 therefore does not prove that the base fuelling is right. See [lambda.md](lambda.md). [xdf450: c_mff_ad_fac_l_min, c_mff_ad_fac_l_max, c_mff_ad_fac_h_min, c_mff_ad_fac_h_max, c_mff_ad_add_max; bin: 4560BO00*, 4570LO00*]
- The commanded lambda is not logged either. The full load target is `ip_lamb_fl__n`, for example 0.911 at 992 rpm and 0.882 at 6496 rpm in a B30. It need not fall steadily: `4560BO00S0LK2B` is richest in the middle, 0.871 from 2496 to 3520 rpm. Part load is `ip_lamb_bas_1`, on screen 0.999 flat on MS45.0 and 0.997 on MS45.1 in the B30 images opened. The factor in the XDF is rounded; with 1/16384 the values are 1.000 and 0.998. `ip_lamb_cop` can ask for a richer mixture to cool the catalyst. [xdf450: ip_lamb_fl__n, ip_lamb_bas_1, ip_lamb_cop; bin: 4560BO00S0LK2B, 4570LO00S04J2R]

## AFR channels on MS45.0 and MS45.1

The scaling is lambda = count / 32768, times 14.7. On E85 the number is still lambda x 14.7, whatever `c_mff_fac` holds. [adx: AFR-BANK1; xdf450: c_mff_fac]

Each `c_mod_1_pid_*_diag` byte defines which PIDs of OBD mode 01 are supported, eight per byte; the description gives the range, such as 11h to 18h. [xdf450: c_mod_1_pid_1_diag, c_mod_1_pid_3_diag; xdf451: c_mod_1_pid_7_diag] The bytes are facts. What each bit stands for, in the table and wherever this page uses these items, is [assumed: highest bit = lowest PID, meaning after SAE J1979, no copy among the sources / read the supported values with a scan tool]:

| Item | MS45.0, all 39 images | MS45.1, all 33 images |
| --- | --- | --- |
| `c_mod_1_pid_3_diag` | 249; read as: narrowband voltage of both pre-cat sensors (14, 18) | 232; read as: no pre-cat voltage |
| `c_mod_1_pid_7_diag` | 0; no value of 31 to 38 | 17; read as: wideband lambda and current of both pre-cat sensors (34, 38) |

[bin: 4560BO00*, 4570LO00*]

The sensor types do not rest on this reading. The wiki states them (narrowband on MS45.0, wideband on MS45.1), and it fits the pinout (extra pre-cat pins only on MS45.1) and with the items: `ip_lamb`, the curve of the wideband sensor, exists only in the MS45.1 definition. [wiki: Siemens MS45#Fuel Injection Maps; pdf: MS45.X_Pinout_v1.0; xdf451: ip_lamb]

**MS45.1:** the channels are the measured lambda of the pre-cat sensors. [assumed: the OBD wideband value has the same scaling / compare with an external wideband at full load] There is one per bank. The curve `ip_lamb` runs from 0.71 to 2.00, so the channel should end at 10.4 and 29.4 AFR; a reading at 10.4 means that or richer. [xdf451: ip_lamb; bin: 4570LO00S04J2R] See [lambda.md](lambda.md).

**MS45.0:** there is no sensor that can measure 12.8:1. What the DME answers is unknown. Possible, in order of likelihood [assumed: no source says it / log a full load pull and a fuel cut, with an external wideband]:

1. The lambda setpoint. It would follow `ip_lamb_fl__n` exactly at full load and never react to a real error.
2. A constant or a start value: 14.7, 0, or 29.4 (full scale).
3. An unsupported identifier. The DME would then refuse the whole request list, and nothing is logged.

How to tell from the log: a fuel cut shows a measuring sensor as very lean. A setpoint stays put or jumps in one row. Without a fuel cut of a second or more in the log the two cannot be told apart. Full load values that match `ip_lamb_fl__n` to 0.1 AFR on every row are the setpoint. Until that is settled, never correct fuel from `AFR-BANK1` or `AFR-BANK2` on MS45.0. Use an external wideband. `ms45_log.py` refuses these channels as a measurement when the bin is 4560BO.

## Ignition and knock

| Id | Title | Local | At | Scaling | Step | Range | Map or limit it belongs to |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `IGNITIONTIMING` | Ignition Timing - Cyl 1 | 410E | 12, 2 | 0.001953125 x - 64 | 0.002 deg | -64 to 64 | `ip_iga_bas_ron_98__n__maf`, `ip_iga_bas_ron_91__n__maf` |
| `KNOCKVOLTAGE1` | Knock voltage - Cyl 1 | 4183 | 18, 1 | 0.01953 x | 19.5 mV | 0 to 4.98 V | factor `ip_fac_thd_knk_0__n__maf` |
| `KNOCKVOLTAGE2` | Knock voltage - Cyl 2 | 4187 | 19, 1 | 0.01953 x | 19.5 mV | 0 to 4.98 V | `ip_fac_thd_knk_1__n__maf` |
| `KNOCKVOLTAGE3` | Knock voltage - Cyl 3 | 4185 | 20, 1 | 0.01953 x | 19.5 mV | 0 to 4.98 V | `ip_fac_thd_knk_2__n__maf` |
| `KNOCKVOLTAGE4` | Knock voltage - Cyl 4 | 4188 | 21, 1 | 0.01953 x | 19.5 mV | 0 to 4.98 V | `ip_fac_thd_knk_3__n__maf` |
| `KNOCKVOLTAGE5` | Knock voltage - Cyl 5 | 4184 | 22, 1 | 0.01953 x | 19.5 mV | 0 to 4.98 V | `ip_fac_thd_knk_4__n__maf` |
| `KNOCKVOLTAGE6` | Knock voltage - Cyl 6 | 4186 | 23, 1 | 0.01953 x | 19.5 mV | 0 to 4.98 V | `ip_fac_thd_knk_5__n__maf` |

[adx: IGNITIONTIMING, KNOCKVOLTAGE*; xdf450: ip_iga_bas_ron_98__n__maf, ip_iga_bas_ron_91__n__maf, ip_fac_thd_knk_*]

- The identifiers run 4183 to 4188 in the order 1, 5, 3, 6, 2, 4: the firing order. That supports the cylinder numbers of the titles. [adx: KNOCKVOLTAGE*] [assumed: firing order of the engine / unplug one injector and see whose value changes]
- The voltage is a noise level, not a knock count. The DME treats a level under 0.098 V as too small and over 4.802 V as too high for a working sensor, from 2720 rpm and 180 mg/stk. [xdf450: c_nl_min_diag, c_nl_max_diag, c_n_min_knks_diag, c_maf_min_knks_diag; bin: 4560BO00*, 4570LO00*] [assumed: that the channel is this level / compare its size with the limits]
- One cylinder well above its own usual level, while the others stay, is the thing to look for. Cylinders differ in level by nature, so compare a cylinder with itself in another pull at the same rpm.
- Only cylinder 1 timing is logged. Knock retard of cylinders 2 to 6 is invisible. The retard range is `c_iga_dif_min_max_knk`, 4.875 deg in B30 images and 10.125 deg in B25 and M56 images. [xdf450: c_iga_dif_min_max_knk; bin: 4560BO00*, 4570LO00*]
- The logged angle is the final one. Between it and the RON98 map lie the octane adaptation towards the RON91 map, temperature correction `ip_iga_bas_temp_cor__tco__tia`, lambda correction `ip_iga_bas_lamb__lamb_sp`, knock retard and torque interventions. See [ignition.md](ignition.md). [xdf450: ip_iga_bas_temp_cor__tco__tia, ip_iga_bas_lamb__lamb_sp]

## VANOS

| Id | Title | Local | At | Scaling | Step | Range | Map it belongs to |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `INTAKEVANOS` | Intake Vanos | 411A | 17, 1 | 0.375 x + 60 | 0.375 deg | 60 to 155.6 | cold `ip_cam_sp_1_in_*`, warm `ip_cam_sp_2_in_*`: `_fl__n`, `_pl__n__maf_ivvt`, `_is__n__maf_ivvt` |
| `EXHAUSTVANOS` | Exhaust Vanos | 411C | 9, 1 | -0.375 x - 40 | 0.375 deg | -40 to -135.6 | cold `ip_cam_sp_1_ex_*`, warm `ip_cam_sp_2_ex_*`: the same three |

[adx: INTAKEVANOS, EXHAUSTVANOS; xdf450: ip_cam_sp_1_in_*, ip_cam_sp_2_in_*, ip_cam_sp_1_ex_*, ip_cam_sp_2_ex_*]

- Same scaling as the setpoint maps, so log and map compare directly. [xdf450: ip_cam_sp_1_in_fl__n, ip_cam_sp_1_ex_fl__n]
- Rest position is `c_cam_ini_in` (126.0 B30, 120.0 B25 and M56) and `c_cam_ini_ex` (-104.9). A cam that stays there while the map asks for something else is not moving. [xdf450: c_cam_ini_in, c_cam_ini_ex; bin: 4560BO00*, 4570LO00*]
- The setpoint is not logged. There are two sets of setpoint maps for two temperature conditions, see [vanos.md](vanos.md). [xdf450: ip_cam_sp_1_in_fl__n, ip_cam_sp_2_in_fl__n]

## Temperatures, voltages and vehicle

| Id | Title | Local | At | Scaling | Step | Range | Map or limit it belongs to |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `TCO` | Coolant Temp | 411F | 4, 1 | 0.75 x - 48 | 0.75 C | -48 to 143 | `ip_tco__v_tco` |
| `INTAKEAIRTEMP` | Intake Air Temp | 411E | 16, 1 | 0.75 x - 48 | 0.75 C | -48 to 143 | `ip_tia__v_tia`; substitute `c_tia_sub_tol` 60, `c_tia_sub_bol` 0 |
| `OILTEMPERATURE` | Oil Temperature | 4122 | 34, 1 | x - 40 | 1 C | -40 to 215 | `ip_toil__v_toil`; substitute `c_toil_sub_diag` 145 |
| `EGTTEMP-BANK1` | EGT Temp - Bank 1 | 412C | 6, 1 | 4 x | 4 C | 0 to 1020 | `c_teg_max_iga` |
| `EGTTEMP-BANK2` | EGT Temp - Bank 2 | 412D | 7, 1 | 4 x | 4 C | 0 to 1020 | the same |
| `BATTERYVOLTAGE` | Battery Voltage | 413C | 2, 1 | 0.1015625 x | 0.10 V | 0 to 25.9 | dead time `ip_ti_add_dly`; `c_vb_min_ivvt` 10.5 V |
| `VEHICLESPEED` | Vehicle Speed | 410D | 40, 1 | x | 1 km/h | 0 to 255 | `c_vs_max` |
| `GEAR` | Gear | 4181 | 11, 1 | x | 1 | 0 to 255 | index of `id_n_max_mt`, `id_n_max_at` |
| `DMTLVOLTS` | DMTL Volts | 4174 | 5, 1 | 0.01953 x | 19.5 mV | 0 to 4.98 V | tank leak pump module, `c_conf_dmtl` |
| `SAFVOLTS` | SAF Volts | 4175 | 36, 1 | 0.01953 x | 19.5 mV | 0 to 4.98 V | secondary air MAF, `id_saf_tab` |

[adx: TCO, INTAKEAIRTEMP, OILTEMPERATURE, EGTTEMP-BANK1, EGTTEMP-BANK2, BATTERYVOLTAGE, VEHICLESPEED, GEAR, DMTLVOLTS, SAFVOLTS; xdf450: ip_tco__v_tco, ip_tia__v_tia, c_tia_sub_tol, c_tia_sub_bol, ip_toil__v_toil, c_toil_sub_diag, c_teg_max_iga, ip_ti_add_dly, c_vb_min_ivvt, c_vs_max, id_n_max_mt, id_n_max_at, c_conf_dmtl, id_saf_tab; bin: 4560BO00*, 4570LO00*]

- Oil at exactly 145 C, intake air at exactly 60 or 0 C and not moving: substitute value after a sensor fault. [xdf450: c_toil_sub_diag, c_tia_sub_tol, c_tia_sub_bol; bin: 4560BO00*, 4570LO00*] [assumed: the substitute shows in the channel / unplug the sensor]
- `GEAR` 0 to 8 are the indexes of the limiter tables. What 7 and 8 stand for is not stated. [xdf450: id_n_max_mt]

## Channels without a sensor behind them

- `FUELPRESSURE` and `MANIFOLDPRESSU` use the OBD scalings for fuel pressure and manifold pressure. The pinout has no pin for either sensor. [pdf: MS45.X_Pinout_v1.0] `c_mod_1_pid_2_diag` is 159 in all images; read with the OBD numbering that leaves out both values. [xdf450: c_mod_1_pid_2_diag; bin: 4560BO00*, 4570LO00*] Expect a constant, or a modelled value. [assumed: no sensor, and bits read with the SAE J1979 numbers / log idle and full load, a manifold pressure must move from about 30 to about 100 kPa]
- `EGTTEMP-BANK1`, `EGTTEMP-BANK2`: no exhaust temperature pin exists, so the value is modelled. Do not compare it with a probe. [xdf450: c_teg_cat_down_mdl_min_lsh_diag; pdf: MS45.X_Pinout_v1.0]
- `SAFVOLTS`: the secondary air MAF exists only on MS45.1, input `A_SHFM`. [pdf: MS45.X_Pinout_v1.0] It is the only candidate for an external 0 to 5 V signal, see [logging.md](logging.md#wideband-and-analog-inputs).
- `DMTLVOLTS`: the three DMTL pins (X60004 2, 20, 30) are outputs and marked MS45.1 only, so there is no input to feed. The partial MS45.0 pinout calls pin 20 a 0 to 5 V input, see [pinouts.md](pinouts.md). `c_conf_dmtl` is 1 in all MS45.1 images and in nine MS45.0 images. [pdf: MS45.X_Pinout_v1.0; xdf450: c_conf_dmtl; bin: 4560BO00*, 4570LO00*] [assumed: the channel is the pump current, measured inside the DME]
- On a car without the hardware both channels mean nothing.

## Where ADX and XDF disagree

| Channel | ADX | XDF for the same quantity | Judgement |
| --- | --- | --- | --- |
| Engine speed, MAF, load, injection time, coolant, intake, oil, battery, pedal, VANOS | see above | 32 rpm; 0.03125; 0.021195; 0.004; 0.75 x - 48; x - 40; 0.1016 or 0.1020; 0.390625; 0.375 x + 60 and -0.375 x - 40 | agree |
| Throttle | 1.867 deg | 0.4686 deg in one byte, 0.007294 deg in two (full scale 119.5 and 478 deg) | 1.867 is the high byte of the two-byte value: right if the DME sends that. If it sends the one-byte value, the log reads 4 times too high. Test: the setpoint ends at `c_tps_sp_max` 81 deg, the stop is `c_tps_max` 90 deg, so full throttle must read about 80 to 90; 320 to 360 means divide by 3.98 |
| Ambient pressure | 21.23 hPa | 0.082918 hPa in two bytes | 21.23 is its high byte; plausible. 1013 hPa reads 998: the low byte is cut off, so the value is up to 21 hPa too low |
| EGT | 4 x, no offset | exhaust gas: 0.0625 x without offset, 0.023 x - 48; catalyst: 4 x - 33 in one byte | open. 4 x fits the first kind without its low bits. The only one-byte items with 4 C steps are catalyst temperatures with an offset of -33; if the channel is of that kind, it reads 33 C too high |
| Relative load | 0.75 % | 0.75 % only in `RLMXGENOF` (relative filling, alternator switching); the load items use 0.003052 % in two bytes, high byte 0.78125 % | open. If the channel is the high byte of a load value, it reads 4 % too low (96 for 100). Do not use the number |
| AFR | lambda / 32768 | 1/1024 (`ip_lamb_fl__n`), 1/16384 (`ip_lamb_bas_1`) | another scaling than any setpoint item, the OBD one |
| Ignition | 1/512 deg | 0.375 deg | compare to 0.4 deg, the map cells are stored in 0.375 steps |
| Knock voltage | 0.01953 V | 0.0196 V | agree within 0.4 % |

[adx: *; xdf450: c_tps_av_bol, c_tps_sp_max, c_tps_max, ip_pq_mon, c_amp_max, c_teg_max_iga, ip_teg_wall_stat_up_2, c_temp_cat_min_ls_down, RLMXGENOF, ip_load_mis_dif_max_er_ad, ip_lamb_fl__n, ip_lamb_bas_1, ip_iga_bas_ron_98__n__maf, c_nl_min] [assumed: judgements from the numbers alone / one log with known throttle, altitude and a warm engine]

The gauge ranges and alarms in the ADX are not limits of the engine. Several alarms are left at 0 to 255 and fire all the time. [adx: ENGINESPEED, AMP, LOAD(MG/STK)]

## What one byte hides

- **Engine speed, 32 rpm.** The stock limits 6520, 6528, 6600 and 6620 lie within three to four counts, so the log does not show which one acted. The limits of 6800 (manual) and 6900 rpm (automatic) in images such as `4570LO00S04J2R` do stand out. Idle speed wander under 32 rpm is invisible, and a slow oscillation shows as a flicker of one count. Acceleration taken from two neighbouring rows is mostly step: fit over 0.5 s or more. Load computed from MAF / rpm carries an error of up to 5 % at idle and 0.5 % at 6500 rpm. [xdf450: id_n_max_mt, id_n_max_at; bin: 4560BO00S0LK2B, 4560BO00S0KK2B, 4570LO00S04J2R] [assumed: arithmetic]
- **Throttle, 1.87 deg.** Idle and light cruise are a few counts. Tip-in rate cannot be read from it; use the pedal (0.39 %). [assumed: arithmetic]
- **Ambient pressure, 21 hPa**, about 180 m of altitude per step.
- **STFT, 0.78 %.** Good enough. A trim that rests on one count for minutes means open loop, not a perfect map.
- **MAF voltage, 19.5 mV.** Near 4.5 V one count is 12 kg/h (B25) to 14 kg/h (B30). Use `MASSAIRFLOW`, which has two bytes. [xdf450: id_maf_tab; bin: 4560BO00S0LK2B, 4560BO00S0KK2B]
- **Battery, 0.1 V.** One step moves the dead time by about 0.013 ms around 14 V. [xdf450: ip_ti_add_dly; bin: 4560BO00S0LK2B] [assumed: arithmetic]

## Checks between channels

Do these before any analysis. Only the second needs the bin. [assumed: arithmetic]

1. Load = `MASSAIRFLOW` x 5556 / rpm for a six-cylinder. At steady state both agree within a few per cent. Off by a constant factor: wrong ADX, or a changed load scaling. Off only in ramps: normal, one of them is filtered or modelled.
2. (Injection time minus dead time) x lambda / load is about constant in a warm engine. Trims and `ip_mff_cor_1` move it by their own size. A jump at one point of the log without a trim that explains it: MAF, fuel pressure or a joined log. If it falls evenly with load, the logged time does not contain the dead time: leave that out.
3. Exhaust and intake cam at rest value at the first start, before the map asks for more. With the engine off the channel may be a start value.
4. Coolant, oil and intake temperature equal after a night's stand, within 3 C.
5. Ambient pressure fits the altitude, throttle fits the pedal at full load.

## Not in the log

Long-term trims, commanded lambda, knock retard, octane adaptation factor, cylinders 2 to 6 timing, DISA position, torque values, cam setpoints, fuel cut and limiter flags, idle valve duty. No ADX for them was found. [adx: *] What they would show must come from the bin plus an inference, and the pages of this skill say so where they do it.

## Flaws to look for

- An AFR column of an MS45.0 car used as a measured value.
- A CSV in which throttle reaches more than 120 deg: wrong scaling or shifted bytes.
- Fuel or manifold pressure quoted from the log.
- STFT read as total trim, with learned trims never looked up.
- One cylinder's timing taken as proof that no cylinder knocks.

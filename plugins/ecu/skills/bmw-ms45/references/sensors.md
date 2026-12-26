# BMW MS45: sensors

Contents (read only the section you need):

- What the DME reads
- Mass air flow meter
- Intake air temperature
- Coolant and radiator outlet temperature
- Oil temperature, level and pressure
- Ambient pressure
- Exhaust temperature
- Lambda sensors
- Crankshaft and camshaft
- Accelerator pedal and throttle
- Flaws to look for
- What a log shows

## What the DME reads

Both MS45.0 and MS45.1. Curves, limits and values below are identical across all 39 BO and 33 LO images unless said otherwise [bin: 4560BO*, 4570LO*]. Pins are in [pinouts.md](pinouts.md). There is no MAP or boost sensor on the pinout [wiki: Siemens MS45 Pinout].

## Mass air flow meter

Analogue signal on `A_HFM`, 5 V reference, own ground; the intake air temperature element is in the same housing [wiki: Siemens MS45 Pinout]. Sensor part named for M54 with MS45: BMW 13627520519, VDO 5WK97502Z (also N52, N43, N46N) [wiki: Aftermarket Upgrade Sensor Data#BMW N52 MAF Sensor].

The two wiki connector tables number the pins differently: a 6-pin table for M54 MS45 (3 signal, 5 ground, 6 IAT) [wiki: Engine Wiring Harness Connectors#BMW M54 MAF Sensor (MS45)] and a 5-pin table for N52 (1 signal, 2 +5 V, 3 +12 V, 4 ground, 5 IAT) [wiki: Aftermarket Upgrade Sensor Data#BMW N52 MAF Sensor]. Identify wires by the DME pin, not by a connector pin number.

### Transfer curve

`id_maf_tab`: 16 x 16 = 256 points of kg/h, read row by row, indexed by the 8-bit MAF voltage, 0 to 5 V in steps of about 19.5 mV (see [load.md](load.md#from-maf-voltage-to-load)). Index = row x 16 + column; one row is 0.31 V. RomRaider prints rounded axis labels [xdf450: id_maf_tab]; [rr: 4570LO00/MAF Sensor Scaling]. Stored 16-bit, 0.015625 kg/h per bit, top 1024 kg/h. Partial address 0xB7E8 LO, 0xB4A8 BO [rr: 4570LO00/MAF Sensor Scaling], [rr: 4560BO00/MAF Sensor Scaling].

Stock curves by engine (engine from `c_fac_mff_ti_stnd_1`; BO labels [assumed]). kg/h at counts 51, 102, 153 and 204, that is 1, 2, 3 and 4 V at 5 V / 255 [bin: 4560BO*, 4570LO*]:

| Curve | Images | 1 V | 2 V | 3 V | 4 V | Top |
| --- | --- | --- | --- | --- | --- | --- |
| M54B30 A | 7 BO `0C*`, 16 LO | 16.9 | 71.4 | 202.7 | 502.2 | 1024 |
| M54B30 B | 14 BO, 6 LO `LJ/LQ`, `NJ/NQ` suffixes | 16.8 | 71.5 | 200.6 | 498.7 | 1024 |
| M56B25 | 6 LO `OI, OP, PI, PP` | 16.9 | 69.8 | 198.6 | 492.0 | 1024 |
| M54B25 A | 11 BO (`0A*`, probably M54B22, and `0B*`), 5 LO | 14.0 | 53.8 | 154.3 | 413.5 | 993 |
| M54B25 B | 7 BO `0K*` | 13.9 | 53.6 | 155.0 | 415.5 | 970 |

- The B25 curve reads 17 to 25 % below the B30 curve at the same voltage: the meter housings are not interchangeable without the curve [assumed: different housing diameter / compare BMW part numbers].
- The N52 table on the sensor data page does not match any of these images (up to about 200 kg/h above the B30 curves and 300 above the B25 curves). Do not paste it onto a stock M54 meter. It belongs to whatever housing it was taken from.
- `id_saf_tab` is the same kind of curve for the secondary air meter (MS45.1), 0xB9E8 LO, one content in all images [xdf451: id_saf_tab]; [rr: 4570LO00/SAF MAF Sensor Scaling].

### Changing the meter or housing

1. Enter the new curve into `id_maf_tab`, resampled to the 256 voltage points.
2. Set `c_maf_max_diag` and `c_maf_min_diag` around the new range. Stock max 890 kg/h on B30, 750 on B25 and M56; min 4 kg/h [xdf451: c_maf_max_diag, c_maf_min_diag]; [bin: 4560BO*, 4570LO*]. The definition's descriptions of the two are swapped.
3. Flow above 1024 kg/h needs the program change below.
4. Re-check load axes, torque model and lambda ([load.md](load.md), [torque-throttle.md](torque-throttle.md), [fuel.md](fuel.md)).

Related diagnosis: `c_n_min_maf_diag` = 608 rpm; counter `c_abc_inc_maf` 2 / `c_abc_max_maf` 30; substitute load from throttle and rpm `ip_maf_1_diag__n__tps_av` [xdf451: c_n_min_maf_diag, c_abc_inc_maf, c_abc_max_maf, ip_maf_1_diag__n__tps_av].

### 2048 kg/h mode

A program (MPC file) change, then `id_maf_tab` reads at 0.03125 kg/h per bit [repo: pazi88/Siemens_ms45_RR-definitions/RR-definitions/MS45 ECU Definitions.xml]. The RomRaider file lists the switch for the MPC files of LO, BN and BL30, but its bytes fit only program `4570LO02S`. Nothing is published for 456BO02S (MS45.0) or 4570LN. Offsets, the BN and BL30 problem and the steps: [flashing.md](flashing.md#the-2048-kgh-patch-in-the-mpc-file). Untested by this skill.

RomRaider shows both a normal (x/64) and a "(2048 kg/hr)" (x/32) table on the same bytes. On a stock program x/64 is right and the 2048 view reads double. Evidence:

- Both XDFs use 0.015625, and the switch in the MPC file calls the stock state 1024 kg/h [xdf450: id_maf_tab]; [xdf451: id_maf_tab]; [rr: 4570LO00/MAF Sensor Scaling].
- The substitute load at full throttle is about 515 mg/stk at 6016 rpm on a B30 [xdf450: ip_maf_1_diag__n__tps_av]; [bin: 4560BO00S0LA2B]. Times rpm x 0.00018 (three strokes per turn) that is about 558 kg/h. The x/64 curve reaches it at about 4.1 V. Read as x/32, 4.1 V would be 1,116 kg/h: 1,030 mg/stk, far past the 700 mg/stk end of the ignition map and above the stock `c_maf_max_diag` of 890 kg/h.
- The log channel for air mass is 0.03125 kg/h per bit [adx: MASSAIRFLOW]. That is another variable with its own scale, the same as `c_maf_max_diag`. It does not prove x/32 for the table.

After the mode switch the stored values of the old curve read double on the DME too: halve the raw numbers.

## Intake air temperature

`ip_tia__v_tia`, 1 x 16, degC = 0.75 x raw - 48, voltage axis 1 byte at 0.0196 V per bit (the definition shows the axis as `[-]`) [xdf451: ip_tia__v_tia]. One curve in all images.

| V | 0.196 | 0.451 | 0.745 | 0.960 | 1.568 | 2.960 | 3.900 | 4.253 | 4.528 | 4.978 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| degC | 129.75 | 95.25 | 75 | 65.25 | 45 | 15 | -5.25 | -15 | -24.75 | -48 |

The wiki copies of this curve are wrong in places [wiki: Siemens MS45#IAT Sensor Scaling]; [wiki: Aftermarket Upgrade Sensor Data#BMW M54 IAT (MAF)]: the 65.25 degC point at 0.96 V is missing, 4.243 V shows -5.3 (image: -15), and 4.517 V appears twice with -15 and -24.8 (image: -24.75 once). Take values from your bin.

Using a separate sensor (aftermarket MAF without one): the MS45 page suggests the MS42/MS43 sensor, BMW 13621739510, and gives its 16 points; enter both voltages and temperatures [wiki: Siemens MS45#IAT Sensor Scaling]. Those voltages hold for the 2.49 kohm pull-up of MS42 and MS43; the sensor data page lists the resistances too [wiki: Aftermarket Upgrade Sensor Data#BMW M52 / M52TU / M54 IAT]. The MS45 pull-up is not in the sources. If it differs, compute V = 5 x R / (R + pull-up) for each point. Check the logged temperature against a cold soak.

Diagnosis: `c_tia_min_diag` -38.25, `c_tia_max_diag` 126.75 degC; substitute `c_tia_sub_tol` 60 degC [xdf451: c_tia_min_diag, c_tia_max_diag, c_tia_sub_tol].

## Coolant and radiator outlet temperature

`ip_tco__v_tco`, 1 x 16, degC = 0.75 x raw - 48, axis 0.004883 V per bit, from 0.273 V = 142.5 degC to 4.971 V = -48 degC (1.77 V = 60 degC, 3.65 V = 20.25 degC). One curve in all images [xdf451: ip_tco__v_tco].

- Diagnosis: `c_tco_min_diag` -38.25, `c_tco_max_diag` 138 degC. Substitutes `c_tco_sub_tol` 114 degC, `c_tco_sub_bol_1` -5.25 degC (30 on M56 images), `c_tco_sub_bol_2` 50.25 degC [xdf451: c_tco_*]; [bin: 4560BO*, 4570LO*].
- The radiator outlet sensor (`A_TKA`) appears in `tco_ex` items (plausibility, fan, map cooling). No curve item for it is in the definitions [assumed: fixed in program or shares a curve].
- Fan and thermostat control: [devices.md](devices.md).

## Oil temperature, level and pressure

- `ip_toil__v_toil`, 1 x 16, degC = raw - 40, from 0.098 V = 160 degC to 4.94 V = -40 degC; one curve in all images [xdf451: ip_toil__v_toil]. The XDFs file it under fuel pump control (MS45.0) and VANOS setpoint (MS45.1).
- Diagnosis `c_toil_min_diag` -38, `c_toil_max_diag` 150 degC; substitute `c_toil_sub_diag` 145 degC [xdf451: c_toil_*].
- Sensor on `A_TOEL`; oil level sensor on `F_OLN` (selected by `c_conf_oil_level_sens`, 1 in all images); pressure switch on `S_OLD` [wiki: Siemens MS45 Pinout]; [xdf451: c_conf_oil_level_sens].

## Ambient pressure

On the DME board (Infineon sensor) [wiki: Siemens MS45 PCB Components]. Two curves by sensor make, per the item descriptions: `ip_amp_raw_1__v_amp` for a Motorola sensor (0.649 V = 250, 3.350 V = 850, 4.610 V = 1130 hPa) and `ip_amp_raw_2__v_amp` for an Infineon sensor (0.498 V = 400, 2.896 V = 850, 4.439 V = 1140 hPa); `ip_amp_raw_cor__vs` corrects for speed [xdf451: ip_amp_raw_*]. The photographed MS45.1 board has the Infineon part, so curve 2 [assumed: read the sensor marking on your board]. How the DME selects the curve is not in the sources.

- Electrical limits `c_v_amp_min_diag` 0.249 V, `c_v_amp_max_diag` 4.751 V; start value `c_amp_ini` 1000 hPa [xdf451: c_v_amp_*, c_amp_ini].
- It measures ambient only. It cannot be moved to the manifold.

## Exhaust temperature

No exhaust temperature sensor is on the pinout [wiki: Siemens MS45 Pinout]. The DME models it (`ip_teg_*`, category "INJ Exhaust Gas Temperature Model") and uses the result for enrichment and ignition retard, for example `c_teg_max_iga` [xdf451: ip_teg_*, c_teg_max_iga]. A larger turbine, manifold or injector changes reality, not the model. See [fuel.md](fuel.md) and [ignition.md](ignition.md). Measure EGT externally.

## Lambda sensors

- MS45.0: narrowband before and after the catalysts [wiki: Siemens MS45#Fuel Injection Maps].
- MS45.1: wideband Bosch LSU 4.2 before the catalysts, driven by two CJ120 chips; narrowband after [wiki: Siemens MS45 PCB Components]; [wiki: Siemens MS45#Fuel Injection Maps].
- `c_conf_cat` tells which sensors to expect [xdf451: c_conf_cat]. Items, heaters and diagnosis: [lambda.md](lambda.md) and [dtc.md](dtc.md).
- Sensor curves are not a tuner setting here. Changing sensor type is not covered by any source.

## Crankshaft and camshaft

- Crank sensor: 3-wire, 12 V supply, signal and ground [wiki: Engine Wiring Harness Connectors#BMW M54 Crankshaft Sensor]. Two cam sensors, intake and exhaust (pins I and II) [wiki: Siemens MS45 Pinout].
- The DME checks tooth ratios and gap (`id_crk_tooth_ratio__n`, `id_crk_gap_ratio__n`, `id_cam_tooth_ratio__n`) [xdf451: id_crk_*, id_cam_*]. Leave stock on a stock trigger wheel.
- Cam position learning and faults: [vanos.md](vanos.md) and [dtc.md](dtc.md).

## Accelerator pedal and throttle

Two pedal and two throttle channels, each pair cross-checked.

| Item | Stock | Meaning |
| --- | --- | --- |
| `c_v_pvs_ofs_1`, `c_v_pvs_ofs_2` | 0.815, 0.405 V | pedal zero point, channel 1 and 2 |
| `c_pvs_slop_1`, `c_pvs_slop_2` | 32.8, 65.9 %/V | pedal slope |
| `c_v_pvs_min_diag_1`, `c_v_pvs_max_diag_1` | 0.151, 4.844 V | channel 1 electrical limits |
| `c_v_pvs_max_diag_2` | 2.715 V | channel 2 upper limit |
| `c_v_pvs_thd_kd` | 4.253 V | kickdown threshold, channel 1. The description calls it a difference; the value only fits an absolute voltage [assumed] |
| `c_v_tps_ad_bol_ini_1`, `c_v_tps_ad_bol_ini_2` | 0.510, 4.508 V | throttle lower-stop start values |
| `c_v_tps_min_diag_1`, `c_v_tps_max_diag_1` | 0.156, 4.849 V | throttle electrical limits |
| `c_v_tps_ratio_hys` | 0.601 V | allowed channel disagreement |

[xdf451: c_v_pvs_*, c_pvs_slop_*, c_v_tps_*]; [bin: 4560BO*, 4570LO*]

With offset and slope, 100 % pedal is about 3.86 V on channel 1 and 1.92 V on channel 2 [assumed: linear formula from the item descriptions]. A monitoring level has its own copies (`c_v_pvs_*_mon`, `c_v_tps_*_mon`): a pedal or throttle body change must satisfy both ([torque-throttle.md](torque-throttle.md)). The copies are not the same numbers and differ between images: `c_v_pvs_slop_1_mon` is 33.4 or 32.8 %/V, `c_v_tps_max_mon` 4.27 V, but 4.70 V in BO `0C*` and in M56 [xdf450: c_v_pvs_slop_1_mon, c_v_tps_max_mon]; [bin: 4560BO*, 4570LO*]. Never paste one image's `_mon` block into another.

## Flaws to look for

- `id_maf_tab` from another engine size or housing than the fitted meter.
- A curve entered in the "(2048 kg/hr)" view on a stock program, or the reverse: factor of two.
- Curve maximum hit (1024 kg/h) on a boosted engine: load stops rising while the engine does not.
- `c_maf_max_diag` left at 890 or 750 with a larger meter, or raised to hide a fault.
- IAT still on the integrated curve after moving to a separate sensor.
- Sensor faults silenced by zeroing `c_abc_inc_*`: the DME then uses a bad value instead of the substitute.
- `_mon` items edited without the monitoring sum ([flashing.md](flashing.md#checksums-and-signature)).

## What a log shows

- MAF in kg/h and load against a wideband and fuel trims; a curve error shows as trim that moves with flow, not with load or rpm alone.
- IAT and coolant at cold soak should agree with each other and with ambient.
- Ambient pressure at key-on should match local station pressure.
- A sensor value stuck at a substitute (IAT 60, oil 145) means the diagnosis has tripped.
- Channel names: [log-channels.md](log-channels.md).

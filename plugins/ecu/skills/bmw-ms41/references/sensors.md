# BMW MS41: sensors, scalings, limits and substitutes

Contents (read only the section you need):

- Scope
- Mass air flow meter
- Throttle position
- Coolant and intake air temperature
- Crankshaft and camshaft
- Knock sensors
- Lambda sensors
- Vehicle speed and tank pressure
- What a replacement sensor needs
- Flaws to look for
- What a log shows

## Scope

All families unless a line says otherwise. The descriptions and test values from the BMW training document are for US MS41.1 and MS41.2 cars. Connector pins are in [hardware.md](hardware.md), fault codes and counters in [dtc.md](dtc.md).

## Mass air flow meter

Hot film meter, powered from the DME relay, signal 1 to 5 V, not adjustable. The screens are part of its calibration. [train: 11, 17]

- Curve: `id_maf_tab__v_maf_1__v_maf_2` ("MAF"), 256 words, kg/h = raw / 64, shown as 16 x 16 or 256 x 1 [xdf: id_maf_tab__v_maf*]. The top value is 725.1 kg/h in every image but ID42-alpina, which has 837.5 [bin: ID41-328i, ID59, ID60-328i, ID12-M3, ID42-alpina].
- The cell index is the logger's 10-bit count / 4, that is meter voltage x 51.15: 0.0196 V per cell, cell 255 = 4.98 V. The XDF labels cell 255 with 5.018 V, 0.8 % more [xdf: id_maf_tab__v_maf*]. The measured car agrees: 94 logged pairs above 5 kg/h fall on the ID59 image's curve with a median error under 2 % [log: car-coldstart.csv, car-b1fixed.csv] [bin: ID59]. The pairs cover only 0.70 to 1.34 V and 12.5 to 35 kg/h, and factors from 50 to 51.2 fit equally well. The upper curve is not checked by a log. The two channels are not sampled at the same instant.
- Plausibility runs above `c_n_min_maf_diag` 1216 rpm, `c_thr_min_maf_diag` 5.2 deg throttle and `c_isapwm_maf_min_isa_diag` 13 % idle valve [xdf: c_n_min_maf_diag, c_thr_min_maf_diag, c_isapwm_maf_min_isa_diag] [bin: ID41-328i, ID12-M3, ID60-328i].
- ID42, ID60, ID12 and ID85 add a load ratio check: "MAF/TPS Plausibility - Min Ratio (new)" 0.5 and "Max Ratio" 1.5 between 1504 and 3488 rpm and about 150 to 350 mg/stroke in the ID60-328i image. The ID42 image opens it to 0.0625 and 16. [dio: ID60/MAF/TPS Plausibility*] [bin: ID60-328i, ID42-alpina]
- Failed meter: the DME runs on throttle angle and rpm, ignition goes to a conservative setting [train: 28, 51]. The load then comes from `ip_maf_diag_1__n__pvs_av` ("AlphaN - TPS"), 6 rpm x 8 throttle [assumed: title and the training text / unplug the meter and log load]. With the idle valve: `ip_maf_pvs_fac_diag_1__n__pvs_av` and `ip_maf_isapwm_diag_1__n__isapwm_mmv` [xdf: ip_maf_diag_1__n__pvs_av, ip_maf_pvs_fac_diag_1__n__pvs_av, ip_maf_isapwm_diag_1__n__isapwm_mmv].
- With meter and throttle both faulty the limiter is `c_n_max_diag_2`, 2496 rpm [xdf: c_n_max_diag_2] [bin: ID60-328i, ID12-M3].

Bigger meters, the load ceiling and what to move with them: [load.md](load.md).

## Throttle position

One potentiometer on the throttle body, 0 to 5 V, cable throttle, non-adjustable. About 0.6 V closed to 4.2 V wide open, 1 to 4 kohm. The DME learns the closed voltage; clear adaptations with DIS/MoDiC after replacing the sensor. [train: 10, 13, 16] The measured car reads 0.626 to 0.640 V closed [log: car-coldstart.csv].

Angle items count 119.5 / 255 = 0.469 deg per step [xdf: c_thr_max_diag].

| Item | What it is | In the images |
| --- | --- | --- |
| `c_thr_min_diag`, `c_thr_max_diag` | diagnosis limits | 4.7 deg, 115.3 deg |
| `c_thr_sub_diag` | substitute angle on a sensor fault | 30 deg |
| `ip_pvs_sub_n__maf_pvs_diag` | substitute angle from air flow (8) and rpm (6) | 0 to 100 deg |
| `c_thr_max_is`, `c_thr_add` | closed throttle learning default and upper offset | 22.5 deg, 1.4 deg |
| `c_thr_grd_diag_add` | gradient monitor, "TPS Gradient - Debounce Step (new)" | 46.9 deg/s |
| `c_n_max_diag_thr_isa` | rev limit on a throttle fault | 1216 rpm |

[xdf: c_thr_min_diag, c_thr_max_diag, c_thr_sub_diag, ip_pvs_sub_n__maf_pvs_diag, c_thr_max_is, c_thr_add, c_n_max_diag_thr_isa] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

Failed sensor: the DME carries on with air flow and rpm, with a conservative ignition setting [train: 28, 51]. In the names, `pvs` is this throttle sensor: there is no pedal sensor. Full load is detected from it, see [fuel.md](fuel.md).

## Coolant and intake air temperature

Both NTC. The coolant sensor sits in the head and holds two elements, one for the DME and one for the gauge: DME element 2.25 kohm at 20 C, gauge element 6.7 kohm. The intake air sensor is behind the throttle, 2.2 to 2.7 kohm at 20 C. [train: 12, 18, 28, 42]

Scalings `ip_tco__v_tco` and `ip_tia__v_tia`, 16 points, deg C = raw x 0.75 - 48, the same in every image [xdf: ip_tco__v_tco, ip_tia__v_tia] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]. Sample points:

| deg C | -9.75 | 20.25 | 50.25 | 80.25 |
| --- | --- | --- | --- | --- |
| coolant, V | 4.69 | 3.87 | 2.49 | 1.28 |
| intake air, V | 4.59 | 3.57 | 2.09 | 1.00 |

[bin: ID60-328i] The two curves differ, so never paste one over the other.

| Item | What it is | In the images |
| --- | --- | --- |
| `c_tco_min_diag`, `c_tco_max_diag` | coolant plausibility | -39, 139.5 C (ID59 142.5) |
| `c_tco_grd_max_diag` | largest coolant step per 500 ms | 5.25 C |
| `c_tia_min_diag`, `c_tia_max_diag` | intake plausibility | -39, 139.5 C |
| `c_tia_grd_max_diag` | largest intake step per 500 ms | 20.25 C |
| `c_tco_sub_bol_1`, `c_tco_sub_bol_2` | coolant substitute start value, cold and warm intake air | 30, 50.25 C |
| `c_tco_sub_tol`, `ip_tco_sub_inc__maf_kgh` | substitute upper limit and rise rate by air flow | 120 C, 4 points |
| `c_tia_diag`, `c_tco_diag` | selection thresholds for the substitutes | 20.25, 69.75 C |
| `c_tia_sub_tol`, `c_tia_sub_bol` | intake substitute, normal and cold engine, chosen by coolant against `c_tco_diag` | 60, 0 C |

[xdf: c_tco_*_diag, c_tia_*, c_tco_sub_*, ip_tco_sub_inc__maf_kgh, c_tco_diag] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

The training document says a coolant fault gives a substitute of 80 C [train: 28, 51]. The calibration holds a start value and a ramp to 120 C. Go by the calibration and confirm with a log of an unplugged sensor: none of the substitute items holds 80 C. ID42, ID60 and ID85 also have "ECT Plausibility - Enable (new)" with sample and confirmation counts [dio: ID60/ECT Plausibility*].

## Crankshaft and camshaft

- Crankshaft: Hall sensor at the rear left of the block, wheel of 58 teeth and a two-tooth gap inside the crankcase. Without an rpm signal the pump relay drops. The document contradicts itself on the engine: page 26 has it run with limited driveability from the camshaft sensor, page 50 lists "No Start". [train: 26, 30, 50]
- Camshaft: two coils fed with 120 kHz, reads a phase shift. It gives the DME the stroke for sequential injection and VANOS feedback. [train: 27, 101]
- Cam signal lost: injection goes parallel, running continues. On a restart with a bad signal the coils fire on both strokes. [train: 27, 31, 50]
- Calibration: `c_cam_ini`, the cam rest position, 25.9 deg crank (ID12-M3 12.4) [xdf: c_cam_ini] [bin: ID41-328i, ID60-328i, ID12-M3]. See [vanos.md](vanos.md).

## Knock sensors

Two piezo sensors on the intake side: cylinders 1 to 3 and 4 to 6, shorter cable on 4 to 6, 20 Nm. Swapping them retards the wrong cylinders. The document says knock control works above 35 C coolant and under load, in steps of 3 deg; in the images the table asks for more load when cold instead of a fixed coolant limit, and strong knock steps 4.5 deg, see [knock.md](knock.md). A sensor fault stops knock control and sets a conservative timing. [train: 49, 55, 61]

- `ip_gain_knk__n`: input gain by rpm, 8 points. About 0.05 to 0.40, ID60 up to 0.45. [xdf: ip_gain_knk__n] [bin: ID41-328i, ID12-M3, ID60-328i]
- `c_n_min_knk_diag`: sensor check above 2496 rpm, ID60 2976 [xdf: c_n_min_knk_diag] [bin: ID41-328i, ID59, ID60-328i, ID12-M3].

The knock strategy itself: [knock.md](knock.md).

## Lambda sensors

Upstream sensors are titanium dioxide: a heated resistor fed from 5 V, not a voltage source. [train: 69]

| Mixture | Voltage at the DME |
| --- | --- |
| lean | high, about 4.6 V |
| rich | low, about 0.1 V |

[train: 69] The direction is the opposite of a zirconia narrowband. The measured ID59 car (M52B25) agrees: a live bank swings between about 0.45 and 4.8 V, reads 4.80 to 4.82 V all the way down from 4,074 to 921 rpm with the throttle shut, and 0.50 V on the throttle stab before it; with the sensor cold or dead it rests near 4.9 V. [log: car-revtest.csv, car-coldstart.csv] When the throttle shuts from only about 2,300 rpm the same sensor sits low, 0.45 to 0.52 V: a shut throttle alone does not prove fuel cut. [log: car-revtest.csv] Sensor type on MS41.0 is otherwise not documented.

- Healthy downstream sensor: stays high and quiet, 3.5 to 4.6 V. Following the front sensor means a dead catalyst. [train: 71, 81] MS41.1 and MS41.2 monitor two downstream sensors (one on 323i and Z3).
- Electrical window: `c_vls_min_diag` 0.098 V, `c_vls_max_diag` 4.96 V [xdf: c_vls_min_diag, c_vls_max_diag]. Downstream in ID42, ID60, ID12: 0.059 and 4.96 V [dio: ID60/Rear O2 Sensor Circuit - High Voltage Limit (new), ID60/Rear O2 Sensor Circuit - Low Voltage Limit (new)] [bin: ID60-328i].
- Activity: `c_vls_dif_max_min_diag` 1.0 V minimum swing [xdf: c_vls_dif_max_min_diag] [bin: ID41-328i, ID59, ID60-328i, ID12-M3].
- Heaters: one output per sensor, pulsed up gently from cold, raised in overrun [train: 70]. Base duty `ip_lshpwm__n__maf`, with adaptation limits `c_lshpwm_fac_min`, `c_lshpwm_fac_max` [xdf: ip_lshpwm__n__maf, c_lshpwm_fac_*].
- `c_vls_sp` ("O2 Sensor Heater - Signal Center Reference (new)") reads 5.39 V, 5.43 in ID42 and ID12, with the factor 5/128 that both definitions use [xdf: c_vls_sp] [dio: ID60/O2 Sensor Heater - Signal Center Reference (new)] [bin: ID41-328i, ID42-alpina, ID60-328i, ID12-M3]. A titania input fed from 5 V cannot reach that. Half of it, 2.7 V, is the middle of the 0.5 to 4.9 V swing, so the item is the sum of the two peaks, or its factor should be the 5/256 of the other sensor voltages [assumed: from the sensor type and the logged swing / log heater duty after a small change]. The XDF describes it as the setpoint of the downstream trim controller, but ID41 has no downstream sensor items. Compare raw bytes (138 or 139), not volts.
- How many sensors the DME expects is byte 6; closed loop and trims: [lambda.md](lambda.md).

## Vehicle speed and tank pressure

- Speed: square wave from the ABS or ASC unit. Used for idle control, the speed limiter and rough road detection. [train: 106] Plausibility: "VSS Plausibility - ..." items, checked above 2400 rpm (ID12-M3 2304) [dio: ID60/VSS Plausibility - Min. RPM (new)] [bin: ID60-328i, ID12-M3]. Limiter consequence: [limits.md](limits.md).
- Tank pressure sensor, E36 and Z3 with leak test: 0 to 5 V, window 0.137 to 4.85 V in ID42, ID60, ID12 [dio: ID60/EVAP Tank Pressure Sensor (P0451) - High Limit (new), ID60/EVAP Tank Pressure Sensor (P0451) - Low Limit (new)] [train: 65]. The barometric sensor of the leak pump cars: [devices.md](devices.md).

## What a replacement sensor needs

| Swap | Calibration work |
| --- | --- |
| Other MAF or housing | the whole 256-point curve; load ceiling and axes, [load.md](load.md); the plausibility and AlphaN tables then see different load |
| Other throttle body or sensor | check closed and open voltage against the diagnosis limits, clear adaptations, redo AlphaN tables if the flow area changed. A closed voltage below `c_thr_min_diag` sets code 12: lower the limit for a bigger throttle body [rr: ID12/DTC 12 - Minimum Voltage (TPS)] |
| Other coolant or intake sensor | the 16 points of `ip_tco__v_tco` or `ip_tia__v_tia` for its curve. An intake air sensor in a meter or manifold from another engine needs the same |
| Knock sensor of another type or place | `ip_gain_knk__n` and the knock thresholds, [knock.md](knock.md) |
| Zirconia narrowband or a wideband emulated narrowband | does not fit: wrong direction and range. The input needs a 4.6 V lean, 0.1 V rich signal [assumed: from the sensor principle and the log / scope the input with the converter] |
| Wideband wired to a front input for logging only | lambda control off first, [lambda.md](lambda.md). Limits `c_vls_max_diag` to 5 V and `c_vls_min_diag` to 0 V so the signal sets no code [rr: ID12/Upstream O2 Sensor Heater Maximum Voltage, ID12/Upstream O2 Sensor Heater Minimum Voltage] |
| Cam or crank sensor or wheel | no scaling item. The pattern is fixed |

## Flaws to look for

- A MAF curve with a flat top or a step: load stops rising in the log before air does.
- Temperature scaling edited to move corrections, or copied from coolant to intake.
- Diagnosis limits widened until a dead sensor reads as valid (`c_tia_min_diag`, `c_tco_max_diag`, `c_vls_max_diag`).
- Substitute values left as they were under a much changed engine: AlphaN tables no longer match the air flow, so a failed meter runs very lean or rich.
- A lambda converter wired as zirconia: the integrator runs to its limit at once.

## What a log shows

- BimmerStein definition channels: "Mass Air Flow" and "MAF Sensor Voltage", "Throttle Position" (percent of the byte: x 1.195 = degrees), "Coolant Temp", "Intake Air Temp", "Front O2 B1 Voltage" and "Front O2 B2 Voltage" [ldef: Mass Air Flow] [ldef: MAF Sensor Voltage] [ldef: Throttle Position] [ldef: Coolant Temp] [ldef: Intake Air Temp] [ldef: Front O2 B1 Voltage, Front O2 B2 Voltage]. Addresses differ per part number, [log-channels.md](log-channels.md).
- Engine off: meter near 0.09 V, throttle 0.63 V, coolant and intake air within 1 count of each other after a cold soak (29.7 and 30.4 C) [log: car-coldstart.csv].
- A front sensor pinned near 4.9 V with its trim frozen: dead, unplugged or cold. Pinned near 0.1 V: rich or shorted.
- The measured car idles warm at 12 to 22 kg/h, 0.70 to 0.99 V [log: car-b1fixed.csv].

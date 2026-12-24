# BMW MS43: engine swaps and conversions

Contents:
- M52TU onto MS43: pedal and wiring
- Start image by engine
- M52TU onto MS43: calibration
- Displacement and part mixes
- Older chassis
- Immobiliser and learned variants
- Gearboxes
- Intake conversions
- Calibration order
- Flaws to look for
- What a log shows

## M52TU onto MS43: pedal and wiring

Holds for MS43 hardware replacing MS42 in a car with an M52TU. Reasons given: faster
ECU, more analog inputs, better support, custom firmware, a throttle body that fails
less. [wiki: HowTo: Convert M52TU Engine to MS43] Full pin tables:
[pinouts-ms43.md](pinouts-ms43.md), [pinouts-ms42.md](pinouts-ms42.md).

**Electronic pedal, needed with both options.** Pedal connector X11400 to X60004:

| X11400 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| X60004 | 7 | 12 | 14 | 8 | 9 | 13 |

Manual and automatic pedals are different parts. Part numbers on the page are for E46.
[wiki: HowTo: Convert M52TU Engine to MS43#Parts List, HowTo: Convert M52TU Engine to MS43#Pinout]

**Option A: keep the M52TU engine loom, build two adapters.**

1. Fit the M54 type throttle body. Remove X60003.4, .9, .14 and .16 from the DME plug.
2. Throttle body adapter, M52TU pin to M54 pin: 2-2, 4-6, 5-4, 8-1, 9-3, 10-5
   (supply, ground, signal 2, signal 1, motor, motor).
3. Cluster signals: take these out of the DME plugs and join each pair: X60004.1 to
   X60003.13 (charge lamp), X60004.2 to X60003.12 (start), X60004.11 to X60003.26 (oil
   pressure), X60004.21 to X60003.39 (oil level).

[wiki: HowTo: Convert M52TU Engine to MS43#Throttlebody Adapter, HowTo: Convert M52TU Engine to MS43#Cluster Signals Adapter]

**Option B: fit the M54 engine loom.** Wire the 8-way X6011: 1 starter and 2 terminal 15
from the old 2-way plug, 3 oil pressure from X60004.11, 4 charge lamp, 5 oil level from
X60004.21, 6 start from X60004.2. At X6053 join pin 7 to pin 2, because the M52TU car
has no separate coil and injector feeds. The page calls E46 checked, E39 not.
[wiki: HowTo: Convert M52TU Engine to MS43#Option B: Change Engine Wiring Loom To M54]

The page gives X60004.13 for the charge lamp in option B. Use X60004.1: that is the
MS42 charge lamp pin, and X60004.13 is a pedal signal on MS43.
[wiki: Siemens MS42 Pinout#X60004 - Vehicle, Siemens MS43 Pinout#X60004 - Vehicle]

Also check these, which the HowTo does not cover. Each follows from the two pinouts.
[wiki: Siemens MS42 Pinout, Siemens MS43 Pinout] [assumed: meter the old loom]

| Old MS42 wire | On MS43 | Do |
|---|---|---|
| X60002.2 reversing light in, X60004.19 out | no such function | if the reversing lamps die, join the two wires |
| X60002.12 tank leak valve (US) | pencil coil detect input | remove it, or MS43 may detect pencil coils |
| X60004.34 tank leak signal (US) | fuel cap switch | move to X60004.20 |
| X60003.3 suction jet pump valve | unused output | the valve is not driven |

Coils: the bolted M52TU coils are the 300 g type, so X60002.12 stays open and MS43 uses
the `_300` tables. Pencil coils on some early M52TU heads touch the head and upset the
current feedback; insulate or relieve. [wiki: Siemens MS43#Ignition Coil Detection, Siemens MS43#Ignition Current Feedback]

## Start image by engine

Holds for stock 430069 and MS42 0110C6. Who built each image is in
[hardware.md](hardware.md).

| Engine | DME | Start from |
|---|---|---|
| M54B30 | MS43 | factory E46 or E53 M54B30. E39 and Z3 files are 430066 data ported by MS4X |
| M54B25 | MS43 | factory E46 M54B25 (or Compact). The E39 file is a port |
| M54B22 | MS43 | factory E46 M54B22 |
| M52TUB28 | MS43 | E46 M52TUB28 430069, built by MS4X from MS42 and MS45.0 prototype data |
| M52TUB20, B24, B25 | MS43 | no image exists. Start from M54B22 or M54B25 and move MS42 data |
| any M52TU | MS42 | the 0110C6 image for that engine and chassis |

[repo: ms4x-net/ms43/firmware/README.MD; bin: MS43_MS430069_*, MS42_0110C6_*]

The no-image row is [assumed: B22 and B25 share cam constants and injector data with the
M52TU; confirm with logs of load, trims and cam adaptation]. MS43X001 base files exist
only for M54, so an M52TU on MS43X001 means porting onto a B25 or B22 base. Prefer the B25:
the B22 image has a MAF table 4 times too high, 22 load items not halved and VE table 1
copied from table 8, see [ms43x.md](ms43x.md#errors-in-the-published-images).
[bin: MS43_MS43X001_*]

## M52TU onto MS43: calibration

Holds for stock 430069.

What the MS4X-built M52TUB28 image did, as a worked example. It equals the MS42 E46 B28
raw data in the ignition maps, VANOS setpoints, `id_vim_fl__n_vim`,
`id_vim_pl__n_vim__maf`, `ip_fac_knk_0__n__maf`, the MAF table and the cam constants,
with the MS42 axes. Two exceptions: `ip_fac_knk_0__n__maf` keeps the MS43 load axis, and
single idle rpm points differ (580 for 640, 980 for 920). VO tables are equal, with the MS42
`ldp_vo__nr_ip_maf`. Base, cranking and pre-injection fuel raw values are 0.75 x MS42
(a few cold idle cells differ), and `ip_ti_fl__n` keeps the MS42 physical values.
`ip_vol_im__n__maf_mes` is the MS43 M54B25 data, and `ip_maf_1_diag__n__tps_av` uses the
MS43 throttle axis. [bin: MS43_MS430069_E46_M52TUB28_EU4_LHD, MS42_0110C6_E46_M52TUB28_EU3_LHD]

Set for the car, not the file: `c_vs_fac` (file 6274), `c_conf_cat` (file 4),
`c_conf_sap`, `c_conf_ef`, `c_conf_ecf`, `c_conf_dmtl`, `c_conf_tco_ex`.
[xdf43: c_vs_fac, c_conf_*; bin: MS43_MS430069_E46_M52TUB28_EU4_LHD]

Moving MS42 data for B20, B24 or B25, by physical value and on physical axes:

- Ignition: `ip_iga_ron_91_pl_ivvt__n__maf`, `ip_iga_ron_98_pl_ivvt__n__maf`, cold and
  idle maps, with their load and rpm breakpoints.
- VANOS setpoint maps (`..._ivvt` on MS42 is `..._iv` on MS43).
- `ip_maf_vo_1__map__n` to `_8`, `ldp_vo__nr_ip_maf` and the VO rpm axis together.
- Intake volume: MS42 6x6 into MS43 8x6, interpolate.
- Fuel: in ms. Dead time and `c_ti_min_iv` already match B22 and B25.
- DISA, MAF table, idle.

Names, shapes and traps: [ms42.md](ms42.md), [ms42-items.md](ms42-items.md).
[xdf42: ip_maf_vo_1__map__n, ldp_vo__nr_ip_maf; xdf43: ip_maf_vo_1__map__n, ldp_vo__nr_ip_maf]

## Displacement and part mixes

Holds for stock 430069 and MS42 0110C6. Change each group for the part that is fitted.

| Part fitted | What moves with it |
|---|---|
| Camshafts and trigger wheels | `c_cam_op_in`, `c_cam_ini_in`, `c_cor_cam_in_ref`, the `_ex` set, then VANOS maps |
| Injectors | `ip_ti_add_dly__vb`, `c_ti_min_iv`, all injection time items by old flow / new flow |
| MAF sensor and tube | MAF table, `c_maf_max_diag` |
| Intake manifold | intake volume, VO tables, `ip_maf_1_diag__n__tps_av`, DISA tables |
| Displacement | VO tables, `ip_maf_1_diag__n__tps_av`, torque maps, idle air |

[wiki: Siemens MS43#Camshaft Calibration; xdf43: ip_ti_add_dly__vb, c_ti_min_iv, c_maf_max_diag, ip_maf_1_diag__n__tps_av]
The displacement row is [assumed: VO cells are trapped air mass per stroke, which follows
swept volume; confirm that calculated manifold pressure matches a MAP sensor].

Stock groups:

| Item | M54B30 | M54B22, M54B25, all M52TU |
|---|---|---|
| `c_cam_op_in` | 239.9 | 227.9 |
| `c_cam_ini_in` | 126 | 120 |
| `c_cor_cam_in_ref` | -7.875 | -1.875 |
| MAF table | larger tube | one common table |
| `c_maf_max_diag`, kg/h | 890 | 750 |
| injector flow at 3.5 bar, g/min n-heptane | 186 | 162 (M52TU) |

`c_cam_op_ex` is 227.9 on all. [bin: MS43_MS430069_*, MS42_0110C6_*; wiki: Fuel Injector Deadtimes#BMW M54B30 OEM injectors, Fuel Injector Deadtimes#BMW M52TU OEM injectors]

- M54B30 MAF on an M52TU: plugs into the M52TU wiring; copy the MS43 M54B30 MAF table
  of the car the housing came from (E46 and Z3, E39 and E53 differ).
  Raise `c_maf_max_diag` to 890. [wiki: Siemens MS42#MAF Scalar Adjustments]
- B30 injectors on a B25 or M52TU file: start at 0.9, expect 0.87 to 0.91, let the trims
  decide. 0.87 is 162/186, both n-heptane; 0.91 is the mean of the stock fuel maps. Do not
  use 237/254 = 0.93: 237 cm3/min fits n-heptane, 254 fits gasoline. Add the B30 dead time
  and minimum time. Method: [injectors.md](injectors.md#injector-data). [wiki: Fuel Injector Deadtimes#BMW M54B30 OEM injectors, Fuel Injector Deadtimes#BMW M52TU OEM injectors]
  [assumed: fluids from the densities; trims on a warm engine settle it]
- M52TUB25 and M54B25 share bore, stroke, compression and rpm limit. The M54 has wider
  intake runners and a better air box, and its DISA maps can be copied 1:1.
  [wiki: M52TUB25 Tuning#Intake System, M52TUB25 Tuning#DISA]
- `c_tq_stnd` is 400 Nm in every MS43 stock image; raise only past that torque.
  [bin: MS43_MS430069_*]
- M50 and M52 heads can be machined to take the dual VANOS unit of the M52TU and M54.
  No calibration is documented. [wiki: M50 M52 Dual VANOS Conversion]

## Older chassis

Holds for stock 430069 and MS42. The sources give no loom table for E30, E34 or E36.
Wire from the DME side with [pinouts-ms43.md](pinouts-ms43.md).

**Vehicle speed.** MS43 reads the rear right wheel speed on X60004.22.
[wiki: Siemens MS43 Pinout#X60004 - Vehicle]

| Signal source | MS43 `c_vs_fac` | MS42 `c_vs_fac` |
|---|---|---|
| E46 ABS, stock | 6248 to 6274 | 6248 to 6270 |
| E39 (the MS43 files are MS4X ports) | 6085 (B30), 6274 (B25) | 6089 (B25, B28), 6270 (B20) |
| E53, E38 stock | 5325 (E53) | 6089 (E38 B28) |
| E30, E34, E36 differential sensor | 1096 to 1100 | 4384 |
| same, with `E3x Vehicle Speed Sensor Accuracy Improvement` | about 4384 | no patch needed |

[wiki: Siemens MS43#Differential Vehicle Speed Sensor Mod For E30/E34, Siemens MS42#Differential Vehicle Speed Sensor Mod For E30/E34, TunerPro MS43 Community Patchlist#E3x Differential Vehicle Speed Sensor Accuracy Improvement; patch43: E3x Vehicle Speed Sensor Accuracy Improvement; bin: MS43_MS430069_*, MS42_0110C6_*]

- Without the patch there is one figure, 1096 to 1100. The stock MS43 code divides the
  signal, which makes the reading coarse with a differential sensor.
- With the patch, which skips the division, the sources disagree: the wiki says 4384, the
  text inside the patchlist XDF about 1096. The wiki figure is 4 x 1096 and also the MS42 figure, so
  1096 looks like the unpatched number left in the text. Start with 4384. [assumed: from the
  ratio / the GPS test in the next line]
- A smaller number reads faster. Logged speed a quarter of GPS: the car needs 1096. Four
  times GPS: it needs 4384. Then trim for the tyre: new = old x logged speed / GPS speed.
- This changes only what the DME sees, not the dash.
- With no valid speed the limiter is `c_n_max_vs_diag`: 5248 rpm (6560 on MS43 M54B22
  and MS42 B20 to B25).
- Full load after a start needs `c_vs_min_fl` or `c_tco_min_fl`. With no speed, coolant
  must pass `c_tco_min_fl`: 72 C on M54B30 and M52TUB28. The other images hold -39.75, so
  they do not wait.
  [wiki: Siemens MS43#Engine Speed Limiter, Siemens MS43#Full Load Operation; bin: MS43_MS430069_*, MS42_0110C6_*]

**Other chassis signals.** Set the switch or suppress the fault for what is absent; see
[dtc.md](dtc.md).

| Absent in the chassis | Effect and setting |
|---|---|
| CAN cluster | no air conditioning logic, fan or heat requests; oil temperature not shown |
| Tach input from CAN | X60004.17 carries an engine speed signal [assumed: level and pulses not documented; scope it] |
| Electric fan / exhaust flap | `c_conf_ecf` = 0 / `c_conf_ef` = 0 |
| Secondary air pump | `c_conf_sap` = 1 (MS43), clear learned variants |
| Tank leak module | `c_conf_dmtl` = 0 (MS43) |
| Radiator outlet sensor | `c_conf_tco_ex` = 0 |
| Post-cat sensors | `c_conf_cat`, see [lambda.md](lambda.md) |
| Second brake switch | X60004.24 and .28 are both read; expect a plausibility fault [assumed] |

[wiki: Siemens MS43#Switches, Siemens MS43 Pinout#X60004 - Vehicle, CAN Bus ID 0x615 ICL3; xdf43: c_conf_*]

Other sides of the wiring: the MS43 cluster lamps and oil signals are wired direct from
engine to chassis, not through the DME. A cable throttle chassis keeps its cable only
with MS42. [wiki: HowTo: Convert M52TU Engine to MS43]

Single mass flywheels, common in these swaps, can produce light knock events at low rpm.
[wiki: TunerPro MS43 Community Patchlist#MIL Knock Indicator]

## Immobiliser and learned variants

- The DME is paired with EWS3 over X60004.33 by a code (ISN) in the boot section. A DME
  from another car does not start with this car's EWS. [wiki: Siemens MS43 Pinout#X60004 - Vehicle, How to connect#Up- / Downgrading Software Version]
- Ways out: `Immobilizer Bypass` (MS43 and MS42 patchlists), MS43X001 (check removed),
  or EWS sync in MS4x Flasher (beta, needs a virginised DME). See
  [flashing.md](flashing.md). [patch43: Immobilizer Bypass; patch42: Immobilizer Bypass; wiki: MS43X Custom Firmware#Immobilizer, MS4x Flasher#EWS Sync]
- Clear "learned variants" after any change of gearbox, A/C, coils, lambda layout or
  air pump. Otherwise the old variant stays stored. [wiki: Siemens MS43#Gearbox Variant Detection, Siemens MS43#Ignition Coil Detection]

## Gearboxes

| Gearbox | DME sees | Notes |
|---|---|---|
| Manual | no `EGS1`, no `SSG1` | MT limiter and speed values |
| ZF 5HP19, GM 5L40E automatic | `EGS1` | their controllers are not covered by this skill |
| SMG | `SSG1`, MS43 only | SMG controller not covered |
| ZF 8HP or Getrag DCT through CanTCU | emulated `EGS1` or `SSG1` | MS42 has no SMG protocol |

[wiki: Siemens MS43#Gearbox Variant Detection, Siemens MS42#Gearbox Variant Detection, Automatic Transmission, CanTCU Integration#Integration]

- Both manual and automatic limiter sets are in one file. Change the set the car uses,
  or both: `id_n_max_mt__gear` and `id_n_max_at__gear` (`__nvs` on MS42). See
  [limits.md](limits.md). [xdf43: id_n_max_*; xdf42: id_n_max_*]
- CanTCU wiring, coding, run-on time and the torque items: [can.md](can.md). A DCT needs
  the torque model close to real torque. [wiki: CanTCU Integration#Torque Correction]

## Intake conversions

**M50 manifold.** Holds for MS43 and MS42.

- Its intake air sensor needs a new `ip_tia__v_tia` curve; see [sensors.md](sensors.md).
- Start the intake volume tables from the Alpina B3S data, which suits this shape better
  than M54 data. Then tune VO tables and `ip_maf_1_diag__n__tps_av`.
  [wiki: Siemens MS43#Extending VO Tables For Forced Induction]
- No DISA valve: handle `id_vim_fl__n_vim`, `id_vim_pl__n_vim__maf` and stop the fault
  with `c_abc_inc_vim`. [xdf43: id_vim_fl__n_vim, id_vim_pl__n_vim__maf, c_abc_inc_vim]
  [assumed: the M50 manifold has no flap]
- Injectors in the stock M5x loom need the EV1 plug, or adapters.
  [wiki: Fuel Injector Deadtimes]

**N54 manifold** on M52TU or M54: a public adapter drawing exists. The page is unfinished
and gives no calibration. [wiki: M5x To N54 Intake Conversion#Adapter]

**S58 manifold**, boosted engines only (the page says it gains nothing without boost):

- Two piece adapter, versions for M50/M52 and M52TU/M54.
- It has a water to air charge cooler: it needs its own cooling loop and pump.
- DISA and the idle valve go. For the idle valve delete see [idle.md](idle.md); for DISA
  as above. The E46 wiring box no longer fits.

[wiki: M5x To S58 Intake Conversion#Adapter, M5x To S58 Intake Conversion#Wiring Harness Modification E46, M5x To S58 Intake Conversion#Low temperature water loop]

## Calibration order

Holds for any swap. [assumed: ordered so that each step's logs are valid for the next]

1. Pick DME, software and start image. Keep the car's original read.
2. Switches, immobiliser, fuel cap and leak test items. Clear learned variants.
3. Sensors: MAF table and `c_maf_max_diag`, intake air curve.
4. Injectors: dead time, minimum time, then every injection time item.
5. Cams and VANOS constants, overlap breakpoints, setpoint maps. Read cam adaptation
   before loading the engine.
6. Intake volume, VO tables, MAF substitute, DISA.
7. `c_vs_fac`, rpm and speed limiters, check the logged speed against GPS.
8. Idle.
9. Torque maps for the gearbox.
10. Fuel trims, then full load, then ignition with knock logs.

## Flaws to look for

- File of another engine "because it runs": B30 cam constants or MAF table on a B25 or
  M52TU. [xdf43: c_cam_ini_in, id_maf_tab__v_maf]
- MS42 injection raw values pasted into MS43, or the reverse.
- VO tables moved without `ldp_vo__nr_ip_maf`.
- `c_vs_fac` left at an ABS value with a differential sensor: speed reads far low,
  limiter and speed based functions wrong.
- Unpatched E3x sensor with 4384: speed reads a quarter. Patched with 1096: four times too
  fast, if the wiki figure is right.
- MS43 in an M52TU car with the four M52TU throttle wires still in the DME plug.
- Learned variants not cleared after the gearbox or coil change.
- A ported or MS4X-built image treated as a factory reference.

## What a log shows

- Speed zero or wrong while driving: `c_vs_fac` or the signal wire. Compare with GPS.
- Limiter at 5248 or 6560 rpm: no valid speed.
- Cam adaptation at its limit or a cam position fault: constants do not match the cams.
  [wiki: Siemens MS43#Camshaft Parameters]
- Trims far off over the whole map: injector or MAF data does not match the parts.
  Off only at some rpm: intake tables. [assumed: standard reading; confirm per
  [lambda.md](lambda.md) and [logging.md](logging.md)]

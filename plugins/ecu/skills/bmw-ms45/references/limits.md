# BMW MS45: limits and protections

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- How the rev limiter works
- Stock rev limits
- The increased limit
- Raising the rev limit
- Shaping the limiter
- Overspeed detection
- Without a speed signal
- Other rpm limits
- Vehicle speed limiter
- Torque limits by gear
- Overrun fuel cut
- Exhaust temperature
- Oil and coolant temperature
- Launch control and flat shift
- What a log shows
- Flaws to look for

Items hold for MS45.0 (4560BO) and MS45.1 (4570LO). Groups such as "L/N" or "A images" are defined in [torque-throttle.md](torque-throttle.md#scope-and-calibration-groups). E60 files (4560BN, 4570LN) have the limiter tables, controller gains, `c_n_lim_min`, `c_add_n_max_fcut` and `c_vs_max` at other addresses. [rr: 4560BN00/Engine speed limiter (MT), 4560BN00/Fuel cut threshold, 4560BN00/Vehicle speed limiter, 4570LN00/Engine speed limiter (MT), 4570LN00/Fuel cut threshold, 4570LN00/Vehicle speed limiter] Stock values for them were not compared here.

## How the rev limiter works

| Stage | Item | Action |
| --- | --- | --- |
| Soft | `id_n_max_mt`, `id_n_max_at`, `id_n_max_amt` | a PI controller lowers torque to hold this rpm |
| Hard | limit + `c_add_n_max_fcut` | fuel cut on all cylinders |

[xdf450: id_n_max_mt, id_n_max_at, id_n_max_amt, id_fac_n_max_p_mt__gear, id_fac_n_max_i_mt__gear, c_add_n_max_fcut; xdf451: id_n_max_mt, c_add_n_max_fcut] That the controller works on torque follows from its gains in Nm per rpm.

- `mt` is manual, `at` automatic, `amt` SMG. [wiki: Siemens MS45#Engine Speed Limiter]
- Each table has nine cells, 0 to 8. On `id_n_max_*` and the gain tables they are gears, 0 = no gear. [xdf450: id_fac_n_max_p_mt__gear, id_n_max_mt]
- The limiter looks ahead: `id_t_n_max_pred_mt__gear` and `id_t_n_max_pred_at__gear` hold a prediction time. In first gear the torque goes away before the limit is reached. The A and B automatics have 0 everywhere. [xdf450: id_t_n_max_pred_mt__gear, id_t_n_max_pred_at__gear; bin: 4560BO00S0AA2O, 4560BO00S0BA2O]
- **Contradiction.** The wiki says the limit works "via the electronic fuel pump control". [wiki: Siemens MS45#Engine Speed Limiter] The definitions show a torque controller and a "fuel cut-off all cylinders", which RomRaider calls "Fuel cut threshold". [xdf450: c_add_n_max_fcut; rr: 4560BN00/Fuel cut threshold] Trust the definitions: no fuel pump item is tied to an rpm limit.
- `lc_inh_fcut_n_max` 0 allows the cut in all images. `lc_ena_fcut_tot_n_max` is 1 in the 3.0 and 0 in the 2.5 and M56 images; it switches a scaling factor. [xdf450: lc_inh_fcut_n_max, lc_ena_fcut_tot_n_max; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S01J2R, 4570LO00S0OI2N]

## Stock rev limits

Basic limit, rpm. One number = all gears.

| Images | Manual | Automatic | SMG |
| --- | --- | --- | --- |
| 45.0 B30 L/N | 6520 | 6520 in 0 to 3, 6620 from 4 | 6520 |
| 45.0 B30 C | 6520 | 6520 in 0, 6620 from 1 | 6520 |
| 45.0 A, B | 6480, 6520, 6520, 6528 from 3 | 6480 in 0, 6600 from 1 | 6480 in 0, 6500 from 1 |
| 45.0 K | as A, B | 6480, 6520, 6520, 6528, 6600 from 4 | as A, B |
| 45.1 B30, B25 | 6520 | 6520 in 0, 6620 from 1 | 6520 |
| 45.1 ZHP | 6800 | 6900 in 0 to 4, **5380 from 5** | 6800 |
| 45.1 E83 | 6520 | 6520 in 0 to 3, 6620 from 4 | 6520 |
| 45.1 M56 | 6500 | 6600 | 6600 |

[bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0AA2O, 4560BO00S0BA2O, 4560BO00S0KA2B, 4570LO00S01J2R, 4570LO00S03J2R, 4570LO00S05J2R, 4570LO00S0LJ2B, 4570LO00S0OI2N]

The ZHP automatic is limited to 5380 rpm from 5th gear on. Above 225 km/h the increased table allows 6900 for a limited time, see the next section. [bin: 4570LO00S03J2R] This looks like a speed limit by gearing. Copy that table into another car and it feels like a fault in 5th.

## The increased limit

A second set of tables applies above a road speed for a limited time: `id_n_max_h_mt`, `id_n_max_h_at`, `id_n_max_h_amt`. [xdf450: id_n_max_h_mt, id_n_max_h_at, id_n_max_h_amt]

| | Speed threshold | Time |
| --- | --- | --- |
| Items | `c_vs_thd_n_max_h_mt`, `c_vs_thd_n_max_h_at`, `c_vs_thd_n_max_h_amt` | `id_t_n_max_h_mt`, `id_t_n_max_h_at`, `id_t_n_max_h_amt` |
| L/N, 45.1 E83 | manual and SMG 55 km/h, automatic 180 | 2 s |
| C | 108 | 2 s |
| 45.1 B30 | 55 | 2 s |
| ZHP | manual and SMG 55, automatic 225 | manual and SMG 2 s, automatic 0.1 s in 0 to 4, 3 s from 5 |
| K | manual and SMG 0, automatic 180 | manual and SMG 0 s, automatic 2 s |
| A, B, 45.1 B25 | 0 | 0 s |
| M56 | 55 | 0 s |

[xdf450: c_vs_thd_n_max_h_*, id_t_n_max_h_*; bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0KA2B, 4560BO00S0BA2O, 4570LO00S01J2R, 4570LO00S03J2R, 4570LO00S05J2R, 4570LO00S0LJ2B, 4570LO00S0OI2N]

There is a second time per gearbox: `c_t_max_n_max_h_mt`, `c_t_max_n_max_h_at`, `c_t_max_n_max_h_amt`, "maximum time after exceeding the VS threshold". 2 s in L/N, 45.1 B30, ZHP, E83 and in the K automatic, **0.2 s in C**, 0 in A, B, 45.1 B25, M56 and in the K manual and SMG. [xdf450: c_t_max_n_max_h_*; xdf451: c_t_max_n_max_h_*; bin: 4560BO00S0*, 4570LO00S0*] To use the increased limit both times must be above 0. How they combine is not documented. After the time the basic limit is back.

Where the increased table differs from the basic one:

- 45.0 C: manual 6700 in gear 2, SMG 6700 in gears 2 and 3. [bin: 4560BO00S0CA2R]
- 3.0 automatic: 6620 from gear 1. Differs in L/N and 45.1 E83 only in gears 1 to 3. [bin: 4560BO00S0LA2B, 4570LO00S0LJ2B]
- ZHP automatic: 6900 in all gears. [bin: 4570LO00S03J2R]
- 45.0 2.5 manual: 6528 in all gears, but with time 0. [bin: 4560BO00S0BA2O]
- 45.0 K automatic: 6528 in gear 0, 6600 from 1, and here the time is 2 s. A and B: 6528 in gear 0, time 0. [bin: 4560BO00S0KA2B, 4560BO00S0AA2O]

The wiki says to set both sets to the same value. [wiki: Siemens MS45#Engine Speed Limiter] If you raise only the basic table, the increased one is now the lower one. Which wins is not documented.

## Raising the rev limit

1. Write the new value into the basic **and** the increased table of the gearbox in the car, or better, of all three (the file does not tell which gearbox is fitted):
   - manual: `id_n_max_mt`, `id_n_max_h_mt`
   - automatic: `id_n_max_at`, `id_n_max_h_at`. ZHP: gears 5 to 8 of the basic table are the 5380 limit. Decide on them separately.
   - SMG: `id_n_max_amt`, `id_n_max_h_amt`
   - All nine cells, gear 0 too. The items have no monitor twin, so only the normal CRC changes.
2. `c_n_lim_min` is 7200. At any limit keep it about 300 rpm above the fuel cut, which is the highest cell of both tables + `c_add_n_max_fcut` (40 to 140). With 140 the stock 7200 is enough up to a limit of 6760; a limit of 7000 leaves only 60 rpm. [assumed: 300 is practice; the tightest stock file, the ZHP automatic with 6900 + 100, leaves 200] See [Overspeed detection](#overspeed-detection).
3. `c_n_max_mis_mt` and `c_n_max_mis_at` end misfire detection at 6200 or 6400 rpm (45.1: always 6400), `c_n_max_er` engine roughness at 6432, `c_n_max_load_tps_plaus` the load against throttle check at 6500. [xdf450: c_n_max_mis_mt, c_n_max_mis_at, c_n_max_er, c_n_max_load_tps_plaus; bin: 4560BO00S0*, 4570LO00S0*] Leave them.
4. Rpm axes end near 6500, see the table below. Above that the last row holds. ZHP runs 300 rpm on that row in stock. For more than 6800, move the last breakpoint and refit the last row. A shared axis moves other tables with it, see [torque-throttle.md](torque-throttle.md#one-change-many-effects).
5. At 6500 rpm the friction table is already at -70 to -79 Nm. Extrapolate it if you move its last row. [xdf450: ip_tqfr; bin: 4560BO00S0LA2B]
6. Injector duty: 100 % duty is 120000 / rpm in ms. 18.5 ms at 6500 rpm, 16.7 at 7200.
7. Dwell at 14 V is 2.4 ms and has no rpm axis, see [ignition.md](ignition.md#dwell-and-multispark). It fits at any rpm the engine reaches.
8. Automatic: the gearbox decides the shift. A higher limit changes nothing in D until the gearbox file shifts later.
9. Automatic in reverse has its own limit `c_n_max_dri_rvl` 5000. Leave it.
10. Instrument cluster zones `ip_n_max_1__toil` (orange, 5200 cold to 6360) and `ip_n_max_2__toil` (red, 5600 to 6600) are display values, M56 5000 and 4000 throughout. [xdf450: ip_n_max_1__toil, ip_n_max_2__toil; bin: 4560BO00S0*, 4570LO00S0OI2N] They do not limit. [assumed: description "instrument cluster" / set them low and rev]

Last rpm breakpoint:

| Tables | 3.0 | 2.5 | M56 |
| --- | --- | --- | --- |
| base spark RON98, RON91, VANOS fault, and the overlap offsets | 6500 | 6500 | 6400 |
| `ip_iga_min_n_maf`, `ip_iga_min_n_maf_ext`, `ip_iga_min_n_maf_pu` | 6528 | 5792 | 6400 |
| VANOS part and full load maps, pedal maps | 6500 | 6500 | 6500 |
| `ip_lamb_fl__n` | 6496 | 6496 | 6496 |
| `ip_maf_sp`, `ip_tqi_ref__n__maf`, `ip_iga_ref__n__maf` | 6528 | 6496 | 6400 |
| `ip_tqi_ref_mon`, `ip_iga_ref_mon` | 6528, L/N and 45.1 E83 6496 | 6496 | 6400 |
| `ip_tqfr` | 6500 | 6496 | 6400 |
| manifold model `ip_eff_vol_*` with an rpm axis | 6600 | 6500 | 6460 |

[xdf450: ip_iga_bas__n__maf, ip_iga_min_n_maf, ip_iga_min_n_maf_ext, ip_iga_min_n_maf_pu, ip_lamb_fl__n, ip_maf_sp, ip_tqi_ref_mon, ip_tqfr, ip_eff_vol_*; bin: 4560BO00S0*, 4570LO00S0*] One-byte rpm axes move in steps of 32 rpm and reach 8160.

M54B30: the wiki warns of crankshaft harmonics above 7000 rpm and asks for a better damper there. [wiki: Siemens MS45#Engine Speed Limiter]

## Shaping the limiter

| Item | Effect | Stock |
| --- | --- | --- |
| `c_add_n_max_fcut` | distance from soft limit to fuel cut | 140 L/N, 45.1 B30, B25, E83; 100 45.0 2.5, ZHP; 120 M56; 40 C |
| `id_fac_n_max_p_mt__gear` | P gain, Nm/rpm | 3.0: 0.5 in 1st, 0.25 in higher gears (45.1 E46 0.34 in 2nd); 45.0 2.5: 0.22 to 0.16; M56 0.31 to 0.09 |
| `id_fac_n_max_i_mt__gear` | I gain | 3.0 and 45.1 B25: 0.09, gear 0 0.02; 45.0 2.5: 0.02 to 0.035; M56 0.05 to 0.01 |
| `id_t_n_max_pred_mt__gear` | look-ahead | 3.0: 0.06 s in 1st, 0 from 5th, gear 0 0.25 (45.1 E46 0.09); 45.0 2.5: 0.19 s in 1st; M56 0.13 to 0.19 |
| `c_tqi_n_max_inc` | how fast torque comes back | 20 Nm, M56 5 |

[xdf450: c_add_n_max_fcut, id_fac_n_max_p_mt__gear, id_fac_n_max_i_mt__gear, id_t_n_max_pred_mt__gear, c_tqi_n_max_inc; bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0BA2O, 4570LO00S01J2R, 4570LO00S03J2R, 4570LO00S05J2R, 4570LO00S0OI2N] The automatic has its own tables with `_at`. The look-ahead is stored in steps of 0.03125 s.

- Hard limiter: `c_add_n_max_fcut` 20 to 40. The C images do this in stock.
- Smooth limiter: 140 or more, gains as stock. Then the controller holds the engine with spark and throttle and the cut is not reached.
- Bounces 100 to 200 rpm in 1st: too little look-ahead, or a light flywheel. Raise the prediction time in gears 0 and 1 by 0.03 s.
- Torque goes away 150 rpm before the limit in 1st: that is the prediction, not a low table.
- Boost: a soft limit held by late spark puts heat into the turbine. Use a small `c_add_n_max_fcut`, so fuel is cut early.

## Overspeed detection

`c_n_lim_min`, 7200 rpm in all images. [xdf450: c_n_lim_min; xdf451: c_n_lim_min; bin: 4560BO00S0*, 4570LO00S0*]

- The wiki says: above it the throttle closes, and the ECU stores duration, highest rpm and the number of events. [wiki: Siemens MS45#Engine Speed Limiter] The definition only says "threshold for overrevving event". [xdf450: c_n_lim_min]
- A missed downshift crosses it with the fuel already cut. Then only the record matters.
- Raise it with the limiter, see [Raising the rev limit](#raising-the-rev-limit), step 2.
- The stored events are the first thing to read when an engine arrives with bent valves.

## Without a speed signal

No rpm limit for a failed speed signal was found in either definition. [xdf450: c_n_max_*; xdf451: c_n_max_*] What still changes without speed:

- The increased limit never applies, because its speed threshold is not reached. In stock images with a time above 0 the difference is at most 180 rpm, except ZHP automatic in 5th.
- Gear is unknown on a manual, so the limiter uses the cell for gear 0. [assumed: gear is calculated from rpm and speed / log GEAR with speed 0] Write gear 0 to the full limit on a dyno or swap car. It is lower than the others in the 2.5 and automatic tables.
- The overrun tables and drive-off help see standstill.

## Other rpm limits

| Item | Stock | When |
| --- | --- | --- |
| `c_n_max_dri_rvl` | 5000 | automatic in reverse |
| `c_n_max_amt_gp` | 4000 | SMG fault, gear protection |
| `c_n_max_amt_add` | 4996 or 4992, M56 0 | offset on the limit during an SMG shift |
| `c_n_max_mtc_lih` | 1312 | throttle fault |
| `ip_n_max_mtc_cur_off__pv_av` | 1312 at 1.6 % pedal, 6500 from 10 % | throttle motor off |
| `c_n_max_mtc_lih_thd_mon` | 1632, C and M56 1504 | monitor of that limit |
| `c_n_max_thd_min` | 1312 | lowest limit the ECU accepts |

[xdf450: c_n_max_dri_rvl, c_n_max_amt_gp, c_n_max_amt_add, c_n_max_mtc_lih, ip_n_max_mtc_cur_off__pv_av, c_n_max_mtc_lih_thd_mon, c_n_max_thd_min; bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4570LO00S01J2R, 4570LO00S0OI2N]

- An SMG offset near 5000 means "no limit during the shift". The gearbox controls rpm then. [assumed: limit + 5000 is out of reach / log an SMG shift at the limit]
- An engine that will not pass about 1300 rpm has a throttle fault. It is not a limiter setting.

## Vehicle speed limiter

One item: `c_vs_max`. 255 km/h means unrestricted. [wiki: Siemens MS45#Vehicle Speed Limiter]

| Images | km/h |
| --- | --- |
| 45.0 K, L; 45.1 B30, B25, M56, E83 `0L*` | 206 |
| 45.0 A, B | 238 |
| ZHP | 250 |
| 45.0 C | 254 |
| 45.0 N, 45.1 E83 `0N*` | 255 |

[bin: 4560BO00S0KA2B, 4560BO00S0LA2B, 4560BO00S0AA2O, 4560BO00S0BA2O, 4560BO00S0CA2R, 4560BO00S0NA2B, 4570LO00S01J2R, 4570LO00S05J2R, 4570LO00S0OI2N, 4570LO00S0LJ2B, 4570LO00S0NJ2B, 4570LO00S03J2R]

- It works through rpm: `c_t_gear_vs_max_mt` and `c_t_gear_vs_max_at` are the time for calculating the rpm limit `N_MAX_VS_MAX` after a shift. So in a log it looks like a rev limiter at a constant road speed. [xdf450: c_t_gear_vs_max_mt, c_t_gear_vs_max_at]
- `c_vs_max_hys`: 4 km/h, 45.1 E46 3, M56 2. `c_vs_max_amt`: 80 km/h with an SMG fault, M56 206. [xdf450: c_vs_max_hys, c_vs_max_amt; bin: 4560BO00S0*, 4570LO00S01J2R, 4570LO00S0OI2N]
- Images L and N differ in three items only: `c_vs_max` and the highest cruise setpoints `c_vs_sp_cru_max_k` and `c_vs_sp_cru_max_m`. The same holds for 45.1 `0L*` and `0N*`. The pair LK4B and NK4B differs in six more (DMTL coding and fault records). [bin: 4560BO00S0LA2B, 4560BO00S0NA2B, 4560BO00S0LK4B, 4560BO00S0NK4B, 4570LO00S0LJ2B, 4570LO00S0NJ2B]
- The value is speed as the ECU sees it. Taller tyres without a corrected signal move the real limit up.
- The brake control unit or the gearbox can have its own limit. If the car still stops at the old speed with 255 written, look there.

## Torque limits by gear

`id_tq_p_max_mt` and `id_tq_p_max_at` hold 999 Nm in every cell. They are ready to use. Switch and method: [torque-throttle.md](torque-throttle.md#limits-and-interventions). [xdf450: id_tq_p_max_mt, id_tq_p_max_at; bin: 4560BO00S0*, 4570LO00S0*]

## Overrun fuel cut

The cut ("PUC") starts when the pedal is released, rpm is above a threshold and a delay has passed. Pops and what they need: [fuel.md](fuel.md#overrun-fuel-cut-and-pops).

**Threshold**: `ip_n_min_puc__tco__gr_mt`, `ip_n_min_puc__tco__gr_at`, with A/C `ip_n_accout_min_puc__tco__gr_mt`, `ip_n_accout_min_puc__tco__gr_at`, by coolant and gear. [xdf450: ip_n_min_puc__tco__gr_*, ip_n_accout_min_puc__tco__gr_*] Values without A/C at 90 C:

| Images | Manual | Automatic |
| --- | --- | --- |
| 3.0 | 1024 in 0 to 3, 992, 960, 928 in 6 | the same |
| 45.0 B, K | as 3.0 | 1216 in 0 to 2, 1184, 1152 |
| 45.0 A | as 3.0, 960 from 5 | 1088 in 0 to 3, 1056, 1024 |
| 45.1 B25 | as 3.0 | 1120 in 0 to 2, 1088, 1056 |
| M56 | 1056 | 1056 |

At -30 C all start at 1470 to 1920. With A/C the B30 L/N manual values are 32 rpm higher. [bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4570LO00S01J2R, 4560BO00S0BA2O, 4560BO00S0KA2B, 4560BO00S0AA2O, 4570LO00S05J2R, 4570LO00S0OI2N]

**Hysteresis**, rpm:

| Item | 3.0 | 2.5 | M56 |
| --- | --- | --- | --- |
| `id_n_hys_max_puc__gr_mt` at first | 480 | 480, A 416 | 640 |
| `id_n_hys_max_puc__gr_at` | 640 | 640, A 608 to 640 | 736 |
| `id_n_hys_min_puc__gr_mt` later | 96 | 96 | 448 |
| `id_n_hys_min_puc__gr_at` | 128 | 160, A 128 | 640 |

[bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4560BO00S0AA2O, 4570LO00S01J2R, 4570LO00S05J2R, 4570LO00S0OI2N]

- The descriptions: the large value is set when a cut begins, and is reset to the small one after `c_cycnr_hys_puc` 1080 segments. [xdf450: c_cycnr_hys_puc, id_n_hys_max_puc__gr_mt, id_n_hys_min_puc__gr_mt; bin: 4560BO00S0*, 4570LO00S0*] With three segments per turn that is 360 turns, about 11 s at 2000 rpm.
- Entry = threshold + hysteresis, fuel returns at the threshold. So the first cut of a warm 3.0 manual starts from about 1120 rpm, a second cut soon after it only from about 1500, and fuel returns near 1000. [assumed: usual hysteresis logic / log injection time over two lift-offs in a row]
- Cold, below `c_tco_min_puc_st` 62.25 C: `id_n_hys_puc_st__gr_mt` is 5600 rpm in all images. It is reset after `c_cycnr_hys_puc_st` 4200 segments, 6900 in the C images: 1400 or 2300 turns, about 55 or 90 s at 1500 rpm. In practice **no overrun cut** in the first minute after a cold start. M56 has 0 C there. [xdf450: id_n_hys_puc_st__gr_mt, c_tco_min_puc_st, c_cycnr_hys_puc_st; bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4570LO00S0OI2N]

**Delay**: `ip_t_min_pu__n__tco` by rpm and coolant, seconds.

| Images, 90 C | 1200 rpm | 2400 | 6500 |
| --- | --- | --- | --- |
| L/N, 45.1 B30, ZHP, E83 | 0.29 | 0.25 | 0.22 |
| C | 0.59 | 0.57 | 0.54 |
| K, 45.1 B25 | 0.53 | 0.48 | 0.28 |
| B | 0.78 | 0.70 | 0.30 |
| A | 0.44 | 0.33 | 0.02 |

[bin: 4560BO00S0LA2B, 4570LO00S01J2R, 4570LO00S03J2R, 4570LO00S0LJ2B, 4560BO00S0CA2R, 4560BO00S0KA2B, 4570LO00S05J2R, 4560BO00S0BA2O, 4560BO00S0AA2O] M56 is 0 everywhere. [bin: 4570LO00S0OI2N]

The table is not the only delay. Change all of them for a timed pop:

- `ip_t_min_pu_rng_l__n__tco`: the same in low range (sport). [xdf450: ip_t_min_pu_rng_l__n__tco]
- `c_t_min_pu`, `c_t_min_pu_rng_l`: with the clutch pressed or cruise active. `c_t_min_pu_vs`: standing still, so a free rev in neutral is no test of the table. 0 to 0.46 s, different per group. [xdf450: c_t_min_pu, c_t_min_pu_rng_l, c_t_min_pu_vs; rr: 4560BN00/Delay before activating trailing throttle fuel cut when car is stationary, 4560BN00/Delay before activating trailing throttle fuel cut when clutch is pressed or cruise active; bin: 4560BO00S0*, 4570LO00S0*]
- `c_t_max_pu` is the longest delay: 1.24 s in 45.0 B30 and 45.1 E83, 1.6 in B and K, 1.1 in A, 0.62 in the 45.1 B30, 0.54 in the 45.1 B25, 5 in M56. [xdf450: c_t_max_pu; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4560BO00S0AA2O, 4570LO00S01J2R, 4570LO00S05J2R, 4570LO00S0LJ2B, 4570LO00S0OI2N] A timed pop longer than this may need it raised too. [assumed: it caps the table / set 2 s in the table and log the cut]
- After engine drag control 1 s, `c_t_min_pu_msr`. In cruise 3 s, `c_t_min_puc_cru`. [xdf450: c_t_min_pu_msr, c_t_min_puc_cru]
- A fast cut for sudden load loss exists: `lc_inh_fcut_fast` is 1 (off) in 3.0 and M56 and 0 in 2.5 images. [xdf450: lc_inh_fcut_fast; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S01J2R, 4570LO00S05J2R, 4570LO00S0OI2N] A 2.5 with pops stopped by a cut that ignores the delay: look here.
- `lc_puc_teg_ena` 1 links the cut to exhaust temperature. [xdf450: lc_puc_teg_ena]
- Directions: a **longer delay** gives a pop of limited time after each lift. A **higher threshold** means no cut at all below it, so fuel burns through the whole overrun. A lower threshold cuts longer and returns fuel nearer to idle.
- For stronger or weaker engine braking: change the delay, not the threshold.

## Exhaust temperature

There is no exhaust temperature sensor in the function: it works from a model.

- Enrichment starts when the model passes `ip_teg_cop_sp`: 850 C, 870 at the last cell. With an error `ip_teg_cop_sp_lim` 820 to 830. [xdf450: ip_teg_cop_sp, ip_teg_cop_sp_lim; bin: 4560BO00S0LA2B, 4570LO00S01J2R] Tables and method: [fuel.md](fuel.md#catalyst-protection-enrichment).
- Spark retard is limited in hot exhaust: `c_teg_max_iga`, `ip_iga_dif_min_teg__teg`, see [ignition.md](ignition.md#minimum-spark).
- After header, cam or turbo changes the model is wrong. Lambda gets richer than the table after a few seconds at full load, or it does not get richer when it should. Compare with a real sensor in the manifold.

## Oil and coolant temperature

| Item | Stock | Does |
| --- | --- | --- |
| `c_toil_chk_ctl_1`, `c_toil_chk_ctl_2` | 150 or 155, 158 or 159 C | warning in the cluster |
| `c_toil_gs_max` | 152, 155 or 160 | orange warning light |
| `c_toil_max_accin` | 160; 45.1 E46 153; M56 125 or 153 | A/C off |
| `c_tco_max_accin` | 127.5; 45.1 E46 117; M56 126.75 | A/C off |
| `ip_toil_max_ivvt` | 125 to 155 by rpm | VANOS to rest, see [vanos.md](vanos.md#enable-rates-and-limits) |
| `c_tco_max_diag` | 138 | sensor fault limit |

[xdf450: c_toil_chk_ctl_1, c_toil_chk_ctl_2, c_toil_gs_max, c_toil_max_accin, c_tco_max_accin, ip_toil_max_ivvt, c_tco_max_diag; bin: 4560BO00S0*, 4570LO00S01J2R, 4570LO00S0LJ2B, 4570LO00S0OI2N, 4570LO00S0OI3N]

- **No item was found that lowers power or rpm because of oil or coolant temperature.** An overheating engine gets only spark correction by coolant (see [ignition.md](ignition.md#temperature-correction)), cam parking at low rpm, and lights. The `id_n_max_*` tables have no temperature axis, so a track car needs its own alarm or an external cut.
- Hot intake air: spark only. Boosted engines need it sorted there.
- Fan and thermostat: [devices.md](devices.md).

## Launch control and flat shift

No launch, anti-lag or flat shift function was found in either definition. Drive-off help is an anti-stall function, see [idle.md](idle.md#drive-off).

Near substitutes in the stock program:

- Gear 0 cell of `id_n_max_mt`: with the car standing it may act as a launch limit. It would also limit neutral revs and every moment the gear is not known, for example shifts. [assumed: gear 0 is used at standstill / set it to 5000 and rev the standing car]
- Wheelspin after launch: torque limit in gears 1 and 2, see [Torque limits by gear](#torque-limits-by-gear).

## What a log shows

- Soft limit: rpm flat within 20 to 50 rpm of the table, spark falling, throttle closing. Fuel cut: rpm saw-tooth and lambda spikes to lean. [adx: ENGINESPEED, IGNITIONTIMING, THROTTLEPOSITI, AFR-BANK1]
- Limit reached 100 to 200 rpm early in low gears only: look-ahead.
- Limit differs by gear in an automatic: stock behaviour, see the table.
- Flat at 5380 in 5th: ZHP automatic table.
- Rpm held at a constant road speed in any gear: `c_vs_max`. [adx: VEHICLESPEED]
- Injection time stays above zero on the overrun in the first minute, later not: the cold hysteresis.

## Flaws to look for

- Basic limit raised, increased limit stock, or only the table of the other gearbox raised.
- Limit + `c_add_n_max_fcut` above `c_n_lim_min`, or less than about 300 rpm below it.
- `lc_inh_fcut_n_max` = 1: the hard stage is off, only the torque controller is left.
- Limiter raised over 6800, all rpm axes still end at 6500.
- `id_t_n_max_h_*` set for the increased limit, `c_t_max_n_max_h_*` still 0.
- ZHP limiter tables in a car with normal B30 cams: peak power is not up there.
- `c_vs_max` 255, cruise maximum or gearbox limit forgotten.
- Pops by threshold only without A/C: the cut comes back when the compressor runs.
- `ip_n_min_puc__tco__gr_mt` below idle target + 200: rpm hunts on the overrun.

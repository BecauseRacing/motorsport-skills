# BMW MS43: throttle, torque and system monitoring

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Units and scope
- Driver's wish tables
- Dashpot (pedal release)
- Input correction (tip-in)
- Throttle closing limit
- Throttle and pedal limits
- Torque model
- Torque limit
- Torque reserve
- Interventions: ASC, DSC, MSR, EGS, SMG
- System monitoring
- Limp home
- Torque set-up on a modified engine
- MS43X001 and MS42 differences
- What a log shows
- Flaws to look for

Idle valve (ICV) control and removal: [idle.md](idle.md). Limiters: [limits.md](limits.md). Load: [load.md](load.md).

## Units and scope

Stock 430069 unless a section says otherwise. "All images" means the 13 factory 430069 calibrations
(E46 and E53). B30, B25, B22 are the M54 engines. The E39, Z3 and M52TUB28 images are ports made by
the MS4X team, not factory data [repo: ms4x-net/ms43/firmware/README.MD].

- Pedal is in °PVS: manual 0-85, automatic and SMG 0-89 with 103 at kick-down [wiki: Siemens MS43#Drive-By-Wire].
- Throttle is in °TPS. ICV duty is in %. Torque items are in Nm.
- "Indicated" torque (`tqi`) is before friction. It is not wheel or crank torque.

## Driver's wish tables

Two tables turn pedal into air: `ip_isapwm_pvs__pvs__n` for the ICV and `ip_tps_sp_pvs__pvs__n` for the
throttle. The stock engine runs on the ICV up to about 15 °PVS, then the throttle takes over
[wiki: Siemens MS43#Drivers Wish Tables].

- Both are x rpm, y pedal, and both use the axis `ldpm_n_32_3`. The pedal axes are separate:
  `ldpm_pvs_2` (ICV, tops at 27.5) and `ldpm_pvs_3` (throttle, tops at 78 on B30)
  [xdf43: ip_isapwm_pvs__pvs__n, ip_tps_sp_pvs__pvs__n]. Moving an rpm breakpoint rescales both.
- B30 cells of `ip_tps_sp_pvs__pvs__n` [bin: MS43_MS430069_E46_M54B30_EU4_LHD]:

| Pedal | 1184 rpm | 6496 rpm |
| --- | --- | --- |
| 15 | 0 | 5.8 |
| 17.5 | 1.7 | 8.1 |
| 30 | 32.5 | 28 |
| 60 | 77.5 | 70 |
| 78 | 81 | 81 |

- The ICV table reaches 100 % at 20 °PVS at every rpm on B30 [bin: MS43_MS430069_E46_M54B30_EU4_LHD].
- "Lazy pedal" fixes belong here. A steeper pedal changes only the upper rows. Leave the rows up to
  20 °PVS alone, or scale both tables, or the hand-over between ICV and throttle gets a step
  [assumed: follows from the shared range / log pedal, throttle and Idle Actuator PWM in a slow sweep].
- 81 °TPS is the stock full-pedal target. `c_tps_sp_max` is 85 and `c_tps_max` 90 in all images
  [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]. There is little flow left between 81 and 85
  [assumed: a butterfly this far open hardly restricts / compare air mass at both angles].
- A pedal change also moves where torque is limited and predicted. `ip_tqi_pvs__n__pvs` and
  `ip_tq_max__n__pvs_cor_rpl` are indexed by pedal, not by throttle [xdf43: ip_tqi_pvs__n__pvs, ip_tq_max__n__pvs_cor_rpl].

## Dashpot (pedal release)

Slows the fall of the pedal signal when the driver lifts [wiki: Siemens MS43#Drivers Wish Dashpot].

- New correction = pedal drop x `ip_pvs_dif_neg_fac__pvs_max__n` (amount) x `ip_pvs_dif_cr_neg__pvs_max__n`,
  plus the last correction x `ip_pvs_dif_cr_neg__pvs_max__n` (decay). If the corrected pedal is at or below the
  real one, the real one is used [wiki: Siemens MS43#Drivers Wish Dashpot].
- The direction of the decay table is uncertain. By that formula a larger value hangs longer. But stock cells are
  only 0.05-0.21 [bin: MS43_MS430069_E46_*M54*], which would end the dashpot within a few cycles. The factor may work as
  1 - value, and then a larger value hangs shorter [assumed: change it alone and time the pedal decay in a log].
- Rpm hang after a lift: lower the amount table first, its direction is clear
  [assumed: from the formula / log pedal and throttle after a lift].
- `lc_dhp_ltc` = 1 drops the dashpot when the clutch is pressed [wiki: Siemens MS43#Drivers Wish Dashpot].
  Stock is 0 in all images [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].
- After a flywheel or cam change also check overrun entry in [fuel.md](fuel.md#overrun-fuel-cut). A long dashpot
  delays the fuel cut.

## Input correction (tip-in)

Slows a rising pedal at part load, one table set per gear, index 0-5
[wiki: Siemens MS43#Drivers Wish Input Correction]. The items:

| Item | Does |
| --- | --- |
| `ip_pvs_cor_max_rpl_0__npvscor` .. `_5` | pedal above which slowing starts |
| `ip_pvs_cor_rpl_lgrd_0__npvscor` .. `_5` | allowed rise, °PVS per 10 ms |
| `ip_t_pvs_cor_rpl_0__npvscor` .. `_5` | longest duration, s |
| `c_pvs_cor_max_rpl` | no slowing above this pedal: B30 42.5, B25 30, B22 40 |
| `c_pvs_av_grd_max_rpl` | no slowing when the pedal moves faster than this: 60 in all |
| `c_t_dly_pvs_cor_rpl` | pause before it can act again: B30 0.2 s, B25 0, B22 0.5 |

The values are from all images [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]. The wiki prints the
B30 numbers as if they were general.

It does not act with the clutch pressed. Off: `c_pvs_cor_max_rpl` or `c_pvs_av_grd_max_rpl` = 0
[wiki: Siemens MS43#Drivers Wish Input Correction].

## Throttle closing limit

Slows a closing throttle by load and gear [wiki: Siemens MS43#Throttle Request Correction].

- Gear enables: `id_tps_req_ltc_gear_mt__gear`, `id_tps_req_ltc_gear_at__gear`. Set all six cells to 0 to
  switch it off [wiki: Siemens MS43#Throttle Request Correction].
- Stock enables: B30 all gears. B25 manual gears 1-2, automatic none; the US B25 has manual gears 1-5.
  B22 none [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].
- Rate `ip_tps_req_ltc_lgrd_*`, duration `ip_t_tps_req_ltc_max_*`, lower bound `ip_tps_req_ltc_min_*`,
  pause `c_t_dly_tps_req_ltc` (B30 and B25 0.85 s, B22 0.5 s) [xdf43: ip_tps_req_ltc_lgrd_*, ip_t_tps_req_ltc_max_*, ip_tps_req_ltc_min_*, c_t_dly_tps_req_ltc].
- The wiki's start and stop conditions contradict each other. Tune with the enables, the rate and the
  duration, whose meaning is clear.

A car that keeps pulling after a lift has three candidates: dashpot, this function, and torque reserve.
Switch them off one at a time [assumed: all three hold air after a lift / log throttle against pedal].

## Throttle and pedal limits

Values are the same in all images [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].

| Item | Value | Meaning |
| --- | --- | --- |
| `c_tps_max_diag` | 20 °TPS | largest opening in limp home [xdf43: c_tps_max_diag] |
| `c_tps_sp_stop_max` | 3.4 °TPS | throttle setpoint with the engine stopped [xdf43: c_tps_sp_stop_max] |
| `c_abc_inc_tps_1`, `c_abc_inc_tps_2` | 2, limit 20 | throttle sensor fault counters |
| `c_abc_inc_pvs_sp_1`, `c_abc_inc_pvs_sp_2` | 2, limit 48 | pedal sensor fault counters |
| `c_pvs_av_pvs_bls_bts_plaus` | 12 °PVS | brake and pedal together: pedal threshold |
| `c_n_pvs_bls_bts_plaus` | 1280 rpm | the same: rpm threshold |
| `c_vs_pvs_bls_bts_plaus` | 7 km/h | the same: speed threshold |

- Brake with throttle (left-foot braking, building boost on the brake): the check is switched by
  `lc_pvs_bls_bts_plaus_ena`, documented as 0 off, 1 on [xdf43: lc_pvs_bls_bts_plaus_ena]. All images hold
  2, which no source explains. Set 0 to be sure it is off
  [assumed: 2 may already mean off / hold 30 % pedal on the brake above 7 km/h and log throttle].
- Pedal maps of automatic and SMG cars also use shift factors such as `ip_pvs_fac_shift__*`. They act only
  with those gearboxes [assumed: from the names].

## Torque model

The ECU does not measure torque. It predicts it from static tables [wiki: Siemens MS43#Torque].

| Item | Turns | Axis end |
| --- | --- | --- |
| `ip_tqi_pvs__n__pvs` | pedal and rpm into indicated Nm | 60 °PVS |
| `ip_pvs_tqi__n__tqi` | Nm and rpm back into pedal: the largest pedal allowed during a torque reduction [wiki: CanTCU Integration#MS42 & MS43 Torque Model] | B30 320 Nm, B25 270, B22 231 |
| `ip_tqi_maf__n__maf` | load and rpm into indicated Nm | B30 599 mg/stk, 346 Nm at most |
| `ip_tqfr__n__maf` | friction | |
| `ip_iga_optm_tco_1__n__maf`, `ip_iga_optm_tco_2__n__maf` | ignition for best torque, cold and warm | |

Axis and values: [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD].

- `ip_pvs_tqi__n__tqi` must stay the inverse of `ip_tqi_pvs__n__pvs`. Its stock cells saturate at
  60 °PVS for any torque the pedal table cannot reach [bin: MS43_MS430069_E46_M54B30_EU4_LHD].
- `ip_iga_optm_tco_*` is the reference for torque reduction and for the exhaust temperature model
  [xdf43: ip_iga_optm_tco_1__n__maf, ip_iga_optm_tco_2__n__maf]. It is not the ignition map. If the engine runs
  more advance than this table, torque reduction starts from a wrong base. See [ignition.md](ignition.md).
- Torque on CAN is a percentage of `c_tq_stnd` [wiki: Siemens MS43 CAN Bus#DME1 0x316], which is 400 Nm in all images.
  DSC, EGS and SMG read that scale, and more torque than `c_tq_stnd` cannot be sent.
- Engine above 400 Nm with a CAN gearbox: set `c_tq_stnd` slightly above peak torque, best a multiple
  of 16 [wiki: CanTCU Integration#MS42 & MS43 Torque Model]. The number is broadcast, so modules that read it follow.
  Rest of the job: [can.md](can.md), section "Torque values for a CAN gearbox".
- Its monitor twin `c_tqi_stnd_mon` is 8 bit at 2 Nm, so it ends at 510 Nm [xdf43: c_tqi_stnd_mon]. Move both up
  to there. Above 510 Nm the pair cannot match
  [assumed: effect of a mismatch is not sourced / log a pull and read faults].
- Without a gearbox or DSC that reads torque there is nothing to gain: leave it at 400.

## Torque limit

`ip_tq_max__n__pvs_cor_rpl` caps indicated torque by pedal (x) and rpm (y)
[wiki: Siemens MS43#Torque Management]. B30 values [bin: MS43_MS430069_E46_M54B30_EU4_LHD]:

| rpm | 0 °PVS | 10 | 15 | 25 to 70 |
| --- | --- | --- | --- | --- |
| 704 | 225 | 268 | 374 | 400 |
| 2016 | 73 | 99 | 231 | 400 |
| 4000 | 60 | 78 | 148 | 400 |

So on a stock engine the limit acts at small pedal, where the engine makes more torque than the pedal asks for:
extra air from an ICV or throttle change, boost at part pedal, or a pedal map with much more throttle at
10-15 °PVS. At 25 °PVS and above only a model value over 400 Nm reaches it.

- Wiki method: fill the table with 65535 Nm [wiki: Siemens MS43#Torque Management]. The cell is 16 bit at 1 Nm, so
  65535 is its maximum [xdf43: ip_tq_max__n__pvs_cor_rpl].
- The wiki does not mention that the monitor holds two copies, `ip_tq_max_mon` and `ip_tq_max_mon2`. They are
  8 bit at 2 Nm, so 510 Nm is their maximum [xdf43: ip_tq_max_mon, ip_tq_max_mon2]. In all 13 factory images they
  equal the main table rounded up to an even number.
- Safer edit: raise all three together, up to 510 Nm, on matching axes
  [assumed: keeps the stock relation; whether the monitor trips with 65535 in the main table alone is not sourced / log a pull and read faults].
- First gear limit: `c_conf_tq_lim_gear` = 1 enables `c_tq_max_gear` (265 Nm). The wiki says the E53 used it
  [wiki: Siemens MS43#Torque Management]. The data disagrees: it is 0 in all images, both E53 included
  [bin: MS43_MS430069_E53_*]. It is a ready-made first gear torque limit for traction.

## Torque reserve

Adds pedal and takes ignition so torque can rise fast. On a lift it keeps air open for a moment
[wiki: Siemens MS43#Torque Reserve].

- Pedal part: factor `ip_mres_pl__n__pvs_av`, amount `ip_mres_pvs__fac_pvs_mdres_pl__n`, ramps
  `c_pvs_mres_pl_inc` (10 °PVS) and `c_pvs_mres_pl_dec` (B30 0.2, B25 and B22 0.5): fast on, slow off.
- Ignition part: `ip_mres_iga__fac_iga_mdres_pl__n`, not ramped [wiki: Siemens MS43#Torque Reserve].
- Both amount tables are 0 at 3500 rpm, so it never touches a pull above that. The ignition part is also 0 up to
  factor 0.5, which is every cell at 30 °PVS [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].
- Active only above `c_vs_pl_mres` (E46 B30 and B25 7 km/h, E53 4, B22 0) and above `c_tco_pl_mres_on` (20.25 °C)
  with the start above `c_tco_st_pl_mres_on` (35.25 °C). The B22 holds 142.5 °C in both, so it is off from
  the factory [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].
- Off: both temperatures to 143.25 °C, the top of the cell (the wiki prints 143.2)
  [wiki: Siemens MS43#Torque Reserve; xdf43: c_tco_pl_mres_on, c_tco_st_pl_mres_on].

Remove it before judging part-load ignition. The offset makes logged ignition differ from the map.

## Interventions: ASC, DSC, MSR, EGS, SMG

Requests come over CAN in % of `c_tq_stnd`. IDs and bytes: [can.md](can.md).

| Source | Request | Items (all images unless noted) |
| --- | --- | --- |
| ASC, DSC | reduce [wiki: CAN Bus ID 0x153 ASC1] | `lc_scc_asr` 1 = single cylinder cut allowed; `ip_fac_tqd_cor__tqi_asr_can` |
| MSR | raise torque when the rear wheels lock on overrun | `c_tq_max_msr` 150 Nm, US and E53 200 Nm |
| EGS | reduce for a shift, 0xFF = none [wiki: CAN Bus ID 0x43F EGS1] | `c_t_max_tqr_etcu_diag` 655.3 s |
| SMG | target torque [wiki: CAN Bus ID 0x43D AMT1] | `c_t_max_tqi_amt_diag` 0.35 s, `c_tqi_amt_diag` 60 Nm, `ip_iga_tqr_amt__n__maf` |

Values: [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]. Meaning of `lc_scc_asr` and `c_tq_max_msr`: [xdf43: lc_scc_asr, c_tq_max_msr].

- The axis of `ip_fac_tqd_cor__tqi_asr_can` is the torque DSC still **allows**: 0 % = largest reduction, 100 % (0xFF) =
  none [wiki: CAN Bus ID 0x153 ASC1]. The factor is 1 at 0 % and falls to 0 at 80 % (B25 67 %, B22 60 %). At 53 % the
  US and E53 B30 images hold 0.55, the European B30 0.25: a medium request cuts harder there
  [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]. Lower the cells for a softer cut
  [assumed: the factor weights the reduction / log torque in an intervention].
- `lc_scc_asr` = 0 leaves ignition and throttle for traction control, without injector cut. No raw air reaches the
  turbo or catalyst, but the cut gets slower [assumed: from the description / log an intervention].
- SMG: `c_tqi_amt_diag` and `c_t_max_tqi_amt_diag` have monitor copies with more room, `c_tqi_amt_diag_mon` 70 Nm and
  `c_t_max_tqi_amt_diag_mon` 0.44 s [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]. Raise them too and keep them above.
- `c_t_max_tqr_etcu_diag` limits how long a shift request may last [wiki: CAN Bus ID 0x43F EGS1]. At 655.3 s it
  practically never ends a request. A hanging gearbox request then looks like a permanent loss of power.
- Torque model errors reach the gearbox. An EGS car with a raised engine and stock model sees too little
  torque and sets its line pressure for that [assumed: EGS uses the CAN torque / gearbox slip].
- Swap without DSC: no intervention arrives. Switch the CAN timeouts off in [dtc.md](dtc.md).

## System monitoring

A second computation checks the first one. Items end in `_mon` or `_mon2`, category System Monitoring. Two 32-bit
sums protect them, one in the program and one in the calibration, in addition to the CRC16. With a wrong sum the
engine does not start [wiki: Siemens MS43#Checksums]. An edit of a `_mon` item needs the calibration sum first, then the
CRC. See [flashing.md](flashing.md).

| Watches | Items | Stock, all images |
| --- | --- | --- |
| more indicated torque than asked | `ip_tqi_dif_max_mon`, `ip_tqi_dif_max_mon2` | flat 40 Nm |
| torque that does not fall | `c_t_tqi_mon`, `c_t_tqi_mon2`; `c_tqi_sp_dec_max_mon` | 0.4 s; 6 Nm |
| load signal against throttle and rpm | `ip_maf_sub_mon`, `c_n_min_maf_diag_mon` | table; 1216 rpm |
| pedal tracks, throttle tracks | `ip_pvs_ratio_hys_mon`, `c_v_tps_ratio_hys_mon` | table; 1.09 V |
| rpm between the two computations | `c_n_32_dif_max_mon` | 640 rpm |
| MSR, SMG and cruise requests | `c_t_msr_inh_mon`, `c_t_amt_inh_mon`, `c_t_cru_inh_mon` | 10.2, 10.2, 4.04 s |
| limp-home speed limit holds | `c_n_max_mtc_lih_thd_mon`, `c_n_max_mtc_lih_thd_mon2` | 1504 rpm |

Sources: [xdf43: ip_tqi_dif_max_mon*, c_t_tqi_mon*, ip_maf_sub_mon, c_n_32_dif_max_mon, c_n_max_mtc_lih_thd_mon*; bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].
Every fault counter here steps by 2 to a limit of 24, so 12 detections in a row [xdf43: c_abc_inc_tqi_av_mon, c_abc_max_tqi_av_mon].

Change these together. Relation measured over the 13 factory images:

| If you change | Also change | Stock relation |
| --- | --- | --- |
| `ip_tqi_maf__n__maf` | `ip_tqi_ref_mon`, `ip_tqi_ref_mon2` | rounded up to even Nm |
| `ip_iga_optm_tco_2__n__maf` | `ip_iga_ref_mon`, `ip_iga_ref_mon2` | reduced 8x8 copies, own axes |
| `ip_tq_max__n__pvs_cor_rpl` | `ip_tq_max_mon`, `ip_tq_max_mon2` | rounded up to even Nm |
| `ip_maf_1_diag__n__tps_av` | `ip_maf_sub_mon` | reduced 8x8 table, own axes (compared on the B30 only) |
| `ip_pq_main_col_tq__n__tps_sum` | `ip_pq_main_col_tq_mon` | equal |
| `ip_fac_tps_isa__tps_av` | `ip_fac_tps_isa_mon` | equal, B22 differs |
| `ip_fac_pq_isa__isapwm` | `ip_fac_pq_isa_mon` | equal |
| `ip_maf_max_isa__pq_turb_sys` | `ip_maf_max_isa_mon` | equal |
| `c_tq_stnd` | `c_tqi_stnd_mon` | equal |
| `c_n_max_etc_lih` | `c_n_max_etc_lih_mon` | equal |

- The B22 images break the rule for level 2: their `ip_tqi_ref_mon2` and `ip_iga_ref_mon2` differ from level 1,
  and the B22 `ip_iga_ref_mon2` is the B30 table [bin: MS43_MS430069_E46_M54B22_*]. So "equal" is a safe target, not a law.
- The monitor has its own axes. Change the axis of the copy as well when you move a breakpoint.
- `id_*_mon2__idx` tables are test records. Do not tune them [assumed: from names and the 10-cell index].
- `lc_swi_cal_mon_cks` = 165 stops the check of the calibration sum [wiki: Siemens MS43#Disabling Calibration Checksums]. It does not
  stop the monitoring itself.

What trips it on a tuned engine [assumed: from the item meanings / fault memory plus a log of the pull]:

- A changed throttle body or an open air path: more load than `ip_maf_sub_mon` expects for that throttle.
- A torque model raised in the main table only.
- Boost: load far above the 452-539 mg/stk that `ip_maf_sub_mon` holds on B30 at large throttle.

## Limp home

Stock 430069, same in all images except where noted [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].

| Item | Value |
| --- | --- |
| `c_n_max_etc_lih` | 1312 rpm |
| `ip_n_max_diag__pvs_av` | 1312 rpm at 1.4 °PVS, 6496 from 9.8 °PVS |
| `ip_n_max_mtc_cur_off__pvs_av` | 1312 rpm at 1.4 °PVS, 6496 from 10 °PVS |
| `c_n_sp_is_lih` | 1472 rpm idle target |
| `ip_pvs_av_lih_max__n` | 35 °PVS at 992 rpm, 25 to 4000, 17 at 4992, 7 at 6016 |
| `c_pvs_lih_max_mon` | 50 % pedal after a pedal fault [xdf43: c_pvs_lih_max_mon] |
| `c_tps_max_diag` | 20 °TPS |

Reading a car [assumed: from the values]: an engine that will not pass about 1300 rpm off the pedal but revs with
pedal pressed is in throttle limp home. Fix the cause. Raising these numbers only hides it, and
`c_n_max_etc_lih` has a monitored twin. The 6496 cells in both `ip_n_max_*` tables also cap the engine in this state;
raise them with the limiter so a harmless fault does not cut early.

MS43X001 with ignition cut limiter goes back to fuel cut when it sees a fault in the electronic throttle
safety system [wiki: MS43X Custom Firmware#Engine Speed Limiter].

## Torque set-up on a modified engine

Order that keeps cause and effect readable [assumed: from the dependencies above / no torque flag and no fault in a log of the pull]:

1. Fix load first ([load.md](load.md)). The torque model is indexed by load.
2. Torque reserve off for tuning.
3. Raise `ip_tq_max__n__pvs_cor_rpl` and both copies.
4. Set `ip_iga_optm_tco_1__n__maf` and `ip_iga_optm_tco_2__n__maf` to the measured best-torque timing, and
   `ip_iga_ref_mon`, `ip_iga_ref_mon2` with them. A higher optimum also widens the gap to the real ignition, so catalyst
   protection fuel starts at less load: [limits.md](limits.md).
5. Scale `ip_tqi_maf__n__maf` and both references if load goes past the axis or the gearbox needs true torque.
   Then `ip_tqi_pvs__n__pvs` and its inverse.
6. Checksums: monitor sum, then CRC. `ms43_bin.py apply` does both.

Naturally aspirated with stock pedal map: steps 1-3 are normally enough
[assumed: load stays inside the stock axes / same check].

## MS43X001 and MS42 differences

- MS43X001 keeps all throttle, torque and monitoring items [xdf43x: ip_tps_sp_pvs__pvs__n, ip_tq_max__n__pvs_cor_rpl, ip_tq_max_mon*, ip_tqi_ref_mon*].
  The load monitor counters are renamed `c_abc_inc_load_mon`, `c_abc_max_load_mon` [xdf43x: c_abc_*_load_mon].
- MS42 splits by coolant temperature: `ip_tqi_pvs_tco_1__n__pvs`, `ip_tqi_pvs_tco_2__n__pvs`, `ip_tps_sp_pvs_tco_1__pvs__n`,
  `ip_tps_sp_pvs_tco_2__pvs__n`, `ip_isapwm_pvs_tco_1__pvs__n`, `ip_isapwm_pvs_tco_2__pvs__n` [xdf42: ip_tqi_pvs_tco_*, ip_tps_sp_pvs_tco_*, ip_isapwm_pvs_tco_*].
  Change `_tco_1` and `_tco_2` together.
- The MS42 definition has no `_mon` item and no maximum torque table. MSR limit is `c_tqi_max_msr`, 150 Nm in all
  16 stock images [xdf42: c_tqi_max_msr; bin: MS42_0110C6_*].

## What a log shows

| Question | Log | Reading |
| --- | --- | --- |
| Is the throttle where the table says? | `[adx43: ACCELERATORPED, TPS, RPM]` | compare with `ip_tps_sp_pvs__pvs__n`. Lower at the same pedal and rpm = limited by torque, limp home or DSC |
| ICV or throttle? | `[adx43: IDLEACTUATOR%]` | carries the air below about 15 °PVS |
| What cut torque? | `[adx43: STATE_TQ_INTV, tqi_etcu_can]`; `[adx43x: TQINTVASR, TQINTVMSR, TQINTVLIMIT, TQINTVGEAR, TQINTVAMT]` | stock: ASC/DSC and automatic gearbox only. MS43X001: one flag per source |
| Predicted torque | `[adx43: ENGINETORQUE]`, `[adx43x: TQITQR]` | model value. It proves a limit, not power |

The v2.9 log has intervention flags for ASC/DSC (`STATE_TQ_INTV`) and the automatic (`tqi_etcu_can`), but none for the ECU's own
torque limit. Prove that one by repeating the pull with the three torque tables raised: throttle or ignition changes, load inputs do not.

## Flaws to look for

- `ip_tq_max__n__pvs_cor_rpl` raised, `ip_tq_max_mon` and `ip_tq_max_mon2` stock.
- `ip_iga_optm_tco_2__n__maf` edited, `ip_iga_ref_mon` and `ip_iga_ref_mon2` stock.
- `_mon` item edited and only the CRC corrected: the engine will not start.
- Pedal table steepened below 20 °PVS without the ICV table.
- `ip_tqi_pvs__n__pvs` edited, inverse `ip_pvs_tqi__n__tqi` not.
- CAN gearbox on an engine above 400 Nm with `c_tq_stnd` still 400: the sent torque is clipped.
- `c_tq_stnd` raised, `c_tqi_stnd_mon` not.
- Torque reserve switched off with one temperature only.
- MS42: only one of the `_tco_1` and `_tco_2` tables edited.
- Fault counters of throttle or pedal set to 0 to hide a fault. The limp-home function stays active
  [wiki: Siemens MS43#Suppressing Diagnostic Trouble Codes].

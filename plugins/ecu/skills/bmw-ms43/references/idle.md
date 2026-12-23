# BMW MS43: idle speed

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Units and scope
- Target speed
- Base duty
- The controller
- Learned idle values
- When idle control is active
- Anti-stall
- From ICV to throttle
- ICV removal on MS43
- ICV removal on MS42
- Ignition at idle
- Cams, overlap, lumpy idle
- Setting up idle on a modified engine
- MS42 and MS43X001 differences
- What a log shows
- Flaws to look for

## Units and scope

Stock 430069 unless a section says otherwise. "All images" means the 13 factory 430069 calibrations
(E46 and E53). B30, B25, B22 are the M54 engines. The E39, Z3 and M52TUB28 images are ports made by
the MS4X team, not factory data [repo: ms4x-net/ms43/firmware/README.MD].

- ICV, ISA and "idle actuator" are the same valve. Its duty is `isapwm` in %. The internal value can go past
  100 %: the part above goes to the throttle, see [From ICV to throttle](#from-icv-to-throttle).
- `n_dif` in idle tables is target minus actual rpm: positive = engine too slow
  [assumed: sign of the P table and of the ignition table agree with it].

## Target speed

Four base tables over coolant, chosen by A/C and drive engaged [wiki: Siemens MS43#Idlespeed].
Values in rpm at 90 °C [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]:

| Item | State | B30 | B25 | B22 |
| --- | --- | --- | --- | --- |
| `ip_n_sp_is__tco` | manual, or automatic in P/N | 700 | 700 | 700 |
| `ip_acin_n_sp_is__tco` | plus A/C | 700 | 700 | 700 |
| `ip_dri_n_sp_is__tco` | drive | 620, E46 US 650 | 620, US 650 | 620 |
| `ip_dri_acin_n_sp_is__tco` | drive plus A/C | 700, E46 US 650, E53 620 | 700, US 650 | 700 |

At -30 °C `ip_n_sp_is__tco` is 1120, B22 1160. All four share the axis `ldpm_tco_4` with the base duty, heater and overrun
cut entry tables (`ip_n_min_puc__tco`, `ip_n_min_accin_puc__tco`) [xdf43: ldpm_tco_4]. Moving a breakpoint rescales them all.

Added on top:

| Item | Cause | B30 example |
| --- | --- | --- |
| `ip_n_sp_add_cs__toil` | clutch pressed, manual (drive-off help) | +45 at 90 °C oil |
| `ip_n_sp_add_cs_amt__toil` | the same for SMG | 0 |
| `ip_n_sp_add_ch_2__tco_st__km_ctr`, `ip_dri_n_sp_add_ch_2__tco_st__km` | catalyst heating 2 | up to +275 at 30 °C start |
| `ip_n_sp_add_cha_cdn_bat__cha_cdn_bat`, `ip_dri_n_sp_add_cha_cdn_bat__cha_cdn_bat` | battery charge low | +150 below 30 Ah |
| `ip_acin_n_sp_add_ccb__cha_cdn_bat`, `ip_dri_acin_n_sp_add_ccb__cha_cdn_bat` | the same with A/C | |
| `ip_n_sp_add_heat__tco`, `ip_acin_n_sp_add_heat__tco`, `ip_dri_acin_n_sp_add_heat__tco` | heater request | +150 at 90 °C, E53 0 |
| `ip_dri_n_sp_add_heat__tco` | the same in drive, not on the wiki list | +230 at 90 °C, US 200, E53 0 |
| `ip_n_sp_add_pste__ang_pste__toil` | steering near full lock | +30 to +120, B25 and B22 0 |

[wiki: Siemens MS43#Idlespeed; bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]

- `id_n_sp_min_vb__vb_mmv` holds a lowest target by battery voltage: B30 780 rpm at 10.0 V, 680 at 10.3 V. B25 and B22: 500
  [bin: MS43_MS430069_E46_*M54*]. If a B30 target set below 680 has no effect, look here. The stock drive target of 620 is
  already below it, so the floor may not always apply [assumed: from name and values / set 650 in neutral and log].
- `c_n_sp_lgrd_is` limits the change to 0.25 rpm per 10 ms, so 25 rpm per second. +200 rpm needs 8 s
  [xdf43: c_n_sp_lgrd_is; bin: MS43_MS430069_E46_*M54*].
- `c_conf_cha_cdn_bat` = 2: charge balancing on automatics only. 0 switches it off, 1 manual, 3 both
  [xdf43: c_conf_cha_cdn_bat; bin: MS43_MS430069_E46_*M54*].
- A target that "will not go down" is normally one of the additions. Zero them one by one, or log target against base.

## Base duty

One feed-forward table per target table. Duty in % at 90 °C:

| Item | B30 | B25 | B22 |
| --- | --- | --- | --- |
| `ip_isapwm__tco` | 10.6 | 10.3 | 8.7 |
| `ip_isapwm_acin__tco` | 10.6, E53 9.6 | 10.3 | 8.7 |
| `ip_isapwm_dri__tco` | 10.6, US and E53 16.3 | 16.8, US 17.3 | 12.0 |
| `ip_isapwm_dri_acin__tco` | 11.9, US 16.3, E53 15.8 | 18.3, US 17.3 | 15.0 |

Cold, -30 °C, `ip_isapwm__tco`: B30 64.5, B25 45, B22 59 [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].

- Change the target and the base duty together, else the controller runs out of range
  [wiki: Siemens MS43#Idlespeed]. Start with duty x new rpm / old rpm, then correct from the log
  [assumed: air flow at idle is near proportional to rpm].
- Correct number: at a warm, settled idle the integrator and the learned value are near 0.
- Additions: `ip_isapwm_at__tco` automatic, `ip_isapwm_ast__tco` after start with decay `ip_isapwm_ast_lgrd_dec__tco`,
  `ip_isapwm_accin__tq_acc__tam` A/C compressor, `ip_isapwm_ecf_add__ecfpwm` cooling fan,
  `ip_isapwm_add_pste__ang_pste__to` steering [xdf43: ip_isapwm_at__tco, ip_isapwm_accin__tq_acc__tam, ip_isapwm_ecf_add__ecfpwm].
- Cranking: `ip_isapwm_sp_st__tco__n` for the valve, `ip_tps_sp_st__tco__n` for the throttle. The integrator starts
  from `ip_isapwm_ini_i_st__tco` [xdf43: ip_isapwm_sp_st__tco__n, ip_isapwm_ini_i_st__tco].

## The controller

| Part | Item | B30 |
| --- | --- | --- |
| P | `ip_isapwm_p_is__n_dif_cor` | -3.5 % at -320 rpm, 0 from -20 to +40, +0.8 at +80, +7.4 at +200 |
| I towards the target | `ip_isapwm_pos_i_is__n_dif_cor` | -0.18 to +0.16 per step |
| I away from it | `ip_isapwm_neg_i_is__n_dif_kor` | -0.27 to +0.20 per step |
| D on falling rpm | `ip_isapwm_d_is__n_grd` | 0 at -512 rpm/s, 8.6 at -1248, 19.9 at -3008, all images |
| Temperature weight | `ip_isapwm_tco_fac_is__tco` | 1.23 at -30 °C, 0.75 at 90 (B25, B22: 1.0) |

Roles: [xdf43: ip_isapwm_p_is__n_dif_cor, ip_isapwm_pos_i_is__n_dif_cor, ip_isapwm_neg_i_is__n_dif_kor, ip_isapwm_d_is__n_grd, ip_isapwm_tco_fac_is__tco].
Values: [bin: MS43_MS430069_E46_M54B30_EU4_LHD]. The last letter group of the "away" table really is `kor`.

Integrator limits, in % duty:

| Item | B30 | B25 | B22 | Text in the definition |
| --- | --- | --- | --- | --- |
| `c_isapwm_i_max`, `c_isapwm_i_min` | 2.0, 0.5 | 2.0, 0.5 | 3.0, 0 | idle, vehicle stopped |
| `c_isapwm_i_max_is`, `c_isapwm_i_min_is` | 24, -10 | 24, -10 | 12, -8 | idle, vehicle running |
| `c_isapwm_vs_i_max_is`, `c_isapwm_vs_i_min_is` | 1.0, 0.2; E53 1.5, 0.7 | 4.0, 0.8 | 4.0, 0 | idle, vehicle running, no A/C |

[xdf43: c_isapwm_i_max, c_isapwm_i_max_is, c_isapwm_vs_i_max_is; bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]

- The first two descriptions cannot both be right. By the values, `c_isapwm_i_max_is` is the wide limit of a normal idle at
  standstill and `c_isapwm_i_max` a narrow one outside idle [assumed: the A/C twin `c_isapwm_accin_i_max` is described as
  "out of idle" / widen one at a time and log].
- Rolling with the clutch in, the range is only 0.8 % on an E46 B30. A wrong base duty shows there first: rpm hangs or dips while
  coasting to a stop, and is fine at standstill [assumed: from the limits / log duty while rolling].
- Slow hunting: I too strong. Fast hunting with ignition moving: ignition correction too strong or too much overlap
  [assumed: the air path is slow, ignition is fast / log both against rpm].

## Learned idle values

- Limits `c_isapwm_ad_max_is` 12.5 (B22 11) and `c_isapwm_min_ad_is` -10 % (B22 -9). Separate values are learned with A/C
  on [xdf43: c_isapwm_ad_max_is, c_isapwm_accin_max_ad_is].
- Learning window: coolant from `c_tco_ad_min_is` 78 °C (B25 and B22 80.25) to `c_tco_ad_max_is` 110.25 (B22 105)
  [bin: MS43_MS430069_E46_*M54*].
- After any idle calibration change clear the idle adaptations [wiki: Siemens MS43#Idle Control Valve Delete]. Else the old value adds to the
  new base.
- With coolant held below the window (78 °C on B30, 80.25 on B25 and B22) idle never learns.

## When idle control is active

- Pedal below `c_thr_is` 0.60 °PVS, hysteresis `c_thr_is_hys` 0.45, all images.
- rpm within `c_n_dif_max_is` of the target: B30 525, B25 and B22 700. Rolling: `c_n_dif_max_vs_is` B30 425, others 200
  [xdf43: c_n_dif_max_is; bin: MS43_MS430069_E46_*M54*].

A pedal sensor that rests above 0.6 ° never enters idle: rpm hangs and nothing learns.

## Anti-stall

Three functions catch a falling engine:

| Function | Items | B30 | B25 | B22 |
| --- | --- | --- | --- | --- |
| Integrator kick when rpm falls faster than | `c_n_grd_isapwm_i_add` | -928 rpm/s | -800 | -800 |
| .. adds | `c_isapwm_add_i` | 1.25 % | 1.0 | 1.0 |
| Low rpm catch, throttle, by rpm below target | `ip_tps_sp_pvs_add_low_n__n_dif__` | 1.5 ° at 120, 7 at 400, 11 at 600 | 1.75 at 120, 10 at 280, 20 at 512 | 1.7 from 180 |
| Low rpm catch, ICV | `ip_isapwm_pvs_add_low_n__n_dif__` | 2, 5, 10 % | 2, 5, 20 % | 12 % |
| Catch rpm on the way down | `ip_n_max_inf__tco` | 1248 at 90 °C | 1248 | 1248 from 70 °C |

[xdf43: c_n_grd_isapwm_i_add, c_isapwm_add_i, ip_n_max_inf__tco; bin: MS43_MS430069_E46_*M54*]

- The last column of both catch tables is 0 on B30 and B25: no help once rpm is rising or steady.
- `c_n_dif_low_n` 40 rpm and `c_n_grd_low_n` -224 rpm/s arm the catch on B30 and B25. B22 holds 124 and 4000, so there the
  gradient condition is always met [assumed: from the names and values].
- Light flywheel, stall after a throttle blip: raise `ip_n_max_inf__tco` by 100-200 rpm and `c_isapwm_add_i` to 2-3 %. If fuel comes back
  too late, raise `ip_n_min_puc__tco` and `ip_n_min_accin_puc__tco` too: the stock cut entry (B30 1024 rpm warm) lies below the catch rpm.
  Then the dashpot in [torque-throttle.md](torque-throttle.md), though more of it hides a weak idle and gives rpm hang
  [assumed: start values from the item roles / log a blip]. Overrun cut: [fuel.md](fuel.md).

## From ICV to throttle

`ip_pvs_isa_isapwm__isapwm` turns idle duty into virtual pedal, which the pedal tables turn into throttle
[wiki: Siemens MS43#Idle Control Valve Delete].

| Duty, B30 | 0 | 12 | 41 | 75 | 110 | 158 | 190 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| °PVS | 0 | 5 | 12.5 | 15 | 17.5 | 18.7 | 21 |

[bin: MS43_MS430069_E46_M54B30_EU4_LHD]

- At 700 rpm, 75 % gives no throttle and 109 % gives 1.70 °TPS [wiki: Siemens MS43#Idle Control Valve Delete].
- B25 and B22 end at 175 % and 20 °PVS [bin: MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD].
- So on a stock car the throttle helps idle only when the valve is full open: dirty valve, very cold start, big engine
  on a small valve.
- `ip_isapwm_cor_isa__isapwm_tps` linearises the valve: input 0 to 100 % gives 10 to 95 %, the same in all images
  [xdf43: ip_isapwm_cor_isa__isapwm_tps; bin: MS43_MS430069_E46_*M54*].

## ICV removal on MS43

Unplug the valve. Best: remove it and plug the manifold port. A valve left in place must be sealed
[wiki: Siemens MS43#Idle Control Valve Delete]. Items and B30 values
[wiki: ICV Delete Values#M54B30 ICV Delete Values]. Stock is the E46 B30; other engines where noted:

| Item | Stock | Set to | Why |
| --- | --- | --- | --- |
| `c_n_isa_diag` | 1600 | 8160 | valve check never runs |
| `c_abc_inc_isa_1`, `c_abc_inc_isa_2` | 2 | 0 | no valve codes |
| `ip_fac_pq_isa__isapwm` and `ip_fac_pq_isa_mon` | 1 to 1.90 | 1 | no valve in the air model |
| `ip_maf_max_isa__pq_turb_sys` and `ip_maf_max_isa_mon` | 64 to 0 kg/h | 0 | no valve air flow |
| `ip_isapwm_cor_isa__isapwm_tps` | 10 to 95 | 0 | valve output off |
| `ip_fac_isapwm_accin_cor__pvs_cor`, `ip_fac_isapwm_cor__pvs_cor_rpl__` | 0.6 to 1 (E53 0.86 to 1, B25 and B22 1); 0 to 1 | 0.99998 | no weighting by pedal |
| `ip_fac_pvs_isa__pvs_cor_rpl__n` | table | 1.0 | the same for the throttle path |
| `ip_isapwm_pvs__pvs__n` | table | 0 | pedal no longer opens the valve |
| `ip_cam_sp_in_isapwm_min__isapwm_` | to -15 ° (B22 -10.1) | 0 | no cam shift at low duty |
| `ip_iga_isapwm_min_is__isapwm__ma` | to -12 ° (B22 -10.1) | 0 | no retard at low duty |
| `ldp_isapwm__pvs_isa_isapwm` | ends 180, 190, 190 (B25, B22 175) | 0, 12, 17.5, 26, 41, 75, 110, 158, 171, 180, 190, 200 | full range |
| `ip_pvs_isa_isapwm__isapwm` | see above | 0, 5.75, 6.05, 6.45, 7.11, 8.47, 9.34, 10.43, 10.72, 10.91, 11.11, 11.31 | duty now moves the throttle |
| `ip_tps_sp_pvs__pvs__n` | 0 at small pedal | wiki table | throttle must open from the first pedal degree |

- The last two rows matter most. Without the new `ip_tps_sp_pvs__pvs__n` the engine has no air between idle and
  about 15 °PVS.
- The wiki pedal table uses the B30 axes `ldpm_n_32_3` and `ldpm_pvs_3`. On B25 the first pedal points are 5 and 10 instead of 1.0 and 7.5, on B22
  1.0 and 2.0, with other low rpm points [bin: MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD]. Copy both axes
  too. The only other table on them is `ip_isapwm_pvs__pvs__n`, which is 0 now [xdf43: ldpm_n_32_3, ldpm_pvs_3].
- Cranking has its own throttle table, not on the wiki list. `ip_tps_sp_st__tco__n` is 0.1-0.6 ° warm on B30, but 0 from 0 °C up on B25 and
  B22 [bin: MS43_MS430069_E46_*M54*]. If the engine fires only with some pedal, raise it
  [assumed: the valve gave the start air / log throttle while cranking].
- Their throttle bodies are smaller: scale the values of `ip_pvs_isa_isapwm__isapwm` up by the ratio of throttle areas as a start
  [wiki: Siemens MS43#Idle Control Valve Delete].
- `_mon` tables are changed, so the calibration sum must be corrected as well as the CRC
  [wiki: Siemens MS43#Idle Control Valve Delete]. See [flashing.md](flashing.md).
- Clear idle adaptations, then let it learn warm.
- Dead now: the ICV half of the low rpm catch and of `ip_isapwm_sp_st__tco__n`, unless their duty goes through the new table
  [assumed: not sourced / log throttle in a stall catch].
- Cost: the throttle has coarse steps near closed, so idle is less smooth with load changes such as A/C or steering lock.
  Lean on idle ignition for the fast part [assumed: small angle, large flow change / compare rpm error before and after].

## ICV removal on MS42

Same idea, other names and numbers [wiki: ICV Delete Values MS42].

- No `_mon` items and no A/C weighting table in the MS42 definition. `c_n_isa_diag` is 608 in stock [bin: MS42_0110C6_*].
- Names that differ: `ip_isapwm_cor_isa__isapwm_mmv`, `ip_fac_isapwm_cor__pvs_cor__n`, `ip_fac_pvs_isa__pvs_cor__n`,
  `ip_cam_sp_in_isapwm_min__isapwm__`, `ip_iga_isapwm_min_is__isapwm`
  [xdf42: ip_isapwm_cor_isa__isapwm_mmv, ip_fac_isapwm_cor__pvs_cor__n, ip_fac_pvs_isa__pvs_cor__n, ip_cam_sp_in_isapwm_min__isapwm__, ip_iga_isapwm_min_is__isapwm].
- Pedal tables exist twice. Set `ip_isapwm_pvs_tco_1__pvs__n` and `ip_isapwm_pvs_tco_2__pvs__n` to 0, fill `ip_tps_sp_pvs_tco_1__pvs__n` and
  `ip_tps_sp_pvs_tco_2__pvs__n`.
- `ip_pvs_isa_isapwm__isapwm`: 0, 5.38, 7.43, 9.07, 11.51, 13.57, 14.91, 15.62, 16.04, 16.18, 16.31, 16.44. Its axis must be set too.
- Trap: the wiki table starts at 1.0 °PVS, but `ldpm_pvs__tps_sp_pvs_tco_1` starts at 5.0 in all 16 stock images
  [bin: MS42_0110C6_*]. Paste only the cells and the first row works at 5 ° instead of 1 °. Write the axis as well.
- The wiki rpm axis is that of TUB28, TUB25 and TUB24. `ldpm_n_1_6` on TUB20 starts 416, 512, 640, 960 instead of 96, 416, 640, 1056
  [bin: MS42_0110C6_*].

## Ignition at idle

Fast torque control is ignition. The air path is slow.

| Item | Does |
| --- | --- |
| `ip_iga_tco_1_is_ivvt__n__maf`, `ip_iga_tco_2_is_ivvt__n__maf` | base angle, cold and warm |
| `ip_iga_n_dif_is__n_dif_cor` | correction by rpm error |
| `ip_iga_n_dif_is_cs__n_dif_cor` | a second correction table, for the clutch state [assumed: from the name] |
| `ip_iga_fac_is__tco` | weight of the correction: B30 0.43 to 0.63, B25 and B22 0.80 to 1.0 |
| `c_iga_vs_cor_max_is`, `c_iga_vs_cor_min_is` | limits above `c_vs_iga_is_cor`: B30 +8.25, -3; others +47.6, -10.1 |
| `ip_igab_is__n__maf` | base angle with a VANOS fault |

[xdf43: ip_iga_n_dif_is__n_dif_cor, ip_iga_fac_is__tco, c_iga_vs_cor_max_is, c_vs_iga_is_cor, ip_igab_is__n__maf; bin: MS43_MS430069_E46_*M54*]

- B30 warm base is 5-6 ° at 580-980 rpm and 76-125 mg/stk. It falls to -7.5 at 580 rpm and 425 mg/stk
  [bin: MS43_MS430069_E46_M54B30_EU4_LHD].
- B30 correction: +5.6 ° when 20 rpm slow, +12 at 40, +17 at 160; -14 when 60 rpm fast, -28.5 at 320. Weighted by 0.63 warm
  [bin: MS43_MS430069_E46_M54B30_EU4_LHD].
- Keep the base well below best torque. The gap is the torque reserve the correction uses. Idle timing raised to 20 ° idles "strong" and
  stalls easily [assumed: no advance left to add torque / log ignition while loading the engine].
- Quiet, steady idle: smaller slope around 0. Engine that dips: more advance at +20 to +80
  [assumed: from the table axis / log rpm error and ignition].

## Cams, overlap, lumpy idle

Idle cam targets: `ip_cam_sp_tco_1_in_is__n__maf_iv`, `ip_cam_sp_tco_1_ex_is__n__maf_iv` cold, `ip_cam_sp_tco_2_in_is__n__maf_iv`,
`ip_cam_sp_tco_2_ex_is__n__maf_iv` warm [wiki: Siemens MS43#Lumpy Idle / Ghost Cam].

- B30 warm: intake mostly 118.5 °, 96 to 126; exhaust -105, a few cells -93 to -100 [bin: MS43_MS430069_E46_M54B30_EU4_LHD].
- More overlap = intake number down, exhaust number towards -80. Full overlap: intake 80 or 86 by engine, exhaust -80
  [wiki: Siemens MS43#Lumpy Idle / Ghost Cam]. Limits and sensors: [vanos.md](vanos.md).
- Raise `c_n_min_er` (stock 512 rpm) above idle speed, else misfire detection shuts cylinders off
  [wiki: Siemens MS43#Lumpy Idle / Ghost Cam]. See [limits.md](limits.md).
- Overlap changes the air model: another VO table is used, so load, fuel and ignition cells move. Correct load first, see [load.md](load.md).
- Exhaust gas that stays in slows burning. Give more idle base angle (5-10 ° more) and 100-200 rpm more target, then new base duty
  [assumed: start values / smallest rpm swing at the same air flow].
- Lambda integrators swing with raw oxygen from misfire: the sensor reads lean and the trim adds fuel
  [assumed: a narrowband sees oxygen, not fuel / compare plugs or a wideband before correcting fuel].
- Real cams: put the idle targets where overlap is smallest and add rpm only as needed [assumed: least residual gas / same log].
- To tune one set only, force the cold maps: `ip_fac_is_ivvt__tco__tco_st`, `ip_fac_cam_sp_in_is__tco__tco_st`,
  `ip_fac_cam_sp_ex_is__tco__tco_st`, `ip_fac_pl_ivvt__tco__tco_st`, `ip_fac_cam_sp_in_pl__tco__tco_st`, `ip_fac_cam_sp_ex_pl__tco__tco_st`
  all at 1.0 [wiki: Siemens MS43#Map Reduction]. First copy the warm values into every `_tco_1` table. `ip_tib__n__maf`, `ip_igab_is__n__maf` and
  `ip_igab__n__maf` stay in use in a VANOS fault.
- B22 stock holds 0 in the whole `ip_fac_is_ivvt__tco__tco_st` [bin: MS43_MS430069_E46_M54B22_*]: its idle fuel and ignition always come from `_tco_2`.

## Setting up idle on a modified engine

Order [assumed: from the dependencies above / each step holds when the next is changed]:

1. No air leaks, throttle and pedal adaptation done, engine at 90 °C, A/C and fan off.
2. Switch the additions off: catalyst heating 2 and charge balancing.
3. Load right at idle, base fuel at lambda 1 with trims near 0. See [lambda.md](lambda.md).
4. Target speed and base angle.
5. Base duty until the integrator is near 0. Repeat with drive engaged and with A/C.
6. Rolling: clutch in from 3000 rpm at 30 km/h. Then blip. Tune anti-stall and dashpot last.
7. Cold: base duty by temperature from logs of several cold starts, not from one.
8. Restore the additions. Clear adaptations.

Big injectors idle badly for one more reason: small pulses near dead time. See [injectors.md](injectors.md).

## MS42 and MS43X001 differences

- MS42 warm targets: E46 720 rpm, E39 750, Z3 770, E38 780. The Z3 TUB28 right-hand drive image holds 720. Base duty 9.8-13.1 %
  [bin: MS42_0110C6_*].
- MS42 `c_n_grd_isapwm_i_add` is -928 rpm/s on TUB28 and -4096 on the smaller engines [bin: MS42_0110C6_*].
- MS42 spells the "away" table `ip_isapwm_neg_i_is__n_dif_cor` [xdf42: ip_isapwm_neg_i_is__n_dif_cor].
- MS43X001 splits idle ignition by fuel: `ip_iga_ron98_is__n__maf`, `ip_iga_e85_is__n__maf`
  [xdf43x: ip_iga_ron98_is__n__maf, ip_iga_e85_is__n__maf]. Items: [ms43x.md](ms43x.md).

## What a log shows

| Question | Log | Reading |
| --- | --- | --- |
| Valve working range | `[adx43: IDLEACTUATOR%, IDLEDUTY%]` | warm B30 about 10-20 %. Near 100 % = blocked valve or base far off |
| Air leak | same, plus `[adx43: LAMBDA1%, LAMBDA2%]` | duty very low and trims positive on both banks |
| Valve or throttle | `[adx43: TPS]` | above 0 at idle = duty past the valve range, or an ICV delete |
| Idle state | `[adx43: FD2C.6IDLE]`, `[adx43x: ISSTATE]` | 0 at closed pedal = pedal rest value or rpm window |
| Controller | `[adx43x: ISAPWMIS, ISAPWMISA]` | MS43X001 |
| Ignition work | `[adx43x: IGAAVG]` with `[adx43: RPM]` | mirror image of rpm error |
| Overlap | `[adx43x: CAMAVIN, CAMAVEX]` | cams must reach target. Low oil pressure at idle makes them drift |

## Flaws to look for

- Target raised, base duty stock.
- `_tco_2` table changed, `_tco_1` stock: good warm, bad cold. On B22 the `_tco_1` idle fuel and ignition edits do nothing.
- Drive or A/C variants forgotten.
- ICV delete with the B30 table on another engine's axes, or `_mon` twins left stock.
- ICV delete with an open port: high idle, no control.
- Idle base angle close to best torque.
- Adaptations not cleared after a change.
- More overlap with `c_n_min_er` still 512.

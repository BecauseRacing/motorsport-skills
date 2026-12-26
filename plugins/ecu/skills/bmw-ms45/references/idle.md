# BMW MS45: idle speed

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Units and signs
- Target speed
- Other targets that can win
- The monitor cap
- Raising the idle
- The controller
- Learned torque
- Torque reserve
- Start
- Catalyst heating
- Drive-off
- Anti-stall and limp home
- Big cams and light flywheels
- What a log shows
- Flaws to look for

Items hold for MS45.0 (4560BO) and MS45.1 (4570LO). Groups such as "B30 L/N" or "A images" are defined in [torque-throttle.md](torque-throttle.md#scope-and-calibration-groups). E60 files (4560BN, 4570LN) have the setpoint tables of this page at other addresses. [rr: 4560BN00/Nominal idle speed*, 4570LN00/Nominal idle speed*]

## Units and signs

- Idle control works in **Nm**, not in valve duty. It asks for torque, and the air and spark paths deliver it. [xdf450: ip_p_d_is, ip_tq_i_is] So there is no base duty table to retune when you change the target.
- Speed deviation in the tables is target minus actual: positive = engine too slow. [assumed: positive rows hold positive torque / hold rpm above target and log spark]
- Speed gradient axes display 480 to 6496 rpm/s. The number 4096 stands for zero: below it rpm falls, above it rpm rises. Real gradient = display - 4096. The axis is one byte of 32 rpm/s per count, so zero is raw 128. [assumed: sister axes with the same factor carry an offset of -4096 (`ip_tq_drof_mon`, `ip_tq_dif_p_d_is_max_mon`), and the PD torque is 0 between 4032 and 4256 at zero deviation / log a slow fall and compare]
- `ip_n_sp_is_pl` shows a torque axis of 904 to 1004 Nm (B30) or 944 to 1024 (45.0 2.5). The definition forgot the offset of -1024, so it is -120 to -20 or -80 to 0 Nm. The raw words are 28928 to 32128, and every torque table with the factor 1/32 and this range, `ip_tqfr` for one, has the offset. [assumed: same scale as `ip_tqfr` / none of the sources says it]

## Target speed

Four tables over coolant, chosen by A/C and drive engaged. [wiki: Siemens MS45#Idle Speed]

| Item | State | -30 C | 9.75 C | 30 C | 60 C | 90 C |
| --- | --- | --- | --- | --- | --- | --- |
| `ip_n_sp_is` | manual, or P/N | 1120 | 850 | 775 | 720 | 700 |
| `ip_acin_n_sp_is` | same with A/C | 1120 | 850 | 775 | 720 | 700 |
| `ip_dri_n_sp_is`, K, L, N and 45.1 E83 | drive | 1050 | 790 | 700 | 700 | 700 |
| `ip_dri_n_sp_is`, A, B, C and 45.1 E46 | drive | 1050 | 790 | 700 (A 687) | 620 (A 600) | 600 |
| `ip_dri_acin_n_sp_is` | drive with A/C | | | | | 700, A 670 to 680 |

[bin: 4560BO00S0LA2B, 4560BO00S0KA2B, 4560BO00S0BA2O, 4560BO00S0CA2R, 4560BO00S0AA2O, 4570LO00S01J2R, 4570LO00S0LJ2B]

- A images are a little lower in neutral: 838 at 9.75 C, 750 at 30, 700 from 60. M56: 1160 at -30 C, 700 from 60, in drive 620. [bin: 4560BO00S0AA2O, 4570LO00S0OI2N]
- All four tables, both limp home targets, the tester offset `ip_fac_n_sp_ofs_kwp` and `ip_t_ast_min_n_sp_is_cs` share one coolant axis. Move a breakpoint and eight tables move. [xdf450: ip_n_sp_is, ip_acin_n_sp_is, ip_dri_n_sp_is, ip_dri_acin_n_sp_is, ip_n_sp_is_lih, ip_dri_n_sp_is_lih, ip_fac_n_sp_ofs_kwp, ip_t_ast_min_n_sp_is_cs]
- `c_n_sp_lgrd_is` limits how fast the target moves: 0.25 rpm per 10 ms, so 25 rpm per second. MS45.0 2.5: 0.125. [xdf450: c_n_sp_lgrd_is; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0*] A step of 200 rpm between two targets takes 8 to 16 s. [assumed: the limit works on every change / log the first minute]

## Other targets that can win

| Item | When | Stock |
| --- | --- | --- |
| `ip_n_sp_is_pl` | part load, rolling | B30 820 at the lowest torque and rpm to 690, 2.5 870 to 700, 45.1 E46 800 to 690, M56 all 0 |
| `ip_n_sp_is_cs` | manual, drive-off support | see [Drive-off](#drive-off) |
| `ip_n_sp_ch`, `ip_dri_n_sp_ch` | catalyst heating | see [Catalyst heating](#catalyst-heating) |
| `c_n_sp_heat_mt`, `c_n_sp_heat_at` | heater request | 850 |
| `c_n_sp_toil_at` | automatic, oil above `c_toil_min_n_sp_at` 140 C | 750, M56 800 |
| `c_n_sp_is_ars_mt`, `c_n_sp_is_ars_at` | active roll control | 500 B30, 600 45.0 2.5, 0 45.1 B25, **900 M56** |
| `c_n_sp_is_pste_2_mt`, `c_n_sp_is_pste_2_at` | power steering pump | same |
| `c_n_sp_ofs_kwp_min`, `c_n_sp_ofs_kwp_max` | offset written by a tester | -60 to +100 or +120 |

[xdf450: ip_n_sp_is_pl, c_n_sp_heat_mt, c_n_sp_heat_at, c_n_sp_toil_at, c_toil_min_n_sp_at, c_n_sp_is_ars_*, c_n_sp_is_pste_2_*, c_n_sp_ofs_kwp_*; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S01J2R, 4570LO00S0OI2N]

- The highest request wins. [assumed: 500 and 600 rpm entries would otherwise pull the idle below 700 / set the heater value to 1000 and log]
- That makes 0, 500 and 600 rpm entries harmless in stock. The 900 of M56 is not: with one of these requests active it idles at 900.
- The name of `c_n_sp_toil_at` fits: "minimum idle speed" with hot oil. [xdf450: c_n_sp_toil_at]
- Warm engine at 750 instead of 700 in an automatic: look at oil temperature before you look at the tables.
- An offset stored by a dealer tool survives a calibration edit. If the logged idle differs from the table by a round number, read the offset with a tester. [assumed: stored in the adaptation memory / clear adaptations and log]

## The monitor cap

`ip_n_sp_is_mon_max_mon` is the highest idle target the process monitoring accepts, by coolant. [xdf450: ip_n_sp_is_mon_max_mon] The wiki does not mention it.

| Images | Points |
| --- | --- |
| all except C and M56 | 1408 at -30 C, 1216 at 0, 1088 at 30, 1056 at 60, 1024 at 120 |
| 45.0 C | 1152 at -12, 1088 at 36, 992 at 51, 928 at 60, 832 at 80 |
| M56 | 1216 at 0, 1056 at 17 to 33, 896 at 45, 864 at 80 |

[bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4560BO00S0CA2R, 4570LO00S01J2R, 4570LO00S0OI2N]

- A warm target above about 1030 rpm needs this table too. On a C image the limit is 832, so a warm 850 is already too much. On M56 it is 864: 700 + 150 just fits.
- It lies in the monitor block at +0x240 to +0x7C7. Correct the monitoring sum after the edit, see [flashing.md](flashing.md#checksums-and-signature).
- Stock passes it in three cases: the heater target of 850 on a C image, the active roll control and power steering targets of 900 on a warm M56, and the limp home target of 1100 in all. So a target above the cap is not proven to set a fault.
- What happens above the cap is not in the sources. Either the target is clipped in the second calculation, or a torque fault is stored after some seconds at idle. [assumed: item name and block / raise the target alone and read codes]

## Raising the idle

1. Raise the **lowest** cells of the four target tables up to the wanted idle. Cells that are already higher stay. [wiki: Siemens MS45#Idle Speed] Adding the number to every cell also lifts the cold idle.
2. Add the same number to every cell of `ip_n_sp_is_pl`, `ip_n_sp_is_cs`, `ip_n_sp_ch` and `ip_dri_n_sp_ch`. [wiki: Siemens MS45#Idle Speed] On M56 leave the zeros of `ip_n_sp_is_pl`: the table is not in use there. [bin: 4570LO00S0OI2N]
3. Check the result against the monitor cap.
4. Check the overrun cut. Warm it starts near 930 to 1020 rpm plus hysteresis, see [limits.md](limits.md#overrun-fuel-cut). Keep at least 200 rpm between idle and the return of fuel, or the engine hunts on the overrun. [assumed: 200 rpm is practice / log a coast down to idle]
5. Check the spark rows for the new rpm. The base maps have rows at 600 and 900 rpm: an idle of 850 reads mostly the second one. The warm idle VANOS maps have their own rpm axis.

To lower a cold idle only, edit the cells below 30 C.

## The controller

| Part | Item | Path |
| --- | --- | --- |
| P and D, open drivetrain | `ip_p_d_is` | fast, through spark |
| P and D, open drivetrain | `ip_p_d_is_slow` | slow, through air |
| P and D, closed drivetrain | `ip_p_d_dt_is`, `ip_p_d_dt_is_slow` | both |
| I, open drivetrain | `ip_tq_i_is` | |
| I, closed drivetrain | `ip_tq_i_dt_is` | |
| Coolant weight | `ip_fac_p_d_fast_tco_is`, `ip_fac_p_d_slow_tco_is` | |

[xdf450: ip_p_d_is, ip_p_d_is_slow, ip_p_d_dt_is, ip_p_d_dt_is_slow, ip_tq_i_is, ip_tq_i_dt_is, ip_fac_p_d_fast_tco_is, ip_fac_p_d_slow_tco_is] Which path is spark and which is air is an inference from "fast" and "slow".

Fast P and D at steady rpm, Nm:

| Deviation | C, K, 45.1 E46, M56 | L/N, 45.1 E83 | B | A |
| --- | --- | --- | --- | --- |
| -200 rpm | -13 | -13 | -7 | -10 |
| -60 | -10 | -10 | -4 | -4 |
| +20 | 6 | 6 | 3 | 3 |
| +45 | 21 | 21 | 11 | 14 |
| +80 | 32 | 32 | 25 | 25 |
| +120 | 43 | 43 | 43 | 43 |

[bin: 4560BO00S0CA2R, 4560BO00S0KA2B, 4570LO00S01J2R, 4570LO00S0OI2N, 4560BO00S0LA2B, 4570LO00S0LJ2B, 4560BO00S0BA2O, 4560BO00S0AA2O]

- The monitor limits this torque with `ip_tq_dif_p_d_is_max_mon`: 76 to 250 Nm, C, 45.1 E46 and M56 66 to 126. [xdf450: ip_tq_dif_p_d_is_max_mon; bin: 4560BO00S0*, 4570LO00S0*]
- It reacts about three times harder to an engine that is too slow than to one that is too fast.
- With rpm falling quickly (first gradient column, 3000 rpm/s) it gives 55 Nm even before the target is reached. That catches the engine after the clutch is pressed.
- The integrator moves -0.1 to +0.26 Nm per step at steady rpm. The table is equal in B30, K and all 4570LO images. [bin: 4560BO00S0LA2B, 4560BO00S0KA2B, 4570LO00S0*]
- Coolant weight of the fast part: L/N 1.54 cold to 0.94 hot, C and K 1.32 cold to 1 from 10 C, A and B 1 throughout. [bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0KA2B, 4560BO00S0AA2O, 4560BO00S0BA2O]

Integrator limits, Nm:

| Item | L/N, 45.1 E83 | C | 45.0 2.5 | 45.1 B30, ZHP | 45.1 B25 | M56 |
| --- | --- | --- | --- | --- | --- | --- |
| `c_tq_tol_i_is` top | 60 | 72 | 25 | 30 | 32 | 30 |
| `c_tq_bol_i_is` bottom | -32 | -25 | -25 | -25 | -25 | -25 |
| `c_tq_dif_i_is_max_mon` monitor | 75 | 73 | 50 | 50 | 50 | 35 |

[bin: 4560BO00S0LA2B, 4570LO00S0LJ2B, 4560BO00S0CA2R, 4560BO00S0BA2O, 4570LO00S01J2R, 4570LO00S05J2R, 4570LO00S0OI2N]

- An engine with more friction or another load on the belt can use up 25 or 30 Nm. Correct `ip_tqfr` first, see [torque-throttle.md](torque-throttle.md#losses-and-corrections). Raise the top limit second, and keep it below the monitor value. The closed drivetrain has its own top, `c_tq_tol_i_dt_is`: 35 Nm, L/N and 45.1 E83 30. [xdf450: c_tq_tol_i_dt_is; bin: 4560BO00S0*, 4570LO00S0*]
- With the drivetrain closed the bottom limit `c_tq_bol_i_dt_is` is 0: the controller never pulls the car slower. [xdf450: c_tq_bol_i_dt_is; bin: 4560BO00S0LA2B, 4570LO00S01J2R]
- Test switches, stock 0: `lc_isc_inh` stops P, D and I. `lc_tq_dif_p_d_inh_as` and `lc_tq_dif_i_inh_as` stop one part. [xdf450: lc_isc_inh, lc_tq_dif_p_d_inh_as, lc_tq_dif_i_inh_as] Use them to see the open loop idle: it should hold within about 100 rpm with a good friction model.

## Learned torque

The slow error of the friction model goes into a learned value, separate for A/C and converter load.

| Item | 3.0 | 2.5 | M56 |
| --- | --- | --- | --- |
| `c_tq_is_ad_max` / `c_tq_is_ad_min` | +36 / -32 Nm | +20 / -20 | +20 / -15 |
| `c_tco_ad_min_is` | 80.25 C in L/N and 45.1 E83, 72 in C, 84.75 in 45.1 E46 | 84.75, K 80.25 | 80.25 |
| `c_tco_ad_max_is` | 122.25 | 122.25 | 105 |

[xdf450: c_tq_is_ad_max, c_tq_is_ad_min, c_tco_ad_min_is, c_tco_ad_max_is; bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0BA2O, 4560BO00S0KA2B, 4570LO00S01J2R, 4570LO00S05J2R, 4570LO00S0OI2N]

- The value corrects "engine torque losses", and losses are negative Nm. So extra friction should run it toward `c_tq_is_ad_min`, not toward the maximum. [assumed: sign of `ip_tqfr` and the monitor text "minimum additional torque loss" / switch on a known load and read the adaptation]
- If you widen `c_tq_is_ad_min`, widen `c_tq_dif_is_ad_min_mon` too (-32, 2.5 -20, M56 -16). It lies in the monitor block. [xdf450: c_tq_dif_is_ad_min_mon; bin: 4560BO00S0*, 4570LO00S0*]
- A cold thermostat below 80 to 85 C stops the learning. After a mechanical change the idle then stays wrong in every cold start. Lower `c_tco_ad_min_is` to 5 C under your thermostat.
- A/C and converter have their own limits: `c_tq_is_ad_acc_max`, `c_tq_is_ad_conv_can_max`, `c_tq_is_ad_acc_conv_max`. [xdf450: c_tq_is_ad_acc_max, c_tq_is_ad_conv_can_max, c_tq_is_ad_acc_conv_max]
- Clear adaptations after any change to friction, air model or cams, then idle warm for a few minutes with and without A/C.

## Torque reserve

At idle the ECU opens the air path further than it needs and holds spark back. That spare torque is what the fast path uses.

- `ip_tq_add_is_bol_bas`, by coolant and rpm: C and 45.1 B30 10 to 12 Nm, L/N 8 to 11, B and K 4.8 to 10, A 4.6 to 7.8, 45.1 B25 3.8 to 10, M56 10.3 everywhere. [xdf450: ip_tq_add_is_bol_bas; bin: 4560BO00S0CA2R, 4570LO00S01J2R, 4560BO00S0LA2B, 4560BO00S0BA2O, 4560BO00S0AA2O, 4570LO00S05J2R, 4570LO00S0OI2N]
- Weights: `ip_fac_tq_add_is_bol` in general, `ip_fac_tq_add_is_bol_dri` in drive, `ip_fac_tq_add_is_bol_cs` for the clutch. [xdf450: ip_fac_tq_add_is_bol*]
- So logged idle spark is **below** the base map. That is not knock and not an error.
- More reserve = steadier idle, more fuel, hotter exhaust. The minimum spark table is the end of it, see [ignition.md](ignition.md#minimum-spark). If spark already sits on the minimum, more reserve gives nothing.
- `ip_iga_ref__n__maf` too low in the idle cells: the ECU believes there is no reserve and opens the throttle more.

## Start

- `ip_opg_rel_st_isa_mt`, `ip_opg_rel_st_isa_at`: opening while cranking, by coolant and rpm. Manual: 100 % at -30 C, 65 (B30) or 75 (2.5) at -10, 43 at 90 C, M56 94 to 32. Automatic: B30 70 at -10 and 46 at 90, M56 100 to 37. [bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0OI2N]
- Then x `ip_fac_amp_opg_st_isa` for altitude (1.65 B30, 1.35 2.5 and M56 at 758 hPa) and `ip_fac_tia_opg_st_isa` for intake air, 1.0 throughout in stock. [xdf450: ip_fac_amp_opg_st_isa, ip_fac_tia_opg_st_isa; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0OI2N]
- `ip_opg_sp_st_isa` and `ip_tps_sp_st` only convert the result into idle valve and throttle opening. Leave them. [xdf450: ip_opg_sp_st_isa, ip_tps_sp_st]
- Starts, then dies at once: too little opening. Starts with a flare to 1800 or more: too much. Move the warm columns in steps of 5 %.
- Fuel for cranking: [fuel.md](fuel.md#start). Spark: [ignition.md](ignition.md#start-and-catalyst-heating).

## Catalyst heating

- `ip_n_sp_ch` and `ip_dri_n_sp_ch`: highest idle target while heating, by coolant and time. B30, neutral: 1050 at -10 C, 1050 falling to 950 at 5 to 36 C, 980 to 900 at 51, 900 to 820 at 60, 800 to 750 at 80. In drive 950 to 750. Neutral in the others: B and K 1025 to 700, A 1075 to 680, 45.1 B25 1080 to 750, M56 1050 to 700. [xdf450: ip_n_sp_ch, ip_dri_n_sp_ch; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4560BO00S0AA2O, 4570LO00S05J2R, 4570LO00S0OI2N]
- Spark is held back at the same time, see [ignition.md](ignition.md#start-and-catalyst-heating).
- No catalyst: set the time table `ip_t_ch_n_sp_is` to 0 with the other heating times, see [ignition.md](ignition.md#start-and-catalyst-heating). Or write the normal cold target into both tables. Leaner after-start fuel then has to carry a colder exhaust, so check the first minute with a lambda log.

## Drive-off

Help against stalling when the clutch comes in.

- Target: `ip_n_sp_is_cs`. Warm 750 in the 45.0 B30 and 45.1 E83 images, 745 in B and K, 730 in A and 45.1 E46, 700 in M56. [xdf450: ip_n_sp_is_cs; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4560BO00S0AA2O, 4570LO00S01J2R, 4570LO00S0OI2N]
- Limits: up to `c_vs_max_n_sp_cs` 10 km/h, 12 in the 45.0 2.5, 6 in M56. `c_n_sp_inc_cs` and `c_n_sp_dec_cs` set how fast the target rises and falls. [xdf450: c_vs_max_n_sp_cs, c_n_sp_inc_cs, c_n_sp_dec_cs; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0*]
- `lc_is_n_sp_cs_dis` switches the idle condition of this function: 1 in all images except M56, which has 0. [xdf450: lc_is_n_sp_cs_dis; bin: 4560BO00S0*, 4570LO00S0*, 4570LO00S0OI2N] The description says "switch on/off" and does not say which value is which. Log idle with the clutch pressed at 0 and at 1.
- Torque: `ip_tq_drof_fast` and `ip_tq_drof_slow` by speed deviation and gradient, enabled by `id_tq_drof_ena`. [xdf450: ip_tq_drof_fast, ip_tq_drof_slow, id_tq_drof_ena]

| `ip_tq_drof_fast`, steady rpm | 100 rpm too slow | 180 | 300 |
| --- | --- | --- | --- |
| 45.0 B30 and K, 45.1 E83 | 30 Nm | 60 | 75 |
| 45.1 B30, ZHP | 37 | 50 | 55 |
| 45.1 B25 | 45 | 60 | 75 |
| 45.0 A | 44 | 61 | 91 |
| 45.0 B, M56 | 0 | 0 | 0 |

[bin: 4560BO00S0LA2B, 4560BO00S0KA2B, 4570LO00S0LJ2B, 4570LO00S01J2R, 4570LO00S05J2R, 4560BO00S0AA2O, 4560BO00S0BA2O, 4570LO00S0OI2N]

- With rpm falling the 45.0 B30 table gives about 90 to 215 Nm at 1300 rpm/s and 190 to 260 at 3000.
- In the B images the function is empty: tables 0, axes 0 and -32768, `c_n_dif_drof_max` 0. [bin: 4560BO00S0BA2O] To use it there, copy the three tables **with axes** and the limits from a K image (`4560BO00S0KA2B`, same engine size), and the monitor items `ip_tq_drof_mon` (flat 10 Nm in B), `id_tq_drof_ena_mon` (0), `c_n_dif_drof_max_mon`, `c_n_dif_drof_min_mon`. The limits are `c_n_dif_drof_max` and `c_n_dif_drof_min`. The fast and the slow table share both axes. [xdf450: ip_tq_drof_fast, ip_tq_drof_slow, ip_tq_drof_mon, id_tq_drof_ena_mon, c_n_dif_drof_max, c_n_dif_drof_min]
- `lc_tq_drof_isc_off` 1, M56 0: normal idle control pauses while the function works. [xdf450: lc_tq_drof_isc_off; bin: 4560BO00S0*, 4570LO00S0OI2N]
- The car stalls at drive-off with a heavy clutch: raise the rows from 70 to 180 rpm, fast table first, slow table by the same Nm. The monitor twin `ip_tq_drof_mon` must allow it. [xdf450: ip_tq_drof_mon]

## Anti-stall and limp home

- `ip_n_max_inf`, "intercept": the rpm at which idle control catches a falling engine. The faster it falls, the earlier: 1696 rpm in a steep fall to 1376 (L/N, 45.1 E83), 1440 (45.0 2.5) or 1408 (45.1 B25) in a slow one, C and 45.1 B30 1600 to 1248, M56 2016 to 1280. [xdf450: ip_n_max_inf; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4560BO00S0CA2R, 4570LO00S01J2R, 4570LO00S0OI2N]
- Limp home target: `ip_n_sp_is_lih` 1100, `ip_dri_n_sp_is_lih` 1000. [xdf450: ip_n_sp_is_lih, ip_dri_n_sp_is_lih; bin: 4560BO00S0LA2B] A constant idle of 1100 is a fault state, not a leak.
- Fault for wrong idle speed: more than 100 rpm off target, `c_n_dif_max_diag_isc` and `c_n_dif_min_diag_isc`, after `c_t_dly_isc_diag` 3.3 s. [xdf450: c_n_dif_max_diag_isc, c_n_dif_min_diag_isc, c_t_dly_isc_diag] Codes: [dtc.md](dtc.md).

## Big cams and light flywheels

Order that works. The numbers are practice, not from the sources.

1. **Cams to rest at idle.** Warm idle maps to 126 or 120 and -105, see [vanos.md](vanos.md#other-camshafts). New duration in `c_cam_op_in` and `c_cam_op_ex`.
2. **Air model.** A big cam lowers the air at a given pressure. Correct the overlap slope and offset at 600 to 1200 rpm, see [load.md](load.md#the-intake-manifold-model). A wrong model is seen as a slow swing of 50 to 150 rpm.
3. **Target** 850 to 950. Check the monitor cap.
4. **Fuel** at idle from the wideband, with lambda control held. Overlap sends oxygen into the exhaust and the sensors report lean.
5. **Reserve** up by 3 to 5 Nm, if logged idle spark is above the minimum table.
6. **Integrator limit** last, only when the learned torque sits at one of its limits, `c_tq_is_ad_min` or `c_tq_is_ad_max`.

Light flywheel: rpm reacts faster to the same Nm.

- Fast hunting, 1 to 2 swings per second: reduce the +20 to +80 rows of `ip_p_d_is` by 20 to 30 %, all columns. Leave the falling rpm columns for the catch.
- Falls below idle when you lift off: raise `ip_n_max_inf` by 100 to 200 rpm, and the return of fuel after overrun by the same amount.
- Jerks in first gear: anti-jerk functions, see [torque-throttle.md](torque-throttle.md#limits-and-interventions).

**Rough idle on purpose:** exhaust cam forward in the warm idle map, torque reserve down, target as stock. Changing the controller to make it hunt also changes the catch after lift-off.

## What a log shows

Engine speed, throttle position, spark, load, trims and cam angles are in the published log definitions. Idle target and controller torque are not. [adx: ENGINESPEED, THROTTLEPOSITI, IGNITIONTIMING, LOAD(MG/STK), STFTBANK1, INTAKEVANOS] Compare with the tables by hand. No idle valve duty channel was found in them.

- Spark moving up and down by 5 to 10 deg at steady rpm: normal, the fast path at work.
- Spark steady on a low value and rpm hunting slowly: the reserve is used up, or spark sits on the minimum table. Look at the air path.
- Load at warm idle much above stock at the same rpm: spark too late, friction or an air leak the MAF sees.
- Trims strongly positive only at idle: air leak behind the MAF.
- Idle fine cold, wrong warm: warm VANOS maps, or learning stopped by a cold thermostat.
- Idle correct at standstill, about 100 rpm higher while rolling: `ip_n_sp_is_pl`. This is stock behaviour.

## Flaws to look for

- Target raised in one of the four tables only. The idle then steps when A/C or drive is engaged.
- Warm target above `ip_n_sp_is_mon_max_mon`, or that table changed without the monitoring sum.
- `ip_n_sp_is_pl` of an M56 filled with rpm while its axes are still 0.
- `lc_isc_inh`, `lc_tq_dif_p_d_inh_as` or `lc_tq_dif_i_inh_as` left at 1.
- Empty drive-off tables with an enable table that is not empty.
- `c_tq_tol_i_is` above `c_tq_dif_i_is_max_mon`.
- Idle valve or throttle conversion tables edited to raise the idle. The controller works against it.

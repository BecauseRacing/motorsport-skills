# BMW MS45: item names, categories and search

Contents (read only the section you need):

- Where names come from
- Prefixes and endings
- Axis suffix
- Engine states
- Abbreviations
- Categories by subject
- How to search
- Traps

## Where names come from

Both MS45.0 (456BO02S definition) and MS45.1 (457LO02S). Names are Siemens function sheet names [wiki: Siemens MS45]. MS45.0 has 5,456 items and MS45.1 5,705; 5,159 names are shared, at different addresses in all but 429 cases [xdf450: *]; [xdf451: *]. Never copy an address or raw bytes between families.

Counts below are names in the MS45.1 definition that contain the token, fault entries (`fmy_`) left out. Meanings come from item descriptions; marks say where they are guesses.

## Prefixes and endings

| Start | Kind | About how many (450 / 451) |
| --- | --- | --- |
| `c_` | constant, threshold, counter limit | 2,600 / 2,790 |
| `ip_` | interpolated map or curve | 990 / 990 |
| `id_` | stepped or directly indexed table | 160 / 155 |
| `lc_` | logical switch (calibration flag) | 240 / 260 |
| `fmy_id_<fault>.dtc[0]`, `.envd`, `.c_err_clas` | fault memory entry: codes, stored environment, class | 735 / 771 |
| `val_` | stored check values | 4 |
| UPPER CASE | alternator and battery management code with German descriptions | 734 |

- `[n]` at the end is a per-cylinder or per-bank element: `c_iga_as_cyl[0]`, `c_ti_as_cyl[5]`.
- `_mon` = monitoring level copy used by torque monitoring. All 188 of them sit in 0x240 to 0x7C7, nothing else does, and any edit there needs the monitoring checksum ([flashing.md](flashing.md#checksums-and-signature)). `_mon2` (36 names) lies outside that range [assumed: second check level, from the name]. Change the functional item and its `_mon` partner together.
- `_at`, `_mt` = automatic, manual. `_amt` = automated manual (SMG).

## Axis suffix

A double underscore lists the axes: `ip_iga_bas_ron_98__n__maf`.

- With two suffixes the first is normally the rows (y), the second the columns (x): here rows rpm, columns load in mg/stk [xdf451: ip_iga_bas_ron_98__n__maf].
- **Rule: trust the axis units the script or TunerPro shows for x and y, not the suffix.** Of 118 names with two suffixes in MS45.0 and 113 in MS45.1, two are plain curves (`ip_load_clc__n_32__ecras`, `ip_tia__vs__ecras`: the last word is no axis). Of the other 116 and 111:

| Case | MS45.0 | MS45.1 | Tables |
| --- | --- | --- | --- |
| units show x and y swapped | 4 | 2 | `ip_ti_wup__n__maf`, `ip_ti_vo_wup__tco__vo`; MS45.0 also `id_o2_int_max_at__n_32__maf`, `id_o2_int_max_mt__n_32__maf` |
| both axes degC, units cannot tell | 11 | 11 | see below |
| units agree with the suffix order | 101 | 98 | all others |

- Of the 11 temperature tables, `ip_ti_tco_wup__tco__tco_st` is swapped as well: its x axis is the same bytes as the coolant axis of `ip_ti_vo_wup__tco__vo`, so x = coolant now, y = coolant at start [xdf450: ip_ti_tco_wup__tco__tco_st, ip_ti_vo_wup__tco__vo]; [xdf451: ip_ti_tco_wup__tco__tco_st, ip_ti_vo_wup__tco__vo].
- The other ten: four `ip_fac_cam_*__tco__tco_st` (x and y hold the same numbers), `ip_fac_iga_max_knk__tco__tia`, `ip_fac_ron_ad_max__tia__tco`, `ip_iga_bas_temp_cor__tco__tia`, `ip_iga_ref_temp_fac__tia__tco`, `ip_ti_cast__tia__tco`, `ip_ctr_dly_tco_ex_plaus__tco_st__tia_st`. Read them in suffix order [assumed: axis ranges fit; no unit proves it].
- A load axis that ends below 5 mg/stk is shown 257 times too low: one-byte axis with the two-byte factor, 34 tables in MS45.0 and 46 in MS45.1. (`ip_iga_ref_egr_fac__n__maf` and `ip_fac_iga_ref_egr_lamb` also end low, but on a real two-byte axis.) `ip_ti_wup__n__maf` is one. See [load.md](load.md).
- With one suffix it names the single axis.
- Common suffixes (MS45.1): `n` 108, `maf` 61, `tco` 34, `n_32` 27 (rpm at 32 rpm resolution), `idx` 23 (index, not a physical axis), `tco_st` 16 (coolant at start), `maf_cyl` 12, then `toil`, `tia`, `gear`, `gr_at`, `gr_mt`, `vo`, `vs`, `vb`, `pq`, `v_tia`, `v_tco`.
- Many names have no suffix though they are tables.
- Tables share axis bytes: editing one axis re-scales all users (259 shared axes in MS45.0, 268 in MS45.1) [xdf450: *]; [xdf451: *].

## Engine states

| Token | State | Count |
| --- | --- | --- |
| `st` | start | 112 |
| `ast` | after start | 39 |
| `as` | not a state in item names, although the wiki lists it as after start: "application system", a manual tuner offset or switch, as in `c_iga_as`, `c_ti_as`, `c_mff_sp_hom_ofs_as` [pdf: Abbreviations] | 46 |
| `es` | engine stopped | 27 |
| `is` | idle speed | 172 |
| `pl` | part load | 25 |
| `fl` | full load | 32 |
| `pu` | trailing throttle (overrun) | 24 |
| `puc` | overrun fuel cut | 74 |
| `wup` | warm-up | 14 |
| `cst`, `cast` | cranking (cold start) fuel; cold, after start [pdf: Abbreviations] | 7, 9 |
| `cs` | not a state in item names, although the wiki lists it as cold start: clutch switch and drive-off support, as in `c_abc_inc_cs`, `ip_n_sp_is_cs` [pdf: Abbreviations]; [xdf451: c_abc_inc_cs, ip_n_sp_is_cs] | 24 |

States: [wiki: Siemens MS45#Terminology], corrected where the item descriptions say otherwise.

## Abbreviations

Control and calculation:

| Token | Meaning | Count |
| --- | --- | --- |
| `sp` / `av` / `mes` / `mdl` | setpoint / actual value / measured / model | 246 / 65 / 19 / 22 |
| `dif` | difference | 279 |
| `fac` / `add` / `ofs` / `cor` | factor / additive / offset / correction | 493 / 161 / 61 / 112 |
| `crlc` / `mmv` | filter (correlation) constant / moving mean value | 176 / 46 |
| `grd` / `lgrd` | gradient / gradient limit | 81 / 52 |
| `thd` / `hys` | threshold / hysteresis | 159 / 103 |
| `bol` / `tol` | bottom limit / top limit, as described in `c_tq_bol_i_is`, `c_tq_tol_i_is`; for the throttle and VANOS also the mechanical stop | 45 / 29 |
| `dyw` | window for "limited dynamics" | 19 |
| `dly` | delay | 186 |
| `ad` / `adj` | adaptation (learned value) / adjustment | 257 / 75 |
| `ctl` / `ref` / `bas` / `stnd` | control / reference / basic / standard conditions | 38 / 60 / 46 / 10 |
| `sub` / `lih` | substitute value / limp home | 36 / 46 |
| `ena` / `inh` | enable / inhibit | 54 / 88 |

Diagnosis:

| Token | Meaning | Count |
| --- | --- | --- |
| `diag` / `plaus` | diagnosis / plausibility | 423 / 114 |
| `abc` | anti-bounce (debounce) counter: `c_abc_inc_*` step, `c_abc_dec_*` decay, `c_abc_max_*` limit | 307 |
| `inc` / `dec` | increment / decrement (not only counters) | 257 / 116 |
| `ctr` / `cyc` / `cycnr` | counter / cycle / number of cycles or messages | 95 / 25 / 24 |
| `mis` / `er` / `seg` | misfire / engine roughness / crank segment | 90 / 89 / 39 |
| `fsd` | fuel system diagnosis | 23 |

Quantities:

| Token | Meaning | Count |
| --- | --- | --- |
| `maf` / `map` / `amp` | air mass (mg/stk, or kg/h as `maf_kgh`) / manifold pressure / ambient pressure | 292 / 10 / 78 |
| `ti` / `mff` / `wf` | injection time / fuel mass, mg/stk / wall film | 86 / 61 / 44 |
| `lamb`, `lam` | lambda | 154, 148 |
| `iga` / `knk` / `ron` | ignition angle / knock / fuel octane adaptation | 145 / 77 / 14 |
| `tq` / `tqi` / `tqfr` | torque / indicated torque / friction torque | 353 / 57 / 9 |
| `tco` / `tia` / `toil` / `tam` / `tecu` / `teg` | coolant / intake air / oil / ambient / ECU / exhaust gas temperature | 263 / 57 / 70 / 40 / 14 / 165 |
| `ttip` | lambda sensor tip temperature | 22 |
| `vs` / `vb` | vehicle speed / battery voltage | 186 / 57 |
| `pv`, `pvs` / `tps` | pedal value (sensor) / throttle position | 69, 37 / 127 |

Hardware and functions:

| Token | Meaning | Count |
| --- | --- | --- |
| `ivvt` / `cam` / `vo` / `vim` | VANOS / camshaft / valve overlap / variable intake (DISA) | 98 / 107 / 17 / 18 |
| `isa` / `isc` | idle speed actuator / idle speed control | 53 / 30 |
| `ls` / `lsl` / `lsh` / `vls` | lambda sensor / linear (wideband) sensor / sensor heater / sensor voltage | 129 / 33 / 80 / 103 |
| `iplsl` | wideband pumping current | 15 |
| `cp` / `cps` | canister purge / purge valve | 63 / 35 |
| `dmtl` | tank leak module | 63 |
| `sa` / `sap` / `saf` | secondary air / pump / air flow meter | 50 / 20 / 28 |
| `ect` / `ecf` / `ecras` / `ef` / `efp` | map thermostat / electric fan / radiator shutter / exhaust flap / fuel pump | 40 / 41 / 23 / 21 / 18 |
| `eac` | "environmental air catalyst" and its sensor, M56 only [wiki: Siemens MS45 Pinout] | 63 |
| `aj` / `cop` / `sof` | anti-jerk / catalyst overheat protection / sport button | 23 / 8 / 25 |
| `ch` | catalyst heating | 54 |
| `cru` / `msw` / `dcc` | cruise / steering wheel buttons / distance cruise | 79 / 17 / 27 |
| `gs` / `tra` | gearbox shift / torque transient | 50 / 69 |
| `rng` (`rng_l`) / `dri` / `drof` / `clu` | range (low range) / drive engaged / drive-off / clutch | 38 / 22 / 35 / 22 |
| `pste` / `ars` | steering: `pste_1` power steering and steering angle message LWS1, `pste_2` active steering (AFS) / anti-roll system | 63 / 24 |
| `asr` / `msr` / `etcu` / `icl` / `amt` | traction control / drag torque control / automatic gearbox controller / instrument cluster / SMG | 17 / 9 / 17 / 21 / 70 |
| `afr` / `afl` / `afs` | rich / lean / stoichiometric mixture. `afr` is not "air fuel ratio": `c_lamb_min_ls_act_test_afr` is the limit of the rich fault test [xdf451: c_lamb_min_ls_act_test_afr] | 15 / 31 / 9 |

## Categories by subject

Both definitions have 254 category names. The first word is the group.

| Group | Items 450 / 451 | Look here for |
| --- | --- | --- |
| IGA | 220 / 220 | ignition maps, knock control, RON adaptation, catalyst heating timing, `c_teg_max_iga` ([ignition.md](ignition.md)) |
| INJ | 642 / 585 | lambda targets, injection time, wall film, start and warm-up fuel, lambda control and adaptation, EGT model, sensor heaters ([fuel.md](fuel.md), [injectors.md](injectors.md), [lambda.md](lambda.md)) |
| LACO | 0 / 60 | MS45.1 linear lambda trim and sensor characteristic adaptation |
| AUX | 891 / 945 | VANOS control, DISA, fan, thermostat, purge, fuel pump, exhaust flap, secondary air, power management ([vanos.md](vanos.md), [devices.md](devices.md)) |
| SYS | 151 / 52 | air temperature, ambient pressure, CAN torque interface |
| ETC, ISC | 172 / 172 | throttle setpoint and position control, idle speed ([torque-throttle.md](torque-throttle.md), [idle.md](idle.md)) |
| CRU | 210 / 156 | cruise control |
| EOS, EOL | 76 / 69 | engine states, start, overrun conditions, engine speed functions |
| MON | 183 / 183 | torque monitoring (`_mon`) |
| DIA | 2,206 / 1,635 | component diagnoses and anti-bounce counters ([dtc.md](dtc.md)) |
| OBD | 352 / 461 | catalyst, lambda, fuel system, tank leak, lamp, readiness |
| MISF, ENRD | 175 / 175 | misfire and crank segment analysis |
| ERRM | 0 / 771 | MS45.1 files all fault entries here; MS45.0 spreads them over other categories |
| GEN | 8 / 8 | `c_conf_*` variant coding, `c_eng_conf` |
| BIO | 36 / 28 | `id_maf_tab`, `id_saf_tab`, oil sensor acquisition ([sensors.md](sensors.md)) |
| BGO | 37 / 47 | resets of learned values (`lc_ad_clr_*`) |
| SEC, Bypass, EGTR, LOADRESP | misc | tester offsets, forced CAN states, forced lambda, load response |

A category is a hint, not a fact. The two files also misfile the same item differently (MS45.0 / MS45.1): `ip_toil__v_toil` under fuel pump control / VANOS setpoint, `lc_eff_scc_sp_man` under ambient pressure sensor / clutch switch diagnosis, `lc_var_bn2000` under radiator shutter / power management [xdf450: ip_toil__v_toil, lc_eff_scc_sp_man, lc_var_bn2000]; [xdf451: ip_toil__v_toil, lc_eff_scc_sp_man, lc_var_bn2000]. Some items have an empty category (`c_t_min_can_diag` in MS45.1).

## How to search

1. Search the user's own definition, not this skill. Names are unique within one file; all `uniqueid` values are 0, so refer to items by title.
2. Search names by token, then descriptions by English word: "idle", "full load", "ambient pressure", "substitute", "anti bounce". Descriptions are Siemens English, often misspelled ("Treshold", "Substitude", "Thershold"), so try stems.
3. Glob by family: `ip_iga_*`, `*_vim*`, `c_abc_*_tia*`, `*_mon`.
4. A RomRaider table carries the item name in its description, often in brackets. Its E60 tables are the only definition for BN and LN ([e60.md](e60.md)).
5. Confirm before editing: kind, shape, units, equation, axis units, a plausible stock value, and whether `_mon` and `_at`/`_mt` partners exist.
6. The bundled `scripts/ms45_defs.py` loads both formats and finds items by name, symbol, address or glob.

## Traps

- MS45 names resemble MS43 names; many do not exist here (`ip_tqi_pvs__n__pvs` does not [xdf451: ip_tqi_*]). Check the file.
- Wiki pages use shortened or placeholder names (`c_fac_mff_ti_stnd_i` for `_1` and `_2`). Use the full name from the definition.
- `c_maf_max_diag` and `c_maf_min_diag` carry each other's descriptions [xdf451: c_maf_max_diag, c_maf_min_diag]. Trust the values.
- UPPER case items are not engine tuning maps, whatever category they sit in.

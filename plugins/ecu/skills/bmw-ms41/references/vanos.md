# BMW MS41: VANOS (switched intake cam)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- What the system is
- How the ECU decides
- Throttle split
- Light throttle: minimum load
- Heavy throttle: on/off by rpm
- ID12: speed matters
- Hysteresis, delays and start conditions
- Cam position check and faults
- Tables that must follow
- Changing the switch points
- What a log shows
- Flaws to look for

Values are from one image per family. The ID60-328i and ID60-528i images agree on every VANOS item. ID43 and ID85: items in the definition, no image, untested.

## What the system is

- One solenoid, two positions: the intake cam is retarded (rest) or advanced. There is no cam target map and no position control. [train: 101]
- The ECU switches it from rpm, load and temperature. [train: 101] The images add throttle, and in ID12 vehicle speed. [dio: ID12/VANOS - On/Off (Heavy Throttle) - Manual (new)]
- "Tuning VANOS" on MS41 means moving switch points and then correcting fuel and spark for both cam positions.
- The travel is set by hardware. `c_ivvt_ang` ("VANOS - Cam Advance Travel (new)") is 24.75 degrees crank in all images; it is a threshold for the check, and does not move the cam. [xdf: c_ivvt_ang] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

## How the ECU decides

1. Conditions after start are met (time, coolant).
2. Throttle below `id_pvs_ivvt__n`: light throttle. VANOS is on when load is above the minimum load table. [rr: ID41/Detection - Light/Heavy Throttle, ID41/VANOS - Min. Load (Light Throttle) (MT)]
3. Throttle above it: heavy throttle. A 0/1 table decides: by rpm in all families but ID12, by rpm and vehicle speed in ID12.

An entry in the load table that the engine does not reach (1002, 1204, 1302 mg) means off. An entry of 0 means always on. A boosted engine can pass 1002 mg: raise such cells to 1389, the end of the scale, if off must stay off.

- Byte 4 (offset 0x0004) bit 5 codes "VANOS present"; it is set in every image. [dio: ID41/Byte 4 - A/C and VANOS - Bits (new)] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] See [software.md](software.md).

## Throttle split

`id_pvs_ivvt__n` ("Detection - Light/Heavy Throttle"), degrees throttle.

| Image | Values |
|---|---|
| ID41-328i, ID59, ID60-328i | 77.3 at 704 rpm, 72.6 at 1248, 67.5 from 1600 to 4128 |
| ID42-alpina | same values, last point 5120 rpm |
| ID12-M3 | 119.5 at 4000 rpm, 60.5 from 4192 to 4992, 45 at 5088, 2.8 at 5152 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- In ID12 119.5 degrees is never reached, so below about 4190 rpm the load table decides at any throttle, and the 4000 rpm row of the heavy table is not used. From 5152 rpm almost every throttle is "heavy", and the heavy table says off. [assumed: follows from the values / the cam checks under "What a log shows", at 5200 rpm part throttle]
- Names that start with ID mark a table without interpolation, names with IP one with interpolation. An ID table steps at its breakpoints. [wiki: Siemens Keyword Translation]

## Light throttle: minimum load

Two tables, 11x5 over rpm and coolant: `ip_maf_min_ivvt__n__tco` ("VANOS - Min. Load (Light Throttle) (MT)") and `ip_dri_maf_min_ivvt__n__tco` ("VANOS - Min. Load (Light Throttle) (AT)"). The gearbox decides which one is read. [xdf: ip_maf_min_ivvt__n__tco, ip_dri_maf_min_ivvt__n__tco]

Warm column (84.75 C), mg/stroke:

| Rpm | ID41, ID59, ID60 MT | same, AT | ID42 MT and AT |
|---|---|---|---|
| 928 | off | off | off |
| 992 | 223 | 201 | 261 |
| 1504 | 174 | 142 | 212 |
| 2016 | 136 | 114 | 152 |
| 2752 | 103.5 | 103.5 | 174 |
| 4064 (ID42 4384) | 103.5 | 103.5 | 120 |
| 4128 (ID42 4416) | off | off | off |

| Rpm | ID12 MT | Rpm | ID12 AT |
|---|---|---|---|
| 992 | off | 992 | 196 |
| 1248 | 419 | 1504 | 131 |
| 1504 to 4160 | 300 | 2016 | 103.5 |
| 4192 to 5152 | 0 = on | 2752 | 125 |
| 5216 | 0 = on | 4096, 5152 | 103.5 |
| | | 5216 | off |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- The coldest column (-9.75 C) holds 1302 in every row: off. From 9.75 C the tables hold usable values. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- The manual M3 table differs in kind from all the others: it asks for 300 mg in the mid range, so at cruise the cam stays retarded. Its 60 C column holds 1002 up to 2016 rpm, so the cam also stays put below that speed while the engine warms up. [bin: ID12-M3]
- Its "on" from 4192 rpm holds only from 60 C coolant; at 30 C the cell is 300 mg. It covers the light throttle range; the throttle split above ends it near 5150 rpm. [bin: ID12-M3]
- The variant without lambda control adds `c_maf_min_ivvt_cat_var` ("VANOS - Min. Load Offset (No Lambda) (new)"): +27 mg in ID41 and ID60, 0 in ID42. [bin: ID41-328i, ID60-328i, ID42-alpina]

## Heavy throttle: on/off by rpm

`id_ivvt_n_fl__n` ("VANOS - On/Off (Heavy Throttle) (MS41.1/MS41.0)"), 7 points, all families except ID12.

| Image | On | Off |
|---|---|---|
| ID41-328i, ID59, ID60-328i | 768 to 4064 rpm | 704, from 4128 |
| ID42-alpina | 864 to 3008 rpm points | 704, from 4160 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina]

- ID42 has points at 3008 and 4160 and nothing between. With no interpolation the state of the lower point holds until the next one: on up to about 4160. [assumed: from the ID prefix / the cam checks under "What a log shows", in a full-load pull]
- At full throttle speed plays no part in these families. Rustle's file also defines 7x5 tables over vehicle speed; they are right for ID12 only. [rr: ID12/VANOS - On/Off (Heavy Throttle) (AT)]

## ID12: speed matters

"VANOS - On/Off (Heavy Throttle) - Manual (new)" and "VANOS - On/Off (Heavy Throttle) - Automatic (new)", 7x5, rpm by km/h. Both hold the same values in the ID12-M3 image: [bin: ID12-M3]

| Rpm | 10 | 40 | 90 | 110 | 120 km/h |
|---|---|---|---|---|---|
| 4000 | 1 | 1 | 1 | 1 | 1 |
| 4192 | 0 | 1 | 1 | 1 | 1 |
| 4640 | 0 | 0 | 1 | 1 | 1 |
| 4896, 4992 | 0 | 0 | 0 | 1 | 1 |
| 5088, 5152 | 0 | 0 | 0 | 0 | 0 |

- At full throttle the cam goes back near 4200 rpm below 40 km/h, 4650 below 90, 4900 below 110 and 5090 above. [assumed: no interpolation in a 0/1 table / the cam checks under "What a log shows", in two gears] Two pulls in different gears therefore have different cam timing at the same rpm. Compare pulls only at the same speed, or set all speed columns equal for a dyno session.
- The speed axis (10, 40, 90, 110, 120) is shared with the four rev limit curves. Moving a speed breakpoint moves the limiter too, see [limits.md](limits.md). [dio: ID12/VANOS - On/Off (Heavy Throttle) - Manual (new), ID12/Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Manual (new)]
- On a dyno that does not turn the speed sensor (hub dyno with ABS speed, engine dyno) the speed is 0, so the 10 km/h column applies and VANOS switches off at 4192 rpm. [assumed: the first column holds below its breakpoint / log the speed channel, then the cam checks under "What a log shows"]
- "VANOS - Overrun Release Max. RPM (new)" 4000 exists only in ID12. [bin: ID12-M3]

## Hysteresis, delays and start conditions

| Item | Value in the images |
|---|---|
| `id_maf_hys_ivvt__n` ("VANOS - Min. Load Hysteresis (vs RPM) (new)") | 22 / 27 / 33 mg over rpm |
| `c_n_hys_ivvt` ("VANOS - RPM Hysteresis (new)") | 96 rpm |
| `c_dly_ivvt` ("VANOS - Release Delay (new)") | 0.7 s; ID12 0.1 s |
| `c_n_min_dly_ivvt` ("VANOS - Immediate Release RPM (new)") | 2400 rpm; ID12 1984 |
| `c_t_ast_ivvt` ("VANOS - Enable Delay after Start (new)") | 5 s in ID41, ID59; 2 s in ID42, ID60, ID12 |
| `id_ivvt_tco_min__tia_st` ("VANOS - Lock ECT Threshold (vs IAT at Start) (new)") | 65, 60, 6.75, 16.5, 24, 36 C for intake air of -10, 0, 5, 30, 60, 90 C at start |
| `id_ivvt_ch_2__tco_st` ("CH - On/Off - VANOS") | catalyst heating 2: 0 in ID41, ID59; 1 for start coolant 5-33 C in ID42, ID60; 5-17 C in ID12 |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

- The two delay items are named differently. Diolum: a delay before release, and an rpm above which release is immediate. The XDF: a dead time of the VANOS adjustment, and the lowest rpm for that dead time, which reads the other way round. [dio: ID41/VANOS - Release Delay (new), ID41/VANOS - Immediate Release RPM (new)] [xdf: c_dly_ivvt, c_n_min_dly_ivvt] Not settled: log the cam angle channel in a slow lift at 1800 and at 2800 rpm.
- A start below about 5 C intake air needs 60 to 65 C coolant before VANOS works. [xdf: id_ivvt_tco_min__tia_st] Do not look for a fault on a cold morning before that.
- With CH 2 VANOS on, the cam is advanced during warm-up. Rustle notes a rough cold start from it, and that 0 in all cells switches it off. The idle valve gets its own offset for this, `ip_isapwm_ch_2_ivvt__tco` ("CH 2 - IACV for VANOS (vs ECT) (new)"). [rr: ID41/CH - On/Off - VANOS] [dio: ID60/CH 2 - IACV for VANOS (vs ECT) (new)]
- `c_vs_min_ivvt` is 0 km/h in all images. The XDF calls it a speed condition for VANOS, Diolum "Exhaust Flap - Minimum Vehicle Speed (new)". At 0 it has no effect in either reading. [xdf: c_vs_min_ivvt] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

## Cam position check and faults

- Code 21 is the electrical circuit, code 212 the mechanical check. [dio: ID41/DTC 21, 212*] [rr: ID41/DTC 212 - Minimum RPM] Details on [dtc.md](dtc.md).
- The mechanical check runs above `c_n_diag_ivvt` ("DTC 212 - Minimum RPM") 1504 rpm and allows `c_t_max_ivvt` ("VANOS - DTC 212 Delay (new)") 5 s (ID60 7 s) for the change. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
- `c_cam_ini` ("VANOS - Cam Rest Position Default (new)") 25.9 degrees, ID12 12.4: the start value for the learned rest position. Tolerance is 9 degrees before learning (`c_cam_hys_ini` ("VANOS - Cam Tolerance (Not Learned) (new)")), then 1.9 (`c_cam_add_hys` ("VANOS - Cam Tolerance (Learned) (new)")), with a rest window of 7.1 (`c_cam_hys_min` ("VANOS - Rest Window (new)")). [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
- A cam timed wrong at assembly shows as a rest position away from the default before any code is set. Other cams or an M3 head on another family need the rest value checked, else code 212 comes with a working solenoid.
- Removing VANOS: set "VANOS - Min. Load (Light Throttle) (MT)" and "VANOS - Min. Load (Light Throttle) (AT)" to 1389 everywhere, "VANOS - On/Off (Heavy Throttle) (MS41.1/MS41.0)" (ID12: "VANOS - On/Off (Heavy Throttle) - Manual (new)" and "VANOS - On/Off (Heavy Throttle) - Automatic (new)") to 0 and `id_ivvt_ch_2__tco_st` ("CH - On/Off - VANOS") to 0. The last one is easy to miss: in ID42, ID60 and ID12 it still advances the cam on a cool start. Then the solenoid is never commanded and the mechanical check has nothing to fail. Clearing Byte 4 bit 5 is the coded way; keep the A/C bits, 0x26 becomes 0x06 and 0x30 becomes 0x10. [dio: ID60/Byte 4 - A/C and VANOS (new)] What else the bit changes is not documented. The electrical check (21) stays with the tables alone. [assumed: check 212 needs a commanded change / drive ten minutes and read codes]

## Tables that must follow

All belong to the advanced cam. Whether the spark correction is also in the sum with the cam at rest is an open question, see [ignition.md](ignition.md):

| Item | Values |
|---|---|
| `ip_iga_ivvt__n__maf` ("Ignition Timing - Base - VANOS Correction") spark, degrees | see [ignition.md](ignition.md) |
| `ip_ti_ivvt__n__maf` ("Fuel Injection - Base - VANOS Correction"), ms | see [fuel.md](fuel.md) |
| `ip_soi_ivvt__n__ti` ("Injection Timing - VANOS Correction (new)"), degrees crank | -24 nearly everywhere (ID41, ID59, ID60 -12 at 1600 rpm from 10 ms); ID42 and ID12 +24 to +72 at 704 and 1216 rpm for long pulses |

[xdf: ip_iga_ivvt__n__maf, ip_ti_ivvt__n__maf, ip_soi_ivvt__n__ti] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

## Changing the switch points

1. Log or dyno two full pulls in the same gear: cam on everywhere, cam off everywhere. The torque curves cross at the right switch rpm. For "on everywhere" the light and heavy tables must both be set, for "off everywhere" also `id_ivvt_ch_2__tco_st` if you start cool.
2. Enter the crossing rpm. In ID41, ID59 and ID60 move the last two rpm points (4064, 4128) of `id_ivvt_n_fl__n` and of the light throttle table together. In ID42 the pair of the light tables is 4384 and 4416, and the heavy table goes off at its sixth point, 4160: move that one, its last point 5120 stays. In a changes file the axis is the title with `.y`, for example `VANOS - Min. Load (Light Throttle) (MT).y`. `id_pvs_ivvt__n` moves with the heavy table by itself: the two share one rpm axis in every family (in ID12 with both heavy throttle tables). The MT and the AT light throttle table have an axis each. [dio: ID41/Detection - Light/Heavy Throttle, ID41/VANOS - On/Off (Heavy Throttle) (MS41.1/MS41.0), ID12/VANOS - On/Off (Heavy Throttle) - Automatic (new)]
3. In ID41 and its relatives the pair 4064 (on) and 4128 (off) makes the switch. Move both points, so that the last "on" row keeps its load values up to the new rpm. An on/off cell can be changed without moving an axis, if a point lies near the wanted rpm. `check --ref` then reports both light throttle axes as "moved, kept their cells": intended here, the cells belong to their points.
4. Fill the rows of the spark and fuel corrections up to the new switch rpm. In ID41, ID59 and ID60 the cam is off from 4128 rpm in the image, so the rows from 4600 rpm were not tuned with it on for sure. [assumed: the switch points / a crossing test at 5000 rpm]
5. Keep at least the 96 rpm hysteresis plus 50 rpm between the switch point and any rpm the car holds steadily.
6. Do MT and AT tables both, or state which gearbox the file is for.

With a turbo the gain from the advanced cam at low rpm stays, and the switch-off usually has to come earlier when exhaust back pressure exceeds boost: overlap then pushes exhaust gas back into the cylinder. [assumed: general engine behaviour, no MS41 source / the crossing test settles it] See [forced-induction.md](forced-induction.md).

## What a log shows

No published channel is proven to show the command. Four checks, the first two from a log:

1. **Angle channel.** "VANOS Measured Angle", RAM byte 0xE9E6, `x*0.3745` degrees. [ldef: VANOS Measured Angle] The reported layout of the status block 0x0B 0x03 has the same value in byte 15. [repo: jjshoots/e36cli/research/ds2-protocol.md] Its zero and direction are open, so look only for a jump at a switch point and a jump back at the other. [log-channels.md](log-channels.md)
2. **Injection time.** "Injector PW" less the additive time, against `ip_tib__n__maf` ("Fuel Injection - Base") x (1 + enrichment) x total trim, once with `ip_ti_ivvt__n__maf` added to the base and once without. In ID41, ID59 and ID60 the correction is +0.61 to +0.62 ms on 10.9 ms at 1660 to 1920 rpm and 475 mg/stroke. That is 5.6 %, as much as a learned trim: know the trim first, or look for the step inside one pull. At the switch-off near 4100 rpm it is under 0.1 ms, and in ID12 under 0.11 ms everywhere: no use there. [bin: ID41-328i, ID59, ID60-328i, ID12-M3] It shows which map the DME uses, not that the cam moved. [assumed: the correction is added only with VANOS active / the same pull with the switch tables set to off]
3. **Plug on, plug off.** Two pulls in the same gear, the second with the solenoid plug off. Compare air mass over rpm: a cam that works gives two curves between the switch points, one that does not move gives one. This needs no VANOS channel. [assumed: the plug off leaves the cam at rest / code 21 is stored in the second pull]
4. **Codes** 21 and 212 after the pull. No code 212 is weak proof: the check needs more than 1504 rpm and allows 5 to 7 s, longer than many pulls. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

- One ID59 car showed 18.7 degrees with the engine off and at idle, 16.1 to 17.6 on throttle blips in neutral. A held or rest value fits, an advanced cam is not shown. The rest default in the ID59 image is 25.9. [log: car-coldstart.csv] [repo: jjshoots/e36cli/car/research/session3-coldstart.md] [bin: ID59]
- The same channel read 0 in memory reads of the first day at 84-90 C warm idle. [log: car-ram-dump.jsonl] So a constant value proves neither a working nor a stuck cam.
- A real change should move the angle by roughly `c_ivvt_ang`, about 25 degrees. [assumed: from the item; no log contains a change / log a pull through 1000 to 4500 rpm under load]
- Injection time follows the VANOS map but the air mass curve is the same with the plug off: the DME commands and the cam does not move. Oil pressure, solenoid, seals. [assumed: follows from checks 2 and 3 / power the solenoid by hand at idle]

## Flaws to look for

- Advice about target angles, duty cycle or exhaust VANOS: it belongs to later BMW systems.
- VANOS removed but `id_ivvt_ch_2__tco_st` still 1.
- Only the heavy throttle table edited, so the cam changes state at 67 degrees throttle.
- ID12 switch points judged from one gear.
- ID12 rpm read from a dyno run without a speed signal.
- Switch rpm raised, but spark and fuel correction rows above 4100 rpm still at their old values.
- MT table edited on an automatic car, or the reverse.
- 1302 or 1204 read as a real load threshold; 0 in the ID12 manual table read as "off".
- Code 212 after a cam or head change treated as a bad solenoid without comparing the rest position.

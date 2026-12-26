# BMW MS45: idle, stall, no-start and low battery diagnosis

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Idle hunting
- Stalls
- No start
- Low battery
- What a log shows
- Flaws to look for

No real MS45 log was available: every log pattern is [assumed]. Numbers without a variant hold for MS45.0 and MS45.1. Check the log and the definition first: [log-diagnosis.md](log-diagnosis.md#judge-the-log-first).

## Idle hunting

Target rpm, valve duty and torque reserve are not logged. Read the target in the bin: about 700 rpm warm (600 to 620 in drive in some automatics), higher during catalyst heating. [idle.md](idle.md)

Spark that moves by 5 to 10 deg at a steady idle is the normal torque reserve at work. Judge by rpm.

| Pattern | Cause | Tell apart by |
| --- | --- | --- |
| slow swing of 2 to 5 s | air path too strong or a leak, `ip_tq_i_is` | smoke test first |
| fast swing under 1 s with spark | `ip_p_d_is` too strong, light flywheel | started with the flywheel or the map |
| swing follows the trim | mixture: leak, dead time, purge | purge hose clamped, smoke test. MS45.0: front sensors unplugged, trims stand still |
| rpm saws between about 900 and 1500 | fuel cut and refire: idle too high, too much air | injection time drops to 0 each cycle |
| rich, trim at the negative end, short time | `c_ti_min` or `c_ti_min_thd` above the needed time, large injectors | injection time stands on one value |
| target correct, rpm 200 high, spark very late, pedal 0 | air leak or stuck idle valve | leak: trims positive. Valve: trims normal. Clamp the valve hose |
| 1100 rpm steady (1000 in drive) | limp home target `ip_n_sp_is_lih` | codes |
| rough, one bank trims positive | misfire: unburnt oxygen reads as lean. Or an exhaust leak before that sensor | P030x; pressure test of the exhaust |
| rough after a cam or VANOS job, load higher than before | cam stuck with overlap | cams against the idle maps, [vanos.md](vanos.md#setpoint-maps) |

[xdf450: ip_tq_i_is, ip_p_d_is, c_ti_min, c_ti_min_thd, ip_n_sp_is_lih]

**Smallest change:** repair leaks and fuel first, reset the adaptation and idle for some minutes over 85 C coolant, so that the DME can learn its torque. Only then lower the gain. Light flywheel: the +20 to +80 rows of `ip_p_d_is` by 20 to 30 %. [idle.md](idle.md#big-cams-and-light-flywheels), [idle.md](idle.md#learned-torque)

## Stalls

| Last second before the stall | Cause | Item or test |
| --- | --- | --- |
| rpm falls through the target after clutch in | intercept too late, reserve too small | `ip_n_max_inf`, `ip_tq_add_is_bol_bas` |
| injection time 0 until under 800 rpm | fuel returns too late after overrun | [limits.md](limits.md#overrun-fuel-cut) |
| when driving off, spark already high | drive-off torque | `ip_tq_drof_fast`; empty in the MS45.0 B images and M56 |
| lambda very lean first (MS45.0: external wideband), rpm after | fuel supply | rail pressure |
| trim to the negative end first | rich: purge, leaking injector | clamp purge |
| rpm falls to 0 in one row, all else normal | crank signal, ignition supply | oscilloscope, code P0335 (`fmy_id_crk_not_plaus`) |
| all channels stop together | supply or relay of the DME | voltage at the DME |
| 1 to 2 s after every start | see No start | codes |

[xdf450: ip_n_max_inf, ip_tq_add_is_bol_bas, ip_tq_drof_fast, fmy_id_crk_not_plaus*; xdf451: fmy_id_crk_not_plaus*; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S04J2R, 4570LO00S0OI2N]

**Order:** which falls first, fuel, spark or rpm? The first one is the cause. At 10 rows/s the order is not visible: the link runs at 9600 baud, get it to 125000 first. [logging.md](logging.md#sample-rate)

## No start

Connect before cranking and log at least 5 s of it. Useful in this state: rpm, battery, coolant, injection time, timing. Load, lambda, trims and knock are not.

| Log while cranking | Meaning | Next measurement |
| --- | --- | --- |
| no connection at all | supply, ground, K-line, or a dead program after a flash | pins with a meter; [flashing.md](flashing.md#recovery) |
| battery under 9 V | battery, cable | starter current |
| rpm 0 while the starter turns | no crank signal | oscilloscope at the sensor, code P0335 |
| rpm jumps by 100 or more (one step is 32) | reluctor or sensor gap; cam and crank do not agree | oscilloscope, both signals |
| rpm 150 to 300, injection time 0 | DME does not release fuel: immobiliser or no synchronisation | codes |
| rpm and injection time present, no fire | fuel, spark or compression | rail pressure, spark tester, compression |
| fires and dies within 1 to 2 s | immobiliser, or fuel pressure falls | codes, pressure |
| very long time, wet plugs | flooded: coolant reads too cold, or start fuel too high | coolant against outside temperature |

- **Synchronisation has no channel.** An rpm value proves crank teeth, not that the DME knows the cylinder. Codes and an oscilloscope do. [sensors.md](sensors.md#crankshaft-and-camshaft)
- **Spark and injection channels are commands.** A coil without supply still shows a timing value. Test at the plug and with a noid light.
- **Immobiliser:** the EWS (E46, E83, E85) or CAS (E60) must release the DME. The sign is steady rpm, no injection, codes of the `fmy_id_imob_1` to `fmy_id_imob_4` group. After a DME or EWS/CAS swap or a foreign full write, check this first. What the system is: [flashing.md](flashing.md#immobiliser). [xdf450: fmy_id_imob_*]
- **Straight after a flash:** wrong family, missing calibration or wrong sum. Read back and compare: [flashing.md](flashing.md#match-flash-and-mpc). A wrong monitoring sum alone does not stop the start; it limits the throttle.
- **Straight after an injector change:** start fuel `ip_mffpr_cst` and `ip_mff_cst` is a mass. Correct constants scale it. Do not scale it a second time. [xdf450: ip_mffpr_cst, ip_mff_cst] [fuel.md](fuel.md#start)
- **Straight after a change to E85 by `c_mff_fac`:** the start masses do not follow it. Raise them by hand. [fuel.md](fuel.md#e85-and-other-fuels)
- **Starts cold, not hot (or the other way):** compare `TCO` with a thermometer, then rail pressure 10 minutes after switching off.
- **Smallest change:** none in the file until rpm, release, pressure and spark are proven.

## Low battery

`BATTERYVOLTAGE` under 12 V with the engine running is an alternator, belt or cable fault.

- **Fuel:** dead time grows from 0.508 ms at 14 V to 0.768 at 12 V and 1.148 at 10 V on B30 and M56; B25 0.548, 0.808 and 1.188 (`ip_ti_add_dly`). [xdf450: ip_ti_add_dly; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0OI2N] The DME corrects it for stock injectors. With other injectors and the stock curve, idle trims move with electrical load.
- **VANOS** releases under 10.5 V, the pump delivers less, the coil has less energy.
- **Lean only when voltage is low:** pump supply or dead time. Measure voltage at the pump under load; the channel is the voltage at the DME.
- **Test:** idle, then lights, blower and rear window on. Trim moves by more than 3 %: dead time curve. [injectors.md](injectors.md#dead-time)

## What a log shows

- Idle: rpm, `INJECTIONTIME-`, `IGNITIONTIMING`, both trims, `MASSAIRFLOW`, battery. Rpm moves in steps of 32, which is 4.5 % at 700, and throttle in steps of 1.87 deg: neither shows a small swing. Injection time, timing, load and air mass have two bytes and do.
- Start: rpm, battery, coolant, injection time. [adx: ENGINESPEED, INJECTIONTIME-, IGNITIONTIMING, BATTERYVOLTAGE, TCO]
- Not visible: idle target, valve duty, learned idle torque, fuel cut flag, synchronisation, immobiliser release, fuel pressure. [log-channels.md](log-channels.md#not-in-the-log)

## Flaws to look for

- Idle gains changed while a leak or a wrong dead time is still there.
- Moving spark at steady rpm treated as a fault. It is the torque reserve.
- Idle target raised to hide a stall: above `ip_n_sp_is_mon_max_mon` the effect is unknown, clipped or a torque fault. [idle.md](idle.md#the-monitor-cap)
- Idle judged below 72 to 85 C coolant, before the torque adaptation may learn.
- Logged injection time or timing taken as proof of fuel or spark at the cylinder.
- Start fuel changed before codes, pressure and crank signal were checked.
- Several changes between two starts, or a second try on a hot engine compared with a cold one.

# Link G4X and G5: ignition modes, drives and engine configuration

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents

- 1. Engine Configuration settings
- 2. Custom TDC points
- 3. Which ignition mode each ECU supports
- 4. Which injection mode each ECU supports
- 5. Ignition Mode: what each option fires
- 6. Rotary drive allocation
- 7. RX-7 plug-in trailing drives
- 8. Ignition Drive Reallocation
- 9. Drive limits and coil hardware
- 10. Distributor rotor phasing
- 11. Checks for a misfire that follows the wiring
- 12. Runtime values to log
- 13. Flaws to look for
- 14. Not documented

Angle calculation, corrections and dwell: [ignition.md](ignition.md). Sync needed per mode:
[trigger.md](trigger.md). Wiring of coils and igniters: [wiring-outputs.md](wiring-outputs.md).

## 1. Engine Configuration settings

`Engine Configuration` in PCLink [help: engine_configuration]:

| Setting | Options and notes |
| --- | --- |
| `Number of Cylinders` | cylinders or rotors |
| `Engine Type` | `2 Stroke`, `4 Stroke`, `Rotary` |
| `Custom TDC` points | Off for evenly spaced engines (most); On shows the `TDC Points Table`, section 2 |
| `Firing Order Table` | the firing order; wiring does not depend on it with one drive per cylinder [help: engine_configuration, multi-coil_direct_spark_igniti] |
| `Serial Port 1 Mode`, `Serial Port 2 Mode` | normally `PCLink Serial` and `Off`; the DC5 Integra Type R plug-in needs `Honda Integra DC5 immobiliser` and `Honda Integra DC5 Dash` |
| `Initial Baud Rate` | only with port 1 = `PCLink Serial`; takes effect at the next power up; dashes on RS-232 keep this rate |
| `Description` | 20 characters |
| `Vehicle Identification Number (VIN)` | 17 characters |
| `Memo Text` | free notes, stored in the ECU, `ctrl + M` |

- `Memo Text` often holds the engine code, boost level and tuning date [help: engine_configuration].
  Ask for it first when you get a tune of unknown origin.
- `Serial Port` mode `GEMS EVO ACD Controller` writes to CAN runtimes: `CAN Freq 1` to `4` = LF, RF, LR, RR
  wheel speed, `CAN An 1` = demand pressure, `CAN An 2` = accumulator pressure, `CAN An 3` = running mode
  (8 lock, 12 hand brake, 20 foot brake, 24 decel, 28 accel, 36 start), `CAN An 4` = diff mode (0 free,
  10 gravel, 20 snow, 30 tarmac, 40 lock) [help: engine_configuration]. Do not use the same CAN channels
  for something else.
- One `Engine Cycle Count` step is two crank turns on a four-stroke and one on a two-stroke or rotary
  [help: trigger_runtimes].

## 2. Custom TDC points

For odd-fire engines [help: engine_configuration]:

- The table holds the engine position of each TDC, 0 to 720 deg on a four-stroke and 0 to 360 deg on a
  two-stroke.
- **Entries are in firing order, not by cylinder number.** Entry 2 is the second cylinder that fires.
- Example of the help for an odd-fire six: 0, 150, 240, 390, 480, 630 [img: customtdctable.png].
  That is a 150 / 90 deg pattern.
- Check: values rise, the first is 0.0, and all gaps including the wrap from the last entry back to
  720 match the crank and bank angle.
- The shortest gap is what limits the knock window and the dwell: [knock.md](knock.md).

## 3. Which ignition mode each ECU supports

Piston engines, 2 and 4 stroke [help: engine_configuration]. D = `Distributor`, T = `Twin Distributor`,
W = `Wasted Spark`, S = direct spark.

| Cylinders | G4X Atom, Monsoon | G4X Fury | G4X Storm, Xtreme | G5 Neo 4 | G5 Neo 6 | G5 Pro, Pro V2 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | S | S | S | S | S | S |
| 2 | D W S | D W S | D W S | D W S | D W S | D W S |
| 3 | D S | D S | D S | D S | D S | D S |
| 4 | D T W S | D T W S | D T W S | D T W S | D T W S | D T W S |
| 5 | D | D S | D S | D S | D S | D S |
| 6 | D T W | D T W S | D T W S | D T W S | D T W S | D T W S |
| 7 | D | D | D S | D | D S | D S |
| 8 | D T W | D T W | D T W S | D T W | D T W S | D T W S |
| 9 | D | D | D | D | D | D S |
| 10 | D T | D T W | D T W | D T W | D T W | D T W S |
| 12 | D T | D T W | D T W | D T W | D T W | D T W S (1) |

(1) Direct spark on 12 cylinders not together with `Sequential/Multi-Point Group Staged` injection
[help: engine_configuration].

Rotary modes [help: engine_configuration]:

| Rotors | Atom, Monsoon | Fury | Storm, Xtreme | Neo 4 | Neo 6 | Pro, Pro V2 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | direct | direct | direct | direct | direct | direct |
| 2 | wasted, direct | wasted, direct | wasted, direct | wasted, direct | wasted, direct | wasted, direct |
| 3 | none | direct | direct | direct | direct | direct |
| 4 | none | wasted | wasted, direct | wasted | wasted, direct | wasted, direct |
| 5 | none | none | none | none | none | direct |
| 6 | none | none | none | none | none | wasted, direct |

- The limit is the number of drives: Atom and Monsoon 4, Fury 6, Storm and Xtreme 8
  [help: multi-coil_direct_spark_igniti]; G5 up to 12 [help: ignition_drives].
- The help contradicts itself on 3 and 5 cylinders: the table in `ignition_drives` ticks wasted spark
  for both, while the text says wasted spark needs an even number of cylinders and the table above
  lists none [help: ignition_drives, multi-coil_wasted_spark_igniti, engine_configuration]. The same page excludes
  only Atom and Monsoon from direct spark on 8 cylinders and leading direct on 4 rotors, although the Fury with
  its 6 drives cannot do either. Use the table above.
- Plug-in ECUs are not in this table. Their drives may be used for something else, for example ECU hold
  power on drive 4 of the EVOLink I-III [help: ignitionsetup]: see [plugins.md](plugins.md).

## 4. Which injection mode each ECU supports

From the same page [help: engine_configuration]. All ECUs have `Single-Point Group`, `Multi-Point Group` and
`Group/Staged` for every cylinder count; the table lists what comes on top. Q = `Sequential`,
QS = `Sequential/Staged`, QM = `Sequential/Multi-Point Group Staged`, SS = `Semi-Sequential`,
3S = `Three Stage Sequential`, DI = `Direct Injection`, DP = `Direct/Port Injection`.

| Cyl. | Atom, Monsoon | Fury, Storm, Xtreme | Neo 4 | Neo 6 | Pro, Pro V2 |
| --- | --- | --- | --- | --- | --- |
| 1 | Q QS QM 3S | Q QS QM 3S | Q QS QM 3S DI DP | as Neo 4 | as Neo 4 |
| 2 | Q QS QM SS | Q QS QM SS 3S | Q QS QM SS 3S DI DP | as Neo 4 | as Neo 4 |
| 3 | Q | Q QS QM | Q QS QM DI DP | Q QS QM DI DP 3S | as Neo 6 |
| 4 | Q SS | Q QS QM SS | Q QS QM SS DI DP | Q QS QM SS DI DP 3S | as Neo 6 |
| 5 | - | Q QM | Q QM DI | Q QS QM DI DP | Q QS QM DI DP 3S |
| 6 | SS | Q QM SS | Q QM SS DI | Q QS QM SS DI DP | as Neo 6 |
| 7 | - | Q | Q DI | Q QM DI | Q QS QM DI DP |
| 8 | SS | Q SS | Q SS DI | Q QM SS DI | Q QS QM SS DI DP |
| 9 | - | - | - | Q QM DI | as Neo 6 |
| 10 | - | SS | SS | Q QM SS DI | as Neo 6 |
| 12 | - | SS | SS | Q SS DI | Q QM (1) SS DI |

(1) Not together with direct spark ignition [help: engine_configuration]. Meaning of the modes:
[fuel-2.md](fuel-2.md) section 1; staging in [fuel-extra.md](fuel-extra.md), DI in [fuel-extra-2.md](fuel-extra-2.md).

## 5. Ignition Mode: what each option fires

`Ignition > Ignition Setup > Ignition Mode`: [help: ignitionsetup]

| Option | Drives used | Allocation |
| --- | --- | --- |
| `Off` | none | fuel only or diagnosis |
| `Distributor` | 1 | drive 1 to the coil |
| `Twin Distributor` | 2 | alternates 1, 2, 1, 2; drive 1 goes to the distributor that holds cylinder 1 |
| `Wasted-spark` | cylinders / 2 | by **firing order**, see below |
| `Direct Spark` | one per cylinder | by **cylinder number**: drive n to cylinder n, whatever the firing order |
| `Rotary - Leading Wasted` | 3 per 2 rotors | section 6; not for an odd number of rotors |
| `Rotary - Leading Direct` | 2 per rotor | section 6 |

**Wasted spark**: the drive number counts along the firing order, and the partner is the cylinder half
an engine cycle later [help: ignitionsetup, multi-coil_wasted_spark_igniti]:

| Firing order | Drive 1 | Drive 2 | Drive 3 | Drive 4 |
| --- | --- | --- | --- | --- |
| 1-3-4-2 | 1 and 4 | 3 and 2 | | |
| 1-5-3-6-2-4 | 1 and 6 | 5 and 2 | 3 and 4 | |
| 1-8-4-3-6-5-7-2 (Toyota 1UZ) | 1 and 6 | 8 and 5 | 4 and 7 | 3 and 2 |

- A change from wasted to direct spark moves wires, not only the setting: on 1-3-4-2 drive 2 changes from
  cylinders 3 and 2 to cylinder 2 only.
- Each coil needs its own igniter channel, also with two single coils per drive. One igniter output on
  two coils gives very low spark energy [help: ignitionsetup, multi-coil_wasted_spark_igniti].
- `Twin Distributor` example, 1UZ-FE non-VVT, order 1-8-4-3-6-5-7-2: drive 1 fires 1, 4, 6, 7 and drive 2
  fires 8, 3, 5, 2 [help: ignitionsetup].
- `Direct Spark` needs 720 deg sync, so a cam signal (a 4-stroke can be at one of two positions for the
  same crank angle) [help: multi-coil_direct_spark_igniti].

## 6. Rotary drive allocation

L = leading, T = trailing, number = rotor.

`Rotary - Leading Wasted`: [help: ignitionsetup]

| Rotors | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | L1+L2 | T1 | T2 | | | | | | |
| 4 | L1+L2 | L3+L4 | T1 | T2 | T3 | T4 | | | |
| 6 | L1+L2 | L3+L4 | L5+L6 | T1 | T2 | T3 | T4 | T5 | T6 |

`Rotary - Leading Direct`: [help: ignitionsetup] drives 1 to N are L1 to LN, drives N+1 to 2N are T1 to TN
(tables for 1, 2, 3, 4 and 6 rotors).

- **Contradiction for 4 rotors, leading wasted**: the setup page pairs rotors 1+2 and 3+4, the wiring page
  pairs 1+3 on drive 1 and 2+4 on drive 2 [help: ignitionsetup, rotary_ignition_wiring]. Only rotors that
  fire half a cycle (180 deg of eccentric shaft) apart can share a drive, so the firing order decides
  [assumed: same rule as wasted spark, section 5]. The 26B page gives firing order 1-3-2-4 [help: mazda13bs6_26b]:
  with that order the partners are 1+2 and 3+4, which supports the setup page. The pairing 1+3 and 2+4 would
  belong to an order 1-2-3-4. Check both drives with a timing light before running.
- Do not use the generic `Direct Spark` or `Wasted Spark` modes on a rotary [help: rotary_ignition_wiring]. The 20B
  and 26B pages list `Direct Spark` all the same [help: mazda13bs6_20b, mazda13bs6_26b]; read it as
  `Rotary - Leading Direct` [assumed].
- Changing between leading wasted and leading direct needs rewiring **and** a new trigger offset
  calibration [help: ignitionsetup, trigger_calibration_full].

## 7. RX-7 plug-in trailing drives

The plug-in ECUs have drive 2 wired to the rear and drive 3 to the front trailing coil, which is swapped against
the Link allocation [help: mazda_13b_ignition_wiring, ignitionsetup]. Two alternative fixes:
[help: ignitionsetup]

- `Ignition Drive Reallocation` on, channel 2 to drive 3 and channel 3 to drive 2 [img: rx7pnpignfix.png], or
- a trigger offset of 180 (the wiring page says "~180").

Use one of them, not both: with both, the trailing pair is swapped back [assumed]. The leading coil hides
the error, because it fires both rotors. That is why leading and trailing marks must both be checked
[help: trigger_calibration_full, trigger_calibration]. G4+ allocated these drives differently, so an offset
from a G4+ tune cannot be copied [help: trigger_calibration_full].

## 8. Ignition Drive Reallocation

Since G4X 6.24.370 and G5 7.1.370 [help: ecu_firmware_version_information]. Options `Off` and `On`; with `On`
the `Ignition Drive Reallocation Table` appears [help: ignitionsetup]:

- X axis = ignition **channel** out of the ignition calculation (cylinder number in direct spark).
- Value = the physical **drive** that carries it.
- Example: channels 1 to 4 with values 1, 2, 3, 5 moves cylinder 4 to `Ign 5`, on an EVOLink I-III whose
  drive 4 is used for ECU hold power [help: ignitionsetup] [img: ignreallocexample.png].
- `Ignition Test` selects the channel, so it follows the table [help: ignitionsetup].
- The Trigger Scope shows the status of the `Ignition 1` **pin**. If channel 1 was moved, the scope does
  not show cylinder 1 any more. The status is that of the internal driver: with `Spark Edge` = `Rising` it reads
  `Inactive` while the coil charges [help: trigger_scope].

## 9. Drive limits and coil hardware

| Item | Value | Source |
| --- | --- | --- |
| Output high | 20 mA at 5 V | [help: ignition_drives, ignition_current] |
| Output low | 2 A | [help: ignition_drives] |
| Output low, `Ign 7-8` on Neo 6, `Ign 9-12` (shared with `Inj 13-16`) on Voodoo Pro | 5 A | [help: ignition_drives] |
| Internal igniters: BMW M50 plug-in | 10 A per channel | [help: bmw_m50tub25_internal_ignitor] |
| Internal igniters: Mini R53 and Polaris RZR XP 900 plug-ins, only `IGN 1` and `IGN 2` | 10 A per channel | [help: bmw_mini_cooper_s_r53_internal_ignitor, polaris_rzr_xp_900_internal_ig] |
| Coil primary resistance | typically 0.4 to 1.0 ohm | [help: coil_requirements] |
| Suppressor capacitor, coil positive to ground | 0.5 to 3 uF, one per bank on V and boxer engines | [help: ignition_system_wiring] |
| HT lead resistance | typically 1000 to 5000 ohm by length, suppressed type | [help: ignition_system_wiring] |

- **Vendor conflict, Neo 4, Neo 6 and Pro V2**: the figures above are the help's. Link's specification pages give
  every `Ign` output 5 A, a 100 ohm pull-up to 8 V and a flywheel diode
  [web: kb-g5-neo-specification, kb-g5-pro-v2-specification]. Unresolved: [hardware.md](hardware.md) section 12.
- The drives are logic outputs for igniters. Coils are not wired to them directly
  [help: igniter_requirements, rotary_ignition_wiring].
- On ECUs with an internal igniter the 10 A limit makes dwell part of the hardware limit: a longer dwell
  or a coil with lower inductance raises the peak current
  [help: bmw_m50tub25_internal_ignitor, polaris_rzr_xp_900_internal_ig].
- With a boosted engine that misfires at high load, a plug gap as small as 0.5 mm can be needed
  [help: ignition_system_wiring].
- Spare ignition drives can work as auxiliary outputs, low side switched [help: rotary_ignition_wiring,
  auxiliary_outputs]. `ignition_drives` calls them fly-wheeled, but not every ignition output has an internal
  diode [help: auxiliary_outputs]: see [outputs.md](outputs.md).

## 10. Distributor rotor phasing

A distributor turns at half crank speed on a four-stroke, at crank speed on a two-stroke or rotary.
The rotor points to a post for a limited angle, so the phasing sets the usable timing range:
[help: distributor_ignition]

- At the least advanced timing in use (typically about 10 deg BTDC) the rotor tip should be just leaving
  the post.
- The point where the leading edge of the tip reaches the post is the most advanced usable timing.
- A wider tip gives a wider range [img: hmfile_hash_cde6f95e.png].

So strong retard (launch, anti-lag) on a distributor engine can fire while the rotor is past the post.
The result looks like an ignition cut or cross-fire, not like retard [assumed].

## 11. Checks for a misfire that follows the wiring

1. At 0 RPM run `Ignition Test` for each channel and note which plug fires. Compare with sections 5 and 6
   and with the reallocation table. The test works only at 0 RPM [help: ignitionsetup].
2. If the right plugs fire in the test but the engine pops: `Firing Order Table`, then trigger offset wrong
   by 360 deg (direct spark fires on the exhaust stroke): [trigger.md](trigger.md).
3. Wasted spark hides a 360 deg error, direct spark does not. An engine that ran on wasted spark
   and fails after the change to direct spark needs the offset checked by 360 deg
   [assumed: from the pairing in section 5].
4. If the misfire comes only at load: dwell, coil supply voltage, plug gap
   [help: ignition_system_wiring].

## 12. Runtime values to log

| Value | Use |
| --- | --- |
| `Dwell Time` | measured dwell; collapse at high rpm shows the distributor limit [help: ignition_runtimes] |
| `Ign 1` ... `Ign 12` status, duty, frequency | shows what a pin does; the CSV export writes the function into the name, for example `Ign 1 - Ignition` [web: sample-pc-log-csv] |
| `% Ignition Cut` | separates a commanded cut from a misfire [help: limit_runtimes] |
| `Engine Kill Status` (log: `Engine Kill`) | `Active` = 100% fuel and ignition cut from stop switch, starter control, ignition switch, hold power, anti-theft, over voltage [help: limit_runtimes] or `Throttle Safety` [help: analog_runtimes] |

## 13. Flaws to look for

- `Wasted-spark` pairs wired by cylinder number instead of firing order.
- `Direct Spark` with trigger sync `None` or `Crank Pulse 1x`.
- `Spark Edge` wrong for the igniter, most often on Honda: the Civic plug-ins need `Rising`
  [help: honda_ignitor_ignition_mode_selection, honda_ignitors].
- S13 and S15 plug-ins: `Ignition Mode` left on the wrong one of distributed and direct spark
  [help: nissan_srca_ignition_mode_selection].
- Custom TDC values entered by cylinder number.
- Custom TDC On with an even-fire engine and leftover values.
- Reallocation table that sends two channels to one drive, or to a drive that has another function.
- Rotary offset changed by 180 deg *and* trailing drives swapped.
- 12 cylinders on Voodoo Pro with direct spark and `Sequential/Multi-Point Group Staged`.

## 14. Not documented

- Reallocation on wasted spark: whether channels are then pairs in firing order. The rotary example shows
  that channels follow the drive list of the chosen mode [assumed].
- Behaviour with two channels on one drive.
- Ignition support table for plug-in ECUs.
- Input threshold or impedance the igniter needs at 20 mA.

# Link G4X and G5: trigger setup, calibration and faults

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents

- 1. What the triggers must deliver
- 2. Trigger Mode
- 3. Sensor settings per trigger
- 4. Tooth settings
- 5. Sync Mode
- 6. Arming threshold (reluctor)
- 7. Trigger offset: sign and size
- 8. Setting base timing
- 9. Rotary calibration
- 10. After a firmware update

Trigger scope, error counter, `Trigger 1 State`, wheel faults and log diagnosis:
[trigger-2.md](trigger-2.md). Settings per engine: [engines.md](engines.md),
[engines-n-z.md](engines-n-z.md). Wiring: [wiring.md](wiring.md).

## 1. What the triggers must deliver

- **Trigger 1** gives crankshaft position and speed. **Trigger 2** gives the position in the firing order (sync)
  [help: trigger_inputs_wiring]. VVT cam sensors go to `DI1` to `DI4` or Trigger 2: [vvt.md](vvt.md).
- Direct spark and sequential injection need a Trigger 2 signal from a wheel that turns once per 720 deg
  [help: trigger_inputs_wiring].

| Sync known to | Possible on a four-stroke | Source |
| --- | --- | --- |
| 360 deg (sync `None` with a gap, or `Crank Pulse 1x`) | group injection with distributor or wasted spark | [help: trigger_setup] |
| 720 deg (`Cam Pulse 1x`, `Cam Level`, `Cam Pulse Window`) | also sequential and direct spark | [help: trigger_setup] |

For rotary and two-stroke engines, 360 deg is a full cycle. Per-cylinder ignition trims need a trigger pattern
with full sync [help: individual_cylinder_ignition_trim]; knock trims by cylinder then need it too [assumed: the
knock page does not say].

## 2. Trigger Mode

`Triggers > Trigger Setup > Trigger Mode` tells the ECU the tooth pattern [help: trigger_setup].

- **Changing `Trigger Mode` resets all trigger parameters to presets, also the `Trigger Offset`**
  [help: trigger_setup]. Note every trigger setting before the change and set base timing again after it.
- Many engines have their own mode. Generic ones are `Multi-tooth` (even teeth) and
  `Multi-tooth / Missing` (one or more gaps) [help: trigger_setup]. PCLink and the help spell the second one in
  several ways (`MultiTooth / Missing`, `Multi Tooth/Missing`).
- The dedicated modes hide or fix settings such as tooth count, so a missing setting is not a fault
  [assumed from "only visible in certain trigger modes", help page trigger_setup].

Nissan 360 slot optical sensors [help: specific_trigger_modes]:

| Mode | Use |
| --- | --- |
| `Nissan 360 Opto` | coil-on-plug engines; 4, 6 or 8 slots of different width, sizes calculated from the cylinder number |
| `Nissan 360 Opto with Distributor` | one wide slot, the rest equal (RB20E, RB30ET and similar) |
| `Nissan 360 Opto Widest Slot` | only if neither of the others fits; looks for the widest slot like G4+ |

`Nissan 360 Opto Widest Slot` setup [help: specific_trigger_modes]:

1. 360 slot signal on `Trig 1`, 4/6/8 slot signal on `Trig 2`. `Injection Mode` = `OFF`.
2. The mode loads its defaults: both types `Optical/Hall`, both pull-ups `ON`, Trigger 1 edge `Rising`, Trigger 2
   edge `All`.
3. Crank and capture a trigger scope. Count the trigger 1 teeth during the widest trigger 2 slot (the help's
   step says "gap", the setting says slot), enter the number as `ECCS Widest Slot` (typically a multiple of 4).
4. Crank again: both signal statuses must show `Yes` and the speed must be steady. Restore the injection
   mode, store, set base timing before the first start.

The factory 360 sensor is known for trigger faults at high rpm, and with other cams or valve springs. They feel
like a misfire or a rev limit that is lower than set. Remedies in the help: less play in shaft, spline and belt;
a new sensor; an aftermarket disc or cam trigger kit; best, a crank trigger with cam sync
[help: specific_trigger_modes].

## 3. Sensor settings per trigger

Under `Triggers > Trigger 1` and `Trigger 2` [help: trigger_setup]:

| Setting | Options | Notes |
| --- | --- | --- |
| `Trigger Type` | `Reluctor`, `Optical/Hall` | the page also writes "Opto/Hall" |
| `Trigger Filtering` | levels; engine pages mostly use `Level 1 (Low)` [help: audi135, toyota2jz] | hardware filter; use the least that works |
| `Trigger Pull-up` | `ON`, `OFF` | only Optical/Hall; most need `ON`. `OFF` when piggy-backing, because the factory ECU supplies it |
| `Trigger Edge` | `Rising`, `Falling`, `All` | only Optical/Hall |
| `Trigger Arming Threshold` | table | only Reluctor, section 6 |

- A **reluctor** always triggers on the falling zero crossing, after the voltage passed the arming level
  [help: incorrect_trigger_wheel_design, setting_trigger_arming_voltage]. `Trigger Edge` exists only for Optical/Hall
  [help: trigger_setup], so swapped polarity can only be fixed in the wiring.
- Correct reluctor polarity: voltage goes **positive as the tooth approaches and negative as it leaves**, so the
  steep part between the peaks falls [help: reluctormagnetic_sensors] [img: hmfile_hash_9b74d0bf.png]. In the wrong
  polarity the steep part rises and the falling crossing is a slow slope
  [img: hmfile_hash_93956a55.png], so timing then drifts with speed.
- A Hall edge change moves the trigger event by the width of the tooth, so the offset must be set again.
- Hall supply: many sensors need regulated 5 or 8 V, not 12 V. The Honeywell GT101 is not suitable as
  a trigger sensor [help: halloptoproximity_sensors]. G5 wire-in ECUs have no 8 V output; the pin of the G4X header
  is an ignition switch input there [help: power_supplies].
- The shield is connected at the ECU end only; the sensor grounds return to the ECU sensor ground
  [help: trigger_inputs_wiring] [img: hmfile_hash_d288ef85.png].
- `RPM Filtering`: `1 - Default`, `2`, `3`, `4` = number of TDC readings averaged for `Engine Speed`. Only for
  one and two cylinder engines with a strongly pulsing speed [help: trigger_setup]. On other engines a higher
  value hides trigger trouble and delays rpm limits [assumed].

## 4. Tooth settings

| Setting | Meaning |
| --- | --- |
| `Multi Tooth Position` | `Cam` or `Crank`: where the multi tooth wheel sits |
| `Tooth Count` | teeth as if none were missing: a 60-2 wheel is 60. Maximum 200 |
| `Missing Teeth` | teeth missing **per gap**: 60-2 is 2 |
| `Number Of Gaps` | number of gaps; must be evenly spaced and equal |
| `Sync Tooth` | trigger 1 tooth used to check the cams, counted from the sync point |

[help: trigger_setup]

- `Tooth Count` must divide evenly into 360. A 32 tooth wheel (11.25 deg) gives uneven timing between cylinders
  [help: trigger_setup].
- With a wheel on a shaft that is not at crank speed, count per crank or cam turn as the setting asks. The
  Mazda 13B S4/S5 page uses 12 for a 24 tooth wheel because of the 2:1 drive [help: mazda13bs4].
- `Sync Tooth` 3 with a missing tooth wheel = the third tooth after the gap. No cam tooth used
  for sync or VVT may cross this tooth at any point of the cam movement [help: trigger_setup].
- The help says `Sync Tooth` is only visible in the missing tooth mode, but also explains it for `Multi-tooth`,
  and engine pages list it (value 1) for multi-tooth engines [help: trigger_setup, hondab16, toyota2jz].

Where Trigger 2 may lie [help: trigger_setup]:

| Trigger 1 | Rule |
| --- | --- |
| `Multi-tooth` | the trigger 2 edge must stay between the **same two** trigger 1 teeth, away from both. Crossing one = sync lost, misfire or stop |
| `Multi-tooth / Missing` with `Cam Pulse 1x` | may cross teeth, but never lie in the gap; keep away from the `Sync Tooth`, or it can sync wrongly at start |
| any, with VVT cams | no tooth of any VVT cam may cross the sync tooth over the full travel |

Belt stretch, a new belt tension or a cam wheel moved by some degrees can shift trigger 2 across a tooth on an
engine that ran well before.

## 5. Sync Mode

`Triggers > Trigger 2 > Sync Mode`, visible in some trigger modes only [help: trigger_setup]:

| Option | Trigger 2 signal | `Multi-tooth` | `Multi-tooth / Missing` | Sync |
| --- | --- | --- | --- | --- |
| `None` | not used | no | yes | 360 |
| `Crank Pulse 1x` | one edge per crank turn | yes | yes, no gain over `None` | 360 |
| `Cam Pulse 1x` | one tooth per cam turn | yes | yes | 720 |
| `Cam Level` | half-moon, high for one crank turn | no | yes | 720 |
| `Cam Pulse Window` | one tooth out of several | no | yes | 720 |
| `MAP Level` | ignored, MAP is used | no | yes | 720 |

- The help's table for `Cam Level` heads the first column "Multi-tooth", but its picture is a 12-1 wheel and the
  text says it does not work with `Multi-tooth` [help: trigger_setup] [img: hmfile_hash_cf202488.png].
- **`Cam Pulse Window`**: the ECU looks for a trigger 2 tooth inside `Window Length` degrees **before** the
  `Sync Tooth`. The window comes round once per crank turn: the sync tooth must fall in it on one turn, and no cam
  tooth on the other turn [img: hmfile_hash_40b33434.png]. It must cover the full VVT travel plus margin. Vendor
  example: sync tooth 5, 30 deg window for a fixed cam, 80 deg for a cam with 50 deg travel. The tooth must never
  lie in the trigger 1 gap [help: trigger_setup].
- **`MAP Level`**: finds the intake stroke from a MAP dip while cranking. Needs MAP pulses in one half of the
  cycle only: 1 or 3 cylinders, or a sensor on a single runner. `MAP Offset` is the threshold below `BAP`:
  [help: trigger_setup]

| MAP dip in one crank turn | Decision |
| --- | --- |
| more than `MAP Offset` below BAP | intake half |
| less than half of `MAP Offset` | power half |
| between both | undefined; tries again on the next turn |

  Connect MAP to `An Volt 1` so that the trigger scope shows it [help: trigger_setup]. Added with G4X 6.17.8
  [help: ecu_firmware_version_information]. A leaking intake, an open throttle or ITB linkage out of balance
  changes the dip and therefore the sync.

## 6. Arming threshold (reluctor)

The input arms when the voltage exceeds the table value and triggers at the next falling zero crossing. The table
has one cell per 1000 rpm; sensor voltage grows with speed, so the values rise too
[help: setting_trigger_arming_voltage].

Rule: **arming voltage = half of the peak voltage (zero to peak, not peak to peak) of the smallest tooth** at that
speed [help: setting_trigger_arming_voltage, trigger_scope]. Smallest tooth 5.0 V: 2.5 V. In the scope example, 6 V
peak: 3 V [img: hmfile_hash_3fca88c0.jpg].

1. Hold the speed of the cell, capture (oscilloscope preferred, trigger scope works), read the lowest peak.
2. Enter half. Repeat for every 1000 rpm step and for both triggers.
3. First cell: measure while cranking with fuel and ignition off.

- The first cell was **0 rpm before G4X 6.17.8 and is 500 rpm since** [help: ecu_firmware_version_information].
  The setup page still speaks of the zero cell [help: setting_trigger_arming_voltage].
- Too high: teeth are missed, first at cranking (no rpm, slow sync). Too low: noise arms the input, extra teeth.
- `Trigger 1&2 Arming` is the measured arming voltage of the hardware [help: ecu_status_runtimes]. It should
  follow the table; if it does not, look at `Hardware Block 2` and `Hardware Block 3`, the status of the arming
  hardware of trigger 1 and 2 [help: ecu_status_runtimes].
- The vendor warns against trial and error with arming and filtering [help: solving_triggering_issues].

## 7. Trigger offset: sign and size

`Trigger Offset` shifts ignition **and** injection timing. A larger number advances both, a smaller one retards
[help: trigger_calibration_full].

Correction from a timing light: new offset = old offset + (locked angle - angle seen, both BTDC). Locked 10,
light shows 6 BTDC: add 4 [assumed from the sign rule].

First value for `Multi-tooth / Missing`, from the angle between the first tooth after the gap and the sensor at
TDC 1 [help: trigger_calibration_full]:

| At TDC 1 the first tooth after the gap ... | Offset |
| --- | --- |
| passed the sensor 40 deg ago | -40 |
| is still 60 deg before the sensor | 60 |

- The result can be wrong by 360 deg, depending on the sync pulse. If the plug fires with the valves open, add or
  subtract 360: -40 becomes 320, 60 becomes -300 [help: trigger_calibration_full].
- Wasted spark and distributor engines can run with a 360 deg error of the offset; with direct spark or sequential
  injection the spark and the injector timing are one turn out.
- An offset from G4+ or from another ECU brand is not a source: the sync point definitions differ.
- Offsets per engine and in the sample maps are starting points: [engines.md](engines.md).

## 8. Setting base timing

`Triggers > Calibrate > Set Base Timing` [help: trigger_calibration_full]. While this window is open, ignition is
locked to `Lock Ignition Timing To`. Fields [img: setbasetiming2.png]: lock angle (example 10.0), offset, delay
in microseconds (example 50). Press Enter after each number; the cell turns blue.

1. For the first check set `Injection Mode` to `OFF` and store, so that a power cycle does not bring fuel back
   [help: trigger_calibration].
2. Lock to an angle that has a mark (0 or 10 BTDC are common).
3. Change the **middle field** (offset) until the light shows the locked angle.
4. Set the ignition delay: [ignition.md](ignition.md).
5. `Done` keeps the values, `Cancel` restores the old ones. Then **store**.
6. Repeat with the engine running at a stable speed: crank speed varies while cranking, so the first
   reading is inaccurate. The help says 2000 to 4000 rpm [help: trigger_calibration].

- With the window open the engine runs on fixed timing: a log made in that time shows no table value.
- Set the offset before cam calibration. Cam positions are measured against TDC, so a later change of the offset
  shifts them all [help: vvt_settings].
- On wasted spark a light with a coil-pack pickup can double-count; use its two-stroke or 1:1 setting [assumed].

## 9. Rotary calibration

A rotary does not idle on TDC timing, so the trailing spark is used [help: trigger_calibration_full]:

1. `Injection Mode` = `OFF`.
2. Trailing Split Table to -20 where the engine will run (or everywhere).
3. `Set Base Timing`, lock to **0**.
4. Light on the **trailing** plug of the front rotor. Turn the offset until it fires on the 20 deg ATDC mark.
5. `Done`, injection back on, store, but **do not store the changed split table**.
6. Repeat running, about 2000 rpm.

- Marks differ: late 13B only 20 ATDC; early 13B 5 and 20 ATDC; 12A 0 and 20 ATDC. With a mark at
  another angle, use that angle in place of 20 [help: trigger_calibration_full].
- The help states the aim as leading at 5 ATDC and trailing at 20 ATDC, but its own numbers (lock 0, split -20)
  put the leading spark at TDC [help: trigger_calibration_full]. The offset comes out right in both cases,
  because only the trailing mark is used.
- Check leading and trailing: a swapped trailing pair looks correct on the leading plug. The help asks for both
  marks to be checked [help: trigger_calibration, trigger_calibration_full].
- **RX-7 plug-ins** have drive 2 on the rear and drive 3 on the front trailing coil, the reverse of the wire-in
  order. Either a `Trigger Offset` of about 180, **or** `Ignition Drive Reallocation` (channel 2 to drive 3,
  channel 3 to drive 2) [help: ignitionsetup, mazda_13b_ignition_wiring]. Both together, or neither, leave the
  trailing sparks 180 deg out [assumed]. Decide before step 4: with reallocation on, expect an offset about 180
  away from the value without it [assumed]. Details: [ignition-2.md](ignition-2.md).
- Changing between leading wasted and leading direct needs a new calibration [help: trigger_calibration_full].

## 10. After a firmware update

Updates that need the trigger settings or the offset checked [help: ecu_firmware_version_information]:

| Updating to or past | Who | Action |
| --- | --- | --- |
| G4X 6.15.18 | reluctor triggers | verify the offset (edge fault fixed) |
| G4X 6.16.27 | `Subaru V7-10` mode | offset moved by 360 deg |
| G4X 6.17.8 | reluctor | first arming cell is now 500 rpm: check it |
| G4X 6.20.15 | **everyone** | check the offset with a light (sync on the first gap gave a wrong point) |
| G4X 6.29.5, G5 7.6.5 | `Mitsubishi EVO 10` coming from 6.26.11 / 7.3.11 or later | adjust the offset by 360 deg |
| G4X 6.31.2, G5 7.8.2 | Mitsubishi Colt mode | trigger 1 edge `Falling`, trigger 2 edge `Rising`, set the offset again |

The help writes the EVO 10 range as "between 6.26.11/7.3.11 and this firmware".

Sample maps also changed, so an old and a new one differ in offset: ST185 and ST205 by 360 deg in PCLink 6.19.105,
Nissan 360 Opto maps (NS13, NS15, NGTR, NGTT and others) in PCLink 7.1.21 [help: pclink_version_information].

Faults fixed in later versions, useful when an old ECU does not sync [help: ecu_firmware_version_information]:

| Fixed or improved in | What |
| --- | --- |
| G4X 6.17.8 | MX5 and EVO 1-6 sync; Subaru V1-6; sync on low inertia engines |
| G4X 6.18.8 | noise resistance of high tooth counts, also Nissan 360 Opto |
| G4X 6.19.37 | Nissan 360 Opto Widest Slot, MX5 sync, `Engine Speed ROC` calculation |
| G4X 6.19.56 | `Multi-tooth / Missing` with a 4-1 wheel |
| G4X 6.20.15 | faster sync for missing tooth without trigger 2; VQ35 mode also for VR38; Nissan 360 Opto with inlet VVT |
| G4X 6.20.33 | Renault and EVO 10 VVT |
| G4X 6.21.14 | occasional no start on MX5 NA6 and EVO 1-6 |
| G4X 6.23.6 | EVO 7-9 sync |
| G4X 6.24.370, G5 7.1.370 | Suzuki K6A sync |
| G4X 6.26.11, G5 7.3.11 | Rover K Series 14-3-13-2 sync |
| G4X 6.27.6, G5 7.4.6 | faster engine sync; BMW S52 and S54 modes |
| G4X 6.29.5, G5 7.6.5 | `Engine Speed ROC` for the Subaru V1-6 mode |

Trigger modes added later need at least that firmware: [firmware-versions.md](firmware-versions.md).

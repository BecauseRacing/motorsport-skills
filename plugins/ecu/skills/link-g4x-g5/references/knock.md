# Link G4X and G5: knock control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents

- 1. Hardware and availability
- 2. Decision chain
- 3. Knock Mode
- 4. Level, threshold and detected value
- 5. Frequency and gain
- 6. Knock window
- 7. Lockouts
- 8. Ignition retard and recovery
- 9. Fuel enrichment and recovery
- 10. Transient handling in the normalised modes
- 11. Cylinder allocation
- 12. Trim tables: clearing, storing, reading
- 13. Setup order
- 14. Runtime values to log
- 15. Reading a knock log
- 16. Flaws to look for
- 17. Not documented

Angle calculation: [ignition.md](ignition.md). Sensor pins: [hardware.md](hardware.md),
[pinouts.md](pinouts.md).

## 1. Hardware and availability

- G4X Atom and Monsoon have knock control only from **hardware version 3.0**; older units lack the circuit
  [help: knock_control]. Firmware for the V3 units: from G4X 6.18.8
  [help: ecu_firmware_version_information]. On the other G4X ECUs knock control exists since G4X 6.16.15 (same page).
- On the Monsoon V3 knock uses pin 6, **shared with `DI4`**: one or the other
  [help: monsoon_ecu_header_pinout]. `DI4` is a VVT cam input, so check it on a VVT engine. On the Atom V3
  knock is also on pin 6 [help: tiny_ecu_header_pinout].
- Fury, Storm, Xtreme, Voodoo Pro, Pro V2, Neo 4 and Neo 6 have `Knock 1` and `Knock 2`:
  [pinouts.md](pinouts.md). They connect directly to a one or two terminal sensor. One terminal: single core
  shielded cable, engine block is the return. Two terminals: twin core shielded cable, return to sensor ground at
  the ECU [help: knock_inputs]. In both drawings the shield is joined to sensor ground at the ECU only
  [img: hmfile_hash_04aeeb14.png].
- The help says "many" G4X and G5 ECUs have internal knock control, without a list [help: knock_control].
- **Sensor assignment**: which cylinder listens to `Knock 1` or `Knock 2` is not described in the help.

## 2. Decision chain

1. The signal passes the filter (`Freq Channel`) and, in the regular modes, the gain (`Gain Channel`).
2. It is measured inside the knock window after each ignition event.
3. The level (regular) or the normalised level is compared with the threshold.
4. Above the threshold: retard and / or enrichment is written to the trim table cell of the cylinder's
   allocation, and the counters increase.
5. After a delay without knock the trim is taken back at a fixed rate.

Sources: [help: knock_control_settings, knock_control_runtimes]. Knock control and windowing only
operate above **500 RPM** [help: knock_control].

## 3. Knock Mode

`Knock Control` settings, `Knock Mode` [help: knock_control_settings]:

| Option | Level used | Action |
| --- | --- | --- |
| `OFF` | - | none |
| `Ignition Trims` | filtered level | retard |
| `Fuel Trims` | filtered level | enrich |
| `Ignition and Fuel Trims` | filtered level | both |
| `Normalised Ign` | normalised | retard |
| `Normalised Fuel` | normalised | enrich |
| `Normalised Ign & Fuel` | normalised | both |

- **Normalised** means the current noise is scaled so that steady noise reads **1**, whatever its real
  size. A sample clearly above the recent ones reads more than 1. Constant background noise is
  corrected out, so the threshold is less engine specific [help: knock_control_settings].
- What it cannot see: knock that builds up slowly or is present all the time becomes the new "1"
  [assumed from the principle].
- Normalised modes came with G4X 6.19.37 [help: ecu_firmware_version_information].
- `Gain Channel` and `Knock Level Gain X` do not exist in the normalised modes
  [help: knock_control_settings].
- **Threshold numbers are not portable between the two families.** A regular threshold is on a scale of
  0 to 1000; a normalised one is a small multiple of 1. After a mode change the whole
  `Knock Threshold Table` must be refilled.

## 4. Level, threshold and detected value

| Mode family | `Knock Level Detected` |
| --- | --- |
| regular | `Knock Level Global` - `Knock Threshold` |
| normalised | `Knock Level Normalised` - `Knock Threshold` |

Negative = below the threshold, positive = knock [help: knock_control_runtimes].

- `Knock Threshold Table`: allowed noise over free axes, by default engine speed and load; range 0 to 1000;
  must be filled for each engine [help: knock_control_settings].
- In the normalised modes the threshold is multiplied by a delta gain in transients (section 10). The
  settings page says the threshold *value* is set to table x gain; the runtime page describes
  `Knock Threshold` as the current value of the table [help: knock_control_settings, knock_control_runtimes].
  Which one the log shows during a transient is open: compare the logged value with the table.
- PCLink's default display: `Knock Level Global` 0 to 1020 with warning at 900; `Knock Level Normalised` 0 to
  25 with warning at 3 and error at 5 [pclink: DefaultParameterConfig.rtcr]. The latter is a hint at
  the usual size of normalised knock values, not a documented threshold.
- **Runaway**: in a normalised mode a level above the threshold changes the normalising filter. A reading
  just above the threshold can then climb on that cylinder: a gentle slope instead of a spike. Fix: lower
  `RPM Delta Level` or a slightly higher threshold [help: knock_control_settings].

## 5. Frequency and gain

`Freq Channel` options [help: knock_control_settings]: `Filter = OFF` (test only), `4-10 kHz - Wide Band`,
`10-16 kHz - Wide Band`, and `X kHz Narrow Band` with X = 3.5, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16.

Rule: frequency in kHz = 1800 / (3.14 x bore in mm); the second harmonic (2x) sometimes has the better
signal to noise ratio [help: knock_control_settings]. Calculated:

| Bore mm | 75 | 80 | 84 | 86 | 89 | 92 | 96 | 100 | 104 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Base kHz | 7.6 | 7.2 | 6.8 | 6.7 | 6.4 | 6.2 | 6.0 | 5.7 | 5.5 |
| 2nd harmonic kHz | 15.3 | 14.3 | 13.7 | 13.3 | 12.9 | 12.5 | 11.9 | 11.5 | 11.0 |

Vendor's guide [help: suggested_knock_frequency_sett], all `Narrow Band`:

| Engine | Sensor | Filter |
| --- | --- | --- |
| Mazda 13B, 20B, 26B | Bosch aftermarket | 3.5 kHz |
| Subaru EJ20, EJ25; Mitsubishi 4G63; Nissan SR20DET; Toyota 3S-GTE | Bosch aftermarket | 6 kHz |
| Nissan RB26DETT | Bosch aftermarket | 6 or 7 kHz |
| Toyota 1UZ-FE | factory | 6 kHz |
| Mitsubishi Evo 6 onwards; Subaru WRX V7 onwards | factory | 13 kHz |

- The factory sensors at 13 kHz are read as second harmonic sensors [assumed]; that type works above 10 kHz
  [help: knock_audio]. Replacing one with a wide band sensor means the filter must be chosen again.
- A narrow band sensor shows one thin band in `Knock Audio`; read its frequency from the Y axis. A wide band
  sensor shows noise everywhere; use the formula or compare a capture at safe timing with one at very light
  knock [help: knock_audio].
- `Knock Audio` (PCLink > Tuning > Knock Audio) needs the audio output of an external knock amplifier such
  as the KnockBlock into the PC microphone input. In PCLink 7.8.2 it does not read the ECU [help: knock_audio].
  Link announced capture over USB for G5 ECUs with 1 GB logging, not Voodoo Pro V1 and GT86, for a later version
  [web: new-pclink-features-nov-2026].
- `Gain Channel` scales all levels (regular modes only). If levels reach full scale, reduce it. **0 disables
  the knock signal** [help: knock_control_settings]. A gain change moves every level, so the threshold
  table must follow.

## 6. Knock window

| Setting | Meaning |
| --- | --- |
| `Window Start` | degrees **after the ignition event**, not after TDC. Timing 15 BTDC with start 10 opens the window at 5 BTDC |
| `Window Length` | crank degrees; 40 closes it 40 deg after it opened |

[help: knock_control_settings]

- Because it follows the spark, the window moves with timing. In crank degrees after TDC: start = `Window Start`
  - ignition angle; end = start + `Window Length`. With 30 BTDC, start 10, length 40: from 20 BTDC to 20 ATDC.
  With 5 BTDC: 5 ATDC to 45 ATDC. One setting covers different noise (valve closing) in different cells.
- Limit: `Window Length` + `Ignition Retard Limit` must be **less** than the shortest interval between two
  ignition events [help: knock_control_settings]. Even-fire four-stroke: 720 / cylinders, so 180 deg for 4, 120
  for 6, 90 for 8, 72 for 10, 60 for 12. With `Custom TDC` use the shortest gap ([ignition-2.md](ignition-2.md)).
  `Window Start` is not in the vendor's rule; include it to be safe [assumed].
- V8 example: length 60 and retard limit 8 is 68, under 90; with start 10 it is 78, still under 90.

## 7. Lockouts

Knock control does nothing while any of these is true [help: knock_control_settings, knock_control_runtimes]:

| Condition | Setting | `Knock System Status` |
| --- | --- | --- |
| mode off | `Knock Mode` | `OFF` |
| below 500 RPM | fixed | `Lockout < 500 RPM` |
| engine start phase | fixed, time not given | `Startup Lockout` |
| below speed | `RPM Low Lockout` | `Lockout - RPM Low` |
| above speed | `RPM High Lockout` | `Lockout - RPM High` |
| `TPS(Main)` too low | `TP Low Lockout` | `Lockout - TPS Low` |
| throttle opens or closes too fast | `TP Delta Lockout`; 0 = not checked | `Lockout - TPS Delta` |
| input active | `Disable Digital Input` | `Disabled` |
| launch armed and its limit active | fixed | `Lockout - Launch Control` |
| failed to initialise | - | `Error`: restart the ECU, then vendor support |
| none of them | - | `Active` |

- `RPM High Lockout` switches knock control off **at high rpm**, where the load on the piston is high.
  Compare it with the rev limit.
- Whether existing retard stays applied during a lockout is not stated.
- `TP Delta Lockout` = 0 means "off" only since G4X 6.16.27 [help: ecu_firmware_version_information].
- `Disable Digital Input` can be the clutch or shift input, to mask noise of the gear change
  [help: knock_control_settings, switch-functions].

## 8. Ignition retard and recovery

| Setting | Meaning |
| --- | --- |
| `Ignition Retard Gain` | size of the retard per knock event; typical 0.5 |
| `Knock Trim Gain Table` | further multiplier over the size of the exceedance; 1 = no change, 0 = no trim |
| `Ignition Retard Limit` | maximum retard in degrees |
| `Delay Unit` | seconds or engine cycles for the ignition and fuel delays and rates |
| `Ignition Advance Delay` | time without knock before timing is given back |
| `Ignition Advance Rate` | how fast it is given back, degrees per second |

[help: knock_control_settings]

Retard per event:

- **Regular modes**: percent above threshold x gain x table factor. 1% above with gain 1.0 = 1 deg; 20% above
  with 0.5 = 10 deg [help: knock_control_settings]. Calculate the percent from level and threshold:
  threshold 400, level 480 is 20%. `Knock Level Detected` is the plain difference (80), so do not multiply it by
  the gain in these modes.
- **Normalised modes**: `Knock Level Detected` x gain x table factor. Detected 1 with gain 1.0 = 1 deg; 15 with
  0.5 = 7.5 deg [help: knock_control_settings].

The same gain therefore reacts very differently in the two families: a normalised level of 4 over a threshold of
3 gives 0.5 deg at gain 0.5, while the same ratio in a regular mode (33% above) gives 16.7 deg.

- Each event adds to the cell, up to the limit. With the limit reached the ECU has no further reaction:
  a trim sitting at the limit while the counter climbs means ongoing knock (or a wrong threshold).
- **PCLink defaults since 6.17.22: maximum ignition trim and maximum fuel enrichment are 0**, and the disable
  input is Off [help: pclink_version_information]. With the default limit, knock is counted but nothing is
  retarded [assumed from the limit].
- `Ignition Advance Rate` is described in degrees per second, but `Delay Unit` also names it as
  switchable to engine cycles [help: knock_control_settings]. Ask for `Delay Unit` before you
  calculate a recovery time. In seconds: 6 deg at 0.5 deg/s takes 12 s after the delay.

## 9. Fuel enrichment and recovery

Mirror of section 8 [help: knock_control_settings]: `Fuel Enrichment Gain` (typical 0.5, percent fuel per
percent over threshold, or per unit of detected level in normalised modes), `Fuel Enrichment Limit` (percent),
`Fuel Decay Delay`, `Fuel Decay Rate` (percent per second).

- 20% above the threshold with gain 0.5 = 10% fuel per event.
- With a group injection mode (the help: anything but Sequential or Sequential Staged) the ECU cannot assign
  injectors to cylinders, so the **largest** value of the current cell in all knock fuel trim tables goes to every
  injector [help: knock_control_settings].
- Closed loop lambda sees the added fuel. The help does not say if it is suspended while a knock fuel trim
  is active, and its fixed lockout list has no knock condition [help: cll_runtimes]. If it stays active, it removes the
  enrichment again [assumed]. Check [lambda.md](lambda.md).

## 10. Transient handling in the normalised modes

Not used in the regular modes [help: knock_control_settings]. Tests:

| Test | True means |
| --- | --- |
| `Knock Engine Speed ROC` > `RPM Delta Level` | RPM transient |
| `Knock TPS Delta` > `TPS Delta Level` or `Knock MAP Delta` > `MAP Delta Level` | load transient |

A delta level of 0 is not checked. While a transient is active:

| | RPM transient | Load transient | Both |
| --- | --- | --- | --- |
| Threshold | table x `RPM Delta Threshold Gain` | table x `Load Delta Threshold Gain` | the larger gain |
| Filter speed | `RPM Delta Learning Rate` | `Load Delta Learning Rate` | the faster one |
| `Knock Load Status` | `Changing RPM` | `Changing Load` | `Changing RPM & Load` |

- Learning rates: `Normal` (same as steady), `Medium`, `Fast`.
- `Delta Hold`: engine cycles for which the raised threshold stays after the transient.
- Example: gain 2 with a table value of 3 gives a threshold of 6.
- The three delta values are filtered copies (`... Filter Level` settings) and read 0 in the regular modes
  [help: knock_control_runtimes].
- A full-throttle pull in a low gear is an RPM transient all the way if `RPM Delta Level` is low. The raised
  threshold then applies to the whole pull and real knock can stay below it. Look at `Knock Load Status`
  during pulls: `Stable` is what the table was tuned for.
- The runtime page words `Stable` the wrong way round (delta level settings below their runtimes)
  [help: knock_control_runtimes]; the settings page and the other states show that `Stable` means no delta exceeds
  its level.
- The delta is compared as a signed value "greater than" the level. The help does not say if falling speed
  or load also counts.

## 11. Cylinder allocation

`Cylinder X Allocation` assigns each cylinder to a table, for example `Cyl 1 ITrim Table`:
[help: knock_control_settings]

- Full split (one table per cylinder), one table for all, one per bank, front and rear are all possible.
- Knock is detected per cylinder in every mode; retard per cylinder works in every ignition mode if the triggers
  give full sync [help: knock_control_settings].
- **`Knock Level Gain X`, `Knock Table X Level`, `Knock Table X Counter`, `Knock I-Trim Cyl X` and
  `Knock F-Trim Cyl X` count allocations, not cylinders** [help: knock_control_settings, knock_control_runtimes].
  With the V8 bank example, `Knock Table 1 Counter` covers cylinders 1, 3, 5 and 7.
- Shared tables: knock on one cylinder retards all cylinders in the group.
- `Knock Level Gain X` (regular modes only) evens out the distance to the sensor: 1.00 = no change, 0.50 halves,
  2.00 doubles. With a central sensor on a four, cylinders 1 and 4 need more than 2 and 3. Set it so all
  cylinders read the same when the engine is free-revved without knock
  [help: knock_control_settings].

## 12. Trim tables: clearing, storing, reading

`Knock Ignition Trim X Table` and `Knock Fuel Trim X Table` are live tables that the ECU writes
[help: knock_control_settings].

| `Clear Trim Tables` | At key on |
| --- | --- |
| `ECU Power-On` | all knock trims are 0; the engine starts at full advance. Most used |
| `OFF` | tables hold what they had at the last **store** |

- With `OFF`, a store while knock retard is present makes that retard permanent at every start, until the
  recovery takes it out. Some tuners use this on purpose to start retarded [help: knock_control_settings].
- Knock trims are lost at power off if nobody stored them. They are not a history [help: knock_control_settings].
- With PCLink connected, changed cells turn blue: this shows where knock was detected
  [help: knock_control_settings].
- `Clear Now` sets all knock tables to 0; since G4X 6.19.37 [help: ecu_firmware_version_information].
- The trim belongs to a **cell**. When the engine leaves the cell the retard there stays until it returns and the
  recovery runs, so a pull can meet full timing in the next cell although the last one knocked
  [assumed from the cell-based tables].

## 13. Setup order

1. Sensor wiring and hardware version. `Freq Channel` from the bore and sensor type.
2. Allocation. Window start and length.
3. Regular modes: `Gain Channel` so that the loudest knock-free level stays well under full scale; then
   `Knock Level Gain X` for equal levels.
4. Log knock-free runs with safe timing over the whole map with `Ignition Retard Limit` = 0.
5. Fill the threshold table above the highest knock-free level of each cell. The help gives no margin.
6. Set limit, gain, delay and rate. Confirm with `Knock System Status` = `Active` in the area that matters.

## 14. Runtime values to log

| Help name | Name in [pclink: DefaultParameterConfig.rtcr] | Unit |
| --- | --- | --- |
| `Knock System Status` | `Knock System RTS` | state |
| `Knock Load Status` | `Knock load status` | state |
| `Knock Threshold` | `Knock Threshold` | as level |
| `Knock Level Global` | `Knock Level  Global` (two spaces) | 0 to 1000 |
| `Knock Level Normalised` | `Knock Level Normalised` | 1 = steady noise |
| `Knock Level Detected` | `Knock Level Detected` | difference |
| `Knock Count Global` | `Knock Count Global` | sum of all counters |
| `Knock Table X Level`, `Knock Table X Counter` | `Knk Level Cyl 1` to `Knk Level Cyl 12`, `Knk Counter Cyl 1` to `Knk Counter Cyl 12` | per allocation |
| `Knock I-Trim Cyl X` | `Knock I-Trim Cyl1` to `Cyl8`, `Knock Cyl9 Knk I-Trim` to `Knock Cyl12 Knk I-Trim` | deg |
| `Knock F-Trim Cyl X` | `Knock Cyl1 F-Trim` to `Knock Cyl12 F-Trim` | % |
| `Knock Engine Speed ROC`, `Knock TPS Delta`, `Knock MAP Delta` | `Knock RPM ROC Value`, `Knock TPS Delta Value`, `Knock MAP Delta Value` | rate |

In one public G4X CSV sample the fuel trims are called `Knock F-Trim Inj 1` and so on,
`Knock Level  Global` has two spaces, the other names are as in the help, and the delta units are
`RPM/sec`, `%/100ms` and `kPa/100ms` [web: sample-pc-log-csv].

Add `Engine Speed`, load, `Ignition Angle`, lambda and target, `IAT`, `ECT`, `TPS (Main)`, `Gear`.

## 15. Reading a knock log

1. `Knock System Status` first. Outside `Active` the absence of counts proves nothing.
2. Counter steps, not the counter value: `Knock Table X Counter` per allocation, then find the cell.
3. Level against threshold at that sample: a spike of one or two samples looks like knock; a slow rise in a
   normalised mode looks like the runaway of section 4.
4. Same rpm in every run and in all allocations, independent of timing: mechanical noise or a threshold too
   low. Moves or disappears with 2 deg less timing: knock.
5. Slow logging misses it: the level changes each ignition event. The counters keep the information, so
   log them at any rate [assumed].
6. Final timing per cylinder = `Ignition Angle` + `ITrim Cylinder` + `Knock I-Trim Cyl X` of the cylinder's
   allocation; knock retard is not in `Ignition Angle` [help: ignition_runtimes, knock_control_runtimes].

## 16. Flaws to look for

- `Ignition Retard Limit` or `Fuel Enrichment Limit` = 0 with knock control "on".
- `Gain Channel` = 0, or levels stuck at full scale.
- Threshold table still at its default or flat, or left from the other mode family.
- Threshold raised in one spot to hide counts that move with timing.
- `RPM High Lockout` below the rev limit; `TP Low Lockout` above the throttle opening where boost already builds.
- `TP Delta Lockout` so low that tip-in, the likeliest moment for knock, is always locked out.
- `Window Length` + `Ignition Retard Limit` at or above the shortest firing interval.
- `Clear Trim Tables` = `OFF` with non-zero trims stored by accident.
- Per-cylinder conclusions from counters that belong to a shared allocation.
- `Load Delta Threshold Gain` or `RPM Delta Threshold Gain` above 2 with low delta levels.
- Knock on a Monsoon V3 together with a VVT cam sensor on `DI4`.
- Recovery so fast (short delay, high rate) that the engine returns to the knock limit several times in a pull.

## 17. Not documented

- Axes and size limits of the knock trim tables, and whether they follow the threshold table axes.
- Which input (`Knock 1`, `Knock 2`) serves which cylinder.
- How long `Startup Lockout` lasts; what happens to applied trims during lockouts.
- Any fault code for a broken knock sensor: the fault code page has none [help: ecu_fault_codes]. A dead sensor
  shows as a level near zero that does not rise with rpm (regular modes) [assumed].
- Whether `Maximum Advance` or the knock retard is applied last.

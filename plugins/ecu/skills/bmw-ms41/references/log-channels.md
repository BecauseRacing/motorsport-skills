# BMW MS41: log channels

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- How to read this page
- Channels at the same address in all part numbers
- Channels that move with the part number
- 1429373 (ID59): corrected addresses
- Load and air mass
- Injection time and trims
- Ignition angle and knock
- Lambda sensor voltage
- VANOS angle
- Throttle, temperatures and voltages
- State bits
- Status block 0x0B 0x03
- Channels of patches and of MS41.3
- Contradictions
- Test a channel before you trust it
- Not in the log
- Flaws to look for

How the values get into a file, sample rates and file formats: [logging.md](logging.md).

## How to read this page

- Addresses are RAM addresses for the memory read. Words are little-endian there and big-endian in a telegram.
- "Published" means the BimmerStein logger definition. [ldef: *] e36cli has the same addresses from the same file, so agreement of the two proves nothing.
- [measured] means: recomputed for this skill from the raw bytes and CSV files of one car with a 1429373 DME. The car idled or ran in neutral, up to 4074 rpm. [log: *] "Ten reads" are ten memory reads at warm idle (687 to 713 rpm, about 90 deg C) within some minutes of one evening: nothing taken from them alone is proven for another load, speed or car. [repo: jjshoots/e36cli/car/research/data/1429373-ram-sweeps.json, jjshoots/e36cli/car/research/data/1429373-validate-rounds.json]
- For every other part number the addresses are published only. No capture confirms them.
- `x` is the raw value. The definitions of the calibration use 0.375, 1389/65535 and 349.52/65535 where the logger has 0.373, 0.021195 and 0.00534. The differences are below 1 %.

## Channels at the same address in all part numbers

Published for 1405854, 1406464, 1429373, 1429861, 1432401, 1437806, 1440176 and MS41.3 (`SHINDE1`). Throttle is published for 1406464, 1429861, 1437806 and MS41.3 only, but works on 1429373.

| Channel | Address | Type | Scaling | Checked on 1429373 |
| --- | --- | --- | --- | --- |
| Engine RPM | 0xDA2A | u16 | `x` rpm | yes |
| Mass Air Flow | 0xDA34 | u16 | `x*0.25` kg/h | yes, fits the meter voltage |
| Idle Valve Pos | 0xDA36 | s16 | `x*0.00153` % | value moves, meaning open |
| Intake Air Temp | 0xDA50 | u8 | `x*0.747-48` deg C | yes |
| EVAP Purge Duty | 0xDA56 | u8 | `x*100/255` % | 0 to 2 % seen, not proven |
| Coolant Temp | 0xDA5A | u8 | `x*0.747-48` deg C | yes |
| Vehicle Speed | 0xDA63 | u8 | `x` km/h | only 0 seen |
| Throttle Position | 0xE8D0 | u8 | `x*100/255` % | yes, 0 closed |
| Ignition Advance | 0xE989 | u8 | `0.373*x-23.6` deg | WRONG, see "Ignition angle and knock" |
| Knock Retard | 0xE98D | u8 | `(x-128)*0.375` deg | this is the ignition angle |
| Knock Retard (Global) | 0xE9D9 | u8 | `(x-128)*0.375` deg | offset wrong or other meaning |
| VANOS Measured Angle | 0xE9E6 | u8 | `x*0.3745` deg | doubtful |
| Front O2 B1 Voltage | 0xFA9A | u16 | `(x & 1023)*5/1023` V | yes |
| Front O2 B2 Voltage | 0xFA98 | u16 | the same | yes |
| MAF Sensor Voltage | 0xFA9E | u16 | the same | yes |

[ldef: Engine RPM, Mass Air Flow, Idle Valve Pos, Intake Air Temp, EVAP Purge Duty, Coolant Temp, Vehicle Speed, Throttle Position, Ignition Advance, Knock Retard, Knock Retard (Global), VANOS Measured Angle, Front O2 B1 Voltage, Front O2 B2 Voltage, MAF Sensor Voltage] [log: car-coldstart.csv, car-revtest.csv, car-b1fixed.csv]

Three more inputs in the same form: throttle voltage at 0xE8DA, rear lambda sensor bank 1 at 0xFA96 and bank 2 at 0xFA94. [repo: jjshoots/e36cli/data/profiles/ms41.0.toml]

## Channels that move with the part number

Published addresses. For 1429373 use the next section, not the first column.

| Channel | 1429861 (ID41) | 1437806 (ID60) | 1406464 (ID12), MS41.3 | Type, scaling |
| --- | --- | --- | --- | --- |
| Injector PW | 0xECBC | 0xEF96 | 0xEF7E | u16, `x*0.00534` ms |
| Fuel Trim ST | 0xED5C | 0xF036 | 0xF01E | u16, `(x-32768)*100/65535` % |
| Fuel Trim ST B2 | 0xED96 | 0xF0F2 | 0xF0CA | the same |
| Fuel Trim LT | 0xED6E | 0xF048 | 0xF030 | the same |
| Fuel Trim LT B2 | 0xEDA8 | 0xF104 | 0xF0DC | the same |
| Fuel Trim Additive | 0xED66 | 0xF040 | 0xF028 | u16, `(x-32768)*0.00534` ms |
| Fuel Trim Additive B2 | 0xEDA0 | 0xF0FC | 0xF0D4 | the same |
| Lambda Regulation B1 | 0xED58 | 0xF032 | 0xF01A | u8, bit 3 |
| Lambda Regulation B2 | 0xED92 | 0xF0EE | 0xF0C6 | u8, bit 3 |
| Engine Load | 0xFAFC | 0xFC52 | 0xFC52, unsettled | u16, `x*0.021195` mg/stroke |
| Battery Voltage | 0xFB47 | 0xFC9D | 0xFC9D | u8, `x*0.10196` V |
| O2 Heater Front B1 | 0xEDE3 | 0xF1AF | 0xF189 | u8, `x*100/255` % |
| O2 Heater Front B2 | 0xEDEB | 0xF1B7 | 0xF191 | the same |
| O2 Heater Rear B1 | - | 0xF07C | 0xF064 | the same |
| O2 Heater Rear B2 | - | 0xF138 | 0xF110 | the same |
| Effective Fuel Limiter RPM | 0xED52 | 0xF02C | 0xF014 | u8, `x*32` rpm |

[ldef: Injector PW, Fuel Trim*, Lambda Regulation*, Engine Load, Battery Voltage, O2 Heater*, Effective Fuel Limiter RPM]

Load of 1406464: the logger definition has 0xFC52, the wiki's Logger.S example 0xE8E4. [ldef: Engine Load] [wiki: Logger.S] Unsettled: read both and test them with the load formula.

Which column for other part numbers:

- 1432401 is an earlier index of the ID41 program, 1440176 the European index of ID60, 1405854 the earlier index of ID12. [repo: Diolum/Siemens-MS41-definitive-definitions/README.md] The logger definition gives them the shared channels only. [ldef: Engine Load] The tool's telegram list uses the 1429861 column for 1432401. [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py] For the other two try the column of the same ID [assumed: an index can move RAM / the tests at the end of this page].
- 1438137: the tool uses the 1429861 column (MS41.0). Diolum describes the number as a calibration that opens with the partial definition of ID85, an MS41.1 family. [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py] [repo: Diolum/Siemens-MS41-definitive-definitions/README.md] The column is doubtful: test it first. The file itself: [software.md](software.md).
- 1438068: the tool uses the 1437806 column. [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py]
- For a part number it does not know the tool also falls back to the 1437806 column. [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py] Load, trims and injection time are then wrong on an MS41.0.
- 1430144 (ID42), 7505858 (ID43) and 1437804 (ID85): nothing published. Use the shared channels and the status block.

## 1429373 (ID59): corrected addresses

Load, battery voltage and the fuel trims lie 2 bytes below the 1429861 column on this program. The injection time and the analog inputs do not move. [measured] The addresses were read on two evenings: with the ignition on (trims, battery) and at warm idle (all).

| Channel | 1429861 column | Right on 1429373 | Scaling | Proof |
| --- | --- | --- | --- | --- |
| Engine load | 0xFAFC | 0xFAFA | `x*1389/65535` mg/stroke | 101 to 109 at warm idle; air mass and speed give 103 to 109. 0 with the engine off |
| Battery voltage | 0xFB47 | 0xFB45 | `x*0.10196` V | 11.6 V engine off, 13.1 to 14.4 V running; 0xFB47 reads 0 to 5 |
| Lambda controller B1, B2 | 0xED5C, 0xED96 | 0xED5A, 0xED94 | `(x-32768)*100/65536` % | 1 + adaptation + controller = total factor in every read |
| Adaptation, multiplicative B1, B2 | 0xED6E, 0xEDA8 | 0xED6C, 0xEDA6 | the same | bank 2 holds raw 40632, exactly the limit `c_ti_ad_fac_max` ("Adaptation Multiplicative - Maximum Limit") of +12 % |
| Adaptation, additive B1, B2 | 0xED66, 0xEDA0 | 0xED64, 0xED9E | `(x-32768)*0.00533` ms | bank 2 +0.31 and +0.34 ms, inside the limit of 0.50 ms |
| Limiter speed in force | 0xED52 | 0xED50 | `x*32` rpm | raw 203 = 6496 rpm = `c_n_max` ("Engine Speed Limiter (Hard Limiter)"), in three reads; 0xED52 has 13 |

[repo: jjshoots/e36cli/car/research/data/1429373-ram-sweeps.json, jjshoots/e36cli/car/research/data/1429373-validate-rounds.json] [log: car-koeo-live-all.jsonl, car-coldstart.csv] [bin: ID59] [dio: ID59/Adaptation Multiplicative - Maximum Limit, ID59/Adaptation Additive - Maximum Limit, ID59/Engine Speed Limiter (Hard Limiter)]

What the 1429861 addresses hold on this program:

| Address | Holds | Scaling |
| --- | --- | --- |
| 0xED6E, 0xEDA8 | the total fuel factor of the bank | `x*100/4096-100` % |
| 0xED5C, 0xED96 | a slow companion of the controller, changes about once per sensor switch and holds its value in the overrun fuel cut | `(x-32768)*100/65536` % |
| 0xED66, 0xEDA0 | the additive term in use, 0 before the start | `x*0.00533` ms, no offset |
| 0xFAFC | the air mass flow once more, a little smoothed or later | `x*0.25` kg/h |

[measured] So on this program:

`total factor = 1 + adaptation + controller`

- Ten reads at idle fit to 0.04 percentage points, always 0.5 to 1.5 counts of 1/4096 below the sum. A straight line through total against controller has the slope 0.0623; 4096/65536 is 0.0625.
- With the controller at 0 the total is the adaptation alone: 4587 raw for the +12.0 % of bank 2 after the engine was switched off, and +11.99 % in the overrun fuel cut four days later. [log: car-revtest.csv] Bank 1 with its dead sensor: 36369 gives 4321, and 4321 is there.
- With the engine cold the adaptation enters reduced: +12.0 % counts as +10.9 % at 30 deg C, +5.5 % as +5.4 %. `ip_ti_ad_fac__tco__ti_ad_fac` ("Adaptation Multiplicative - Warm-up Compensation") gives 10.9 and 5.4 there. [log: car-coldstart.csv, car-koeo-live-all.jsonl] [bin: ID59]
- The additive term in use falls with engine speed: term x speed is 798 to 836 rpm x adaptation in the ten reads, and within 3 % of its median in 39 of 45 idle rows at 63 to 66 deg C. [log: car-b1fixed.csv] So at 700 rpm an adaptation of 0.31 ms acts as 0.36 ms, and at 2000 rpm it should be about 0.12 ms [assumed: extrapolated / additive channel over speed].
- After the engine was switched off the additive word stood at 94 raw, its upper limit. That is no trim.

The e36cli project explains the odd "long trim" by another scaling and names the word a lambda integrator. [repo: jjshoots/e36cli/car/research/session3-coldstart.md] The scaling is right. The name is not: the adaptation is part of the word.

On 1429861 the published trims have the scaling with the offset 32768, which fits the adaptation itself. The total factor should then follow 2 bytes behind: 0xED70 and 0xEDAA [assumed: same block, moved by 2 bytes / one read at warm idle].

## Load and air mass

| Channel | Meaning |
| --- | --- |
| Mass Air Flow | kg/h, the input side |
| Engine load | mg of air per stroke of one cylinder, the axis of the fuel and ignition maps. [dio: ID59/Fuel Injection - Base, ID59/Ignition Timing - Base] Full scale 1389 |

Check them against each other at steady speed (six cylinders, three strokes per turn):

`load [mg/stroke] = air mass [kg/h] x 5556 / speed [rpm]`

13 kg/h at 700 rpm give 103 mg/stroke. A load channel near 1 at idle is the wrong address: 0xFAFC on 1429373 shows 1.1 to 1.8. The scaling of 1.75 mg/stroke per count that e36cli gives this word was fitted to the idle rows of one cold start. [repo: jjshoots/e36cli/data/profiles/ms41.0-1429373.toml] It holds only near that speed: the word follows the air mass, 1.0 count per 0.25 kg/h (median) in both idle logs. In the cold start its correlation is 0.97 with the air mass and 0.54 with the air per stroke. [measured] [log: car-coldstart.csv, car-b1fixed.csv]

Meter voltage and air mass fit the curve `id_maf_tab__v_maf_1__v_maf_2` ("MAF") of the ID59 image: index = the 10-bit count / 4, median deviation 1 to 2 % at idle, single rows up to 20 %. [log: car-coldstart.csv, car-b1fixed.csv] [bin: ID59] So a log with both channels shows which curve is in the DME, without a bin.

The word for the air mass can hold up to 16383 kg/h, a cell of the curve in the calibration 1024. The curve of the ID59 image ends at 725. [bin: ID59] More on both limits: [load.md](load.md).

## Injection time and trims

- 0xECBC on 1429373 is bank 1, the word behind it (0xECBE) bank 2, the third word (0xECC0) about the mean of both. [measured] For the other part numbers the second bank is probably also 2 bytes behind the first [assumed: same block / a log with different trims per bank].
- The value is the base map times the total factor plus the additive term, without the dead time of the injector. At warm idle `ip_tib__n__maf` ("Fuel Injection - Base") of the ID59 image, times the logged factor, plus the logged additive term, gives 2.72 ms for bank 1 and 3.16 ms for bank 2; the DME shows 2.72 and 3.16 (mean of ten reads, single reads within 0.17 ms because load and injection time are not from the same moment). [measured] The dead time of 0.55 ms at 14 V is not in it. [bin: ID59] A second recording agrees: 45 rows at 63 to 66 deg C, with the load taken from air mass and speed, lie 0.06 ms above the same sum on average, where some warm-up enrichment is still possible. [log: car-b1fixed.csv] Both are idle, 94 to 153 mg/stroke at 13 to 14.4 V; no log tests it at load or at another voltage. For the injector duty cycle add the dead time: see [injectors.md](injectors.md).
- Sign: a positive trim adds fuel.
- The controller works against the sensor: total factor falling in 36 of 38 steps while the voltage stays below 1 V (rich), rising in 30 of 33 while it stays above 4.2 V (lean). [measured] [log: car-revtest.csv, car-b1fixed.csv]
- To correct the base map or the meter curve use the total: adaptation + controller, averaged over many switches. On a 1429373 log of e36cli that is the column `ltft_b1`, `ltft_b2` in old files and `lambda_integrator_b1`, `lambda_integrator_b2` in newer ones, as it stands, plus the additive term. Do not add `stft_b1` to it: the controller is already inside.
- On the part numbers with the published addresses the long trim is the adaptation alone [assumed: from the 1429373 result], so there add short and long trim.
- Limits: the adaptation stops at `c_ti_ad_fac_max` and `c_ti_ad_fac_min`, the controller at `c_lam_max` and `c_lam_min`. The ID59 image has +12 / -8 % and +28 / -28 %. [bin: ID59] A trim that stands still at its limit is no measurement of the error, only its lower bound. Bank 2 of the logged car stood at +12.0 %. [log: car-koeo-live-all.jsonl]
- Controller or short trim exactly 0 % (raw 32768) with a warm engine: open loop or fuel cut, not a perfect map.
- Lambda Regulation, bit 3: does not work on 1429373. There the byte is 0 before the bank regulates, 1 in closed loop and 2 on the bank with the dead sensor; 1 stays through the overrun fuel cut. [log: car-coldstart.csv, car-revtest.csv, car-b1fixed.csv] The author also saw 9 (bit 3 set) during long rich idle. [repo: jjshoots/e36cli/data/profiles/ms41.0-1429373.toml] Use the trim word and the sensor voltage instead.

## Ignition angle and knock

On the logged car the two published channels look exchanged. The values are [measured], the names in the last column are [assumed: from size and course of the values / a timing light]:

| Address | Published as | What it did | Read it as |
| --- | --- | --- | --- |
| 0xE98D | Knock Retard, `(x-128)*0.375` | 0 raw with the engine off; -10.5 deg at the first row after the start, within 4 rows up to -3 to +0.8 deg at cold idle; 17.25 deg at warm idle, in 43 of 45 rows of one log and in all four memory reads of another day | ignition angle before TDC, probably with this scaling |
| 0xE989 | Ignition Advance, `0.373*x-23.6` | raw 128 in every row of the captures, engine off included | a correction that is 0 at raw 128: `(x-128)*0.375` |

[ldef: Knock Retard, Ignition Advance] [log: car-koeo-live-all.jsonl, car-coldstart.csv, car-b1fixed.csv]

- The scaling of 0xE98D is [assumed: it gives believable angles / a timing light at two speeds]. `ip_igab_is__n__maf` ("Ignition Timing - Idle - Base") of the ID59 image has 15 deg at warm idle, the logged value is 17.25. [bin: ID59] [log: car-b1fixed.csv] With `0.373*x-23.6` the same raw value would be 41 deg.
- The difference of 2.25 deg is no proof of the scaling, its origin is open. `ip_iga_ivvt__n__maf` ("Ignition Timing - Base - VANOS Correction") has exactly 2.25 at this point, but `ip_iga_tco_is__tco` ("Ignition Timing - Idle - ECT Compensation") should add 0.7 more at 63 deg C and does not show, and the injection time fits better without the VANOS correction of the fuel map (0.06 to 0.09 ms). [bin: ID59] Do not use the sum as an exact check. No timing light reading exists.
- Raw 0 at 0xE98D with the engine off is shown as -48 deg. It means "no value".
- 0xE989 differed from 128 once in 731 rows of the full session: 114 during a throttle blip. [repo: jjshoots/e36cli/car/research/session3-coldstart.md] With the offset 128 that is a retard of 5.25 deg. It fits a knock or load change correction [assumed: a log with knock].
- So a log of a 1429373 holds no known channel for knock retard. 17 deg of "Knock Retard" at idle is the spark angle, not knock, and a log without retard is no proof of an engine without knock.
- For other part numbers the names are published the same way and not checked. Before you use either, look at warm idle: the channel near the idle map is the angle, the one at 128 raw is the correction.
- The status block has an ignition angle of its own with the scaling `0.373*x-23.6`, see below.
- 0xE9D9, "Knock Retard (Global)": 0 raw with the engine off and in all CSV rows, 12 raw in the four memory reads at 90 deg C. [log: car-coldstart.csv, car-b1fixed.csv, car-ram-dump.jsonl] The published offset turns this into -48 and -43.5 deg, which cannot be. e36cli reads it as `x*0.375`, so 0 and 4.5 deg. [repo: jjshoots/e36cli/data/profiles/ms41.0-1429373.toml] Meaning and sign are open. Log it raw.
- Stored knock corrections per cylinder: six tables of 64 bytes from 0xD840, 16 speeds x 4 loads, `(x-128)*0.375` deg. [repo: jjshoots/e36cli/research/ms41-data.md] Not checked on the car. See [knock.md](knock.md).

## Lambda sensor voltage

The front sensors are titanium dioxide resistors on a 5 V supply, not the 0 to 1 V type. [train: 69] The document covers MS41.1 and MS41.2; the log shows the same range on the MS41.0 car.

| Voltage | Mixture |
| --- | --- |
| about 4.6 V in the training document, 4.8 V in the log | lean |
| about 0.1 V in the training document, 0.45 to 0.75 V in the log | rich |
| 4.87 to 4.90 V, constant | open circuit or dead sensor |

[train: 69] [log: car-revtest.csv, car-b1fixed.csv]

- Proof in the log: in the overrun fuel cut the voltage of bank 2 stays at 4.80 to 4.82 V. [log: car-revtest.csv] After a lift from about 2300 rpm there is no cut, and it stays near 0.5 V.
- A dead sensor looks lean. The difference: it does not move, and it is a little higher.
- The voltage shows only which side of lambda 1 the engine is on. No air-fuel ratio can be read from it.
- Mask the word with 1023. The top 4 bits are the number of the analog channel: 6 at 0xFA9A, 7 at 0xFA98, 4 at 0xFA9E. [log: car-koeo-live-all.jsonl] Without the mask 4.88 V becomes 125 V.
- e36cli after its correction shows the two channels as "rich up" in percent, 100 % = 0 V. [repo: jjshoots/e36cli/data/profiles/ms41.0-1429373.toml]
- Rear sensors: the logged car has none, the inputs then read 1.6 to 1.8 V. [log: car-coldstart.csv]

## VANOS angle

0xE9E6 is published as measured angle. On the logged car it read raw 50 (18.7 deg) with the engine off, at the start and at idle, and raw 0 in the memory reads at 90 deg C coolant on the first day. [log: car-koeo-live-all.jsonl, car-coldstart.csv, car-ram-dump.jsonl] On throttle blips in neutral the session note gives 16.1 to 17.6 deg. [repo: jjshoots/e36cli/car/research/session3-coldstart.md] The profile file rounds that to 16 to 19. [repo: jjshoots/e36cli/data/profiles/ms41.0-1429373.toml] A value with the engine off cannot be measured at that moment, so it is a held value or not the position. The zero and the direction are open. Use the channel to see that something changes, not as an angle. How the camshaft is switched: [vanos.md](vanos.md).

## Throttle, temperatures and voltages

- Throttle Position: `x*100/255` is percent of the byte. The calibration scales the same kind of byte with `x*119.5/255` degrees. [dio: ID59/TPS Auto-Zero - Default Value (new)] So 100 % would be 119.5 deg, and a fully open throttle stays far below 100 %: expect a plateau near 67 to 75 % [assumed: a plate opens about 80 to 90 deg / pedal down with the engine off, look at the plate]. A pull that stands on that plateau is a full load log, not a cable that is too long. Highest logged value: 29 %. [log: car-revtest.csv] To compare a log with a throttle threshold of the calibration multiply percent by 1.195.
- Throttle voltage closed: 0.63 to 0.64 V. [log: car-coldstart.csv]
- Temperatures: the calibration uses `x*0.75-48`. [dio: ID59/Adaptive Fuel Learning - Minimum ECT] The logger's 0.747 reads 0.55 deg C lower at 90 deg C. After a night both temperatures read 29.7 to 30.4 deg C. [log: car-coldstart.csv]
- Battery voltage is a u8 with a step of 0.10 V. The low end is not confirmed: the logged 11.62 V with the engine off was not compared with a meter.
- Idle Valve Pos on the logged car: 12.4 % with the engine off, falling through 0 to small negative values at warm idle. [log: car-coldstart.csv, car-b1fixed.csv] A valve opening cannot be negative, so it is a controller part [assumed: compare with the valve current or the duty cycle in the status block].

## State bits

| Channel | Address | Published bit |
| --- | --- | --- |
| Closed Throttle | 0xFD24 | bit 0 = 0 |
| Full Load | 0xFD24 | bit 1 = 1 |
| Engine Start | 0xFD14 | bit 1 = 1 |
| Part Load | 0xFD14 | bit 3 = 1 |
| Decel Fuel Cut | 0xFD14 | bit 5 = 1 |

[ldef: Closed Throttle, Full Load, Engine Start, Part Load, Decel Fuel Cut] Published for all part numbers.

On 1429373 they do not work: 0xFD14 is 0 in every row, cranking included, and 0xFD24 is 26, in some cold rows 30, with the engine running, which has bit 1 set and would mean full load at idle. [log: car-coldstart.csv, car-b1fixed.csv] The right addresses are not known. Tell the state from throttle, speed, injection time and lambda voltage.

## Status block 0x0B 0x03

25 data bytes behind `12 1D A0`, words big-endian. Reported layout, from forum posts and code of other tools, never read on the logged car. [repo: jjshoots/e36cli/research/ds2-protocol.md]

| Byte | Value | Scaling |
| --- | --- | --- |
| 0-1 | engine speed | `x` rpm |
| 2 | road speed | `x` km/h |
| 3 | throttle | `x*100/255` % |
| 4-5 | load | `x*1389/65535` mg/stroke |
| 6 | intake air sensor, raw | about `103 to 108 - 0.458*x` deg C |
| 7 | coolant sensor, raw | `108 - 0.45*x` deg C |
| 8 | ignition angle | `0.373*x-23.6` deg |
| 9-10 | injection time | `x*0.00534` ms |
| 11-12 | idle valve | `x*0.00153` % |
| 13-14 | unknown | |
| 15 | VANOS angle | `x*0.3745` deg |
| 16 | battery voltage | `x*0.10196` V |
| 17-18, 19-20 | lambda controller bank 1, bank 2 | `(x-32768)*100/65536` % |
| 21-24 | heaters front 1, front 2, rear 1, rear 2 | `x*100/256` % |

Two of the published frames decode to believable values with it: 703 rpm, 128 mg/stroke, 78.8 deg C, 9.6 deg ignition, 3.1 ms, 13.0 V, controller 0; and 1987 rpm, 106 mg/stroke, 83.7 deg C, 21.2 deg, 2.7 ms, 13.1 V. [repo: jjshoots/e36cli/research/ms41-data.md] The scaling of the controller words is ours, by analogy with the memory words. The throttle byte does not go to 0 when closed: it reads 38 at idle and with the engine off. The frames are from MS41.1.

The block also exists as three bytes of switch states (0x0B 0x04). The only bit tables come from a vendor diagnostic file and a disassembly, so they are not given here.

## Channels of patches and of MS41.3

The logger definition also has channels for the ignition cut and launch control patches of the BimmerStein tool, for a wideband input (published for 1406464 and MS41.3) and speed density (MS41.3), and a combustion roughness value per cylinder. [ldef: Ignition Cut*, Launch*, Wideband*, Speed Density Mode, Cylinder * Roughness] They have a meaning only with that patch or firmware in the DME. The roughness words need no patch and are published for 1406464, 1429861, 1437806 and MS41.3 at 0xE854 to 0xE85E, signed, without unit. [ldef: Cylinder * Roughness] The tool blanks them when the program marks them as not valid. [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md]

## Contradictions

| Point | Sources | Settled |
| --- | --- | --- |
| Ignition angle at 0xE989 or 0xE98D | logger definition against the car | 0xE98D on 1429373, from the values; open for the others |
| Load of 1429373 at 0xFAFC | BimmerStein tool and e36cli against the raw reads | 0xFAFA [measured] |
| Load of 1406464 | the logger definition 0xFC52, the wiki's Logger.S example 0xE8E4 [ldef: Engine Load] [wiki: Logger.S] | unsettled: read both and test them with the load formula |
| Long trim scaling | logger definition offset 32768, e36cli 1/4096 | both right, for two different words [measured] |
| Additive trim | logger definition offset 32768, e36cli no offset | the same: adaptation and term in use are two words [measured] |
| Short trim step | e36cli leaves 100/65535 against 100/32768 open | 100/65536, from the sum with the adaptation [measured] |
| Short trim, one byte or two | the tool's telegram asks for the high byte only (published address + 1) as `(x-128)*100/256` %, the logger definition for the word [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py] [ldef: Fuel Trim ST] | same value; the byte has steps of 0.39 % and always rounds down |
| "Long trim" is additive | comment in the tool's code against the logger definition [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py] [ldef: Fuel Trim LT] | multiplicative; the additive part has its own channel [measured on 1429373] |
| Closed loop bit | logger definition bit 3, e36cli bit 0 | bit 3 wrong on 1429373; bit 0 means "has regulated since the start" |
| Lambda voltage | e36cli first doubted the volt scaling because it exceeds 1 V | volts are right, the sensor is of the 5 V type [train: 69] |

## Test a channel before you trust it

One minute with a warm engine at idle, one blip and one switch-off settle most doubts for a new part number:

1. Load: compare with `air mass x 5556 / speed`, within 10 %. If not, read the words 2 and 4 bytes above and below.
2. Battery voltage: 13 to 14.5 V running, 1 to 2 V less with the engine off.
3. Adaptation: constant over the minute, inside the limits of the calibration, unchanged with the engine off.
4. Controller: moves with the lambda voltage, 32768 raw with the engine off.
5. Total factor: near 4096 raw. Must equal 1 + adaptation + controller.
6. Injection time: base map at this speed and load, times the total factor, plus the additive term.
7. Ignition angle: within a few degrees of the idle map at warm idle. The logged car had 2.25 deg more.
8. Limiter speed in force: raw x 32 is the limiter of the calibration.

A memory read of 0x80 bytes around the published address gives all candidates at once.

## Not in the log

- Target idle speed, oil temperature and target lambda: no address is published for the stock program.
- Knock sensor voltage or a count of knock events.
- The map or state the ignition angle came from.
- Air-fuel ratio: needs an external wideband, except with MS41.3.

## Flaws to look for

- A 1429373 car logged with the 1429861 column: load 1 to 2 at idle, battery voltage 0 to 5 V, long trim near -43 %, or additive trim near -175 ms.
- "Ignition advance" constant at 24.1 deg: that is raw 128, not an angle.
- Short and long trim added on a log whose long trim already is the total factor.
- Lambda voltage read as a 0 to 1 V sensor: rich and lean exchanged.
- Trim of one bank at a limit, of the other in the middle: a fault on one bank (air leak, sensor, injector), not a wrong map.
- Trims of a row with closed throttle in overrun used for the map: in the fuel cut the controller is at 0 and the short trim word is old.

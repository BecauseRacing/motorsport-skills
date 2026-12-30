# Link G4X and G5: gearbox modes, Toyota and GM

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Toyota A340E mode: solenoid logic
- 2. Toyota: settings common to all pages
- 3. Toyota with 80 pin ECU plugs (A and B connector)
- 4. Toyota JZX90, JZX100 and JZZ30 (100 pin numbering)
- 5. Toyota KZN130 A340F
- 6. Toyota A241E (MR2, Celica)
- 7. Toyota: ratios and shifter lists
- 8. GM 4L60E family
- 9. Holden Commodore VS V6
- 10. GM 4L80E family
- 11. GM line pressure: duty and current
- 12. Flaws to look for
- 13. Contradictions in the help
- 14. Not documented

Nissan, Subaru, CAN gearboxes, the mode overview and the table of high side outputs:
[transmission-modes.md](transmission-modes.md). Strategy: [transmission.md](transmission.md),
[transmission-2.md](transmission-2.md).

Pin lists hold only what the gearbox needs; they are pins of the **factory** engine ECU, not of a Link plug-in. HS =
high side drive, LS = low side drive, OSS = output shaft speed, PU = pull-up of the input.

## 1. Toyota A340E mode: solenoid logic

| Gear | S1 (`Solenoid 1`) | S2 (`Solenoid 2`) |
| --- | --- | --- |
| P/R/N, 1 | Active | Inactive |
| 2 | Active | Active |
| 3 | Inactive | Active |
| 4 | Inactive | Inactive |

[help: automode_toyotaa340]. Both HS switched. With no power on both solenoids the box is in 4th in D
[assumed: from the table].

`Overrun Clutch` output [help: automode_toyotaa340, autocontrol_overrunclutch].

| Gear | Shifter 1 or L | 2 | 3, O/D Off, 4, D | M, M-, M+ |
| --- | --- | --- | --- | --- |
| 1 | Active | blank in the help | Active if pedal at or below `Max APS/TPS` and not shifting | Active |
| 2 | Active | Active | same condition | Active |
| 3, 4 | Inactive | Inactive | Inactive | Inactive |

In P, R, N always Inactive. Unlike the Jatco mode, `Active` follows closed throttle here, so it means engine braking
on [assumed: from the condition]. On the JZS161 Aristo connect this output to the `SD` solenoid
[help: automode_toyotaa340].

`Solenoid S4` (JZS161 and similar only), HS: with the shifter in P, R or N it is Active in every gear; in the
other shifter positions it is Active in P/R/N and 1st and Inactive in 2nd, 3rd and 4th
[help: automode_toyotaa340]. All cars in sections 3 to 6 have no S4: leave the setting at
`None` [help: autotrans_jzz30_1jz, autotrans_kzn130, autotrans_sw20]. The help has **no gearbox pin page for
the JZS161**, although the automatic control pages name the car.

## 2. Toyota: settings common to all pages

- S1 and S2 are grounded in the gearbox: HS switched drive, H-bridge pins or external FET, relay or PDM; Aux 5-8 HS
  are most likely too weak [help: autotrans_jzz30_1jz].
- `SP2` is the OSS, a reluctor with both wires at the ECU. It may drop out at low speed. The cluster speed is a Hall
  signal, works at any speed, and is lost with the factory cluster [help: autotrans_jzz30_1jz].
- OSS teeth: **4 per revolution** on the JZZ30/JZX90 page, GP RPM calibration 4 [help: autotrans_jzz30_1jz]. The
  other pages give no number; count or compare with engine speed in 3rd, converter locked (ratio 1.000).
- `NCO` is the overdrive direct clutch speed, a second gearbox speed signal [help: autotrans_jzz30_1jz]. The Link
  function does not use it; it can be logged as a GP RPM.
- No accumulator, line pressure or overrun control unless the pin table lists the solenoid
  [help: autotrans_jzz31_2jz].
- Factory lockup signal: Link has not scoped it on the JZ, KZN130 and A241E pages, so there are no duty values
  [help: autotrans_jzs14x_2jzge, autotrans_kzn130, autotrans_sw20]. S3 and SL solenoids need HS drive. SLU solenoids
  are driven LS or have both ends at the ECU, and need a PWM output.
- `NSW` (Neutral start switch) belongs on the Neutral/Park input: the shifter list does not contain P and N on most
  cars.

## 3. Toyota with 80 pin ECU plugs (A and B connector)

Common to all seven: S1 = B10, S2 = B9, OSS = B23 (SP2+) and B3 (SP2-), cluster speed = A2, shifter `2` = A9,
shifter `L` = A10 (both active high, PU off), O/D Off switch OD2 = A28 (active low), O/D Off from cruise OD1 = A12,
kickdown switch = A3 (active low, PU on), brake switch = A4, NSW = B76 [help: autotrans_jzz31_2jz,
autotrans_jza80_2jzge, autotrans_jzs14x_2jzge, autotrans_jza80_2jzgte, autotrans_jzs14x_2jzgte,
autotrans_1uzfe_nonvvt_uzz30, autotrans_1uzfe_nonvvt_uzs143].

| Car | Lockup | Line pressure | Accumulator | Shifter R | Oil temperature | Mode switch A18 |
| --- | --- | --- | --- | --- | --- | --- |
| JZZ31 Soarer 2JZ-GE A340E | B8 (S3), HS | none | none | not wired | not wired | Manual, active low |
| JZA80 Supra 2JZ-GE A340E | B8 (S3), HS | none | none | not wired | B24 | Manual, active low |
| JZS14x 2JZ-GE A340E | B8 (SLU-), LS PWM | 2WD only: B12 (SLT-), B31 (SLT+) | B13 (SLN-), LS PWM | A7 | B24 | Power, active high |
| JZA80 Supra 2JZ-GTE A343E | B14 (SLU-), LS PWM | B12 (SLT-), B31 (SLT+) | B13 (SLN-), LS PWM | A7 | B24 | Power, active low |
| JZS14x 2JZ-GTE A340E | B14 (SLU-), LS PWM | 2WD only: B12 (SLT-), B31 (SLT+) | B13 (SLN-), LS PWM | A7 | B24 | Power, active high |
| UZZ30 Soarer 1UZ-FE A341E | B14 (SLU-), LS PWM | B13 (SLN-), ground side only | none | A7 | not wired | Power, active high |
| UZS143 Aristo 1UZ-FE A341E | B14 (SLU-), LS PWM | B13 (SLN-), ground side only | none | A7 | B24 | Power, active high |

[help: autotrans_jzz31_2jz, autotrans_jza80_2jzge, autotrans_jzs14x_2jzge, autotrans_jza80_2jzgte,
autotrans_jzs14x_2jzgte, autotrans_1uzfe_nonvvt_uzz30, autotrans_1uzfe_nonvvt_uzs143].

- **B13 changes meaning:** `SLN-` is the accumulator on the JZ cars and the line pressure on the 1UZ cars.
- Line pressure with both ends at the ECU: one end to switched +12 V, the other to an LS PWM output
  [help: autotrans_jza80_2jzgte]. With the ground side only (1UZ) the solenoid already has its supply, so the LS PWM
  output goes to B13 [assumed].
- Clutch speed `NCO` = B21 (+) and B1 (-) on JZS14x, JZA80 GTE, UZZ30, UZS143; not connected on JZZ31 and JZA80
  2JZ-GE [help: autotrans_jzs14x_2jzge, autotrans_jzz31_2jz].
- 4WD JZS14x: `D` = A38, `N` = A39, `P` = A40, active high. On 2WD cars the same pins are engine speed out (NEO),
  VTO2 and VTO1 to the traction ECU [help: autotrans_jzs14x_2jzgte]. Know the drive type before you wire them as
  inputs.
- UZS143: `D` = A38, `N` = A39, `P` = A40, active high. Factory manual mode: A14 mode, A15 minus, A16 plus; a second
  set A25, A26, A27 marked ABS/4wd [help: autotrans_1uzfe_nonvvt_uzs143]. No polarity given.
- Manual lamp A25 (active low) on JZA80 and JZS14x [help: autotrans_jza80_2jzgte, autotrans_jzs14x_2jzge].

## 4. Toyota JZX90, JZX100 and JZZ30 (100 pin numbering)

| Function | JZZ30, JZX90 1JZ-GTE non VVT A340E | JZX100 1JZ-GE VVTi A340E | JZX100 1JZ-GTE VVTi A341E | JZX100 2JZ-GE VVTi |
| --- | --- | --- | --- | --- |
| S1 / S2 | 16 / 26 | 16 / 26 | 16 / 26 | 16 / 26 |
| Lockup | 34 (S3), HS | 7 (-), 33 (+), PWM | 7 (-), 33 (+), PWM | 7 (-), 33 (+), PWM |
| Line pressure | none | 34 (SL), HS PWM | 9 (SLT-), 10 (SLT+) | 8 (SLN-), 25 (SLN+) |
| OSS + / - | 43 / 37 | 43 / 37 | 43 / 37 | 43 / 37 |
| Clutch speed NCO + / - | 48 / 38 | 48 / 38 | 48 / 38 | 48 / 38 |
| Cluster speed | 82 | 82 | 82 | 82 |
| Oil temperature | not listed | 56 | 56 | 56 |
| Shifter L / 2 | 79 / 84 | 79 / 84 | 79 / 84 | 79 / 84 |
| Shifter R | not wired | 90 | 98 | 98 |
| Shifter manual position | not listed | 89 | 92 | not listed |
| O/D Off switch | 75, active low | 75, active low, PU off | not listed | 75, active low, PU on |
| O/D Off from cruise | 74 | 74 | nc | 74 |
| Neutral start switch | 13 | 13 | 13 | 13 |
| Power switch, active high | 78 | 78 | 78 | 78 |
| Power lamp, active low | not listed | 75 | 75 | not listed |
| Snow switch / lamp | not listed | 70 active high / 71 | not listed | 68 active low, PU on / 72 |
| Shift lock relay, LS | not listed | 80 | 91 | not listed |
| Brake switch | 97 | 97 | 97 | 97 |

[help: autotrans_jzz30_1jz, autotrans_1jzge_vvti, autotrans_1jzgte_vvti, autotrans_2jzge_vvti]. L, 2, R and manual
are active high, PU off.

- Pin 34 is the lockup on the JZZ30 and the line pressure on the 1JZ-GE VVTi; the plug is the same type.
- VVTi lockup and line pressure with both ends at the ECU: one end to switched +12 V, the other to an LS PWM output
  [help: autotrans_1jzgte_vvti]. The 1JZ-GE line pressure (SL) is grounded inside and needs a HS PWM stage
  [help: autotrans_1jzge_vvti].
- Pin 75 on the 1JZ-GE is an O/D Off switch input and a Power light output on one wire [help: autotrans_1jzge_vvti].
  Use it as one or the other.

## 5. Toyota KZN130 A340F

Diesel Hilux Surf with Low/High transfer case [help: autotrans_kzn130].

| Pin | Function | Pin | Function |
| --- | --- | --- | --- |
| 12 (C2) | S1, HS, about 14 ohm | 18 (C22) | Neutral switch, active high, PU off |
| 25 (C15) | S2, HS | 19 (C21) | `2` switch, active high, PU off |
| 13 (C1) | SL lockup, HS, 18 ohm | 20 (C20) | `L` switch, active high, PU off |
| 21 (C19) | SP2 OSS, PU on | 68 (A16) | O/D Off switch, **active high**, PU off |
| 53 (A9) | Wheel speed after the transfer case | 69 (A15) | Power mode button, active high, PU off |
| 42 (B13) | Oil temperature | 63 (A21) | Neutral start switch |
| 17 (C23), 45 (B10) | Transfer neutral or low switches | 67 (A17) | Oil temperature lamp, LS |

[help: autotrans_kzn130]. Speed source = pin 21; vehicle speed for all else = pin 53. No line pressure, overrun or
accumulator control [help: autotrans_kzn130].

## 6. Toyota A241E (MR2, Celica)

Transverse S engines. HS shift and lockup solenoids; no line pressure, overrun or accumulator control
[help: autotrans_sw20].

| Function | 1991 5S-FE MR2 | 1993 5S-FE MR2 | 3S-GE MR2 Gen 2-4 | 3S-GE Celica ST18x | 5S-FE Celica ST18x |
| --- | --- | --- | --- | --- | --- |
| S1 | D6 | D2 | M2 | C2 | C2 |
| S2 | D5 | D15 | M15 | C15 | C15 |
| SL lockup | D4 | D1 | M1 | C1 | C1 |
| OSS | D17 | D16 | M16 | C16 | C16 |
| Speed from cluster | A9 | A9 | L9 | A9 | A9 |
| Shifter `2` | D18 | D6 | L15 | A15 | C6 |
| Shifter `L` | D19 | D19 | P10 | B10 | C19 |
| O/D Off switch (active low) | A7 | A7 | L7 | A7 | A7 |
| Start through neutral switch | A11 | A11 | L11 | A11 | A11 |
| Power mode switch | not listed | not listed | M22 (?) | C22 | C22 |
| Brake switch | A4 | A4 | L4 | A4 | A4 |

[help: autotrans_sw20]. In the 3S-GE MR2 column all gearbox pins (S1, S2, SL, OSS, 2, L, O/D Off, power switch) are
marked by Link as **assumed**, not measured [help: autotrans_sw20]. The A9 speed goes through the speedometer (cable
driven in some cars), the OSS is the more direct signal [help: autotrans_sw20].

## 7. Toyota: ratios and shifter lists

| Page | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| A340E: JZZ30/JZX90, JZZ31, JZA80 GE, JZS14x GE and GTE, 1JZ-GE VVTi, 2JZ-GE VVTi; A340F KZN130 | 2.804 | 1.531 | 1.000 | 0.705 |
| A343E: JZA80 GTE | 2.804 | 1.530 | 1.000 | 0.753 |
| A341E: 1JZ-GTE VVTi, UZZ30, UZS143 | 2.531 | 1.531 | 1.000 | 0.705 |
| A241E, final drive 3.034 | 3.643 | 2.008 | 1.296 | 0.892 |

[help: autotrans_jzz30_1jz, autotrans_kzn130, autotrans_jza80_2jzgte, autotrans_1jzgte_vvti,
autotrans_1uzfe_nonvvt_uzz30, autotrans_sw20].

`Auto Digital`, `Number Gears` 4, order from `Gear A` [help: autotrans_jzz30_1jz, autotrans_jza80_2jzgte,
autotrans_kzn130, autotrans_1jzgte_vvti, autotrans_1uzfe_nonvvt_uzs143].

| Cars | Plain | With manual inputs |
| --- | --- | --- |
| JZZ30/JZX90, JZZ31, JZA80 GE, JZS14x GE (2WD), A241E | L, 2, O/D Off, D | L, M+, M-, 2, O/D Off, M, D |
| JZA80 GTE, JZS14x GTE (2WD), 1JZ-GE VVTi, 2JZ-GE VVTi, UZZ30 | R, L, 2, O/D Off, D | R, L, M+, M-, 2, O/D Off, M, D |
| 1JZ-GTE VVTi | R, L, 2, D | R, L, M+, M-, 2, M, D |
| KZN130 | N, L, 2, O/D Off, D | N, L, M+, M-, 2, O/D Off, M, D |
| UZS143 | P, N, R, L, 2, O/D Off, D | P, N, R, L, M+, M-, 2, O/D Off, M, D |

- `D` is `Always On` without a wire, except on the UZS143, which has a D switch.
- Position `L` may be entered as `L` or `1` [help: autotrans_jzz30_1jz].

## 8. GM 4L60E family

All solenoids are LS switched; the other side has +12 V [help: automode_gm4l60e, autotrans_holdencommodorevsv6].

| Item | Value |
| --- | --- |
| `Solenoid 1` | 1-2 solenoid, 19 to 24 ohm at 20 degC |
| `Solenoid 2` | 2-3 solenoid, 19 to 24 ohm at 20 degC |
| `Overrun Clutch` output | 3-2 control solenoid: always Active, except engine off and during a 3 to 2 shift |
| Lockup PWM solenoid | 10 to 11.5 ohm at 20 degC |
| Lockup switched solenoid | about 24 ohm; not on every gearbox |
| Lockup frequency | 32 Hz |
| Lockup duty (vendor start values) | unlocked about 90% above 13 kph, start locking about 25%, hold about 50%, locked about 50%, `Hold Duration` 0 s |
| Line pressure solenoid | 3 to 5 ohm at 20 degC, both ends exposed |
| Oil temperature | `Delphi AC ECT` calibration; one end to signal ground, the other to An Temp or An Volt with a pull-up |

[help: automode_gm4l60e]. Solenoid pattern: [transmission-modes.md](transmission-modes.md) section 1. Gear ratios
are only on the Commodore page.

- Two lockup solenoids: `GM PWM and Switched TCC`. One solenoid: `PWM` or `Switched` by its type.
- In the GM mode the PWM solenoid is at 0% while the `Min Speed` table is not met and at `Unlocked DC%` above it
  while waiting [img: hmfile_hash_17f745f2.png]. The same table is the minimum speed for locking.
- The length of the 3-2 solenoid pulse is the shift duration of that shift, so the `-1` row, column `3` of the shift
  duration tables tunes it [help: autocontrol_shifting].

## 9. Holden Commodore VS V6

| Pin | Function | Pin | Function |
| --- | --- | --- | --- |
| C2 | 1-2 solenoid, LS, about 20 ohm | F9 / F10 / F11 | Shifter position A / B / C |
| C3 | 2-3 solenoid, LS, about 20 ohm | F12 | Transmission power switch |
| E5 | 3-2 solenoid, LS, about 21 ohm | C6 | OSS signal (reluctor) |
| C1 | Lockup switched, LS, about 24 ohm | D5 | OSS ground |
| E1 | Lockup PWM, LS, about 11 ohm | C5 | Speed output to BCM and cluster (square wave) |
| E14 | Line pressure control, LS, 4.4 ohm | B6 | Oil temperature (Delphi ECT) |
| E15 | Line pressure supply, HS | F16 | Signal ground for IAT and oil temperature |

[help: autotrans_holdencommodorevsv6]. Plug letters and numbering are in the photo [img: hmfile_hash_0c9396b9.jpg].

- OSS: 40 teeth, GP RPM calibration 40; it reads from a very low speed when wired directly. As a speed input the
  calibration is near 6000 pulses per 100 m. Send speed to the cluster with `Speedo Out` on C5
  [help: autotrans_holdencommodorevsv6].
- Lockup: `GM PWM and Switched TCC`; test car about 90% unlocked, 25% start, 50% hold, **95% locked**, minimum speed
  30 kph [help: autotrans_holdencommodorevsv6].
- Line pressure frequency measured: 615 Hz [help: autotrans_holdencommodorevsv6].
- Ratios 3.059, 1.625, 1.000, 0.696 [help: autotrans_holdencommodorevsv6].
- Shifter: `Auto GM 3 Switch`, A, B, C to `Gear A Input`, `Gear B Input`, `Gear C Input`, active low; optional
  `Gear M- Input`, `Gear M+ Input`, `Gear M Input`. Park and Neutral both read as Neutral
  [help: autotrans_holdencommodorevsv6, shifterpos].
- No accumulator control [help: autotrans_holdencommodorevsv6].

## 10. GM 4L80E family

| Item | Value |
| --- | --- |
| `Solenoid 1` / `Solenoid 2` | 1-2 / 2-3 solenoid, LS, 19 to 24 ohm at 20 degC, 24 to 31 ohm at 100 degC |
| Lockup | one LS PWM solenoid, 10 to 11 ohm at 20 degC, 13 to 15 ohm at 100 degC: mode `PWM` |
| Lockup frequency | 32 Hz |
| Lockup duty (vendor start values) | unlocked 0%, start locking about 30%, hold about 60%, locked about 70%, `Hold Duration` 0 s |
| Line pressure solenoid | 3 to 5 ohm at 20 degC, 4 to 7 ohm at 100 degC, both ends exposed |
| Oil temperature | `Delphi AC ECT` |
| Overrun or 3-2 solenoid | none |

[help: automode_gm4l80e]. The factory curve ramps down to about 15% and then drops to 0% on release
[img: hmfile_hash_bbf3cc14.png]; the Link `PWM` mode ramps to `Unlocked DC%`. The pattern is different from the
4L60E: do not pick the 4L60E mode for a 4L80E. Ratios and OSS tooth count are not in the help.

## 11. GM line pressure: duty and current

Control pressure falls as the solenoid current rises [img: hmfile_hash_86dbf060.png]:

| Current, A | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 0.95 to 1.0 |
| --- | --- | --- | --- | --- | --- | --- |
| Control pressure, psi (read from the curve) | 90 | 86 | 73 | 55 | 29 | 0 |

- More duty gives more current [help: automode_gm4l60e], so more duty is less pressure, as the Link logic expects.
- This is the pressure from the control solenoid, not the line pressure at the test port.
- The full range needs only about 1 A, but 4.4 ohm at 14 V and 100% duty gives about 3.2 A. The useful duty range
  therefore ends near 30% with a freewheel diode [assumed: average current = duty x voltage / resistance]. Set
  `Max DC Clamp` there after measuring the current. The resistance grows with oil heat, so the same duty gives less
  current and more pressure when hot: use the `Line Pressure Temperature Offset Table`.
- Output must PWM at the factory frequency and carry the current [help: automode_gm4l60e]. Pin ratings:
  [hardware.md](hardware.md).

## 12. Flaws to look for

- GM gearbox with HS wired outputs, or Toyota shift solenoids on plain LS outputs: nothing shifts, both ends of the
  coil sit on the same potential.
- `Solenoid S4` or an accumulator output set on a car without that solenoid (sections 1 to 3).
- A341E ratios on an A340E or the reverse: 1st differs (2.531 against 2.804), so slip is wrong by about 10% in 1st
  only.
- A343E with 0.705 in 4th: slip in 4th off by about 7%, more than a tight `Max Slip` allows, so lockup is refused in
  4th.
- 1UZ line pressure put on the `Accumulator` output because the pin is called SLN- (section 3).
- KZN130 O/D Off set active low like the other cars (section 5).
- 4L60E `Overrun Clutch` output left at `None`: the 3-2 solenoid is never powered.
- 4L60E duty copied to a 4L80E: unlocked 90% applies the converter (sections 8 and 10).
- Line pressure `Max DC Clamp` at 100% on a GM solenoid (section 11).
- Starter `Use Neutral/Park Lockout` on a Toyota with no P or N in the shifter list and no NSW input: never cranks.
  See [chassis-2.md](chassis-2.md).
- Pull-up on with an active high switch: the input may never read low.

## 13. Contradictions in the help

- 4L60E locked duty: about 50% on the mode page and in the factory curve, about 95% on the Commodore page
  [help: automode_gm4l60e, autotrans_holdencommodorevsv6] [img: hmfile_hash_e769a89d.png]. Lock at the higher value
  if the converter slips when `Locked` [assumed].
- 4L60E minimum speed: the mode page gives about 90% unlocked duty above 13 kph, the Commodore page a torque
  converter minimum speed of 30 kph [help: automode_gm4l60e, autotrans_holdencommodorevsv6]. With 30 entered in
  `Min Speed` the solenoid stays at 0% up to 30 kph [assumed: from the GM diagram].
- 4L60E PWM solenoid hot resistance is printed as "15-175Ohms at 150degC" [help: automode_gm4l60e]; a lost decimal
  point (17.5) is likely [assumed].
- Accumulator solenoid: the text of the two 2JZ-GTE pages calls it `SLU-`, the pin tables have `SLN-` on B13 and
  `SLU-` (lockup) on B14 [help: autotrans_jza80_2jzgte, autotrans_jzs14x_2jzgte]. Follow the table.
- JZS14x 2JZ-GTE: the "Overrun Clutch" paragraph describes the accumulator solenoid. The table shows no overrun
  solenoid [help: autotrans_jzs14x_2jzgte].
- 1JZ-GTE VVTi: the text says an O/D Off switch is wired to the ECU, the pin table and the setup list have none
  [help: autotrans_1jzgte_vvti].
- Lockup is spelled `SUL` and `SLU` on the VVTi pages; it is the same solenoid
  [help: autotrans_1jzge_vvti, autotrans_1jzgte_vvti].
- Several page and table headings name another car (JZZ30 on the JZZ31 and JZA80 pages, 1JZ-GTE on the 2JZ-GE VVTi
  table) [help: autotrans_jzz31_2jz, autotrans_jza80_2jzge, autotrans_2jzge_vvti]. Identify a page by its menu title
  and pins.
- O/D Off with PU off and active low (1UZ, A241E, 1JZ-GE VVTi) reads low forever unless the car pulls the wire up,
  for example through the dash lamp [assumed: measure the open voltage]. The 2JZ-GE VVTi page says PU on
  [help: autotrans_2jzge_vvti].

## 14. Not documented

- JZS161 pins, although its S4, SD and accumulator functions exist.
- Toyota lockup, line pressure and accumulator frequencies and duties, except `Standby Duty` 15% for the JZS161
  [help: autocontrol_accumulator]. Scope the factory ECU first.
- Oil temperature calibration for Toyota gearboxes.
- Line pressure maps and shift durations for any gearbox here.
- GM 4L60E shifter and OSS data for cars other than the VS Commodore; pins for 4T40E and 4R70W.

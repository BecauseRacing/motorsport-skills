# Link G4X and G5: throttle, pedal and air flow meter wiring

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Cable throttle position sensor
- 2. TPS pinouts
- 3. Electronic throttle and pedal: signals and rules
- 4. Throttle body pinouts
- 5. Throttle body start values
- 6. Throttle body voltages
- 7. Pedal pinouts and voltages
- 8. Notes per throttle body
- 9. Air flow meter plugs used for MAP and IAT
- 10. Runtime values to log
- 11. Flaws to look for
- 12. Contradictions in the help
- 13. Not documented

Motor power, relay and H-bridge wiring: [wiring-outputs.md](wiring-outputs.md). Control loop, faults and
calibration: [ethrottle.md](ethrottle.md). Other sensors: [wiring.md](wiring.md).

The vendor marks the throttle body values as unverified setup notes. Treat them as start values, not targets, and
confirm pins with a meter.

## 1. Cable throttle position sensor

- It must be a potentiometer that works over the whole travel. Idle or full-throttle switches and partial range
  sensors cannot be used [help: generic_tps_wiring].
- Finding the pins: the two terminals whose resistance does not change with position go to +5V and Sensor Ground;
  the third goes to any An Volt pin [help: generic_tps_wiring].
- +5V and ground may be either way round. The voltage then rises or falls with opening, and the ECU detects which
  [help: generic_tps_wiring]. A falling TPS voltage is therefore not a fault by itself.
- Vendor ideal: 0.5 to 4.5 V over the travel, with no mechanical end stop reached inside the sensor. The ECU treats
  0 V or 5 V as an error [help: generic_tps_wiring]; the exact limits are the pin's Error Low and Error High
  [help: analog_pin_settings].
- TPS drives accel enrichment, overrun cut, idle control, anti-lag and sometimes boost control, so it is needed even
  when load is MAP [help: generic_tps_wiring].

## 2. TPS pinouts

SG = Sensor Ground, NC = not connected. All from [img: hmfile_hash_e18fc087.png] unless marked.

| Sensor | Pins or colours |
| --- | --- |
| Nissan SR20, 3 wire | 1 SG, 2 signal, 3 +5V |
| Nissan SR20, 6 wire | red +5V, white signal, black SG; blue, yellow, green NC |
| Mazda RX7 S4 and S5 | orange +5V, green/red signal, black/red SG |
| Mazda RX7 S6 | 1 SG, 2 NC, 3 +5V, 4 signal |
| Mazda 20B | 1 +5V, 2 signal, 3 SG, 4 NC |
| Mazda 4 cylinder | 1 SG, 2 NC, 3 signal, 4 +5V |
| Toyota 4AGE late | 1 +5V, 2 signal, 3 NC, 4 SG |
| Ford V8, Chevrolet V8 | 1 SG, 2 signal, 3 +5V |
| Honda | yellow +5V, red signal, green SG |
| Honda K20A | +5V, signal, SG, top to bottom [img: hmfile_hash_d334ba46.png] |
| Mitsubishi | green/red +5V, green/white signal, green/black SG |
| Subaru EJ | 1 NC, 2 +5V, 3 SG, 4 signal: conflicts with the next row |
| Subaru GC8 WRX 1993, top to bottom in the photo | NC (idle switch), SG, +5V, signal. The idle switch can go to a digital input [img: hmfile_hash_ae34f0e6.png] |
| GM LS1, looking into the TPS, latch right | upper +5V, lower SG, offset pin signal [img: hmfile_hash_cada0fcc.png] |
| Variohm Euro XPD, opens clockwise | red 5V, white signal, black GND [help: variohm_euro_xpd] |
| Variohm Euro XPD, opens counter clockwise | green 5V, yellow signal, blue GND [help: variohm_euro_xpd] |

Direction for the Euro XPD is seen looking at the throttle shaft [help: variohm_euro_xpd].

## 3. Electronic throttle and pedal: signals and rules

- Four An Volt pins: TPS (Main), TPS (Sub), APS (Main), APS (Sub), all on +5V and Sensor Ground
  [img: hmfile_hash_9f43689d.png] [img: hmfile_hash_60c5b931.png]. Some drawings call the pedal FPS (foot position
  sensor); it is the same thing as APS.
- TPS and pedal sensors must have two outputs with **different voltage spans** [help: e-throttle].
- `TPS (Main)` must be the signal that changes over the full travel. The signal that stops early goes to `TPS (Sub)`;
  never swap them [help: electronic_throttle_tps_setup].
- `TPS (Sub) 100%` is the TPS (Main) value at which TPS (Sub) stops rising, typically 60 to 70 % on Toyota and Lexus;
  linear sensors need 100 % [help: electronic_throttle_tps_setup].
- Shielded cable is recommended for TPS and APS [help: nissan_vq35_e-throttle_wiring].
- "Motor +" is the pin that has battery voltage on it to open the plate [help: nissan_vq35_e-throttle_wiring].
- Generic drawing: Aux 9 to motor +, Aux 10 to motor - [img: hmfile_hash_60c5b931.png]. That fits ECUs with those
  H-bridge pins. Other G5 models differ, and Storm X has no Aux 9/10 pins although help tables list them; see
  [wiring-outputs.md](wiring-outputs.md).
- Reversed motor: calibration ends with `Error 16: H-Bridge polarity is reversed`; swap the motor wires or change the
  Active State of the first output of the pair [help: ethrottle_runtimes, electronic_throttle_tps_setup].

## 4. Throttle body pinouts

M = motor. BMW, Dodge, Honda, VQ35 and Bosch drawings show the view into the throttle body; the GM, RX8, EVO X,
Swift and 3UR-FE drawings name no view.

| Throttle body | 1 | 2 | 3 | 4 | 5 | 6 | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BMW M52 VDO 408 238 424 002 | Main | +5V | M+ | Sub | M- | SG | [img: hmfile_hash_45731acb.png] |
| Dodge Ram VDO A2C53255142 / 53032801AC | Main | +5V | M+ | Sub | M- | SG | [img: hmfile_hash_2eafe411.png] |
| Bosch 0 280 750 473 (82 mm), 474 (74 mm), 150 (54 mm) | M- | SG | +5V | M+ | Sub | Main | [help: bosch_e-throttle_wiring] |
| GM | M- | M+ | SG | Sub | +5V | Main | [img: hmfile_hash_6e0462ca.png] |
| Honda L15A 50 mm, GMD5D | M- | M+ | SG | Sub | +5V | Main | [img: hmfile_hash_c4c0d5f1.png] |
| Honda K20 60 mm, GMB6A | M- | M+ | SG | Sub | +5V | Main | [img: hmfile_hash_1b7a46af.png] |
| Mazda RX8 | M+ | M- | SG | Main | +5V | Sub | [help: mazda_rx8_e-throttle] |
| Mitsubishi EVO X | M+ | M- | SG | Main | +5V | Sub | [img: hmfile_hash_4fb837c1.png] |
| Nissan VQ35 | +5V | Sub | M- | Main | SG | M+ | [img: hmfile_hash_984aa712.png] |
| Suzuki Swift RS416, 2004-2008 | Main | +5V | Sub | SG | M- | M+ | [help: suzuki_swift_e-throttle_wiring] |
| Toyota 3UR-FE | Main (VTA1) | +5V (VC) | Sub (VTA2) | SG (E2) | M- | M+ | [help: toyota_3ur-fe_e-throttle_wiring] |

Split connectors:

- **Ford BA Falcon**: sensor plug 1 Sub, 2 +5V, 3 SG, 4 Main [img: hmfile_hash_87174b79.png]; motor plug 1 +, 2 -
  [img: hmfile_hash_6ed8c35b.png].
- **Toyota clutched** (3S-GTE, 1UZ-FE), looking into the **loom** plugs: grey motor plug 1 M+, 2 M-, 3 clutch +,
  4 clutch -; black throttle position plug 1 +5V, 2 Main, 3 Sub, 4 SG; black pedal position plug 1 Sub, 2 Main, 3 SG,
  4 +5V [img: hmfile_hash_51568392.png].

## 5. Throttle body start values

| Throttle body | P | I | D | Deadband % | Max / Min DC % | Frequency Hz | TPS (Sub) 100% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BMW M52 VDO [help: bmw_m52_vdo_e-throttle_wiring] | 8.00 | 0.102 | 30.00 | 0.2 | 90 / -90 | 500 | 100 |
| Bosch 473/474/150 [help: bosch_e-throttle_wiring] | 4.00 | 0.080 | 50.00 | - | - | **10,000** | 100 |
| Dodge Ram [help: dodge_ram_vdo_e-throttle_wiring] | 7.00 | 0.137 | 30.00 | 0.1 | 100 / -100 | 500 | 100 |
| Ford BA Falcon [help: ford_ba_falcon_e-throttle_wiring] | 7.00 | 0.148 | 35.00 | 0.2 | 90 / -90 | 500 | **67** |
| GM [help: gm_throttle_body] | 7.00 | 0.051 | 35.00 | 0.1 | 90 / -90 | 500 | - |
| Honda L15A [help: honda_l15a_e-throttle_wiring] | 7.00 | 0.031 | 40.00 | 0.1 | 80 / -80 | 500 | - |
| Honda K20 [help: honda_k20_e-throttle_wiring] | 8.00 | 0.031 | 60.00 | 0.1 | 80 / -80 | 500 | - |
| Mazda RX8 [help: mazda_rx8_e-throttle] | 7.00 | 0.031 | 40.00 | 0.1 | 100 / -100 | 500 | 100 |
| Mitsubishi EVO X [help: mitsubishi_evo_x_e-throttle_wiring] | 8.00 | 0.142 | 35.00 | 0.2 | 90 / -90 | 500 | 100 |
| Toyota clutched [help: toyota_clutched_e-throttle_wiring] | 8.00 | 0.121 | 60.00 | 0.2 | 95 / -95 | 500 | **68.5** |

"-" means the page gives no value. Nissan VQ35, Suzuki Swift and Toyota 3UR-FE pages give no control values. The setup
page calls 500 Hz to 1 kHz typical, and says the ECU frequency setting has no effect with an external controller
[help: e-throttle_first_time]; the Bosch 10 kHz is an exception to that range.

## 6. Throttle body voltages

| Throttle body | Main closed / open | Sub closed / open | Error limits Main (low / high) | Error limits Sub (low / high) |
| --- | --- | --- | --- | --- |
| BMW M52 VDO [help: bmw_m52_vdo_e-throttle_wiring] | 4.52 / 0.29 | 0.48 / 4.70 | 0.15 / 4.70 | 0.30 / 4.85 |
| Bosch 473/474/150, approximate [help: bosch_e-throttle_wiring] | 0.55 / 4.40 | 4.44 / 0.59 | - | - |
| Ford BA Falcon [help: ford_ba_falcon_e-throttle_wiring] | 3.80 / 1.65 | 1.38 / 3.84 | 1.30 / 4.10 | 1.00 / 4.10 |
| Mazda RX8 [help: mazda_rx8_e-throttle] | 1.442 / 4.238 | 0.552 / 4.018 | - | - |
| Mitsubishi EVO X [help: mitsubishi_evo_x_e-throttle_wiring] | 0.53 / 4.42 | 4.47 / 0.52 | 0.30 / 4.70 | 0.30 / 4.70 |
| Toyota clutched [help: toyota_clutched_e-throttle_wiring] | 0.29 / 3.92 | 1.93 / 4.99 | - | - |
| Suzuki Swift 2004-2008, read off a graph [img: hmfile_hash_666f9550.png] | about 0.6 / 4.4 | about 1.6 / 4.6 | - | - |
| Toyota 3UR-FE, read off a graph [img: hmfile_hash_df30fe1c.png] | about 0.8 / 4.4 | about 2.2 / 5.0, flat from about 60 % travel | - | - |

- BMW, Bosch, Ford and EVO X have opposed tracks: one rises while the other falls. That is normal for them.
- The `TPS(Main) error (%)` and `TPS(Sub) error (%)` value of 5.00 on the BMW, Ford and EVO X pages is the
  `Error Value`, the reading used while the input is in fault: the Ford page labels it "error value (%)"
  [help: ford_ba_falcon_e-throttle_wiring, electronic_throttle_tps_setup]. The BMW page prints it with a "V".
- General vendor limits: Error Low 0.1 V, Error High 4.9 V; they may be set closer to the working range
  [help: electronic_throttle_tps_setup].
- Toyota sub tracks end near 5 V (4.99 V on the clutched body). With Error High at 4.9 V the sub input faults at large
  opening, and any E-Throttle fault shuts the throttle down and applies an 1800 rpm limit
  [help: electronic_throttle_safety_fea]. Set Error High for that pin above the measured maximum [assumed].

## 7. Pedal pinouts and voltages

| Pedal | 1 | 2 | 3 | 4 | 5 | 6 | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bosch 0 280 755 051 | +5V (Sub) | +5V (Main) | SG (Main) | Main | SG (Sub) | Sub | [help: bosch_e-throttle_wiring] [img: hmfile_hash_c4653803.png] |
| Nissan VQ35 | SG (Sub) | Sub | SG (Main) | +5V (Sub) | Main | +5V (Main) | [img: hmfile_hash_df7137d3.png] [img: hmfile_hash_7001af8e.png] |
| Suzuki Swift | Main | SG (Main) | +5V (Main) | Sub | SG (Sub) | +5V (Sub) | [help: suzuki_swift_e-throttle_wiring] |
| Toyota 3UR-FE | Main (VPA) | SG (EPA) | +5V (VCPA) | Sub (VPA2) | SG (EPA2) | +5V (VCPA2) | [help: toyota_3ur-fe_e-throttle_wiring] |

| Pedal | Main closed / open V | Sub closed / open V | APS (Sub) 100% |
| --- | --- | --- | --- |
| Bosch 0 280 755 051, approximate [help: bosch_e-throttle_wiring] | 0.67 / 3.99 | 0.34 / 2.21 | 100 |
| Toyota clutched [help: toyota_clutched_e-throttle_wiring] | 0.55 / 4.26 | 2.30 / 4.99 | not given |
| Dodge Ram [help: dodge_ram_vdo_e-throttle_wiring] | not given | not given | 100 |
| Suzuki Swift, read off a graph [img: hmfile_hash_6120c338.png] | about 0.8 / 3.6 | about 1.6 / 4.6 | not given |
| Toyota 3UR-FE, read off a graph [img: hmfile_hash_6daea6e7.png] | about 0.8 / 3.2 | about 1.6 / 4.0 | not given |

## 8. Notes per throttle body

- **Bosch**: the family exists with a rising and a falling TPS1 circuit. Pins 2 and 3 (ground and supply) are
  exchanged between them: rising has 2 ground, 3 supply; falling has 2 supply, 3 ground
  [img: hmfile_hash_e5e539d0.png]. Link's table is the rising version. With the other version, the Main and Sub
  directions come out reversed [assumed]. Mating connectors: throttle D 261 205 358-01, possibly 1-967616-1; pedal
  F 005 X11 508, possibly 1928403740 [help: bosch_e-throttle_wiring].
- **Mazda RX8**: the plate can travel past 90 degrees, so the open voltages listed may be beyond full open
  [help: mazda_rx8_e-throttle].
- **Nissan VQ35**: the drawing feeds both the relay coil and contact from the battery through a 15 A fuse, so the relay
  coil must be switched by an output without a flywheel diode, such as a spare ignition or injection drive
  [help: nissan_vq35_e-throttle_wiring] [img: hmfile_hash_7001af8e.png]. Which drives have no diode depends on the
  model, see [wiring-outputs.md](wiring-outputs.md).
- **Suzuki Swift 2008-2012**: the page lists 1 +5V (Sub), 2 +5V (Main), 3 TPS (Main), 4 SG (Main), 5 SG (Sub),
  6 TPS (Sub) and no motor pins [help: suzuki_swift_e-throttle_wiring]. The graph prints "3.33-4.40 V" on all four
  levels [img: hmfile_hash_119ca022.png], so it cannot be used for calibration.
- **Toyota clutched**: the clutch must be energised for the motor to move the plate [assumed]. Clutch - goes to a
  native Aux output, not an ignition or injection drive used as Aux; clutch + to a **switched** 12 V, not hot fed; set
  the output to `Test (PWM)` at 250 Hz [help: toyota_clutched_e-throttle_wiring]. The setup page also allows selecting
  that output as the `E-Throttle Relay` [help: e-throttle_first_time]. With the relay method a fault releases the
  clutch; with the test method it does not [assumed].

Plug-in ECUs have their own throttle pages: [plugins-setup.md](plugins-setup.md).

## 9. Air flow meter plugs used for MAP and IAT

When the air flow meter is removed, its loom plug can carry a MAP sensor and an IAT sensor.

| Loom plug | Position: function |
| --- | --- |
| Mitsubishi EVO IV-VIII, looking into the meter | 1 +5V, 2 baro, 3 AFM signal, 4 +12V, 5 SG, 6 ambient temperature; 7 not described [img: hmfile_hash_f54e01d6.png] |
| Mitsubishi EVO I-III and V, MAP sensor, wire side of the plug | 1 +5V (red/blue), 3 signal (white), 5 ground (green) [img: hmfile_hash_68c47d58.png] [img: hmfile_hash_bf2af1ee.png] |
| Mitsubishi EVO I-III and V, IAT sensor, wire side | 5 and 6 [img: hmfile_hash_2fdb1f6e.png] [img: hmfile_hash_a957ccfd.png] |
| Subaru WRX 7-9, 5 way, wire side | 1 SG, 2 IAT signal, 3 AFM signal, 4 AFM ground, 5 +12V; IAT sensor on 1 and 2 [img: hmfile_hash_dea003c9.png] |

Positions are counted from the left with the latch up. The AFM signal wire then becomes the MAP signal, so the pin's
function and calibration must be changed from air flow to MAP [assumed]. Pins on the plug-in ECUs:
[plugin-pinouts.md](plugin-pinouts.md).

## 10. Runtime values to log

- `TPS (Main)`, `TPS (Sub)`, `APS (Main)`, `APS (Sub)`, in percent; the raw pin voltages are in the Analog Inputs tab
  of the runtime values window, F12 [help: ethrottle_runtimes, electronic_throttle_tps_setup].
- `TPS Error Accumulator (%)` and `APS Error Accumulator (%)`: they rise while Main and Sub differ by more than 6 %; at
  100 % the tracking fault trips [help: ethrottle_runtimes].
- `TPS/Target Error Accumulator (%)`, `E-Throttle 1 Target`, `E-Throttle 1 Motor DC`, `TPS Cal Status`
  [help: ethrottle_runtimes].
- `5V Out` [help: ecu_status_runtimes].

Fault codes: 72 5 V supply for the throttle, 76 TPS tracking, 77 APS tracking, 78 and 79 TPS Main and Sub, 85 and 86
APS Main and Sub, 121 no relay selected [help: electronic_throttle_safety_fea].

## 11. Flaws to look for

- `TPS (Sub) 100%` left at 100 on a body whose sub track stops early (Ford BA 67, Toyota clutched 68.5): the tracking
  error grows with opening and code 76 trips.
- Main and Sub swapped on such a body: the throttle position goes flat above about 65 %.
- Error High below the real top voltage of a Toyota sub track (section 6).
- Tracking error at every position: one track miscalibrated, or a bad ground on one of the two sensor circuits.
- Both pedal tracks fed from one supply and ground pin when the pedal has two of each: one track reads zero.
- Bosch body with both tracks moving the wrong way: the falling version is fitted (section 8).
- Toyota clutched body that calibrates with `Error 5: No TPS (Main) movement`: clutch not powered.
- Start values from section 5 in use as if final: no step test in the log to support them.

## 12. Contradictions in the help

- Subaru EJ TPS: the collected drawing has +5V on 2 and SG on 3 [img: hmfile_hash_e18fc087.png]; the GC8 photo, read
  top to bottom, has SG then +5V [img: hmfile_hash_ae34f0e6.png]. Either the pin counting or the model differs. Swapping
  the two only reverses the slope (section 1).
- BMW M52 VDO: Main `error high` is 4.70 V with a closed voltage of 4.52 V, and Main `error low` 0.15 V with 0.29 V
  open [help: bmw_m52_vdo_e-throttle_wiring]. Margins are only 0.14 to 0.18 V; small ground offsets can trip it
  [assumed].

## 13. Not documented

- Bore size, resistance and current draw of the listed throttle bodies, except the Bosch and Honda bores.
- Control values for VQ35, Swift and 3UR-FE.
- Voltages for the GM, Dodge and Honda bodies: run `TPS Calibration` or read the pins with the plate moved by hand.

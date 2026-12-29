# Link G4X and G5: input wiring

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Rules that apply to every input
- 2. Trigger inputs
- 3. Crank and cam sensor pinouts
- 4. Digital inputs
- 5. Ethanol and speed sensors
- 6. Knock inputs
- 7. Analog inputs: which pin for which sensor
- 8. Temperature sensors
- 9. MAP sensors
- 10. Pressure sensors
- 11. Lambda sensors
- 12. EGT thermocouples
- 13. Runtime values to log
- 14. Flaws to look for
- 15. Contradictions in the help
- 16. Not documented

Throttle and pedal sensors, throttle bodies and air flow meter plugs: [wiring-2.md](wiring-2.md). Pin numbers:
[pinouts.md](pinouts.md). Supplies and input counts: [hardware.md](hardware.md). Settings and calibrations:
[sensors.md](sensors.md). Outputs: [wiring-outputs.md](wiring-outputs.md).

Pin order in the tables is the order drawn, with the view the drawing names. Where a drawing names no view, check
the position on the part before you rely on it.

## 1. Rules that apply to every input

- **Sensor ground.** Every sensor that needs a ground uses the ECU Sensor Ground (green) wires, never the engine
  block. The Sensor Ground wires themselves must not touch the block or any other ground: current from other
  devices would then flow in them and move all readings. External controllers are the usual way this happens
  [help: sensor_ground].
- **5 V supply.** `+5V Out` is regulated and over-current protected. Do not join it to +12 V or to another 5 V
  supply [help: 5v_out]. So in a piggyback install the two ECUs' 5 V rails stay separate [assumed].
- **8 V supply.** `+8V Out` is for optical and Hall crank angle sensors only. The G4X Atom, G4X Monsoon and the G5
  wire-in ECUs do not have it [help: 8v_out]. Pin A6, an 8 V supply on some G4X ECUs, is the `Ign Sw` input on G5,
  so on a moved loom a sensor fed from it must go to a +12 V or +5 V source [help: power_supplies].
- **12 V sensors.** Feed them from an ignition switched supply [img: hmfile_hash_30750f49.png] [img: hmfile_hash_12f00011.png].
- **Shields.** Ground the braid at the ECU end only. It must not be grounded at the sensor end, and a sensor's own
  shield wire must not reach the engine block [help: trigger_inputs_wiring].
- **Standard loom colours** (vendor loom): Sensor Ground green, +5V red/blue [help: generic_tps_wiring];
  Trigger 1 cable black with a black signal core, Trigger 2 cable grey with a red signal core, white core in both is
  Sensor Ground [help: trigger_inputs_wiring].

## 2. Trigger inputs

| Input | Job | Note |
| --- | --- | --- |
| Trigger 1 | Crankshaft position | Always needed [help: trigger_inputs_wiring] |
| Trigger 2 | Position in the firing order (sync) | Must come from the cam, or from a wheel that turns once per 720 degrees, for direct spark or sequential injection [help: trigger_inputs_wiring] |
| DI 1 to 4 | VVT cam position | Only these digital inputs can be used [help: digital_input_wiring, digital-inputs] |

One sensor can do both jobs: a cam sensor used for sync and for VVT is wired to Trigger 2, and that cam's input is
set to `Trig 2` [help: generic_vvt_wiring].

### Reluctor (magnetic, usually two wires)

- The ECU must see a **positive** voltage as the tooth approaches and a **negative** voltage as it leaves
  [help: reluctormagnetic_sensors]. On a scope the correct trace rises slowly from zero, peaks, drops steeply
  through zero to the negative peak, then recovers slowly [img: hmfile_hash_9b74d0bf.png]. The reversed trace dips
  slowly, jumps steeply from negative to positive, then decays [img: hmfile_hash_93956a55.png].
- The steep edge must therefore be the **falling** one. The trigger circuit arms on the positive voltage and then
  waits for a falling edge [help: trigger_setup]. With swapped wires the falling crossing is a slow slope, so the
  detected position moves with speed [assumed: check base timing at two speeds].
- Swapped wires cause erratic running [help: reluctormagnetic_sensors]. There is no edge setting to correct it:
  `Trigger Edge` and the trigger pull-up exist only for the Optical/Hall type [help: trigger_setup]. Swap the wires.
- No supply wire. Signal to Trig 1 or Trig 2, the other wire to Sensor Ground, braid joined to Sensor Ground at the
  ECU [img: hmfile_hash_d288ef85.png]. A third wire is the sensor's shield [help: reluctormagnetic_sensors].

### Hall, optical, proximity (usually three wires)

- Many Hall sensors do not tolerate 12 V and need a regulated 5 V or 8 V [help: halloptoproximity_sensors]; some
  5 V parts are damaged by 8 V [help: 8v_out].
- Most need the trigger pull-up on, in the `Trigger 1` and `Trigger 2` menus [help: halloptoproximity_sensors]. In a
  piggyback install, turn it off because the factory ECU provides it [help: trigger_setup].
- **Honeywell GT101 is not suitable as a trigger sensor** [help: halloptoproximity_sensors]; it is known to react
  to supply noise. It is fine for speeds with few teeth and low rotation [help: gt101_speed_sensor].

Trigger modes, edges, filters and arming thresholds: [trigger.md](trigger.md); values per engine:
[engines.md](engines.md) and [engines-n-z.md](engines-n-z.md).

## 3. Crank and cam sensor pinouts

SG = Sensor Ground. "Top to bottom" and "left to right" are as drawn.

| Sensor | Pins | Source |
| --- | --- | --- |
| Audi Quattro 5 cyl, 3 pins, top to bottom | shield (to trigger cable braid), SG, reluctor + | [img: hmfile_hash_d2a31d2d.png] |
| BMW M50 crank and cam, top to bottom | + (trigger), - (SG), shield (to cable braid) | [img: hmfile_hash_2d3d53ee.png] |
| BMW S50 B32 (1999 Z3 M) crank and exhaust cam | black +, yellow -, shield | [img: hmfile_hash_efe997dd.png] |
| BMW S50 B32 **inlet** cam (DI 1) | black **-**, yellow **+**, shield: opposite to the other two, on purpose | [img: hmfile_hash_efe997dd.png] |
| Ford Motorcraft distributor, 6 pins, top to bottom | Trigger 1, ignition signal, unused, +12V main relay, coil -, power ground to block | [img: hmfile_hash_aa68bf9d.png] [img: hmfile_hash_86ca6ae0.png] |
| GM LS1 crank and cam, latch left, top to bottom | trigger (crank 1, cam 2), ground, +8V | [img: hmfile_hash_f815cba8.png] |
| GM LS2/LS4/LS7 58X crank, latch left | Trigger 1, SG, +5V | [img: hmfile_hash_796da89c.png] |
| GM LS2/LS4/LS7 58X cam, latch left | +5V, SG, Trigger 2: reversed against the crank plug | [img: hmfile_hash_796da89c.png] |
| Honda 24 tooth distributor (H22A), 8 way, 2 columns of 4 | left: ground, unused, ground, Ignition 1; right: Trigger 2, unused, Trigger 1, unused. Separate 2 way: +12V, tacho | [img: hmfile_hash_22e7124e.png] |
| Honda Civic EK 1600 distributor, left to right | ground, +12V main relay, Trigger 1, ground, ignition (inverted), 2 unused | [img: hmfile_hash_46038e56.png] |
| Honda S2000 left cam | SG, Trigger 2 | [img: hmfile_hash_73386ed8.png] |
| Honda S2000 crank | SG, SG, Trigger 1 | [img: hmfile_hash_73386ed8.png] |
| Honda K20A crank, both cams (Hall) | +12V, SG, signal | [img: hmfile_hash_d334ba46.png] |
| Link CAS, looking into sensor, latch up | left GND, right OUT | [img: hmfile_hash_939dd523.png] |
| Mazda 13B series 4 and 5 | red Trig 1, white ground, green Trig 2, white/black ground | [img: hmfile_hash_170f7a79.png] |
| Mazda 13B series 6 to 8 | crank: black +, green -; sync: white +, red - | [img: hmfile_hash_70edd6b5.png] |
| Mazda 323 distributor, top to bottom | Trigger 2, Trigger 1, +12V, ground | [img: hmfile_hash_f0a90d2e.png] |
| Mazda MX5 NA6, pins 1 to 4 | ground (signal), +12V switched, Trigger 1, Trigger 2 | [help: mazda_mx5] |
| Mazda MX5 1.8 VVT | cam: +12V, Trigger 2, SG; crank: SG, Trigger 1, +12V | [img: hmfile_hash_7e3a3e00.png] |
| Mitsubishi FTO/GTO | crank triangle: left SG, right Trigger 1, lower +12V; cam: +12V, Trigger 2, SG | [img: hmfile_hash_0f0118b4.png] |
| Mitsubishi VR4 4G63, top to bottom | Trigger 2, Trigger 1, +12V, SG | [img: hmfile_hash_4a794c43.png] |
| Nissan ECCS, VH41, VH45, left to right | Trigger 2, Trigger 1, CAS supply (+12V on the ECCS drawing, not given on VH), SG; see the note below | [img: hmfile_hash_91fa3f9e.png] [img: hmfile_hash_5fdba5b0.png] [img: hmfile_hash_4468d3d0.png] |
| Nissan SR20DE distributor, 6 way, top to bottom | signal ground, +12V sensor, Trigger 1 (360), Trigger 2 (sync), ground to block, Ignition 1. 2 way: coil +12V, coil -/tacho. Coil and igniter are inside | [img: hmfile_hash_ce814b11.png] |
| Nissan VQ30 crank and cam (reluctor) | + trigger, - SG | [img: hmfile_hash_0f3e09b3.png] |
| Subaru EJ, 2 wire | crank: yellow or white +, braid -; cam: blue +, braid - | [img: hmfile_hash_7e5af49a.png] |
| Subaru EJ, 3 wire | both: red +, white and black joined to SG | [img: hmfile_hash_63ffad12.png] |
| Subaru EJ20/25 dual or quad AVCS | crank: +, -; inlet cam (Hall): +12V, signal, SG; exhaust cam (reluctor): -, + | [img: hmfile_hash_f4533b48.png] |
| Subaru EZ30R crank, latch up | left SG, right Trigger 1 | [img: hmfile_hash_912be0a2.png] |
| Subaru EZ30 cam (Hall) | +14V, signal, SG | [img: hmfile_hash_adf61fc5.png] |
| Toyota 1UZ-FE (reluctor) | crank: red +, white -; cam: white -, + colour shown as "?" | [img: hmfile_hash_c46f7f84.png] |
| Toyota 1ZZ-FE crank, looking into sensor | left -, right + | [img: hmfile_hash_a26e8f77.png] |
| Toyota 2UZ-FE crank, sync, cams (reluctor) | +, - (SG) | [img: hmfile_hash_8a746347.png] |
| Toyota 24 tooth distributor, latches left, top to bottom | Trigger 1 (24 tooth), not connected (Sync #2), Trigger 2 (Sync #1), SG | [img: hmfile_hash_ac994d93.png] |
| Toyota 2GR-FE cam, looking into sensor | 1 signal, 2 SG, 3 +5V; pull-up needed, see below | [img: hmfile_hash_13ce1920.png] |
| Toyota 4AGZE, 4 way, latch up | top left Trigger 2, top right Trigger 1, lower right SG, lower left unlabelled | [img: hmfile_hash_e04602c1.png] |

- **Nissan ECCS**: the drawing gives two orders. "G1 + G2" has Trigger 1 on the outer pin; "G3, G4 and G4+" has
  Trigger 2 on the outer pin [img: hmfile_hash_91fa3f9e.png]. The VH41 and VH45 captions also stop at G4+
  [help: nissan_vh41, nissan_vh45]. No drawing names G4X or G5. The G4+ order fits this program: the 360-slot signal
  must be on Trig 1 [help: specific_trigger_modes] [assumed: confirm the two tracks on the trigger scope].
- **Toyota 2GR-FE cam**: its output voltage is low and often needs an external 2.2 kOhm pull-up between +5V and the
  signal and set the ECU's internal pull-up to OFF, on a trigger or digital input [help: toyota_2gr-fe_cam].
- LS1 sensors drawn on +8V: a G5 wire-in, Atom or Monsoon has no such pin (section 1).

## 4. Digital inputs

- Thresholds: switch on at 1.8 V, switch off at 1 V. Frequency limit: more than 10 kHz, higher with enough signal
  amplitude [help: digital-inputs].
- `DI x Pull-up resistor` pulls to 12 V [help: digital_pin_settings]. A sensor output that cannot stand 12 V needs
  the internal pull-up off and an external one to 5 V, as the 2GR-FE and Siemens examples do [assumed].
- **Two ways to wire a switch:**

| Wiring | Pull-up | `Active State` for "closed = active" |
| --- | --- | --- |
| Drive low: input, switch, ground | on [img: hmfile_hash_8050c296.png] | Low [assumed] |
| Drive high: +V (5 to 14 V), switch, input | off [img: hmfile_hash_3f977418.png] | High [assumed] |

- A controller output that only drives low also needs the pull-up on [help: digital_input_wiring]. With the pull-up
  off, a switch to ground changes nothing at the pin [help: pull-up_resistors].
- Vehicle speed from an electronic speedometer drive or the speedometer goes straight to a digital input; some
  sensors need the pull-up [help: digital_input_wiring].
- Unused analog inputs can serve as digital inputs [help: digital-inputs].
- **ADIO pins** (Voodoo Neo 4, Neo 6, Pro V2) accept switches but not frequency or duty signals, so no wheel speed or
  ethanol sensor there. Their pull-up is to 12 V, while `ADIO X Voltage` stops at 5 V [help: adio_settings].

### VVT cam position sensors

Wire them like trigger sensors, with Sensor Ground and shielded cable. The standard loom has no shielded cable for
digital inputs; without it, cam position errors can result [help: digital_input_wiring]. Pull-up is typically ON for
Hall and OFF for reluctor. For a reluctor always select a Falling active edge [help: vvt_settings].

| Cam | Digital input | Aux output |
| --- | --- | --- |
| Bank 1 inlet | DI 1 (or Trig 2 if shared with sync) | Aux 1 |
| Bank 2 inlet | DI 2 | Aux 2 |
| Bank 1 exhaust | DI 3 | Aux 3 |
| Bank 2 exhaust | DI 4 | Aux 4 |

This pairing is a convention that matches Link's drawings and base maps, not a limit: any DI 1 to 4 works with any
suitable output [help: digital_input_wiring, generic_vvt_wiring, vvt_settings]. `Aux 3-6` on the Neo 4 and
Neo 6 and `Aux 1-4` on the Pro V2 are H-bridge pins [help: output_limitations], so check the drive type before you use
the convention: [wiring-outputs.md](wiring-outputs.md).

## 5. Ethanol and speed sensors

| Sensor | Supply | Internal pull-up | `Active Edge` | Pins |
| --- | --- | --- | --- | --- |
| Link ethanol sensor (#ECS) | ECU supply, +14V | ON | Rising | Vout, GND, Vcc [help: ethanol_content_sensor_wiring] [img: hmfile_hash_59b89535.png] |
| GM/Siemens | ECU supply, +14V | OFF, with external 2.2 kOhm from signal to +5V | Falling | latch up, left to right: ground, +14V, signal [help: ethanol_content_sensor_wiring] [img: hmfile_hash_ac0c2731.png] |
| Continental A2C53344228 | ECU supply, +14V | ON | Falling | latch up, left to right: +14V, SG, signal [help: ethanol_content_sensor_wiring] [img: hmfile_hash_1816eeea.png] |

Supply and ground (first and second pins) are swapped between Siemens and Continental; signal is third on both. Section 15 has a conflict on the edge. Fuel must
flow through the sensor for a correct reading [help: e85_sensor].

- **GT101** (Hall): black/white signal to a digital input, black to SG, black/red to +8V; screened cable grounded at
  the ECU end, unscreened wires short [img: hmfile_hash_437ac9de.png]. Target wheel: tooth height 5.0 mm min, tooth
  width 2.5 mm min, spacing 10.0 mm min, thickness 6.5 mm min, air gap 1.0 to 2.0 mm [img: hmfile_hash_40727b8f.png].
- **Toyota speed sensor**, left to right in the photo: signal, SG, +5V [img: hmfile_hash_5f30c75f.png].

## 6. Knock inputs

`Knock 1` and `Knock 2` take one or two terminal sensors directly [help: knock_inputs].

| Sensor | Cable | Connection |
| --- | --- | --- |
| Single terminal (grounds through the block) | single core shielded | core to Knock, shield to Sensor Ground at the ECU only [help: knock_inputs] [img: hmfile_hash_04aeeb14.png] |
| Two terminal | twin core shielded | one core to Knock, the other core and the shield to Sensor Ground at the ECU [help: knock_inputs] [img: hmfile_hash_04aeeb14.png] |

A large FFT spike that is always there, knock or not, points to external noise: check shield, ground and signal
[help: knock_audio]. Setup: [knock.md](knock.md).

## 7. Analog inputs: which pin for which sensor

- `An Temp` pins have an internal pull-up; `An Volt` pins do not. Both read 0 to 5 V; a voltage outside that range
  does no damage but is not measured [help: analog_input_wiring].
- Where the An Temp pull-up is locked on, it always loads the signal and can spoil a non-temperature sensor
  [help: analog_input_wiring].

| ECU | An Temp pull-ups [help: analog_pin_settings] |
| --- | --- |
| Storm, Monsoon | all fixed at 1 kOhm, cannot be turned off |
| Other G4X, and G5 Voodoo Pro | An Temp 1 and 2: 1 kOhm, 10 kOhm or Off; An Temp 3 and 4 fixed at 1 kOhm |
| Other G5 | all four configurable |

- A pin of `An Temp` with a configurable pull-up can be the MAP source since firmware G4X 6.30.2 and G5 7.7.2
  [help: ecu_firmware_version_information].
- Sensor outputs above 5 V need a divider [assumed].

## 8. Temperature sensors

- **Thermistor on An Temp**: one terminal to An Temp, the other to Sensor Ground; polarity does not matter
  [help: engine_coolant_temperature_sen, intake_air_temperature_sensor].
- **Thermistor on An Volt**: add a pull-up from +5V to the pin, typically 1 kOhm
  [help: using_voltage_channels_with_nt], and enter its value in `External Pull-up resistor`; a calibration in ohms
  is wrong without it [help: analog_input_wiring].
- **Piggyback**: the factory ECU's pull-up already feeds the sensor. Tap the signal onto an An Volt pin with no
  second pull-up [img: hmfile_hash_237965d2.png] [help: using_voltage_channels_with_nt, engine_coolant_temperature_sen].
  The value to enter is then the factory ECU's resistor [assumed].
- A sensor with a 0 to 5 V output goes to An Volt [help: engine_coolant_temperature_sen].
- **ECT** mounts on the engine side of the thermostat. Most factory sensors match the `Standard Bosch NTC`
  calibration, per the help [help: engine_coolant_temperature_sen].
- **IAT** goes after the turbocharger and any intercooler, ideally in the pipe just before the throttle. A forced
  induction engine needs an open element sensor (vendor pick Bosch 0 280 130 085); 0 280 130 039 is accepted on
  naturally aspirated engines. A sensor in a hot manifold heat soaks and reads high
  [help: intake_air_temperature_sensor].
- Link sensors: `Link NTC12 & IATB` for NTC12 and IATB; `Link NTC1-8 & IAT1-8` for NTC1 to NTC8 and IAT1 to IAT8 [help: linktempsensors].

## 9. MAP sensors

- Internal sensor: Monsoon (7 bar from serial 106244, 4 bar before [help: analog_inputs]). External sensor needed on Voodoo Pro, Xtreme, Fury, Storm and Atom
  [help: generic_map_wiring]. The page does not list the Neo 4, Neo 6 or Pro V2; see [hardware.md](hardware.md).
- Signal to an An Volt pin, +5V from the ECU, ground to Sensor Ground [help: generic_map_wiring].
- Hose: 3 mm minimum, from a common chamber after the throttle, not from one runner, not shared with a gauge or blow
  off valve. Mount the sensor higher than the manifold so moisture drains [help: generic_map_wiring]. The drawing
  shades the plenum side away from the runners as best and the runner side as poor [img: hmfile_hash_4ebfb80f.png].

| Sensor | Pins | Range |
| --- | --- | --- |
| Link 1.15, 2.5, 3, 4 bar, current type | printed on the housing; 4 bar reads `Gnd S +5V` | calibrations `Link 1.15 Bar`, `Link 2.5 Bar`, `Link 3 Bar` (changed at 6.24.370 / 7.1.370: [sensors-2.md](sensors-2.md) section 2), `Link 4 Bar` [help: link_map_sensors, temperature_sensor_calibration] [img: map4l.0.jpg] |
| Link MAP1.15, 2.5, 3, 4, older 3 pin | 1 GND, 2 signal, 3 +5V [help: link_map_sensors] | as above |
| Link 4.0 bar, plastic triangle case | **1 signal, 2 GND, 3 +5V**, looking into the sensor [img: hmfile_hash_b0c94df9.png] | `Link 4 Bar` [help: temperature_sensor_calibration] |
| Link 2.5, 4.0, 7.0 bar, metal case, 7 way | pins counted from the left as drawn. 5 V type: 1 +5V, 3 signal, 4 SG. 12 V type: 2 +12V, 3 signal, 4 SG. Never feed both. Loom: signal white, SG green, +12V red, +5V red/blue | [img: hmfile_hash_ab241aa1.png] |
| Link MAP5, MAP6.5 | A GND, B +5V, C signal [help: link_map_sensors] | `Link 5 Bar`: 0.5 V = 0, 4.361 V = 500 kPa. `Link 6.5 Bar`: 0.5 V = 0, 4.5 V = 689.476 kPa [help: temperature_sensor_calibration] |
| Variohm EuroSensor 5 bar | A 0 V, B 5 V, C signal | 0.5 V = 0 kPa, 4.5 V = 500 kPa [img: hmfile_hash_9f65ee29.jpg] |
| Variohm EuroSensor 8 bar | A 0 V, B 5 V, C signal | 0.5 V = 0 kPa, 4.5 V = 800 kPa [img: hmfile_hash_0397391a.jpg] |
| Delco | left to right in the photo: +5V, output, SG | [img: hmfile_hash_d4117361.png] |
| Subaru GC8 (1993), looking into sensor, point down | left SG, right +5V, lower signal. Sensor wires: signal white, +5V pink, ground green; loom: yellow/black, yellow/green, red/green | [img: hmfile_hash_e2c4de94.png] |

- The Variohm 5 bar and Link MAP5 both read "5 bar" but reach 500 kPa at different voltages (4.5 V and 4.361 V). The
  wrong calibration is about 3.6 % off at the top [assumed: calculated].
- The two old Link 4 bar housings have signal and ground on swapped pins.
- MAP readings are absolute. The EuroSensor drawings call the parts -1 +4 bar and -1 +7 bar, the same ranges
  in gauge terms [img: hmfile_hash_9f65ee29.jpg] [img: hmfile_hash_0397391a.jpg].

## 10. Pressure sensors

Any An Volt pin takes a 0 to 5 V sensor. Use the maker's supply voltage and ground it to Sensor Ground. Do not use an
air pressure sensor for fuel, oil or water [help: generic_pressure_sensor_wiring].

| Sensor | Pins | Scale | PCLink calibration |
| --- | --- | --- | --- |
| Link 10 bar | red **+12V**, yellow ground, white ground, brown signal; 1/8 BSP-t | 1 V = 0, **5 V = 1034 kPa (150 psi)** [img: hmfile_hash_dd1e3d92.png] | not named on the page |
| TI 150 psi, looking into sensor, latch up | left ground, right +5V, lower signal; 1/8 NPT [img: hmfile_hash_e1a0910a.png] | not given | not named on the page |
| Link 101-0184, Bosch 0 261 230 340 and 0 261 230 482 (pressure and temperature) | 2 pressure, 3 +5V, 4 SG, 5 temperature [img: hmfile_hash_e11b362a.png] | 0.5 V = 0, 4.5 V = 1000 kPa **relative** pressure; M10x1, 37.5 +/- 2.5 Nm [img: hmfile_hash_569bad4f.jpg] | `Bosch 10Bar 0 261 230 340` and `Bosch NTC 0 261 230 340` [help: combinedpresstemp] |
| Bosch 140 bar | 1 ground, 2 output, 3 +5V [img: hmfile_hash_62a2a634.png] | 0.5 V = 0, 4.5 V = 140 bar, described as absolute; M10x1, max 35 Nm [img: 140bar.jpg] | `Bosch 140Bar 0 261 545 053` [help: link140bar] |

- NTC of 0 261 230 340, ohms: -40 C 44864, 0 C 5784, 20 C 2480, 40 C 1167, 60 C 594, 80 C 323.4, 100 C 186.6,
  120 C 113.3, 140 C 71.9 [img: hmfile_hash_569bad4f.jpg]. Its temperature pin goes to An Temp, or An Volt with a
  pull-up; polarity is fixed because the ground pin is shared [assumed].
- The Link 10 bar sensor reaches 5 V at full scale, so an `Error High` below 5 V faults before 1034 kPa [assumed].
- TI plugs may need the wire pushed through the plug before crimping; inspect before crimping
  [help: ti_150psi_pressure_sensor]. The EuroSensor plug is the same [img: hmfile_hash_9f65ee29.jpg].

## 11. Lambda sensors

### Internal wideband controller

Fury has one controller, Voodoo Pro has two, some G5 plug-ins have one or more. Supported sensor: Bosch LSU 4.9
[help: onboard_wideband].

| LSU 4.9 pin | Wire | ECU pin [help: onboard_wideband] |
| --- | --- | --- |
| 1 | red | APE |
| 2 | yellow | IPE |
| 3 | white | HEATER (or "Heat") |
| 4 | grey | ignition switched +12 V, not the ECU |
| 5 | green | MES |
| 6 | black | RE |

- **Voodoo Pro: the heaters use Aux 13 (WB1) and Aux 14 (WB2)** [help: onboard_wideband], so those outputs are not
  free when the controllers are used.
- Mounting: never vertical, best within 60 degrees of horizontal; exhaust gas at the sensor not above about 730 to
  750 C, since the sensor regulates at 780 C; not so far away that it cannot heat; not where exhaust pressure is far
  from atmospheric, which shifts the reading. Do not leave an unheated sensor in the exhaust
  [help: onboard_wideband].
- `Lambda x Temperature` above 780 C with the sensor `Operating` means the gas overheats it [assumed].

### External controllers

A 0 to 5 V controller output goes to any An Volt pin, with a matching calibration; CAN is the alternative. Link
recommends CAN-Lambda when there is no internal controller [help: wide_band_oxygen_sensor]. On a CAN-Lambda,
error 16 `Heated Too Long` is typically a bad supply; the help's fix is a 22 uF capacitor across the supply at the
4 pin plug [help: lambda_wideband]. More: [lambda.md](lambda.md).

### Narrow band

| Wires | Connection [help: narrow_band_oxygen_sensor] |
| --- | --- |
| 1 | signal to An Volt |
| 2 | signal to An Volt, signal ground to Sensor Ground |
| 3 | signal to An Volt, heater to switched 12 V and to ground (or an Aux output) |
| 4 | as 3, plus signal ground to Sensor Ground |

Vendor pick: Bosch 0 258 003 070, white and white heater (18 W), black signal. The probe must pass 300 C before it
reads correctly. Suitable for closed loop at cruise, not for tuning [help: narrow_band_oxygen_sensor].

## 12. EGT thermocouples

**No G4X or G5 ECU accepts a thermocouple directly.** All need an external amplifier
[help: thermocouple_input_wiring]. The drawing on the same page shows `TC 1/2 +` and `TC 1/2 -` ECU pins
[img: thermocouple.png]; ignore it for these ECUs. TC values arrive by CAN [help: analog_inputs]. The manifold must be
earthed, through an earthed engine block [help: thermocouple_input_wiring].

## 13. Runtime values to log

| Value | Shows |
| --- | --- |
| `Trigger 1 Signal Status`, `Trigger 2 Signal Status` (log: `Trig1 Signal`, `Trig2 Signal`) | `Yes` or `No`: a signal is present [help: trigger_runtimes] |
| `Trigger 1 Error Counter` (log: `Trig1 Err Counter`) | may rise at the start of cranking; any later rise means setup, wiring or sensor [help: trigger_runtimes] |
| `5V Out`, `8V Out` | sensor supplies; a low value means wiring, sensor or ECU fault [help: ecu_status_runtimes] |
| `Battery Voltage` (log: `Batt Voltage`) | main supply into the ECU [help: analog_runtimes] |
| ANT1-4 and ANV1-16 voltage and status (log: `An Temp n`, `An Volt n`) | `Fault` = outside the Error Low and Error High limits [help: analog_runtimes] |
| `DI x Frequency`, `DI x Duty Cycle`, digital input status (log: `DI n Freq`, `DI n Duty`, `DI n`) | non-zero frequency only for PWM or frequency functions [help: digital_input_runtimes] |
| `Ethanol Sensor Status` | `Fault`, `Startup Lockout`, `Max DC Clamp` explain a frozen reading [help: digital_input_runtimes] |
| Lambda 1 and 2 `Status`, `Error`, `Temperature` | valid only in `Operating` [help: analog_runtimes] |

Fault codes tied to input wiring: every An Volt and An Temperature input has its own pair for above Error High and below
Error Low, for example 10 / 11 `An Volt 1` and 52 / 53 `An Temperature 4`; 57 MAP, 63 ECT, 64 IAT, 67 TPS signal
errors; 74 5 V supply [help: ecu_fault_codes]. All codes: [fault-codes.md](fault-codes.md), the pairs in section 5.

## 14. Flaws to look for

- Base timing drifts with speed, or trigger errors grow with speed, on a reluctor: swapped wires (section 2).
- Optical or Hall trigger shows no signal: pull-up off, or a supply taken from an 8 V pin the ECU does not have.
- Several analog readings shift together when a pump or fan starts: Sensor Ground tied to the block (section 1).
- All 5 V sensors wrong at once with `5V Out` low: one shorted sensor or wire loads the shared supply [assumed].
- Temperature plausible when hot but wrong when cold, or the reverse: `External Pull-up resistor` or the An Temp
  pull-up does not match the hardware [assumed].
- GT101 used for crank position; wheel speed or ethanol sensor assigned to an ADIO pin; VVT cam sensor on DI 5 or up.
- MAP slow or damped: long or shared hose, or taken from one runner.
- MAP correct at key-on but wrong under boost: wrong sensor family in section 9.
- Fuel or oil pressure offset by about 100 kPa: a relative sensor read as absolute, or the reverse [assumed].
- Aux 13 or 14 assigned to another job on a Voodoo Pro with internal wideband.

## 15. Contradictions in the help

- **Ethanol edge.** The wiring page wants Falling for Siemens and Continental, Rising for Link
  [help: ethanol_content_sensor_wiring]. The setup page says G4X and G5 typically need Rising [help: e85_sensor]. A
  wrong edge swaps high and low time, so the frequency (content) stays right and the pulse width (fuel temperature)
  is wrong [assumed]. Test: compare `Ethanol Temperature` with a known fuel temperature and keep the edge that fits.
- **DI 1 to 4 for VVT.** The page restricts VVT to DI 1 to 4, then says any digital input and output combination can
  be used [help: digital_input_wiring]. Read it as any pairing within DI 1 to 4 [assumed].
- **Thermocouple** drawing against its own note (section 12).
- **LS1 supply.** The drawing uses +8V [img: hmfile_hash_f815cba8.png], which most current wire-in ECUs lack.

## 16. Not documented

- In the help: trigger pull-up value and voltage, input impedance, voltage limits of trigger and digital inputs, and
  the current limit of `+5V Out` and `+8V Out`. Vendor web figures for some of these on the Neo and Pro V2 are in
  [hardware.md](hardware.md). Measure the open pin voltage with the pull-up on for the rest.
- Sensor pinouts for engines not in section 3; see [engines.md](engines.md) for settings only.
- Connector views for several drawings in section 3. Confirm by continuity to the sensor.

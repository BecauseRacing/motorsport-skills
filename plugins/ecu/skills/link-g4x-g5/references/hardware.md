# Link G4X and G5: hardware

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Models
- 2. Input and output counts
- 3. What each model has built in
- 4. Output current limits and pull-ups
- 5. Which pin can do which job
- 6. Flywheel diodes, pull-ups on injector pins, back-feeding
- 7. Supply pins
- 8. Supply schemes and `ECU Hold Power`
- 9. Grounds and sensor supplies
- 10. Communication and LEDs
- 11. Placement
- 12. Contradictions in the sources
- 13. Runtime values to log
- 14. Flaws to look for
- 15. Not documented

Pins: [pinouts.md](pinouts.md), [pinouts-2.md](pinouts-2.md). Sensor inputs: [sensors.md](sensors.md). Output functions:
[outputs.md](outputs.md). Load wiring: [wiring-outputs.md](wiring-outputs.md). Plug-in ECUs: [plugins.md](plugins.md).

## 1. Models

| Family | Wire-in models | Firmware line |
| --- | --- | --- |
| G4X | Atom X, Monsoon X, Storm X, Fury X, Xtreme X | 6.x |
| G5 | Voodoo Pro, Voodoo Pro V2, Voodoo Neo 4, Voodoo Neo 6 | 7.x |

Sources [help: wiring_information, ecu_firmware_version_information]. The help prints the G4X names without the X; the
quick start guides add it for some models [pdf: atomx-quickstart-guide p3]. Plug-in ECUs:

- G4X plug-ins have their own limits; the help also speaks of a "G4X Topboard" [help: ecu_status_runtimes].
- "G5 Core plug-in ECUs" are listed apart from the Voodoo models [help: output_limitations].
- The Toyota GT86 / Subaru BRZ plug-in is a G5 file type (`.pcl5`) [pclink: Sample Maps], but in every output table of
  the help it follows the **G4X** row [help: output_limitations].

First firmware for each G5 model [help: ecu_firmware_version_information]:

| Model | From |
| --- | --- |
| Voodoo Pro | G5 7.1.370 (6-09-23) |
| Voodoo Neo 4, Neo 6 | G5 7.6.5 (24-07-25) |
| Voodoo Pro V2 | G5 7.8.2 (29-04-26) |

ECUs are shipped locked. A locked ECU can be configured but does not read engine RPM and does not run the engine until
an unlock code is entered [pdf: atomx-quickstart-guide p4; pdf: g5-voodoo-pro-quickstart-guide p2].

## 2. Input and output counts

Counted from the header drawings ([pinouts-2.md](pinouts-2.md) gives each pin). "+n" = shares a pin with another function.

| Model | Inj | Ign | Aux | ADIO | An Volt | Temp | DI | Knock | Trig |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Atom X | 4 | 4 | 4 | - | 3 | 2 | 2 | 1 (V3.0+) | 2 |
| Monsoon X | 4 | 4 | 6 | - | 4 | 2 | 3 +1 | +1 (V3.0+) | 2 |
| Storm X | 8 | 8 | 8 | - | 8 | 3 | 8 | 2 | 2 |
| Fury X | 8 | 6 | 10 | - | 9 | 4 | 8 +2 | 2 | 2 |
| Xtreme X | 8 | 8 | 10 | - | 11 | 4 | 8 +2 | 2 | 2 |
| Voodoo Neo 4 | 8 | 6 | 8 +4 | 6 | 3 | 4 | 6 +4 | 2 | 2 |
| Voodoo Neo 6 | 8 +4 | 8 | 6 | 6 | 3 | 4 | 6 +4 | 2 | 2 |
| Voodoo Pro | 12 +4 | 8 +4 | 12 +2 | - | 14 | 4 | 10 | 2 | 2 |
| Voodoo Pro V2 | 12 +4 | 8 +4 | 4 +2 | 8 | 14 | 4 | 10 | 2 | 2 |

What the "+n" pins share: Monsoon `DI 4` with knock; Fury and Xtreme `DI 9`, `DI 10` with CAN 2; Neo 4 `Aux 7-10` with
`DI 7-10`; Neo 6 `Inj 9-12` with `DI 7-10`; Voodoo Pro and Pro V2 `Inj 13-16` with `Ign 9-12`, and two Aux with the
wideband heaters. The full list is in [pinouts.md](pinouts.md).

The help says "up to eleven" digital inputs [help: digital-inputs]; no wire-in header shows more than ten.

## 3. What each model has built in

| Feature | Models |
| --- | --- |
| Internal wideband controller, Bosch LSU 4.9 | Fury X: one. Voodoo Pro: two [help: lambda_wideband]. Neo 4 and Neo 6: pins for one. Voodoo Pro V2: pins for two [img: hmfile_hash_c001f6f0.jpg, hmfile_hash_a4744dc4.jpg, hmfile_hash_42985d36.png] |
| Internal MAP sensor | Monsoon X: 7 bar from serial number 106244, 4 bar before [help: analog_inputs]. The other wire-in ECUs need an external one [help: map_sensor_location]; the Neo and Pro V2 specification pages list none [web: kb-g5-neo-specification, kb-g5-pro-v2-specification] |
| Barometric sensor | "Most" ECUs, source option `Internal` [help: analog_inputs] |
| Accelerometer, 3 axes | All G5; G4X except Atom, Monsoon and Storm [help: accelerometer] |
| Internal H-bridge | Fury X, Xtreme X: one. All Voodoo: two [help: output_limitations]. Storm X: see section 12 |
| `Ign Sw` pin and internal hold power | All G5 wire-in (pin A6) [help: ecu_a_loom_compatibility]; the help describes the internal relay for the Voodoo Pro [help: ecu_hold_power] |
| +8 V sensor supply | Storm X, Fury X, Xtreme X only [help: 8v_out, ecu_a_loom_compatibility] |
| Knock control | Not on Atom and Monsoon before hardware version 3.0 [help: knock_control] |
| Analog trigger scope | Atom and Monsoon before V3.0 have a digital scope only [help: trigger_scope] |
| Traction control | Not on Atom, Monsoon, Storm [help: traction_control] |
| Nitrous control | Added to Storm X, Xtreme X, Fury X in 6.26.11 [help: ecu_firmware_version_information] |
| Direct injection modes | G5 only; no G4X ECU [help: output_limitations] |
| Stepper motor control | Not on Atom and Monsoon [help: output_limitations] |
| Thermocouple input | None. Every G4X and G5 needs an external amplifier [help: thermocouple_input_wiring] |
| Wi-Fi | "Most" G5 ECUs; client mode only on the Voodoo Pro [help: wifi] |
| GPS receiver | "Most" G5 ECUs, own SMA aerial connector [help: gps_settings] |
| Ethernet | Neo 4, Neo 6, Voodoo Pro V2 and G5 Core plug-ins [help: ecu_fault_codes] |
| Runs its electronics from USB | Neo 4, Neo 6, Voodoo Pro V2, G5 Core plug-ins [help: ecu_status_runtimes] |

**Electronic throttle on G4X:** Monsoon and Storm need an external controller; Xtreme and Fury can use the internal
bridge or an external one [help: e-throttle]. Two throttles: Xtreme and Fury need one external H-bridge, Storm needs two
(from 6.20.15) [help: ecu_firmware_version_information]. Settings: [ethrottle.md](ethrottle.md).

**Cylinder count against drives:** direct spark on 5, 6 and 8 cylinders is not available on Atom and Monsoon; direct
spark on 10 and 12 cylinders is given only for the Voodoo Pro, which has 12 ignition drives [help: ignition_drives]. The
engine configuration page puts the Voodoo Pro V2 in the same column [help: engine_configuration].

## 4. Output current limits and pull-ups

**G4X** [help: auxiliary_current, ignition_current, injection_current]

| Output | Low side | High side | Pull-up |
| --- | --- | --- | --- |
| `Aux 1`-`Aux 8` | 2 A | `Aux 5-8` 0.5 A, not on Monsoon | 1.5 kOhm to battery voltage |
| `Aux 9`, `Aux 10` | 4 A push-pull | 4 A push-pull | |
| `Ign` | 2 A | 20 mA at 5 V | none in auxiliary use [help: output_limitations] |
| `Inj` | 5 A, unprotected | - | none in auxiliary use [help: output_limitations] |

**G5** [help: auxiliary_current]

| Model | Output | Limit | Pull-up |
| --- | --- | --- | --- |
| Voodoo Pro | `Aux 1-8` | 2 A low side; `Aux 5-8` also 0.5 A high side | 1.5 kOhm to battery |
| Voodoo Pro | `Aux 9/10`, `Aux 11/12` | 4 A push-pull | |
| Neo 4, Neo 6 | `Aux 1-2`, `ADIO 1-6` as output | 5 A low side | 1.5 kOhm to battery |
| Neo 4, Neo 6 | `Aux 3/4`, `Aux 5/6` | push-pull 10 A maximum, 3 A nominal continuous | |
| Neo 4 | `Aux 7-12` | 5 A low side | **100 Ohm to 8 V** |
| Voodoo Pro V2 | `ADIO 1-8` as output | 5 A low side; `ADIO 5-8` also 0.5 A high side | 1.5 kOhm to battery |
| Voodoo Pro V2 | `Aux 1/2`, `Aux 3/4` | push-pull 10 A maximum, 3 A nominal continuous | |
| Voodoo Pro V2 | `Aux 5`, `Aux 6` | 5 A low side | 1.5 kOhm to battery |
| G5 Core plug-ins | `Aux 1-8`, `Aux 13-14` | 5 A low side; `Aux 5-8` 0.5 A high side on some | 1.5 kOhm to battery |
| G5 Core plug-ins | `Aux 9/10`, `Aux 11/12` | push-pull 10 A maximum, 3 A nominal continuous | |
| G5 Core plug-ins | `Aux 15-16` | 5 A low side | 100 Ohm to 8 V |
| All G5 | `Ign` | 2 A low side, 20 mA at 5 V high; 5 A on Neo 6 `Ign 7-8` and Voodoo Pro `Ign 9-12` [help: ignition_current]; Neo, Pro V2: section 12 | |
| All G5 | `Inj` | 5 A, unprotected [help: injection_current] | |

- Minimum resistance of a load wired straight to a pin: above 7 Ohm for a 2 A pin, about 3 Ohm for a 5 A pin; below that,
  a relay [help: auxiliary_output_wiring]. For the 0.5 A high side drivers: above 30 Ohm
  [help: wiring_auxiliary_outputs].
- +12 V must not be connected directly to an auxiliary or injector output [help: auxiliary_output_wiring,
  fuel_injector_drives].
- Injectors below 6 Ohm need ballast resistors; the drives are saturated only [help: fuel_injector_drives].
- The Neo 4 100 Ohm pull-up to 8 V gives a stronger high level, but only 8 V, not battery voltage. It suits logic level
  inputs such as igniters or a driver module [assumed: from the values above].

**Other G5 figures**, from the vendor's specification pages and installer tables (conflicts: section 12):

- `+5V Out` of Neo 4, Neo 6, Pro V2: 400 mA continuous [web: kb-g5-neo4-io-table, kb-g5-neo6-io-table, kb-g5-pro-v2-io-table].
- B5 feeding both H-bridges on the same three: 12 A continuous [web: kb-g5-neo4-io-table, kb-g5-neo6-io-table, kb-g5-pro-v2-io-table].
- Neo and Pro V2 pull-ups, configurable, to battery voltage: `DI` 4.7 kOhm, `ADIO` 1.5 kOhm. Trigger and `DI`
  inputs are rated +/-60 V RMS [web: kb-g5-neo-specification, kb-g5-pro-v2-specification].
- CAN 2 of these three has an internal 120 Ohm terminator [web: kb-g5-neo4-io-table, kb-g5-neo6-io-table, kb-g5-pro-v2-io-table].

## 5. Which pin can do which job

All rows from one page [help: output_limitations].

| Job | G4X Atom, Monsoon | G4X Storm, Fury, Xtreme | Voodoo Pro | Neo 4 | Neo 6 | Pro V2 |
| --- | --- | --- | --- | --- | --- | --- |
| High side driver | none | `Aux 5-8` | `Aux 5-8` | none | none | `ADIO 5-8` |
| Internal H-bridge | none | `Aux 9/10` | `Aux 9/10`, `11/12` | `Aux 3/4`, `5/6` | `Aux 3/4`, `5/6` | `Aux 1/2`, `3/4` |
| Pair for an external H-bridge | `Aux 1/2`, `3/4` | `Aux 1/2`, `3/4` | `Aux 1/2`, `3/4` | `Aux 1/2`, `ADIO 1/2` | `Aux 1/2`, `ADIO 1/2` | `ADIO 1/2`, `3/4` |
| Three wire idle solenoid | `Aux 1/2`, `3/4` | `Aux 1/2`, `3/4` | `Aux 1/2`, `3/4` | `Aux 1/2`, `ADIO 1/2` | `Aux 1/2`, `ADIO 1/2` | `ADIO 1/2`, `3/4` |
| 6 wire stepper | none | `Aux 5-8` | `Aux 5-8` | `Aux 7-10` | `Inj 9-12` | `ADIO 5-8` |
| 4 wire stepper | none | `Aux 5-8` | `Aux 5-8` | **none** | **none** | `ADIO 5-8` |
| TGV motor | none | `Aux 7/8` | `Aux 7/8` | none | none | `ADIO 7/8` |

- The H-bridge row for Atom and Monsoon: the help gives `Aux 9/10` for "All G4X ECUs", but these two have no such pins
  ([pinouts.md](pinouts.md)). The Storm X header has none either (section 12).
- H-bridge pins are only ever driven high or low; they never float [help: output_limitations]. The help also counts
  them as high side capable (they can supply 12 V): `Aux 9/10` (and `11/12`), Neo `Aux 3-6`, Pro V2 `Aux 1-4`.
- Low side switching works on any `Aux`, `Ign`, `Inj`, virtual aux and CAN aux.
- `Synchronous Output` works on any `Inj` or `Ign`, on Neo 4 `Aux 7-10` and on G5 Core `Aux 15`, `Aux 16`.
- External e-throttle on `ADIO 1/2` of the Neo came with G5 7.7.2 [help: ecu_firmware_version_information].
- High side on a plug-in: not all have the driver chip, and some invert certain outputs; read the plug-in's own page.

**PWM capable pins** (CAN Aux 1-16 on every model):

| ECU | Aux | Inj and Ign | ADIO |
| --- | --- | --- | --- |
| All G4X, GT86/BRZ plug-in | 1-10 | `Inj 1-8`, `Ign 1-8` | - |
| Voodoo Pro | 1-14 | `Inj 1-12`, `Ign 1-8`, `Ign 9-12/Inj 13-16` | - |
| Neo 4 | 1-12 | `Inj 1-8`, `Ign 1-6` | 1-6 |
| Neo 6 | 1-6 | `Inj 1-12`, `Ign 1-8` | 1-6 |
| Voodoo Pro V2 | 1-6 | `Inj 1-12`, `Ign 1-8`, `Ign 9-12/Inj 13-16` | 1-8 |
| G5 Core plug-ins | 1-16 | `Inj 1-8`, `Ign 1-8` | - |

The ranges are upper limits: a model only has the pins on its header. On the Voodoo Pro V2, `ADIO 5-8` high side is
switched only, not PWM [pdf: g5-voodoo-pro-v2-quickstart-guide p3].

## 6. Flywheel diodes, pull-ups on injector pins, back-feeding

Internal flywheel diode when the pin is used as an auxiliary output [help: output_limitations]:

| ECU | `Inj 1-8` | `Inj 9-12` | `Ign 1-4` | `Ign 5-6` | `Ign 7-8` | `Ign 9-12/Inj 13-16` |
| --- | --- | --- | --- | --- | --- | --- |
| All G4X, GT86/BRZ | no | - | no | no | no | - |
| Voodoo Pro | no | no | no | no | no | **yes** |
| Neo 4 | no | - | no | **yes** | - | - |
| Neo 6 | no | **yes** | no | **yes** | **yes** | - |
| Voodoo Pro V2 | no | **yes** | no | no | no | **yes** |
| G5 Core plug-ins | no | - | no | **yes** | **yes** | - |

- `Aux` pins, and `ADIO` pins used as outputs, are flywheeled [help: auxiliary_current]. A PWM solenoid on a pin with
  "no" needs an external flywheel diode [help: output_limitations].
- **Why the diode matters for power-down:** a relay or solenoid fed from constant battery on a flywheeled pin feeds
  current back through the diode into the ECU supply when the key is off. The signs are an ECU that stays alive, relays
  that chatter, fans that start at key off and a flat battery. Feed such loads from the switched relay, or put them on
  an `Ign` or `Inj` pin without a diode [help: wiring_auxiliary_outputs]. On the G5 pins marked **yes**, that
  second way out does not work [assumed: follows from the diode].
- Direct injection drive mode "Inversed with pullup": internal pull-up on `Inj 1-8` of all Voodoo and G5 Core, `Inj 9-12` of
  Voodoo Pro, Neo 6 and Pro V2, and `Ign 9-12/Inj 13-16` of Voodoo Pro and Pro V2. On the GT86/BRZ plug-in, `Inj 1-4`
  are set by jumpers and `Inj 5-8` have none [help: output_limitations].

## 7. Supply pins

**G4X, +14V (A5)** [help: 14v_in]
- The ECU is alive whenever this pin has voltage, so it must switch off with the main relay or ignition, together with
  the supply of every load on an auxiliary output.
- It is the return path of the flywheel current and feeds the high side of `Aux 5-8`.
- It must stay above **7 V**, cranking included; a deeper dip resets the ECU and stops the engine.

**G4X, +14V Aux 9/10 (B5, Fury X and Xtreme X)** [help: 14v_in]
- Feeds the `Aux 9` and `Aux 10` drivers and all their high side current.
- Without an electronic throttle: same supply as A5. With one: through the e-throttle relay.
- It must be powered for the self diagnostics and these two drivers to work. Fault code 71 sets at 7.0 V or less for
  longer than the fault delay time [help: ecu_fault_codes].

**G5** [help: 14v_in]
- A5 (+14V) may be constant or switched; an internal circuit disconnects it according to `Ign Sw`.
- A6 (`Ign Sw`) must have a **switched** supply. The Voodoo Pro does not start without it
  [help: ecu_a_loom_compatibility]. On a constant supply the ECU does not power down [pdf: neo4-quickstart-guide p5].
- B5 (`+14V E-Throttle`, `V E-throttle`) feeds the H-bridges. It may be constant, switched or relay fed, because the
  ECU has an internal disconnect. Without it the bridge outputs do not work:
  `Aux 3/4` and `5/6` on the Neo [pdf: neo4-quickstart-guide p5], `Aux 1/2` and `3/4` on the Pro V2
  [pdf: g5-voodoo-pro-v2-quickstart-guide p3].

**Injector and coil supply:** take it from the same source as A5, so the ECU measures the voltage the injectors and
coils get; dead time and dwell corrections depend on it [help: power_supplies, fuel_injector_drives].

## 8. Supply schemes and `ECU Hold Power`

| Scheme | For | How |
| --- | --- | --- |
| G5 scheme 1 | New G5 installation, also e-throttle and stepper idle | A5 and B5 constant through 10 A fuses, A6 from the ignition switch, one relay for injectors, coils, 12 V sensors and solenoids [img: hmfile_hash_6718ffea.png] |
| G5 scheme 2 | Adapter loom on factory relays | A5 through the factory EFI relay driven by `Aux (x)`, B5 through the factory e-throttle relay driven by `Aux (y)` [img: hmfile_hash_a26195a7.png] |
| G5 scheme 3 | G5 on an existing G4, G4+ or G4X loom | A5 and B5 from the main relay, new wire from switched +12 V to A6. **No hold power** [img: hmfile_hash_fef176e6.png] |
| G4X scheme 1 | Most G4X installations | A5 and B5 from the main relay driven by the ignition switch. No hold power [img: hmfile_hash_b7bada5b.png] |
| G4X scheme 2 | Hold power, relay coil held by an Aux | Ignition switch to a `DI` and through a 1N4007 diode to A5; main and ignition relay coils pulled down by the `ECU Hold Power` aux [img: hmfile_hash_d482d18c.png] |
| G4X scheme 3 | Same, simpler | Main relay coil fed from battery, so the output **must be an `Ign` or `Inj`** drive [img: hmfile_hash_dc304df6.png] |

Settings that go with the G5 schemes [help: power_supplies]:

| Case | Ignition switch source | ECU Hold Power output | E-throttle relay output |
| --- | --- | --- | --- |
| Scheme 1, common | `Internal` | `OFF` | |
| Scheme 1, e-throttle | `Internal` | | `Internal` |
| Scheme 1, stepper idle | `Internal` | `Internal` | |
| Scheme 2 | `Internal` | `Aux (x)` | `Aux (y)` |
| Scheme 3 | `Internal` | | |

If a factory relay in scheme 2 needs a high side drive, use `Aux 5-8` on the Voodoo Pro or `ADIO 5-8` on the Pro V2; the Neo
models have no high side hardware on these pins [help: power_supplies].

**When `ECU Hold Power` keeps the ECU alive** [help: ecu_hold_power]: the function has an output, and the ignition switch
input is on; or it is off and the engine still turns, the idle stepper is resetting (set to reset at key off), a key-off
function is finishing, or `Keep Alive Time` has not run out.

- `Keep Alive Time` counts from when the engine has stopped. Zero = no timed delay.
- `Kill Until Stalled` = No: fuel and spark come back if the key is turned on again while the engine still turns. Yes:
  only after RPM reaches zero. Yes is needed with a momentary ignition button.
- Status: `OFF` not used; `Inactive` used, key on; `Active` key off, shutdown running.
- The ignition switch input also kills the engine when `Inactive`; see [sensors.md](sensors.md).

Fuses in the drawings: 10 A for A5 and B5, 20 A for the relay that feeds coils and solenoids, 20 A for the fuel pump
[img: hmfile_hash_6718ffea.png]. They are the vendor's example, not a load calculation.

## 9. Grounds and sensor supplies

- **Power ground** (A25, A34, B25, B34, E7, E21): separate wires, not joined at the ECU, to one star point on the block or
  head [help: power_ground; img: hmfile_hash_6718ffea.png]. The drawings add that not all grounds may be needed; size by the
  total low side and half bridge load.
- **Sensor ground** (A24, B22, `Gnd Out`): all sensors with a ground wire. Not to be tied to the block or any other ground,
  because load current then flows through it and shifts readings [help: sensor_ground].
- **Shield ground** (A7, B17): shield of the trigger and similar cables, open at the sensor end
  [help: trigger_inputs_wiring].
- **+5V out** (A32): regulated, over current protected (400 mA on Neo and Pro V2, section 4). Not to be joined to
  another +5 V [help: 5v_out].
- **+8V out** (A6 on Storm, Fury, Xtreme): for Hall and optical crank sensors only; some of those need 5 V and are damaged
  by 8 V [help: 8v_out].
- Supply faults: code 74 `Analog 5V Supply Error`, normal range about 4.9 to 5.1 V; code 72 (116 for the second throttle)
  sets at 4.9 V or less for longer than the fault delay time and shuts the e-throttle down until a power cycle
  [help: ecu_fault_codes].

## 10. Communication and LEDs

| Model | Connection to PCLink |
| --- | --- |
| G4X wire-in | USB [pdf: xtremex-quickstart-guide p6] |
| Voodoo Pro | USB-C, Wi-Fi [pdf: g5-voodoo-pro-quickstart-guide p2, p4] |
| Neo 4, Neo 6, Voodoo Pro V2 | USB-C, Ethernet, Wi-Fi [pdf: neo4-quickstart-guide p2; pdf: g5-voodoo-pro-v2-quickstart-guide p2] |

- Wi-Fi is off by default and must be set up over USB, then stored and power cycled. Its settings are not part of the
  tune file. Firmware cannot be updated over Wi-Fi [help: wifi].
- Two serial ports are set with `Serial Port 1 Mode` and `Serial Port 2 Mode`; normally `PCLink Serial` and `Off`
  [help: engine_configuration].
- G4X and G5 ECUs contain a CAN terminating resistor, so they belong at an end of the bus [help: can_bus_wiring].
  Bus setup: [can.md](can.md). Network and GPS settings: [network-gps.md](network-gps.md).
- CAN 1 of Neo 4, Neo 6 and Pro V2 has a +14 V output, 3 A continuous [pdf: neo6-quickstart-guide-2025-06 p5]
  (3.6 A on the specification pages, section 12).

**LEDs.** G4X wire-in: one LED, flashes fault codes by the `Long Tens` method. G5: three LEDs [help: ecu_fault_codes].

| LED 1 (far left), all G5 | Meaning |
| --- | --- |
| Solid blue | Powered, no faults |
| Flashing blue | Fault codes, long tens |
| Flashing red | No link between communication board and ECU; normal during a firmware update, otherwise update again |
| Solid red | Communication board or ECU in boot mode |

| LED 2 (middle) | Neo 4, Neo 6, Pro V2, G5 Core | Voodoo Pro, comms firmware 1.5.xx or newer |
| --- | --- | --- |
| Off | No USB, no Ethernet, Wi-Fi off | No USB, Wi-Fi off |
| Solid blue | USB plugged in | USB plugged in |
| Solid purple | Ethernet plugged in | - |
| Solid white | Wi-Fi on | Wi-Fi on, access point |
| Solid orange | - | Wi-Fi client, joined to the network |
| Changing colours | More than one way available | More than one way available |
| Solid green | PCLink connected | PCLink connected |

| LED 3 (far right) | GPS off | GPS enabled | GPS locked | GPS error |
| --- | --- | --- | --- | --- |
| ECU logging off | off | flashing blue | solid blue | flashing purple |
| ECU logging armed | flashing green | flashing white | alternating blue/white | flashing purple |
| ECU logging running | solid green | alternating green/white | solid white | flashing purple |
| ECU logging error | flashing yellow | flashing yellow | flashing yellow | flashing red |

The Wi-Fi page still describes the older Voodoo Pro codes (flashing green, solid blue) [help: wifi]; the fault code page
gives those for comms firmware before 1.5.xx [help: ecu_fault_codes].

## 11. Placement

- ECU in the cabin, away from heat, water and ignition parts; in a boat near the engine but not on it. Short main loom, long
  tuning cable. Rubber mounting. No holes in the case [help: ecu_location].
- Neo and Pro V2: M5 bolts, 3 Nm; the threads inside the through-holes are not for mounting
  [pdf: neo4-quickstart-guide p4; pdf: g5-voodoo-pro-v2-quickstart-guide p4].
- Recommended internal temperature: -20 to 70 degrees C, shown as `ECU Temperature` [help: ecu_status_runtimes].
- Igniters near the coils on the chassis, never on or beside the ECU [help: ignition_component_placement].
- MAP sensor near the engine, not on it, higher than the manifold so that water does not collect in the hose
  [help: map_sensor_location].

## 12. Contradictions in the sources

| Subject | One source | Other source | Use |
| --- | --- | --- | --- |
| Storm X `Aux 9/10` | Listed with push-pull `Aux 9/10` [help: auxiliary_current, output_limitations] | Header has no such pins and no H-bridge supply [img: hmfile_hash_e5795e70.png]; guide lists `Aux 1-8` only [pdf: stormx-quickstart-guide-2020-02-05 p3]; needs an external throttle controller [help: e-throttle] | No `Aux 9/10` on Storm X |
| Spare injector outputs, Atom X and Monsoon X | Any injection output can switch low side [help: output_limitations] | "Spare Injection Channels unavailable for switching" [pdf: atomx-quickstart-guide p2; pdf: monsoonx-quickstart-guide p2] | Open: look whether PCLink offers `Inj` as an output on that ECU |
| Diodes on `Ign` outputs | "Fly-wheeled" [help: ignition_current] | Table says no diode on most [help: output_limitations, wiring_auxiliary_outputs] | See next row |
| Neo and Pro V2 `Ign` | 2 A, no pull-up as aux; diode only Neo 4 `5-6`, Neo 6 `5-8`, Pro V2 `9-12`; 5 A only Neo 6 `7-8` [help: ignition_current, output_limitations] | All `Ign`: 5 A continuous, 100 Ohm to 8 V, flywheeled [web: kb-g5-neo-specification, kb-g5-pro-v2-specification] | Unresolved: load for 2 A, fit an external diode, do not hot-feed [assumed] |
| Pro V2 `ADIO 5-8` high side | 0.5 A [help: auxiliary_current] | 2 A continuous [web: kb-g5-pro-v2-io-table, kb-g5-pro-v2-specification] | 0.5 A until confirmed [assumed] |
| Pro V2 `Inj 9-12` diode | Has one [help: output_limitations] | `Injection 1-12` have none [web: kb-g5-pro-v2-specification] | Fit an external diode [assumed] |
| Pro V2 `Inj 13-16` as aux | No pull-up [help: output_limitations] | 100 Ohm to 8 V [web: kb-g5-pro-v2-specification] | Measure the pin |
| CAN 1 power output | 3 A [pdf: neo4-quickstart-guide p5] | 3.6 A [web: kb-g5-neo-specification, kb-g5-pro-v2-specification] | Plan for 3 A |
| Voodoo Pro B5 | Constant, switched or relay [help: 14v_in] | From an external relay [web: kb-g5-pro-v1-pinouts] | Relay satisfies both [assumed] |
| Voodoo Pro `Aux` load | 2 A [help: auxiliary_current] | Scheme 1 example says "<3A" for a direct load [img: hmfile_hash_6718ffea.png] | 2 A |
| High side pins | "Only Auxiliary Outputs 5 to 8" [help: wiring_auxiliary_outputs] | Pro V2 uses `ADIO 5-8`, Neo has none [help: output_limitations] | Section 5 |
| Pull-ups of the Storm X temperature inputs | Fixed 1 kOhm [help: analog_pin_settings] | Temp 1 and 2 selectable, Temp 3 fixed [pdf: stormx-quickstart-guide-2020-02-05 p2] | Look for the lock symbol in PCLink |

## 13. Runtime values to log

Names as on the help page [help: ecu_status_runtimes, 14v_in]; the display file has other spellings for some, such as
`Batt Voltage`, `Analog Out Supply`, `8V External Supply`, `12V Internal Supply` [pclink: DefaultParameterConfig.rtcr].

| Name | Shows |
| --- | --- |
| `Battery Voltage` (log: `Batt Voltage`) | Voltage at the main supply pin [help: analog_runtimes] |
| `5V Out`, `5V Analog Supply` | Sensor supply voltage, and its status `OK` or `ERROR` |
| `8V Out` | Only where the ECU has the output |
| `Internal H-Bridge Supply` | Voltage at B5; called `Aux 9/10 Supply` on the supply page and in logs |
| `Internal H-Bridge 1 Status`, `Internal H-Bridge 1 Fault` | `OK`, `ERROR`, and the cause: open load, short, over-current, temperature |
| `Ignition Power` | `OFF` = powered by USB only, `ON` = by the main pins. Only on Neo 4, Neo 6, Pro V2, G5 Core |
| `ECU Hold Power` | `OFF`, `Inactive`, `Active` |
| `ECU Temperature` | Internal temperature |

Which bridge is which: Internal H-Bridge 1 / 2 is `Aux 9/10` / `11/12` on Voodoo Pro and G5 Core, `Aux 3/4` / `5/6` on Neo,
`Aux 1/2` / `3/4` on Pro V2; on G4X there is only bridge 1, `Aux 9/10` [help: ecu_status_runtimes].

## 14. Flaws to look for

- All voltages zero and all outputs `Off` in a log or screenshot of a Neo or Pro V2: with `Ignition Power` = `OFF` the ECU
  runs from USB and these values are blanked [help: ecu_status_runtimes]. It is not a sensor fault.
- Engine cuts or restarts during cranking on G4X with `Battery Voltage` near 7 V: supply reset (section 7).
- E-throttle dead with code 71: B5 has no supply or a blown fuse.
- A 4 wire idle stepper planned on a Neo 4 or Neo 6: not possible (section 5).
- A high side solenoid planned on a Neo: it has no high side driver; only the bridge pins `Aux 3-6` can supply 12 V.
- PWM boost or idle solenoid on `Inj` or `Ign` without an external diode on a pin marked "no" in section 6.
- G4X scheme 3 wired to an `Aux`: the relay coil is on constant battery, so the diode feeds back and the ECU does not
  switch off.
- `ECU Hold Power` expected on a G5 wired by scheme 3.
- Injectors fed from another source than A5: the voltage used for dead time is not the voltage at the injector.
- Load above 3 A continuous on an H-bridge rated "10 A maximum" (Neo, Pro V2, G5 Core).

## 15. Not documented

- Total current of all outputs together, the limit of +8V out, and of +5V out on G4X and Voodoo Pro.
- Current limits of Voodoo Pro `Aux 13`, `Aux 14`: the current table stops at `Aux 12` [help: auxiliary_current].
- Which `Ign` figures are right for Neo and Pro V2 (section 12). The help gives no 5 A for Neo 4 `Ign 5-6` or Pro V2
  `Ign 9-12`; the specification pages give 5 A to every `Ign`.
- Maximum supply voltage, and the G5 brown-out voltage; the 7 V figure stands in the G4X part of the page [help: 14v_in].
- PWM frequency limits per pin type in the pages read here; see [outputs.md](outputs.md).

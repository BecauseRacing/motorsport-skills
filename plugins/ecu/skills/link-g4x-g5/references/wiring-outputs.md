# Link G4X and G5: output wiring

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Which pin can do which job
- 2. Current limits, pull-ups and flywheel diodes
- 3. How to wire a load
- 4. Back-feeding
- 5. H-bridges and electronic throttle power
- 6. Two and three wire idle valves
- 7. Stepper motors
- 8. VVT and VTEC solenoids
- 9. Tacho
- 10. Fuel pump controller example: Toyota 1JZ-GE
- 11. Runtime values to log
- 12. Flaws to look for
- 13. Contradictions in the help
- 14. Not documented

Injectors, ignition, rotary, CAN, OBD-II, boost and fuel plumbing: [wiring-outputs-2.md](wiring-outputs-2.md).
Pin settings and functions: [outputs.md](outputs.md), [outputs-functions.md](outputs-functions.md). Throttle body pins:
[wiring-2.md](wiring-2.md). Power supply schemes: [hardware.md](hardware.md).

"GT86" below means the Toyota GT86/Subaru BRZ plug-in, which the help groups with the G4X models for its pins. "Core"
means the G5 Core plug-in ECUs. Plug-ins may lack the high side chip or invert some outputs in hardware, so their own
pinout page wins [help: auxiliary_output_wiring]; see [plugin-pinouts.md](plugin-pinouts.md).

## 1. Which pin can do which job

Low side switching works on every Aux, Ign, Inj, Virtual Aux and CAN Aux output [help: auxiliary_output_wiring].
Unused ignition and injection drives can be used as Aux outputs [help: auxiliary_output_wiring].

| ECU | Low current high side | Internal H-bridge | External H-bridge control | 3 wire solenoid pairs | TGV |
| --- | --- | --- | --- | --- | --- |
| G4X Atom, Monsoon | none | see section 13 | Aux 1/2, 3/4 | Aux 1/2, 3/4 | none |
| G4X Storm, Fury, Xtreme | Aux 5-8 | Aux 9/10, not Storm (section 13) | Aux 1/2, 3/4 | Aux 1/2, 3/4 | Aux 7/8 |
| G4X plug-ins, GT86 | Aux 5-8 on some | Aux 9/10 | Aux 1/2, 3/4 | Aux 1/2, 3/4 | Aux 7/8 where the high side chip is fitted |
| G5 Voodoo Pro | Aux 5-8 | Aux 9/10, 11/12 | Aux 1/2, 3/4 | Aux 1/2, 3/4 | Aux 7/8 |
| G5 Voodoo Neo 4, Neo 6 | none | Aux 3/4, 5/6 | Aux 1/2, ADIO 1/2 | Aux 1/2, ADIO 1/2 | none |
| G5 Voodoo Pro V2 | ADIO 5-8 | Aux 1/2, 3/4 | ADIO 1/2, 3/4 | ADIO 1/2, 3/4 | ADIO 7/8 |
| G5 Core plug-ins | Aux 5-8 on some | Aux 9/10, 11/12 | Aux 1/2, 3/4 | Aux 1/2, 3/4 | Aux 7/8 on some |

Source of the table: [help: auxiliary_output_wiring, output_limitations]. H-bridge pins are always driven, high or
low; they never float [help: auxiliary_output_wiring].

| ECU | PWM on Aux | PWM on Inj and Ign | PWM on ADIO | 6 wire stepper | 4 wire stepper |
| --- | --- | --- | --- | --- | --- |
| G4X Atom, Monsoon | Aux 1-10 (as listed) | Inj 1-8, Ign 1-8 (as listed) | - | no | no |
| G4X Storm, Fury, Xtreme, plug-ins, GT86 | Aux 1-10 (Storm: only Aux 1-8 have pins, section 13) | Inj 1-8, Ign 1-8 | - | Aux 5-8 | Aux 5-8 |
| G5 Voodoo Pro | Aux 1-14 | Inj 1-12, Ign 1-8, Ign 9-12/Inj 13-16 | - | Aux 5-8 | Aux 5-8 |
| G5 Voodoo Neo 4 | Aux 1-12 | Inj 1-8, Ign 1-6 | ADIO 1-6 | Aux 7-10 | no |
| G5 Voodoo Neo 6 | Aux 1-6 | Inj 1-12, Ign 1-8 | ADIO 1-6 | **Inj 9-12** | no |
| G5 Voodoo Pro V2 | Aux 1-6 | Inj 1-12, Ign 1-8, Ign 9-12/Inj 13-16 | ADIO 1-8 | ADIO 5-8 | ADIO 5-8 |
| G5 Core plug-ins | Aux 1-16 | Inj 1-8, Ign 1-8 | - | Aux 5-8 | Aux 5-8 on some |

Source of the table: [help: auxiliary_output_wiring, stepper-table]. All of them also have PWM on CAN Aux 1-16
[help: auxiliary_output_wiring]. The first two rows are one row in the help ("All G4X ECUs"); the real pin count of a
model is smaller where it has fewer drives, for example six ignition drives on a Fury
[help: multi-coil_direct_spark_igniti].

- **Synchronous outputs** (such as a direct injection pump valve): any Inj or Ign output; on the Neo 4 also Aux 7-10,
  on Core plug-ins also Aux 15 and 16 [help: auxiliary_output_wiring].
- **Ign 9-12 and Inj 13-16 are the same four pins**, on Voodoo Pro and Pro V2 [help: auxiliary_output_wiring]. Using
  them for one job removes the other [assumed].
- External E-throttle control on ADIO 1/2 of the Neo 4 and 6 exists since firmware G5 7.7.2; support for the Neo 4 and
  6 began with 7.6.5, for the Pro V2 with 7.8.2 [help: ecu_firmware_version_information].
- When a tune from a G4X or a Voodoo Pro is loaded for a Pro V2, PCLink moves output pin allocations automatically
  [help: ecu_firmware_version_information]. Compare the result with the loom, because H-bridges move from Aux 9-12 to
  Aux 1-4.

## 2. Current limits, pull-ups and flywheel diodes

| ECU | Pins | Limit | Pull-up |
| --- | --- | --- | --- |
| G4X | Aux low side | 2 A | 1.5 kOhm to battery voltage |
| G4X | Aux 5-8 high side | 0.5 A; Monsoon has Aux 5 and 6 but low side only | |
| G4X Xtreme, Fury, some plug-ins (Storm: section 13) | Aux 9, 10 push-pull | 4 A / 4 A | |
| Voodoo Pro | Aux 1-8 low side | 2 A | 1.5 kOhm to battery voltage |
| Voodoo Pro | Aux 5-8 high side | 0.5 A | |
| Voodoo Pro | Aux 9/10, 11/12 | 4 A / 4 A | |
| Neo 4, Neo 6 | Aux 1-2, ADIO 1-6 | 5 A low side | 1.5 kOhm to battery voltage |
| Neo 4, Neo 6 | Aux 3/4, 5/6 | 10 A / 10 A maximum, **3 A / 3 A nominal continuous** | |
| Neo 4 | Aux 7-12 | 5 A low side | **100 Ohm to 8 V** |
| Pro V2 | ADIO 1-8, Aux 5/6 | 5 A low side | 1.5 kOhm to battery voltage |
| Pro V2 | ADIO 5-8 high side | 0.5 A | |
| Pro V2 | Aux 1/2, 3/4 | 10 A / 10 A maximum, 3 A / 3 A nominal continuous | |
| Core plug-ins | Aux 1-8, 13-14 | 5 A low side | 1.5 kOhm to battery voltage |
| Core plug-ins | Aux 5-8 high side, some models | 0.5 A | |
| Core plug-ins | Aux 9/10, 11/12 | 10 A / 10 A maximum, 3 A / 3 A nominal continuous | |
| Core plug-ins | Aux 15-16 | 5 A low side | 100 Ohm to 8 V |
| all | Inj drives | 5 A, **unprotected** [help: injection_current] | none as Aux |
| all | Ign drives, low | 2 A; 5 A on Neo 6 Ign 7-8 and Voodoo Pro Ign 9-12 [help: ignition_current] | none as Aux |
| all | Ign drives, high | 20 mA at 5 V [help: ignition_current] | |

Aux rows: [help: auxiliary_current, auxiliary_output_wiring]. Link's specification pages give every Neo and Pro V2
`Ign` output 5 A, 100 ohm to 8 V and a flywheel diode [web: kb-g5-neo-specification, kb-g5-pro-v2-specification];
unresolved, see [hardware.md](hardware.md) section 12.

- Minimum resistance of a directly connected load: above 7 Ohm on a 2 A pin, above about 3 Ohm on a 5 A pin; otherwise
  use a relay [help: auxiliary_output_wiring].
- Injection and ignition pins have no pull-up as Aux outputs [help: auxiliary_output_wiring]. A controller that needs a
  high level from such a pin needs an external pull-up [assumed].
- Never connect +12 V directly to an Aux or injector drive [help: auxiliary_output_wiring, fuel_injector_drives].

### Internal flywheel diode by pin

Aux and ADIO low side outputs have one [help: auxiliary_output_wiring]. For injection and ignition pins used as Aux:

| ECU | Inj 1-8 | Inj 9-12 | Ign 1-4 | Ign 5-6 | Ign 7-8 | Ign 9-12/Inj 13-16 |
| --- | --- | --- | --- | --- | --- | --- |
| All G4X, GT86 | no | n/a | no | no | no | n/a |
| Voodoo Pro | no | no | no | no | no | **yes** |
| Voodoo Neo 4 | no | n/a | no | **yes** | n/a | n/a |
| Voodoo Neo 6 | no | **yes** | no | **yes** | **yes** | n/a |
| Voodoo Pro V2 | no | **yes** | no | no | no | **yes** |
| Core plug-ins | no | n/a | no | **yes** | **yes** | n/a |

[help: auxiliary_output_wiring, output_limitations]. The diode matters twice: a PWM solenoid on a "no" pin needs an
external diode, and a hot-fed load on a "yes" pin can back-feed (section 4).

External diode: 1N4007 across the coil, cathode (band) to the +14V side, anode to the ECU pin
[img: hmfile_hash_9149cdbf.png].

## 3. How to wire a load

| Method | Wiring | On state at the pin | Use |
| --- | --- | --- | --- |
| Low side, low resistance load (under about 100 Ohm) | switched supply, load, Aux | 0 V; off = 14 V. "Low polarity" | relays, solenoids, VVT, idle valves, 6 wire steppers, O2 heaters [help: wiring_auxiliary_outputs] |
| Low side, high resistance load (controller input) | Aux to controller input | pulled up to about 5 to 14 V by the ECU; off = 0 V. "High polarity" | fuel pump and fan speed controllers [help: wiring_auxiliary_outputs] |
| High side | Aux to load, load to ground | 14 V | single wire solenoids grounded in the block, such as VTEC [help: wiring_auxiliary_outputs] |
| Push-pull | load between two outputs | both directions | 4 wire steppers, DC motors [help: wiring_auxiliary_outputs] |
| Relay | coil from an ignition switched relay to Aux; contact through a fuse to the load | 0 V = on | pumps, fans, AC clutch [img: hmfile_hash_749ba599.png] |
| LED | +14 V switched, LED, **1 kOhm in series**, Aux | 0 V = on | shift and warning lights; a bulb needs no resistor [help: wiring_auxiliary_outputs] [img: hmfile_hash_92312c09.png] |

- `Active State` sets whether the output counts as active when High (floating) or Low (pulled to ground). With
  `Aux X Driver Type` set to High Side (Aux 5-8), Low is floating and High is pulled to 12 V
  [help: auxiliary_pin_settings]. So a relay or grounded solenoid needs Low and a controller input that wants a voltage
  needs High [assumed: follows the polarity terms above].
- A high side driver (section 1) needs a load above 30 Ohm and the driver set
  to High Side [help: wiring_auxiliary_outputs]; the setting is `Aux X Driver Type`, Aux 5-8 only
  [help: auxiliary_pin_settings]. The push-pull bridge pins can also supply 12 V [help: output_limitations].
- A high resistance load cannot be high side driven: the pull-up keeps a small current flowing, so it never turns off
  [help: wiring_auxiliary_outputs]. For the same reason an LED or a controller input between an Aux pin and ground
  stays partly on [assumed].
- Neo 4 Aux 7-12 and Core Aux 15-16 pull to 8 V, not to battery, and through only 100 Ohm. A controller input that needs
  more than 8 V will not see it there [assumed].
- Test: `Aux X Test` switches the pin by hand, or at `Test Frequency` with 50 % duty [help: auxiliary_pin_settings].

## 4. Back-feeding

Each Aux output has a flywheel diode from the pin to the ECU supply. If the load is fed from the battery or the ACC
circuit, current flows with the key off through the load, the pin and the diode into the ECU supply and wakes the ECU
[help: wiring_auxiliary_outputs] [img: aux_incorrect_open.png].

Symptoms: the ECU stays on after key off; fans start at key off; relays click repeatedly; the battery drains over days
[help: wiring_auxiliary_outputs].

Rules:

- Feed every Aux load from a supply that dies with the ECU, typically the EFI main relay
  [help: wiring_auxiliary_outputs] [img: aux_correct_open.png].
- Loads that must stay hot-fed (engine fan relays on ACC) go to a pin **without** an internal diode, that is an
  ignition or injection drive [help: wiring_auxiliary_outputs]. Use the diode table: on G5 some of those drives do
  have a diode, so they do not solve the problem [assumed: test at key off].
- High side loads do not back-feed [help: wiring_auxiliary_outputs].
- 6 wire steppers: take the centre taps from the same source as the ECU, for example the hold power relay
  [help: idle_actuator_type].
- Known hot-fed parts: most Nissan idle solenoids [help: wiring_auxiliary_outputs]; the R34 GT-R AC relay on plug-ins
  before bottom board V1.7 [help: nissan_gtsgtr_known_issues].

**G4X against G5.** On a G4X the ECU is alive whenever its +14V pin has voltage, so the pin and all Aux loads must
switch off together. A G5 disconnects its +14V pin internally by the `Ign Sw` input, so the pin may stay on the battery
[help: 14v_in]. The recommended G5 scheme 1 even feeds the fuel pump relay coil straight from the battery through a 2 A
fuse, onto an "Aux/Ign/Inj" pin [img: hmfile_hash_6718ffea.png]. The back-feeding page does not separate the two
generations. Treat the problem as proven on G4X; on a G5 whose +14V pin is switched off by a relay (schemes 2 and 3),
assume it still applies [assumed: measure the +14V pin at key off].

## 5. H-bridges and electronic throttle power

| ECU | Internal H-Bridge 1 | Internal H-Bridge 2 |
| --- | --- | --- |
| G4X Fury, Xtreme, plug-ins (Storm: listed, see section 13) | Aux 9/10 | - |
| Voodoo Pro, Core plug-ins | Aux 9/10 | Aux 11/12 |
| Voodoo Neo 4, Neo 6 | Aux 3/4 | Aux 5/6 |
| Voodoo Pro V2 | Aux 1/2 | Aux 3/4 |

[help: ecu_status_runtimes]

- **G4X supply**: `+14V Aux 9/10` feeds the bridge and must be powered for it and its diagnostics to work. With an
  E-throttle it comes through the E-throttle relay; without one, join it to the ECU's +14V supply [help: 14v_in].
- **G4X drawing**: relay contact from the battery through a 15 A fuse to `+14V Aux 9/10`; relay coil from the main relay
  (or the hold power relay) to the Aux output set as E-throttle relay; Aux 9 motor +, Aux 10 motor -; the black power
  grounds run separately to the block [img: hmfile_hash_60c5b931.png].
- **G5 supply**: `V Ethrottle` may be on the battery, on a switched supply or behind an external relay, because the ECU
  has an internal relay [help: 14v_in]. Scheme 1 (fed direct) sets the E-throttle relay output to `Internal`; scheme 2
  (factory relay) assigns it to an Aux output [help: power_supplies]. Scheme 1 shows a 10 A fuse [img: hmfile_hash_6718ffea.png]. The G4X drawing does not apply to
  G5 wire-in ECUs [help: generic_e-throttle_wiring].
- Loads above 3 A continuous are over the nominal rating of the Neo, Pro V2 and Core bridges. Holding duty against a
  strong spring counts as continuous [assumed].
- An electronic wastegate or other DC motor uses `GP H-Bridge` on the same pins; it must not control the engine's air
  throttle, because it has fewer protections [help: gphbridge].

### External E-throttle module

For outputs marked External, or a second throttle on a G4X [help: e-throttle_first_time, ecu_firmware_version_information].

| Wire | Connect to [img: hmfile_hash_bdc9194a.png] |
| --- | --- |
| Red | +14V from the **main relay**, only live at key on; never straight from the battery [help: external_electronic_throttle_c] |
| Black | ground |
| White/brown, Signal 1 | first output of the selected pair [help: external_electronic_throttle_c] |
| White/green, Signal 2 | second output of the pair [help: external_electronic_throttle_c] |
| White, Enable | the output selected as E-throttle relay [help: external_electronic_throttle_c] |
| Yellow, grey | motor +, motor - |

LED on older modules: green powered and enabled; red fault (short, over-current, over-temperature); off means no power
or not enabled. Newer modules keep the colours but have no LED [help: external_electronic_throttle_c]. The module
sets its own PWM frequency, so `PWM Frequency` has no effect [help: e-throttle_first_time].

## 6. Two and three wire idle valves

**Two wire**: switched supply to one terminal, one output to the other, either way round. Aux 1-10, or Ign and Inj
drives with an external diode [help: two_terminal_isc_solenoid]. That list is the G4X range; on G5 use the PWM table.

**Three wire** [help: three_terminal_isc_solenoid]:

- The common terminal, usually the centre, goes to the switched supply. Common to each end should read more than 10 Ohm.
- Ground each end by hand with the common on 12 V. The end that **closes** the valve goes to the **first** output of
  the pair, the end that opens it to the second.
- Set the `Active State` of the first output to High. Changing it reverses the valve, which also corrects swapped wires.
- Subaru EJ20T valve (1993 GC8): close white, +12V yellow/red, open black; in the photo left to right close, +12V, open
  [help: subaru_idle_control_valve_ej20] [img: hmfile_hash_336255cc.png].

Settings: [idle.md](idle.md).

## 7. Stepper motors

- Pins are fixed per model (section 1). On a Neo 6 a stepper takes Inj 9-12, so it excludes using them for staged or
  second injectors [assumed].
- Outputs one and two go to the ends of one coil, outputs three and four to the ends of the other. Find the coils with
  an ohmmeter [help: four_terminal_isc_stepper_moto, six_terminal_isc_stepper_motor].
- 6 wire: both centre taps to the switched supply [img: hmfile_hash_61f38776.png]. The outputs only pull down. 4 wire: no
  supply wire; the outputs drive both ways, hence the high side requirement [help: idle_actuator_type].
- Wrong direction: change `Stepper Motor Type`, or reverse **one** pair, not both [help: idle_actuator_type].
- Winding resistance under 20 Ohm is not recommended: the motor can overheat
  [help: four_terminal_isc_stepper_moto].
- Homing at key off needs ECU Hold Power wiring; homing at key on lengthens cranking or lets the engine flare
  [help: four_terminal_isc_stepper_moto, power_supplies].
- GM LS1 idle stepper, looking into the motor connector, latch left, top to bottom: Aux 5, 6, 7, 8 [img: hmfile_hash_9c547f29.png].
- A stepper with position feedback (rotary oil pump, actuators) is a different function, see
  [wiring-outputs-2.md](wiring-outputs-2.md).

## 8. VVT and VTEC solenoids

- Wire the solenoid directly to an Aux output, **never through a relay**, because it is switched at high frequency
  [help: generic_vvt_wiring]. Outputs pull to ground; the other side goes to a switched supply, not hot fed
  [help: vvt_settings].
- Factory systems that switch 12 V to the solenoid must be rewired to ground switching [help: generic_vvt_wiring].
- The page says it does not apply to the Atom [help: generic_vvt_wiring].
- Cam to pin convention: Aux 1 bank 1 inlet, Aux 2 bank 2 inlet, Aux 3 bank 1 exhaust, Aux 4 bank 2 exhaust
  [help: generic_vvt_wiring].

| Engine | Outputs |
| --- | --- |
| BMW single VANOS | Aux 3 inlet retard (brown), Aux 4 inlet advance (green); +12V on red and black [img: hmfile_hash_ce5e9c66.png] |
| BMW S50 dual VANOS, Z3 M S50 B32 | Aux 1 inlet retard, Aux 2 inlet advance, Aux 3 exhaust retard, Aux 4 exhaust advance; retard brown, advance green, +12V red and black [img: hmfile_hash_fea0c9c2.png] [img: hmfile_hash_efe997dd.png] |
| Honda K20A | Aux 1 inlet cam solenoid; the VTEC lift solenoid is power switched from the factory, so any Aux through an extra relay [img: hmfile_hash_d334ba46.png] |
| Subaru EJ20/25 dual or quad AVCS | Aux 1 left inlet, 2 right inlet, 3 left exhaust, 4 right exhaust; sync on the left inlet cam (Trig 2), DI 2 right inlet, DI 3 left exhaust, DI 4 right exhaust [img: hmfile_hash_f4533b48.png] |
| Subaru EZ30 | Aux 1 left inlet cam, Aux 2 right inlet cam, one more Aux for both lift solenoids in parallel; left inlet cam on Trig 2, right on a DI [img: hmfile_hash_adf61fc5.png] |
| Toyota 2UZ-FE | Aux 1 left cam, Aux 2 right cam, Aux 3 inlet runner solenoid; DI 1 left cam, DI 2 right cam, separate sync sensor on Trig 2 [img: hmfile_hash_8a746347.png] |

BMW VANOS specifics [help: bmw_vanos_solenoids]:

- Two outputs per cam and `Valve Type` set to `Dual Solenoid`.
- S50: the factory solenoid connectors contain diodes. Replace the connectors.
- S54: remove four diodes in the VANOS module and feed pins 2 and 5 of its connector with 12 V key on instead of the
  factory ground. An extra relay may be needed.

Subaru relays should cut power to all solenoids at shutdown to prevent back-feeding [img: hmfile_hash_f4533b48.png].
Control: [vvt.md](vvt.md).

## 9. Tacho

- `Tacho` gives a 0 to 12 V pulse for a low level tachometer, one pulse per cylinder TDC, wired straight to an Aux
  output [help: tachometer_wiring]. `Tacho Duty Cycle` is the share of time the output is driven **low**
  [help: tacho].
- It does not drive a high level tachometer (one triggered from the coil negative). The vendor's solution is to modify
  the instrument for a low level signal [help: tachometer_wiring].
- Injection and ignition pins have no pull-up, so a tacho there needs an external one. Neo 4 Aux 7-12 swing only to
  8 V [assumed].

## 10. Fuel pump controller example: Toyota 1JZ-GE

From the drawing [img: hmfile_hash_ab7bda54.png]: Aux to `FPC` (purple/white), supply blue/orange from relay no. 2, pump
output blue/red, ground white/black, optional status `DI` (green) to a digital input. FPC high (12 V) = full speed, low =
off. Set the Aux function `Fuel Pump Relay` with polarity High; status input `GP Input`, on level High, pull-up off.

FPC can be PWM driven, but **0 % duty = full speed and 100 % = off**, because the driver pulls the pin low
[img: hmfile_hash_ab7bda54.png]. That holds for an output with a Low active state [assumed].

## 11. Runtime values to log

- `Aux x Status`: `Inactive`, `Active`, `Off`, `Fault`. On Aux 11-16 `Fault` can mean an open circuit, if
  `Open Circuit Detection` is on; on others the hardware reports a problem [help: auxiliary_output_runtimes].
- `Duty Cycle` and `Frequency` per output: non-zero only for PWM functions [help: auxiliary_output_runtimes].
- `Internal H-Bridge Supply` (log: `Aux 9/10 Supply`), `Internal H-Bridge 1 Status`,
  `Internal H-Bridge 1 Fault` (over-current, open load, short to
  ground or power per output, over-temperature) [help: ecu_status_runtimes].
- `ECU Hold Power`, `Battery Voltage` (log: `Batt Voltage`), `Aux 11-16 Driver Status`
  [help: auxiliary_output_runtimes, analog_runtimes, ecu_status_runtimes].

Status `Active` is what the ECU commands, not proof that current flows [assumed]. Fault codes: 71 bridge supply at 7.0 V
or less, 84 H-Bridge 1, 87 H-Bridge 2 [help: ecu_fault_codes].

## 12. Flaws to look for

- Function on a pin that cannot do it: high side on a pin that is neither a high side driver nor a bridge pin (G4X and
  Voodoo Pro `Aux 1-4`, Neo `Aux 1-2`), a stepper on Atom or Monsoon, a 4 wire stepper on a Neo.
- A G4X or Voodoo Pro pin list reused on a Neo or Pro V2: Aux 3/4 (or 1/2) are now H-bridges.
- PWM solenoid on an Inj or Ign pin marked "no" with no external diode: slow closing and noise [assumed].
- Relay that chatters or an ECU that stays on after key off: section 4.
- Load below 7 Ohm on a 2 A pin, or two solenoids in parallel on one.
- Fan or pump runs when it should be off: active state against the wiring method (section 3).
- VVT solenoid behind a relay; VANOS connector diodes still fitted; VVT solenoid still 12 V switched.
- `Internal H-Bridge Supply` near zero with code 71: relay, fuse or missing `+14V Aux 9/10` wire.
- Idle valve moves the wrong way: first output's `Active State`.

## 13. Contradictions in the help

- **Ignition pins as Aux.** The ignition specification calls all of them fly-wheeled
  [help: ignition_drives, ignition_current]; the per-pin table says no diode on most [help: output_limitations].
  The table is detailed and the two terminal idle page also demands an external diode [help: two_terminal_isc_solenoid].
  Among the help pages, trust the table; for Neo and Pro V2 see the next bullet.
- **Neo and Pro V2 `Ign`, help against specification pages.** Link's specification pages give every Neo and Pro V2
  `Ign` output 5 A, 100 ohm to 8 V and a flywheel diode [web: kb-g5-neo-specification, kb-g5-pro-v2-specification];
  the help gives mostly 2 A, no pull-up and no diode. Unresolved: load for 2 A, fit an external diode, do not hot-feed
  [assumed]. Pro V2 `ADIO 5-8` high side and `Inj 9-12` diode also differ, see [hardware.md](hardware.md) section 12.
- **Pins without diodes.** The back-feeding page says ignition and injection outputs have none
  [help: wiring_auxiliary_outputs]; the table gives G5 exceptions. The injection specification lists only Neo 6
  Inj 9-12 and Voodoo Pro Inj 13-16 [help: injection_current]; the table adds Pro V2 Inj 9-12 and Inj 13-16.
- **Atom and Monsoon bridge.** The H-bridge and PWM tables say "All G4X" have Aux 9/10
  [help: output_limitations]; the specification limits Aux 9 and 10 to Xtreme, Fury, Storm and some plug-ins
  [help: auxiliary_current]. Go by the header pinout.
- **Storm X bridge.** Help tables give the Storm push-pull Aux 9/10 [help: auxiliary_current, ecu_status_runtimes].
  Its header has no such pins or bridge supply [img: hmfile_hash_e5795e70.png], the quick start guide lists Aux 1-8
  only [pdf: stormx-quickstart-guide-2020-02-05 p3], and the E-throttle page says a Storm needs an external controller
  [help: e-throttle]. Treat a Storm X as having no `Aux 9/10` [assumed: the lock symbols and pin list in PCLink].
- **Dual throttle on G4X.** The firmware 6.20.15 note says a Storm needs two external bridges, a Fury or Xtreme one
  [help: ecu_firmware_version_information]. That fits no internal bridge on the Storm, against the tables.
- **High side pins.** The wiring page names only Aux 5 to 8 [help: wiring_auxiliary_outputs]; the Pro V2 has them on ADIO
  5-8, and the table of high side capable pins also counts the push-pull bridge pins (Neo `Aux 3-6`, Pro V2
  `Aux 1-4`) [help: output_limitations].
- **Direct drive limit.** G5 scheme 1 shows direct drive for loads under 3 A [img: hmfile_hash_6718ffea.png], but
  Voodoo Pro Aux 1-8 are rated 2 A [help: auxiliary_current].

## 14. Not documented

- Low side rating of Voodoo Pro Aux 13 and 14, which also run the lambda heaters.
- Total current limit per ECU or ground pin; the drawing only says to consider the total ground load
  [img: hmfile_hash_6718ffea.png].
- Short circuit protection of the Aux low side drivers. Injector drives are stated as unprotected.
- PWM frequency limit per pin type. Peak time allowed at 10 A on the G5 bridges.

# Link G4X and G5: injector, ignition, rotary, CAN and plumbing

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Injector drives and impedance
- 2. Which injector on which drive
- 3. Direct injection drives
- 4. Ignition drives
- 5. Igniters, coils and noise
- 6. Direct, wasted and distributor wiring
- 7. Coil and igniter pinouts
- 8. Rotary engines
- 9. Rotary oil metering pump
- 10. CAN bus wiring
- 11. OBD-II port
- 12. Boost control plumbing
- 13. Surge tank plumbing
- 14. Runtime values to log
- 15. Flaws to look for
- 16. Contradictions in the help
- 17. Not documented

Pin limits, flywheel diodes, idle valves, H-bridges: [wiring-outputs.md](wiring-outputs.md). Settings:
[fuel.md](fuel.md), [fuel-extra.md](fuel-extra.md), [fuel-extra-2.md](fuel-extra-2.md), [ignition.md](ignition.md).

## 1. Injector drives and impedance

- The drive pulls to ground. The other terminal gets switched 12 V **from the same supply as the ECU**, because the ECU
  uses its own supply voltage for the dead time. Polarity does not matter [help: fuel_injector_drives]. If the
  injectors sit on another relay with a voltage drop, the dead time is taken at the wrong voltage [assumed].
- Limit: 5 A per drive, saturated, unprotected [help: fuel_injector_drives].
- **No built-in peak and hold** on any G4X or G5 ECU, per the tech note [help: fuel_injector_wiring_setup_tech_note].
  All wire-ins and "most" plug-ins drive only high impedance injectors directly [help: low_impedance_injectors]. The
  VL RB30 plug-in pinout does list peak and hold drivers [help: holden_vl_rb30_pinout] (section 16).
- Current per injector = battery voltage / (injector + ballast resistance); the drive carries the sum of its injectors
  [help: fuel_injector_wiring_setup_tech_note].

| Injector resistance | Ballast, one per injector [help: low_impedance_injectors] | Per drive |
| --- | --- | --- |
| Above 6 Ohm | none | up to 2 injectors, 1 recommended [help: high_impedance_injectors] |
| 2 to 6 Ohm | 4.7 Ohm (4R7) | up to 2 |
| Below 2 Ohm | 2.2 Ohm (2R2) | **1 only** |

- Check, at 14 V [assumed: calculated]: 12 Ohm alone 1.17 A; two at 12 Ohm 2.3 A; 2 Ohm + 4.7 Ohm 2.1 A, two of them
  4.2 A; 1.5 Ohm + 2.2 Ohm 3.8 A, a pair 7.6 A, over the limit.
- Wire multiple injectors in parallel, never in series. Never share one ballast between injectors, since the current
  then depends on how many are open [help: fuel_injector_wiring_setup_tech_note].
- Ballast resistors: 50 W parts on a heat sink on the chassis; 0.25 W or 1 W parts burn out
  [help: low_impedance_injectors]. A ballast slows opening, so the dead time table must be for the injector with that
  ballast [assumed]; the vendor says peak and hold opens faster than ballast [help: fuel_injector_wiring_setup_tech_note].
- Measure: subtract the meter lead resistance, and compare the whole set. An overheated injector generally reads low
  [help: fuel_injector_wiring_setup_tech_note].

## 2. Which injector on which drive

Drives per model: Atom and Monsoon 4; Storm, Xtreme, Fury and Neo 4 8; Neo 6 12; Voodoo Pro and Pro V2 16
[help: injection_wiring]. N = number of cylinders or rotors. Firing order is entered in the ECU, so wire by cylinder
number [help: injection_wiring].

| `Injection Mode` | Wiring [help: injection_wiring] | Drives | Needs 720 degree sync |
| --- | --- | --- | --- |
| `Off` | injectors off, for cranking without fuel | - | - |
| `Single Point Group` | any; all fire together, count in `Active Drives` | 1 up | no |
| `Multi Point Group` | bank A on odd drives, bank B on even drives | 2 up | no |
| `Sequential` | cylinder n on Inj n | N | yes |
| `Semi-Sequential` | pairs, on the drive of the lower cylinder number; works like sequential for the first half of the drives | N/2 | yes |
| `Group/Staged` | primaries on odd drives, secondaries on even drives | 2 up | no |
| `Sequential/Staged` | primary n on Inj n, secondary n on Inj N+n | 2N | yes |
| `Sequential/Multi-Point Staged` | primary n on Inj n; secondary groups on Inj N+1 and N+2 | N+2 | yes |
| `Three Stage Sequential` | as staged, tertiary n on Inj 2N+n | 3N | yes |
| `Direct Injection` (G5) | as Sequential, pressure from DI fuel rail | N | yes |
| `Direct/Port Injection` (G5) | primaries = direct, secondaries = port, as staged | 2N | yes |

Largest engine by drive count, derived from the rules above:

| Drives | Sequential | Full staged | Sequential + 2 groups | Three stage |
| --- | --- | --- | --- | --- |
| 4 | 4 | 2 | 2 | 1 |
| 8 | 8 | 4 | 6 | 2 |
| 12 | 12 | 6 | 10 | 4 |
| 16 | 12 (largest engine the help lists) | 8 | 12 | 5 |

- 5 or 6 cylinders with 8 drives and staged injection: use `Sequential/Multi-Point Staged`. 8 or more cylinders with 8
  drives: `Group/Staged` [help: injection_wiring].
- The engine configuration page spells the two-group mode `Sequential/Multi-Point Group Staged`
  [help: engine_configuration].
- Group staged primaries and secondaries share the injection timing but have different pulse widths
  [help: injection_wiring].
- Semi-sequential examples [help: injection_wiring]:

| Engine, firing order | Inj 1 | Inj 2 | Inj 3 | Inj 4 | Inj 5 |
| --- | --- | --- | --- | --- | --- |
| 6 cyl, 1-5-3-6-2-4 | 1, 5 | 2, 4 | 3, 6 | - | - |
| Toyota 1UZ-FE, 1-8-4-3-6-5-7-2 | 1, 7 | 2, 8 | 3, 5 | 4, 6 | - |
| 10 cyl, 1-10-9-4-3-6-5-8-7-2 | 1, 10 | 2, 7 | 3, 6 | 4, 9 | 5, 8 |

- With `Injection Rate` 2 a 4 stroke group bank fires every 360 degrees, with 1 every 720; a 2 stroke every 180 and
  360 [help: injection_wiring].

## 3. Direct injection drives

`DI Injector drive mode` lets the ECU feed a factory DI box directly. `Standard` is active low; `Inversed with pull-up`
is active high with the internal pull-up on [help: injector_setup].

| ECU | Internal pull-up in `Inversed with pull-up` mode |
| --- | --- |
| G4X | no direct injection |
| GT86/BRZ plug-in | Inj 1-4 set by bottom board jumpers, Inj 5-8 none |
| Voodoo Pro, Pro V2 | Inj 1-16 |
| Voodoo Neo 4, Core plug-ins | Inj 1-8 |
| Voodoo Neo 6 | Inj 1-12 |

[help: auxiliary_output_wiring]. The setup page still limits the pull-up to the Voodoo Pro [help: injector_setup]; the
table is newer in content because it lists the Pro V2 [assumed]. `Injector Test` ignored this mode before firmware G5 7.8.2
[help: ecu_firmware_version_information], so a test on older firmware drives the box inverted [assumed]. More:
[fuel-extra-2.md](fuel-extra-2.md).

## 4. Ignition drives

- High 20 mA at 5 V, low 2 A [help: ignition_drives]. The drive feeds an igniter input; **never a coil directly**: each
  drive connects through an igniter channel, which may be built into the coil [help: multi-coil_direct_spark_igniti].
- Count: Xtreme and Storm 8, Fury 6, Atom and Monsoon 4 [help: multi-coil_direct_spark_igniti]. G5: Neo 4 has 6,
  Neo 6 has 8, Voodoo Pro and Pro V2 have 12, where Ign 9-12 share pins with Inj 13-16
  [help: ignition_drives, output_limitations].
- **Vendor conflict, Neo 4, Neo 6 and Pro V2**: the help gives 2 A (5 A on Neo 6 `Ign 7-8`) and a diode on a few
  pins only [help: ignition_drives, output_limitations]. Link's specification pages give every `Ign` output 5 A, a
  100 ohm pull-up to 8 V and a flywheel diode [web: kb-g5-neo-specification, kb-g5-pro-v2-specification].
  Unresolved: [hardware.md](hardware.md) section 12.
- **Trade-off on Voodoo Pro and Pro V2**: 10 or 12 direct coils use pins of Inj 13-16, so they leave 14 or 12 injector
  drives [assumed: Ign 9 = Inj 13, 10 = 14 and so on]. Pin names: [pinouts.md](pinouts.md).

| Cylinders | Drives for direct | Drives for wasted |
| --- | --- | --- |
| 4 | 4 | 2 |
| 6 | 6: not Atom or Monsoon | 3 |
| 8 | 8: Xtreme, Storm, Neo 6, Voodoo Pro, Pro V2 | 4 |
| 10, 12 | 10, 12: Voodoo Pro and Pro V2 [help: engine_configuration]; `ignition_drives` names the Pro only | 5, 6: not Atom or Monsoon [help: ignition_drives] |

The "8 direct" list is derived from the drive counts; the help's table only excludes Atom and Monsoon there, although a
Fury has six [help: ignition_drives, multi-coil_direct_spark_igniti].

## 5. Igniters, coils and noise

- **Dwell edge.** Conventional igniters charge while the input is high and fire when it goes low. Some Ford and Honda
  igniters and MSD boxes work the other way [help: igniter_requirements]. PCLink's setting is `Spark Edge`: `Falling` for
  conventional, `Rising` for inverted [help: ignitionsetup]. The wiring page calls the same choice `Dwell Edge` with the
  names **the other way round** (Rising = conventional) [help: igniter_requirements]. A wrong edge charges the coil
  for the whole gap between sparks, so it overheats coil and igniter [assumed].
- Coil primary resistance typically 0.4 to 1.0 Ohm. Dwell depends on coil inductance; more dwell is not always more
  spark [help: coil_requirements].
- Igniters: in the engine bay close to the coils, never on or near the ECU, preferably on the chassis
  [help: igniter_requirements, ignition_component_placement]. Ground them to the block with short wire and keep input
  wires away from coil wires [img: hmfile_hash_52c610cd.png].
- Suppression: resistive HT leads (1 to 5 kOhm by length), resistor plugs, and a capacitor of 0.5 to 3 uF from coil
  positive to ground, one per bank on V and boxer engines [help: ignition_system_wiring]. Drawings show 1 to 2 uF, close
  to the coils [img: hmfile_hash_cff06d29.png].
- High load misfire from too little energy: the vendor accepts plug gaps down to 0.5 mm [help: ignition_system_wiring].

## 6. Direct, wasted and distributor wiring

- **Direct**: Ign n to cylinder n; the firing order is entered in PCLink. Needs a cam sync
  [help: multi-coil_direct_spark_igniti].
- **Wasted**: wire by **firing order position**, not by cylinder number. Ign 1 always takes cylinder 1 and the cylinder
  360 degrees later; Ign 2 takes the next in the order and its partner, and so on. Even cylinder counts only
  [help: multi-coil_wasted_spark_igniti].

| Engine | Ign 1 | Ign 2 | Ign 3 | Ign 4 |
| --- | --- | --- | --- | --- |
| 4 cyl, 1-3-4-2 [help: multi-coil_wasted_spark_igniti] | 1, 4 | 3, 2 | - | - |
| 6 cyl, 1-5-3-6-2-4 [help: multi-coil_wasted_spark_igniti] | 1, 6 | 5, 2 | 3, 4 | - |
| Toyota 1UZ-FE, 1-8-4-3-6-5-7-2 [help: ignitionsetup] | 1, 6 | 8, 5 | 4, 7 | 3, 2 |

- Single post coils in wasted mode: split the **input** signal to two igniter channels, one per coil. Never put two coils
  on one igniter output, which gives very little spark energy [help: multi-coil_wasted_spark_igniti].
- Changing a wasted engine to `Direct Spark` needs rewiring: Ign 2 moves from the second cylinder in the firing order to
  cylinder 2.
- **Distributor**: Ign 1 to a single channel igniter; twin distributor engines need two coils
  [help: distributor_ignition]. Rotor phase limits the advance range: the trailing edge of the rotor tip should be just
  leaving the post at the lowest timing used (about 10 BTDC), and the leading edge reaches the post at the most
  advanced usable timing [help: distributor_ignition].

## 7. Coil and igniter pinouts

| Part | Pins | Source |
| --- | --- | --- |
| Link 3 channel igniter, left to right in the photo | Ign 2 in, coil 2 -, Ign 3 in, earth, coil 3 -, Ign 1 in, coil 1 - | [img: hmfile_hash_10dbff5f.png] |
| Link 3 channel, early | same order; inputs blue, blue/black, blue/white (1, 2, 3); coils grey, black/yellow, white/brown | [img: hmfile_hash_81b7e541.png] |
| Link 2 channel, early | Ign 2 in, coil 2 -, tacho (pink), earth, unused, Ign 1 in, coil 1 - | [img: hmfile_hash_c0fe0982.png] |
| Ford 6 cyl wasted coil pack (no igniter shown) | left to right: +12V, coil 1, coil 3, coil 2. Dwell 4.3 ms at 14 V, 4.7 at 13 V, 5.3 at 12 V, 6.1 at 11 V, all for 9 A | [img: hmfile_hash_d9216a12.png] |
| GM LS1 coil, looking into coil, latch up, left to right | +12V, ignition signal, signal ground, power ground. Igniter inside | [img: hmfile_hash_1e9290c8.png] |
| GM LS2/LS7 coil, latch up, left to right | ground, ground (both to block), ignition signal, +12V | [img: hmfile_hash_04b0168e.png] |
| Honda S2000 coil, left to right | ignition signal, ground (block), +12V | [img: hmfile_hash_73386ed8.png] |
| Honda K20A coil | ignition signal, ground (block), +12V | [img: hmfile_hash_d334ba46.png] |
| BMW S50 B32 coil (external igniter) | coil - (black), ground (brown), +12V (green) | [img: hmfile_hash_efe997dd.png] |
| Mazda 13B factory igniter, 8 way, top to bottom | ground, Ign 1 out, Ign 1 in, Ign 2 out, +12V, Ign 2 in, Ign 3 out, Ign 3 in | [img: hmfile_hash_9b9ad745.png] |
| Mazda RX8 coil, latches up, left to right | +12V, ground, ignition signal | [img: hmfile_hash_6046501d.png] |
| Nissan VH41/VH45 igniter, latch up | input: top A, B; bottom ground, C, D. Output: top coil B-, A-; bottom coil D-, C- | [img: hmfile_hash_905e8136.png] |
| Nissan VQ30 coil (Mitsubishi H6T10271A), top to bottom | ignition signal, ground, +12V | [img: hmfile_hash_646ae2a3.png] |
| Subaru coils with igniter, top to bottom | ignition signal, ground, +12V. **Diamond FK0186: 5 ms dwell; FK0140: 3 ms** | [img: hmfile_hash_8162434a.png] |
| Subaru V1-V2 igniter, no fins (60 x 80) | inputs top to bottom Ign 1, Ign 2, ground, Ign 3, Ign 4; outputs Ign 1 to 4 | [img: hmfile_hash_873ff4af.png] |
| Subaru V1-V2 igniter with fins | inputs ground, Ign 1, 2, 3, 4; outputs Ign 1 to 4 | [img: hmfile_hash_873ff4af.png] |
| Subaru V3-V4, wasted | Ign 1 = cylinders 1 and 2, Ign 2 = 3 and 4. Igniter labels IB1, IB2 inputs, OC1, OC2 outputs | [img: hmfile_hash_eb54f317.png] |
| Subaru V5-V6 coil pack, wasted, top to bottom | Ign 2, ground, +12V, Ign 1. Ign 1 fires outputs 1 and 2, Ign 2 fires 3 and 4 | [img: hmfile_hash_8c94c7ee.png] [help: subaru_v5_v6_coil_wiring] |
| Subaru EJ AVCS and EZ30 coil | ignition signal, ground (block), +12V | [img: hmfile_hash_f4533b48.png] [img: hmfile_hash_adf61fc5.png] |
| Toyota 1UZ-FE igniter (one per distributor), 5 way, left to right | coil -, unused, +12V switched, ignition signal, unused; ground through the case | [img: hmfile_hash_d391183a.png] |
| Toyota 1UZ-FE coil | - to igniter, + to switched 12 V with suppressor | [img: hmfile_hash_d90d39fe.png] |
| Toyota 2UZ-FE coil, top to bottom | +12V, not connected, ignition signal, ground (block) | [img: hmfile_hash_8a746347.png] |

- The two Subaru coil types look alike apart from colour and need different dwell.
- The two Subaru V1-V2 igniters have the ground pin in different places.
- Ignition inside a distributor: [wiring.md](wiring.md) section 3 (Honda, Nissan SR20DE, Ford).

## 8. Rotary engines

Injectors [help: rotary_injection_wiring]: `Sequential/Staged`, primary of rotor n on Inj n, secondary on Inj N+n (one
rotor: 1 and 2; two: 1-2 and 3-4; three: 1-3 and 4-6; four: 1-4 and 5-8). Three and four rotors need an 8 drive ECU.

Ignition [help: rotary_ignition_wiring]:

| Rotors | `Ignition Mode` | Leading | Trailing | Drives |
| --- | --- | --- | --- | --- |
| 1 | Leading Direct | Ign 1 | Ign 2 | 2 |
| 2 | Leading Wasted | Ign 1 = L1 and L2 | Ign 2 = T1, Ign 3 = T2 | 3 |
| 2 | Leading Direct | Ign 1 = L1, Ign 2 = L2 | Ign 3 = T1, Ign 4 = T2 | 4 |
| 3 | Leading Direct | Ign 1-3 | Ign 4-6 | 6 |
| 4 | Leading Wasted | Ign 1 = L1 and L3, Ign 2 = L2 and L4 | Ign 3-6 = T1-T4 | 6 |
| 4 | Leading Direct | Ign 1-4 | Ign 5-8 | 8 |

- **4 rotors, leading wasted**: the table has the wiring page's pairing. The setup page pairs rotors 1+2 and 3+4
  [help: ignitionsetup], which fits the 26B firing order 1-3-2-4 [help: mazda13bs6_26b]
  [assumed: only rotors half a cycle apart can share a drive]. Check with a timing light before running.
- Use only `Rotary - Leading Direct` or `Rotary - Leading Wasted`, never the generic direct or wasted modes. Igniters are
  required [help: rotary_ignition_wiring]. Leading Wasted is impossible with an odd rotor count [help: ignitionsetup].
- Changing between the two modes needs rewiring and a new trigger offset [help: ignitionsetup].
- **RX7 plug-ins** have Ign 2 on the rear rotor and Ign 3 on the front rotor, the reverse of the table. Either use a
  trigger offset of about 180 [help: mazda_13b_ignition_wiring], or turn on `Ignition Drive Reallocation` with channel 2 on Drive 3
  and channel 3 on Drive 2 [help: ignitionsetup]. Doing both cancels out [assumed].
- Six rotors, both modes: `ignition_drives` says Voodoo Pro only, the configuration table lists Voodoo Pro and
  Pro V2 [help: ignition_drives, engine_configuration].

## 9. Rotary oil metering pump

- A 6 wire stepper with a position sensor, on the stepper pins of the model; not possible on Atom or Monsoon
  [help: metering_oil_pump_wiring].
- Winding pairs: first pair on outputs 1 and 2, second on 3 and 4. Both centre taps on the **same supply as the ECU**
  [help: metering_oil_pump_wiring].
- Position sensor: +5V, any An Volt pin, Sensor Ground [help: metering_oil_pump_wiring].
- Series 6 RX7 pump: motor 1 black = output 3, 2 red/white = supply, 3 yellow = output 4, 4 blue = output 1, 5 red =
  supply, 6 white = output 2; sensor blue +5V, yellow signal, black SG [help: metering_oil_pump_wiring].
- About 0.9 V closed (no oil) and 4.4 V open [help: metering_oil_pump_wiring]; the setup page says about 0.8 V and 4 V
  [help: closed_loop_stepper_control]. Calibrate to the real pump.
- Set `CL Stepper Control` to `Rotary Oil Pump`. In that mode a pump fault limits the engine to 2000 rpm; in plain `ON` it
  does not say so [help: closed_loop_stepper_control].
- Check with `Stepper Calibration`: `Fully Closed` must close the valve and `Fully Open` open it. Set it back to `Off`
  afterwards [help: metering_oil_pump_wiring].

## 10. CAN bus wiring

| Item | Value [help: can_bus_wiring] |
| --- | --- |
| Topology | one trunk, short stubs |
| Trunk length | under 15 m |
| Stub length | under 200 mm |
| Termination | 120 Ohm, 0.25 W or more, at **each end** |
| Twist | 33 to 50 per metre (20 to 30 mm) |

- **Built-in 120 Ohm: every G4X and G5 ECU**, DisplayLink (in its supply cable connector) and Razor PDM (switchable). So the
  ECU belongs at one end of the trunk; for a mid-bus position the resistor must be removed by a dealer
  [help: can_bus_wiring]. The page does not say which bus on a multi-bus ECU; [hardware.md](hardware.md) has the
  vendor web figures for the Neo and Pro V2.
- Check: with power off, CAN H to CAN L reads about 60 Ohm with two terminators, 120 with one, 40 with three
  [assumed: parallel resistors].
- Joining the ECU to a factory bus that already has both terminators adds a third [assumed]; the help does not discuss
  this case here. Plug-in notes: [can-vehicle.md](can-vehicle.md).
- Bus setup, bit rates and errors: [can.md](can.md). Connector pins: [hardware.md](hardware.md).

## 11. OBD-II port

| Pin | Connect to [help: ecu_to_obd-ii_port_wiring] |
| --- | --- |
| 4 chassis ground | ECU signal ground |
| 5 signal ground | ECU signal ground |
| 6 CAN high | ECU CAN H |
| 14 CAN low | ECU CAN L |
| 16 supply | fused battery +12 V; switched if a device stays plugged in |

- Either CAN bus works. Some ECUs have one bus, and some need a `CANPCB` cable [help: ecu_to_obd-ii_port_wiring].
- Pin 4 on signal ground: a scan tool's supply current returns through the ECU sensor ground, so unplug tools when
  hunting for sensor offsets [assumed].
- Setup side: module mode not OFF, bit rate usually 250 or 500 kbit/s, then the ISO option for the same CAN module
  [help: obd_on_board_diagnostics]. See [can.md](can.md).

## 12. Boost control plumbing

Solenoid electrics: switched +12 V and an Aux output [img: hmfile_hash_fc04e87e.png].

| Layout | Ports |
| --- | --- |
| 3 port, internal gate | 3 = compressor outlet, 2 = actuator, **1 = vent** [img: hmfile_hash_fc04e87e.png] |
| 3 port, external gate | compressor outlet tees to the lower gate port and to 1; 2 = top (dome) port; **3 = vent** [img: hmfile_hash_1cadc0f3.png] |
| 4 port, external gate | IN = compressor outlet, A = top port, B = lower port, EX = vent [img: hmfile_hash_41bf2f84.png] |
| Dome control, CO2 | pressure solenoid: 1 from CO2 regulator, 2 to the tee; bleed solenoid: 1 from the tee, 2 = vent; port 3 plugged on both; tee to the dome; boost to the lower port [img: boostdomeplumbing.png] |

- **The vent port differs** between the internal (1) and external (3) layouts. A solenoid moved from one to the other
  without re-plumbing reverses its action [assumed].
- With these layouts zero duty gives spring pressure and more duty gives more boost [assumed: follows from a 3 port valve
  that connects 2 to 3 when off; check the valve].
- A restrictor in the supply line may be needed if the target takes high duty [img: hmfile_hash_fc04e87e.png].
- Dome pressure sensor: in the dome or as close as possible [img: boostdomeplumbing.png]. Twin gates: tee both to the
  solenoids, one sensor is enough [help: boost_control_plumbing].

Control: [boost.md](boost.md).

## 13. Surge tank plumbing

Main tank with a mesh pickup, low pressure pump, low pressure filter, surge tank feed. Surge tank bottom outlet, high
pressure pump, EFI filter, rail, regulator (referenced to MAP). **Rail return goes to the surge tank**, and the surge tank
overflow, from its top, to the main tank [img: hmfile_hash_67c30afc.png].

## 14. Runtime values to log

- `Battery Voltage` (log: `Batt Voltage`) against the voltage measured at the injector and coil supply: the
  difference is the error in the dead time and dwell compensation [assumed].
- `CL Stepper Position`, `CL Stepper Status` (`Fault`, `No Feedback Selected`) for the oil pump
  [help: auxiliary_output_runtimes]. The help's texts for the `Fully Open` and `Fully Closed` states are swapped
  against the calibration setting [help: auxiliary_output_runtimes, metering_oil_pump_wiring].
- `Trigger 1 Error Counter` (log: `Trig1 Err Counter`): errors that follow load or spark energy point to ignition noise [assumed].
- Injection and ignition pins in normal use show 0 % in the Aux duty values; that is not a fault
  [help: auxiliary_output_runtimes].

## 15. Flaws to look for

- Low impedance injectors with no ballast; one ballast shared; two injectors under 2 Ohm on one drive.
- Injectors wired in firing order in a sequential mode, or coils by cylinder number in wasted mode.
- Wasted to direct change without rewiring (section 6).
- `Spark Edge` set from a note that speaks of `Dwell Edge`: reversed (section 5).
- Subaru coil dwell set for the other coil type (section 7).
- 13B plug-in: leading fine, trailing plugs fire on the wrong rotor: section 8.
- Ign 9-12 and Inj 13-16 both assigned on a Voodoo Pro.
- CAN: ECU in the middle of the trunk, long stub to a dash, or three terminators.
- Rail return routed to the main tank with a surge tank fitted: the lift pump must then carry the full EFI pump flow
  [assumed].
- Boost at maximum with duty at zero: vent port of the wrong layout, or lines swapped at the gate [assumed].

## 16. Contradictions in the help

- **Wasted spark with odd counts.** The ignition table ticks wasted spark for 3 and 5 cylinders [help: ignition_drives]; the
  wasted spark page allows even counts only [help: multi-coil_wasted_spark_igniti].
- **Peak and hold.** The rotary page mentions an `Injector Driver Mode` with peak and hold currents
  [help: rotary_injection_wiring], and the VL RB30 plug-in pinout lists peak and hold drivers
  [help: holden_vl_rb30_pinout]; the tech note says no current ECU has it
  [help: fuel_injector_wiring_setup_tech_note].
- **Injector diode exceptions.** The injection specification names Inj 9-12 on the Neo 6 and 13-16 on the Voodoo Pro
  [help: injection_current]; the pin table adds both groups on the Pro V2 [help: output_limitations].
- **3 rotor ECU choice.** The rotary page asks for an Xtreme, Fury or Storm for staged injection
  [help: rotary_injection_wiring]. That predates the G5; by drive count every G5 also qualifies [assumed].
- **Suppressor value**: 0.5 to 3 uF in the text, 1 to 2 uF in the drawings (section 5).

## 17. Not documented

- Injector drive behaviour at a short circuit beyond "unprotected"; how the injector turn-off voltage is clamped.
- Which outputs of the VH41/VH45 igniter belong to which cylinder; the drawing uses letters A to D.
- Wire sizes and fuse values per injector or coil. The relay and fuse drawings: [hardware.md](hardware.md) section 8.
- Whether the terminator can be switched off in software on any ECU.

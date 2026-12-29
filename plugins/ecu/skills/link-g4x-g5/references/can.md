# Link G4X and G5: CAN setup, inputs and outputs

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Bus and wiring
- 2. CAN Setup window: Mode tab
- 3. Streams tab
- 4. Test Calculator tab
- 5. CAN Devices tab
- 6. Setting up a user channel
- 7. CAN Files
- 8. CAN DI
- 9. CAN DI Frequency
- 10. CAN Analog
- 11. CAN TC
- 12. CAN Aux and Virtual Aux
- 13. Values that can be written directly
- 14. OBD
- 15. CAN status runtimes and fault codes
- 16. What to ask the tuner for
- 17. Firmware changes that matter
- Runtime values to log
- Flaws to look for
- Not documented

Byte layouts: [can-stream.md](can-stream.md), [can-stream-2.md](can-stream-2.md). Devices:
[can-devices.md](can-devices.md). Vehicle modes and plug-in ports: [can-vehicle.md](can-vehicle.md). Wi-Fi,
Ethernet, GPS: [network-gps.md](network-gps.md).

## 1. Bus and wiring

- Up to two independent CAN modules, `CAN 1` and `CAN 2`. Not every ECU has both [help: can, usercansetup]. Storm X
  lists only `CAN 2` [pdf: stormx-quickstart-guide-2020-02-05 p5]. On G5 wire-ins `CAN 2` is on header pins, not
  on a plug: port and pin per model are in [pinouts.md](pinouts.md) section 7.
- Standard (11 bit) and extended (29 bit) IDs, both at the same time on one module [help: can, usercansetup].
- Every device on a bus needs the same bit rate, and only one device may transmit a given ID [help: can].
- 120 ohm termination at both ends (1/4 W minimum), trunk under 15 m, stubs under 200 mm, 33 to 50 twists per metre
  [help: can_bus_wiring].
- **G4X and G5 ECUs have the terminator built in**, so the ECU belongs at an end of the bus. DisplayLink also has
  one (in its power cable connector); the Razor PDM's can be switched on or off. To put the ECU mid-bus the
  resistor has to be removed by Link [help: can_bus_wiring]. Three terminated devices on one bus load it too far
  [assumed].
- Measured across CAN H and CAN L with power off, a correct bus reads about 60 ohm [assumed: two 120 ohm in
  parallel].

| Connector | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| 5 pin `CAN 1/RS232` | Comms GND, brown | CAN1 L, green | CAN1 H, white | RS232-RX, grey | RS232-TX, yellow |
| 5 pin `CAN 2/OBD` | GND, brown | CAN2 L, green | CAN2 H, white | NC, grey | +14V, yellow |
| 4 pin CAN (WEiPU SF610B/P4) | GND, black | CAN L, green | CAN H, white | +14V, red | - |
| 6 pin `CAN 1 and K-Line`, Voodoo Pro | GND, brown | nc, blue | CAN1 H, white | **CAN1 L**, green | K-Line, yellow (6: nc, grey) |

Sources [help: can1_rs232, can2_obd2, can_4pin], [img: hmfile_hash_b6597172.jpg],
[pdf: g5-voodoo-pro-quickstart-guide p4]. Fury X and Xtreme X have the same 6 pin port for CAN on pins 3 H and 4 L,
with 5 RS232 TX and 6 RS232 RX [help: communications_port_pinout]. CAN 1 of Voodoo Pro V2, Neo 4 and Neo 6 supplies
+14 V, 3 A continuous, enough for one CAN Lambda [pdf: g5-voodoo-pro-v2-quickstart-guide p3, neo4-quickstart-guide
p5, neo6-quickstart-guide-2025-06 p5]. A CAN cable on `CAN 1/RS232` must not have the serial wires connected: they
act as an aerial and can stop USB communication [help: can1_rs232].

## 2. CAN Setup window: Mode tab

`ECU Controls` > `CAN Setup` (one page says `CAN Configuration`) [help: usercansetup]. Changes take effect with
`Apply` or `Ok` and are lost at power off without a Store (F4) [help: usercansetup].

| Setting | Options and rules |
| --- | --- |
| `CAN Module` | `CAN 1`, `CAN 2`: which bus the rest of the tab shows |
| `Mode` | a vehicle mode, `User Defined`, or `User Defined & CAN File` [help: usercansetup, canfiles]; `OFF` exists [help: obd_on_board_diagnostics] |
| `Bit Rate` | must match the bus. Device setups in the help use 125 kbit/s to 1 Mbit/s |
| `OBD` | `OFF`, on CAN 1, on CAN 2. One bus only |
| `Channel` list | the `Data` block works only in `User Defined` mode [help: usercansetup] |
| channel `Mode` | `Transmit User Stream X`, `Receive User Stream X`, or a built-in device mode |
| `Transmit Rate` | transmit modes only. Some built-in modes have a fixed rate and ignore it [help: usercansetup] |
| `ID` | decimal, greater than 0 [help: usercansetup] |
| `Format` | `Normal` (the help text says "Standard") or `Extended` |

- Screenshots show at least 10 channels per module and 10 user streams [img: hmfile_hash_654f4d2d.png,
  hmfile_hash_c9b81aed.png]. Whether the 10 streams are shared by both modules is not stated; the `Streams` tab has
  no module selector, so they are probably shared [assumed].
- A user stream number can only transmit or receive, not both. Link recommends the same number for channel and
  stream [help: usercansetup].
- With a vehicle mode selected the `Data` block is not adjustable, so extra user streams cannot run on that bus
  [assumed from: "These settings are only adjustable when using User Defined mode", help page `usercansetup`]. Use
  the other module.

## 3. Streams tab

| Setting | Meaning [help: usercansetup] |
| --- | --- |
| `Add Frame`, `Delete Frame` | a stream is one or more frames on one ID |
| `Load Stream`, `Save Stream` | `.lcs` file. Load overwrites the frames of the selected stream |
| `Frame Size` | 1 to 8 bytes, 8 by default |
| `ID Position`, `ID` | byte that carries a frame number, and the number. `None` for a single frame |
| `Start Pos` | first bit, 0 to 63 |
| `Width` | bits; up to 32 since G4X 6.29.5 / G5 7.6.5, 16 before [help: ecu_firmware_version_information] |
| `Byte Order` | `MS First` (big endian), `LS First` (little endian) |
| `Type` | signed or unsigned |
| `Multiplier`, `Divider`, `Offset` | conversion, section 4 |

Not every parameter can be received; the `Transmit` and `Receive` filters in the `Add` dialog show which
[help: usercansetup].

## 4. Test Calculator tab

- Transmit: `CAN = value x Multiplier / Divider + Offset`. Receive: `value = CAN x Multiplier / Divider + Offset`
  [img: hmfile_hash_bff6ac2f.png, hmfile_hash_d4c87bf2.png].
- Values are metric and clipped to whole numbers on transmit [help: dataforcan]. Details and examples in
  [can-stream.md](can-stream.md).
- The parameter box shows minimum, maximum and ECU resolution, or the numbered states of a status
  [help: usercansetup]. Lambda 1, for example: 0 to 11 lambda, resolution 0.001 [img: hmfile_hash_d4c87bf2.png].
- `Scale Generator` works out multiplier, divider and offset from two known points. Set the direction first
  [help: usercansetup].
- Since PCLink 7.8.2 the calculator shows base units, not the user's display units
  [help: pclink_version_information].

## 5. CAN Devices tab

- `Find Devices` finds Link CAN Lambdas, Blink and Grayhill keypads, the Razor PDM and the DI Driver-4. It does not
  find AiM dashes, gaugeART gauges, AEM X-Series gauges and others [help: usercansetup]: absence from this list
  proves nothing about those.
- Do not cycle ECU power while the window is open; close and reopen it if that happened [help: usercansetup].

## 6. Setting up a user channel

1. `Mode` tab: module, `User Defined`, bit rate.
2. A spare channel: `Transmit User Stream X` or `Receive User Stream X`, ID, format, and rate for transmit.
3. `Streams` tab: select Stream X, then `Load Stream`, or `Add Frame` and `Add` parameters.
4. Set start, width, order, type, multiplier, divider, offset.
5. `Apply`, `Ok`, Store (F4) [help: usercansetup].
6. Point the ECU function at the input it should use, for example `Chassis and Body` > `Speed Sources` >
   `LF Wheel Speed` = `CAN DI 1 Frequency` with `Calibration` 0, or `AC Request Source` = `CAN DI 1`
   [help: can_setup_examples].
7. Check in the runtime values window (F12) [help: can_setup_examples].

## 7. CAN Files

A second, separate set of CAN channels, on the `Custom CAN File` tab. Since G4X 6.24.370 / G5 7.1.370; on Voodoo
Pro it worked only from G5 7.4.6 [help: ecu_firmware_version_information].

- Up to 15 channels, each with its own direction, ID, format, rate and frames [help: canfiles].
- `Load File into ECU` puts one file in the ECU; only one at a time, usable by either bus. The bus then needs
  `Mode` = `User Defined & CAN File`; normal user channels keep working beside it [help: canfiles].
- **Not part of the tune file.** Saving the tune does not save it [help: canfiles]; loading a tune then cannot
  restore it [assumed]. Use `Save File from ECU` for a copy [help: canfiles].
- `Lock To ECU` ties a file to one serial number; a password can hide its content [help: canfiles].
- Consequence for a review: an ECU can send and receive data that no tune export shows. Ask whether the mode is
  `User Defined & CAN File`.

## 8. CAN DI

`CAN DI 1` to `16`, on/off inputs usable in most functions that take a digital input, and directly in math blocks
and GP outputs [help: can_inputs_outputs, can_runtimes].

| Status | Number | When [help: can_runtimes, can_inputs_outputs] |
| --- | --- | --- |
| Inactive | 0 | written, not active |
| Active | 1 | written, active |
| Off | 2 | not written since power up |
| Fault | 3 | written before, but not in the last 2 s |

`Digital Inputs` > `CAN DI Latches` [help: can_inputs_outputs]:

| Option | Behaviour |
| --- | --- |
| `Off` | state follows the message |
| `On Default Inactive` | each change from any other state to Active toggles the DI; starts inactive |
| `On Default Active` | same, starts active |

With the latch on, a received Fault or Off is taken over at once, and the next change to Active leaves it, always
into Active [help: can_inputs_outputs]. So after such a state one press gives Active, whatever it was before.
Whether the 2 s timeout also puts a latched DI into Fault is not stated.

## 9. CAN DI Frequency

- `CAN DI 1` to `8 Frequency`. The number received is shown as is; it does not have to be hertz
  [help: can_inputs_outputs].
- For wheel speeds send km/h and leave `Calibration` 0, which uses the value unchanged. A non-zero calibration
  works as on a physical input (pulses per 100 m) and corrects tyre size [help: can_inputs_outputs, speed_sources].
- **After 2 s without a message the value is 0** [help: can_inputs_outputs]. A lost ABS message therefore looks
  like a stopped wheel, not like a fault.

## 10. CAN Analog

- `CAN Analog 1` to `16`, for voltages, pressures, temperatures, lambda. Displayed with 3 decimals since G4X 6.18.8
  [help: can_inputs_outputs, ecu_firmware_version_information].
- Used as the source of a sensor, a calibration is applied; for a value already in engineering units choose
  calibration `None` [help: analog_inputs].
- **After 2 s without a message the value is 0** [help: can_inputs_outputs]. What a sensor shows then depends on
  its calibration at 0.
- `APS (Main)` and `APS (Sub)` from CAN: value taken directly, must be 0 to 100, no calibration; for 0.1% steps
  send 0-1000 and use divider 10 [help: e-throttle_aps_setup]. More than 2 s without a value sets fault 85 or 86
  [help: ecu_fault_codes].
- `CAN An 9` to `16` did not work properly before G4X 6.24.370 / G5 7.1.370, after a first fix in G4X 6.23.10
  [help: ecu_firmware_version_information].

## 11. CAN TC

- `CAN TC Cylinder 1` to `12` (9-12 since G4X 6.26.11 / G5 7.3.11), deg C. Not written, or not updated for 2 s: 0
  deg C [help: can_runtimes, ecu_firmware_version_information].
- `CAN TC Maximum`, `CAN TC Minimum`, `CAN TC Average` use only channels updated within 2 s; 0 deg C if none is
  valid. Since G4X 6.31.2 / G5 7.8.2 [help: can_runtimes, ecu_firmware_version_information].
- So an EGT protection built on `CAN TC Maximum` or a single channel sees 0 deg C, a safe value, when the box drops
  off the bus.

## 12. CAN Aux and Virtual Aux

- `CAN Aux 1` to `16`: outputs without a pin. Each has a status, a frequency and a duty cycle, so they take
  switched and PWM functions (GP PWM, boost solenoid, idle solenoid) [help: can_inputs_outputs]. All 16 are PWM
  capable on every ECU family in the table, G4X and G5 [help: output_limitations].
- `Virtual Aux`: status only, switched functions only. Both can be sent over CAN or used as a source inside the ECU
  [help: can_inputs_outputs, auxiliary_outputs].
- A CAN Aux used for PWM reads Active when duty is above 0. One used for switching shows 0 Hz and 0%
  [help: can_runtimes].
- `Off` means no function is assigned [help: can_runtimes].
- Assigning a function does nothing on the bus by itself. A Razor PDM stream, a user stream or a vehicle mode has
  to send it.
- Test On and Test PWM work for CAN Aux since G4X 6.23.10 [help: ecu_firmware_version_information].

## 13. Values that can be written directly

Besides the CAN inputs, these runtimes accept data from a user stream:

| Runtime | Note |
| --- | --- |
| Lambda 1, 2 | when the input is set to `Link CAN` [help: lambda_wideband] |
| Lambda 3 to 12 | only over CAN [help: analog_inputs] |
| GPS values | since G4X 6.29.5 / G5 7.6.5, see [network-gps.md](network-gps.md) |
| Tyre pressures | since G4X 6.29.5 / G5 7.6.5 [help: ecu_firmware_version_information] |
| `Dyno` runtimes | since G4X 6.31.2 / G5 7.8.2 [help: ecu_firmware_version_information]: engine RPM, wheel RPM, power (kW), torque (Nm) [help: can_runtimes] |
| PDM runtimes | since G4X 6.24.370 / G5 7.1.370 [help: ecu_firmware_version_information] |
| Torque requests | reduction in Nm or %, DSC and Transmission maximum and minimum, Other Minimum [help: torque_management], see [torque.md](torque.md) |
| Ambient Temperature, Brake Pressure, Fuel Level | from vehicle modes, source must be `CAN` [help: analog_inputs] |

The full list is the `Receive` filter of the `Add` dialog.

## 14. OBD

ISO 15765 on one chosen bus, since G4X 6.18.8 [help: ecu_firmware_version_information]. The help text calls the
option `ISO 15764-4 on CAN 1`, the window shows `ISO 15765 on CAN 1` [help: obd_on_board_diagnostics],
[img: hmfile_hash_e2020a0f.png].

- Bus `Mode` must not be `OFF`; use `User Defined` if only the OBD port is wired. Most tools work only at 250 or
  500 kbit/s, so every device on that bus must run at that rate [help: usercansetup, obd_on_board_diagnostics].
- OBD-II plug: 4 and 5 to signal ground, 6 CAN High, 14 CAN Low, 16 to 12 V, ignition switched if a dongle stays
  plugged in [help: ecu_to_obd-ii_port_wiring].

| PID hex | Value | PID hex | Value |
| --- | --- | --- | --- |
| 01 | Number of CE codes | 24 to 2B | O2 Sensor 1 to 8 Equivalence Ratio |
| 03 | CLL Status | 2F | Fuel Tank Level Input |
| 04 | Load (Abs), clamped 0-100% | 33 | BAP |
| 05 | ECT | 42 | Control Module Voltage |
| 06, 07 | Short, Long Term Fuel Trim Bank 1 | 44 | Lambda Target |
| 08, 09 | Short, Long Term Fuel Trim Bank 2 | 45 | Relative Throttle Position |
| 0A | Fuel Rail Pressure (gauge) | 46 | Ambient air temperature |
| 0B | MAP | 47 | TPS Sub |
| 0C | Engine Speed | 49, 4A | APS Main, APS Sub |
| 0D | Vehicle Speed | 4C | E-Throttle Target |
| 0E | Ignition Timing #1 | 52 | Ethanol Fuel % |
| 0F | IAT | 59 | Absolute Fuel Rail Pressure |
| 10 | MAF | 5A | Relative accelerator position (APS Main) |
| 11 | Absolute Throttle Position | 5C | Engine Oil Temperature |
| 13 | Number of O2 sensors (from CLL banks) | 5D | Fuel Injection Timing |
| 1F | Engine Running Time | 5E | Inst Fuel consumption (L/h) |
| 22 | Differential Fuel Rail Pressure | 23 | DI Fuel Rail Pressure |

Source [help: obd_on_board_diagnostics]. PID 04 cannot show load above 100%. No scaling is given; the standard SAE
J1979 formulas apply [assumed].

## 15. CAN status runtimes and fault codes

Per bus (`CAN 1`, `CAN 2`): `Receive HW Buffer Overrun`, `Stuff Error`, `Form Error`, `Acknowledge Error`,
`Bit Recessive Error`, `Bit Dominant Error`, `CRC Error`, `Error Passive`, `Bus Warning`, `Bus Off`, each `OK` or
`Error`; plus `Receive Error Counter` and `Transmit Error Counter` [help: can_runtimes]. How to read them, from
general CAN behaviour [assumed]:

| Pattern | Likely cause |
| --- | --- |
| `Acknowledge Error`, transmit counter up, nothing else | ECU alone on the bus: other device unpowered, CAN H or L open |
| `Stuff`, `Form`, `CRC Error` | wrong bit rate on one device, or noise |
| `Bit Dominant` or `Bit Recessive Error` | short between lines or to supply or ground, or two devices sending one ID |
| `Bus Off` | the transmit counter passed 255; the ECU has stopped sending |
| `Receive HW Buffer Overrun` | more traffic than the ECU can take in |
| All OK, value missing | ID, format or stream wrong, not wiring |

**No fault code reports a dead bus.** The codes tied to CAN are 60 and 61 (lambda device error), 85 and 86 (APS
from a CAN Analog older than 2 s) and 123 (DI Driver fault) [help: ecu_fault_codes]. Details in
[fault-codes.md](fault-codes.md).

## 16. What to ask the tuner for

The agent cannot read `.pclx`, `.pcl5` or `.lcs` files. To review a CAN setup ask for screenshots of:

1. `Mode` tab for each module, scrolled through all channels in use, each selected in turn (ID, format and rate
   show only for the selected channel).
2. `Streams` tab, each frame selected (start, width, order, type, multiplier, divider, offset).
3. `Custom CAN File` tab if the mode says so.
4. CAN page of the runtime values window (F12) with the engine running, for both buses.

## 17. Firmware changes that matter

| Firmware | Change [help: ecu_firmware_version_information] |
| --- | --- |
| G4X 6.31.2 / G5 7.8.2 | GM Transmission mode input allocation changed; `Dyno`, CAN TC max, min, average; cruise from vehicle modes. Other mode changes: [can-vehicle.md](can-vehicle.md) section 1 |
| G4X 6.30.2 / G5 7.7.2 | signed user receive fixed; first user message after power up is no longer sent before output states are known; 350Z mode uses torque reduction in % |
| G4X 6.29.5 / G5 7.6.5 | 32 bit user values; GPS and tyre pressure writable; Porsche modes must be re-selected; `Brake Pressure` source must be `CAN` |
| G4X 6.27.6 / G5 7.4.6 | Haltech IC7; CAN Files fixed on Voodoo Pro |
| G4X 6.26.11 / G5 7.3.11 | DI Driver mode, CAN TC 9-12, PDM keypad function 16 |
| G4X 6.24.370 / G5 7.1.370 | CAN Files; CAN Analog 9-16 fix; CAN Aux 9-16 to PDM fix; keypad rate 50 Hz |
| G4X 6.23.6 | Razor PDM, Gauge Extra, CAN Aerospace, CAN Analog 9-16 |
| G4X 6.22.8 | keypads; `Run When Stalled` for CAN Lambda; Falcon wheel speeds moved from CAN Frequency 4-7 to 1-4 |
| G4X 6.18.8 | OBD, 16 CAN Aux, latches; E888 analog scale changed by 1000 |

## Runtime values to log

The inputs you use (`CAN DI n`, `CAN DI n Frequency`, `CAN Analog n`, `CAN TC Cylinder n`), the ECU value made from
each, and per bus `Bus Off`, `Error Passive`, `Receive Error Counter`, `Transmit Error Counter`
[help: can_runtimes]. A CSV log shortens the names: `CAN DI 1`, `CAN Freq 1`, `CAN An 1`, `CAN TC 1`
[web: sample-pc-log-csv].

## Flaws to look for

- A wheel speed, pressure or EGT falls to exactly 0 for a while and comes back: 2 s timeout, look at the bus, not
  the sensor.
- An output on `CAN Aux` that nobody transmits.
- The same `CAN An`, `CAN DI` or `CAN Freq` number written by two sources: the value flickers between two numbers
  [help: device_specific_can_informatio].
- MAP or lambda received in whole units: divider missing, or the sender clipped it.
- OBD tool dead with the bus at 1 Mbit/s for a dash.
- ECU in the middle of a long bus with its terminator still fitted.
- CAN set up, then lost after a key cycle: no Store.
- Sensor on a `CAN Analog` 9 to 16, or signed receive values, on old firmware (section 17).
- After loading a "complete" tune into a replacement ECU, CAN File functions are missing: the file is not in the
  tune.

## Not documented

- Number of channels and streams as text; frames per stream; bit numbering inside a byte; the list of bit rates and
  transmit rates.
- What a sensor on a `CAN Analog` does after the timeout other than reading 0 (only APS is described as a fault).
- Whether the ECU recovers from `Bus Off` by itself.

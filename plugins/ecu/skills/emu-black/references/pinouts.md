# EMU Black: pinouts

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Connectors, pin labels, how the software names pins
- 2. EMU Black black connector (39 pins): B1 to B39
- 3. EMU Black grey connector (24 pins): G1 to G24
- 4. Pin counts and alternative functions
- 5. Output and input selection lists in the V3 definition
- 6. WBO sensor connector (LSU 4.2, LSU 4.9)
- 7. Pins used by the shipped wiring examples
- 8. Analog multiplexer wiring (mux-black, mux-classic)
- 9. EMU Classic pinout (48 pins), Classic to Black pin map
- 10. V2 and Classic differences
- 11. Conflicts between the sources
- Flaws to look for

Electrical limits, grounding and installation are in [hardware.md](hardware.md). Sensor setup is in [sensors.md](sensors.md),
trigger inputs in [trigger.md](trigger.md), plug-in ECUs and adapters (other pinouts) in [plug-in-ecus.md](plug-in-ecus.md).

## 1. Connectors, pin labels, how the software names pins

- Two connectors: a black 39-pin and a grey 24-pin (63 positions, FCI automotive). The pinout calls them "Black 39pin
  connector" and "Grey 24pin connector". [pdf: pinout-black p1; comparison p1]
- Pin labels in the vendor tools are a letter and the pin number: B1 to B39 for the black connector, G1 to G24 for the grey
  one (wiring example, minimal configuration, definition lists). [pdf: wiring-black p1; manual-black p7; enum: auxOutputs]
- The PC cable plugs into a USB socket between the connectors, with no pin number. The manual says USB-C; the comparison sheet
  says "Micro USB"; the V3 help speaks of "a USB-C or Micro USB port": the sources disagree on the connector type.
  [pdf: manual-black p7; comparison p1; help: Sensorsandinputs#OxygenSensor]
- The pinout PDF page 2 is a "how to read" sheet: a connector picture with pins 1, 13, 27, 39 (black) and 1, 8, 17, 24
  (grey) marked, the two WBO sensor connector tables and the ratings footer. [pdf: pinout-black p2]
- The software shows pin names only inside drop-down texts. Outputs are listed with their current rating and pin, for
  example "Aux 3 (5A, G5)". Inputs are listed as "Analog input 2 (B4)". A project stores the list number, not the text. Fixed-function inputs (CLT, IAT, EGT, knock, trigger, VSS) have no pin in any
  text. [enum: auxOutputs, analogInputs, switches]
- Tools / Inputs assignment and Tools / Outputs assignment show which input or output each function uses: green used,
  yellow unused, red more than one function on the same pin. Tools / Test outputs pulses one output; the coil dwell
  of a test is limited to 20 ms per cycle. [help: GeneralHelp#inputs_assignment, GeneralHelp#outputs_assignment,
  GeneralHelp#test_outputs; pdf: guide3 p69]

## 2. EMU Black black connector (39 pins): B1 to B39

Pin name = text of the vendor pinout. "V3 text" = the exact drop-down text in `version3_061.xml`, where one exists.

| Pin | Pinout name | V3 text, setting or channel | Notes |
| --- | --- | --- | --- |
| B1 | Ignition coil #5 | "Ignition output 5 (15A, B1)" [enum: ignitionOutputs] | 7 A (15 A peak) per pinout |
| B2 | EGT in #1 | channel "EGT 1" [logdef: Egt1] | K-type thermocouple |
| B3 | Knock Sensor in #1 | "Knock sensor input 1" [enum: knockInput] | |
| B4 | Analog In #2 | "Analog input 2 (B4)" [enum: analogInputs] | |
| B5 | CLT In | Sensors and inputs / Analog inputs / "CLT in. pullup 2K2" | 2.2 kOhm pull-up, switchable [def: cltPullup] |
| B6 | WBO Vs | Oxygen Sensor | LSU Vs |
| B7 | Camsync In #2 | "CAM 2 input" [enum: switchesInputs]; group "CAM 2" | |
| B8 | Primary trigger | group "Primary trigger" | |
| B9 | Flex Fuel In | "Flex fuel input" [enum: switchesInputs] | built-in 10k pull-up to +5V [help: Sensorsandinputs] |
| B10 | Switch #1 In | "Switch 1 (B10)" [enum: switches] | switch to ground |
| B11 | RS232 TXD | Device in CAN, Serial / Serial | EDL-1 RXD connects here [pdf: edl1 p5] |
| B12 | CAN H | CAN, Serial / CAN setup | ADU CAN H [pdf: adu-black p2] |
| B13 | Battery +12V | | constant supply, required [pdf: pinout-black p2] |
| B14 | Ignition coil #4 | "Ignition output 4 (15A, B14)" [enum: ignitionOutputs] | |
| B15 | EGT in #2 | channel "EGT 2" [logdef: Egt2] | |
| B16 | Knock Sensor in #2 | "Knock sensor input 2" [enum: knockInput] | |
| B17 | Analog In #3 | "Analog input 3 (B17)" [enum: analogInputs] | |
| B18 | TPS In | "TPS" in [enum: tpsInputs, ppsInputs] | can serve as PPS input in V3 |
| B19 | WBO Ip | Oxygen Sensor | LSU Ip |
| B20 | VSS In | "VSS input" [enum: switchesInputs]; group "VSS" | |
| B21 | Camsync In #1 | "CAM 1 input" [enum: switchesInputs]; group "CAM 1" | |
| B22 | WBO Rcal | Oxygen Sensor | trim resistor pin; the V3 definition has no Rcal setting (no symbol with "Rcal" in `version3_061.xml`) |
| B23 | Switch #2 In | "Switch 2 (B23)" [enum: switches] | |
| B24 | RS232 RXD | "Rx switch" [enum: switchesInputs] | EDL-1 TXD connects here; Rx switch is active high |
| B25 | CAN L | CAN, Serial / CAN setup | |
| B26 | +5V supply | | sensor supply; one 500 mA source [pdf: comparison p1] |
| B27 | Power Ground | | |
| B28 | Ecu Ground | | |
| B29 | Sensor Ground | | |
| B30 | Analog In #4 | "Analog input 4 (B30)" [enum: analogInputs] | logged at 250 Hz; the gear position sensor input for closed loop gear cut |
| B31 | Analog In #1 | "Analog input 1 (B31)" [enum: analogInputs] | |
| B32 | IAT In | Sensors and inputs / Analog inputs / "IAT in. pullup 2K2" | 2.2 kOhm pull-up, switchable [def: iatPullup] |
| B33 | WBO VGND | Oxygen Sensor | LSU virtual ground |
| B34 | +5V supply | | |
| B35 | Analog In #5 | "Analog input 5 (B35)" [enum: analogInputs] | |
| B36 | Switch #3 In | "Switch 3 (B36)" [enum: switches] | |
| B37 | Analog In #6 | "Analog input 6 (B37)" [enum: analogInputs] | |
| B38 | Sensor Ground | | |
| B39 | Sensor Ground | | EDL-1 and mux use it [pdf: edl1 p5; mux-black p1] |

All names and numbers in the first two columns: [pdf: pinout-black p1]. Cross-checked with the manual minimal configuration (B13,
B27, B28), the wiring example (B3, B4, B5, B6, B8, B13, B14, B17, B18, B19, B21, B22, B26, B29, B31, B32, B33, B34, B35,
B37, B38) and the V3 lists above; all agree except the cases in section 11. [pdf: manual-black p7; wiring-black p1]

Facts from the help for rows above: analog input 4 is logged at 250 Hz, the other analog inputs at 100 Hz; closed-loop gear
cut needs the gear position sensor on analog input 4. The VSS input reference level is 0.24 V for VR and 2.5 V for Hall.
Rx switch uses the RS232 Rx input and is active on +5 V or +12 V. The three built-in switch inputs are active to ground;
from hardware revision P each is independent and tolerates positive voltage, older units tolerate only sensor ground.
[help: Sensorsandinputs#Analoginputs, Sensorsandinputs#Digitalinputs/VSS, Sensorsandinputs#Switches,
Sensorsandinputs#Switches/Built_inswitches; logdef: analogIn4, analogIn1]

## 3. EMU Black grey connector (24 pins): G1 to G24

| Pin | Pinout name | V3 text, setting or channel | Notes |
| --- | --- | --- | --- |
| G1 | Ignition coil #6 | "Ignition output 6 (15A, G1)" [enum: ignitionOutputs] | |
| G2 | H-Bridge #1 Winding A | "HBRIDGE1 A (6A, G2)" [enum: auxOutputs] | DBW motor "H-bridge 1A" in the examples |
| G3 | H-Bridge #2 Winding A | "HBRIDGE2 A (6A, G3)" [enum: auxOutputs] | |
| G4 | AUX 6 | "Aux 6 (5A, G4)" [enum: auxOutputs] | flyback diode to +12V |
| G5 | AUX 3 | "Aux 3 (5A, G5)" [enum: auxOutputs] | flyback diode |
| G6 | Injector #4 | "Injector 4 (5A, G6)" [enum: auxOutputs, injectors] | |
| G7 | Injector #1 | "Injector 1 (5A, G7)" [enum: auxOutputs, injectors] | |
| G8 | Ignition coil #1 | "Ignition output 1 (15A, G8)" [enum: ignitionOutputs] | |
| G9 | Ignition coil #3 | "Ignition output 3 (15A, G9)" [enum: ignitionOutputs] | |
| G10 | H-Bridge #1 winding B | "HBRIDGE1 B (6A, G10)" [enum: auxOutputs] | |
| G11 | H-Bridge #2 winding B | "HBRIDGE2 B (6A, G11)" [enum: auxOutputs] | |
| G12 | AUX 5 | "Aux 5 (5A, G12)" [enum: auxOutputs] | flyback diode |
| G13 | AUX 2 / Injector #8 | "Aux 2 (5A, G13)" and "Injector (AUX2) 8 (5A, G13)" [enum: auxOutputs, injectors] | |
| G14 | Injector #5 | "Injector 5 (5A, G14)" [enum: auxOutputs, injectors] | |
| G15 | Injector #2 | "Injector 2 (5A, G15)" [enum: auxOutputs, injectors] | |
| G16 | Ignition coil #2 | "Ignition output 2 (15A, G16)" [enum: ignitionOutputs] | |
| G17 | Power Ground | | |
| G18 | Ignition +12V | | switched supply (5 A fuse in the spec) [pdf: manual-black p4] |
| G19 | WBO Heater | Oxygen Sensor / heater | dedicated protected low side, 5 A [pdf: comparison p1; booklet p4] |
| G20 | AUX 4 / Tacho | "Aux 4 (5A, G20)" [enum: auxOutputs] | flyback diode; built-in pull-up to +12V [help: Outputs#Tachooutput] |
| G21 | AUX 1 / Injector #7 | "Aux 1 (5A, G21)" and "Injector (AUX1) 7 (5A, G21)" [enum: auxOutputs, injectors] | |
| G22 | Injector #6 | "Injector 6 (5A, G22)" [enum: auxOutputs, injectors] | |
| G23 | Injector #3 | "Injector 3 (5A, G23)" [enum: auxOutputs, injectors] | |
| G24 | Power Ground | | |

First two columns: [pdf: pinout-black p1]. The pinout lists the H-bridge pins as "Winding A/B"; the V3 lists call them HBRIDGE
A and B. Flyback diodes: the pinout footer lists AUX3, AUX4, AUX5 and AUX6, the wiring example and the idle help say the same.
[pdf: pinout-black p2; wiring-black p1; help: Idle#Airflow/Actuator]
Injector 7 and 8 exist only as AUX 1 and AUX 2: "Injector (AUX1) 7", "Injector (AUX2) 8" [enum: injectors, injectorIdx]. The help
says these two outputs lack a flyback circuit, which injector control needs. [help: Fueling#Injectors/Injectorsphase]

## 4. Pin counts and alternative functions

| Type | Pins | Count |
| --- | --- | --- |
| Injector (low side) | G7, G15, G23, G6, G14, G22 | 6 |
| AUX (low side) | G21, G13, G5, G20, G12, G4 | 6 |
| H-bridge half | G2, G10, G3, G11 | 4 (2 full bridges) |
| Ignition | G8, G16, G9, B14, B1, G1 | 6 |
| WBO heater | G19 | 1 |
| Analog | B31, B4, B17, B30, B35, B37 | 6 (plus CLT B5, TPS B18, IAT B32 = 9) |
| Switch to ground | B10, B23, B36 | 3 |
| EGT / knock | B2, B15 / B3, B16 | 2 / 2 |
| Trigger and speed | B8, B21, B7, B20 | primary, CAM 1, CAM 2, VSS |
| Flex fuel | B9 | 1 |
| WBO signals | B6, B19, B22, B33 | 4 |
| Serial / CAN | B11, B24 / B12, B25 | RS232 / CAN 2.0 |
| +5 V / sensor ground | B26, B34 / B29, B38, B39 | 2 / 3 |
| +12 V | B13 (battery), G18 (ignition) | 2 |
| Grounds | power B27, G17, G24; ECU B28 | 3 + 1 |

[pdf: pinout-black p1; manual-black p4]. Total 39 + 24 = 63, every pin used.

Alternative functions, each from the V3 definition or help:

- **Injector pins as AUX.** All six injector pins appear in every AUX output list, so an injector pin can be assigned
  to any function that uses these lists (flyback protection is a separate question, see section 3). [enum: auxOutputs]
- **Ignition pins as AUX.** Six more entries ("Ignition output n") appear only in the lists used by Fuel pump, Coolant fan,
  Check engine light, PWM tables, ALS actuator, shift throttle kicker, trans-brake output (list `auxOutputsIgnitionCanDash`:
  15 A texts, B14 and B1 for outputs 4 and 5) and by TC active output, AC fan, nitrous stage outputs (list
  `auxOutputsIgnition`: "10A" texts, B16 and B8, see section 11). V2.121 changelog: with "Coils without amplifier" the
  output is low side with several amps; with "Coils with built in amplifier" it is a high side +9 V output, 80 mA maximum,
  fit for an LED or a transistor stage only. [enum: auxOutputsIgnitionCanDash, auxOutputsIgnition; def: fuelPumpOutput,
  coolantFanOutput, checkEngineLightOutput, tcActiveOutput; pdf: changelog2 p9]
- **H-bridge pins as AUX.** The four H-bridge pins are separate outputs in every AUX list. H-bridge 1 mode
  (`hbridge1Mode` log channel): "Outputs", "DBW". H-bridge 2 mode: "Outputs", "EWG", "MQB signal on output A".
  [enum: auxOutputs; logdef: hbridge1Mode, hbridge2Mode]
- **DBW and EWG.** `dbwMode` (DBW / Parameters, "DBW Mode"): "Disable", "Use H-BRIDGE 1", "Use DUAL H-BRIDGE CAN", "Use ITB BMW module".
  `ewgOutput` (Boost / Parameters, "EWG output"): "Use H-Bridge 2", "Use CAN BUS". [enum: dbwMode, ewgOutput; menu: DBW/Parameters]
- **Stepper idle valve.** Types "Stepper" and "Unipolar stepper" exist; the output pins used are not named in the V3 help. The
  pinout names the H-bridge pins "Winding A/B", the Classic pinout names the same grey pins "Stepper motor". [enum: idleValveType;
  pdf: pinout-black p1, pinout-classic p1]. Which H-bridge the V3 stepper uses is not documented; test: drive the idle valve
  with Idle / Airflow / Actuator / Actuator type and watch Tools / Outputs assignment.
- **Digital inputs as switches.** CAM 1, CAM 2 and VSS can be user switch sources (sensor type Hall, pull-up on); the Flex Fuel
  pin can too (permanent 10k pull-up, so it needs "Invert switch": the channel is 1 when open). VSS, CAM 2 and Flex Fuel (not CAM 1) are also axle speed sources ("Freq. divider" in the axle settings).
  [help: Sensorsandinputs#Switches/Userswitches, Sensorsandinputs#VSSandGearbox/Drivenaxle]
- **EGT 1 as CLT.** "Use EGT 1 as CLT sensor" (Sensors and inputs / Temperature / Standard sensors) for air-cooled engines.
  [def: useEGT1asCLT]
- **Analog pull-ups as switch inputs.** An analog input with its pull-up on works as a switch to ground. [help: Sensorsandinputs] For the steps, see
  [inputs-switches.md](inputs-switches.md) section 5.

## 5. Output and input selection lists in the V3 definition

Texts quoted exactly from `version3_061.xml`. Values in brackets are the stored numbers. The same pin numbers appear in all lists.

- `auxOutputs` (idle valve outputs, tacho, speedometer, EGT alarm, VVT outputs, VTEC, frequency output, diff pump, BMW ITB, DSG
  reverse, paddle actuators): [0] None, [1] Aux 1 (5A, G21), [2] Aux 2 (5A, G13), [3] Aux 3 (5A, G5), [4] Aux 4 (5A, G20),
  [5] Aux 5 (5A, G12), [6] Aux 6 (5A, G4), [7] Injector 1 (5A, G7), [8] Injector 2 (5A, G15), [9] Injector 3 (5A, G23),
  [10] Injector 4 (5A, G6), [11] Injector 5 (5A, G14), [12] Injector 6 (5A, G22), [13] HBRIDGE1 A (6A, G2), [14] HBRIDGE1 B
  (6A, G10), [15] HBRIDGE2 A (6A, G3), [16] HBRIDGE2 B (6A, G11). [enum: auxOutputs]
- `auxOutputsBoost`: the same 17 entries (boost, CO2 outputs). `auxOutputsCanDash` adds [99] CAN-Bus (shift light, main relay,
  AC clutch, starter). `auxOutputsCheckEngine`: adds [99] CAN-Bus, [100] Check engine lamp, [101] Act as virtual output.
  [enum: auxOutputsBoost, auxOutputsCanDash, auxOutputsCheckEngine]
- `auxOutputsIgnitionCanDash` (fuel pump, coolant fan, check engine light, PWM tables): the 17 entries, then [17] Ignition output
  1 (15A, G8), [18] Ignition output 2 (15A, G16), [19] Ignition output 3 (15A, G9), [20] Ignition output 4 (15A, B14), [21]
  Ignition output 5 (15A, B1), [22] Ignition output 6 (15A, G1), [99] CAN-Bus. [enum: auxOutputsIgnitionCanDash]
- `auxOutputsIgnition` (TC active, AC fan, nitrous stages): [17] to [22] read "Ignition output 1 (10A, G8))", "Ignition output 2 (10A, G16))",
  "Ignition output 3 (10A, G9))", "Ignition output 4 (10A, B16))", "Ignition output 5 (10A, B8))", "Ignition output 6 (10A, G1))" (double
  closing bracket as shipped). [enum: auxOutputsIgnition]
- `ignitionOutputs` (ignition cylinder 1 to 8 assignment, Ignition / Coils / Ignition outputs): [0] None and "Ignition output 1 (15A,
  G8)" to "Ignition output 6 (15A, G1)" with B14 and B1 for 4 and 5. Variables `ignCyl1` to `ignCyl8` all use this six-entry list, so
  on an 8-cylinder engine some outputs serve two cylinders [assumed; the V3 ignition help is the place to confirm]. [enum: ignitionOutputs; menu: Ignition/Coils/Ignition outputs]
- `injectors`: [0] None, "Injector 1 (5A, G7)" to "Injector 6 (5A, G22)", [7] "Injector (AUX1) 7 (5A, G21)", [8] "Injector (AUX2) 8
  (5A, G13)". Cylinder to injector (`injCyl1` to `injCyl8`) uses `injectorIdx`: "Injector 1" to "Injector 6", "Injector 7 (Aux 1)", "Injector 8 (Aux 2)".
  [enum: injectors, injectorIdx]
- `analogInputs` (check inputs, load cell): [0] None, [7] Analog input 1 (B31), [6] Analog input 2 (B4), [5] Analog input 3 (B17), [4]
  Analog input 4 (B30), [11] Analog input 5 (B35), [13] Analog input 6 (B37). `analogInputsMAP` starts with [14] "Internal MAP analog input".
  `tpsInputs`: [0] TPS plus the six. `ppsInputs`: [0] Disable, [1] TPS plus the six and [200] to [211] "Analog input CAN 1" to "12".
  [enum: analogInputs, analogInputsMAP, tpsInputs, ppsInputs]
- `analogInputsCAN` (most sensor inputs): [0] None, the six analog inputs and [200] to [211] "Analog input CAN 1" to "Analog input CAN 12".
  The log has CAN Analog 1 to 8 only. [enum: analogInputsCAN; logdef: CANain8]
- `switches` and relatives: [0] None, [255] Always active (not in every list), [1] Switch 1 (B10), [2] Switch 2 (B23), [3] Switch 3 (B36),
  [4] to [11] User switch 1 to 8, [20] to [31] Fn 1 to Fn 12, [40] to [42] MUX switch 1 to 3, [120] to [127] BT switch 1 to 8, [50] to [69] CAN switch
  1 to 20, [70] to [89] CAN switch 1 to 20 inverted, [90] to [105] Latching switch 1 A to 4 D, [252] Clutch pedal, [251] Brake pedal, [253] Rx switch.
  `switchesInputs` (user switch sources): the six analog inputs, CAN analog, [26] Flex fuel input, [23] CAM 1 input, [24] CAM 2 input,
  [25] VSS input, [27] Rx switch. [enum: switches, switchesInputs]
- Pull-up lists: analog inputs `analogInputPuPd`: [0] 1M Pulldown, [1] 4K7 Pulldown, [2] 4K7 Pullup; digital inputs `pupdList`: [0] None, [1] Pullup 4K7,
  [2] Pullup 1K, [3] Pullup 820 Ohm, [4] Pulldown 4K7, [5] Pulldown 1K, [6] Pulldown 820 Ohm. [enum: analogInputPuPd, pupdList]

## 6. WBO sensor connector (LSU 4.2, LSU 4.9)

Pinout page 2 gives the sensor-side connector pin numbers (Bosch connector) against EMU signal names:

| Sensor pin | LSU 4.2 | Sensor pin | LSU 4.9 |
| --- | --- | --- | --- |
| 1 | WBO Vs | 1 | WBO Ip |
| 2 | WBO Rcal | 2 | WBO VGND |
| 3 | WBO Heater +12V (fused) | 3 | WBO Heater |
| 4 | WBO Heater | 4 | WBO Heater +12V (fused) |
| 5 | WBO VGND | 5 | WBO Rcal |
| 6 | WBO Ip | 6 | WBO Vs |

[pdf: pinout-black p2]. ECU pins from the help drawings: LSU 4.2: B6 to sensor 1, B22 to 2, G19 to 4, B33 to 5, B19 to 6, sensor 3 to
+12V through a 3 A fuse. LSU 4.9: B19 to sensor 1, B33 to 2, G19 to 3, B22 to 5, B6 to 6, sensor 4 to +12V through a 3 A fuse. LSU 4.9
on a main board older than revision "O": 150 kOhm from B6 (WBO Vs) to B26 (+5V). [client: Resources/Help/EN/Images/lsu42.png, Resources/Help/EN/Images/lsu49.png,
Resources/Help/EN/Images/lsu49_resistor.PNG; help: Sensorsandinputs#OxygenSensor; pdf: manual-black p8]
The two sensor pin tables are consistent with these drawings (LSU 4.9 sensor pin 3 heater is G19, pin 4 the fused +12 V).

## 7. Pins used by the shipped wiring examples

**Wiring example "EMU Black V2 Wiring Example: Wiring Diagram for 4-Cylinder Engine with DBW and Dual VVT Camshafts", ver. 1.4**
(source [pdf: wiring-black p1]), pins read from the page image:

| Function in the example | Pins |
| --- | --- |
| LSU 4.9: Ip, Vs, Rcal, VGND, heater | B19, B6, B22, B33, G19 |
| Fuel pressure, oil pressure | Analog 6 (B37), Analog 5 (B35) |
| DBW throttle sensors (pot, pot inverse) | Analog 2 (B4), Analog 3 (B17) |
| DBW motor | H-bridge 1A (G2), 1B (G10) |
| CLT, IAT | B5, B32 (pull-ups 2K2 drawn) |
| Accelerator pedal | TPS (B18) and Analog 1 (B31) |
| Sensor supply and ground | +5V B26 and B34, Sensor GND B38 and B29 |
| Knock 1 | B3 (shielded) |
| Crank (VR or Hall) | Primary B8 |
| CAM intake, CAM exhaust | Secondary B21, CAM #2 B7 |
| Power grounds | B28, B27, G17, G24 (single engine point, 16 gauge minimum) |
| Injectors 1 to 4 | G7, G15, G23, G6 (high-z only) |
| VVT intake, VVT exhaust | Auxiliary 5 (G12), Auxiliary 6 (G4) |
| Ignition 1 to 4 (passive coils) | G8, G16, G9, B14 |
| Tacho, radiator fan relay, fuel pump relay | Auxiliary 4 (G20), 2 (G13), 3 (G5) |
| Supplies | B13 through a 20 A fuse; G18 through any fuse (under 1 mA) |
| CAN 1 high and low | labelled A31 and A32 in the drawing (see section 11); 120 R at both ends |

The example is V2 style: the pedal is on TPS and the throttle sensors are on analog inputs; V3 help says the reverse (throttle on TPS,
pedal free). [help: DBW; pdf: migration p7]

Other drawings:

- V3 help DBW drawing: throttle motor G2 and G10; throttle TPS main B18 and check B31; pedal B4 and B17; +5V B26; sensor GND B38.
  [client: Resources/Help/EN/Images/dbwWiringDiagram.png]
- V3 help tacho drawing: G20 to the tachometer, grounds G17, G24, B27. Speedometer drawing: G10 (H-bridge 1B). Fuel pump drawing:
  G21 to a relay. [client: Resources/Help/EN/Images/Outputs/tacho_wiring.JPG, Resources/Help/EN/Images/Outputs/speedometer_wiring.JPG,
  Resources/Help/EN/Images/Outputs/pump_fun_wiring.JPG]
- EDL-1 logger: GND to B39, EDL-1 RXD to B11, EDL-1 TXD to B24, power to B26 (+5 V). ADU over CAN: B25 CAN L, B12 CAN H.
  [pdf: edl1 p5; adu-black p2]
- Bluetooth, CAN modules and keypads: wiring is in [shared-can-modules.md](shared-can-modules.md) and [shared-can-io.md](shared-can-io.md).

## 8. Analog multiplexer wiring (mux-black, mux-classic)

One-page drawing "mux switch wiring diagram", rev 1, dated 28/05/2018, wire size for the MUX board 22 AWG. [pdf: mux-black p1; mux-classic p1]

| Signal | EMU Black | EMU Classic |
| --- | --- | --- |
| +5V VCC | B26 | B23 |
| SGROUND (GND) | B39 | B18 |
| ANALOG IN #4 (ADC) | B30 | B19 |
| ECU GROUND | B28 | B17 |
| SWITCHED 12V | G18 through a switch and a 2 A fuse | G18 through a switch and a 3 A fuse |
| BATTERY 12V | B13 through a 2 A fuse | none (Classic has no battery pin) |

The MUX board has three switches. The V3 help gives the resistor network: each switch to ground through 10K, 4K7 and 2K2, joined to one
analog input and to +5V through 2K2, 1% resistors, switches to sensor ground. In the software the board is "MUX Switch" (Sensors and inputs /
Switches / MUX Switch): "MUX Switch enabled", "MUX Switch input" (any analog input or CAN analog input), invert flags; result "MUX switch
1" to "3". [client: Resources/Help/EN/Images/muxSwitch.png; help: Sensorsandinputs#Switches/MUXSwitch; def: muxSwitchEnable, muxSwitchInput]
Classic text: up to 3 switches on one analog input, 1% resistors and sensor ground advised. [pdf: manual-classic p52]
The drawing uses analog input 4 for both; any other analog input is possible in software. [def: muxSwitchInput]

## 9. EMU Classic pinout (48 pins), Classic to Black pin map

Two 24-pin connectors, black and grey. Black connector (B):

| Pin | Name | Definition text (version1_227) |
| --- | --- | --- |
| B1 | EGT in #1 | |
| B2 | Knock Sensor in #1 | |
| B3 | Analog In #2 | "Analog input #2 (B3)" |
| B4 | CLT In | |
| B5 | WBO Vs | |
| B6 | Camsync In #2 | "CAM #2 input (B6)" [enum1: flexFuelInput] |
| B7 | Primary trigger In | |
| B8 | Ignition coil #5 | "Ignition output 5 (10A, B8)" |
| B9 | EGT in #2 | |
| B10 | Knock Sensor in #2 | |
| B11 | Analog In #3 | "Analog input #3 (B11)" |
| B12 | TPS In | |
| B13 | WBO Ip | |
| B14 | VSS In | "VSS input (B14)" [enum1: flexFuelInput] |
| B15 | Camsync In #1 | |
| B16 | Ignition coil #4 | "Ignition output 4 (10A, B16)" |
| B17 | ECU Ground | |
| B18 | Sensor Ground | |
| B19 | Analog In #4 | "Analog input #4 (B19)" |
| B20 | Analog In #1 | "Analog input #1 (B20)" |
| B21 | IAT In | |
| B22 | WBO Vs/Ip | sensor pin 5 "WBO Vs/Ip" [pdf: pinout-classic p2] |
| B23 | +5V supply | |
| B24 | Power Ground | |

Grey connector (G): G1 Ignition coil #6, G2 Stepper motor #1 (A), G3 Stepper motor #2 (A), G4 AUX 6, G5 AUX 3, G6 Injector #4, G7 Injector
#1, G8 Ignition coil #1, G9 Ignition coil #3, G10 Stepper motor #1 (B), G11 Stepper motor #2 (B), G12 AUX 5, G13 AUX 2, G14 Injector #5,
G15 Injector #2, G16 Ignition coil #2, G17 Power Ground, G18 Power +12V, G19 WBO Heater, G20 AUX 4 / Tacho, G21 AUX 1, G22 Injector #6,
G23 Injector #3, G24 Power Ground. The manual table spells the stepper rows "winding A" and "winding B". [pdf: pinout-classic p1;
manual-classic p11] Definition texts for the grey connector: "Aux 1 (5A, G21)" to "Aux 6 (5A, G4)", "Injector 1 (5A, G7)" to "Injector 6
(5A, G22)", "Stepper 1A (1A, G2)", "Stepper 1B (1A, G10)", "Stepper 2A (1A, G3)", "Stepper 2B (1A, G11)", "Igntion output 1 (10A, G8))" to
"Igntion output 6 (10A, G1))" (vendor spelling "Igntion"), plus [99] "Can bus" or "CAN-Bus" and [100] "Check engine lamp" in the lists that have them.
[enum1: auxOutputs, auxOutputsIgnition, auxOutputsCheckEngine, injectors, ignitionOutputs]
Classic `ignitionOutputs` also offers pairs: "Ignition output 1 + 2 (G8 + G16)", "3 + 4 (G9 + B16)", "5 + 6 (B8 + G1)", "1 + 4 (G8 + B16)",
"3 + 2 (G9 + G16)", "1 + 6 (G8 + G1)", "5 + 2 (B8 + G16)", "3 + 6 (G9 + G1)". [enum1: ignitionOutputs]
Classic analog list: "Analog input #1 (B20)" [7], "#2 (B3)" [6], "#3 (B11)" [5], "#4 (B19)" [4]; `analogInputsAll` adds "inverted" entries, MUX
switch 1 to 3, "CAM #2 input", CAN analog, BT switches. [enum1: analogInputs, analogInputsAll]

**Same function, different pin (Black B/G number against Classic number).** Grey connector pins are identical except the function name of
G2, G3, G10, G11 (H-bridge versus stepper) and G18 (Ignition +12V versus Power +12V).

| Function | Black | Classic | Function | Black | Classic |
| --- | --- | --- | --- | --- | --- |
| Ignition coil #4 | B14 | B16 | Analog In #1 | B31 | B20 |
| Ignition coil #5 | B1 | B8 | Analog In #2 | B4 | B3 |
| EGT in #1 | B2 | B1 | Analog In #3 | B17 | B11 |
| EGT in #2 | B15 | B9 | Analog In #4 | B30 | B19 |
| Knock #1 | B3 | B2 | CLT In | B5 | B4 |
| Knock #2 | B16 | B10 | TPS In | B18 | B12 |
| Camsync #2 | B7 | B6 | IAT In | B32 | B21 |
| Primary trigger | B8 | B7 | WBO Vs | B6 | B5 |
| Camsync #1 | B21 | B15 | WBO Ip | B19 | B13 |
| VSS In | B20 | B14 | +5V supply | B26, B34 | B23 |
| ECU Ground | B28 | B17 | Sensor Ground | B29, B38, B39 | B18 |
| Power Ground (black) | B27 | B24 | Power Ground (grey) | G17, G24 | G17, G24 |

Collisions when a Classic harness meets a Black: Black B8 is the primary trigger, Classic B8 is coil 5; Black B16 is knock 2, Classic B16
is coil 4; Black B17 is analog 3, Classic B17 is ECU ground; Black B19 is WBO Ip, Classic B19 is analog 4; Black B1 is coil 5, Classic B1 is
EGT 1. [pdf: pinout-black p1, pinout-classic p1]
The Classic has no pins for CAN, RS232, flex fuel, the three switch inputs, a battery +12V, WBO Rcal or the extra analog inputs 5 and 6;
see [hardware.md](hardware.md) for what replaces them (extension port, CAN module). Classic WBO sensor connector (LSU 4.2): 1 WBO Vs,
2 WBO Rcal, 3 WBO Heater +12V (fused), 4 WBO Heater, 5 WBO Vs/Ip, 6 WBO Ip. [pdf: pinout-classic p2]
Classic extension port (5 pins): 1 RXD, 2 TXD, 3 +3.3V, 4 GROUND, 5 +5V. CAN module port (6 pins): 1 CAN L, 2 EXT ANALOG #1, 3 EXT ANALOG #2,
4 EXT ANALOG #3, 5 CAN H, 6 EXT ANALOG #4. [pdf: manual-classic p122; can-classic p1] DBW module connector (Delphi tower / Superseal):
A or 1 red ignition +12 V (7.5 A fuse), B or 2 black power ground, C or 3 brown EMU ground, D or 4 yellow input from an Injector, AUX or Stepper
output, E or 5 orange motor -, F or 6 blue motor +. [pdf: dbw-module p2; manual-classic p112] Classic EGT: B1 and B9 with sensor ground B18.
[pdf: manual-classic p49]

## 10. V2 and Classic differences

- **EMU Black V2** uses the same hardware and pins. Its lists: `ignitionOutputs` has 15 entries besides None, six singles with B14 and B1 for coils 4 and 5
  and pairs "Ignition output 1 + 2 (G8 + G16)", "3 + 4 (G9 + B14)", "5 + 6 (B1 + G1)", "1 + 4 (G8 + B14)", "3 + 2 (G9 + G16)", "1 + 6 (G8 + G1)", "5 + 2 (B1 + G16)",
  "3 + 6 (G9 + G1)", "4 + 5 (B14 + B1)"; V3 has only the six singles. V2 `knockInput` option 0 is "No sampling" like Classic. `analogInputsAll` in V2 lists the switches as "Switch #1 (B10)" and so on
  and "inverted" entries; its inverted analog 1 entry reads "Analog input #1 inverted (B30)" (vendor slip, the pin is B31). V2 analog input
  names use "#" ("Analog input #1 (B31)"), V3 does not. [enum2: ignitionOutputs, analogInputsAll, analogInputs]
- V2 menu text for the analog pull-ups is "Ain#1 Pullup 4K7" under Sensors setup / Analog inputs; V3 says "Ain 1 Pullup / Pulldown" under Sensors and
  inputs / Analog inputs. The option texts are the same three. [menu2: Sensors setup/Analog inputs; enum2: analogInputPuPd]
- V2 `extensionPortDevice` has [4] "ECUMASTER logger EDL-1" and [5] "ECUMASTER logger V2 EDL-1 (EDL-1 firmware 1.08 or higher)"; V3 has
  only [4] "ECUMASTER logger EDL-1 (firmware 1.19 or higer)". [enum2: extensionPortDevice]
- **Classic** pins and names: section 9. Classic output texts: "Stepper 1A (1A, G2)" where V2 and V3 say "HBRIDGE1 A (6A, G2)". Classic `knockInput` option 0 is
  "No sampling" (V3: "Disable"). Classic `oxygenSensorType`: Narrow band, Wide band (LSU 4.2), External controller. [enum1: auxOutputs, knockInput, oxygenSensorType]
  The Classic definition and manual have no pull-up choice on analog inputs: pull-ups on trigger and VSS inputs are on/off (`primTrigPullup` type bool, 2 kOhm).
  [def1: primTrigPullup, VSSPullup; pdf: manual-classic p32]
- Classic flex fuel has no pin: "Sensor input" (Flex Fuel / Parameters) picks "CAM #2 input (B6)" or "VSS input (B14)". [enum1: flexFuelInput; menu1: Flex Fuel/Parameters]

## 11. Conflicts between the sources

- **Pins 4 and 5 of the ignition lists.** V3 `auxOutputsIgnition` and `auxOutputsCheckEngineIgn` say "Ignition output 4 (10A, B16)" and "Ignition output 5 (10A,
  B8)". On the Black, B16 is knock input 2 and B8 is the primary trigger; coils 4 and 5 are B14 and B1 (pinout, `ignitionOutputs`, `auxOutputsIgnitionCanDash`, wiring example).
  The B16 and B8 pins are the Classic coil positions. Treat the "10A" lists as stale labels; the stored values 17 to 22 are the same numbers in every list.
  [enum: auxOutputsIgnition, auxOutputsCheckEngineIgn, ignitionOutputs; pdf: pinout-black p1, pinout-classic p1]
- **CAN pins.** The wiring example labels CAN as "A31" and "A32". The Black connectors have no A31 or A32; the pinout and the ADU note give CAN H B12 and CAN L B25.
  [pdf: wiring-black p1, pinout-black p1, adu-black p2]
- **B28.** The wiring example labels B28 "Power GND" in a list of four (B28, B27, G17, G24); the pinout and manual name B28 "Ecu Ground" (separate from power ground). [pdf: wiring-black p1; manual-black p7]
- **Ignition rating.** Pinout footer: ignition 7 A (15 A peak); definition texts "15A" (and "10A" in the stale lists); booklet "6 outputs 15A". [pdf: pinout-black p2; booklet p4]
- **H-bridge rating.** Pinout footer 6.5 A, definition texts 6A, manual "up to 7A", booklet "lower than 6,5 A" for throttles, boost help "must not exceed 8A". [pdf: pinout-black p2; manual-black p4]
- **Analog pull-up range.** `an1Pullup` to `an6Pullup` in the definition have max 1 while the list has three options; the V3 base map stores `an4Pullup` 1.
  A max in a definition is not a bound on the stored value (a base map stores `oxygenSensorType` 2 against max 1). [def: an4Pullup, oxygenSensorType; maps: AUDIA3_R32_BUB_FW_3_057_V1]
- **Help versus definition, Hall pull-up.** V3 help text says "a 2K pull-up to +5V can be activated" [help: Sensorsandinputs#Digitalinputs/Primarytrigger]; the list offers 4K7, 1K and 820 Ohm pull-ups, and the same help recommends 1K. Use the list. [enum: pupdList]

## Flaws to look for

- A project or harness drawing that puts coil 4 on B16 or coil 5 on B8 (Classic positions) on a Black: B16 is knock 2 and B8 the primary trigger.
- An `an1Pullup` to `an6Pullup` of 0 ("1M Pulldown") on an NTC or switch input: the input floats to ground and the pull-up was never enabled; stored value 2 is "4K7 Pullup".
- A CAN H or CAN L wire on A31 or A32 copied from the wiring example: those labels are not Black pins.
- A V3 DBW project wired like the V2 example (pedal on TPS, throttle on Analog 2 and 3) without the TPS and PPS inputs reassigned in Sensors and inputs / TPS, PPS.
- A tacho or speedometer on an AUX without pull-up when the dash needs a high level: only AUX 4 (G20) has the pull-up named in the help.
- A function on Injector 7 or 8 while AUX 1 or AUX 2 is used for something else: they are the same pins (G21, G13).
- A function assigned to an ignition output that also drives a coil in "Ignition / Coils / Ignition outputs" (red in Tools / Outputs assignment).
- A Classic base map loaded on a Black harness (or the reverse) with pin-based choices (ignition pairs, Classic analog numbers): section 9 table.

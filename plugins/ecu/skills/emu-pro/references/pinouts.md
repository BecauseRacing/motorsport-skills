# EMU PRO: pinouts

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Scope, revisions and connectors
- 2. Type codes and electrical limits
- 3. Project index numbers
- 4. Pin tables: connectors A, B, C, D
- 5. Differences between PRO-8 and PRO-16 pins
- 6. GDI Driver pinout
- 7. Name conflicts between sources
- Flaws to look for

Electrical and wiring context is in [hardware.md](hardware.md). Sensor input configuration is in [sensors.md](sensors.md).

## 1. Scope, revisions and connectors

- One file holds both ECUs. Connectors A, B and C of the PRO-8 list the same 94 pins with the same names as connectors
  A, B and C of the PRO-16 (compared row by row, every row also checked against the PDF page images). The PRO-8 has no
  connector D. [pdf: pinout8 p4-6], [pdf: pinout16 p4-7]
- The PRO-16 pinout applies to boards Rev.F or newer, serial numbers 101-2242-xxxxx and higher; the board revision is
  shown in Help / About after connecting. The PRO-8 pinout names no board revision. How older PRO-16 boards differ is
  not documented. [pdf: pinout16 p1]
- Connector series AMP SUPERSEAL 1.0. A: 4-1437290-1, 34 positions. B: 1473416-1, 26 positions. C: 4-1437290-0, 34
  positions. D (PRO-16 only): 3-1437290-7, 26 positions. Terminals: 1-1437284-0 (14-16 AWG), 3-1447221-3 (16-18 AWG),
  3-1447221-4 (20 AWG), 3-1447221-5 (22 AWG). The pinouts list 94 positions on the PRO-8 (34 + 26 + 34) and
  120 on the PRO-16; the comparison sheet says "96 pins" for the PRO-8, which does not match its 94 pin rows
  (contradiction, not resolved). [pdf: pinout16 p1], [pdf: pinout8 p1], [pdf: comparison p1]
- Pin counts per type, PRO-8 / PRO-16: power GND 5 / 6, analog GND 1 / 2, digital GND 2 / 2, +12V supply 2 / 2, +5V
  source pins 4 / 4, digital inputs 8 / 10, analog inputs 16 / 20, precision analog 4 / 8, injectors 8 / 16, ignition
  8 / 12, auxiliary 12 / 16, H-bridge outputs 6 / 8. [pdf: pinout8 p1-3], [pdf: pinout16 p1-3]

## 2. Type codes and electrical limits

Codes used in the tables of section 4. Limits are the vendor figures for the whole type.

- INJ: Low side. Low or high impedance injectors, peak and hold directly. Also usable as an auxiliary output (on/off,
  PWM, current control). Load Hi-Z or GND. Short circuit and overcurrent protection, open load detection, current
  measurement, integrated flyback diode. Turn-off clamp 36 V. Max PWM 2000 Hz. Max peak current 8 A, max constant
  current 5 A. [pdf: pinout16 p3]
- IGN: Active or passive coils, type set in software. Active coil control level 8 V (12 V on outputs 11 and 12), max
  80 mA for active coils. Max peak current 15 A. Ignition 11 and 12 (PRO-16) drive active coils only and share pins
  D14 and D20 with H-bridge 4A and 4B. [pdf: pinout16 p3], [pdf: pinout8 p3]
- AUX: Low side. On/off, PWM or current control. Load Hi-Z or GND. Short circuit and overcurrent protection, open load
  detection, current measurement, integrated flyback diode, integrated 10 kOhm pull-up to +12 V. Max PWM 2000 Hz. Max
  constant current 5 A. Auxiliary 1 to 4 can be WBO heaters. [pdf: pinout16 p3]
- HB: Push-pull. One output alone or both outputs of a bridge as a full H-bridge. Single output mode: only 1B, 2B, 3B,
  4B can use PWM. Load to +12 V or GND. Short circuit, overcurrent and overtemperature protection, configurable
  current limit. Max PWM 8000 Hz. Max constant current 7 A. Supplied from the +12V supply pins. [pdf: pinout16 p1],
  [pdf: pinout16 p3]
- DIG: VR, Hall or magnetoresistive sensors, between input and digital GND. Threshold 0 to 5 V. Pull: disabled, 1 kOhm
  up or 1 kOhm down. Filter: disabled, low, medium, high. Digital 1 is the crank input (max 120 V); the others max 50 V.
  Turboshaft sensors only on Digital 5 and 6. Digital 7 shares its threshold with Digital 9, Digital 8 with Digital 10
  (PRO-16). [pdf: pinout16 p2]
- ANA: 0 to 5 V measured, 12 bit, 500 Hz, max input 20 V, between input and analog GND. Pull per pin (Note column):
  disabled, up or down; analog 15 and 16 have no pull-down. Analog 1 is the MAP input. [pdf: pinout16 p2]
- PREC: 16 bit, 40 Hz "measurement frequency", max input 5 V. The PDFs give a range of 0-512 mV or 0-5 V, but the
  261 definition offers only " 512" (mV) and a per-chip sample rate of only "250" (sps; how it relates to the 40 Hz is
  not documented, see [sensors.md](sensors.md)); the other options are removed items, so 0-5 V is not selectable
  (contradiction, see [hardware.md](hardware.md) section 10). Pull: disabled, 10 kOhm up or 10 kOhm down. Type K
  thermocouple with cold junction compensation. Differential between adjacent inputs 1+2, 3+4, 5+6, 7+8 (PRO-8: 1+2,
  3+4). [pdf: pinout16 p3], [pdf: pinout8 p3], [enum: ePrecisionAnalogRange], [enum: ePrecisionAnalogRate]
- KNK: Knock sensor voltage, between input and analog GND. Gain and filter frequency configurable. Max input 14 V.
  [pdf: pinout16 p2]
- WBO: Two LSU 4.9 controllers, four pins each (IP, VS, RCAL, VGND). Heaters use Auxiliary 1 to 4. [pdf: pinout16 p3]
- PWR: +12V supply: powers the ECU and the H-bridges, constant or switched; delayed turn-off works only with a
  constant supply. [pdf: pinout16 p1]
- SW12: +12V switched: input that switches the ECU on or off; feed it from after the ignition switch. [pdf: pinout16 p1]
- PGND: All power ground pins go to the main ground point; ECU supply and the current of every output switched to
  ground flow through them. [pdf: pinout16 p1]
- DGND, AGND: Digital signals (frequency, duty, switches) go between the digital input and digital GND; analog signals
  between the analog input and analog GND. Do not connect either to the external ground point or to other grounds.
  [pdf: pinout16 p1]
- 5V-A, 5V-B: Two separate +5 V sensor supplies, A and B. The pinout PDFs give up to 2 A per source (see section 7).
  [pdf: pinout16 p1]
- CAN1: Fixed 1 Mbps. The only bus for PC software. No internal termination. [pdf: pinout16 p2]
- CAN2: 125, 250, 500 or 1000 kbps, software controlled termination resistor. [pdf: pinout16 p2]
- LIN, USB: LIN network for peripheral LIN devices. USB D-/D+ connect a flash drive for logging; pins B9 to B12 are
  the group for a USB socket. [pdf: pinout16 p2]

## 3. Project index numbers

The project file and the definition XML identify a pin by a resource index, not by connector pin. Inputs and outputs
are separate number spaces: Analog 1 (input 11) and Injector 1 (output 11) share the number 11.

- Inputs: Digital 1 to 10 = 1 to 10 (Digital 1 is its own list, the crank input). Analog 1 to 20 = 11 to 30. Precision
  analog 1 to 8 = 31 to 38. WBO 1, 2 = 39, 40. CAN I/O Switch 1 to 8 = 55 to 62. CAN I/O Analog 1 to 8 = 63 to 70.
  SENT 1 to 4 Channel A = 81 to 84, Channel B = 85 to 88. [enum: eDigitalInputIndex], [enum: eAnalogInputIdx],
  [enum: ePrecisionAnalogInputIdx], [enum: eLambdaInputIdx], [enum: eCSBSwitchAnalogInIdx], [enum: eSENTInputIdx]
- Outputs: Ignition 1 to 10 = 1 to 10, Ignition 11 = 55, Ignition 12 = 56. Injector 1 to 16 = 11 to 26. Auxiliary 1 to
  16 = 27 to 42. H-bridge 1A to 4A = 43 to 46, 1B to 4B = 47 to 50, full H-bridge 1 to 4 = 51 to 54. LIN = 72.
  [enum: eIgnitionOutputIdx], [enum: eInjectorOutputIdx], [enum: eAuxiliaryOutputIdx], [enum: eHbridgeOutputAIdx],
  [enum: eHbridgeOutputBIdx], [enum: eHbridgeOutputIdx], [enum: eLinOutputIdx]

- The definition marks the PRO-16-only items with `hardware="PRO16"`: Digital 9 and 10, Analog 17 to 20, Precision
  analog 5 to 8, Ignition 9 to 12, Injector 9 to 16, Auxiliary 13 to 16, H-bridge 4A, 4B and 4. The client limits a
  PRO-8 project to the PRO-8 hardware (added in client 91.1); whether the flagged items are hidden or only rejected is
  not documented. [enum: eDigitalInputIndex], [enum: eInjectorOutputIdx], [pdf: changelog p46]
- PWM output lists contain Auxiliary, Injector and H-bridge B outputs only, never H-bridge A outputs; this matches the
  PDF rule "only 1B, 2B, 3B, 4B can use PWM". [enum: ePwmOutputIdx]
- The project header carries `variant="16"` or `variant="8"`; the shipped Mini R56 N14 map is variant 8, the other six
  are variant 16. "File / Change target device" switches an offline project between the two. [maps: Mini R56 N14],
  [maps: Camaro Gen6 LT1 LT4], [pdf: guide p8]

## 4. Pin tables: connectors A, B, C, D

Columns: pin, name as the PDF prints it, type code (section 2), project index (id=value from the definition; where no id
exists the item name is shown), note. Connector D exists on the PRO-16 only. [pdf: pinout16 p4-7], [pdf: pinout8 p4-6]

### Connector A

| Pin | Name (PDF) | Type | Project index (def id=value) | Note |
| --- | --- | --- | --- | --- |
| A1 | Ignition 8 | IGN | IGN8=8 |  |
| A2 | Injector 1 | INJ | INJ1=11 |  |
| A3 | Injector 2 | INJ | INJ2=12 |  |
| A4 | Injector 3 | INJ | INJ3=13 |  |
| A5 | Injector 4 | INJ | INJ4=14 |  |
| A6 | Injector 5 | INJ | INJ5=15 |  |
| A7 | Injector 6 | INJ | INJ6=16 |  |
| A8 | Injector 7 | INJ | INJ7=17 |  |
| A9 | Injector 8 | INJ | INJ8=18 |  |
| A10 | Ignition 7 | IGN | IGN7=7 |  |
| A11 | Power GND | PGND |  |  |
| A12 | +5V source A | 5V-A |  |  |
| A13 | Digital 2 | DIG | D2=2 | max 50 V |
| A14 | Digital 4 | DIG | D4=4 | max 50 V |
| A15 | Digital 8 | DIG | D8=8 | max 50 V |
| A16 | Digital 6 (turbo) | DIG | D6=6 | turboshaft capable, max 50 V |
| A17 | Power GND | PGND |  |  |
| A18 | Ignition 6 | IGN | IGN6=6 |  |
| A19 | Power GND | PGND |  |  |
| A20 | Digital GND | DGND |  | digital sensors only |
| A21 | Digital 1 (crank) | DIG | D1=1 | crank only, max 120 V |
| A22 | Digital 3 | DIG | D3=3 | max 50 V |
| A23 | Digital 7 | DIG | D7=7 | max 50 V |
| A24 | Digital 5 (turbo) | DIG | D5=5 | turboshaft capable, max 50 V |
| A25 | Auxiliary 9 | AUX | AUX9=35 |  |
| A26 | Ignition 5 | IGN | IGN5=5 |  |
| A27 | Ignition 4 | IGN | IGN4=4 |  |
| A28 | Ignition 3 | IGN | IGN3=3 |  |
| A29 | Ignition 2 | IGN | IGN2=2 |  |
| A30 | Ignition 1 | IGN | IGN1=1 |  |
| A31 | CAN 1 high (PC comm) | CAN1 |  | fixed 1 Mbps, PC link, no termination |
| A32 | CAN 1 low (PC comm) | CAN1 |  | fixed 1 Mbps, PC link, no termination |
| A33 | CAN 2 high | CAN2 |  | speed and termination in software |
| A34 | CAN 2 low | CAN2 |  | speed and termination in software |

### Connector B

| Pin | Name (PDF) | Type | Project index (def id=value) | Note |
| --- | --- | --- | --- | --- |
| B1 | Auxiliary 1 (WBO heater) | AUX | AUX1=27 | can be a WBO heater |
| B2 | Auxiliary 2 (WBO heater) | AUX | AUX2=28 | can be a WBO heater |
| B3 | Auxiliary 3 (WBO heater) | AUX | AUX3=29 | can be a WBO heater |
| B4 | Auxiliary 4 (WBO heater) | AUX | AUX4=30 | can be a WBO heater |
| B5 | Auxiliary 5 | AUX | AUX5=31 |  |
| B6 | Auxiliary 6 | AUX | AUX6=32 |  |
| B7 | Auxiliary 7 | AUX | AUX7=33 |  |
| B8 | +12V supply | PWR |  |  |
| B9 | Digital GND (flash drive) | DGND |  | digital sensors only; USB ground |
| B10 | USB D- (flash drive) | USB |  | flash drive data |
| B11 | USB D+ (flash drive) | USB |  | flash drive data |
| B12 | +5V source A (flash drive) | 5V-A |  | USB drive supply |
| B13 | Auxiliary 8 | AUX | AUX8=34 |  |
| B14 | +12V supply | PWR |  |  |
| B15 | +12V switched | SW12 |  | ECU on/off input |
| B16 | Knock sensor 1 | KNK | Knock sensor 1=1 | max 14 V; between input and analog GND |
| B17 | Knock sensor 2 | KNK | Knock sensor 2=2 | max 14 V; between input and analog GND |
| B18 | WBO 2 VGND (LSU 4.9) | WBO | WBO 2=40 | LSU 4.9 pin 2 (IPN/VM) |
| B19 | Power GND | PGND |  |  |
| B20 | WBO 1 IP (LSU 4.9) | WBO | WBO 1=39 | LSU 4.9 pin 1 (APE/IP) |
| B21 | WBO 1 VS (LSU 4.9) | WBO | WBO 1=39 | LSU 4.9 pin 6 (UN/RE) |
| B22 | WBO 1 RCAL (LSU 4.9) | WBO | WBO 1=39 | LSU 4.9 pin 5 (RT/IA) |
| B23 | WBO 1 VGND (LSU 4.9) | WBO | WBO 1=39 | LSU 4.9 pin 2 (IPN/VM) |
| B24 | WBO 2 IP (LSU 4.9) | WBO | WBO 2=40 | LSU 4.9 pin 1 (APE/IP) |
| B25 | WBO 2 VS (LSU 4.9) | WBO | WBO 2=40 | LSU 4.9 pin 6 (UN/RE) |
| B26 | WBO 2 RCAL (LSU 4.9) | WBO | WBO 2=40 | LSU 4.9 pin 5 (RT/IA) |

### Connector C

| Pin | Name (PDF) | Type | Project index (def id=value) | Note |
| --- | --- | --- | --- | --- |
| C1 | Auxiliary 10 | AUX | AUX10=36 |  |
| C2 | Auxiliary 11 | AUX | AUX11=37 |  |
| C3 | Auxiliary 12 | AUX | AUX12=38 |  |
| C4 | Analog 7 | ANA | Analog 7=17 | pull 10k |
| C5 | Analog 10 (2k2 pull) | ANA | Analog 10=20 | pull 2k2 |
| C6 | H-bridge 1A | HB | HB1A=43 |  |
| C7 | H-bridge 2B | HB | HB2B=48 |  |
| C8 | H-bridge 3A | HB | HB3A=45 |  |
| C9 | H-bridge 2A | HB | HB2A=44 |  |
| C10 | Analog 1 (MAP) | ANA | Analog 1=11 | pull 10k; MAP only |
| C11 | Analog 3 | ANA | Analog 3=13 | pull 10k |
| C12 | Analog 5 | ANA | Analog 5=15 | pull 10k |
| C13 | Analog 8 | ANA | Analog 8=18 | pull 10k |
| C14 | Analog 11 (2k2 pull) | ANA | Analog 11=21 | pull 2k2 |
| C15 | Analog 13 (1k pull) | ANA | Analog 13=23 | pull 1k |
| C16 | Analog 15 (330R pull) | ANA | Analog 15=25 | pull 330R (pullup only) |
| C17 | H-bridge 3B | HB | HB3B=49 |  |
| C18 | Analog 2 | ANA | Analog 2=12 | pull 10k |
| C19 | Analog 4 | ANA | Analog 4=14 | pull 10k |
| C20 | Analog 6 | ANA | Analog 6=16 | pull 10k |
| C21 | Analog 9 (2k2 pull) | ANA | Analog 9=19 | pull 2k2 |
| C22 | Analog 12 (2k2 pull) | ANA | Analog 12=22 | pull 2k2 |
| C23 | Analog 14 (1k pull) | ANA | Analog 14=24 | pull 1k |
| C24 | Analog 16 (100R pull) | ANA | Analog 16=26 | pull 100R (pullup only) |
| C25 | H-bridge 1B | HB | HB1B=47 |  |
| C26 | LIN | LIN |  |  |
| C27 | +5V source B | 5V-B |  |  |
| C28 | +5V source B | 5V-B |  |  |
| C29 | Analog GND | AGND |  | analog sensors only |
| C30 | Power GND | PGND |  |  |
| C31 | Precision analog 1 | PREC | Precision analog 1=31 | diff pair 1+2 |
| C32 | Precision analog 2 | PREC | Precision analog 2=32 | diff pair 1+2 |
| C33 | Precision analog 3 | PREC | Precision analog 3=33 | diff pair 3+4 |
| C34 | Precision analog 4 | PREC | Precision analog 4=34 | diff pair 3+4 |

### Connector D

| Pin | Name (PDF) | Type | Project index (def id=value) | Note |
| --- | --- | --- | --- | --- |
| D1 | Injector 10 | INJ | INJ10=20 |  |
| D2 | Injector 11 | INJ | INJ11=21 |  |
| D3 | Injector 12 | INJ | INJ12=22 |  |
| D4 | Injector 13 | INJ | INJ13=23 |  |
| D5 | Injector 14 | INJ | INJ14=24 |  |
| D6 | Injector 15 | INJ | INJ15=25 |  |
| D7 | Injector 16 | INJ | INJ16=26 |  |
| D8 | Injector 9 | INJ | INJ9=19 |  |
| D9 | Analog 17 | ANA | Analog 17=27 | pull 10k |
| D10 | Analog 18 | ANA | Analog 18=28 | pull 10k |
| D11 | Digital 9 / Analog 19 | DIG/ANA | D9=9 / Analog 19=29 | shared pin; 1k pull (analog); threshold shared with Digital 7 |
| D12 | Digital 10 / Analog 20 | DIG/ANA | D10=10 / Analog 20=30 | shared pin; 1k pull (analog); threshold shared with Digital 8 |
| D13 | Auxiliary 13 | AUX | AUX13=39 |  |
| D14 | H-bridge 4A/Ignition 11 | HB/IGN | HB4A=46 / IGN11=55 | shared pin; ignition use is active coils only, 12 V drive |
| D15 | Precision analog 6 | PREC | Precision analog 6=36 | diff pair 5+6 |
| D16 | Precision analog 8 | PREC | Precision analog 8=38 | diff pair 7+8 |
| D17 | Analog GND | AGND |  | analog sensors only |
| D18 | Power GND | PGND |  |  |
| D19 | Auxiliary 14 | AUX | AUX14=40 |  |
| D20 | H-bridge 4B/Ignition 12 | HB/IGN | HB4B=50 / IGN12=56 | shared pin; ignition use is active coils only, 12 V drive |
| D21 | Precision analog 5 | PREC | Precision analog 5=35 | diff pair 5+6 |
| D22 | Precision analog 7 | PREC | Precision analog 7=37 | diff pair 7+8 |
| D23 | Ignition 9 | IGN | IGN9=9 |  |
| D24 | Ignition 10 | IGN | IGN10=10 |  |
| D25 | Auxiliary 16 | AUX | AUX16=42 |  |
| D26 | Auxiliary 15 | AUX | AUX15=41 |  |

## 5. Differences between PRO-8 and PRO-16 pins

- Not on the PRO-8: connector D (Injector 9 to 16, Analog 17 to 20 / Digital 9, 10, Auxiliary 13 to 16, Ignition 9 to
  12, H-bridge 4A and 4B, Precision analog 5 to 8, one Power GND, one Analog GND). [pdf: pinout8 p1],
  [pdf: pinout16 p7]
- The PRO-8 pinout text omits the PRO-16 notes on shared pins and shared thresholds because those pins do not exist
  there. Digital 7 and 8 have no shared threshold on a PRO-8 (the notes name Digital 9 and 10, which it lacks)
  [assumed].
- Wording differences on shared items: PRO-8 ignition reads "active coil high voltage level: 8 V" and has no outputs 11
  and 12; PRO-16 reads "active coil control voltage: 8 V (12 V for output 11 & 12)" and counts 12 active or 10 passive
  outputs. The PRO-8 text lacks the shared-pin and shared-threshold lines. All other limits are identical.
  [pdf: pinout8 p2-3], [pdf: pinout16 p2-3]
- Power GND pins: the manual's bench list names A11, A17, A19, B19 and C30. The PRO-16 has a sixth, D18.
  [pdf: manual p8], [pdf: pinout16 p7]

## 6. GDI Driver pinout

The GDI Driver is a separate module with two AMP SUPERSEAL 1.0 connectors, A (1473416-2) and B (3-1437290-8), 26 positions
each. Terminals 3-1447221-3 (16-18 AWG) and 3-1447221-4 (20 AWG). [pdf: gdi-pinout p1]

- INJ-HS: Common high side output for a pair of injectors (A+B, C+D, E+F, G+H). The pulses of the two injectors in a
  pair cannot overlap.
- INJ-LS: Low side output of one injector.
- INJ-CTL: Control input of one injector: activated by connecting ground, internal 2k2 pull-up to supply voltage.
- PUMP-HS, PUMP-LS: High side and low side output for a pump control valve.
- PUMP-CTL: Control input of a pump, same input behaviour as INJ-CTL.
- AOUT: Analog output 0 to 5 V, 12 bit, driven from SENT or CAN values. The PDF marks it "Not available yet".
- SENT: SENT sensor input, 4 in total. Digital GND is the ground for SENT sensors, Analog GND for the analog outputs.
- PWR, PGND: +12V supply 4 pins, power ground 4 pins: average 24 A (6 A per pin), peak 48 A (12 A per pin) at full
  load.
- 5V: +5 V sensor supply, 2 pins, up to 2 A.
- CAN: One CAN bus (B23 low, B24 high), no internal termination, used for the PC and the EMU PRO.

Recommended wire gauge: +12V supply 18 AWG, power ground 18, injector high and low side 20, pump high and low side 20.
[pdf: gdi-pinout p1-5], [pdf: gdi-driver p9]

### GDI Driver connector A

| Pin | Name (PDF) | Type |
| --- | --- | --- |
| A1 | Injector C, D high side | INJ-HS (common pair) |
| A2 | Injector A, B high side | INJ-HS (common pair) |
| A3 | Injector D low side | INJ-LS |
| A4 | Injector C low side | INJ-LS |
| A5 | Injector B low side | INJ-LS |
| A6 | Injector A low side | INJ-LS |
| A7 | Pump 1 low side | PUMP-LS |
| A8 | Pump 1 control | PUMP-CTL (input) |
| A9 | Injector D control | INJ-CTL (input) |
| A10 | Injector C control | INJ-CTL (input) |
| A11 | Injector B control | INJ-CTL (input) |
| A12 | Injector A control | INJ-CTL (input) |
| A13 | Pump 1 high side | PUMP-HS |
| A14 | Power GND | PGND |
| A15 | Analog output 4 | AOUT |
| A16 | Analog output 3 | AOUT |
| A17 | Analog output 2 | AOUT |
| A18 | Analog output 1 | AOUT |
| A19 | +12V supply | PWR |
| A20 | Power GND | PGND |
| A21 | +5V source | 5V |
| A22 | Analog GND | AGND |
| A23 | Digital GND | DGND |
| A24 | SENT 1 | SENT |
| A25 | SENT 2 | SENT |
| A26 | +12V supply | PWR |

### GDI Driver connector B

| Pin | Name (PDF) | Type |
| --- | --- | --- |
| B1 | Pump 2 low side | PUMP-LS |
| B2 | Injector E low side | INJ-LS |
| B3 | Injector F low side | INJ-LS |
| B4 | Injector G low side | INJ-LS |
| B5 | Injector H low side | INJ-LS |
| B6 | Injector E, F high side | INJ-HS (common pair) |
| B7 | Injector G, H high side | INJ-HS (common pair) |
| B8 | Pump 2 high side | PUMP-HS |
| B9 | Injector E control | INJ-CTL (input) |
| B10 | Injector F control | INJ-CTL (input) |
| B11 | Injector G control | INJ-CTL (input) |
| B12 | Injector H control | INJ-CTL (input) |
| B13 | Pump 2 control | PUMP-CTL (input) |
| B14 | +12V supply | PWR |
| B15 | Analog output 5 | AOUT |
| B16 | Analog output 6 | AOUT |
| B17 | Analog output 7 | AOUT |
| B18 | Analog output 8 | AOUT |
| B19 | Power GND | PGND |
| B20 | +12V supply | PWR |
| B21 | SENT 3 | SENT |
| B22 | SENT 4 | SENT |
| B23 | CAN low | CAN |
| B24 | CAN high | CAN |
| B25 | +5V source | 5V |
| B26 | Power GND | PGND |

## 7. Name conflicts between sources

- Client file `Xml/PRO/pinoutTemplate.html` (the printable pin list of the client) names pins `IGN_n`, `INJ_n`,
  `AUX_n`, `AIN_n`, `FREQn` (digital), `AHP_n` (precision analog), `HBRnA/B`, `KS1/2`, `W1_IP`, `I_12V` and so on. It
  lays pins out by connector row. Compared with the PDFs it differs in: +5 V labels (A12 and B12 shown `+5V_B`, C27
  and C28 shown `+5V_A`; the PDFs say source A at A12 and B12, source B at C27 and C28); digital inputs (A15 `FREQ6`,
  A16 `FREQ8`, A23 `FREQ5`, A24 `FREQ7`; the PDFs say A15 Digital 8, A16 Digital 6, A23 Digital 7, A24 Digital 5);
  `AUX9` placed at B19 and a ground at A25 (PDFs: A25 Auxiliary 9, B19 Power GND); C30 `AGND` (PDFs: Power GND). The
  two pinout PDFs, the 4-cylinder wiring diagram and the LT1/LT4 adapter table agree with each other, so this file
  follows the PDFs. Which of the two is wrong is not documented; the test is a continuity check from the pin to the
  named function on a bench ECU. [client: Xml/PRO/pinoutTemplate.html], [pdf: pinout16 p4-6], [pdf: wiring-4cyl p1],
  [pdf: lt1-adapter p6-9]
- +5 V current: the pinout PDFs say each source gives up to 2 A; the comparison sheet says 2x 500 mA (two
  independent sources). Not resolved. [pdf: pinout16 p1], [pdf: comparison p1]
- The PDF text says an analog input pull can be "disabled, pull up, or pull down"; the definition's options for value
  0 are named "1M Pulldown" (see sensors.md section 2). [enum: eAnalogInputPuPd_10k]
- Names in the project: the definition spells "Auxiliary n", "Injector n", "Ignition n", "H-bridge nA", "Precision
  analog n", "Knock sensor n" and "WBO n" exactly as the PDFs do; short ids are `AUXn`, `INJn`, `IGNn`, `HBnA`, `Dn`.
  Analog items have names only. [enum: eAuxiliaryOutputIdx]
- The client shows connector pin numbers in the Assigned Inputs and Assigned Outputs windows and exports them (two
  client changelog entries). [pdf: changelog p13], [pdf: changelog p18]

## Flaws to look for

- An injector, ignition or auxiliary output assigned to an index that the connected device lacks (Injector 9 to 16,
  Auxiliary 13 to 16, Ignition 9 to 12, H-bridge 4) in a PRO-8 project. [enum: eInjectorOutputIdx]
- Ignition 11 or 12 set to passive coils: these two outputs drive active coils only. [pdf: pinout16 p3]
- Ignition 11 or 12 and H-bridge 4A or 4B assigned together; they are the same pin (D14, D20). [pdf: pinout16 p7]
- Digital 9 or 10 and Analog 19 or 20 in use together; they are the same pin (D11, D12). [pdf: pinout16 p7]
- Crank signal on any input other than Digital 1; MAP on any analog input other than Analog 1; turboshaft speed on a
  digital input other than 5 or 6. [pdf: pinout16 p2], [enum: eTurboshaftDigitalInputIndex]
- A Digital 7 or 8 threshold change expected to be independent of Digital 9 or 10 on a PRO-16. [pdf: pinout16 p2]
- PWM requested on an H-bridge A output. [enum: ePwmOutputIdx]
- Knock sensor wired to an analog input instead of the two knock pins B16, B17 (max 14 V). [pdf: pinout16 p2]
- Digital or analog sensor grounds tied to the power ground or chassis. [pdf: pinout16 p1]
- Thermistor on an input whose pull value is far from the sensor range (for example a low-resistance sensor on a
  10 kOhm pull input); see sensors.md section 2.

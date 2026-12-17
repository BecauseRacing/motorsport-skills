# MaxxECU: CAN bus

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Buses, pins, speeds, termination
- 2. Where CAN lives in MTune and in the tune file
- 3. Default output protocol 1.2 and 1.3
- 4. KMS display and other dashes
- 5. OBD-II output and input
- 6. User CAN inputs
- 7. User CAN outputs
- 8. CAN analyzer and test output
- 9. Vehicle, powertrain, peripheral and shifter protocols
- 10. CAN IDs and conflicts
- 11. Questionnaire for a new CAN install
- 12. Fault finding
- 13. The script
- 14. Flaws to look for

Modules (PWM, WBO, expansion, PDM link, keypads, discontinued modules), OEM protocol details and
peripherals are in [can-devices.md](can-devices.md). Lua CAN functions: [scripting.md](scripting.md).
PDM: [pdm.md](pdm.md). DCT, DSG, 8HP: [tcu-8hp-dct-dsg.md](tcu-8hp-dct-dsg.md). Pins: [hardware.md](hardware.md).

## 1. Buses, pins, speeds, termination

| ECU | Buses | Built-in 120 ohm | Pins |
| --- | --- | --- | --- |
| MINI, STREET, SPORT, RACE, RACE H2O (GEN1) | 1 | yes, CAN1, fixed | see the wiring PDF |
| PRO (GEN1) | 2 | CAN1 only; CAN2 has none | see the wiring PDF |
| GEN2 SPORT | 1 | CAN1 built in | 15 CAN L, 16 CAN H |
| GEN2 TRACK | 2 | CAN1 built in; CAN2 selectable | CAN1 MX1 pin 15 L, 16 H; CAN2 MX3 pin 24 L, 25 H |
| GEN2 RACE | 2 | both buses, software selectable | CAN1 MX1 pin 15 L, 16 H; CAN2 MX4 pin 29 L, 30 H ([pinouts.md](pinouts.md)) |

Sources: one bus on MINI to RACE, two on PRO [pdf: quickstart p3]; termination per model
[help: can-information] [pdf: pro p4, sport-gen2 p8, track-gen2 p8, track-gen2 p12, race-gen2 p14]; GEN2 pins
[pdf: race-gen2 p9, race-gen2 p15, sport-gen2 p9, track-gen2 p9, track-gen2 p13]. The help names PRO, GEN2
TRACK and GEN2 RACE as the dual-bus ECUs [help: can-id_list]. The termination switch exists on the whole
"GEN2 platform" [help: settings-can-settings]; the SPORT and TRACK sheets call CAN1's resistor built in
without saying selectable.

- Loom colours: pink = CAN L, grey = CAN H, twisted [help: can-default_maxxecu_protocol].
- Topology: twisted 0.5 mm2 (20 AWG), bus up to 25 m, stubs at most 100 mm, 120 ohm at each end
  [help: wirings-can]. With a single module on the bus the joint position does not matter. The same
  drawing says cables over 3 m "are not in need of the resistor"; the
  protocol page says external termination is recommended over 1 m [help: can-default_maxxecu_protocol].
  The drawing is wrong or mistranslated: terminate both ends of any real bus.
- GEN2 termination (`CAN1 Termination Enable`, `CAN2 Termination Enable`, from MTune 1.150, default on
  [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save]): on REV 1/2 hardware the resistor drops out
  when the ECU is off; REV 3+ keeps it with a latching relay [help: settings-can-settings]. A bus that
  must work with the ECU off (keypad to PDM, cluster) needs an external resistor on REV 1/2.
- Speed: `CAN1 BitRate`, `CAN2 BitRate` (from 1.100). Every node on a bus must use the same speed
  [help: can-information]. Restart the ECU after a change [help: settings-can-settings]. Speeds seen in
  the help: 33.3 kbit/s (added 1.151), 50 kbit/s (added 1.152), 250 kbit/s, 500 kbit/s, 1 Mbit/s
  [help: software_releases-1_151, software_releases-1_152, settings-can_keypad_setup, can-oem_lotus_elise_exige].
  Stored value 0 is 500 kbit/s, the default (inferred: default tune and 329 of 332 bus entries in the
  base maps [mtune: default.MaxxECU-save] [maps: CAN1 BitRate]). Other numbers: unknown, read them in MTune.
- MaxxECU modules and most OEM protocols want 500 kbit/s [help: settings-can-settings]. Exceptions:
  Volvo ME 7.0.1 P2 250 kbit/s, Lotus 2007 1 Mbit/s, Peugeot 206 250 kbit/s
  [help: can-oem_volvo_me70_250, can-oem_lotus_elise_exige, can-oem_psa_peugeot].
- Load: real-time channels CANbus Load Bus 1 [218] and CANbus Load Bus 2 [398], in %
  [mtune: ecuRealtimeDataDefinitions.xml]. Default protocol 1.2 adds about 7 % load, 1.3 about 13 %
  [help: can-default_maxxecu_protocol].
- Any CAN module must be powered before or with the ECU, or the ECU logs a module error [help: can-modules].

## 2. Where CAN lives in MTune and in the tune file

MTune menu CAN Bus: CAN settings (bitrate, termination, protocols, installed modules), CAN inputs,
CAN outputs, OBD-II, tools (analyzer, test output), keypad and lambda module setup
[help: settings-can_bus, settings-can-settings, settings-can_protocols, settings-can_modules].

Tune names (all bare integers; meanings marked inferred come from base maps of known cars):

| Item | Tune name | Notes |
| --- | --- | --- |
| Generic output | `CAN Protocol MaxxECU` | 0 off, 1 Default 1.2, 2 Default 1.3, 3 KMS (inferred from list order and maps) |
| its bus / ID offset | `CAN MaxxecuProt Bus`, `DefaultCANProtocol ID Offset` | bus 0 = CAN1; offset decimal, -1332 to 1073741823 |
| 1.3 rates | `CAN MaxxecuProt UserRate Enable`, `... High`, `... Low` | FAST/SLOW Hz, 10-200, defaults 50/10 |
| 1.3 user channels | `DefaultCANProtocol User CH1` .. `CH12` | real-time channel IDs |
| Vehicle integration | `CAN Protocol OEM`, `CAN OEM Bus` | section 9 |
| Powertrain / peripheral / shifter | `CAN Protocol Powertrain`, `CAN Protocol Peripheral`, `CAN Shifter Protocol` | each has a `... Bus` |
| User inputs | `CANInVal {n} ...`, n = 1-36 | section 6 |
| User outputs | `CANOutVal {n} ...`, n = 1-10 | section 7 |
| Modules | `HaveCAN PWM1`..`4`, `HaveCAN Lambda1`, `HaveCAN PDM1`, `HaveCAN Keypad1`, `Expmod {n} BaseAddr`; bus `CAN Modules Bus` | [can-devices.md](can-devices.md) |

Ranges and first versions: [mtune: ecuSettingsDefinitions.xml]; defaults [mtune: default.MaxxECU-save];
option numbers [maps: CAN Protocol MaxxECU]. The help names CAN2 "only on PRO" in places written before
GEN2; any dual-bus ECU accepts bus 1 [help: settings-can-outputs].

## 3. Default output protocol 1.2 and 1.3

Base IDs 0x520-0x528 (FAST, 50 Hz) and 0x530-0x542 (SLOW, 10 Hz), 11-bit, little endian, 8 bytes,
value = raw x scale [help: can-default_maxxecu_protocol] [dbc: 0x520]. Version 1.2 is 0x520-0x524 and
0x530-0x536 bytes 0-3. Version 1.3 adds 0x525-0x528, 0x536 bytes 4-7, 0x537-0x539, 0x540-0x542
[help: can-default_maxxecu_protocol]. Full table: `python3 scripts/maxxecu_can.py protocol`.

| ID | Bytes 0-1 | 2-3 | 4-5 | 6-7 |
| --- | --- | --- | --- | --- |
| 0x520 | RPM, 1 | TPS/pedal %, 0.1 | MAP kPa abs, 0.1 | lambda avg, 0.001 |
| 0x521 | lambda A | lambda B | ign angle deg BTDC, 0.1 | ign cut %, 1 |
| 0x522 | fuel PW ms, 0.001, unsigned | duty %, 0.1 | fuel cut %, 1 | vehicle speed km/h, 0.1 |
| 0x523 | undriven wheels km/h | driven wheels km/h | slip %, 0.1 | target slip % |
| 0x524 | TC power limit %, 0.1 | lambda corr A %, 0.1 | lambda corr B % | firmware, 0.001 |
| 0x525 | user ch 9 | user ch 10 | user ch 11 | user ch 12 (all u16, raw) |
| 0x526 | status bits (byte 0-1) | spare | rev limit RPM | spare |
| 0x527 | accel fwd G, 0.01 | accel right G | accel up G | lambda target, 0.001 |
| 0x528 | knock level peak, u16 | knock corr deg, 0.1 | knock count, u16 | last knock cyl, u16 |
| 0x530 | battery V, 0.01 | baro kPa, 0.1 | IAT C, 0.1 | CLT C, 0.1 |
| 0x531 | total fuel trim %, 0.1 | ethanol %, 0.1, u16 | total ign comp deg, 0.1 | EGT1 C, 1 |
| 0x532/0x533 | EGT 2-5 / EGT 6-8, EGT highest | | | |
| 0x534 | EGT diff C | CPU temp C | active error count | lost sync count |
| 0x535 | user analog 1, 0.1 | 2 | 3 | 4 |
| 0x536 | gear | boost solenoid duty %, 0.1 | oil pressure kPa, 0.1 (1.3) | oil temp C, 0.1 (1.3) |
| 0x537 | fuel pressure 1 kPa, 0.1, u16 | wastegate pressure | coolant pressure | boost target kPa |
| 0x538/0x539 | user channels 1-4 / 5-8 (all u16, raw) | | | |
| 0x540 | boost table (u8), tune selector (u8) | virtual fuel tank L, 0.01 | gearbox temp C, 0.1 | diff temp C, 0.1 |
| 0x541 | intake cam 1 deg, 0.1 | exhaust cam 1 | intake cam 2 | exhaust cam 2 |
| 0x542 | intake cam target | exhaust cam target | error code, rotating, u16 | spare |

Signed int16 unless marked [help: can-default_maxxecu_protocol]; the 1.3 DBC agrees except the 0x542 error
code, which it marks signed (codes stay below 32768, so it does not matter) [dbc: 0x542].
0x526 byte 0 bits 0-7: shift cut, rev limit, anti-lag, launch, traction limiter, throttle blip,
AC/idle up, knock (held 250 ms); byte 1 bits 0-6: brake, clutch, speed limit, GP limiter, user cut,
logging, nitrous [dbc: 0x526].

What surprises people:
- Ignition angle: positive = BTDC, negative = ATDC [dbc: 0x521].
- Oil, fuel and coolant pressure are gauge; MAP, baro and boost target absolute [dbc: 0x520, 0x536, 0x537, 0x530].
- User channels 1-12 are the raw internal integer of the chosen channel, scale 1. A dash must apply
  that channel's resolution (CLT 0.1, lambda 0.001, RPM 1) [dbc: 0x538] [help: settings-can-inputs].
- 0x534 error count is active codes; 0x542 cycles through stored codes, 0 when none
  [dbc: 0x534, 0x542].
- Firmware 1135 means 1.135 [dbc: 0x524].
- Ethanol with no sensor: the help says 85 %, the 1.2 DBC says 0 [help: can-default_maxxecu_protocol]. Check live.
- The 1.2 DBC (written by AEM) marks most fields unsigned; the 1.3 DBC and the help say signed.
  Use signed, or negative ATDC timing and sub-zero temperatures wrap. The 1.2 DBC also scales the fuel
  pulse width 0.01 ms; the help and the 1.3 DBC say 0.001 ms, so a dash set up from the 1.2 file shows
  10 times the real pulse width [dbc: 0x522].
- The help header says 1.3 uses "0x536 bytes 2+3"; its own table and the DBC show bytes 4-7 are the 1.3
  addition. Trust the table.
- Rates: default FAST 50 Hz, SLOW 10 Hz; with `CAN MaxxecuProt UserRate Enable` both are set 10-200 Hz
  (1.3 only, from MTune 1.149) [help: settings-can_protocols] [mtune: ecuSettingsDefinitions.xml].
- ID offset (from 1.149) shifts every ID; decimal, negative allowed [help: settings-can_protocols].
  An ID above 0x7FF after the offset is sent as 29-bit, per the DBC comment [dbc: 0x520].
- 1.3 0x540 collides with VAG DSG: use 1.2 on a DSG bus [help: can-default_maxxecu_protocol, can-peripherals-vag_dsg].
- 0x520 also appears in the Audi ME7/MED9, Porsche ME 7.8 and GM E38 lists [help: can-id_list]: on a car
  bus with those protocols, move the default protocol to the other bus or offset it.
- 0x321, 1 byte (0xAC seen), about 10 Hz, is sent all the time [help: settings-can-tools-analyzer], unless
  `Test setting 4` is 321 [help: settings-configuration-manual_firmware_update]. 0x321 is also in the PDM20,
  Mazda RX8 and Nissan TB48 ID lists [help: can-id_list].

## 4. KMS display and other dashes

KMS CAN display: option in the generic output list; IDs 0x28-0x2D and 0x35, plus the offset
[help: can-default_can_output-kms_can_display, settings-can_protocols]. Its "total ignition
compensation" field carries the real ignition angle. Oil pressure shows only with a wired sensor set to
the Engine Oil Pressure class. Dashes listed as reading the default protocol: Plex, AiM, Race
Technology, Racepak (through CAN2VNET), CANchecked, PowerTune, NexGenEFI, Elite Dash
[help: can-dash_loggers_support].

## 5. OBD-II output and input

Output (`OBD Enable`, `CAN OBD Bus`, from 1.90): answers OBD-II requests with live data only; no readiness,
no trouble codes, no MIL [help: settings-can-obd2_output]. `OBD Mode` is the compliance the tool is
told; data are the same for every choice. `OBD VIN`: A-Z and 0-9, up to 21 characters
[mtune: ecuSettingsDefinitions.xml]; some OEM protocols put the VIN on the bus.

Input (from 1.121): `Get CLT From OBD2` and the same for IAT, TPS, MAP, VSS, Lambda, Torque, RPM replace the
wired sensor with the value read from a stock ECU (piggyback) [help: settings-can-obd2_input].
- `OBD2 Input Req ID` / `OBD2 Input Res ID`: functional ECU 0 is most likely; broadcast 0x7DF loads the bus.
- RPM from OBD-II is display only, never used for fuel or ignition.
- For lambda also set the lambda sensor input to "from OBD2".
- Disconnect the MaxxECU while another OBD tool is on the bus.
- Any other PID: a user CAN input in OBD mode (section 6).

## 6. User CAN inputs

36 inputs (1-12 from 1.78, 13 onward from 1.121, all 36 by 1.140) [mtune: ecuSettingsDefinitions.xml]. Each becomes
real-time channel User CAN{n}: [296]-[307] for 1-12, [759]-[770] for 13-24, [1182]-[1193] for 25-36,
resolution as set [mtune: ecuRealtimeDataDefinitions.xml].

| Setting | Tune name `CANInVal {n} ...` | Values |
| --- | --- | --- |
| Enable | Enable | 0 off, 1 CAN message, 2 OBD2 mode 01, 3 OBD2 mode 22 (inferred, list order) |
| CAN bus | Bus | 0 = CAN1, 1 = CAN2 |
| Message ID | MsgID | decimal in the file, 0-0x1FFFFFFF; no 11/29-bit selector |
| OBD2 PID / extended PID | OBD2 PID / OBD2 PID2 | 8-bit / 16-bit (mode 22 from 1.152); inputs 1-12 only |
| OBD2 ECU, rate | OBD2 IDOffset, OBD2 Rate | response ID choice (broadcast 0x7DF/0x7E8-0x7EF shown); rate e.g. 5 Hz |
| Byte offset | ByteOffset | 0 = first byte; the definition allows 0-163, like the Match offset (over 100 = bit) [assumed] |
| Endian | ByteOrder | 0 little, 1 big (inferred: help screenshot of the Mustang map) |
| Type | ValueType | 0 s8, 1 u8, 2 s16, 3 u16 (inferred); 32-bit and 4-bit high/low exist, numbers unknown |
| Mask | Mask | AND before conversion, e.g. 0xFFF; inputs 1-12, from 1.140 |
| Match 1/2 | Match 1 Type, Offset, Value, Mask | from 1.160, inputs 1-16; offset over 100 = bit offset |
| Conversion | ValOffset, ValMult (1-10,000,000), ValDiv (1-30,000) | value = resolution x (raw + offset) x mult / div |
| Resolution | Scale | 0 = 0.1, 101 = 1, 102 = 0.01, 103 = 0.001 (inferred); from 1.133 |
| Name, unit | TextName (16), TextUnit (6) | shown in MTune |
| Destination | Destination | 0 = user CAN channel only; other numbers = an analog input class (114 on the MCE18 ethanol input, 101 on a CAN lambda input [maps: CANInVal {n} Destination]) |
| Digital 1/2 | Bitmask, Invertbit, Pinfunc (and ...2, from 1.136) | (value AND mask) not 0 = active; 255 = no function |
| Timeout | Timeout Enable, Timeout Time | 0.01-60 s; value zeroed when no frame arrives |

Sources: [help: settings-can-inputs] [mtune: ecuSettingsDefinitions.xml, helpDef.eng.xml] [maps: CANInVal {n} Scale].

How the numbers were inferred:
- Resolution. The help's formula has a fixed 0.1, written before the option existed; with it, the 0.1
  becomes the chosen resolution. 0 = 0.1: the help's Mustang example (code 0) gives 0.1 x (16 + 1) = 1.7,
  and the Audi 1.8T plugin map reads VAG oil temperature (raw - 60) as offset -60, x 10 with code 0.
  101 = 1, not 0.1: the vendor load-in files read frequency in Hz, ethanol as Hz - 50 and u8 temperatures
  (offset -50, or DQ250 oil temperature with no offset) with 101 and no x 10, and the TCCxx thermocouple
  box as raw / 4 (0.25 C steps); base-map user tables holding modes 1-6 use 101 too. 102 = 0.01: the
  MCE18 reads a 10-bit ADC as x 500 / 1023 in Volt (0-5.00 V), and `Timer {n} Scale` defaults to 102 for a
  stop time whose native scale is 0.01. 103 = 0.001: lambda and g inputs. The code for an explicit 0.1 was
  not seen [maps: CANInVal {n} Scale, UserTable{n} Scale] [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save]
  [help: settings-can-inputs].
- Type and endian: the same Mustang screenshot shows "Big endian, signed 8 bit" and the Mustang base
  map stores ByteOrder 1, ValueType 0. MCE18 and AEM-style lambda (0x180, 16-bit fields) use 3; Davis
  accel (signed) uses 2.
- Enable modes: only 0 and 1 seen in maps; 2 and 3 follow the help's list order.

Behaviour that matters:
- Resolution decides the stored integer. Every value compared with it (tables, internal outputs) must
  use the same resolution; 0.1 is the norm [help: settings-can-inputs].
- Destination sends the value straight into a function: setting Coolant Temperature makes CLT come from
  CAN and ignores the wired sensor [help: settings-can-inputs].
- Invertbit holds 0 or 1 only [mtune: ecuSettingsDefinitions.xml], yet the tooltip lists four modes
  (momentary, inverted, latching, latching kept at power off) [mtune: helpDef.eng.xml]. How latching is
  stored is not visible in the files.
- The Match tooltips for Value and Mask read swapped [mtune: helpDef.eng.xml]. Test on the bench.
- A button that changes a byte only while pressed needs a counter or internal output to toggle
  [help: settings-can-inputs].
- "Load page from another file" overwrites the input slots it contains: the MCE18 file overwrites 1-14
  (v3.1 uses more) [help: can-external_devices-canchecked_mce18].

## 7. User CAN outputs

10 messages [mtune: ecuSettingsDefinitions.xml], up to 8 values each (values 7-8 added 1.140, although
the definition still caps ValueCount at 6) [help: settings-can-outputs].

| Setting | Tune name `CANOutVal {n} ...` | Values |
| --- | --- | --- |
| Enable, bus | Enable, Bus | 0/1; 0 = CAN1 |
| ID type, ID | MsgIDType, MsgID | 0 11-bit, 1 29-bit (inferred); ID decimal in file, hex in MTune |
| Endian | ByteOrder | as inputs |
| Rate | Rate, TriggerVar | fixed 1-200 Hz, "when trigger > 0", "when trigger changes", compound after another output; stored numbers 0-5 seen, mapping unknown |
| Count | ValueCount | 1-8 |
| Value k type | {k} ValueType | 0-3 variable s8/u8/s16/u16; 10-13 fixed s8/u8/s16/u16 (inferred) |
| Source / fixed | {k} ValSrcIndex / {k} FixedValue | real-time channel ID / constant |
| Conversion | {k} ValMult, {k} ValDiv, {k} ValOffset | out = internal x mult / div + offset |
| Name | `CanOut Textname {n}` | 12 characters |

Inference: the help screenshot shows "Variable - unsigned 16 bit" and "Fixed value - unsigned 8 bit"
[help: settings-can-outputs]; the Ducati 696 map sends CLT as u8 with /10 and +40 using type 1, and an
ASCII string with type 11 [maps: CANOutVal {n} {k} ValueType]. Values are packed in order, 1 or 2 bytes
each [assumed]; check the frame in the analyzer.

The source is the internal integer: CLT 85.0 C is 850, battery 12.54 V is 1254, RPM is RPM
[help: settings-can-outputs]. Divide in the output, not in the receiver, if the receiver wants units.
A wrong 8/16-bit choice overlaps the next value.

## 8. CAN analyzer and test output

Analyzer (`CAN Analyzer Enable`, from 1.127): off, incoming only, outgoing only, both (0-3, inferred
from list order). It records only while MTune is connected; power the ECU and connect before the other
nodes to see their start-up. Outgoing frames show only when another node acknowledges them. On a busy
bus it drops frames: watch CAN Analyzer Overflow Cnt [1245]; filter up to 128 IDs (`CAN Ignore Count`)
and CAN Analyzer Filter Cnt [1246] counts filtered frames [help: settings-can-tools-analyzer]
[mtune: ecuRealtimeDataDefinitions.xml]. Leave it off on a car: it slows MTune.

Save data writes one row per frame: Bus;Dir;ID;Count;Time;Len;D0-D7;Period, ID as 0x hex, Dir In
(other node) or Out (this ECU), Bus "CAN 1" or "CAN 2" [help: settings-can-tools-analyzer]. The script
reads it, matches each tune item only on its own bus, and Dir In on an ID the ECU sends on that bus is a
proven collision.

Test output: 8 static frames (`CANOutTest {n} ...`, from 1.127), DLC 1-8, manual or 1-200 Hz, standard or
extended ID [help: settings-can-tools-test_output]. Use it to wake or poke a device; use CAN outputs for
live data.

## 9. Vehicle, powertrain, peripheral and shifter protocols

All under CAN settings, each with its own bus [help: settings-can_protocols]:
- Vehicle integration (`CAN Protocol OEM`, from 1.81): one car at a time; about 50 cars in MTune 1.162. Options
  from 1.160: ignore the protocol's brake, clutch, speed, ESP, AC, cruise inputs
  (`Vehicle CAN Integration VSS Source` etc.); wheel speed correction -50 to +50 % and cluster fuel flow
  correction -90 to +200 % [mtune: ecuSettingsDefinitions.xml]; coding option for cluster/ABS variants.
- Powertrain integration (`CAN Protocol Powertrain`, from 1.119): BMW DCT, CANTCU, Dodge 8HP, external
  TCU, Mercedes 722.6, Turbolamik, VAG automatics, Haldex GEN1. Can combine with a vehicle protocol;
  check the ID list.
- Peripheral integration (from 1.142): BMW E8x/E9x EPS, BMW E9x and E85 fuel pump modules, Ecutek
  RaceRom9 port injection, Prius NHW20 EPS, Volvo EPS.
- Shifter integration (from 1.151): BMW Fxx DCT shifter, updates CAN Shifter Selector Position
  [926]; never together with a powertrain protocol that already runs a CAN shifter, nor with the GEN2 DCT.
- OEM button remap: `OEMCAN DIN PinFunc {n}` assigns an input function to protocol buttons
  [help: settings-inputs-oem_can_buttons].

Stored codes matched to base maps (inferred, check in MTune): OEM 1 Mustang 2011-2014, 2 VAG ME 7.x
(Audi 1.8T ME 7.5 and 2.7 ME 7.1 maps), 3 Porsche 996 ME 7.8, 4 BMW E46 MS43, 6 Ford Focus ME 9.0,
7 Corvette C6 E38, 13 Nissan Patrol TB48, 23 Audi RS6 C5, 29 VAG ME 7.1.1 PL46 (GEN2 Golf R32 and S4 B5
maps), 32 CAN-AM Maverick X3; powertrain 8 = Dodge 8HP [maps: CAN Protocol OEM, CAN Protocol Powertrain].
Car-by-car notes: [can-devices.md](can-devices.md).

## 10. CAN IDs and conflicts

The vendor keeps one ID list for vehicle protocols and module protocols [help: can-id_list]; the same list
backs the "known CAN conflict" tune warning [help: settings-diagnostics-tune_problems-known_can_conflict].
Not yet in it: the default protocol, KMS, CANchecked, CAN-AM, Lotus 2007/2009, Skidoo, Volvo, BMW EKPM,
Fiat, Ford Falcon/Fiesta/S197 2005/S550, GM Epsilon/PPEI, Land Rover, Mazda BT-50, PSA, Renault, Toyota
E150. Known pairs that collide:
- Mustang 2011-2014 with PDM20 number 2.
- Suzuki Jimny 2018 with DSG, PWM module 4, BMW DCT GEN1 and GEN2.
- Nissan 350Z with DSG and Haldex GEN1.
- Mercedes W203/W209/W211 with BMW DCT GEN1, and with Dodge 8HP when the Dodge shifter is used.
- Dodge 8HP with WBO module 1, PWM module 2, Jimny, Corvette C6, Porsche 996, GT86.
- Default 1.3 (0x540) with VAG DSG; PDM20 (0x50) with Audi airbag modules [help: can-peripherals-vag_dsg].

The pair list is not complete. More pairs follow from the ID table itself [help: can-id_list]:
- Default protocol 0x520 with Audi ME7/MED9, Porsche ME 7.8, GM E38 (the VW 1.8T AGU base map runs 1.2
  and the VAG protocol on CAN1).
- WBO module 1 (0x180) with GM E38; 3 (0x190) with Ford ME 9.0; 4 (0x198-0x19A) with BMW MSS60 and BMW
  DCT GEN1/GEN2; 5 (0x1A0, 0x1A2) with Audi ME7/MED9, MSS60, Porsche ME 7.8, DSG, BMW DCT GEN1, Haldex and
  Dodge 8HP; 8 (0x1B8) with Jimny. Module IDs are uncertain ([can-devices.md](can-devices.md) section 3).
- PDM20 1 (0x50) with Audi ME7/MED9; 0x321 with Mazda RX8 and Nissan TB48.
- Powertrain against car: DSG with GM E38, Ford ME 9.0, Mustang 2011, RX8, BMW MSS60, Porsche ME 7.8,
  GT86; Haldex with GM E38, Ford ME 9.0, MSS60, Porsche, Jimny; BMW DCT GEN1 with Audi ME7/MED9, GM E38,
  Porsche, GT86; Dodge 8HP with Audi ME7/MED9, MSS60, Ford ME 9.0, Mustang 2011 and Mercedes (its "-3"
  set has 0x200 and 0x210).
Neither list names Honda S2000, Lotus 2010/2017, Porsche Boxster, Suzuki Swift, KTM quickshift,
CANTCU, external TCU, Mercedes 722.6, Turbolamik, the EPS units, Ecutek RaceRom9, the expansion module or
keypads; capture the bus before trusting a clean check.

A collision needs a second bus: PRO, GEN2 TRACK or GEN2 RACE [help: can-id_list]. From 1.160, 31 OEM
protocols, KTM quickshift and Dodge 8HP listen only on their own bus [help: can-oem_bmw_e46_330i_ms43,
can-peripherals-dodge_8hp]. If the car is not in the
list, expect collisions anyway when keeping cluster, ABS and other modules [help: can-peripherals-dodge_8hp].

## 11. Questionnaire for a new CAN install

1. ECU model and hardware revision (one or two buses; GEN2 termination relay REV 3+?).
2. Every node: make, model, firmware, bitrate, termination, IDs it sends, IDs it needs.
3. Is there an OEM bus to keep (cluster, ABS, EPS, TCU, BCM, airbag)? Which car and year?
4. Dash or logger: does it read the MaxxECU protocol? 1.2 or 1.3? Which user channels?
5. Modules: PWM (how many, IDs), WBO (how many, IDs), expansion, PDM, keypads (type, keys).
6. Bus length, stubs, where the two 120 ohm resistors sit.
7. Does any node need to talk with the ECU off (keypad to PDM)?
8. A capture of the bus with the ECU unplugged, and one with it running.

Then: `python3 scripts/maxxecu_can.py tune TUNE` and `conflicts TUNE [CAPTURE]`.

## 12. Fault finding

| Symptom | Check |
| --- | --- |
| Error 82 input, 83 PWM, 85 E-throttle, 86 expansion (traction module before 1.160), 87 PDM: no connection | CAN H and L swapped is the usual cause; module power at ECU power-up [help: information-error_codes-83, information-error_codes-86, information-error_codes-87, can-modules] |
| Error 181-188 (WBO module X) / 196 | wiring, module ID, module bitrate [help: information-error_codes-181] |
| Analyzer shows only Out frames | nothing acknowledges: wrong bitrate, no other node, swapped wires |
| Bus works with ECU on, not off | GEN2 REV 1/2 termination drops at power off |
| Dash shows wrong values | 1.2 vs 1.3, offset, signed vs unsigned, user channel resolution |
| Odd shifts, TCU faults, cluster lamps | ID collision: section 10, `conflicts` |
| CAN input stuck at last value | enable a timeout |
| CAN input 10x wrong | resolution code vs ValDiv |
| CANbus Load Bus 1 high | drop 1.3, lower FAST/SLOW rates, reduced WBO package |

## 13. The script

`scripts/maxxecu_can.py` (offline):
- `protocol [--version 1.2|1.3] [--offset N]`: the table of section 3.
- `decode CAPTURE [--tune T] [--mtune DIR]`: default protocol, plus the tune's user CAN inputs and the
  fields of its CAN outputs (in channel units with `--mtune`). `--frames` prints every value.
- `summary CAPTURE`: per ID rate, length, changing bytes, direction, owner in the vendor list.
- `tune TUNE [--mtune DIR]`: every CAN item enabled, IDs in hex, channel names with `--mtune`.
- `conflicts TUNE [CAPTURE] [--ecu-off]`: exit 1 on a collision. It knows the IDs of WBO module 1,
  PWM, PDM20 1, expansion modules, the inferred OEM codes and Dodge 8HP; other protocols are unchecked.
Formats: candump, SavvyCAN CSV, PCAN .trc (1.0 to 2.1), Vector .asc, BUSMASTER, MTune analyzer export.
Only the MTune export says which ECU bus a frame is on; for a two-bus capture in another format, run
once per bus with `--bus`.

## 14. Flaws to look for

- Default 1.3 on the same bus as DSG, or 1.2/1.3 on a bus with an Audi, Porsche or GM E38 protocol.
- A user CAN output on an ID the default protocol, a module or the OEM protocol already sends.
- A user CAN input reading an ID that the ECU itself sends.
- CAN2 items in a tune for a one-bus ECU.
- CAN input resolution not 0.1 feeding a table or comparison that assumes 0.1.
- CAN input with Destination set to a core sensor (CLT, MAP, lambda) and no timeout.
- Dash decoding with the 1.2 DBC: unsigned fields turn ATDC timing and cold temperatures into large numbers,
  and the fuel pulse width reads 10 times high.
- CAN input with resolution 1 (code 101) and a x 10 multiplier, or 0.1 (code 0) without one: the value is
  10 times off.
- WBO modules 4, 5 or 8, PDM20 or a DSG on a car bus listed in section 10 with no second bus.
- Analyzer left enabled; a test output auto-sending on a car bus.
- Only one 120 ohm resistor (bus about 120 ohm instead of 60 ohm between H and L, power off).

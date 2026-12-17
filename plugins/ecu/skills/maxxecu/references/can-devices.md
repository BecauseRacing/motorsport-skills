# MaxxECU: CAN modules, keypads, OEM and peripheral protocols

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Module overview and storage
- 2. PWM module
- 3. CAN WBO (lambda) module
- 4. Expansion module
- 5. Discontinued modules and the CAN analog inputs
- 6. CAN keypads
- 7. Third-party devices: CANchecked MCE18, Davis VPS, EGT
- 8. Vehicle (OEM) protocols
- 9. Powertrain and peripheral protocols
- 10. Flaws to look for

Buses, default protocol, user CAN inputs and outputs, conflicts: [can.md](can.md). PDM: [pdm.md](pdm.md).
Gearboxes: [transmission.md](transmission.md).

## 1. Module overview and storage

Modules are enabled under CAN Bus > CAN settings, installed modules; all share `CAN Modules Bus`
(0 = CAN1) [help: settings-can_modules]. Power every module before or with the ECU [help: can-modules].

| Module | Tune name | IDs (vendor list) | Status |
| --- | --- | --- | --- |
| PWM 1-4 | `HaveCAN PWM1` .. `HaveCAN PWM4` | 0x111-0x114 from module, 0x301-0x304 to module | current |
| CAN WBO 1-8 | `HaveCAN Lambda1`, `CANLambda Setup ID` | 0x180 + 8 x (n-1), 3 IDs each; 0x1AA521C0 | current |
| Expansion | `Expmod {n}`, `Expmod {n} BaseAddr` | 29-bit, base 0x2010 | current, from 1.157 |
| PDM20 1-2 | `HaveCAN PDM1` | 0x40/0x41, 0x50/0x51, 0x321, 0x6AA-0x6AE / 0x6BA-0x6BE | current |
| Keypad 1-2 | `HaveCAN Keypad1` | J1939, IDs not listed | current |
| E-throttle | `HaveCAN DBW1` | 0x201-0x203, alt. 0x187-0x189 | discontinued 2017 |
| Inputs, outputs, traction | `HaveCAN Input1`, `HaveCAN Out8`, `HaveCAN TracMod` | not listed | discontinued 2016 |

Sources: [help: can-id_list, can-modules, can-modules_e-throttle, can-modules_input, can-modules_output,
can-modules_traction, can-expansion_module] [mtune: ecuSettingsDefinitions.xml].
Values 0/1 seen for every `HaveCAN` flag [maps: HaveCAN PWM1]. `HaveCAN Lambda1` is the only lambda
flag in the definition file although up to 8 modules are supported; how modules 2-8 are stored is not
visible (maybe a count: range 0-255) [mtune: ecuSettingsDefinitions.xml].

## 2. PWM module

High-current PWM output over CAN, up to 4 per ECU [help: can-modules_pwm]. 8-24 V supply, 50 A
continuous, 60 A intermittent, -40 to 125 C [pdf: pwm-can p1]. Module ID 1-4 is set by wiring on REV 3
units only [pdf: pwm-can p2] [help: can-modules_pwm]. Typical uses: water pump (runs in intervals during
the first 5 minutes even with the engine off), fuel pump, fan via a user PWM table [help: can-modules_pwm].

Protocol, 11-bit, little endian [help: can-modules_pwm]:
- Module to ECU, 0x110 + n, DLC 5: temperature u16 (40 = -40 C, 380 = 130 C, which fits C = raw/2 - 60),
  current u16 (2048 = 0 A, 4095 = 50 A), byte 4 status 0 ok, 1 overload.
- ECU to module, 0x300 + n, DLC 4: frequency u16 20-1000 Hz, duty u16 0-1000 = 0-100 %.
- The command must arrive at least 10 times per second, or the module turns the output off.
- Errors: 83 no connection, 84 overtemperature or overcurrent [help: information-error_codes].
- A module with a faulty REV identification reports wrong current: `Test setting 1` to `4` = 21022
  corrects PWM module 1 to 4 [help: settings-configuration-manual_firmware_update].
- Collides with Dodge 8HP (module 2, 0x112) and Suzuki Jimny 2018 (module 4, 0x114) [help: can-id_list].

## 3. CAN WBO (lambda) module

One LSU sensor per module, up to 8 modules on any MaxxECU [help: can_modules-single_wbo].
Module 2.0: bitrate set from MTune; 2.1: lambda range up to 2.4, stronger heater. All modules ship as
ID 1 [help: settings-can_lambda_module_setup].

Setup (CAN Bus > CAN lambda module setup; `CANLambda Setup ID`, `CANLambda Setup Package`,
`CANLambda Setup SensorType`, `CANLambda Setup BitRate`):
1. Install the module in CAN settings.
2. Connect ONE module only, choose ID, package (default or reduced) and LSU 4.2/4.9, write to module.
   Two modules connected while writing get the same ID.
3. Assign the new lambda to cylinders in the lambda sensor setup, or lambda control misbehaves.
4. Restart the module after unplugging the sensor.
A pre-wired LSU 4.2 module needs a re-pinned connector for an LSU 4.9 (pin map in
[help: wirings-wbo_can_module]); write the sensor type before connecting the 4.9 sensor.

Protocol, as published [help: settings-can_lambda_module_setup]:
- ECU to modules, optional: 0x1AA521C0 (29-bit), 1 byte, 1 = heater on; absent = on.
- Base + 0, little endian: lambda u16 x 0.001, O2 % x 0.01, status bits (0 active, 1 warming up, 3 Vref
  error, 4 pump error, 5 warm-up failed, 6 too cold, 7 too hot). Use the value only when warm-up and all
  error bits are 0.
- Base + 1 (optional, logging): module temperature 1 C, Vref mV, heater duty 0.1 %.
- Base + 2, big endian: Ri ohm, Vs mV, Ip 0.001 mA, pump drive 0-4095.

Contradiction: the setup page lists bases 0x180, 0x185, 0x18A ... 0x1A3 (step 5); the vendor ID list
gives 0x180-0x182, 0x188-0x18A ... 0x1B8-0x1BA (step 8) [help: can-id_list]. Counting does not settle it:
three IDs per module fit in either step, and no screenshot or base map shows a module 2-8 ID. The setup
page is written for third-party module makers; the ID list is the one behind MTune's known-conflict
warning [help: settings-diagnostics-tune_problems-known_can_conflict]. Module 1 is 0x180-0x182 in both.
Capture the module before planning IDs in 0x180-0x1BA. Errors 181-188 = module X not talking; 191-196 lambda module faults
[help: information-error_codes].

## 4. Expansion module

12 analog inputs (also usable as digital), 4 pulse inputs, PWM outputs and H-bridges, on CAN with 29-bit
IDs, all values little endian [help: can-expansion_module]. Wiring: CAN L pin 7, CAN H pin 8 [pdf: expansion p2].
- Base ID default 0x2010 (`Expmod {n} BaseAddr`, from 1.157). Base maps use 0x2010, 0x2110, 0x2210,
  0x2310 for modules 1-4 [maps: Expmod {n} BaseAddr].
- Module to ECU: base+0 status (H-bridge 1/2 current, digital states bits 0-11 AIN, 12-15 pulse);
  base+3..+5 AIN 1-12 in mV; base+6 pulse 1 frequency x 0.1 Hz and duty x 0.1 %.
- ECU to module: base+10..+13 PWM 1-8 (frequency, 0 = leave the channel alone; duty 0-1000);
  base+14 on/off outputs with a mask byte. These offsets are decimal (base+0x0A..0x0E), the configuration
  ones below hex.
- Configuration (stored in the module): base+0x10 pull-ups and AIN rates 1-2000 Hz; base+0x11..+0x14
  trigger inputs (pull-up, edge, auto threshold, thresholds -10 to +10 V, rate); base+0x15 output
  timeout x 0.1 s (0xFF none) and H-bridge current limit 7.5/9/10.5/12.5/15 A; base+0x16 bitrate and new
  base address, guarded by key bytes 0xCC 0xAA and 0xCA 0xAC; bitrate byte 0 = 500 k, 0x10 = 1 M,
  0x20 = 250 k, other values 500 k.
- MTune "Module CAN setup" writes bitrate (250 k, 500 k, 1 M) and base address to a NEW module
  (`Expmod {n} NewBaseAddr`, `Expmod {n} NewBitrate`) [help: settings-can-expansion_module_setup].
  Program one module at a time, as with the WBO module [assumed].
- An expansion module occupies base to base+0x16: two modules need bases at least 0x17 apart.

## 5. Discontinued modules and the CAN analog inputs

- E-throttle module (STREET and V1): 0x201-0x203 or alternative 0x187-0x189; error 85
  [help: can-modules_e-throttle, information-error_codes]. The alternative set overlaps WBO module 2
  (0x188-0x18A in the ID list).
- Input module (V1 analog inputs), output module (8 x +12 V), traction module (I/O and G sensor):
  2016; traction software support removed [help: settings-can_modules].
- `CANTEMP {n} ...` (n = 1-4) and `CANAIN {n} ...` (n = 1-5) are full analog calibrations (class,
  predefined sensor, 18-point voltage/value table, filter, failsafe) for nine "CAN analog" channels
  [mtune: ecuSettingsDefinitions.xml]. Their real-time channels are CAN Temp1-4 [168]-[171] and CAN
  AIN1-5 [172]-[176], with raw voltages [159]-[167] [mtune: ecuRealtimeDataDefinitions.xml]. They belong
  to the discontinued input module (inferred: names, 1.20 origin, `HaveCAN Input1`). Base maps carry only
  template values. Ignore them unless `HaveCAN Input1` is 1.

## 6. CAN keypads

Blink Marine PowerKey/RacePad keypads, 4, 6, 8, 12, 15 keys, J1939 protocol; up to 2 on the ECU
[help: settings-can_keypad, settings-can_keypad-keypad_settings] [mtune: ecuRealtimeDataDefinitions.xml].
Grayhill/MoTeC 15-key (CANopen) only through a PDM at 1 Mbit/s, keys reach the ECU as PDM button states.

Setup [help: settings-can_keypad_setup]:
- Bought from MaxxECU: J1939 already. J1939 default 250 kbit/s; MaxxECU 500 kbit/s. Set ECU to 250 k,
  restart, write keypad bitrate 500 k, set ECU back to 500 k, restart.
- From CANopen (factory 125 kbit/s, ID 0x15): unplug the PDM CAN pins, match the ECU bitrate, write
  protocol J1939, then the bitrate steps above.
- Keypads on PRO CAN2 need a termination resistor [help: wirings-can_keypads].
- Changing the backlight later: do not touch the bitrate field.

Tune names: `CAN Keypad Baudrate` (default 2, which is 500 kbit/s per the help, inferred; 3 also seen),
`CAN Keypad Protocol`, `CAN Keypad CANOpenID` (21 = 0x15), `CAN Keypad Brightness` (0-63, default 63),
`CAN Keypad Backcolor`, `CAN Keypad Ledshow`; per key `CAN ECU Keypad {n} Func {k}` and `Func2`
(input functions, 255 = none), `KeySteps` (momentary or 2-6 positions), `Colors`, `FaultIndication`;
`CAN ECU Keypad {n} Buttoncount` [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save]
[maps: CAN Keypad Baudrate]. Live: Keypad 1 connected [982], Keypad 2 connected [1235], button states
per key [mtune: ecuRealtimeDataDefinitions.xml]. A key's input function fires when its state leaves 0;
for state 2+ use internal outputs on the button state [help: settings-can_keypad-keypad_settings].

## 7. Third-party devices: CANchecked MCE18, Davis VPS, EGT

- CANchecked MCE18 (analog and digital inputs over CAN): MTune ships load-in tunes under
  BaseMaps/Load in tunes; right-click CAN inputs, "load page from another file" [help: can-external_devices-canchecked_mce18].
  The v3.1 file fills inputs from 0x700 (AIN as u16 big endian, x 500/1023, resolution 0.01, 0.5 s
  timeout), frequency inputs in Hz from 0x703, ethanol as Freq 1 - 50 (Destination 114), DQ250 clutch and
  oil data from 0x704 (inputs 21-28), and sends CAN output 1 on 0x640 [maps: CANInVal {n} MsgID].
- Davis Technologies VPS: load-in tune with accel X (0x403 byte 3) and pitch (0x403 byte 1), roll
  (0x407 byte 6), signed 16-bit big endian (inferred types) [maps: CANInVal {n} ValueType].
- EGT: MaxxECU has no CAN EGT module. V1, RACE and PRO measure type K directly; STREET uses a 0-5 V
  amplifier on an analog input [help: information-egt_measurement_external]. MTune ships a load-in tune for
  the CANchecked TCCxx thermocouple box: 10 channels on 0x705-0x707, u16 big endian, / 4 at resolution 1
  (0.25 C steps), 0.5 s timeout, Destination 0, so they are user CAN channels only [maps: CANInVal {n} MsgID].
  Feeding the EGT functions needs a Destination class number that is not documented. All 8 EGT fields
  of the default protocol are sent even when not configured [help: can-default_maxxecu_protocol].
- Dashes that read the default protocol: [can.md](can.md) section 4.

## 8. Vehicle (OEM) protocols

About 50 cars [help: can-oem]: VAG (Audi A4 B7, RS6 C5, S3 1.8T, S3 8P, S4 B6, Golf R32, Passat R36,
Polo GTI), BMW (E39 M5, E46 MS42/MS43, E9x MSS60), Ford (Falcon FG, Fiesta, Focus RS/ST, Mustang S197
three variants, S550), GM (Corvette C6, Epsilon, PPEI Corsa), Honda S2000 AP2, Lotus (2007/2009, 2010,
2017), Mazda (BT-50, RX8), Mercedes W203/W209/W211, Nissan (350Z, Patrol TB48), Porsche (996, Boxster),
PSA, Renault Clio II, Skidoo (900R 2022/2024, 900T), Suzuki (Jimny 2018, Swift), Toyota (E150, GT86),
Volvo (C30, ME 7.0.1 at 250 k, ME 7.0.1 2005+), CAN-AM Maverick X3, KTM quickshift.

How to choose:
1. Pick the car and the ECU generation the cluster/ABS came with; the page lists what works and what not
   (each OEM page: inputs, outputs, issues, changelog).
2. Set the bus speed the car uses: Lotus 2007 1 Mbit/s, 2009 500 k; Volvo P2 250 k; Peugeot 206 250 k
   [help: can-oem_lotus_elise_exige, can-oem_volvo_me70_250, can-oem_psa_peugeot].
3. From 1.160: decide which car signals to use (brake, clutch, speed, ESP, AC, cruise)
   [help: settings-can_protocols].
4. Calibrate wheel circumference before the wheel speed correction, and fuel consumption before the
   cluster fuel flow correction [help: settings-can_protocols].
5. `OBD VIN` must be right: some protocols put it on the bus [help: settings-can-obd2_output].
6. BETA in the help (Fiat 500, Falcon, Fiesta, S550, Land Rover, Lotus 2017, BT-50, Clio, E150, Volvo):
   bench test every lamp and gauge.
7. Inputs only some protocols use: CAN System Fuel Level (Corvette C6), Torque Value (Patrol TB48,
   optional S3 1.8T and Polo), Fuel Consumption Meter (E46), User Input 1/2 and User Output 1 (Maverick
   X3) [help: input_functions-can_system_fuel_level, input_functions-can_system_torque_value,
   input_functions-can_system_fuel_consumption_meter, input_functions-can_system_user_input_1].
8. Buttons the protocol reads can be reassigned with OEM CAN buttons (`OEMCAN DIN PinFunc {n}`, 10
   buttons, states OEM CAN Button 1-10 [931]-[940]) [help: settings-inputs-oem_can_buttons]
   [mtune: ecuRealtimeDataDefinitions.xml].

E46 example of what a protocol drives: tacho, odometer, CEL, temperature, overheat, fuel consumption
gauge (reusable as boost gauge), oil temp and shift lights on the M3 cluster, cruise lamp, charge lamp
(on below 400 RPM, or under 11.0 V above it, from 1.161.1) [help: can-oem_bmw_e46_330i_ms43].

## 9. Powertrain and peripheral protocols

Powertrain (`CAN Protocol Powertrain`, bus `CAN Protocol Powertrain Bus`, ID offset
`CAN Protocol Powertrain ID Offset` from 1.149): BMW DCT, CANTCU, Dodge 8HP, external TCU, Mercedes
722.6, Turbolamik, VAG DQ250/DQ500/ZF 5HP, Haldex GEN1 [help: can-powertrain]. Details in
[transmission.md](transmission.md).
- Haldex GEN1: a user table with input function CAN System Torque Value, 0-100 % = rear torque; do not mix
  with another OEM protocol on that bus [help: can-peripherals-vw_haldex_gen1].

Peripheral (`CAN Protocol Peripheral`, from 1.142) [help: can-peripheral_control]:
- BMW E9x EKPM fuel pump module (EKPM2/3): analog input function CAN System EKPM control 0-100 %
  (0.1 resolution); without it the ECU drives the pump from RPM, on-time, prime and TPS. Not needed when
  the E9x MSS60 OEM protocol runs. Wake-up on KL15; 120 ohm between pins 8 and 15 if CAN fails
  [help: can_peripheral_control-bmw_e9x_ekpm].
- BMW E85/E86/E83 EKPM2: no variable control, prime then full [help: can_peripheral_control-bmw_e85_ekpm].
- Volvo P1 electro-hydraulic steering (C30, C70, S40, V50): 80 A fuse, outside any PDM; switch its
  +12 V on after start; speed by a user table (0.1 resolution) with input function CAN System Power
  Steering Control 0-100 %. No pump on the bus = nothing sent and no error. Message 0x2104136 at 10 ms
  from 1.161 [help: can_peripheral_control_volvo_powersteering].
- Toyota Prius NHW20 EPS: assist % above 0 enables it; with no valid CAN it goes fail-safe after about
  8 s; swapped H/L is the usual fault [help: can_peripheral_control_toyota_prius_nhw20_epas].
- BMW E8x/E9x EPS: enable and drive with a user table [help: can_peripheral_control_bmw_e8x_epas].
- Ecutek RaceRom9 port injection: one 8-byte frame, byte 0 = 17, aux pulse width u16 little endian,
  fuel pressure, ethanol, user table 1 (0-255), CRC8 init 0 over bytes 0-6 [help: can_peripheral-ecutek_racerom9_pi].

Shifter: BMW Fxx DCT shifter sends 0x12F, 0x3FD, 0x202, 0x293, 0x393, 0x328, reads 0x197; position values
0 none, 1 mode, 2 R, 4 N, 8 up, 16 down, 32/64 Drivelogic [help: settings-can_protocols].

## 10. Flaws to look for

- Two WBO modules left at ID 1, or a module ID inside another device's range (0x180-0x1BA).
- PWM module 2 with Dodge 8HP, PWM 4 with a Jimny bus, PDM20 2 with a Mustang 2011-2014 bus.
- Two expansion modules with bases closer than 0x17.
- Keypad at 250 k on a 500 k bus (keypad never connects; Keypad 1 connected stays 0).
- Volvo or Prius steering powered through a PDM channel.
- EKPM protocol on with the MSS60 protocol also driving the pump.
- MCE18 load-in file loaded over inputs already in use (v3 and v3.1 fill inputs 1-28).
- Discontinued E-throttle module on its alternative IDs with a WBO module 2.
- OEM protocol enabled with the default bitrate on a 250 k or 1 M car.

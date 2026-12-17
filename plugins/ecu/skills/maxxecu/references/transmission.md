# MaxxECU: transmission control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Which transmission, which path
- 2. Hardware and licence
- 3. What the TCU needs and what it reports
- 4. The torque channel
- 5. Common setup order
- 6. Direct control: GM and Toyota automatics
- 7. Mercedes 722.6 (NAG1, EGS52)
- 8. External TCUs: CANTCU, Turbolamik, generic protocol
- 9. Common faults
- 10. Sequential gearbox and Liberty settings pages
- 11. Flaws to look for

This file covers the common rules and the non-CAN and external paths. The three big CAN controls (ZF 8HP,
BMW DCT, VAG DSG) are in [tcu-8hp-dct-dsg.md](tcu-8hp-dct-dsg.md). Sequential, drag and Liberty
settings are in section 10 here; shiftcut, blip and transbrake are in [motorsport.md](motorsport.md). CAN basics: [can.md](can.md).

## 1. Which transmission, which path

| Transmission | Path | MTune menu | Status |
| --- | --- | --- | --- |
| Sequential, dog box, drag (air or solenoid shifted), Liberty | ECU drives solenoids and cuts | Motorsport, Sequential transmission | see [motorsport.md](motorsport.md) |
| GM 4L60E/4L65E, 4L80E/4L85E | ECU drives shift, line pressure and TCC solenoids | Transmission control | released [help: wirings-auto_transmissions] |
| Toyota A340E, A341E, A650E | same | Transmission control | released (A340E and A650E 1.124) [help: wirings-auto_transmissions, software_releases-1_124] |
| ZF 8HP GEN1 (45, 70, 90) | CAN to a reflashed OE TCU, Dodge protocol | Dodge 8HP | BETA since 1.150 [help: advanced-8hp] |
| BMW GS7D36SG DCT, GEN1 (E9x M3) and GEN2 (M4) | CAN to the OE TCU | DCT | BETA since 1.146 [help: advanced-bmw_dct] |
| VAG DSG DQ250, DQ500 (MED 9.1 cars) | CAN to the OE TCU | DSG | DQ250 1.133, DQ500 1.143 [help: can-peripherals-vag_dsg] |
| Mercedes 722.6 (NAG1) with EGS52 | CAN to the OE EGS52 | CAN powertrain control | BETA, 1.162.1 [help: can-powertrain-mercedes_722_6_nag1_egs52] |
| Any box with an external TCU | CAN, MaxxECU external transmission protocol | CAN powertrain control | CANTCU, Turbolamik, OFgear NAG1 [help: can-peripherals-external_transmission_controller] |

The powertrain control list [help: can-powertrain]: BMW DCT, CANTCU, Dodge 8HP, External TCU control, Mercedes
722.6 / NAG1, Turbolamik, VAG Automatic pre 2012 (DQ250, DQ500, ZF 5HP), VW Haldex GEN1. The VAG 5HP24A page is
only a pointer; no 5HP setup is documented in the pages read. The same page says to check each enabled
protocol and the CAN ID list for collisions before enabling it.

MaxxECU does not need to control the engine for the 8HP, DCT or DSG protocols, but it must hold valid engine
data, and the help says the best result is when it controls both [help: can-peripherals-vag_dsg,
advanced-8hp_standalone_controller].

## 2. Hardware and licence

| Item | 8HP | BMW DCT | VAG DSG | GM/Toyota auto | Mercedes 722.6 |
| --- | --- | --- | --- | --- | --- |
| MaxxECU model | all models [help: advanced-8hp-faq] | all models [help: advanced-bmw_dct-installation] | all models ("all MaxxECUs") [help: advanced-vag_dsg] | PRO for all (index page); A650E page: GEN2 RACE or PRO; A340E page: PRO recommended, smaller models lack I/O. The pages disagree [help: wirings-auto_transmissions, wirings-auto_transmission-toyota_a650e] | not stated |
| Cable harness | MaxxECU 8HP GEN1 harness, ID 2283 (Dodge shifter) or 2287 (BMW shifter) [help: advanced-8hp-installation_and_wiring] | ID 2015 (M3 GEN1) or 2254 (M4 GEN2) [help: advanced-bmw_dct-installation] | OE 20-pin (DQ250) or 16-pin (DQ500) connector, MaxxECU part 2121 for the 20-pin [help: advanced-vag_dsg] | own wiring | own wiring |
| TCU | OE GEN1 TCU, supported part number list, reflashed to MaxxECU Dodge firmware | OE TCU; GEN1 M3: GTS-based firmware needed; GEN2 M4: custom firmware | OE TCU from a MED 9.1 car, hardware ID list | none (direct solenoids) | real EGS52 |
| Flash tool | ACDP2 8HPxx TCU tool (product 2277); only this tool reads and writes the full memory area [help: advanced-8hp-reflash_procedure] | GEN1: INPA with WinKFP; GEN2: xHP flash tool app [help: advanced-bmw_dct-bmw_dct_tcu_firmware_flashing] | not required | none | not stated |
| Brake switch input | needed to engage any gear | needed | needed | recommended | from ABS frames (emulated) |

Licence. No MaxxECU feature licence or unlock code for transmission control is documented in the pages read.
The paid items are third party: the xHP flash licence plus map-pack voucher codes for the GEN2 DCT
[help: advanced-bmw_dct-bmw_dct_tcu_firmware_flashing], the ACDP2 tool and module authorisation for 8HP
[help: advanced-8hp-reflash_procedure], and the MaxxECU custom 8HP firmware files, which are handed out
on request by email with a screenshot of the TCU ident and binary readouts of the flash and EEPROM
[help: advanced-8hp-tcu_firmware]. The E9x M3 custom clutch-pressure firmware cannot be written with WinKFP
and the TCU must be sent to MaxxECU in Sweden [help: advanced-bmw_dct-bmw_dct_tcu_firmware_flashing]. The 8HP
files must not be used with an OE Dodge or any other ECU. A separate "special license" exists for the NHRA
firmware, a different build (1.120) [help: software_releases-1_120]. One 8HP page says the 8HP control
is "still in BETA" while another says public BETA; both mean unfinished.

Single and dual CAN. Only the PRO has two CAN buses; all other models have one [pdf: quickstart p3]. The
BMW protocol should sit on one bus because of the message load [help: can-peripherals-bmw_e92_dct]. The 8HP protocol listens only on its configured bus on
dual-bus ECUs since 1.160 [help: can-peripherals-dodge_8hp]; the 1.160 note for the vehicle CAN integrations says the same; for DCT and DSG it is [assumed]. A DCT on a different bus
from the E9x vehicle integration needs 1.161 or newer; the GEN1 DCT checksum of 0x1D0 was fixed in 1.162 [help: software_releases-1_161, software_releases-1_162].

## 3. What the TCU needs and what it reports

The OE TCU expects frames the old engine ECU and the ABS, cluster and gateway used to send. MaxxECU
builds them from its own data. All of these must be valid [help: advanced-8hp-can_protocol,
can-peripherals-vag_dsg, advanced-bmw_dct]:

| Data to the TCU | 8HP | DCT | DSG |
| --- | --- | --- | --- |
| Engine torque table (true engine torque) | required | required | required |
| Engine RPM | yes | yes | yes |
| Brake pedal or stop light | yes | yes | yes (brake pressure optional) |
| Throttle or pedal position | yes | yes | yes |
| IAT, CLT | yes | not listed | yes |
| MAP | not listed | not listed | yes |
| Battery voltage, actual rev limit, ECU run time | yes | not listed | not listed |
| Vehicle or wheel speed | emulated from TCU output shaft speed (needs correct final ratio and circumference) | required and must be accurate | required, undriven wheels preferred |

What the TCU reports back as MaxxECU real-time values:

| Report | 8HP | DCT | DSG |
| --- | --- | --- | --- |
| Gear, mode | target gear, transmission mode, selector switch | DCT Gear, transmission mode, selector, commanded gear | DSG GEAR, transmission mode, shifter mode, paddle status |
| Shift status | 0 off, 1 active, 2 up, 3 down | 0 off, 1 up, 2 down | 0 off, 1 up, 2 down |
| Torque reduction request | request flag and target (Nm) | torque reduction request, torque target request | DSG torque target request |
| Temperatures, pressures | oil temp; clutch A to E and line pressure with Binary4 | oil temp (108 degC means a TCU error code); clutch and line values when TCU diagnostics is on | with DQ500 diagnostics: oil temp and pressure, clutch 1 and 2 temp, pressure, torque, slip |
| Last shift time | ms, TCU "starts" to "seated" | ms, not the true shift duration | not listed |
| Blip target RPM | MaxxECU computes its own | from the TCU, GEN1 only | not listed |

Gear numbering differs. DCT gear and DSG gear: -2 Reverse, -1 Park, 0 Neutral, 1 to 7. 8HP Target Gear, and VSS GEAR which the
CAN protocol feeds: -3 Park, -2 Unknown, -1 Reverse, 0 Neutral, 1 up [mtune: ecuRealtimeDataDefinitions.xml]. A reverse light on VSS GEAR == -1 works for all three. The 8HP
channel is the target gear, updated just before a shift; the DCT and DSG channels are the actual gear. Shift status for DCT and DSG is 1 = up, 2 = down; for 8HP the up value is 2 and down is 3. Using one table
for both without a 4D axis on the right channel applies the wrong row [help: advanced-8hp, advanced-bmw_dct,
advanced-vag_dsg].

## 4. The torque channel

All three CAN TCUs get an "engine torque" number that is the main handle on clutch pressure. Ranges
sent [help: advanced-8hp-mtune_control, advanced-bmw_dct-mtune_control, settings-dsg_control]:

| TCU | Range sent | Table |
| --- | --- | --- |
| ZF 8HP | -500 to 1547 Nm | `Dodge 8HP Torque Table`, `Dodge 8HP Torque Adjust` |
| BMW DCT | help -1024 to 1023 Nm; the table limits in MTune are -1023 to 1023; further limited by `DCT TorqueLimit` (200 to 1023, default 1023) [mtune: ecuSettingsDefinitions.xml] | `DCT Torque Table`, `DCT Torque Adjust` |
| VAG DSG | 0 to 620 Nm | `DSG Torque Table` |

Rules the help states for all of them:
- Too little torque sent: more clutch slip. Too much: shifts too hard. Sending more than the engine makes
  gives TCU adaptation error codes and odd shifts after a while. Do not send 620 Nm for a 350 Nm engine.
- The value is absolute torque in Nm, not a percentage, and not a retard or adder. The correction tables are
  multipliers in % where 100 % means no change (8HP: 80 % removes 20 %; DCT: 100 % is the normal value).
- Use true engine torque as the goal. Idle should be low (DCT help: -100 to 50 Nm) or the car creeps without brake.
- For a boosted engine, do not use pedal as the only load axis: make a user table of TPS and MAP (0 to 100)
  and use it as the load axis [help: advanced-8hp-mtune_control, advanced-bmw_dct-mtune_control].
- Torque reduction request: the TCU asks the engine for less torque during a shift. MaxxECU turns that into a
  shiftcut (cut %, retard, ramp back). The size of the request in Nm is for information; the tuner decides how much cut.
  8HP: "always better to start with too much reduction than too little" [help: advanced-8hp-shift_control].
- Direction: the torque value goes from MaxxECU to the TCU (8HP channel 901, DCT 719, DSG 1012); the TCU sends its reduction request and target back (8HP 903 and 911, DCT 1019 and
  777, DSG 1014) [mtune: ecuRealtimeDataDefinitions.xml]. Torque sent too low means clutch slip, too high means hard shifts and adaptation codes; section 7 of
  [tcu-8hp-dct-dsg.md](tcu-8hp-dct-dsg.md) lists what else the TCU needs.
- The torque tables in the base maps are real but differ by engine: table maxima run from 700 to 1400 Nm (8HP) and 550 to 1023 Nm (DCT), 0 where unused
  [maps: DCT Torque Table, Dodge 8HP Torque Table].

## 5. Common setup order

1. Wire power and CAN. The TCU main supply must be on before wake-up (8HP: 10 to 15 s). For the DCT, the main
   supply must be powered at the same time as the MaxxECU. The 8HP TCU has no built-in CAN terminator
   [help: advanced-8hp-installation_and_wiring, advanced-bmw_dct-installation].
2. Inputs: brake switch (the digital input Brake pedal/stop light active, check it goes 0 to 1 on the pedal),
   at least one accurate wheel speed (verify with GPS), engine data per section 3.
3. Activate the protocol: CAN Bus, CAN settings, CAN powertrain controls; set gear calculation to
   CAN protocol (OEM) in Speed/Gear [help: advanced-bmw_dct, advanced-vag_dsg, advanced-8hp].
4. DSG: confirm CAN load rose about 25 % when the protocol turned on. If it did not, wiring or TCU is wrong
   [help: advanced-vag_dsg].
5. Read TCU error codes (INPA or xHP app for BMW, VAG-COM for VAG, any scanner for 8HP, the 8HP Auto erase TCU DTC
   setting does it at start) and clear them. Disconnect TCU power during a MaxxECU firmware update, or clear and
   restart the TCU afterwards, or it stores strange codes.
6. Log the real-time values of section 3. Verify gear, shift status and torque are plausible.
7. Set the TCU settings page, then the torque table, then shiftcut, then blip. Details per transmission in
   [tcu-8hp-dct-dsg.md](tcu-8hp-dct-dsg.md).

Do not enable the shifter emulation together with the OE shifter on the same bus (DCT, DSG and 8HP all say so).
Emulation needs momentary inputs; send a short pulse only. The 8HP and DSG shifter emulation pages list the inputs
[help: advanced-8hp-shifter_emulation, advanced-vag_dsg_shifter_emulation, advanced-bmw_dct-shifter_emulation].

## 6. Direct control: GM and Toyota automatics

Menu Transmission control: General settings, Shift points, Shift points switched, Shift points RPM based, Line
pressure, Lockup converter, Accumulator pressure [help: settings-transmission_control, settings-transmission_control-general_settings].
Supported: 4L60E/65E, 4L80E/85E, A340E, A341E (same control, different ratios), A650E.
The engine must at least idle for the transmission to work. "Gear selector" means the stick position of the
transmission range switch, not the shifter [help: wirings-auto_transmissions].

Inputs (GM): drive shaft speed (VR), optional input shaft speed, Auto transmission gear selector A, B, C, line
pressure sensor (recommended; the OE 4L80E has none), brake, UP and DOWN. The OE range switch cannot tell Park from
Neutral on A, B, C alone; use an extra switch for park. If the selector does not follow the stick: pull-ups on each
input, range switch grounds each line, sensor ground connected, watch A, B, C in MTune
[help: wirings-auto_transmission-gm-4l80].
Outputs (GM): shift solenoid A and B, line pressure solenoid, 4L60E 3-2 solenoid, TCC solenoid. 4L60E and 4L80E pin
tables are in the help; pin C is pressure control +12 V, pin D is the switched ground.

Toyota A340E and A341E: selector A, B, C, D codes: first gear A, second B, third C, overdrive C plus D (all
others off). Solenoids (columns 1 and 2 of the help table, taken as S1 and S2): 1 on, 2 off gives first; both on second; 1 off, 2 on third; both off overdrive.
Low-side outputs for SLU (lock-up), SLN (accumulator), SLT (line pressure) with flyback to the transmission +12 V
(PRO GPO 23 to 30); S1, S2 high-side. Front speed input is the input shaft sensor, rear is the drive shaft sensor.
Line pressure monitoring is required. A650E: selector A = L, B = 2, C = D, D = R; adds S3 and S4; needs GEN2 RACE
or PRO [help: wirings-auto_transmission-toyota_a340e_a341e, wirings-auto_transmission-toyota_a650e].
Gear selector switch inputs on both (A340E, A341E, A650E): with the switch common terminal on GND any DIN works; with it on
+12 V (stock), use a DIN with pull-ups disabled or a 0 to 5 V AIN.

General settings [help: settings-transmission_control-general_settings]:
- Shift mode (`TransCtrl ShiftMode`, 0 or 1): manual (selector or buttons) or automatic. The system never
  shifts above the selector position.
- Speed source: independent calculation from drive shaft speed, or driven wheel average. The help repeats the
  manual-mode sentence under the second option; it is a copy error.
- Axle ratio, wheel circumference (`TransCtrl FinalGear`, `TransCtrl WheelCirumference`). Input shaft speed is
  calculated from output speed when no input sensor is fitted, and then slip cannot be shown.
- Gear ratios stock or custom (`TransCtrl GearRatio Mode`, default 0; `TransCtrl GearRatio 1` to `6`, 0 to 8; defaults 2.48, 1.48, 1, 0.75, 0.65, 0); unused gears 0. Final drive default 3.226, circumference default 2120 mm [mtune: default.MaxxECU-save].
- Launch gear: with the launch switch active the system holds the chosen gear (1 to 4; `TransCtrl Launch Gear Enable`,
  `TransCtrl Launch Gear`) and shifts to gear 1 on release, to raise stall torque on a footbrake launch.
- Time between shifts, up and down (1.157; `TransCtrl MinTimeBetweenShift Up`, `Down`).

Shift points: lowest and highest used gear (`TransCtrl FirstTable MinGear` 1, `MaxGear` 4 in the maps), load axis
(TPS or pedal, e-throttle 1 or 2, a table, or effective throttle that switches to throttle 1 during cruise).
The table is up and down curves per gear against load (`Shift 1 Up Speed`, `Shift 1 Up TPS`, and so on, six
points each) dragged on the screen. A second set (`Shift pt2 ...`) is selected by the digital input Auto
transmission, switch to 2nd shift table. The RT value Shift Mode shows which table is in use. RPM based WOT shifting:
enable, always or by the input Auto transmission, enable WOT RPM shift; min TPS (`TransCtrl RPMShift Min TPS`, 65 to 75);
shift to shift delay; shift RPM per gear (`TransCtrl RPMShift RPM1` to `RPM6`, 2000 to 16000, defaults 6000, 6900, 6900, then 0; timeout default 2 s; min TPS default 75). Enter RPMs that
include the transmission's own shift delay [help: settings-transmission_control-shift_points_rpm_based].
Automatic transmissions cut on upshifts only since 1.148 (see [motorsport.md](motorsport.md)).

Line pressure [help: settings-transmission_control-line_pressure]: standard solenoid frequency and duty, or user
settings (frequency, duty for min and max pressure); a 0 to 100 % duty table (`TransCtrl LineP Table`, RPM against
MAP in the maps). There is no closed loop. Fit a pressure sensor and adjust the table by hand. The transbrake input
forces 100 % duty (1.146; 1.145 and earlier used the launch input).
Accumulator pressure: idle duty while moving, zero-speed duty under 1 km/h, shift duty and time tables
(`TransCtrl AccPressure ShiftDuty Table`, `TransCtrl AccPressure ShiftTime Table`), fixed frequency. A shift loads table duty temporarily, then returns to idle duty.
Lockup converter [help: settings-transmission_control-lockup_converter]: enable; mode auto, manual or both; min gear
(`TransCtrl TCC Min Gear`), min engine temp; partial throttle window (min and max TPS, min and max MAP), disable RPM
(`TransCtrl TCC Disable RPM`, default 900; put it just above idle), brake disengage (1.150), locked during shifts (`TransCtrl TCC Keep During Shifts`), max
input to output RPM difference (needs an input shaft sensor; 0 ignores), enable RPM and enable speed tables; full
throttle lockup (`TransCtrl WOTLockup Enable`, min gear, TPS, RPM, speed). TCC PWM output with ramping, min and max duty, ramp
tables (1.145). Delays: shift to lockup (`TransCtrl TCC ShiftToLock Delay`, default 1 s), lockup to shift (`...LockToShift Delay`, 0.3 s) and a general delay (`TransCtrl TCC Delay`, 3 s). Defaults: min gear 4, min TPS 5, max TPS 65, min MAP 40 kPa abs, ramp duty 20 to 80, ramp frequency 50 Hz [mtune: default.MaxxECU-save].
The help also says the box will not shift until the TCC is open and no extra lockup-to-shift delay is needed;
the delay setting still exists, so measure.

## 7. Mercedes 722.6 (NAG1, EGS52)

BETA, new in 1.162.1 [help: can-powertrain-mercedes_722_6_nag1_egs52, software_releases-1_162_1]. It shares the
Mercedes W203, W209, W211 vehicle CAN integration (500 kbit/s CAN C, 2000 to 2008 cars) but can run without the
car CAN. Two independent parts, one bus or two:
- Vehicle CAN integration (engine ECU side): transmits 0x308, 0x312, 0x210, 0x212, 0x608, 0x580; listens for ABS 0x200, 0x208,
  climate 0x410, ignition module 0x240, steering column 0x238.
- Transmission control for a standalone EGS52, which also simulates the whole car: shifter or paddles 0x232, ABS and ESP frames
  with counters and parity 0x200, 0x208, 0x300, 0x328, ignition 0x240, gateway 0x248, climate 0x410. It reads 0x218 (torque
  request and gear status), 0x338 (turbine speed), 0x418 (gear display, selector, oil temperature). Wheel speeds for the gearbox
  are derived from vehicle speed.
- Layouts: vehicle integration only (either bus); both on one bus (engine frames sent once); split, vehicle integration on
  CAN 1 and transmission on CAN 2 (engine frames sent on both).
- Torque handshake: the EGS52 requests a torque cut in 0x218 (M_EGS target with the MMIN bit); MaxxECU cuts to that
  target through the built-in shiftcut, reports the lowered torque in 0x312 (M_STA follows M_EGS) and sets M_EGS_Q in every frame
  while the request is active. Reported torque comes from the fuel-flow torque estimate. Shift firmness is tuned with the shift cut
  ramp rate and cut time.
- The variant code in 0x608 (body, series, engine) must match the car or the transmission and cluster pick the wrong program;
  it defaults to the W211 E55 value.
- Immobiliser: a live EZS wants the drive-authorisation answer (FBS crypto), which is not implemented. Starting needs an FBS delete,
  variant coding, or the OE ECU left on the bus for the handshake.

## 8. External TCUs: CANTCU, Turbolamik, generic protocol

External transmission controller protocol [help: can-peripherals-external_transmission_controller]: any baud rate, 11-bit IDs, little
endian. Base ID V1 0x600, V2 0x450 (offset adjustable on some controllers: offset 2 moves V1 listening to 0x602, 0x605, 0x606,
0x607). Standard CAN termination: CAN 1 has a built-in 120 ohm resistor; the PRO's CAN 2 has none.
Received by MaxxECU (V2, since 1.149 unless noted): BASE byte 0: bit 0 shiftcut request, bit 1 blip request (both 1.144), bit 2 brake switch,
bit 3 transbrake input, bit 4 launch input (1.150); byte 1 drive mode; bytes 2 to 3 error code; 4 to 5 converter slip (0 = -200 %,
0x190 = 200 %). BASE+3: gear (int8), mode (0 not engaged, 1 auto, 2 manual, 3 sport), oil temp (0x00 = -20 degC, 0xFE = 140 degC), line
pressure kPa (0 to 4000), clutch 1 and 2 temp. BASE+4: clutch 1 and 2 pressure (kPa), clutch 1 and 2 torque (0x0000 = -1024 Nm, up to 2047 Nm).
BASE+5: calculated engine torque, target engine torque, vehicle speed (km/h), clutch slip (V2: 0x0000 = -200 %, 0x0190 = 200 %; V1 scale -100 to 100 %).
Sent by MaxxECU (V2): BASE+1: RPM, MAP (0.1 kPa), adjusted VE, throttle %, CLT (0x00 = -40 degC); BASE+2 bits: blip, shiftcut, rev limit, traction limiter,
anti-lag, AC idle-up, launch, brake; ignition cut %, fuel cut %; BASE+3 bits: commanded up, down, clutch, cruise (1.151); undriven and driven wheel
speed (0.1 km/h, zero when traction control is off). The VSS SPEED source must be set to the external TCU protocol to take speed from it (1.151).

CANTCU (Finland) is a gateway for BMW F-series 8HP generations 1 and 2 and all BMW DCT. Select MaxxECU as the car protocol on the
CANTCU (v1.0.134 or newer), set CAN speed and offset on its CAN3, enable the CANTCU protocol in MTune. No custom messages
needed for blip and shiftcut. Transbrake and launch inputs since 1.150 [help: can-peripherals-external_tcu_cantcu].
Turbolamik is an external controller for ZF 6HP, 8HP and Ford 6R80 that needs soldering inside the OE TCU. TunerPro sets CAN2A type car and CAN2B
sport ECU to MaxxECU and CAN speed (default 500 kbit/s). MaxxECU transmits 0x451, 0x452 and receives 0x450, 0x453 to 0x455. Use the blip input
"enabled by digital input (throttle blip enable)" so blip stops when the TCU stops requesting, and use the blip timers as a timeout
[help: can-peripherals-turbolamik_controller]. OFgear is named for NAG1 722.6 [help: wirings-auto_transmissions].

## 9. Common faults

- No gear engages: brake input missing (8HP, DCT, DSG), TCU power sequence wrong, stored TCU codes, shifter emulation plus OE shifter, a CAN
  collision. [help: advanced-8hp-faq, advanced-bmw_dct]
- Strange DTCs after a MaxxECU firmware flash: TCU stayed powered during the update. Clear and restart. [help: advanced-bmw_dct]
- DSG goes to neutral or behaves oddly: the default CAN output v1.3 is on the DSG bus, or a PDM20 (ID 0x50) is on a car with airbag modules.
  [help: advanced-vag_dsg]
- CAN collisions in a car that keeps ABS, cluster or steering controls: use the CAN analyzer against the CAN ID list; the 8HP page says problems are
  likely even when the car is not listed, and advises wiring signals directly to inputs [help: advanced-8hp_standalone_controller].
- Shifts slow without torque reduction: 8HP above about 400 hp needs it in upshifts; "without it, shifts will be slow and sluggish".
- Wrong or noisy speed: the TCU sees four speed values and uses them for shift points and clutch slip.
- Other ECU used for the engine: MaxxECU supports the 8HP function but gives no support; a custom CAN link must provide torque cut and blip
  on request [help: advanced-8hp_standalone_controller].

## 10. Sequential gearbox and Liberty settings pages

Menu Motorsport, Sequential transmission: upshift control, upshift lockout, downshift control, downshift lockout
[help: settings-motorsport-seq_gearbox, advanced-sequential_gearbox_control]. The setup of the two kinds (analog gear sensor plus shift force, or solenoid
shifted with a shift counter) is in [motorsport.md](motorsport.md) section 9. Ranges and defaults below [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save].

- Shift counter. `Dragtrans Gearcount` 2 to 6, default 6; the page for Liberty names seven forward outputs and per-gear delays exist for gear 7 (1.154), so check the gear count
  can reach 7 on the screen. `Dragtrans Clutchreset Time` (0.3 to 10 s, default 2): the counter returns to 0 after the clutch has been pressed this long. `Dragtrans FirstDelay Time`
  (0 to 10 s, default 0.3): clutch release to gear 1 indicated. `DragTrans ResetSrc` selects how the counter resets. Gear calculation must be shiftcounter/automatic
  (sequential transmissions only) in Speed/Gear, with the real gear count set [help: advanced-liberty_gearboxes].
- Upshift control. Solenoid time fixed (`Dragtrans Solenoid Time`, 0.001 to 3 s, default 0.3) or table (`Seq Trans Up Solenoid Time Table`, 1.154, 0.03 to 3 s). Shift delay
  per gear, button to solenoid (`Dragtrans ShiftLag 1` to `7`, 0 to 3 s, default 0). Shift cut delay per gear, solenoid to cut (`Dragtrans CutOffset 1` to `7`, -3 to 3 s, default 0; negative
  cuts before the solenoid fires). Auto upshift (`Dragtrans Autoshift Enable`, 1.154): off, always on, or always on but off while the Transmission MANUAL switch or Auto transmission manual mode switch is active; RPM
  per gear (`Dragtrans Autoshift RPMPt 1` to `7`, 2000 to 18000) and minimum time since the last shift in that gear (`Dragtrans Autoshift TimePt 1` to `7`, 0.1 to 10 s). Defaults are 0, below the minimum, so fill
  both before enabling. Neutral after final gear (`Dragtrans Autoshift Neutral Enable`, `Dragtrans Autoshift Neutral Time` 0.1 to 30 s): the solenoid drops out that long after throttle falls under 10 %. The help
  says to keep the upshift lockout on so a later shift cannot go into first without clutch or transbrake [help: settings-motorsport-seq_gearbox-upshift_control].
- Upshift lockout. `UpShift Min Time Between` (0.1 to 10 s, default 1.2): inputs are ignored during it. `UpShift Ignore GearLimit` (default 0) is the "upshift limiter at max gear" option; the setting
  name suggests 1 = ignore the limit [assumed]. `UpShift TriggerType` and `DownShift TriggerType` (1.145, default 0): edge, one shift per press, or level, repeated shifts while held, spaced by the
  min time (upshift) or solenoid time (downshift); 0 is edge [assumed from the option order]. `UpShift Clutch From Neutral` (1.127, default 0): clutch switch or Transbrake bump/creep button required for N to 1 [help: settings-motorsport-seq_gearbox-upshift_lockout].
- Downshift control. `Downshift Solenoid Time` (default 0.3 s), `Downshift ShiftLag 1` to `7` (0 to 3 s), `Downshift BlipOffset 1` to `7` (-3 to 3 s, solenoid to blip start, negative blips first;
  throttle blip must be set up). Downshift cut is a separate page ([motorsport.md](motorsport.md)); `DownShiftcut Enable` defaults to 1 [help: settings-motorsport-seq_gearbox-downshift_control].
- Downshift lockout (1.99). `ShiftLockout GearCount` (2 to 8, default 6; the page says the lockout acts only with 3 to 8 gears, else downshifts are always allowed) and `ShiftLockout Ratio 1` to `8` (0.01 to 8, default
  ratio 1 is 2.2, so enter real ratios). Blocked when the resulting RPM exceeds the limit (`ShiftLockout RPM Method`: table `ShiftLockout Max RPM` 0 to 16000, or the current rev limiter) or when TPS is above
  `ShiftLockout Min TPS` (default 20 %; the page calls it the maximum TPS that permits a downshift, from gear 2 up). Reverse and neutral lockout: `ShiftLockout Reverse Clutch` and `ShiftLockout Neutral Clutch` (default
  0 = off) need clutch or transbrake, and `ShiftLockout Reverse Speed`, `ShiftLockout Neutral Speed` (default 20) cap the speed. Downshifts into reverse (from gear 0 or 1) are blocked unless speed is under the limit and the interlock is active.
  The RT value Downshift lockout shows when a downshift is blocked [help: settings-motorsport-seq_gearbox-downshift_lockout].
- Liberty. MaxxECU drives the box without the Liberty controller. Inputs: UP, DOWN, MANUAL switch, and Transbrake hold or Clutch switch; neutral switch and bump/creep optional. Outputs: Liberty
  solenoid 1 to 7 (as many as the box has) and reverse; transbrake solenoid optional. Solenoid activation time does nothing for these outputs: they stay on while in gear. The clutch/transbrake interlock
  is required with the neutral lockout, or a button press at speed can select first or reverse. Neutral after final gear is the Liberty option above [help: advanced-liberty_gearboxes, output_functions-liberty_solenoid].
- Gear numbers for these boxes follow VSS GEAR (section 3): 0 is neutral, -1 reverse. Output function "Sequential transmission shift solenoid" is a pulse output for up and down shifts on drag sequential boxes.

## 11. Flaws to look for

- CAN powertrain control on, but Gear calculation not set to CAN protocol (OEM); VSS GEAR then never follows the TCU.
- Torque table flat or copied from another engine; higher than real torque (TCU adaptation codes) or idle value too high (creep).
- No 4D axis for shift status in the shiftcut tables, so up and down use one time.
- Rev limit below the highest shift RPM (8HP, 500 rpm above is advised), or e-throttle absent and blip expected.
- Speed from MDash GPS for a DCT; wheel circumference and final ratio never verified against GPS.
- Two CAN protocols on one bus without a collision check; default CAN output v1.3 on a DSG bus.
- Lockup disable RPM below idle; TCC enabled with no input shaft sensor and a max RPM difference above 0.
- Auto transmission with no line pressure sensor; line pressure table never measured.
- Launch gear enabled on an automatic box without a transbrake input defined.
- Transmission settings left at base-map values from a different gearbox (gear ratios, final drive).
- Sequential: auto upshift enabled with RPM points still 0; gear count or ratios left at defaults (6 gears, ratio 1 = 2.2) so the downshift lockout is wrong; reverse or neutral lockout off with no clutch interlock
  on a Liberty; level trigger left on with a long press on the paddle.

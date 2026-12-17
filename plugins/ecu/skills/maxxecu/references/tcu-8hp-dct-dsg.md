# MaxxECU: ZF 8HP, BMW DCT and VAG DSG control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. ZF 8HP: scope, firmware, hardware
- 2. ZF 8HP: settings and tables
- 3. ZF 8HP: shifters, modes, transbrake, launch, clutch control
- 4. BMW DCT: scope, setup, settings
- 5. BMW DCT: torque, shiftcut, blip, launch, protection
- 6. VAG DSG DQ250 and DQ500
- 7. What the TCU must be told so the clutches do not slip
- 8. Flaws to look for

Common rules (torque channel, what the TCU needs, setup order, ranges) are in [transmission.md](transmission.md).
Shiftcut and blip pages in [motorsport.md](motorsport.md). RT value names are as the help prints them.

## 1. ZF 8HP: scope, firmware, hardware

BETA since 1.150 [mtune: ecuSettingsDefinitions.xml]. MaxxECU runs the OE Bosch TCU of a GEN1 8HP through the Dodge CAN protocol,
after the TCU is reflashed with MaxxECU's Dodge-based files. A MaxxECU can also be a standalone 8HP controller, but the engine
must supply torque reduction on request and the CAN ID list must be checked [help: advanced-8hp, advanced-8hp_standalone_controller].

Supported: GEN1 8HP45, 8HP70, 8HP90 (RWD). Not supported: GEN2 and GEN3; 8HP30 (no plan); 8HP55 (paused); 8HP65 (no plan).
AWD, xDrive and the transfer case are not controlled; an AWD-donor TCU runs only the rear drive and the transfer case motor must be
driven separately (PWM output or PWM module) [help: advanced-8hp-transfercase_control, advanced-8hp-hardware_identifier]. A donor with
start-stop most likely has a supported TCU; a box with "semi shift control" (wire plus CAN) may be a problem. Bosch TCU IDs listed as
supported include 1034420219, 221, 235, 236, 237, 267, 285 and 288; 1034420203, 209 and 210 (2048 KB memory area) are NOT supported;
220 and 222 (Audi 8HP55) are paused. Send new IDs to MaxxECU.

Firmware files, OE Dodge against MaxxECU custom [help: advanced-8hp-tcu_firmware]:

| Item | OE Dodge | MaxxECU custom |
| --- | --- | --- |
| Max engine RPM | 7650 | 9200 |
| Controllable shift RPM | n/a | 1500 to 9000, accuracy about plus or minus 200 |
| Transbrake RPM | 1400 / 2500 | 1200 / 7000, DRAG mode only |
| Max transbrake torque | 800 Nm | 1547 Nm |
| Transbrake gears | 1+2, only D1 | 1+R or 2+R, D or M, chosen with input Transmission Gear 1 lockout |
| Transbrake timeout | short | 25 s (15 s before Binary4) |
| Drive mode shift maps | many | 4: STREET (D) 5, SPORT (D) 7, TRACK/DRAG (D) and WOT 9, manual/paddles 31 |

Revisions. Binary4 (MAPS 003): internal clutch control for transbrake bump, launch strategy and clutchkick; clutch, line and converter
pressures to MaxxECU; manual-mode downshift prevention; CAN ID reorganisation; TCU temperature warning lowered from 130 to 110 degC;
transbrake min engine speed 600 rpm, min oil temp 20 degC, max time 25 s. Binary5 (BETA 1, MAPS 004): the 45 is separated from the
70 and 90 (56 turbine input teeth), full clutch control for virtual clutch and takeoff, launch and clutchkick ramps, lower line pressures.
The first custom calibration (MAPS 001) raised the OE torque ceilings (slip 460, error 200, input shaft 715, per gear 760 and so on) all to 1547 Nm, and Binary4 reports
1000 to 1530 Nm during transbrake: no OE limit protects the clutches, the torque MaxxECU sends is the only reference. MAPS flashing is not needed from Binary4. Flash order: internal flash, maps (older files only), internal EEPROM. Minimum versions: bump,
launch strategy, clutchkick need Binary4 and 1.154; clutch control and virtual clutch need Binary5 and 1.157
[help: advanced-8hp-tcu_firmware, advanced-8hp-reflash_procedure, advanced-8hp-can_protocol].

Reflash with the ACDP2 tool only; other tools cannot read and write the whole memory area. Identify the TCU, then read and save flash,
maps and EEPROM before writing. The custom files must never be used with an OE PCM or another ECU; the help says they might trash the box
[help: advanced-8hp-reflash_procedure].

Wiring [help: advanced-8hp-installation_and_wiring, advanced-8hp-faq]: MaxxECU harness 2283 (Dodge shifter) or 2287 (BMW shifter). The TCU main
supply must be on continuously, or at least 10 to 15 s, before the wake-up signal. Otherwise part of the TCU fails to initialise and paddles
do not work in manual mode; main and wake wired in parallel gives sometimes-dead paddles. 12-pin GT150 (harness side): A power (15 A fused), B wake, C CAN H,
G ground, J CAN L. TCU connector (16 pin, terminal side): 5 CAN H, 6 CAN L, 9 +12 V wake, 13 +12 V main, 14 ground. No built-in CAN terminator in the TCU.
Shifter connectors: Dodge 1 +12 V, 4 CAN H, 5 CAN L, 10 ground; BMW F 10-pin 3 CAN L, 4 CAN H, 7 +12 V wake, 8 ground, 10 +12 V; BMW F 8-pin 9 239 504-01
(repin from the harness) 1 +12 V, 2 wake, 3 CAN L, 4 CAN H, 5 ground; F90 10-pin 3 CAN L, 4 CAN H, 8 ground, 10 +12 V for power and wake
[help: advanced-8hp-wiring_information, wirings-8hp_gearbox]. Supported shifters [help: advanced-8hp-shifter]: Dodge, BMW F series, F90 M5 (repin
pin 7 to 10 on the BMW harness), E70 X5 M, X1 E84, X5 F15, JLR Evoque L494, Toyota Supra A90/A91. Paddles are required for the paddle transbrake.
Inputs needed [help: advanced-8hp-can_protocol]: true torque table, RPM, brake, throttle, IAT, CLT, battery, actual rev limit, ECU run time;
optional transbrake hold and bump. Wheel circumference and axle ratio must be right: speed defaults to a value computed from TCU output shaft speed.

## 2. ZF 8HP: settings and tables

MTune menu Dodge 8HP, pages 8HP Settings and 8HP Control [help: advanced-8hp-mtune_settings, advanced-8hp-mtune_control].

- Transmission TCU: firmware 70/90 or 45 (`Dodge 8HP TCU type`, range 0 to 2, default 1).
- Transmission mode (`Dodge 8HP TCU Mode Set Source`, range 0 to 10, default 3 = SPORT): STREET 1, SPORT 3, TRACK 5, DRAG 10, or from an analog
  input or user table; only 1, 3, 5, 10 are accepted. DRAG is required for the transbrake and is the one mode without clutch control
  [help: advanced-8hp-drive_modes]. Two base maps hold 200, outside the range; probably the "from analog/table" option, inferred.
- Shifter type (`Dodge 8HP Shifter type`, range 0 to 4, default 2). Options in the help: OE Dodge, emulation, BMW Fxx, SEQ; the number order is not verified.
  Emulation needs Park, Reverse, Neutral, Drive, Manual, Up, Down inputs, momentary, one at a time. Park, Reverse, and Drive or Manual from a parked car need brake
  and output shaft speed 0; Neutral, Up and Down are always accepted (built-in guard against P or R with a turning shaft) [help: advanced-8hp-shifter_emulation]. SEQ shifter: only UP and DOWN; double-tap and hold-to-launch rules.
- Shift strategy (`Dodge 8HP Shift Strategy`, 0 to 2): MaxxECU TCU maps, 1500 to 9000 rpm, from the shift table. HP Tuners tuning is not possible.
- Blip delay, downshift to blip (`Dodge 8HP Blip Delay`, 0 to 100, default 3). Blip is not needed to downshift.
- Manual upshift offset (`Dodge 8HP Automatic Upshift Offset`, 0 to 2000 rpm, default 0): RPM below the limiter where MaxxECU requests an upshift.
  0 disables it and the engine then sits on the limiter.
- Manual downshift prevention (`Dodge 8HP Prevent Downshift in Manual`, Binary4): drifters must enable it.
- Limit max gear in Drive: 7 or 8 (`Dodge 8HP Limit Max Gear`, default 8). Kickdown threshold (`Dodge 8HP KickDown Threshold`, 0 to 100 %, default 95, 0 disables;
  no blip request above it) and lower limit gear (2 to 7, default 4). MaxxECU also limits the target gear from the shift table and the rev limit.
- Auto erase TCU DTC (`Dodge 8HP Auto Erase TCU DTC`): erase at engine start; "do not erase" may stop gears engaging; may affect an HP Tuners tool.

Tables:
- Torque table (`Dodge 8HP Torque Table`, -500 to 1547 Nm), RPM against TPS in the base maps. Use a TPS and MAP user table as load for boost.
- Torque correction (`Dodge 8HP Torque Adjust`, 0 to 100 %): pedal against Dodge 8HP Shift Status (0 not active, 1 active, 2 active up, 3 active down).
  100 % no change; 80 % removes 20 %. The default trims torque in Active-Up at low pedal. Clutch slip kills 8HP clutches.
- Shift target (`Dodge 8HP Shift Target Table`, 1200 to 9000 rpm): RPM against throttle position (rows) and Dodge 8HP Target Gear (columns, shown 1 to 8).
  Do not rescale; rows rise linearly with no duplicates; axis must be Throttle position, or Effective throttle position with cruise control. Default rows
  8.8 to 98.8 %, RPM 1500 to 9000. MaxxECU shifts by altering the throttle position it reports to the TCU, which works only with strategy MaxxECU TCU maps.
  A 4D axis on drive mode works. If the limiter is hit in low gears the TCU lacks time to finish; lower the shift RPM there. The rev limit must be above all shift
  points, about 500 rpm over the shift RPM, or no shift happens [help: advanced-8hp, advanced-8hp-mtune_control].
- Shiftcut: the TCU requests the cut; set shiftcut mode Input controlled (shiftcut input) so the cut lasts as long as the request, with retard, ramp back and drop tables.
  Start with too much reduction. The Nm of the request is not a target. Fixed in 1.162: a shiftcut could fire in a downshift [help: advanced-8hp-shift_control].
- RT values: Transbrake 0 not active, 1 active conditions not correct, 2 active conditions correct, 3 applied, 4 cancelled; Torque Reduction Target (Nm); Target Gear;
  Last Shift Time (ms, start to seated); Converter Lockup 0 starts to open, 1 open, 2 slip, 3 closed; Clutch Control Correction (100 % none, 0 % released); Clutch
  Control Reason 0 none, 1 PRND, 2 takeoff, 3 stopping, 4 launch, 5 bump, 6 clutchkick, 7 virtual clutch; Drive Mode; Limp Home Mode; Trans fault (0 good); oil temp -20 to 140 degC;
  clutch A to E and line pressure 0 to 20 bar (Binary4) [help: advanced-8hp]. Channels: 901 Engine Torque (sent), 903 Torque Reduction Target, 904 Target Gear,
  911 Torque Reduction Request, 917 Clutch Control Reason, 920 Shift Status [mtune: ecuRealtimeDataDefinitions.xml]. Target Gear numbering is -3 Park, -1 Reverse, 0 Neutral, 1 to 8
  (the DCT and DSG gear channels use -2 Reverse, -1 Park). `Dodge 8HP TCU Diag` (0 or 1) requests extra TCU values. An adaptation reset button exists since 1.161.3.

## 3. ZF 8HP: shifters, modes, transbrake, launch, clutch control

Hold D/M+ (BMW or SEQ shifter, `Dodge 8HP Shifter Option Launch`): launch control in STREET, SPORT, TRACK and transbrake in DRAG, or launch in all modes plus transbrake in DRAG.
Park button (`Dodge 8HP Shifter Option Bump`, BMW F-series): transbrake bump, clutchkick, or both.

Transbrake [help: advanced-8hp-transbrake]. DRAG mode required. Inputs: Brake pedal, Transbrake hold button, optional bump/creep. The page lists min oil temp 20 degC, min 1000
rpm, max 7000 rpm; the firmware notes say min 600 rpm since Binary4 and 1200 for the first custom file. The pages disagree. The page also prints "max oil temp 250 degC" and "max engine oil temp 120 degC".
- Paddles (recommended): DRAG, brake, pull both paddles, rev to 1500 to 2000, release one paddle (Applied), release the brake, rev to start RPM and build boost, release the last paddle.
- Automatic by brake switch: soft brake, rev, release the brake as far as the brake light switch allows, then fully release to go. Braking hard first can leave slack and "potentially cause damages".
- Automatic by hold switch: hold button on, rev, release the button.
- `Dodge 8HP Transbrake Activation Mode`: range 0 to 1 but default 2 in the definitions and in 146 maps; the definitions are inconsistent, so check the screen.
- Bump: time 60 to 120 ms (`...Transbrake Bump Time`, stored 3 to 20, default 5; scale not verified), pressure correction (`...Bump Pressure Corr`, 0 to 50, default 50, lower = more bump). It does nothing at 1500 rpm and 10 % throttle.

Launch control strategy [help: advanced-8hp-launch_control]: for small engines on big turbos. Works in all modes except DRAG. Launch switch on zeroes pressure on all clutches (or the launch
pressure correction value); release applies 100 %. With the BMW shifter, pull to the end stop (D or M+).

Clutch control (Binary5) [help: advanced-8hp-mtune_settings, advanced-8hp-virtual_clutch, advanced-8hp-clutchkick]: disabled (only Binary4 clutchkick, 0 or 100 %), clutch control, virtual clutch
(percent correction, 100 = full pressure, "use with caution"). Clamp start (`Dodge 8HP ClutchControl Idle Target Corr`, 0 to 100, default 10 per its tooltip) and clamp end (`...Clamp End`, default 35):
find the start by stepping 0, 5, 0, 8, 0, 10 in D1 or M1 while watching unfiltered turbine speed; the end is usually 10 to 20 above, rarely over 50. All ramps use these two numbers.
Example: start 10, end 30, ramp 1000 ms: 10 in PRND, held until brake release, ramp to 30, jump to 100; ramps back 30 to 10 when braking to a stop. Ramp times are 3 to 100 in the definitions. Launch
pressure correction (`...Launch PRE Pressure Corr`): 0 lets the engine rev, 100 stops it revving. Clutchkick: input drops pressure and returns by ramp; manual mode only, not in DRAG, min speed
(`Dodge 8HP Clutchkick Enable Speed`, 5 to 255, default 15), not aborted if speed falls below it. Drifters: with rear wheels locked, an automatic downshift to gear 1 can happen unless downshift prevention is on.
Virtual clutch: a clutch position sensor 0 % released to 100 % pressed, calibrated clamp points with 5 % slack at each end; 0 % position gives 100 % correction. Torque converter: the Transmission
Converter Slip Request input raises slip, limited to about 800 rpm driveshaft slip [help: advanced-8hp-torque_converter_control].

## 4. BMW DCT: scope, setup, settings

GS7D36SG with the OE TCU. GEN1 (E9x M3 with GTS-based firmware, or 335 TCU) and GEN2 (F-series M4, custom firmware from the xHP flash tool). The DCT settings exist since 1.122; GEN1 and
GEN2 are called BETA from 1.146. The pages require you to read everything and the vendor will not answer what they cover [help: advanced-bmw_dct].

Setup [help: advanced-bmw_dct, advanced-bmw_dct-installation, advanced-bmw_dct-can_protocol]:
1. Harness 2015 (M3) or 2254 (M4). MaxxECU does not control the park solenoid: a park-lock disabling part (ID 2179) must be used. GEN2 needs the xHP WiFi OBD adapter (2246) and flash codes.
   MaxxECU should run the engine, with an e-throttle if possible: downshifts are slow without blip. OE paddles are not supported; OE shifter and drivelogic button are optional with emulation.
2. Brake switch input and at least one accurate wheel speed, two preferred; with one, use a front wheel. A static front sensor on a rear-wheel dyno gives shift trouble above second. A rear sensor
   in a burnout causes automatic shifts even in manual mode.
3. CAN powertrain control; gear calculation CAN protocol (OEM). GEN1 in a non-E9x car: the protocol sends every message the TCU needs (recommended). In an E9x with all CAN modules use the
   E9x vehicle protocol and never both. One bus only: the load is high.
4. Clear TCU codes. A DCT oil temperature reading of 108 degC means an internal TCU error.
5. Pins [help: wirings-bmw_dct_gearbox]. 12-pin GT150, GEN1: A +12 V supply (must be powered together with the MaxxECU), C CAN H, J CAN L, G ground, D paddle UP and K paddle DOWN
   (each grounded to trigger, only with the paddle ground on H, nothing else on H), E park signal. GEN2: A +12 V supply, B +12 V wake (powered with the MaxxECU or always), C CAN H, J CAN L, G ground,
   D drivelogic switch (to ground), E and L park-lock solenoid (not used, not tested). TCU connector GEN1 X8500: 3 CAN L, 10 CAN H, 4 +12 V wake, 14 +12 V supply (12 A fused), 16 ground, 1 paddle
   multiplexer, 11 LIN from the gear selector. GEN2 Y21*1B: 3 CAN1 L, 10 CAN1 H, 4 wake (terminal 15), 14 +12 V supply (10 A), 12 and 13 park lock. Shifter GEN2: 3 CAN1 L, 4 CAN1 H,
   7 wake, 8 ground, 10 +12 V. The harness does not use the park solenoid pins; use the park-lock disabler.

DCT Settings (MTune menu DCT) [help: advanced-bmw_dct-mtune_settings]:
- Transmission type (`DCT Gearbox Type`): GEN1 335 TCU (OE firmware seems to work), GEN1 M3 TCU (GTS firmware required), GEN2 M4 (custom firmware). Files: 7848442 (latest GTS), 7845773 (older GTS); the OE M3
  file 7847869 should not be used. Expect strange downshifts with OE firmware [help: advanced-bmw_dct-bmw_dct_tcu_firmware_flashing].
- Shifter type: OEM or emulation (momentary inputs Down, Up, DCT mode, Neutral, Reverse; optional drivelogic up and down; reverse stays until another input). Emulation on an E9x leaves error 0xCF27 (no LIN
  backup); nothing else is affected [help: advanced-bmw_dct-shifter_emulation].
- TCU speed source (`DCT SpeedSrc`, default 1): vehicle speed with the TCU OEM ratio (valid only for diffs 2.65 GEN1 335, 3.15 GEN1 M3, 3.46 GEN2 M4), undriven, driven or both wheel speeds with ratio correction,
  or Dyno mode (experimental). The four speed values drive shift points and clutch slip, so they must be accurate. Correct with `DCT SpeedRatioAdjust` (-0.9 to 0.9, default 0): log Driveshaft RPM and DCT Calculated
  Driveshaft Speed and match them.
- Max reported torque (`DCT TorqueLimit`, 200 to 1023, default 1023, since 1.149): limits the sent torque both ways. Some GEN1 M3 firmware sends the box to neutral above 800 Nm (1.149 note).
- Clutch kick time (`DCT ClutchKick Time`): experimental, documented as not functional and unsupported [help: advanced-bmw_dct_virtual_clutch].
- Shiftcut source (`DCT ShiftCut Src`, default 1): torque request from TCU, or shift signal from TCU. The pages call the first "preferable" and the second "recommended" and "always safest": a contradiction.
  Use the shift signal if the torque request pulses several times in one shift, or sometimes not at all, and add a shiftcut activation delay of 20 to 40 ms. Option 1 is probably the shift signal, inferred. GEN2 does not use it.
- Shift strategy (`DCT ShiftStrategy`, since 1.146): the default is only for backward compatibility; the tooltip says to use the Improved strategy [mtune: helpDef.eng.xml].
- Blip delay (`DCT Blip Delay`, range 0 to 100, default 6): the help starts at 60 ms; under 40 ms is strange, over 80 ms may throw the gear out and drop to idle. The stored 6 equals 60 ms only if one count is 10 ms (inferred).
- Protection: clutch slip engine cut (`DCT Slipcut Enable`, default on); max slip on load (VSS above 30 km/h, TPS above 15 %, RPM above 2000; default 8 %; not checked during launch or for 1000 ms after);
  max slip during shifting (default 50 %). Max shift times, ms: low load under 30 % TPS 3000, normal 30 to 80 % 2500, high over 80 % 800, downshift 3500 (all defaults, 0 to 4000).
- TCU handling: TCU diagnostic requests (`DCT TcuDiag Enable`, 1.145; INPA cannot talk while on); Reset TCU adaptations resets K1 and K2 clutch torque characteristics, DRM and semi-slip gears 1 to 7, not the kiss points.

## 5. BMW DCT: torque, shiftcut, blip, launch, protection

Torque [help: advanced-bmw_dct-mtune_control]. -1023 to 1023 Nm in the definitions. Main table `DCT Torque Table` (RPM, TPS, MAP in the M3 base map, ending at 550), correction `DCT Torque Adjust` (0 to 100 %, time axis;
100 % none; use for a small clutch slip at launch). Idle -100 to 50 Nm; too high gives error codes and creep. If the sent torque differs too much from the TCU's calculated clutch torque (GEN1: watch it in INPA)
a DCT error is set. `DCT TPS Table` changes the reported throttle angle and so the auto shift points, and is unused with the default strategy. Tune on a dyno: more torque gives harder shifts, less gives slip.

Launch and burnout [help: advanced-bmw_dct-mtune_control]. `DCT TransbrakeModeDuringLaunch` (clutchslip mode) stops the brake signal going to the TCU so boost can be built against the clutch for a very short time; the
vendor disclaims damaged clutches. `DCT Torque During Launch Table` (-1023 to 1023; the maps hold -800): -600 to -1024 Nm is needed so the clutches survive. Burnout: with the clutchkick/burnout input on, a negative
torque (`DCT TorqueBeforeBurnout`, -1023 to 0, default -500) is sent until the burnout RPM (`DCT Burnout RPM Table`, 3500 in maps), then maximum torque or the regular table (`DCT UsedTorqueAboveBurnoutRPM`, 0 to 2).
The CAN page says this input is experimental and may not work because of a TCU limit.

Shifting [help: advanced-bmw_dct-shift_options]:
- Upshift: the shiftcut event is always sent, in every drivelogic mode; the shiftcut settings decide whether to cut. A cut is not needed for the shift but may add clutch wear. Expected order: shift signal, gear
  indication increments, torque reduction.
- Downshift, drivelogic 1 to 3 (GEN2 mode 1): the TCU sends a downshift event and MaxxECU blips internally. Pedal under 2 %: no shiftcut. Pedal over 2 %: the torque table is used and the shiftcut is always triggered.
  A little power reduction speeds the shift because the TCU must see lower power.
- Downshift in sport (GEN1 modes 4 to 6; GEN2 mode 3): blip is required. Tune torque and upshifts first. The TCU reports DCT Blip Target RPM (GEN1 only); get just above it. A blip that is too high is better than too low,
  or the TCU opens the clutches. A last shift time over 1500 ms is a fault. Watch clutch slip.
- Different cut for up and down: add a 4D axis with DCT Shift Status (1 up, 2 down) on the shiftcut time, retard and drop tables.
- GEN2 2025 downshift strategy (1.157): a user PID commands the throttle target from the DCT blip target RPM (process value RPM FAST, feed-forward table, throttle target following PID duty 0 to 70 %); internal outputs
  enable blip and the PID when shift status is 2. Needs an accurate e-throttle. If engine RPM oscillates, make the PID parameters less aggressive (help: "PID parameters needs to be cooled down") [help: advanced-bmw_dct-shift_options].

Hardware limits [help: advanced-bmw_dct-hardware_upgrade, advanced-bmw_dct-clutch_relearn]: the E9x M3 TCU limits clutch pressure to about 15.5 bar; stock clutches hold about 880 Nm at 15.5 bar, 1000 Nm at 17.5 bar and 1100 Nm at 20 bar; GTS firmware adds 0.2 to 0.5 bar. Seconds of slip burn the pack. Signs: relearn fails, reverse or first is hard but starting in second works.
Clutch relearn after a clutch change: set idle control open loop (any ECU idle correction ruins it), hold the brake, 600 to 900 rpm, warm box, via INPA (Steuern, Kupplung, Werkstatt). Hard clutches may fail it.
Error codes seen: 5A73 paddle voltage, 3131 (clear after a TCU-online flash), CF18, CF20, CF21 (DSC data), 0x5137 kiss point teach cancelled, 0x5A6D shifting rod [help: advanced-bmw_dct-error_codes].
GEN2 flashing: all internet off while the app talks to the xHP adapter, on again to enter the voucher codes; pre-flash safety checks off; stable supply; restart everything after [help: advanced-bmw_dct-bmw_dct_tcu_firmware_flashing].

## 6. VAG DSG DQ250 and DQ500

Only TCUs from VAG MED 9.1 cars; not SIMOS. Hardware IDs [help: advanced-vag_dsg_hardware_identifier]: DQ250 02E 927 770 AJ, AL, AM, AE and AD (diesel code runs with petrol software) work; AT does not; the 0AM DQ200 number
probably not. DQ500: 0BH 927 711 C (RS3, TTRS) and 0BH 300 011 P (Tiguan) work; 0BH 927 711 G untested. Stock holds about 400 to 450 Nm (DQ250) and 800 to 850 Nm (DQ500) before slip.

Rules [help: advanced-vag_dsg, can-peripherals-vag_dsg]:
- No default MaxxECU CAN v1.3 output on the DSG bus (box goes to neutral). PDM20 uses ID 0x50, which collides with Audi airbag modules.
- Brake switch and at least one wheel speed (undriven preferred) required. Needed values: torque table, brake, RPM, TPS, VSS SPEED, IAT, MAP, CLT; brake pressure optional.
- CAN load rises about 25 % when the protocol runs. If not, wiring or TCU is wrong.
- DSG settings [help: settings-dsg_settings]: transmission type DQ250 or DQ500 (page prints DQ550), shifter (OEM, or emulation with UP, DOWN, mode, neutral, reverse, drive, manual, park, each command held until
  another input), paddles (OEM with CAN steering module, or MaxxECU inputs), CAN emulation: none (donor car CAN present), full (ABS, cluster, comfort, airbag, steering; standalone), custom (ABS and steering present).
  Blip delay up to 150 ms (1.149; `DSG Blip Delay`, 0 to 100 stored). Tune names `DSG Gearbox Type`, `DSG CAN Emulation`, `DSG Paddle Type`, `DSG Shifter Type`, `DSG TCU model`; 255 means unset.
- Torque: 0 to 620 Nm (`DSG Torque Table`, since 1.133). Do not exceed engine torque: adaptation codes.
- Shiftcut is triggered before an upshift; a blip command goes out in a downshift. Experimental DSG launch since 1.137.
- DQ500 TCU diagnostics (1.144, `DSG TcuDiag Enable` 1.146): oil temp and pressure, clutch 1 and 2 temp, pressure, torque, target torque, slip. Requests stop while a tester is on the bus until restart.
- Pins [help: wirings-vag_dsg_dq250, wirings-vag_dsg_dq500]. DQ250 T20e: 10 CAN H, 15 CAN L, 11 and 18 +12 V (30 A), 13 +12 V (15 A), 16 and 19 ground, 1 K-line (not used). DQ500 T16e: 6 CAN H,
  7 CAN L, 9 +12 V (30 A) main, 2 +12 V (15 A) wake, 16 ground, 15 "wake up for shifter?" (the help's own question mark). Shifter 10-pin: 1 ground, 7 CAN H, 8 CAN L, 9 +12 V (ignition), 10 +12 V (always on),
  2 to steering column electronics, 5 to dash (tacho, lighting).
- Reverse light: a user output with condition VSS GEAR == -1. RT: shifter mode bit field (0 not engaged, 1 R, 2 P, 4 N, 8 D, 16 S, 32 M, 64 up, 128 down, 256 locked), paddle status, transmission mode (-2 R to 3 M),
  DSG GEAR (-2 R, -1 P, 0 N, 1 to 7), shift status, torque target request. Clear TCU faults with VAG-COM.

## 7. What the TCU must be told so the clutches do not slip

Direction of the numbers. MaxxECU sends the engine torque (8HP channel 901, DCT 719, DSG 1012) and the TCU turns it into clutch and line pressure. The TCU sends back a torque reduction
request (8HP 903 and 911, DCT 1019 and 777, DSG 1014) that MaxxECU answers with a shiftcut [mtune: ecuRealtimeDataDefinitions.xml]. All three help sets say the same: torque sent too low gives clutch
slip, too high gives hard shifts and, over time, TCU adaptation codes [help: advanced-8hp-mtune_control, advanced-bmw_dct-mtune_control, settings-dsg_control].
- Send true engine torque for the current RPM, load and boost, never a flat table or the pedal alone on a boosted engine (user table of TPS and MAP as load axis). A tune of a stronger engine
  needs the table raised before the power is.
- 8HP: the torque is "directly linked to the final clutch pressures". The custom firmware has no OE torque ceilings (section 1); Binary5 lowered line pressure at low torque, so under-reporting
  has less margin than on a stock TCU. `Dodge 8HP Torque Adjust` below 100 % lowers the torque seen by the TCU: keep it 100 % outside the shift rows. Clutch control, virtual clutch,
  launch and clutchkick deliberately slip the clutches (Clutch Control Correction below 100 %): only in the modes and for the time the help describes. With another engine ECU the torque model
  must be copied into MaxxECU; engine data the TCU needs includes the real rev limit and ECU run time.
- DCT: stock pack about 880 Nm at 15.5 bar, GTS firmware only 0.2 to 0.5 bar more. Keep `DCT Slipcut Enable` on, check the clutch slip channel (ID 259; shown as slip % since 1.160 [help: software_releases-1_160]),
  and use `DCT TorqueLimit` for GEN1 M3 firmware that drops to neutral above about 800 Nm. The TCU sets an error if the sent torque differs too much from its own clutch torque.
- DSG: the table range is 0 to 620 Nm, below the 800 to 850 Nm a DQ500 holds; an engine above 620 Nm cannot report its true torque, so the TCU sees less than the engine makes [assumed from the range]. Stock DQ250 slips above about 450 Nm.
- Honour the torque reduction request: 8HP needs the cut during shifts (about 400 hp and up, shifts are slow without it) and starts best with too much reduction. DCT upshift cut is optional
  (more clutch wear without it); a little reduction speeds a DCT downshift.
- Speed values, the brake input and engine RPM must be right before torque is tuned; wrong speed gives wrong shift points and wrong slip readings.

## 8. Flaws to look for

- 8HP: shift target table rescaled or with duplicate rows; rev limit not above shift RPM; manual upshift offset 0 with no other limiter; downshift prevention off on a drift car; DRAG mode with clutch control expected.
- 8HP: clamp end below start, or start never found from turbine speed; launch pressure correction high enough to slip clutches on the line.
- 8HP standalone above 400 hp with no torque reduction path; CAN IDs not checked against the car.
- DCT: Max reported torque left at 1023 on an M3 GTS TCU (box to neutral above about 800 Nm); torque above real torque; torque request used as shiftcut source when it pulses repeatedly.
- DCT: one rear wheel sensor on a dyno; TCU OEM ratio speed source with another diff; slip cut off; blip under the target RPM; blip delay under 40 ms.
- 8HP: Torque Adjust under 100 % in rows other than the shift rows; a condition on Target Gear written with the DCT or DSG numbering (Park -3 and Reverse -1 here).
- DSG: CAN v1.3 on the bus; wrong CAN emulation for the car; torque above engine torque; DQ200 or SIMOS TCU.

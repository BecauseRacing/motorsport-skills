# EMU Black: plug-in ECUs (Mini R53, VW, Lotus) and OEM integration
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Two product families and which ECU line each is
- Catalogue and start maps
- Mini Cooper R53 plug-in ECU (pnp-r53)
- Interconnectors (pnp-r53-old, nissan76, sr20, 3sgte, abarth, aan, evo): see [plug-in-interconnectors.md](plug-in-interconnectors.md)
- VW R32 VR6 BUB and BFH plug-in ECUs (pnp-bub, pnp-bfh)
- VW 1.8T BAM plug-in ECU (pnp-bam) and Lotus 2ZR / 2ZZ extension plug (pnp-ext)
- OEM integration: CAN stream, DSG, VW coding, VIN
- V2 and Classic differences
- Flaws to look for

## Two product families and which ECU line each is

| Family | Products | What it is | ECU line |
| --- | --- | --- | --- |
| Plug-in ECU | Mini R50/R53, VW R32 BFH, VW R32 BUB, VW 1.8T BAM/ARX/ARY/AUM/AUQ, Lotus 2ZR-FE, Lotus 2ZZ-GE | EMU Black electronics in an OEM-fitment CNC aluminium enclosure with a base map loaded; extra inputs and outputs on a pig tail or extension plug | EMU Black (V2 start maps; the Mini manual says "EMU BLACK PNP ECU series") |
| Interconnector | Audi 3B/AAN/ABY, RS4 B5, BMW M50B25 / M50B25TU, Fiat 500 Abarth, Ford Focus RS/ST Mk2, Mitsubishi Evo 4 to 8, Nissan 76 pin and 64 pin, Subaru Impreza MY96-98, Toyota Supra Mk3/Mk4, Caldina/Celica/MR2 3S-GTE, VAG 1.8T BAM, VW Golf Mk4 R32 | PCB adapter that carries the OEM ECU connector to an external EMU; two wire harnesses join it to the EMU | catalogue: "EMU CLASSIC / BLACK"; the pin names in the manuals are Classic's |

[pdf: catalogue p15, p34]

- Interconnector manuals name EMU terminals `G1..G24` and `B1..B24` with Classic functions (stepper motor #1A/#1B/#2A/#2B,
  10 A ignition outputs, WBO on `B5`/`B22`). The Classic grey/black 24-pin connectors use exactly these names; the
  Black connectors are 39 pin plus 24 pin and have H-bridges instead of steppers [pdf: pinout-classic p1; pinout-black p1;
  pnp-sr20 p13]. So the interconnector tables are Classic pinouts. Whether and how they map onto a Black: not documented
  in these manuals; the Nissan 76 pin manual says "EMU Classic" throughout [pdf: pnp-nissan76 p4].
- Interconnector manuals (pinouts, jumpers, per car notes) are in [plug-in-interconnectors.md](plug-in-interconnectors.md).
- Interconnector manuals name no project file: the project to load is the Classic base map (`.emu`) in
  [base-map.md](base-map.md), "present on the included CD" [pdf: pnp-3sgte p9].
- The Mini R53 plug-in manual and all V2 start maps are the only Black-line items. Black V3: V3 help says that for
  plug-in computers that have no built-in MAP sensor the MAP can use the "Internal MAP analog input" option
  [help: Sensorsandinputs#MAPBARO/Parameters; enum: analogInputsMAP]. No V3 plug-in manual exists in the set.
- The V2 change log (file for 2.169) lists, under version 2.111 (01-03-2020), "PNP ECUs support added", the internal MAP
  calibratable with the MAP Cal. table and SW1 to SW3 switch polarity fixed [pdf: changelog2 p10].
- The old Classic Mini manual says "Software 1.140 or higher is required"; the Black Mini manual names no minimum version
  [pdf: pnp-r53-old p6; pnp-r53 p7].

## Catalogue and start maps

- Catalogue page 15 lists 7 plug-in ECU models; page 34 lists 25 interconnectors "for EMU CLASSIC / BLACK". Interconnectors
  in the catalogue with no manual in the set: Audi RS4 B5 (2.7 BiT), BMW M50B25 (DME 3.1) and M50B25TU (DME 3.3.1),
  Ford Focus RS/ST Mk2, Mitsubishi Evo 6ME, Nissan 64 pin (200SX kouki, 180SX S13 SR20, 200SX S15), Subaru Impreza MY96-98,
  Toyota Supra Mk3 (1JZ-GTE non VVT-i) and Mk4 (2JZ-GTE non VVT-i), Toyota Caldina ST215 3S-GTE, VAG 1.8T BAM interconnector,
  VW Golf Mk4 R32 interconnector [pdf: catalogue p34].
- Plug-in start maps in `E/basemaps/pnp/` (V2 `.emub`):

| Product | File | Version | Notes |
| --- | --- | --- | --- |
| pnp-r53 | `MiniR53_PNP_ECU.emub` | 2.116 | outputs match the manual's function table |
| pnp-ext, Lotus | `2zzdbwstart_pnpECU.emub` | 2.075 | 2ZZ with DBW start; `canBusDashType` Lotus 2ZZ (Cable throttle) |
| pnp-bam | `BAM_pnp_startup_135.emub` | 2.137 | `canBusDashType` Audi |
| pnp-bfh | `bfh_startup_135.emub` | 2.135 | `canBusDashType` Golf mk4 R32 |
| pnp-bub | `bub_pnp_2153_pattern_fuel_cut.emub` | 2.153 | `canBusDashType` Audi A3 8P, Golf mk5; DSG DQ250 Audi S3 8P |
| (sensor) | `Oil_temp_sensor_calibration_pack` | `.emut` 1.0 | `oilTempCal` for a 330 ohm pullup, see [base-map.md](base-map.md) |

[maps: MiniR53_PNP_ECU, 2zzdbwstart_pnpECU, BAM_pnp_startup_135, bfh_startup_135, bub_pnp_2153_pattern_fuel_cut]

- No note files exist for any plug-in start map. The 2ZZ map is dated 2024, the others 2020 to 2023 (zip dates). There are
  no start maps for the Lotus 2ZR-FE, the Mini R50, or the VW 1.8T ARX/ARY/AUM/AUQ.
- The BFH and BUB spreadsheets are the same text (pdf bytes differ, text identical). The two start maps differ in
  `oxygenSensorType` (LSU 4.2 vs LSU 4.9), `coolantFanOutput` (None vs Aux 5), `canBusDashType` (Golf mk4 R32 vs Audi A3 8P, Golf
  mk5), `fuelCutAboveRPM` and `dsgEnable` [maps: bfh_startup_135, bub_pnp_2153_pattern_fuel_cut; pdf: pnp-bub p1; pnp-bfh p1].

Start map settings compared (V2 definitions; V2 names; full non-default list is in the maps):

| Setting | R53 | 2ZZ | BAM | BFH | BUB |
| --- | --- | --- | --- | --- | --- |
| `numCylinders` | 4 | 4 | 4 | 6 | 6 |
| `injectorsSize` cc/min | 343 | 300 | 360 | 350 | 350 |
| `rpmLimit` rpm | 7200 | 8600 | 6900 | 6700 | 6700 |
| Primary trigger | 2 missing x60, Hall, pullup 4K7, falling, angle 60 | 2 missing x36, VR, rising, angle 73 | 2 missing x60, VR, falling, angle 62 | 2 missing x60, VR, adaptive High, falling, angle 56 | same as BFH |
| `secTrigerType` | 1 tooth, Hall, falling | Missing tooth, VR, rising | N+1 60%, Hall, rising | VW R32 4 teeth, Hall, rising | same as BFH |
| Ignition events | 1,2,1,2 offset 1 | 1,3,4,2 offset 0 | 4,2,1,3 offset 0 | 1,5,3,6,2,4 offset 3 | same as BFH |
| `injector1..Phase` | ev 1,4,2,3 | ev 4,2,3,1 | ev 1,4,2,3 | ev 1,5,3,6,2,4 | same as BFH |
| `oxygenSensorType` | Wide band (LSU 4.9) | Wide band (LSU 4.9) | Wide band (LSU 4.2) | Wide band (LSU 4.2) | Wide band (LSU 4.9) |
| `idleValveType` | DBW | DBW | DBW | DBW | DBW |
| MAP | external, Analog input #1 (B31) | built-in, 250 kPa | built-in, 300 kPa | built-in, 300 kPa | built-in, 250 kPa |
| `canBusSpeed` | 500 Kbps | 1 Mbps | 500 Kbps | 500 Kbps | 500 Kbps |
| `injAngleCtrl` | End of injection (table) | Start at ignition event | End of injection (table) | End of injection (table) | End of injection (table) |

[maps: MiniR53_PNP_ECU, 2zzdbwstart_pnpECU, BAM_pnp_startup_135, bfh_startup_135, bub_pnp_2153_pattern_fuel_cut; def2: injector1Phase, ignitionEvent1, canBusSpeed, injAngleCtrl, oxygenSensorType]
- BFH and BUB both use `primTrigPullup` None, `primTrigAdaptive` High, `knockSensorGain` 1.52, and `wbo2Enable` ECUMASTER LAMBDA
  to CAN (id 0x664) for the second lambda [maps: bfh_startup_135, bub_pnp_2153_pattern_fuel_cut; def2: wbo2Enable].

## Mini Cooper R53 plug-in ECU (pnp-r53)

Document: "ECUMASTER PNP ECU series, Application Note, MINI COOPER R53 V1.0", 15 pages, revision 1.0, 16.06.2020
[pdf: pnp-r53 p1, p15]. EMU Black electronics, loaded with a base map for an unmodified stock car; the manual does not
state a minimum software version.

- Fits in the OEM ECU box under the bonnet; battery is in the boot, disconnect it first; the box cover needs modification
  for the pig tail harness [pdf: pnp-r53 p5-6].
- Features listed: speed density, DBW with auto-calibration, wideband LSU 4.2 or 4.9, OEM CAN stream, knock control,
  fuel autotune [pdf: pnp-r53 p4].
- By default the ECU uses the OEM narrow band sensor; the wideband signals come out on the black Deutsch pig tail
  [pdf: pnp-r53 p8]. The start map has `oxygenSensorType` = Wide band (LSU 4.9) [maps: MiniR53_PNP_ECU]: manual and map
  disagree on the default. Set Sensor setup / Oxygen sensor to match what is connected; V3 name Sensors and inputs/Oxygen
  Sensor [menu: Sensors and inputs/Oxygen Sensor].

EMU function assignment (manual chapter 10) and what the start map holds:

| EMU input/output | Function (manual) | Start map |
| --- | --- | --- |
| Analog #1 | MAP sensor | `useBuiltInMap` 0, `mapAnalogIn` Analog input #1 (B31) |
| Analog #2, #3 | DBW position plausibility, DBW position | `etcPosSeneorAin` #3 (B17), `etcPosSeneorInvAin` #2 (B4) |
| Analog #4 | AC pressure sensor | `acPressure` Analog input #4 (B30) |
| Analog #5 | pedal position plausibility | not checked |
| Analog #6 | clutch pedal sensor | `clutchPedalInput` Analog input #6 (B37) |
| Switch #3 | brake pedal switch | `stBrakeSwitch` Switch #3 (B36), `brakePedalInput` Switch #3 inverted (B36) |
| TPS | pedal position sensor | |
| CLT, IAT | coolant, intake air | |
| KS #1 | knock sensor | `knockSensorIgnEvent1..4` Knock sensor input 1 |
| Primary trigger / CAM #1 | crank / cam | Hall type, 60-2 + 1 tooth |
| CAN Switch #1 | AC switch (from CAN) | `acActivation` CAN SW1 |
| AUX #1 | fuel pump relay | `fuelPumpOutput` Aux 1 (5A, G21) |
| AUX #2 | AC clutch relay | `acClutchOutput` Aux 2 (5A, G13) |
| AUX #3 | coolant fan relay | `coolantFanOutput` Aux 3 (5A, G5) |
| AUX #4 | main relay | `mainRelayControlOutput` Aux 4 (5A, G20) |
| AUX #5 | power steering fan relay | `po1Output` Aux 5 (5A, G12), parametric output 1 with an RPM condition of 500 rpm (`po1VariableValue1`) |
| Injector #1..#4 | injectors 1..4 | `injector1..4Phase` Ignition event 1,4,2,3 |
| H-bridge 1A/1B | DBW motor | `etcEnable` 1, `idleValveType` DBW |
| Ignition out #1, #2 | coils (wasted spark pairs) | events 1,2,1,2, `ignitionOutputOffset` 1 |

[pdf: pnp-r53 p13; maps: MiniR53_PNP_ECU; def2: stBrakeSwitch, brakePedalInput, po1Output, clutchPedalInput, acActivation]

- `po8Output` is HBRIDGE2 A in the map; the manual lists H-bridge 2 A and B as free [pdf: pnp-r53 p14; maps: MiniR53_PNP_ECU].
- AC clutch logic documented: never engaged below 100 kPa AC pressure, switched off above 1800 kPa, and off when TPS is above 50 %
  [pdf: pnp-r53 p12]. The map holds `acMinPressure` 100, `acMaxPressure` 1800, `acMaxTPS` 50 [maps: MiniR53_PNP_ECU].
- CAN: Mini R53 powertrain stream set in CAN, Serial / CAN-BUS dashboard (`canBusDashType` Mini Cooper R53, 500 Kbps)
  [pdf: pnp-r53 p12; maps: MiniR53_PNP_ECU]. `checkEngineLightOutput` = CAN-Bus.
- Pig tail connectors (spare I/O), black harness (12 terminals): 1 H-Bridge 2 B, 2 H-Bridge 2 A, 3 WBO heater, 4 WBO Ip,
  5 WBO Vs, 6 WBO Rcal, 7 WBO VGnd, 8 AUX 6, 9 INJ 5, 10 INJ 6, 11 battery +12 V, 12 power ground. Grey harness: 1 CAN H,
  2 CAN L, 3 RS232 Tx, 4 RS232 Rx, 5 flex fuel input, 6 EGT 2, 7 EGT 1, 8 MUX SW2, 9 MUX SW1, 10 ignition +12 V, 11 +5 V,
  12 analog ground [pdf: pnp-r53 p14].
- Wideband wiring (black Deutsch pins 3 heater, 4 Ip, 5 Vs, 6 Rcal, 7 VGnd, 11 +12 V): to LSU 4.2 connector pins 4, 6, 1, 2, 5, 3;
  to LSU 4.9 connector pins 3, 1, 6, 5, 2, 4. Disconnect the OEM lambda sensor first [pdf: pnp-r53 p8].
- Contradiction: chapter 11 lists spare "Mux switch 2, Mux switch 3", the grey connector table shows MUX SW1 and MUX SW2
  [pdf: pnp-r53 p14].
- Tuning notes in the manual: run Tools / DBW Calibration tool and press F2; Stuck throttle with brake cuts fuel until
  Minimum RPM; the rev limit near the limit also closes the throttle, defined in the DBW characteristic table
  [pdf: pnp-r53 p9, p12]. Knock: Knock level = Engine noise - Knock sensor value; above 0 means knock [pdf: pnp-r53 p11].
- First start: check CLT, IAT, battery ~12 V, TPS 0, MAP equal to barometric in the basic log group, then the DBW pos
  versus DBW target; fuel dose must be checked at full load; engines with other pulley or injectors need the map adjusted
  [pdf: pnp-r53 p7].

## VW R32 VR6 BUB and BFH plug-in ECUs (pnp-bub, pnp-bfh)

Both documents are a 4-page spreadsheet export "PIN, Function, input/output" (LibreOffice, Jan 2022), identical in text; neither
names the engine, and the file name tells BUB or BFH [pdf: pnp-bub p1-3; pnp-bfh p1-3]. Catalogue: VW R32 VR6 BFH and BUB
plug-in ECUs [pdf: catalogue p15]. Vendor note for the V3 BUB base map: stock Audi A3 quattro engine, 350 cc injectors, stock manifold
and exhaust with catalytic converters, DQ250 with OEM program, 400 kPa built-in MAP [client: Base maps/AUDIA3_R32_BUB_FW_3_057_V1.txt].

OEM plug pin to EMU function (as printed; pin numbers up to 121):

| Pin | Function | EMU |
| --- | --- | --- |
| 1, 2 | power ground | power ground |
| 3 | main relay +12 V | |
| 4, 12 to 15 | 2nd lambda heater, VGND, VS, RCAL, IP | internal WBO to CAN module |
| 5 | 1st lambda heater | WBO heater |
| 51, 52, 70, 71 | 1st lambda VGND, IP, VS, RCAL | WBO VGND, IP, VS, Rcal |
| 21 | ignition +12 V | +12 V ignition switch |
| 22 | vacuum pump relay | H-bridge 2 #B |
| 23 | main relay | AUX #6 |
| 26, 27 | intake air temperature, IAT ground | IAT, sensor ground |
| 33, 34, 35, 36, 72, 73 | PPS ground, inverted, positive, ground, +5 V x2 | sensor ground, Analog input 1, TPS in, +5 V |
| 37 | A/C engine speed signal | H-bridge |
| 39 | clutch switch | Analog input 5 |
| 41 | A/C signal | Analog input 6 |
| 44 | crankcase breather | AUX #4 |
| 55 | brake switch | Analog input 4 |
| 58, 60 | CAN low, CAN high | CAN |
| 65 | AUX relay control | AUX #6 |
| 66 | BUB radiator fan control | AUX #5 |
| 82 | crankshaft sensor | primary trigger |
| 83, 84, 90, 91, 92 | DBW ground, position, ground, +5 V, position inverted | Analog #2, Analog #3 |
| 86, 87 | camshaft sensors | secondary trigger, Cam #2 |
| 88, 89, 96, 97, 112, 113 | injectors 3, 6, 1, 5, 2, 4 | injector outputs of the same number |
| 93 | coolant temperature | CLT |
| 94, 95, 102, 103, 110, 111 | ignition coils 3, 6, 1, 5, 2, 4 | ignition coil outputs of the same number |
| 98, 99, 108 | cam +5 V, knock ground, crank/coolant/knock ground | +5 V ref, sensor grounds |
| 106, 107 | knock sensors 1, 2 | knock sensor 1, 2 |
| 115 | intake variable valve solenoid | AUX #2 |
| 117, 118 | DBW motor -, + | H-bridge #1B, #1A |
| 120 | exhaust variable valve solenoid | AUX #1 |
| 121 | intake variable volume solenoid | AUX #3 |

[pdf: pnp-bub p1-3]
- Spare I/O on the additional connector (26 terminals): 1 +12 V from main relay, 2 power ground, 3 CAN H, 4 CAN L, 5 RS232 TXD,
  6 RS232 RXD, 7 flex fuel input, 8 +5 V, 9 MAP sensor input, 11 EGT 2, 13 EGT 1, 15 MUX switch 3, 17 MUX switch 2, 19 MUX switch 1,
  grounds on 10, 12, 14, 16, 18, 23 to 26 and +5 V on 20 to 22 [pdf: pnp-bub p3-4]. Pins 4 and 12 to 15 (2nd lambda) are labelled "Internal WBO to CAN module", which fits `wbo2Enable` = ECUMASTER LAMBDA to CAN (id 0x664) in the start maps
  [maps: bfh_startup_135, bub_pnp_2153_pattern_fuel_cut; pdf: pnp-bub p1]; see [lambda.md](lambda.md).
- The pin list matches the start maps: AUX #6 `fuelPumpOutput`, AUX #5 `coolantFanOutput` (BUB; the BFH map leaves it None),
  AUX #2 `vvtCam1Output1`, AUX #1 `vvtCam2Output1`, AUX #3 `po1Output` (named "intake volume"), DBW on Analog #2/#3 (`etcPosSeneorAin`
  Analog input #2, inverse #3), second pedal `etcSecondPPS` Analog input #1, brake `brakePedalInput` CAN SW1 (BFH) or CAN SW1
  inverted (BUB) [maps: bfh_startup_135, bub_pnp_2153_pattern_fuel_cut]. Spreadsheet duplicates pin 23 "main relay" and 65
  "AUX relay control" on AUX #6; the maps use AUX 6 for the fuel pump and have no main relay output.
- Start map facts: cam 1 and cam 2 variable timing with `vvtCam1ControlType` VVTi, outputs above, `cam2Type` Prim Trig tooth range
  with `cam2ToothRangeMin` 14, `Max` 34; `gearSensorInput` CAN; `vssSource` CAN wheel speed; `dbwCANControlID` 0; `injAngleCtrl`
  End of injection (table) [maps: bfh_startup_135, bub_pnp_2153_pattern_fuel_cut].
- The BUB file name says "pattern_fuel_cut"; what pattern is not documented. Differences BFH to BUB seen in the maps: `fuelCutAboveRPM`
  2200 vs 2500; BUB adds `coolantFanOutput` Aux 5 inverted, `dsgEnable` DQ250 Audi S3 8P and DSG sport-cut settings; BFH sets
  DSG values (`dsgMaxEngineTorque` 370, `dsgMDNorm` 420) but `dsgEnable` stays Disabled [maps: bfh_startup_135, bub_pnp_2153_pattern_fuel_cut].

## VW 1.8T BAM plug-in ECU (pnp-bam) and Lotus 2ZR / 2ZZ extension plug (pnp-ext)

- BAM: only the extension plug sheet "11. BAM P&P ECU Spare inputs / outputs" exists [pdf: pnp-bam p1]. Terminals: 1 +12 V from main
  relay, 2 power ground, 3 CAN H, 4 CAN L, 5 RS232.TXD, 6 RS232.RXD, 7 flex fuel input, 8 +5 V ref (a second +5 V row has
  no number), 10 analogue ground, 11 EGT 2, 12 analogue ground, 13 EGT 1, 14 battery +12 V, 15 analogue #5 input, 16 analogue ground,
  17 analogue #6 input, 18 analogue ground, 19 Cam #2 in, 20 to 22 +5 V, 23 to 25 analogue ground, 26 MAP sensor input. In the
  BUB/BFH sheet 9 is the MAP input and 15 to 19 are MUX; here MAP is on 26 and the analogue #5 and #6 take their place
  [pdf: pnp-bam p1; pnp-bub p3-4]. The catalogue lists BAM, ARX, ARY, AUM, AUQ as one plug-in ECU family [pdf: catalogue p15].
  Start map: 4 cyl, 2 missing x60 VR, "N+1 60%" cam, fuel pump on `Injector 6 (5A, G22)`, `boostOutput` Aux 3, `canBusDashType` Audi,
  `vvtCam1ControlType` VVTi without an output set, `vtecOutput` Aux 1 with a VTEC window set; the meaning of these on a BAM is not
  documented [maps: BAM_pnp_startup_135].
- pnp-ext: "2ZR extension wiring Pin out" (1 page, April 2021): black plug 12 pins: 1 +5 V, 2 to 4 CAN switch board analogue 6, 7, 8 in,
  5 AGND, 6 WBO_HTR, 7 WBO.IP, 8 WBO.VS, 9 WBO.RCAL, 10 WBO.VGND, 11 +12 V relay (supply after ignition switch), 12 PGND. Grey plug
  12 pins: 1 CAN H, 2 CAN L, 3 RS232 TXD, 4 RS232 RXD, 5 flex fuel, 6 AGND, 7 AIN6, 8 AIN5, 9 EGT2, 10 EGT1, 11 +5 V, 12 AGND; the page
  also shows LSU 4.2 and LSU 4.9 connector pin drawings [pdf: pnp-ext p1]. It names the 2ZR; the only Lotus start map is
  `2zzdbwstart_pnpECU` (2ZZ), so the extension plug of the 2ZZ is not documented here.
- 2ZZ start map: 4 cyl, 2 missing x36 VR rising, `numTeeth` 36, `triggerAngle` 73, `secTrigerType` Missing tooth, `canBusDashType` Lotus
  2ZZ (Cable throttle) at 1 Mbps, `dbwType` 26, `enableDBWCANControl` 1 with `dbwCANControlID` 929, VVT (`vvtCam1ControlType` VVTi on
  Aux 6), VTEC style output (`vtecOutput` Aux 5) with `vtecRPMMin1` 4800 to `vtecRPMMax2` 9500, `po1Name` Coolant Fan High, `po2Name`
  Valve Lift, `po3Name` starter relay, `po4Name` heat soak relay, `po5Name` ecu power, `shiftLightOutput` CAN-Bus, `idleValveType`
  DBW, `rpmLimit` 8600 [maps: 2zzdbwstart_pnpECU].

## OEM integration: CAN stream, DSG, VW coding, VIN

- CAN stream: `canBusDashType` (V3 menu CAN, Serial / CAN setup / CAN-Bus stream) selects the vehicle stream. V3 list holds, among others, Audi /
  Volkswagen PQ35 (4), Volkswagen MQB (experimental) (63), Fiat 500 (16), Ford Focus RS/ST (10), Lancer EVO X (19), Lotus 2ZZ (DBW) (6),
  Lotus 2ZZ (Cable throttle) (25), Mini Cooper R50/R53 (14). V2 has Audi (21), Audi A3 8P, Golf mk5 (33), Golf mk4 R32 (27), Mini
  Cooper R53 (14) and Fiat 500 EURO 6 (31) which V3 does not list [enum: canBUSDash; enum2: canBUSDash; menu: CAN, Serial].
  Streams: [can.md](can.md). The plug-in start maps use the V2 values 14, 21, 25, 27, 33 [maps: MiniR53_PNP_ECU, BAM_pnp_startup_135, 2zzdbwstart_pnpECU, bfh_startup_135, bub_pnp_2153_pattern_fuel_cut]. V2 value 4 is "Volkswagen" (V3: Audi / Volkswagen PQ35) and V2 value 58 is "Opel Adam" (V3: Fiat Grande Punto 2008).
- DSG: V3 `dsgEnable` list: Disabled, DQ250 VW Golf 5 R32, DQ500, DQ250 VW Golf 5 GTI, Golf 6 GTI, Golf 6R, Golf 6R UK, Seat Leon, Seat
  Leon Cupra, Skoda Octavia, Audi TT, Audi S3 8P, VW Polo WRC, 6HP19 AUDI A8, Custom coding, MQB DQ250 Leon Cupra 3 (experimental),
  MQB DQ250 custom coding (experimental). Choosing a type switches on the matching CAN stream and sets the coding
  [enum: dsgTypeList; help: DSGGearbox#Parameters]. The strategy itself: [gearbox.md](gearbox.md). In V2 the same list exists
  without the two MQB entries [enum2: dsgTypeList].
- VW coding: the ECU must send a coding structure (CAN stream version, gearbox type, engine code) that matches other modules; record
  CAN traffic from the stock ECU with the USB2CAN interface and Light Client before removing it, then open Tools / Decode VW
  coding; answering YES writes the coding into the DSG settings (`dsgCCCanVer`, `dsgCCMotCode`, `dsgGearboxCode`, hex)
  [pdf: guide3 p71-72; help: DSGGearbox; help: DSGGearbox#Parameters]. Plug-in ECUs for VW keep the car's own coding: the BUB V3 map sets
  `dsgEnable` DQ250 Audi S3 8P [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Vehicle VIN: Tools / Vehicle VIN stores a VIN in the ECU so OBD scanners read it; it is not part of the project file, so it does
  not move with a base map [pdf: guide3 p71].

## V2 and Classic differences

- Every plug-in start map is a V2 project (`2.075` to `2.153`); a V3 client imports them (File / Import EMU BLACK V2) and V3 changes names
  and strategies [pdf: guide3 p8, migration p3]: see [migration-v2-v3.md](migration-v2-v3.md). The V2 and V3 CAN stream lists differ (above).
- The interconnector set is Classic (`.emu`, firmware 1.1 manuals) and Classic terminal names (`G`/`B`, stepper outputs). The Black
  connector has H-bridges instead of steppers, so a manual's "Stepper 2B" output has no equal on a Black connector; use
  [pinouts.md](pinouts.md).
- Output names in the Classic maps (Stepper 1A (1A, G2), Injector 5 (5A, G14)) include the connector pin. Aux and injector pins are
  the same in Classic and Black (Aux 1 (5A, G21)); ignition outputs 4 and 5 sit on other pins: Classic B16 and B8, Black B14 and B1
  [enum1: ignitionOutputs; enum: ignitionOutputs; pdf: pinout-classic p1; pinout-black p1]. The V3 `auxOutputsIgnition` list still prints the
  Classic B16 and B8 for them [enum: auxOutputsIgnition].
- V2 `useMapCalibrationForInternalMAPSensorAin` (plug-in internal MAP, V2 only) has no V3 counterpart; V3 uses `mapAnalogIn` = Internal MAP
  analog input [def2: useMapCalibrationForInternalMAPSensorAin; enum: analogInputsMAP].

## Flaws to look for

- A plug-in start map left in place on a changed engine: injector size (`injectorsSize` 343 / 300 / 360 / 350), rpm limit, `oxygenSensorType`
  (manual default for the Mini is the narrow band, the map holds LSU 4.9) [maps: MiniR53_PNP_ECU; pdf: pnp-r53 p8].
- DSG `dsgEnable` set to a car that is not the donor car, with `dsgMDNorm` and `dsgMaxEngineTorque` from a BFH/BUB map: torque messages wrong,
  jerking shifts [help: DSGGearbox; maps: bfh_startup_135, bub_pnp_2153_pattern_fuel_cut].
- A project from a plug-in ECU opened without its VIN or coding; the VIN is not in the project file [pdf: guide3 p71]. The V3
  definition has no password symbol (V2 and Classic have `passwdEnabled` and `password`), so a project cannot carry the device
  password [def2: passwdEnabled; def1: passwdEnabled; pdf: guide3 p42].

# EMU Black: interconnectors (Classic-pinned adapters)
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Mini Cooper S R50-R53 interconnector (pnp-r53-old)
- Nissan 76 pin interconnector (pnp-nissan76)
- Nissan SR20DET EU interconnector (pnp-sr20)
- Toyota 3S-GTE interconnector (pnp-3sgte)
- Fiat 500 Abarth interconnector (pnp-abarth)
- Audi 2.2 turbo AAN / 3B interconnector (pnp-aan)
- Mitsubishi Evo 4 to 8 interconnector (pnp-evo)
- V2 and Classic differences
- Flaws to look for

Overview, plug-in ECUs and the catalogue list: [plug-in-ecus.md](plug-in-ecus.md). These manuals use EMU Classic terminal
names (`G`/`B` plus number, stepper outputs); the matching start maps are Classic projects, listed in [base-map.md](base-map.md)
as M13 to M37.

## Mini Cooper S R50-R53 interconnector (pnp-r53-old)

Document: "P&P adapter Mini Cooper S R50-R53", for firmware 1.1 of the EMU (Classic), software 1.140 or higher
[pdf: pnp-r53-old p3, p6]. The adapter has a DBW module built in [pdf: pnp-r53-old p5].

- The adapter mounts inside the original ECU box, with the lid drilled for the harness; the EMU goes near the ABS pump. WBO connects to the
  EMU sub-harness with an LSU 4.2 socket [pdf: pnp-r53-old p6].
- Additional sensors (WBO, EGT, fuel pressure, DBW module) connect to the EMU, not to the adapter [pdf: pnp-r53-old p7].
- CAN needs EMU CAN or a CAN module. EMU sends RPM, coolant temperature, fuel consumption, check engine light, oil pressure and
  oil temperature (both estimated from coolant temperature for the Chrono Pack cluster, since the car has no such sensors);
  it reads wheel speed from ABS and the AC request (CAN Switch #0) [pdf: pnp-r53-old p7].
- Checks before start: Outputs / Fuel pump with Invert output; Outputs / Coolant fan with Invert output for low speed and the
  power steering fan; Outputs / Parametric Output #1 with Invert for high speed [pdf: pnp-r53-old p9-10].
  The WBO Rcal is measured between terminals 2 and 6 of the LSU 4.2 connector [pdf: pnp-r53-old p10].
- Pinout (EMU terminal, OEM ECU pin): ground B17 to 81; power ground G17 114 and G24 115; +12 V G18 118; sensor ground B18
  74,72,47,48,86,13,26,100; Ignition 1 and 4 `B16` pin 4; Ignition 2 and 3 `B8` pin 3; injectors G7 21, G15 20, G23 22, G6 19;
  G14 (INJ 5) not connected, used for DBW control; AUX1 G21 105 fuel pump relay; AUX2 G13 97 main relay; AUX3 G5 94 AC
  compressor relay; AUX5 G12 88 power steering fan / radiator fan slow; AUX6 G4 95 radiator fan fast; WBO G19 heater 5,
  B5 Vs 9, B22 Vs/Ip 6; CLT B4 46; IAT B21 27; TPS B12 108 (PPS input); knock B2 8; +5 V B23 82,12,51,91; primary trigger B7 55;
  CAM B15 53; Analog #1 B20 31 MAP; Analog #2 B3 10 DBW pot inverted; Analog #3 B11 11 DBW pot; Analog #4 B19 90 AC
  pressure; CAN analog #1 G10 98 brake light switch; CAN H G2 110; CAN L G3 111; CAN analog #2 G11 85 clutch switch; DBW motor
  + 63,64 and - 65,66 joined inside the adapter [pdf: pnp-r53-old p12-13].
- Free on the EMU: ignition G8, G16, G9, G1; injector 6 G22; AUX4 G20; EGT B1, B9; CAM #2 B6; the stepper terminals reused for
  CAN; CAN module 4 and 6 inputs [pdf: pnp-r53-old p13].
- Classic base map `Mini Cooper S R53 W11.emu` (M24 in [base-map.md](base-map.md)): `fuelPumpOutput` Aux 1, `mainRelayControlOutput`
  Aux 2, `acClutchOutput` Aux 3, `po1Output` Aux 5, `coolantFanOutput` Aux 6, `etcOutput` Injector 5 (G14), `canBusDashType`
  Mini Cooper R53, `injectorsSize` 343, `acPressure` Analog input #4 [maps: Mini Cooper S R53 W11]. The map's
  `stBrakeSwitch` is CAN SW3 while the manual's brake light switch is on CAN analog #1: not the same input type; not explained.

## Nissan 76 pin interconnector (pnp-nissan76)

Document version 2.0, 09 Dec 2025, EMU Classic firmware 1.1, 19 pages, for RB20DET, RB25DET, RB26DETT (R32/R33/R34) and SR20DET
(the catalogue names "200SX-SR20 (zenki)") [pdf: pnp-nissan76 p1, p4; catalogue p34].

- Solder jumpers 1 to 11 inside the case (two-pad bridges; follow the numbering in the manual picture, not the PCB print):

| Engine | Jumpers to bridge |
| --- | --- |
| RB20DET | 8, 10 |
| RB25DET | 1, 7, 8, 10 |
| RB26DETT | 2, 3, 7, 9, 11 |
| SR20DET | 1, 5, 6, 7, 8, 10 |
| R34 RB26 | 2, 3, 4, 7, 9, 11 |

  All others stay open. Check continuity [pdf: pnp-nissan76 p6].
- Harness: two mirrored harnesses, grey to grey sockets, black to black, purple lock facing outward, no twisting; pinout in the
  adapter is mirrored so output pins join pin to pin [pdf: pnp-nissan76 p7-8].
- Remove the AFM; load calculation is MAP plus IAT. RB20, RB25 and SR20 have no IAT: fit an intake manifold IAT sensor on the AFM
  wires (AFM ground to sensor ground pin 26, AFM signal pin 27 to `B21`). RB26DETT has a factory IAT sensor
  [pdf: pnp-nissan76 p8-9].
- RB26 GTR: the adapter converts the EMU's PWM#1 table (TPS based) into the analog signal for the ATTESA ECU, 0.4 V at closed
  throttle, 3.4 V at wide open throttle on stock pin 56; `Stepper 2B` is the output, 40 Hz
  [pdf: pnp-nissan76 p12]. The RB26DETT base map assigns `pwmTableOutput` to Stepper 2B (1A, G11) [maps: Nissan Skyline R33 RB26DETT idle only].
- SR20DET shares the RB25 pinout but cylinder numbers differ, so only the ignition and injector output assignment changes
  in the client: ignition pins 1, 2, 11, 12 are Ign #1, #2, #3, #4 on SR20 and Ign #1, #5, #6, #2 on RB26; injector pins
  101, 110, 103, 112 are Inj #1, #2, #3, #4 on SR20 and Inj #1, #5, #3, #6 on RB26. The manual states firing order 1-3-4-2 and
  "ignition outputs should be set to 1-6-2-5" and injector phase outputs "1-3-5-6, the order 4-3-1-2"; the wording is not
  clear, so check with a timing light [pdf: pnp-nissan76 p13-14].
- Pinout columns R32/R33 RB20DET, R32/R33 RB25DET, R32/R33 RB26DETT, R34 RB26DETT (OEM pin): ground `B17` 50; power
  ground `G17` 107 (R34 108), `G24` 108, `B24` 116; +12 V `G18` 45 (R34 8); ignition coils `G8` 1, `G16` 12, `G9` 3, `B16` 13,
  `B8` 2, `G1` 11; injectors `G7` 101, `G15` 105, `G23` 103, `G6` 112/114/114/115, `G14` 110, `G22` 114/112/112/112;
  AUX1 `G21` FPCM PWM signal 106 (RB26); AUX2 `G13` 113 VTC solenoid (RB25), 6 fan (RB26); AUX3 `G5` boost solenoid 25 (RB25/26);
  AUX4 `G20` A/C clutch relay 9; AUX5 `G12` AAC solenoid 4; AUX6 `G4` ECCS relay 16; stepper 1A `G2` MIL 32; 1B `G10` fuel
  pump relay 18; 2A `G3` tacho 7; 2B `G11` ATTESA 4WD 56 (R34); WBO heater `G19` 115; WBO Vs `B5` 29; CLT `B4` 28;
  IAT `B21` 27 (RB26: 36); TPS `B12` 38; KS #1 `B2` 23 (knock 1-3); KS #2 `B10` 24 (knock 4-6); +5 V `B23` 48; VSS `B14` 53;
  primary `B7` 42 (R34: 41); CAM #1 `B15` 41 (R34: 42); Analog #1 `B20` 46 A/C switch; Analog #2 `B3` 104 FPCM voltage control
  (RB25, RB26 R32/R33 and R34; empty for RB20DET) [pdf: pnp-nissan76 p15-17]. The R34 column swaps primary and cam pins.
- S14 SR20DET table (same document): ignition `G8` 1, `G16` 12, `B8` 2, `G1` 11; injectors 101, 105 (radiator fan high),
  103, 114 (radiator fan low), `G14` 110, `G22` 112; AUX2 113 VTC; AUX3 25 boost; AUX4 9 A/C; AUX5 4 AAC; AUX6 16 ECCS; MIL
  32; fuel pump relay 18; tacho 7; WBO heater 115; KS #1 23 (knock 1-2), KS #2 24 (knock 3-4); trigger 42, cam 41
  [pdf: pnp-nissan76 p17-19].
- Classic base maps in the folder: `Nissan Skyline R33 RB25DET idle only`, `Nissan Skyline R33 RB26DETT idle only`,
  `Nissan S14 SR20DET (EU)`, `Nissan S13 CA18DET` (M28 to M31 in [base-map.md](base-map.md)). RB26DETT map: Nissan trigger,
  `fuelPumpOutput` Stepper 1B, `checkEngineLightOutput` Stepper 1A, `tachoOutput` Stepper 2A, `mainRelayControlOutput` Aux 6, matching
  the pin table above [maps: Nissan Skyline R33 RB26DETT idle only].

## Nissan SR20DET EU interconnector (pnp-sr20)

Document "P&P adapter Nissan SR20DET EU", for SR20DET EU and Japan domestic engines, 13 pages [pdf: pnp-sr20 p7]. The text does
not say 64 pin; the catalogue lists a 64 pin connector for S13/S14/S15 [pdf: catalogue p34] [assumed that this is that product].

- 14 solder jumper pads on the underside of the PCB; configure by car:

| Car | Jumpers |
| --- | --- |
| S13 SR20DET | 1, 3, 6, 9, 10, 14 |
| S14 SR20DET | 1, 2, 5, 6, 7, 8, 11, 12, 13 |
| S15 SR20DET | 2, 4, 6, 7, 8, 10, 12, 14 |

  What each jumper switches (the "fuse description" table): 1 AUX3 boost control S14, S13 (J4/J5); 2 WBO heater S14, S15; 3 Stepper 2B
  fuel pump S13; 4 AUX5 boost control S15; 5 injector 6 VTC S14; 6 injector 6 output for boost control S15; 7 coolant fan
  high signal S14 / low signal S15; 8 coolant fan high S15; 9 sensor ground S13; 10 cam 1 signal S13/S15; 11 cam 1 signal S14;
  12 A/C switch signal; 13 primary trigger S14; 14 primary trigger S13/S15 [pdf: pnp-sr20 p7, p13]. Jumper 6 is in all
  three car lists while the table describes it for S15 only: contradiction, check the car's wiring.
- IAT: the SR20DET has no IAT sensor, which the EMU needs; install one and connect sensor ground (`B17`) and signal (`B21`)
  [pdf: pnp-sr20 p8]. This note in the manual spells the engine "SR20SET" (typo).
- Pinout (EMU terminal, OEM pin): ground `B17` 39,48; power ground `G17`/`G24`/`B24` 6,13,107,108,116; +12 V `G18` 36; sensor
  ground `B18` 21; ignition `G8` 1, `G16` 3, `G9` 5, `B16` 25; injectors `G7` 101, `G15` 110, `G23` 103, `G6` 112; INJ5 `G14` 113 idle
  control valve; INJ6 `G22` 114 VTC solenoid (jumper); AUX1 `G21` 24 MIL; AUX3 `G5` 102 boost (jumper); AUX4 `G20` 2 tacho; AUX6
  `G4` 106 fuel pump; stepper 1A `G2` 9 coolant fan low (jumper); 1B `G10` 10 coolant fan high (jumper); 2A `G3` 11 AC relay; WBO
  heater `G19` 111 NBO heater (jumper); WBO Vs `B5` 19 NBO signal; CLT `B4` 18; IAT `B21` external; TPS `B12` 20; KS #1 `B2` 27; +5 V
  `B23` 37; VSS `B14` 32; primary `B7` 30 "1 degree" (jumper); CAM `B15` 31 "180 degree" (jumper); Analog #1 `B20` 41 A/C switch
  (jumper); Analog #2 `B3` 43 power steering valve [pdf: pnp-sr20 p11-12].
- Free: ignition 5, 6, AUX2, AUX5, EGT 1/2, CAM #2, stepper 2B, Analog #3, #4 [pdf: pnp-sr20 p12]; the list prints `B2` for EGT 1,
  which is KS #1 in the same table (EGT 1 is `B1` in the pinouts).
- Output assignment in the base config: Aux 1 Other/Check Engine; Aux 3 Boost/Solenoid output; Aux 4 Outputs/Tacho; Aux 6
  Outputs/Fuel Pump; Injector 1 to 4 Injector; Injector 5 Idle/idle PWM; Injector 6 VVT/VTEC output; Stepper 1A Outputs/AC fan
  output; Stepper 1B Outputs/Fuel Pump; Stepper 2A Outputs/AC clutch; ignition 1 to 4 Ignition event [pdf: pnp-sr20 p13].
  Compare: the `Nissan S14 SR20DET (EU)` Classic map has idle PWM on Injector 5, fuel pump Aux 6, check engine Aux 1, tacho Aux 4,
  boost Aux 3, VTEC Injector 6, AC clutch Stepper 2A, `acFanOutput` Stepper 1A and `coolantFanOutput` Stepper 1B. The manual's
  assignment table lists Fuel Pump twice (Aux 6 and Stepper 1B); the map's Stepper 1B is the coolant fan
  [maps: Nissan S14 SR20DET (EU)].

## Toyota 3S-GTE interconnector (pnp-3sgte)

Document "P&P adapter 3S-GTE", 12 pages; fits ST185, ST205, SW20 II and SW20 (III) [pdf: pnp-3sgte p7].

- 8-position DIP switch on the PCB: set to the car. From the drawing, the switch handle sits on the ON side at positions 2, 4, 5
  for ST185 and SW20 II, and at 1, 3, 6 for ST205 and SW20 III (reading of the picture, not text) [pdf: pnp-3sgte p7] [assumed].
  Step 2 of the manual says "DIP switch jumpers must be upward".
- Six wires for ignition, four for grounds; unused slots stay empty [pdf: pnp-3sgte p5].
- Pinout (EMU, ECU pin): ground `B17` 26 (E1); power ground `B24` 1 (E01), `G17` 14 (E02); +12 V `G18` 64 (+B EFI main relay);
  sensor ground `B18` 42, 23; ignition `G8` 20 (IGT, one coil output; the Classic map uses `sparkDistribution` Distributor); injectors `G7` 2, `G15` 3, `G23` 15,
  `G6` 16; stepper 1A `G2` 62 FC circuit opening relay; stepper 2A `G3` 35 fuel pump relay (FPR); stepper 1B `G10` 18 intercooler
  water pump relay (ST205, ST185 CS); AUX5 `G12` 49 check engine light; AUX1 `G21` 4 RSO idle solenoid; AUX2 `G13` 5 RSC idle
  solenoid; WBO heater `G19` 6 oxygen sensor heater; AUX4 `G20` 13 TVIS solenoid (ST185) or 17 VISC (ST205 models); AUX6 `G4` 12 TPC
  turbo pressure VSV; INJ5 `G14` 8 EGR (ST185); WBO Vs `B5` 29 OX; CLT `B4` 31 THW; IAT `B21` 41 THAM; TPS `B12` 40 VTA; KS #1 `B2`
  38 KNK; +5 V `B23` 34 VC; VSS `B14` 45 SPD; primary `B7` 10 NE; CAM `B15` 9 G2; Analog #1 `B20` 44 A/C switch; Analog #2 `B3` 61
  intercooler water level [pdf: pnp-3sgte p11-12].
- Classic map `Toyota Celica ST205 3S-GTE idle only` (M35): `sparkDistribution` Distributor; `fuelPumpOutput` Stepper 2A (inverted);
  `mainRelayControlOutput` Stepper 1A; `checkEngineLightOutput` Aux 5; `idleValveType` 3 Wire PWM on Aux 1; `boostOutput` Aux 6;
  `po3Output` Stepper 1B [maps: Toyota Celica ST205 3S-GTE idle only]. The manual's ECU pin 4 and 5 (RSO, RSC) are both idle
  solenoids; the map uses only AUX1 for a 3-wire valve.

## Fiat 500 Abarth interconnector (pnp-abarth)

Document "P&P adapter Fiat 500 Abarth", 16 pages, Euro 5 1.4 T-Jet [pdf: pnp-abarth p1; catalogue p34]. The adapter has a DBW
module built in [pdf: pnp-abarth p5].

- Installation: remove the battery (washer reservoir removed, one M8 nut), OEM ECU on four M6 nuts, EMU fitted between the metal mounting and the stock harness, 3M Dual
  Lock tape, heat shield bolts M6 at 12 Nm; connect CAN to the extension port; run the supplied vacuum hose from the intake
  manifold to the EMU with a T-piece in the fuel pressure regulator hose [pdf: pnp-abarth p6-8].
- CAN data the EMU transmits or receives: RPM, coolant temperature and the coolant warning light, fuel consumption, check engine
  light, oil pressure indicator, gear light (shift light value), immobiliser signal for the BCM; reads wheel speed from ABS,
  handbrake (CAN switch #2), sport request (CAN switch #1), AC request (CAN switch #0). CAN needs EMU CAN or a CAN module
  [pdf: pnp-abarth p8, p10].
- Pinout (EMU, OEM connector C1 or C2 pin): grounds `B17` C1-1, `G17`/`G24` C1-4, `B24` C1-2; +12 V `G18` C1-6; sensor ground `B18` C1-7,30
  and C2-29,28,13,36,37,44,52; coils `G8` C2-31, `G16` C2-48, `G9` C2-46, `B16` C2-47; injectors `G7` C2-17, `G15` C2-4, `G23` C2-2,
  `G6` C2-19; INJ5 `G14` C2-5 blow off valve; INJ6 `G22` C1-19 wastegate valve; AUX1 `G21` C1-72 main relay; AUX2 `G13` DBW module control
  signal; AUX3 `G5` C1-11 A/C compressor relay; AUX4 `G20` C1-13 fan low speed; AUX5 `G12` C1-12 fan high speed; stepper 1A `G2`
  C1-68 fuel pump; WBO heater `G19` C2-16; WBO Vs `B5` C2-55; CLT `B4` C2-43; IAT `B21` C2-24; TPS in `B12` C1-79 (accelerator
  position); KS #1 `B2` C2-51; +5 V `B23` C1-28,49 and C2-11,10,9; primary `B7` C2-38; CAM `B15` C2-12; Analog #1 `B20` C1-57 A/C
  pressure; Analog #2 `B3` C2-35 oil pressure switch; Analog #3 `B11` C2-42 DBW pot; Analog #4 `B19` C2-22 DBW pot inverted; CAN analog
  #1 `B8` C1-87 stop switch; CAN analog #2 `G1` C1-61 clutch switch; CAN H `B9` C1-89; CAN L `B1` C1-88; DBW motor + C2-49 and - C2-50
  [pdf: pnp-abarth p14-15].
- Free: coil 5 `B8`, coil 6 `G1`, INJ6 `G22`, AUX6 `G4`, EGT `B1` `B9`, CAM #2 `B6`, steppers 1B, 2A, 2B, CAN module 4 and 6 inputs
  [pdf: pnp-abarth p16]. `B8`, `G1`, `B9`, `B1` and `G22` appear both as used and free: the manual's footnote says interconnector
  terminals are used for wiring the CAN connector [pdf: pnp-abarth p15].
- Outputs to verify before start: Outputs / Fuel pump with Invert; Coolant fan low speed with Invert; Parametric Output #1 with
  Invert for high speed [pdf: pnp-abarth p12-13]. The TPS section mentions a Mini Cooper S: the text is copied.
- Classic map `Fiat 500 Abarth 1.4 T-Jet` (M19): `fuelPumpOutput` Stepper 1A inverted, `mainRelayControlOutput` Aux 1, `etcOutput`
  Aux 2, `boostOutput` Injector 6, `acClutchOutput` Aux 3, `acFanOutput` Aux 4, `coolantFanOutput` Aux 5, `canBusDashType` Fiat
  500, `acActivation` CAN SW1, `boostSwitchInput` CAN SW2, `stBrakeSwitch` CAN Analog #1; the CAN switch numbers in the manual
  start at 0 (AC = #0, sport = #1, handbrake = #2) and the map names start at SW1: the mapping is not documented
  [maps: Fiat 500 Abarth 1.4 T-Jet; pdf: pnp-abarth p8].

## Audi 2.2 turbo AAN / 3B interconnector (pnp-aan)

Document "P&P adapter Audi 2.2 turbo (AAN, 3B)", 12 pages [pdf: pnp-aan p1]. The configuration text says "universal adapter for
Audi 2.5 5 cylinder engines": the title and catalogue say 2.2 [pdf: pnp-aan p6-7; catalogue p34].

- 14 jumper pads on both sides of the PCB; solder the pads marked ABY for ABY/AAN engines with individual coils, the pad marked 3B
  for the 3B engine with distributor [pdf: pnp-aan p7].
- Remove the MAF (EMU uses intake pressure and temperature); the pinout still lists an IAT input `B21` pin 44 [pdf: pnp-aan p8, p12].
- Pinout (EMU, ECU pin): ground `B17` 10; power ground `G17` `G24` `B24` 14,24,19; +12 V `G18` 27; sensor ground `B18` 48,30; coils `G8`
  1, `G16` 2, `G9` 23, `B16` 20, `B8` 21; injectors `G7` 36, `G15` 17, `G23` 34, `G6` 35, `G14` 16 (cylinder 5); AUX1 `G21` 3 fuel pump,
  injectors relay; AUX2 `G13` 4 ISSV idle air control valve; AUX3 `G5` 22 MIL; AUX4 `G20` 40 tacho; AUX5 `G12` 33 EBC solenoid; AUX6
  `G4` 6 A/C control; WBO Vs `B5` 28 oxygen sensor; CLT `B4` 45; IAT `B21` 44; TPS `B12` 53; KS #1 `B2` 11 (knock cylinders 1,2,3);
  KS #2 `B10` 29 (4,5); +5 V `B23` 12; VSS `B14` 50; primary `B7` 49; CAM #1 `B15` 47; CAM #2 `B6` 8 [pdf: pnp-aan p12].
- Classic map `Audi S2 AAN_ABY idle only` (M14): `idleValveType` PWM on Aux 2, `fuelPumpOutput` Aux 1, `checkEngineLightOutput` Aux 3,
  `tachoOutput` Aux 4, `boostOutput` Aux 5, `shiftLightOutput` Injector 6, trigger "Audi trigger" with 135 teeth, no `mapSensorCal`
  table [maps: Audi S2 AAN_ABY idle only].

## Mitsubishi Evo 4 to 8 interconnector (pnp-evo)

Document "P&P adapter Mitsubishi Evolution 4 5 6 7 8", 12 pages, for 4G63 [pdf: pnp-evo p1, p7].

- 14 jumper pads, solder by car: EVO 4 and 5: 6, 9, 12. EVO 6: 6, 9, 12, 14. EVO 7 and 8: 5, 10, 11, 13. Intercooler water spray:
  jumper 4 for the lamp, 2 for the EU version, 3 for the US version [pdf: pnp-evo p7].
- Remove the MAF. The 4G63 IAT sits in the MAF before the turbocharger, so fit an extra IAT in the manifold; the adapter uses the
  MAF IAT ground (MAF pin 5, ECU pin 34) and signal (MAF pin 6, ECU pin 62) as the wiring for it [pdf: pnp-evo p8].
- Pinout (EMU, ECU pin): ground `B17` A13; power ground `B24` `G24` A26; +12 V `G18` D82; sensor ground `B18` B40, D92; coils `G8` A10,
  `G16` A23; injectors `G7` A1, `G15` A14, `G23` A2, `G6` A15; AUX5 `G12` A11 boost solenoid; AUX1 `G21` B32/B34 "AC CON. FAN E7,8/6" and "EVO4,5 RAD FAN"
  (so AC condenser fan on Evo 7, 8 and apparently 6, radiator fan on Evo 4, 5; the text is terse); AUX2 `G13` A22 fuel pump relay (2, 3); AUX3 `G5` C57 (US) / C55 (EU) / B35 (Evo 7, 8) FMIC
  spray; AUX6 `G4` A21, A20 fan (Evo 7, 8 / Evo 4, 5, 6); INJ5 `G14` A8 or A22 AC clutch (Evo 7, 8 / Evo 4, 5, 6); INJ6 `G22` B36 check
  engine; AUX4 `G20` C58 tacho; stepper 1A `G2` A4, 2A `G10` A17, 1B `G3` A5, 2B `G11` A18 ISC coils; WBO heater `G19` C60 front O2
  heater; WBO Vs `B5` D76; CLT `B4` D83; IAT `B21` D72; TPS `B12` D84; KS #1 `B2` D78; +5 V `B23` D81; VSS `B14` D86; primary `B7`
  D89; CAM `B15` D88; Analog #1 `B20` B43 clutch switch (pullup +5 V); Analog #2 `B3` B45 A/C switch (pulldown 10k) [pdf: pnp-evo p12].
  The stepper terminal labels 1B and 2A are swapped compared with other manuals; read them as printed.
- Classic maps `Mitsubishi Lancer Evo IV-VIII 4G63 idle only` (M25) and `Evo IX` (M26): `idleValveType` Unipolar stepper,
  `fuelPumpOutput` Aux 2, `mainRelayControlOutput` Aux 1, `boostOutput` Aux 5, `tachoOutput` Aux 4, `checkEngineLightOutput` Injector 6;
  the manual lists AUX1 as a fan relay, so the map's main-relay assignment on Aux 1 differs from the manual
  [maps: Mitsubishi Lancer Evo IV–VIII 4G63 idle only].

## V2 and Classic differences

- All manuals here are Classic (`.emu`, firmware 1.1 per the Nissan, Mini and 3S-GTE texts) [pdf: pnp-r53-old p3; pnp-nissan76 p4]. A Black
  connector has H-bridges instead of steppers, so "Stepper 2B" has no equal terminal; see [pinouts.md](pinouts.md).
- Output names in Classic maps include the connector pin (Stepper 1A (1A, G2), Ignition 4 (10A, B16)); V3 names the Black pin
  (Ignition output 4 (15A, B14)); the V2 base maps already use the Black labels [enum1: ignitionOutputs; enum: ignitionOutputs;
  maps: Honda_Civic_K20A2].
- The manuals say "Outputs / Fuel pump", "Outputs / Coolant fan" and "Invert output": Classic client menu names; V3 menus are named
  in [outputs.md](outputs.md).

## Flaws to look for

- Jumper or DIP set for another car: SR20 S13/S14/S15 jumpers (cam and primary trigger signals swap), Evo 4/5/6 versus 7/8, 3S-GTE ST185 versus ST205,
  Audi ABY versus 3B. Symptom: no cam sync or a wrong output, not a tuning fault.
- RB20, RB25, SR20 and Evo with the MAF removed and no IAT fitted: an implausible IAT reading or the IAT failsafe value
  (`failSafeIATValue`) in the log.
- SR20DET ignition and injector outputs: the manual's two tables (pin 2 = Ign #2 on SR20, Ign #5 on RB26) and its "Cylinder
  mapping" lines (cylinder 2 to out #5) disagree [pdf: pnp-nissan76 p13-14]. A wrong order shows as misfire or no sync; settle it
  with Output Test and a timing light.
- Wasted spark pairs in the Mini maps (M12 events 1,2,1,2, M24 4,5,4,5): strategies that assume one output per cylinder do not apply.
- Base map output assignments (fuel pump, fans, boost, VTEC) kept on an engine fitted to a different car.

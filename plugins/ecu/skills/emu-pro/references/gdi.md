# EMU PRO: direct injection (GDI Driver) and Diesel Driver

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Architecture: what the ECU does and what the driver does
- 2. GDI Driver hardware, pinout and injector pairing
- 3. GDI Driver settings (Light Client)
- 4. GDI Driver diagnostics and CAN stream
- 5. Rail 1 injection type and rails
- 6. Direct injectors in EMU PRO: setup and presets
- 7. Injection angle and DI duty cycle
- 8. Rail pressure target and high-pressure sensor
- 9. High-pressure pump setup (Standard, BMW, PWM)
- 10. Pump control chain
- 11. Pump protection, cranking and fuel cut sources
- 12. Measuring and tuning procedures
- 13. SENT over CAN
- 14. GDI base maps (observations)
- 15. Diesel Driver
- Flaws to look for

Scope: the GDI add-on. Port-injection fuel model, staged injection and the pulse-width formula: [fuel.md](fuel.md).
Lambda and trims: [lambda.md](lambda.md). Output and input pins of the ECU: [pinouts.md](pinouts.md),
[hardware.md](hardware.md). CAN buses and other streams: [can.md](can.md). Raw values below are as stored in a
project; displayed value = raw / `divider` from the definition XML. `emupro_project.py explain <id>` prints both.

## 1. Architecture: what the ECU does and what the driver does

- EMU PRO alone cannot drive direct injectors. The GDI Driver supplies the voltage and current to injectors and
  pump valves; EMU PRO computes timing and duration and commands each actuation [pdf: howto-gdi p7].
- Command path: one EMU PRO output per injector and per pump goes to a GDI Driver control input. Control inputs are
  active when pulled to ground and have a 2k2 internal pull-up to supply [pdf: gdi-driver p6]. The driver then
  applies its own boost/peak/hold profile for the commanded time.
- CAN carries GDI Driver diagnostics and raw SENT frames to EMU PRO; configuration of the driver itself is done with
  Light Client v2.4 or later over a USB-to-CAN interface [pdf: gdi-driver p4, p12].
- Capacity: 8 direct injectors and 2 pumps per driver; a PRO-16 runs 8 direct plus 8 port injectors. Pumps:
  synchronous Bosch and Hitachi, and PWM types. No piezo injectors (M139, N54 named) [pdf: howto-gdi p5]. 9000 RPM
  at full load [pdf: gdi-driver p4]. Homogeneous charge only, no stratified modes [pdf: howto-gdi p37].
- DI and SENT over CAN since firmware 212.0, public since 216.0 [pdf: changelog p23, p20].

## 2. GDI Driver hardware, pinout and injector pairing

Specification [pdf: gdi-driver p3-p4]: supply 9-22 V on 4 pins, 24 A average and 48 A peak at full load
[pdf: gdi-pinout p1]; boost up to 70 V, 16 A, 800 us; peak up to 12 A, 1800 us; hold up to 6 A. Outputs: 4
injector high sides (one per pair), 8 injector low sides, 2 pump high/low pairs. Inputs: 8 injector control, 2 pump
control, 4 SENT. 8 analog outputs 0-5 V marked "Not available yet" [pdf: gdi-pinout p2]. +5 V source up to 2 A.
One CAN 2.0 A/B, 1 Mbps default (500/250/125 kbps), no internal termination. AMP Superseal 1.0, A = 1473416-2,
B = 3-1437290-8. Mount below 70 C, injector leads at most 1.5 m [pdf: gdi-driver p9].

Pins [pdf: gdi-pinout p3-p4]:

| Function | Connector A | Connector B |
| --- | --- | --- |
| Injector high side pairs | A2 = A,B; A1 = C,D | B6 = E,F; B7 = G,H |
| Injector low sides | A6 = A, A5 = B, A4 = C, A3 = D | B2 = E, B3 = F, B4 = G, B5 = H |
| Injector control inputs | A12 = A, A11 = B, A10 = C, A9 = D | B9 = E, B10 = F, B11 = G, B12 = H |
| Pump | A13 high, A7 low, A8 control (pump 1) | B8 high, B1 low, B13 control (pump 2) |
| SENT | A24 = SENT 1, A25 = SENT 2 | B21 = SENT 3, B22 = SENT 4 |
| Power | A19, A26 = +12 V; A14, A20 = GND | B14, B20 = +12 V; B19, B26 = GND |
| Other | A21 +5 V, A22 analog GND, A23 digital GND (SENT), A15-A18 analog out 4-1 | B23 CAN L, B24 CAN H, B25 +5 V, B15-B18 analog out 5-8 |

Pairing rule: the two injectors on one high side must never overlap; the driver blocks overlap whatever the inputs
say. Split the firing order in half and pair the n-th cylinder of each half, so partners are 360 deg apart
[pdf: gdi-driver p9]. Vendor examples: 1-3-4-2 gives A,B = 1 & 4, E,F = 3 & 2; 1-5-3-6-2-4 gives 1 & 6, 5 & 2,
3 & 4; 1-5-4-8-6-3-7-2 gives 1 & 6, 5 & 3, 4 & 7, 8 & 2 on A,B / C,D / E,F / G,H [pdf: gdi-driver p10-p11].
The vendor asks for load spread evenly over both connectors [pdf: gdi-driver p9]. With 4 or fewer cylinders each
injector can have its own high side [pdf: gdi-driver p10]; the B48 base map does this (injectors on A, C, E, G)
[maps: BMW B48B20A Gen 1].

Wiring examples (both "ver. 0.2"): EMU PRO A31/A32 (CAN 1) to GDI Driver B24/B23, 120 ohm at each end, USBtoCAN
on the same bus [pdf: wiring-gdi8 p1] [pdf: wiring-gdi-sent4 p1]. CAN 1 of EMU PRO is fixed at 1 Mbps
[pdf: pinout8 p4]. In the 8-cylinder example the pump controls come from H-Bridge 3A (C08) and 3B (C17); the
4-cylinder example uses Injector 8 (A09) and a SENT sensor on A24 with A21 (+5 V) and A23 (GND). Both state that
any injector or H-bridge output can drive a pump [pdf: wiring-gdi8 p1] [pdf: wiring-gdi-sent4 p1].
Wire gauge: the manual (v1.6 onward) says AWG 18 for +12 V and ground, AWG 20 for injector and pump leads
[pdf: gdi-driver p9, p34]; the two wiring diagrams still say AWG 16 for supply and ground.

Low-side pump mode needs an external flyback diode, or the driver can be damaged [pdf: gdi-driver p33].

## 3. GDI Driver settings (Light Client)

Injector profile [pdf: gdi-driver p13] [pdf: howto-gdi p9-p10]: Boost voltage (around 70 V; higher reaches boost
current sooner), Boost current and Boost duration (opening), Peak current and Peak duration (settling open), Hold
current (rest of the pulse), On time max (driver closes the injector after this whatever the ECU commands), Off
time min (shorter gaps give a diagnostic error).

Pump valve profile (peak and hold from 12 V) [pdf: gdi-driver p14] [pdf: howto-gdi p15, p25]: Output mode
(high side or low side), Peak current, Peak duration, Hold current, Crank time max, On time max, Off time min.
Crank time max allows one longer activation for cranking; after it the output must stay off as long as it was on,
otherwise On time max applies [pdf: gdi-driver p14]. Crank time max and the rename of Period min to Off time min
came with driver firmware 4.0 [pdf: gdi-driver p34].

Other settings: Output base ID (default 0x6F0) [pdf: gdi-driver p12, p23]; per SENT input Pause pulse and CRC
mode (wrong values raise Sync or CRC error counters); "Channel 1+2 (3+4): Enable" and "CAN ID" [pdf: gdi-driver p15].
Values come from scoping the OEM ECU with a current probe, or from starting high and lowering each until fuelling
changes, at the highest rail pressure [pdf: howto-gdi p10-p11, p25-p26]. They live only in the driver, not the ECU.
Base maps ship a `.ltc-GDIDriver` file and driver firmware 4.0 next to the `.emupro` [maps: BMW B48B20A Gen 1]
[maps: Mini R56 N14]; `.ltc-GDIDriver` is the Light Client project type for this device [pdf: lightclient p3].

## 4. GDI Driver diagnostics and CAN stream

Driver state (enum) [pdf: gdi-driver p16, p25]: 0 OK, 1 Init error, 2 Supply volt error, 3 Board temp A error,
4 Board temp B error, 5 Boost volt A error, 6 Boost volt B error, 7 Injector error, 8 Pump error, 11 Injector
warning, 12 Pump warning, 14 Sensor volt error, 15 Unknown.
Injector error (per output A-H): 0 None, 1 Open load, 2 Shorted load, 3 Out short to boost, 4 Out short to supply,
5 Out short to ground, 6 Boost transistor open, 7 Supply transistor open, 8 Ground transistor open. Pump error:
0 None, 1 Open load, 2 Shorted load, 3 Out short to supply, 4 Out short to ground, 5 Supply transistor open,
6 Ground transistor open [pdf: gdi-driver p17-p18, p26].
An error disables that output until the next power cycle; a warning does not [pdf: gdi-driver p17]. Warnings
(bit fields, bit 0 = injector A): Boost/Peak/Hold not achieved, On time timeout, Off time timeout, and
Inj AB/CD/EF/GH overlap (pair active together: rewire) [pdf: gdi-driver p17-p18, p26].

CAN stream, big-endian, 1 Mbps default [pdf: gdi-driver p23-p25]: base+0 (0x6F0) heartbeat and driver state
nibbles, sensor voltage (byte 1, x3/255 + 3 V), supply voltage (bytes 2-3, x0.01 V), board temps (bytes 6-7, -40);
base+1 boost voltages A/B (x0.01 V) and injector error nibbles; base+2 warning bytes, overlap bits, pump error
nibbles and pump warning bits; base+3 SENT 1-4 sync and CRC error counters. SENT 1+2 (0x004) and 3+4 (0x005)
frames carry per channel Value A and B (12 bit; B marked little nibble endian), secure counter, inverted MSN, Data
valid and a 7-bit heartbeat.

Whether EMU PRO decodes driver state and error frames into channels is not documented. `communication/sentOverCAN/
canDriverOutBaseId` ("GDI Driver diagnostics" in help, SENT diagnostics in the manual) shows only with a SENT pair
enabled [help: communication#sentOverCAN/canDriverOutBaseId] [pdf: gdi-driver p20] [def: communication/sentOverCAN].

## 5. Rail 1 injection type and rails

`fuel/rail1/type` "Injection type" (eFuelRail1Type, default 0): 0 "Port", 1 "Direct - 1 fuel line, 1 pump",
2 "Direct - 1 fuel line, 2 pumps", 3 "Direct - 2 fuel lines, 2 pumps" [def: fuel/rail1/type] [enum: eFuelRail1Type].

- DI exists only on Rail 1 [help: fuel#rail1/type] [pdf: howto-gdi p11]. Type above 0 shows `highPressTarget`
  and `highPressPump` instead of the port pressure regulator; types 2 and 3 add Pump 2 items, type 3 also
  `error2` [def: fuel/rail1/highPressPump]. Type 2 splits the feed-forward equally between the pumps
  [help: fuel#rail1/highPressPump/control1/base].
- Port plus direct: set `fuel/railsCount` (1-3) above 1; Rail 2 and 3 are port rails [def: fuel/railsCount].
  The split between rails is staged injection: [fuel.md](fuel.md).
- Cranking rail: `cranking/injectionRailMode` (eCrankingInjectionRailMode: 0 "Rail 1", 1 "Rail 2"), shown only
  with more than one rail. Intended for GDI engines that crank on port injectors. With Rail 1 direct and pump
  cranking behaviour "Build pressure min", Rail 2 injects during cranking and after it until Startup rail pressure
  min is reached or the timeout expires [def: cranking/injectionRailMode] [help: cranking#injectionRailMode]
  (since firmware 222.0 [pdf: changelog p15]).

## 6. Direct injectors in EMU PRO: setup and presets

Same struct as port injectors, `fuel/rail1/injSetup` (eFuelInjectorSetup) [def: struct eFuelInjectorSetup]:

| Id | Unit, divider | Default | DI note |
| --- | --- | --- | --- |
| `type` (eInjectorType) | 0 "Saturated", 1 "Peak and hold", 2 "Boost, peak, hold - GDI Driver" | 0 | Set 2 for DI [pdf: howto-gdi p6] [enum: eInjectorType] |
| `pwmFreq`, `peakCurr`, `peakTime`, `holdCurr` | Hz; A /10; ms /1000; A /10 | | Shown only for type 1 (ECU's own P&H), not for type 2 |
| `refFlowUnit` | 0 "mL/min", 1 "L/min" | 0 | [help: fuel#rail1/injSetup/refFlowUnit] |
| `refFlow` / `refFlowL` | mL/min /10; L/min /10 | 3500 (350.0) / 1250 | Flow fully open at Reference pressure |
| `refPressure` | kPa | 300 | Max 50000 kPa |
| `fuelVolMin` | uL /100 | 200 (2.00 uL) | Smaller commands are raised to this volume (added in 212.0) [help: fuel#rail1/injSetup/fuelVolMin] [pdf: changelog p23] |
| `deadTime` table | ms /1000 | 1.000 | X = `ecu/batteryVoltage`, Y = `fuel/rail1/injDiffPressure` on Rail 1 |
| `shortPulseAdder` table | ms /1000, -1.000 to 10.000 | 0 | X = `fuel/rail1/injPulseWidthEffective` |

- Reference flow: one pressure point is enough, the ECU scales flow to other pressures; measure at 30-200 bar on a
  DI flow bench, because low-pressure tests distort it [pdf: howto-gdi p12]. Channel `injRefFlowCorrected` shows
  the flow at present pressure [help: fuel#rail1/injRefFlowCorrected]. The scaling law is not documented.
- Dead time for DI depends on pressure, not battery voltage, since the driver opens the injector from a regulated
  high voltage. Measure it on a bench by raising pulse width until the first droplets [pdf: howto-gdi p13]. The
  how-to (written for 226.4) says to change the dead-time X axis to Fuel high pressure 1 [pdf: howto-gdi p6, p13];
  in 261.5 the Rail 1 table already has `injDiffPressure` as Y [def: fuel/rail1/injSetup]. What
  `injDiffPressure` subtracts from rail pressure on a DI rail is not documented.
- Short pulse adder: corrects non-linear flow while opening and the extra fuel while closing; depends on effective
  pulse and pressure. Tune on a running engine in open loop: change lambda target, pressure or number of
  injections; if lambda leaves target, adjust the adder; repeat at other pulse widths and pressures
  [pdf: howto-gdi p12, p14].
- Injector presets: 15 `*.emupropreset-Injector` files, all DI injectors measured by Ecumaster
  [pdf: changelog p15]; data encrypted, description readable [client: Resources/Content]. By pn (engine):
  026150001H (VW EA888 Gen 3), 026150002P (Porsche 992.2 GT3), 0261500073 (Mini N14), 0261500109 (BMW N55),
  0261500136 (BMW S55), 0261500155 (Ford 1.6 EcoBoost), 0261500176 (Alfa Giulia 2.9 V6), 0261500437 (BMW B58
  Gen 2), 0261500484 (BMW B58 Gen 1), 0261500502 (BMW S58), 0261500506 (Ford Coyote gen 3), 06F906036A (VW EA113
  BWA), 06F906036F (VW EA113 CDL), 12709473 (GM LT4), 19420316 (GM LT1). All but 0261500176, 12709473 and
  19420316 list equivalent part numbers [preset: 0261500484] [preset: 12709473]. A project using a preset
  stores `injSetup` as one `<encrypted>` element, so flow, dead time and adder cannot be read or diffed
  [maps: BMW B48B20A Gen 1]. Light Client values are not in a preset.

## 7. Injection angle and DI duty cycle

`fuel/rail1/injectionAngle` (eInjectionAngleSetup) [def: struct eInjectionAngleSetup]:

| Id | Unit | Default | Note |
| --- | --- | --- | --- |
| `controlMethod` (eInjAngleCtrlMethod) | 0 "Start of injection", 1 "End of injection" | 1 | Set 0 for DI [pdf: howto-gdi p6] |
| `base` table | deg BTDC, 0-720 | 300 | Default axes X = `engine/efficiencyLoad`, Y = `engine/rpm` |
| `endMin` | deg BTDC | 130 | Start-of-injection mode on DI: latest allowed end of injection |
| `startMax` | deg BTDC | 400 | End-of-injection mode on DI: earliest allowed start |
| `longInjectionBehavior` (eGDILongInjBehavior) | 0 "Cylinder fuel cut", 1 "Shorten injection", 2 "Execute long injection" | 0 | What happens when the pulse needs more than the window |

- Window and duty: with Start of injection, duty cycle = 100 % when injection ends exactly at End min
  [help: fuel#rail1/injectionAngle/endMin]; with End of injection, 100 % when it starts at Start max
  [help: fuel#rail1/injectionAngle/startMax]. So DI duty in `fuel/rail1/injDutyCycleAvg`/`Max` is pulse over the
  angular window, not over the engine cycle [pdf: howto-gdi p40]. Moving the start later shrinks the window and
  raises duty; the fix for high duty is more rail pressure [pdf: howto-gdi p40-p41]. Vendor example: start 260,
  finish 217 deg BTDC, 44.9 bar, 32.8 % duty [pdf: howto-gdi p42]. Help typical: End min 200-140, Start max
  420-360 deg BTDC.
- Long injection: 0 cuts the cylinder (reported in Engine / Cylinders cut / Source); 1 shortens the pulse (lean,
  reported in Fuel / Corrections / Source); 2 lets injection run past the window [help: vvt#eGDILongInjBehavior].
  `eFuelCorrectionSource` has bit 15 "Direct injection too long" [enum: eFuelCorrectionSource];
  `eCylindersCutSource` has no DI item (nearest: 12 "Injector duty cycle high"); which one mode 0 reports is not
  documented [enum: eCylindersCutSource]. Adjustable since 215.0, also with two pumps [pdf: changelog p21].
- Finding the angle: at steady load, fixed ignition, short term trim off, sweep the angle and watch lambda. The
  vendor case at 40 bar: too early (380-340 deg BTDC) reads rich, fuel lost through the exhaust valve during
  overlap; too late (280-220) reads lean, poor mixing; flat between 320 and 280 [pdf: howto-gdi p38-p39].
- Injection angle per rail exists since 212.0 [pdf: changelog p23]. Rail 2/3 use eInjectionAnglePortSetup without
  End min / Start max [def: struct eInjectionAnglePortSetup].

## 8. Rail pressure target and high-pressure sensor

`fuel/rail1/highPressTarget` [def: fuel/rail1/highPressTarget]; value `^` (bar g /10) = `base` limited by
`rateMax`, different during cranking [help: fuel#rail1/highPressTarget]; `base` table bar g /10, 0-400.0, default
100.0, by default X = `engine/rpm`, Y = `engine/efficiencyLoad` (axes are per table, section 14); `rateMax` bar/s 0-250, default 100, 0 disables it
[pdf: howto-gdi p36]; channels `error1`/`error2` (bar /10, target minus measured per line) and `rate` (bar/s /10).
Typical per help: 30-60 bar at low load and RPM; 120-300 bar at high load depending on the pump
[help: fuel#rail1/highPressTarget/base]. First start around 60 bar; idle possible at 5-10 bar
[pdf: howto-gdi p35].

Sensors `sensors/fuelHighPress1` and `fuelHighPress2` (ePressureSensorBar) [def: sensors/fuelHighPress1]:
value and `valUnfiltered` in bar g /10 (0-650); `source` from eSensorSource: 0 "None", 1 "Analog input",
2 "Custom voltage channel", 3 "Custom value channel", 4 "Vehicle specific CAN Stream", 5 "Voltage over SENT"
(allowed 0..7, so "CAN I/O" = 8 is excluded) [enum: eSensorSource] [enum: eSensorSourceBasic]; `sentInput`
(eSENTInputIdx); `calibration` 2-point table bar g /10 over voltage (V = raw/819); `validVoltageMin/Max` default
82/4013 (0.10/4.90 V); `filter` (eHighFreqFilter: "No filter", "1Hz" ... "250Hz"); `failSafe` default 500
(50.0 bar g). Select the DI injection type before configuring this sensor [pdf: howto-gdi p14].

## 9. High-pressure pump setup (Standard, BMW, PWM)

`fuel/rail1/highPressPump/systemType` (eHighPressSystemType) [enum: eHighPressSystemType]:
0 "Standard - synchronized" (lobes on a camshaft), 1 "BMW - pump position sensor" (chain/gear driven pump, S55 and
N55 named), 2 "PWM" (inlet quantity valve, Mini R56 N14 Prince; the help calls it experimental)
[help: fuel#eHighPressSystemType]. BMW mode since 217.0, PWM since 225.0 [pdf: changelog p19, p14].

Setup group [def: fuel/rail1/highPressPump] (common to both pumps since 214.0 [pdf: changelog p22]):

| Id | Unit, divider | Default | Used in |
| --- | --- | --- | --- |
| `controlType` (eHighPressPumpType) | 0 "Delivery when powered", 1 "Delivery when unpowered" | 0 | Standard |
| `lobesCount` | 2-4 | 3 | Standard |
| `lobePeriod` | deg /10, 9.0-720.0 | 2171 (217.1) | BMW: crank deg of one lobe cycle, BDC to BDC |
| `displacementMode` | 0 "Displacement per lobe", 1 "Bore and stroke" | 0 | Standard, BMW (bore/stroke since 225.0 [pdf: changelog p15]) |
| `displacement` | uL | 300 | pi x r^2 x lift [help: fuel#rail1/highPressPump/displacement] |
| `plungerBore`, `plungerStroke` | mm /100 | 1000, 300 | Bore and stroke mode |
| `positionSensorInput`, `positionSensorEdgeOrder` | digital input; "Falling edge - Pump 1, Rising edge - Pump 2" / "Rising edge - Pump 1, Falling edge - Pump 2" | | BMW; use the edge just before each BDC |
| `deadTime` table | us, X = battery voltage | 500 | Delivery when powered, BMW (help: depends on rail pressure) |
| `delayTime` table | us, X = battery voltage | 500 | Delivery when unpowered |
| `deliveryAngleCharacterist` | deg /10 over control % /10 | default curve 0-120.0 deg | Standard, BMW |
| `holdAngle` | deg /10 | 200 (20.0) | Delivery when powered, BMW |
| `marginAngle` | deg /10 | 50 (5.0) | Delivery when unpowered |
| `deliveryAngleMin` | deg /10 | 0 | Delivery when powered, BMW |
| `pressureMax` | bar, divider 0.5 (raw x 2), 60-500 | 250 (500 bar) | All |
| `pressureMargin` | bar, divider 0.5, 10-500 | 20 (40 bar) | All |
| `pressureHysteresis` | bar, divider 2, 5-125 | 20 (10 bar) | All |
| `pwmDcMin`, `pwmDcMax` | % /2 | 20 (10 %), 180 (90 %) | PWM |
| `pwmFreq` | Hz, 16-2000 | 100 | PWM |

Per pump `configPump1/2` (eHighPressPumpConfig) [def: struct eHighPressPumpConfig]: `controlValveOutput`
(eDirectOutputIdx = injector outputs plus single H-bridge outputs), `controlValveOutputPwm` (ePwmOutputIdx, PWM
only), `referenceCamshaft` ("Fixed", "Intake 1", "Intake 2", "Exhaust 1", "Exhaust 2"), `firstLobeTdcAngleOffset`
(deg /10 after cylinder 1 TDC to the first lobe TDC; unrelated to the missing tooth), `lobeBdcAngleOffset`
(BMW: deg /10 from sensor edge to pump BDC, min 15.0) [help: fuel#rail1/highPressPump/configPump1/firstLobeTdcAngleOffset]
[help: fuel#rail1/highPressPump/configPump1/lobeBdcAngleOffset]. With a VVT reference camshaft the pump TDCs move with
the cam (scope fix in 214.0) [pdf: changelog p22].

Pump types: Delivery when powered closes the spill valve when powered and must not be powered at lobe TDC;
Delivery when unpowered delivers when power stops and must be powered at lobe BDC [enum: eHighPressPumpType]
[help: fuel#eHighPressPumpType]. Hold angle: how long after switch-on the valve is held before rail pressure keeps
it shut; longer only heats the coil [help: fuel#rail1/highPressPump/holdAngle]. Margin angle: how early before BDC
an unpowered-delivery valve is powered; too short and the pump delivers the whole stroke
[help: fuel#rail1/highPressPump/marginAngle]. Dead time (powered) / Delay time (unpowered): time after the output
switches on/off while the valve stays open; the ECU fires that much earlier [help: fuel#rail1/highPressPump/deadTime].

## 10. Pump control chain

Standard and BMW, per lobe [help: fuel#rail1/highPressPump/Control] [pdf: howto-gdi p18-p23]:

1. Base (feed forward) `control1/base`, % of displacement per lobe = fuel volume `fuel/volume` (uL per cylinder
   per cycle) x cylinders on that pump / lobes count, as % of displacement; halved for type 2
   [help: fuel#rail1/highPressPump/control1/base]. Example: 50 uL used, 250 uL pump = 20 %. So injector flow, dead
   time and short pulse adder must be right at every pressure.
2. Plus Correction `ctrlCorrection` (% /10, -100.0 to 200.0, % of base), plus Adder `ctrlAdder` (% /10, X = high
   pressure target, Y = RPM), plus PID output, plus fuel compression adder [def: fuel/rail1/highPressPump]. Help
   (source "Regular"): Base x Correction + Adder + compression Adder + PID [help: fuel#eHighPressCtrlSource];
   whether Correction acts as x(1 + c) and how the sum is clamped are not documented.
3. Result `control1` (% /10). It is turned into `deliveryAngle` (deg /10, lobe-TDC referenced) through the
   Delivery angle characteristics table; 0 deg = lobe TDC = no delivery; on a 3-lobe cam 120 deg = BDC = full
   stroke [help: fuel#rail1/highPressPump/control1/deliveryAngle]. Below Delivery angle min the valve is not fired.
4. Valve switch-on = delivery angle before lobe TDC, advanced by dead time [pdf: howto-gdi p22-p23].

PID `pid` (eHighPressPumpCtrlPID), one controller per pump with shared gains [help: fuel#rail1/highPressPump/pid]:
`pGain` %/bar /100 (default 0.10), `iGain` %/(bar*s) /100 (0.10), `dGain` %/(bar/s) /1000 (0.005), `outMin/outMax`
% /10 (-15.0/15.0), `integralLimitMin/Max` % /10 (-10.0/10.0), `integralRateMax` %/s (1000). Gains are tables with
no default axis. Output channels `outputPump1/^`, `proportionalTerm`, `integralTerm`, `derivativeTerm`.

Fuel compression compensation `fuelCompression` [help: fuel#rail1/highPressPump/fuelCompression]: `enable` (default 0;
the help recommends it), `targetFuelOffset` table uL /10 over target pressure (extra volume the rail holds when
compressed; 0 at 0 bar g), channels `adder` (% /10), `currentFuelOffset`, `prevLobeFuelAdded`. Not used with PWM
[def: fuel/rail1/highPressPump]. Since 225.0 disabling it no longer stops control calculations
[pdf: changelog p15].

PWM system: Control = Base table `pwmBase` (% /10, X = `fuel/volumetricFlow` mL/s, Y = RPM) with Correction,
Adder and PID; `control1/dc` = Control x (Duty cycle max - Duty cycle min) + Duty cycle min; 0 % with engine off
[help: fuel#rail1/highPressPump/control1/dc] [pdf: howto-gdi p45-p46].

Channels per pump (eHighPressPumpControl): `^`, `base`, `deliveryAngle`, `dc`, `source`, diagnostics
`lastLobeFuelVolume` (uL /100) [def: struct eHighPressPumpControl]. `source` (eHighPressCtrlSource) [enum:
eHighPressCtrlSource]: 0 "Regular", 1 "Cranking pump off", 2 "Cranking build pressure min", 3 "Over max pressure
protection", 4 "Over margin pressure protection", 5 "Diagnostics delivery angle override", 6 "Diagnostics zero
delivery angle", 7 "Engine off".

## 11. Pump protection, cranking and fuel cut sources

- Pressure max: above it pump control goes to 0 % (powered-delivery output off). Restore: help and how-to both
  write "below Pressure margin minus Pressure hysteresis", likely meant as Pressure max minus hysteresis [assumed;
  a log of `control1/source` settles it]. Set 10-20 bar under the pump's mechanical relief valve
  [help: fuel#rail1/highPressPump/pressureMax] [pdf: howto-gdi p33]. Help says absolute; sensor and target are bar g.
- Pressure margin: named a margin above the High pressure target, but its formula text reads "Pressure max plus
  Pressure margin", restore "Pressure max minus Pressure hysteresis" [help: fuel#rail1/highPressPump/pressureMargin]
  [pdf: howto-gdi p36]. The help of source 4 says target plus margin [help: fuel#eHighPressCtrlSource]; treat
  target + margin as the trip point. Typical margin 1.5-2 x worst overshoot, hysteresis 5-30 bar
  [pdf: howto-gdi p36]. Both protections since 215.0 [pdf: changelog p21].
- Firmware stops a pump output powered longer than 300 ms (215.0) [pdf: changelog p21]; the driver has its own
  On time max (section 3).
- Cranking `crankingBehavior` (eHighPressPumpCranking) [help: fuel#eHighPressPumpCranking]: 0 "Regular"; 1 "Pump
  off" (no delivery while cranking and for `crankingFuelCutMaintainTime` s /10, default 1.5 s after start);
  2 "Build pressure min" (injectors cut until `startUpRailPressureMin` bar (default 50) is reached or
  `crankingFuelCutTimeout` s /10 (default 2.0, max 2.0) expires). `crankingWaitForSynchronization` (not for PWM):
  unchecked = pump runs asynchronously from the first crank (trigger state Searching); checked = control is forced
  to `startUpControl` (% /2, default 50 %) until the pressure is reached [help: fuel#rail1/highPressPump/crankingWaitForSynchronization]
  (since 225.0 [pdf: changelog p14]).
- Fuel cut sources (eFuelCutSource bits): 8 "High pressure fuel pump cranking", 9 "High pressure fuel pump
  diagnostics" [enum: eFuelCutSource]. General cuts: [protection.md](protection.md).

## 12. Measuring and tuning procedures

Vendor order: wiring, Light Client, ECU sensors, measured parameters, then tuning [pdf: howto-gdi p6].
Measure before first start [pdf: howto-gdi p27-p34]: displacement (piston diameter, dial gauge lift BDC to TDC);
Delivery angle characteristics (degree wheel plus dial gauge on the pump, 5 deg steps from pump BDC to TDC, control
% = remaining lift to TDC / total lift, average all lobes; enter X as control 0-100 % left to right, then the angles;
vendor spreadsheet DeliveryAngleCalculator.xlsx); Delivery angle min (5-10 deg typical); lobes count; reference
camshaft; first lobe TDC offset; Pressure max; control type; hold/margin angle and dead/delay time if a datasheet
exists. The help notes the table x-axis is the control value [help: fuel#rail1/highPressPump/deliveryAngleCharacterist].

Tune on the engine [pdf: howto-gdi p35-p36]:
1. PID on rail pressure.
2. Pump dead time: start short (about 400 us), 2000 RPM, stable pressure, enable `diagZeroDelivAngleFuelCut`
   ("Zero delivery angle and fuel cut"), raise dead time 100-200 us at a time until pressure starts to rise; the
   correct value is just below. Repeat at several battery voltages.
3. Control adder: copy the PID output into the RPM x target cell so PID sits near 0.
4. Fuel compression table: Rate max 0, step target 20 to 50 bar; slow rise = value too low, overshoot = too high;
   repeat 50-100, 100-150 bar and up.
5. Hold/margin angle: from 20 deg down until delivery suffers, then +5 deg; not below 10 (hold) or 5 (margin).
6. Pressure margin and hysteresis from observed overshoot.
Diagnostics per pump: `diagDeliveryAngleOverride` with `diagDeliveryAngle` (deg /10, default 90.0)
[def: struct eHighPressPumpDiag]. The Scope panel draws pump events: activation, valve fully engaged, pump TDC,
dead time; for unpowered delivery also margin angle and delay time [pdf: guide p40].

Bad injector or pump calibration shows as unstable rail pressure, lean/rich spots, odd VE shape [pdf: howto-gdi p37].

## 13. SENT over CAN

- The GDI Driver forwards raw SENT frames over CAN; EMU PRO decodes them. Decoding SENT inside the driver into its
  analog outputs is "NOT AVAILABLE YET" [pdf: gdi-driver p20]. The 2026 catalogue lists the 8 analog outputs for
  SENT conversion as a feature [pdf: catalogue p7].
- Slow channel not supported; the EMU PRO loop runs at 500 Hz regardless of SENT rate [pdf: gdi-driver p20, p28].
- ECU settings `communication/sentOverCAN` [def: communication/sentOverCAN]: `sent12Enable`, `sent34Enable` (default
  0), `canChannel` (eCanBus: 0 "CAN 1", 1 "CAN 2"), `canFrameIdSent12` (default 0x004), `canFrameIdSent34` (0x005),
  `canDriverOutBaseId` (default 1776 = 0x6F0). IDs must match Light Client. Help texts for enable and ID items are
  swapped in 261 [help: communication#sentOverCAN/sent12Enable].
- Per SENT message (resource group, 4 messages): `format` (eSentMsgFormat: 0 "Single sensor", 1 "Dual sensor 12/12
  bit", 2 "Single secure"), channels `diagnostics`, `transErrorsCounter`, `syncErrorsCounter`, `crcErrorsCounter`
  [def: struct eSentOverCanMsgResource]. Format is per interface, not per channel [pdf: gdi-driver p21].
- `diagnostics` (eSentInterfaceDiag) [enum: eSentInterfaceDiag]: -5 "Error: SENT 6th nibble wrong", -4 "Error: SENT
  secure counter wrong", -3 "Error: SENT frames timeout", -2 "Error: CAN communication timeout", -1 "No data",
  0 "Disabled", 1 "OK".
- Picking the format: channel B carries data = Dual; channel B is a sawtooth counter = Single secure, and if
  diagnostics then shows "Error: SENT 6th nibble wrong", use Single sensor [pdf: gdi-driver p22].
- Inputs (eSENTInputIdx): 81-84 "SENT 1-4 Channel A", 85-88 "SENT 1-4 Channel B" [enum: eSENTInputIdx]; for
  temperature, pressure (not MAP), APS, TPS [pdf: changelog p23] and position sensors [pdf: changelog p13].

## 14. GDI base maps (observations)

Shipped values for one car each, not recommendations [maps: BMW B48B20A Gen 1] [maps: BMW B58TU Gen 2]
[maps: Mini R56 N14] [maps: Camaro Gen6 LT1 LT4] [maps: Corvette C7 LT1 LT4]. Displayed values:

| Item | B48 Gen 1 | B58TU Gen 2 | Mini N14 | LT1 | LT4 |
| --- | --- | --- | --- | --- | --- |
| Rail 1 type / system | 1 / Standard | 1 / Standard | 1 / PWM | 1 / Standard | 1 / Standard |
| Pump valve output | Injector 5 | Injector 7 | H-bridge 2B | H-bridge 2A | H-bridge 2A |
| Ref. camshaft, 1st lobe TDC | Exhaust 1, 180.0 | Exhaust 1, 135.0 | Fixed, 0 | Intake 1, 20.0 | Intake 1, 20.0 |
| Displacement | 318 uL | 393 uL | (PWM) | bore 10.50 x 5.70 mm | bore 11.50 x 6.00 mm |
| Target base range | 75-200 bar | 50-340 bar | 30-120 bar | 50-150 bar | 50-200 bar |
| Pressure max / margin / hyst. | 230 / 50 / 5 | 370 / 40 / 20 | 160 / 30 / 10 | 200 / 40 / 20 | 300 / 40 / 20 |
| Rate max | 100 | 250 | 100 | 100 | 100 |
| Pump dead time 8 V to 16 V | 1621-1132 us | 1825-1369 us | 0 | 2900-2000 us | 2900-2000 us |
| PID P / I, out limits | 0.10 / 0.40, +-30 % | 0.08 / 0.10, +-15 % | tables, +-100 % | 0.80 / 10.00, +-20 % | P 1.60-0.20 over MAP, I 5.00 |
| Compression comp. | off | off (table 10.0 uL at 0-100 bar) | off | on, table all 0 | on, table all 0 |
| Cranking | Build min 40 bar, async | Build min 50 bar, sync, 1.0 s | Build min 30 bar, 70 % | Build min 40 bar, async | same as LT1 |
| Angle method / End min | SOI / 60 | SOI / 120 | SOI / 30 | SOI / 130 | SOI / 60 |
| Angle Base range | 290-310 | 250-340 | 300-330 | 265-330 | 265-330 |
| Rail pressure sensor | analog 0.50-4.75 V = 0-255 bar | SENT 2 Channel A | analog 0.50-4.50 V = 0-160 bar | SENT 2 Channel A (analog part offered) | same |

More observations:
- All maps keep Long injection behavior 0 and a single rail; none uses port injection or the cranking rail.
- Mini (PWM): Duty cycle min/max 5 % / 80 %, 150 Hz, Base 25.0-54.3 %; map saved by client 225.4 so it lacks
  `controlValveOutputPwm` and stores the valve on `controlValveOutput` [maps: Mini R56 N14].
- B48 moves the GDI Driver base ID to 2032 (0x7F0); others keep 1776 [maps: BMW B48B20A Gen 1].
- Against the definition, LT maps swap the target table axes (X load, Y RPM) and Mini the angle table axes; LT4
  puts P/I gains over MAP [maps: Camaro Gen6 LT1 LT4] [maps: Mini R56 N14]. LT rail sensor: SENT for 2017-on
  cars (3 pins), analog up to 2016 (4 pins), as `.emupropart` options [maps: Camaro Gen6 LT1 LT4].
- Descriptions give the wiring: B48 drives Pump 1 control from EMU PRO Injector 5; B58 pairs 1&6, 2&5, 3&4, drives
  driver Pump 2 from Injector 7, rail sensor on SENT 2 [maps: BMW B48B20A Gen 1] [maps: BMW B58TU Gen 2].

## 15. Diesel Driver

What exists: one catalogue page [pdf: catalogue p6]. "Diesel Driver for EMU PRO": common-rail diesel, up to 8
solenoid injectors, boost-peak-hold with boost 40-70 V and boost current up to 26 A, 4 high sides over 8 terminals,
8 low sides, 4 current-controlled outputs (2.5 A, current or direct PWM) for pump or relief-valve solenoids, 2
auxiliary peak-and-hold outputs, 2 SENT inputs, 8 injector and 2 auxiliary control inputs, CAN to EMU PRO,
Superseal 1.0, IP65. On the ECU side it names "completely new firmware for EMU PRO", two pilot, one main and one post
injection per cycle, up to 8 cylinders, drag racing strategies. Release date: Q4 2026.

Nothing else: no manual or pinout PDF, and "diesel" appears in no definition XML (`project0_090` to
`project0_261_05`, all `log0_*`), no help family, nor the changelog, Software Guide, manual or pinouts.
Client 261.5 has no diesel settings, so a 261.5 project cannot describe a diesel setup. Settings, channels,
pinout and rail-pressure control of the Diesel Driver are not documented.

## Flaws to look for

- Rail 1 type 0 with injectors wired through a GDI Driver, or type 2 when the engine has two separate lines (type 3).
- Injector `type` not 2 on a DI rail, or Light Client profile values above the driver limits (section 2).
- Two injectors on one high side less than 360 deg apart; Inj XY overlap warnings in the driver stream.
- Pump valve output not matching the GDI Driver pump control wiring, or a PWM pump with no `controlValveOutputPwm`.
- `controlMethod` left at 1 (default) on DI with `endMin` meant for Start of injection; End min later than the base
  angle allows, which pushes DI duty to 100 % and triggers long-injection cuts.
- Long injection behavior 1 on a car whose log shows "Direct injection too long" in correction source: it runs lean.
- Delivery angle table left at the default curve, or X axis not rising from 0 to 100 % (section 12).
- `firstLobeTdcAngleOffset` measured from the missing tooth, or a VVT cam chosen as reference camshaft while the pump
  sits on the other cam.
- Pressure max less than 10 bar under the pump relief valve, or below the highest target cell. Raw x 2 = bar;
  for `pressureHysteresis` raw / 2 = bar.
- `fuelCompression` enabled with a table that is non-zero at 0 bar, or all zero (adds nothing).
- PID output pinned at `outMax` in a log while `ctrlAdder` is empty: feed-forward missing.
- Pump dead time copied between pumps of different makes; dead time too long shows rising pressure in the zero-delivery
  test.
- `source` of pump control showing 3 or 4 in a log: pressure protection tripped, pump at 0 %.
- High-pressure sensor (bar g) calibrated from an absolute-pressure datasheet; SENT format, IDs or `canChannel`
  not matching the driver (diagnostics not "OK", rising CRC or sync counters).
- Cranking on Build pressure min with a timeout of 0 s: injectors are released before the rail has pressure.
- Dead time table of a DI injector flat over pressure, or still with battery voltage as the only axis.

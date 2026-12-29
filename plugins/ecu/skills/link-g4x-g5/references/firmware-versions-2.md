# Link G4X: firmware and PCLink versions 6.15 to 6.23

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How to read this file
- 2. 6.23.10 (27-10-22), PCLink 6.23.22
- 3. 6.23.6 (09-09-22), PCLink 6.23.15
- 4. 6.22.13 (07-06-22), PCLink 6.22.38
- 5. 6.22.8 (11-04-22), PCLink 6.22.25
- 6. 6.21.14 (18-10-21), PCLink 6.21.24
- 7. 6.21.12 (29-09-21), PCLink 6.21.21
- 8. 6.20.33 (14-06-21), PCLink 6.20.67
- 9. 6.20.17 (23-04-21) and 6.20.15 (20-04-21), PCLink 6.20.40 and 6.20.37
- 10. 6.19.60 (10-02-21) and 6.19.56 (01-02-21), PCLink 6.19.105 and 6.19.99
- 11. 6.19.37 (25-11-20), PCLink 6.19.65
- 12. 6.18.11 (09-09-20) and 6.18.10 (25-08-20), PCLink 6.18.44 and 6.18.32
- 13. 6.18.8 (18-08-20), PCLink 6.18.20
- 14. 6.17.8 (01-07-20), PCLink 6.17.22
- 15. 6.16.27 (17-04-20), PCLink 6.16.64
- 16. 6.16.15 (12-03-20), PCLink 6.16.26
- 17. 6.15.6 to 6.15.18 (04-12-19 to 04-02-20), PCLink 6.15.15 to 6.15.46
- 18. Faults fixed, by symptom
- 19. Changed limits, by setting

Newer versions, the version table and the list of actions on upgrade: [firmware-versions.md](firmware-versions.md).

## 1. How to read this file

- G4X only: the G5 generation starts with 7.1.370, dated with G4X 6.24.370 [help: ecu_firmware_version_information].
- "Firmware:" and "PCLink:" mark items that stand in only one of the two lists; the others stand in the firmware list,
  most of them in both.
- **ACTION** marks text in capitals in the notes: the tune needs a change when an update crosses that version.
- Sources of every version section: [help: ecu_firmware_version_information] for firmware,
  [help: pclink_version_information] for PCLink.

## 2. 6.23.10 (27-10-22), PCLink 6.23.22

- Added: four more keypad simple buttons; CAN Aux Test On and Test PWM [help: ecu_firmware_version_information].
- Firmware, fixed: CAN An 9-16; fuel consumption value for the Gauge Art CAN gauge
  [help: ecu_firmware_version_information].
- PCLink: alternator control tables shown under both Auxiliary Outputs and Chassis and Body. Fixed: Quick Trim with
  AFR units; tacho output pin of the NB1 sample map [help: pclink_version_information].

## 3. 6.23.6 (09-09-22), PCLink 6.23.15

- Added: `Cam Pulse 1x` and `Cam Level` trigger 2 sync for the Rover K Series 1L6 (14,3,13,2) pattern; 'Link CAN Gauge
  Extra' mode (gauge app 2.1.8.1); 'CAN Aerospace' mode (Dynon Skyview format); Link Razor PDM mode; 8 more CAN An
  inputs; Chev LT5 trigger pattern [help: ecu_firmware_version_information].
- Firmware: improved limit statuses; Oil Temperature and Oil Pressure in the R53 Mini stream
  [help: ecu_firmware_version_information].
- Firmware, fixed: EVO 7-9 trigger sync. **Math block loop rates**: equations with average (`av`), delta (`dt`), peak
  (`pk`) and counter (`cnt`) change their result [help: ecu_firmware_version_information].
- PCLink: option not to save the layout automatically; better Quick Trim. Fixed: false 'ECU is in Boot Mode' warning
  at auto connect; passwords with trailing spaces; settings menu not updating at lock and unlock; exceptions when
  opening a locked map over another; Quick Tune with load on the X axis [help: pclink_version_information].

## 4. 6.22.13 (07-06-22), PCLink 6.22.38

- Added: Daihatsu K3-VE (VVT) and Jeep Cherokee trigger modes. Changed: higher maximum for injector flow rate
  [help: ecu_firmware_version_information].
- Firmware: `Air per Cylinder Estimated` and `Fuel per Cylinder` read zero at zero RPM. Fixed: antilag setting the
  throttle to 0 % [help: ecu_firmware_version_information].
- PCLink: WRX11 sample maps; search only on Enter. Fixed: decimals when only a log is open; `Gear Lever Force` analog
  source cleared at connect; CAN ID changed when switching between standard and extended IDs above 2047; corrupted
  sample maps [help: pclink_version_information].

## 5. 6.22.8 (11-04-22), PCLink 6.22.25

- **ACTION** Gearshift control rebuilt, paddle shift added: gearshift must be set up and tuned again
  [help: ecu_firmware_version_information].
- Added: alternator control; built-in CAN keypads; estimated fuel and air mass (g/s); reset setting for accumulated
  fuel and distance, which can now survive power cycles; Power Management for drag racing; VVT Startup Lockout Delay;
  forcing CAN Lambda on before the engine starts; RZR XP and Baleno G16 trigger modes; math blocks and CAN analogs as
  gear detection source; 5 and 8 bar Variohm calibrations [help: ecu_firmware_version_information].
- Changed: lambda overlay table setting from off/on to an input selection; e-throttle idle limit 20 to 35 %;
  stoichiometric ratio maximum 25 to 50; lambda target maximum 5.0, overlay range +/-2.0, resolution 0.001
  [help: ecu_firmware_version_information].
- Firmware, changed: closed loop fuel pump loop 10 to 125 Hz and open loop 10 to 50 Hz, with I and D multipliers
  adapted; wider valid range of the ethanol sensor; idle ignition affected by the engine speed lockout in the startup
  states; 350Z mode forces fans and AC clutch off when the ignition switch goes inactive; calibration tables work with
  CAN analogs; TGV temperature hysteresis; accelerometer calibration [help: ecu_firmware_version_information].
- Firmware, BA Falcon mode: AC request on CAN DI 1, evaporator temperature on CAN An 1, wheel speeds moved from CAN
  Frequency 4-7 to 1-4 [help: ecu_firmware_version_information].
- Firmware, fixed: PWM channels flashing on for 100 ms at power-on; 350Z/G35 AC pressure calibration; exhaust pressure
  compensation value sent to CAN Lambda; MAP limit statistics; traction control staying active after slip had ended or
  in a lockout [help: ecu_firmware_version_information].
- PCLink: keypad search and setup through the CAN bridge; USB drivers for Windows 11; MAP limit maximum 500 to 1000
  kPa. Fixed: Runtime View not closing with F12; Ctrl click on a folder [help: pclink_version_information].

## 6. 6.21.14 (18-10-21), PCLink 6.21.24

- Firmware: better TGV closing. Fixed: accumulated distance; **occasional non-start** with the Mazda MX5 (NA6) and EVO
  1-6 trigger patterns [help: ecu_firmware_version_information].
- PCLink, fixed: RPM stutter when the Set Base Timing window opens [help: pclink_version_information].

## 7. 6.21.12 (29-09-21), PCLink 6.21.21

- Added: over boost and over temperature fault codes; fault codes for MAP, oil and fuel pressure, ECT, IAT, oil and
  fuel temperature, Lambda 1 and 2, injector duty; masking of the codes that switch the engine light
  [help: ecu_firmware_version_information].
- Added: Dome Pressure (CO2) boost control; on/off input for boost GP tables; Honda Integra DC5 dash and immobiliser;
  NB MX5 36-2 and Honda J30/J35 trigger modes; filter per digital input for frequency inputs; 3 wire Subaru cruise
  switch; ECU logging off condition [help: ecu_firmware_version_information].
- Changed: CLL auto lockout reactivation is a user delay, counted in **samples**
  [help: ecu_firmware_version_information].
- Firmware, changed: Ethanol % kept over power cycles; longer fuel pump prime possible; engine cycle counter resets at
  stall [help: ecu_firmware_version_information].
- **ACTION** Firmware, fixed: GP RPM calibration was in revolutions per second, factor 60
  [help: ecu_firmware_version_information].
- Firmware, fixed: wall wetting causing starting problems; Max ECU Temperature in the statistics always 150 °C; dip in
  the e-throttle target when entering antilag or cyclic override; math blocks with all 20 characters
  [help: ecu_firmware_version_information].
- PCLink: Gauge Art CAN files [help: pclink_version_information].

## 8. 6.20.33 (14-06-21), PCLink 6.20.67

- Added: Honda E07Z trigger mode [help: ecu_firmware_version_information].
- Firmware: better AC offset and idle up activation; launch and antilag CLL lockout; engine cycle counter resets at
  stall. Fixed: **Fury internal lambda sometimes not starting**; VVT with the Renault and EVO 10 patterns; Virtual
  Fuel Tank [help: ecu_firmware_version_information].
- PCLink, fixed: Quick Tune window size; GP PWM 4 parameter 2 limits and units; offline table allocation of the closed
  loop stepper; updater "not responding" label [help: pclink_version_information].

## 9. 6.20.17 (23-04-21) and 6.20.15 (20-04-21), PCLink 6.20.40 and 6.20.37

- 6.20.17, firmware, fixed: TPS Delta not working [help: ecu_firmware_version_information]. A log from 6.20.15 has no
  usable TPS Delta, and functions that depend on it did not work [assumed].
- **ACTION** 6.20.15, firmware: check the trigger offset with a timing light after an update to this **or any newer**
  version. Reason: the fix of "Sync on First Gap" giving the wrong sync point
  [help: ecu_firmware_version_information].
- 6.20.15 added: dual e-throttle on Storm, Xtreme and Fury, needing one external H-bridge on Xtreme and Fury, two on
  Storm [help: ecu_firmware_version_information].
- 6.20.15, firmware: TPS Sub 100 % in the built-in calibration; half sync for Ford Barra; VQ35 triggers, now also
  VR38; smoother cruise entry; faster multitooth/missing sync without trigger 2 (24-1 kits on RB engines); Nissan 360
  opto with intake cam VVT (HKS V Cam); cam sensor with the Rover K pattern [help: ecu_firmware_version_information].
- 6.20.15, firmware, fixed: Mazda MX5 VVTi sometimes not syncing; gearshift with `Gear Barrel Start Position`; voltage
  compensation leaving the boost solenoid on with boost control inactive; log file numbers not increasing over power
  cycles; requested torque [help: ecu_firmware_version_information].
- PCLink 6.20.37: slow communications mode; e-throttle idle clamp up to 20 %; better CAN Test Calculator; VL and E36
  sample maps changed; snake trail keys now `Ctrl + .` and `Ctrl + ,`. Fixed: FTD2XX.dll at first install; divide by
  zero in the log download [help: pclink_version_information]. PCLink 6.20.40: new build because of a firmware issue
  [help: pclink_version_information].

## 10. 6.19.60 (10-02-21) and 6.19.56 (01-02-21), PCLink 6.19.105 and 6.19.99

- 6.19.60, firmware: more retard possible in the overrun ignition trim. Fixed: math block exception
  [help: ecu_firmware_version_information].
- 6.19.56 added: Honda J30A4 trigger mode. Firmware, fixed: wrong H-bridge fault codes; logging without parameters;
  **no start after a stall** in some vehicles; multitooth/missing 4-1 pattern
  [help: ecu_firmware_version_information].
- PCLink 6.19.105: wall wetting compensation hidden with fuel off; offset of the ST185 and ST205 sample maps changed
  by 360° [help: pclink_version_information].
- PCLink 6.19.99: ECUMaster Switch Board CAN files; MX5 VVT shows one bank; default trigger 2 of Subaru V7-10 is
  `Reluctor`; DI 1 pull-up On in the E36 maps. Fixed: pressure calibrations missing on An Temp; traction disable
  label; cruise On input in Subaru mode; first character lost in the axis search; graph view jumping to position 0
  [help: pclink_version_information].

## 11. 6.19.37 (25-11-20), PCLink 6.19.65

- **ACTION** Firmware: tacho offset and `Max RPM` added, check Max RPM [help: ecu_firmware_version_information].
- **ACTION** Firmware, fixed: tacho correction for rotary and 2 stroke engines, change the multiplier
  [help: ecu_firmware_version_information].
- **ACTION** Speedo `Max Freq` became `Max Speed`, offset in speed units instead of Hz: check both
  [help: ecu_firmware_version_information].
- **ACTION** Staged accel fuel is a single value: check it when using staged injection
  [help: ecu_firmware_version_information].
- **ACTION** PCLink: the "Secondary extra" staged mode will be removed; contact support if used
  [help: pclink_version_information].
- Added: fuel consumption runtimes, virtual fuel tank, consumption in traditional fuel mode; e-throttle error
  accumulators (TPS Main/Sub, APS Main/Sub, TPS/Target); V11 Subaru CAN mode; fuel trim on the limits; wall wetting
  compensation; knock modes that normalise engine noise; knock 'Clear Now'; An Temp pins for more functions; Bosch
  pressure and temperature calibrations [help: ecu_firmware_version_information].
- Firmware, changed: e-throttle fault codes show in `Setup Mode` without shutting it down; fuel and ignition trims
  when several limits act; faster cruise buttons; another Generic Dash frame; 'stable' condition of the RPM/speed gear
  calibration; overrun fuel cut turns off during overrun up and down shifts; more tolerance for the Nissan 360 opto
  signal [help: ecu_firmware_version_information].
- Firmware, fixed: **gearshift ignition trim was applied twice**; Nissan 360 widest slot sync and V8 pattern; CLL LTT
  exception; serial connection; MX5 sync; Engine Speed ROC; interpolation of the VVT min/max duty table; fault codes
  being kept between power cycles; launch limit statistics [help: ecu_firmware_version_information].
- PCLink: USB connection mode (it or Auto is recommended); shorter runtime names and better search; 7 bar sample
  maps for plug-ins with an on-board MAP sensor. Fixed: complementary PWM setup; trigger setup when changing to an EVO
  pattern [help: pclink_version_information].

## 12. 6.18.11 (09-09-20) and 6.18.10 (25-08-20), PCLink 6.18.44 and 6.18.32

- 6.18.11, firmware, fixed: signed CAN inputs [help: ecu_firmware_version_information].
- 6.18.10: Atom, Monsoon and Storm can use all 45 GP Tables. Firmware, fixed: fan speed lockout at low speed and 0 kph
  [help: ecu_firmware_version_information].
- PCLink 6.18.44: Japanese and Spanish. Fixed: scope layout when started from another folder. PCLink 6.18.32: scope
  voltages with 2 decimals. Fixed: loading Atom and Monsoon maps on German or French Windows
  [help: pclink_version_information].

## 13. 6.18.8 (18-08-20), PCLink 6.18.20

- **ACTION** Firmware: the Motec E888 CAN analog multiplier changed by a factor of 1000: adjust the calibrations
  [help: ecu_firmware_version_information].
- An upgrade from older firmware clears the ECU statistics [help: ecu_firmware_version_information].
- Added: OBD2; CAN streams for KMS display, KMS UEGO, KMS EGT, DIY Auto Tune EGT, Microtech LTC dash; vehicle modes VW
  Mk5 Golf, Vauxhall Astra, Polaris RZR; latches for CAN DI; 16 CAN Aux; on/off for voltage compensation of VVT, boost
  and idle solenoids; CLL long term trim in Auto mode; PT Cruiser trigger modes; knock control and analog scope for
  **V3 and newer** Atom and Monsoon [help: ecu_firmware_version_information].
- Changed: all runtime values and statuses as table axis; memo up to 56k; CAN analogs with 3 decimals; various ECU
  logging fixes [help: ecu_firmware_version_information].
- Firmware, changed: open loop boost status shows active lockouts; better noise resistance with many teeth (also
  Nissan 360 opto); GP pressure resolution 0.2 kPa, maximum 13,000 kPa; 3 wire idle solenoid floats both pins with the
  engine off; CAN start-up against 350Z traction lights [help: ecu_firmware_version_information].
- Firmware, fixed: engine fan speed lockout; e-throttle idle when leaving the idle mode
  [help: ecu_firmware_version_information].
- PCLink: clipboard shortcuts for whole tables; wider Engine Speed ROC axis; idle min clamp up to 100. Fixed: decimals
  at table import; keys S, P, E, D; Mixture Map transient filters; CAN setup labels
  [help: pclink_version_information].

## 14. 6.17.8 (01-07-20), PCLink 6.17.22

- **ACTION** The first trigger arming cell is 500 RPM instead of 0: check the 500 RPM arming voltage with reluctor
  sensors [help: ecu_firmware_version_information].
- Added: traction control; torque management; GP delays; more GP tables; on delay for GP Output and GP PWM; clutch and
  speed lockouts for the starter; idle base position and wastegate DC table runtimes; boost pressure source selection;
  TPS activation and RPM limit runtime for launch; `Map Level` sync for multitooth/missing; more speedo sources; CAN
  bridge; An Temp for analog cruise; CLL target error; Motec E888 stream [help: ecu_firmware_version_information].
- Changed: speedo sweep by speed instead of frequency [help: ecu_firmware_version_information].
- Firmware, changed: overrun fuel cut does not turn on while antilag is active; better sync on low inertia engines
  [help: ecu_firmware_version_information].
- Firmware, fixed: VVT inlet tables activation; Subaru V7-10 VVT; AEM X series lambda calibration; Knock Level in the
  Generic Dash; fuel blend table interpolation; MX5 and EVO 1-6 sync and its speed; Subaru V1-6 trigger (idle ignition
  was wrong); idle ignition glitch at re-entry; engine fan with a Virtual Aux
  [help: ecu_firmware_version_information].
- PCLink: new layouts; custom calibration labels in lists; CAN 2 reserves DI 9 and 10; knock defaults (disable input
  Off, maximum trims 0); red markers cleared when saving offline; VANOS names; active labels on VVT tables; JZX100
  sample map; fan function in the 350Z maps; new `FP Speed` min and max defaults;
  timers in the Aux and DI menus; better default file path; faster menus.
  Fixed: GP Output drawing; DI from Aux status changing the Aux function; CLL offline 3D table deallocation; 3 wire
  idle antilag table; WRX V10 sample map; Quick Trim [help: pclink_version_information].

## 15. 6.16.27 (17-04-20), PCLink 6.16.64

- **ACTION** The Subaru V7-10 trigger offset moved by 360°: check it [help: ecu_firmware_version_information].
- Added: TGV control; JB-DET and Thundercat trigger modes. Changed: RPM limit up to 20,000
  [help: ecu_firmware_version_information].
- Firmware, changed: 2 and 3 wire idle solenoids off with the engine off; stepper homes only once the engine is off;
  ignition outputs high at stall if the spark edge is rising; knock TPS delta, CLL TPS delta and CLL MAP delta
  lockouts inactive at 0; over- and underflow no longer switch the engine light
  [help: ecu_firmware_version_information].
- PCLink: Altezza CAN streams; TGV in the Subaru V10 map; oil pump table values in the RX7 S7-8 map; "vvt" removed
  from the K6A name (works with and without). Fixed: several crashes; offline rounding of table axes
  [help: pclink_version_information].

## 16. 6.16.15 (12-03-20), PCLink 6.16.26

- **ACTION** Accel fuel sensitivity is a table: it must be filled in [help: ecu_firmware_version_information].
- **ACTION** CLL has selectable lambda sources: set them [help: ecu_firmware_version_information].
- Added: cruise control and accelerometer (Xtreme, Fury and plug-ins); modelled multi fuel; VANOS; closed loop fuel
  pump; ethanol clamp at high injector duty; active state for analogs as digital inputs; second speed limit; PID view;
  startup lockout for idle ignition without idle actuator; knock control with retard and enrichment; exhaust pressure
  input with lambda compensation; MAP filter; lambda target error [help: ecu_firmware_version_information].
- Changed: higher maximum boost D gain; lowest frequency 1 Hz (0.6 Hz in GP PWM tables); VVT teeth up to 16; warm-up
  enrichment may be negative [help: ecu_firmware_version_information].
- Firmware, changed: smoother transitions of idle ignition and e-throttle idle; the notes recommend an e-throttle
  target of **0 % TPS at 0 % APS**; AC clutch output not required, so AC works over CAN
  [help: ecu_firmware_version_information].
- Firmware, fixed: frequency setting of the 3 speed PWM fuel pump; wheel slip calculation; ignition and injection
  status used by GP PWM; AC fans staying on [help: ecu_firmware_version_information].
- PCLink: scope window no longer blocks settings; double click on a pin function opens the function; GP Rotary Switch
  inputs; timer labels; launch RPM in steps of 1; more table axis options and fixed axis
  min/max. Fixed: axis insert button;
  logging after reconnect; VVT PID selection; selection lost after Q/A; CAN stream load; keys for adding and
  subtracting [help: pclink_version_information].

## 17. 6.15.6 to 6.15.18 (04-12-19 to 04-02-20), PCLink 6.15.15 to 6.15.46

| Firmware, date | Change [help: ecu_firmware_version_information] | PCLink | Change [help: pclink_version_information] |
| --- | --- | --- | --- |
| 6.15.18, 04-02-20 | **ACTION** Reluctor trigger edge fixed: verify the trigger offset | 6.15.46 | Fixed: Cal Table 6 axis units; VVT tables offline |
| 6.15.16, 10-01-20 | Added: closed loop boost GP Target Trim table | 6.15.41 | Virtual Aux for IC spray; CLL startup lockout up to 600 s; help links |
| 6.15.14, 19-12-19 | VVT tooth count minimum 0 | 6.15.36 | Better display of limits and fault codes; search fix |
| 6.15.11, 13-12-19 | Added: Aux, fuel and ignition outputs as DI sources; Semi Sequential Injection | 6.15.26 | Math help; more user CAN parameters. Fixed: offline calibration rounding, offline logging frequency |
| 6.15.8, 11-12-19 | Fixed: Aux timer rounding | 6.15.18 | Sample base maps, help |
| 6.15.6, 04-12-19 | First release | 6.15.15 | First release |

## 18. Faults fixed, by symptom

If the ECU runs an older version than the one named, the firmware is a candidate cause
[help: ecu_firmware_version_information]. Newer versions included.

| Symptom | Fixed in |
| --- | --- |
| Occasional non-start: MX5 NA6, EVO 1-6 | 6.21.14 |
| No start after a stall | 6.19.56 |
| Starting problems with wall wetting on | 6.21.12 |
| Sync in the wrong place: "Sync on First Gap" / EVO 7-9 / Mitsubishi Colt | 6.20.15 / 6.23.6 / 6.31.2 |
| Timing out by 360° on EVO 10 (from 6.26.11 on) | 6.29.5 |
| RPM reading breaks after changing `Injection Per Cycle` | 6.26.11 |
| Outputs on PWM flash for 100 ms at power-on | 6.22.8 |
| Boost solenoid stays on with boost control inactive (voltage compensation) | 6.20.15 |
| Traction control remains active after the slip | 6.22.8 |
| Double ignition trim during shifts / negative gearshift fuel trim ignored | 6.19.37 / 6.29.5 |
| Throttle goes to 0 % with antilag / target dips at antilag entry | 6.22.13 / 6.21.12 |
| Idle ignition angle glitch | 6.17.8 |
| Accel enrichment does not decay (`Mass of Fuel`) | 6.28.1 |
| Fuel cut in some staged modes / group staged injection wrong | 6.25.5 / 6.26.11 |
| Ethanol reads 0 % at key-on / 20 % without sensor | 6.26.11 / 6.27.6 |
| Internal lambda not starting (Fury) / low voltage fault while cranking | 6.20.33 / 6.27.6 |
| Signed CAN inputs wrong | 6.18.11, and user CAN again in 6.30.2 |
| CAN An 9-16 not working | 6.23.10 and 6.24.370 |
| Math block results wrong: `av`, `dt`, `pk`, `cnt` / `mod`, `pow` / parsing | 6.23.6 / 6.24.370 / 6.29.7 |
| Timers drift against each other | 6.24.370 |
| TPS Delta dead | 6.20.17 |
| Virtual fuel tank resets | 6.25.5 |
| CAN Files do not work on Voodoo Pro | 7.4.6 |
| E-throttle fault time below 1 s wrong / `Engine Speed ROC` dead with Subaru V1-6 | 6.29.5 / 7.6.5 |
| Injector test ignores "Inversed with pull-up" DI drive / Neo pump priming when USB powers first | 7.8.2 |

G5 numbers for the versions from 6.24.370 on: [firmware-versions.md](firmware-versions.md), section 2.

## 19. Changed limits, by setting

A value in a tune above the old limit proves the newer firmware or PCLink [assumed].

| Setting | Old | New | From |
| --- | --- | --- | --- |
| RPM limit | - | 20,000 | 6.16.27 |
| MAP limit | 500 kPa | 1000 kPa | PCLink 6.22.25 [help: pclink_version_information] |
| Lambda target / overlay | - | 5.0 / +/-2.0, step 0.001 | 6.22.8 |
| Stoichiometric ratio | 25 | 50 | 6.22.8 |
| E-throttle idle limit | 20 % | 35 % | 6.22.8 |
| Injector dead time minimum | 0 ms | -1 ms | 6.26.11 / 7.3.11 |
| DI fuel pressure | - | 50,000 kPa | 6.26.11 / 7.3.11 |
| Gearshift compressor pressure | - | 6,500 kPa | 6.26.11 / 7.3.11 |
| GP pressure | 13,000 kPa (6.18.8) | 300,000 kPa | 6.30.2 / 7.7.2 |
| VVT teeth | 8 | 16; minimum 0 from 6.15.14 | 6.16.15 |
| Idle min clamp | - | 100 | PCLink 6.18.20 [help: pclink_version_information] |
| CLL startup lockout | - | 600 s | PCLink 6.15.41 [help: pclink_version_information] |
| Lowest PWM frequency | 10 Hz | 1 Hz, 0.6 Hz in GP PWM tables | 6.16.15 |
| Math block length | 20 characters | 30 characters | 6.24.370 / 7.1.370 |
| User CAN value | 16 bit | 32 bit | 6.29.5 / 7.6.5 |
| CLL banks | 2 | 4 | 6.26.11 / 7.3.11 |

[help: ecu_firmware_version_information] unless marked.

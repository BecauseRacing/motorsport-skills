# Link G4X and G5: firmware and PCLink versions, actions on upgrade, 6.24 to 6.31

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How to use these two files
- 2. Version table
- 3. Actions after an upgrade
- 4. Behaviour changes without a warning in the notes
- 5. First version of the main functions
- 6. 6.31.2 / 7.8.2 (29-04-26)
- 7. 6.30.2 / 7.7.2 (8-12-25)
- 8. 6.29.7 / 7.6.7 (16-10-25) and 6.29.6 / 7.6.6 (13-08-25)
- 9. 6.29.5 / 7.6.5 (24-07-25)
- 10. 6.28.1 / 7.5.1 (10-12-24)
- 11. 6.27.6 / 7.4.6 (10-09-24)
- 12. 6.26.11 / 7.3.11 (23-05-24)
- 13. 6.25.5 / 7.2.5 (30-11-23)
- 14. 6.24.370 / 7.1.370 (6-09-23)
- 15. Not documented

Versions 6.23.10 and older: [firmware-versions-2.md](firmware-versions-2.md). How to update: [pclink.md](pclink.md).

## 1. How to use these two files

- Firmware is numbered 6.x for G4X and 7.x for G5, and both are released together with one list of changes. G5 starts
  with 7.1.370 [help: ecu_firmware_version_information]. An entry applies to both generations unless it names an ECU
  [assumed: the notes do not mark G4X-only and G5-only items systematically].
- PCLink has its own numbers: 6.x until 27-10-22, 7.x from 6-09-23 [help: pclink_version_information]. From 7.6.5 on
  they equal the G5 firmware number; before that they often differ (firmware 7.5.1 came with PCLink 7.5.7).
- To judge an upgrade, read the actions of section 3 for **all** versions newer than the installed one
  [help: ecu_firmware_version_information], then the version sections for the functions that the tune uses.
- To judge a fault: read the installed version (`Help > ECU Information` [help: firmware_version], or the
  `Device Information` of a log), then look for a fix of that function in a newer version.
- "Firmware:" and "PCLink:" mark items that stand in only one of the two lists. All other items stand in the firmware
  list, most of them in both.
- **ACTION** marks text in capitals in the notes: the tune needs a change after the update.
- Release notes PDF for 7.8.2: same content as the help [pdf: pclink-7.8.2-release-notes p1, p2].

## 2. Version table

[help: ecu_firmware_version_information, pclink_version_information]. Rows match by date.

| Date (dd-mm-yy) | G4X firmware | G5 firmware | PCLink | Main content |
| --- | --- | --- | --- | --- |
| 29-04-26 | 6.31.2 | 7.8.2 | 7.8.2 | Voodoo Pro V2, minimum torque requests, low oil pressure fault |
| 8-12-25 | 6.30.2 | 7.7.2 | 7.7.2 | Automatic transmission control, GM Global A |
| 16-10-25 | 6.29.7 | 7.6.7 | 7.6.7 | Math block fix |
| 13-08-25 | 6.29.6 | 7.6.6 | 7.6.6 | GT86 plug-in USB fix |
| 24-07-25 | 6.29.5 | 7.6.5 | 7.6.5 | Voodoo Neo 4 and 6, 32 bit CAN values, several logs open |
| 10-12-24 | 6.28.1 | 7.5.1 | 7.5.7 | GP H-Bridge |
| 10-09-24 | 6.27.6 | 7.4.6 | 7.4.3 | Haltech dash CAN, faster sync |
| 23-05-24 | 6.26.11 | 7.3.11 | 7.3.11 | Three stage injection, CLL on 4 banks |
| 30-11-23 | 6.25.5 | 7.2.5 | 7.2.2 | WiFi, GPS plot |
| 6-09-23 | 6.24.370 | 7.1.370 | 7.1.21 | First G5 release: Voodoo Pro, direct injection |
| 27-10-22 | 6.23.10 | - | 6.23.22 | CAN Aux test |
| 09-09-22 | 6.23.6 | - | 6.23.15 | Razor PDM, math loop rate fix |
| 07-06-22 | 6.22.13 | - | 6.22.38 | Small additions |
| 11-04-22 | 6.22.8 | - | 6.22.25 | New gearshift control, alternator, keypads |
| 18-10-21 | 6.21.14 | - | 6.21.24 | Non-start fix |
| 29-09-21 | 6.21.12 | - | 6.21.21 | Fault codes, dome boost control |
| 14-06-21 | 6.20.33 | - | 6.20.67 | Fixes |
| 23-04-21 | 6.20.17 | - | 6.20.40 | TPS Delta fix |
| 20-04-21 | 6.20.15 | - | 6.20.37 | Dual e-throttle, sync point fix |
| 10-02-21 | 6.19.60 | - | 6.19.105 | Math exception fix |
| 01-02-21 | 6.19.56 | - | 6.19.99 | Fixes |
| 25-11-20 | 6.19.37 | - | 6.19.65 | Normalised knock, virtual fuel tank |
| 09-09-20 | 6.18.11 | - | 6.18.44 | Signed CAN fix |
| 25-08-20 | 6.18.10 | - | 6.18.32 | 45 GP tables on all models |
| 18-08-20 | 6.18.8 | - | 6.18.20 | OBD2, long term trim, CAN Aux |
| 01-07-20 | 6.17.8 | - | 6.17.22 | Traction control, torque management |
| 17-04-20 | 6.16.27 | - | 6.16.64 | TGV |
| 12-03-20 | 6.16.15 | - | 6.16.26 | Cruise, multi fuel, knock control, CLL sources |
| 04-02-20 | 6.15.18 | - | 6.15.46 | Reluctor edge fix |
| 10-01-20 | 6.15.16 | - | 6.15.41 | Boost target trim table |
| 19-12-19 | 6.15.14 | - | 6.15.36 | VVT tooth count |
| 13-12-19 | 6.15.11 | - | 6.15.26 | Semi sequential injection |
| 11-12-19 | 6.15.8 | - | 6.15.18 | Timer rounding fix |
| 04-12-19 | 6.15.6 | - | 6.15.15 | First release |

**Which PCLink for which firmware** [web: kb-legacy-software]: each PCLink release contains the firmware of its row
and works with G4X firmware from 6.15.8 up to that version. For G5 the lower end is 7.1.370 up to PCLink 7.5.1, but
"V7.5.370" for 7.6.7 and 7.7.2, a firmware number that neither release note list has. A typing error or an unlisted
build [assumed: ask Link]; do not rely on either reading for a G5 below it. The list stops at 7.7.2 (the same rule for
7.8.2 is assumed) and leaves out 7.6.5 and 7.6.6. Its numbers are not clean: it lists a G4X "6.19.65", which is the
PCLink number of firmware 6.19.37. PCLink for G4+ ended with 5.6.8 (2020), G4 with 4.10.2
[web: kb-legacy-software]. An ECU with firmware newer than the installed PCLink needs a newer PCLink [assumed].

## 3. Actions after an upgrade

The capital-letter items, plus a few sentence-case ones that need the same care, newest first
[help: ecu_firmware_version_information] (two rows as marked from [help: pclink_version_information]).

Tune made on X, ECU now on Y: do every row whose version is newer than X and not newer than Y (the rows of X itself
are already in the tune: leave them out), then scan section 4 and the version sections for the same range. G5
starts at 7.1.370. For a G4X tune loaded into a G5, count X in G4X numbers and include the older rows [assumed].

| To or past | If the tune uses | Do |
| --- | --- | --- |
| Any | - | An "ECU is in Safe Mode" message may follow the next power cycle; Store once, as it instructs |
| 6.31.2 / 7.8.2 | `GM Transmission Control` CAN mode | The old minimum torque request method is gone and the CAN An and CAN DI allocations moved: set the Transmission Temperature input, the sport mode input and the response to minimum torque requests again |
| 6.31.2 / 7.8.2 | Mitsubishi Colt trigger mode | Trigger 1 edge `Falling`, Trigger 2 edge `Rising`, then set the trigger offset again |
| 6.29.5 / 7.6.5 (PCLink list), also when an older tune is loaded | `GPS > Time Zone Offset` | Set it again (sentence case) [help: pclink_version_information] |
| 6.29.5 / 7.6.5 | A Porsche CAN mode | Select "Porsche Cayman/Boxster" or "Porsche 911", then the model in `CAN > Vehicle Mode` |
| 6.29.5 / 7.6.5 | Mitsubishi EVO 10 trigger mode, **coming from 6.26.11 / 7.3.11 up to before this version** | Change the trigger offset by 360° |
| 6.24.370 / 7.1.370 | Link 3 bar MAP sensor calibration | Calibration corrected: 300 kPa instead of 290 at 4.75 V. Correct the tune (sentence case in the notes); see below |
| 6.22.8 | Gearshift control | Rebuilt: set it up and tune it from new |
| 6.21.12 | GP RPM inputs | The old value was revolutions per second: calibrations are wrong by a factor of 60 |
| 6.20.15 | **Every engine** | Check base timing with a light: the "Sync on First Gap" sync point changed |
| 6.19.37 | Tacho output | Check `Max RPM`. On rotary and two stroke engines change the multiplier |
| 6.19.37 | Speedo output | `Max Freq` became `Max Speed`, the offset changed from Hz to speed units: check both |
| 6.19.37 | Staged injection | Staged accel fuel is a single value now: check it |
| 6.19.37 (PCLink 6.19.65) | "Secondary extra" staged mode | To be removed: the notes ask to contact support [help: pclink_version_information] |
| 6.18.8 | Motec E888 CAN mode | CAN analog multiplier changed by a factor of 1000: adjust the calibrations |
| 6.17.8 | Reluctor triggers | First arming cell moved from 0 to 500 RPM: check the arming voltage at 500 RPM |
| 6.16.27 | Subaru V7-10 trigger mode | Offset moved by 360°: check it |
| 6.16.15 | Accel enrichment | The sensitivity became a table: fill it in |
| 6.16.15 | Closed loop lambda | Lambda sources are selectable: set them |
| 6.15.18 | Reluctor triggers | Edge fix: verify the trigger offset |

The 6.20.15 item is the broad one: any tune last timed on an older version needs the timing light, whatever the
trigger mode.

**The 3 bar item.** At the same voltage `MAP` reads up to 3.4% higher near full scale. So the same real boost gives
more fuel with MAP as load, sits in higher table rows, and reaches `MAP Limit` earlier; closed loop boost holds a
lower real pressure [assumed: arithmetic]. What the notes say, why the help's table still shows the old curve, and a
two-point check: [sensors-2.md](sensors-2.md) section 2.

**Order of work after an update.** Take the rows that apply; the order is by what must be right before the next step.

1. Save the old tune file. Power cycle, and Store if the Safe Mode message appears.
2. Key on, engine off: `MAP` within 1 kPa of `BAP` [help: map_sensor_calibration]; sensor inputs, calibrations and CAN
   allocations of the rows; fault codes.
3. Trigger settings: edges, arming at 500 RPM, and the 360 deg offset rows.
4. Base timing with a light at the first run, then again at higher RPM, where a drift belongs to `Ignition Delay`
   [help: trigger_calibration].
5. Settings that became tables or selections: accel enrichment, lambda sources, idle.
6. Tacho, speedo and other outputs.
7. Fuel at light load, then under boost, with a log against the targets. The 3 bar row belongs here.
8. Gear shift, launch and other functions that cut, last.

## 4. Behaviour changes without a warning in the notes

Not in capitals, but they can change how a finished tune runs [help: ecu_firmware_version_information].

| Version | Change | What to look at |
| --- | --- | --- |
| 6.31.2 / 7.8.2 | Overrun fuel cut is off while `Overall Torque Request` is above 0 Nm | Decel cut that no longer happens |
| 6.31.2 / 7.8.2 | Torque runtimes renamed to maximum torque values; driver torque settings and runtimes renamed | Old channel names in layouts and scripts |
| 6.30.2 / 7.7.2 | With `Neutral/Park Source` OFF the Neutral/Park status follows the `Gear` runtime | Idle offsets, starter lockout |
| 6.30.2 / 7.7.2 | 350Z CAN mode uses the % torque reduction request instead of Nm | Torque management setup |
| 6.29.5 / 7.6.5 | `Brake Pressure Source` must be `CAN` for the value of a vehicle mode to be used | Missing brake pressure |
| 6.27.6 / 7.4.6 | Ethanol % no longer shows 20 % without an input | Fuel blend |
| 6.26.11 / 7.3.11 | Idle gear offset and idle up use `In Driving Gear` instead of the neutral switch | Idle speed in gear |
| 6.26.11 / 7.3.11 | Dead time may be negative to -1 ms; `Min Effective Pulse Width` is applied slightly differently | Idle and overrun fuelling |
| 6.24.370 / 7.1.370 | Dual solenoid (VANOS style) VVT goes to full bleed in lockout with the engine running | Cam position in lockout |
| 6.24.370 / 7.1.370 | With the new Blink 3500 MT and Racepad keypads: typical transmit rate now 50 Hz | Keypad CAN channels |
| 6.24.370 / 7.1.370 | Cyclic idle limiter is not applied when the limit is 0 RPM | Cyclic idle |
| 6.23.6 | Math block loop rates fixed: equations with `av`, `dt`, `pk`, `cnt` give other results | Math blocks |
| 6.22.8 | Closed loop fuel pump loop 10 to 125 Hz, open loop 10 to 50 Hz; I and D multipliers adapted | Fuel pressure control gains |
| 6.22.8 | Lambda overlay table: off/on became an input selection | Overlay is applied only with that input active |
| 6.22.8 | BA Falcon wheel speeds moved from CAN Frequency 4-7 to 1-4 | Speed sources |
| 6.22.8 | Idle ignition respects the engine speed lockout in the startup states | Start flare |
| 6.21.12 | CLL auto lockout reactivation became a delay counted in samples | CLL lockout reactivation |
| 6.19.37 | Fuel and ignition trims combine differently when several limits switch on and off | Limit behaviour |
| 6.19.37 | Overrun fuel cut turns off during overrun shifts; gearshift ignition trim was applied twice before | Shift torque |
| 6.18.8 | GP pressure resolution 0.2 instead of 0.1 kPa; ECU statistics are cleared | Low pressure sensors |
| 6.17.8 | Overrun fuel cut does not start while antilag is active | Antilag |
| 6.16.27 | Ignition outputs are high at stall if the spark edge is `Rising`; 2 and 3 wire idle valves off with the engine off | Coil wiring, idle valve |
| 6.16.27 | Knock TPS delta, CLL TPS delta and CLL MAP delta lockouts are inactive at 0 | Knock and CLL lockouts |

## 5. First version of the main functions

A function that a tuner "cannot find" may simply be newer than his firmware [help: ecu_firmware_version_information].

| Function | From |
| --- | --- |
| Automatic transmission control, GM Global A | 6.30.2 / 7.7.2 |
| GP H-Bridge | 6.28.1 / 7.5.1 |
| Three stage injection, CLL banks 3 and 4, negative dead time, fuel level, ambient temperature, brake pressure | 6.26.11 / 7.3.11 |
| Nitrous control | 6.24.370 / 7.1.370; the 6.26.11 notes add it to G4X Storm, Xtreme and Fury |
| E-throttle deadband, GP 3 wire solenoid, WiFi (G5) | 6.25.5 / 7.2.5 |
| Direct injection, DI pump control, internal GPS | 7.1.370, "Available on Voodoo Pro only" at that time (GPS: Voodoo Pro) |
| CAN Files, e-throttle feed forward, accel `Mass of Fuel`, drive reallocation, auto up-shift, 2D idle ignition target | 6.24.370 / 7.1.370 |
| Razor PDM CAN mode | 6.23.6 |
| Paddle shift, alternator control, CAN keypads, power management | 6.22.8 |
| Fault code masking, sensor over-limit fault codes, dome pressure boost, ECU logging off condition | 6.21.12 |
| Dual e-throttle | 6.20.15 |
| Normalised knock modes, virtual fuel tank, fuel trim on limits, wall wetting compensation | 6.19.37 |
| OBD2, CLL long term trim, 16 CAN Aux | 6.18.8 |
| Traction control, torque management, GP delays, boost pressure source | 6.17.8 |
| Cruise, modelled multi fuel, VANOS, closed loop fuel pump, knock control, exhaust pressure compensation | 6.16.15 |

## 6. 6.31.2 / 7.8.2 (29-04-26)

[help: ecu_firmware_version_information, pclink_version_information], PCLink 7.8.2.

- Added: support for G5 Voodoo Pro V2, with PCLink moving output pin allocations when a Voodoo Pro or G4X tune is
  loaded into it.
- Added: several minimum torque runtimes and `Overall Torque Request`; existing torque runtimes renamed as maximum
  torque values; more Driver Torque Request Table options, related settings and runtimes renamed.
- Changed: overrun fuel cut disabled when `Overall Torque Request` is greater than 0 Nm.
- Added: rev-matching in the GT86/BRZ vehicle CAN for automatics through `Transmission Minimum Torque Request`; sample
  tunes updated. More CAN DI inputs there: rear window demister, VSC, ABS.
- **ACTION** `Transmission Minimum Torque Request` added to the GM Transmission Control CAN mode; old method removed,
  CAN An and CAN DI allocations changed (section 3).
- Added: more Porsche vehicle CAN modes, existing ones renamed; more data in the Mini R56 mode.
- Added: 'CAN Vehicle Mode' option for `Cruise Control Switch Type`, taking buttons from certain vehicle modes;
  'Cancel' input for the euro cruise switch types.
- Added: gear selection `K` for the detection modes 'Analog Position Sensor', 'Auto Digital', 'Auto Analog', 'Auto
  Digital/Analog'.
- Added: Low Oil Pressure fault code from the Oil Pressure Switch function, with settings against false faults.
- Added: CAN TC max, min and average runtimes; Dyno runtimes writable by CAN.
- Added: engine braking setting for the Jatco 4 speed automatic mode; BMW S62 trigger mode.
- Firmware: improved GP H-Bridge when changing frequency and at power cycling.
- **ACTION** Fixed: Mitsubishi Colt trigger mode syncing in the wrong place at times (section 3).
- Firmware, fixed: Pre-Throttle Pressure pin label; fuel pump priming on Voodoo Neo when powered over USB before 12 V;
  injector test ignoring the "Inversed with pull-up" DI drive mode; gear display in the cluster of manual GT86/BRZ.
- PCLink: `Save All Log Files`; colour of the logging cross hair (`Logging Crosshair` theme item); new `.lcs` files
  for Mainline dyno and DYNOLYZE; TB48 plug-in sample tune; `Cruise Max Acceleration` and `Acceleration` in mph/s with
  mph units; CAN Test Calculator shows base units.
- PCLink, fixed: some Parameter Properties windows did not follow the display units.

## 7. 6.30.2 / 7.7.2 (8-12-25)

[help: ecu_firmware_version_information, pclink_version_information], PCLink 7.7.2.

- Added: Automatic Control for a range of 4 speed automatics, with new gear detection modes for it.
- Added: GM Global A CAN transmission control, to run such a gearbox in another vehicle.
- Added: normalised gear ratio value so that the Gear Ratio Table can hold real ratios; TC/Clutch Slip, target gear
  and max gear runtimes.
- Added: 'Nissan Patrol Y61 Gen 2' vehicle CAN mode; EVO GEMs serial mode.
- Added: Torque Reduction % Request runtime; the 350Z mode uses it instead of the Nm request.
- Added: external e-throttle on ADIO1 and 2 of Neo 4 and Neo 6; jackshaft DI pump types (Audi DAZA and others).
- Added: 'High Pressure' output unit for `Linear Cal` and `Cal Table`.
- Added: Pre-Throttle Pressure and Throttle Differential Pressure runtimes; pre-throttle pressure selectable as Fuel
  Load Source.
- Added: An Temp inputs with configurable pull-ups in the MAP source list.
- Added: save and load of PC logging setups; FZJ100 plug-in sample maps.
- Changed: maximum of GP Pressure 300,000 kPa.
- Firmware, changed: Neutral/Park status from the `Gear` runtime when its source is OFF; test modes for injection,
  ignition and DI pump forced off at power-up.
- Firmware: Subaru WRX 2015+ modes have an additional CAN DI for a different AC request on some cars.
- Firmware, fixed: first user CAN message was sent before the output states were determined; receiving signed user CAN
  values.
- PCLink: separate unit for DI and brake pressure. Fixed: search window showed all WiFi ECUs as Voodoo Pro.

## 8. 6.29.7 / 7.6.7 (16-10-25) and 6.29.6 / 7.6.6 (13-08-25)

[help: ecu_firmware_version_information, pclink_version_information]

- 6.29.7 / 7.6.7, firmware: math block parsing issue fixed. PCLink 7.6.7: new USB drivers.
- 6.29.6 / 7.6.6, firmware: GT86 plug-in USB issue fixed; keypad backlight no longer always controlled by the switched
  settings.
- PCLink 7.6.6: receives Haltech IC7 dash buttons. Fixed: double click on a pin mode did not open the function;
  changing a table axis between MAP and MGP behaved differently with imperial pressure units.

## 9. 6.29.5 / 7.6.5 (24-07-25)

[help: ecu_firmware_version_information, pclink_version_information], PCLink 7.6.5.

- Added: Voodoo Neo 4 and Neo 6 with ADIO, Ethernet connection and improved logging.
- **ACTION** Porsche CAN modes reorganised (section 3).
- Added: `=`, `Min(a,b)` and `Max(a,b)` in math blocks. The notes say `=` casts to int32 (so 1.2 = 1.9 would be
  true). The 7.8.2 math help says `=` now compares exact values and only older firmware cast; the version of that
  change is not given [help: math]. See [outputs-2.md](outputs-2.md).
- Added: Target Gear runtime for gearshift control; CE light output (CAN Aux 1) for the Subaru WRX CAN modes, renamed
  from 07-11 to 07-14.
- Added: DI pump type "Spill Valve - NO Old" for Bosch HDP2.5 pumps (BMW N73, Alfa JTS).
- Added: tyre pressure runtimes writable by CAN, TPMS in the GT86 mode; user CAN values up to 32 bit (before: 16 bit).
- Changed: most GPS runtimes writable by CAN and some visible on G4X. Latitude and longitude carry a multiplier of
  10^-7 in user CAN.
- Changed: internal H-bridge runtimes renamed, since they are not always Aux 9/10.
- Firmware, improved: brake pressure from vehicle modes needs `Brake Pressure Source` = CAN; Blink keypad backlight
  and colours; First Crank Prime; Voodoo Pro LEDs.
- **ACTION** Firmware, fixed: Mitsubishi EVO 10 offset was wrong by 360° (section 3).
- Firmware, fixed: e-throttle fault times below 1 s; Engine Speed ROC with the Subaru V1-6 trigger mode; negative
  gearshift fuel trims.
- PCLink: several log files open; default log names that sort by time; export in `.llgx` / `.llg5` for parts of a log;
  default export names; export settings kept for the session; real time clock tags in the download window (Neo 4 and
  6). GPS `Time Zone Offset` changed: set it again. Fixed: loading CAN Files into ECUs.

## 10. 6.28.1 / 7.5.1 (10-12-24)

[help: ecu_firmware_version_information, pclink_version_information], PCLink 7.5.7.

- Added: GP H-Bridge functions; Ignition 1 and Injection 1 pin status in the Trigger Scope; test setting for DI pump
  outputs; filter for Fuel Level; Daihatsu Hijet trigger mode; maximum time for the main shift part with Digital Input
  end shift mode.
- Firmware: Ethanol %, gear and shifter position in the Haltech IC7 mode. Fixed: accel enrichment decay in
  `Mass of Fuel` mode.
- PCLink: updater accepts unknown existing firmware. Fixed: cross hairs missing on boost gear tables.

## 11. 6.27.6 / 7.4.6 (10-09-24)

[help: ecu_firmware_version_information, pclink_version_information], PCLink 7.4.3.

- Added: Fiat/Alfa Extended ID vehicle mode, existing Fiat mode renamed and improved; two more analog gear selections;
  Haltech CAN broadcast for the IC-7 dash.
- Changed: wider range of the CLL ECT lockout.
- Firmware, improved: sync speed; BMW S52 and S54 trigger modes; Porsche CAN modes; paddle shift actuator speed; Honda
  K-Line.
- Firmware, fixed: internal lambda low voltage fault during cranking when lambda is set not to run while stalled; CAN
  Files on Voodoo Pro; Ethanol % of 20 % without input; An Volt 13 and 14 as digital inputs; idle voltage compensation
  applying the min clamp with the engine off; Aux status wrong with Test ON on a PWM output.
- PCLink: WRX11 USDM samples and help; `.lcs` files for IC-7 inputs and CANchecked TCCXX; faster parameter boxes.
  Fixed: An Volt 1 capped at about 2.6 V in the scope; GP Speed 1 units; CAN Aux 5 test visibility; Mixture Map
  highlight range not loaded.

## 12. 6.26.11 / 7.3.11 (23-05-24)

[help: ecu_firmware_version_information, pclink_version_information], PCLink 7.3.11.

- Added: Three Stage Sequential Injection; nitrous control on G4X Storm, Xtreme and Fury; Daihatsu KF-VE and Honda
  Insight trigger modes; CAN TC 9-12 and Lambda 9-12 runtimes.
- Added: Fuel Level and Ambient Temperature functions (both readable by OBD2), Brake Pressure function; pull-up
  resistor settings for GP Analogs; 'Raw Ohms' option for external pull-up settings.
- Added: 4 more CAN keypad table buttons; Link DI Driver CAN mode, runtimes and fault code; overrun fuel cut disable
  input and 3D table; actual pulse width of the secondary injectors; staged injection lockout statuses.
- Changed: CLL banks from 2 to 4. Long term trims work on banks 1 and 2 only; banks 3 and 4 only in wideband modes.
- Changed: DI fuel pressure up to 50,000 kPa (500 bar); gearshift compressor up to 6,500 kPa (65 bar).
- Changed: dead time minimum -1 ms, with a slight change in how `Min Effective Pulse Width` is applied; idle gear
  offset and idle up look at `In Driving Gear`.
- Firmware: PDM Keypad Function 16; V35/G35 wheel speeds in the 350Z mode; Rover K 14-3-13-2 sync; Porsche 987/997
  mode; processing efficiency.
- Firmware, fixed: GT86 AC request; ethanol sensor 0 % at key-on; primary/secondary ratio staging in the modelled
  modes; group staged injection; `Injection Per Cycle` breaking the RPM reading; multi fuel % not updating at zero
  RPM; CAN keypad button setup.
- PCLink: 'Press Enter after changing value' note in the Trigger Calibration window; CLL field in Quick Trim and AFR
  conversion fixed; BAP with 2 decimals; ECU search with the USB port option. Fixed: TPS input on LS cable throttle
  sample maps; ohm calibration tables in Japanese; divide by zero at log download.

## 13. 6.25.5 / 7.2.5 (30-11-23)

[help: ecu_firmware_version_information, pclink_version_information], PCLink 7.2.2.

- Added: WiFi for G5 Voodoo; separate DI rails for dual DI pumps, each with its own pressure sensor; e-throttle
  deadband for throttles sticky at idle; Blink keypad backlight colour by input; DSC and Transmission Torque Request
  runtimes.
- Added: Omni 4 bar calibration for Subaru STI (red): 30 kPa absolute = 0.6 V, 400 kPa absolute = 4.75 V; GP 3 Wire
  Solenoid.
- Changed: Trigger Scope shows range limit values above 58 V.
- Firmware: extra keypad enable message later in power-up; GT86 mode supports automatics.
- Firmware, fixed: Porsche 987/997 speed inputs; fuel cut in some staged modes; pre-crank prime; Virtual Tank
  resetting; CAN processing; CAN File.
- PCLink: GPS Plot; LS harness sample maps; Blink keypad firmware shown; better connection process and RacePad
  interface.

## 14. 6.24.370 / 7.1.370 (6-09-23)

[help: ecu_firmware_version_information, pclink_version_information], PCLink 7.1.21. First version for G5.

- Added, Voodoo Pro only: 'Direct Injection' and 'Direct/Port Injection' modes, DI pump control; internal GPS (for
  Voodoo Pro).
- Added, with those modes: separate primary and secondary injector timing (`Direct/Port Injection`); DI injector drive
  mode with inverted output for OE DI boxes.
- Added, fuel: staging mode 'Specified Flow Rate'; accel mode 'Mass of Fuel'; new fuel runtimes. Ignition and
  injection drive reallocation.
- Added, CAN: CAN Files with password and ECU lock; Porsche 987 and 997, Subaru 2015+, Toyota GT86, Fiat T-Jet, R56
  Mini modes; keypads Blink 3500 MT, Racepad, Grayhill 12 and 15; keypad reset inputs and labels; EFI Tech Xw4 lambda
  box.
- Added, control: e-throttle feed forward tables; nitrous; auto up-shift; fuel cut in anti-lag; four more GP outputs;
  two euro cruise switch types; 2D idle ignition target table.
- Added, lambda: CLL lockouts Max ECT, Min TPS, Min MAP; LTT disable input.
- Added, triggers: Jeep Cherokee 2005, Dodge Hellcat, Honda J32a2.
- Added, runtimes: active table of the RPM and MAP limits, Boost Target Error, Current Gear Ratio.
- Changed: math blocks 30 characters (before: 20); higher maximum for pressure error values and speed calibration; PDM
  runtimes writable by CAN.
- Firmware, changed: dual solenoid VVT full bleed in lockout; no cyclic idle limit at 0 RPM; Suzuki K6A sync.
- Firmware, fixed: Link 3 bar MAP calibration, 300 kPa at 4.75 V instead of 290, "correct your tune as required" (section 3); two
  table interpolation issues; reverse/neutral gear barrel margin; CAN transmit of CAN Aux 9 to 16 to the PDM; math
  block, GP output and keypad with some runtimes; math `mod` and `pow`; IC spray with statuses or without parameter;
  timers drifting apart; air and fuel per cylinder with the engine off; fuel per second.
- Fixed: CAN Analog 9-16 for several selections; Virtual Aux test; RS232 connection; torque runtimes as table axis.
- PCLink: imperial units for more pressures; heat map in compared tables; ECU data in scope files. Trigger offsets of
  the Nissan 360 opto sample maps changed (NS13, NS15, NGTR, NGTT). Fixed: tacho output of the NB1 sample map, speed
  input pull-ups of the WRX3-4 and ST185 sample maps.

## 15. Not documented

- Which entries concern only G4X or only G5, where the notes do not say so.
- What happens to settings on a downgrade.
- Any firmware after 6.31.2 / 7.8.2. Check for newer notes when the tuner's version is higher.
- PCLink 7.9: a knowledge base page says it ships injector characterisations [web: kb-first-start]. A 10-11-26 news
  item announces an upcoming update without a version number [web: new-pclink-features-nov-2026]; that it is 7.9 is
  [assumed]. Announced: more OEM CAN modes and transmission support (BMW, VW group, Fiat/Alfa/Maserati, RX-8), maximum
  torque tables with per-gear limits, injector data import; on G5 with 1 GB logging (not Voodoo Pro V1 or GT86) also
  CAN sniffing (LinkCAN) and knock audio over USB. None of this is in 7.8.2 notes: do not offer it for a 7.8.2 ECU.
- The version in which a renamed runtime got its new name, except where listed. Compare names by `DataId`, see
  [pclink-2.md](pclink-2.md).
- Versions between the listed ones (for example firmware 7.2.5 with PCLink software 7.2.3411 in a sample log) are not
  in the notes.

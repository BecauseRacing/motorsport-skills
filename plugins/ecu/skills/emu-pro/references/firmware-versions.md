# EMU PRO: firmware and client versions

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Version scheme and the files that carry it
- 2. Updating, downgrading and project conversion
- 3. Changelog, newest first
- 4. Flaws to look for

The project file header (`version`, `family`, `clientVersion`) is described in [project-file.md](project-file.md).
Page numbers in section 3 are the page of the entry heading in `changelog`; a long entry runs onto the next page.
Only changes that alter ECU behaviour, defaults, units, table shapes or file compatibility are kept.

## 1. Version scheme and the files that carry it

- Client and firmware carry the same number in most releases ("Client: 261.5, Firmware: 261.5"). The client
  may have extra patch numbers with the firmware unchanged: firmware 261.2 is byte-identical in clients 261.2,
  261.2.1 and 261.2.2 [pdf: changelog p2].
- Release labels used: experimental, beta, release candidate (RC), public release [pdf: changelog p1].
  Numbering is a series: 90 to 116, then 200 to 232, then 261. The jumps from 116 to 200 and from 232 to 261 are
  not explained in the sources.
  The changelog has no 261.4 entry although `project0_261_04.xml` exists [pdf: changelog p1].
- Definition files: `Xml/PRO/Project/project0_<ver>.xml`, `Log/log0_<ver>.xml`, `Units/units0_<ver>.xml`; 50 of
  each, the same names in all three folders [client: Xml/PRO/Project]. Names: 090 to 093, 095 to 099,
  100 to 104, 110 to 112, 115, 116, 200 to 205, 210 to 212, 214 to 217, 219 to 227, 230 to 232 and
  `261_00` to `261_05`. The last one is the current definition.
- Each definition starts with `<family value="N"/>`, then optionally `<help value=.../>`, `<bvt value=.../>`,
  `<build value=.../>` and a `<quotas>` block [def: family].

| `family` | Definition files | `help` value (help folder) |
| --- | --- | --- |
| 90 | 090 to 093 | none (folder 90) |
| 95 | 095 to 099 | none (folder 95) |
| 100 | 100 | none (folder 100) |
| 101 | 101 to 104, 110 to 112 | none (folder 101) |
| 115 | 115, 116 | none (folder 115) |
| 200 | 200 to 205, 210 to 222 | none (folder 200) |
| 223 | 223 to 225 | none (folder 223) |
| 226 | 226, 227 | 227 for the file 227 only (folder 227) |
| 230 | 230 to 232 | 227 |
| 261 | 261_00 to 261_05 | 261 |

- Help folders in `Resources/Help/Content/`: 90, 95, 100, 101, 115, 200, 223, 226, 227, 261, 262, each with 24
  subject files. A family without `<help>` uses the help folder of its own number [assumed from the folder
  names]. Folder 262 is referenced by no definition and its items are unfinished (`edited="0"`, placeholder
  text), so it is the next help set, not usable [client: Resources/Help/Content/262/logger.xml].
- `bvt` is 223 in 231, 232 and every 261 file; its meaning is not documented. `build` appears only from
  261_01 (8), 261_02 (3), 261_03 (4), 261_04 (2), 261_05 (1); its meaning is not documented. `buildVersion.xml`
  says `type` = `final` [client: Xml/PRO/buildVersion.xml].
- `<quotas>` in 261_05: `variableQuota` 5K768, `uberBufferQuota` 23K768, `uberBufferUserLimit` 11K240; 261_00
  has `uberBufferQuota` 23K512; 090 has 3K512 and 20K [def: family]. What the quota names bound is not
  documented; the memory report in Tools shows usage [pdf: guide p11].
- Names inside definitions change with versions. Anything carrying a name from an older family must be read
  with that family's definition file, not 261_05.
- `masters.xml`: `master` versions 102.0, 110.6, 116.2, 216.7, 225.7, 226.7, 261.5 [client: Xml/PRO/masters.xml].
  Its meaning is not documented; every listed version has a firmware image of the same name in the folder;
  `emupro_261_2.bin` is shipped too but is not listed.
- Firmware images in `Resources/Firmware/EMU_PRO/`: `emupro_102_0`, `110_6`, `116_2`, `216_7`, `225_7`, `226_7`,
  `261_2`, `261_5` (`.bin`), and `Resources/Firmware/EUSBtoCAN/EUSB2CAN_FW_v15.1.0.bin` for the USB to CAN
  interface [client: Resources/Firmware/EMU_PRO]. Only the file names are used here.
- Legacy firmware is kept in the client for compatibility: 216.6, 225.4 and 226.4 in March 2026, then 216.7,
  225.7, 226.7 in 261.2.2 [pdf: changelog p11] [pdf: changelog p2].
- Document versions: Software Guide 261.2.2; hardware manual "firmware 216.1 or later"; the USB logging how-to
  "216.1.1 or later"; merge how-to "230.5 or later"; base map how-to "261.2 or later" [pdf: guide p1]
  [pdf: manual p1] [pdf: howto-usblog p1] [pdf: howto-merge p1] [pdf: howto-basemaps p1].

## 2. Updating, downgrading and project conversion

- File / Update firmware... changes the internal software of a device [pdf: guide p8]. The menu was called
  "Upgrade firmware" and was renamed because downgrades are possible: client 212.0 lists the rename, the
  guide's revision table lists it under 216.0 [pdf: changelog p22] [pdf: guide p88].
- Firmware changes need the matching client. A client lists the firmware it offers (section 1). Which
  firmware the client picks automatically for a connected ECU is not documented.
- Backups: each firmware update stores a backup; "Make permanent" (F2) also writes the current settings to
  `MyDocuments/EMU_PRO/<DeviceName>/QuickSave` [pdf: guide p8]. With a password set, QuickSave files and
  update backups are encrypted [pdf: guide p92].
- Password protection needs firmware 100.0 or later [pdf: guide p90].
- Project conversion: the client converts projects on load or on firmware update, from the older definition to
  the newer. Documented conversions:
  - 96.0: Ignition Angle Base, Fuel Lambda target Base, Boost Target Base and DBW Accelerator translation become
    4D or scalar capable tables [pdf: changelog p43].
  - 96.0: secondary trigger "N-1" becomes "Longer than factor 200%" [pdf: changelog p43].
  - 100.0: analog sensors fed by custom voltage or value channels switch from raw to physical value
    [pdf: changelog p38].
  - 261.1: improved conversion of the Idle strategy when updating older projects [pdf: changelog p4].
  - Conversion bugs fixed later: updating from below 200 reset the Fuel Rail 2/3 Injection angle Base table to
    defaults (fixed in client 219.0) [pdf: changelog p19]; Sensors / Throttle Position 2 / Source was not set to
    Analog Input when converting from below 200 (fixed in client 215.0) [pdf: changelog p21].
- Not converted: no source says that a project from a newer family loads into an older client. Base maps record
  `requiresClient` (261.0 or 261.5) next to a firmware version that can be older: S54B32 and S65B40 ask for
  firmware 216.6 [maps: BMW S54B32] [maps: BMW S65B40]; Mini R56 N14 asks for 225.4 [maps: Mini R56 N14].
- Loading older projects offline (without an ECU) was broken in 261.0 and fixed in 261.0.1 [pdf: changelog p6].
- Imperial units are not supported by firmware below 102.0; the client then shows metric [pdf: guide p13].
- Upgrading from beta firmware 86.1 and earlier resets all settings; a saved project file is needed
  [pdf: changelog p48].
- Client features with a minimum firmware: APS tuner 81.0, DBW tuner 83.0 [pdf: guide p96] [pdf: guide p104];
  project comment and engine kill 261.1 [pdf: changelog p4].
- The base map loader programs firmware and settings of peripherals (GDI Driver 4.0, Gateway Lite 2.2) as well as the
  EMU PRO [pdf: howto-basemaps p4]; see [base-map.md](base-map.md).

## 3. Changelog, newest first

Dates are the entry dates. Entries marked F are firmware, C client.

**261.5 public, 2026-11-13** [pdf: changelog p1]
- F: virtual accelerator pedal for the GM 8L transmission. Fixed: activation channel of the custom frequency
  output; Camaro/Corvette CAN stream cruise control and idle RPM target received from the TCU.
- C: table copy/paste with exact precision; extra check against table memory overflow when loading a table file.
- Camaro and Corvette base maps v1.3 (idle and drivability).

**261.3 beta, 2026-10-01** [pdf: changelog p1]
- F: USB logger reliability; the logger resets USB communication when the drive stops responding after a
  communication drop; faster Project Tree operations and standard strategies. Injector presets added: Ford Mustang
  GT 2019 (0261500506), BMW S55 (0261500136). C: toolbar button toggles the Tune Display window [pdf: changelog p2].

**261.2.2 public, 2026-09-22** [pdf: changelog p2]
- Legacy 216.7, 225.7, 226.7: primary trigger decoder more noise resistant with the "Trigger Secondary Disable
  sync above engine RPM" option.
- C: logs with Fuel Volume cylinder 7 to 12 channels loaded wrongly; fixed.

**261.2.1 RC2, 2026-09-11, firmware 261.2** [pdf: changelog p2]
- F: EMU PRO-8 with EGTtoCAN now works on all 8 channels; Vehicle / Speed Limiter / Activation Custom Channel fixed.
- C: "Engine Cylinders cut" channel rate was not loaded from a project file (fixed); password-protected project
  could not be saved offline since client 261.0 (fixed); VE Tuner showed large negative numbers in the Proposed
  VE table in a rare case; Devices / Disconnect (Shift+Ctrl+D) and a "Save DBC File..." button in the CANbus Transmit
  Frame dialog added; the menu below Idle / Air flow / Enable vanished after a firmware update from an older version
  (introduced in client 261.2; fixed) [pdf: changelog p3].

**261.1 beta, 2026-08-26** [pdf: changelog p3]
- F new: TOLS sensor for oil level and oil temperature; DBW Target has separate Max rate tables for opening
  and closing (table shape change); extra Idle Air flow correction tables for coolant fans and air conditioning.
- F changed: VVT Switched and VVT Timing accept a wider "Activation / Engine oil temperature min"; Custom Outputs
  H-bridge PWM minimum frequency 10 Hz (was 16 Hz); Corvette C7/Camaro 6 stream gets engine hot and overheat
  temperature thresholds.
- F fixed: Overrun activated during ALS deactivation by the ALS button even when Overrun was disabled
  (introduced in 230.5 beta); air conditioning recovery delay and State channel overwrite; VW PQ35 boost
  pressure sent right. Seat Leon Cupra III (MQB) stream: air conditioning fan target, Sport and Cupra modes,
  start/stop button [pdf: changelog p3] [pdf: changelog p4].
- C: base maps can be downloaded from the web in the loader; Project Comment (up to 200 bytes in ECU memory,
  needs firmware 261.1); Engine kill (Devices / Kill Engine, Shift+Ctrl+K, needs firmware 261.1); Max Usable
  Temperature of Bosch NTC M12 in the sensor wizard 130 degC; alarm settings in imperial units fixed.

**261.0.1 beta, 2026-07-13, firmware 261.0** [pdf: changelog p5]
- F: individual error codes of the Engine check light can be enabled or disabled; Alternator minimum PID output
  may be negative (duty can go below the base value); Injector duty cycle protection has a reset method
  "release accelerator" and keeps monitoring after activation; VVT Switched minimum CLT threshold down to -40 degC;
  VW PQ35 cruise control state.
- C: Load base map (File / Load Base Map); older projects load offline again; VE Tuner follows VE table changes
  [pdf: changelog p5] [pdf: changelog p6].
- Base maps first listed: Camaro Gen6 LT1/LT4, Corvette C7 LT1/LT4, Mini R56 N14, Seat Leon III Cupra EA888 Gen 3,
  BMW B58TU Gen 2, B48B20A Gen 1, S54B32, S65B40. The EA888 map is not among the seven shipped files.

**232.0.1 beta, 2026-06-29, firmware 232.0** [pdf: changelog p6]
- F new: "Trigger Primary Sensor Pulse duration min [us]" ignores short interference pulses on the primary input;
  camshaft primary decoders CAM N-1, N-2, N-3 (missing teeth) and CAM N+1 (extra tooth) on Digital 1.
- F: the trigger system desynchronises and resynchronises when interference appears on the primary input.
- F idle: Activation has "closed loop margin above/below" around the RPM target; idle deactivates when RPM
  exceeds base target + ramp down offset + closed loop margin above; new states distinguish open and closed loop;
  "Highest torque angle" and "Correction limit" tables become Max, Target and Min; the afterstart delay keeps the
  Cranking air flow.
- F overrun: RPM threshold can be an offset relative to the idle target (before: absolute). Knock detection has
  minimum RPM and runtime. Short term trim and Knock action get custom activation conditions. Long term trim
  conditions split into general, acquisition and correction groups with new Acquisition state and Correction
  state channels; switching Long or Short term trim on or off no longer resets the fuel model; Short term trim
  State lost "Blocked: Recovery delay". Boost control override for Launch control and Rolling launch control.
- F channels renamed or removed: "Trigger Primary Unexpected missing tooth" became "Trigger Sync lost count";
  "Rejected spikes" became "Rejected pulses"; "Trigger Diagnostics Angle" and "Tooth" removed [pdf: changelog p8].
- F fixed: switch state no longer reinitialised when other switches change; "Engine / Cylinder / Cut" shows values under
  Automatic cylinder cut; EWG and Custom DC motor control inside the deadband for "With return spring"; initial value
  of the fuel pressure sensor analog filter [pdf: changelog p7]. F improved: neutral selection of 1-N-2 (motorcycle)
  paddle shift; RPM matching custom RPM target channel; Thermostat single output control; LIN version per device
  (experimental). OEM streams updated: VW PQ35, Seat Leon Cupra III, Corvette C7/Camaro 6 (boost, eLSD), Evo X
  coolant temperature offset [pdf: changelog p7] [pdf: changelog p8].
- F: Delayed Turn Off can be cancelled by switching ignition on again; Cranking strategy extended for planetary
  automatic and GM 8L gearboxes; oil level low switch has a maximum vehicle speed and debounce up to 3 s.
- C (232.0.1): Import part / Merge project no longer resets all channel log frequencies; DBW Tuner fixed for BMW S65
  CAN throttles [pdf: changelog p9].

**230.5.1 and 230.5 beta, 2026-04-10 and 2026-03-31** [pdf: changelog p9]
- F new: Subaru FA24DIT 36-2-3 decoder (use Gap detection "High compression ratio decoder" for cranking), Dodge
  Neon 16-2-2-4 decoder (check Primary / Sensor / Edge); CAN-controlled gearbox strategy (GM 8L, DSG alternative);
  Automatic cylinder cut method for RPM limiter, Launch control, Rolling launch control and RPM matching;
  CAN Switch Board / CAN I/O native support; Tank 2 fuel level, radiator coolant temperature, low oil level
  switch; Camaro SS VI and Corvette C7 CAN streams; low-pressure pump over CAN.
- F fixed: wrong cell filled in the Long term fuel trim table in specific conditions.
  F changed: Custom output X "Duty cycle Base" channels removed [pdf: changelog p10].
- F also new: paddle shift actuator recentering after a shift; circular operation for the Latching switch; Voltage Range
  mode for selected switches. F improved: coolant fan control extended to other sensors and thermostat support;
  low-pressure pump priming only below a fuel pressure threshold; EMU Black CAN stream on both buses at once;
  GPS and RPM sensors accept "Vehicle specific CAN stream" as source [pdf: changelog p10].
- C: Export / Import part of the project; Clear all DTC codes; Assigned inputs window lists SENT, CAN and LIN inputs;
  MAP-400 calibration corrected (230.5.1); custom channels no longer "undefined" in Graph Log and Custom Text Log;
  the unused "Trigger / Fast cut" category removed from the Smart Grid (230.5.1) [pdf: changelog p9] [pdf: changelog p11].

**226.4.1, 226.4 public, 2026-03-25 and 2026-02-06; 225.4 and 216.6 legacy** [pdf: changelog p11]
- F: primary trigger decoder more resistant to noise; fixed a rare short activation of the high-pressure pump
  output; USB interrupt handling fixed; 216.6 raises the maximum Custom output frequency to 8 kHz.
- Injector presets added: BMW B58 Gen 1 (0261500484), BMW N55 (0261500109), VW EA113 CDL (06F906036F).

**226.0 public, 2025-12-08** [pdf: changelog p13]
- F: Thermostat control, Oil pressure regulator, SENT option for position sensors; fuel film fixed when the
  firing order held more cylinders than the cylinder count; CO2 boost vent output.

**225.1 public 2025-11-10 and 225.0 beta 2025-11-03** [pdf: changelog p14]
- F 225.0: "Wait for synchronization" for high-pressure pump cranking (disabled: the pump runs asynchronously
  before synchronisation when the measured rail pressure is below the startup minimum); Mini R56 N14 PWM pump; BMW EKP E90; "Bore and stroke" mode for pump displacement; "Engine revolutions after
  delay" channel for the Cranking Fuel Volume correction table; the VE adder and lambda target adder corrections
  in VVT renamed; disabling Fuel compression compensation no longer interrupts pump Control; faster start
  with the "Signal level" secondary trigger (synchronises on odd or even phase).
- F 225.1: a rare ECU restart fixed; "CAN" option in Fuel Pump Output restored (lost in 225.0 beta).
- C 225.0: injector presets; logging presets export/import. C 225.1: table copy/paste to and from spreadsheets.

**222.0 beta, 2025-07-31** [pdf: changelog p15]
- F: selection of Fuel Rail 1 or 2 for cranking; gap detection options for high compression engines; init states
  for TPS, APS and DBW safety state; coolant and crankcase pressure sensors up to 10 bar (before 5 bar);
  Coolant fan vehicle speed max up to 500 km/h; switch latching modes renamed; EMU BLACK stream fuel consumption.

**220.1 beta, 2025-05-29** [pdf: changelog p16]
- F: cylinder head and wastegate temperature sensors; "Signal level" secondary trigger for BMW N52; Nitrous gets
  separate fuel and ignition delays, PWM jet control, ramps and re-activation delay; Overrun gets cylinder cut,
  DBW target override and activation delay; "Cranking start delay" is a table now; position sensors of DC and
  stepper motors can read below 0 and above 100 percent; H-bridge PWM wrong duty for one cycle on direction
  change fixed; PULS source for Oil temperature restored (broken since 212.0).

**219.0 beta, 2025-04-18** [pdf: changelog p17]
- F: GM 4L60E and 4L80E planetary gearboxes; Custom stepper closed loop; Renault 5 2*(22-2) primary trigger;
  fixed ignition at high RPM and long dwell on rotary engines; "Trigger Ignition Intervention" counted every
  trailing spark; fuel film stays on with staged injection when the first rail is off.
- C: Fuel Rail 2/3 Injection angle Base reset to defaults when updating from below 200 (fixed) [pdf: changelog p19].

**217.0.1 experimental, 2025-02-17** [pdf: changelog p19]: VVT dual solenoid VANOS "Duty cycle deadband"; BMW S55/N55
pump position sensor.

**216.1 public, 2025-02-27** [pdf: changelog p19]: fixed random log corruption on USB flash logging of some units.
**216.0.1 public 2025-01-23**, client only [pdf: changelog p20]: GDI support is public and fully functional since 216.0.
**216.0.2 beta 2025-02-07**, client only [pdf: changelog p19]: CANX and DBC compound/multiplexed streams
and DBC units; VE Tuner with external lambda controllers.

**216.0 public, 2025-01-16 (215.0 RC1, 2025-01-10)** [pdf: changelog p20]
- F: default Ignition Latency 40 us for new projects (and the Ignition Latency unit typo corrected); Air
  conditioning pressure sensor range 5000 kPa g; Audi Valvelift sets the initial position after start; gearbox
  speed sensors (broken since 212.0), Cranking build pressure minimum (broken since 215.0) and absolute DSG
  torque (PQ35, broken since 212.0) fixed.
- F 215.0: Boost EWG "Diagnostics Position Target Override"; over-max and over-margin pressure protection for GDI
  pumps; high-pressure pump output protected against more than 300 ms power; Short term trim accepts negative
  coolant minimum; max length behaviour for GDI injection adjustable; Fuel Volume Bank 1 and Bank 2 channels;
  "Fuel Volume" now the average of all cylinders; the USB corruption introduced in 212 fixed.
- C 215.0: pressure values of old logs (firmware below 200) shown right for Baro, Pre-throttle, Exhaust and Wastegate
  dome sensors [pdf: changelog p21].

**214.0 beta, 2024-12-30** [pdf: changelog p22]
- F: High pressure pump configuration simplified: Delivery angle characteristics, PID, Control correction,
  Control adder and Fuel correction compensation target fuel volume offset are common to Pump 1 and Pump 2;
  for "Delivery when unpowered" pumps the Hold angle is now the Margin angle.

**212.0 beta, 2024-12-20** [pdf: changelog p22]
- F: direct injection with the GDI Driver; SENT over CAN (TPS, APS, pressure sensors except MAP, temperature
  sensors); Ignition Latency (added here [pdf: changelog p23]; 40 us default for new projects since 216.0
  [pdf: changelog p20]); Audi Valve Lift; LIN alternator for Suzuki Jimny IV; MAF over frequency input;
  Injector Pulse Width Effective channel (used by Short Pulse Adder); more accurate Dead time table; more accurate
  Baro, Pre-throttle, Exhaust and Wastegate dome pressure; TPS Main max range 110 percent; Injection angle per
  rail; Automatic mode for Staged injection; Fuel volume min parameter.

**116.2 beta 2024-11-29 and 116.2.1 public 2024-12-17** [pdf: changelog p24]
- F: Lamborghini Gallardo 36-1-1-1-1; user element memory +10 percent; max Boost pressure target 10 bar; GPS speed
  channel; Custom DC motor duty channel minimum -100 (was 0); H-bridge reinitialisation no longer causes a watchdog
  reset (second fix after 115.2). C 116.2.1: project memory corruption when moving or deleting user elements.

**115.2 and 115.0 experimental, 2024-10** [pdf: changelog p25]
- F 115.0: H-bridge current limit now works (earlier versions always used 6.6 A); CO2 dome boost control; Toyota
  A340 planetary; Gear selector moves from Switches to Drivetrain, new positions; two synced H-bridges for EWG and
  Custom DC motor; Knock detection integrator time constant fixed or table; VIN over OBD2; gearbox speed and
  line pressure sensors; oil level sensor; PULS sensor; GPS and GPStoCAN; ECU Delayed turn off; Project Tree
  Timers; injector duty cycle fixed for rotary and 2-stroke; Idle air flow corrections below 0; turboshaft speed
  right when CPU load exceeds 100 percent [pdf: changelog p26].
- F 115.2: synced H-bridges initialisation no longer causes a watchdog reset; trailing spark angle precision for
  Porsche 129/132 and BMW 116.

**112.0 and 111.0 experimental, 2024-08 and 2024-07** [pdf: changelog p27] [pdf: changelog p28]
- 111.0: keyboards 6x1 and 5x3MT; 200 custom x8 user channels (was 100); per-cylinder fuel/ignition trims as scalar
  or 2D/3D/4D maps; Short term trim PID gains became tables on exhaust flow; triggers Audi 135, BMW E30 M3 116,
  Porsche 129 and 132.

**110.6 public 2024-07-24, 110.5 RC2, 110.3 RC1** [pdf: changelog p28]
- F: Short pulse adder (broken since 103.0) and Dead time tables axis for Rail 2 and 3; Low oil pressure protection
  state after "Blocked: engine runtime low" and with a low pressure switch; the trigger system no longer detects
  an engine stop at the start of cranking with a small nominal teeth count (for example 2); prime pulse with
  "On first trigger signal"; DBW Spring force duty cycle base channel.

**110.0 beta, 2024-04-30** [pdf: changelog p30]
- F changed: primary trigger decoder "36-2-1: Mitsubishi EvoX" was changed; before 110.0 the spark was retarded
  by 10 degrees on two cylinders; after updating re-check the base Ignition Angle table and per-cylinder
  ignition corrections.
- F new: Rolling Launch Control, Cruise Control, Ignition custom correction table, decoders Mitsubishi 3A92
  (36-2-1-1) and 2*(30-2); Nitrous negative fuel correction; Launch control ignition can be disabled; Fuel volume
  right during fuel cut. C: log from a different firmware configuration no longer crashes [pdf: changelog p31].

**103.1, 103.0 experimental, 2024-03** [pdf: changelog p31]
- 103.0: second Volumetric efficiency table for independent bank tuning (VE Tuner handles two tables); closed loop
  fuel pump; Accelerator sensor sources digital input, custom value or voltage; Custom DC motor; EWG with
  return spring; Custom outputs F to J; Coolant temperature range up to 250 degC; Lambda target range up to 6.0.
- 103.1: values for Project Tree Keyboard Buttons and Logical Functions were assigned swapped; fixed.

**102.0 public 2024-03-06, RC1 2024-02-01** [pdf: changelog p32]
- F (RC1): Cranking fuel volume correction range 0 to 250 percent became 0 to 2000 percent [pdf: changelog p33];
  default axes of Cranking Volumetric efficiency and Boost control pressure base became "Sensors Throttle 1
  position"; corrected Idle Air flow Stepper motor Steps channel. C: imperial units (firmware 102.0 and newer);
  Table Editor Save File and Load File; VE Tuner redesign as a panel [pdf: changelog p33].

**101.1, 101.0 experimental, 2023-10 and 2023-11** [pdf: changelog p34]
- F: boost target by turbospeed; Anti-lag fresh air valve; default axis of Cranking VE changed; Gearbox restore rate
  defaults changed; many DSG and Shiftec fixes. C: CANbus Receive Channel Factor accepts seven decimals.

**100.0 experimental, 2023-09-11 (100.0.3 2023-09-15)** [pdf: changelog p36]
- F new: password protection; stepper motor idle; sensors Pre-throttle, Pre/Post intercooler temperature, Exhaust
  manifold pressure, front and rear brake pressure, Turboshaft speed, Wastegate position, external lambda controller
  with custom channels; Boost State channel and Manifold pressure max; Overboost protection soft fuel cut.
- F changed: analog sensors fed by custom channels use the physical value instead of the raw value; projects are
  converted when loaded or when the firmware is updated (client 100.0.3 fixes the conversion) [pdf: changelog p38].
  Error states of Flex Fuel diagnostics and the starter relay autostart state now have values below zero.

**99.3 public 2023-09-05 and RC 99.0 to 99.2, 2023-07 to 2023-08** [pdf: changelog p38]
- 99.3 equals RC5. Fixed dwell during spark cut at high RPM with long base dwell; ignition intervention on outputs
  11 and 12 [pdf: changelog p39]. 99.0 changed: DBW tracking error fires only when the DBW Target is lower than the
  throttle position; fixes in ALS with Overrun, Short term trim Lambda Target for Lambda Delay above 980 ms,
  Traction control integrator reset, RPM limiter DBW Target during hard fuel cut [pdf: changelog p40].

**98.0 to 98.2 experimental, 2023-06** [pdf: changelog p41]
- New: manual gearbox torque reduction and blip; boost EWG on the built-in H-bridges; CANbus Keyboards.
  Changed: log file format V24 (Data Master 2023.4 needed); Trigger Sync state "Fully synced" renamed "Synced"
  [pdf: changelog p42]. 98.1: Short term trim reset to 0 percent after a block (issue from 96.0). 98.2: Short term
  trim Lambda Target delayed by Lambda Delay.

**96.0, 96.1 experimental, 2023-05** [pdf: changelog p42]
- New: 4D and scalar tables (converted tables listed in section 2); Lambda target correction; Lambda guard; Injector
  duty cycle protection; negative Short pulse adder allowed; Wasted Spark with a secondary trigger fuels in full
  sequence. Changed: Fuel correction ramping removed; secondary trigger N-1 uses the EMU BLACK minimal factor 150
  percent (projects converted to "Longer than factor 200%"); Scope TDC/fuel/knock for Wasted Spark.

**93.0 to 90.3, 2023-02 to 2023-04** [pdf: changelog p44]
- 93.0: all outputs are deactivated at the beginning of the shutdown procedure; Ignition lock with Idle.
  91.0: Cranking safety conditions moved from DSG and Starter output to the Cranking strategy; Engine RPM is right
  in the trigger state "Searching" (no RPM spikes in cranking); Idle is blocked while a gear shift blip is active;
  client stores logging frequencies of custom elements in the project and raises the internal log format to V23
  [pdf: changelog p47] [pdf: changelog p48]. 91.1: client limits to EMU PRO-8 hardware, File / Change target
  device; project selection at start-up. 90.3 public 2023-02-24: the oldest entry [pdf: changelog p48].

## 4. Flaws to look for

- Settings from a project of family 200 or older opened against the 261 definition: the names, table shapes
  and option numbers differ; use the matching `project0_<ver>.xml` [client: Xml/PRO/Project].
- Mitsubishi EvoX 36-2-1 trigger tune made before 110.0 and never rechecked: the ignition table holds the old
  10 degree retard on two cylinders [pdf: changelog p30].
- Analog sensors fed by custom channels with raw-value calibration in a project older than 100.0 and loaded by
  hand without conversion [pdf: changelog p38].
- Cranking fuel volume correction above 250 percent in a project that runs below firmware 102.0 [pdf: changelog p33].
- Per-channel log rates all at default after Import part or Merge project in a client older than 232.0.1 [pdf: changelog p9].
- A log opened with Data Master older than 2023.4 for firmware 98.0 or later [pdf: changelog p42].
- A PRO-8 base map (manifest `variants="8"`) put on a PRO-16 or the reverse [maps: Mini R56 N14]; what the
  client does with that is not documented. The B48B20A and B58TU manifests say `variants="8"` while the project inside
  says `variant="16"` [maps: BMW B48B20A] [maps: BMW B58TU].
- Idle target with closed-loop margins from 232.0 expected in a 226 project: the parameters do not exist there
  [pdf: changelog p6].
- A project whose `family` is newer than the firmware on the ECU: what the client does is not documented. The shipped
  maps go the other way: the B48B20A project is family 0.230 (version 0.232) while its manifest names firmware 261.0;
  S54B32 is family 0.200 and names 216.6 [maps: BMW B48B20A] [maps: BMW S54B32].

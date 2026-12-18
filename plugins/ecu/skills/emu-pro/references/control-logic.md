# EMU PRO: control logic and the project life cycle

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- 1. What the vendor documents about order
- 2. Connecting the client
- 3. Online edits, Make permanent, restart
- 4. Data the ECU changes by itself
- 5. Connecting to an ECU that holds another project
- 6. Firmware update and project conversion
- 7. Password protection
- 8. Import, merge, part files and base maps
- 9. Engine state, sync state and the reason channels
- 10. Fuel: what is documented about the order
- 11. Ignition: source, corrections, limits
- 12. Strategy switches and hidden settings
- 13. Project Tree: user tables, numbers, logic, user channels
- 14. Client tools and panels
- 15. Flaws to look for

How the ECU and the EMU PRO Client behave as a system: how a change reaches the ECU and its
flash, what survives a firmware change, and in which order the ECU builds fuel and spark as far as
the vendor says. File formats and raw values are in [project-file.md](project-file.md).

## 1. What the vendor documents about order

- The ignition path is drawn in one help schematic (section 11) [help: ignition#angle].
- The fuel path has no schematic and no formula. What exists: the meaning of the main channels and
  the bit lists of the correction and cut source channels (section 10).
- Project Tree elements run every 2 ms in the order they are listed (section 13) [pdf: guide p56].
- Several cuts and corrections can be active together: their source channels are bit fields
  [enum: eFuelCorrectionSource, eFuelCutSource, eIgnitionCorrectionSource].

Not documented, so not stated here as fact: task rates of the main strategies, the order in which
fuel percentages are combined (multiplied or added), how two active cylinder-cut requests are
arbitrated, and how long the client waits before it writes a changed cell.

## 2. Connecting the client

- The PC talks to the ECU over CAN1 through a USB to CAN interface: Ecumaster USBtoCAN, Peak
  PCAN-USB or Kvaser [pdf: manual p4, p9] [pdf: guide p15]. CAN1 runs at a fixed 1 Mbps and has no
  internal termination; CAN2 is 1 Mbps, 500 kbps (default), 250 or 125 kbps with switchable
  termination [pdf: manual p4].
- CAN1 IDs 0x012-0x017 are reserved for the EMU PRO Client and 0x032-0x035 for the Light Client,
  fixed, not configurable [pdf: guide p51]. A user frame on them would share IDs with the tuning
  link [assumed consequence].
- Bench minimum: power B8 or B14, ground A11, A17, A19, B19 or C30, +12V switched B15, CAN1 H A31, L A32, 120 ohm termination
  if needed [pdf: manual p8].
- Status bar: connection `DISCONNECTED`, `CONNECTED`, `MAKE PERMANENT`, `OFFLINE`; trigger sync;
  engine state; adapter type; CAN1 status (seen from the PC) and CAN2 status; USB logger state and
  grade A to F; board temperature; firmware version; device type; used resources [pdf: guide p15].
- CAN status meanings for the Ecumaster adapter: `ack` = adapter alone on the bus, a broken or
  swapped CANH/CANL; `bitrec` = no terminator; `bitdom` = CANH and CANL shorted; `stuff`/`form` =
  devices at different bit rates; `bit` = two devices sending the same ID with different data [pdf: guide p16].
- Several ECUs on one bus: Devices / Set device #1, #2 (Ctrl+Shift+1, 2) or the Device selector.
  After a switch the client synchronises PC and device [pdf: guide p9-p10].
- Without an ECU the client first asks for EMU PRO 8 or 16; File / Change target device changes it
  offline [pdf: guide p7-p8].

## 3. Online edits, Make permanent, restart

| Action | What it does | Source |
| --- | --- | --- |
| Edit in Smart Grid or a table while connected | Sent at once to the ECU and used there, but stored in a volatile copy of the project; Make permanent is needed to keep it after the PC is disconnected. That it is lost at power-off is [assumed] | [pdf: guide p20] |
| File / Make permanent (F2) | Writes the project to the ECU flash and saves a file to `MyDocuments / EMU_PRO / DeviceName / QuickSave`. The status shows `MAKE PERMANENT` until the device has finished [pdf: changelog p29]; optional buzzer (`ecu/enableBuzzerOnMakePermanent`) | [pdf: guide p8] [help: ecu#enableBuzzerOnMakePermanent] |
| Devices / Restart project in the EMU PRO (F5) | Sends the whole project and re-initialises all strategies; the guide likens it to saving the project to a file and loading it back. Whether it also writes flash is not documented | [pdf: guide p10, p82] |
| Devices / Reboot device (Ctrl+Shift+R) | Resets the ECU | [pdf: guide p10] |
| Devices / Kill engine (Ctrl+Shift+K) | Stops the engine by disabling ignition and fuel; needs firmware 261.1 | [pdf: guide p10] [pdf: changelog p4] |
| Devices / Disconnect (Shift+Ctrl+D) | Stops communication until Reconnect (Ctrl+Shift+B); added in client 261.2.1 | [pdf: guide p10] [pdf: changelog p3] |
| File / Restore to defaults | Sets the device to defaults, deletes all settings | [pdf: guide p8] |
| File / Save project (Ctrl+S) | Writes the `.emupro` file on the PC only | [pdf: guide p8] |
| Edit / Undo (Ctrl+Z), Show undo list | Undo history of the session | [pdf: guide p8-p9] |

- Many settings carry `initMask` (subsystem names from `eInitMask`: `trigger`, `engine`, `fuel`,
  `knock`, `output`, `analogs`, `boost`, `dbw`, `vvt`...) [enum: eInitMask]. For example the
  cylinder count has `trigger|engine|knock|fuel` [def: engine/cylindersCount], the injector type
  `trigger|output` [def: fuel/rail1/injSetup/type]. The vendor does not say what the client or
  firmware does with it. The changelog shows that setting changes do re-initialise parts of the
  firmware (firmware 232.0 stopped re-initialising a switch's state when another switch's settings
  change) [pdf: changelog p7]; that a change to an `initMask` setting re-initialises the
  listed subsystems, and that a `trigger` one may drop sync with the engine running, is [assumed].
  Restart project (F5) is the documented way to re-initialise everything.
- The Help panel follows the item selected in the Smart Grid [pdf: guide p21-p22].
- A project saved on the PC and the flash of the ECU are separate copies. Of the editing commands
  only Make permanent is documented to write the flash, and only Save project writes the file.

## 4. Data the ECU changes by itself

These live in ECU memory and can differ from any saved file:

- Long term fuel trim table: corrected and saved to permanent memory while the engine runs. It is
  the size of the VE table and opens only as its own panel (F9, search "Long term trim") [help: fuel#fuel].
- Meters: odometer, engine warm-up cycles, engine hours, engine hours at load (Tools / Set meters,
  Zero all) [pdf: guide p14] [help: ecu#meters].
- Real-time clock (Devices / Set Real Time Clock), used for log file names [pdf: guide p10, p140].
- Project comment, up to 200 bytes, stored in the ECU calibration memory; firmware 261.1 or later;
  inactive for projects older than 261.0 [pdf: changelog p4] [pdf: guide p75].
- `ecu/meters/memoryWriteCount` counts flash writes (Meters / Diagnostics) [def: ecu/meters/memoryWriteCount].
- VIN (Devices / Set vehicle VIN), needed for OBD [pdf: guide p10].
- Tools / Clear all DTC codes clears all stored DTCs, including those in factory modules on the CAN bus. Such
  codes may appear when CAN communication with the ECU is briefly interrupted, for example while the client
  loads a project or firmware [pdf: guide p11].

## 5. Connecting to an ECU that holds another project

- The guide says only that data is "automatically synchronized" when the client switches to a
  device [pdf: guide p9]. Whether the client reads the ECU project into the PC, offers a choice, or
  compares the two is not documented.
- Load the file you trust and use Restart project (F5) to send it whole, or connect first and save
  what the ECU holds to a new file before changing anything [assumed workflow].
- A password-locked ECU opens a dialog instead (section 7) [pdf: howto-password p3-p4].
- Loading a base map in Connected mode replaces the project in the ECU [pdf: guide p164].
- Settings that differ between the file and the ECU after a session: long term trim and meters
  (section 4), and any change not made permanent.

## 6. Firmware update and project conversion

- File / Update firmware. The menu was renamed from "Upgrade" because downgrades are also possible
  [pdf: guide p8] [pdf: changelog p24].
- The client ships firmware images 102.0, 110.6, 116.2, 216.7, 225.7, 226.7, 261.2, 261.5
  [client: Resources/Firmware/EMU_PRO] and 50 project definitions from 090 to 261.05 (not every
  number in between) [client: Xml/PRO/Project].
- Backups made during a firmware update are project files; with a password they are encrypted
  [pdf: howto-password p2].
- Conversions the changelog names ("done automatically when loading old project or upgrading the
  firmware" [pdf: changelog p38]):
  - 96.0: 4D and scalar tables introduced; Ignition Angle Base, Fuel Lambda target Base, Boost
    Target Base and DBW Accelerator translation are converted automatically; secondary trigger
    "N-1" converts to "Longer than factor 200%" [pdf: changelog p43].
  - 100.0: sensors fed from custom voltage or value channels use physical, not raw, values; the
    conversion was fixed in 100.0.3 [pdf: changelog p38, p36].
  - Client 215.0: projects older than 200.0 get "Sensors / Throttle Position 2 / Source" set to
    "Analog Input" [pdf: changelog p21].
  - Client 261.1: improved conversion of the idle strategy [pdf: changelog p4].
  - Beta firmware 86.1 and earlier: all settings reset on update; the tune had to be saved as a
    file with the old client first [pdf: changelog p48].
- Offline loading of older projects was broken in client 261.0, fixed in 261.0.1 [pdf: changelog p6].
- Logs from a different firmware or client version could crash older clients; fixed in 91.0 and
  110.0 [pdf: changelog p48, p31].
- Paramlists keep `removed-item` entries for options that no longer exist [client: Xml/PRO/Project/project0_261_05.xml].
  After a conversion, read every drop-down again with the new definition: an id or option can
  change between versions.
- Base maps carry the firmware they were made for and program it in Connected mode; only the
  devices you tick are updated [pdf: guide p165].

## 7. Password protection

- Needs firmware 100.0 or later (the how-to says client 100.0 or later). Set in All Settings:
  ECU / Security / Password [pdf: howto-password p1-p3].
- From then on every project file saved to disk is encrypted, including QuickSave files and
  firmware update backups; a password is needed to open them [pdf: howto-password p2, p4].
- On connect to a locked ECU the client offers: Upload encrypted project to device (no password
  needed, but the file's password must match the ECU's), Get full access by entering password, Set
  real time clock, Erase password and overwrite data [pdf: howto-password p4].
- Factory reset without the password is possible and erases the calibration. The vendor states
  there is no backdoor [pdf: howto-password p4].
- Other fields in `ecu/security`: `copyrights`, `contactInfo` [help: ecu#security/copyrights].
- Saving a password-protected project offline failed from client 261.0, fixed in 261.2.1 [pdf: changelog p3].
- Consequence for this skill: the scripts cannot read an encrypted project. Ask for an
  unlocked export.

## 8. Import, merge, part files and base maps

- File / Import part/Merge project (Ctrl+M) takes items from another `.emupro` or a `.emupropart`:
  parameters, tables, input and output configuration, logging rates, CAN frames, keyboards,
  timers, numbers, logical functions, groups [pdf: howto-merge p2].
- The dialog shows the incoming items and resources; pins already used in the base project are red.
  On a conflict you either override (the base project loses that pin) or skip (assign by hand)
  [pdf: howto-merge p4].
- A Project Tree name clash renames the incoming element with "2" appended [pdf: howto-merge p4].
- Before client 232.0.1 an import reset the log rates of all channels [pdf: changelog p9].
- File / Export part (Ctrl+Shift+E) writes the selected items to `.emupropart` [pdf: howto-merge p8].
- Load base map (Ctrl+Shift+L): Connected mode programs project and firmware into the ECU and the
  selected peripherals (GDI Driver, Gateway Lite); Offline mode only opens the project. Kits ask
  for variant options that add part files [pdf: guide p164-p165] [maps: Camaro Gen6 LT1 LT4].
  Afterwards check Tools / Assigned outputs and Assigned inputs against the wiring [pdf: guide p167].
- Logging presets import only rates; other items stay [pdf: guide p74].

## 9. Engine state, sync state and the reason channels

| Channel | Enum | Values |
| --- | --- | --- |
| `engine/state` | eEngineState | 0 `Inactive`, 1 `Cranking`, 2 `Running` |
| `trigger/syncState` | eSyncState | 0 `No sync`, 1 `Skipping time`, 2 `Skipping impulses`, 3 `Searching`, 4 `Primary synced`, 5 `Synced` |
| `engine/rpmLimiter/state` | eRpmLimiterState | 0 `Inactive`, 1 `Active - base table target source`, 2 `Active - injector DC protection target source`, 3 `Active hard limit`, 4 `Restore` |
| `ignition/angle/source` | eIgnitionAngleSource | 0 `Ignition table`, 1 `Overrun`, 2 `Idle`, 3 `Cranking`, 4 `Anti-lag`, 5 `Launch control`, 6 `Ignition lock` |
| `engine/cylinderCutSource` | eCylindersCutSource | 0 `None`, 1 `Down-shift RPM matching`, 2 `Gear shift`, 3 `Traction control`, 4 `Pit limiter`, 5 `Launch control`, 6 `Anti-lag`, 7 `Max speed limiter`, 8 `Cranking`, 9 `RPM limiter`, 10 `Overboost protection`, 11 `Rolling launch control`, 12 `Injector duty cycle high`, 13 `Overrun` |

[enum: eEngineState, eSyncState, eRpmLimiterState, eIgnitionAngleSource, eCylindersCutSource]

The guide's status bar lists the last sync state as "Fully synced" [pdf: guide p15]; the enum
text is `Synced`. The cylinder cut source holds one value at a time; the bit fields below can
show several:

- `fuel/corrections/source` (eFuelCorrectionSource, bits): 0 `Prime pulse`, 1 `Cranking`,
  2 `Afterstart`, 3 `Warmup`, 4 `Overrun`, 5 `Short term trim`, 6 `Long term trim`, 7 `Ethanol content`,
  8 `Knock detection`, 9 `Launch control`, 10 `Anti-lag`, 11 `Nitrous`, 12 `Nitrous adder`,
  13 `Custom`, 14 `Rolling launch control`, 15 `Direct injection too long` [enum: eFuelCorrectionSource].
- `fuel/cutSource` (eFuelCutSource, bits): 0 `Cranking`, 1 `Overrun`, 2 `Hard RPM limit`,
  3 `Boost limit`, 4 `DBW safety check`, 5 `Stop engine switch`, 6 `Oil pressure protection`,
  7 `Lambda guard`, 8 `High pressure fuel pump cranking`, 9 `High pressure fuel pump diagnostics`,
  10 `Delayed turn off` [enum: eFuelCutSource].
- `fuel/lambdaTarget/correctionsSource` (bits): 0 `VVT switched`, 1 `Nitrous limit`,
  2 `Coolant temperature`, 3 `Intake charge temperature`, 4 `Exhaust gas temperature`, 5 `Custom`,
  6 `Minimum` [enum: eLambdaTargetCorrectionSource].
- `ignition/corrections/source` (bits): 0 `Ramping`, 1 `Coolant temperature`, 2 `Intake charge
  temperature`, 3 `Knock detection`, 4 `Nitrous`, 5 `Traction control`, 6 `Pit limiter`, 7 `Max Speed
  limiter`, 8 `Gear shift`, 9 `Down-shift RPM matching`, 10 `RPM limit`, 11 `VVT switched`,
  12 `Custom`, 13 `Rolling launch Control` [enum: eIgnitionCorrectionSource].
- `engine/checkLightSource` shows only the first active source of its list [help: engine#checkLightSource].

Cranking to running: the engine counts as running above `cranking/engineRpmMax` (u8, divider 0.1,
default 50 = 500 rpm; 0 to 2000 rpm) [def: cranking/engineRpmMax] [help: cranking#engineRpmMax]. While cranking,
the cranking VE table replaces the engine VE, the cranking lambda target overrides the fuel lambda
target, and the cranking ignition angle is used
[help: cranking#volumetricEff, cranking#lambdaTarget, cranking#ignitionAngle].
Fuel is injected only after `startDelay` [help: cranking#startDelay]. Subject detail: the
cranking and idle references of this skill.

## 10. Fuel: what is documented about the order

- Air mass per cylinder per cycle (`engine/intakeAirMass`, mg) comes from speed density, or from
  the MAF when the efficiency load type is `Air mass / Standard mass` [help: engine#intakeAirMass].
- `engine/volumetricEff` is the final VE after all overrides and corrections, the average of two
  banks when bank 2 is used [help: engine#volumetricEff]. Bank 2 correction mode: Bank 2 = Bank 1
  value x (1 + correction) [help: engine#volumetricEff/bank2Mode].
- `fuel/lambdaTarget` is the final target after corrections; with VE, fuel and injector settings it
  sets the pulse width [help: fuel#lambdaTarget]. The `Minimum` table appears as a lambda target
  correction source [enum: eLambdaTargetCorrectionSource]; how it limits is not documented.
- `fuel/volume` (uL per cylinder per cycle) is before per-cylinder corrections [help: fuel#volume].
  The per-cylinder trims (`fuel/corrections/cylinder1`..., s12, %, divider 10, -100.0 to 200.0)
  therefore act after it [def: fuel/corrections/cylinder1].
- Pulse width = effective time + injector dead time [help: fuel#rail1/Pulsewidth]. Dead time is a
  table over battery voltage and differential pressure, short pulse adder over effective pulse
  width [def: fuel/rail1/injSetup/deadTime, fuel/rail1/injSetup/shortPulseAdder].
- Percentage corrections (`afterStart`, `warmup`, `ethanolContent`, `custom`, all % with divider 1)
  and the trims are listed in `fuel/corrections/source`; their combination rule (added or
  multiplied) is not documented [def: fuel/corrections].
- Short term trim corrects towards the lambda target; long term trim accumulates part of it into a
  VE-sized table [help: fuel#fuel]. Clear or apply long term trim before collecting VE Tuner data
  [pdf: guide p129].

Fuel subject detail is in the fuel reference of this skill.

## 11. Ignition: source, corrections, limits

From the help schematic [help: ignition#angle] [client: Resources/Help/Content/Images/ignition/Ignition_schematic.png]:

1. A source is chosen. Launch control, Anti-lag, Cranking, Idle and Overrun each supply their own
   angle and replace the table path while active. `ignition/angle/source` names the winner [enum: eIgnitionAngleSource].
2. Table path: `ignition/angle/base` plus the sum of corrections: coolant temperature, intake charge
   temperature, down-shift RPM matching, pit limiter, traction control, gear shift, custom.
   `ignition/corrections/angle` is that sum [help: ignition#corrections/angle]. The source enum
   also lists Nitrous, Max Speed limiter, RPM limit and VVT switched, which the schematic does not
   draw; where they enter is not documented [enum: eIgnitionCorrectionSource].
3. Ramping is applied to the selected angle; the result is `ignition/angle`, which excludes
   cylinder trim and knock retard [help: ignition#angle].
4. Per cylinder: trim (`ignition/corrections/cylinder1`... s8, divider 10, -12.5 to 12.5 °ADV) and the
   knock action are added; result `ignition/angle/cylinder1`...
   [def: ignition/corrections/cylinder1] [help: ignition#angle/Cylinders].
5. Ignition lock (`ignition/angle/lock`, bool; angle `ignition/angle/lockValue`, s16, °BTDC,
   divider 10, default 10.0) overrides every cylinder [def: ignition/angle/lock] [help: ignition#angle/lock].
6. The final angle is clamped to `limitMin` (default -60) and `limitMax` (default 60) °BTDC
   [help: ignition#angle/limitMax] [def: ignition/angle/limitMax]. Where in the chain the clamp sits
   is not shown in the schematic.

Sign: `°BTDC` and `°ADV` belong to the units quantity "Ignition advance", `°ATDC` and `°RTD`
(knock retard channels) to "Ignition retard" [client: Xml/PRO/Units/units0_261_05.xml]. So
positive `°BTDC` is advance, consistent with the B48 base table, which runs from 30.5 at low load
and high rpm down to -10.9 at 220 % load and 0 rpm [maps: BMW B48B20A Gen 1]. Corrections in
`°ADV` add to the angle, so a negative value retards. The RPM limiter correction table is limited
to -120.0 to 0 [def: engine/rpmLimiter/ignAngleCorrectionBase].

## 12. Strategy switches and hidden settings

- Most strategies have an `Enable`, `Activation` or `Mode` setting, and dependent settings are
  shown or hidden by `<control>` rules in the definition (for example `cylinderCutMode==1:
  !cylinderCutBase !cylinderCutRateMax` in the RPM limiter) [def: engine/rpmLimiter].
- A hidden setting is still stored in the project with its value. Read the controlling switch
  before you judge a value: a hidden table may be inactive [assumed from the rule format].
- Mode-type enums that pick between tables, for example `engine/volumetricEff/bank2Mode`:
  0 `Disabled`, 1 `Bank 2 base`, 2 `Bank 2 correction` [enum: eVEBank2Mode].
- Fuel and spark cut choices are enums too, for example `eCylindersCutType`: 0 `Ignition and fuel`,
  1 `Only fuel`, 2 `Only ignition` [enum: eCylindersCutType]; RPM limiter cut mode `eFuelSparkCutMode`:
  0 `Percent`, 1 `Automatic` [enum: eFuelSparkCutMode].
- Inputs that enable a function take a channel; `one` means always on [help: logger#enableChannel].

## 13. Project Tree: user tables, numbers, logic, user channels

- Elements: CANbus Receive Frame, CANbus Keyboard, Table, Number, Logical Function, CANbus Transmit
  Frame, Group, Import .CANX / .DBC [pdf: guide p41].
- Tables, Numbers and Logical Functions run at 500 Hz (every 2 ms), in the order they are listed in
  the tree, whatever their type [pdf: guide p56]. So an element that reads another should sit
  below it, or it gets the value from the previous 2 ms pass [assumed from the order rule].
- User tables: 2x1 to 32x1 (2D) or 2x2 to 32x32 (3D) [pdf: guide p56].
- Numbers: a sum of products of channels and constants, plus Divide (integer), Modulo, Addition,
  Subtraction, Min, Max, Clamp, Choose. Calculation method `Integer (raw)` drops fractions at every
  step; `Floating (float)` keeps them and stores the result with the set decimal places
  [pdf: guide p59-p62] [enum: eNumberMethod].
- Logical functions return 0 or 1; operations include Is True/False, comparisons, And/Or/Xor with
  Delay true/false, Flash, Pulse, Set-Reset Latch, Toggle, Changed, Hysteresis. Time on = 0 gives
  a 2 ms pulse [pdf: guide p65-p68].
- Limits shown in the status bar: one memory pool for standard and user tables, functions,
  numbers, CAN channels and names; 100 x 8-bit, 100 x 16-bit, 20 x 32-bit channels; 20 CAN IDs
  received. Logical functions are 8-bit [pdf: guide p69]. The 8-bit limit is now 200: the definition
  (`unified8Channels$` count 200) and firmware 111.0 ("increased from 100") are newer than the guide
  [def: custom/unified8Channels$] [pdf: changelog p28]. Tools / Memory report shows use [pdf: guide p11].
- User channels can be used as axes and inputs anywhere a channel is chosen; system tables can also
  take any channel on an axis [pdf: guide p24] (the `Custom` correction tables have no default
  axis) [def: ignition/corrections/custom].
- The Variables Inspector shows `?` for a user channel with logging off [pdf: guide p72].

## 14. Client tools and panels

| Tool | Key | Use |
| --- | --- | --- |
| Add panel (search by name) | F9 | Any panel; also the only way to open "Long term trim" [pdf: guide p17] [help: fuel#fuel] |
| Smart Grid (All Settings) | | Tree of settings (white), tables (pink), channels, resources; search bar; right-click: Add Table as separate panel, Set log frequency [pdf: guide p19-p20] |
| Help panel | F1 | Text of the selected item, with its tree path [pdf: guide p21-p22, p83] |
| Desktops | Ctrl+1..9, Ctrl+Tab | Sets of panels; layout saved on exit; Store desktops writes `desktops.emuprolayout` [pdf: guide p8-p9, p16] |
| Full size panel | F6 | [pdf: guide p18] |
| Tune Display | F7 | Live grid plus lambda target and one or two lambda bars [pdf: guide p69] |
| Logged Channels | F8 | Rates per channel, Base and Custom profile, bandwidth use [pdf: guide p73] |
| Project Tree | Shift+F7 | User elements [pdf: guide p41] |
| Variables Inspector | Shift+F11 | Values of user elements [pdf: guide p72] |
| Graph Log | | Live and saved logs; Save log, Export to CSV, bookmarks; pause to review [pdf: guide p34] |
| Scope | | Trigger and cam capture with TDC, injection, dwell, knock window and pump events; Configure VVT angles [pdf: guide p39-p40] |
| Text Log, Custom 1-3 | | Values of one category, or chosen channels [pdf: guide p71] |
| Tools / Test outputs, Assigned outputs, Assigned inputs | | Output tests; pin use lists [pdf: guide p10-p11] |
| Tools / APS, DBW, VVT, VE tuner | | Calibration wizards; VE Tuner works from a log [pdf: guide p11] |
| File / Browse PC connected flash drive | Shift+F4 | Read `.emuprolog` files from a USB drive in the PC [pdf: guide p10] |

Alarms on a channel (Graph Log or Tune Display, Channel properties) show in the toolbar; they do
not fire while a log file is loaded with the ECU powered [pdf: guide p75-p76]. Options: Auto save
logs, Metric or Imperial units [pdf: guide p13]. Table keys: `[` `]` fine, `-` `+` normal,
Shift coarse (the key list writes `=` for increase); Ctrl+H, Ctrl+L, Ctrl+D interpolate; E equalize;
Delete sets default [pdf: guide p25, p84-p85].

## 15. Flaws to look for

- A session's changes never made permanent: the ECU flash still holds the older values, while a
  file saved from the client holds the new ones (section 3).
- A file saved from the PC compared with an ECU that has run for hours: long term trim and meters
  differ by design (section 4).
- A user CAN frame on IDs 0x012-0x017 or 0x032-0x035 on CAN1 (section 2).
- Project Tree elements that read a channel computed by an element listed below them: one 2 ms
  step of lag, or stale values (section 13).
- A Number in `Integer (raw)` mode without value modifiers: fractions lost at each step (section 13).
- A strategy judged by a hidden table while its mode switch disables it (section 12).
- `ignition/angle/lock` left on: the source channel shows `Ignition lock` (sections 9, 11).
- `limitMax`/`limitMin` tighter than the table: the logged angle is flat at the limit (section 11).
- An old project explained with option texts of a newer firmware, or after a conversion that
  changed table types (section 6).
- An encrypted project: the scripts cannot read it; ask for the password holder's export (section 7).
- A merge that overrode pins of the base project (section 8).

# Link G4X and G5: PCLink (connect, store, files, firmware)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What the agent can and cannot read
- 2. Connection
- 3. On connect: which side wins
- 4. What is live and what needs a Store
- 5. Undo
- 6. Safe mode, boot mode, factory reset
- 7. Tune passwords
- 8. Save as Encrypted
- 9. ECU unlock
- 10. Firmware update
- 11. File types and what they do not hold
- 12. Compare
- 13. Table export and import
- 14. ECU Controls: calibrations, statistics, event log
- 15. Runtime values to check
- 16. Flaws to look for
- 17. Not documented

Readable file layouts (`.lte`, layouts, parameter config): [pclink-2.md](pclink-2.md). Tables, units, shortcuts:
[tables.md](tables.md). Logs, CSV: [logging.md](logging.md). Version changes: [firmware-versions.md](firmware-versions.md),
[firmware-versions-2.md](firmware-versions-2.md). WiFi and Ethernet: [network-gps.md](network-gps.md).

## 1. What the agent can and cannot read

| Item | Readable outside PCLink | How to get it |
| --- | --- | --- |
| Whole tune (`.pclx`, `.pcl5`) | No, binary | Screenshots, typed values, Compare (section 12), one table at a time |
| One table | Yes, as `.lte` (XML) or clipboard text | Right click the table, `Import/Export` (section 13) |
| Log | Yes: CSV export; the `.llgx` / `.llg5` binary can also be parsed | `Logging > Export`, see [logging.md](logging.md) |
| Layout, parameter config | Yes, XML | [pclink-2.md](pclink-2.md) |
| CAN stream shipped by Link (`.lcs`) | No, binary | Screenshot of the `Streams` tab |

The tune formats were checked on the shipped files only, by entropy [pclink: Sample Maps]
[assumed: every tune file saved by PCLink is stored the same way].

## 2. Connection

- A PCLink version works with all G4X firmware from 6.15.8 up to the firmware released with it, not with newer
  firmware [web: kb-legacy-software]. An old PCLink on a newer ECU is therefore a reason for a failed connection
  [assumed]; use the latest. Table in [firmware-versions.md](firmware-versions.md).
- G5 has a floor as well: PCLink 7.7.2 and 7.6.7 are listed for G5 firmware 7.5.370 upward, 7.5.7 for 7.1.370 to
  7.5.1 [web: kb-legacy-software]. The page does not list 7.8.2, and no release note has a firmware 7.5.370
  ([firmware-versions.md](firmware-versions.md) section 2).
- PCLink 7.8.2 connects to G4X and G5 only. It does not connect to G4+: an older PCLink is needed for that
  [help: pclink_version_information].
- Needs Windows 10 or 11 [help: connecting-to-an-ecu]. USB drivers come with the PCLink installer and must be in place
  before the ECU is plugged in [help: connecting-to-an-ecu].
- Connect or disconnect: `F3`. `Shift + F3` forces a search and a full reconnect. Also `ECU Controls > Connect ECU`,
  `ECU Controls > Search For ECU`, or a click on the connection status at the top right [help: connecting-to-an-ecu].

Connection status, top right [help: connecting-to-an-ecu]:

| Text (background) | Meaning |
| --- | --- |
| `ONLINE` (green) | Connected. The connection speed is shown to its right |
| `ONLINE` (blue) | Connected, but the ECU is powered by USB only, not by 12 V at the main header |
| `OFFLINE` (red) | Not connected |
| `Searching` (orange) | Auto connection mode is looking for an ECU |

With USB power only, voltage runtimes read zero and output statuses read Off, because those parts of the ECU are not
powered; `Ignition Power` reads `OFF`. This runtime exists only on USB-powered ECUs: Voodoo Neo 4, Neo 6, Voodoo Pro
V2 and G5 Core plug-ins [help: ecu_status_runtimes]. Do not judge sensors or outputs in that state.

| `Options > Connection` | Meaning [help: options] |
| --- | --- |
| `Connection Mode` | `Manual` or `Auto` (PCLink connects by itself) |
| `Connection Port` | `Auto`: Ethernet, WiFi, USB and COM. `Network`: Ethernet and WiFi. `USB`: one ECU found connects directly, none fails, several open the selection window. COM: the named port |
| `Baud Rate` | Only for the ECU's COM port with an RS232 adapter |
| `Slow Connection` | For serial links with long delays such as radio modems |

- The port option called 'WIFI' in [help: wifi] is `Network` in [help: options, network].
- WiFi is on most G5 ECUs. `AP` mode makes the ECU an access point; `Client` mode joins an existing network and exists
  only on the Voodoo Pro. It is disabled by default, so the first setup needs a USB cable. After changing WiFi
  settings: Store, disconnect, power cycle [help: wifi].
- USB and WiFi can be connected at the same time [help: wifi].
- G5 firmware 7.6.5 with PCLink 7.6.5 added connecting over Ethernet, listed with the Voodoo Neo 4 and Neo 6 support
  [help: ecu_firmware_version_information, pclink_version_information].
- A dash or logger on the ECU's serial TX/RX pins blocks PCLink and firmware updates. A CAN dash may stay connected if
  nothing is on the serial pins [help: connecting-to-an-ecu].
- Dropouts at full power are almost always electrical noise. The help's list: resistive plugs and HT leads, engine and
  ECU grounds, igniter grounded to the block only, suppressor on the coil supply, coil and igniter position, ground
  strap from car to dyno [help: connecting-to-an-ecu]. A PC log with `ECU Reconnected` markers or gaps at high load
  points here [assumed: marker seen in one public G4+ log].

## 3. On connect: which side wins

- **The ECU wins.** On a successful connection PCLink downloads the settings from the ECU
  [help: connecting_to_the_ecu]. Whatever was open in PCLink is replaced on screen
  [assumed: the help does not describe a prompt or a merge].
- **The connection page can be read the other way.** It says that after disconnecting, changes made in PCLink are not
  made in the ECU "until it is reconnected" [help: connecting-to-an-ecu]. That suggests offline edits go into the ECU
  at reconnect and contradicts the line above. Safe procedure: save offline edits to a file (`F2`), connect, then open
  the file while online.
- **Opening a tune file while online writes it to the ECU.** The documented way to load a sample map is: connect, then
  `File > Open`, choose the `.pclx` / `.pcl5`. A large file can take minutes [help: base_configuration]. It then runs
  from the ECU's working memory and still needs a Store [assumed: by the general Store rule].
- Table import while online writes to the ECU too [help: importing_and_exporting_tables].
- To look at a file without touching the ECU: disconnect first, or use `File > Compare` (section 12).
- **Every tune file carries one ECU model and one firmware version**; they define which pins and features PCLink
  offers. Loading the file into another ECU, or one with newer firmware, converts it [web: kb-configuring-a-tune]. So:
  connect first, then open the sample map, and PCLink adapts inputs, outputs and features to the real ECU
  [web: kb-configuring-a-tune]. Check all pin assignments after it.
- Any G4X tune (`.pclx`) loads into any G4X or G5 ECU; a G5 tune (`.pcl5`) does not open on G4X. A tune from newer
  firmware than the ECU's may not open [web: kb-configuring-a-tune].
- Loading a tune from a Voodoo Pro or from a G4X into a **Voodoo Pro V2** makes PCLink move the output pin allocations
  automatically (7.8.2) [help: pclink_version_information]. Check every output pin after that load.

## 4. What is live and what needs a Store

Rule: every edit made online acts on the engine immediately and is lost at the next ECU power cycle unless it is
stored. `Store` writes the changes permanently; after it only `Ctrl + Z` (section 5) or a saved file goes back. `F4`, `Ctrl + S` or
`ECU Controls > Store to ECU` [help: connecting-to-an-ecu].

`F2` saves the file to the PC [help: keyboard_shortcuts]. Saving a file is not a Store, and a Store does not make a
file: ask for both after every session.

| Item | Behaviour |
| --- | --- |
| Settings and table cells | Live on entry, volatile until Store [help: connecting-to-an-ecu] |
| Table axes | Nothing changes until the change is applied in the Axis Setup window; closing without applying discards it [help: table_axis_setup] |
| CAN Setup window | Click `Apply` or `OK`, then Store; the window does not store by itself [help: usercansetup] |
| Quick Tune settings | Press Enter after typing a value [help: quick_tune] |
| Quick Tune and Mixture Map cell changes | Live, need a Store [help: mixture_map] |
| Serial `Initial Baud Rate` | Effective from the next ECU power-up [help: engine_configuration] |
| WiFi `Connection Mode`, `SSID`, `SSID Display Status`, `Password` | Need a Store and a power cycle [help: wifi] |
| CLL long term trim tables | Written by the ECU in non-volatile memory, kept over power cycles without a Store [help: long_term_trims] |
| Knock trim tables | Not stored by the ECU itself. A Store freezes the trims present at that moment. With `Clear Trim Tables` OFF they return at every key-on [help: knock_control_settings] |
| Clearing statistics | Stores just that change automatically [help: ecustats] |
| E-throttle fault codes | Clearing the code does not reset the e-throttle: a power cycle is needed [help: electronic_throttle_control_tr] |
| ECU unlock | Store after entering the code; a power cycle may be needed [help: ecu_unlock] |
| Test modes of injection, ignition and DI pump | Forced off at ECU power-up from 6.30.2 / 7.7.2 [help: ecu_firmware_version_information] |

- The statistics window has a `Stores` counter [img: hmfile_hash_6be53763.png]. It shows whether an ECU was stored
  between two visits [assumed: one count per Store].
- `Restore to Factory Settings` clears all settings and tables and cannot be undone without a file
  [help: connecting-to-an-ecu].

## 5. Undo

Four ways, all different [help: undo_short_term_changes]:

| Action | What it reverts |
| --- | --- |
| `Ctrl + Z` | The last change made by the user, one by one, across all settings, **including stored ones**. Not Quick Tune or Mixture Map changes |
| Right click a setting, `Undo Short Term Changes` | All un-stored changes of that one setting. A table counts as one setting |
| `Tuning > Undo Short Term Changes` | All un-stored changes everywhere |
| Power cycle the ECU | All un-stored changes everywhere |

The per-setting undo goes back to the last **saved or stored** value however many times it was changed
[help: settings_view]. After a Quick Tune or Mixture Map pass the way back is the per-table undo, before the Store.

## 6. Safe mode, boot mode, factory reset

- After a firmware change PCLink may show "ECU is in Safe Mode" following a power cycle. The help calls this normal:
  follow the message and do a Store, and the message is gone after the next power cycle
  [help: ecu_firmware_version_information].
- The help does not define safe mode: not what the ECU runs with, not whether other events cause it.
- `Boot Mode` is a different state. On G5 ECUs LED 1 solid red means the communication board or ECU is in boot mode
  [help: ecu_fault_codes]. PCLink before 6.23.15 could show a false 'ECU is in Boot Mode' warning at auto connect
  [help: pclink_version_information].
- The firmware updater window shows the state as `ECU is running in........NORMAL MODE`, with firmware, bootloader,
  hardware version and serial number [img: firmwareupdater.png].

## 7. Tune passwords

- Set with `ECU Controls > Setup Password Protection`, at least 3 characters. It hides and locks settings, tables and
  statistics. Remove with `ECU Controls > Unlock Password Protection` [help: password_protection].
- `Temporary Unlock` ticked: unlocked only until PCLink disconnects. Not ticked: protection is removed for good
  [help: password_protection]. A tuner working on a protected customer ECU wants the tick.
- A protected tune can still be saved to a file and loaded into another ECU. Only password plus Save as Encrypted
  prevents that [help: password_protection].
- Lost password: the only way is `Restore to Factory Settings`, which erases the whole tune. Inputs and outputs go to
  default states, which can switch loads on a connected car [help: password_protection].
- Passwords ending in a space did not work before PCLink 6.23.15 [help: pclink_version_information].
- Runtime `Password Protection (Status)` shows whether protection is active [help: ecu_status_runtimes].

## 8. Save as Encrypted

`File > Save as Encrypted` makes a file that loads only into the ECU whose serial number is entered
[help: save_as_encrypted].

1. Turn on password protection in the ECU first. Without it the file is still locked to the serial number, but every
   setting stays visible and can be copied [help: save_as_encrypted].
2. Enter the serial number of the target ECU. It is on the case or in `Help > ECU Information`
   [help: save_as_encrypted].
3. In the right ECU the file loads, with settings and statistics hidden until protection is disabled. In any other
   ECU: "The file is locked to a different ECU serial number" [help: save_as_encrypted].

Consequence: a car that gets a replacement ECU cannot use its old encrypted file. Keep a normal copy. CAN Files have
their own password and `Lock To ECU` option [help: canfiles]; see [can.md](can.md).

## 9. ECU unlock

- New ECUs ship locked: everything can be configured but the engine will not start. The code comes from the dealer who
  sold the ECU, not from Link. Enter it in the ECU Unlock window, press `Unlock`, then Store; a power cycle may be
  needed [help: ecu_unlock].
- The Voodoo Neo 4 quick start guide adds that a locked ECU does **not read engine RPM**
  [pdf: neo4-quickstart-guide p2]. The G4X Fury guide says the same [pdf: furyx-quickstart-guide p6]. So zero RPM
  while cranking on a new ECU is first a lock question, then a trigger question.
- The help does not give the menu path. The program contains a menu text `Feature Unlock` [pclink: PCLink.exe]
  [assumed: this item opens the ECU Unlock window].

## 10. Firmware update

`ECU Controls > Update Firmware` [help: firmware_version]; the updater page calls the item `Firmware Update`
[help: firmware_updater].

Before:

- Connect and save the tune (`F2`). The saved file restores the tune exactly only on the **same** firmware version
  [help: firmware_updater].
- Read the notes of **every** version between the old and the new one [help: firmware_updater]. The items that need
  action are listed in [firmware-versions.md](firmware-versions.md).
- `Configuration > Connection Speed` must not be `Slow`: set it to fast, Store, power cycle, then update
  [help: firmware_updater].
- Unplug everything on the ECU's CAN/Serial port and reconnect it afterwards [help: firmware_updater].
- Use USB: updates are disabled over WiFi [help: wifi], and not possible over Ethernet either [web: kb-g5-whats-new].
- The ignition rule below has one exception: Neo and Voodoo Pro V2 can be updated on USB-C power alone
  [web: kb-g5-whats-new].
- Battery on charge, ignition on, engine stopped, no power interruption [help: firmware_updater].
- Steps: pick the version under `Available Firmware` (or `Browse` for a file sent to you), open the notes (the upgrade
  button stays blocked until then), confirm, wait for the progress bar [help: firmware_updater]. The panel says
  whether it is an upgrade, a downgrade or the same version [help: firmware_updater], so downgrades are possible. From
  PCLink 7.5.7 the updater also accepts an ECU whose existing firmware is unknown [help: pclink_version_information].

After:

- **Base timing.** An update from below G4X 6.20.15 to 6.20.15 or anything newer needs the trigger offset checked
  with a timing light (0 deg spark at TDC cylinder 1): a `Sync on First Gap` fix moved the sync point
  [help: ecu_firmware_version_information]. Some later versions change single trigger modes (Mitsubishi Colt at
  6.31.2 / 7.8.2, EVO 10 at 6.29.5 / 7.6.5): [firmware-versions.md](firmware-versions.md).
- The tuning data is kept, but new settings must be checked: the help says a new feature that is not set up can damage
  an engine [help: firmware_updater].
- Power cycle, handle the Safe Mode message with a Store (section 6), save a new file.
- An upgrade to 6.18.8 or later from an older version clears the ECU statistics
  [help: ecu_firmware_version_information].
- G5: LED 1 flashing red means no link between communication board and ECU, normal during an update. If it stays
  afterwards, run the update again with the latest firmware package [help: ecu_fault_codes].

PCLink 7.8.2 ships one package, `firmware_package_1.9.2.lfp` [pclink: Firmware/firmware_package_1.9.2.lfp]. Its
version number is not the ECU firmware number. Installed version: `Help > ECU Information` [help: firmware_version].

## 11. File types and what they do not hold

| Extension | Holds |
| --- | --- |
| `.pclx` | G4X basemap: all tables, settings, CAN settings, statistics and fault codes [help: file_types] |
| `.pcl5` | The same for G5 [help: file_types] |
| `.llgx`, `.llg5` | Log of a G4X, G5: parameter data only. The help says you need the basemap **and** the log to analyse [help: file_types]. Also ECU serial number and firmware version [help: log_files] |
| `.llfx`, `.llf5` | Layout of G4X, G5: pages, views, plots, gauges [help: file_types] |
| `.lcs` | One CAN stream [help: file_types] |
| `.rtcr` | Parameter display settings: colours, display range, warnings [help: file_types] |
| `.lte` | One table [help: file_types] |
| `.llsx`, `.lls5` | List of logged parameters with their rates. The file types page names `.llsx` [help: file_types], the logging pages `.lls5` [help: ecu_logging, pc_logging]; the program's file filter accepts both [pclink: PCLink.exe] [assumed: `.llsx` for G4X, `.lls5` for G5, like the other pairs] |
| `.lfp` | Firmware package [pclink: Firmware] |

- **A tune file also keeps the last live runtime values.** Opened offline, the runtime views show the values from the
  last moment that tune was connected to an ECU [web: kb-runtime-views]. Useful as a snapshot (ask for a Runtime
  Values screenshot of the opened file), and a trap: numbers on a runtime view do not prove that an ECU is connected.
- Because a tune file carries statistics and fault codes, a saved file is also a snapshot of maximum values and stored
  faults at the moment of saving.
- The memo (`Ctrl + M`, up to 56k of Unicode) is stored in the basemap [help: pclink_version_information]. The 20
  character `Description` and the VIN are under Configuration [help: engine_configuration]. Ask for the memo text:
  tuners keep engine and sensor facts there.

A tune file does **not** hold:

- The **CAN File** loaded in the ECU (one per ECU). Save it with `Save File from ECU` [help: canfiles].
- WiFi settings [help: wifi].
- The layout, the parameter config and the PC logging list: these are PCLink files [help: file_types]
  [pclink: LoggingOptions.xml].

## 12. Compare

`File > Compare`, choose the second tune. The first is the connected ECU or the open file. `File > Compare Close` ends
it [help: compare_base_map].

- Settings menu: groups and items with differences change colour; follow the tree. Settings View gets a second column
  with the other file's values. Tables show the current value above the compared value, with differences highlighted
  [help: compare_base_map].
- In the example the current file is white, the compared file blue, differences red
  [img: fuelmapcompare.png, settingscompare.png].
- **Tables are compared by position, not by axis value.** In the help's example a column added at 5700 RPM shifts the
  headers after it: 5700 stands above 6000, 6000 above 6500, and cells next to each other belong to different RPM
  [img: fuelmapcompare.png]. When a header cell is highlighted, ignore the cell differences to its right (or below,
  for a row) and compare by RPM and load yourself.
- Colour gradients work in compared tables from PCLink 7.1.21 [help: pclink_version_information].

Best single source for an agent: Compare screenshots of old against new tune, group by group, or of the tuner's file
against the matching sample map in the `Sample Maps` folder [pclink: Sample Maps]. Those are starting points and "NOT
recommended tuning values" [help: base_configuration].

## 13. Table export and import

Right click the table, `Import/Export` [help: importing_and_exporting_tables]:

| Item | Result |
| --- | --- |
| `Export to File` | One table in a file |
| `Import From File` | Loads it into the table and, when online, into the ECU |
| `Export to Clipboard` (`Ctrl + Shift + C`) | The table with all axis information |
| `Import From Clipboard` (`Ctrl + Shift + V`) | Fills the table and, when online, the ECU |

- The import page says that the file is a `.pclx` or `.pcl5` [help: importing_and_exporting_tables]. The file types
  page says a single table is `.lte` [help: file_types], Link ships `.lte` tables, and the program's table file filter
  lists `.lte` and `.pct` [pclink: Calibrations, PCLink.exe]. Ask for `.lte`; if the tuner gets a `.pclx` it cannot be
  read here.
- Tables with fixed axes may not import cleanly: set the axes by hand and copy the cells. Common when bringing G4+
  tables over [help: importing_and_exporting_tables].
- `Ctrl + C` and `Ctrl + V` copy and paste the selected block [help: keyboard_shortcuts], without the axes
  [assumed]. The table page gives `Ctrl + P` for paste instead [help: using_tables]. For review ask for
  `Ctrl + Shift + C`.
- Name exports by table and load axis unit. The `.lte` file holds neither ([pclink-2.md](pclink-2.md), section 1).

## 14. ECU Controls: calibrations, statistics, event log

- **TPS Setup**. Cable throttle: e-throttle must be off and `TPS (Main) Source` set. E-throttle: mode `Setup Mode` or
  `Disabled`, PWM output, relay, `TPS (Main) Source` and `TPS (Sub) Source` set; the ECU then drives the throttle to
  both stops. Error 'H-Bridge polarity is reversed': swap the motor wires or change that Aux Active State
  [help: tps_setup]. The plug-in manual page names the menu `Options` > `TPS calibration` for a cable throttle
  [help: tps_calibration]. Details in [ethrottle.md](ethrottle.md).
- **MAP Sensor Calibration**. Adds an offset so that MAP equals BAP; do it with the engine stopped
  [assumed: the page does not say]. It fails when they differ by more than 5 kPa, which means a wrong calibration
  choice or a damaged sensor. Set BAP up first; run it after every sensor change [help: map_sensor_calibration_full].
  A wrong BAP reading moves MAP with it [assumed].
- **ECU Statistics** (`Ctrl + D`). Counters of the limits, maximum values, running time, engine starts and stores,
  kept over key off [help: ecu_statistics] [img: hmfile_hash_6be53763.png]. They have no time stamp: clear them before
  a test session (`Clear Statistics`), read them after. The help's own screenshot shows impossible maxima (57792 RPM,
  314.7 % injection duty) [img: hmfile_hash_6be53763.png], so one glitch is enough to spoil a maximum.
- **Event Log** (`E`). Fault codes and PCLink events; red ones are engine events and appear in the status bar. Stored
  fault codes return until they are cleared [help: event-log-menu].
- **Runtime Values** (`F12` or `R`, `[` and `]` change tabs) show every value and status
  [help: runtime_values_window].
- **Trigger Scope**: see [logging.md](logging.md).

## 15. Runtime values to check

- `Password Protection (Status)` explains hidden settings; `Ignition Power` OFF means USB power only;
  `Table Allocation (Status)` shows a function that could not get its table; `Dataflash Checksum` is the state of the
  basemap and logging memory; `Database Error` and `Database ID Error` point to the settings database;
  `Fault Code Count` counts active codes, with the texts in the Event Log [help: ecu_status_runtimes].

## 16. Flaws to look for

- The change is in the log of one day and gone the next: no Store before key off.
- "My offline edits disappeared": connecting loaded the ECU's settings over them (section 3).
- The tune on the car differs from the file: the file was saved before the last edits, or the ECU was never stored.
  Settle it with connect plus `File > Compare`.
- Base ignition runs retarded in some cells after a session with knock control: the trims were stored with
  `Clear Trim Tables` OFF (section 4).
- After a file was loaded, custom CAN devices are dead: the CAN File is not part of the tune (section 11).
- A compare shows a whole block of changed cells right of one RPM: an inserted column, not a retune (section 12).
- Firmware was updated and nobody worked through the actions in [firmware-versions.md](firmware-versions.md).
- An `.lte` read with filler axis values: the table seems to have several 8500 RPM columns
  ([pclink-2.md](pclink-2.md), section 1).

## 17. Not documented

- What PCLink does with an open, unsaved tune at connect. Test: change one cell offline, connect, look at it.
- A PCLink update with 28 injector characterisations to import, wider OEM CAN modes, a CAN sniffer and USB knock
  audio was announced on 10-11-26 without a version number [web: new-pclink-features-nov-2026]. A Link article calls
  7.9 the version that ships injector characterisations [web: kb-first-start]. The help used here is 7.8.2 and does
  not cover any of it.
- What the ECU does in safe mode, and whether a downgrade keeps settings that the older version lacks.
- Whether opening a tune file online needs its own Store in every case.
- The clipboard text format, the `.lte` units and whether an import checks axis limits. One export each settles it.
- How two PCLink sessions (USB and WiFi) on one ECU behave.

# Link G4X and G5: logging, log files, CSV export and log views

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Two kinds of log
- 2. PC logging
- 3. ECU logging: setup and start conditions
- 4. ECU logging: rates, limits, memory
- 5. Downloading an ECU log
- 6. Log file contents, details, sections and markers
- 7. CSV export: options
- 8. Views: time plot, navigator, lists, statistics
- 9. XY plot, histogram, GPS plot
- 10. Mixture Map
- 11. Quick Tune against a log
- 12. Trigger Scope capture
- 13. Knock Audio
- 14. What to ask the tuner for
- 15. Runtime values to log
- 16. Flaws to look for
- 17. Not documented

Layout of the CSV and of the binary log, with the traps when reading them: [logging-2.md](logging-2.md). Channel names
and status numbers: [log-channels.md](log-channels.md). Trigger pictures: [trigger.md](trigger.md).

## 1. Two kinds of log

| | PC log | ECU log |
| --- | --- | --- |
| Stored in | The PC | The ECU's memory, downloaded later |
| Needs PCLink connected | Yes | No |
| Rate | One rate for all, limited by the link | Per parameter, up to 1 kHz |
| Number of parameters | `Add All` possible | 250 at most |
| Start | `F8`, or RPM, MAP or TPS above a value | Conditions in the ECU setup |
| As delivered | Logs nearly every parameter | Off; the tuner must set it up [web: kb-logging-downloads] |
| Pre-trigger data | Yes, the sample history | No |

[help: pc_logging, ecu_logging]. For knock, trigger errors, misfire, gear shifts and boost spikes ask for an ECU log:
the PC log rate is too low and it breaks off when the link drops. A PC log is the quick way to see all status values
once.

## 2. PC logging

`Logging > Setup Logging`, tab `PC Logging` [help: pc_logging]. Values in the last column are from the shipped options
file and the screenshot [pclink: LoggingOptions.xml] [img: hmfile_hash_1562498f.png].

| Setting | Meaning [help: pc_logging] | Shipped |
| --- | --- | --- |
| `Rate` | Samples per second of every parameter; falls to the real data rate if set higher | 40 Hz |
| `Save unchanged points` | On: every sample is kept. Off (recommended): a point is written only when the value changes | Off |
| `Display time Range` | `Auto` shows the whole log while recording, else the last n seconds | - |
| `When Opening Log File` | `Zoom All` or `Zoom Shortest Section (Fastest Lap)` | `Zoom All` |
| `Control` | `Manual`, `RPM`, `MAP` or `TPS` with `Greater Than` | `Manual`, 50 |
| `Online Sample History` | Buffer of the last n samples of each parameter, filled while connected; `Add to Start of PC Log` puts it before the recording | On, 100 |
| `Logged Parameters` | `>>`, `Add All`, `Remove Item(s)` | 1,056 ids |

- The history runs at the highest rate the link can do, **not** at the selected rate, and its size also sets the
  length of the snake trail on tables [help: pc_logging]. Pressing `F8` right after an event still catches it. In the
  file the history has **negative time** [web: sample-pc-log-csv].
- State at the bottom left: `PC Log = Off`, `Record`, `Play` [help: pc_logging].
- An automatic start on MAP compares an absolute pressure, so 50 kPa is reached at any stopped engine
  [assumed: `MAP` is the absolute channel].
- With many parameters the real rate drops. Link gives about 60 Hz as the cap of a PC log [web: kb-logging-downloads];
  the shipped setting is 40 Hz. Judge it by the time steps in the file, not by the setting.
- `Load` and `Save` handle a list of parameters. Loading **adds** to the present list, it does not replace it. A list
  saved in the PC tab and loaded in the ECU tab gives every parameter 50 Hz [help: pc_logging]. Save and load for PC
  logging came with PCLink 7.7.2 [help: pclink_version_information].
- `B` puts a marker into a running PC log and into the tables [help: using_tables, editing_log_file_sections].

## 3. ECU logging: setup and start conditions

`Logging > Setup Logging`, tab `ECU Logging` [help: ecu_logging], window [img: hmfile_hash_22146658.png].

| Setting | Meaning [help: ecu_logging] |
| --- | --- |
| `Enabled` | ECU logging on or off |
| `Default Frequency` | Rate given to newly added parameters |
| `IO On` | Input or output that must be active |
| `RPM Above`, `TPS Above`, `MAP Above` | Must be exceeded. TPS is `TPS (Main)` |
| `Off Condition` | Input or output that stops logging. If OFF, logging stops when any start condition is no longer met |
| `Off delay` | Seconds that logging goes on after that. With an `Off Condition` that input must be active for this time |

- `IO On`, RPM, TPS and MAP must **all** be met [help: ecu_logging]. With `IO On` OFF and zeros the ECU logs whenever
  the RPM, TPS and MAP are above zero [assumed: "above" read literally; the screenshot shows zeros].
- `Off Condition` exists from 6.21.12 / PCLink 6.21.21 [help: ecu_firmware_version_information].
- More complex conditions: a virtual aux driven by a GP Output as `IO On` [help: ecu_logging]. A virtual aux that is
  always on makes a log that starts at key-on, which catches cranking and fuel pump prime.
- ECU logging is **paused while the Trigger Scope window or the log download window is open**
  [help: ecu_logging, trigger_scope].
- The setup is stored in the ECU like other settings, so it needs a Store [assumed]. The parameter list can be saved
  as a file (`.lls5`) [help: ecu_logging], file type names in [pclink.md](pclink.md).
- G5 LED 3 shows logging. With GPS off: off = not logging, flashing green = armed, solid green = running, flashing
  yellow = error [help: ecu_fault_codes]. This saves a trip without data.

## 4. ECU logging: rates, limits, memory

- At most **250 parameters**, up to **1 kHz each**, and **100,000 samples per second** in total. PCLink warns when the
  total is exceeded [help: ecu_logging]. 100 parameters at 1 kHz is the ceiling; 250 parameters allow 400 Hz on
  average.
- One sample is 4 bytes [help: ecu_logging]. Bytes per second = 4 * sum of all rates. The help's screenshot has 101
  parameters at 1000 Hz and 404 kB/s, and a full file there is 20.9 MB or 51 s [img: hmfile_hash_801ae4c1.png].
- Memory size is not in the help. Link's web pages: **512 MB** on the G4X range [web: linkecu-g4x] and the G5 GT86
  plug-in [web: product-gt86-g5], **1 GB** on the G5 RX-8 and T-Jet plug-ins [web: product-rx8-g5, product-tjet-g5]
  and on other compatible G5 ECUs, but not on the Voodoo Pro V1 [web: new-pclink-features-nov-2026].
- Recording time without compaction: 512 MB at 400 kB/s last about 21 minutes; 40 parameters at 50 Hz (8 kB/s) about
  18 hours [assumed: arithmetic, 4 bytes per sample].
- The stored data is compacted, so a real log can last longer, and the file on the PC is larger than the size in the
  ECU [help: ecu_logging].
- When memory is full the oldest data is overwritten [help: ecu_logging]. **Download before the next session**, or the
  interesting run is gone.
- A long run is cut into several numbered files when a file is full: the number increments "with each log or each
  filled file" [help: ecu_logging]. Select **all** chunks of a session in one download: PCLink joins them into one log
  file [web: kb-logging-downloads].
- Improved logging is listed for the Voodoo Neo 4 and Neo 6 (7.6.5) [help: ecu_firmware_version_information]; no
  numbers are given.

Suggested rates [assumed: working values, not from the help]:

| Rate | Channels |
| --- | --- |
| 500 to 1000 Hz | Engine speed, MAP, trigger error counters, knock levels, ignition and fuel cut %, e-throttle position and target, gear shift status |
| 100 Hz | Lambda, injector pulse width and duty, ignition angle, fuel and oil pressure, boost duty, wheel speeds |
| 20 to 50 Hz | Status values, active tables, trims, battery voltage |
| 1 to 5 Hz | Temperatures, ethanol content, fault codes |

## 5. Downloading an ECU log

`ECU Controls > ECU Log File Download` or key `D`; select one or more files, `Download`
[help: ecu_logging, keyboard_shortcuts]. The window also has `Delete Log` and `Delete All`, and says not to power
cycle the ECU during the download [img: hmfile_hash_801ae4c1.png].

| Column | Meaning [help: ecu_logging] |
| --- | --- |
| Log file number | Increases with every log or filled file. It did not survive power cycles before 6.20.15 [help: ecu_firmware_version_information] |
| Size, duration | Size in the ECU, compressed; recorded time |
| `Engine Starts` | Starts since the statistics were last reset, at the time of this log |
| `Start Time` | Time since ECU power-up when the log began |
| `Parameters`, `Rate` | Number of parameters; data rate |

- Date tags in the download window are listed only for Voodoo Neo 4 and Neo 6, from their real time clock, since
  PCLink 7.6.5 [help: pclink_version_information]. Voodoo Pro, Pro V2 and Core plug-ins also have a clock
  [help: rtc_runtimes]; whether their logs are tagged is not said. The date in the file name is that of the download
  [assumed]. Match a log to a run by `Engine Starts`, `Start Time` and duration.
- From PCLink 7.6.5 several logs can be open at once and default names sort by time; `Save All Log Files` exists from
  7.8.2 [help: pclink_version_information].

## 6. Log file contents, details, sections and markers

- A log holds the recorded values plus the ECU serial number and firmware version [help: log_files]. It holds **no
  settings and no tables**: for an analysis ask for the matching tune as well [help: file_types].
- `Log Details`: `Name`, `Driver`, `Vehicle`, `Engine`, `Notes`, `Location`, `Event`, `Log Date`, `Log Time`,
  `Weather`, environment notes. Not editable: `ECU`, `Download Date`, `Download Time`, `Firmware Version`,
  `Software Version` (PCLink), `Data Source`, `ECU Serial Number` [img: logdetails.png] [help: log_file_details].
- The default name says the kind: `ECU Internal Datalog - ...` or `PC Datalog - ...`
  [web: sample-pc-log-csv, sample-ecu-log-llg5] [img: logdetails.png].
- A **section** is a span (a lap); it always ends where the next begins. A **marker** is one point in time. Edit them
  with `Edit Sections` in the Log File Manager. To move one, delete it and make a new one
  [help: editing_log_file_sections].
- `New Drag Run` makes a section and markers from a time slip: `R/T`, `60'`, `330'`, `1/8 Mile`, `1000'`, `1/4 Mile`
  [help: editing_log_file_sections] [img: hmfile_hash_4d7b8318.png]. The markers come from the typed times, not from
  logged speed.
- Marker sources while recording: key `B` in a PC log, and the `Log Marker` digital input function "in any log file
  currently being recorded", so also ECU logs [help: switch-functions].

Automatic marker names seen in sample files [web: sample-ecu-log-llg5] and one public G4+ PC log; the meanings are
[assumed].

| Name | Read it as |
| --- | --- |
| `History`, `PC Logged Data` | Pre-trigger buffer, then the recording from time 0 |
| `Record Start`, `Record Resume` | ECU log: conditions first met, met again |
| `ECU Reconnected` | The link was lost and came back |
| `EOL` | End of the log. A public reader also names `SOL` for the start; no sample has it |

**Time is cut out at every `Record Resume`** [assumed: from one ECU sample, ECU Log 2024-02-8 3;56;20 pm.llg5, with 28
of them in 53 s]. Between two samples 2 ms apart at such a marker RPM goes from 260 to 114, ECT from 17.7 to 20.4 °C
and battery from 12.9 to 10.1 V. Paused periods leave no gap in the time axis. So never
compute a rate, a delay or a filter across a `Record Resume`, and do not call the jump a sync loss. Many short pieces
mean that a start condition flickers: use `Off delay`.

## 7. CSV export: options

`Logging > Export` [help: exporting_logged_data], window [img: exportlogfile.jpg].

| Group | Options | For the agent choose |
| --- | --- | --- |
| Data | `Full Log`, `Current Section`, `Current Zoom` | `Full Log`, or a zoom with some seconds around the event |
| File format | `Comma Separated Value (.CSV)`, Link log | CSV. The Link format cuts a part out as a new log |
| Time stamps | `File Time` (from the start of the file), `Section Time` (from the start of the section) | `File Time`, both if there are sections |
| Details | `Device Information`, `File Information`, `Driver / Vehicle / Venue Information` | `Device Information`: brings ECU type and serial number |

- Link format export and default export names came with PCLink 7.6.5, and the window keeps its settings for the
  session from then on [help: pclink_version_information]. `Current Zoom` is preselected in the screenshot
  [img: exportlogfile.jpg], so a short CSV is often an unintended zoom.
- A CSV cannot be turned back into a PCLink log: keep both [web: kb-logging-downloads].
- The export has no choice of channels in the help. A PC log with everything gives over 750 columns.

## 8. Views: time plot, navigator, lists, statistics

- All log views share one cursor and, if enabled, one time range (`Global Zoom`, `Global Cursor`, `Common Time Range`)
  [help: logging_views, navigator]. A screenshot of statistics may therefore cover only the zoomed part:
  `Common Time Range` in the view's `Display` tab decides [help: statistics_list].
- `Time Plot` shows parameters in groups, `Stacked` or `Overlapped` (`G`); the legend has the values at the cursor
  [help: time_plot]. Its scaling is automatic by default, from the smallest to the largest value of the log plus a
  margin [help: parameters_menu]: a flat signal with noise fills the plot and looks dramatic. Ask for the axis
  numbers.
- `Navigator` always shows the whole log and sets the zoom [help: navigator].
- `Statistics`: for each parameter units, sample rate, samples, length, min, max, range, mean, standard deviation
  [img: statisticsview.jpg] [help: statistics_list]. A quick text source from a tuner without a CSV.
- `Parameter List` shows values at the cursor [help: parameter_list]; `Value List` (`Logged Values List`) shows the
  log as numbers row by row [help: logged_values_list].
- Overlays: several files or sections are laid over each other in the Log File Manager with an offset; positive moves
  the overlay forward in time [help: log-file-manager-menu]. The best way to show old against new tune.

## 9. XY plot, histogram, GPS plot

- `XY Plot`: one X parameter, one or more Y parameters, a third as colour. The help sets it up as mixture plot with
  RPM, MGP and lambda [help: xy_plot]. Use it for boost against RPM, dead time scatter, sensor plausibility (APS Main
  against Sub, MAP against BAP at zero RPM).
- The colour range runs from green (minimum) through yellow to red (maximum) [help: xy_plot]. Red in a lambda or AFR
  plot is therefore **lean**, not "bad".
- The page says `Common Time Range` is not used in XY plots and in its example says to tick it to follow the navigator
  [help: xy_plot]. Check the point count.
- `Histogram`: share of time (or samples) a parameter spends in each value band, coloured by a second parameter
  [help: histogram].
- `GPS Plot`: track by latitude and longitude with a colour parameter; samples outside the common time range are grey
  [help: gpsplot]. From PCLink 7.2.2 [help: pclink_version_information]. GPS errors blow up the scale: set a manual
  range [help: gpsplot].

## 10. Mixture Map

`Tuning > Mixture Map`: log samples sorted into the cells of the fuel table [help: mixture_map].

Each cell: `Actual` (average of the measured samples), `Target`, `Samples`, `Error` [help: mixture_map]. The error is
a difference in lambda without sign: actual 0.84 with target 0.92 is shown as 0.08 [img: hmfile_hash_74445533.png].
**Read actual against target for the direction.** Green is low error, red high, in 8 steps over `Highlight Range`;
blue means that the cell was already corrected [help: mixture_map].

Needs: an ECU connected or a tune open, a log open, and both axes present on the fuel table and on the lambda target
table [help: mixture_map].

| Property | Meaning [help: mixture_map] | In the screenshot |
| --- | --- | --- |
| `Fuel Table`, `Highlight Range` | Table to correct; lambda span of the colours | `Fuel Table 1`, 0.27 lambda |
| `RPM Source`, `Wideband Source` | Log channels | `Engine Speed`, `Lambda 1` |
| `Fuel Load Source`, `Target Load Source` (window: `Fuel Load`, `Target Load`) | Must match the load axis of the fuel table and of the target table | `TPS (Main)`, `MAP` |
| `Minimum Samples` | Cell stays empty below it | 5, on |
| `Active Zone Area` | Only samples within this percent of the way from centre to edge | 25 %, on |
| `Conditional Filter` 1 to 3 | Parameter `>` or `<` a value | off |
| `Transient Filter` 1 to 3 | Rate of change per **second** of a parameter | off |

[img: hmfile_hash_ad50ad3f.png]

- Double click, or `Correct Fuel Table`, writes a computed correction into the fuel table. `Update Mixture Map`
  recomputes and clears the blue marks [help: mixture_map]. `Ctrl + Z` does not undo it
  [help: undo_short_term_changes]. Store afterwards.
- **It takes logged lambda as it is.** The help's picture has a cell with actual 0, target 1.09, 62 samples and error
  1.09 [img: hmfile_hash_74445533.png]: a sensor that was not running. Filter on it: lambda above 0.6, ECT above
  warm-up, fuel cut 0, TPS rate low.
- The page names no transport delay correction and does not say whether active closed loop trims or enrichments are
  taken into account. Log with CLL off, or read the trims separately. Quick Tune requires CLL off [help: quick_tune].
- Empty after an update: check the four source channels against the log, then the filters, then the PC logging list
  [help: mixture_map].
- A wrong `Fuel Load` source gives a full, plausible and wrong map. Compare it with the axis title of the table first.

## 11. Quick Tune against a log

Quick Tune changes the main fuel table live from the wideband signal (`F10`); operating rules in
[lambda-2.md](lambda-2.md) sections 2 to 4. For log work [help: quick_tune]:

- `Tune Ahead` overwrites cells to the right and below that the engine never visited, in steps of `Tune Ahead Trim`. A
  fuel table with an even rise beyond the visited area came from there.
- States: `Ready`, `Target Reached`, `Not in Cell Centre`, `Waiting`, `No WB Source`, `ECT Lockout`, `Load Lockout`,
  `RPM Lockout`.
- Settings in the screenshot: precision 0.01, 3.0 s in cell centre, 20 % load and RPM tolerance, ECT lockout 70 °C, 8
  attempts, filter 1 = no damping [img: hmfile_hash_69912790.png].
- With 20 % tolerance a correction measured beside the centre goes entirely into one cell.

## 12. Trigger Scope capture

`ECU Controls > Trigger Scope`, button `Capture`, `Save` writes a log file [help: trigger_scope].

- Records Trigger 1 and 2, `DI` (VVT signals) and `Trigger 1 State` in three tabs; ignition 1 and injection 1 status
  from 6.28.1 / 7.5.1 [help: trigger_scope, ecu_firmware_version_information].
- Starts when `Capture` is pressed, not on an event. It tries to hold at least 720 ° of crank rotation, so its length
  depends on the RPM the ECU **thinks** it has. With a wrong RPM the scope does not work properly. Set trigger type,
  position and pull-ups first [help: trigger_scope].
- Reluctor inputs are AC coupled: a DC offset from a wiring error stays invisible. Optical/Hall inputs are DC coupled
  [help: trigger_scope].
- Arming voltage for reluctors: half of the peak voltage of the **smallest** tooth at that RPM [help: trigger_scope].
- G4X Atom and Monsoon before hardware V3.0 have only a digital scope [help: trigger_scope]: no voltages, so no
  arming voltage from it [assumed]. The analog scope and knock control came for V3 and newer with 6.18.8
  [help: ecu_firmware_version_information].
- "Active" means the internal driver state, not the pin. With rising spark edge or inverted DI injector drive,
  `Inactive` is shown while the coil charges or the injector sprays. It always shows the pins Ignition 1 and Injection
  1, even if the drives were moved to other pins [help: trigger_scope].
- ECU logging is paused while the window is open. The window does not block settings from PCLink 6.16.26
  [help: trigger_scope, pclink_version_information].
- Saved scope files carry the ECU data from PCLink 7.1.21; before 7.4.3 the `An Volt 1` trace stopped at about 2.6 V
  [help: pclink_version_information].
- Ask for: one capture while cranking, one at idle, one at the RPM of the fault.

## 13. Knock Audio

Uses the **PC sound card** fed from the audio output of a Knock Amplifier or KnockBlock, not the ECU link
[help: knock_audio]. It helps to choose the frequency filter; it is not logged in the ECU.

- A narrow-band sensor shows one band; read its frequency from the axis. For a wide-band sensor: frequency in kHz =
  1800 / (3.14 * piston diameter in mm) [help: knock_audio]. 86 mm gives 6.7 kHz.
- A spike that is always there points to electrical noise [help: knock_audio]. Knock settings: [knock.md](knock.md).

## 14. What to ask the tuner for

1. The log file itself (`.llgx` / `.llg5`), or a CSV with `Full Log`, `File Time`, `Device Information`.
2. The tune saved at the time of the log, plus the tables in question as `.lte` or screenshot.
3. Kind of log, firmware version, what happened at what time, and which change was made since the last log.
4. For a missing channel: name, rate and where it goes in the ECU logging list. Give the list as a table so it can be
   ticked off.

## 15. Runtime values to log

- `Logging Status`: `OFF`, `Logging`, `Logger Armed`, `Logging Suspended` (current file full),
  `No Log Channels Selected`, `Error When Opening File`, `Error When Writing File`, `Memory Full`,
  `Memory Full: Overwriting` [help: ecu_logging_runtimes].
- `Log Memory Use (%)` [help: ecu_logging_runtimes]; `Log Marker` [help: digital_input_runtimes].
- Basic set for any engine question [assumed]: Engine Speed, MAP, MGP, TPS (Main), APS (Main), Lambda 1, AFR/Lambda
  Target, ignition angle, injector duty and pulse width, ECT, IAT, battery voltage, fuel and oil pressure, trigger
  error counters, fuel and ignition cut %, fault codes, gear, closed loop trims.

## 16. Flaws to look for

- `Logger Armed` for the whole run: a start condition is never met, for example MAP Above set in gauge thinking, or
  `IO On` on an unused input.
- Everything logged at 1 kHz: the memory holds minutes and the failing run is overwritten.
- PC log used for a cut, a shift or a knock event: at 40 Hz one sample covers 25 ms, more than one engine cycle above
  4800 RPM.
- A lambda channel without its status and error channel. Two logs compared with different display units or different
  trim states.
- A log and a tune from different days: the logged cross hairs show the wrong cells. Log times taken as wall time
  across `Record Resume` markers.

## 17. Not documented

- The compaction method, and whether statistics or logs survive a factory reset.
- How the CSV is resampled when channels have different rates. One sample has 40 Hz for all; an export of an ECU log
  with mixed rates would show it.
- Whether the CSV contains section and marker names. The header lines that `Device Information` and the other detail
  options add were not seen.
- The rates offered in the ECU list; seen are 50 Hz and 1000 Hz in the help and 5, 20, 50, 100 and 500 Hz in samples.

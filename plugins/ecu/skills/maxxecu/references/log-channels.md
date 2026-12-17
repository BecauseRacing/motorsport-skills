# MaxxECU: log channels

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. IDs, names and file formats
- 2. Time axis and the limits of logging
- 3. Units
- 4. Channels by job
- 5. Values with a meaning
- 6. What to log for which job
- 7. Flaws to look for

What the channels mean and how to read them. Run `scripts/maxxecu_log.py channels LOG` for the
channels of one log; how to set up a log is in [logging.md](logging.md), what to do with a
symptom in [log-diagnosis.md](log-diagnosis.md).

Every ID, name, unit, resolution and defined range in section 4 comes from MTune's channel
definition file [mtune: ecuRealtimeDataDefinitions.xml]. It holds about 1,900 channels, each with
an ID, a unit or unit class, a scale and often a `lookup` that gives value meanings. Pass the
MTune program folder as `--mtune DIR` to the script to use the whole file.

## 1. IDs, names and file formats

- A log header cell is `Name [ID]`, for example `RPM [61]` [log] [help: mtune-file_formats].
  The ID is the channel's index in the definition file. The CSV export has the same header with
  commas [help: mtune-file_formats].
- Match channels by ID, never by name. Names change between MTune versions, carry user text
  (`BT Switch 7 (Switch 7) [781]`, `PDM1 Out 4 (fuel pump) State [675]` in the sample log
  [log]), and the definition file writes `{x}` where the user's label goes.
- A table axis in a tune names its channel by the same ID (`AxisDataSource`), so a log can be
  placed on a table without guessing [maps: VE Table 1 data].
- `.MaxxECU-Log` and `.maxxlog` are the same tab-separated file; the second name only avoids
  mail filters [help: mtune-file_formats]. Each row ends with a tab; lines end in CRLF [log].
- `.MaxxECU-Zip-log` is a zip with the log and a tune. For a PC log the tune is the one in the
  ECU when the log started; for a downloaded ECU log it is the tune read right after the
  download, which may not be the tune that ran [help: mtune-file_formats].
- A plain log holds no tune and no units. MTune shows it with the tune that is open at the time
  [help: mtune-log_viewer]. MTune 1.154 added "a new compression format" for logs and 1.158 saves
  live logs in "the new log format" and changed the log package format
  [help: software_releases-1_154, software_releases-1_158]. Its layout is not documented. The
  script reads text only (also inside a standard zip); on binary data it stops and says to open
  the file in MTune's log viewer and save it again as `.MaxxECU-Log` or CSV
  [help: mtune-file_formats, software_releases-1_122].
- A CSV saved with a decimal comma and comma separators cannot be split; the script refuses it.
  A decimal comma in a tab or semicolon file is read. A header that appears again inside the file
  (two logs pasted together) is reported as a join, and time runs on across it.
- The ID 71 "Last error code" is defined twice in the file; only the second definition carries
  the code texts [mtune: ecuRealtimeDataDefinitions.xml].

## 2. Time axis and the limits of logging

- `Log Timestamp [498]` holds the milliseconds since the previous row, resolution 0.01 ms
  [mtune: ecuRealtimeDataDefinitions.xml]. It is not an absolute time. In the sample log the
  steps are 100 to 103 ms at a 10 Hz setting, and the first row holds -0.01 [log]. Add the
  steps from row 1 on; ignore row 0.
- The ECU logger is a low-priority task: under load it falls behind the set rate, and MTune
  builds the time axis from the timestamp channel [help: settings-configuration-ecu_logging_settings].
  Without 498 every duration and rate is a guess. Since MTune 1.146 the timestamp is added to
  the ECU log list automatically [help: software_releases-1_146].
- The ECU stores a value only when it changes and fills the gaps on download; rows show the
  last value again [help: settings-configuration-ecu_logging_settings]. A run of equal values
  is therefore normal for slow channels and is not proof of a stuck sensor. A per-channel speed
  limit ("Full", "Limit to 10Hz", "Limit to 100Hz") holds a channel slower than the log rate
  [help: settings-configuration-ecu_logging_settings].
- Channel counts disagree between sources: earlier units 44 and REV7 and newer 118 channels
  [help: settings-configuration-ecu_logging_settings], up to 170 selected channels or "All
  values" on GEN2 TRACK and RACE [help: settings-configuration-ecu_logging_settings], "max 144
  channels" in the quick start table [pdf: quickstart p3]. The tune matches 44 `Logging CHn`
  settings, a `Logging CH Count` of 1 to 118, and 170 `LoggingV2 CHn` settings, the last ones
  added in 1.139 together with `Logging Everything Enable` [mtune: ecuSettingsDefinitions.xml].
  `LoggingV2 CHn` takes IDs 0 to 1023 [mtune: ecuSettingsDefinitions.xml], while channel IDs go
  higher (Lambda C [1194]); whether those can be logged in the ECU is not documented.
- Rate: up to 1000 Hz in the ECU [pdf: quickstart p3] [help: settings-ignition-knock_control].
  `Logging Frequency` is defined as 1 to 100 [mtune: ecuSettingsDefinitions.xml]; the base maps hold
  10 (127 maps), 25, 20, 50, 75, 100 and, in three maps, 101 to 103 [maps: Logging Frequency], so
  the stored number is not simply Hz above 100.
  The PC live logger runs at about 25 Hz [help: settings-ignition-knock_control] and records
  every channel whether shown or not [help: mtune-live_logger].
- The ECU writes in 4 kB blocks: a short log at a slow rate can produce no file. It keeps 16
  files (8 on V1) and deletes the oldest when memory fills
  [help: settings-configuration-ecu_logging_settings].
- The PC live logger starts by itself above 80% TPS and re-arms below 20% TPS and 2000 RPM
  [help: mtune-live_logger]. Its "save last 10 min" keeps only the end.
- Engine runtime [69] and ECU on time [124] stop counting at 3200 s [help: advanced-realtime_data].
- The default GEN2 tune has `Logging Everything Enable` 1 and a 41-channel selected list: RPM,
  IAT, CLT, TPS, MAP, battery, Lambda, run times, 5 V, CPU temp, error count and code, fuel duty,
  the fuel trims, Lambda target [81], Fuel cut [100], Lambda corr A [102], Acc enrichment [106],
  ignition angle, correction and cut, the sync counters, idle and boost duty
  [mtune: default2.MaxxECU-save]. 1 is read as "All values" (inferred from the name; GEN2 TRACK and
  RACE only [help: settings-configuration-ecu_logging_settings]); the list then does not limit the
  log. 97 of the 165 base maps that hold it have 1 [maps: Logging Everything Enable]. With "selected values"
  the list above leaves out the cut reasons, Lambda target error, VE and knock.
- With "Always on" the ECU starts a new file at each ECU reset
  [help: settings-configuration-ecu_logging_settings]. A reset inside one file (ECU on time [124]
  falling back) therefore points to a PC log; `events` reports it as `restart`.

## 3. Units

- Pressure, temperature, speed and volume channels have a unit class, not a fixed unit:
  `abspressure` (MAP [20], Baro [95], Boost Target MAP [280]), `relpressure` (fuel [499], oil
  [804]), `temp`, `speed` [mtune: ecuRealtimeDataDefinitions.xml]. The script assumes kPa
  absolute, kPa gauge, C and km/h.
- Since MTune 1.146 the ECU logs metric data and the display unit is chosen per class; older
  MTune had a setting that logged US imperial, and a checkbox opens such old files
  [help: settings-configuration-mtune_settings]. A CSV export can use the display units
  (1.148) [help: software_releases-1_148].
- So check the numbers before trusting them: CLT around 190 while hot is F, MAP near 14 with the
  engine off (or a median under 16 while running) is psi, oil pressure near 4 is bar and near 50
  is psi. `info`, `channels`, `events` print "UNITS?" for these; `ve` refuses to run until they
  are resolved.

## 4. Channels by job

Unit `%`, `ms`, `deg` as defined; `kPa a` = abspressure class, `kPa g` = relpressure class.

### 4.1 Engine and sensors

| ID | Name | Unit, resolution | Notes |
| --- | --- | --- | --- |
| 61 | RPM | rpm, 1 | |
| 20 | MAP | kPa a, 0.1 | VE axis in most base maps [maps: VE Table 1 data] |
| 19 | Throttle position | %, 0.1 | 0 in every row of the sample log while [204] moves [log] |
| 95 | Baro pressure | kPa a, 0.1 | MAP sampled at power-up, except V1 [help: advanced-realtime_data] |
| 17, 18 | Intake air temp, Coolant temp | temp, 0.1 | |
| 21 | Battery voltage | V, 0.01 | |
| 5 | Lambda | 0.001, 0.3..2.4 | average of the sensors when two or more [help: advanced-realtime_data] |
| 110, 111 | Lambda A, Lambda B | 0.001 | banks C to H are 1194 to 1199 |
| 404 | AFR | 0.01 | lambda times the selected fuel's stoich [help: advanced-realtime_data] |
| 6, 109 | Lambda Rich/Lean A, B | -1..1 | narrowband state |
| 103, 1314, 76 | TPS Rate, MAP Rate, RPM rate | %/s, kPa/s, rpm/s | rates the closed loop uses to pause [help: settings-fuel-lambda_control] |
| 69, 124 | Engine runtime, ECU on time | s, 0.1 | stop at 3200 s |
| 487 | Rev-limit RPM | rpm | the limit in force now [help: advanced-realtime_data] |

### 4.2 Fuel model and lambda

The model is VE x MAP x corrections / lambda target = fuel load % [help: information-fuel_calc_model].

| ID | Name | Unit | Notes |
| --- | --- | --- | --- |
| 70, 1315 | VE table 1, VE table 2 | %, 0.1 | the table value at this point: proves which tune ran |
| 93, 1316 | Adjusted VE 1, 2 | % | VE plus enabled adjustment tables [help: advanced-realtime_data] |
| 91, 92, 807 | Extra Fuel Table 1, 2, 3 | % | 4 to 9 are 1232 to 1234 and 1362 to 1364 |
| 273, 393 | Fuel load primary, secondary | %, 0.1, to 3200 | can exceed 300% on turbo engines [help: information-fuel_calc_model] |
| 63, 568 | Fuel pulse primary, effective | ms, 0.001 | secondary 262, 569 |
| 64, 263 | Fuel duty primary, secondary | %, 0.1 | |
| 501, 502 | Deadtime primary, secondary | ms, 0.001 | |
| 49 | Fuel angle | deg BTDC | |
| 65, 66, 67, 68, 26 | IAT, Baro, CLT, ASE, EGT trim | %, 0.1 | |
| 79 | Total fuel trim | % | |
| 123, 1317 | Long term trim 1, 2 | %, -30..30 | fuel adaptation |
| 106 | Acc enrichment | %, 0.1 | non-zero = transient fuel added |
| 107 | Acc-enrich TPSDot trigger | %/s | |
| 81, 1371 | Lambda target, Lambda target 2 | 0.001, 0.4..2.4 | after extra tables and limits [help: settings-tuning-lambda_table] |
| 589 | Lambda target error | 0.001 | help: target minus measured [help: advanced-realtime_data] |
| 670 | Lambda corr state | | 0 Off, 1 Active, 2 Hold |
| 102, 112 | Lambda corr A, B | %, 0.1 | banks C to H are 1200 to 1205 |
| 806 | Total Fueling Target Error | %, 0.1 | lambda/target plus correction: how far VE is off [help: advanced-realtime_data] |
| 664, 665 | Fueling Target Error Bank A, B | % | |
| 100 | Fuel cut | %, 1 | how much fuel is cut [help: advanced-realtime_data] |
| 584 | Fuel cut reason | bit field | section 5 |
| 125 | Fuel Stoich AFR | 0.1 | |
| 499, 500 | Primary, Secondary fuel pressure | kPa g, 0.1 | differential over the injector, per the Fuel pressure reference setting [help: settings-fuel-pressure_sensor] |
| 557, 558 | Primary, Secondary fuel pressure error | kPa g | actual minus target [help: settings-fuel-pressure_sensor] |
| 246, 813 | Ethanol concentration, used | %, 0.1 | |

Lambda correction is applied before the fuel reaches the engine, so the measured lambda already
contains it. The VE error is therefore measured/target plus the correction; MTune's autotune
moves the correction into the VE table and so "zeroes" it [help: mtune-autotune_local]. The
script's `ve` uses (lambda / target) x (1 + corr/100). When the controller pauses, the
correction is held, not reset; the deactivation type "off" instead removes it
[help: settings-fuel-lambda_control]. Log Lambda corr state [670] to know which.

The sign of [589] is unclear: the help writes target minus measured, while its screenshot shows
+0.020 next to a target of 1.000 in an example whose measured lambda is 1.022
[help: advanced-realtime_data, mtune-autotune_local]. Compute the error from [5] and [81].

### 4.3 Ignition

| ID | Name | Unit | Notes |
| --- | --- | --- | --- |
| 60, 1382 | Ignition angle, Ignition angle 2 | deg BTDC, 0.1, -50..60 | |
| 1368 | Main Ignition Table | deg | the table value at this point |
| 80 | Total ignition correction | deg, 0.1, -20..20 | logged at -20.2 in the sample, outside its range [log] |
| 514, 515, 516 | Extra Ignition Table 1, 2, 3 | deg | 4 to 6 are 1365 to 1367 |
| 551, 552 | CLT correction, IAT correction | deg | |
| 479, 1384 | Knock correction, 2 | deg | retard in force now [help: settings-ignition-knock_control] |
| 553, 554, 555, 556 | Launch, Rev-limiter, Traction, Shiftcut correction | deg | |
| 550, 275, 508, 928 | Antilag, Nitrous, Power mgm., Acceleration correction | deg | |
| 101 | Ignition cut | %, 1 | |
| 585 | Ignition cut reason | bit field | section 5 |
| 590 | Retard reason | bit field | section 5 |
| 104, 105 | Target dwell, Real dwell | ms, 0.001 | |
| 183 | Ignition delay angle | deg | |
| 1644 | Total Ign Retard for Torque Estimation | deg | |

`match` assumes Ignition angle = Main table + Total ignition correction [assumed]; the files do
not say whether idle ignition control is part of [80].

### 4.4 Knock

| ID | Name | Notes |
| --- | --- | --- |
| 486, 1383 | Knock correction accumulated, 2 | the stored retard, capped by the max accumulated retard [help: settings-ignition-knock_control] |
| 475, 476, 962..971 | Knocklevel Cyl 1..12 peak | highest value of the last 200 ms; use for the threshold table [help: settings-ignition-knock_control] |
| 477, 478, 972..981 | Knocklevel Cyl 1..12 fast | the value knock control uses; needs ECU logging at 1000 Hz [help: settings-ignition-knock_control] |
| 656 | Knocklevel All Peak | |
| 488 | Knock Count | rises with each detected knock |
| 655 | Last knock cylinder | |
| 669 | Knock Detected | |
| 815 | Knock Sensitivity | |
| 1620 | Knock Control Active | knock safety pauses 200 ms during launch or cuts above 20% (1.157) [help: settings-ignition-knock_control] |

### 4.5 Trigger and sync

| ID | Name | Notes |
| --- | --- | --- |
| 38 | In Sync | 1 while cranking or running; 0 = no injection and no spark [help: solutions_and_faq-trigger_problems] |
| 36, 37 | Trigger counter, Home counter | both must rise while cranking [help: solutions_and_faq-trigger_problems] |
| 39 | Lost sync count | |
| 40 | Last sync error | |
| 50 | Home position | % |

### 4.6 Boost, idle, VVT, e-throttle

| ID | Name | Unit | Notes |
| --- | --- | --- | --- |
| 280 | Boost Target MAP | kPa a | |
| 119, 801 | Boost solenoid duty, Boost openloop duty | % | |
| 496 | Boost Pressure Error | kPa g, 0.01 | |
| 73, 281 | Active boost table, Boost Stage | | |
| 385, 386, 387 | Boost PID P, I, D Term | % | |
| 214 | Wastegate/Dome Pressure | kPa a | |
| 818 | Idle Target RPM | rpm | |
| 562, 564 | Idle RPM error, Idle Fast Ctrl error | rpm | |
| 72, 563 | Idle ctrl duty Ign, Idle ctrl duty Air | % | |
| 77 | Idle step position | steps | |
| 151, 152, 153 | Idle PID P, I, D | | |
| 188, 189 | Intake, Exhaust cam 1 position | deg, 0.1 | 999.9 = invalid; cam 2 is 190, 191 |
| 198, 199 | Intake, Exhaust cam target angle | deg | |
| 1667, 1668 | Intake, Exhaust cam 1 target error | deg | |
| 192, 193 | Intake, Exhaust cam 1 ctrl duty | %, -100..100 | |
| 1404, 1405 | Intake, Exhaust cam 1 active | 0/1 | |
| 204, 205 | Main, Backup throttle 1 position | % | throttle 2 is 481, 482 |
| 206, 207 | Main, Backup pedal position | % | |
| 208, 408 | Target throttle position 1, 2 | % | |
| 489, 490 | Throttle 1, 2 target error | % | |
| 373, 374 | Pedal, Throttle 1 position sensor error | % | main/backup disagreement |
| 388 | Throttle 1 motor duty | %, -100..100 | |
| 510 | Throttle overload counter | | |

### 4.7 Engine monitoring, states, drivetrain, ECU

| ID | Name | Unit | Notes |
| --- | --- | --- | --- |
| 804, 805 | Engine Oil Pressure, Oil Temp | kPa g, C | |
| 1003, 1179 | Coolant Pressure, Crankcase Pressure | kPa g | |
| 247, 1180, 1217 | Fuel temperature, Fuel Level, Fuel Pump State | C, %, 0/1 | |
| 1230 | Exhaust Backpressure | kPa a | |
| 128..135, 367..370 | EGT 1..12 | C, 1 | 136 EGT Highest, 137 EGT Difference |
| 286, 288 | Antilag active, Launchcontrol stage | | |
| 289 | Shiftcut active | 0/1/2 | not engaged, up, down |
| 536, 537 | Warning System Active, Warning System Channel | 0..2, 0..16 | |
| 1107, 1110 | Speed Limiter Active, Launch RPM | | |
| 662, 663 | Clutch, Brake switch active | 0/1 | |
| 89, 90 | VSS Speed, VSS Gear | km/h, gear | gear -3 Park, -2 Unknown, -1 Reverse, 0 Neutral |
| 252, 256, 259 | Transmission Input RPM, Wheel Slip, Clutch Slip | rpm, %, % | |
| 16, 394 | 5V VRef, 5V2 VRef voltage | V | close to 5.00 V [help: advanced-realtime_data] |
| 1250, 395, 1251 | 12V 1, 2, 3 Voltage | V | |
| 78 | CPU temp | C | |
| 108, 71 | Error code count, Last error code | | count should be 0 [help: advanced-realtime_data] |
| 118, 469, 158 | Log Fail Counter, Log Overrun Cnt, Log Status | | logger health; meaning not documented |
| 498 | Log Timestamp | ms, 0.01 | section 2 |

## 5. Values with a meaning

A lookup applies to the raw number, before scaling [mtune: ecuRealtimeDataDefinitions.xml].

- Fuel cut reason [584] and Ignition cut reason [585] are bit fields; several bits can be set:
  1 Revlimit, 2 Antilag, 4 Traction, 8 Blip/Revmatch, 16 Speed limiter, 32 Launch, 64 Boost
  cut, 128 EGT cut, 256 Warning system cut, 512 Lean cut, 1024 Shift cut, 2048 Throttle
  safety, 4096 Commanded engine stop, 8192 GP limit, 16384 Overrun, 32768 Other; 0 = none
  [mtune: ecuRealtimeDataDefinitions.xml]. MTune shows them as text [help: mtune-engine_cut_and_retard_reasons].
  The sample log has 6 rows with fuel cut reason 1 at 7782 to 8008 RPM [log].
- Retard reason [590], bit field: 1 Antilag, 2 Extra table, 4 CLT corr, 8 IAT corr, 16 Launch,
  32 Rolling, 64 Revlimit, 128 Traction, 256 Shift cut, 512 Nitrous, 1024 Idle, 2048 Knock,
  4096 Crank, 8192 Locked, 16384 Acc, 32768 Overrun [mtune: ecuRealtimeDataDefinitions.xml].
- Lambda [5], A to H: 0.000 = no reading, 0.001 = sensor warming up, 0.002 = sensor error
  [mtune: ecuRealtimeDataDefinitions.xml]. These are states, not rich mixtures: exclude them from
  every lambda average, VE correction and lean or rich check. The script does so in every
  subcommand; a real lean reading above 1.6 is kept (the sample log shows 1.81 on a tip-in and
  2.19 at 950 RPM under load [log]).
- Cam positions [188] to [191]: 999.9 = invalid [mtune: ecuRealtimeDataDefinitions.xml]. In the
  sample log it is 999.9 in every row [log]. A 4D VE axis on cam position then reads the edge
  value.
- PDM output states: -0.1 (raw -1) = fault [mtune: ecuRealtimeDataDefinitions.xml].
- Last error code [71]: the help's code list [help: information-error_codes]. Code 46 is
  "Protection: N2O" in the help and "Oil P. Cut" in the MTune lookup; code 96 "Default
  Firmware" and 113 "User S1" are only in the lookup [mtune: ecuRealtimeDataDefinitions.xml].
- Lambda corr state [670]: 0 Off, 1 Active, 2 Hold [mtune: ecuRealtimeDataDefinitions.xml].

## 6. What to log for which job

| Job | Log at least | Why |
| --- | --- | --- |
| VE from lambda | 61, 20 (or the VE axis channels), 5, 81, 102, 670, 106, 100, 584, 18, 70, 498 | the tune's axes, target, correction, transients, proof of tune |
| Ignition and knock | 60, 80, 1368, 479, 486, 488, the peak per cylinder, 590, 498 | peak for thresholds, fast only at 1000 Hz |
| Cuts and limiters | 584, 585, 590, 100, 101, 487 | the reason, not only the amount |
| Sync | 38, 36, 37, 39, 40, 61 | a one-row drop of RPM to 0 is otherwise ambiguous |
| Fuel system | 499, 557, 20, 95, 64, 63 | [499] over MAP shows the regulator type and pump sag |
| Boost | 280, 20, 119, 801, 496, 385, 386 | target vs actual with the duty |
| E-throttle | 208, 204, 205, 206, 207, 489, 388, 374 | target error and sensor disagreement |
| VVT | 198, 188, 1667, 192, 1404 | |
| Idle | 818, 61, 562, 72, 563, 77 | |
| Health | 21, 804, 805, 18, 108, 71, 16, 78 | |

## 7. Flaws to look for

- A log without 498: time is invented. Without 81 and 102: a VE proposal cannot separate the
  table from the closed loop.
- A tune in a zip log treated as "the tune that ran": for ECU logs it is the tune at download.
  Check with `match`, or log VE table 1 [70].
- Status lambda values (0.001, 0.002) averaged as mixture.
- Cam position 999.9 treated as an angle.
- Throttle position [19] constant at 0 on an e-throttle engine; use [204] or the pedal [206] for
  transients [log].
- A rate threshold applied to step-held values: a slow channel changes in steps, so its
  derivative spikes. Use TPS Rate [103] or MAP Rate [1314] when logged.
- Old imperial logs or CSV exports in display units read as metric (section 3).
- Fuel pressure [499] read as rail pressure. It is the differential over the injector
  [help: settings-fuel-pressure_sensor]. In the sample log it is about 374 kPa at MAP 29 kPa and
  302 kPa at MAP 101 kPa, a slope of -1: a fixed regulator, not a failing pump [log]. A
  MAP-referenced regulator gives a flat line. `events` fits the line and flags drops below it.
- Comparing a log to a base map with the wrong cylinder count or VVT: `match` reports which
  checks differ. The sample log fails four of five decided checks against the Toyota Yaris 2NR-FE
  map (only "e-throttle in use" agrees); the logged-channel check is left undecided because that
  map has `Logging Everything Enable` 1 [log].
- A pressure sensor at the end of its range: MAP flat at its maximum while the boost target is at
  or above it reads as perfect boost control. `channels` flags a channel that sits exactly at its
  maximum for 0.5 s or more; `track boost` and `ve` warn [assumed threshold].

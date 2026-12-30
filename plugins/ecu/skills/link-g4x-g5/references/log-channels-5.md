# Link G4X and G5: log channels, part 5 (chassis, ECU status, CAN, GPS, config file names)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Gear detection
- 2. AC clutch control
- 3. Speed sources and slip
- 4. Starter, anti-theft, cruise
- 5. Automatic control
- 6. Torque converter
- 7. Steering, tyres
- 8. ECU status: supplies and H-bridges
- 9. ECU status: checks and counters
- 10. CAN inputs and CAN Aux
- 11. CAN bus errors
- 12. Dyno runtimes
- 13. Razor PDM and Link DI Driver
- 14. GPS and RTC
- 15. ECU logging, Wi-Fi, statistics
- 16. Names in the config file that the help does not describe
- 17. Help runtimes missing from the config file
- 18. Flaws to look for
- 19. Not documented

Units, state numbers in CSV files and sign rules: [log-channels.md](log-channels.md). "(csv)" marks a unit known only
from a sample export [web: sample-pc-log-csv]. Source of sections 1 to 7 unless marked:
[help: chassis_and_body_runtimes].

## 1. Gear detection

- `In Driving Gear`: `Yes` when gear is R, D, H, L or 1-8 **and** the clutch switch and the neutral/park switch are not
  active; `No` for 0, N, P, unknown (-), or with either switch active. It drives the idle drive trim and can be the
  idle speed lockout source on a car without a speed input.
- `Gear` (Status): `0` no gear, `1`-`8`, `P`, `R`, `N`, `D`, `H` high, `L` low, `-` unknown. Used by shift light, boost,
  gear shift control and `In Driving Gear`. A gear `K` exists for some detection modes from G4X 6.31.2 / G5 7.8.2
  [help: ecu_firmware_version_information]; the runtime page does not list it.
- `Gear Shifter Position` (Status): the same list plus `M` manual mode, `M-` shift down, `M+` shift up, `O/D Off`. Set by
  some vehicle CAN modes and by the `Auto` gear detection modes; used by Automatic Control.
- `Target Gear` (Status): with gear shift control on, the gear being shifted to, else the current gear; with stacked down
  shifts the **next** gear, not the last one. With Automatic Control on, the forward gear the shift tables ask for; the
  real gear may differ.
- `Gear Ratio Calc.`, RPM/kph: engine speed / wheel speed. Non-zero only in `RPM/Speed` mode.
- `Current Gear Ratio`: value of the gear ratio table for the current gear, **without** `Gear Normalise Ratio`.

`Gear Ratio Status` (calibration of RPM/Speed ratios): `OFF` detection off; `KPH < 15` too slow; `Calculating 1st Gear` to
`Calculating 8th Gear`; `Finished`; `No Speed Input` speed reads 0 kph; `Error - try again`.

## 2. AC clutch control

`AC Status` ("released" = clutch disengaged by this condition; Full = possible only in Full mode):

| State | Meaning |
| --- | --- |
| OFF | Turned off |
| Clutch Engaged | Compressor engaged |
| Clutch Delay | Waiting to engage or disengage |
| Pressure Low Lockout | Full: system pressure too low |
| Pressure High Lockout | Full: system pressure too high |
| Evaporator Cold Lockout | Full: evaporator at its minimum temperature |
| TPS Clutch Release | TPS (Main) above its limit |
| MAP Clutch Release | MAP above its limit |
| Inj DC Clutch Release | Injector duty above its limit |
| APS Clutch Release | APS (Main) above its limit |
| Startup Lockout | Engine speed below 400 rpm |
| Request OFF | AC request is off |
| Pressure Sensor Fault | Full: pressure signal fault |
| Temperature Sensor Fault | Full: evaporator signal fault |

`AC Clutch`: `OFF` output inactive or not set, `ON` active. `AC Request`: `Inactive`, `Active`, `Off` (not set up).
`AC Pressure` (pressure) and `AC Evaporator Temperature` (temp) are 0 unless Full mode has a source.

## 3. Speed sources and slip

| Runtime | Unit | Meaning |
| --- | --- | --- |
| LF/LR/RF/RR Wheel Speed | speed | Each wheel |
| **Driving Wheel Speed** | speed | Wheels **powered** by the engine; higher in a burnout |
| **Driven Wheel Speed** | speed | Wheels **not** powered: true rolling speed |
| Acceleration | km/h/s | Rate of change of the chosen source [help: speed_sources] |
| Slip | % | (Driving - driven) / driven. 100 = driving wheels twice as fast; -100 = driving wheels locked [help: percent_slip_calculation] |

"Driven" in Link terms is what many people call "undriven". Slip needs both sources; the display does not tell you
when one is `OFF` [assumed]. The config file names the same channels the other way round, see
[log-channels.md](log-channels.md) section 4.

## 4. Starter, anti-theft, cruise

`Starter Control`:

- `Engine Stopped` - not running
- `Cranking` - output active
- `Engine Running` - two internal states with the same text; the second one (Touch Start, Start/Stop) follows the release of the button
- `Failed to Start` - not started in the set time (Touch Start)
- `Engine Kill` - engine is being stopped: a lockout while cranking, or the button pressed while running
- `Off` - turned off
- `Startup Lockout` - start input active, a lockout blocks the starter

`Anti Theft`: `Inactive` on, not acting; `Active` engine blocked; `Off`. It combines the digital input and
`CAN Anti-Theft Request`: `OFF` engine may run, `ON` immobilised.

`Cruise Control Status`: `OFF` function off or not enabled by the on switch; `Enabled` ready; `Active` controlling speed.
The CAN Generic Dash stream has four more
cruise states ([can-stream.md](can-stream.md) section 6). `Cruise Set Speed` (speed): target once Active. `Cruise Set Switch`, `Cruise Resume Switch`, `Cruise Cancel Switch`,
`Cruise Decrease Speed Switch`, `Cruise On Switch`: input states.

## 5. Automatic control

Function: [transmission.md](transmission.md).

`Automatic Control Status`: `Off`; `Waiting` for a gear request; `Shifting`; `Re-Activation Timeout`; `Torque Converter Shift
Delay` (shift waits for the converter to unlock; only with positive values in that table).

`Active Shift Table`: `Table 1`, `Table 2`, `Table 3` (that pair of up and down shift tables); `Interpolate Between` (blend of
1 and 2 by the `Shift Table Ratio Table`); `Manual Control` (tables ignored because of M, M- or M+); `Dyno Mode`.

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Max Gear | gear | Highest forward gear allowed by mode and shifter. Can be below the actual gear while `Max DownShift RPM Table` blocks the down shift |
| Auto Shift RPM Target | rpm | End speed of the current shift, from `Shift End % of Shift Start Slip`. 0 when not shifting |
| Auto Shift RPM Target Error | rpm | Engine speed - target. 0 when not shifting |
| Transmission Temperature | temp | - |
| Line Pressure | pressure | - |
| Line Pressure Target | pressure | Closed loop line pressure only |

## 6. Torque converter

`Torque Converter Status`: `Inactive` lockup mode off; `Locked`; `Validation Time` no lockout, waiting; `Locking` and
`Unlocking` mostly with PWM control; `Lockout` see the next status.

`Torque Converter Lockout`:

| State | Meaning |
| --- | --- |
| No Lockout | Nothing blocks lockup |
| Force Enable | Force enable input active. Overrides the gear, temperature, speed, APS/TPS, load and slip lockouts [help: autocontrol_torqueconvlockup] |
| Force Disable | Force disable input active. Overrides force enable [help: autocontrol_torqueconvlockup] |
| Shifting Lockout | `Automatic Control Status` is not `Waiting` |
| Min Speed Lockout | Speed below the minimum for this gear |
| Gear Lockout | Gear below the minimum gear |
| APS/TPS Low Lockout | APS (or TPS, if `APS (Main) Source` = `None`) below the low lockout. Prevents lockup, does not force an unlock [help: autocontrol_torqueconvlockup] |
| APS/TPS High Lockout | The same input above the **high** lockout [help: autocontrol_torqueconvlockup]; the runtime page wrongly names the low setting |
| High Load Lockout | Load above `Max Load When Unlocked` while not locked, or above `Max Load When Locked` while locked [help: autocontrol_torqueconvlockup]; the runtime page has the two swapped |
| Transmission Temperature Lockout | Below `Min Transmission Temperature` |
| High Slip Lockout | `Clutch/TC Slip` above `Torque Converter Max Slip` |
| Dyno Mode | Dyno mode on and speed above `Dyno Mode Torque Converter Min Speed` |

`Clutch/TC Slip`, %: positive = engine faster than the gear says, negative = slower. Formula:

Each value below is a quotient shown as (quotient - 1) x 100%: 1.2 reads 20% [help: autocontrol_shifting].

- Automatic Control off: `Gear Ratio Calc.` / (gear ratio x `Gear Normalise Ratio`)
- On, with an rpm source (GP RPM 1-4): (engine speed / source rpm) / gear ratio. The ratio table must then hold real
  transmission ratios
- On, with a wheel speed source: (engine speed / source speed) / (gear ratio x `Gear Normalise Ratio`)

`Clutch/TC Slip`, `Max Gear` and the automatic control `Target Gear` came with G4X 6.30.2 / G5 7.7.2; `Target Gear` for gear shift control
with G4X 6.29.5 / G5 7.6.5 [help: ecu_firmware_version_information].

## 7. Steering, tyres

- `Steering Position`, `Steering Position ROC`: set only by CAN. The rate is **not** calculated from the position.
- `FL/FR/RL/RR Tyre Pressure`: set only by CAN, normally gauge pressure.

## 8. ECU status: supplies and H-bridges

Source of sections 8 and 9: [help: ecu_status_runtimes].

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Ignition Power | - | `OFF` USB power only; `ON` powered through the main pins. Only on USB-powered ECUs (Voodoo Neo 4, Neo 6, Pro V2, G5 Core plug-ins). When OFF, voltages read 0 and output states read Off |
| 12 Volt Internal (log: `12V Internal`) | V | Internal 12 V regulator |
| 3.3V Internal | V | Internal 3.3 V regulator |
| 5V Analog Supply (Status) | - | `OK`, `ERROR` (check wiring and sensors) |
| 5V Out | V | Sensor supply; should stay near 5 V. Fault page: about 4.9 to 5.1 V [help: ecu_fault_codes] |
| 8V Out | V | Should stay near 8 V |
| Internal H-Bridge Supply (log: `Aux 9/10 Supply`) | V | Also called Aux 9/10 Power. Without it the bridge outputs cannot work, nor drive high side |
| Internal H-Bridge 1 Status (older log: `Aux 9/10 Status`), Internal H-Bridge 2 Status | - | `OK`, `ERROR` (read the Fault status) |
| ECU Temperature | temp | Use between -20 and 70 deg C is recommended |

| ECU | Internal H-Bridge 1 | Internal H-Bridge 2 |
| --- | --- | --- |
| G4X Storm, Fury, Xtreme, G4X Topboard plug-ins | Aux 9/10 | - |
| G5 Voodoo Pro, Core plug-ins | Aux 9/10 | Aux 11/12 |
| G5 Voodoo Neo 4, Voodoo Neo 6 | Aux 3/4 | Aux 5/6 |
| G5 Voodoo Pro V2 | Aux 1/2 | Aux 3/4 |

`Internal H-Bridge 1 Fault`, `Internal H-Bridge 2 Fault`. With several faults the status **loops through them**, so read a
stretch of the log, not one sample:

- `OK`
- `Over-temperature shutdown`
- `Thermal Warning`
- `Over-current` (current limit is active)
- `Open load`
- `Short-circuit to ground output 1`, `Short-circuit to ground output 2`
- `Short-circuit to power output 1`, `Short-circuit to power output 2`
- `VPWR overvoltage`, `VPWR undervoltage`
- `Charge pump undervoltage`
- `SPI framing error`
- `IC Over Temperature/Under Voltage`

## 9. ECU status: checks and counters

| Runtime | Meaning |
| --- | --- |
| Fault Codes (Status) (log: `Fault Codes`) | State of all fault codes in one structure. In a log it shows one code at a time, in turn. See [fault-codes.md](fault-codes.md) |
| Fault Code Count | Number of fault codes now active |
| Fuel Calculation (Status) | `OK`; `ERROR LOW` clamped at its minimum; `ERROR HIGH` clamped at its maximum; `ERROR MAX DC` maximum injector duty reached; `ERROR Staged %` secondary + tertiary share above 100%, the excess is taken from the secondaries |
| Trigger 1&2 Arming (V) (log: `Trig1 Arming`, `Trig2 Arming`) | Measured arming voltage of each trigger |
| Dataflash Checksum (log: `DataFlash Checksum`) | State of the basemap and logging memory |
| Hardware Block 1, 2, 3 (Status) | Trigger hardware; trigger 1 arming hardware; trigger 2 arming hardware |
| Password Protection (Status) | Whether protection is active |
| Table Allocation (Status) | Fault while allocating tables |
| Aux 11-16 Driver Status | Problem with that driver |
| Database Error, Database ID Error | Problem in the settings and runtime database, and where |

The help gives no state list for the last six rows. A healthy-looking G4X sample shows `Hardware Block 1-3` = 1, `Aux 11-16
Driver Status` = 1, `DataFlash Checksum` = 0, `Database Error` = 3 with a changing `Database ID Error`
[web: sample-pc-log-csv], so do not call a non-zero value there a fault.

## 10. CAN inputs and CAN Aux

Source of sections 10 to 13: [help: can_runtimes].

| Runtime | Unit | Meaning |
| --- | --- | --- |
| CAN DI 1-16 (Status) | - | `Inactive` written, not active; `Active`; `Off` never written since power-up; `Fault` written before, but not in the last **2 s** |
| CAN DI1-8 Frequency (log: `CAN Freq 1`) | Hz | Last value written; 0 when never written or not updated for **2 s** [help: can_inputs_outputs] |
| CAN Analog 1-16 (log: `CAN An 1`) | as sent | The same rule |
| CAN TC Cylinder 1-12 (log: `CAN TC 1`) | temp | The same rule: 0 deg C (32 deg F) when not written within 2 s. 9-12 from G4X 6.26.11 / G5 7.3.11 [help: ecu_firmware_version_information] |
| CAN TC Maximum, CAN TC Minimum, CAN TC Average | temp | Over the valid channels only; 0 deg C when none is valid. From G4X 6.31.2 / G5 7.8.2 [help: ecu_firmware_version_information] |
| CAN Aux 1-16 (Status) | - | `Inactive`, `Active` (PWM: duty above 0), `Off` not set up |
| CAN Aux 1-16 Frequency (log: `CAN Aux 1 Freq`) | Hz | PWM only, else 0 |
| CAN Aux 1-16 Duty Cycle (log: `CAN Aux 1 Duty`) | % | PWM only, else 0 |

Numbers of these statuses, in CAN data: CAN DI `0` Inactive, `1` Active, `2` Off, `3` Fault [help: can_inputs_outputs];
most DI, Aux output, analog and limit statuses use `0` Inactive, `1` Active, `2` Off [help: dataforcan], so expect this
for CAN Aux [assumed: the page does not name CAN Aux].

A lost CAN message makes a CAN Analog, frequency or thermocouple input read **0**, not freeze (a CAN DI reads `Fault`).
In a log a CAN pressure or temperature that drops to exactly 0 is a timeout first.

## 11. CAN bus errors

For each of CAN 1 and CAN 2, each `OK` or `Error`: `Receive HW Buffer Overrun`, `Stuff Error`, `Form Error`,
`Acknowledge Error`, `Bit Recessive Error`, `Bit Dominant Error`, `CRC Error`, `Error Passive`, `Bus Warning`, `Bus Off`.
Counters: `Receive Error Counter`, `Transmit Error Counter`. Export headings are the same for both buses, without a bus
number [web: sample-pc-log-csv]: the order in the file is the only clue there.

## 12. Dyno runtimes

Written directly from CAN, for comparison with the ECU's own values; from G4X 6.31.2 / G5 7.8.2
[help: ecu_firmware_version_information].

`Dyno Engine RPM` (rpm); `Dyno RPM LF/RF/LR/RR` (rpm); `Dyno Power` (kW); `Dyno Torque` (Nm);
`Dyno Torque LF/RF/LR/RR` (Nm).

## 13. Razor PDM and Link DI Driver

Setup of both: [can-devices.md](can-devices.md). `PDM 1-4 Fault Flags` and `PDM 1-4 Status Flags` are bit words; a pin bit is 1
when in fault, or active:

| Bit | Value | Pin | Bit | Value | Pin |
| --- | --- | --- | --- | --- | --- |
| 0 | 1 | High Power Output 1 | 6 | 64 | ADIO 3 |
| 1 | 2 | High Power Output 2 | 7 | 128 | ADIO 4 |
| 2 | 4 | High Power Output 3 | 8 | 256 | ADIO 5 |
| 3 | 8 | High Power Output 4 | 9 | 512 | ADIO 6 |
| 4 | 16 | ADIO 1 | 10 | 1024 | ADIO 7 |
| 5 | 32 | ADIO 2 | 11 | 2048 | ADIO 8 |

- `PDM 1-4 HP Out 1-4 Current`, A: negative = current into the pin. `PDM 1-4 Temperature`, temp.
- `DI Driver 1-3 Number of Faults`: distinct faults, not occurrences. Over temperature and DCDC faults count here but appear in
  no fault word.
- `DI Driver 1-3 Inj1-2A/B Faults` bits: 0 (1) `LS Short A`, 1 (2) `LS Short B`, 2 (4) `Timeout A`, 3 (8) `Timeout B`,
  4 (16) `HS Short`, 5 (32) `Wiring Fault`. The config file has words for Inj 1/2, 3/4 and 5/6
  [pclink: DefaultParameterConfig.rtcr].
- `DI Driver 1-3 FP Faults` bits: 0 (1) `Short`, 1 (2) `Timeout`, 2 (4) `Wiring Fault`.
- `DI Driver 1-3 DCDC%`, %: load on the boost converter. **At 100% the injectors stop.**
- `DI Driver 1-3 Temperature`, temp. DI Driver support came with G4X 6.26.11 / G5 7.3.11
  [help: ecu_firmware_version_information].

## 14. GPS and RTC

GPS source: [help: gps_runtimes]. A selection of GPS runtimes is visible on G4X from 6.29.5
[help: ecu_firmware_version_information].

- `GPS Status`: `Off`; `Fault` module error; `Acquiring`; `Locked`; `Loss of Signal` works from the last position (see fix
  status); `Signal Fault` antenna problem or no antenna.
- `GPS Fix Status`: `None`; `Dead Reckoning` no satellites, estimated from accelerometer and gyro; `2D Fix` no height, speed in one
  plane; `3D Fix` dead reckoning still calibrating; `GNSS and Dead Reckoning` full solution; `Time Only`.

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Latitude, Longitude | deg | North and east positive, 7 decimals. On user CAN there is a built-in factor of 10^7 |
| GPS Height | length | Above the WGS84 ellipsoid |
| GPS Speed | speed | Velocity in 3D |
| GPS Heading | deg | 0 = true north |
| GPS Horizontal Accuracy, GPS Vertical Accuracy | length | Accuracy of position and height |
| GPS UTC Time | s | Help: seconds since 1 January 1960, no time zone. Two G5 logs do not fit that, they look like milliseconds of the GPS week: [network-gps.md](network-gps.md) section 7 |
| GPS Number of Satellites | count | Used for the fix |
| GPS Time Hour, GPS Time Minute | h, min | UTC + `Time Zone Offset`; no automatic daylight saving |
| GPS Time Seconds | s | The help heading repeats "GPS Time Hour"; the config file has `GPS Time Seconds` (4432) [pclink: DefaultParameterConfig.rtcr] |

`RTC Time Year`, `Month`, `Day`, `Hour`, `Minute` and seconds: only on Voodoo Neo 4, Neo 6, Pro, Pro V2 and Core plug-ins. `RTC Source`
= `PCLink` sets the clock from the computer on connection; = `GPS UTC Time` updates it while GPS is `Locked`, with
`Time Zone Offset` applied, and it runs on from the last value without a fix [help: rtc_runtimes].

## 15. ECU logging, Wi-Fi, statistics

States of `Logging Status` [help: ecu_logging_runtimes]:

| State | Meaning |
| --- | --- |
| OFF | Logging mode off, or not logging now |
| Logging | Writing data |
| Logger Armed | Ready, waiting for data |
| Logging Suspended | File full, paused for a moment |
| No Log Channels Selected | Nothing chosen to log |
| Error When Opening File | File problem |
| Error When Writing File | File problem |
| Memory Full | Memory is full |
| Memory Full: Overwriting | Oldest data is being overwritten |

`Log Memory Use`, %: at 100 the oldest data is overwritten [help: ecu_logging_runtimes].

States of `Wifi Status` [help: wifi]: `Setup` internal start; `Discovering` waiting for PCLink; `Connected`; `Disconnected` cannot be connected,
for example `Connection Mode` = `Disabled`; `Unavailable` no WiFi hardware.

ECU statistics (`ECU Controls > Show ECU Statistics`, Ctrl D) survive key off and are cleared with `Clear Statistics`
(which stores that change by itself) [help: ecu_statistics, ecustats]. Items [img: hmfile_hash_6be53763.png]: counts of RPM Limit, Launch Limit, MAP Limit, Speed Limit,
GP1 RPM Limit, GP2 RPM Limit, Traction Limit, Voltage Limit; Max Eng Speed, Max MAP, Max Primary Injection DC, Max IAT, Max Primary
Injection PW, Max ECT, Max ECU Temperature, Max Voltage; Eng Running Time, Engine Starts, Stores, Knock Counter, Rotary Oil Pump Err.
One noisy sample sets a maximum (the screenshot shows 57792 rpm), so confirm a maximum in a log.

## 16. Names in the config file that the help does not describe

From a scripted comparison of the 1,148 parameters with the help pages; 142 entries have no description. Name, then `DataId`
[pclink: DefaultParameterConfig.rtcr]. Group headings are [assumed] from the names.

| Group | Parameters |
| --- | --- |
| Table cell tracking (GP) | GP Table 1-8 cell Track (3135-3142), 9-10 (3165-3166), 11-12 (3184-3185), 13-30 (3086-3103), 31-45 (3557 to 3641 in steps of 6) |
| Table cell tracking (other) | Zn_Fuel (1006), Zn_Ign (1008), Zn_Fuel Table2 G4 (1009), Zn_Ign Table2 G4 (1010), Accel Fuel Sens Table Active Zone (283), Gear grid position/Active zone (710), Cell track Arming (1189), Eng Temp strig grid posn (3031), Fuel Phase strig grid posn (3062), Accel Cold grid position (3104), Accel Table grid position (3105), IAT Table grid position (3116), Inj DeadTime cell Track (3132), Accel Load Cell track (3143), WU Table cell Track (3875), IAT Correction Fuel cell Track (3876), Dwell Table cell Track (3877), AFR Cell Track (3878), NV Table 1-5 cell Track (1665, 3732, 3760, 3884, 3891) |
| Trigger scope traces | Trig 1 (3), Trig 2 (4) |
| Triggers and cams | Engine Sync status (1130), Cam Angle #9 to #16 (284-291) |
| Outputs beyond the help | Aux17-Aux20 (1034-1037); frequency, duty and status of Aux Ign 9-12 / Inj 13-16 (850-853, 858-861, 2847-2850, 2857-2860) |
| PID display | PID Display P, I, D RTV (3784, 3785, 3786), FF RTV (3769), Max I RTV (3758), Min I RTV (3759) |
| Fuel and pressure | GDI Pump Control Status (1041), Dual Fuel Switch (1797), Ethanol Percentage (STATISTICS) HIDDEN (1276) |
| Gear and transmission | Max Downshift RPM (2090), Blip Response Time (2109), Gear Normalising value (2652), Gear Shifter Position Over Drive Status (2720), Transmission Temperature RTV (2734), Transmission Line Pressure RTV (2735) |
| Throttle raw and compare | TPS Raw a/d (1077), TPS Comp Err (1667), FPS Comp Err (1668) |
| Position-matched, see note | ISC CL Trim (1707), Ideal Torque (1845), Min Torque (1853) |
| ECU internals | Memory ECC Error (1079), Spare 1-5 (1086-1090), Spare6 (1093), Idle Time Calculation (838), Minimum Stack Remaining (1144), SPI Bus Error (SPI task timeout) - NOT BEING USED ATM (2110), Flywheel Suppy (2145), PCLinkConnect (2302), ECU Type (2384), Authentication Number (2427), StartUploadFlag (2654), Upload BaseAddr (2655), Upload Size (2656), Debug Frequency (3902), Debug Module (3903), Debug Phase (3904) |
| GPS, Wi-Fi | GPS Number of Visible Satellites (4434), Wifi Status Runtime (4437; described on another help page, section 15) |

- Note: by position in the parameter list these three are the help's `Lambda Target Error`, `Estimated Torque` and
  `Trq. Red. Ethrottle Trim`, see [log-channels.md](log-channels.md) section 4.
- Pins the help counts lower than the config file: DI 12-13 duty and frequency, DI 12-16 status; Aux 11-16 duty and frequency; Aux
  Inj 9-12; AN Volt 17-23. They belong to larger ECUs [assumed].
- Sample export headings for internals: `CPU Idle Percent`, `Flywheel Supply` (V), `Debug Module`, `StartUploadFlag`,
  `Spare 1 - MAP` to `Spare6 - GDI I` [web: sample-pc-log-csv]. They have no tuning meaning. `CPU Idle Percent` is of
  interest with fault code 120.
- The PID display values are logged as `Proportional`, `Integral`, `Derivative`, `Feed Forward`, `Max Integral` and
  `Min Integral` [web: sample-pc-log-csv] [assumed: matched by meaning].

## 17. Help runtimes missing from the config file

These have no entry of a matching name in `DefaultParameterConfig.rtcr`:

| Help runtime | Finding |
| --- | --- |
| Injection Timing (Sec) | No entry |
| MisShift Down Counter | No entry, but `DataId` 167 is in `RecordIDs` directly before `GearShift MisShift Up Counter` (166) [pclink: LoggingOptions.xml] |
| First Crank Prime | No name match; probably `FP Speed (%DC)` (1342) by position [assumed] |
| Ethanol Sensor Status | No name match; probably the second `CAN Anti Theft Request` (1270) by position [assumed] |
| Torque Management Cut % | No name match; probably `Torque Estimate` (1852) by position [assumed] |
| Lambda Target Error, Estimated Torque, Trq. Red. Ethrottle Trim | No name match; see the note in section 16 |
| DI Fuel Pressure Target | Present only as a second `DI Rail Pressure` (1022) [assumed: by position] |

`RecordIDs` in `LoggingOptions.xml` holds 1,056 ids. Four of them (0, 167, 4440, 4442) have no entry in the config file
[pclink: LoggingOptions.xml] [pclink: DefaultParameterConfig.rtcr].

## 18. Flaws to look for

- `Driven Wheel Speed` read as the powered axle: slip gets the wrong sign, fuel per distance the wrong base (section 3).
- A CAN sensor at exactly 0 treated as a real reading (section 10).
- One sample of an H-bridge fault treated as the full list (section 8).
- `Fuel Calculation` = `ERROR Staged %`: the two staging tables sum to more than 100% (section 9).
- `Gear` = `-` or 0 under load while a gear table (boost, traction, launch) depends on it (section 1).
- `5V Out` dips together with several analog sensors: one shared supply fault, not several sensor faults (section 8).
- `DI Driver DCDC%` close to 100 at high speed (section 13).
- Statistics maximum taken as a real engine speed or duty (section 15).

## 19. Not documented

- State texts of `Hardware Block 1-3`, `Dataflash Checksum`, `Password Protection`, `Table Allocation`, `Aux 11-16 Driver Status`,
  `Database Error`.
- `Engine Sync status` (config file display range 0 to 4) [pclink: DefaultParameterConfig.rtcr]: a useful channel, but its states are
  not described. A log of a start with `Trigger 1 State` beside it would settle them.
- The length units of `GPS Height` and the two accuracies.

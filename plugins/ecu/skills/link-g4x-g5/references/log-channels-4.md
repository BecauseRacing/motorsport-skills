# Link G4X and G5: log channels, part 4 (idle, throttle, boost, knock, VVT)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Idle speed control
- 2. Electronic throttle: values
- 3. Electronic throttle: TPS Cal Status
- 4. Boost control
- 5. Knock control
- 6. VVT control
- 7. Flaws to look for
- 8. Not documented

Units, state numbers in CSV files and sign rules: [log-channels.md](log-channels.md). "(csv)" marks a unit known only
from a sample export [web: sample-pc-log-csv].

## 1. Idle speed control

Source of this section unless marked: [help: isc_runtimes]. Function: [idle.md](idle.md).

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Idle Position | % | Actuator position in its full range |
| Idle Base Position | % | Table value before any trim (AC, startup, fan, closed loop) |
| Idle Target | rpm | Updated only with closed loop idle or idle ignition |
| Idle Target Error | rpm | Engine speed - target; the same limitation |

`Idle Status`:

| State | Meaning |
| --- | --- |
| OFF | Not set up or off |
| OFF: RPM = 0 | On, engine not running |
| Startup | Actuator in its startup position |
| Startup Decay | Started, startup offset is decaying |
| Open Loop Mode | Open loop |
| Dashpot Hold Time | Just entered idle control, full dashpot correction |
| Dashpot Decay Time | Dashpot correction decaying |
| Hold - Throttle Open | Throttle or pedal past the `APS/TPS Lockout`: idle control not active |
| RPM Lockout | Speed above `RPM Lockout`: not active |
| Hold - Speed | Speed lockout active |
| Hold - MAP | MAP above `MAP Lockout` |
| RPM Target | Closed loop, inside the RPM deadband |
| Active | Closed loop, correcting |
| ISC Override | Anti-lag or cyclic idle controls the actuator |

Another help page also lists `Crank % DC` (crank position) and writes `Hold - RPM Lockout`
[help: idlespeedcontrol]; expect either wording.

`Ignition Idle Status`:

| State | Meaning |
| --- | --- |
| OFF | Turned off |
| Inactive | On, but locked out or overridden by anti-lag or cyclic idle |
| Active | Operating |
| Min Ignition | At the minimum angle clamp |
| Max Ignition | At the maximum angle clamp |
| Hold - Throttle Open | Past the `APS/TPS Lockout` |
| RPM Lockout | Speed above `RPM Lockout` |
| Hold - Speed | Speed lockout active |
| Hold - MAP | MAP above `MAP Lockout` |

## 2. Electronic throttle: values

Source of sections 2 and 3: [help: ethrottle_runtimes]. Function: [ethrottle.md](ethrottle.md).

| Runtime | Unit | Meaning |
| --- | --- | --- |
| TPS (Main), TPS (Sub) | % | Plate travel, 0 closed, 100 open, from each sensor |
| APS (Main), APS (Sub) | % | Pedal travel, 0 released, 100 pressed |
| E-Throttle 1 Target | % | Table value + trims. Help: while E-throttle idle control is active the plate follows the **idle target**, but this runtime still shows the table value. One log differs, see below |
| E-Throttle 1 Active Table | - | Target table in use |
| E-Throttle 1 Motor DC | % | Positive opens, negative closes |
| APS Error Accumulator | % | Counts up while APS Main and Sub differ by more than 6%. 100 = fault 77 |
| TPS Error Accumulator | % | The same for TPS Main and Sub. 100 = fault 76 |
| TPS/Target Error Accumulator | % | The same for TPS (Main) and target. 100 = fault 75 |
| TPS 2(Main), TPS 2(Sub) | % | Second throttle |
| TPS 2 Delta | %/100ms | Rate of change for the second throttle (the help text says "TPS (Main)") |
| E-Throttle 2 Target | % | Equals the E-Throttle 1 target when `Target Table` = `E-Throttle 1 Target` |
| E-Throttle 2 Motor DC | % | As for throttle 1 |
| TPS 2 Error Accumulator | % | 100 = fault 98 |
| TPS 2/Target Error Accumulator | % | 100 = fault 95 |

`E-Throttle 1 Target` at idle, observed in ECU Log 2024-02-8 (G5 Voodoo Pro, firmware 7.2.5), pedal at 0.1%: 21.0% for
almost 2 s after 400 RPM, then a straight fall of 2.5%/s to 16.6% at the stall, and 21.0% again at the next cranking, with
the plate following [web: sample-ecu-log-llg5]. That looks like the idle startup offset and its decay inside the target
[assumed], against the help text.

`Fault Delay` sets how fast the accumulators run. A rising accumulator is the early warning in a log before the throttle
shuts down. Fault numbers: [fault-codes.md](fault-codes.md). Accumulators exist from G4X 6.19.37
[help: ecu_firmware_version_information].

## 3. Electronic throttle: TPS Cal Status

These error numbers belong to the calibration only, they are not ECU fault codes [help: electronic_throttle_tps_setup].
The list skips 4, 8, 9, 12 and 13.

| State | Meaning or remedy |
| --- | --- |
| OFF | Not running |
| Starting Calibration | Settings look right; power to the plate starts to rise |
| Moving Throttle plate closed | Moving to closed |
| Holding Throttle Plate | Plate stopped; ECU checks that this is the end stop |
| Calibrating closed position | Storing closed values of Main and Sub |
| Throttle plate is opening | Moving to open |
| Calibrating open Position | Storing open values of Main and Sub |
| TPS Calibrated | Success |
| Error 1: E-Throttle Relay NOT selected | Set `EThrottle Relay` in the E-Throttle Setup window |
| Error 2: TPS (Main) NOT selected | Set the TPS (Main) input |
| Error 3: TPS (Sub) NOT selected | Set the TPS (Sub) input |
| Error 5: No TPS (Main) movement | Min or Max DC Clamp reached without plate movement |
| Error 6: Limited TPS (Main) movement | Sensor range over the full travel below 1 V |
| Error 7: Limited TPS (Sub) movement | The same for Sub |
| Error 10: TPS (Sub) is in fault state | Its analog input is in fault |
| Error 11: TPS (Main) is in fault state | Its analog input is in fault |
| Error 14: No H-Bridge defined | Set `PWM Output` |
| Error 15: H-Bridge is not configured correctly | H-bridge configuration problem |
| Error 16: H-Bridge polarity is reversed | Change the `Active State` of the first auxiliary used by `PWM Output` |
| Error 17: Cannot Calibrate - RPM NOT zero | Engine is running |

## 4. Boost control

Source of this section: [help: boost_control_runtimes]. Function: [boost.md](boost.md).

`Boost Status`:

| State | Meaning |
| --- | --- |
| OFF | Turned off |
| RPM Lockout | Off, speed too low |
| MAP Lockout | Off, MAP too low |
| Open Loop | Open loop mode |
| Dome Control | Dome pressure mode |
| Deadband | Dome pressure inside the deadband of the target |
| CL-Stage 2 Active | Proportional and derivative act |
| CL-Stage 3 Active | Proportional and integral act |
| Integral Clamp Active | Integral duty at its clamp: the boost target cannot be reached |
| MAP Limit | Dome mode `MAP Limit` exceeded, boost is driven to minimum |
| Stage 1 (Pre-Spool) | Pre-spool duty applied |

| Runtime | Unit | Meaning |
| --- | --- | --- |
| WGate DC | % | Final duty of the boost output. Negative in dome mode = bleed solenoid active |
| Boost Base DC | % | Open and closed loop: table value before the ECT, IAT, GP and gear trims |
| Active Boost Table | - | Duty table (and target table in closed loop) in use |
| Boost Target | pressure | Closed loop or dome target. **0 in open loop** |
| Boost Target Error | pressure | Target - boost pressure source (or dome pressure). 0 in open loop |
| Boost - Proportional | %DC (csv) | P part. 0 in open loop |
| Boost - Integral | %DC (csv) | I part. 0 in open loop |
| Boost - Derivative | %DC (csv) | D part. 0 in open loop |
| ECT WGate Trim, IAT WGate Trim, Gear WGate Trim, GP WGate Trim | % (csv) | Duty trims, open and closed loop only |
| Dome Pressure | pressure | Dome mode only |

The help swaps two texts: it describes `Boost - Derivative` as the proportional part and `Boost - Proportional` as the
derivative part. Whether only the text or also the runtimes are crossed is open. Test: a steady error gives a steady P
part and a D part near zero.

`Boost Status` shows active lockouts in open loop mode from G4X 6.18.8 [help: ecu_firmware_version_information].

## 5. Knock control

Source of this section: [help: knock_control_runtimes]. Function: [knock.md](knock.md).

`Knock System Status`:

| State | Meaning |
| --- | --- |
| Active | Working |
| Lockout - RPM Low | Below `RPM Low Lockout` |
| Lockout - RPM High | Above `RPM High Lockout` |
| Lockout - TPS Low | Below `TP Low Lockout` |
| Lockout - TPS Delta | Throttle opened or closed suddenly |
| Lockout < 500 RPM | Cranking |
| Error | Failed to initialise; restart the ECU |
| Startup Lockout | Disabled during engine startup |
| OFF | Turned off |
| Disabled | Disable input active |
| Lockout - Launch Control | Launch armed and its limit active |

`Knock Load Status`, only in the normalised modes (`Normalised Ign`, `Normalised Fuel`, `Normalised Ign & Fuel`):

- `Stable` - rpm and load steady. The help words this backwards ("settings are below their runtimes"); by the other
  states it means that all deltas are below their levels.
- `Changing RPM` - speed rate above `RPM Delta Level`
- `Changing Load` - TPS delta above `TPS Delta Level` or MAP delta above `MAP Delta Level`
- `Changing RPM & Load` - both

In a changing state the normalising filter uses `Delta Learning Rate`, and the threshold table value is multiplied by
`Delta Threshold Gain`.

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Knock Threshold | level | Value of the threshold table |
| Knock Level Global (log: `Knock Level  Global`, two spaces) | level | All cylinders combined |
| Knock Level Normalised | level | Normalised modes only |
| Knock Level Detected | level | Above 0 = knock. Global - threshold in the trim modes, normalised - threshold in the normalised modes |
| Knock Engine Speed ROC | rpm/s | Filtered rate. 0 outside the normalised modes |
| Knock TPS Delta | %/100ms | The same |
| Knock MAP Delta | kPa/100ms | The same |
| Knock Table X Level | level | Signal of allocation X |
| Knock Count Global | count | Sum of all counters |
| Knock Table X Counter | count | Times allocation X exceeded the threshold |
| Knock I-Trim Cyl X | deg | Ignition trim of allocation X. Not contained in `Ignition Angle` [help: ignition_runtimes] |
| Knock F-Trim Cyl X (log: `Knock F-Trim Inj 1` and up) | % | Fuel trim of allocation X, applied to effective PW |

## 6. VVT control

Source of this section: [help: vvt_control_runtimes]. Function: [vvt.md](vvt.md). One set per cam: Inlet or Exhaust, Bank 1 or 2.

`Signal` status:

| State | Meaning |
| --- | --- |
| Ok | No fault |
| No Signal | No cam position signal |
| Error: N Cam Pulse | Pulse N (1-8) is not where it is expected |
| Error: Missing Pulses | Fewer pulses than expected |
| Error: Extra Pulses | More pulses than expected |
| Error: Cannot Sync | First pulse after TDC not in the expected position |
| NA RPM Lockout | Disabled by the rpm lockout |
| Error: Configuration | Wrong configuration |
| Exhaust Retard Tooth Tolerance | Cam position outside the `Cam Tooth Tolerance` range |

`Sys Status`:

| State | Meaning |
| --- | --- |
| OFF or RPM Zero | Off, or engine not running |
| Active | Cam control active |
| RPM Lockout | Speed below the lockout |
| ECT Lockout | ECT below the lockout |
| OFF: CAM Signal Error | Signal error, control disabled |
| OFF: CAM Test Running | Cam test running, control disabled |
| CAM Test - Error | The cam test had a problem |
| CAM Test - Hold RPM or ECT | Test on, but speed or ECT below the lockouts |
| Startup Lockout | Not running, or not longer than the startup lockout |

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Inlet/Exhaust Bank 1/2 Target | deg Adv (csv) | From the active target table |
| Inlet/Exhaust Bank 1/2 Position | deg Adv (csv) | Measured cam position |
| Inlet/Exhaust Bank 1/2 Solenoid | % DC | Solenoid duty |
| Inlet/Exhaust Bank 1/2 Err Counter | count | 1 or 2 at start-up is common; it must not rise while running |
| Active Inlet/Exhaust Table (log: `VVT Active Inlet Table`, `VVT Active Exhaust Table`) | - | Target table in use |
| Cam Angle #1-8 (log: up to `#16`) | deg ATDC | Crank angle after TDC of cylinder 1 where each pulse appears (cam test) |

## 7. Flaws to look for

- `Boost Target` 0 in an open loop tune reported as a fault (section 4).
- `Integral Clamp Active` answered with more integral gain: the clamp, base duty or hardware is the limit (section 4).
- `E-Throttle 1 Target` differs from TPS (Main) at idle: by the help the idle target is in control
  (section 2).
- Error accumulator peaks of 30-90% without a fault code: the margin to a shutdown is being used up (section 2).
- A cam `Position` that follows the target while its `Err Counter` rises: read the `Signal` status (section 6).

## 8. Not documented

- The numbers behind the states, see [log-channels.md](log-channels.md) section 3.
- Unit and scaling of the knock levels.
- Whether the boost P and D runtimes are crossed (section 4).

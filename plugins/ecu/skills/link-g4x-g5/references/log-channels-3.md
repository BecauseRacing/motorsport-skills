# Link G4X and G5: log channels, part 3 (motorsport, torque management)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Anti-Lag
- 2. Gear shift: status
- 3. Gear shift: values and compressor
- 4. Launch control
- 5. Nitrous control
- 6. Race timer and power management
- 7. Traction control
- 8. Torque management: status and requests
- 9. Torque management: how the requests combine
- 10. Torque management: reductions applied
- 11. Flaws to look for
- 12. Not documented

Units, state numbers in CSV files and sign rules: [log-channels.md](log-channels.md). "(csv)" marks a unit known only
from a sample export [web: sample-pc-log-csv].

## 1. Anti-Lag

Source of this section: [help: antilagruntimes]. Function: [motorsport.md](motorsport.md).

`Anti-Lag Status`:

| State | Meaning |
| --- | --- |
| OFF | Disarmed |
| Armed:AL Active | Anti-lag is operating. **Overrun fuel cut is disabled in this state** |
| OFF: RPM < 500 | Disabled below 500 rpm |
| Sys Armed: Cyclic OFF | Armed, cyclic idle off |
| Armed: Cyclic Active | Armed, cyclic idle active |
| Cyclic Cooldown Active | Cyclic idle runs for a set time after anti-lag goes from active to armed |
| Dis-armed: Cyclic Active | Disarmed, cyclic idle still active |

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Anti-Lag Cyclic Limit (export: `AL Cyclic Limit`) | rpm | Speed the cyclic idle limits to now |
| Anti-Lag Active Ignition Table Status (export: `AL Active Ignition Table`) | - | `OFF`, `Table 1`, `Table 2` |
| Anti-Lag Active Ignition Cut Table Status (export: `AL Active Ignition Cut Table`) | - | `OFF`, `Table 1`, `Table 2` |
| Anti-Lag Active Fuel Table Status (export: `AL Active Fuel Table`) | - | `OFF`, `Table 1`, `Table 2` |
| Anti-lag Fuel Correction (export: `Anti-lag Fuel Trim`) | % of base PW | Fuel trim now |
| Anti-lag Ign Trim (export: `Anti-Lag Ignition Trim`) | deg BTDC | Negative = retarded **by** this amount |

With `AL Ign Retard Mode` (the runtime page: `AL Ignition Retard Mode`) = `Degrees Absolute`: a value other than 0 is the ignition angle itself; exactly 0 means
the normal calculated angle is used. An absolute angle of 0 deg BTDC therefore cannot be commanded [assumed: follows].

## 2. Gear shift: status

Source of sections 2 and 3: [help: gear_shift_runtimes]. Function: [gearshift.md](gearshift.md).
DPS = only with `Start Shift Mode` = `Digital Paddle Shift`.

| State | Meaning |
| --- | --- |
| OFF | `Start Shift Mode` is off |
| Waiting | Ready for a request |
| RPM Low Lockout | Engine speed below `RPM Low Lockout`: no shifts |
| TPS Low Lockout | TPS (or APS, by `UpShift TPS/APS Low Lockout Source`) below the upshift low lockout: up shift refused |
| Re-Activation Timeout | A shift just finished and the timeout still runs, or the input that started it is still active |
| Driven Up Shift | Being performed |
| Driven Down Shift | Being performed |
| Overrun Up Shift | Being performed |
| Overrun Down Shift | Being performed |
| Torque Introduction | Main part done, torque is coming back |
| RPM High Lockout | Down shift refused: speed above the `Maximum Down Shift RPM` table for this gear |
| End Of Gears | DPS: request below Reverse or above `Number of Gears`. Other modes, with the `End of Gears Lockout` setting on: below First or above `Number of Gears` |
| Speed Lockout | DPS: into Reverse with driving wheel speed above 0 kph (`Reverse Use Speed Lockout` on), or into Neutral above `Neutral Speed Lockout` (`Neutral Use Speed Lockout` on). Other modes: wheel speed **below** `Speed Lockout`; Driving on the runtime page, Driven on the settings page ([gearshift.md](gearshift.md) section 5) |
| User Defined Lockout | The lockout input is active |
| Clutch Lockout | DPS: into Reverse, into Neutral, or Neutral to First with the clutch switch inactive and the matching `Use Clutch Lockout` setting on |
| Paddle Hold Time | DPS: extra hold time for shifts into Reverse, Neutral, or Neutral to First |
| Compressor Pressure Lockout | DPS: pressure below the lockout |
| Neutral User Lockout | DPS: input blocks Neutral |
| Reverse User Lockout | DPS: input blocks Reverse |
| Neutral Up Shift | Being performed |
| Reverse Up Shift | Being performed |
| Paddle Up Shift | Being performed |
| Neutral Down Shift | Being performed |
| First Down Shift | Being performed |
| Paddle Down Shift | Being performed |
| TPS High Lockout | DPS: down shift refused because TPS or APS is **above** `DownShift TPS/APS High Lockout`. The runtime page says "below"; the settings page says a down shift needs the value to be below the lockout [help: gear_shift_control_settings] |
| Limiter Hold | The shift is in its limiter hold stage |
| Mis-Shift Wait | DPS: a paddle shift failed part way, retries are left, waiting before the next attempt |

## 3. Gear shift: values and compressor

There is **no runtime for the shift cut itself**; it shows in `% Fuel Cut` and `% Ignition Cut`.

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Gear Shift Count | count | +1 when a shift sequence ends (at the start of torque reintroduction). Paddle retries are not counted |
| Gear Shift Last Shift Period | ms (csv) | Start of shift to start of torque reintroduction |
| Gear Lever Force | N (csv) | From `Gear Lever Force Offset` and `Gear Lever Force Gradient` |
| Gear Shift Ign Trim (export: `Gear Shift Ignition Trim`) | deg | Ignition trim during the shift |
| Gear Shift Fuel (export: `Gear Shift Fuel Trim`) | % | Fuel trim during the shift |
| Gear Shift Throttle Target | % | Blip target. Above 0 it **is** the E-throttle target (`Blip Output` = `E-Throttle`) or the idle controller target (`Idle Controller`); 0 = no effect. Stays 0 with other blip outputs |
| GearShift RPM Target | rpm | 0 when not shifting or when `RPM Target Calculation` is off |
| GearShift RPM Target Error | rpm | Engine speed - target |
| Stacked Shifts | count | DPS: paddle down shifts still waiting |
| MisShift Up Counter, MisShift Down Counter | count | DPS: attempts that ran into the mis-shift timeout |
| Compressor Pressure | pressure | DPS: air reservoir pressure |

`Compressor Status` (DPS): `Inactive` on, no lockout, output off; `Active` on, output on; `Off` turned off;
`Voltage Lockout` battery below the lockout; `Startup Lockout` engine not running long enough; `RPM Low Lockout` speed
below the lockout; `User Defined Lockout` input active.

## 4. Launch control

Source of this section: [help: launch_control_runtimes].

- `Launch Control Status`: `Off` mode is off; `Active` activation input, disarming speed, TPS activation and arming
  time are **all** met and the launch fuel and ignition trims are applied; `Inactive` on but not activated.
- `Launch Limit (Status)`: the shared limit states, [log-channels-2.md](log-channels-2.md) section 2.
- `Launch Limit` value, rpm: speed limited to; 0 when launch limiting is off or the activation input is not active.
- `Launch Fuel Trim`, %, and `Launch Ign Trim` (export: `Launch Ignition Trim`), deg BTDC: see parts 1 and 2.

The limit and the trims have different conditions: a non-zero `Launch Limit` value with `Launch Control Status` =
`Inactive` means the input is active but speed, TPS or arming time is not met [assumed: from the two definitions].

## 5. Nitrous control

Source of this section: [help: nitrouscontrol_runtimes]. Nitrous control arrived with G4X 6.24.370 / G5 7.1.370;
the 6.26.11 note adds it to G4X Storm, Xtreme and Fury [help: ecu_firmware_version_information]. Which other G4X
models have it is not stated. Settings: [motorsport-2.md](motorsport-2.md) sections 1 to 8.

`Nitrous Control (Status)`, the global stage:

- `OFF` - turned off
- `Active` - on, no global lockout (this does **not** mean that nitrous flows)
- `Disabled` - global enable input inactive
- `RPM Lockout` - speed above the global `Max RPM`
- `ECT Lockout` - ECT below `Min ECT` or above `Max ECT`
- `Pressure Low Lockout` - bottle pressure below `Min Nitrous Pressure`

`Stage X (Status)`, per stage (the config file has a Spool stage and stages 1-3
[pclink: DefaultParameterConfig.rtcr]):

| State | Meaning |
| --- | --- |
| OFF | Stage mode off |
| Active | On, no lockout |
| Disabled | Stage enable input inactive |
| Race Timer | Race timer below the `Stage Race Time Activation` value |
| Limiter Active | `Disable During Limiting` is on and a fuel or ignition cut is above 0% |
| RPM Lockout | Below `Min RPM` or above `Max RPM` |
| MAP Lockout | Below `Min MAP` or above `Max MAP` |
| TPS Lockout | Below `Min TPS` |
| Gear Lockout | Below `Min Gear` or above `Max Gear`. P, R, N, D, L count as **0** |
| Slip Lockout | Slip above `Max Slip` |
| Nitrous Control Lockout | A global lockout is active |

The runtime page shortens setting names. The settings are `Min ECT Lockout`, `Max ECT Lockout`, `Stage Min RPMs`,
`Stage Max RPMs` and likewise for MAPs, TPSs, Gears and Slip ([motorsport-2.md](motorsport-2.md) section 4).

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Nitrous Fuel Trim | %InjDC or g/s | Sum of all active stages. %InjDC in Traditional mode, g/s in the modelled modes |
| Nitrous Ignition Trim | deg | Sum of all active stages |
| Nitrous Lambda Trim | Lambda | Sum of all active stages, applied to the lambda target |
| Nitrous Pressure | pressure | Bottle pressure. The help prints the heading "Nitrous Lambda Trim" a second time for it; the config file has `Nitrous Pressure RTV` (4015) [pclink: DefaultParameterConfig.rtcr] |

%InjDC is a share of the full cycle time, so the added pulse width falls with speed and the added flow stays constant.
10% on a four stroke = 4 ms at 3000 rpm and 2 ms at 6000 rpm.

## 6. Race timer and power management

Settings: [motorsport-2.md](motorsport-2.md) sections 9 to 11.

States of `Race Timer (Status)` [help: racetimerrt]: `Armed` ready for the activation input; `Active` counting; `Finished` reached
`Max Time`, waits for a reset; `Paused` pause input active; `Off`. `Race Timer`, s: current time.

States of `Power Management (Status)` [help: powermanagementrt]:

| State | Meaning |
| --- | --- |
| Inactive | Waits for the race timer to start or reset (only with the race timer on) |
| Active | Applying the cut or ignition trim of its tables |
| Off | Turned off |
| Disabled | Disable input active |
| Max Gear Lockout | Gear above `Max Gear Lockout` |
| Max Speed Lockout | Speed above `Max Speed Lockout` |
| On Delay | Race timer has not reached `On Delay` (only with the race timer on) |

| Runtime | Unit | Meaning [help: powermanagementrt] |
| --- | --- | --- |
| Power Management Speed Target | speed | Current target |
| Power Management Speed Target Error | speed | Target - speed |
| Power Management Cut | % | Cut applied by this function |
| Power Management Ign Trim | deg | Positive advances, negative retards |

## 7. Traction control

Source of this section: [help: traction_control_runtimes]. Function: [traction.md](traction.md).

`Traction Status`:

| State | Meaning |
| --- | --- |
| OFF | Turned off |
| OFF: RPM Lockout | Speed below `RPM Lockout` |
| OFF: TPS Lockout | TPS (Main) below `TPS Low Lockout` |
| OFF: Speed Lockout | `Driven Wheel Speed` below `Speed Lockout` |
| Ready | Waiting for slip |
| Active | Slip has occurred, asking torque management for less torque |
| Disabled | Disable input active |
| Off: Torque Module | Torque management is off, so traction control cannot work |

- `Active Traction Table`: the slip threshold table in use.
- `Traction Limit`: shared limit states, [log-channels-2.md](log-channels-2.md) section 2.
- `Traction Target Slip`, %: slip at which it acts, from the active threshold table and the overlay if on. The overlay
  is a percentage multiplier, not an addition ([traction.md](traction.md) section 5).

## 8. Torque management: status and requests

Source of sections 8 to 10: [help: torque_management_runtimes]. Function: [torque.md](torque.md). The minimum torque
runtimes and `Overall Torque Request` came with G4X 6.31.2 / G5 7.8.2, which also renamed others
[help: ecu_firmware_version_information]. Logs of older firmware carry the old names, see [torque.md](torque.md)
section 12.

`Torque Management Status`: `Inactive` on, not changing torque; `Active` changing torque; `Off`.

`Driver Torque Request Active Table`: `Off` none, the request is 0 Nm; `Table 1`; `Table 2`; `Table 3`; `Table 1&2` a
combination of both.

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Estimated Torque | Nm | From `Load (Abs)`, its idle value and the `Estimated Torque multiplier`, reduced by `Limit Ignition Trim` and the cuts. 0 with the mode off |
| Driver Torque Request (2023 export: `Torque Request`) | Nm | From its tables. 0 with the mode or the table setting off |
| Overall Torque Request | Nm | Combination of driver, minimum and maximum requests, section 9. Not written by CAN |
| Torque Reduction Request | Nm | Maximum = driver request - this value |
| Torque Reduction % Request | % | Maximum = driver request x (1 - value/100). Written by the 350Z CAN mode |
| DSC Maximum Torque Request | Nm | Absolute maximum from CAN. **0 is ignored**; the smallest usable value is 1 Nm |
| Transmission Maximum Torque Request | Nm | The same; can also be set by Link Automatic Control |
| Modified Possible Torque (2023 export: `Modified Torque Request`) | Nm | The lower of estimated torque and the lowest maximum request |
| DSC Minimum Torque Request, Transmission Minimum Torque Request, Other Minimum Torque Request | Nm | Absolute minimums from CAN, -500 to 6000 |
| Combined Minimum Torque Request | Nm | The largest of the three, never below 0. Above 0 it disables overrun fuel cut |

## 9. Torque management: how the requests combine

1. Start with the driver request.
2. Below the combined minimum: use the combined minimum.
3. Above the lowest maximum (DSC, transmission, reduction Nm, reduction %, traction control): use the lowest maximum.
   A maximum beats a minimum.

The fourth case in the help text repeats the condition of the first with another result; its bracket ("maximum torque
values override the minimum") shows that a minimum above the maximum was meant [assumed].

- `Estimated Torque` rests on `Load (Abs)`, documented as valid only in the modelled fuel modes
  [help: fuel_runtimes]; in Traditional mode do not trust it [assumed: follows].
- The driver request should equal `Estimated Torque` while nothing is reduced. If the request is higher than the
  estimate, a relative reduction (Nm or %) may have little or no effect.
- The torque asked by traction control has no runtime. It shows only in `Modified Possible Torque` and
  `Overall Torque Request`.
- The release note says overrun fuel cut is disabled by an `Overall Torque Request` above 0
  [help: ecu_firmware_version_information]; the runtime page says by the **combined minimum** request. The second is
  plausible, because a driver request is normally above 0 [assumed].

## 10. Torque management: reductions applied

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Torque Reduction Ignition Trim | deg | Limited by `Trq. Red. Max Ignition Trim`; goes into `Limit Ignition Trim`, which is what `Estimated Torque` uses |
| Torque Management Cut % | % | Cut now (the help calls it an ignition cut); type set by `Cut Mode` |
| Torque Management Boost Trim | pressure | Rate set by `Boost Trim Rate` and `Boost Recovery Rate` |
| Trq. Red. Ethrottle Trim | % (assumed) | Set by `E-Throttle Deadband`, `E-Throttle Trim Rate`, `E-Throttle Recovery Rate` |

## 11. Flaws to look for

- Shift cut searched in a gear shift runtime: only the two cut percentages show it (section 3).
- `Gear Shift Count` rising without a driver request: a noisy request input (section 3).
- `Nitrous Control` = `Active` taken as "nitrous on"; check `Stage X` (section 5).
- Traction tests with torque management off: status `Off: Torque Module` (section 7).
- Constant `Estimated Torque` above or below `Driver Torque Request` with nothing reduced: the request tables are wrong,
  so every relative reduction is wrong (section 9).

## 12. Not documented

- Most state numbers of these functions, see [log-channels.md](log-channels.md) section 3.
- The number and names of the nitrous stages on the runtime page ("Stage X").

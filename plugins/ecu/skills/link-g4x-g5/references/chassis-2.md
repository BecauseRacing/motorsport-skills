# Link G4X and G5: AC, alternator, starter, anti theft, cruise, fuel tank

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. AC clutch control
- 2. Alternator control
- 3. Starter control
- 4. Anti theft
- 5. Cruise control
- 6. Virtual fuel tank and fuel usage
- 7. Runtime values to log
- 8. Status values and their states
- 9. Flaws to look for
- 10. Contradictions in the help
- 11. Not documented

All functions are under `ECU Tuning Functions > Chassis and Body`. Speed sources, slip, gear detection and the
firmware changes for both files: [chassis.md](chassis.md). State numbers in a CSV export:
[log-channels.md](log-channels.md) section 3.

## 1. AC clutch control

`Mode` [help: ac_control].

| Condition to engage | `Basic` | `Full` |
| --- | --- | --- |
| `AC Request` active (digital input or CAN) | yes | yes |
| Engine speed above 400 rpm (fixed) | yes | yes |
| `AC Evaporator Temperature` above `Low Evap Temp Lockout` | - | yes |
| `AC Pressure` between `Low Pressure Lockout` and `High Pressure Lockout` | - | yes |

- `Basic` is for cars whose own AC controller manages the request; `Full` for cars without one [help: ac_control].
- **Pressure lockouts latch**: clutch and fan stay off until a new AC request is received [help: ac_control]. A car
  that needs the AC button pressed twice has touched a pressure limit; look for `Pressure High Lockout` in the log.
- The temperature lockout is the normal cycling control. No hysteresis is described. Vendor start value 3 to 4 degC;
  the minimum (-10 degC, 14 degF) switches the lockout off [help: ac_control].
- Vendor start values for the high side pressure: high 2100 kPa, low 175 kPa [help: ac_control]. The sensor sits on
  the high side for both.
- `Clutch Off Runtime` (`OFF`, `TP(Main)`, `MAP`, `Inj DC`, `AP(Main)`) with `Clutch Off Value`: opens the clutch
  above the value. The unit follows the runtime. With an electronic throttle `AP(Main)` reacts earlier than
  `TP(Main)` [help: ac_control].
- `Clutch Delay` acts on engagement **and** disengagement [help: ac_control]. The idle `AC Offset Table` and
  `AC Idle Up` start with the request, not with the clutch, so the delay gives idle air a lead
  [help: idle_correction_settings].
- Fans: `Engine Fan X on with AC` in the engine fan group; the fan starts 1 s after the clutch [help: enginefan].
  The fan speed lockout also stops the condenser fan [help: enginefan].
- `Output` may stay empty when the clutch is commanded over CAN [help: ecu_firmware_version_information]; the
  request can also come over CAN [help: ac_control].

## 2. Alternator control

For alternators whose field is driven fully by the ECU, such as the NB MX-5; not for cars with an internal regulator
that only switches between two voltage levels, such as the S2000 [help: altcontrol_copy]. The same settings also
show under `Auxiliary Outputs` [help: altcontrol].

- More duty = more field = higher voltage. PID on the ECU's battery voltage around a feed-forward table
  [help: altcontrol_copy].
- Settings: `Output` (PWM capable), `Frequency` (scope the factory system), gains, `Max and Min Clamp` (duty while
  running), `Alt Control FF Table`, `Alt Control Target Table` (V) [help: altcontrol_copy].
- Vendor start values for the NB MX-5: P 32, I 0.4, D 0; feed-forward 35% at idle without fans and lights
  [help: altcontrol_copy].
- Feed-forward axes: engine speed and electrical load; without a load sensor a math block that rises with fans and
  other loads [help: altcontrol_copy].
- `Alt Control Error` = target - measured. 0 when the function or the engine is off
  [help: auxiliary_output_runtimes].
- Engine off: output off [help: altcontrol_copy].
- GT86/BRZ from 2017: the alternator is on LIN, the ECU does not control it; about 13.8 V [help: gt86_known_issues].

The regulator sees the voltage at the ECU, so a drop in the ECU supply wire raises the true battery voltage by the
same amount [assumed].

## 3. Starter control

Needs the `Start Position` input [help: starter_control, switch-functions].

| `Start Switch Mode` | Starter runs | Press while running |
| --- | --- | --- |
| `OFF` | not controlled | - |
| `Test` | whenever the start input is active; **no other condition is checked** | starter engages |
| `Normal` | while the input is held | nothing |
| `Start/Stop` | while the input is held | Engine Kill until 0 rpm and button released |
| `Touch Start` | after a tap, until running or `Max Crank Time` | Engine Kill until 0 rpm and button released |

[help: starter_control].

- Start condition in the three normal modes: engine speed 0 rpm, start input active, all selected lockouts met.
  Stop: engine speed above `Starter Deactivation RPM`, a lockout, input released (`Normal`, `Start/Stop`), or time
  over (`Touch Start`) [help: starter_control].
- Lockouts, each Yes or No [help: starter_control].

| Setting | Blocks when |
| --- | --- |
| `Use Anti-theft Lockout` | Anti Theft is active |
| `Use Neutral/Park Lockout` | Neutral/Park status is not active |
| `Use Clutch Lockout` | clutch status is not active |
| `Use Speed Lockout` | `Driving Wheel Speed` is above 0 |

- Vendor example values for the deactivation speed: 550 and 600 rpm [help: starter_control]. Set it above the
  highest cranking speed, also hot with low compression, and below the lowest idle.
- Because re-engagement needs 0 rpm, a falsely detected trigger signal at rest blocks the starter [assumed].
- The stop press works only if the input was released since the start [help: starter_control].

## 4. Anti theft

Active = injection and ignition off, as an Engine Kill [help: anti_theft, limit_runtimes].

| Setup | `Digital Input` | `Allow CAN Anti-Theft Request` |
| --- | --- | --- |
| Hidden switch or alarm module | set | `No` |
| Factory immobiliser over CAN | none | `Yes` |
| Both | set | `Yes` |

[help: anti_theft].

- `Default State` of the CAN request: `Immobilised` = no start until an OFF request is received; `Engine Run` = runs
  until an ON request is received [help: anti_theft]. With `Allow CAN Anti-Theft Request` `Yes`, `Immobilised`
  and a dead CAN bus or a removed body module, the engine never starts [assumed: from the Default State rule].
- Whether a digital input must be active or inactive to allow running is not stated in words: the status `Active`
  means immobilised [help: chassis_and_body_runtimes], so an active input immobilises [assumed: check with the
  runtime and the input's Active State].
- CAN modes that write the request: Nissan 350Z, TB48, Porsche 9x7. Using it is optional [help:
  nissan_350z_can_mode, nissan_tb48_can_mode, porsche_9x7_vehiclecanmode].

## 5. Cruise control

The ECU moves its own electronic throttle to hold a set speed. Firmware 6.16.15 introduced it for Xtreme, Fury and
plug-ins [help: ecu_firmware_version_information]; the G5 pages give no exclusion list.

Requirements [help: cruise_control]. electronic throttle without faults, `Driving Wheel Speed`, on switch, set
switch, a brake switch (`Brake NC` or `Brake NO`; with no source on both, cruise is not enabled), and the clutch
switch on manual cars.

States: `OFF`, `Enabled`, `Active` [help: chassis_and_body_runtimes]; more over CAN (section 8). `Active` falls back to `Enabled` on: brake NC
or NO active, clutch active, cancel, speed below `Min Speed Lockout`, speed above `Max Speed Lockout`
[help: cruise_control].

`Cruise Control Mode` must be other than `OFF` to configure; only speed control exists [help: cruise_control].

| `Switch Type` | Inputs |
| --- | --- |
| `Digital` | On, Set/Coast, Resume/Accel, Cancel |
| `Analog` | one analog input, a voltage per switch, `Cruise Switch Voltage Tolerance` |
| `Subaru Cruise Switch` | On, Switch A, Switch B: A only = Set/Coast, B only = Resume/Accel, both = Cancel |
| `Subaru 3 Wire` | On digital; Set, Resume, Cancel on one analog input |
| `Euro Set Increments` | On, Set/Accel, Resume, Cancel, Coast: **Set raises the speed** |
| `Euro Res Increments` | On, Set, Resume/Accel, Cancel, Coast: Resume raises the speed |
| `CAN Vehicle Mode` | status written by the CAN mode (certain modes only) |

[help: cruise_control]. The Coast input of both Euro types is `Cruise Decrease Speed Switch`. In the Fiat T-Jet and Porsche 9x7 modes the CAN mode writes the cruise status when
`Switch Type` is `CAN Vehicle Mode` **or** when `Cruise Control Mode` is `OFF`
[help: fiat_tjet_can_mode, porsche_9x7_vehiclecanmode].

- `Cruise On Switch`: `Momentary` or `Toggle` [help: cruise_control].
- `Min` and `Max Speed Lockout` also bound the set speed [help: cruise_control].
- `Max Acceleration` limits how fast the ECU approaches the set speed; unit follows the speed unit (km/h/s, or mph/s
  from the 6.31.2 / 7.8.2 release on) [help: cruise_control, pclink_version_information].
- `Cruise Active Light` = on while `Active`; `Cruise Enable Light` = on while `Active` or `Enabled`
  [help: cruise_control].
- P, I, D gains: watch the parts in the `PID Setup` view, which has a Cruise Control entry [help: pid_setup]. Tune
  the electronic throttle first; cruise is the outer loop.
- With cruise, overrun fuel cut uses a combination of APS and TPS instead of APS [help: overrunfuelcut].
- Cruise does not move `E-Throttle 2` when that throttle has its own target table [help: e-throttle_first_time].

## 6. Virtual fuel tank and fuel usage

`Fuel Left` is a calculation: stored volume minus `Accumulated Fuel Consumption`; it is kept over power cycles
[help: virtual_fuel_tank].

| `Fuel Added Mode` | Effect |
| --- | --- |
| `Off` | `Fuel Left` is set to 0 |
| `Volume added` | adds `Reset Volume` each time `Add Fuel Input` becomes active |
| `Volume filled up to` | sets `Fuel Left` to `Reset Volume` |
| `Hold up/down` | adds or removes at `Add/Remove Rate` while the add or remove input is held; both together set `Reset Volume` |

[help: virtual_fuel_tank]. Status `Fuel Left` goes from OK to `ERROR LOW` at or below `Fuel left warning volume`
[help: fuel_usage_runtimes].

Accuracy depends on [help: fuel_usage_runtimes].
- `Injector Deadtime Table` and `Short Pulse Width Adder Table`;
- modelled fuel modes: injector flow, rated pressure and fuel pressure; traditional mode: `Fuel Flow Table` on and
  filled;
- `Secondary Extra` staging: all secondary fuel is **ignored**; asynchronous injection is not counted.

`Reset Accumulated Fuel Usage` belongs to other runtimes (accumulated fuel, distance, fuel per distance), not to the
tank: `Off` = never reset, `Key On` = every power-up, an input = held at zero while active
[help: virtual_fuel_tank]. Distance uses `Driven Wheel Speed` [help: fuel_usage_runtimes]. Units follow the speed
unit choice in PCLink: litres and km, or US gallons and miles [help: fuel_usage_runtimes].

Calibration by a refill: factor = litres refilled / `Accumulated Fuel Consumption`. A constant factor points to
injector flow or pressure; a factor that changes between idle and full load driving points to dead time.

## 7. Runtime values to log

| Function | Runtimes |
| --- | --- |
| AC | `AC Status`, `AC Request`, `AC Clutch`, `AC Pressure`, `AC Evaporator Temperature` |
| Alternator | `Alt Control Target`, `Alt Control Error`, battery voltage, output duty |
| Starter | `Starter Control`, `Start Position`, `Neutral/Park`, `Clutch Switch` (log: `Clutch`), Engine Speed |
| Anti theft | `Anti Theft`, `CAN Anti-Theft Request`, `Engine Kill Status` (log: `Engine Kill`) |
| Cruise | `Cruise Control Status`, `Cruise Set Speed`, the switch statuses, `Brake NC`, `Brake NO`, E-throttle target |
| Fuel | `Fuel Left` (value and status; log: `Fuel left`), `Accumulated Fuel Consumption`, `Inst. Fuel Consumption` |

[help: chassis_and_body_runtimes, auxiliary_output_runtimes, fuel_usage_runtimes, limit_runtimes]. `AC Pressure` and
`AC Evaporator Temperature` are 0 unless mode `Full` with a source is set [help: chassis_and_body_runtimes].

## 8. Status values and their states

[help: chassis_and_body_runtimes]

| Runtime | States |
| --- | --- |
| `AC Status` | `OFF`, `Clutch Engaged`, `Clutch Delay`, `Pressure Low Lockout`, `Pressure High Lockout`, `Evaporator Cold Lockout`, `TPS Clutch Release`, `MAP Clutch Release`, `Inj DC Clutch Release`, `APS Clutch Release`, `Startup Lockout` (below 400 rpm), `Request OFF`, `Pressure Sensor Fault`, `Temperature Sensor Fault` |
| `Starter Control` | `Engine Stopped`, `Cranking`, `Engine Running` (two states with the same text), `Failed to Start`, `Engine Kill`, `Off`, `Startup Lockout` (a lockout blocks the start) |
| `Anti Theft` | `Inactive`, `Active` (engine blocked), `Off` |
| `CAN Anti-Theft Request` | `OFF` = may run, `ON` = immobilise |
| `Cruise Control Status` | `OFF`, `Enabled`, `Active`; the Generic Dash stream adds `Startup Lockout`, `Min RPM`, `Max RPM`, `CAN Error` |

The Generic Dash list: 0 to 6 in the order given [help: device_specific_can_informatio], see
[can-stream.md](can-stream.md).

Sensor faults in `Full` AC mode open the clutch (`Pressure Sensor Fault`, `Temperature Sensor Fault`)
[help: chassis_and_body_runtimes]. None of these functions has a fault code of its own; their analog inputs use the
general analog codes [help: ecu_fault_codes].

## 9. Flaws to look for

- AC mode `Full` with `Pressure Source` missing: `Pressure Sensor Fault` or `Pressure Low Lockout`, the clutch never
  engages (section 1).
- AC cut in a pull not set (`Clutch Off Runtime` `OFF`), or `Clutch Off Value` in the unit of another runtime
  (section 1).
- `Clutch Delay` at 0 with an idle dip at AC engagement (section 1).
- Starter left in `Test`: it engages in a running engine (section 3).
- `Starter Deactivation RPM` below cranking speed peaks: the starter stutters; above idle: it stays engaged while
  the button is held (section 3).
- `Use Neutral/Park Lockout` on a car whose gear is only `RPM / Speed`: at standstill gear is 0, not N, so an input
  is needed ([chassis.md](chassis.md) section 5).
- `Default State` `Immobilised` after an engine swap without the CAN immobiliser (section 4).
- Cruise with a brake switch of the wrong polarity: `Active` falls to `Enabled` at once, or braking does not cancel
  (section 5).
- Cruise `Switch Type` `Euro Set Increments` for a car whose Set button slows down: the sense is reversed
  (section 5).
- Fuel tank value trusted with `Secondary Extra` injectors or without `Fuel Flow Table` (section 6).

## 10. Contradictions in the help

- The Euro cruise types are described as "four" inputs, but five are listed; `Cancel` was added in 6.31.2 / 7.8.2
  [help: cruise_control, ecu_firmware_version_information].
- `Remove Fuel Input` has the description of the add input [help: virtual_fuel_tank].

## 11. Not documented

- Defaults and ranges of most settings.
- Hysteresis of the AC evaporator and clutch release limits; watch `AC Status` while a value crosses the limit.
- Behaviour of cruise on an electronic throttle fault or a lost speed signal while `Active`.
- Whether `Fuel Left` can go below 0.

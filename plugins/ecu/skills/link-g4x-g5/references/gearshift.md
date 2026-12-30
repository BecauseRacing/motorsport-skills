# Link G4X and G5: gear shift control (cut, blip, closed loop)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. The shift in five steps
- 2. Start Shift Mode and End Shift Mode
- 3. Gear detection and the "0" cell
- 4. Shift request and validation
- 5. Lockouts
- 6. Which shift type runs
- 7. The stages of each shift type
- 8. Stage settings
- 9. RPM target and Shaft Speed Matching Limiter
- 10. Blip
- 11. Ending the shift and re-activation
- 12. Three setups from the help
- 13. Effects on other functions
- 14. Runtime values to log
- 15. Reading a shift in a log
- 16. Changes by firmware version
- 17. Flaws to look for
- 18. Contradictions in the help
- 19. Not documented

"Flat shift" or "no-lift shift" is not a name in the help: it is an up-shift with a cut, made here. Paddle shift,
actuators, neutral and reverse, compressor: [gearshift-2.md](gearshift-2.md). Automatic gearboxes
use a different function: [transmission.md](transmission.md). The help pages here make no difference between G4X
and G5.

**Tunes from G4X firmware before 6.22.8 use an older gear shift function. It was completely reworked and must be
tuned again after an update** [help: ecu_firmware_version_information].

## 1. The shift in five steps

Request -> lockouts -> shift type -> stages -> post shift [help: gear_shift_control].

| Step | What the ECU does |
| --- | --- |
| Request | Input, lever force or barrel movement must last `Start Shift Validation Time` |
| Lockouts | Any active lockout stops the shift; the status names it |
| Type | Up or down from the request, driven or overrun from throttle |
| Stages | Unload, main shift or blip, limiter hold, torque reintroduction |
| Post shift | `Re-activation Timeout`, and the request must have ended |

## 2. Start Shift Mode and End Shift Mode

Options of `Start Shift Mode` [help: gear_shift_control_settings]:

| Option | Request | Knows up from down? |
| --- | --- | --- |
| `OFF` | - | - |
| `Digital Input` | One or two inputs: lever switches or a clutch switch | Only with both inputs set |
| `Gear Lever Force (Seq)` | Strain gauge, above `Upshift Force` or below `Downshift Force` | Yes |
| `Gear Lever Force (H)` | Absolute force above `Shift Force` | No |
| `Gear Barrel Position` | Barrel voltage moves away from the in-gear voltage by more than `Start Shift Voltage Threshold` | Yes |
| `Digital Paddle Shift` | Two inputs, the ECU drives the actuator | Yes, see [gearshift-2.md](gearshift-2.md) |

When up and down cannot be told apart, throttle decides: driven = up shift, overrun = down shift
[help: gear_shift_control].

`End Shift Mode`, not for paddle shift [help: gear_shift_control_settings]:

| Option | The main shift or blip stage ends | Needs |
| --- | --- | --- |
| `Time` | After the duration table | - |
| `Digital Input` | When the input that started the shift goes inactive | `Start Shift Mode` = `Digital Input` |
| `Gear Barrel Position` | When the barrel voltage is within the margin of the next gear, or at the max duration | Barrel sensor, voltages, margins |

`Digital Input` had no time limit until G4X 6.28.1 and G5 7.5.1, which added a maximum time for the main shift
[help: ecu_firmware_version_information]. The settings page still says that no duration table exists in this mode
[help: gear_shift_control_settings]. For the blip the two pages differ: `Blip Duration` limits it in every mode
[help: gear_shift_control], or no `Blip Duration` table exists with `Digital Input` and the stage lasts until the
input goes inactive [help: gear_shift_control_settings]. On older firmware, a driver who rests a foot on the clutch
keeps the cut on [assumed].

## 3. Gear detection and the "0" cell

- Per-gear settings and closed loop shifting need gear detection (`Chassis and Body`, `Gear Detection`). **Without
  it the ECU uses cell 0 of every table** [help: gear_shift_control].
- So in a tune without gear detection, only column 0 matters. Values in columns 1 to 6 have no effect.
- Tables use the gear that is **shifted out of**. The exception is `Next Gear reached Voltage Margin`, which uses
  the cell of the **new** gear [help: gear_shift_control, gear_shift_control_settings].
- With RPM/Speed gear detection the gear can read 0 in a shift or with the clutch pressed, because the ratio
  matches no gear [help: gear_detection]. A clutch switch shift can then pick cell 0 if the gear is lost before
  the request is accepted [assumed]. Fill cell 0 with sensible values too.
- `Volt Tolerance (+/-)` in gear detection only decides which gear is displayed.
  `Next Gear reached Voltage Margin` decides when a shift is finished. The margin is normally the smaller of the
  two [help: gear_shift_control_settings].

## 4. Shift request and validation

- `Start Shift Validation Time`: the request must be present for this long. Typical 5 to 20 ms. Too short: bumps
  and knocks start shifts. Too long: the driver feels a delay [help: gear_shift_control_settings].
- Strain gauge lever, `Gear Lever Force` settings [help: gear_shift_control_settings, gear_shift_control_examples]:
  - `Source`: analog input. `Offset`: voltage of the unloaded lever, often about 2.5 V.
  - `Gradient`: volts to newtons. A negative value reverses the direction.
  - Goal: about 0 N unloaded, positive when pulled in the up shift direction, negative in the down shift
    direction. True newtons are not needed; for example 100 N for a pull much harder than a normal shift.
  - Mount it so that force across the shift direction changes the signal little.
- Barrel start: up shift when the voltage is above the in-gear voltage plus the threshold; down shift when it is
  below minus the threshold [help: gear_shift_control_settings]. This supposes that voltage rises with the gear
  number. The examples page says "towards a higher gear" [help: gear_shift_control_examples]. With a sensor whose
  voltage falls with gear, check the shift type in the log.

## 5. Lockouts

For the modes without paddles [help: gear_shift_control, gear_shift_control_settings]:

| Setting | Blocks | 0 means | `Gear Shift Status` |
| --- | --- | --- | --- |
| `RPM Low Lockout` | All shifts below this RPM | Off | `RPM Low Lockout` |
| `Speed Lockout` | All shifts below this wheel speed | Off | `Speed Lockout` |
| `User Defined Lockout` | All shifts while the input is active | - | `User Defined Lockout` |
| `Upshift TPS/APS Low Lockout`, with source TPS or APS | Up shifts below this throttle | Off | `TPS Low Lockout` |
| `End of Gears Lockout` = `ON`, needs working gear detection | Up from top gear (`Number of Gears`), down from first | - | `End Of Gears` |
| `Maximum Down Shift RPM` table, per gear shifted out of | Down shifts above this RPM | - | `RPM High Lockout` |

- Vendor start values: up shift throttle lockout about 20%; about 80% when only full power shifts are wanted
  [help: gear_shift_control_settings, gear_shift_control_examples].
- `Maximum Down Shift RPM` needs a request type that knows up from down. To take it out of use, enter a high value
  [help: gear_shift_control_settings]. A table of zeros blocks every down shift.
- `Speed Lockout` source: the overview and the runtime page say Driving wheel speed, the settings page says Driven
  [help: gear_shift_control, gear_shift_runtimes, gear_shift_control_settings]. In Link's words these are
  different axles: Driving = powered wheels, Driven = unpowered ([traction.md](traction.md) section 2). Set up both
  sources, or test which one clears the lockout.
- With a clutch switch, set `Speed Lockout`. Without it, pressing the clutch at standstill starts a shift sequence
  [help: gear_shift_control_examples].
- With one input or `Gear Lever Force (H)`, `End of Gears Lockout` takes the direction from `Drive/Overrun TPS/APS`
  [help: gear_shift_control_settings].
- The status `TPS Low Lockout` is shown also when the source is APS [help: gear_shift_runtimes].

## 6. Which shift type runs

`Drive/Overrun TPS/APS` with `Drive/Overrun Source`: throttle at or above the value = driven, below = overrun
[help: gear_shift_control_settings].

| Request | Throttle at or above | Throttle below |
| --- | --- | --- |
| Up | Driven Up Shift | Overrun Up Shift |
| Down | Driven Down Shift | Overrun Down Shift |
| Direction not known (one input, or H pattern lever) | Driven Up Shift | Overrun Down Shift |

- In a one-input setup, a driver who lifts before the up shift gets an **overrun down shift**: a blip instead of a
  cut. If throttle is above the drive value but below the up shift lockout, the status is `TPS Low Lockout` and
  nothing happens [help: gear_shift_control_examples].
- Overrun up shift: the help says that it often does not work well and is hard on the dogs; use the clutch
  [help: gear_shift_control_settings].

## 7. The stages of each shift type

[help: gear_shift_control, gear_shift_control_settings]

| Type | Stage 1 | Stage 2 | Stage 3 |
| --- | --- | --- | --- |
| Driven Up Shift | Dog Unload | Main Shift | Torque Reintroduction |
| Driven Down Shift | Dog Unload + Blip together | Limiter Hold | Torque Reintroduction |
| Overrun Up Shift | Blip | Main Shift | Torque Reintroduction |
| Overrun Down Shift | Blip | Limiter Hold | Torque Reintroduction |

| Stage | Cut | Trims | Length |
| --- | --- | --- | --- |
| Dog Unload | `Dog Unload Cut Severity` | `Dog Unload Ignition Trim`, `Dog Unload Fuel Trim` | `Dog Unload Duration` |
| Main Shift, limiter off | `Main Shift Cut` | `Main Shift Ignition Trim`, `Main Shift Fuel Trim` | By `End Shift Mode` |
| Main Shift, limiter on | `RPM Match Limit Table` | Same | Same |
| Blip, overrun down | Limiter on: `RPM Match Limit Table`. Off: none | None | `Blip Duration` at most |
| Blip, overrun up | None, even with limiter on [help: gear_shift_control] | None | Same |
| Dog Unload + Blip | Unload cut first. Then limiter cut, or none with limiter off | Unload trims; after the unload see section 18 | `Dog Unload Duration` + `Blip Duration` at most |
| Limiter Hold | `RPM Match Limit Table`. Stage exists only with limiter on | - | `Limiter Hold Duration` |
| Torque Reintroduction | Linear from the last value to 0 | Linear to 0 | `Torque Reintroduction Duration` |

- `Cut Mode` (`Ignition %Cut` or `Fuel %Cut`) applies to all stages. The help says that ignition cut generally
  gives a faster shift and torque return, but may cause backfires and noise, and that some engines do not like regular
  heavy ignition cuts [help: gear_shift_control_settings].
- Purpose of the stages: the heavy unload cut lets the dogs separate. The main shift should only slow the engine
  as much as the next gear needs. A full cut in the main shift takes RPM below the target and gives a harsh
  engagement [assumed].

## 8. Stage settings

Vendor starting values [help: gear_shift_control_settings]:

| Table | Unit | Typical |
| --- | --- | --- |
| `Dog Unload Duration` | ms | 10 to 20 |
| `Dog Unload Cut Severity` | % | about 90 |
| `Dog Unload Ignition Trim`, `Main Shift Ignition Trim` | Degrees, added; -5 = 5 degrees retard | - |
| `Dog Unload Fuel Trim`, `Main Shift Fuel Trim` | %, 5 = 5% more fuel | - |
| `Main Shift Duration` | For `Time` | - |
| `Main Shift Min Duration`, `Main Shift Max Duration` | For `Gear Barrel Position` | - |
| `Blip Duration`, `Limiter Hold Duration`, `Torque Reintroduction Duration` | Time | - |
| `Blip Response Time` | ms | 40 to 80 |

- Main shift with barrel position: at least the min duration, at most the max duration, in between it ends when
  the next gear is reached. The blip has no min duration [help: gear_shift_control_examples].
- At 90% cut, ten events are needed to see the pattern once. A 6 cylinder four-stroke engine at 8000 RPM makes 400
  events per second, so 10 ms holds only 4 events [assumed: arithmetic]. So the set percentage is not
  resolved within one short unload: compare several shifts, not one.
- Negative gear shift fuel trims did not work before G4X 6.29.5 and G5 7.6.5
  [help: ecu_firmware_version_information].
- Gear shift ignition trim was applied twice before G4X 6.19.37 [help: ecu_firmware_version_information].

## 9. RPM target and Shaft Speed Matching Limiter

Options of `RPM Target Calculation` [help: gear_shift_control_settings]:

| Option | Target | Vendor advice |
| --- | --- | --- |
| `OFF` | None. Hides the limiter and the RPM based blip ends | - |
| `Gear Ratio Only` | Shift start RPM x next ratio / current ratio | Without a driving speed sensor |
| `Gear Ratio & Speed` | Also follows driving wheel speed during the shift | With a driving speed sensor |

- `Gear Ratio & Speed` on jack stands: the free wheels speed up in the shift and the blip target can become very
  high [help: gear_shift_control_settings].
- **Adjust table**, one per shift type, percent:

      Target = Start RPM + (Calculated target - Start RPM) x RPM Target Adjust

  Start 4000, calculated 3000: 50% gives 3500, 150% gives 2500 [help: gear_shift_control_settings]. It scales the
  RPM **step**, not the RPM.
- Vendor start values: up shift 105%, down shift 95%. In both cases the engine is then a little **above** the
  target when the gear engages, so some cut is still active for the hold and reintroduction stages
  [help: gear_shift_control_settings]. Example: up shift 4000 to 3000 at 105% gives a target of 2950; at true sync
  speed 3000 the error is +50.

`Shaft Speed Matching Limiter` = `ON` replaces the fixed cut by `RPM Match Limit Table` (% cut against
`GearShift RPM Target Error`). The help recommends `ON` in most cases [help: gear_shift_control_settings]. The
vendor table is from [img: rpmmatchlimit_example.png]:

| Error (RPM), positive = engine too fast | 0 | 50 | 100 | 150 | 200 | 250 | 300 and up |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Cut (%) | 0 | 15 | 30 | 45 | 60 | 75 | 100 |

- `GearShift RPM Target Error` = Engine Speed - `GearShift RPM Target` [help: gear_shift_runtimes]. The sign is
  the opposite of the power management error (target minus speed).
- The limiter can only slow the engine. The vendor table starts at error 0 with 0% cut, so
  below the target there is no cut [assumed: the end cell holds]; only the blip raises RPM.
- Ratios: `Gear Ratio Only` needs only the relation between the gears. Ratios from the gearbox data sheet are
  enough, with or without final drive [help: gear_shift_control_settings]. RPM/Speed gear detection and
  `Gear Ratio & Speed` need the true RPM per km/h, or box ratios with `Gear Normalise Ratio` set right (since G4X
  6.30.2, G5 7.7.2) [help: gear_detection, ecu_firmware_version_information].
- A wrong ratio in one gear gives a wrong target only in the two shifts that use it.

## 10. Blip

| `Blip Output` | Table | Notes [help: gear_shift_control_settings] |
| --- | --- | --- |
| `None` | - | No blip |
| `E-Throttle` | `Blip E-Throttle Target` | Absolute throttle position, not a trim |
| `Solenoid` | None | On or off; output in `Blip Solenoid` |
| `Idle Controller` | `Blip Idle Target` | Absolute idle position |

- A target of 0 means no blip. That is how to switch it off for one shift type with e-throttle or idle control.
  Not possible with the solenoid [help: gear_shift_control_examples, gear_shift_runtimes].
- E-throttle 2 with its own target table gets no blip [help: e-throttle_first_time].

`Blip End Mode` for manual modes [help: gear_shift_control_settings]:

| Option | Blip off when |
| --- | --- |
| `Normal` | The stage ends |
| `RPM Target` (vendor suggestion) | Engine Speed > target |
| `Predictive` | Engine Speed > Target - (Engine Speed ROC x `Blip Response Time` x 0.01) |

- `RPM Target` and `Predictive` need `RPM Target Calculation` on; otherwise `Normal` is used
  [help: gear_shift_control_settings].
- These modes end the **blip**, not the stage. The stage ends when the next gear is reached or the duration is over.
- `Predictive` allows for the time that the throttle needs to close and the engine to use up the air in the
  manifold. RPM overshoot after the blip: raise `Blip Response Time`. RPM short of the target: lower it
  [assumed from the formula].

## 11. Ending the shift and re-activation

- `Re-activation Timeout` starts at the end of torque reintroduction. After it, the ECU still waits for the
  request to stop [help: gear_shift_control, gear_shift_control_settings]. Status all the time:
  `Re-Activation Timeout`.
- A status that stays at `Re-Activation Timeout` means an input that never goes inactive: stuck switch, lever
  force offset wrong, or a barrel voltage that settles outside the start threshold [assumed].

## 12. Three setups from the help

[help: gear_shift_control_examples]

| | H pattern with clutch switch | Sequential, strain gauge lever | Sequential, barrel sensor |
| --- | --- | --- | --- |
| `Start Shift Mode` | `Digital Input`, up input only, down input `OFF` | `Gear Lever Force (Seq)` | `Gear Barrel Position` |
| `End Shift Mode` | `Time` or `Digital Input` | `Time` (barrel position if a sensor is fitted) | `Gear Barrel Position` or `Time` |
| Shift types | Driven up, overrun down | All four | All four |
| Must set | `Speed Lockout`, `Drive/Overrun TPS/APS` | Offset, gradient, forces | Volts per gear, start threshold, margins |

The page calls the option `Gear Position Sensor` in places; the setting is `Gear Barrel Position`.

## 13. Effects on other functions

- Overrun fuel cut is off during `Overrun Up Shift` and `Overrun Down Shift` [help: overrun_fuel_cut_settings],
  since G4X 6.19.37 [help: ecu_firmware_version_information].
- Shift cuts show in `% Fuel Cut` and `% Ignition Cut`, so closed loop lambda goes to `Engine Cut`
  [help: cll_runtimes] and nitrous stages with `Disable During Limiting` drop out [help: nitrouscontrol_runtimes].
- Knock control: `Knock` settings have an input that turns detection off for a while, meant among others for gear
  shifts [help: knock_control_settings]. It is not automatic.
- The help describes no link between this function and torque management: the torque pages mention gear shifts only
  for torque requests from a transmission over CAN [help: torque_management, torque_management_setup].

## 14. Runtime values to log

| Runtime | Meaning [help: gear_shift_runtimes] |
| --- | --- |
| `Gear Shift Status` | State or lockout, list below |
| `Gear Shift Count` | +1 at the start of each torque reintroduction. Paddle retries are not counted |
| `Gear Shift Last Shift Period` | Time from shift start to start of torque reintroduction (ms) |
| `Gear Lever Force` | N |
| `Gear Shift Ign Trim`, `Gear Shift Fuel` (logs differ, below) | Trims in force |
| `Gear Shift Throttle Target` | Throttle or idle target during a blip; 0 = no influence |
| `GearShift RPM Target`, `GearShift RPM Target Error` | 0 outside a shift or with calculation off |
| `Target Gear` | The gear being shifted to; outside a shift the current gear [help: chassis_and_body_runtimes]. With Automatic Control on it shows that function's target. Since G4X 6.29.5, G5 7.6.5 |
| `% Fuel Cut`, `% Ignition Cut` | There is no separate runtime for the shift cut |
| `Gear`, barrel sensor voltage, Engine Speed, `Engine Speed ROC`, `TPS (Main)`, `APS (Main)`, `Driving Wheel Speed` | Context |

`Gear Shift Status` in manual modes: `OFF`, `Waiting`, `RPM Low Lockout`, `TPS Low Lockout`,
`Re-Activation Timeout`, `Driven Up Shift`, `Driven Down Shift`, `Overrun Up Shift`, `Overrun Down Shift`,
`Torque Introduction`, `RPM High Lockout`, `End Of Gears`, `Speed Lockout`, `User Defined Lockout`, `Limiter Hold`
[help: gear_shift_runtimes]. PCLink's parameter file uses older names for some of these: `Gear Cut Status`,
`Gear Cut Counter`, `Gear Cut Last Shift Period`, `Gear Cut Ign Trim`, `Gear Cut Fuel`, `Gear Shift Blip Throttle
Target` [pclink: DefaultParameterConfig.rtcr] [assumed: matched by name]. The status does not separate dog unload
from main shift. A CSV export writes `Gear Shift Ignition Trim`
and `Gear Shift Fuel Trim` [web: sample-pc-log-csv]. Paddle states: [gearshift-2.md](gearshift-2.md) section 10.

## 15. Reading a shift in a log

Log the status, cuts, RPM and barrel voltage at the highest rate available: whole stages last 10 to 20 ms, and a
slow log misses them.

| Picture | Likely cause [assumed] |
| --- | --- |
| Request input active, status `Waiting` | Active time shorter than the validation time |
| Status names a lockout | Section 5 |
| Lever moves late, dogs stay loaded | Unload too short or too weak; ignition cut acts sooner than fuel cut |
| RPM falls well below `GearShift RPM Target` before engagement | Main shift cut too strong or stage too long |
| RPM hangs above target | `RPM Match Limit Table` too soft, or fuel cut delay |
| `Gear Shift Last Shift Period` always equals the max duration | Next gear never "reached": voltage or margin wrong |
| Period always equals the min duration, gear not yet in | Margin too wide |
| RPM jump right after engagement of a down shift | No limiter hold, or too short |
| Count rises without a driver request | False requests: validation time, force threshold |

## 16. Changes by firmware version

| Version | Change [help: ecu_firmware_version_information] |
| --- | --- |
| G4X 6.19.37 | Double ignition trim fixed; overrun cut off in overrun shifts |
| G4X 6.20.15 | Barrel position start fixed |
| G4X 6.22.8 | Complete rework, paddle shift added. Re-tune needed. Math blocks and CAN analogs as gear detection source |
| G4X 6.28.1, G5 7.5.1 | Max time for main shift with digital input end |
| G4X 6.29.5, G5 7.6.5 | `Target Gear`; negative fuel trim fixed |
| G4X 6.30.2, G5 7.7.2 | `Gear Normalise Ratio` |

## 17. Flaws to look for

- Per-gear tables filled, gear detection off: only cell 0 works (section 3).
- `Next Gear reached Voltage Margin` read or tuned for the old gear instead of the new one (section 3).
- Ratio table empty with `RPM Target Calculation` on: target and limiter cuts are meaningless (section 9).
- `RPM Target Adjust` table at 0%: target = start RPM, so an up shift gets no matching cut (section 9).
- `Maximum Down Shift RPM` cells at 0: every down shift is locked (section 5).
- Clutch switch without `Speed Lockout` (section 5).
- `Blip E-Throttle Target` filled as an amount to add (section 10).
- `Main Shift Cut` tuned while the limiter is on: it has no effect in manual modes (section 7).
- Tune carried over from firmware before 6.22.8 (top of this file).

## 18. Contradictions in the help

| Subject | One place | Other place |
| --- | --- | --- |
| Speed lockout wheel | Driving [help: gear_shift_control, gear_shift_runtimes] | Driven [help: gear_shift_control_settings] |
| Last stage status | `Torque Introduction` [help: gear_shift_runtimes] | `Torque Reintroduction` in some sections [help: gear_shift_control_settings] |
| Limiter in overrun up shift blip | Not applied [help: gear_shift_control] | Blip stage in general: active for the entire stage [help: gear_shift_control_settings] |
| Trims in a driven down shift after the unload, limiter on | Removed [help: gear_shift_control] | `Dog Unload` trims stay for the rest of the stage [help: gear_shift_control_settings] |
| Gear ratios without a speed sensor | "Set gear detection mode to user defined" [help: gear_shift_control_settings] | No such mode in the list, only in the text on the ratio table [help: gear_detection] |

## 19. Not documented

| Open point | What would settle it |
| --- | --- |
| What manual modes do when the barrel sensor is in fault | Bench test. For paddle shift the help describes an open loop fallback |
| How the shift cut combines with a limiter cut | Log a shift at the RPM limit |
| Units of the main, blip, hold and reintroduction tables | Read in PCLink |
| Name and default of the max time added in 6.28.1 / 7.5.1 | Read in PCLink |
| Default values of all tables | Read in PCLink |

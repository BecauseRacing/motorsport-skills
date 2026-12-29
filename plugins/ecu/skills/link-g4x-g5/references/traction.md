# Link G4X and G5: traction control and wheel slip

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What it needs
- 2. Driving and driven: Link's words
- 3. The Slip value
- 4. When traction control is active
- 5. Slip tables: threshold and target
- 6. How it takes torque away and gives it back
- 7. Settings
- 8. Setup order
- 9. Tuning the gains
- 10. Traction light and switches
- 11. Traction control without the function
- 12. Runtime values to log
- 13. Reading a log
- 14. Changes by firmware version
- 15. Flaws to look for
- 16. Not documented

The torque reduction itself is in [torque.md](torque.md): traction control cannot work without it. Drag racing
control by target speed: [motorsport-2.md](motorsport-2.md) sections 10 and 11.

## 1. What it needs

| Need | Why | Source |
| --- | --- | --- |
| An ECU that has it | Not available on G4X Atom, Monsoon and Storm | [help: traction_control] |
| `Torque Management Mode` on **and configured** | Traction control only sends torque requests. With it off the status is `Off: Torque Module` | [help: traction_control, traction_control_runtimes] |
| `Load (Abs)` that is right | Torque management estimates torque from it. It needs a modelled fuel equation, engine capacity and a calibrated MAP sensor | [help: torque_management, fuel_runtimes] |
| A driving and a driven speed source | Without both there is no slip | [help: percent_slip_calculation] |
| Gear detection | Only for slip targets per gear | [help: traction_control] |

- The help names no G5 model without traction control. For a Voodoo Neo, confirm that the folder exists.
- With the Traditional fuel equation `Load (Abs)` does not work correctly [help: fuel_runtimes], so the
  `Estimated Torque` that traction control works with is wrong [assumed]. A tune like this can show `Active` with
  little or random effect.

## 2. Driving and driven: Link's words

| Link word | Wheels | Common word |
| --- | --- | --- |
| `Driving` wheels | Connected to the drivetrain; the rear wheels on a rear wheel drive car | Driven axle |
| `Driven` wheels | Free rolling, the ground speed reference | Undriven axle |

[help: speed_sources, percent_slip_calculation]. This is the reverse of common use. A swapped pair gives slip with
the wrong sign under power, and traction control then never sees wheelspin.

Sources for each: one wheel, average, min or max of front or rear, average of four wheels, `GP Speed` 1 to 4,
outside front or rear, GPS speed [help: speed_sources]. On a four wheel drive car there is no free-rolling axle;
the list offers GPS speed [help: speed_sources]. How well it works as reference is
[assumed: GPS lag must be checked in a log].

## 3. The Slip value

Difference of driving and driven speed as a percent of the **driven** speed [help: percent_slip_calculation]:

    Slip % = (Driving - Driven) / Driven x 100

| Slip | Meaning [help: percent_slip_calculation] |
| --- | --- |
| 0% | Same speed |
| 10% | Driving wheels 10% faster |
| 100% | Driving wheels twice as fast |
| -10% | Driving wheels slower, for example braking |
| -100% | Driving wheels locked |

- At low ground speed the divisor is small: 2 km/h of difference is 2% at 100 km/h and 20% at 10 km/h
  [assumed: arithmetic]. That is why the speed lockout matters.
- Different tyre sizes give a constant slip offset. Remove it with `Driving Wheel Speed Correction` (%), or with
  the input calibration [help: speed_sources]. Target: slip near 0 when coasting in gear on a straight.
- In a corner the inside and outside wheels turn at different speeds. `Outside Front Speed`, `Outside Rear Speed`
  with `Blend Acceleration` need lateral acceleration [help: speed_sources].
- `Slip Filter` is a second order low pass filter, set by its corner frequency. A lower frequency gives less noise
  and more delay [help: speed_sources]. The delay is inside the control loop: with a low corner frequency the
  gains must be lower [assumed].
- The slip calculation was corrected in G4X 6.16.15 [help: ecu_firmware_version_information]. Slip figures from
  older logs do not compare.

## 4. When traction control is active

| Condition | Setting | `Traction Status` when it blocks [help: traction_control_runtimes] |
| --- | --- | --- |
| Function on | `Traction Mode` = `On` (`Off`, or `Disabled`: tables stay, no control) | `OFF` |
| Torque management on | `Torque Management Mode` | `Off: Torque Module` |
| Not disabled by input | `Disable Digital Input` is **not** active | `Disabled` |
| Engine speed high enough | `RPM Lockout` | `OFF: RPM Lockout` |
| Throttle high enough | `TPS Low Lockout`, on `TPS (Main)` | `OFF: TPS Lockout` |
| Ground speed high enough | `Speed Lockout`, on **driven** wheel speed | `OFF: Speed Lockout` |
| All passed, slip below target | - | `Ready` |
| Slip above target | - | `Active` |

- `Disabled` can mean the input, not the mode: `Traction Mode` = `Disabled` has no status of its own in the help.
- `Speed Lockout` uses the free-rolling wheels. In a standing start with wheelspin it stays locked out until the
  car itself moves fast enough. If it is too low, traction control works in launches and in tight turns in the
  pits [help: traction_control].
- A dead driven speed sensor reads as 0 speed: the status is `OFF: Speed Lockout` for the whole run if the
  lockout is above 0 [assumed].
- `TPS Low Lockout` looks at the real throttle, not the pedal. Torque management can close the e-throttle during a
  reduction. If the throttle falls below the lockout, traction control ends its own intervention, torque returns and
  the cycle starts again [assumed]. Set this lockout clearly below the throttle seen in an intervention.

## 5. Slip tables: threshold and target

- `Slip Threshold Table` gives the slip at which control starts **and** the slip that it then holds
  [help: traction_control]. `Traction Target Slip` shows the value in force.
- `Table 2 Activation` is the input that switches to `Slip Threshold Table 2`, for wet/dry or road/track
  [help: traction_control]; table 2 while it is active [assumed: polarity not stated]. `Active Traction Table`
  shows which one is in use.
- `Active Tables` selects one or two tables, with or without the overlay [help: traction_control].
- `Overlay Table`: a **percentage multiplier** on the active value, not an addition [help: traction_control]:

      Target = table value x (1 + overlay / 100)
      Help example: 50% slip, overlay 3% -> 51.5%

  To double a target of 5%, the overlay must be 100. An overlay of 5 gives 5.25%, not 10% [assumed: arithmetic].
- Vendor range: 3% (almost no slip) to 10% (enough to make the car slide). Usually less at higher speed
  [help: traction_control].

## 6. How it takes torque away and gives it back

1. `Slip` goes above `Traction Target Slip`. Status `Active`.
2. The control loop turns the slip error into a maximum torque value and hands it to torque management
   [help: traction_control].
3. Torque management takes the **lowest** of all maximum torque requests [help: torque_management_runtimes].
4. It retards the ignition up to `Trq. Red. Max Ignition Trim`, then adds cuts of its `Cut Mode`. The boost target
   is lowered at the same time, and the e-throttle target after boost has reached its minimum
   [help: torque_management].
5. When slip is no longer above the target, torque comes back at `Torque Recovery Rate` [help: traction_control].

- The **type of cut is not a traction setting**. It is `Cut Mode` in torque management (fuel, ignition or none)
  [help: torque_management].
- With cut set to none, no boost control and no e-throttle, ignition retard is all that is left.
- `Boost Recovery Rate` and `E-Throttle Recovery Rate` in torque management also limit how fast torque returns
  [help: torque_management]. A slow return after an intervention can come from any of the three rates.
- The torque value that traction control asks for has no runtime. It shows only in `Modified Possible Torque` and
  `Overall Torque Request` [help: torque_management, torque_management_runtimes].

## 7. Settings

| Setting | Meaning [help: traction_control] |
| --- | --- |
| `Traction Mode` | `Off`, `On`, `Disabled` |
| `Disable Digital Input` | Active = traction control off |
| `Torque Recovery Rate` | How fast torque returns |
| `RPM Lockout`, `TPS Low Lockout`, `Speed Lockout` | Off below these values |
| `Active Tables` | Number of slip tables, overlay |
| `Table 2 Activation` | Input for table 2 |
| `Proportional Gain`, `Derivative Gain` | Gains of the slip control |
| `Slip Threshold Table`, `Slip Threshold Table 2`, `Overlay Table` | Section 5 |

The help calls the loop "PID" in one place and "PD" in another, and lists only a P and a D gain
[help: traction_control]. There is no integral gain to set. A PD loop can hold a constant offset: slip that
settles a little above the target is normal for it [assumed].

## 8. Setup order

[assumed: order built from the needs in section 1; each step is from the pages cited there]

1. Modelled fuel and ignition tuned; `Estimated Torque` calibrated ([torque.md](torque.md) section 7).
2. All wheel speeds calibrated. `Driving` and `Driven` sources set. Slip 0 within about 1% when coasting.
3. Log `Slip` on normal hard laps with traction control off. The slip at the best acceleration is the first target.
4. Test torque management alone with a request, before traction control depends on it.
5. Set the lockouts. Speed lockout above pit speed.
6. Start with high slip targets and low gains, then lower the target.

## 9. Tuning the gains

- Wrong gains show as cycling: torque reduction, power, torque reduction [help: traction_control].
- The `PID Setup` view can show Traction Control live, in the runtimes `Proportional`, `Integral`, `Derivative`,
  `Feed Forward`, `Max Integral`, `Min Integral` [help: pid_setup].

| Log picture | Likely cause [assumed] | Try |
| --- | --- | --- |
| Slip and cut swing with a steady rhythm | P gain too high, or filter delay too long | Lower P; raise the `Slip Filter` frequency |
| Slip shoots far above target, then control is stable | Reaction too slow | More D or P; more ignition trim allowed in torque management |
| Cut flickers on a smooth road | Noise in `Slip`, D gain too high | Look at the wheel speeds first; lower D |
| Slip gone, power returns slowly | Recovery rates | `Torque Recovery Rate`, then the boost and e-throttle recovery rates |
| Second slip right after recovery | Recovery too fast | Lower the recovery rate |

## 10. Traction light and switches

- Light: a GP output on the disable input status, or on `Traction Status`. For a flashing light, a GP PWM at a low
  frequency [help: traction_control].
- The `Traction Limit` status also exists: `Inactive`, `Active`, `Off` [help: limit_runtimes]. In
  `Limits Flags Word` it is bit 7, value 128 [help: limit_runtimes].
- Factory stability control is a different path: on some vehicle CAN modes the DSC module sends
  `DSC Maximum Torque Request` [help: toyota_gt86_can_mode]. That also shows as `Torque Management Status`
  `Active`, while `Traction Status` stays `Ready` or `OFF` [assumed].

## 11. Traction control without the function

For ECUs without it, or as a simple backstop:

- `GP RPM Limit` with `Slip` on an axis: an RPM limit at high slip. The help names this use, also for lower boost by
  slip [help: percent_slip_calculation]. Limits: [protection.md](protection.md) section 5.
- Power management with a target speed curve [help: powermanagement].
- Boost by gear trim tables [help: boost_control_settings].

## 12. Runtime values to log

| Runtime | Unit or states |
| --- | --- |
| `Traction Status` | Section 4 |
| `Slip`, `Traction Target Slip` | % |
| `Active Traction Table` | Table in use |
| `Traction Limit` | Limit status |
| `Driving Wheel Speed`, `Driven Wheel Speed`, the four wheel speeds | Speed |
| `Torque Management Status`, `Estimated Torque`, `Overall Torque Request`, `Modified Possible Torque` | [torque.md](torque.md); names in older logs: section 12 there |
| `Torque Reduction Ignition Trim`, `Torque Management Cut %`, `Torque Management Boost Trim`, `Trq. Red. Ethrottle Trim` | What was actually done |
| `% Fuel Cut`, `% Ignition Cut`, `TPS (Main)`, `APS (Main)`, Engine Speed, `Gear`, `Lateral (Y) Acceleration` (older logs `Lateral (X) Acceleration`) | Context |

## 13. Reading a log

1. `Slip` above `Traction Target Slip` and status `Active`? If the status is a lockout, stop here: section 4.
2. `Active`, but `Torque Management Status` is `Inactive`: the requested maximum is above `Estimated Torque`, so
   there is nothing to reduce. Usually `Estimated Torque` reads too low [assumed].
3. Torque management active: which of the four actuators moved? Full ignition trim and no cut with slip still high
   means `Cut Mode` is off [assumed].
4. Cut present, no slip, status `Ready`: another function cuts. See [protection.md](protection.md) section 11.
5. Slip appears with both speeds steady: look for a spike in one wheel speed. A `Max` source takes the spike, an
   `Average` source halves it.

## 14. Changes by firmware version

| Version | Change [help: ecu_firmware_version_information] |
| --- | --- |
| G4X 6.16.15 | Wheel slip calculation fixed |
| G4X 6.17.8 | Traction Control and Torque Management added |
| G4X 6.22.8 | Fixed: traction control could stay active after slip had stopped or in a lockout |
| PCLink 6.19.99 | Label of the traction disable switch fixed [help: pclink_version_information] |

## 15. Flaws to look for

- `Traction Mode` on, `Torque Management Mode` off or never calibrated (section 1).
- `Driving` and `Driven` sources swapped, or both on the same axle: slip negative or always 0 (section 2).
- Overlay table filled with slip values instead of percent changes (section 5).
- Disable input active when the switch is not pressed: status `Disabled` for the whole log (section 4).
- `Speed Lockout` at 0 with a noisy speed signal at low speed (section 3).
- Slip targets above 10% at high speed, or below the slip that the tyres show in normal grip: constant intervention
  (section 5).
- `Trq. Red. Max Ignition Trim` 0 and `Cut Mode` off: nothing fast is left to reduce torque (section 6).
- Tyre size change without new speed calibration: constant slip offset (section 3).

## 16. Not documented

| Open point | What would settle it |
| --- | --- |
| Loop rate of the slip control | Log at the highest rate, look at the steps in the request |
| Units and range of `Torque Recovery Rate` and of the gains | Read them in PCLink |
| Which torque value the request starts from when slip begins | Log `Overall Torque Request` against `Estimated Torque` |
| Behaviour when one wheel speed sensor fails | Unplug test; look at `Slip` and `Traction Status` |
| Whether launch and traction control can act together | Log a launch with both on |
| Traction control on the Voodoo Neo and other G5 models | Look for the folder in PCLink |

# Link G4X and G5: ready-made output functions

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Overview: what turns each function on
- 2. Engine Fan
- 3. ECU Hold Power
- 4. Check Engine Light
- 5. Alternator Control
- 6. Tacho
- 7. Speedo Out
- 8. Shift Light (PWM)
- 9. IC Spray
- 10. Purge
- 11. Closed Loop Stepper and Rotary Oil Pump
- 12. Subaru Tumbler (TGV) Control
- 13. Chassis Power Relay
- 14. Runtime values to log
- 15. Flaws to look for
- 16. Not documented

Fuel pump control: [outputs-functions-2.md](outputs-functions-2.md). Pins, `Active State`, `Test`, custom conditions
and Virtual Aux chains: [outputs.md](outputs.md). DI high pressure pump: [fuel-extra-2.md](fuel-extra-2.md). AC clutch and
starter: [chassis.md](chassis.md). Idle valves: [idle.md](idle.md). Wiring: [wiring-outputs.md](wiring-outputs.md).

## 1. Overview: what turns each function on

| Function | On when | Output type |
| --- | --- | --- |
| Engine Fan 1-3 | ECT above `Engine Fan X Temperature`, or AC clutch on; blocked by driven speed | switched |
| Fuel pump | Prime at power-up, then while the engine turns: [outputs-functions-2.md](outputs-functions-2.md) | switched or PWM |
| ECU Hold Power | Ignition Switch on, then until the shutdown tasks are done | switched |
| CE Light | Fault codes; option for key on | switched |
| Alternator | Engine running, PID on battery voltage | PWM |
| IC Spray | Input active **and** switching value above `ON Value` | switched, slow cycle |
| Purge | Fixed: ECT > 50 degrees C, MAP < 90 kPa, rpm > 1800 | switched |
| TGV | Fixed: 65 degrees C, 2% throttle, 4000 rpm | H-bridge style pair |
| Chassis Power Relay | User conditions, as a GP Output | switched |

Sources: the sections below. Switched functions accept any Aux, Inj, Ign, Virtual Aux or CAN Aux
[help: auxiliary_outputs]; the PWM ones need a PWM-capable pin ([outputs.md](outputs.md)).

## 2. Engine Fan

Three fans with common lockout and timeout [help: enginefan]:

| Setting | Meaning |
| --- | --- |
| `Driven Speed Lockout` | At or above this `Driven Wheel Speed` **all** fan operation stops, including the AC condenser request. Hysteresis 5 kph. 0.0 kph = lockout ignored |
| `RPM Zero Timeout` | How long the fan may run once engine speed is zero. Counts only while the ECU has power |
| `Engine Fan X Output` | Must be set even when the fan is driven over CAN: the state is not calculated otherwise. Use a Virtual Aux |
| `Engine Fan X Temperature` | ECT at which the fan turns on |
| `Engine Fan X Hysteresis` | Degrees below that temperature at which it turns off |
| `Engine Fan X on with AC` | `Yes`: on 1 s after the AC clutch activates |

Vendor example [help: enginefan] [img: hmfile_hash_e0d16a45.png]: lockout 70 kph, timeout 30 s, fan 1 at 95 degrees
C with hysteresis 2 and AC = Yes, fan 2 at 100 degrees C with hysteresis 2 and AC = No. The results it lists:

| Situation | Fan 1 | Fan 2 |
| --- | --- | --- |
| 92 degrees C, AC on, 60 kph | on (AC) | off |
| Same, 80 kph | **off** | off |
| 100 degrees C, 60 kph | on | on |
| 100 degrees C, 80 kph | **off** | **off** |
| Cooling: 99 degrees C, then 94 degrees C (60 kph) | on, on | on, off |
| Engine stopped at 96 degrees C | on for 30 s | off |

- The lockout overrides temperature at any ECT. A car that is hot at speed with the fan needed (blocked duct, low
  speed limit setting, wheel speed error) gets no fan. In Link's wording `Driven Wheel Speed` is the free-rolling,
  unpowered wheels, and `Driving Wheel Speed` the powered ones [help: chassis_and_body_runtimes]. That is why the
  warning on the fan page can call the same setting "Non Driven Speed Lockout" [help: enginefan].
- A `Driven Wheel Speed` that reads high at standstill (noise on the input) also locks the fans out. So does a dyno
  run if its source is a powered wheel or gearbox sensor, or on a hub or four wheel dyno: raise the lockout or set
  0.0.
- **Contradiction on key-on behaviour** [help: enginefan]: the `RPM Zero Timeout` note says a hot engine runs the
  fan for that time at ECU power-on whether or not the engine runs; the warning says fans do not start if the
  engine has not been run since power-on. Test on the car.
- A fan that must run after key-off needs ECU power: `ECU Hold Power` with `Keep Alive Time` at least as long as
  the timeout [assumed]. The help names cooling fans as a use of hold power [help: power_supplies].
- Speed lockout fixes: 6.18.8 made it function correctly, 6.18.10 fixed low speed and 0 kph. Fan with Virtual Aux
  fixed in 6.17.8 [help: ecu_firmware_version_information].
- The ECT `Error Value` decides what the fan does with a dead sensor: the example uses 100 degrees C, which turns
  on both fans [img: hmfile_hash_e0d16a45.png]. An error value below the fan temperature leaves them off [assumed:
  follows from the condition].
- Fan speed by PWM has no function here. Use a GP PWM with ECT on the duty table axis ([outputs.md](outputs.md)).
- 350Z CAN mode forces fans and AC clutch off when the Ignition Switch input is inactive, since 6.22.8
  [help: ecu_firmware_version_information].

## 3. ECU Hold Power

Purpose: keep the ECU powered after key-off, mostly to home a stepper idle motor [help: ecu_hold_power,
power_supplies].

Three things are needed: an Ignition Switch input that is wired and set up, power wiring that lets the ECU hold its
relay, and an output selected in `ECU Hold Power` -> `Output` [help: ecu_hold_power].

**When power is held:** the output is configured, and the Ignition Switch is on; or it is off and at least one of
these holds: engine still rotating, ISC stepper resetting (if set to reset at key-off), another key-off function
finishing, `Keep Alive Time` not yet reached [help: ecu_hold_power].

| Setting | Detail [help: ecu_hold_power] |
| --- | --- |
| `Output` | Aux, or `Internal` on ECUs with the internal hold power relay |
| `Keep Alive Time` | Time held after the engine has stopped; 0 = no timed delay |
| `Kill Until Stalled` | `No`: fuel and ignition return if the key comes back on while the engine still turns (normal). `Yes`: only after rpm = 0; needed with a momentary push button as Ignition Switch |

Status `ECU Hold Power`: `OFF` = not used; `Inactive` = used, ignition on, normal power; `Active` = ignition off,
shutdown sequence running [help: ecu_hold_power]. `Active` therefore does **not** mean "output on": the output is
also on in `Inactive`.

G5 and G4X differ:

| | G4X | G5 |
| --- | --- | --- |
| Supply control inside the ECU | none; external scheme 2 or 3 must be followed exactly [help: power_supplies] | dedicated ignition switch pin and internal hold power relay (`Internal` options). The function page names Voodoo Pro [help: ecu_hold_power], the wiring page says G5 [help: power_supplies] |
| Without hold power | ECU dies with the supply | Ignition switch source `Internal`, hold power output `OFF` [help: power_supplies] |
| With hold power | Aux output on the main relay | Both `Internal`, or an Aux in scheme 2 (Aux 5-8, on Pro V2 ADIO 5-8, if high side is required) [help: power_supplies] |

- An inactive Ignition Switch is an engine kill (100% fuel and ignition cut). If nothing is wired, the source must
  be `OFF` or `Always On` [help: switch-functions].
- `ECU Hold Power` is one of the functions that can raise `Engine Kill Status` (100% fuel and ignition cut)
  [help: limit_runtimes].
- Loads fed from battery through an aux coil can keep a G4X alive through the flywheel diode, which looks like hold
  power that never ends [help: wiring_auxiliary_outputs]: see [wiring-outputs.md](wiring-outputs.md).

## 4. Check Engine Light

| Setting | Options [help: checkenginelight] |
| --- | --- |
| `Output` | Any switched output |
| `Engine Running` | `On When Fault Codes` (steady) or `Flash Fault Codes` |
| `Flash Mode` | `Long Tens`: long flash = 10, short = 1. `Short Tens`: short flashes for tens, a gap, short flashes for ones |
| `Key On with No Faults` | `ON` (lamp test as in most cars) or `OFF` |
| `Mask` | Table by fault number: 1 = hide that code from the light, 0 = show |

- Reading `Long Tens`: L S S = 12, L L S S S S = 24, L L L = 30 [help: checkenginelight]
  [img: hmfile_hash_fc336afb.png]. Codes repeat in a loop with a long pause between them. Meaning of the numbers:
  [fault-codes.md](fault-codes.md).
- `Mask` affects the light only: PCLink still shows the fault. Added in 6.21.12 [help: checkenginelight,
  ecu_firmware_version_information]. A masked list is worth reading in any tune review: a silent light is not proof
  of no faults.
- A note under `Long Tens` says that above 0 rpm the light stays on and does not flash codes
  [help: checkenginelight]. That contradicts the `Flash Fault Codes` option, unless it describes
  `On When Fault Codes`.
- The LED on some wire-in ECUs follows `Flash Mode` and `Mask` only [help: checkenginelight].
- `Fault Code Clear Switch` clears the ECU's codes and the light, not the list in PCLink; hold it for at least 1 s
  [help: switch-functions].
- To add warnings (temperature, knock) to the same lamp: send CE Light to a Virtual Aux and OR it in a GP Output
  [help: can_inputs_outputs].

## 5. Alternator Control

For alternators whose field is driven by the ECU, such as the NB MX5; not for alternators with their own regulator
and two voltage levels, such as the S2000 [help: altcontrol]. The setting also appears under `Chassis and Body`
[help: altcontrol_copy]. Added in 6.22.8 [help: ecu_firmware_version_information].

PWM duty = `Alt Control FF Table` + PID on (`Alt Control Target` - battery voltage), within `Min Clamp` and
`Max Clamp`. More duty = more field = more voltage. The output is off and the error reads 0 when the engine is off
[help: altcontrol].

| Setting | Vendor starting point (NB MX5) [help: altcontrol] |
| --- | --- |
| `Frequency` | As the original ECU; measure with a scope |
| P / I / D | 32 / 0.4 / 0 |
| `Alt Control FF Table` | 35% at idle with headlights and fans off. Axes: rpm and an electrical load value |
| `Alt Control Target Table` | One cell with both axes `None`, or lower at cruise and higher in overrun |

- If there is no load measurement, a math block that adds up fan and lamp states can be the load axis
  [help: altcontrol]; an equation is in [outputs-2.md](outputs-2.md).
- The ECU regulates the voltage it measures at its own supply, not at the battery post. Voltage drop in the ECU
  feed raises the real charging voltage [assumed].
- For a two-level alternator (for example K20 DC5: about 13 V with the output on, active low; about 14.5 V with it
  off) use a GP Output [help: k20dc5_pinout].
- PID Setup does not list this loop [help: pid_setup].

## 6. Tacho

0-12 V pulses for a **low-level** tachometer; it cannot drive one made for the coil negative terminal
[help: tacho].

| Setting | Detail [help: tacho] |
| --- | --- |
| `Max RPM` | Highest speed shown. 0 = no limit |
| `Multiplier` | 1.0 = one pulse per spark plug firing. Corrects for other cylinder counts |
| `Offset` | Constant needle offset; in rpm only once `Multiplier` is right |
| `Tacho Duty Cycle` | Percent of time the output is driven **low** |
| `Key On Sweep`, `Sweep RPM`, `Sweep Time` | Sweep at key-on; time is to reach `Sweep RPM` |

- A tachometer for N1 cylinders on an engine with N2 (four-stroke): `Multiplier` = N1 / N2, for example 4 cylinder
  dash with a V8 = 0.5 [assumed: pulses scale with firings].
- From 6.19.37, `Offset` and `Max RPM` exist (check `Max RPM` after an update), and the pulse count for rotary and
  2 stroke engines was corrected: an older tune needs a new multiplier [help: ecu_firmware_version_information].
- A tachometer capped below real rpm points at `Max RPM`, not at a trigger problem.

## 7. Speedo Out

| Setting | Detail [help: speedo_out] |
| --- | --- |
| `Source` | Speed used. Calibrate that source first. `Driven Wheel Speed` is the unpowered axle (section 2), so the gauge reads road speed under wheelspin |
| `Multi` | Output Hz per kph. 1.0 = 100 Hz at 100 kph |
| `Offset` | Constant correction |
| `Max Speed` | Cap of the signal, to protect the gauge or limit what another ECU sees |
| `Key On Sweep`, `Sweep Speed`, `Sweep Time` | Sweep at key-on |

- The page gives `Hz = kph x multi + offset`, but also says the offset is added to the input speed and is in speed
  units once `Multi` is right [help: speedo_out]. The release notes say 6.19.37 changed it from Hz to speed units,
  together with `Max Speed` replacing `Max Freq` [help: ecu_firmware_version_information]. So
  `(kph + offset) x multi` is the likely form today [assumed]. Set `Multi` at two speeds first, then the offset.
- `Sweep Speed` replaced `Sweep Freq` in 6.17.8 [help: ecu_firmware_version_information], although the page still
  describes it as a frequency.
- `Multi` for a gauge that needs K pulses per km: Hz = kph x K / 3600, so `Multi` = K / 3600.
- Speed values in the ECU are metric whatever PCLink displays; the formula is in kph.
- Non-linear gauges: use a GP PWM with a frequency table on speed [help: gp_pwm].

## 8. Shift Light (PWM)

Needs working gear detection [help: shift_light_pwm] ([chassis.md](chassis.md)).

- Light starts at (`Shift RPM Table` - `Shift Control Range`) for the current gear with `Start Duty Cycle`, rises
  linearly to `End Duty Cycle` at the `Shift RPM Table` value, and holds it above. "Linearly" is [assumed]; the
  rest is [help: shift_light_pwm].
- `Frequency`: 10 Hz flickers visibly; higher frequencies make a dimmed light; above 50 Hz has no use
  [help: shift_light_pwm].
- `Start Duty Cycle` = `End Duty Cycle` gives a light that simply switches on at the start of the range.
- In neutral or without a detected gear, the settings of gear 0 apply [help: shift_light_pwm]. If the light is dead
  on the car, check the `Gear` runtime first.
- Set the RPM limit above the shift value [help: shift_light_pwm]. The light reaches full only at the table value,
  so allow for driver reaction by lowering the table, not by widening the range.
- Vendor example: 10 Hz, 10% to 90%; gear 1 3750 rpm with range 800 starts at 2950 rpm [help: shift_light_pwm].
- An LED needs a 1 kohm series resistor [help: wiring_auxiliary_outputs].

## 9. IC Spray

Active only when `Input` is active **and** the value of `Switching Function` rose above `ON Value` and has not
dropped below `OFF Value`, and rpm is above `RPM Lockout` [help: icspray].

| Setting | Detail [help: icspray] |
| --- | --- |
| `Spray Period` | One on/off cycle, typically 5 to 10 s |
| `Spray Duty Cycle` | Share of on time, typically 25 to 50%; 100% = continuous |
| `Water Spray Mode` | `Resume`: continues the cycle where it stopped, so the pump may stay off at activation. `Reset`: always starts with a spray |
| `RPM Lockout` | Typically 400 rpm; 0 allows a test with the engine off |

- `ON Value` below `OFF Value` breaks the hysteresis. The function cannot switch on for *low* values.
- For manual or automatic control, send IC Spray to a Virtual Aux and OR it with the switch in a GP Output
  [help: auxiliary_outputs].
- Statuses as the switching parameter and "no parameter" work from 6.24.370 / 7.1.370; Virtual Aux as output from
  PCLink 6.15.41 [help: ecu_firmware_version_information, pclink_version_information].
- For a pump that must run longer after the event, use a GP Output with `Off Delay` in the chain.

## 10. Purge

On when all three are true: ECT > 50 degrees C, MAP < 90 kPa, rpm > 1800. There is nothing to set but the output
[help: purge].

- It is on or off, not PWM: a lambda step at 1800 rpm or when MAP crosses 90 kPa can be the valve. Log the output
  status next to the closed loop trim.
- At altitude, MAP can be below 90 kPa at full throttle, so it may stay on at full load.
- For other thresholds or a duty ramp, use a GP PWM instead of this function.

## 11. Closed Loop Stepper and Rotary Oil Pump

`CL Stepper Control`: off, `ON`, or `Rotary Oil Pump`. A stepper with 0-5 V position feedback follows a table. Not
for idle steppers: they have no feedback [help: closed_loop_stepper_control]. Pins are fixed per ECU:
[outputs.md](outputs.md), section 2.

| Setting | Detail [help: closed_loop_stepper_control] |
| --- | --- |
| Stepper Motor Type | The "reverse" types invert the direction, like swapping the first or the second output pair |
| `Stepper Hold Duty Cycle` | Duty at rest; typically 20-30% to limit heat |
| `CL Stepper Feedback` | Analog channel of the position sensor |
| `Fully Closed`, `Fully Open` or `Stepper Calibration` | Scale the feedback to 0-100% |
| Rotary Oiler/CL Stepper table | Target position; for oil, 0% = none, 100% = maximum delivery. Axes free |

- `Rotary Oil Pump` adds protection: a fault limits the engine to **2000 rpm** [help: closed_loop_stepper_control].
  A rotary that will not rev past 2000 rpm: check `CL Stepper Status`. In plain `ON` mode there is no such limit
  [assumed: the page ties it to the other setting].
- Position voltage must be low with minimum oil: about 0.8 V to 4 V [help: closed_loop_stepper_control]; the wiring
  page gives about 0.9 V and 4.4 V [help: metering_oil_pump_wiring].
- Set `Stepper Calibration` back to `Off` after the test [help: metering_oil_pump_wiring].
- Statuses: `Off`, `Fully Open`, `Fully Closed`, `Active` (moving), `Hold` (on target), `Fault`,
  `No Feedback Selected`. The runtime page swaps the descriptions of `Fully Open` and `Fully Closed`
  [help: auxiliary_output_runtimes].
- Oil quantity depends on engine and oil; the table values are the tuner's [help: closed_loop_stepper_control].
  Wiring: [wiring-outputs-2.md](wiring-outputs-2.md) section 9.

## 12. Subaru Tumbler (TGV) Control

Push-pull control of both valve motors, wired in **series** between Aux 7 and Aux 8. This page says those are the
only pins that support TGV [help: subaru_tgv_control]. The capability table instead gives ADIO 7/8 on Voodoo Pro V2,
and no TGV pins for Atom, Monsoon, Neo 4 and Neo 6 [help: auxiliary_outputs]. On Pro V2, confirm the `PWM Output`
list in PCLink.

| Condition | Valve [help: subaru_tgv_control] |
| --- | --- |
| Engine started below 65 degrees C | closed |
| Throttle moved (above 2%), or engine above 65 degrees C | open |
| Above 4000 rpm | always open |

- Path `Auxiliary Outputs` -> `TGV`: `PWM Output` = Aux 7/8, `Bank 1 Source`, `Bank 2 Source`. Needs a TPS or APS
  signal.
- Feedback is inverted: about 4.2 V closed, 0.4 V open. Calibrate 0.4 V = 100% and 4.2 V = 0%
  [help: subaru_tgv_control].
- Fuel becomes very rich with the valves closed: trim with a fuel overlay table that has the TGV position on its
  axis; the Subaru WRX V10 sample map shows it [help: subaru_tgv_control].
- Added in 6.16.27, closing improved in 6.21.14, temperature hysteresis added in 6.22.8
  [help: ecu_firmware_version_information]. The size is not stated.

## 13. Chassis Power Relay

A GP Output under another name, for the relay that feeds solenoids and similar loads. Same conditions, logic and
delays [help: chassis_power_relay]: see [outputs.md](outputs.md), section 4.

## 14. Runtime values to log

| Function | Runtimes |
| --- | --- |
| Fans | `Engine Fan 1-3 Output` (`Inactive`, `Active`, `Off`) [help: auxiliary_output_runtimes], same spelling in a CSV export [web: sample-pc-log-csv]; the `.rtcr` file says `Engine Fan 1 Status` [pclink: DefaultParameterConfig.rtcr]; `ECT`, `Driven Wheel Speed`, AC clutch status |
| Hold power | `ECU Hold Power`, `Ignition Switch` [help: auxiliary_output_runtimes, digital_input_runtimes] |
| Alternator | `Alt Control Target`, `Alt Control Error` (target - actual), battery voltage, output duty [help: auxiliary_output_runtimes] |
| Stepper | `CL Stepper Position`, `CL Stepper Status` [help: auxiliary_output_runtimes] |
| TGV | `TGV Bank 1`, `TGV Bank 2` [help: subaru_tgv_control] |
| Tacho, speedo, shift light | `Frequency` and `Duty Cycle` of the pin [help: auxiliary_output_runtimes], `Gear` |
| Purge, IC spray, CE light | Status of the pin [help: auxiliary_output_runtimes] |

The status is the command, not proof that the load runs ([outputs.md](outputs.md), section 9).

## 15. Flaws to look for

- `Driven Speed Lockout` low enough to stop the fans in slow running, or active on a dyno that turns that wheel;
  or a fan off point (temperature minus hysteresis) below the thermostat temperature, so the fan never stops.
- Fan driven over CAN with `Engine Fan X Output` = `None`.
- `RPM Zero Timeout` set but the ECU loses power at key-off: the timer cannot run.
- `Kill Until Stalled` = `Yes` with a normal key: the engine cannot be caught on overrun after a brief key-off.
- CE Light `Mask` hiding sensor or fuel pressure codes.
- Alternator P and I tuned while duty sits at `Max Clamp`: at idle the alternator may have no more output to give.
- Tacho or speedo wrong after an update across 6.19.37.
- Shift light tested in neutral: gear 0 settings apply.
- `Rotary Oil Pump` mode not selected on a rotary with a metering pump: a pump fault then limits nothing.
- Any of these outputs left in `Test`.

## 16. Not documented

| Open point | What would settle it |
| --- | --- |
| Fan start at key-on with a hot engine that has not run (two statements) | Key on with ECT above the threshold |
| Speedo offset formula, minimum and maximum frequency | Measure Hz at two speeds |
| Purge, TGV and fan switching hysteresis beyond the values above | Log slow crossings |
| Alternator loop rate and gain units | Log a load step |
| Whether `Flash Fault Codes` flashes above 0 rpm | Provoke a fault with the engine running |

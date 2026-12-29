# Link G4X and G5: outputs and output logic

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How an output is assigned
- 2. Which pin can do what
- 3. Pin settings: Active State, Test, Driver Type
- 4. GP Output: how the condition is evaluated
- 5. Switch Logic recipes
- 6. GP PWM
- 7. GP 3 Wire Solenoid
- 8. Virtual Aux, CAN Aux and GP Delay: chaining logic
- 9. Runtime values to log
- 10. Flaws to look for
- 11. Not documented

Timers, math blocks, GP H-Bridge, table slots: [outputs-2.md](outputs-2.md). Ready-made functions: fans,
CE light, tacho and others in [outputs-functions.md](outputs-functions.md), fuel pump in
[outputs-functions-2.md](outputs-functions-2.md). Wiring, current limits, back-feeding:
[wiring-outputs.md](wiring-outputs.md). DI fuel pump: [fuel-extra-2.md](fuel-extra-2.md). CAN streams that carry these
statuses: [can.md](can.md).

## 1. How an output is assigned

- Outputs are chosen **inside the function** (setting `Output`), not at the pin. Each pin has a `Function` setting
  under `Auxiliary Outputs` -> `Output Pins` that is always locked and only reports the user; double-clicking it
  opens that function [help: auxiliary_pin_settings].
- The pin's own settings (`Active State`, `Test`, `Driver Type`) move into the function that uses the pin. For an
  unassigned pin, `Test` is found under `Output Pins` [help: auxiliary_pin_settings].
- Spare injection and ignition drives can be auxiliary outputs too [help: auxiliary_outputs].
- Switched functions run on any Aux, Ignition, Injection, Virtual Aux or CAN Aux output [help: auxiliary_outputs].
- Function classes [help: auxiliary_output_wiring]:

| Class | Functions the help lists |
| --- | --- |
| Switched | AC Clutch, Anti Lag Solenoid, CE Light, Chassis Power Relay, Cruise Light, ECU Hold Power, Engine Fan 1-3, Fuel Pump Relay and Speed Relay 1 and 2, gearshift blip solenoid, `GP Output 1-12`, IC Spray, nitrous bottle pressure and non-progressive solenoids, Purge, Starter Solenoid, traction light, EThrottle Relay |
| PWM | Alternator Control, Boost Solenoid, Fuel Pump PWM, `GP PWM 1-8`, 2 wire ISC solenoid, progressive nitrous, Paddle Shift Actuator, Shift Light, Speedo Out, Tacho, VVT Solenoid, DI Fuel Pump Control PWM |
| Stepper | CL Stepper, ISC Stepper, Rotary Oil Pump |
| H-bridge | E-Throttle, GP H-Bridge |
| Synchronous | DI Fuel Pump Control NO/NC |

- GP Outputs rose by four in G4X 6.24.370 / G5 7.1.370 [help: ecu_firmware_version_information]. So a tune from
  older firmware offers 8, not 12 [assumed].
- From PCLink 7.8.2, loading a Voodoo Pro or G4X tune into a Voodoo Pro V2 moves the output pin assignments
  automatically [help: pclink_version_information]. Compare every output against the loom after such a load.

## 2. Which pin can do what

"G4X" below means all G4X ECUs plus the G5-generation GT86/BRZ plug-in, which the help groups with them. All rows:
[help: auxiliary_outputs, output_limitations].

PWM-capable pins (CAN Aux 1-16 can do PWM on every model):

| ECU | Aux | Inj and Ign | ADIO |
| --- | --- | --- | --- |
| G4X | 1-10 | Inj 1-8, Ign 1-8 | none |
| Voodoo Pro | 1-14 | Inj 1-12, Ign 1-8, Ign 9-12/Inj 13-16 | none |
| Voodoo Neo 4 | 1-12 | Inj 1-8, Ign 1-6 | 1-6 |
| Voodoo Neo 6 | 1-6 | Inj 1-12, Ign 1-8 | 1-6 |
| Voodoo Pro V2 | 1-6 | Inj 1-12, Ign 1-8, Ign 9-12/Inj 13-16 | 1-8 |
| G5 Core plug-ins | 1-16 | Inj 1-8, Ign 1-8 | none |

The table is the family maximum; a model has only the pins in its pinout ([pinouts.md](pinouts.md)). On G4X, Aux
11-16 are therefore switched only.

| ECU | High side | Internal H-bridge | External H-bridge pairs | 3 wire solenoid pairs | Stepper 6 wire / 4 wire | TGV |
| --- | --- | --- | --- | --- | --- | --- |
| Atom, Monsoon | none | see note | Aux 1/2, 3/4 | Aux 1/2, 3/4 | cannot drive steppers | none |
| Fury, Xtreme; Storm as the help prints it, but see the Storm X note | Aux 5-8, 9-10 | Aux 9/10 | Aux 1/2, 3/4 | Aux 1/2, 3/4 | Aux 5-8 both | Aux 7/8 |
| G4X plug-ins, GT86/BRZ | Aux 5-8 on some, 9-10 | Aux 9/10 | Aux 1/2, 3/4 | Aux 1/2, 3/4 | Aux 5-8 both | Aux 7/8 if high side chip is fitted |
| Voodoo Pro | Aux 5-8, 9-12 | Aux 9/10, 11/12 | Aux 1/2, 3/4 | Aux 1/2, 3/4 | Aux 5-8 both | Aux 7/8 |
| Voodoo Neo 4 | Aux 3-6 | Aux 3/4, 5/6 | Aux 1/2, ADIO 1/2 | Aux 1/2, ADIO 1/2 | Aux 7-10 / not possible | none |
| Voodoo Neo 6 | Aux 3-6 | Aux 3/4, 5/6 | Aux 1/2, ADIO 1/2 | Aux 1/2, ADIO 1/2 | Inj 9-12 / not possible | none |
| Voodoo Pro V2 | ADIO 5-8, Aux 1-4 | Aux 1/2, 3/4 | ADIO 1/2, 3/4 | ADIO 1/2, 3/4 | ADIO 5-8 both | ADIO 7/8 |
| G5 Core plug-ins | Aux 5-8 on some, 9-12 | Aux 9/10, 11/12 | Aux 1/2, 3/4 | Aux 1/2, 3/4 | Aux 5-8 / Aux 5-8 on some | Aux 7/8 on some |

- Note: the help's H-bridge row says "All G4X ECUs" Aux 9/10, but its high side row says Atom and Monsoon have no
  high side pins, and its specification says Aux 9 and 10 exist only on Xtreme, Fury, Storm and selected plug-ins
  [help: auxiliary_outputs]. Trust the pinout.
- **Storm X:** the help lists `Aux 9/10` for it [help: auxiliary_outputs, output_limitations], but its header has
  neither the pins nor a bridge supply [img: hmfile_hash_e5795e70.png] and the guide lists `Aux 1-8` only
  [pdf: stormx-quickstart-guide-2020-02-05 p3]. Read the `Storm, Fury, Xtreme` row without 9-10 and without an
  internal bridge: an E-throttle needs an external driver [help: e-throttle].
- Pins 5-8 (ADIO 5-8 on Pro V2) are the switchable high side drivers. Internal H-bridge pins are push-pull: they
  are always driven high or driven low, never floating [help: auxiliary_outputs].
- An external pair needs extra hardware such as Link's external E-throttle driver [help: auxiliary_outputs,
  gphbridge].
- Some plug-ins invert certain outputs in hardware [help: auxiliary_outputs]: see
  [plugin-pinouts.md](plugin-pinouts.md) before you judge an `Active State`.
- Synchronous output: any Inj or Ign; also Aux 7-10 on Neo 4 and Aux 15-16 on G5 Core plug-ins
  [help: auxiliary_outputs].
- An ADIO pin is either an input or an output, and it cannot be a frequency or duty input [help: adio_settings].

Internal flywheel diode when an Inj or Ign drive is used as an auxiliary output [help: auxiliary_outputs]:

| ECU | With diode | Without diode |
| --- | --- | --- |
| G4X | none | Inj 1-8, Ign 1-8 |
| Voodoo Pro | Ign 9-12/Inj 13-16 | Inj 1-12, Ign 1-8 |
| Voodoo Neo 4 | Ign 5-6 | Inj 1-8, Ign 1-4 |
| Voodoo Neo 6 | Inj 9-12, Ign 5-8 | Inj 1-8, Ign 1-4 |
| Voodoo Pro V2 | Inj 9-12, Ign 9-12/Inj 13-16 | Inj 1-8, Ign 1-8 |
| G5 Core plug-ins | Ign 5-8 | Inj 1-8, Ign 1-4 |

A PWM solenoid on a pin without a diode needs an external one. Inj and Ign pins have no pull-up in auxiliary mode
[help: auxiliary_outputs], so they cannot signal "high" to a controller input by themselves [assumed]. The same
page's ignition specification calls the ignition pins fly-wheeled in auxiliary mode, against this table;
[help: wiring_auxiliary_outputs] says neither Ign nor Inj drives have diodes, which holds for G4X only. The injection
specification excepts only Neo 6 Inj 9-12 and Voodoo Pro Inj 13-16, not Pro V2 [help: fuel_injector_drives].
Link's specification pages give every Neo and Pro V2 `Ign` output 5 A, 100 ohm to 8 V and a flywheel diode
[web: kb-g5-neo-specification, kb-g5-pro-v2-specification]; unresolved, see [hardware.md](hardware.md) section 12.

## 3. Pin settings: Active State, Test, Driver Type

| Setting | Effect |
| --- | --- |
| `Aux X Active State` | `Low`: the pin is pulled to ground when the function is active. `High`: the pin floats when active and is pulled to ground when inactive [help: auxiliary_pin_settings] |
| `Aux X Driver Type` (Aux 5-8) | `Low Side`: Low = grounded, High = floating. `High Side`: Low = floating, High = pulled to 12 V [help: auxiliary_pin_settings] |
| `Aux X Test` | `OFF`, `ON` (holds the active state; flip `Active State` to move the pin), `ON (PWM)` (50% duty at `Test Frequency`) [help: auxiliary_pin_settings] |
| `Test Frequency` | Listed for Aux 1-10 only [help: auxiliary_pin_settings]. ADIO pins have it too [help: adio_settings] |
| `Aux X Open Circuit Detection` (Aux 11-16) | `ON`: the pin status becomes `Fault` when an open circuit is detected [help: auxiliary_pin_settings] |

- For a high side driven load, use `Driver Type` = `High Side` **and** `Active State` = `High`. `High Side` with
  `Low` drives the load whenever the function is inactive [assumed: follows from the two rows above].
- Low side drives have a pull-up (1.5k to battery; 100 ohm to 8 V on Neo 4 Aux 7-12 and G5 Core Aux 15-16)
  [help: auxiliary_outputs]. A controller input on such a pin sees high while the driver is off
  [help: wiring_auxiliary_outputs]. Controllers that are on with a high signal need `Active State` = `High`.
- A switched aux reads `Active` when the pin is set to its `Active State` [help: auxiliary_output_runtimes]: the
  status is the logical state, the pin level follows from `Active State`.
- On an H-bridge pair, the `Active State` of the first aux reverses the drive direction. The help states it for the
  E-throttle [help: e-throttle_first_time]; for the GP H-Bridge it is likely [assumed].
- Virtual Aux test was fixed in 6.24.370 / 7.1.370; CAN Aux gained `Test` on and PWM in 6.23.10. The status with
  `Test` = ON on a pin set up as PWM was fixed in 6.27.6 / 7.4.6 [help: ecu_firmware_version_information].
- A forgotten `Test` appears in the tune as a function that ignores its conditions [assumed]. ADIO pins report it:
  `Function` reads `Test (On)` or `Test (PWM)` [help: adio_settings].

## 4. GP Output: how the condition is evaluated

Path: `Auxiliary Outputs` -> `GP Output` -> `GP Output 1` and so on [help: wrx11_baseconfig]. Settings stay hidden
until an `Output` is selected [help: gpoutput].

| Setting | Meaning [help: gpoutput] |
| --- | --- |
| `Label` | Added to the runtime name of the selected aux |
| `Output` | Aux, aux injector, aux ignition or Virtual Aux; CAN Aux also works for switched functions [help: auxiliary_outputs] |
| `On Delay` | The combined condition must be true continuously for this long before the output turns on |
| `Off Delay` | The combined condition must be false continuously for this long before the output turns off |
| `Switch Logic` | How conditions 1 to 3 combine, see below |
| `SW Parameter 1` to `3` | Most runtime values and statuses |
| `SW Cond 1` to `3` | `>`, `<`, `>=`, `<=`, `=`, `/=` (not equal). The page also defines `Function Active`: true when that function is active, whatever its value |
| `SW Value 1` to `3` | Threshold. PCLink shows it under the **name of the chosen parameter**, not as "Value"; for a status it is a list |

Order: each condition is true or false, `Switch Logic` combines them, then the delays act on the result [assumed:
order of the page; the help says "activation requirements"]. Brackets are evaluated first [help: gpoutput].

| `Switch Logic` option | On when |
| --- | --- |
| `Cond 1 ONLY` | 1 |
| `Cond 1 AND 2` | 1 and 2 |
| `Cond 1 AND 2 AND 3` | all three |
| `Cond 1 OR 2` | 1 or 2 |
| `Cond 1 OR 2 OR 3` | any |
| `Cond (1 AND 2) OR 3` | 1 and 2 together, or 3 alone |
| `Cond (1 OR 2) AND 3` | 3, together with 1 or 2 |

What follows for a review:

- **No built-in hysteresis.** `Engine Speed > 4500` with `Off Delay` 0.1 s turns off at 4500 rpm or below after 0.1
  s [help: gpoutput]. Delays are in time, so a noisy signal resting on the threshold still toggles, only slower.
  Use the self-reference recipe in section 5.
- Conditions beyond the selected logic are ignored: a filled `SW Parameter 3` does nothing under `Cond 1 AND 2`
  [help: gpoutput].
- There are exactly 7 logic forms. `1 OR (2 AND 3)` must be entered by moving the lone condition to slot 3.
- Status conditions: the vendor finds `=` and `/=` usually easier [help: gpoutput]. Status numbers are 0 Inactive,
  1 Active, 2 Off [help: dataforcan] and 3 Fault for CAN DI [help: can_inputs_outputs]. So `/= Active` is also true
  for `Off` and `Fault`, while `= Inactive` is false when the source is not set up. This is the difference between a
  fail-on and a fail-off condition.
- `Gear` is entered as a number: `Gear > 2` means third and above, `Gear /= 3` excludes third only
  [help: gpoutput].
- Pressure thresholds against `MAP` are absolute kPa in the examples: 200 kPa stands for 1 bar of boost
  [help: gpoutput].
- The help says IAT above 70 degrees C in the water injection example's setup, but its summary sentence says "less
  than 70"; the settings (`IAT > 70`) are the sensible reading. Another example ends with `Digital Input 5 = 5`, an
  error for `Active` [help: gpoutput].
- On Delay exists from G4X 6.17.8; 6.24.370 / 7.1.370 fixed parameter selection failing with some runtimes
  [help: ecu_firmware_version_information]. Older pages call the delays `SwOff Timer` and the logic `Sw Logic`
  [help: timers, gp_pwm].

## 5. Switch Logic recipes

**Hysteresis** (on above 4000, off at 2000 or below) [help: gpoutput]:

| `Switch Logic` | Slot 1 | Slot 2 | Slot 3 |
| --- | --- | --- | --- |
| `Cond (1 AND 2) OR 3` | `Engine Speed > 2000` (off point) | `Aux 2 = Active` (the output itself) | `Engine Speed > 4000` (on point) |

The self-reference must name the output that this GP Output drives. If the tuner moves the function to another pin
and leaves slot 2 on the old one, the hysteresis is lost: it switches on and off at the slot 3 value. For "on
below, off above", mirror both comparisons (`<`), with the off point in slot 1.

The following recipes are built from the documented options but are not in the help [assumed].

| Goal | `Switch Logic` | Slots |
| --- | --- | --- |
| Latch, set wins | `Cond (1 AND 2) OR 3` | 1: reset `/= Active`; 2: own output `= Active`; 3: set `= Active` |
| Latch, reset wins | `Cond (1 OR 2) AND 3` | 1: set `= Active`; 2: own output `= Active`; 3: reset `/= Active` |
| Window | `Cond 1 AND 2` | 1: value `>` low; 2: value `<` high (vendor example 4000 to 6500 rpm [help: gpoutput]) |
| Auto plus manual switch | `Cond 1 OR 2` | 1: Virtual Aux holding the auto function `= Active`; 2: switch `= Active` (vendor example for IC Spray [help: auxiliary_outputs]) |
| Auto with condition plus override | `Cond (1 AND 2) OR 3` | 3: override input `= Active` (vendor example [help: gpoutput]) |
| Fixed-length pulse | `Cond 1 AND 2` | 1: `Timer 1 > 0`; 2: `Timer 1 <= 2.000` (vendor example [help: timers]); see [outputs-2.md](outputs-2.md) for the `Max Time` trap |

Side effects of self-reference [assumed: follows from the status and delay rules]:

- During `Off Delay` the status is still `Active`, so the slot 2 term stays true. A signal that recovers above the
  off point within the delay keeps the output on.
- With `On Delay`, the on condition must hold for the whole delay, because the output is not yet `Active`.
- A latch starts from the unset state at power-up, because its own status is not `Active` then.

To run a single wire VTEC solenoid from the ECU without a relay: Aux 5-8 (ADIO 5-8 on Pro V2 [assumed]),
`Driver Type` High Side [help: gpoutput]. The driver supplies 0.5 A, so the coil must be above 30 ohm
[help: wiring_auxiliary_outputs].

## 6. GP PWM

- On conditions, `On Delay` and `Off Delay` work as for a GP Output. While on, the pin outputs the table duty;
  while off, 0% duty with the polarity applied [help: gp_pwm].
- During `Off Delay` it continues to PWM from the table, not at a frozen value [help: gp_pwm].
- 100% = fully on, 0% = fully off [help: gp_pwm]. "On" is the `Active State`: with `Active State` = `Low`, 80% duty
  grounds the pin 80% of the time.
- Duty comes from the table `Aux x PWM DC` (0-100%). Frequency is constant, or from the table `Aux x PWM Freq` in
  `Table` mode. Both tables sit under `Auxiliary Outputs` in the settings tree [help: gp_pwm], with free axes
  ([tables.md](tables.md)).
- The minimum frequency has been 1 Hz for settings and 0.6 Hz for the GP PWM frequency table since 6.16.15; it was
  10 Hz before [help: ecu_firmware_version_information]. The maximum is not documented.
- The aux status is `Active` only while duty is above 0 [help: auxiliary_output_runtimes]. So logic that watches a
  PWM output sees `Inactive` when the conditions are met but the table gives 0%. Watch a GP Output on a Virtual Aux
  with the same conditions instead.
- Uses named by the help: narrow band sensor heater [help: closed_loop_lambda_cll], flashing traction light at low
  frequency [help: traction_control], frequency output to an old speedometer, water injection [help: gp_pwm].

## 7. GP 3 Wire Solenoid

Any PWM function can drive two complementary outputs. Select `GP 3 Wire Solenoid` (last entry in the output list)
in that function, then set `Auxiliary Outputs` -> `GP Output` -> `GP 3 Wire Solenoid` -> `Output` to a pair
[help: gp3wiresolenoid].

- Only one exists per ECU. Selecting it in a second function turns the first one off [help: gp3wiresolenoid].
- That page names only Aux 1/2 and 3/4; the pair table in section 2 adds the ADIO pairs [help: auxiliary_outputs].
- For idle valves use the idle function's own 3 wire options: [idle.md](idle.md).

## 8. Virtual Aux, CAN Aux and GP Delay: chaining logic

| Item | Count | Switched | PWM | Notes |
| --- | --- | --- | --- | --- |
| Virtual Aux | 8 [help: auxiliary_output_runtimes] | yes | no | Status only [help: auxiliary_outputs] |
| CAN Aux | 16 | yes | yes | Status, duty and frequency runtimes. Added in 6.18.8 [help: can_inputs_outputs, ecu_firmware_version_information] |
| `GP Delay 1-4` | 4 | - | - | Digital input function: delays an input or output, with `On Delay` and `Off Delay` [help: switch-functions]. Added in 6.17.8 |

- Neither needs a CAN bus: a CAN Aux also serves as an internal variable [help: auxiliary_outputs]. It leaves the
  ECU only if a stream carries it, for example the Razor PDM stream ([can-devices.md](can-devices.md)).
- A Virtual Aux is `Off` (2) until a function selects it, `Inactive` when assigned and not on, `Active` when on
  [help: auxiliary_output_runtimes].
- Switched digital input functions accept Virtual Aux channels as their source [help: switch-functions]. Uses the
  help names:

| Consumer | Setting or purpose |
| --- | --- |
| Switch functions, GP Input, GP Delay | source list [help: switch-functions] |
| Timers | `Activation` [help: timers] |
| Race Timer | `Activation Input` with a GP Output for complex start conditions [help: racetimer] |
| Anti-lag | arming [help: antilag_settings] and the three Table 2 activations [help: antilag_dual_tables] |
| RPM Limit, MAP Limit | `Dual Limit Activation` [help: engine-protection] |
| GP H-Bridge | `Enable Input` [help: gphbridge] |
| ECU logging | start conditions [help: ecu_logging] |
| Oil Pressure Switch | Virtual Aux or math block; raises fault code 68 [help: switch-functions] |

**More than three conditions:** let GP Output A write three conditions to Virtual Aux 1, then use
`Virtual Aux 1 = Active` as one condition of GP Output B: five conditions with one Virtual Aux, two more per extra
link.

**Modify another function's output:** point the function at a Virtual Aux (switched) or CAN Aux (PWM), then build
the physical output from it. For PWM, a GP PWM drives the pin with `CAN Aux 1 Duty` as the axis of its
`Aux x PWM DC` table. The help describes the principle [help: can_inputs_outputs]; the table arrangement is
[assumed].

**Functions controlled over CAN still need an output.** The fan state is only calculated when an `Output` is set:
choose an unused Virtual Aux [help: enginefan, nissan_350z_can_mode].

**GP Delay** treats non-active states separately: the input must stay in the *same* non-active state (`Inactive`,
`Off` or `Fault`) for the `Off Delay` before the output takes that state [help: switch-functions].

Evaluation order and rate of GP Outputs are not documented. Assume every link in a chain can add one calculation
cycle, and never build a race between two links.

## 9. Runtime values to log

A PCLink CSV log appends a name to the channel, for example `Aux 5 - TVIS` or `Aux 8 - CE Light`
[web: sample-pc-log-csv] (one third-party log from 2023). The help names:

| Runtime | Use |
| --- | --- |
| Aux 1-16, Aux Injector, Aux Ignition, `Virtual Aux 1-8` status | `Inactive`, `Active`, `Off` (not set up), `Fault`. For Aux 11-16 `Fault` needs open circuit detection; on other pins it means a hardware fault [help: auxiliary_output_runtimes] |
| Aux, Aux Inj, Aux Ign `Duty Cycle` and `Frequency` (log: `Aux 1 Duty`, `Inj 1 Freq`) | Non-zero only for PWM functions; a switched output shows 0% even when on [help: auxiliary_output_runtimes] |
| `CAN Aux 1-16` status, `Frequency`, `Duty Cycle` | As above [help: can_runtimes] |
| `ADIO X (Status)`, `ADIO X Freq (Hz)`, `ADIO X Duty (%)` | ADIO outputs; `ADIO X Voltage (V)` reads 0 V while the pin is an output [help: adio_settings] |
| `Aux 11-16 Driver Status` | Driver problem on that group [help: ecu_status_runtimes] |
| `GP Input 1-8` and other switch functions | The inputs of the logic [help: digital_input_runtimes] |

To prove a condition from a log, record its parameters, the output status and every Virtual Aux in the chain at the
same rate. The status is the command: a blown fuse or a broken relay coil still shows `Active` [assumed], except on
Aux 11-16 with open circuit detection.

## 10. Flaws to look for

- `Switch Logic` that leaves a filled condition unused, or a lone OR condition in the wrong slot (section 4).
- A threshold without hysteresis on a noisy value (MAP, lambda, oil pressure): the status toggles in the log.
- Self-reference to an old pin after an output move; check it after a tune was loaded into a different model.
- `= Inactive` or `/= Active` chosen without regard to `Off` and `Fault`.
- Logic that watches a PWM output whose table reaches 0% (section 6).
- PWM on a pin without a flywheel diode, or a PWM function planned for G4X Aux 11-16 or a Virtual Aux.
- Two functions set to `GP 3 Wire Solenoid`: the later one turns off the earlier one.
- `Driver Type` High Side with `Active State` Low: load energised at rest.
- `Test` left at `ON` or `ON (PWM)`. Not a flaw on the output of a Toyota or Lexus throttle clutch: `Test (PWM)` at
  250 Hz is the vendor's setting there [help: e-throttle_first_time, toyota_clutched_e-throttle_wiring], see
  [ethrottle.md](ethrottle.md) section 2.
- A CAN controlled fan with its `Output` left at `None`: its state is never calculated (section 8).

## 11. Not documented

| Open point | What would settle it |
| --- | --- |
| Evaluation rate and order of GP Outputs and Virtual Aux | Log a chain at the highest rate; measure with a scope |
| Whether two functions can share one output, and what PCLink does on conflict | Try it offline and read `Function` |
| Behaviour of a condition when its sensor is in fault | It probably sees the sensor's `Error Value` where one exists; check in [sensors.md](sensors.md) |
| Whether latches are clear after a brief power dip | Power cycle with logging |
| Maximum PWM frequency, and whether pins share a frequency | Edit box limits in PCLink; scope |
| Pin levels while the ECU boots or is flashed | Scope |

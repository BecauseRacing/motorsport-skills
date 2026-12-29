# Link G4X and G5: sensors and input settings

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Input types
- 2. Pin settings: analog and temperature inputs
- 3. Pin settings: digital inputs
- 4. ADIO pins
- 5. What happens on a sensor fault
- 6. Analog functions
- 7. MAP and BAP
- 8. Switch functions
- 9. Frequency inputs: speed, RPM, turbo, ethanol
- 10. Accelerometer
- 11. Wideband inputs and controller error codes
- 12. Throttle Safety Switch
- 13. Terms with an exact meaning
- 14. Runtime values to log
- 15. Flaws to look for
- 16. Not documented

Linear and table calibrations, built-in curves of temperature, MAP and wideband sensors: [sensors-2.md](sensors-2.md).
Pins per model: [pinouts-2.md](pinouts-2.md). Wiring drawings: [wiring.md](wiring.md). Counts: [hardware.md](hardware.md).

## 1. Input types

| Pin | Measures | Notes |
| --- | --- | --- |
| `An Volt` | 0-5 V | No pull-up. A voltage outside the range does no damage but is not measured [help: analog_input_wiring] |
| `Temp` (An Temp) | 0-5 V | Internal pull-up for NTC and PTC sensors. If the pull-up is locked on, it also loads other sensors [help: analog_input_wiring] |
| `DI` | Switch or frequency | On above 1.8 V, off below 1 V; readable to more than 10 kHz, depending on amplitude [help: digital-inputs] |
| `ADIO` | Analog, switch or output | G5 Neo and Pro V2; no frequency input [help: adio_settings] |
| CAN DI, CAN DI Frequency, CAN Analog | Values from the bus | Usable in most functions like wired pins [help: can_inputs_outputs] |

- Unused analog inputs can be switch inputs [help: digital-inputs]. `Active State` for that use came with 6.16.15; An Temp
  pins as switch and gear position inputs with 6.19.37 [help: ecu_firmware_version_information].
- Cam position signals for VVT must be on `DI 1`-`DI 4` [help: digital-inputs]. On those pins any pairing with solenoid
  outputs works; same-number pairs are only a recommendation [help: digital_input_wiring].
- `An Volt 13` and `An Volt 14` did not work as switch inputs before G5 7.4.6 [help: ecu_firmware_version_information].

## 2. Pin settings: analog and temperature inputs

PCLink moves the pin settings to the function that uses the pin. They sit under `Analog Inputs -> Input Pins` when several
functions share it, which is possible only when it is used as a switch. `Function` is locked and shows the user of
the pin; `Connection List` shows all direct users, but not table axes or GP output conditions [help: analog_pin_settings, digital_pin_settings].

| Setting | Meaning |
| --- | --- |
| `Analog X Error Low`, `Analog X Error High` | Voltage limits. Outside them the input goes to fault [help: analog_pin_settings] |
| `Analog Temperature X Pull-up Resistor` | 1 kOhm, 10 kOhm or Off, where the hardware allows it |
| `External Pull-up resistor` | The value of a resistor you fitted. Used only by calibrations in Ohms. Visible for temperatures, GP Analog and Fuel Level when the pin has no active internal pull-up |
| `External Pull-up resistor` = `Raw Ohms` | The incoming number is already a resistance, for example from CAN. From 6.26.11 / 7.3.11 [help: ecu_firmware_version_information] |
| `Error Value` | Belongs to the function, in its unit: the value used while the input is in fault |
| `Calibration` | How voltage or resistance becomes the sensor value |

Temperature pull-ups by model, according to the help [help: analog_pin_settings]:

| ECU | Temp 1, Temp 2 | Temp 3, Temp 4 |
| --- | --- | --- |
| Monsoon | fixed 1 kOhm | - |
| Storm | fixed 1 kOhm; the quick start guide says selectable [pdf: stormx-quickstart-guide-2020-02-05 p2] | Temp 3 fixed 1 kOhm |
| Fury, Xtreme, Voodoo Pro | 1 kOhm, 10 kOhm or Off | fixed 1 kOhm |
| Voodoo Neo 4, Neo 6, Pro V2 | configurable | configurable |

For the Atom X the sentence "all other G4X ECUs" implies selectable, but its guide says "1KΩ Internal Pullup" and thermistor
sensors only [pdf: atomx-quickstart-guide p2], the same words as for the Monsoon X, whose pull-ups are fixed
[pdf: monsoonx-quickstart-guide p2]. A lock symbol on the setting in PCLink settles it.

An example in the help shows a MAP input with limits 0.05 V and 4.95 V, `Error Value` 0.0 kPa, calibration `Link 4 Bar` and
`Filter` Low [img: hmfile_hash_67733e06.png].

## 3. Pin settings: digital inputs

[help: digital_pin_settings]

| Setting | Shown for | Meaning |
| --- | --- | --- |
| `DI x Pull-up resistor` | All | Pull-up to **12 V** in the help; on Neo and Pro V2 4.7 kOhm to battery voltage (below). Needed when the device only pulls to ground |
| `DI x Active Edge` | Speed functions | Count on rising or falling edge |
| `DI x Active State` | Switch functions | Active when the input is high or low |
| `DI x Input Latch` | Switch functions | On: each press toggles the state. Off: active while pressed |
| `Connection List` | All | Functions that use the pin |

- Switch to ground: pull-up on, `Active State` low. Switch to 12 V: pull-up off, `Active State` high
  [help: pull-up_resistors, digital_input_wiring] for the pull-up; the active state follows from it.
- Neo and Pro V2 pull-up value: 4.7 kOhm [web: kb-g5-neo-specification, kb-g5-pro-v2-specification].
- Menu: `Digital Inputs -> Input Pins -> DI x` when two or more functions share the pin, otherwise with the function.
- Release 6.21.12 added a configurable filter per DI for frequency use [help: ecu_firmware_version_information]. The
  settings page does not describe it.
- `CAN DI Latches` are under `Digital Inputs`: `Off`, `On Default Inactive`, `On Default Active` [help: can_inputs_outputs].

## 4. ADIO pins

On Voodoo Neo 4, Neo 6 (`ADIO 1-6`) and Pro V2 (`ADIO 1-8`). Each pin can be a switched input, an analog input, a switched
output or a PWM output. It cannot read frequency or duty cycle, so no wheel speed and no ethanol sensor
[help: adio_settings].

| `Function` (always locked) | Pin is | `ADIO X Voltage` shows |
| --- | --- | --- |
| `Off` | Unused, weak 12 V pull-up off | Pin voltage |
| `On Level` | Switched input | Pin voltage |
| `Analog` | Analog input | Pin voltage |
| `Off/On` | Switched output | 0 V |
| `PWM` | PWM output | 0 V |
| `Test (On)`, `Test (PWM)` | Output under test | 0 V |

- `ADIO X Voltage` **stops at 5 V** although the pull-up goes to 12 V and 12-14 V on the pin is harmless
  [help: adio_settings]. A reading of 5.00 V means "5 V or more".
- `ADIO X Error Low` and `ADIO X Error High` exist only for analog use; `ADIO X Active State` for switch and output use;
  `ADIO X Pull-up resistor` and `ADIO X Input Latch` only for switch use.
- `Active State` as an output: whether the active state is high (floating) or low (pulled to ground).
- `ADIO X Test` = ON holds the active state; ON (PWM) gives 50 % duty at `Test Frequency`.
- As outputs they are low side; only `ADIO 5-8` of the Pro V2 can also switch high side
  [pdf: g5-voodoo-pro-v2-quickstart-guide p3; pdf: neo4-quickstart-guide p5].
- The internal pull-up is 1.5 kOhm to battery voltage and belongs to switched input use
  [web: kb-g5-neo4-io-table].
  For a temperature sensor on an ADIO pin, fit an external pull-up to +5V [assumed].

## 5. What happens on a sensor fault

1. The voltage leaves the window `Error Low`-`Error High`: the pin status goes to `Fault`
   [help: analog_runtimes].
2. The function uses its `Error Value` [help: analog_pin_settings].
3. After **more than one second** outside the window the pin's fault code sets, with a code for the function where there is
   one [help: ecu_fault_codes].

| Pin | Above `Error High` | Below `Error Low` |
| --- | --- | --- |
| An Volt 1-11 | 10, 13, 16, ... 40 (step 3) | 11, 14, 17, ... 41 |
| An Volt 12-16 | 101, 104, 107, 110, 113 | 102, 105, 108, 111, 114 |
| An Volt 17-23 | 142, 144, ... 154 (step 2) | 143, 145, ... 155 |
| An Temperature 1-4 | 43, 46, 49, 52 | 44, 47, 50, 53 |
| ADIO 1-8 (analog use) | 126, 128, ... 140 (step 2) | 127, 129, ... 141 |

Function codes: 57 MAP, 58 Fuel Pressure, 59 Oil Pressure, 60 and 61 Lambda 1 and 2, 63 ECT, 64 IAT, 65 Fuel Temperature,
66 Oil Temperature, 67 TPS, 3 Ethanol Sensor [help: ecu_fault_codes]. All codes: [fault-codes.md](fault-codes.md).

- NTC on a pull-up: an open circuit reads near 5 V (high code), a short to ground near 0 V (low code).
- A sensor that reaches 5 V in normal use sets the high code unless high detection is disabled [help: ecu_fault_codes].
  Setting `Error High` to 5.00 V should do that [assumed].
- CAN: a CAN DI without an update for 2 s goes to `Fault`; a CAN DI Frequency or CAN Analog goes to **0**
  [help: can_inputs_outputs]. For APS the code page counts a 2 s gap as a fault [help: ecu_fault_codes], and the rotary switch
  page speaks of a fault on time-out [help: gp_rotary_switch].

## 6. Analog functions

Each has `Source`, `Calibration` and `Error Value` in the `Analog Inputs` folder [help: analog_inputs].

| Function | Points that decide |
| --- | --- |
| `ECT` | Used by fuel, ignition, idle, limits, fans, boost, VVT [help: analog_runtimes] |
| `IAT` | Used by fuel, ignition, boost |
| `Fuel Pressure` | Closed loop pump control and modelled fuel |
| `Fuel Temperature` | Without its own source it follows `Ethanol Temperature` |
| `Exhaust Pressure` | Corrects the internal and Link CAN lambda reading. `Sensor Type` must say whether the sensor and calibration give absolute or gauge; the runtime must be **gauge**, and 0 without a sensor: [lambda.md](lambda.md) section 5 |
| `Pre-Throttle Pressure` | With MAP gives `Throttle Differential Pressure` |
| `Oil Pressure` | Analog value; separate from `Oil Pressure Switch` |
| `Fuel Level` | `Output Units` of the function overrides that of the calibration; a filter exists from 6.28.1 / 7.5.1 [help: ecu_firmware_version_information] |
| `Ambient Temperature`, `Brake Pressure`, `Fuel Level` | If a vehicle CAN mode writes the runtime, `Source` must be `CAN` |
| `GP Analog 1-4`, `GP Pressure 1-4`, `GP Temp 1-4` | Free inputs |
| `TPS` | Moves to the EThrottle folder when an e-throttle is in use. Setup: [ethrottle.md](ethrottle.md) |
| Thermocouples (TC) | Only over CAN |

**`GP Rotary Switch 1-4`** turns a voltage into a whole number, so a table does not interpolate between columns because of
noise. It assumes evenly spaced voltages [help: gp_rotary_switch]. Settings: `Positions` (count of positions, 0 to 10 is
11), `Minimum Voltage`, `Maximum Voltage`, `Minimum Position`, `Error Value`. Step between positions =
(maximum - minimum voltage) / (positions - 1) [assumed].

## 7. MAP and BAP

- `MAP` source `Internal` is the on-board sensor of the Monsoon: 7 bar from serial 106244, 4 bar before. New plug-ins also
  have 7 bar [help: analog_inputs]. Wrong choice shows with the hose off: MAP does not match BAP
  [help: manifold_absolute_pressure_sen].
- `BAP` source `Internal` is the on-board barometer.
- An Temp pins with a configurable pull-up can be the MAP source from 6.30.2 / 7.7.2
  [help: ecu_firmware_version_information]. The pull-up should be Off there [assumed].
- `MAP Sensor Calibration` (menu `ECU Controls`, or in the MAP window) adds an **offset** so that MAP equals BAP with the
  engine stopped. It fails when they differ by more than **5 kPa**, which means a wrong calibration or a bad sensor
  [help: map_sensor_calibration_full]. Aim within 1 kPa, then store with F4 [help: map_sensor_calibration].
- `Filter`: lowest setting unless noise demands more. A higher filter delays MAP, needs more acceleration fuel and dulls the
  response [help: analog_inputs]. Configurable from 6.16.15.
- `MGP` = MAP - BAP. `Altitude` assumes 101.3 kPa at sea level and can be 200 m off [help: analog_runtimes].

## 8. Switch functions

Sources can be a DI, a spare analog pin, a virtual aux and more [help: switch-functions].

| Function | Effect |
| --- | --- |
| `Ignition Switch` | **`Inactive` kills the engine** (100 % fuel and ignition cut). Unused: `OFF` or `Always On`. G5: `Internal` [help: power_supplies]. Also drives ECU hold power |
| `Stop Switch` | Kills the engine while active |
| `Clutch Switch` | `In Driving Gear`, cruise; also usable for gear shift and to disable knock control in a shift |
| `Brake NC`, `Brake NO` | Cruise. NC = contact closed when not braking |
| `Neutral/Park` | `In Driving Gear`, gear/drive idle offset and idle up, drive idle fuel trim, starter. With source `Off` it is active when `Gear` is Neutral or Park [help: digital_input_runtimes] |
| `Power Steer Switch` | Idle offset, idle up and idle fuel trim |
| `Start Position` | Needed for starter control; usable for the pre-crank prime |
| `Lock Timing Switch` | Active locks the timing to `Ref. Timing` of the trigger calibration |
| `Oil Pressure Switch` | Must be `Active` when pressure is too **low**. Code 68 needs three things at once: active, engine running time above `Fault Code Startup Lockout`, RPM at or above `Min RPM` |
| `Fault Code Clear Switch` | Hold at least 1 s, it is polled slowly. Clears codes in the ECU, not in the PCLink list |
| `Log Marker` | Puts a marker in the running log |
| `Oil Level Switch` | Sets the runtime of the same name; the page gives no action |
| `Timer 1-4` | An input resets the timer |
| `GP Input 1-8` | Free, with a label |
| `GP Delay 1-4` | Input must hold the state for `On Delay` or `Off Delay` before the output follows. Any change restarts the wait [assumed from "continuously"]. From 6.17.8 |
| `Throttle Safety Switch` | Section 12 |
| `2 Stroke Engine Reverse` | Has no function yet |

The oil pressure switch may come from a virtual aux or math block that watches an oil pressure sensor. The fault code and
its extra settings came with 6.31.2 / 7.8.2 [pdf: pclink-7.8.2-release-notes p2].

## 9. Frequency inputs: speed, RPM, turbo, ethanol

| Input | `Calibration` means |
| --- | --- |
| Wheel speed, `GP Speed 1-4` | Pulses per **100 m**. 0 = frequency shown as speed [help: speed_sources, gp_speed] |
| `GP RPM 1-4` | Teeth per revolution. 0 = pass through [help: gp_speed] |
| `GP Frequency 1-4` | No calibration, Hz |
| `Turbo Speed` | 6000 x number of teeth / divider [img: turbocalibrationequation.png] |

- Wheel speed: `Calibration` = teeth / tyre diameter in m x 31.83, or in inches x 1253.19 [help: speed_sources].
- `GP RPM` was wrong by a factor of 60 before 6.21.12; calibrations from older firmware must be redone
  [help: ecu_firmware_version_information].
- **Turbo speed.** Displayed value (x1000 RPM) = Hz x 360 / calibration [img: turbospeedcalcs.png]. `Number of Teeth` is
  compressor blades; `Divider` is blades per output pulse of the sender. Example computed here: 12 blades, divider 8,
  calibration 9000; 150 000 rpm gives 3750 Hz and a display of 150.
- The help's formula for the frequency [img: turbospeedcalcs2.png] is right only if the full RPM is entered, not the x1000
  figure (150 would give 3.75).
- Without a divider the frequency can pass 10 kHz: 12 blades at 150 000 rpm is 30 kHz.
- Speed source selection, slip and gear detection: [chassis.md](chassis.md).

**Ethanol sensor** [help: e85_sensor]
- `Ethanol Sensor Fault Value`: ethanol content used on a fault.
- `Ethanol Sensor Lockout Time`: after power-up the last value before shutdown is used for this time, because fuel must flow
  first. The value survives power cycles from 6.21.12 [help: ecu_firmware_version_information].
- `Injector DC Clamp`: above this primary duty cycle the reading freezes, because little fuel then flows in the return line.
- The sensor's fuel temperature goes to `Ethanol Temperature`, and to `Fuel Temperature` if that has no source.

| Sensor | Pull-up | `Active Edge` [help: ethanol_content_sensor_wiring] |
| --- | --- | --- |
| Link Ethanol Content Sensor (#ECS) | on | Rising |
| GM / Siemens | off | Falling |
| Continental A2C53344228 | on | Falling |

The settings page says the edge is "typically" Rising on G4X and G5 [help: e85_sensor], against two rows of this table. Try
the other edge when the temperature or percentage is implausible. Blending: [fuel-extra.md](fuel-extra.md).

## 10. Accelerometer

[help: accelerometer]; all G5, and G4X Fury, Xtreme and plug-ins (from 6.16.15 [help: ecu_firmware_version_information]).

1. Car on level ground at ride height: `Zero Accelerometer` = `Zero Accelerometer`; it returns to `Run` by itself.
   `Vertical Acceleration` should then read 1 g.
2. Brake firmly in a straight line and log. Only a **negative** `Longitudinal Acceleration` should appear. Turn
   `Orientation Correction` (degrees in the horizontal plane) until `Lateral Acceleration` stays at zero.
3. `Filter`: larger for vehicles with strong vibration.

X is longitudinal, Y lateral, Z vertical, all in g. Repeat after the ECU has been moved.

## 11. Wideband inputs and controller error codes

`Lambda 1` and `Lambda 2` sources [help: analog_inputs, lambda_wideband]: `Internal` (Fury and most G5; the GT86/BRZ plug-in
shows no wideband pins, [lambda.md](lambda.md) section 1), an analog input with a
calibration, or `Link CAN` (Link CAN Lambda, or a CAN stream that writes the runtime). Higher channels are written only over
CAN: the inputs page says `Lambda 3-12` in one place and 1-8 in another; the wideband page says 3-8.

- `Run When Stalled` works for the internal controller and Link CAN Lambda. `No` heats only with the engine running and is
  the vendor's normal setting; `Yes` heats at key on, for cold start tuning. `Yes` sends at least 500 rpm to the CAN Lambda.
- `Lambda 1 Status` `Operating` is the only state in which the value is valid. Sensor working temperature is 780 deg C
  [help: analog_runtimes].

Codes of `Lambda 1 Error` and `Lambda 2 Error` [help: lambda_wideband] (these are not ECU fault codes):

| Code | Meaning |
| --- | --- |
| `OFF`, `OK` | No device or control off; no error |
| 2-8, 12, 19-25, 27-32, 51 | Internal control error |
| 9 | Heater control failure |
| 10-11, 15 | Calibration error |
| 13 | Calibration resistor open or short: wiring |
| 14, 53 | Hardware fault; 53 = controller not found |
| 16 | Heated too long: heater, wiring, or poor supply of a CAN Lambda (22 uF across its supply is the vendor's cure) |
| 17-18 | Invalid pump current: very rich, very lean or a failing sensor. **Reading invalid** |
| 26 | Supply below 10.8 V while operating; can occur in cranking |
| 33, 34, 35 | Open circuit APE-IPE, RE-IPE, RComp. 35 is usual with no sensor connected |
| 36 | RComp out of range |
| 37, 38, 39, 40 | IPE, RE, APE short to ground; IPE or APE short or open |
| 41-42, 43-44, 45-46, 47-48 | Under and over voltage (above 9 V) on MES, RE, IPE, APE |
| 49, 50 | Overheated, or pump cell / Nernst cell resistance too low |
| 52 | Cannot read diagnostics |
| 54 | More oxygen than air holds: sensor faulty |

The CAN Lambda manual calls all of 2-15 and 17-25 internal errors [pdf: can-lambda-manual p17].

Closed loop use and sensor placement: [lambda.md](lambda.md).

## 12. Throttle Safety Switch

For throttles that can freeze open. **Digital mode:** engine kill when the throttle is at 8 % or more and the switch is
inactive. **Analog mode** [help: analog_inputs]:

| Input voltage | Throttle position | Engine |
| --- | --- | --- |
| 0-0.99 V | any | killed (circuit fault) |
| 1-2 V, lever released | 0-3 % | runs |
| 1-2 V, lever released | 4-100 % | killed |
| 2.01-2.49 V | any | killed (circuit fault) |
| 2.5-3.5 V, lever pressed | any | runs |
| 3.51-5 V | any | killed (circuit fault) |

**The circuit drawing does not match this table.** It shows 4.7 kOhm to 5 V, then 4.7 kOhm and 2.2 kOhm in series to ground, with
the switch across the 2.2 kOhm, open when pressed [img: throttlesafety.jpg]. That gives 2.97 V pressed and **2.50 V released**,
which is in the "pressed" window, so a stuck throttle would not be seen. With the switch across the 4.7 kOhm instead, released is
1.59 V and pressed 2.97 V, which fits [assumed: computed, not tested]. Measure both states.

## 13. Terms with an exact meaning

- **Hysteresis**: distance between on and off point. On at 95, hysteresis 5: off below 90 [help: hysterisis].
- **Duty cycle**: on time as a share of the period [help: dutycycle].
- **Absolute pressure** counts from vacuum (about 101 kPa at sea level); **gauge** from the present air pressure. 1 bar of
  boost is about 200 kPa absolute [help: absoluteandgaugepressure].
- **Interpolation** is linear between table cells [help: linear].

## 14. Runtime values to log

| Name | Shows |
| --- | --- |
| `AN Volt 1`-`16`, `ADIO 1 Voltage RTV` | Raw voltage, `.rtcr` names (help: `ADIO X Voltage`) [pclink: DefaultParameterConfig.rtcr] [help: adio_settings] |
| An Volt, An Temp and ADIO status | `Off` not set up, `Active`, `Inactive` (switch use), `Fault` [help: analog_runtimes, adio_runtimes] |
| `DI 1 Frequency`, `DI 1 Duty Cycle` (log: `DI 1 Freq`, `DI 1 Duty`) | Raw signal. Zero unless the pin has a frequency function [help: digital_input_runtimes] |
| DI status | `Off`, `Inactive`, `Active`; a PWM input shows `Active` when any changing signal arrives |
| `MAP`, `BAP`, `MGP` | Sensor match with the engine stopped |
| `Ethanol Sensor Status` | `Off`, `Inactive`, `Active`, `Fault`, `Startup Lockout`, `Max DC Clamp` |
| `5V Out` | Shared error of all ratiometric sensors [help: ecu_status_runtimes] |
| `Lambda 1 Status`, `Lambda 1 Error`, `Lambda 1 Temperature` | Whether the lambda value counts |
| `Throttle Safety` | `Active` = kill is on |

## 15. Flaws to look for

- MAP `Error Value` of 0 kPa, as in the help's screenshot: a broken MAP wire sends every MAP table to its lowest row. Judge
  each `Error Value` by what the tables do with it.
- ECT or IAT jumps to a round, constant number: that is the `Error Value`, not the engine.
- A 0-5 V sensor on a `Temp` pin with the pull-up on: reads high.
- A temperature sensor on `An Volt` without a resistor to +5V.
- Frequency sensor planned on an `ADIO`, or a cam sensor on `DI 5` or higher.
- G4X `Ignition Switch` with a source that is not wired: engine kill, no start.
- Exhaust pressure sensor calibrated absolute with `Sensor Type` set to gauge: lambda correction off by about 100 kPa.
- Oil pressure switch with inverted `Active State`: code 68 at good pressure.
- Two functions on one DI that need opposite `Active State`: the setting belongs to the pin and applies to both.

## 16. Not documented

- Switching thresholds of analog and ADIO pins used as switches. The 1.8 V and 1 V are given for digital inputs only.
- ADC resolution, sample rate, input impedance, and the `DI` pull-up size on G4X and the Voodoo Pro.
- Frequency and pulse width law of the ethanol sensors, and at what content the fault sets.
- Default values of the error limits. A new tune in PCLink shows them.
- `iat_sensor_calibration` describes menus (`Analog Channel`, `Temp Sensor Type`) that no other page of this help uses; treat it
  as an old text [help: iat_sensor_calibration].

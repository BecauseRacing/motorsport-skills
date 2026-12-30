# Link G4X and G5: lambda sensors, targets and closed loop

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Where lambda values come from
- 2. Internal controller and LSU 4.9
- 3. Link CAN-Lambda and generic CAN
- 4. Analog wideband input
- 5. Exhaust pressure compensation
- 6. AFR/Lambda Target Table
- 7. Closed Loop Lambda: modes and banks
- 8. Closed loop lockouts
- 9. Trim limits, gain and update rate
- 10. Long Term Trims
- 11. Faults
- 12. Runtime values to log
- 13. Flaws to look for
- 14. Not documented

Tools that change the fuel table from lambda data (Quick Tune, Mixture Map, Quick Trim) and the error code table:
[lambda-2.md](lambda-2.md). Fuel equation: [fuel.md](fuel.md). CAN device setup:
[can-devices.md](can-devices.md).

## 1. Where lambda values come from

| Source | Path into the ECU | Status and errors available |
| --- | --- | --- |
| Internal controller | LSU 4.9 wired to the ECU | yes |
| Link CAN-Lambda | CAN channel mode `Link CAN-Lambda` | yes |
| Other CAN device | User stream or supplied mode, writes the runtime directly, or a CAN analog plus calibration | value only |
| Analog 0 to 5 V controller | `An Volt` input plus calibration | input error voltages only |

[help: lambda_wideband, analog_inputs, analog_runtimes]

- Internal controllers: G4X Fury one, G5 Voodoo Pro two, most G5 plug-ins one or more
  [help: lambda_wideband, g5pnp_internalwideband]. These pages do not name the Voodoo Pro V2 or the Neo models;
  the knowledge base says that all G5 ECUs have built-in control [web: kb-lsu-lifespan]. For plug-ins that conflicts
  with "most" and "some" in the help [help: g5pnp_internalwideband, onboard_wideband]; the GT86/BRZ shows no wideband
  pins ([plugins-setup.md](plugins-setup.md) section 15): check the pinout. The Pro V2 header has
  pins for two [pdf: g5-voodoo-pro-v2-quickstart-guide p8]. Counts per model, one on Neo 4 and Neo 6:
  [hardware.md](hardware.md) section 3.
- Path: Analog Inputs > Lambda 1 > `Lambda Sensor Control`, set to `Internal`, `Link CAN` or an analog source
  [help: analog_inputs, device_specific_can_informatio, tb48_pnp_wideband]. One page spells it
  `Lambda Sensor Controller` [help: tb48_pnp_wideband].
- `Internal` can be selected without hardware behind it: on the TB48 plug-in `Lambda 2` offers it, but there is
  no second controller [help: tb48_pnp_wideband].
- `Lambda 1` and `Lambda 2` accept analog, internal or CAN. `Lambda 3` to `Lambda 12` can only be written by CAN
  [help: fuel_runtimes, analog_inputs]. Older text still says 3 to 8 [help: lambda_wideband]; 9 to 12 came with
  6.26.11 / 7.3.11 [help: ecu_firmware_version_information]. The built-in CAN-Lambda mode fills only 1 to 8
  [pdf: can-lambda-manual p14]; 9 to 12 need a user stream.

`Lambda Avg`: mean of all sensors that work, that is, read between 0.1 and 9 lambda. Analog inputs can be
narrowed with their `Error High` and `Error Low` voltages. If no sensor is in range the value is **0**
[help: fuel_runtimes].

- A failed external controller that parks at a voltage inside the range stays in the average. External
  controllers often do not report faults [help: onboard_wideband].
- With `Lambda Avg` at 0 the `Lambda Target Error` equals the target, which looks like an extremely rich engine.
  Treat 0 as "no data".

## 2. Internal controller and LSU 4.9

Wiring by LSU 4.9 pin [help: onboard_wideband].

| Pin | Colour | ECU pin |
| --- | --- | --- |
| 1 | red | `APE` |
| 2 | yellow | `IPE` |
| 3 | white | `HEATER` (or "Heat") |
| 4 | grey | ignition switched +12 V |
| 5 | green | `MES` |
| 6 | black | `RE` |

- Only the LSU 4.9 is supported [help: onboard_wideband]. An LSU 4.2 does not work here.
- On the Voodoo Pro the heaters use `Aux 13` (WB1) and `Aux 14` (WB2) [help: onboard_wideband], so these outputs
  are not free when the controllers are used. On the Voodoo Pro V2 they are `Aux 5` (WB1) and `Aux 6` (WB2)
  [pdf: g5-voodoo-pro-v2-quickstart-guide p8].
- Working temperature is 780 C, shown by `Lambda 1 Temperature` and `Lambda 2 Temperature`; valid only for
  internal controllers and Link CAN-Lambda [help: analog_runtimes].
- Position, help: exhaust gas at the sensor below about 730 to 750 C, or the controller cannot hold 780 C; not so
  far back that it stays cold; pressure close to atmospheric; not vertical, within 60 degrees of horizontal. Do not
  leave an unheated sensor in the exhaust [help: onboard_wideband].
- **The distance from the engine is contradictory.** CAN-Lambda manual: at least 1 m from the port and more than 1 m
  from the open end, closer to the engine if the exhaust is under 2 m; 10 degrees or more above horizontal
  [pdf: can-lambda-manual p7]. Knowledge base: less than 1 m from the engine, against condensation; with high
  exhaust temperature a heat sink boss instead of more distance. Above about 980 C most controllers go into fault
  [web: kb-lsu-lifespan]. Decide by `Lambda 1 Temperature` staying at 780 C under full load.
- Near the open end outside air is drawn in [pdf: can-lambda-manual p7], so the reading goes lean.

`Lambda 1 Status`, `Lambda 2 Status` [help: analog_runtimes].

| Status | Meaning |
| --- | --- |
| `OFF` | Control turned off |
| `Disabled / Diagnostics` | On, but stopped by an error, or engine not running with `Run When Stalled` = `No` |
| `Initialising` | Hardware test |
| `Diagnostics` | Wiring test |
| `Calibration` | Reads the calibration resistor in the connector |
| `Heating` | Controlled warm-up |
| `Operating` | The lambda value is valid |

Only `Operating` data may be used for tuning. In CAN data the same states are 0 `Off`, 1 disabled, 2
initialising, 3 diagnostics, 4 calibration, 5 heating, 6 operating [help: device_specific_can_informatio]; the
default range of the PCLink parameter is also 0 to 6 [pclink: DefaultParameterConfig.rtcr].

`Run When Stalled` (internal and Link CAN-Lambda only) [help: lambda_wideband].

- `No`: heating starts with the engine. Recommended for normal use, as water drops crack a hot sensor.
- `Yes`: heating starts with the ECU. For cold start tuning. For CAN-Lambda the ECU then sends at least 500 rpm
  [help: lambda_wideband].
- With `No` the first seconds after start have no valid lambda. Link's internal and CAN controllers delay heating
  on purpose: about 30 seconds pass after start until values appear [web: kb-cold-start-lambda].

## 3. Link CAN-Lambda and generic CAN

- ECU setup: CAN channel mode `Link CAN-Lambda`, ID 950, normal format, 1 Mbit/s by default, **one** channel for
  all modules; then `Lambda Sensor Control` = `Link CAN` for lambda 1 and 2
  [help: device_specific_can_informatio].
- Up to 8 modules, index 0 to 7 on IDs 950 to 957. The ECU transmits speed and exhaust pressure on 958. IDs 100,
  101 and 959 to 966 must stay unused for module programming [help: device_specific_can_informatio].
- The module enables above 400 rpm and disables below 10 rpm in the received message. Without any speed message
  it enables after 2 seconds [help: device_specific_can_informatio]. So a module that heats with the engine off
  means that the transmit message is missing, or that `Run When Stalled` is `Yes`.
- Module lambda is sent x1000, temperature in C, status and error code in the same frame
  [help: device_specific_can_informatio].
- Several modules out of the box all have index 0. Program them one after the other in CAN Setup > `CAN Devices` >
  `Find Devices`, `Send`, then cycle the module's power. The manual connects the module for lambda 1 **last**
  [pdf: can-lambda-manual p11]; the help starts with it and adds the others [help: device_specific_can_informatio],
  which puts two modules with index 0 on the bus. Follow the manual.
- Limits: 0.67 to 10 lambda; the sensor needs 10.8 to 16.5 V; heater up to 8 A [pdf: can-lambda-manual p5]. Below
  0.67 the reading is not a measurement.
- When a module cannot work its lambda output is **0**. After a fault it restarts its sequence and stops at
  `Diagnostics` if the fault remains [pdf: can-lambda-manual p17].
- Built-in mode and the custom `.lcs` receive streams must not run at the same time
  [help: device_specific_can_informatio].
- Third-party device: set the lambda channel to `Link CAN` and let the stream write the runtime, or write a CAN
  analog and choose that as source with calibration `None` if the value is already lambda
  [help: lambda_wideband].

## 4. Analog wideband input

Built-in calibrations [help: temperature_sensor_calibration].

| Name | Low point | High point |
| --- | --- | --- |
| `Innovate LC1` | 0 V = 0.500 (7.35 AFR) | 5.00 V = 1.523 (22.39) |
| `NGX AFX` | 0 V = 0.612 (9.00) | 5.00 V = 1.088 (16.00) |
| `Autronic 0-5 V` | 0 V = 0.680 (10.00) | 5.00 V = 2.041 (30.00) |
| `Autronic 0-1 V` | 0 V = 0.680 (10.00) | 1.00 V = 2.041 (30.00) |
| `Zeitronix Zt-3` | 0 V = 0.653 (9.60) | 5.00 V = 1.333 (19.60) |
| `AEM X-Series` | below 0.50 V = 0.58 (8.50) | above 4.50 V = 1.23 (18.00) |

- Check the calibration against the controller's own output setting; the controller may be programmable
  [help: lambda_wideband].
- Verify at two points: read the controller's display and `Lambda 1` rich and lean. Compare in **lambda units, not
  percent**: the same difference at both = ground offset; a difference that changes between them = wrong calibration.
  A constant percent error is not a constant offset: 5% is 0.040 at 0.80 and 0.050 at 1.00. Use points far apart.
- That test covers wiring and calibration only. A wrong sensor or controller shows the same value in both places: it
  takes a second wideband ([lambda-2.md](lambda-2.md) section 8).
- Values in the table are petrol AFR. A custom `Linear Calibration` with output unit Lambda converts AFR with
  stoich 14.7 in the example [help: calibration_tables]. If `Stoichiometric Ratio` is set for another fuel, enter
  lambda, not AFR.
- Linear calibrations extrapolate outside the two points [help: calibration_tables].
- The AEM X-Series calibration was wrong before 6.17.8 [help: ecu_firmware_version_information].

Narrow band sensor: useful only near stoich and only for stoichiometric closed loop
[help: narrow_band_oxygen_sensor]. Heater through any auxiliary output; needs more than 300 C
[help: narrow_band_oxygen_sensor].

## 5. Exhaust pressure compensation

- Internal controllers and Link CAN-Lambda correct lambda with the `Exhaust Pressure` runtime
  [help: analog_inputs]. External controllers on analog are not corrected.
- The runtime must be **gauge** pressure (0 = atmosphere). `Sensor Type` tells the ECU whether the sensor and
  calibration give absolute or gauge [help: analog_inputs].
- Without an exhaust pressure sensor the runtime must read 0 at all times [help: device_specific_can_informatio].
  A stray value there bends every lambda reading. **It is not 0 by itself:** a CSV log of 2023 holds exactly minus `BAP`
  (-12.198 psi) in every row [web: sample-pc-log-csv]. That is what an input of 0 absolute gives after conversion to
  gauge [assumed: `Sensor Type` absolute without a sensor]. Lambda came from an analog input there, so nothing was
  corrected. Check the logged value, and `Sensor Type` if it is not 0.
- CAN-Lambda compensates between 50 and 250 kPa absolute [help: device_specific_can_informatio].
- A sensor upstream of the turbine without this input reads wrong under boost, and the error follows exhaust
  pressure: it looks like a load dependent VE error.
- Added in 6.16.15; the CAN transmit value was corrected in 6.22.8 [help: ecu_firmware_version_information].

## 6. AFR/Lambda Target Table

- `Modelled` modes: always used; it is a factor in the fuel mass. `Traditional`: optional, through
  `Open Loop Lambda Correction` `ON`, which divides the effective pulse by the target [help: afr_correction].
- With the correction on or in a modelled mode, tune until measured lambda equals the target. A table tuned to
  "nice numbers" with false targets breaks every later change of the target [help: afr_correction].
- Multi fuel has `AFR/Lambda Target Table` 1 and 2, blended by `Multi Fuel Blend` [help: afr_correction].
- For throttle-indexed fuel tables use `MAP` or `MGP` as the target Y axis: it then follows boost while the fuel
  table follows throttle [help: afr_correction].
- Range up to 5.0 lambda, resolution 0.001, from 6.22.8 [help: ecu_firmware_version_information].

`Lambda Target Table Overlay`:

- Its value is **added** to the target, not multiplied: +1 AFR changes 14.7 to 15.7, -0.5 makes it 0.5 richer
  [help: afrtargetoverlay]. In lambda units use -0.05, not -0.5. Limits +/-2.0
  [help: ecu_firmware_version_information].
- Active only while the selected input is active; from 6.22.8 the setting is an input selection instead of off/on
  [help: afrtargetoverlay, ecu_firmware_version_information]. A tune from older firmware needs this checked.
- It moves the closed loop target too [help: afrtargetoverlay].
- `AFR/Lambda Target` = target table + overlay; the overlay alone is `AFR/Lambda Trgt Ovrly`
  [help: fuel_runtimes]. `Nitrous Lambda Trim` is a further trim to the target [help: nitrouscontrol].

Units and signs:

- `U` toggles AFR and Lambda. AFR = lambda x `Stoichiometric Ratio` [help: stoichiometric_ratio, fuel_runtimes].
  With `Modelled - Multi Fuel` PCLink always shows lambda [help: options].
- CSV exports carry the unit that was selected: a sample has all lambda columns in AFR [web: sample-pc-log-csv].
  Read the unit row before you compare with 1.0.
- Math blocks always see lambda, never AFR [help: math].
- `Lambda Target Error` = target - `Lambda Avg`. `CL Lambda Target Error 1` and `2` = target - lambda of the bank
  [help: fuel_runtimes, cll_runtimes]. **Positive = richer than the target**, fuel must come out; the sample log
  has the same sign [web: sample-pc-log-csv]. It is the opposite of the trim: a rich engine shows a positive error
  and a negative `CL Lambda Fuel Corr.` The bank errors read 0 in narrow band mode [help: cll_runtimes].

## 7. Closed Loop Lambda: modes and banks

The help calls it a minor trim while driving, not a tuning aid [help: closed_loop_lambda_cll].

| `Lambda Mode` | Control | Tuned with |
| --- | --- | --- |
| `Stoich Mode (Narrow Band)` | Steps fuel up when lean and down when rich around `Dither Voltage` (typical 0.45 V). Target is always stoich; the target table is not used | `Gain Control` (typical 2) |
| `Stoich Mode (Wide Band)` | Same stepping around the target from the target table. Dithers | `Gain Control` |
| `Auto Mode (Wide Band)` | Calculates the needed correction directly. Recommended with wideband | `Closed Loop Gain Control Table` over lambda error, `Update Rate Table` over RPM |

[help: closed_loop_lambda_settings]

Banks:

| Topic | Rule |
| --- | --- |
| `Number of Banks` | 1 to 4 with wideband from 6.26.11 / 7.3.11, before that 2 [help: ecu_firmware_version_information]. Narrow band: 2 at most; more can be selected but do not work [help: closed_loop_lambda_settings] |
| One bank | One trim for all cylinders. The help also says that up to 8 wideband sensors can be averaged here [help: closed_loop_lambda_cll]; select `Lambda Avg` if the list offers it |
| `Bank 1-4 Source` | Lambda input per bank, wideband modes only; narrow band uses `NB Oxy Source` and `NB Oxy Source 2` [help: closed_loop_lambda_settings]. Selectable from 6.16.15; must be set up after an update from an older version [help: ecu_firmware_version_information] |
| `Injector X (1-8)` | Assigns each injector **drive** to a bank. In sequential modes drive = cylinder; in group modes one drive may feed several cylinders [help: closed_loop_lambda_settings] |
| Lockouts | One set for all banks [help: closed_loop_lambda_cll] |
| Long term trims | Only banks 1 and 2 [help: long_term_trims] |

- The help text of `Injector X` still speaks of 1 to 8 and of two banks, although four banks and 16 drives exist
  [help: closed_loop_lambda_settings]. Check in PCLink that drives above 8 are assigned.
- A swapped bank assignment is unstable: each bank corrects the other. In the log one `CL Lambda Fuel Corr.` runs
  to the upper limit and the other to the lower limit.

## 8. Closed loop lockouts

Closed loop is off while any of these is true [help: closed_loop_lambda_settings].

| Setting | Blocks when | Vendor starting point |
| --- | --- | --- |
| `Startup Timer Lockout` | Time since start is shorter. Maximum 600 s [help: pclink_version_information] | Longer than start enrichments and sensor heating |
| `ECT Low Lockout`, `ECT High Lockout` | ECT outside | Low: about 5 C below normal temperature |
| `MAP Lockout Low`, `MAP Lockout High` | MAP (absolute) outside | - |
| `RPM Lockout Low`, `RPM Lockout High` | Speed outside | Low: well below idle, or well above it if the idle does not tolerate the correction |
| `TPS Low Lockout`, `TPS High Lockout` | `TPS (Main)` outside | 5% and 75% |
| `TPS Delta Lockout >` | Rate above. **0 = lockout off** | - |
| `MAP Delta Lockout >` | Rate above. **0 = lockout off** | 15 kPa |

- 0 as "off" for the delta lockouts applies from 6.16.27; the high ECT, low TPS and low MAP lockouts came with
  6.24.370 / 7.1.370 [help: ecu_firmware_version_information].
- `TPS Low Lockout` 5% also blocks closed loop at idle on an engine that idles with the plate below 5%. It works
  against `RPM Lockout Low` set for idle control.
- Fixed lockouts without a setting: engine speed below 500, active fuel or ignition cut, anti-lag or cyclic idle,
  launch control armed, lambda out of range [help: cll_runtimes].
- `Reactivation Delay` is a number of **samples**, so its time depends on the update rate: 2 samples are 0.2 s at
  10 Hz and 2.0 s at 1 Hz [help: closed_loop_lambda_settings]. Raising the update rate shortens the delay. Fixed
  before 6.21.12; the release note names only the `Auto` mode [help: ecu_firmware_version_information].

States of `CL Lambda Status 1-4` [help: cll_runtimes].

| Status | Meaning |
| --- | --- |
| `OFF` | Function off, or this bank is not used |
| `Increase Fuel`, `Decrease Fuel` | Working |
| `Max Clamp`, `Min Clamp` | Trim limit reached: the mixture is still wrong |
| `Lockout: RPM < 500` | Too slow |
| `Lockout: ECT`, `Lockout: Startup Timer` | Not ready |
| `Lockout: RPM High`, `Lockout: RPM Low`, `Lockout: MAP`, `Lockout: %TPS` | Outside the window |
| `Lockout: %TPS Delta`, `Lockout: MAP Delta` | Transient |
| `Lockout: Anti-Lag`, `Lockout: Launch Control` | Motorsport function active |
| `Lockout: Lambda Error` | Lambda out of range |
| `Engine Cut` | Fuel or ignition cut |
| `No Signal` | Narrow band below 0.05 V for more than 15 s |

The runtime page describes `Lockout: ECT` as too cold and MAP and TPS as too high only [help: cll_runtimes]; it
predates the opposite limits, which probably show the same texts [assumed: check ECT, MAP and TPS in the log].

A CSV export shows numbers instead of these texts [web: sample-pc-log-csv]; the help does not print the numbers.
See [log-channels.md](log-channels.md).

## 9. Trim limits, gain and update rate

- `Trim Limit Max`, `Trim Limit Min`: typical 15% and -15% [help: closed_loop_lambda_settings].
- `Trim Limit Tables` set to 3D replaces them by `CLL Positive Trim Limit` and `CLL Negative Trim Limit` tables
  with free axes, and turns the `Update Rate Table` into a 3D table as well [help: closed_loop_lambda_settings].
- A useful form: small positive and larger negative limits at low load, and a negative limit of 0 at high load,
  so that a false rich reading cannot remove fuel under boost. The mechanism: a sensor that fails towards rich
  makes the ECU lean the engine by the full negative limit.
- `Closed Loop Gain Control Table`: too high oscillates around the target, too low is slow
  [help: closed_loop_lambda_settings].
- Set the update rate from the exhaust transport delay: at idle the gas needs far longer to reach the sensor than
  at speed. A rate faster than the delay corrects the same error several times and oscillates. The example in the
  help uses 1 Hz at idle and 10 Hz at full throttle [help: closed_loop_lambda_settings].
- Oscillation test in the log: period of `CL Lambda Fuel Corr.` constant in time at one speed = loop too fast;
  irregular = combustion or sensor.

`CL Lambda Fuel Corr.` is added per injector drive and per bank. Closed loop is done per cylinder even with one
bank, and `Injection Effective PW` does not show it [help: min_effective_pulse_width]. So a changing trim with a
constant displayed pulse width is normal.

## 10. Long Term Trims

Path: Fuel > Closed Loop Lambda. Added in 6.18.8 for `Auto Mode` [help: ecu_firmware_version_information]; the
current page does not limit it to that mode [help: long_term_trims].

- When the closed loop correction exceeds a threshold, the cell of `CLL Long Term Trim Table` nearest to the
  operating point is raised or lowered by a fixed step [help: long_term_trims]. Threshold and step are not given.
- The long term trim is applied **in addition** to `CL Lambda Fuel Corr.` [help: long_term_trims]. Total closed
  loop correction = both runtimes.
- `Mode`: `ON` learns and applies; `Disabled` keeps the table without learning; `OFF` [help: long_term_trims].
  Under `Disabled` the page says once that the table is not modified and once that values are temporarily not
  used or altered, so it is taken as not applied.
- `Disable Input` active: no learning and no application, both runtimes 0.0% [help: long_term_trims].
- `Trim Limit Min`, `Trim Limit Max` clamp the cells and the applied value [help: long_term_trims].
- The tables are in non-volatile memory and survive a power cycle without `Store` [help: long_term_trims]. After
  changing the fuel table set them to 0, or the old error is corrected a second time.
- Give the table the axes of the fuel table, so that values can be moved across [help: long_term_trims].
- Two banks: put bank 1 into the `Fuel Table`, and the difference between the banks into one individual cylinder
  trim table for the bank 2 drives [help: long_term_trims].

Transfer: new fuel cell = old cell x (1 + long term trim / 100), with closed loop correction near 0 at that
point; then clear the trim cell. This is exact only when no other percent trim (IAT, overlay) is active, as
percent trims add ([fuel.md](fuel.md) section 1).

A closed loop input that is locked out in boost learns only cruise cells. Long term values at the edge of the
learned area are step artefacts, as only the nearest cell is changed.

## 11. Faults

| Fault code | Meaning |
| --- | --- |
| 60 `Lambda 1 Signal Error` | Analog voltage out of range, or the CAN device reports an error |
| 61 `Lambda 2 Signal Error` | Same for lambda 2 |

[help: ecu_fault_codes]. The text names analog and CAN inputs, not the internal controller: check `Lambda 1 Error`
as well. Sensor error numbers with their cause are in [lambda-2.md](lambda-2.md). Faults 60 and
61 exist from 6.21.12 [help: ecu_firmware_version_information]. There is no documented fault code for lambda 3 to
12.

Code 60 can outlive its cause: in ECU Log 2024-03-22 it is still shown 24 s after `Lambda 1 Status` reached 6
[web: sample-ecu-log-llg5]. The status decides whether the value counts.

A lambda value that is wrong but in range triggers nothing. There is no documented lean protection inside closed
loop and no built-in lambda protection; build one as in [protection.md](protection.md) section 14.

## 12. Runtime values to log

`Lambda 1` (to 12), `Lambda Avg`, `AFR/Lambda Target`, `AFR/Lambda Trgt Ovrly`, `Lambda Target Error`,
`CL Lambda Status 1`, `CL Lambda Fuel Corr.`, `CL Lambda LT corr.`, the same with `2` for bank 2,
`Lambda 1 Status`, `Lambda 1 Error`, `Lambda 1 Temperature`, `Exhaust Pressure`, `% Fuel Cut`, `% Ignition Cut`,
`Batt Voltage` [help: fuel_runtimes, cll_runtimes, analog_runtimes]. Two log headings differ: `CL Lambda  Fuel  Corr.`
(double spaces) and `Lambda 1 Temperature.` (final dot) [web: sample-pc-log-csv].

The true base error with closed loop active: measured / target x (1 + `CL Lambda Fuel Corr.`/100 +
`CL Lambda LT corr.`/100) - 1. Example: measured 0.90 at target 0.90 with +8% trim means that the table is 8%
low. Both hold only when no other percent trim is active; otherwise use the rule of [fuel.md](fuel.md) section 1,
because percent trims add.

## 13. Flaws to look for

| Finding | Why |
| --- | --- |
| `CL Lambda Fuel Corr.` at a constant limit with status `Max Clamp` or `Min Clamp` | Base table or sensor is off by more than the limit |
| Closed loop on during Quick Tune or a mixture map log | The trim hides the error; the vendor says to switch it off for Quick Tune [help: quick_tune] |
| Rich correction during misfire, or just after a cut | Unburned oxygen reads lean and closed loop adds fuel. ECU cuts lock it out as `Engine Cut` [help: cll_runtimes], a misfire does not, and a short `Reactivation Delay` ends before the gas has passed the sensor |
| `ECT Low Lockout` below the end of the warm-up table | Closed loop fights warm-up enrichment [help: closed_loop_lambda_settings] |
| Overlay entered in AFR size while units are Lambda | -0.5 lambda is far too rich; the value is added [help: afrtargetoverlay] |
| `Lambda Avg` as bank source with banks 1 and 2 | Both banks get the same reading; the split is useless |
| Exhaust pressure calibrated as absolute with `Sensor Type` gauge | About 100 kPa offset in the correction [help: analog_inputs] |
| Long term trims non-zero after a new fuel table | They stay in memory [help: long_term_trims] |
| `Run When Stalled` left at `Yes` | Shortens sensor life [help: lambda_wideband] |
| Narrow band mode with a target other than 1.0 | The target table is not used in that mode [help: closed_loop_lambda_settings] |
| Lambda 1 status not `Operating` in the part of the log used for tuning | Value not valid [help: analog_runtimes] |

## 14. Not documented

- What `Lambda 1` shows while the controller is not `Operating` (the CAN module sends 0). Observed in ECU Log 2024-03-22
  (Voodoo Pro, 7.2.5, controller type unknown): 0 in states 1, 2, 4 and 5, first values in state 6
  [web: sample-ecu-log-llg5]. Whether an invalid
  sensor freezes or removes the current trim.
- Threshold, step and speed of long term learning.
- Whether trims are reset at a lockout or held. Test: log `CL Lambda Fuel Corr.` through a throttle transient.
- Which number each `CL Lambda Status` text has in a CSV export.
- Formula of the exhaust pressure correction.

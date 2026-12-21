# EMU Black: outputs

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Output selection lists and numbering
- Fuel pump
- Coolant fan
- AC clutch
- Main relay, tacho, speedometer, Honda CLT dash
- Alternator control
- Electric water pump
- Power steering
- PWM outputs (PWM 1, PWM 2)
- Frequency output
- Log channels
- V2 and Classic differences
- Flaws to look for

Timers, table switching, delayed turn off, start/stop, dyno, buzzer and the output tools are in
[outputs-other.md](outputs-other.md). Cruise control (menu Other) is in [dbw-cruise.md](dbw-cruise.md). User functions (Fn 1 to Fn 12)
are in [functions.md](functions.md).
Fuel-pump priming at key-on and the injector side are in [fuel.md](fuel.md) and [fuel-start.md](fuel-start.md).

## Output selection lists and numbering

Every output parameter is a drop-down of physical outputs. The text shows type, rating and connector pin
(`G` = the G connector, `B` = the B connector) [enum: auxOutputs, auxOutputsCanDash, auxOutputsIgnitionCanDash,
auxOutputsIgnition]. Values are the stored numbers.

`auxOutputs` (17 entries): None 0; Aux 1 (5A, G21) 1; Aux 2 (5A, G13) 2; Aux 3 (5A, G5) 3; Aux 4 (5A, G20) 4;
Aux 5 (5A, G12) 5; Aux 6 (5A, G4) 6; Injector 1 (5A, G7) 7; Injector 2 (5A, G15) 8; Injector 3 (5A, G23) 9;
Injector 4 (5A, G6) 10; Injector 5 (5A, G14) 11; Injector 6 (5A, G22) 12; HBRIDGE1 A (6A, G2) 13;
HBRIDGE1 B (6A, G10) 14; HBRIDGE2 A (6A, G3) 15; HBRIDGE2 B (6A, G11) 16 [enum: auxOutputs].

Where each list is used:
- `auxOutputs`: Tacho output, Speedometer output, Honda CLT Dash, Frequency output (and settings in other subjects)
  [def: tachoOutput, speedoOutput, hondaS2000DashCltOutput, freqOutput].
- `auxOutputsCanDash` (18) = `auxOutputs` plus "CAN-Bus" 99: AC clutch Clutch output, Main relay output, Starter output [def:
  acClutchOutput, mainRelayControlOutput, starterOutput].
- `auxOutputsIgnitionCanDash` (24) = `auxOutputs` plus "Ignition output 1 (15A, G8)" 17, "Ignition output 2 (15A, G16)" 18,
  "Ignition output 3 (15A, G9)" 19, "Ignition output 4 (15A, B14)" 20, "Ignition output 5 (15A, B1)" 21, "Ignition output 6
  (15A, G1)" 22 and "CAN-Bus" 99: Fuel pump Output, Coolant fan Output, PWM 1 output, PWM 2 output [def: fuelPumpOutput,
  coolantFanOutput, pwmTableOutput, pwm2TableOutput].
- `auxOutputsIgnition` (23): the ignition entries without "CAN-Bus", spelled differently (next point): AC fan output [def:
  acFanOutput].

- Ignition output 4 and 5 are labelled "(15A, B14)" and "(15A, B1)" in `auxOutputsIgnitionCanDash` and "Ignition output 4
  (10A, B16))", "Ignition output 5 (10A, B8))" (other pins) in `auxOutputsIgnition`; there all six ignition entries carry
  10A instead of 15A and end in a stray "))" [enum: auxOutputsIgnition, auxOutputsIgnitionCanDash]. The pinout puts coil #4 on B14 and coil #5 on B1, and gives the ignition outputs 7A,
  15A peak [pdf: pinout-black p1-2]. Trust the first lists for pins.
- "CAN-Bus" (99) sends the output state over CAN instead of a pin; which frame carries it is not documented in the
  outputs help. The Engine protection help uses the same option for the check engine light, sent through a
  vehicle-specific CAN stream [help: Engineprotection]. The PMU tech note pairs it with the EMU stream bits (OUTFLAGS4:
  fuel pump, coolant fan, AC clutch, AC fan): [can-stream.md](can-stream.md) section 3,
  [shared-pmu-adu.md](shared-pmu-adu.md) section 3.
- Only Aux 4 has a built-in pull-up to +12 V; the other low-side outputs need an external pull-up for a low-voltage
  signal such as an original tach [help: Outputs#Tachooutput].
- One output used by two functions shows red in Outputs assignment ([outputs-other.md](outputs-other.md)). All "Invert output" options are plain booleans,
  default 0 [def: acClutchInvert, coolantFanInvOutput, mainRelayInvertOutput, fuelPumpInvertOutput, altCtrlInvert,
  acFanInvertOutput].

## Fuel pump

Menu Outputs/Fuel pump/Parameters, table `EKP pump DC` [menu: Outputs/Fuel pump].

| Display name | Variable | Default | Notes |
| --- | --- | --- | --- |
| Control type | `fuelPumpControlType` | 0 | list: "On / Off" 0, "BMW E9x EKP CAN" 1 [enum: fuelPumpControlType]; first in definition 3_056 |
| After start activity | `fuelPumpASActivity` | raw 2 = 0.2 s | divider 10, s, raw 0..100 = 0 to 10 s [def: fuelPumpASActivity] |
| Output | `fuelPumpOutput` | None | `auxOutputsIgnitionCanDash` |
| Invert output | `fuelPumpInvertOutput` | 0 | On / Off mode only [help: Outputs#Fuelpump/Parameters] |
| Test pump | `fuelPumpTestOutput` | 0 | runs the pump regardless of RPM [help: Outputs#Fuelpump/Parameters] |

- On / Off: the pump runs for After start activity after ignition-on to build pressure, then again once RPM is detected,
  and stops when the engine stops [help: Outputs#Fuelpump]. The R32 map stores raw 20 = 2.0 s [maps:
  AUDIA3_R32_BUB_FW_3_057_V1].
- BMW E9x EKP CAN (M2, M3 type pumps): the EMU sends a CAN frame to the EKP module, which must be on the EMU CAN bus; set
  Output to None because the module drives the pump. The duty comes from table `EKP pump DC`
  (`fuelPumpDC`): 5 points, X = Air flow in g/s (bins default 10, 50, 100, 200, 300; stored divider 10), value 10..100
  (no unit in the definition; the log channel is in %), default 100. Higher airflow gives higher duty. The mode also works when the "BMW E90 CAN stream" is selected in CAN
  configuration [help: Outputs#Fuelpump, Outputs#Fuelpump/Parameters, Outputs#Fuelpump/EKPpumpDC; def: fuelPumpDC, fuelPumpAirflowBins].
  The CAN stream itself belongs to [can.md](can.md). Control type and the table first appear in definition 3_056, so a
  project older than 3.056 has neither [def: fuelPumpControlType, fuelPumpDC]. The migration guide describes the EKP
  feature as pump flow against engine load; the table axis is airflow [pdf: migration p12].
- Log: "Fuel pump state" (on/off) and "Fuel pump DC" (%, EKP duty) [logdef: fpumpOutput, fuelPumpDC].
- Priming: `After start activity` (`fuelPumpASActivity`) is the run time after ignition-on that builds pressure
  [help: Outputs#Fuelpump; def: fuelPumpASActivity]. No other prime setting exists in the Fuel pump menu.

Recipe, pump driven by a user function. `fuelPumpOutput` takes only pins and "CAN-Bus" 99 (list
`auxOutputsIgnitionCanDash`), no function or virtual entry, and the pump has no force-on input [def: fuelPumpOutput;
enum: auxOutputsIgnitionCanDash]. So set `fuelPumpOutput` to None and give the function the pump's pin as its Output,
action "Set output only"; the function then sets the pin [pdf: guide3 p34; help: Functions#Functions]. Whether a
function may drive a pin a strategy also owns is not documented; Outputs assignment marks such an output red ("more
than one function is assigned") [help: GeneralHelp#outputs_assignment]. No channel named ignition-on exists for a
function; `ECU State` 1 INACTIVE means powered with no crank signal [help: Enginestart; logdef: EMUState]. The pump's
own prime and engine-stop logic are lost with this set-up [assumed]. Operands and actions:
[functions.md](functions.md).

## Coolant fan

Menu Outputs/Coolant fan [menu: Outputs/Coolant fan]. Logic: on above Activation temperature, off below Activation temperature
minus Hysteresis [help: Outputs#Coolantfan].

| Display name | Variable | Default | Range, unit |
| --- | --- | --- | --- |
| Activation temperature | `coolantFanActTemp` | 85 | -40..240 °C |
| Hysteresis | `coolantFanHyst` | 5 | 0..50 °C |
| Output | `coolantFanOutput` | None | `auxOutputsIgnitionCanDash` |
| Invert output | `coolantFanInvOutput` | 0 | bool |
| Turn off during cranking | `coolantFanOffDuringCranking` | 0 | bool |
| Turn off when no RPM | `coolantFanDisableWhenNoRPM` | 0 | bool |
| Turn on when AC active | `coolantFanTurnOnWhenAC` | 0 | bool |
| Turn on if CLT sensor fail | `coolantFanWhenCLTFail` | 0 | bool |
| Time to engage | `coolantFanTimeToEngage` | 250 | 0..2000 ms |
| Turn off over vss | `coolantFanVSSOff` | 400 | 0..500 km/h (400 = effectively never) |
| Forceed on input | `coolantFanForceOnInput` | None | `switches` list; spelling as in the definition; no help text |
| PWM control | `cltFanPWMCtrl` | 0 | "Disabled" 0, "100 Hz" 1, "80 Hz" 2, "50 Hz" 3, "40 Hz" 4, "25 Hz" 5, "20 Hz" 6 |
| PWM min DC | `cltFanPWMMin` | 5 | 0..100 % |
| PWM max DC | `cltFanPWMMax` | 95 | 0..100 % |
| PWM AC active min DC | `cltFanACMinDC` | 0 | 0..100, no unit given |
| PWM proportional gain | `cltFanPWMPropGain` | 20 | 0..100, no unit given |

[def: coolantFanActTemp, coolantFanHyst, coolantFanOutput, coolantFanInvOutput, coolantFanOffDuringCranking,
coolantFanDisableWhenNoRPM, coolantFanTurnOnWhenAC, coolantFanWhenCLTFail, coolantFanTimeToEngage, coolantFanVSSOff,
coolantFanForceOnInput, cltFanPWMCtrl, cltFanPWMMin, cltFanPWMMax, cltFanACMinDC, cltFanPWMPropGain; enum: cltPWMControl]

- PWM mode: duty = (CLT minus Activation temperature) x PWM proportional gain, negative error clamped to 0 [help:
  Outputs#Coolantfan]. So the default gain 20 gives 20 % per °C above the activation point. How
  PWM min DC and PWM max DC clamp (min applied below the activation point, or only while the fan is on) is not
  documented; a log of "Coolant fan DC" against CLT settles it.
- Time to engage delays the output after the conditions are met so idle control can add air first [help:
  Outputs#Coolantfan].
- The fan's own `PWM control` list sets the fan output frequency, not the PWM outputs block.
- R32 map: output Aux 5, inverted, off during cranking and when no RPM, PWM 50 Hz, min 10, max 90, gain 10, act 95 °C,
  hyst 3 [maps: AUDIA3_R32_BUB_FW_3_057_V1]. That map predates `coolantFanForceOnInput`: the variable is absent in
  the file, so a loader must use the definition default [maps; def: coolantFanForceOnInput].

Recipe, fan driven by a user function. `coolantFanOutput` takes only pins and "CAN-Bus" 99, no function entry
[def: coolantFanOutput; enum: auxOutputsIgnitionCanDash]. Two ways:
- Keep the fan strategy and set `Forceed on input` (`coolantFanForceOnInput`, list `switches`) to the function: Fn n is
  value 19 + n ("Fn 1" 20 to "Fn 12" 31) [enum: switches]. The input has no help text, so whether it bypasses `Turn off
  during cranking` or `Turn off over vss` is not documented.
- Or set `coolantFanOutput` to None and give the function the fan pin as its Output ("Set output only") [pdf: guide3
  p34]; the PWM mode and the other fan conditions then no longer apply [assumed].
See [functions.md](functions.md) "What a function can drive".

## AC clutch

Menu Outputs/AC clutch [menu: Outputs/AC clutch]. The clutch may engage only while all conditions hold [help: Outputs#ACclutch].

| Display name | Variable | Default | Meaning |
| --- | --- | --- | --- |
| Activation input | `acActivation` | None | `switches` list |
| Clutch output | `acClutchOutput` | None | `auxOutputsCanDash` |
| Min RPM / Max RPM | `acMinRPM`, `acMaxRPM` | 500 / 9000 rpm | allowed range (400..5000, 1000..20000) |
| Min AC pressure | `acMinPressure` | 150 kPa | clutch can engage above it |
| Max AC pressure | `acMaxPressure` | 2000 kPa | disengages above it |
| AC pressure hyst. | `acPressHyst` | 500 kPa | pressure must fall this far below Max to re-engage |
| Max TPS | `acMaxTPS` | 70 % | disengages above |
| Max CLT | `acMaxCLT` | 110 °C | disengages above (70..250) |
| Min EVP temperature | `acEvapMinTemp` | 0 | -5..50, can engage above; fixed 2 °C hysteresis |
| Time to engage | `acTimeToEngage` | 250 ms | delay before the clutch physically engages, so idle airflow can be corrected |
| AC fan output / AC fan invert output | `acFanOutput`, `acFanInvertOutput` | None / 0 | extra fan follows the clutch |

[def: acActivation, acClutchOutput, acMinRPM, acMaxRPM, acMinPressure, acMaxPressure, acPressHyst, acMaxTPS, acMaxCLT,
acEvapMinTemp, acTimeToEngage, acFanOutput; help: Outputs#ACclutch]

- AC pressure and EVAP temperature calibrations are in Sensors and inputs (Pressure, Temperature) [help: Outputs#ACclutch].
  Pressure unit is kPa in the definition [def: acMinPressure].
- Related: fan "Turn on when AC active", fan "PWM AC active min DC", PWM 1 "Min DC when AC is active"
  (`pwmMinDCWhenACActive`, PWM 1 only, no help text) [menu: Outputs/PWM/PWM 1 Parameters]. Idle airflow compensation for
  the clutch is in [idle.md](idle.md).
- Log: "AC Clutch" yes/no [logdef: acClutch].

## Main relay, tacho, speedometer, Honda CLT dash

- Main relay: `Main relay output` (`mainRelayControlOutput`, None), `Invert output` (`mainRelayInvertOutput`, 0). The relay goes on
  while the EMU is powered; with no output assigned the function is inactive [help: Outputs#Mainrelay].
- Tacho output: `Output` (`tachoOutput`), `RPM Multiplier 1` (`rpmMultiplier`, raw 100), `RPM Multiplier 2` (`rpmMultiplier2`, raw
  100), `Multiplier switch` (`rpmMultiplierSwitch`, None). Square wave, Hz = RPM x multiplier; multiplier 2 applies while the
  switch is active, otherwise multiplier 1 [help: Outputs#Tachooutput].
- Speedometer output: `Output` (`speedoOutput`), `VSS Multiplier` (`speedoMultiplier`, raw 64). Square wave, Hz = km/h x
  multiplier [help: Outputs#Speedometeroutput].
- Honda CLT Dash: `Enable` (`hondaS2000DashClt`, 0), `Output` (`hondaS2000DashCltOutput`). Digital signal for the coolant gauge
  of a Honda S2000 dash [help: Outputs#HondaCLTDash].

[def: mainRelayControlOutput, rpmMultiplier, rpmMultiplier2, speedoMultiplier, hondaS2000DashClt]

- Scaling: `rpmMultiplier` divider 100, raw 1..9000 (multiplier 2: 1..5000), so 0.01 steps; `speedoMultiplier` divider 64,
  raw 1..2000, 1/64 steps [def: rpmMultiplier, rpmMultiplier2, speedoMultiplier]. The R32 map stores 100 and 64, which
  both mean 1.00 [maps].
- Taken literally, Hz = RPM x multiplier gives 60 pulses per revolution at the default 1.00, so the real time base of the
  formula is not documented [assumed]. Settle it by measuring the output frequency at a known RPM, then scale the
  multiplier by indicated/actual RPM. The 0.01 step limits how finely the cluster can be matched.
- Tacho and speedo outputs are limited to the `auxOutputs` list (no ignition outputs, no CAN-Bus) [enum: auxOutputs].
  For a low-voltage tach signal use Aux 4 (pull-up) or an H-bridge output [help: Outputs#Tachooutput].
- Main relay output is ground-switching like any other output; with Delayed turn off the ECU itself stays powered ([outputs-other.md](outputs-other.md)).

## Alternator control

Menu Outputs/Alternator [menu: Outputs/Alternator]. The strategy is a PID loop on battery voltage that sets the duty of a PWM
signal to the alternator field. It needs two things: PWM function "Alternator control" on PWM 1 or PWM 2 in Outputs/PWM
outputs (which also sets output pin and frequency), and `Enable` here [help: Outputs#Alternator, Outputs#Alternator/Parameters].

| Display name | Variable | Default | Unit, range |
| --- | --- | --- | --- |
| Enable | `altCtrlEnable` | 0 | bool |
| Invert output | `altCtrlInvert` | 0 | bool |
| Base DC | `altCtrlBaseDC` | 20 | %, 0..100; the PID modifies it |
| Proportional gain | `altCtrlKP` | raw 400 = 0.39 | %/V, divider 1024, raw 0..32000 |
| Integral gain | `altCtrlKI` | raw 4000 = 3.91 | %/(V*s), divider 1024 |
| Derivative gain | `altCtrlKD` | raw 11 = 0.0107 | %/(V/s), divider 1024 |
| Integral term limit min / max | `altCtrlIntegralLimitMin`, `altCtrlIntegralLimitMax` | -20 / 20 | % |
| PID output min / max | `altCtrlOutputMin`, `altCtrlOutputMax` | -30 / 30 | % correction limits |
| DC output min / max | `altCtrlDCOutputMin`, `altCtrlDCOutputMax` | 0 / 100 | % final duty limits (0..99, 1..100) |
| Batt. voltage trgt (table) | `altCtrlTargetVoltage` | 13.5 V everywhere | 8x8, divider 10, V |

[def: altCtrlEnable, altCtrlInvert, altCtrlBaseDC, altCtrlKP, altCtrlKI, altCtrlKD, altCtrlIntegralLimitMin,
altCtrlIntegralLimitMax, altCtrlOutputMin, altCtrlOutputMax, altCtrlDCOutputMin, altCtrlDCOutputMax, altCtrlTargetVoltage]

- Table axes: Y = RPM, X = MAP (definition bins `mapBins8B`); help says the X axis can be throttle position or MAP, but the
  menu has no parameter that picks it [def: altCtrlTargetVoltage; help: Outputs#Alternator/Batt_voltagetrgt; menu:
  Outputs/Alternator]. How to select TPS is not documented. Values are raw/10 V: raw 135 = 13.5 V; the R32 map is flat 0x87
  = 13.5 V [maps].
- Log group Alternator: "Battery voltage target" (V, /10), "Battery voltage" ("Batt", divider 37), RPM, PWM#1 DC or PWM#2 DC
  [logdef: batteryVoltageTarget, Batt, pwmOutputDC, pwm2OutputDC; help: Outputs#Alternator/logGroup_Alternator].
- Monitor the PID with PID monitor = "Alternator" (value 11) [enum: pidDebug].

## Electric water pump

Menu Outputs/Electric water pump [menu: Outputs/Electric water pump]. Needs PWM function "Electric water pump (EWP)" on
PWM 1 or PWM 2 plus `Enable`; the pump is switched by a solid-state relay from the EMU output, PWM frequency set in
PWM outputs [help: Outputs#Electricwaterpump/Parameters].

| Display name | Variable | Default | Range, unit |
| --- | --- | --- | --- |
| Enable | `ewpEnable` | 0 | bool |
| Set point 1 | `ewpCLTPoint1` | 40 | 0..100 °C |
| Set point 1 on time / off time | `ewpCLTPoint1OnTime`, `ewpCLTPoint1OffTime` | 10 / 20 | 1..50 s |
| Set point 1 DC | `ewpCLTPoint1PWMDC` | 50 | 20..100 % |
| Set point 2 | `ewpCLTPoint2` | 60 | 0..100 °C |
| Set point 2 on time / off time | `ewpCLTPoint2OnTime`, `ewpCLTPoint2OffTime` | 10 / 10 | 1..50 s |
| Set point 2 DC | `ewpCLTPoint2PWMDC` | 60 | 20..100 % |
| Fail safe DC | `ewpFailSafeDC` | 100 | 20..100 %, used when CLT sensor status is not OK |
| EWP DC table | `ewpTable` | 60 70 80 90 100 100 % | 6 points over CLT bins 60 70 80 90 100 110 °C, 0..100 % |

[def: ewpEnable, ewpCLTPoint1, ewpCLTPoint1OnTime, ewpCLTPoint1OffTime, ewpCLTPoint1PWMDC, ewpCLTPoint2,
ewpCLTPoint2OnTime, ewpCLTPoint2OffTime, ewpCLTPoint2PWMDC, ewpFailSafeDC, ewpTable, ewpTableBin]

- Behaviour: below Set point 1 the pump cycles with the Set point 1 on/off times at Set point 1 DC; between Set point 1 and 2
  it cycles with the Set point 2 times at Set point 2 DC; above Set point 2 it runs continuously at the duty from the EWP
  DC table [help: Outputs#Electricwaterpump/Parameters, Outputs#Electricwaterpump/EWPDCtable]. The two-point cycling lets a cold
  engine warm faster [help: Outputs#Electricwaterpump].
- To keep the pump running after key-off, use Delayed turn off ([outputs-other.md](outputs-other.md)). Log: "EWP active" [logdef: ewpActive].

## Power steering

Menu Outputs/Power steering [menu: Outputs/Power steering]. Controls CAN-bus steering pumps only.

- `Power steering type` (`psType`): "Disable" 0, "Volvo EHPS (CAN)" 1 [enum: psType]. The Volvo pump of C70, C30, S40, V50
  (2004 to 2013) is handled with CAN IDs 0x2104136 and 0x1ae0092c [help: Outputs#Powersteering/Parameters].
- Table `Power` (`psPower`): assistance 0..100 % against VSS, 6 points, bins 0 25 50 75 100 125 km/h, default 100 75 50 50 50
  50 % [def: psPower, psVSSBins]; 0 % is minimum assistance, 100 % maximum [help: Outputs#Powersteering/Power].
- The strategy needs a VSS input ([inputs-switches.md](inputs-switches.md)).

## PWM outputs (PWM 1, PWM 2)

Two dedicated PWM channels; the same channels host Alternator control, Differential control and Electric water pump
[help: Outputs#PWMoutputs]. Help items: PWM outputs (function, output, frequency), PWM (overview), PWM 1 Parameters,
PWM 1 table, PWM #1 table (stub), CLT Freq output (stub, stale), log group PWM [help: Outputs#PWM].

Menu Outputs/PWM outputs [menu: Outputs/PWM outputs]:

| Display name | Variables (PWM 1 / PWM 2) | Default | Range |
| --- | --- | --- | --- |
| PWM 1 function / PWM 2 function | `pwm1Function` / `pwm2Function` | "PWM table" | "PWM table" 0, "Alternator control" 1, "Differential control" 2, "Electric water pump (EWP)" 3 [enum: pwmFunction] |
| PWM 1 output / PWM 2 output | `pwmTableOutput` / `pwm2TableOutput` | None | `auxOutputsIgnitionCanDash` |
| PWM 1 frequency / PWM 2 frequency | `pwmTableFrequency` / `pwm2TableFrequency` | 30 Hz | 5..255 Hz |

Menu Outputs/PWM, PWM 1 Parameters and PWM 2 Parameters [menu: Outputs/PWM]; used when the function is "PWM table":

| Display name | Variables (1 / 2) | Default | Notes |
| --- | --- | --- | --- |
| X axis | `pwmTableXAxisType` / `pwm2TableXAxisType` | MAP (0) | list `pwm2AxisType` below |
| Y axis | `pwmTableYAxisType` / `pwm2TableYAxisType` | RPM (10) | same list |
| DC when inactive | `pwmTableDCWhenInactive` / `pwm2TableDCWhenInactive` | 0 % | duty while the activation function is false |
| Disable output if no RPM | `pwmTableDisableOutputIfNoRPM` / `pwm2TableDisableOutputIfNoRPM` | 0 | DC = 0 with engine stopped |
| Activation function | `pwmTrigger` / `pwm2Trigger` | Disable | "Disable" 0, "Always active" 99, "Fn 1".."Fn 12" = 1..12 [enum: fuelCorrTrigger] |
| Min DC when AC is active | `pwmMinDCWhenACActive` (PWM 1 only) | 0 % | no help text |

[def: pwm1Function, pwmTableOutput, pwmTableFrequency, pwmTableXAxisType, pwmTableYAxisType, pwmTableDCWhenInactive,
pwmTableDisableOutputIfNoRPM, pwmTrigger, pwmMinDCWhenACActive, pwm2Trigger]

- Tables `PWM 1 table` (`pwmTable`) and `PWM 2 table` (`pwmTable2`): 8x8, duty 0..100 %, default 40 %. Default bins X = TPS
  (0 16 33.5 46.5 60 73.5 86.5 100, divider 2), Y = RPM (0 1886 2455 3023 3591 4159 4727 5295) [def: pwmTable, pwmTable2,
  pwmXAxis, pwmYAxis]. The bins are fixed symbols, so after changing the axis type the bin values must be retyped [assumed].
- The activation function is an Fn number (see [functions.md](functions.md)): Fn n is value n here and in the timer,
  buzzer and delayed-turn-off lists, but value 19 + n in every `switches` list [enum: fuelCorrTrigger, switches].
- The help's PWM 1 Parameters item lists the PWM 2 variables (`pwm2TableXAxisType` ... `pwm2Trigger`); the menu uses
  `pwmTableXAxisType` ... `pwmTrigger` for PWM 1 [help: Outputs#PWM/PWM1Parameters; menu: Outputs/PWM/PWM 1 Parameters].
- The R32 map: both functions "PWM table", outputs None, frequency 200 Hz (PWM 1) and 30 Hz; PWM 2 table all 40 %,
  PWM 1 table all 0 [maps].
- Log: "PWM1 DC" and "PWM2 DC" in % [logdef: pwmOutputDC, pwm2OutputDC].

`pwm2AxisType` list (axis choices for PWM X/Y, Frequency output X axis; name = stored value) [enum: pwm2AxisType]:
MAP 0, TPS 1, CLT 2, IAT 3, Analog 1..6 = 4..9, Analog input CAN 1..8 = 14..21, Analog input CAN 9..12 = 107..110, RPM 10,
VSS 11, Baro 115, Boost DC 12, Boost 111, Boost target 114, Ethanol content 13, EGT 1 22, EGT 2 23, TPS rate 24,
Rotary switch 1..5 = 50..54, Rotary switch CAN 1..4 = 60..63, Secondary inj. split 119, AC evap temp. 80, Engine oil temp. 81,
Fuel temp. 82, Cylinder temp. head 1 83, Cylinder temp. head 2 84, Ambient temp. 85, Pre IC temp. 86, Post IC temp. 87,
Power steering temp. 88, Differential oil temp. 89, Brake fluid temp. 90, Gearbox oil temp. 91, "Oil  pressure" 100 (two
spaces), Back pressure 101, Coolant pressure 102, Crankcase pressure 103, Diff. oil pressure 104, Fuel pressure 105,
AC pressure 106, Injectors DC 112, Idle target 113, Timer 1 116, Timer 2 117, Pre throttle boost 118.

## Frequency output

Menu Outputs/Frequency output [menu: Outputs/Frequency output]: generates 1 to 120 Hz from a table, for example for a
coolant gauge [help: Outputs#Frequencyoutput].

- `Output` (`freqOutput`, `auxOutputs`, None); `X axis` (`freqTableAxis`, list `pwm2AxisType`, default MAP).
- Table `Freqency tbl.` (`frequencyOutputTbl`, spelling as defined): 8 points, 1..120 Hz, default 1 Hz, X bins
  (`freqCustomXAxis`) default 20 35 50 65 80 95 110 125 with unit °C, labelled "Coolant temp."; the help also describes the
  X axis as coolant temperature although the axis is selectable [def: freqOutput, freqTableAxis, frequencyOutputTbl,
  freqCustomXAxis; help: Outputs#Frequencyoutput/Freqencytbl_]. Retype the bins when the axis is not CLT [assumed].
- Log: "Frequency output" Hz [logdef: freqOutput].
- Removed items still in the help: "CLT Freq. output" (`cltFreqOutput`) existed in definitions 3_000 to 3_031 and is gone from
  3_032 on; "Oil metering pump" (`ompEnable`; purpose not documented) existed to 3_026 and is gone from 3_027 on. Their help
  items are stubs. Neither is in 3_061, so a V3 project has no such setting [help: Outputs#CLTFreq_output, Outputs#Oilmeteringpump]. V2 still has both (below).

## Log channels

Fuel pump state, Fuel pump DC, Coolant fan (on/off), Coolant fan DC, AC Clutch, EWP active, PWM1 DC, PWM2 DC, Frequency output,
Battery voltage target, Fn 1..12 (group Outputs), Outputs test state, AUX otuputs and INJ outputs bitfields (Aux 6 = 1 ... Aux 1 =
32; INJ 1 = 1 ... INJ 6 = 32) [logdef: fpumpOutput, fuelPumpDC, cfanOutput, coolantFanDC, acClutch, ewpActive, pwmOutputDC,
pwm2OutputDC, freqOutput, batteryVoltageTarget, fn1, outputTestActive, auxOutputs, injOutputs; help: Functions#Fn1].

## V2 and Classic differences

V2 (2.175) and Classic (1.227) have no user functions. Their outputs menu is built on parametric outputs ([functions.md](functions.md)). Per block:

- Fuel pump: only After start activity, Output, Invert output; no control type, no EKP table, no Test pump [menu2: Outputs/Fuel
  pump; def2: fuelPumpASActivity; menu1: Outputs/Fuel pump]. Defaults match V3 (2 raw = 0.2 s) [def2, def1: fuelPumpASActivity].
- Coolant fan: V2 has the PWM fan parameters with the same names and defaults, no "Forceed on input"; Time to engage max 1000
  ms [def2: cltFanPWMCtrl, coolantFanTimeToEngage]. Classic has no PWM fan and no "Turn off over vss", Hysteresis min 1
  [def1: coolantFanHyst].
- AC clutch: Activation input is `analogInputsAll` (input list) not `switches`; V2 has `EVP temperature hysteresis`
  (`acEvapHysteresis`, 2 °C) that V3 fixed at 2 °C; Classic Max CLT default 120 (max 300) [def2: acActivation, acEvapHysteresis; def1: acMaxCLT].
- Tacho: one `RPM Multiplier` only (V2 max 5000, Classic 2000), no second multiplier or switch [def2, def1: rpmMultiplier].
- Alternator (V2 only; the V2 help says it disables the PWM output table because both use the same resources
  [help2: Outputs_AlternatorParameters.html]): `Used PWM output` (`altUsedPWM`: "Use PMW#1 output" 0, "Use PMW#2 output" 1), `PID kP/kI/kD` (divider
  16, defaults 16, 4, 16), `Integral limit` (divider 4), table `Voltage trgt`; no output/DC limits [def2: altCtrlkP, altCtrlkI,
  altCtrlkD, altCtrlIntegralLimit, altUsedPWM]. Classic: none.
- PWM: V2 has PWM 1 and PWM 2, each with its own `Function` ("Use DC for PWM output" 0, "Use DC for spark cut %" 1,
  "Use DC for fuel cut %" 2), output and frequency in Outputs/PWM. PWM #1 table is 16x20 (X axis list MAP, TPS, CLT, IAT,
  Analog #1..#6; Y = RPM bins), PWM #2 table 8x8 with X and Y chosen from `pwm2AxisType`. Activation of both is
  `timerTrigger` (None, Virtual output #1..#3, Param. output #1..#5) [menu2: Outputs/PWM; def2: pwm1Function, pwmTable,
  pwmTable2, pwmTrigger, pwm2Trigger; enum2: pwmFunction, pwmXAxisType, timerTrigger]. No Alternator, Differential or EWP
  function. Classic: PWM #1 only, X axis MAP, TPS, CLT, table `PWM #1 CLT scale` [enum1: pwmXAxisType; def1: pwm1CLTSclae].
- CLT Freq. output and its table (16 points, 1..120 Hz) exist in both; V3 replaced them with Frequency output [def2:
  cltFrequencyOutputTbl; def1: cltFreqOutput].
- Oil metering pump (V2 only): Enable, Pos. sensor input, Pos. voltage min/max, Motor type ("Stepper motor (Hbridge 1,2)" 0, "DC
  motor (Hbridge 2)" 1), Deadzone, table `Position target` 8x8 [def2: ompEnable, ompMotorType, ompTargetTble].
- Not in V2 or Classic: EWP, Power steering, Frequency output. Classic also has an Injector test block (`injTestOutput`)
  [def1: injTestFreqency, injTestDC, injTestTime].

Parametric outputs (what V2 and Classic use instead of functions) are in [functions.md](functions.md). Timers, table
switching and Other differences are in [outputs-other.md](outputs-other.md).

## Flaws to look for

- PWM function "Alternator control", "Differential control" or "Electric water pump (EWP)" selected with no output on that
  PWM, or the strategy's own Enable off; or two strategies on one PWM channel.
- Fuel pump control type "BMW E9x EKP CAN" with Output not None, or "On / Off" selected for an EKP pump (pump never driven).
- Tacho multiplier whose pulses per revolution do not match the cluster, or speedometer multiplier stored with the wrong divider
  (display = raw/64).
- Two functions assigned to one pin (Outputs assignment red); Aux 4 used for a signal that must not be pulled up.
- Alternator `Enable` on but the PWM function still "PWM table", so the PID output never reaches a pin.
- PWM table axis type changed without retyping the bins (bins still the TPS/RPM defaults) [assumed].

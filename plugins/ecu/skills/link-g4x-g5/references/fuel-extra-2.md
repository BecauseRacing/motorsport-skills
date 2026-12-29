# Link G5: direct injection and DI fuel pump control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Which ECUs, which hardware
- 2. Injection modes with DI
- 3. Pump types
- 4. Pump settings
- 5. Pressure control
- 6. Faults
- 7. Example data from the help
- 8. Runtime values to log
- 9. Flaws to look for
- 10. Not documented

Injection modes and drive order: [fuel-2.md](fuel-2.md). Staging split between direct and port injectors:
[fuel-extra.md](fuel-extra.md). DI driver box over CAN: [can-devices.md](can-devices.md).

## 1. Which ECUs, which hardware

- Not on G4X: the help lists G4X as "no Direct Injection" [help: output_limitations], and the DI modes as G5 only
  [help: injection_wiring].
- The function came with G5 7.1.370, then "available on Voodoo Pro only"
  [help: ecu_firmware_version_information]; several DI pages still name only that model. The current engine table
  offers it on all G5 wire-in models [help: engine_configuration].

| ECU | `Direct Injection`, cylinders | `Direct/Port Injection`, cylinders |
| --- | --- | --- |
| Voodoo Neo 4 | up to 8 | up to 4 |
| Voodoo Neo 6 | up to 12 | up to 6 |
| Voodoo Pro, Voodoo Pro V2 | up to 12 | up to 8 |

The table has no plug-in columns [help: engine_configuration]. DI on plug-ins follows from other pages: the
GT86/BRZ drives the factory DI box [help: gt86_known_issues], and G5 Core plug-ins are listed with the inverted DI
drive mode [help: output_limitations].

- The spill valve output comes on top. Synchronous outputs are all injection and ignition drives, on the Neo 4
  also `Aux 7` to `Aux 10`, on G5 Core plug-ins also `Aux 15` and `Aux 16` [help: output_limitations]. The pump
  settings page allows only spare fuel or ignition drives [help: di_pump_control_settings]. A V8 with
  direct and port injection uses all 16 injection drives of a Voodoo Pro, so the pump takes an ignition drive and
  the engine must run wasted spark [web: kb-g5-whats-new].
- The ECU cannot drive DI injectors or a spill valve directly. Both need an external driver box: high voltage for
  the injectors, peak and hold for the valve [help: di_fuel_pump_control]. The page names the Voodoo Pro; the other
  G5 models are the same [assumed: no page lists a built-in DI driver].
- **Injector duty is limited to 50% by hardware.** Above it the engine misfires and a fault code is set
  [help: di_pump_control_tuning]. The 90% rule of port injectors does not apply. In the Link DI Driver-4 two
  injectors share one boosted supply (1A with 1B, 2A with 2B), so the pair must be half an engine cycle apart. On
  a 3 cylinder the best spacing is 240 degrees and the limit is 33% [web: kb-di-driver-4-installation].
- Piezo injectors cannot be driven by most aftermarket systems; the vendor's data and drivers are for solenoid
  injectors [web: kb-di-information].

`DI Injector drive mode` (Fuel > Fuel Setup > Injector Setup; visible only in the two DI modes)
[help: injector_setup].

| Option | Output | For |
| --- | --- | --- |
| `Standard` | Pulls to ground to turn the injector on, pull-up off | Driver boxes with an active low input |
| `Inversed with pull-up` | Floats high to turn the injector on, internal pull-up on | Factory boxes, for example Toyota FA20, 2UR-GSE, 2GR-FSE |

- GT86/BRZ plug-in: leave it at `Standard`. The board inverts the signal in hardware, set by jumpers for drives 1
  to 4 [help: gt86_known_issues, gt86_jumper]; drives 5 to 8 have no pull-up [help: output_limitations]. A wire-in
  ECU on the same factory box needs `Inversed with pull-up` [help: di_pump_examples].
- Internal pull-up on injector drives in the inverted mode: Voodoo Pro and Pro V2 drives 1 to 16 (13 to 16 on
  Ignition 9 to 12), Neo 6 drives 1 to 12, Neo 4 and Core plug-ins drives 1 to 8 [help: output_limitations]. The
  injector page names the Voodoo Pro only [help: injector_setup].
- With the wrong polarity the injector is on whenever it should be off [assumed: consequence of the inversion].
  The Link DI Driver-4 has its own `Polarity` setting for injectors and pump that must match the ECU, else
  outputs are on while the ECU commands off [web: kb-di-driver-4-configuration]. Verify with `Injector Test`
  before fuel pressure is applied; the test ignored the inverted mode before 7.8.2
  [help: ecu_firmware_version_information].

## 2. Injection modes with DI

| Mode | Primary | Secondary | Pressure used for correction |
| --- | --- | --- | --- |
| `Direct Injection` | DI, drives 1 to N | none | `DI Fuel Pressure` |
| `Direct/Port Injection` | DI, drives 1 to N | port, N+1 to 2N | DI: `DI Fuel Pressure`; port: `Fuel Pressure` |

[help: injectionmode, stagedinjection]

- For Direct/Port the help recommends `Staging Mode` = `Specified Flow Rate` [help: injectionmode]. With
  `Sec/Pri Flow Ratio` one ratio cannot follow a rail pressure that moves by a factor of about 25 between
  cranking and full load [web: kb-di-information]. A small flow or dead time error at low pressure becomes a
  large one at high pressure.
- In that mode `Sec Injection Staging Table` is the **port** share: 0% = all direct, 100% = all port. At 100% the
  DI injectors get no fuel [help: stagedinjection], and they lose the fuel flow that cools them.
- `Fuel System Type` and `Differential Fuel Pressure` describe the low pressure side only
  [help: fuel_system_type, fuel_runtimes].
- Swapped order (port on the first drives) is solved with `Injector Drive Reallocation`
  [help: injector_drive_allocation].
- The rated pressure of DI injectors is the pressure of the flow measurement, for example 2000 or 10,000 kPa in
  the examples below.
- Negative dead times down to -1 ms are allowed from 7.3.11; DI injectors can open faster than they close
  [help: ecu_firmware_version_information, injector_setup].

Injection timing [help: di_pump_control_tuning].

- Usually `Start of Injection`, beginning about when the inlet valve opens (near 360 BTDC), and it may run into
  the compression stroke.
- Too long or too late a pulse injects in the power or exhaust stroke. End angle = start angle -
  `Injection Actual PW` x RPM x 0.006. Example: start 320 BTDC, 5 ms at 7000 RPM is 210 degrees, end at 110 BTDC.
- Port injectors have their own `Secondary Injector Timing` [help: injector_timing_settings].

## 3. Pump types

DI Fuel Pump Control > `Pump Type` [help: di_pump_control_settings].

| Option | How it works |
| --- | --- |
| `OFF` | No control |
| `Spill Valve - Normally Open` | Valve open without current, no pressure. Energised during the lift stroke; the rest of the stroke goes to the rail |
| `Spill Valve - Normally Closed` | Energised before the stroke to hold the inlet open; switched off part way through to start pumping |
| `PWM` | Pump always at full volume, valve bleeds. Not synchronous, so any PWM output works |
| `Spill Valve - NO Old` | Normally open; the start angle varies, the end is fixed at lobe centre. Bosch HDP2.5, for example BMW N73, Alfa JTS. From 7.6.5 [help: ecu_firmware_version_information] |
| `Jackshaft NO`, `Jackshaft NC` | Lobes on a jackshaft with its own trigger, one tooth per lobe. From 7.7.2 [help: ecu_firmware_version_information] |

- Test for the type: unplug the valve while the engine runs. Rail pressure falls with a normally open valve and
  rises with a normally closed one [web: kb-di-information].
- The consequence of losing the signal differs: a normally open valve gives no rail pressure, a normally closed
  one gives full delivery, by the same test.
- The help warns against default values here: every setting must match the pump [help: di_fuel_pump_control].

## 4. Pump settings

| Setting | Applies to | Meaning |
| --- | --- | --- |
| `Fuel Pressure Source`, calibration | all | High pressure sensor, gives `DI Fuel Pressure` |
| `Output` | spill valve types | Spare **injection or ignition** drive only, as it must be synchronous |
| `Jackshaft Trigger Input` | jackshaft | Edge at lobe TDC or on the return side; an edge on the lift side limits flow |
| `Pump Cam Lobes` | not jackshaft | Strokes per engine cycle |
| `Pump Cam Lobe Centerline` | all synchronous types | Crank angle of maximum lift after TDC 1, cam in its rest position. For jackshaft: crank degrees from the trigger edge to the next lobe peak |
| `VVT Cam Position` | not jackshaft | The VVT channel of the cam that drives the pump, else `OFF` |
| `Spill Valve On Duration` | NO types | Crank degrees energised; pressure holds the valve afterwards. With `NO Old` the end is fixed at lobe centre, so it should have no effect [assumed] |
| `Minimum Pump Angle` | NO types | Smaller calculated angles are not driven at all |
| `Spill Valve Deadtime Table` | NO types | Valve delay over voltage |
| `Pump Calibration Table` | synchronous types | % of maximum flow against degrees before lobe centre |
| `Frequency`, `DC when 0RPM` | `PWM` | Set the second so that the valve is without current with the engine off |
| `Dual Pumps` | not jackshaft | `OFF`, `Shared Rail Pressure` (one loop), `Separate Fuel Rails` (own sensor and loop, from 7.2.5) |

All rows: [help: di_pump_control_settings], versions [help: ecu_firmware_version_information].

- Dual pumps are assumed identical and share lobes, calibration, dead time, duration and minimum angle;
  centreline and VVT channel are separate per pump [help: di_pump_control_settings].
- `Separate Fuel Rails` also needs the `Injector Bank Allocation Table` in the injector setup: which primary
  injector sits on which rail. Bank 2 has its own pulse width and duty runtimes [help: injector_setup].
- Jackshaft: `Pump Cam Lobe Centerline` must be larger than the 100% flow angle of the calibration table, as the
  output cannot start before the edge. If not, try the other edge [help: di_pump_control_settings].
- A wrong `VVT Cam Position` shows as a pressure error that follows cam angle.

`Pump Calibration Table` from a lift measurement: flow % = (1 - lift / max lift) x 100 at that angle before lobe
centre [help: di_pump_control_settings]. Example of the help, 4.95 mm maximum lift:

| Degrees before centre | 0 | 20 | 40 | 60 | 80 | 100 | 120 | 140 | 160 | 180 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Lift mm | 4.95 | 4.91 | 4.63 | 4.12 | 3.44 | 2.68 | 1.93 | 1.17 | 0.42 | 0 |
| Flow % | 0 | 0.8 | 6.4 | 16.8 | 30.5 | 45.9 | 61.0 | 76.3 | 91.5 | 100 |

[help: di_pump_control_settings] [img: hmfile_hash_916f9fa5.png]. PCLink titles the axis `% Max. Pump Lift`
[img: hmfile_hash_84eaa3b8.png], but the numbers are **flow**: 0 at the lobe centre, where lift is highest. Lift
percentages typed in directly are reversed. The angle between no lift and full lift is 720
/ lobes / 2 crank degrees for a symmetrical lobe on a camshaft: 180 with 2 lobes, 120 with 3, 90 with 4. A table
whose 100% point is far from this has the wrong lobe count or was measured in cam degrees.

## 5. Pressure control

`DI Fuel Pump Flow Percentage` = `Base Pump Control effort` + `Pump Control Effort Trim` + PI output
[help: auxiliary_output_runtimes].

- `DI Fuel Pressure Target Table` sets the target. A falling target is slowed by `Target Pressure Decay Rate`,
  because pressure can only leave the rail through the injectors [help: di_pump_control_settings]. On overrun
  fuel cut the rail stays high; that is no control fault.
- `Base Pump Control Effort Table`: feed forward in % of maximum pump flow. Fill it so that the PI part stays
  small [help: di_pump_control_settings].
- `Pump Control Effort Trim Table` is **added**: 20% + 30% = 50% [help: di_pump_control_settings].
- `Proportional Gain` and `Integral Gain` are tuned after calibration and base table
  [help: di_pump_control_settings].
- `DI Fuel Pressure Target Error` = target - actual: positive = pressure too low
  [help: auxiliary_output_runtimes]. With separate rails both errors use the same target
  [help: auxiliary_output_runtimes].
- With the spill valve types the pressure value is sampled at the pump lobe position while running and at a
  constant rate when stopped [help: auxiliary_output_runtimes].

Order [help: di_pump_control_tuning].

1. Low pressure supply first: correct pressure and control, often a returnless or closed loop system, often
   raised for starting ([outputs-functions-2.md](outputs-functions-2.md)). `Startup Override Pressure` of the
   closed loop pump control replaces the low pressure target between 0 and 400 rpm and is required by some high
   pressure pumps [help: fuelpump].
2. Driver box currents for injectors and valve.
3. Injector data. They are used by the pump control algorithm too, so a wrong flow also disturbs rail pressure.
4. Injection timing.
5. Pump calibration, measured.
6. Fault margins, which may be off during calibration and must be on afterwards.
7. Target table.
8. Run, make the mixture safe, then at 3000 to 4000 RPM change the target and see whether the pressure follows.
   Only then tune PI.
9. Fill the feed forward so that the pressure follows on fast throttle changes. The help words the aim as a
   constant DI pump control % over the operating range and says that the value is not important
   [help: di_pump_control_tuning]. Read it as: the PI part constant and small.
10. Final fuel table only with stable rail pressure.

`Output Test` (spill valve types): 10 Hz with 5 ms; set it to off and on again after changing the output
[help: di_pump_control_settings]. Added in 7.5.1; forced off at power up from 7.7.2
[help: ecu_firmware_version_information].

## 6. Faults

| Code | Trigger |
| --- | --- |
| 118 `DI Fuel Pump Control Low Pressure Fault` | Below target by more than `Low Pressure Margin` for `Fault Blanking Time` |
| 119 `DI Fuel Pump Control High Pressure Fault` | Above target by more than `High Pressure Margin` for `Fault Blanking Time` |
| 122 | Injector duty above `Injector Duty Cycle Fault Value` for 200 ms [help: injdc_fault]; the fault list says 100% instead, see [fuel-2.md](fuel-2.md). Set the value for DI below 50% |
| 123 `DI Driver Fault` | A Link DI Driver on CAN reports a fault |

[help: ecu_fault_codes, di_pump_control_settings]

Whether the ECU limits the engine on 118 or 119 is not stated: only the fault code is. Build a limit on
`DI Fuel Pressure Target Error` or `DI Fuel Pressure` yourself, see [protection.md](protection.md).

Link DI Driver: up to three boxes over CAN. Runtimes `DI Driver 1-3 Number of Faults`, `Inj1-2A/B Faults`,
`FP Faults`, `DCDC%`, `Temperature` [help: can_runtimes, di_driver_can]. If `DCDC%` reaches 100% the injectors
stop [help: can_runtimes]: log it in the first power runs. Over temperature and DCDC faults count in the number
of faults but appear in no fault word [help: can_runtimes]. From 7.3.11 [help: ecu_firmware_version_information].
The fault words are sticky: they clear only with a power cycle of the driver [web: kb-di-driver-4-configuration].

| Bit value | Injector fault word | Pump fault word |
| --- | --- | --- |
| 1 | LS Short A | Short |
| 2 | LS Short B | Timeout |
| 4 | Timeout A | Wiring Fault |
| 8 | Timeout B | - |
| 16 | HS Short | - |
| 32 | Wiring Fault | - |

[help: can_runtimes]. Add the values: 36 = wiring fault + timeout A. A timeout means an unusually long pulse was
requested; if the boost current is not reached within a short pulse the driver also reports a fault, so set
`Min Effective Pulse Width` above that time [web: kb-di-driver-4-configuration]. The driver shuts injectors down
above its `Temp Limit` and resumes below it [web: kb-di-driver-4-configuration].

## 7. Example data from the help

Vendor's experimental data [help: di_pump_examples]; check them on the engine.

| Item | Toyota GT86 / Subaru BRZ FA20 | Toyota 2UR-GSE (Lexus IS F) |
| --- | --- | --- |
| `Injection Mode` | `Direct/Port Injection` | `Direct/Port Injection` |
| `DI Injector drive mode`, wire-in | `Inversed with pull-up` | `Inversed with pull-up` |
| DI injector flow | 315 cc/min at 2000 kPa | 820 cc/min at 10,000 kPa |
| Port injector flow | 195 cc/min at 300 kPa | 328 cc/min at 300 kPa |
| `Pump Type` | `Spill Valve - Normally Open` | the same, `Dual Pumps` on |
| Output active state | High | High |
| Pressure sensor | 0 kPa at 0.48 V, 25,000 kPa at 4.5 V | 0 kPa at 0.47 V, 27,000 kPa at 4.5 V |
| Lobe centreline | 52 degrees | 280 and 270 degrees |
| Lobes | 3 | 2 |
| `Spill Valve On Duration` | 20 degrees | 40 degrees |

- Wiring to the factory box: injector 1 to `IJT1`, 2 to `IJT2` and so on; a spare ignition output to `FPD`;
  `IJF1`, `IJF2` and `FPF` stay open. The 2UR-GSE has two boxes, each with its own ignition output to `FPD`
  [help: di_pump_examples].
- GT86/BRZ from 2017: another rail sensor, 4 pins, 0 kPa at 4.06 V and 30,000 kPa at 0.46 V (**falling**
  voltage), `An Volt 4` with an 8.2 kOhm pull-up to 5 V, fitted on board from PCB version 05
  [help: gt86_known_issues]. With the old calibration the pressure reads high when it is low.
- GT86/BRZ plug-in: `Aux 14` must pull low to power the DI box, or neither injectors nor pump work
  [help: gt86_known_issues].

FA20 spill valve dead time [img: hmfile_hash_84eaa3b8.png].

| V | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ms | 2.600 | 2.100 | 1.600 | 1.500 | 1.400 | 1.350 | 1.300 | 1.250 |

FA20 pump calibration [img: hmfile_hash_84eaa3b8.png].

| Flow % | 0 | 0.2 | 5.2 | 15.8 | 31.5 | 45.4 | 60.9 | 71.7 | 82.5 | 90.9 | 95.7 | 98.9 | 100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Degrees | 0 | 10 | 20 | 30 | 37 | 45 | 54.5 | 63.5 | 74 | 86 | 100 | 110 | 120 |

2UR-GSE pump calibration [img: hmfile_hash_e7be4963.png].

| Flow % | 0 | 0.4 | 1.3 | 3.4 | 5.1 | 8.4 | 12.7 | 24.5 | 50.6 | 70.9 | 87.1 | 92.4 | 94.5 | 96.2 | 97.9 | 99.6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Degrees | 0 | 10 | 15 | 25 | 30 | 40 | 50 | 70 | 100 | 120 | 140 | 150 | 155 | 160 | 165 | 175 |

Audi DAZA: `Jackshaft NO`, crank turns 1.6 times jackshaft speed (25 and 40 teeth), three lobes, trigger edge at
the lobe peak, `Pump Cam Lobe Centerline` 192 = 120 x 1.6 [help: di_pump_examples]
[img: hmfile_hash_68a8cc17.png].

Published characterisations for the DI Driver-4 with a Voodoo Pro (tune plus driver file): Alfa JTS 3.2 V6, Ford
EcoBoost 2.0 R9DA, Honda L15B, Subaru FA20, Toyota "4U-GSE" (the GT86 engine), VAG BWA 2.0 TFSI (EA113)
[web: kb-di-characterisations]; the Toyota 2UR-GSE has a page of its own, with one tune for the factory boxes and
one for two DI Driver-4 [web: kb-di-2ur-gse]. The tunes hold injector flow, dead times, injection timing, pump
calibration, pump dead time and cam profile [web: kb-di-2ur-gse]. The files cannot be read by scripts: the tuner
has to open them in PCLink and export or read out the tables.

The 2GR-FSE has its own factory box with 6 injector outputs and one pump output [help: di_pump_examples]; no data
are given.

## 8. Runtime values to log

`DI Fuel Pressure`, `DI Fuel Pressure Target`, `DI Fuel Pressure Target Error`, `Base Pump Control effort`,
`Pump Control Effort Trim`, `DI Fuel Pump Flow Percentage`, the same for pump and rail 2, `Fuel Pressure`,
`Injection Actual PW`, `Injector Duty Cycle`, `Injection Timing`, `Injection Timing (Sec)`,
`Staged Injection Table (Sec)`, `Batt Voltage`, `Engine Speed`, the cam position of the pump's cam, `DI Driver`
values [help: auxiliary_output_runtimes, fuel_runtimes, can_runtimes].

The PI share is the pump flow percentage minus the two table values. The range of the DI pressure runtime is
50,000 kPa from 7.3.11 [help: ecu_firmware_version_information]. PCLink has a separate display unit for DI and
brake pressure from 7.7.2, and a calibration output unit `High Pressure` that follows it
[help: pclink_version_information]. Check whether bar or kPa is shown.

## 9. Flaws to look for

| Finding | Why |
| --- | --- |
| `Injector Duty Cycle` near 50% in DI | Hardware limit, misfire above [help: di_pump_control_tuning] |
| `DI Fuel Pump Flow Percentage` at 100% and pressure falling | Pump at its limit, low pressure supply weak, or centreline wrong |
| Flow percentage high at light load, pressure correct | Calibration table or lobe centreline off; PI covers it |
| Pressure swings at constant speed, once per few cycles | Gains too high, or wrong dead time |
| Rail pressure above target after lift-off | Normal until fuel is injected; raise `Fault Blanking Time` if 119 follows |
| Fault 118 on throttle steps | Feed forward missing, low pressure supply drops |
| Lambda error that follows `DI Fuel Pressure Target Error` | Pressure correction or DI flow data wrong |
| Lambda step between DI and port share | Flow of one stage wrong; the split is by mass |
| Fault value 122 left at 90 to 100 | Does not warn before the 50% limit |
| GT86 plug-in set to `Inversed with pull-up` | Signal inverted twice [help: gt86_known_issues] |

## 10. Not documented

- The pressure law for DI injector flow and whether cylinder pressure is considered. It is likely that only rail
  pressure counts.
- Reaction of the pump control to a failed DI pressure sensor, beyond using the input's `Error Value`
  [help: analog_pin_settings].
- Split or multiple injections per cycle: no setting is described.
- Gains, margins and decay rate of the working examples. The sample maps for these vehicles hold them; read them
  in PCLink.

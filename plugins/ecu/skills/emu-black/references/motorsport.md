# EMU Black: Sport strategies, rolling start, pit limiter, shift light, trans-brake

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Scope and priority between strategies
- Rolling start
- Pit limiter
- Shift light
- Trans-brake
- Log channels and state lists (rolling start, pit limiter, trans-brake, rev limiter)
- V2 and Classic differences
- Flaws to look for

Launch control and ALS (anti-lag): [motorsport-als-launch.md](motorsport-als-launch.md). Gear shift, flat shift, paddle shift, rev matching,
differential: [gearbox.md](gearbox.md). Switch names in every "Activation input": [inputs-switches.md](inputs-switches.md).

## Scope and priority between strategies

- Menu: top-level item `Sport` with Flat shift, Rev matching, Shift light, Trans-brake (paramblocks) and groups ALS, Diff control, Gear shifts, Launch ctrl., Paddle shift, Pit limiter, Rolling start [menu: Sport].
- Values are raw definition values: displayed = raw / divider; `min`/`max` apply to raw values [def: ralRestoreIgnRate]. Project tables are hex words [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Rev limiter link: launch control and rolling start keep their target RPM through the rev limiter mechanism and replace its parameters while active [help: Ignition#Revlimiters].
- DBW target priority, highest first: Override, Rev limiters, Gear cut, CAN control, Rev matching, DSG blip, Overrun, Launch control, ALS, Cruise control, Rolling launch control, Flat shift, Idle, Idle blend, Target table.
  Pit limiter is not in that list although `Pit limiter` is a DBW target source (12) [help: DBW; help: Functions]. Priority against pit limiter is therefore not documented.
- DBW target source values: Launch control 6, Pit limiter 12, ALS 13, Rolling start 14 [help: Functions].
- Cut sources (bitfields for fuel cut and spark cut): LC 4, Rev limiter 8, Flat shift 16, Pit limiter 32, ALS 64, Rolling start 128, Gear shift 256 [help: Functions].
- Ignition correction flags (yes/no log channels): `I.LC correction`, `I.Rolling LC correction`, `I.ALS correction`, `I.Pit limit correction`
  [logdef: ignLCCorr, ignRLCCorr, ignALSCorr, ignPitLimitCorr].
- Switch lists: all Activation inputs below use paramlist `switches` (None 0, Always active 255, Switch 1-3 (1-3), User switch 1-8 (4-11), Fn 1-12 (20-31), CAN switch 1-20 (50-69)
  and inverted (70-89), MUX switch 1-3 (40-42), Latching switch 1-4 A-D (90-105), BT switch 1-8 (120-127), Brake pedal 251, Clutch pedal 252,
  Rx switch 253) [enum: switches]. A definition `max` below the highest option is common and does not limit the drop-down.
  Rotary selectors use `rotarySwitches`: Not assigned 0, Rotary switch 1-5, CAN 1-4 (10-13), BT 1-4 (20-23) [enum: rotarySwitches].

## Rolling start

Equivalent of launch control while the car moves: when activated the current engine RPM is read and held (rev limiter mechanism), so you can hold speed with the pedal down and build boost.
On deactivation ignition advance is restored gradually and the cut ends, so torque returns smoothly [help: Sport#Rollingstart; help: Ignition#Revlimiters].
The held RPM is the engine RPM at activation; the Rolling start menu has no target RPM setting in 3.061 [menu: Sport/Rolling start/Parameters].

### Parameters (menu Sport/Rolling start/Parameters)

| Display name | Variable | Unit, range | Default | Meaning |
| --- | --- | --- | --- | --- |
| Activation input | ralInput | switches | 0 None | switch that activates; None keeps it off (there is no enable checkbox) |
| Min VSS | ralMinVSS | km/h, 0..250 | 20 | minimum speed to activate |
| Min CLT | ralMinCLT | C, 30..250 | 70 | minimum coolant temperature |
| Max EGT | ralMaxEGT | C, 500..1100 | 950 | above: cannot activate, active strategy is interrupted |
| Override DBW | ralOverrideDBW | bool | 0 | throttle from table DBW target versus VSS |
| Override boost target | ralOverrideBoost | bool | 0 | boost target from table Boost target versus VSS |
| Cut type | ralCutType | alsCutType: Spark cut 0, Fuel cut 1 | 0 | torque reduction method |
| Exit ign. angle restore rate | ralRestoreIgnRate | divider 2, deg per rev, raw 1..100 | 10 (5.0) | restore speed of the advance at the end |

[def: ralInput, ralMinVSS, ralMinCLT, ralMaxEGT, ralOverrideDBW, ralOverrideBoost, ralCutType, ralRestoreIgnRate; menu: Sport/Rolling start/Parameters; enum: alsCutType;
help: Sport#Rollingstart/Parameters]. The Audi map holds all defaults [maps: AUDIA3_R32_BUB_FW_3_057_V1].

### Tables (menu Sport/Rolling start), X = VSS

Bins `ralVSSBins`: 32, 48, 64, 80, 96, 112 km/h (raw hex 20 30 40 50 60 70), range 0..250 [def: ralVSSBins]. Six cells each.

| Table | Variable | Unit, range | Default (Audi map equal) |
| --- | --- | --- | --- |
| Boost target | ralBoostTarget (desc "Boost target correction") | kPa g, 0..250 | 30, 35, 40, 45, 50, 55 |
| DBW target | ralDBWTarget | %, 0..100 | 20 each |
| Fuel correction | ralFuelCorr | %, -50..120 | 10 each |
| Ignition correction | ralIgnitionCorr | divider 2, deg, raw -120..0 | raw -40 (-20 deg) each |

[def: ralBoostTarget, ralDBWTarget, ralFuelCorr, ralIgnitionCorr; maps: AUDIA3_R32_BUB_FW_3_057_V1; help: Sport#Rollingstart/Boosttarget, Sport#Rollingstart/DBWtarget, Sport#Rollingstart/Fuelcorrection, Sport#Rollingstart/Ignitioncorrection].
Boost target and DBW target act only when their Override option is on [help: Sport#Rollingstart/Parameters]. The ignition table is a correction, zero or negative (retard) [def: ralIgnitionCorr].
Boost target replaces the boost control target while active: see [boost.md](boost.md).

### State machine

Inactive (input not defined or switch off) -> Conditions not met (switch on but CLT, VSS or EGT block) -> Active -> Exit (advance restored) [help: Sport#Rollingstart; enum: ralState].
Rev limiter target source value 10 "Rolling start", active rev limiter value 5 [help: Functions; enum: revLimiterSource, activeRevLimiter].

## Pit limiter

Holds vehicle speed to a target in the pit lane by cutting ignition events or injections, and optionally limiting the throttle [help: Sport#Pitlimiter].

### Parameters (menu Sport/Pit limiter/Parameters)

| Display name | Variable | Unit, range | Default |
| --- | --- | --- | --- |
| Enabled | pitLimitEnabled | bool | 0 |
| Activation input | pitLimitInput | switches | 0 None |
| Target speed selector input | pitLimitRotaryInput | rotarySwitches | 0 Not assigned |
| Rotary pos 0 disable limiter | pitLimitRotary0DisableLimiter | bool | 0 |
| Min speed | pitLimitMinSpeed | km/h, 10..500 | 70 |
| Max speed | pitLimitMaxSpeed | km/h, 10..500 | 140 |
| Ignition angle | pitLimitIgnition | divider 2, deg BTDC, raw -50..50 | 10 (5 deg) |
| Cut type | pitLimitTorqueReductionMode | torqueReductionMode: Spark 0, Fuel 1 | 0 |
| Cut restore rate | pitLimitRestoreRate | % per rev, 1..100 | 10 |
| Override DBW | pitLimiterOverrideDBW | bool | 0 |

[def: pitLimitEnabled, pitLimitInput, pitLimitRotaryInput, pitLimitRotary0DisableLimiter, pitLimitMinSpeed, pitLimitMaxSpeed, pitLimitIgnition, pitLimitTorqueReductionMode,
pitLimitRestoreRate, pitLimiterOverrideDBW; menu: Sport/Pit limiter/Parameters; enum: torqueReductionMode]. Without Enabled the other parameters are greyed [menu: Sport/Pit limiter/Parameters].
- Min speed and Max speed: the speed window in which the strategy can be activated [help: Sport#Pitlimiter/Parameters].
- Ignition angle: advance while the strategy is active [help: Sport#Pitlimiter/Parameters].
- Cut restore rate: after deactivation the cut percent falls to 0 at this rate, which limits the torque jump [help: Sport#Pitlimiter/Parameters].
- Override DBW: with an electronic throttle the throttle is limited to the DBW limit table value while active, as a first torque limit [help: Sport#Pitlimiter/Parameters].
- Rotary pos 0: set Activation input to Always active and enable this option; rotary position 0 then switches the limiter off [help: Sport#Pitlimiter/Parameters].
- Selector Not assigned: the target is cell 0 of the Speed target table; likewise DBW limit [help: Sport#Pitlimiter/Pitlimiterspeedtarget, Sport#Pitlimiter/PitlimiterDBWlimit].

### Tables (menu Sport/Pit limiter)

| Table | Variable | Axis | Cells | Default | Unit, range |
| --- | --- | --- | --- | --- | --- |
| Speed target | pitLimiterSpeedTarget | X = rotary position 0..9 (tcAdjustBins) | 10 | 30, 35, 40, 45, 50, 55, 60, 65, 70, 75 | km/h, 20..200 |
| DBW limit | pitLimiterDBWLimit | X = rotary position | 10 | 15, 16 ... 24 | %, 1..100 |
| Cylinder cut | pitLimitTorqReduction | X = Pit limiter error (pitLimitError) | 8 | 5, 22, 38, 54, 67, 80, 92, 100 | %, 0..100 |

[def: pitLimiterSpeedTarget, pitLimiterDBWLimit, pitLimitTorqReduction, pitLimitError, tcAdjustBins; menu: Sport/Pit limiter]. Error bins: -10, -8, -6, -4, -2, 0, 2, 4 km/h (signed hex in the definition) [def: pitLimitError].
The Cylinder cut table gives the cut percent from the error between target and actual speed; its shape sets how smooth the regulation is [help: Sport#Pitlimiter/Pitlimitercut].
The sign of the error is not documented; the cut rising toward +4 suggests positive = actual above target [assumed]; a log of `Pit limiter cut` against speed settles it.
Audi map: Speed target as default; DBW limit 20, 20, 20, 20, 20, 20, 21, 22, 23, 24 %; cut table default; Pit limiter disabled [maps: AUDIA3_R32_BUB_FW_3_057_V1].
The tcAdjustBins axis is shared with traction control rotary positions; the log channel `TC user rotary pos` is that position [logdef: tcAdjPos].

## Shift light

Visual shift indicator on an output; one RPM threshold per gear. Allow for the RPM rise per gear and set the lead time accordingly [help: Sport#Shiftlight].

| Display name | Variable | Unit, range | Default |
| --- | --- | --- | --- |
| Output | shiftLightOutput | paramlist auxOutputsCanDash (None, Aux 1-6, Injector 1-6, HBRIDGE 1 A/B, 2 A/B, CAN-Bus 99) | 0 None |
| Invert output | shiftLightInvertOutput | bool | 0 |
| Hysteresis | shiftLightHysteresis | rpm, 10..1000 | 100 |
| Gear 1 shift RPM ... Gear 6 shift RPM | shiftLightGear1RPM ... shiftLightGear6RPM | rpm, 1000..20000 | 6000 each |

[def: shiftLightOutput, shiftLightInvertOutput, shiftLightHysteresis, shiftLightGear1RPM, shiftLightGear6RPM; enum: auxOutputsCanDash; menu: Sport/Shift light].
The light turns on when RPM exceeds the value for the current gear and off when RPM falls by Hysteresis below it [help: Sport#Shiftlight]. With Output None the other parameters are greyed [menu: Sport/Shift light].
A non-12 V LED needs a series resistor; the help gives about 470 ohm for 5 V and about 1 kohm for 12 V, as approximate values [help: Sport#Shiftlight].
The gear is the ECU's current gear channel [assumed]. Behaviour in neutral or with unknown gear is not documented; test by logging `Shift light` with the gear channel [logdef: shiftLightOn].
The Audi map keeps all defaults (Output None) [maps: AUDIA3_R32_BUB_FW_3_057_V1]. CAN-Bus output: the V2 help says to use it for dashboards that support the shift light flag [help2: sport_Shiftlight.html].

## Trans-brake

Drag-racing strategy that locks the transmission (first gear and reverse engaged) with a solenoid, held at 100 % duty; bump stages forward with a short release, creep rolls the car with PWM
[help: Sport#Trans_brake]. New in V3 [pdf: migration p14].

| Display name | Variable | Unit, range | Default |
| --- | --- | --- | --- |
| Activation input | tBrakeActivationSwitch | switches | 0 None |
| Trans-brake output | tBrakeOutput | auxOutputsIgnitionCanDash (Aux, Injector, H-bridge, Ignition outputs, CAN-Bus) | 0 None |
| Bump button | tBrakeBumpbutton | switches | 0 |
| Bump time | tBrakeBumptime | divider 100, s, raw 5..200 | 20 (0.20 s) |
| Creep button | tBrakeCreepbutton | switches | 0 |
| Creep frequency | tBrakeCreepFrequency | Hz, 10..30 | 20 |
| Creep DC | tBrakeCreepDC | %, 10..100 | 50 |

[def: tBrakeActivationSwitch, tBrakeOutput, tBrakeBumpbutton, tBrakeBumptime, tBrakeCreepbutton, tBrakeCreepFrequency, tBrakeCreepDC; menu: Sport/Trans-brake; enum: auxOutputsIgnitionCanDash].
- Activation input: while active the solenoid output is engaged; pressing Bump button turns the solenoid off for Bump time; Creep button pulses it with the creep PWM [help: Sport#Trans_brake].
- Wiring in the help: buttons switch the analog inputs (Analog 1, 5, 6 in the picture) to ground; the output (Aux 3 in the picture) feeds a solid-state relay input with a 10 kohm pull-up to switched 12 V; the relay load drives the solenoid
  [help: Sport#Trans_brake] (picture `transBrakeWiring.png`). The EMU output then presumably pulls the relay input low to switch it [assumed].
- The drag race timer trigger can start from the transbrake release [help: Timers].
- The Audi map keeps defaults, all inputs None [maps: AUDIA3_R32_BUB_FW_3_057_V1]. No interaction with launch control is documented; the Nitrous help links LC and prestage to nitrous only.

## Log channels and state lists (rolling start, pit limiter, trans-brake, rev limiter)

| Channel (userName) | Symbol | Values or unit |
| --- | --- | --- |
| Rolling start state | ralState | list ralState: Inactive 0, Conditions not met 1, Active 2, Exit 3 |
| Rolling start target | ralTarget | rpm, word |
| Rolling start ign. correction | ralIgnition | divider 2, deg, signed |
| Rolling start fuel corr. | ralFuelCorr | %, signed |
| Pit limiter state | pitLimiterActive | list outputState: Inactive 0, Active 1 |
| Pit limiter speed target | pitLimitSpeedTarget | km/h |
| Pit limiter cut | pitLimiterTorqueReduction | % |
| Trans-brake state | transBrakeState | list transBrakeState: Inactive 0, Active 1 (100 % DC), Active bump 2, Active creep 3 |
| Shift light | shiftLightOn | yes/no |
| Rev. limiter target | revLimiterTarget | RPM |
| Rev. limiter target source | revLimiterTargetSource | None 0, CLT 1, IAT 2, Oil temp 3, Custom 4, Ethanol content 5, User function 6, CAN BUS 7, Fuel pressure prot. 8, Launch control 9, Rolling start 10 |
| Active rev. limiter | activeRevLimiter | None 0, Limiter 1, Limiter 2, RPM fuel cut 3, Launch control 4, Rolling start 5 |

[logdef: ralState, ralTarget, ralIgnition, ralFuelCorr, pitLimiterActive, pitLimitSpeedTarget, pitLimiterTorqueReduction, transBrakeState, shiftLightOn, revLimiterTarget, revLimiterTargetSource,
activeRevLimiter; enum: ralState, outputState, transBrakeState, revLimiterSource, activeRevLimiter; help: Sport#Rollingstart/logGroup_Rollingstart, Sport#Pitlimiter/logGroup_Pitlimiter, Ignition#Revlimiters/logGroup_Revlimiters].
Log groups: `Rolling start`, `Pit limiter` (adds Vehicle Speed), `Rev limiters` (adds RPM, CAN rev limit target, spark cut percent, fcProbability, TPS), `Trans-brake` [logdef: Rolling start, Pit limiter, Rev limiters, Trans-brake].
`ralState` carries unit kPa in the log definition, a vendor leftover [logdef: ralState].
Status line: RAL "Rolling anti lag strategy active"; `Gear cut`, `Fuel Cut`, `Spark Cut` markers are separate [pdf: guide3 p18]. CAN flags `PIT LIMITER` and `ALS` and `LC`: see [can-stream.md](can-stream.md).

## V2 and Classic differences

- Shift light: V2 has the same nine settings, same defaults and ranges (Gear 1-6, hysteresis 100) [def2: shiftLightOutput, shiftLightHysteresis, shiftLightGear1RPM]. Classic defines `shiftLightNoGearRPM` (default 6000; not in its Shift light menu)
  and caps gear RPM at 12000 [def1: shiftLightNoGearRPM, shiftLightGear1RPM; menu1: Sport/Shift light]. Log `Shift Light On` exists in both [logdef2: shiftLightOn; logdef1: shiftLightOn].
- Pit limiter: no rotary-selected target table. V2 has `Speed limit 1` (90) and `Speed limit 2` (80) chosen by `Switch speed limit input`; Classic has one `Speed limit` (90) [menu2: Sport/Pit limiter/Parameters; def2: pitSpeedLimit, pitSpeedLimit2, pitLimitSwitchInput; def1: pitSpeedLimit].
  Both have `Speed limit active` (70, minimum speed) and `Speed max to activate` (140), `Igntion angle` (sic), `Decay rate` (pitLimitDecay, % per second, default 100), `Torque reduction` with Ignition 0, Fuel 1, Fuel and Ignition 2, `ETC pos. limit` (one value, default 100) and the same 8-cell torque reduction table over speed error
  [def2: pitLimitSpeedActive, pitLimitMaxSpeed, pitLimitDecay, pitLimitETCMaxOpen, pitLimitTorqReduction; enum2: torqueReductionMode; def1: pitLimitTorqReduction]. V3 restore rate is per revolution, V2 and Classic per second.
  Activation input list differs (`analogInputsAll`) [def2: pitLimitInput]. Log: `Pit limiter active` yes/no and `Pit Limiter torque reduction` [logdef2: pitLimiterActive, pitLimiterTorqueReduction; logdef1: pitLimiterActive].
- Rolling start: V2 menu `Sport/Rolling start`, Classic `Rolling antilag`, with `Enabled`, `Activation input`, `Minimal VSS` (20), `Boost target` (200 kPa, 90..600), `Boost control kP` (10), `Spark cut kP` (50), `Max. spark cut %` (80), `Max. ign. retard` (80, divider 2) and `Ign. restore rate`
  [menu2: Sport/Rolling start; menu1: Sport/Rolling antilag; def2: ralEnable, ralBoostTarget, ralP, ralsckP, ralMaxSC, ralMaxRetard]. These are controller gains with a single boost target, not VSS tables. Both also define `ralI` (divider 4, default 1), Classic also `ralRevlimitRange` (100 RPM); none of these is in the menu [def2: ralI; def1: ralI, ralRevlimitRange].
  The V3 help for rolling start still lists these old names (`ralEnable`, `ralP`, `ralsckP`, `ralMaxSC`, `ralMaxRetard`, `rlcRestoreIgnRate`) in its
  overview block [help: Sport#Rollingstart]; none is in `version3_061.xml`, last defined in `version3_022.xml`. V2 log: `Rolling start active`, `Rolling start target`, `Rolling start ign. retard`; no state list [logdef2: ralActive, ralTarget, ralIgnition].
- Trans-brake: no `tBrake*` symbol in `version2_175.xml` or `version1_227.xml`.
- Launch control and ALS: see [motorsport-als-launch.md](motorsport-als-launch.md).

## Flaws to look for

- Pit limiter Min speed (default 70 km/h) above the speed at which the driver presses the button: activation needs speed between Min speed and Max speed,
  so a press below 70 km/h does nothing. Whether it stays active after falling below Min speed is not documented [def: pitLimitMinSpeed; help: Sport#Pitlimiter/Parameters].
- Pit limiter Enabled on but Activation input None: never active; with a rotary selector, cell 0 is used only if the selector is Not assigned [def: pitLimitEnabled, pitLimitInput].
- Cylinder cut table not reaching 100 % at positive error (default reaches 100 at +4 km/h) or lower than needed at 0 error (default 80 %): speed drifts above target [def: pitLimitTorqReduction].
- Rolling start Override DBW or Override boost target set but the tables still at defaults (20 % throttle, 30 to 55 kPa g): the car is throttled and boost-limited by default values [def: ralDBWTarget, ralBoostTarget].
- Rolling start with Activation input None never leaves Inactive; with a switch on, state 1 (Conditions not met) means CLT below Min CLT (70), speed below Min VSS (20) or EGT above Max EGT [def: ralInput, ralMinVSS, ralMinCLT; help: Sport#Rollingstart].
- Shift light left at 6000 in every gear with Output None: nothing happens; check `Shift light` channel [def: shiftLightGear1RPM; maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Trans-brake Output None while a Bump or Creep button is set: the buttons do nothing [def: tBrakeOutput]. Bump time raw 20 is 0.20 s [def: tBrakeBumptime].
- `Rev. limiter target source` = Rolling start (10) while RPM is held lower than the driver expects: rolling start is active and its held RPM replaces the rev limiter
  target [help: Ignition#Revlimiters; enum: revLimiterSource].

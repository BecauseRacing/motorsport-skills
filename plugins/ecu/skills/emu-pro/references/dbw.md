# EMU PRO: drive-by-wire (DBW)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Throttle drivers: internal H-bridges, S65 CAN, external Dual H-Bridge
- 2. Pedal sensor (APS)
- 3. Throttle position sensors (TPS1, TPS2)
- 4. APS Tuner
- 5. DBW Tuner
- 6. BMW S65 individual throttles
- 7. DBW target calculation
- 8. Throttle position controller
- 9. Safety, error flags and limp behaviour
- 10. Channels to watch
- 11. Flaws to look for

Idle use of the throttle: [idle.md](idle.md). Limits from launch, pit, speed limiter and traction:
[motorsport.md](motorsport.md). Pins: [pinouts.md](pinouts.md). The Dual H-Bridge module itself:
[shared-can-modules.md](shared-can-modules.md).

Raw versus displayed: displayed = raw / `divider`. Voltages use divider 819 (raw 4095 = 5.0 V). Defaults
below are displayed values. Array ids: the definition has `dbw/throttles` (2 items) and `sensors/tps`
(2 items); help ids use `throttles0`, `tps0`; projects and channels use `throttles1`, `tps1` for throttle 1
[def: dbw/throttles] [help: dbw#throttles0] [maps: BMW B48B20A].

## 1. Throttle drivers: internal H-bridges, S65 CAN, external Dual H-Bridge

- Two fully independent throttles are supported [help: dbw#dbw] [pdf: manual p5]. `DBW / Throttle # /
  Setup / Output` [enum: eDbwOutputIdx], which extends `eHbridgeOutputIdx`:

| Value | Option | Notes |
| --- | --- | --- |
| 0 | None | |
| 51 to 53 | H-bridge 1 to 3 | internal, pins H-bridge nA and nB |
| 54 | H-bridge 4 | PRO-16 only; shares pins with Ignition 11 and 12 |
| 101 | BMW S65 CAN | OEM S65 ITB controller, section 6 |
| 102 | ECUMASTER Dual H-Bridge CAN | external module over CAN |

  [enum: eHbridgeOutputIdx] [help: dbw#throttles0/output] [pdf: pinout16 p3].
- PRO-8 has 6 H-bridge pins (3 bridges), PRO-16 8 pins (4 bridges). Each: max PWM 8000 Hz, max constant
  current 7 A, short, overcurrent and overtemperature protection, configurable current limit [pdf: pinout8 p3]
  [pdf: pinout16 p3].
- Current limit is set per bridge in `resources/hbridges/currentLimit` [enum: eHbridgeMaxCurrent]: 0 = 1.5A,
  1 = 4.0A, 2 = 6.6A (default), 3 = 8.6A [def: resources/hbridges/currentLimit]. If the current stays over the limit for
  more than 11 µs, the low-side output is switched high, so both bridge outputs are high; it reconnects to ground
  once the current is below the limit and 100 µs have passed since that switch. The limit works
  only in full bridge use [help: resources#hbridges0/currentLimit]. Before 115.0 the limit was always 6.6A
  [pdf: changelog p26]. Base maps hold 8.6A on the throttle bridge (H-bridge 1) in B48, LT1, LT4 and Mini,
  6.6A in B58TU [maps: BMW B48B20A, BMW B58TU, LT1_Base_v1.3, Mini R56 N14].
- Output frequency `dbw/throttles/frequency`: 0 to 8000 Hz, default 2000, shown only for internal bridges;
  set it to the OEM value before the DBW Tuner [def: dbw/throttles/frequency] [help: dbw#throttles0/frequency].
  All base maps that drive the throttle from an internal bridge use 2000 Hz [maps: BMW B48B20A, LT1_Base_v1.3].
- Bridge state channel `resources/hbridges/state` [enum: eHbridgeErrors]: Write error, Wrong chip ID, Current
  limit, Current reduction, Overtemperature, Outputs disabled, Short to battery OUTA, Short to ground OUTA, Short
  to battery OUTB, Short to ground OUTB, Short across load, Undervoltage, Open load (hbridge), Open load OUTA,
  Open load OUTB (bits 0 to 14).

**H-bridge budget.** The same bridges serve other functions: a bipolar idle stepper takes two
([idle.md](idle.md)), a high side dual solenoid VANOS cam takes one per cam ([vvt.md](vvt.md)), an electronic
wastegate one or two ([boost.md](boost.md)) [def: idle/airFlow/actuator/stepperWindingAOut]
[def: vvt/timing/intakeCam/solenoid/hbridgeOutput] [def: boost/actuator/ewg/syncedOutput]. The S54 base map
puts both VANOS cams on H-bridge 1 and 2, keeps H-bridge 3 in an (inactive) idle double PWM setting, and drives
the throttle through the external module (output 102) [maps: BMW S54B32]. The map does not state why.

**ECUMASTER Dual H-Bridge CAN** (output 102), settings in `DBW / Throttle # / Setup / Dual H-Bridge`
[def: dbw/throttles/dualHBridgeCanId], as follows:

| Setting (id) | Options / range | Default |
| --- | --- | --- |
| CAN channel (`dualHBridgeCanChannelId`) | CAN 1, CAN 2 [enum: eCanBus] | CAN 1 |
| CAN Input ID (`dualHBridgeCanInputId`) | 0x40 to 0x7DF | 0x773 (raw 1907) |
| CAN ID (`dualHBridgeCanId`) | 0x40 to 0x7DF | 0x770 (raw 1904) |
| DIR/PWM word index (`dirPwmWordIdx`) | Word W1, Word W2 [enum: eDualHBridgeWordIdx] | W1 |
| H-Bridge number (`dualHBridgeNumber`) | H-Bridge 1, H-Bridge 2 [enum: eDualBridgeNumber] | H-Bridge 1 |
| H-Bridge state (channel) | Out A fault, Out B fault, Overcurrent error, Overtemperature error, Communication error, Configuration error [enum: eDualHBridgeState] | |

- The help describes these only as "a variable" [help: dbw#throttles0/dualHBridgeCanId]. From the module
  manual: EMU PRO sends a signed duty in word W1, -4095 to 4095 = -100 to 100%. The module default CAN Input
  ID is 0x774 and CAN ID 0x770; EMU PRO must be set to the same values. With CAN timeout 0.5 s and mode
  "Disable outputs", the motor stops and the spring returns the throttle if frames stop. Invert motor
  direction fixes a wrong direction [pdf: hbridge p29, p30]. Two throttles share one module and one frame:
  throttle 1 in W1 on H-Bridge 1, throttle 2 in W2 on H-Bridge 2; both bridges can be paired for one high
  current throttle with no EMU PRO change [pdf: hbridge p31, p32, p33]. Module rating: 10 A continuous, 30 A
  peak [pdf: hbridge p4].
- The EMU PRO default Input ID 0x773 differs from the module default 0x774. The S54 base map keeps 0x773 and
  0x770 on CAN 1 [maps: BMW S54B32], so the module must be set to 0x773 or the map changed to 0x774. With
  module CAN ID 0x770, 0x773 is the module's own CAN ID+3 stream frame; a matching input ID suppresses that
  frame [pdf: hbridge p26, p27].

## 2. Pedal sensor (APS)

`sensors/aps` [def: sensors/aps]. `Throttles type` (`throttlesType`): 0 Cable throttles, 1 DBW throttles
[enum: eThrottlesType]; the pedal signal settings are shown only for DBW throttles [def: sensors/aps/throttlesType].

- Main signal source [enum: eApsMainSource]: 0 None, 1 Analog input, 2 Digital input PWM, 3 Custom voltage
  channel, 4 Custom value channel. Check signal source [enum: eApsCheckSource]: 0 None, 1 Analog input,
  2 Digital input PWM. Custom channels take a CAN frame id and CAN channel; an error channel can mark the source
  bad [def: sensors/aps/mainCustomChannel].
- Main signal must rise and be linear [help: sensors#aps/Groupmainsignal]. Analog: Voltage for 0% position
  (default 0.20 V), Voltage for 100% position (4.80 V), Valid voltage min/max (0.10/4.90 V); outside the valid
  band the sensor is defective and the value is 0% [def: sensors/aps/main0PercVoltage]
  [help: sensors#aps/mainValidVoltageMin]. PWM: duty for 0%/100% (defaults 10%/90%) and a valid frequency
  window [def: sensors/aps/main0PercDC].
- Check signal: any characteristic, defined in `Expected voltage` (X = main signal value %); `Error
  tolerance` 2.5 to 100.0%, default 10.0%; the error is the difference between Expected voltage and measured
  voltage "including the potentiometer operating range" (exact formula not documented). Error above tolerance =
  defective, value 0% [help: sensors#aps/checkErrorTolerance, sensors#aps/checkError]
  [def: sensors/aps/checkErrorTolerance].
- If main or check fails, APS = 0% [help: sensors#aps]. Rate calculation interval 2 to 250 ms (default 50),
  channel Rate in %/s [def: sensors/aps/rateInterval].
- Diagnostics `sensors/aps/diagnostics` [enum: eApsDiagnostics]: -11 Error: CAN communication timeout, -10
  Error: error channel true, -9/-8 check signal frequency high/low, -7/-6 main signal frequency high/low,
  -5 Error: check signal error too high, -4/-3 check signal too high/low, -2/-1 main signal too high/low,
  0 Unused, 1 OK, 2 Initialization. Anything other than OK puts DBW into a safety state
  [help: sensors#aps/diagnostics]. Initialization lasts up to 2 s for custom CAN sources, then becomes the CAN
  timeout error [help: sensors#eApsDiagnostics].

## 3. Throttle position sensors (TPS1, TPS2)

`sensors/tps` (Throttle 1 position, Throttle 2 position) [def: sensors/tps].

- Main source [enum: eTpsMainSource]: 0 None, 1 Analog input, 2 BMW S65 CAN, 3 Voltage over SENT. Check source
  [enum: eTpsCheckSource]; 0 None, 1 Analog input, 2 Voltage over SENT.
- Same voltage defaults as APS (0.20/4.80 V, valid 0.10/4.90 V); Error tolerance 2.5 to 5000.0%, default
  10.0% [def: sensors/tps/checkErrorTolerance].
- Diagnostics [enum: eTpsDiagnostics]: -7 Error: SENT error, -6 Error: BMW S65 error, -5 to -1 as APS,
  0 Unused, 1 OK, 2 Initialization. SENT over CAN gets a 2 s initialization window so the GDI driver can start
  sending (222.0) [pdf: changelog p16].
- DBW Tuner calibration rules for TPS voltages: section 5.

## 4. APS Tuner

Tools / APS Tuner. Calibrates the pedal 0% and 100% voltages, assuming linear progression [pdf: howto-aps p2].

- Needs Throttles type = DBW throttles, and Main and Check inputs and voltage references set; with one sensor
  only, select the same input for Main and Check [pdf: howto-aps p2].
- Procedure: ignition on, engine off; Start with the pedal released; press fully; both signals must change by at
  least 0.1 V; the voltage 3 s after pressing is stored as 100%; Apply saves, Cancel discards. It waits forever
  if the signals do not change [pdf: howto-aps p4].
- Not set by the tuner: Rate calculation interval and Check signal Error tolerance [pdf: howto-aps p4].
- Errors: engine running aborts; main signal max above 4.900 V or min below 0.100 V fails; needs firmware 81.0
  or later [pdf: howto-aps p4, p5].

## 5. DBW Tuner

Tools / DBW Tuner. Calibrates TPS voltages and the H-bridge control parameters, including PID
[pdf: howto-dbw p2].

- Set first: Throttles type DBW; TPS Main and Check inputs and references (same input twice if one signal);
  `Output`; `Output frequency`; H-bridge current limit [pdf: howto-dbw p2, p3] [help: dbw#throttles0].
- Procedure (ignition on, engine off, about 1 to 2 minutes): bridge off to find the limp position; drive
  +100% and -100% to find the ends; reverse direction if needed so +100% opens; find the minimum duty that
  reaches 100%, then the duty hysteresis holding 100% (static friction above limp); the same for 0% (below
  limp); measure oscillation at mid range for PID gains; record voltage progression [pdf: howto-dbw p4].
- Rules: Main signal linear; Check may be nonlinear, but its 0% and 100% voltages must each be the min or max
  reachable; both signals must change by at least 1 V; 0% main at least 0.125 V; 100% main at most 4.9 V; main
  signal overall 0.125 to 4.75 V; target must be reached within ±0.5% in 1 s during the check
  [pdf: howto-dbw p5, p6, p7, p8].
- Sets: Invert motor direction, TPS limp position voltage, Spring force duty cycle base, friction bases, all six
  PID gains [help: dbw#throttles0/invertMotor, dbw#throttles0/tpsLimpVoltage, dbw#throttles0/springBaseDc,
  dbw#throttles0/kPAboveLimp]. Integrator reset threshold and the friction Correction table are reset to default
  and the calibration runs with those default values. Resets Disable when no RPM (set it again afterwards). Leaves alone: Deadband, Filter
  strength, Rate calculation interval [help: dbw#throttles0, dbw#throttles0/disableIfNoRPM,
  dbw#throttles0/integratorResetThreshold, dbw#throttles0/frictionCorrection] [pdf: howto-dbw p5].
  The help says Deadband "must be configured before running the DBW Tuner" [help: dbw#throttles0/deadband].
- With two throttles configured it offers throttle 2 after throttle 1 [pdf: howto-dbw p5]. Needs firmware
  83.0 or later [pdf: howto-dbw p9].
- Errors worth knowing: "Main signal inverted" (swap SGND and +5 V, or swap Main and Check inputs); "Not enough
  free table memory for Check signal Expected voltage"; spring errors ("did NOT reach back the limp position");
  "Could not reach DBW Target" (PID, throttle friction, or ITB blade sync); "resource is duplicated" (bridge used
  twice, see Tools / Assigned outputs) [pdf: howto-dbw p6, p7].
- Since client 222.0 the tuner supports a TPS with a falling (inverted) main signal and throttles whose limp
  position is 0% [pdf: changelog p16]; on 261.5 this newer entry applies. The how-to's rule that the main signal
  must rise, and its "Main signal inverted" error above, date from client 102.0 (2024) [pdf: howto-dbw p6]. The rising rule for the pedal (section 2) is separate [help: sensors#aps/Groupmainsignal].

## 6. BMW S65 individual throttles

- Throttle 1 and 2 Output = BMW S65 CAN; the OEM modules run their own position loop, so the tuner calibrates
  only TPS1 and TPS2 [pdf: howto-dbw p5, p12].
- Wiring: throttle 1 (cyl 1 to 4) module pin 4 to GND, throttle 2 (cyl 5 to 8) pin 4 to +12 V; both modules
  and the optional idle valve on EMU PRO CAN2 at 500 kbps; module pin 1 (clutch) to any auxiliary, injector or
  H-bridge output; TPS check signal (pin 6) to an analog input with 1M pulldown and 5V A or 5V B reference
  [pdf: howto-dbw p11, p14].
- Settings `dbw/bmwS65`: Use two clutch outputs, Clutch output, Clutch output 2 [def: dbw/bmwS65/clutchOutput].
  TPS Main signal source = BMW S65 CAN [pdf: howto-dbw p14]. The tuner asks for a power cycle of the throttle
  modules, and the limp position must be near 0.0% [pdf: howto-dbw p8, p15].
- Diagnostics `dbw/bmwS65/diagnostics` [enum: eDbwS65DBWDiagnosticFlags]: Throttle A/B no CAN communication,
  no movement at startup, general error; Throttle A,B enable line state; Idle throttle no CAN communication,
  general error (bits 0 to 8).
- S65 base map: both throttles on output 101, two clutch outputs on Auxiliary 7 and 8 [maps: BMW S65B40].

## 7. DBW target calculation

From the help schematic [help: dbw#target]:

1. Source (`dbw/target/source`) [enum: eDbwTargetSource]: 0 Accelerator translation, 1 Accelerator blend
   after idle, 2 Idle control, 3 Cranking idle air flow, 4 Anti-lag, 5 Cruise Control, 6 Overrun. When another
   strategy owns the target, the translation table is ignored [help: dbw#target/source].
2. Limits, lowest wins: RPM limiter, launch control, rolling launch control, max speed limiter, pit limiter.
3. Corrections, multiplied: traction control, gear shift (blip). Bits of `dbw/target/corrections`
   [enum: eDbwTargetCorrections]; 0 Launch control, 1 Max speed limiter, 2 Pit limiter, 3 Gear shift,
   4 External torque modify ("Not used"), 5 Traction control, 6 RPM limiter, 7 Rolling launch control.
4. Result = `dbw/target/unlimited`; then the rate limit gives `dbw/target` [help: dbw#target/unlimited].

- Accelerator translation `dbw/acceleratorTranslation`: % 0 to 100.0, X `sensors/aps`, default linear;
  values must increase [def: dbw/acceleratorTranslation] [help: dbw#acceleratorTranslation]. Base maps:
  linear from 3.0% at 0 pedal (B48), linear from 0 (B58TU), 2D with a Y axis of RPM (S54 from 3.0%, S65 from
  0, LT1/LT4 from 5.0%) [maps: BMW B48B20A, BMW B58TU, BMW S54B32, BMW S65B40, LT1_Base_v1.3].
- Rate max: separate Opening and Closing tables (261.1), %/s, X DBW target, Y RPM; Opening 10.0 to 5000.0,
  Closing 250.0 to 5000.0, default 800.0; a 0.3% hysteresis selects the table [def: dbw/target/rateMax]
  [help: dbw#target/rateMax, dbw#target/rateMaxClosing] [pdf: changelog p3]. Maps: 800.0 (most), 400.0 (S54),
  250.0 (LT1/LT4), all with X changed to `sensors/tps1` [maps: BMW S54B32, LT1_Base_v1.3, BMW B48B20A].
- Limit and correction tables, all in %: `engine/rpmLimiter/dbwTargetLimit` (X RPM limiter error),
  `sport/pitLimiter/dbwTargetLimit`, `vehicle/speedLimiter/dbwTargetLimit`, `sport/rollingLC/dbwTargetLimit`,
  `sport/launchControl/dbwTarget` (with optional PID); torque reduction `dbwCorrection` (negative %, traction and
  gearbox) [def: engine/rpmLimiter/dbwTargetLimit] [def: sport/launchControl/dbwTarget]
  [def: tractionCtrl/torqueReduction/dbwCorrection]. Details: [motorsport.md](motorsport.md),
  [traction.md](traction.md), [gearshift.md](gearshift.md).
- Rev match / blip: gearbox Blip method [enum: eBlipMethod] 0 None, 1 DBW throttle, 2 Cable blipper; Blip level
  sets the DBW target during a blip [help: drivetrain#gearbox/blipLevel]; `Blip level is DBW target min` (91.0)
  treats it as a minimum instead [def: drivetrain/gearbox/blipLevelIsDbwTargetMin] [pdf: changelog p47].
- Second throttle: both throttles follow the same `dbw/target` [help: dbw#target].

## 8. Throttle position controller

Per throttle; the duty `dbw/throttles/dc` (%DC, positive opens) is spring feed-forward + static friction term +
PID output, corrected for battery voltage [help: dbw#throttles0/dc].

| Item (id) | Unit, range | Default | Set by tuner |
| --- | --- | --- | --- |
| Invert motor direction (`invertMotor`) | on/off | off | yes |
| TPS limp position voltage (`tpsLimpVoltage`) | V | 5.0 (uncalibrated) | yes |
| Spring force duty cycle base (`springBaseDc`) | %DC -50 to 50, X target spring position | 0 | yes |
| Deadband (`deadband`) | %, 0 to 2.0 | 0.3 | no |
| Static friction: Above / Below limp position base | %DC, 0 to 50 | 0 | yes |
| Static friction Correction (`frictionCorrection`) | % 0 to 250, X absolute error | 0% at 0, 100% at 1.5% error | reset |
| PID gains above limp: P, I, D (`kPAboveLimp` ...) | unitless, 0 to 255.996 (divider 256) | 0 | yes |
| PID gains below limp: P, I, D | same | 0 | yes |
| Integrator reset threshold | %, 0 to 100.0 | 4.0 | reset |
| Derivative filter strength (`filterStrength`) | 0 to 7 | 1 | no |
| Disable when no RPM (`disableIfNoRPM`) | on/off | off | reset |

[def: dbw/throttles/springBaseDc] [def: dbw/throttles/kPAboveLimp] [def: dbw/throttles/integratorResetThreshold]

- Target spring position: -100 to 0% below limp, 0 to 100% above [help: dbw#throttles0/targetSpringPos].
  Gain sets switch at the limp position because the return spring makes the throttle asymmetric
  [help: dbw#throttles0/PID].
- Position error `posError` = TPS minus target: negative when the throttle is below target
  [help: dbw#throttles0/posError]. Inside Deadband the error counts as zero [help: dbw#throttles0/deadband].
  Above the integrator reset threshold the I term resets [help: dbw#throttles0/integratorResetThreshold].
- Filter: exponential average of D and error rate, weight 2^(strength-1) on the old value, 0 = no filter
  [help: dbw#throttles0/filterStrength].
- Battery correction scales duty to keep the same power as at 14 V [help: dbw#throttles0/dcBattCorrection].
- Disable when no RPM stops the motor at 0 rpm (heat, noise) [help: dbw#throttles0/disableIfNoRPM].
- Tuned base maps (throttle 1): limp voltage 0.78 V (B48), 0.31 V (S54), 1.60 V (LT1/LT4); P 2.96 / I 84.6 /
  D 0.07 (B48), P 2.89 / I 107.2 / D 0.05 (LT1); friction above/below 13.0/16.5%DC (B48)
  [maps: BMW B48B20A, BMW S54B32, LT1_Base_v1.3]. These are calibration results for one throttle body each.

## 9. Safety, error flags and limp behaviour

- `dbw/errorFlags` (Safety / State) [enum: eDbwErrorFlags]: 0 Accelerator position sensor error, 1 Throttle 1
  position sensor error, 2 Throttle 2 position sensor error, 3 DBW1 target keeping error, 4 DBW2 target keeping
  error, 5 DBW1 high opening while braking error, 6 DBW2 high opening while braking error, 7 Accelerator
  position sensor wrong configuration, 8 Accelerator position sensor initialization, 9 Throttle 1 position
  sensor initialization, 10 Throttle 2 position sensor initialization.
- `APS/TPS error behavior` (`apsTpsErrorBehaviour`) [enum: eApsTpsErrorSafetyBehaviour]: 0 Disable DBW and
  fuel cut (default), 1 Disable DBW [def: dbw/apsTpsErrorBehaviour]. All base maps keep 0 [maps: BMW B48B20A].
- Brake check (`disableBrakeCheck`, default off = check active): DBW target above 25% with the brake switch
  (`Switches / Vehicle / brakeActive`) on for more than 500 ms disables DBW and cuts fuel; cleared after 10 s
  without brake and with the target below the threshold [help: dbw#disableBrakeCheck]. B48, LT1, LT4 and
  Mini maps set `disableBrakeCheck` = 1 (check off) [maps: BMW B48B20A, LT1_Base_v1.3, Mini R56 N14].
- Target keeping: since 99.0 it triggers only when the target is lower than the throttle position (throttle
  more open than commanded) [pdf: changelog p40]; not raised when DBW is already disabled by another error (222.0)
  [pdf: changelog p16]. Its error size and time are not documented.
- Fuel cut source bit 4 "DBW safety check" shows a DBW-caused cut [enum: eFuelCutSource]. Check light source 7
  "Throttle", switchable by `engine/checkLightThrottle` (default on) [enum: eCheckLightSource]
  [def: engine/checkLightThrottle].
- What "Disable DBW" does to the bridge (off, so the spring sets the limp position, versus held) is not stated in
  the help; the Dual H-Bridge manual describes spring return when its outputs are disabled [pdf: hbridge p30].
  Test: unplug the APS with the engine off and watch `dbw/throttles1/dc` and TPS.

## 10. Channels to watch

`sensors/aps`, `sensors/aps/diagnostics`, `sensors/tps1`, `sensors/tps2`, their diagnostics and check errors,
`dbw/target`, `dbw/target/unlimited`, `dbw/target/source`, `dbw/target/corrections`, `dbw/target/rateMax`,
`dbw/errorFlags`, per throttle `dc`, `posError`, `posErrorRate`, `pidOutputValue` and the three PID terms,
`frictionDC`, `dcBattCorrection`, `targetSpringPos`, `resources/hbridges1/state` (or `dualHBridgeState`)
[def: dbw/throttles/posError] [def: dbw/target/unlimited].

## 11. Flaws to look for

- TPS limp position voltage still 5.0 V and PID gains 0: the DBW Tuner was never run (section 8).
- Disable when no RPM off after a tuner run, when the map had it on before (the tuner resets it).
- Check signal Error tolerance raised far above 10% to hide a mismatch (APS max 100.0%, TPS up to 5000.0%).
- Main and Check on the same input: no plausibility check at all (sections 2, 4).
- APS or TPS calibration voltages at or outside the valid window, or valid window opened to 0 to 5 V.
- Accelerator translation not monotonic, or with a high value at 0% pedal fighting idle (section 7).
- Rate max Opening above the throttle body's mechanical speed [help: dbw#target/rateMax].
- Brake check disabled with no other brake/throttle overlap protection.
- H-bridge current limit below the throttle's need: "Could not reach DBW Target", Current limit bit set.
- Same H-bridge assigned to DBW and to VVT, EWG or idle stepper ("resource is duplicated").
- External Dual H-Bridge with EMU PRO Input ID 0x773 and module 0x774: no motor drive (section 1).
- Both throttles calibrated but throttle 2 Output None, or one TPS Source None on a twin throttle engine.
- In a log: `posError` positive for long periods while `dc` is negative at its limit, or target keeping
  error bits set: mechanical drag, wrong direction, or gains from another throttle body.

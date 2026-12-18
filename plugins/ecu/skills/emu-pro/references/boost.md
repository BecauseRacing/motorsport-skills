# EMU PRO: boost control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Modes and what "control" means
- 2. Boost pressure: relative to what
- 3. Target: base, corrections, limits
- 4. Control: activation window, feed-forward, PID
- 5. Turbospeed target and turbospeed limiter
- 6. Actuators: solenoid, electronic wastegate, CO2 dome
- 7. Overboost protection (short)
- 8. Other air path sensors
- 9. Base map observations
- 10. Channels to watch
- 11. Flaws to look for

Launch, rolling launch and anti-lag boost targets: [motorsport.md](motorsport.md). Overboost cut in detail:
[protection.md](protection.md). Pressure sensor setup: [hardware.md](hardware.md). Pins: [pinouts.md](pinouts.md).

Raw versus displayed: displayed = raw / `divider`; divider 0.5 means raw x 2. Defaults below are displayed.
Pressure units: `kPa g` = gauge (above reference), `kPa` = absolute.

## 1. Modes and what "control" means

`boost/mode` [enum: eBoostMode]; 0 Disabled, 1 Solenoid, 3 Electronic wastegate, 4 CO2 dome pressure target.
Value 2 "Dual solenoids" and 5 "CO2 boost target" are commented out in the definition
[def: boost/mode]. CO2 dome mode came in 115.0 and was listed as experimental in the 116.2, 116.2.1, 212.0 and
214.0 notes [pdf: changelog p26, p25, p24, p23, p22]; no later changelog repeats or lifts the note.

- `boost/control` (%) is the actuator command. For a solenoid it is the percent of the range between duty
  min and duty max; for an electronic wastegate it is the desired wastegate position [help: boost#control].
- 100% control builds boost and 0% control reduces it: the states "Below pressure target margin - 100% control"
  and "Below pressure min - 100% control" force 100% "to build boost" [help: boost#state].
- CO2 dome mode does not use `boost/control`: it controls the wastegate dome pressure directly, and the
  boost target table then defines the dome pressure target [help: boost#mode]
  [def: boost/control].

State channel `boost/state` [enum: eBoostState] [help: boost#state]:

| Value | Text |
| --- | --- |
| -17 | Diagnostics EWG |
| -16 | CO2 dome pressure deadband - 0%DC |
| -15 / -14 / -13 | Above turbospeed max - 0% control / Below turbospeed min - 0%DC / Below turbospeed min - 100% control |
| -12 / -11 | Above / Below turbospeed target margin (0% / 100% control) |
| -10 | Turbospeed limiter active |
| -9 | Above pressure max - 0% control |
| -8 / -7 | Below pressure min - 0%DC / Below pressure min - 100% control |
| -6 / -5 | Above pressure target margin - 0% control / Below pressure target margin - 100% control |
| -4 / -3 | Below min RPM - 0%DC / Below min RPM - 0% control |
| -2 / -1 | Engine OFF - 0%DC / Engine OFF - 0% control |
| 0 | Disabled |
| 1 / 2 | Active - no PID, pressure based / turbospeed based |
| 3 / 4 | Active - PID, pressure based / turbospeed based |

The "0%DC" variants apply to the solenoid (duty 0 to keep the valve cool), the "control" variants to the
other modes [help: boost#control/pressure/minPressure].

## 2. Boost pressure: relative to what

- The strategy works on relative pressure: pressure above 100 kPa or above the baro sensor [help: boost#boost].
  All targets, margins and limits in this scope are `kPa g`, except the overboost `Manifold pressure limit`
  (absolute kPa, section 7) [def: boost/target/pressure/base] [def: boost/protectMAPLimit].
- `boost/pressure/reference` [enum: eBoostPressureReference]: 0 Standard pressure (MAP minus 100 kPa,
  default), 1 Baro sensor (MAP minus baro) [help: boost#pressure/reference] [def: boost/pressure/reference].
- `boost/pressure/type` channel [enum: eBoostPressureType]: 0 Manifold pressure over Baro, 1 Manifold pressure
  over 100kPa, 2 Pre-throttle pressure over Baro, 3 Pre-throttle pressure over 100kPa. With a turbospeed target
  the pre-throttle sensor is used if its diagnostics are OK, else MAP [help: boost#pressure/type].
- `boost/pressure/filterFreq` low-pass [enum: eHighFreqFilter]: 0 No filter, 1Hz, 5Hz, 10Hz (3, default),
  25Hz, 50Hz, 100Hz, 250Hz [def: boost/pressure/filterFreq].
- `boost/pressure/responseDelay`: 0 to 500 ms (divider 0.5), default 100 ms. The ECU extrapolates a line
  through the present pressure and the pressure one delay ago to the time now + delay; the result,
  `boost/pressure/predicted`, is the PID process variable. Larger, slower turbos need a longer delay
  [help: boost#pressure/responseDelay, boost#pressure/predicted] [def: boost/pressure/responseDelay].

## 3. Target: base, corrections, limits

Help schematic [help: boost#target]: source switch (base table, anti-lag, launch control, rolling launch),
times the corrections, then the minimum of the limits gives `boost/target/pressure` or `.../turbospeed`.

- `boost/target/baseType` [enum: eBoostTargetType]: 0 Manifold boost pressure (default), 1 Pre-throttle boost
  pressure, 2 Turbospeed [def: boost/target/baseType] [help: boost#target/baseType].
- Pressure base `boost/target/pressure/base`: 0 to 1000.0 kPa g, default 0, 11 x 11, X `sensors/tps1`,
  Y `engine/rpm` [def: boost/target/pressure/base]. Max raised to 10 bar in 116.2 [pdf: changelog p24].
- Source `boost/target/source` [enum: eBoostTargetSource]: 0 to 2 base table / launch / anti-lag on manifold
  pressure, 3 to 5 the same on pre-throttle pressure, 6 to 8 on turbospeed, 9 to 11 rolling launch (manifold,
  pre-throttle, turbospeed), 12 to 15 dome pressure (base, launch, anti-lag, rolling launch)
  [help: boost#target/source].
- Corrections `boost/target/corr*`, percent, -100 to +50% each [def: boost/target/corrClt]:

| Bit | Correction (id) | Default X |
| --- | --- | --- |
| 0 | Coolant temperature (`corrClt`) | `sensors/clt` |
| 1 | Ethanol content (`corrFlexFuel`) | `sensors/flexFuel/ethanolContent` |
| 2 | Gear (`corrGear`) | `sensors/gear` |
| 3 | Vehicle speed (`corrVss`) | `sensors/vehicleSpeed` |
| 4 | User (`corrCustom`) | none |
| 5 | Knock detection | from `knock/action/boostCorrection` |

  [enum: eBoostTargetCorrectionsSource] [help: boost#target/corrGear]. Axes may be changed. Knock: correction
  rate default -2.0 %/%, limit -30.0%, restore 5.0 %/rev, with no enable of its own: it acts whenever knock Action
  is enabled [def: knock/action/boostCorrRate] [def: knock/action]. Knock detection: [knock.md](knock.md).
- Limits, kPa g (or krpm for turbospeed), default 1000.0 kPa g (no limit): Coolant temperature, Intake air
  temperature, Oil temperature, Exhaust gas temperature (X `sensors/egtMax`), Custom. Bits 6 to 10 of the
  corrections source; bit 11 "Limit: CO2 bottle regulated pressure" in CO2 mode [def: boost/target/pressure/limitClt]
  [help: boost#target/pressure/Limits].
- Gear and speed targets: there is no per-gear target table; use the Gear or Vehicle speed percentage
  correction, or change the base table axes [def: boost/target/corrGear].

## 4. Control: activation window, feed-forward, PID

`boost/control/minEngineRPM`: default 1400 rpm [def: boost/control/minEngineRPM]. Its help says the solenoid
gets Duty cycle Min below it (default 10%) [help: boost#control/minEngineRPM], but state -4 "Below min RPM -
0%DC" says the duty is forced to 0% [help: boost#eBoostState]; which one the firmware applies is not documented.

Activation for pressure targets, `boost/control/pressure` [def: boost/control/pressure/minPressure]:

| Setting (id) | Range | Default | Behaviour |
| --- | --- | --- | --- |
| Min (`minPressure`) | 0 to 300.0 kPa g | 30.0 | below: solenoid 0%DC, other modes 100% control; set a bit below wastegate spring preload |
| Max (`maxPressure`) | 0 to 600.0 kPa g | 140.0 | above: 0% control |
| Margin below target (`marginBelowPressure`) | -500.0 to -10.0 | -30.0 | further below target: 100% control, PID reset |
| Margin above target (`marginAbovePressure`) | 10.0 to 500.0 | 30.0 | further above target: 0% control, PID reset |
| Hysteresis (`pressureHysteresis`) | 0 to 50.0 | 3.0 | on both margins |

[help: boost#control/pressure/minPressure, boost#control/pressure/maxPressure,
boost#control/pressure/marginBelowPressure, boost#control/pressure/marginAbovePressure]. The help calls Min
and Max "MAP sensor value", but the unit in the definition is kPa g.

- Feed-forward `boost/control/pressure/base`: 0 to 100.0%, default 0. Default axes X `sensors/tps1` (11),
  Y `engine/rpm` (8), Z `boost/target/pressure` (0, 100, 200 kPa g), so it is a 3D table by default
  [def: boost/control/pressure/base] [help: boost#control/pressure/base].
- PID `boost/control/pressure` (switch `pidEnable`, default off) adds to the base value to reach the target;
  process variable is the predicted pressure [help: boost#control/pressure/pidEnable,
  boost#control/pressure/Pidgroup] [def: boost/control/pressure/pidPGain]:

| Item | Unit, range | Default |
| --- | --- | --- |
| Proportional gain | % / kPa g, 0 to 655.35 | 0.40 |
| Integral gain | % / (kPa g * s), 0 to 655.35 | 4.00 |
| Derivative gain | % / (kPa g / s), 0 to 65.535 | 0.010 |
| Output min / max | %, -100.0 to 0 / 0 to 100.0 | -15.0 / 15.0 |
| Integral limit min / max | % | -10.0 / 10.0 |
| Integral rate of change max | %/s, 0 to 5000 | 1000 |
| Reset when out margin | on/off | off |

- Sign: the help does not define the error sign. With 100% control = more boost, a positive PID output must
  mean "target above pressure"; confirm in a log (`pidOutput` positive while pressure below target).
- Base source channel `boost/control/baseSource` [enum: eBoostControlBaseSource]: 0 Control pressure base
  table, 1 Control turbospeed base table, 2 Anti-lag control base table, 3 Diagnostics EWG, 4 Launch control
  control base table, 5 Rolling launch control [help: boost#control/baseSource].

## 5. Turbospeed target and turbospeed limiter

- Base type Turbospeed uses `boost/target/turbospeed/base` (krpm, 0 to 500.0, default 100.0) and the same
  corrections and krpm limits [def: boost/target/turbospeed/base] [help: boost#target/turbospeed/Limits].
- Control `boost/control/turbospeed`: activation Min/Max (krpm, defaults 30.0/150.0), margins (-10.0/+10.0
  krpm), hysteresis 3.0 krpm; a 3D base table (TPS1 x RPM x turbospeed target); its own PID with gains in % per
  krpm [def: boost/control/turbospeed/turbospeedMin] [def: boost/control/turbospeed/pidPGain].
- Turbospeed limiter `boost/control/turbospeedLimiter` (enable default on): Base table in krpm (default 500.0)
  and Range (0.5 to 25.0 krpm, default 10.0) produce `controlMax`, a cap on control; state -10 when active
  [def: boost/control/turbospeedLimiter/range] [enum: eBoostState]. The help gives no more detail.
- Sensors: `sensors/turboshaftSpeed` (2), channel `Turboshafts speed max` [def: sensors/turboshaftSpeed].

## 6. Actuators: solenoid, electronic wastegate, CO2 dome

**Solenoid** (`boost/actuator/solenoid`) [def: boost/actuator/solenoid/output]:
- Output [enum: ePwmOutputIdx]: auxiliary, injector or H-bridge B outputs. Invert output on/off. Frequency 10 to
  2000 Hz, default 20 [def: boost/actuator/solenoid/freq].
- Duty cycle Min 0 to 49.5%, default 10%; Max 50.5 to 100%, default 90% (divider 2). Duty = Min + control x
  (Max - Min) [def: boost/actuator/solenoid/dcMin] [help: boost#control].
- There is no 3-port / 4-port setting; plumbing sense is handled with Invert output and the base table.

**Electronic wastegate** (`boost/actuator/ewg`), added with built-in H-bridges in 98.0, return spring type
in 103.0 [pdf: changelog p41, p32] [def: boost/actuator/ewg/type]:
- Type [enum: eDCActuatorType]: 0 Without return spring, 1 With return spring. Only type 1 shows the
  feed-forward table `ewgBaseDc` (%DC -100 to 100, X `sensors/exhaustPressureAvg`, Y `boost/control`)
  [def: boost/actuator/ewg/ewgBaseDc].
- Output: H-bridge 1 to 4 (4 is PRO-16 only) [enum: eHbridgeOutputIdx]. Synced output (H-bridge 2 to 4) is available only when
  Output is H-bridge 1; pairing disables the current limit of both bridges [help: boost#actuator/ewg/output,
  boost#actuator/ewg/syncedOutput] [enum: eHbridgeSyncedOutputIdx].
- Position feedback: `sensors/wastegatePos` (%, analog, custom channel, vehicle CAN stream or SENT, with Min/Max
  position voltage and Fail safe value) [def: sensors/wastegatePos] [enum: eSensorSource].
- Frequency 10 to 8000 Hz (default 2000); Deadband 0.1 to 5.0% position error (default 0.5); duty Min -100 to
  -1%, Max 1 to 100%; Rate max 100 to 20000 %/s (default 2000) [def: boost/actuator/ewg/deadband]
  [def: boost/actuator/ewg/dcRateMax].
- Position PID: P % / % default 10.00, I % / (% * s) 5.00, D 0, Integral limit 75.0%
  [def: boost/actuator/ewg/pidPGain]. Help texts for these are placeholders.
- Diagnostics: Position target override (0 to 100%), state -17 [def: boost/actuator/ewg/diagPositionTargetOverrideEn].
  Both diagnostics override and duty 0 with the engine off came in 215.0 [pdf: changelog p21].
- External Dual H-Bridge alternative: mode Electronic wastegate with Actuator output None; a user number scales
  `boost/control` to 0 to 4096 and a CAN frame to 0x774 carries it in word W1 at 100 Hz; the module runs the
  position loop [pdf: hbridge p36, p37, p38].

**CO2 dome pressure target** (`boost/actuator/dualSolenoids`) [help: boost#actuator/dualSolenoids]:
- Pressure source output (valve from the CO2 bottle) and Vent output (to atmosphere), each with invert;
  frequency 10 to 2000 Hz, default 20. Only one valve works at a time; duty channel positive = source,
  negative = vent [help: boost#actuator/dualSolenoids/dc].
- Single solenoid min/max: duty below min does not open the valve; duty above max adds nothing
  [help: boost#actuator/dualSolenoids/dcMin, boost#actuator/dualSolenoids/dcMax].
- CO2 bottle regulated pressure (default 700 kPa g) caps the dome target [def: boost/actuator/dualSolenoids/co2BottleRegPressure]
  [enum: eBoostTargetCorrectionsSource].
- Dome PID: P 2.00 % / kPa g, I 4.00, D 0, deadband 2.5 kPa g (state -16 inside it), integral limit 100.0%
  [def: boost/actuator/dualSolenoids/pidPGain]. Output above zero raises dome pressure, below zero lowers it
  [help: boost#actuator/dualSolenoids/Co2domepidgroup]. A vent output fix came in 226.0 [pdf: changelog p13]. Sensor: `sensors/wastegateDomePress`.

## 7. Overboost protection (short)

Group `Overboost protection` in the boost scope, enable default on [def: boost/protectEnable]:
`Manifold pressure limit` absolute kPa (default 250.0), `Above pressure target limit` kPa g (default 50.0),
fuel cut Delay (default 200 ms) and Duration (default 200 ms), or soft cut over a Pressure range (default 20.0
kPa) [def: boost/protectMAPLimit] [help: boost#protectMAPLimit, boost#protectLimitRelative]. State channel
[enum: eOverboostProtectionState]. The limit is absolute while every other boost pressure is gauge. With mode 0
(Disabled) the group is hidden but stays enabled; whether it acts then is not documented [def: boost].
Full behaviour: [protection.md](protection.md).

MAP sensor range against these limits. The MAP value comes from the calibration table, pressure over voltage
[help: sensors#map/sensor/calibration]. What the ECU reads for a voltage past the table's last point (held at the
last value or extended) is not documented. Above `Valid voltage max` (default 4.900 V) the sensor counts as faulty
and the fail-safe pressure is used, default 100.0 kPa [help: sensors#map/sensor/validVoltageMax]
[help: sensors#map/sensor/failSafe] [def: struct ePressureSensorMAP]. Above that voltage MAP therefore drops to the
fail-safe value; with the default fail-safe value the limit cannot trip. Between the last calibration point and `Valid voltage max`: if the
value is held, a MAP log flat at the calibration's top pressure is a sensor or calibration limit, not a boost
plateau, and a `Manifold pressure limit` or a target (gauge + 100 kPa with Reference "Standard pressure") above that
pressure can never be reached [assumed: test by logging `sensors/map` with the input voltage above the last
calibration point]. `emupro_project.py check` warns on both (MAP Source "Sensor" only).

## 8. Other air path sensors

`boost.xml` has no blow-off, intercooler spray or water injection items. Related sensors exist:
`sensors/preThrottlePress`, `preIntercoolerAirTemp`, `postIntercoolerAirTemp`, `wastegatePos`, `wastegateTemp`,
`wastegateDomePress`, `turboshaftSpeed` [def: sensors/preIntercoolerAirTemp] [def: sensors/wastegateTemp].
A blow-off or spray output would be built with custom outputs.

## 9. Base map observations

| Map | Mode, output | Target | Control | Protection |
| --- | --- | --- | --- | --- |
| B48B20A | EWG on H-bridge 2, 1000 Hz, duty ±100% | manifold, up to 95.0 kPa g | base X = target pressure; PID on, P 0.40, I 0.75 | MAP 210.0 kPa, +30.0 kPa g |
| B58TU | EWG on H-bridge 3, 2000 Hz, duty ±90% | pre-throttle, up to 50.0 kPa g | base X = target pressure; PID on, P 0.80, I 1.00 | MAP 210.0, +25.0, soft cut |
| Mini R56 N14 | Solenoid, Auxiliary 8, 25 Hz | manifold, up to 95.0 kPa g; CLT and IAT limits | PID on, P 0.80, I 4.00 | MAP 220.0, +25.0 |
| LT4 | Solenoid, Auxiliary 11, 38 Hz | 80.0 kPa g flat | 1D base over `sensors/map`, PID off | MAP 200.0, +10.0 |
| S54, S65, Camaro LT1, Corvette LT1 | Disabled | | | on, group hidden: S65 400.0, +50.0; others 250.0, +50.0 |

[maps: BMW B48B20A, BMW B58TU, Mini R56 N14, LT4_Base_v1.3, BMW S54B32, BMW S65B40, Camaro Gen6 LT1 LT4,
Corvette C7 LT1 LT4]. All boosted maps use reference
Standard pressure [maps: BMW B58TU].

## 10. Channels to watch

`boost/state`, `boost/pressure`, `boost/pressure/predicted`, `boost/pressure/type`, `boost/target/pressure`
(or `turbospeed`), `boost/target/source`, `boost/target/corrSource`, `boost/control`, `boost/control/baseSource`,
`boost/control/pressure` with `pidOutput` and its terms, then `boost/actuator/solenoid/dc` or
`boost/actuator/ewg/dc` with `sensors/wastegatePos`, or `dualSolenoids/dc` with `sensors/wastegateDomePress`;
`boost/protectLimitState`, `sensors/map`, `sensors/baroPress`, `engine/rpm`, `sensors/tps1`
[def: boost/pressure/predicted] [def: boost/control/baseSource].

## 11. Flaws to look for

- Target table written in absolute kPa (values near 200 for "1 bar boost"): targets are kPa g (section 2).
- Overboost `Manifold pressure limit` written as gauge: it is absolute, so a 100 kPa limit trips at atmospheric
  pressure, before any boost; or written absolute but far above the real target (section 7).
- Reference Baro sensor selected without a working baro sensor.
- PID enabled with a zero or flat base table: the integral does all the work and hits its limit.
- Margins narrower than normal overshoot: control toggles between 0% and 100% (states -5/-6) and the PID
  resets each time (with Reset when out margin).
- Control Min pressure above wastegate spring pressure: the solenoid sits at 0%DC below Min, so boost may stop at
  spring pressure and regular control never activates (section 4).
- Response delay far from the turbo's real lag: overshoot (too short) or slow approach (too long).
- Solenoid Min and Max pushed together (Min up to 49.5%, Max down to 50.5%): almost no control authority.
- EWG Synced output used with a bridge also used by DBW or VVT; EWG with no `sensors/wastegatePos` source.
- Turbospeed base type without a working turboshaft sensor.
- Gear correction table with only gears 1 to 3 (default axis) on a 6-speed: gears 4 to 6 use the gear 3 value
  [assumed: tables hold the end value beyond the axis].
- CO2 bottle regulated pressure set above the real regulator pressure: target cannot be reached.
- In a log: `boost/pressure` above target with `boost/control` at 0% (wastegate cannot flow enough, or EWG
  stuck), or `pidOutput` pinned at Output max.

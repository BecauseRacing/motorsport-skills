# MaxxECU: motorsport functions

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Absolute value or retard or adder
- 2. Launch control
- 3. Rolling launch control
- 4. Time after launch, power management, ALPL
- 5. Anti-lag
- 6. Wheel speed and gear setup
- 7. Traction control
- 8. Shiftcut, downshift cut, throttle blip
- 9. Sequential and drag gearboxes, transbrake
- 10. Nitrous
- 11. Speed limiters
- 12. Setup order and interactions
- 13. Flaws to look for

MTune menu: Motorsport (anti-lag, downshift cut, launch, rolling launch, shiftcut, power
management, throttle blip, sequential transmission), Nitrous, Speed/Gear [help: settings-motorsport,
settings-nitrous, settings-wheel_transmission_speed]. Tune names below are in backticks;
"stage 2" and "stage 3" copies of a launch name end in " 2" and " 3". Channel IDs in [brackets]
are from [mtune: ecuRealtimeDataDefinitions.xml].

## 1. Absolute value or retard or adder

The sign convention differs between functions. Launch and anti-lag store retard NEGATIVE; rolling launch,
shiftcut, time-after-launch limit, traction and nitrous store it POSITIVE. The ranges forbid a launch retard of +20
(max 0) and a shiftcut retard of -10 (min 0). The risk is reading or copying a
number between functions. Proof per row: range from [mtune: ecuSettingsDefinitions.xml], tooltip
[mtune: helpDef.eng.xml], default [mtune: default.MaxxECU-save], map values [maps: name].

| Setting | Kind, stored sign | Range | Tooltip or help | Default; maps |
| --- | --- | --- | --- | --- |
| `Launchctrl RPM Limit` | absolute RPM | 1500 to 18000 | "RPM to start launching" | 4000; 3500 in 61 |
| `Launchctrl RPM Range` | width above start RPM (retard range) | 100 to 3000 | start 4000 + range 400 = full retard at 4400 | 600; 300 in 65 |
| `Launchctrl RPM Limit Range` | width (power cut range) | 50 to 1200 | "normally 100" | 200; 100 in 79 |
| `Launchctrl Ign Trim` | max retard, NEGATIVE | -70 to 0 | "retard angle (maximum)" | -36; -20 to -46 |
| `Launchctrl IgnAdj Ignpt`, `Launchctrl IgnAdj TPS Ignpt` | retard curve vs MAP or TPS, NEGATIVE | -60 to 0 | "Ignition retard table" | -10 to -35; 0 to -30 |
| `Launch Ctrl MainIgnition Table` | ABSOLUTE angle, either sign | -60 to 30 | fixed angle instead of retard [help: settings-motorsport-launch_control] | 0 |
| `Launchctrl Fuel Trim` | fuel adder, % | 0 to 100 | "extra fuel in %" | 12; 6 to 20 |
| `RollingLaunch Max Retard` | max retard, POSITIVE | 0 to 60 | "maximum ignition retard" | 40 in 162 |
| `RollingLaunch Fuel Correction` | fuel adder, %, either sign | -50 to 100 | "adds fuel (in %)" | 0 |
| `Shiftcut Retard Angle` | retard, POSITIVE | 0 to 100 | "retard timing during shiftcut" | 0; 0 to 10 in 54 |
| `TrqMgm Openloop Retard Table` (time after launch, old ALPL) | retard, POSITIVE | -50 to 50 | "Specified as positive values" [help: settings-motorsport-power_management] | 0, 5, 10, 5, 0 over 0 to 1.6 s |
| `TrqMgm Retard Table` (speed based) | retard positive, advance negative | -50 to 50 | "retard can be negative (adding timing)" | -5 to 30 against deviation |
| `TrqMgm Openloop Cut Table`, `TrqMgm Cut Table` | cut %, 100 = every event cut | 0 to 100 | "100% = shut off" | 0 to 100 |
| `Antilag IgnAdjust` | change from main table, NEGATIVE = retard, cannot add | -120 to 0 | "Ignition adjustment from main ignition table" | -50 in 152, to -80 |
| `Antilag FuelAdjust` | fuel adder, %, either sign since 1.113 | -100 to 300 | "how much fuel to be adjusted" | 0 to 30 |
| `Antilag IgnDrop`, `Antilag FuelDrop` | cut %, not retard | 0 to 100 | "drop event in percent" | 0 to 50 |
| `Trac Ctrl Max Retard` | max retard, POSITIVE | 0 to 50 | "Maximum ignition retard" | 0 |
| `Trac Ctrl Retard Range` | % of power limit at which retard is full | 0 to 100 | "Normal range 20-50%" | 0 |
| `N2O Stage 1 RetardTable` | retard, POSITIVE, scaled by PWM duty | 0 to 50 | "amount of retard" | 3 in 160 |
| `TrqMgm TargetCorr Table` | target speed adder, km/h | 0 to 3000 | "add or subtract" (but minimum 0) | 8 fading to 0 |
| `PwrMgm Adder Min Table`, `PwrMgm Adder Max Table` | unitless, either sign | -3000 to 3000 | "no unit" | -50 to 0, 0 to 100 |
| `Blip Limiter Rev Match Offset` | RPM offset, either sign | -400 to 1000 | "positive and negative" | 0 |
| `SpeedLimiter Speed 1` to `4` | absolute speed | 5 to 1000 km/h | | 30, 250 (top), 60, 100 |

Anti-lag direct control sets an absolute final angle; no setting for that angle exists, and if it is
`Antilag IgnAdjust` (-120 to 0) only angles at or after TDC fit [assumed] [help: settings-motorsport-anti_lag].

Log corrections, degrees, -60 to 60: launch [553], shiftcut [556], traction [555] (min -60 since 1.142), nitrous
[275], power management [508]; anti-lag [550] is 0 to 60. Which sign a retard shows there is not documented;
check a log [help: software_releases-1_142]. Retard reason [590] bits: 1 anti-lag, 16 launch, 32 rolling, 128
traction, 256 shiftcut, 512 nitrous. Cut reasons [584] fuel and [585] ignition: 2 anti-lag, 4 traction, 8
blip/rev match, 16 speed limiter, 32 launch, 1024 shiftcut.

Unset marker (inferred): 65535, 6553.5, 65.535 and -0.1 are one raw value 0xFFFF at different scales; never a
real limit [maps: Launchctrl Stage switch TPS, `N2O Power Max RPM`, `Blip MaxTPS`].

## 2. Launch control

Menu Motorsport, Launch control. Builds boost at the start line. Three stages
[help: settings-motorsport-launch_control, input_functions-launch_control_switch_enable_stage_x]. Activation
(`Launchctrl Activation Mode`, default 1; three options, order inferred from the help list): switch input
(Launch control switch, enable stage x), clutch input, or always active disabled by speed. Stage 3 overrides
stage 2 when both inputs are on. Multi stage launch (`Launchctrl Multistagemode`) lets TPS or the stage inputs
select a lower staging RPM; switch to stage 2 above TPS (`Launchctrl Stage switch TPS`) at 0 % means no
automatic switch. Switch activation delay (`Launchctrl Switch Delay`, 0 to 5 s) and deactivation delay
(`Launchctrl Switch Off Delay`, 0 to 6 s), both 0 in nearly all maps
[help: settings-motorsport-launch_control][mtune: ecuSettingsDefinitions.xml]. Deactivation:
- Disable below TPS (`Launchctrl Min TPS`, 0 to 90 %, default 0).
- Disable above speed (`Launchctrl VSS Limit`, 0 to 500 km/h, default 10, since 1.15). 0 ignores every speed
  signal except in always-active mode (1.150). Needs a calibrated wheel speed. 1.150 and 1.151 fixed launch not
  arming from clutch or stage switch when disable speed was 0, so older firmware fails with that combination
  [help: settings-motorsport-launch_control, software_releases-1_150, software_releases-1_151].
- Speed source (`Launchctrl Speed Src`, driven, undriven or VSS, default 2) since 1.131
  [help: software_releases-1_131].

RPM set mode per stage (`Launch Stage 1 Use Table Enable`, 1.122): fixed RPM, table
(`Launch Stage 1 RPM Table`), or lock the RPM at the moment the stage switch goes active. In the default tune
and 152 maps the table axis is the Tune Selector [503], positions 1 to 5 giving 4000 to 6000 rpm
[maps: Launch Stage 1 RPM Table]. Launch RPM [1110] shows the start RPM in use (1.149)
[help: software_releases-1_122, software_releases-1_149]. RPM bands; both widths sit above the start RPM S:
- Ignition retard RPM range R (`Launchctrl RPM Range`): ignition moves to the launch retard between S and S + R.
- Power cut RPM range C (`Launchctrl RPM Limit Range`). The help gives three different cut starts
  [help: settings-motorsport-launch_control]. They are:
  - field text: cut starts at S + R + C;
  - Progressive drop: cut % = 100 x (RPM - S) / C, 0 % at S, 100 % at S + C, R not in the sum;
  - Stepped drop: 6 of 7 events (86 %) cut at S - C, 100 % at S + 100 rpm; C near 600 rpm advised. With the
    defaults S 4000, R 600, C 200 the readings put the cut at 4800, 4000 to 4200, or 3800 to 4100. Find which
    applies on a log of RPM against Ignition cut reason [585].
- Power cut type (`Launchctrl Dropmode 1`, 1.92): ignition drop (preferred) or fuel drop.

Drop mode (`Launch Ctrl Drop Mode`, 0 to 4, 1.116; four options in the help, order inferred): progressive,
stepped, table (`Launch Drop Table`, cut % against RPM, 1.121; can hold a fixed cut %), RPM control. RPM control
is a PI loop on the start RPM (`LaunchCtrl P Gain` 10, `LaunchCtrl I Gain` 40, 0 to 1000, 1.133) and wants
ignition retard mode linear. Because it makes S the target, its cut begins below S. Max drop
(`LaunchCtrl Max Drop 1`, 10 to 100 %, default 100, 1.123) caps the cut
[help: settings-motorsport-launch_control, software_releases-1_121, software_releases-1_133].

Ignition retard mode (`Launchctrl Retard Mode`; 0 in 106 maps, 1 in 59): direct (jumps at S), linear (over R,
preferred), ign angle vs boost (MAP curve), ign angle vs TPS, table for main ignition table (absolute angle,
1.123). The curve modes help control boost on the line [help: settings-motorsport-launch_control,
software_releases-1_123]. Extra fuel (`Launchctrl Fuel Trim`) cools the engine; too much floods it and spoils
the hand-over to normal control.

Launch boost duty (`BoostCtrl Launch Duty`, 0 to 100 %, 0 in 148 maps) works only in open loop (simple) boost
control. Stages 2 and 3 have their own boost duty and drop mode since 1.121, and an RPM table since 1.150. Auto
transmission launch gear: see [transmission.md](transmission.md).

Knock: since 1.157 knock control is briefly deactivated during launch and cut events; shiftcuts hold knock
retard since 1.160 [help: software_releases-1_157, software_releases-1_160].

## 3. Rolling launch control

Menu Motorsport, Rolling launch control (appears after a digital input is set to Rolling launch control switch,
a momentary button; a CAN button works through the internal output system)
[help: settings-motorsport-rolling_launch_control]. Holds engine RPM, or vehicle speed (since 1.150), while
boost builds; on release the car leaves without lag [help: software_releases-1_113, software_releases-1_150].

- Mode (`RollingLaunch Enable`): disabled, RPM lock, speed lock. Speed lock holds road speed and lets RPM climb
  against a torque converter; the help says it is harder to dial in.
- Conditions: min RPM (`RollingLaunch Min RPM`, 2000) and min speed (`RollingLaunch Min Speed`, 20 km/h; 0 =
  always, or no speed signal).
- Max ignition retard (`RollingLaunch Max Retard`, positive), max ignition cut (`RollingLaunch Max Cut`, 0 to
  100 %, default 100, 1.160; 0 forbids cutting), added fuel (`RollingLaunch Fuel Correction`, 1.131), P and I
  gain (`RollingLaunch PID P Gain`, `RollingLaunch PID I Gain`, 50 and 50 in 164 maps).
- It overrides the speed limiter when both are active (1.136). 1.114 fixed it triggering lean power cut
  [help: software_releases-1_114, software_releases-1_131, software_releases-1_136, software_releases-1_160].

## 4. Time after launch, power management, ALPL

Menu Motorsport, Power management (tune names `TrqMgm ...` and `PwrMgm ...`). It replaced After launch power
limit (ALPL) in 1.108 and absorbed it as the time-after-launch limit (same tooltips, so the old tables most
likely moved there; inferred). The help says to re-check those settings after the update. The time-after-launch
limit needs launch control [help: settings-motorsport-power_management,
settings-motorsport-after_launch_power_limit, software_releases-1_108].

Sensors: driven wheel speed (wheels, 32+ teeth, or drive shaft, 8+ teeth), High speed rate, little filtering,
precision machined wheels and mounts [help: settings-motorsport-power_management].

Timer, Time after launch [260] (`TrqMgm TimerMode`): launch control input release, launch control release
(1.149), clutch switch release, transbrake release, or sensed speed (1.123, meant for launch in always-active
mode). Hold below TPS (`TimeAfterLaunch Hold TPS`, 0 to 100 %, 0 = off, 1.161) pauses it under that TPS
[help: software_releases-1_123, software_releases-1_149, software_releases-1_161].

Enable (`TrqMgm EnableMode`): disabled, always on, or digital input Power management system enable. Activation
(`PwrMgm RunMode`, 1.149): at timer start, or always active, which turns it into a traction control. Cut method
ignition or fuel. Disable above gear (`TrqMgm Max Gear`, 0 to 7, default 6) and above speed (`TrqMgm Max Speed`,
default 1000 km/h) are for manual gearboxes [mtune: ecuSettingsDefinitions.xml].

Allow ignition advance (`PwrMgm Allow Advance`, 1.122): no, retard only; or yes, the system may add advance
beyond the main table. Contradiction: the same page says the total from power management and the
time-after-launch limit can never advance, only retard. Which one holds is not stated; check Power mgm.
correction [508] in a log before relying on either [help: settings-motorsport-power_management,
software_releases-1_122]. Two parts that can run together:
- Time after launch power limit (`TrqMgm Use Openloop`): cut table (`TrqMgm Openloop Cut Table`) and retard
  table (`TrqMgm Openloop Retard Table`, positive) against time [260], Tune Selector [503] as Y in 96 maps. The
  rightmost cell must be 0. The ALPL screenshot retards 10 deg at 0.4 s down to 2 deg at 1.6 s and drops 40 % at
  0 s down to 1 % at 1.2 s [help: settings-motorsport-after_launch_power_limit].
- Speed based active power management (`TrqMgm Use Closedloop`): target speed table (`TrqMgm Target Table`,
  km/h) or target RPM table (`TrqMgm Use RPM Targets`, 1.116) against time [260], Tune Selector [503] as Y.
  Target source driven wheel speed (recommended; computed from drive shaft RPM, gear ratio and tire size when
  only a drive shaft sensor exists) or drive shaft RPM. Target speed correction (`TrqMgm TargetCorr Table`,
  1.109) adds to the target; the default adds 8 km/h right after a shift, fading to 0 by 0.8 s, against Time
  after shift [511] and VSS Gear [90]. Its minimum is 0, so it cannot subtract; the RPM correction table allows
  -20000 to 20000. Cut table (`TrqMgm Cut Table`, RPM against deviation) and retard table
  (`TrqMgm Retard Table`, time against deviation) take Speed Deviation [504], km/h. In the default tables
  positive deviation brings retard and cut, negative brings advance, so deviation = actual minus target
  (inferred). "Create base speed curve" asks for launch speed, ET and trap speed; a log selection can be
  imported as a baseline (1.116) [help: settings-motorsport-power_management,
  software_releases-1_116][maps: TrqMgm Retard Table].

Power adder control (`PwrMgm Enable Power Adder Ctrl`, 1.122): Power Adder Adjustment [800] ramps between min
and max (`PwrMgm Adder Min Table`, `PwrMgm Adder Max Table`, against time [260]) at the ramp up and ramp down
rates (against time and deviation [504]); rate 0 means no change. Unitless; it acts only through a boost or
nitrous table that uses it. The default tune wires it into `N2O Stage 1 Extra Table`, which is disabled
[help: settings-motorsport-power_management][maps: N2O Stage 1 Extra Table].

The digital input RPM limit, use secondary limit RPM disables power management and traction when the 1.116
setting is on. Power Management Enabled [1638] and Tractioncontrol Enabled [1637] (1.161) show readiness
[help: software_releases-1_116, software_releases-1_161].

## 5. Anti-lag

Menu Motorsport, Anti-lag [help: settings-motorsport-anti_lag]. Defaults from [mtune: default.MaxxECU-save].

- Enable method (`Antilag EnableMethod`, default 1): always active, or switch input Anti-lag enable.
- Gates: enable TPS (`Antilag EnableTPS`, 30 %), enable RPM (`Antilag EnableRPM`, 2500), enable speed
  (`Antilag EnableSpeed`, 0; 1.137), min CLT (`Antilag Min CLT`, 70 degC; 0 in 34 maps), max EGT
  (`Antilag Max EGT`, 1200 degC, 0 to 1300, 1.157; uses EGT highest).
- Timeout (`Antilag Timeout`, 0 to 100 s, default 3; 30 in 35 maps). The help advises 3 to 5 s at most.
- Timeout RPM limiter (`Antilag Limit RPM`, 4000; 8000 in 61 maps): a soft cyclic-idle limiter for engines that
  cannot steer airflow, used once TPS and RPM have stayed under the gates longer than the timeout. Set it at the
  rev limit when the ECU can bring the engine to idle through the air path.
- Air supply (`Antilag AirMethod`): none or dedicated solenoid, idle control solenoid, e-throttle. Added air is
  a fixed % (`Antilag AirDuty`) or a table (`Antilag AirTable`, CLT [18] against MAP [20] in 162 maps).
- Cooldown (1.151, Antilag cooldown active [287]): after the timeout the value goes active so cyclic idle cools
  the exhaust. Below TPS (`Antilag Cooldown BelowTPS`, 10 %), mode indefinite or set time
  (`Antilag Cooldown Timeout`, 60 s), and whether the air table and the ignition/fuel tables apply. Put [287] as
  a 4D axis on the air table and the fuel drop table (help example: 30 % fuel drop while active, 0 while not).
  1.162 fixed the anti-lag limiter overriding the cooldown fuel drop
  [help: software_releases-1_151, software_releases-1_162]. Ignition and fuel:
- Ignition control mode (`Antilag IgnCtrlMode`, 1.123): retard from the main table (after compensations), or
  direct control of the final angle below a TPS (`Antilag IgnCtrlBelowTPS`, 0 to 40 %), ignoring the main table
  and all compensation [help: settings-motorsport-anti_lag, software_releases-1_123].
- `Antilag IgnAdjust` (negative only, see 1), `Antilag IgnDrop` (% of sparks cut), `Antilag FuelAdjust` (%
  adder, 0 to 30 in the maps), `Antilag FuelDrop` (% cut, 1.123); RPM against TPS in 166 maps. Ignition drop and
  ignition retard are different things.
- Help example: 50 % ignition drop at 3000 rpm under 1 % TPS, 10 % fuel added; the rev limiter cut type is used
  for the drop, and sequential cut type limits more smoothly.
- 1.136 fixed overrun fuel cut taking priority over anti-lag [help: software_releases-1_136].

## 6. Wheel speed and gear setup

Menu Speed/Gear [help: settings-wheel_transmission_speed, settings-wheel_transmission_speed-speed_gear]. Speed
source for VSS SPEED: VSS single sensor (old), driven wheel speed (new system, needed for traction, power
management, distance counters), CAN OEM, CAN powertrain control, or MDash GPS. Do not use the MDash GPS for DCT:
a lost signal causes unexpected behaviour. Since 1.162 VSS SPEED can come from undriven wheel speed
[help: settings-wheel_transmission_speed-speed_gear, software_releases-1_162].

Wheel sensors (`Wheelspeed 1 ...` per wheel): teeth, update rate, smoothing alpha 0 to 99 % (85 to 95 if
needed), max input frequency (`Wheelspeed 1 MaxFreq`, default 10000 Hz; start at 3000 for a 40-tooth wheel, 1500
for an 8-tooth drive shaft). Primary gear reduction ratio: bike gearboxes
[help: settings-wheel_transmission_speed-sensors].

Sensor setup: driven wheels (rear or front biased AWD), driven sensor layout (single, dual,
driveshaft/transmission), axle final ratio, wheel circumference (separate or from wheel setup). Undriven:
single, dual average (recommended), dual fastest (for wheels that lift, typically FWD). Input shaft RPM: sensor
or calculated from drive shaft RPM, gear and ratios (1.131), mostly for clutch slip. 1.162.1 fixed a single
driven sensor summing both speeds instead of taking the higher
[help: settings-wheel_transmission_speed-sensor_setup, software_releases-1_162_1].

Wheel setup: two tire sets (setup 1, 2, or by a digital input; `Tire1 Textname`, `Tire2 Textname`), front and
rear circumference, tire growth correction (1.122; front 1.151). Growth is interpolated linearly from 0 km/h to
the "at speed" value and continues above it: the help example is a time slip of 100 km/h against a log of
110 km/h needing 10 %, which corrects 20 % at 200 km/h [help: settings-wheel_transmission_speed-wheel_setup,
software_releases-1_122, software_releases-1_151]. A log reading above the slip means the ECU over-reads, which
a growing tire does not cause; the help does not give the sign to enter (range -40 to 40 %). Check the sign on a
log. Default 4 % at 250 km/h, disabled [mtune: default.MaxxECU-save].

Gear calculation (`VSS gear enable`): manual transmission (press Calibrate gear at about 1000 rpm), automatic
transmission ECU controlled, shiftcounter/clutch (drag, up only), RPM drop (up only), analog gear position
sensor, CAN protocol OEM. For the analog sensor, each gear has a centre value, a min and a max tolerance ("gear
1 at 20 % with -4 and +6 is in gear from 16 to 26 %"). VSS Gear [90] must read Unknown between gears for
shiftcut mode Gear position sensor controlled [help: settings-wheel_transmission_speed-speed_gear,
settings-motorsport-shiftcut]. Option "between gears" (1.149): indicate neutral or keep the last value.
Defaults: centres 0 to 90 % in steps of 10, tolerance -5 and +5 (`Analog Gearsensor MinTol 1` -50 to -0.1,
`Analog Gearsensor MaxTol 1` 0.1 to 50); 21 maps hold them swapped (+5, -5), outside those ranges
[mtune: ecuSettingsDefinitions.xml][maps: Analog Gearsensor MinTol 1].

Drag counter (`Dragtrans ...`): each press of Transmission UP shift raises the counter and pulses the solenoid;
reset by clutch (reset time) or other source; clutch release to first delay. RPM drop counter: min RPM drop per
gear and a min time to the next shift against double counts in wheelspin. Delayed Gear [985] holds the old gear
for a set time for table axes; it ends a shiftcut only on electric or pneumatic transmissions without analog
feedback [help: settings-wheel_transmission_speed-speed_gear].

Distance counters (undriven source preferred; wheelies spoil it); reset: never (rolls over at 50 km), stationary
over 2 s, launch input, clutch input, or with the current or both tripmeters
[help: settings-wheel_transmission_speed-distance_counters].

## 7. Traction control

Menu Speed/Gear, Traction control setup and target slip
[help: settings-wheel_transmission_speed-traction_control_setup, settings-wheel_transmission_speed-target_slip]. Needs
at least two wheel speeds (CAN or sensors on digital inputs). "Enable, always on" is the preferred way; the
digital input Disable traction switches it off.

Slip: Wheel Slip [256] and Target slip [257] are % "between undriven and driven wheels", 0 to 1000 %
[help: advanced-realtime_data][mtune: ecuRealtimeDataDefinitions.xml]. The formula is not given; a 1000 %
ceiling fits (driven - undriven) / undriven x 100 [assumed]. Before 1.160 these channels showed a ratio limited
to 0 to 100 %; since 1.160 a %. Small slips read almost the same either way (10 % of driven speed is 11.1 % of
undriven), large ones do not: re-check slip targets above about 20 % after updating across 1.160
[help: software_releases-1_160]. Wheel slip is computed even with the undriven wheels standing still since 1.154
[help: software_releases-1_154].

- Min speed (`Trac Ctrl EnableSpeed`, undriven wheel speed; 0 in 155 maps).
- Cut limitation (`Trac Rampin Enable`, `Trac Rampin SpeedPt`, `Trac Rampin MaxCutPt`): max cut % against
  undriven average speed, so low speed does not stall the engine. The help shows 0, 0, 0, 20, 40, 60 % at 0, 12,
  24, 40, 60, 80 km/h. 1.152 added a table for max cut (`Trac Max Cut Table`).
- PID: P, I, D (`Trac Ctrl P Gain` 50, I and D 0 by default), limiter decay (how fast cut returns to 0 %;
  `Trac Limit Decay`, 1000), frequency 50 to 1000 Hz, default 50 (`Trac Ctrl Freq`, 1.140). Dual PID (1.103):
  low and high setpoint speeds with separate gains, interpolated between.
- Power limit type (`Trac Ctrl LimitType`, 0 in all maps): ignition cut (fastest), fuel cut, retard plus
  ignition cut, retard plus fuel cut.
- Retard: `Trac Ctrl Max Retard` (positive) and `Trac Ctrl Retard Range`, the power limit % at which full retard
  is reached; above it the cut starts; normal 20 to 50 %. The help's example ("at 30 %, maximum retard is 30 %
  of the max retard value") contradicts that definition; read Traction ctrl. correction [555] against Power
  limit [258] on a log.
- Target slip table (`Trac Target Slip Table`): Undriven wheels avg spd [254] against TPS [19] in 167 maps; flat
  10 % by default. The help shows the Tune Selector [503] as the axis to switch slip targets
  [help: settings-inputs-tune_selector]. Start at 10 to 25 % depending on tires.
- Power limit [258] shows the cut being applied. 1.162 fixed rapidly falling slip targets triggering traction
  control. The Traction CAN module (TracMod) was dropped in 1.154 [help: software_releases-1_162].
- Nitrous cut-off at fuel and ignition cuts also reacts to traction cuts: see [nitrous.md](nitrous.md).

## 8. Shiftcut, downshift cut, throttle blip

Shiftcut [help: settings-motorsport-shiftcut]. Enable: always, or by the digital input Shiftcut enable (1.136).
Mode (`Shiftcut Mode`, default 3; 0 in 77 maps, 3 in 79; stored numbers not documented), in help order: timed
pulse from the shiftcut input (cut for the cut time); timed pulse with table (plus retard and ramp back); timed
pulse from sequential transmission control (time table, ends on gear feedback); timed pulse from automatic
transmission control (old direct-solenoid boxes such as 4L80); input controlled, shiftcut input (cut while
held); input controlled, clutch switch; shift force (strain gauge, 1.136); gear position sensor (1.146).

For DSG, DCT and 8HP use Input controlled (shiftcut input); the TCU requests the cut, see
[tcu-8hp-dct-dsg.md](tcu-8hp-dct-dsg.md). 1.148 changed automatic transmissions to cut on upshift only; Shiftcut
active [289] shows 1 up, 2 down [help: software_releases-1_148].

Output (`Shiftcut Output`): cut ignition, cut fuel, both, or drop % from tables (`ShiftCut Drop Ign Table`,
`ShiftCut Drop Fuel Table`, 1.122; RPM against TPS in 12 maps, up to 33 % fuel). Cut time (`Shiftcut cut time`,
0.25 s in 162 maps) or a table (`ShiftCut TimeTable`, 0 to 3 s). Retard (`Shiftcut Retard Angle`, positive),
hold time (`Shiftcut Retard Time`) and ramp back (`Shiftcut Retard BackTime`) tables, 0 to 3 s, work in every
mode since 1.122 [help: software_releases-1_122]. Conditions: above TPS (`Shiftcut cut above TPS`, 5 %), above
RPM (`Shiftcut cut above RPM`, 1500; minimum 800 since 1.118, 600 since 1.146), activation delay
(`Shiftcut Ondelay Time`, 0 to 1 s, 1.122; 0.02 to 0.04 used with a TCU shift signal), reactivation time
(`ShiftCut React Time`, signals inside it are discarded, 1.136), max cut time (`Shiftcut MaxTime`, 3 s,
fail-safe). Feedback: analog gear sensor or gear counter (1.136, uses VSS Gear) ends the cut when the next gear
is seated, after a min cut time (`ShiftCut Min Time Before Abort`, 1.154) so sensor noise cannot end it early.
Set the time table to the maximum and let feedback end the cut. Help examples: 250 ms ignition cut above 5 % TPS
and 1500 rpm; input-controlled fuel cut capped at 3 s. 1.146 fixed lean cut firing during a shiftcut. ShiftCut
RPM Drop [1149] (1.136) allows progressive-drop shiftcuts.

Downshift cut [help: settings-motorsport-downshift_cut]. For the sequential transmission control: enable,
output, analog gear feedback, cut above TPS (`DownShiftcut cut above TPS`, 15 %), time table
(`DownShiftCut TimeTable`, 0.5 s in the maps).

Throttle blip [help: settings-motorsport-throttle_blip, advanced-throttle_blip]. Opens the e-throttle
(recommended) or a solenoid on the output Anti-lag air solenoid. Enable: always on, or the input Throttle blip
enable; the input Throttle blip trigger fires the blip. Enable below TPS (`Blip MaxTPS`, 15 %). Min time before
reactivation (`Blip Reactivation Time`, 0 to 10 s, 1.157). Analog gear feedback aborts the blip when the next
gear seats (`Blip AbortMode`). Rev match limiter (`Blip Limiter Enable`): during the blip an external limiter is
set from drive shaft RPM and the target gear ratio: shifting to a gear of ratio 1.5 at 4000 rpm drive shaft
limits at 6000 rpm; released once the gear is in. Offset (`Blip Limiter Rev Match Offset`, see 1, 1.157) allows
overshoot before control starts; limiter ignition or fuel cut; gear count and ratios (`Blip Ratio 1` to `8`).
Blip time (`ThrottleBlip Time`, 0 to 10 s) and throttle target (`ThrottleBlip Air`, %, e-throttle only); the two
maps that fill them use RPM against Dodge 8HP Target Gear [904] (0.3 to 0.5 s, 5 to 18 %). On other gearboxes
use a gear channel that exists there, such as VSS Gear [90]. Throttle Blip Target RPM [1018], Target Error
[1593]. A blip request disables overrun fuel cut (1.142); 1.162 fixed gear 8 rev match
[help: software_releases-1_142, software_releases-1_162].

## 9. Sequential and drag gearboxes, transbrake

Menu Motorsport, Sequential transmission (upshift control, upshift lockout, downshift control, downshift
lockout) [help: settings-motorsport-seq_gearbox, advanced-sequential_gearbox_control]. Two types:
- Regular sequential with an analog gear position sensor and a shift force sensor (strain gauge). Do not enable
  the transmission up/down inputs or solenoids. Shift force sensor on an AIN, calibrate (Nm preferred), Inputs,
  Shift Force triggers for cut and blip. A trigger force outside the calibrated range disables that direction.
  Gear sensor, gear calculation analog, calibrate gears, shiftcut with feedback. Delayed gear does not abort
  anything here.
- Electric or pneumatic shift solenoids: needs VSS GEAR source, Speedsensor drive shaft RPM, the output
  Sequential transmission shift solenoid up and down, and the inputs Transmission UP and DOWN shift. Delayed
  gear aborts shiftcut and blip when feedback is on. Shiftcut mode Timed pulse from sequential transmission
  control.

Upshift control: solenoid time fixed or table (1.154); shift delay input to solenoid; shift cut delay from
solenoid to cut, negative starts the cut before the solenoid; auto upshift at RPM per gear
(`Dragtrans Autoshift RPMPt 1` to `7`, 1.154) with a min time before shift (`Dragtrans Autoshift TimePt 1`);
neutral after final gear (enabled only with upshift lockout on, to prevent a shift to first without clutch or
transbrake) [help: settings-motorsport-seq_gearbox-upshift_control]. Upshift lockout: min time between shifts
(`UpShift Min Time Between`, 1.2 s), upshift limiter at max gear, input type edge or level (level repeats while
held), clutch needed from N to 1 (clutch switch or transbrake bump/creep button)
[help: settings-motorsport-seq_gearbox-upshift_lockout]. Downshift control: solenoid time, shift delay, blip
delay (may be negative; needs throttle blip setup). Downshift lockout, from 2nd gear up: blocks the shift if the
resulting RPM exceeds a table (`ShiftLockout Max RPM`, 5000 flat by default) or the current rev limiter, or TPS
is above max TPS (`ShiftLockout Min TPS`, 20 % despite the name). Reverse and neutral lockout need clutch or
transbrake and a speed under a limit (`ShiftLockout Reverse Speed`, `ShiftLockout Neutral Speed`, 20 km/h). With
invalid gear settings (outside 3 to 8 gears) the lockout is off, so a bad gear count removes protection
[help: settings-motorsport-seq_gearbox-downshift_lockout].

Liberty gearboxes, driven directly [help: advanced-liberty_gearboxes]: inputs UP, DOWN, Transmission MANUAL
switch, Transbrake hold or Clutch switch (neutral switch, bump/creep optional); outputs Liberty solenoid X (up
to seven forward) and reverse, on while in gear. Without the clutch/transbrake interlock on neutral lockout, a
button press at speed can select first or reverse.

Transbrake [help: output_functions-transbrake_solenoid]. Hold from the Transbrake hold button (or output always
on with an external switch), disable over speed, release delay (`Transbrake Max Speed` 20 km/h,
`Transbrake Off Delay` 0 to 5 s). Bump or creep (bump: one step per press; creep: moves while held) via the
Transbrake bump/creep button, solenoid PWM frequency (too high gives unpredictable creep), stage duty and time
first, then a smaller correction step; after 10 s idle, stage is used again. A solid state relay is required for
bump or creep on automatic transmissions. Reverse input engages the transbrake for 10 s (1.154, for a TH400
style box). 1.146 moved the 100 % line pressure from the launch input to the transbrake input
[help: software_releases-1_146, software_releases-1_154].

## 10. Nitrous

Six stages, wet or dry, NFR fuel modes, retard (stored positive, scaled by duty), timer, spool mode and
protections: [nitrous.md](nitrous.md). Here only the interaction: with `N2O Safety Cut disable` at its default
1, every fuel or ignition cut, including launch, traction and power management cuts, closes the solenoids
[help: settings-nitrous-protection].

## 11. Speed limiters

Menu Speed/Gear, Speed limiters [help: settings-wheel_transmission_speed-limiters]. Source: driven, undriven, or
VSS (`SpeedLimiter SpeedSrc`). Method fuel cut (preferred) or ignition cut (`SpeedLimiter Method`). PI P and I
term (`SpeedLimiter P Term`, `SpeedLimiter I Term`, 100 each; PI maths in information-pid_control). Min engine
RPM below which it is off (`SpeedLimiter Min RPM`, 600 to 10000, default 1100). E-throttle control (1.136):
disabled or open loop throttle limit table (`SpeedLimiter ThrottleCtrl Table`). Switched limits (1.136): three
fixed values from Speed limit X enable/set inputs, either active while the input is on or latched until Speed
limit reset. Top speed limit: fixed or table (`SpeedLimiter Topspeedmode`), used when no other limit is set.
Limit range 5 to 1000 km/h (minimum 10 before 1.136); defaults: `SpeedLimiter Speed 1` (limit 1) 30,
`SpeedLimiter Speed 2` (top) 250, Speed 3 and 4 (limits 2 and 3) 60 and 100
[mtune: ecuSettingsDefinitions.xml, helpDef.eng.xml][help: software_releases-1_136]. The help example: 250 km/h
top and 110 km/h from an MDash switch or CLT below 40 degC.

## 12. Setup order and interactions

Order: wheel and tire setup, sensor layout and ratios (compare logged speed to GPS or a time slip); gear
calculation and VSS Gear [90]; launch with a conservative start RPM (log RPM, cut reason [585], boost), then the
time-after-launch tables; power management target curve from a logged run, then power adder; traction target
slip, low PID gains, cut limitation at low speed; shiftcut and blip tables; nitrous last
([nitrous.md](nitrous.md)).

Interactions: rolling launch beats the speed limiter; any cut kills nitrous by default; anti-lag cooldown
reaches tables only through a 4D axis. Auto transmission launch gear: [transmission.md](transmission.md). Rev
limit: [protection.md](protection.md).

## 13. Flaws to look for

- Launch start RPM at or above the rev limit, or retard and cut ranges that push the cut past the real limiter.
- Drop mode RPM control with P and I gain 0, or the default 10 and 40 never tuned for the car.
- Retard read with the wrong sign: launch and anti-lag negative in the file; rolling launch, shiftcut,
  time-after-launch, traction and nitrous positive (table in 1).
- `TrqMgm Retard Table` negative cells with `PwrMgm Allow Advance` on: timing above the main table when behind
  target.
- Time-after-launch cut or retard tables whose last cell is not 0.
- Power adder adjustment ramped but not used by an enabled boost or nitrous table.
- Anti-lag timeout 30 s with no cooldown, no EGT sensor feeding EGT highest, or min CLT 0.
- Traction retard range or max retard left at 0 with a retard plus cut type; PID I gain 0 with decay 1000.
- Slip targets carried over from before 1.160 without a check.
- Shiftcut mode Gear position sensor controlled while VSS Gear never reads Unknown between gears; gear sensor
  tolerances stored swapped (+5 / -5).
- Blip tables on the Dodge 8HP target gear axis [904] in a car without that gearbox; no rev match limiter.
- Tire growth enabled after circumference was calibrated to GPS (double correction), or 65535 read as a limit.

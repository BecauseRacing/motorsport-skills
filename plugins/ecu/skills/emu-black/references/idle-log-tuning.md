# EMU Black: idle, log channels, vendor tuning order and base map observations

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [idle.md](idle.md); the sections below were moved here unchanged.

## 1. Log channels and neighbouring status lists

Idle log group items in order (group and preset both named `Idle`) [logdef: Idle]: `idleControlActive`, `idleState`,
`idleTarget`, `RPM`, `idleRampDownOffset`, `idleEffectiveDC`, `idleAirflow`, `idleStep`, `curentPIDCorrection`,
`idleCustomAirflowCorr`, `idleIsCustomAirflowCorrActive`, `idleIgnTarget`, `idlePIDIgnCorr`, `idleIgnCutPercent`,
`idleForceOpenLoop`.

Storage and scaling [logdef: idleControlActive, idleState, idleTarget, idleRampDownOffset, idleAirflow, idleEffectiveDC,
idleStep, curentPIDCorrection, idleIgnTarget, idlePIDIgnCorr, idleIgnCutPercent, idleCustomAirflowCorr,
idleIsCustomAirflowCorrActive, idleForceOpenLoop; help: Idle#logGroup_Idle, MiscElements#log_Idle]: `idleState` ubyte:3;
`idleTarget` word rpm; `idleRampDownOffset` word RPM; `idleAirflow` "Idle air %" and `idleEffectiveDC` "Idle effective
DC" ubyte divider 2 %; `idleStep` "Idle motor step" ubyte, capped at 255; `curentPIDCorrection` "Idle PID air %
correction" sword divider 16; `idleIgnTarget` "Idle ignition target" sbyte divider 2 °BTDC; `idlePIDIgnCorr` "Idle
ignition correction" sbyte divider 2 °; `idleIgnCutPercent` "Idle cut percent" ubyte %; `idleCustomAirflowCorr` "Idle
airflow custom corr." sbyte; `idleControlActive`, `idleIsCustomAirflowCorrActive` ("Idle airflow custom corr. active")
and `idleForceOpenLoop` ("Idle force open loop") are yes/no.

- Help wording conflicts: it says `idleControlActive` is Yes when the state is Inactive (the reverse of what the name suggests);
  `curentPIDCorrection` is described as airflow correction in most places but as ignition correction in the Idle log
  group item; the main help names the channel "Idle PID airflow % correction", the definition "Idle PID air %
  correction"; `idleEffectiveDC` is "Idle effective DC %" in text. Verify from a log: with the airflow PID gains 0
  `curentPIDCorrection` stays 0 [help: Idle#Idle, Idle#logGroup_Idle].
- Other places that name idle: `overrunStatus` 5 "Blocked by idle"; `dbwTargetSource` 2 "Idle", 3 "Idle blend"; cut
  sources `Idle` (2); `pidDebug` options idle ignition 3, idle airflow 4, idle cut 5 [enum: overrunStatus,
  dbwTargetSource, injCutSrc, sparkCutSrc, pidDebug]. Preset "Idle" in the log definition also pulls `wboLambda`,
  `lambdaTarget`, `ignAngle` (spelled so; the channel is `IgnAngle`) [logdef: Idle, IgnAngle].

## 2. Vendor tuning order

[help: Idle#Idle] (ten steps, paraphrased): (1) set Activation, Off threshold above On, defaults acceptable; (2) fill
`Idle Target RPM` (colder = higher) and `Afterstart RPM increase`; (3) fill `Target ign. angle` (a few degrees BTDC,
symmetric response) with all ignition PID gains 0; (4) pick the actuator and check it gives enough air for cold max
RPM and does not stall at minimum (DBW target min/max or solenoid min/max DC); (5) use the Override airflow, log RPM
against CLT and Airflow %; (6) fill `Active state air flow` so changing the target makes RPM follow without PIDs; (7)
if unstable, fix fuel in the idle region, use a lower lambda target or raise the idle target; (8) tune `Armed state
air flow`: if RPM does not fall and state stays Armed, reduce its values; (9) with throttle taps in neutral, tune Ramp
down decay rate and Ramp down delay so RPM falls in step with the offset; (10) set the ignition PID last of all,
defaults a good start; the airflow PID only after it [help: Idle#Airflow/AirflowPID]. The base state should hold idle
without PID; PIDs correct for CLT and load changes. Instability with constant airflow means fuel or injection
problems, which PIDs cannot fix.

## 3. Base map observations

`AUDIA3_R32_BUB_FW_3_057_V1` (Audi A3, DBW, DQ250) [maps: AUDIA3_R32_BUB_FW_3_057_V1]; vendor values for one car:

- `idleValveType` DBW (6), activation 2.0 / 3.0 %, Min MAP 10 kPa, DBW target 2.0 to 10.0 %, `idleDBWBlendPoint` 11.0
  % and blend table 11.0 % at all four CLT points.
- Idle target 1200 RPM from -40 to 30 C, 1160 at 40, 1090 at 50, 927 at 60, 800 from 70 C. Active airflow row for the
  800 RPM target 36.5 % at -30 C down to 21.5 % at 110 C. Cranking airflow 30, 30, 20, 20 %. Afterstart increase 100,
  60, 40, 0 RPM at 0, 2, 3, 5 s in every CLT row. Armed and Inactive tables equal: 15 % at 2000 to 3141 RPM, 10 % above.
- Ignition PID kP 0.0303, kI 0.0195, kD 0, limits +/-10 °; Target 10 °, Min 0 °, Max 20 °. Airflow PID gains 0, output
  +/-20 %. Ramp down 500, 650 RPM/s. Cut type Disable. DSG airflow corr. 0, 0, 6, 22, 38, 40 % (0 to 15 % losses).

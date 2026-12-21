# EMU Black: drive-by-wire, cruise control

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [dbw.md](dbw.md); the sections below were moved here unchanged.

## Cruise control

Menu `Other/Cruise control`. It works only with an electronic throttle and needs a brake switch; brake or clutch cancels it.
After enabling, press the brake pedal during start or fuel is cut [help: Other#Cruisecontrol; menu: Other/Cruise control].

| Display | Variable | Scale, default |
| --- | --- | --- |
| `Enable` | `cruiseControlEnable` | bool 0 (definition lists divider 4, max 400, treat as bool) |
| `Set / Cancel input`, `Resume input`, `Speed+ input`, `Speed- input` | `cruiseControlSetInput`, `...ResumeInput`, `...SpeedPlusInput`, `...SpeedMinusInput` | list `switches`, None |
| `Speed change step` | `cruiseControlChangeStep` | km/h 1-20, 5 |
| `Minimum speed to activate` | `cruiseControlMinSpeed` | km/h 30-255, 30 |
| `Margin below target` | `cruiseControlMarginBelowTarget` | km/h 10-100, 50: PID starts only within this margin |
| PID `Proportional/Integral/Derivative gain` | `ccKP`, `ccKI`, `ccKD` | /1024; 400 (0.39 %/(km/h)), 4000 (3.9), 11 (0.011) |
| `Integral term max change rate`, `limit min`, `limit max` | `ccIntegralLimitMaxRate`, `ccIntegralLimitMin`, `ccIntegralLimitMax` | 5000 %/s; -20 %; 20 % |
| `Output min`, `Output max`, `Deadband` | `ccOutputMin`, `ccOutputMax`, `ccDeadband` | -15 %, 15 %, 1 km/h |
| `Throttle target` | `ccThrottleTarget` | 8 x 6: X gear `gearBins`, Y `ccTargetSpeedBin` /16 km/h, 20-250, default 16, 32, 48, 64, 80, 96; value /2 %, default 0 |

[def: cruiseControlEnable, cruiseControlSetInput, cruiseControlResumeInput, cruiseControlSpeedPlusInput, cruiseControlSpeedMinusInput,
cruiseControlChangeStep, cruiseControlMinSpeed, cruiseControlMarginBelowTarget, ccKP, ccKI, ccKD, ccIntegralLimitMaxRate,
ccIntegralLimitMin, ccIntegralLimitMax, ccOutputMin, ccOutputMax, ccDeadband, ccThrottleTarget, ccTargetSpeedBin]

- The throttle is a feed-forward from `Throttle target` (gear, target speed) plus the PID output clamped to `Output min/max`; fill the
  table on level ground with a stationary vehicle per the help wording [help: Other#Cruisecontrol/Throttletarget].
- States (`Cruise control state`, `ccStatus`): `Disabled` 0, `Inactive under vss` 1, `Inactive` 2, `Suspended` 3, `Active` 4,
  `Active with PID` 5 [enum: ccStatus]. Suspended = the driver's request exceeds the cruise throttle; it resumes when the target falls below
  [help: DBW; Other#Cruisecontrol]. Source in `DBW Target source` = `Cruise control`.
- Channels: `Cruise control target` (/16 km/h), `Cruise control PID corr.` (%), `Cruise control is in margin` (the help says
  `is in range`) [logdef: cruiseControlTargetSpeed, cruiseControlPIDCorrection, cruiseControlIsInMargin].
- Sample map: enabled with `switches` list values 60, 61, 57, 58 for the four inputs, margin 20 km/h, step 2 km/h, default PID [maps: AUDIA3_R32_BUB_FW_3_057_V1].
  Its table rows are 8, 12, 15, 16.5, 18.5, 20 % per speed row, equal in every gear [maps: AUDIA3_R32_BUB_FW_3_057_V1].

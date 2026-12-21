# EMU Black: gearbox, paddle shift

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [gearbox.md](gearbox.md); the sections below were moved here unchanged.

## Paddle shift

Menu: Sport / Paddle shift [menu: Sport/Paddle shift]. Drives the gear solenoids of a sequential box and calls the Gear
shifts strategy for the cut or blip. Switch assignments (Paddle up/down, N switch, R switch, debouncing, hold time) are under
Sensors and inputs / VSS and Gearbox / Paddle shifters: [inputs-switches.md](inputs-switches.md)
[help: Sport#Paddleshift; menu: Sensors and inputs/VSS and Gearbox/Paddle shifters].
The strategy runs at 500 Hz (2 ms); some of its channels are logged at 25 Hz [help: Sport#Paddleshift].

### Parameters

| Parameter | Symbol | Unit | Range | Default |
| --- | --- | --- | --- | --- |
| Enabled | `psEnable` | bool | 0/1 | 0 |
| Gears layout | `gearsLayout` | list | 0=R-N-1; 1=1-N-2 (motorcycle) | 0 |
| Ouptut to | `psOutputType` | list | 0=EMU outputs; 1=XAP CAN stream (ID 0x400) | 0 |
| XAP high power | `psXAPHighPower` | bool | 0/1 (XAP only) | 0 |
| Up / Down shift actuator output | `psUpActuatorOutput` / `psDownActuatorOutput` | list | auxOutputs (17: None, Aux 1-6, Inj. 1-6, HBRIDGE1/2 A/B) | 0 |
| Upshift preload Y axis | `psPreloadYAxis` | list | 0=TPS; 1=MAP | 0 |
| Min RPM for upshift | `psMinRPMForUpshift` | RPM | 0..9000 | 1500 |

[def: psEnable, gearsLayout, psOutputType, psXAPHighPower, psUpActuatorOutput, psDownActuatorOutput, psPreloadYAxis,
psMinRPMForUpshift; enum: paddleOutputs, gearsLayout, auxOutputs, preloadAxis]

Selecting R, N and 1 (shifts handled without the Gear shifts strategy; solenoid time = Pulse time):

| Group | Request method (list) | Max vehicle speed | Max RPM | Reject if clutch switch inactive | Pulse time |
| --- | --- | --- | --- | --- | --- |
| Neutral selection (R or 1 to N) `psNeutral...` | 0=N switch; 1=N switch with paddle; 2=Hold N switch; 3=Hold paddle | 1..100 km/h, 10 | 0..10000 RPM, 2500 | default 1 | 50..510 ms, 500 |
| First gear selection (N to 1) `psFirst...` | 0=Paddle up; 1=N switch with paddle up; 2=Hold paddle up | same | same | 1 | same |
| Reverse gear selection (N to R) `psReverse...` | 0=R switch; 1=R switch with paddle down; 2=Hold R switch; 3=Hold paddle down | same | same | 1 | same |

[def: psNeutralRequestMode, psNeutralMaxVehicleSpeed, psNeutralMaxRPM, psNeutralRejectClutchIfInactive,
psNeutralPulseTime, psFirstRequestMode, psFirstMaxVehicleSpeed, psFirstMaxRPM, psFirstRejectClutchIfInactive,
psFirstPulseTime, psReverseRequestMode, psReverseMaxVehicleSpeed, psReverseMaxRPM, psReverseRejectClutchIfInactive,
psReversePulseTime; enum: requestModeN, requestMode1St, requestModeR]

Neutral selection extras for the 1-N-2 layout: `psNeutralShiftMethod` "Shift method" 0=Single pulse / 1=Multiple pulses;
multiple pulses repeat and lengthen the solenoid pulse until neutral is found: Pulse start time 100..1000 ms (100), Pulse off
time 100..500 ms (500), Pulse step 10..250 ms (100), Max num pulses 2..10 (4); at the limit the strategy aborts. Pulse time
applies to single pulse only (grayed otherwise) [def: psNeutralShiftMethod, psNeutralPulseStartTime, psNeutralPulseOffTime,
psNeutralPulseStep, psNeutralNumPulses; enum: psShiftMethod; help: Sport#Paddleshift/Neutralselection].

### Tables (gear axis `gearBinsPS` = 2..8, 7 columns)

| Table | Symbol | Unit | Size | Range | Default |
| --- | --- | --- | --- | --- | --- |
| Up shift preload | `psUpShiftPreload` | ms | 7x3 (gear x TPS or MAP: 0, 50, 100) | 10..255 | 100 |
| Up shift timeout | `psUpShiftTimeout` | ms | 7x1 | 20..510 | 500 |
| Down shift preload | `psDownShiftPreload` | ms | 7x1 | 2..255 | 100 |
| Down shift timeout | `psDownShiftTimeout` | ms | 7x1 | 20..510 | 500 |
| Down shift RPM limits | `psDownShiftLimits` | RPM | 7x1 | 500..15000 | 4000 |

[def: psUpShiftPreload, psUpShiftTimeout, psDownShiftPreload, psDownShiftTimeout, psDownShiftLimits, gearBinsPS, psLoad]

- Timeouts use divider -2: displayed = raw x 2, so raw 10..255 is 20..510 ms and the default raw 250 (as in the base map) is
  500 ms. Preloads use divider 1 (raw = ms) [def: psUpShiftTimeout, psDownShiftTimeout; maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Preload = time after the solenoid is powered at which the Gear shifts strategy starts its cut (up) or blip (down).
  Timeout = maximum solenoid on time; the solenoid drops as soon as the gear has changed
  [help: Sport#Paddleshift/Upshiftpreload, Sport#Paddleshift/Upshifttimeout].
- Column rule: 2 to 3 uses column 2; 4 to 3 downshift uses column 4. The help also says upshift timing "from 1 to 2" comes
  from the table, but the gear bins start at 2, so the 1 to 2 shift has no column. Not documented; test: log
  `paddleShiftStates` on a 1 to 2 shift [help: Sport#Paddleshift; def: gearBinsPS].
- The help's axis note says "X axis: VSS [km/h]" for four of these tables and "Gear" for Down shift preload; the definition
  uses gears for all [help: Sport#Paddleshift/Upshifttimeout; def: gearBinsPS].
- Down shift RPM limits: maximum engine speed at which a downshift is still accepted
  [help: Sport#Paddleshift/DownshiftRPMlimits]. A duplicate stub item "Dwon shift RPM limits" exists.

### Order of events

1. Upshift: paddle up pressed and Min RPM for upshift, vehicle speed and (from N or R) clutch conditions met: up solenoid on.
2. After Up shift preload (gear, load) ms the Gear shifts strategy runs the torque reduction. If the gear changes before
   Up shift timeout the solenoid drops at once, otherwise at the timeout.
3. From N or R: the Pulse times of the neutral/first/reverse groups apply and Gear shifts is not used.
4. Downshift: paddle down plus conditions (clutch for 1 and N) and RPM below Down shift RPM limits: down solenoid on; after
   Down shift preload the blip runs; same drop rule. From 1 or N: the group pulse times, no blip.
[help: Sport#Paddleshift]

### Log channels

- `paddleShiftStatus` "Paddle shift status" (word:4): 0=OK; 1=Rejected - RPM; 2=Rejected - VSS; 3=Rejected - clutch;
  4=Rejected - gear out of range; 5=Rejected - gear unknown [enum: psStatus]. The help lists only 0 to 4 and calls VSS
  "too high" [help: Sport#Paddleshift].
- `paddleShiftStates` "Paddle shift states" (ubyte; the help says logged at 100 Hz): 0=Inactive; 1=Preload; 2=Solenoid up;
  3=Solenoid down; 4=Performing upshift; 5=Performing downshift [enum: paddleShiftStates; help: Sport#Paddleshift].
- `paddlePerformingUpShift` / `paddlePerformingDownShift` ("Performing upshift" / "Performing downshift"), `paddleShiftUp`
  "Paddle up", `paddleShiftDown` "Paddle down", `nSwitch` "N switch", `rSwitch` "R switch", `paddleHoldSwitches`
  (1=Paddle up; 2=Paddle down; 3=N switch; 4=R switch) [logdef: paddleShiftStatus, paddleShiftStates,
  paddlePerformingUpShift, paddleHoldSwitches, nSwitch, rSwitch; enum: paddleHoldSwitches].
- The Gear shifts strategy during a paddle shift reports through `gearShiftState` ([gearbox.md](gearbox.md)).

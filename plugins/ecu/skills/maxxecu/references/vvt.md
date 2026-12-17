# MaxxECU: variable valve timing (VVT, VVTi, VANOS)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Overview
- 2. Cam position inputs
- 3. Check the position signal
- 4. Solenoid test and limits
- 5. Control and PID
- 6. Error settings
- 7. Flaws to look for

Trigger patterns for the cam wheel are in [trigger.md](trigger.md). Targets as tables: [tables.md](tables.md).
Log channels: [log-channels.md](log-channels.md).

## 1. Overview

- Up to 4 cams are controlled, each with its own position sensor and its own solenoid output. The control page shows only after an output is set to "VVT intake/exhaust cam solenoid" [help: settings-vvt, output_functions-vvt_exhaust_intake_cam_solenoid]. Tune name prefixes: CamPos 1 to 4 (sensor), VVT1 to VVT4 (control) [maps: CamPos 1 Enable, VVT1 Enable].
- Targets are tables: `VVT Intake Target Table` and `VVT Exhaust Target Table` (166 maps each), in degrees of cam angle, -100 to 100 [mtune: ecuSettingsDefinitions.xml]. In base maps X is RPM [61], Y MAP [20] (137 maps) or TPS [19] (20 maps) [maps: VVT Intake Target Table data].
- On/off cams with two fixed positions (VTEC style) do not use this control. Use a User output [help: settings-vvt, output_functions-vvt_exhaust_intake_cam_solenoid].
- Position 0 is the unaffected cam position, normally fully retarded. Sensor direction Normal: higher position or target = more advanced. Inverted: higher = more retarded [help: settings-vvt, settings-vvt-cam_position_inputs]. The setting is `VVT1 Direction`: its tooltip is exactly this Normal/Inverted choice, offered for tuning a cam "backwards" [mtune: helpDef.eng.xml]. It holds 0 in 110 maps and in the default tune, 1 in 56; 0 = Normal is inferred from the option order [maps: VVT1 Direction].
- The help warns that wrong VVT settings can cause serious engine damage; check valve to piston clearance across the whole target range yourself [help: settings-vvt].
- Log channels: Intake cam 1 position [188], ctrl duty [192] (-100 to 100%), Intake cam target angle [198] [log]; exhaust cam 1 is 189, 193, 199. Since 1.161/1.162: cam active [1404 to 1407], target error [1667 to 1670]; PID terms from 1043 [mtune: ecuRealtimeDataDefinitions.xml]. A position of 999.9 (raw 9999) is defined as "Invalid"; the sample log of an engine without cam sensor holds it constantly [mtune: ecuRealtimeDataDefinitions.xml] [log].

## 2. Cam position inputs

Page: VVT, cam position inputs. Per cam [help: settings-vvt-cam_position_inputs]:

- Enable position sensor (`CamPos n Enable`): needed for the RealTime values and for control.
- Source: Digital input (own sensor) or Trigger CAM input (shared with the trigger system's CAM/HOME sensor). One cam normally shares the HOME input; every further cam needs a free digital or VR input. The tune holds `CamPos 1 Source` 0 in 129 maps and 1 in 37; the help and tooltip list Digital input first, but which number is which is not confirmed [maps: CamPos 1 Source] [mtune: helpDef.eng.xml].
- A shared cam input only shares the signal: the trigger system must still be configured correctly in both the trigger and the VVT settings [help: settings-vvt].
- Wheel type (`CamPos n TrigSys`): even teeth, N-1 and 8-1 missing tooth (separate triggers since 1.140), N+1 extra tooth, and many engine specific patterns (Coyote, BMW M62, S65, Nissan VQ and VK, Toyota, Subaru, Volvo, VW 1.8T cam, and more). The list on the page is the authority [help: settings-vvt-cam_position_inputs, software_releases-1_140].
- Teeth count: for wheels with a variable tooth number [help: settings-vvt-cam_position_inputs].
- Offset (`CamPos n Offset`): shifts the measured angle to make the zero position. Single solenoid cams: zero when no control signal is applied. Dual solenoid (VANOS): use the pulse test to drive the cam to its end stop, then set the offset for about 0 there [help: settings-vvt-cam_position_inputs]. Values between -360 and 360 preferred [help: settings-vvt]; the setting accepts -720 to 720 [mtune: ecuSettingsDefinitions.xml].
- Filter level (`CamPos n Filter`): higher = slower and more stable. 4 to 6 suits most; start at 1 to see real readings at high rpm [help: settings-vvt-cam_position_inputs]. Range 1 to 16. Base maps: 1 in 80, 4 in 71 [maps: CamPos 1 Filter] [mtune: ecuSettingsDefinitions.xml].
- Allow missing gap overlap (`CamPos n AllowOverlap`, 1.142) and crank tooth offset (`CamPos n ResetTooth`, 1.145): for cams whose teeth overlap the crank's missing gap or reference. Turn overlap off while setting the offset; turn it on if the angle wraps at 0 [help: settings-vvt-cam_position_inputs, software_releases-1_142, software_releases-1_145]. `ResetTooth` is "crank tooth offset": its tooltip has the same text; 0 to 50 teeth [mtune: helpDef.eng.xml, ecuSettingsDefinitions.xml].
- If the cam angle jumps by 360 degrees between starts, the HOME signal is missing from the trigger system; it is needed for engine phase [help: settings-vvt].

## 3. Check the position signal

Do this with all cam solenoids off and, if possible, with fuel and ignition off on the starter [help: settings-vvt].

1. VVT control disabled.
2. Log the cam position channels.
3. Crank or run: the value should be stable. If it moves more than 5 to 10 degrees, the trigger pattern or wiring is wrong. Use Diagnostics, Trigger logger and compare with the vendor patterns [help: settings-vvt].
4. Set the offset so the idle reading sits near 0.

Error 15 appears if a sensor is enabled and the position is invalid, or if control is enabled with no valid sensor. A non-VVT engine that shows it has a VVT output still active or a position sensor still enabled [help: information-error_codes-15]. 1.119 hides VVT errors when no VVT is enabled; 1.154 fixed an enabled but unused output raising the error [help: software_releases-1_119, software_releases-1_154].

## 4. Solenoid test and limits

Page: VVT, control (per cam). Needs control disabled [help: settings-vvt-control_intake_or_exhaust_cam].

- Pulse test: test duty at the page's PWM frequency, for a set length (0.01 to 10 s). Duty range -100 to +100: -100 fully retard solenoid, 0 off, +100 fully advance solenoid [help: settings-vvt-control_intake_or_exhaust_cam] [mtune: ecuSettingsDefinitions.xml].
- Two hardware types [help: settings-vvt]. Single solenoid per cam (most common): low duty moves the cam one way and high duty the other, so the cam holds at a mid duty, not at 0 (inferred). Dual solenoid (one advance, one retard, e.g. VANOS): negative duty drives the retard solenoid, positive the advance one (inferred from the test duty scale). Tune: `VVT1 Test duty`, `VVT1 Test length`, `VVT1 Enable Testmode` [maps: VVT1 Test duty].
- Use it for: solenoid direction, min and max duty, max angle. In the help example +60% duty moved the cam to 48.3 degrees, and movement began around 50% duty; the help then sets min duty 36 and max 90, calling 36 "just a random example" (it does not explain 36 from the 50%). A smaller range gives faster, better PID [help: settings-vvt].
- Direction wrong on a dual solenoid cam: swap the outputs in output config; sensor direction changes what you see [help: settings-vvt].
- Min PWM duty, max PWM duty: single solenoid usually 0 and 100%, or the duty where the solenoid starts to act. Dual solenoid (VANOS) min is negative. Both -100 to 100. In base maps: min -80 (67 maps), -100 (38), 0 (20); max 80 (69), 100 (63); default tune -100 and 100 [help: settings-vvt-control_intake_or_exhaust_cam] [maps: VVT1 Min Duty, VVT1 Max Duty] [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save]. The `VVT1 Min Duty` tooltip describes a minimum cam angle instead; trust the help page [mtune: helpDef.eng.xml]. Some maps hold min above 0 (e.g. 65 and 85 on an N54 tune); this is a different holding window for that solenoid [maps: VVT1 Min Duty].
- Min and max controllable angle: min usually 0, max a few degrees short of the mechanical stop; forcing against a stop damages it over time. Range -100 to 100 degrees. Base maps: min 3 (98 maps) or 0 (50); max 37 (99 maps, and the default tune), otherwise for example 22 or 45 [help: settings-vvt-control_intake_or_exhaust_cam] [maps: VVT1 Min Target Angle, VVT1 Max Target Angle] [mtune: ecuSettingsDefinitions.xml]. The 37 default is not a value for your engine. Some actuators dislike the 0 stop; use a small positive minimum.
- Duty correction table (`VVT1 Duty Corr Table`): corrects duty for voltage or another source (1.116) [help: settings-vvt-control_intake_or_exhaust_cam, software_releases-1_116].
- PWM frequency: start with the OEM frequency; if unknown, 125 Hz is a start. Range 20 to 5000 Hz. Base maps hold 50 Hz in 112 (and the default tune) and 125 in 11 maps; 65535 in 8 maps is outside the range, so unset [help: settings-vvt] [maps: VVT1 Freq] [mtune: ecuSettingsDefinitions.xml]. External flyback diodes are needed on some set-ups [help: settings-vvt-control_intake_or_exhaust_cam].

## 5. Control and PID

- Enable control per cam (`VVT1 Enable`; 45 of 166 base maps) [maps: VVT1 Enable]. Test by a small target change at idle (about +10 degrees) while logging duty and position [help: settings-vvt].
- Gate conditions (each optional): min RPM (1.129), min CLT, min oil temperature (1.161; fixed for BMW BSD oil sensors in 1.162), min runtime (1.157). CLT and oil have a built-in 3 degC hysteresis. Realtime values show whether each cam control is active (1.161) [help: settings-vvt-control_intake_or_exhaust_cam, software_releases-1_129, software_releases-1_161, software_releases-1_162]. Tune: `VVT1 Min RPM`, `VVT1 Min CLT`, `VVT1 Min OilTemp` (10 base maps), `VVT1 Min Runtime`.
- Oil temperature changes response: a PID tuned warm may not work cold [help: settings-vvt]. Min oil and CLT gates are the control for that.
- PID: fixed or tables (1.161; `VVT1 PIDTables Enable`, `VVT Intake PID P/I/D Gain Table` in 10 maps) [help: settings-vvt-control_intake_or_exhaust_cam, software_releases-1_161] [maps: VVT1 PIDTables Enable]. The I term resets to zero when control is disabled. D is subtracted from the output with filtered error change [help: settings-vvt-control_intake_or_exhaust_cam]. PID wind-up fixes were made in 1.129 [help: software_releases-1_129].
- PID frequency (1.148): the help says never faster than the PWM frequency and calls 100 to 200 Hz good for most controllers. Range 20 to 250 Hz [mtune: ecuSettingsDefinitions.xml]. Base maps and the default tune hold 20 Hz (162 of 166 maps), with PWM at 50 Hz in most; the two statements disagree, and the help text of that option mentions "boost control" in error [help: settings-vvt-control_intake_or_exhaust_cam, software_releases-1_148] [maps: VVT1 Ctrl Freq].
- Feed-forward (1.127; `VVT1 FF Table`): a duty added before the PID terms, for a known holding duty. The I limiter (1.157): Default (actuator min and max), table bidirectional around the feed-forward, table positive only [help: settings-vvt-control_intake_or_exhaust_cam, software_releases-1_127, software_releases-1_157] [maps: VVT1 FF Enable, VVT1 ILimiter Enable].
- Gains 0 to 3000 (tables 0 to 1000), 0.1 steps [mtune: ecuSettingsDefinitions.xml]. Default tune P 20, I 10, D 5; base maps with VVT mostly P 20 or 10, I 10 or 5, D 5 or 0; 62 maps hold P 0 and 65 hold I 0. Gains are %/100 as other PID tables show; error in degrees, logged as target error [help: information-pid_control] [maps: VVT1 P Gain, VVT1 I Gain, VVT1 D Gain] [mtune: default.MaxxECU-save].
- The tune holds `VVT1 Ctrltype` (2 in 143 maps and the default tune, 0 in 15, 1 in 8) which neither the help nor the tooltips describe; do not guess its meaning [maps: VVT1 Ctrltype].
- RealTime values: PID terms (1.133), "VVT target error" (1.162); log them while tuning [help: software_releases-1_162, software_releases-1_133].
- Fixed bugs worth knowing for old firmware: VVT stopped after the 1.127 update if feed-forward was off (fixed 1.128); VVT could stay dead until restart after first enabling the outputs (fixed 1.136); PID tables cleared by "Clear unused tables" in a manual firmware update (fixed 1.162) [help: software_releases-1_128, software_releases-1_136, software_releases-1_162].

## 6. Error settings

Page: VVT error settings (1.149) [help: settings-vvt_error_settings, software_releases-1_149].

- Sensor error delay: seconds before error 15 (VVT position sensor error). Range 0.1 to 20 s. Base maps and default tune: 10 [maps: VVT Error Sensor Delay] [mtune: ecuSettingsDefinitions.xml].
- Max position error: degrees from the target table that raises error 16 (VVT control error); with a position error delay before the code is set. Ranges 0.1 to 20 degrees and 0.1 to 20 s. Base maps and default tune: max error 10 degrees, delay 5 s [maps: VVT Error Control Max Error, VVT Error Control Delay] [mtune: ecuSettingsDefinitions.xml].
- What error 16 does besides setting the code is not documented: the help says only "unable to move the cam to the target" [help: information-error_codes-16]. Whether VVT stops on error is unknown.
- Fail state of the solenoid at power loss is mechanical, set by the oil control valve design, not by the ECU [assumed].

## 7. Flaws to look for

- Cam position channel not stable at cranking, but control enabled anyway.
- Offset not 0 with no control signal (single solenoid) so targets are shifted.
- Min and max controllable angle left at the default 3 and 37 degrees; max angle at or beyond the mechanical stop; min duty 0 on a dual solenoid cam (cannot retard).
- Sensor direction inverted without the targets being inverted.
- PID frequency above the PWM frequency; PWM frequency left at 65535.
- Targets larger than the engine allows near TDC overlap at high load, and a target table not smooth in the transitions (the PID sees steps).
- No min CLT, oil or RPM gate: the cold, oil starved cam is commanded to move.
- Error 15 or 16 delays raised to hide an instability.
- Intake and exhaust targets that together shorten valve to piston clearance.

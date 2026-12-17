# MaxxECU: tune problems reported by MTune

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What MTune reports
- 2. The problems, one by one
- 3. Which ones `maxxecu_tune.py check` covers

## 1. What MTune reports

MTune blinks the red label "configuration problem detected!" in Diagnostics, Tune problems, when the tune it holds breaks one of the rules below. The example on the help page is two inputs set to the same source (two front vehicle speeds) [help: settings-diagnostics-tune_problems]. These are tune-file problems, not ECU error codes: for codes see [error-codes.md](error-codes.md).

## 2. The problems, one by one

| MTune text | Meaning | What to change |
| --- | --- | --- |
| AIN class used on 2 inputs | Two analog inputs hold the same AIN class | Leave the class on one input [help: settings-diagnostics-tune_problems-ain_class_used_on_2_inputs] |
| Analog / digital input conflict | An input has an analog function and is then switched to digital, or both kinds are assigned to it | Disable the old function before changing the input type [help: settings-diagnostics-tune_problems-analog_digital_input_conflict] |
| Channels assigned by multiple sources | AIN, DIN or CAN inputs write the same ECU channel | One source per channel [help: settings-diagnostics-tune_problems-channels_assigned_by_multiple_sources] |
| Pulse function used on 2 inputs | The same pulse input function on two inputs | One input per function [help: settings-diagnostics-tune_problems-pulse_function_used_on_2_inputs] |
| Output function used on more than 4 outputs | At most 4 outputs may share one function | Cut back to 4 [help: settings-diagnostics-tune_problems-output_function_used_on_more_than_4_outputs] |
| Input function assigned to an unavailable input | A tune from another generation or a bigger ECU enables an input this ECU lacks (the example is a GEN1 DIN anti-lag input on GEN2, which has pulse inputs) | Disable the input; the prompt does it directly since 1.160.2 [help: settings-diagnostics-tune_problems-input_function_assigned_to_an_unavailable_input] |
| Output set on an unavailable output | Same cause for outputs (example: boost solenoid on GPO 30 of a PRO tune written to a RACE) | Go offline, set the ECU type to the bigger model, set that output to Disabled, reconnect, write the tune [help: settings-diagnostics-tune_problems-output_set_on_an_unavailable_output] |
| Invalid engine firing order | A cylinder is missing or used twice | Fix `Engine Fireorder 1` to `12` [help: settings-diagnostics-tune_problems-invalid_engine_firing_order] |
| Ignition cylinder angle trim problem | Trims made in old MTune ignored the firing order | Check the trims; dismiss if they are as intended [help: settings-diagnostics-tune_problems-ignition_cylinder_angle_trim] |
| Wasted spark not supported on 1 cylinder engines | Cylinder count 1 with wasted spark | Set 2 cylinders (cylinder 2 a dummy) and use ignition output 1 [help: settings-diagnostics-tune_problem-1cyl_wastedspark] |
| No secondary injector outputs | Staged injection on, no output set to Secondary injector | Assign the outputs in Output config, or switch staging off [help: settings-diagnostics-tune_problems-no_secondary_injector_outputs_set] |
| Primary injector flow tracking has an invalid value | MTune 1.144 and earlier stored a flow table choice that ignored the table; since 1.145 it shows as INVALID | Choose fixed flow with default pressure compensation, or the fourth option (flow table) [help: settings-diagnostics-tune_problems-primarly_injector_flow_tracking_invalid] |
| TracMod no longer supported | Old Traction CAN module enabled; support ended in 1.154 (1.153 was the last) | Disable it [help: settings-diagnostics-tune_problems-discontinued_tracmod_support] |
| Known CAN conflict | Enabled CAN protocols use overlapping IDs | A dual-CAN ECU (PRO, GEN2 TRACK, RACE) with the devices on separate buses; list in [can.md](can.md) [help: settings-diagnostics-tune_problems-known_can_conflict] |
| Memory almost full / fragmented | Settings and table memory over 93 %, or fragmented; the logger memory is not involved | Shrink tables or drop True 4D, then Reorganize memory (Configuration, Manual firmware update, table memory usage) [help: settings-diagnostics-tune_problems-memory_almost_full_or_fragmented] |
| Location Access Turned off | Windows location permission is off, so MTune cannot scan for GEN2 WiFi ECUs | Turn it on in Windows privacy settings [help: settings-diagnostics-tune_problems-location_permission_turned_off] |

## 3. Which ones `maxxecu_tune.py check` covers

Rules present in the script: AIN class twice, pulse function twice, output function on more than 4 outputs, firing order, 1-cylinder wasted spark, INVALID injector flow tracking (primary and secondary), TracMod from 1.154, DIN functions on a GEN2 ECU. A repeated DIN function is a warning in the script; MTune lists it as a configuration problem.

Missing from the script:
- Analog / digital input conflict.
- Channels assigned by multiple sources, beyond repeated DIN functions (AIN with CAN or DIN on one channel).
- Input function on an unavailable input for any pair other than DIN on GEN2.
- Output set on an unavailable output (the script lists it as not checked).
- Staging enabled with no secondary injector output (listed as not checked).
- Known CAN conflict by OEM protocol (listed as not checked; `can_checks` covers other CAN rules).
- Memory over 93 % (only MTune can tell).
- Ignition cylinder angle trim from old MTune (depends on the MTune version that wrote the trims).

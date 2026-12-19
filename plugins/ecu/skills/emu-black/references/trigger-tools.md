# EMU Black: trigger, timing light and scope tool

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [trigger.md](trigger.md); the sections below were moved here unchanged.

## Setting the base angle with a timing light
Vendor procedure for V3 [pdf: howto-trigger p2-p9; guide3 p78-p88; help: Ignition#Triggers]:
1. Engine at TDC cyl 1; mark pulley and cover; timing light on the HT lead of cylinder 1 (never on the coil control wire).
2. `Ignition/Coils/Ignition Outputs`: set Spark distribution and Coils type; test the coil with `Tools/Output Test`, `Ignition Out 1`.
3. Set sensor types in `Sensors and inputs/Digital inputs`, trigger type and CAM 1 pattern, then open the scope and crank to confirm decoding.
4. `Ignition/Firing order` plus `Ignition/Coils/Ignition Outputs` assign cylinders to outputs (V3 wiring need not follow firing order).
5. Enable `Ignition angle lock`, `Locked angle` 0, start from First trigger tooth 2 and Trigger angle 60 (theoretical). Set Disable fuel delivery to avoid flooding.
6. Crank, aim the light at the TDC mark. No flash at the mark: step First trigger tooth (each step moves one pitch, 30 deg in the 12-tooth example, 6 deg on 60-2).
   Then trim with Trigger angle until the marks coincide.
7. Check with another lock value, for example 10: cranking spark moves 10 deg earlier. Remove the lock afterwards, or it stays locked during mapping.
8. If the spark falls in the intake stroke (backfire in the exhaust or intake, stall in cranking): enable `Invert phase`.
Graph RPM, MAP, Trigger sync status, Trigger error, CAM sync trigger tooth, Executed sparks count while cranking [pdf: howto-trigger p5].

## Scope tool
Capture: set sensor types and trigger, click the blue arrow, crank; the progress bar fills with the buffer. A stuck bar means no pulses on Primary trigger, CAM 1 or CAM 2.
Without a primary signal CAM traces are not shown either [pdf: guide3 p54, p77; help: MiscElements#log_Scope]. 
Files: `.emubscp3` for V3 [pdf: guide3 p6, p75]. Five sections: primary, CAM#1, CAM#2, ignition outputs, injection outputs. Title bar:
number of teeth, first tooth, trigger angle, cylinders, phase inversion, firing order, ignition angle at capture, file path [pdf: guide3 p54].
The help's VQ35 sample title (image `Scope/scope1.png`) reads "Num tooth: 12, First trigger tooth: 9, Trigger angle: 55, Num cylinders: 6",
as in the VQ35 preset; its CAM#1 trace is RISING although the help requires falling for VQ35 and the preset uses falling
[help: MiscElements#log_Scope; client: XML/triggers/NISSAN VQ35.xml].

| Section | Elements the vendor documents [pdf: guide3 p55-p56] |
|---|---|
| Primary | selected edge (Falling or Rising); thick red line = decoder sync point (for example the gap); red circle on it = cycle sync point; red lines = used pulses, gray = ignored (multitooth types, needs Take skipped edges on scope); primary tooth index over the full cycle |
| CAM#1 | edge; blue circle = CAM 1 sync point; pulse angle 0..720; factor between consecutive teeth |
| CAM#2 | edge; green circle = CAM 2 sync point; pulse angle 0..720; nearest primary tooth |
| Ignition | dashed line = expected spark angle; green = cylinder TDC; blue = dwell with its value; real spark angle; cylinder index |
| Injection | green = TDC; horizontal line = injector open period, purple circle = start of injection; time in ms; end angle before TDC |

Reading a trace as the vendor documents it:
- Good: lines for all three wheels appear and the primary pattern matches the wheel. How-to example: drag a selection from the first secondary edge to the last primary
  edge before the next secondary edge; the readout shows NE = 24 for a 12-tooth wheel, which is 12 teeth x 2 revolutions per cycle [pdf: howto-trigger p4].
  Selection readout fields: t, ts, te, dt, RPM, NE (edge count) [help2: scope.html].
- Bad, missing-tooth wheel with the wrong edge: the gap looks smaller than the decoder expects, so decoding fails [help2: ignition_triggerEdge.html].
- Bad, cam wheel: with the wrong edge all teeth look evenly spaced and a factor decoder cannot find the stroke; the other edge shows unequal gaps [help2: ignition_triggerEdge.html].
- Bad, multitooth primary: cam edge landing on a used primary edge (in the vendor image the green cam line sits on a red primary line); correct has maximum separation [help2: ignition_triggerEdge.html].

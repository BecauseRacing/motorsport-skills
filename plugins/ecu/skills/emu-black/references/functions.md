# EMU Black: user functions (Fn 1 to Fn 12)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- What functions are and what they replace
- Limits and evaluation
- Function parameters and actions
- Operators
- Operands: channels, units, bitfields
- What a function can drive
- Storage in the project file
- Worked examples
- V2 and Classic differences
- Flaws to look for

Outputs, timers and table switching that consume functions are in [outputs.md](outputs.md) and
[outputs-other.md](outputs-other.md). Switch sources of other kinds are in [inputs-switches.md](inputs-switches.md).
The log channels used as operands are in [log-channels.md](log-channels.md).

## What functions are and what they replace

The EMU Black has no scripting language. Its only user-programmable logic is 12 boolean "functions", each a condition built from
operators over log channels. A function result is 0 or 1; it can drive an output, act like a switch for any strategy, set a rev
limiter value, add an ignition correction or raise the check engine light [pdf: guide3 p33-34; help: Functions#Functions].
Anything needing arithmetic on channels, a stored variable beyond a latch or toggle, or a table lookup has no equivalent;
use a PWM table, a Frequency table or a custom correction table in the strategy instead
([outputs.md](outputs.md), [fuel.md](fuel.md), [ignition.md](ignition.md)).

Functions replace the V2 "parametric outputs" (and virtual outputs); the V3 operands are any log channel instead of a fixed
list of about 96 [pdf: migration p12; enum2: paramOutputVar]. Menu: Functions, items "Fn 1" to "Fn 12" [menu: Functions/Fn 1,
Functions/Fn 12].

## Limits and evaluation

- 12 functions share one pool of 32 operators. The help gives 32 operators for the 12 functions, the migration guide says
  the 12 functions "utilize 32 operators", and the guide's "32 available types" means the same 32 (only 19 types exist)
  [help: Functions#Functions; pdf: migration p12, guide3 p33]. The R32 project holds exactly 32 operator records for all
  12 functions, each function pointing into them by start index and count [maps: AUDIA3_R32_BUB_FW_3_057_V1]. The help
  dialog title "free operators 29/32" for a function with 3 operators fits this but does not prove it alone (image
  functions_definition_window). So the limit is 32 operators in total, not per function. Operator types documented: 19
  (below); the migration guide lists 18 (no Hysteresis) [pdf: migration p12].
- Function name: up to 8 characters; shown wherever a function can be selected [pdf: guide3 p34].
- Evaluation: sequential from F1 to F12, so a function may use the result of a lower-numbered one in the same pass; the rate is
  25 Hz, same as the log channels, so a change reaches the output up to 40 ms late [help: Functions#Functions; pdf: guide3
  p35]. A higher-numbered function used as an operand probably gives the previous pass value [assumed]; keep dependencies
  ascending.
- Monitor: log channels "Fn 1" to "Fn 12" (on/off, group Outputs) and status bar fields F1 to F12 (green = 1) [logdef: fn1, fn12; pdf: guide3 p35]. The log value is 0 or 1 whatever the action [pdf: guide3 p34].
- Each operator's delays are in seconds with 0.1 s as the default shown (dialog shows "0,1 s") [help: Functions#Functions] (images
  functions_testingoperators, functions_compareOperators).

## Function parameters and actions

| Field | Meaning |
| --- | --- |
| Function name | up to 8 characters |
| Output | an ECU output, or "Virtual" when the function is only logic or feeds a strategy or action [pdf: guide3 p34] |
| Invert output | turns the output on when the result is false; the logged function value is not inverted [help: Functions#Functions] |
| Action | see below |
| Value | the parameter of the "Set rev limiter" and "Set ignition correction" actions |

Actions [pdf: guide3 p34; help: Functions#Functions]:
- "Set output only": sets the assigned output; with Virtual only the function value changes.
- "Set rev limiter": while the function is 1 a rev limit equal to Value is active. When several sources limit, the lowest RPM wins.
  Log: "Rev. limiter target source" = "User function" 6 [help: Functions#Fn1].
- "Set ignition correction": while the function is 1, adds the Value correction; negative = retard, positive = advance. Log flag "I.User fn
  correction" [help: Functions#Fn1; logdef: userFnIgnCorr].
- "Set check engine": while the function is 1 the check engine light is activated; log flag "User fn check engine flag" [logdef:
  userFnCheckEngineFlag]. The light output and fail list are in [protection.md](protection.md).
- A function with a real Output always sets that output as well as running its action [pdf: guide3 p34].
- The units and range of Value per action are not documented in the text. The sample dialog shows "Value: -50" greyed out for "Set output
  only" [help: Functions#Functions] (image functions_definition_window). Test: set an action, read the log channel of the
  strategy it drives.

## Operators

Operators of one function are grouped: operators in a group are joined by AND, groups are joined by OR; the function is 1 when any
group is entirely true. Move up / Move down shifts an operator between groups; right-click offers Remove operator and Remove all
operators [pdf: guide3 p35; help: Functions#Functions]. A value is true when non-zero, false when zero [pdf: guide3 p35].

True delay and False delay (seconds) on a delaying operator: the condition must hold for the delay before the operator output
changes state [pdf: guide3 p35]. The help lists the two delays on Testing, Comparing, Logic and Bitwise operators only
[help: Functions#Functions].

| Class | Operator | Operands | Returns 1 when |
| --- | --- | --- | --- |
| Testing | Is True | Channel #1, delays | channel non-zero |
| Testing | Is False | Channel #1, delays | channel is 0 |
| Comparing | Equal, Not Equal, Less, Less or Equal, Greater, Greater or Equal | Channel #1, Constant, delays | channel compared with the constant |
| Logic | And, Or, Xor | Channel #1, Channel #2, delays | both non-zero; at least one non-zero; exactly one non-zero |
| Bitwise | And bitwise, Xor bitwise | Channel #1, Constant (16 bit), delays | bitwise AND / XOR of channel and constant is non-zero (used to test flags) [assumed result rule; the help says it "performs operations on bits"] |
| Signal | Flash | Channel #1, Time on, Time off | channel true: alternates 1 for Time on and 0 for Time off; channel false: 0 at once |
| Signal | Pulse | Edge (Rising / Falling), Channel #1, Count, Time on, Time off, Retrigger | N pulses after the chosen edge; Retrigger decides whether an edge during a burst restarts it (dialog shows "Do not retrigger") |
| State | Set-Reset latch | Set channel, Reset channel, Default state | set true and reset false: 1; set false and reset true: 0; both true: 0; both false: previous value; Default state is the value after power-up |
| State | Toggle | Edge, Toggle channel, Set channel, Reset channel, Default state | flips on each chosen edge; Set channel forces 1, Reset channel forces 0 (reset wins) |
| Change | Changed | Channel #1, Threshold, Time on | pulse of Time on when the channel moves by more than Threshold; the new value then becomes the reference |
| Hysteresis | Hysteresis | Channel #1, Polarity, Lower value, Upper value | polarity "Above upper value": 1 once the channel exceeds Upper value, stays 1 until it falls below Lower value; "Below" is the mirror |

[pdf: guide3 p35-37; help: Functions#Functions ; pdf: migration p12]

- Toggle table, rising edge: no set, no reset gives a state change on a rising edge and keeps the state on a falling edge; set true
  and reset false gives 1; reset true gives 0 whatever Set is, so reset wins [help: Functions#Functions].
- Dialog examples: Hysteresis on "Analog 4" lower 2 V upper 3 V; Changed on "Analog 4" threshold 1 V, Time on 1 s; Flash on
  "Switch 1" 1 s / 1 s; Pulse on "CAN Switch 3" rising, count 1, 1 s / 1 s [help: Functions#Functions] (images). Constants are typed in
  display units (V, °C, %), not raw counts [same images].
- The operator type is stored as a number. The CAN-switch operator of the "Launch" function holds 0, read as Is True. The order Is True,
  Is False, Equal, Not Equal, Less, Less or Equal, Greater, Greater or Equal, then the rest, follows the help order and is consistent with
  the sample (5 and 7 next to RPM and PPS); the codes above 7 are not documented [maps; assumed].

## Operands: channels, units, bitfields

- Any log channel can be an operand: "Channel #1/#2" are chosen from the logging channels [help: Functions#Functions]. Function
  results Fn 1 to Fn 12, switch states (Switch 1..3, User switch 1..8, CAN Switch 1..20, MUX switch, Latching SW, BT switches)
  and flags are channels too [logdef: fn1, canSwitch1; help: Functions#Fn1].
- The project file stores the channel as a number. In the one sample it matches the `guid` attribute of a log definition
  symbol: 20 = RPM, 23 = PPS, 196 = CAN Switch 15, plausible for functions named "intake f" and "Launch" [logdef: RPM, PPS,
  canSwitch15; maps: AUDIA3_R32_BUB_FW_3_057_V1] [assumed]; the mapping rests on this one map. Guids differ between log definitions
  (`analogIn4` is guid 4 in version3_000.xml, 6 in 3_061 [logdef: analogIn4]), so decode with the Log definition of the
  project's version.
- Units: a log channel is stored as raw/divider (for example PPS and TPS divider 10, Vehicle Speed divider 16, Battery voltage
  divider 37, Lambda 1 divider 1024) [logdef: PPS, TPS, vssSpeed, Batt, wboLambda]. Whether the operator's stored `value` is in
  raw or display units is not settled by the sources; the R32 sample holds RPM 3900 and PPS 100 [maps]. Test: set a constant
  with a divider-10 channel in the client and read the stored value.
- Bitfield and enumeration channels: the help lists all of them in each Fn 1 to Fn 12 item (the items are identical apart from
  their own name) [help: Functions#Fn1]. Bit values for And bitwise masks:

| Channel | Bits (value) |
| --- | --- |
| Trigger error | TOOTH OUT OF RANGE 1, UNEXPECTED MISSING TOOTH 2, CAM SYNC ERROR 4, CAM SYNC ERROR TOOTH OUT OF RANGE 8, FALSE SEC TRIGGER FILTERED 16, FALSE PRIM TRIGGER FILTERED 32, FALSE CAM2 TRIGGER FILTERED 64 |
| Check engine code | CLT 1, IAT 2, MAP 4, WBO 8, EGT1 16, EGT2 32, EGT ALARM 64, KNOCK 128, FF SENSOR 256, DBW 512, FPR 1024, DIFF CTRL 2048, DSG 4096, EWG 8192, OILP 16384 |
| Engine protection code | CLT 1, EGT 2, FPRD 4, OILTL 8, OILTH 16, OVEB 32, STT 64, OILP 128 |
| Fuel cut source 1 | TC 1, Idle 2, LC 4, Rev limiter 8, Flat shift 16, Pit limiter 32, ALS 64, Rolling start 128, Gear shift 256, Overboost 512, Oil press. cut 1024, Stuck throttle 2048, Start / stop 4096, Overrun 8192, Overpressure 16384 |
| Fuel cut source 2 | Per inj. cut 1, Cycling idle 2, Cut over RPM 8 |
| Spark cut source | TC 1, Idle 2, LC 4, Rev limiter 8, Flat shift 16, Pit limiter 32, ALS 64, Rolling start 128, Gear shift 256, Overrun 512, Cycling idle 1024, DSG 2048 |
| Knocking cylinders | CYL 1 1, CYL 2 2, CYL 3 4, CYL 4 8, CYL 5 16, CYL 6 32, CYL 7 64, CYL 8 128 |
| Paddle hold switches | Paddle up 1, Paddle down 2, N switch 4, R switch 8 |
| Active timers | Timer 1 active 1, Timer 2 active 2, Drag timer active 4 |
| AUX otuputs / INJ outputs | AUX 6 = 1, AUX 5 = 2, AUX 4 = 4, AUX 3 = 8, AUX 2 = 16, AUX 1 = 32 / INJ 1 = 1 to INJ 6 = 32 |

[help: Functions#Fn1]

- The Log definition lists lack some masks the help prints: `checkEngine` has no DSG (4096, list value 13) and `ignError`
  no CAM SYNC ERROR entries (4, 8) [logdef: cel, ignError]; the client cannot name those bits.
- Constants are 16 bit, so flag words wider than 16 bits cannot be tested [help: Functions#Functions] (bitwise: 16 bits constant).
- Enumerations useful as Equal / Not Equal operands: ECU State (UNKNOWN 0, INACTIVE 1, CRANKING 2, AFTERSTART 3, RUNNING 4, DELAYED
  TURN OFF 5), LC State, ALS state, Idle state, DBW Target source, Overrun status, Trans-brake state, Nitrous stage 1 / 2 state, CANBUS
  State, ECU reset cause, table indexes ("Table 1" 0, "Table 2" 1). The one-bit flags (every "F.xxx correction" and "I.xxx
  correction", "Fuel Cut", "Shift light", "Idle control active", "Brake pedal switch", "Clutch pedal switch", "AC Clutch", ...)
  read NO 0 / YES 1 [help: Functions#Fn1].

## What a function can drive

1. Outputs: set the Output field (a pin or Virtual) [pdf: guide3 p34].
2. Strategies, as a switch: 88 menu parameters (87 variables) accept a function. In the switch-type lists (`switches`,
   `switchesTbl`, `switchesTblFF`, `switchesPaddle`, `switchesIdle`, `switchesPlusCANBUS`, `analogInputsWihtSwitches`,
   `analogInputsWihtSwitchesRotary`) Fn n has value 19 + n (20..31); in the trigger-type lists `fuelCorrTrigger`,
   `timerTrigger`, `outputsOnlyFunctions`, `dragRaceTrigger`, `csbOutputControlOptions` it has value n (1..12) [enum: switches,
   switchesTbl, switchesPaddle, analogInputsWihtSwitchesRotary, fuelCorrTrigger, timerTrigger, outputsOnlyFunctions,
   dragRaceTrigger, csbOutputControlOptions]. A third numbering: the CAN switch board switches and CAN keypad keys (23
   parameters, list `spCANSW`) offer "Fn 1 (only for indicators)" to "Fn 10 (only for indicators)" = 200..209, no Fn 11, 12
   [enum: spCANSW]. Parameters (menu path, display name):
   - Sensors and inputs: Switches/Clutch, brake (Brake pedal switch input, Clutch pedal switch input), Latching switch 1 input,
     Rotary switch input 1 to 5, Pressure/Parameters (Oil pressure sensor input), VSS and Gearbox: Paddle shifters (Paddle up
     input, Paddle down input, N switch, R switch), Gear lever (Shift up switch, Shift down switch).
   - Fueling: Custom corr. 1 to 3 condition, Short term trim Disable switch. Ignition: Custom corr. 1 to 3 Condition, Rev limiter
     switching input, CAN BUS target control. Overrun: Disable switch. Idle: Activation switch, Cycling idle Activation input,
     Airflow custom correction Activation intput.
   - Outputs: AC clutch Activation input, Coolant fan "Forceed on input", Tacho Multiplier switch, PWM 1 / PWM 2 Activation function.
   - Boost: Tables switch, Disable solenoid func. DBW: Switch source. Traction control: Activation switch.
   - Sport: Rev matching Enable input, Trans-brake Activation input / Bump button / Creep button, ALS Activation input / Tables
     switch, Diff control Enable switch / Handbrake input, Gear shifts Ext. controller up and down shift, Launch ctrl. Activation
     input, Pit limiter Activation input, Rolling start Activation input. DBW: Disable otuput func. (`timerTrigger`, value n).
     Nitrous: system activation, Stage 1 and Stage 2
     Activation function.
   - Tables switching: all nine selectors. Timers: Drag race timer trigger and activation switch, Timer 1 trigger, Timer 2 trigger.
   - DSG Gearbox: Paddle UP and DOWN input. Other: Cruise control Set / Cancel, Resume, Speed+, Speed- inputs, Delayed turn off
     Turn off condition, Internal buzzer function, Start/Stop Start switch input and Stop switch input.
   - CAN, Serial: Sport mode, Reverse gear switch, 4WD switch, Front diff. lock switch, EVO X spray indicator, switch board LED
     output 1 to 4 control, keypad Brightness switch.
   [def: acActivation, pwmTrigger, tblsVE, timer1Trigger, dtoTurnOffCondition,
   buzzerFunction, lcActivationInput]
3. Rev limiter value, ignition correction, check engine light (actions above).
4. Other functions and timers, through their channel: "Fn n" is a channel for operands, and a timer trigger turns a function into
   fuel, ignition and boost corrections over time ([outputs-other.md](outputs-other.md)).

## Storage in the project file

Everything in this section comes from one readable V3 project, the R32 base map; neither the guide nor the help describes
the stored form. Attribute values are observed [maps: AUDIA3_R32_BUB_FW_3_057_V1]; what each attribute and number means is
[assumed] unless a marker says otherwise.

`<userFunctions ver="1">` holds 12 `<function>` and 32 `<operator>` elements, in that order; the same data also appears as a
380-byte table `userFunctions` in `<tables>` (definition desc "User CAN Stream", a vendor leftover) [maps; def: userFunctions].
In the R32 file the two forms agree on every value present.

`<function id name output value opStartIdx numOps action invert>`:
- `id` 0..11 = Fn 1..Fn 12, `name` the user name (may be empty), `invert` the Invert output flag [assumed]. `action` the Action:
  all sample functions hold 0, read as "Set output only"; numbers for the other three actions are not in any source, the guide
  order (Set output only, Set rev limiter, Set ignition correction, Set check engine) would give 0..3 [pdf: guide3 p34]
  [assumed].
- `output` 0 for all Virtual functions; the sample function "intake f" has output 3, with Aux 1 and 2 used by VVT outputs and Aux 5 and
  6 by the fan and pump, so 3 is probably Aux 3 on the `auxOutputs` numbering [maps] [assumed]. The definition XML has no
  list with a "Virtual" entry, so the function output numbering is not documented anywhere.
- `value` the Value field, 0 in every sample function (per-action scaling not documented) [assumed].
- `opStartIdx`, `numOps`: the operators of a function are `numOps` consecutive records starting at index `opStartIdx` of the shared
  operator pool. In the sample, functions are packed with no gaps: an empty function's `opStartIdx` is the next free slot
  (Fn 2 to Fn 4 start at 2, Fn 5 to Fn 12 at 3) [maps]. Adding or removing an operator then shifts every later function's
  start index [assumed].

`<operator id value channelIdx timeOn timeOff flags operator orGroup>`:
- Observed: `flags` is 1 on the three used operators and 0 on the 29 empty slots, `orGroup` 0 everywhere [maps]. Read from
  the attribute names [assumed]: `id` the pool slot 0..31, `channelIdx` the operand #1 channel (log `guid`, see Operands),
  `operator` the type number, `value` the Constant (or another per-type parameter), `timeOn` / `timeOff` the True / False
  delay, `orGroup` the OR group.
- The sample uses `timeOn=1` for a default operator whose dialog shows 0.1 s, so the unit of `timeOn` and `timeOff` is probably 0.1 s
  [maps; assumed]. How operands #2 (Logic, latch, toggle) and the other parameters (Count, Threshold, Lower value, Retrigger,
  Default state) are stored is not documented; no sample holds those operators.
- Table form, derived from one sample and consistent on all 3 operators in it [assumed]: 12 function records of 13 bytes (name 8 ASCII
  padded with 0, then output, value, one byte for action and invert, opStartIdx, numOps; a one-byte value cannot hold a rev
  limit such as 4500, so this split is doubtful while every sample value is 0) followed by 32 operator records of 7 bytes
  (value 16 bit little endian, a 32-bit little-endian word holding channel index in bits 0..9, timeOn bits 10..19, timeOff bits
  20..29, the flags bit 30 and orGroup after it, then the operator type byte). 156 + 224 = 380.

The R32 sample, two functions in use [maps]:
- Fn 1 "intake f": output 3, two operators: channel 20 (RPM), type 5, value 3900, and channel 23 (PPS), type 7, value 100. With the
  help order that reads RPM less-or-equal 3900 AND PPS greater-or-equal 100 (units of 100 unresolved, see Operands) [assumed].
- Fn 5 "Launch": output 0 (read as Virtual), one operator: channel 196 (CAN Switch 15), type 0 (read as Is True), delays 1
  and 1 [assumed readings]. The launch control Activation input `lcActivationInput` is value 24, which the `switches` list
  names "Fn 5" [maps; enum: switches].

## Worked examples

Built from documented operators only; the thresholds are illustrations, not recommendations. "Fn n" in a selector is the value
for that list (see What a function can drive).

1. Water-spray style output with hysteresis. Fn 1, Output "Aux 4 (5A, G20)": one AND group: Hysteresis on IAT, polarity "Above upper
   value", Lower 40 °C, Upper 48 °C; second operator in the same group: Greater on RPM, Constant 3000, True delay 0.5 s. The output turns on above 48 °C and
   3000 rpm, and stays on until IAT falls under 40 °C or RPM drops (the Hysteresis operator keeps its own state, the RPM operator
   does not). Log check: "Fn 1".
2. WOT hold feeding a timer. Fn 2, Virtual: Greater or Equal on PPS, Constant 95, True delay 0.5 s, False delay 0.1 s. In Timers set Timer
   1 trigger = "Fn 2" (value 2); Fuel corr. timer = "Timer 1"; fill the Fuel correction table over time. Corrections apply only
   while Fn 2 is 1 and the timer resets when it drops [help: Timers#Timers].
3. Latched knock response. Fn 3, Virtual: And bitwise on "Knocking cylinders", Constant 255 (any cylinder), True delay 0.1 s.
   Fn 4, Virtual: Set-Reset latch, Set channel "Fn 3", Reset channel "User switch 1", Default state false. In Tables switching set
   Switch IGN tables = "Fn 4" (value 23 in the switches list). Fn 4 stays 1 after the knock ends until the driver resets it; Fn 3
   must be a lower number than Fn 4 so the latch sees the current pass [help: Functions#Functions].
4. Valet rev limit. Fn 5, Virtual: Is True on "User switch 2"; Action "Set rev limiter", Value 4500. While the switch is on the
   limit applies in addition to the normal limiters; the lowest active one wins [help: Functions#Functions].
5. Retard on hot intake air. Fn 6, Virtual: Greater on IAT, Constant 55, True delay 1 s, False delay 5 s; Action "Set ignition
   correction", Value -2 (negative = retard; the unit of Value is not documented). The False delay stops the correction chattering around the
   threshold.
6. Toggle a mode from one button. Fn 7, Virtual: Toggle, Edge Rising, Toggle channel "CAN Switch 3", Default state false. Use "Fn 7"
   as PWM 1 Activation function (value 7: `pwmTrigger` uses the trigger-type list `fuelCorrTrigger`) or as a table selector.
7. Flashing warning. Fn 8, Virtual: Greater on CLT, Constant 108 °C. Fn 9, Output "Aux 6 (5A, G4)": Flash, Channel "Fn 8", Time
   on 0.2 s, Time off 0.2 s. The flasher is the higher number, so it sees Fn 8 from the same pass.
8. Two groups OR: output when (CLT Greater 90 °C AND Battery voltage Greater 13 V) OR (CAN Switch 1 is true), output Aux 1,
   all delays 0.1 s. This is the example the help dialog shows [help: Functions#Functions] (image
   functions_definition_window).

## V2 and Classic differences

Neither line has functions: there is no Functions item, no `<userFunctions>` element in a project and no Fn 1..12 channel
(checked: no `<function>` item and no `userFunctions` symbol in version2_175.xml or version1_227.xml; the V2 and Classic
base maps hold no `<userFunctions>`). Switch lists are different: V2 and Classic selectors take an input directly from
`analogInputsAll` (99 entries in V2, 63 in Classic), which also offers the virtual outputs and, in V2, "Param. output #1" to
"#5" (66..70); there are no Fn entries [enum2: analogInputsAll; enum1: analogInputsAll].

What replaces them is the parametric output [help2: Outputs_param_output1.html; pdf: migration p12]:
- V2: Param. output 1 to 5 (output 1 has three conditions, 2 to 5 have two) with a physical Output, and Virt. param out 1 to 3 with
  none; Classic: Param. output 1 to 4 and Virt. param out 1 to 2 [menu2: Outputs/Parametric; menu1: Outputs].
- Fields per output: User name, Output, Invert output, per condition Variable #n type, operator, value and hysteresis, the Logical
  operator between conditions ("Or" 0, "And" 1), Enable cycling, Cycling on time and off time (1/16 s steps), Cycle once; V2
  only: Delay to activate (0.1 s steps, up to 25.4 s) [def2: po1Name, po1Output, po1InvertOutput, po1VariableType1, po1Operator1,
  po1VariableValue1, po1VariableHyst1, po1LogicalOperator, po1DelayToOn, po1EnableCycling, po1OnTime, po1CycleOnce; def1: po1OnTime].
- Operators `paramOutputOperator`: "GREATER THAN" 0, "LOWER THAN" 1, "EQUAL OR GREATER THAN" 2, "EQUAL OR LOWER THAN" 3; in V2 the first
  condition of every output adds "PULSE (FALLING EDGE)" 4 and "PULSE (RISING EDGE)" 5 [enum2: paramOutputOperator,
  paramOutputOperatorPulse; enum1: paramOutputOperator]. The hysteresis is a value, not an upper/lower pair.
- Variables (`paramOutputVar`): 96 entries in V2, 36 in Classic, in the unit shown in the text. V2: RPM, MAP, TPS, IAT (°C), CLT
  (°C), VSS (km/h), Analog In #1..#6 (mV), Battery (mV), Oil pressure (mbar), Fuel pressure (mbar), AC pressure (bar), Gear,
  Lambda x 100, EGT#1, EGT#2, CAN EGT#1..#8, CAN Swich #1..#16, MSW1_A..C, "Parametric output 1 (0-off, 100-on)" to 5, "Virtual
  output 1" to 3, EMU state and others. Classic: a subset (Analog In #1..#4, CAN Swich #1..#8, Virtual output 1 and 2, no EGT, no
  parametric outputs) [enum2: paramOutputVar; enum1: paramOutputVar]. V2 switch-type entries read 0 or 100 as their text says.
- Output list `auxOutputsCheckEngineIgn` adds "Check engine lamp" and "Act as virtual output" (V2); Classic uses
  `auxOutputsCheckEngine` with "Can bus" 99 and "Check engine lamp" 100 [enum2: auxOutputsCheckEngineIgn; enum1:
  auxOutputsCheckEngine]. Timers, PWM activation and table switching take a parametric or virtual output as trigger [enum2:
  timerTrigger].
- Porting to V3: the guide says functions replace parametric outputs and warns that the importer has limited capabilities,
  but not what it does with parametric outputs [pdf: migration p4, p12]. Rebuilding by hand [assumed]: one function per
  parametric output, one group (And between conditions) or one group per condition (Or), the hysteresis as a Hysteresis
  operator, cycling as a Flash or Pulse operator, "Delay to activate" as True delay.

## Flaws to look for

- `numOps` and `opStartIdx` that do not tile the pool (gaps, overlaps), more than 32 operators, or an operator type number above the
  documented 19 in the project.
- A selector pointing at "Fn n" with the wrong numbering: 20..31 in a trigger list or 1..12 in a `switches` list picks another
  switch or function [enum: switches, fuelCorrTrigger].
- A function referenced by a strategy but with `numOps` 0: what an empty condition evaluates to is not documented; test it.
- A function depending on a higher-numbered function: evaluation runs F1 to F12, so it probably sees the previous pass
  [help: Functions#Functions] [assumed].
- Hysteresis with Lower above Upper (Above polarity), a latch with Set and Reset both true for long (reset wins, output stays 0), a Toggle
  left with default state true.
- Delays shorter than one 25 Hz evaluation step: a delay below 0.04 s is meaningless [help: Functions#Functions].
- Operand constants copied from raw counts: units differ from display for channels with a divider (PPS divider 10, Vehicle
  Speed divider 16, Battery voltage divider 37) [logdef: PPS, vssSpeed, Batt].
- Two functions driving one output (Outputs assignment shows red) [pdf: guide3 p69].
- A "Set rev limiter" or "Set ignition correction" function whose Output is not Virtual: that pin switches as well
  [pdf: guide3 p34].
- An imported V2 project whose parametric outputs were not checked and rebuilt as functions [pdf: migration p4, p12].

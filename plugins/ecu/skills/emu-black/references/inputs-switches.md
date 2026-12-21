# EMU Black: digital inputs, vehicle speed, gear detection, switches

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Digital inputs: electrical settings
- 2. Vehicle speed chain
- 3. Gear detection
- 4. Switch types and their input choices
- 5. A switch to ground on an analog input
- 6. Function input lists
- 7. One physical input serving several functions
- 8. V2 and Classic differences
- 9. Flaws to look for

Analog side: [sensors.md](sensors.md). Crank and cam decoding, pattern, edge, trigger wizard: [trigger.md](trigger.md). Gear
shift strategies (cut, blip, paddle logic): [gearbox.md](gearbox.md). CAN switches, CAN switch board, keypad: [can.md](can.md).
Functions (Fn 1 to 12): [functions.md](functions.md). Traction control use of axle speeds: [traction.md](traction.md).

## 1. Digital inputs: electrical settings

- Four digital inputs: `Primary trigger` (pin B8), `CAM 1` (B21, the secondary trigger), `CAM 2` (B7), `VSS` (B20). Three
  serve the trigger system, one the speed sensor; CAM 1, CAM 2 and VSS can also be switch inputs. Other pins: Flex Fuel In B9,
  RS232 RXD B24, built-in switches B10, B23, B36. [pdf: pinout-black p1; help: Sensorsandinputs#Digitalinputs]
- Menu `Sensors and inputs/Digital inputs`: paramblocks `Primary trigger`, `CAM 1`, `CAM 2`, `VSS`; tables `CAM 1 sensitivity`,
  `CAM 2 sensitivity`. In V3 these moved here from Ignition. [menu: Sensors and inputs/Digital inputs; pdf: migration p11]
- Per input (names as in the menu):

| Setting | Primary trigger | CAM 1 | CAM 2 | VSS |
| --- | --- | --- | --- | --- |
| Sensor type | `primTrigSensorType` | `secTrigSensorType` | `cam2SensorType` | `VSSSensorType` |
| Pullup/Pulldown | `primTrigPullup` | `secTrigPullup` | `cam2Pullup` | `VSSPullup` |
| Input filter | `primTrigInputFilter` | `secTrigInputFilter` | `cam2InputFilter` | `VSSInputFilter` |
| Other | `Adaptive threshold` `primTrigAdaptive` | table `CAM 1 sensitivity` | table `CAM 2 sensitivity` | `Trigger edge` `VSSTrigerEdge` |
| Defaults (type, pull, filter) | VR, 4, 1 | VR, 4, 1 | VR, 0, 0 | VR, 0, 0 |

  [menu: Sensors and inputs/Digital inputs; def: primTrigSensorType, secTrigPullup, cam2Pullup, VSSPullup]
- Lists. Sensor type (`primTrigSensorType`, also VSS): 0 `VR Sensor`, 1 `Hall / Optical sensor`. CAM 1 and CAM 2 type
  (`secTrigSensorType`): 0 `VR Sensor`, 1 `Hall / Optical sensor`, 2 `VR Sensor sensitivity table`. Pull (`pupdList`): 0 `None`,
  1 `Pullup 4K7`, 2 `Pullup 1K`, 3 `Pullup 820 Ohm`, 4 `Pulldown 4K7`, 5 `Pulldown 1K`, 6 `Pulldown 820 Ohm`. Filter
  (`ignInputFilter`): 0 `None`, 1 `Low`, 2 `Medium`, 3 `High`. Adaptive threshold (`primTrigAdaptive`): 0 `Low`, 1 `High`. Edge
  (`triggerEdge`, VSS): 0 `Falling`, 1 `Rising`, 2 `Both`. [enum: primTrigSensorType, secTrigSensorType, pupdList,
  ignInputFilter, primTrigAdaptive, triggerEdge]
- Vendor advice: VR needs a shielded cable grounded at one end, a 1K pulldown (4K7 when there is no signal while cranking)
  and a filter only if noise causes errors (the lower, the less delay). Hall or optical: a 1K pullup and no filter; these sensors
  need a 5 V or 12 V supply. For unexpected missing-tooth errors at low rpm with a VR sensor, about 10K in series with the signal
  may help. The VR input adapts its threshold (from 50 mV); `Adaptive threshold` changes its strength for uneven signals. The
  help also mentions a 2K pullup, which the list does not offer. [help: Sensorsandinputs#Digitalinputs/Primarytrigger;
  Sensorsandinputs#Digitalinputs/CAM1]
- VSS reference voltage: 0.24 V for VR, 2.5 V for Hall ("also suitable for switches"). [help: Sensorsandinputs#Digitalinputs/VSS]
- CAM sensitivity tables (`secTriggerSensitivity`, `cam2Sensitivity`): 12 points over RPM (750, 1318, 1886, 2455, 3023, 3591,
  4159, 4727, 5295, 5864, 6432, 7000), value in volts (raw/51), used only when the type is `VR Sensor sensitivity table`;
  default 0.20, 0.53, 0.84, 1.18, 1.51, 1.57, 1.63, 1.69, 1.75, 1.82, 1.88, 1.94 V. Without the table the VR reference is the
  curve 0.2 V at 0 rpm to 2 V at 7000 rpm and above. [def: secTriggerSensitivity, rpmBins8; help:
  Sensorsandinputs#Digitalinputs/CAM1, Sensorsandinputs#Digitalinputs/CAM1sensitivity]
- Check: the Scope window shows the real waveform; the log has `CAM1 signal present`, `CAM2 signal present` and, when the pin
  is a switch, `CAM1 input level`, `CAM2 input level` (`Low`/`High`). [logdef: camSyncPresent, cam2Present, cam1SignalLevel;
  help: Sensorsandinputs#Digitalinputs/CAM1; pdf: guide3 p77]
- Audi A3 map (cams Hall; primary and VSS VR): primary VR, pullup 0 (`None`), adaptive 1 (`High`), filter 1; CAM 1 Hall, pullup
  1 (`Pullup 4K7`), filter 0; CAM 2 Hall, pullup 1; VSS VR, `None`, filter 0, edge `Falling`. [maps:
  AUDIA3_R32_BUB_FW_3_057_V1]

## 2. Vehicle speed chain

- Group `VSS and Gearbox`: paramblocks `Gearbox`, `Vehicle speed`, `Wheels setup`, `Driven axle`, `Non-driven axle`, `Paddle
  shifters`; groups `Gear position sensor`, `Gear lever`; log group `Vss and gears`. [menu: Sensors and inputs/VSS and Gearbox]
- Speeds in logs and CAN: `Vehicle Speed` (`vssSpeed`), `Driven axle speed`, `Undriven axle speed`, `Wheel speed FL`/`FR`/`RL`/`RR` all
  word /16 km/h (1/16 km/h per bit); `GPS speed` (`gpsSpeed`) byte, 2 km/h per bit; `Driven axle input frequency`,
  `Non-driven axle input frequency` (/16 Hz). On user-defined CAN the same formats apply (160 = 16 km/h; GPS 100 = 200 km/h).
  [logdef: vssSpeed, drivenSpeed, gpsSpeed, vssDrivenAxleInputFreq; help: Sensorsandinputs#VSSandGearbox; pdf: guide3 p40]
- `Vehicle speed` (`vssSource`, default 0): 0 `None`, 1 `Driven axle`, 2 `Non driven axle`, 3 `Average wheel speed`, 4 `Ecumaster
  GPS (base ID 0x400)`, 5 `Ecumaster GPS (base ID 0x646)` (V2 firmware compatible), 6 `User CAN`. `Speed ratio` (`speedRatio`,
  divider 128, default 128 = 1.00: 1.1 makes VSS 10 % higher than the source); `Filter` (`vssFilter`, 20..100 %, default 100: 50 %
  means half the previous VSS plus half the source). Audi map: source 3. [enum: vssSource; def: speedRatio, vssFilter; help:
  Sensorsandinputs#VSSandGearbox/Vehiclespeed; maps: AUDIA3_R32_BUB_FW_3_057_V1]
- `Wheels setup` (`wheelSpeedSource`, default 0): 0 `None`, 1 `Vehicle specific CAN`, 2 `User CAN`, 3 `Wheel speed to CAN (0x663)`.
  Four wheel sensors cannot be read directly (too few digital inputs), only over CAN. The help writes the module's base ID as
  0x633 while naming the list entry 0x663; the list text is the definition. [enum: wheelsSpeedSource; help:
  Sensorsandinputs#VSSandGearbox/Wheelssetup]
- `Driven axle` and `Non-driven axle` (same set for both): `Speed source` (`drivenAxleSource`, `nonDrivenAxleSource`, list
  `axleSpeedSource`): 0 `None`, 1 `Front wheels`, 2 `Rear wheels`, 3 `Signal from VSS   input` (three spaces in the text), 4
  `Signal from CAM 2 input`, 5 `Signal from FlexFuel input`, 6 `User CAN`. `Freq. divider` (`vssDivider`: 1, 2, 4, 8, 16; acts as
  a digital filter, enabled for sources 3 to 5 only), `Bias` (0..100 %, default 100; enabled for 1 and 2 only: 0 % takes the
  slowest wheel of the axle, 100 % the fastest; the help advises 80 to 100 % without a limited-slip differential and 30 to 50 %
  with one), `Ratio` (divider 128, default 128), `Filter` (20..100 %). The non-driven axle is needed only for traction control.
  [menu: Sensors and inputs/VSS and Gearbox/Driven axle; enum: axleSpeedSource, vssDivider; def: drivenAxleBias; help:
  Sensorsandinputs#VSSandGearbox/Drivenaxle, Sensorsandinputs#VSSandGearbox/Non_drivenaxle]
- A turboshaft speed sensor on VSS or CAM 2 takes that input ([sensors.md](sensors.md) section 9). Input frequency limits of VSS and
  CAM 2 are not documented.

## 3. Gear detection

- `Gearbox` block: `Gear detection type` (`gearDetectionType`, default 0): 0 `Gearbox sensor`, 1 `Calculated from driven axle`, 2
  `Calculated from vehicle speed`. The help says `Gearbox sensor` also covers gears read directly from a DSG gearbox. With
  type 0 the ratio parameters are disabled. `Num gears inc. reverse` (3..9, default 7); `Gear 1` to `Gear 8 speed to RPM ratio`
  and `Gear R speed to RPM ratio` (`gearRatio1` to `8`, `gearRatioR`: word, divider 4096, default 4096 = 1.000, 1..60000);
  `Ratio tolerance` (`gearRatioTolerance`, 1..50 %, default 10); `Gear delay` (`gearDelay`, divider 125, default raw 13 = 0.10 s,
  1..125 = 8 ms to 1 s: time the ratio must stay in range before the gear changes). [menu: Sensors and inputs/VSS and
  Gearbox/Gearbox; enum: gearDetectionType; def: numGears, gearRatio1, gearRatioTolerance, gearDelay]
- Ratio formula: gear ratio = 16 x vehicle speed (km/h) / RPM. Read it from the log channel `Gear speed to RPM ratio` (`gearRatio`,
  /4096) in each gear on the road, and enter those numbers. Calculation fails with the clutch pressed: assign the clutch pedal
  switch so the strategy knows when it is pressed. Log `Gear` (-1 reverse). [help: Sensorsandinputs#VSSandGearbox/Gearbox; logdef: gearRatio, gear]
- Gear position sensor (`Gear position sensor`): `Gear sensor input` (`gearSensorInput`: `None` 0, `CAN` 1, six analog pins, `Analog
  input CAN 1` to `12`), `Sensor valid voltage min`/`max` (`gearboxSensorFailSafeMin`/`Max`, raw 10 and 245 = 0.20 and 4.80 V),
  `Gear detection time` (`gearboxSensorDetectionTime`, ms, 0..200, default 0: needed when the voltage passes 5 V between gears;
  it adds delay to gear up and blip). The sensor must sit on analog input 4 (code 4, logged at 250 Hz) when the closed-loop gear
  cut is used. [menu: Sensors and inputs/VSS and Gearbox/Gear position sensor; def: gearboxSensorDetectionTime; help:
  Sensorsandinputs#VSSandGearbox/Gearpositionsensor]
- Tables `Gear-in lower voltage` (`gearSensorCalLower`) and `Gear-in upper voltage` (`gearSensorCalUpper`): 10 points, X = gear -1
  (reverse), 0 (neutral), 1 to 8, value = volts (raw/51). A gear is recognised when the voltage is between its lower and upper
  value; outside every window `Gear unknown` = 1 (between gears, or wrong windows). Default for both tables 0, 0.63, 1.25, 1.88,
  2.51, 3.12, 3.75, 4.37, 5.00, 5.00 V: lower equals upper, so the windows have zero width until edited. Log `Gearbox sensor
  status` (list `sensorStatus`). [def: gearSensorCalLower, gearSensorBins; logdef: gearUnknown, gearBoxPosSensorStatus; help:
  Sensorsandinputs#VSSandGearbox/Gearpositionsensor/Gear_inlowervoltage]
- `Gear lever` (inputs for the gear shift strategy): `Gear lever type` (`leaverType`): 0 `Load cell`, 1 `Switches`, 2 `Gearbox
  sensor`. Load cell: `Sensor input` (`loadCellSensorInput`, analog pins), `Invert voltage` (the strategy expects voltage to rise
  from the 2.5 V neutral on an upshift; invert gives 5 V minus sensor), valid min/max (10 / 245), `Shift up activation (above)` (raw
  168 = 3.29 V) and `Shift down activation (below)` (raw 88 = 1.73 V). Switches: `Shift up switch`, `Shift down switch` (list
  `switches`). Gearbox sensor: tables `Gear shift up threshold` (`gearShiftUpSensorV`, voltage above which a cut is requested) and
  `Gear shift down threshold` (`gearShiftDownSensorV`, below which a blip is requested; per gear, X -1..8), plus `Gear-in timeout`
  (`gearSensorLeverTimeout`, default 300 ms, 0..1000: no cut or blip request after a gear is engaged). The up threshold of a gear
  must be below the next gear's `Gear-in lower voltage`; the down threshold must be above a value of the previous gear (the help
  link names its own table; the previous gear's upper voltage is [assumed]). Log `Gear lever
  action` (`No action`, `Up shift request`, `Down shift request`, `Error`, `Unassigned`), `Gear lever load cell voltage`, `Gear
  lever switch up`/`down`. [menu: Sensors and inputs/VSS and Gearbox/Gear lever; enum: gearLeverType, gearLeverState; help:
  Sensorsandinputs#VSSandGearbox/Gearlever, Sensorsandinputs#VSSandGearbox/Gearlever/Gearshiftupthreshold]
- `Paddle shifters`: `Paddle up input`, `Paddle down input`, `N switch`, `R switch` (list `switchesPaddle`), `Debouncing time`
  (`paddleShiftDebounceTime`, ms, default 20), `Hold time` (`psSwitchesHoldTime`, divider 100, default raw 80 = 0.8 s: press time
  that gives the `Hold` state). Log `Paddle up`, `Paddle down`, `N switch`, `R switch`, `Paddle hold switches`. [menu: Sensors and
  inputs/VSS and Gearbox/Paddle shifters; def: paddleShiftDebounceTime, psSwitchesHoldTime; logdef: paddleHoldSwitches]
- The help items `Gear leaver load cell` and `Gear lever load cell` hold placeholder text only; the live one is `Gear lever`.
  [help: Sensorsandinputs#VSSandGearbox/Gearleverloadcell]

## 4. Switch types and their input choices

Menu `Sensors and inputs/Switches`: `Clutch, brake`, `Built-in switches`, `User switches`, `MUX Switch`, `Latching switch`, group
`Rotary switches`. V3 rule: a physical input is first made a switch, then the strategy picks the switch (V2 assigned inputs
directly). [menu: Sensors and inputs/Switches; pdf: migration p12, p13]

- Built-in switches 1 to 3 (pins B10, B23, B36): switched to ground; `Invert switch 1`/`2`/`3` (`sw1Invert`...). Board revision "P"
  or newer: each input is independent and a positive voltage may be applied (it still activates on ground); older boards accept
  only sensor ground, otherwise other inputs are disturbed. Log `Switch 1` to `3`. [menu: Sensors and inputs/Switches/Built-in
  switches; help: Sensorsandinputs#Switches/Built_inswitches; logdef: switchState1]
- User switches 1 to 8: `User switch N input` (`switchInputN`) and `Invert switch N` (`invertSwN`). Input list `switchesInputs`
  (code = text): 0 `None`; analog inputs 7 `Analog input 1 (B31)`, 6 `Analog input 2 (B4)`, 5 `Analog input 3 (B17)`, 4 `Analog input
  4 (B30)`, 11 `Analog input 5 (B35)`, 13 `Analog input 6 (B37)`; 200 to 211 `Analog input CAN 1` to `12`; 26 `Flex fuel input`;
  23 `CAM 1 input`; 24 `CAM 2 input`; 25 `VSS input`; 27 `Rx switch`. Log `User switch 1` to `8`. Wiring: analog input to ground
  with the 4K7 pullup on; CAM 1, CAM 2, VSS: type `Hall / Optical sensor` and a pullup; Flex Fuel input: fixed 10k pullup, `FF
  input state` is 1 open and 0 grounded, so invert is needed; `Rx switch` (RS232 Rx pin B24) is the only input active high (5 V or
  12 V), log `Rx switch (active high)`. [menu: Sensors and inputs/Switches/User switches; enum: switchesInputs; help:
  Sensorsandinputs#Switches/Userswitches; logdef: userSwitch1, rxSwitch]
- The switching threshold on an analog or CAN analog input is not documented for V3. The V2 help gives active below 1 V for a
  switch to ground and above 4 V for a switch to positive voltage; check a V3 log of `User switch N` against `Analog N` before
  trusting it. [help2: userSwitches.html]
- `MUX Switch`: `MUX Switch enabled` (`muxSwitchEnable`), `MUX Switch input` (`muxSwitchInput`, list `analogInputsCAN`), `Invert MUX
  Switch input 1`/`2`/`3`. Three ground switches on one analog input through a resistor ladder (1 % resistors, sensor ground): per
  the help picture each switch is in series with 10K (SW1), 4K7 (SW2), 2K2 (SW3), all joined at the input with a 2K2 pullup to +5
  V; one switch alone then gives about 4.10, 3.41, 2.50 V (derived; combinations and thresholds are not documented). Functions
  see them as `MUX switch 1` to `3` (codes 40 to 42). Log `Mux switch voltage raw`, `MUX switch 1` to `3`. [menu: Sensors and
  inputs/Switches/MUX Switch; help: Sensorsandinputs#Switches/MUXSwitch; logdef: switchesRawVoltage, muxSwitch1]
- `Latching switch` (one on the device inputs): `Latching switch 1 input` (`latchingSwitchInput`, list `switches`), `Latching switch 1
  default state` (`latchingSwitchDefaultState`: 0 `LSW_A`, 1 `LSW_B`, 2 `LSW_C`, 3 `LSW_D`), `Latching switch 1 number of states`
  (`latchingSwitchNumStates`, 2..4, default 2), `Time to switch` (`latchingSwitchMinPressTime`, 100..1000 ms, default 500: the input
  must stay on that long). The state advances when the input changes from 1 to 0 and cycles A, B, C, D. Switches 2 to 4 are set
  from vehicle CAN streams or the CAN keypad. Functions take `Latching switch N A` to `D` (codes 90 to 105) as switch sources and
  rotary lists take `Latching switch 1` to `4` (240 to 243) as a 4-value selector. Log `Latching SW1` to `SW4`. The help text says
  "up to 3 states (LSW_A, LSW_B, LSW_C)" but also lists LSW_D; the definition allows 4. The old `Momentary switch` and the
  `CAN-Bus stream` latching items in the help have no V3 menu or variables. [menu: Sensors and inputs/Switches/Latching switch;
  enum: mswitchDefaultState, switches; help: Sensorsandinputs#Switches/Latchingswitch, Sensorsandinputs#Switches/Momentaryswitch;
  pdf: migration p13]
- Rotary switches 1 to 5: `Rotary switch input N` (`rotarySwitchNInput`, list `analogInputsWihtSwitchesRotary`: `None`; analog
  inputs coded 227, 226, 225, 224, 231, 233; `Analog input CAN 1` to `12`; `Switch 1` to `3`; `User switch 1` to `8`; `Fn 1` to `12`; MUX; BT
  switch; CAN switch and inverted; `Latching switch 1` to `4` 240 to 243). Table `Rotary switch cal. N` (`rotarySwitchCalN`): 10
  positions 0 to 9, voltage per position (default 0, 0.55, 1.12, 1.67, 2.22, 2.78, 3.33, 3.88, 4.45, 5.00 V; unused when the input is not
  analog). Maximum positions: 10 from an analog input, 4 from a latching switch (values 0 to 3), 2 from a switch or user switch (0
  and 1). Four more rotary switches come from CAN (`Rotary switch CAN 1` to `4`, user CAN or CAN switch board, 1 step per bit) and
  four from Bluetooth (`Rotary switch BT 1` to `4`). The migration guide says "CAN 1 to 5", the definition and log have 4. Log
  `Rotary switch 1` to `5`. [menu: Sensors and inputs/Switches/Rotary switches; enum: analogInputsWihtSwitchesRotary, rotarySwitches;
  def: rotarySwitchCal1; logdef: rotarySwitch1, rotarySwitchCAN1; help: Sensorsandinputs#Switches/Rotaryswitches/Parameters; pdf:
  migration p13, guide3 p40]
- `Clutch, brake`: `Brake pedal switch input` and `Clutch pedal switch input` (`brakePedalInput`, `clutchPedalInput`, list
  `switchesPlusCANBUS`, default 254 `CAN-BUS`). Pick `CAN-BUS` when the pedal state comes from the vehicle CAN stream. Used by
  stuck-throttle protection, cruise control, DSG support and gear calculation. Log `Brake pedal switch`, `Clutch pedal switch`.
  Audi A3 map: brake on `User switch 1` (4), clutch `None`. [menu: Sensors and inputs/Switches/Clutch, brake; enum:
  switchesPlusCANBUS; help: Sensorsandinputs#Switches/Clutchbrake; maps: AUDIA3_R32_BUB_FW_3_057_V1]
- `Engine protection/Stuck throttle` (`stEnable`, `stMinRPM`, `stTPSLevel`, `stBrakeTimeout`) has no input of its own: it cuts
  fuel on the brake state from `Brake pedal switch input`, so with that input `None` it cannot act. Other strategies read the
  same state as `Brake pedal` (251) or `Clutch pedal` (252) in the `switches` list. [menu: Engine protection/Stuck throttle;
  help: Engineprotection#Stuckthrottle; enum: switches]

## 5. A switch to ground on an analog input

Example: a clutch pedal switch to ground. The steps, drawn from section 4 and [pinouts.md](pinouts.md):

1. Wire the switch between an analog input and sensor ground. Pins: Analog input 1 B31, 2 B4, 3 B17, 4 B30, 5 B35, 6 B37
   [pdf: pinout-black p1; enum: switchesInputs].
2. `Sensors and inputs/Analog inputs`, `Ain N Pullup / Pulldown` (`an1Pullup`..`an6Pullup`, list `analogInputPuPd`): set
   "4K7 Pullup" (2); the default is "1M Pulldown" (0), "4K7 Pulldown" is 1 [def: an1Pullup; enum: analogInputPuPd;
   menu: Sensors and inputs/Analog inputs].
3. `Sensors and inputs/Switches/User switches`, `User switch N input` (`switchInputN`, list `switchesInputs`): the
   stored codes are 7 Analog input 1, 6 Analog input 2, 5 Analog input 3, 4 Analog input 4, 11 Analog input 5,
   13 Analog input 6 [enum: switchesInputs].
4. `Sensors and inputs/Switches/Clutch, brake`, `Clutch pedal switch input` (`clutchPedalInput`, list
   `switchesPlusCANBUS`, default 254 "CAN-BUS"): pick "User switch N" (User switch 1 = 4 to User switch 8 = 11)
   [def: clutchPedalInput; enum: switchesPlusCANBUS].
5. `Invert switch N` (`invertSwN`) if the log shows the pedal state reversed; which state the switch reports when the
   input is grounded is not stated beyond the wiring advice (analog input to ground, 4K7 pull-up on)
   [help: Sensorsandinputs#Switches/Userswitches].
6. The on/off voltage threshold is not documented for V3; the V2 help gives active below 1 V for a switch to ground and
   above 4 V for a switch to positive voltage [help2: userSwitches.html]. Check `User switch N` against the analog
   input's voltage in a log.

## 6. Function input lists

- Strategy parameters that take a switch use a drop-down from one of these lists (code = text). The shared body, list `switches` (95
  entries): 0 `None`, 255 `Always active`, 1 `Switch 1 (B10)`, 2 `Switch 2 (B23)`, 3 `Switch 3 (B36)`, 4 to 11 `User switch 1` to `8`, 20
  to 31 `Fn 1` to `12`, 40 to 42 `MUX switch 1` to `3`, 120 to 127 `BT switch 1` to `8`, 50 to 69 `CAN switch 1` to `20`, 70 to 89 `CAN switch
  1 inverted` to `20 inverted`, 90 to 105 `Latching switch 1 A` to `4 D`, 252 `Clutch pedal`, 251 `Brake pedal`, 253 `Rx switch`. [enum:
  switches]
- Variants: `switchesIdle` adds 254 `AC`; `switchesTbl` has 254 `VTEC` and drops `Always active`, `Clutch pedal`, `Brake pedal`, `Rx
  switch`; `switchesTblFF` is the same with 253 `Flex Fuel` added; `switchesPlusCANBUS` adds 254 `CAN-BUS` and drops `Rx switch`;
  `switchesPaddle` (75) keeps only `None`, built-in, user, MUX, CAN, Fn and BT switches; `switchesWithoutFunctions` (56) has `None`,
  built-in, user, MUX, 253 `Rx switch` and CAN switches (no Fn, BT, latching, pedals).
  The oil pressure list (`analogInputsWihtSwitches`, 89) and rotary list (97) hold the analog inputs and switches but no `Always active`
  or `Latching switch N A` to `D`. Codes of an entry are equal in all these lists, so a raw project value can be read with `switches`
  (analog inputs inside the rotary and oil lists use the +220 codes).
  [enum: switchesIdle, switchesTbl, switchesTblFF, switchesPlusCANBUS, switchesPaddle, switchesWithoutFunctions]
- Switch inputs per strategy (menu name, variable): short-term trim `Disable switch` (`shortTermDisableSwitch`); rev limiters
  `Rev limiter switching input`, `CAN BUS target control`; overrun `Disable switch`; idle `Activation switch` (`idleEnterModeFunction`),
  cycling idle `Activation input`, idle custom correction `Activation intput` (`switchesIdle`); AC clutch `Activation input`;
  coolant fan `Forceed on input`; tacho `Multiplier switch`; boost `Tables switch`, `Disable solenoid func.`; DBW `Switch source`;
  traction control `Activation switch`; flat shift `Activation input` (`switchesWithoutFunctions`); rev matching `Enable input`;
  trans-brake `Activation input`, `Bump button`, `Creep button`; ALS `Activation input`, `Tables switch`; diff control `Enable switch`,
  `Handbrake input`; gear shifts `Ext. controller up shift`/`down shift`; launch, pit limiter, rolling start `Activation input`; nitrous
  `Nistrous system activation`, stage 1 and 2 `Activation function`; tables switching nine selectors (`tblsVE` and others, lists
  `switchesTblFF` or `switchesTbl`); drag race timer `Drag race timer activation switch`; DSG `Paddle UP (TT+) input`, `Paddle DOWN (TT-)
  input`; cruise control `Set / Cancel`, `Resume`, `Speed+`, `Speed-` inputs; `Start switch input`, `Stop switch input`; CAN setup
  entries (`Sport mode`, reverse gear, 4WD, EVO X spray indicator) and keypad `Brightness switch`. [menu: Fueling/Short term
  trim/Parameters; menu: Sport/Launch ctrl./Parameters; menu: Tables switching/Parameters; menu: Other/Cruise control/Parameters]
- Rotary consumers (list `rotarySwitches` or similar, entries `Rotary switch 1` to `5`, `Rotary switch CAN 1` to `4`, `Rotary switch BT
  1` to `4`): launch control `RPM target selector`, `Boost target selector`; pit limiter `Target speed selector input`; DSG `Selector
  rotary switch`; traction control `User slip adjust rotary switch`, `User torque adjust rotary switch`; boost `Target blend source`;
  DBW `Blend source`; rev limiters `Custom rev limit input`; diff control `Control input`; and the axis choices of custom
  corrections, PWM tables, frequency output, idle and boost duty-cycle tables (`pwm2AxisType`). [menu: Sport/Launch ctrl./Parameters;
  menu: Traction control/General; enum: rotarySwitches, pwm2AxisType, tcUserScaleSource]

## 7. One physical input serving several functions

- In V3 one physical input becomes one switch (built-in, user, MUX, latching, rotary) and any number of strategies can select that
  switch: one `User switch 1` can feed launch control, ALS and a table switch at once. `Invert` is per switch, so a second strategy
  that needs the opposite polarity needs a second switch (or a function, [functions.md](functions.md)).
- The Inputs assignment window (Tools) lists every input with its function and pin and shows red when more than one function is
  assigned to the same input. [pdf: guide3 p68] Whether a pin used through a user switch counts as an assignment there is not
  documented.
- Shared digital inputs: VSS (B20) can be the speed sensor, a `Signal from VSS input` axle source, a turboshaft sensor or a user
  switch; CAM 2 (B7) can be the CAM 2 sensor (VVT), an axle source, a turboshaft sensor or a switch; CAM 1 is the secondary trigger
  and can be a switch only when no CAM 1 signal is needed; the Flex Fuel input (B9) is the ethanol sensor, fuel temperature, an axle source or a
  switch. These uses exclude each other electrically: only one device on the pin. [help: Sensorsandinputs#Digitalinputs;
  Sensorsandinputs#VSSandGearbox/Drivenaxle; Sensorsandinputs#Othersensors/Turboshaftspeed; enum: switchesInputs, axleSpeedSource]
- An analog pin carries one sensor or switch. If two uses share a pin, they must agree on the pull setting (one
  setting per pin: `anNPullup`).

## 8. V2 and Classic differences

- V2 has three built-in switches (`Switch #1 (B10)`, `#2 (B23)`, `#3 (B36)`, ground only: "Only ground could be used"), MUX switch and
  one momentary switch, but no user switches 1 to 8, no rotary switch block in Sensors (rotary calibrations sit in Diff control and
  DSG), no Fn list (parametric and virtual outputs instead). Classic has no built-in switch inputs. [menu2: Sensors setup; help2:
  switches.html; menu1: Sensors setup]
- V2 and Classic input lists (`analogInputsAll`) carry the inverted state as separate entries: V2 `Switch #1 inverted (B10)`, `Analog
  input #1 inverted (B30)` (the pin text is wrong for #1: B31), `CAM #2 input inverted`, `MUX switch 1 inverted`, CAN SW1 to 16 and
  inverted, momentary states `MSW1_A`, `MSW1_B`, `MSW1_C`, `MSW1_B_C`, `Virtual output #1`, `Param. output #1`. Classic has analog inputs
  #1 to #4 (B20, B3, B11, B19), CAN Analog #1 to #4, BT SWITCH 1 to 8. Never copy raw codes between versions. [enum2:
  analogInputsAll; enum1: analogInputsAll]
- Momentary switch (V2, Classic): `Momentary switch input`, `default state` (`MS1_A`, `MS1_B`, `MS1_C`), `number of states` (2 or 3), `Time to
  switch` (V2 100..1000 ms, Classic 200..1000), `State indicator output` (an aux, injector, H-bridge or ignition output: state B
  lights it, state C blinks it). V3 replaced it by `Latching switch` with up to four states. [def2: momentarySwitchNumStates; def1:
  momentarySwitchMinPressTime; help2: sensorssetup_Momentaryswitch.html]
- User-switch wiring in the V2 help: switch to ground needs the analog pullup (active below 1 V), switch to positive needs the pulldown
  (active above 4 V), MUX, CAM #2 with its pullup on, CAN. The Classic help: input N active above 4 V, inverted below 1 V. [help2:
  userSwitches.html; help1: userSwitches.html]
- Digital input electrical settings: V2 keeps the V3 names and lists for the primary trigger (`primTrigAdaptive` `Low`/`High`, `primTrigPullup`
  default 4, `primTrigInputFilter` default 1) under Ignition/Triggers; the second one is called `Secondary trigger` and CAM #2 has `Enable
  pullup`. Classic has `Sensor type` and a `bool` pullup per input only: no filter, no adaptive threshold, no pull list. [def2:
  primTrigAdaptive, cam2Pullup; def1: primTrigPullup, secTrigPullup; menu2: Ignition/Triggers/Primary trigger]
- VSS: V2 and Classic keep VSS inside `VSS and Gearbox` (`Sensor type`, `Trigger edge`, `Freq. divider`, `Enable pullup`, `Speed ratio`): V2
  `VSSPullup` uses the same 7-entry `pupdList` as V3 under the menu name `Enable pullup`, plus `Input filter` (`VSSFilter`); Classic
  `VSSPullup` is a bool (2k to +5 V per its help), no filter. V2 `vssSource`: 0 `Sensor at VSS input`, 2 `Sensor at FlexFuel input`, 1 `CAN
  wheel speed`, 3 `GPS speed`, 4 `ECUMASTER Wheel speed to CAN (id 0x663)`, 5 `ECUMASTER GPS module (base id 0x646)`, 6 `... (base id 0x648)`.
  Classic: 0 `Sensor`, 1 `CAN wheel speed`. V2 has only one non-driven axle option (`Disable`, `Sensor at FlexFuel input`, `Sensor at CAM#2
  input`) with ratio and divider; no driven axle, bias or filter. [def2: vssSource, nonDrivenAxleSource, VSSFilter; def1: vssSource,
  VSSPullup; help1: sensorssetup_vssandgearbox.html]
- Gear detection: V2 `gearDetectionType`: 0 `Calculated`, 1 `Gearbox sensor`, 2 `Calculated (Front wheels)`, 3 `Calculated (Rear wheels)`;
  Classic: 0 `Calculated`, 1 `Gearbox sensor`, 2 `CAN BUS` (`CAN ID`, `CAN ID byte idx`, default 301). Order differs from V3 (V3: 0 is the
  sensor). Gear ratios: six gears, divider 128 (default 128 = 1.00), tolerance default 5 %, `Gear delay` (V2) divider 100 default 10
  (0.10 s); V3 divides by 4096 and has 8 gears plus reverse: a ratio of 1.0 is raw 128 in V2 and 4096 in V3. One `Gear sensor. cal.` table
  (`gearSensorCal`, 9 points) instead of lower and upper tables. No gear lever or paddle blocks in Sensors (in Sport and DSG menus in V2).
  [enum2: gearDetectionType; enum1: gearDetectionType; def2: gearRatio1, gearDelay, gearSensorCal; def1: gearCANID]

## 9. Flaws to look for

- `User switch N input` = `Analog input 4` while `an4Pullup` is `1M Pulldown`; or a switch to ground without `Invert switch N` when
  the strategy fires on release (see the threshold note in section 4). Compare `User switch N` with the analog voltage in a log.
  [enum: switchesInputs, analogInputPuPd]
- CAM 1, CAM 2 or VSS used as a switch with `Sensor type` VR or no pullup: input stuck at the VR reference, switch never changes. [help:
  Sensorsandinputs#Switches/Userswitches]
- Flex Fuel input used as a switch without `Invert switch N` (the open circuit reads 1). [help: Sensorsandinputs#Switches/Userswitches]
- Same pin chosen by two functions (red in the Inputs assignment window): for example `Analog input 3` as oil pressure input
  and as `User switch 2 input`. [pdf: guide3 p68]
- `Gear-in lower voltage` equal to `Gear-in upper voltage` (the shipped default): `Gear unknown` stays 1 on real sensor noise. [def:
  gearSensorCalLower]
- `Gear detection type` 0 with `Gear sensor input` `None`, or type 1 or 2 with the ratios still at the default 4096 (ratios are
  disabled with type 0): `Gear` wrong or 0. Clutch not assigned while gear calculation is used. [def: gearRatio1]
- `vssSource` 0 `None` while strategies need speed (launch, pit limiter, traction, cruise): `Vehicle Speed` stays 0. `Speed ratio`
  left at 128 with a wheel-based source: check against GPS speed. [enum: vssSource]
- `Bias` 100 % with a limited-slip differential or 0 % without: traction control sees the wrong driven speed. [help:
  Sensorsandinputs#VSSandGearbox/Drivenaxle]
- V2 raw gear ratios (128 = 1.0) carried unchanged into a V3 project: ratios 32 times too small. [def2: gearRatio1; def: gearRatio1]
- `Rotary switch cal. N` positions not in rising voltage order, or two positions closer than the sensor noise: position jumps in `Rotary
  switch N`. [def: rotarySwitchCal1]

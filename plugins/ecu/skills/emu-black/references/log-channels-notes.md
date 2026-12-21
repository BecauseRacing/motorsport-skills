# EMU Black: log channels, what the groups report

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [log-channels.md](log-channels.md); the sections below were moved here unchanged.

## 1. What the groups report (help notes, unexplained channels)

Paraphrased, mostly from the `log_*` items of `MiscElements.xml`; two entries come from the Boost and Sensors help. State texts: part 2.

- **ALS** [help: MiscElements#log_ALS]: fuel correction and spark/fuel cut percent are the live values from the ALS
  strategy; the angle channel is a correction or an absolute angle depending on ALS settings.
- **Alternator** [help: MiscElements#log_Alternator]: target voltage, actual voltage, duty of the PWM output the
  strategy is assigned to.
- **Analog inputs** [help: MiscElements#log_Analoginputs]: `...Voltage` is the input voltage; `tpsCheckError` and
  `ppsCheckError` are the difference between expected and measured voltage of the check sensor.
- **Boost** [help: MiscElements#log_Boost]: `boostOutputDisabled` is set when MAP is under "Disable Output Under MAP"
  or the disable function is true; `boostOutOfMargins` tells whether pressure is inside the margin parameters;
  `boostSource` says MAP or pre-throttle sensor; `boostTablesBlend` is the percent blend of Boost Target 1 and 2;
  `ewgPosition` and `ewgTarget` run 0% = wastegate fully open to 100% = fully closed; `ewgDC` is -100 to 100 with 0 =
  no motor current.
- **Cruise control** [help: MiscElements#log_Cruisecontrol]: `Suspended` happens when the driver asks for more
  throttle than the strategy computes and ends when the driver backs off; `cruiseControlIsInMargin` ("is in range")
  tells whether speed is within Margin Below Target, which is what switches the PID on.
- **DBW** [help: MiscElements#log_DBW]: `dbwBlendPercent` 0% = characteristic table 1, 100% = table 2; `dbwChar2` is 1
  when the blend is over 50%; `dbwTargetSource` names the strategy that currently drives the throttle target;
  `dbwOverride` shows an active DC or target override; `...Status` channels give main and check sensor health for TPS
  and PPS.
- **DSG** [help: MiscElements#log_DSG]: torque channels in % and Nm; `dsgMode` P R N D S M; `dsgEngineStartBlock` =
  the ECU is withholding fuel for start (brake not pressed, selector not in P); `dsgBlip` and `dsgTorqueRed` flag ECU
  actions.
- **EGT** [help: MiscElements#log_EGT]: `Egt1`, `Egt2` are the built-in inputs; `canEGT1` to `8` come from a CAN EGT
  module.
- **Flex Fuel** [help: MiscElements#log_FlexFuel]: status Disabled, OK, Sensor error (contamination, a non-ethanol
  alcohol, air bubbles) or Connection error (no signal); `ffInputState` with the input used as a switch: 0 = grounded,
  1 = open.
- **Idle** [help: MiscElements#log_Idle]: the help says `idleControlActive` is Yes "when the idle state is Inactive",
  the reverse of what the name suggests; check against `idleState` in a real log. `idleStep` is clipped at 255; `idleForceOpenLoop` =
  all PIDs off and integrals reset.
- **Knock Sensing** [help: MiscElements#log_KnockSensing]: `knockLevel` = peak knock since the last sample, 0 = none;
  the help writes it as noise minus peak voltage, while also saying knock is when the peak exceeds the noise
  reference, so the sign as printed disagrees with the description; `knockCount` stops at 65535; per-cylinder retard
  channels.
- **Launch control** [help: MiscElements#log_Launchcontrol]: the item prints the state list under a nitrous heading
  (copy error); states Inactive, Wait for activation, Active prestage, Active, Wait for exit, Exit. Compare with
  `lcState` in part 2.
- **Nitrous** [help: MiscElements#log_Nitrous]: `Post active` = fuel or ignition correction still held after the
  solenoid closed (Fuel Off Delay or Ign. Corr. Off Delay above 0); `Finished` needs the activation conditions to be
  met again.
- **Other** [help: MiscElements#log_Other]: `fwVersion` is the firmware that recorded the log (3.xx); table and
  variable CRC are CRC16 of tables and variables; monitored P, I, D terms follow the PID chosen in the settings;
  steering angle is filled by the Lancer EVO X and Subaru STI CAN streams, yaw rate and lateral G by EVO X only.
- **Outputs** [help: MiscElements#log_Outputs]: `injOutputs` and `auxOutputs` are logged at 25 Hz, so PWM is not
  resolved.
- **Gear shift** [help: MiscElements#log_Gearshift]: `gearUnknown` = sensor voltage outside every gear window; lever
  switch channels are used only with a switch lever, load cell channels only with a load cell lever.
- **EWG** [help: MiscElements#log_EWG]: for `ewgPosSensorStatus`, `Short to ground` = voltage under the defined
  minimum, `Short to 5V` = over the maximum, `Unassigned` = no analog input assigned.
- **Basic** [help: MiscElements#log_Enginebasic]: `wasReset` (ECU Reset) jumps to 20 at each power-on or reset and
  counts down to 0 (in the V2 samples it steps to 10 [sample: Dyno.emublog]); `engineRuntime` = seconds since engine
  start.
- **Ignition** [help: MiscElements#log_Ignition]: `IgnAngle` excludes the per-cylinder ignition trims and the knock
  corrections; `triggerErrorCnt` adds 1 per trigger error and rolls over from 255 to 0 (unit `%` is the vendor's);
  `ignForcedFiltering` = a low-pass filter is forced on the trigger input; `ignCustomCorr1Value` to `3Value` = values
  from the custom correction tables; `dwellError` = difference between requested and actual dwell (sign not
  documented).
- **Ignition corr. flags** [help: MiscElements#log_Ignitioncorr_flags]: each `ign...Corr` flag is Yes while that
  strategy changes timing: `ignSRLCorr` = soft rev limiter, `ignPitLimitCorr` = pit limiter, `userFnIgnCorr` = a user
  function, `ignAfterstartLock` = the afterstart ignition lock.
- **ECU** [help: MiscElements#log_ECU]: `m32Active` = state of the secondary microcontroller, `m32CRCErrors` =
  communication errors between the two microcontrollers; `canBUSState` MODULE DISCONNECTED applies only to the EMU
  Classic; `pqueuOverflow` should never be Yes.
- **Fuel** [help: MiscElements#log_Fuel]: `lambdaErrorMult` is the factor the VE cell would need to reach the target,
  valid only in steady state (no cut, no transient); `effectiveFuelPressure` depends on regulator type, fuel, baro and
  manifold pressure.
- **Tables** [help: MiscElements#log_Tables]: every `ffBlend...` channel is 100% = table 1, 0% = table 2; with a
  switch or function as the selector it takes only 100 or 0.
- **CO2 boost** [help: Boost#CO1]: when the wastegate dome sensor status is not OK, the ECU sets `co2OutputDC` to
  -50%, which vents the dome to 0 kPa gauge.
- **Turboshaft speed** [help: Sensorsandinputs#Othersensors/Turboshaftspeed]: `turboShaftSpeed` is the kRPM measured
  on the VSS or CAM2 input.

### Channels no source explains by display name

Searched by display name in all `log_*` help items, `Functions.xml` and the V2 `logChannels.html`. No explanation
found for: `m32Reset`, `frameStamp` (rises by 1 per frame in the V2 samples [sample: Dyno.emublog]), `debugW`,
`debugW2`, `dbwPortOutState`, `dbwCalibrationToolState` (states only),
`dbwHWState` (masks only), `boostPIDCorrection`, `internalMapVoltage`, `difCtrlPumpError`, `commInputBufferOverflow`,
`alsTablesSet`, `fuelPumpDC`, `mainRelayStatus`, `unused22`, `zero`, `one`, the `lamik...` channels of the Data
Master file, and the `Debug` group, whose help item only lists names [help: MiscElements#log_Debug]. To settle
one, log it while forcing the function (for example toggle the fuel pump to see `fuelPumpDC`).

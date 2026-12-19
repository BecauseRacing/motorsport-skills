# EMU Black: Windows client, wizards and autotune

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [software.md](software.md); the sections below were moved here unchanged.

## 1. Wizards

Eleven `<wizard>` entries in 3_061 [menu: Sensors and inputs/IAT, CLT/IAT sensor wizard; Sensors and inputs/IAT, CLT/CLT
sensor wizard; Sensors and inputs/Pressure/Sensor wizard; Sensors and inputs/Temperature/Sensor wizard; Fueling/Autotune;
Fueling/Injectors/Injectors wizard; Ignition/Trigger wizard; Ignition/Coils/Coils dwell wizard; DBW/DBW autotune;
Other/Project comment; CAN, Serial/User defined CAN]. Wizards only generate values. The IAT, pressure and coils-dwell help say the wizard stores no
information about the chosen sensor or coil, so it must be picked again on every run; the other wizards are not described
that way [help: Sensorsandinputs#IATCLT/IATsensorwizard, Sensorsandinputs#Pressure/Sensorwizard,
Ignition#Coils/Coilsdwellwizard].

| Wizard | Writes |
| --- | --- |
| IAT sensor wizard | `iatTbl`, IAT calibration: 14 points, signed byte, C, bins `voltage5VIATBin` [def: iatTbl] |
| CLT sensor wizard | `cltTbl`, 14 points [def: cltTbl] |
| Sensor wizard (Temperature) | The table picked in `Sensor cal. table` |
| Sensor wizard (Pressure) | The `xxxx pressure cal.` table picked in `Sensor cal. table`; predefined sensor or 2 voltage/bar pairs |
| Injectors wizard | `Injectors cal.` = `injOpeningTimeTbl`, 12 x 4, ms, divider 32, bins `vbattVBins` and `effectiveFuelPressureBins` [def: injOpeningTimeTbl] |
| Trigger wizard | Trigger parameters, firing order, ignition coil assignment and injectors [help: Ignition#Triggerwizard] |
| Coils dwell wizard | `Coil dwell time` = `dwellTime`, 12 points, ms, divider 20, x = battery voltage [def: dwellTime] |
| Autotune | Opens the Autotune tool (section 2) |
| DBW autotune | See below |
| Project comment | `commentData`, 64 characters |
| User defined CAN | Custom frames, up to 8 [pdf: guide3 p38]; [can.md](can.md) |

- Temperature wizards take three resistance and temperature points (X values optimised against quantisation), the pull-up
  `Rx` (default 2200 ohm), then a second screen for the voltage and temperature span. A wrong pull-up can make 0 to 5 V miss
  part of the span [help: Sensorsandinputs#IATCLT/IATsensorwizard]. The base map stores `iatSensorCal` only as a struct with
  value 0, no sensor choice [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Injectors wizard: `injectorsSize` (cc/min, default 240) is handed to the wizard; whether it is written is not documented
  [def: injectorsSize]. The wizard's `Sensor type` field (`injectorsType`) and the coil wizard's (`coilType`) have no symbol in
  the memory map (searched), so they are not stored [menu: Fueling/Injectors/Injectors wizard/Sensor type;
  Ignition/Coils/Coils dwell wizard/Sensor type].
- Trigger wizard presets are 11 files in `XML/triggers`: 2JZ VVTI, BMW E36 M52B20, BMW E46 N42B18, BWM E46 M54B30, FORD
  FOCUS MK2 ST225 B5254, LEXUS IS200 1G-FE, LOTUS ELISE CUP 2ZR-FE, MAZDA MX-5 NC, MINI COOPER R50 R53, NISSAN VQ35, VW R32
  BUB BFH [client: XML/triggers]. Detail: [trigger-presets.md](trigger-presets.md).
- DBW calibration tool (Tools menu or the wizard; engine off) [help: DBW#DBWautotune; pdf: guide3 p43-45]:
  - Before: set TPS check and PPS check inputs to None for the run, enable DBW, set the motor PWM frequency (DBW Parameters /
    Output Frequency, default 4000 Hz), pick `Standard throttle` or `BMW S54 ITB`. Check the motor first with DBW /
    Overrides, `Override DC`: the TPS channel must follow the DC Value.
  - Writes: DBW / Parameters `Enable`, `Disable when no RPM`, `TPS limp position voltage`, `Integrator reset threshold`,
    `Throttle plate speed limit`, `Invert motor direction`; Sensors and inputs / TPS, PPS `Voltage for 0%`, `Voltage for
    100%`; DBW `PID above limp position` and `PID below limp position` (P, I, D, Friction factor); tables `Spring DC
    reference`, `Friction characteristic`.
  - Progress channel `dbwCalibrationToolState` (TPS sensor dir, Find 10%, Find 90%, PID tuning, Write data to ECU ...)
    [logdef: dbwCalibrationToolState]. Error messages: [dbw.md](dbw.md).

## 2. Autotune

Turns a log into a proposed VE table. Strategy and lambda target: [lambda.md](lambda.md).
- Conditions for the log: steady state at as many load and RPM points as possible (transients are discarded), coolant at
  normal temperature, Short term trim may stay on, a Lambda target table must exist, the calibration used for the log is
  loaded (or the ECU holding it connected), varied gears and throttle positions [help: Fueling#Autotune; pdf: guide3 p30-31].
- Open: Tools / Autotune, the toolbar icon or Fueling / Autotune; result also under Log / Autotune. Dialog options:
  `Min./Max. RPM`, `Min./Max. TPS`, `Min./Max. MAP` (valid sample ranges), `Transients delay` (data ignored after fuel
  resume or acceleration or deceleration enrichment), `VE table` (table to modify; must be the one used while logging)
  [help: Fueling#Autotune].
- Views: proposed VE (cells with data clear, the rest hatched), actual lambda, number of samples, lambda difference (target
  against measured), VE difference (proposed against current). Selected cells are selected in the VE table too.
  `Apply selection 100%` (key S) copies proposed values; `Apply selection 50%` (Alt+S) averages current and proposed
  [help: Fueling#Autotune].
- Procedure in the help: a VE that runs the engine and is rich at high load, lambda target, drive, run the tool, apply,
  fix unvisited cells by hand (Equalize, E), clear the log, repeat [help: Fueling#Autotune].
- Rejected samples are explained by `autoTuneRejectionReason`: Accepted, Rejected RPM, MAP, TPS, transient, overrun, fuel
  cut, spark cut, acc enrich, WBO [enum: autotuneRejection; logdef: autoTuneRejectionReason].
- Real-time autotune: General options `RTA algorithm`, `RTA delay(ms)` (time between lambda re-evaluations of the cell),
  `RTA power factor(%)` (share of the computed VE change applied: VE 40, target 50, factor 50 % gives 45) [help:
  GeneralHelp#general_options]; channel `realTimeAutoTune` [logdef: realTimeAutoTune]. How it is started: not documented.

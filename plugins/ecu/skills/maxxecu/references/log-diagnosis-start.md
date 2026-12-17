# MaxxECU: log diagnosis, start, sync and power

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Before reading a start log
- 2. No start
- 3. Cranks, no sync
- 4. Starts, then dies
- 5. Voltage and resets
- 6. Flaws to look for

Faults from key-on to the first minute of running, and supply voltage and ECU resets. Running faults (idle, fuel, boost, knock, cuts, sensors) and the general
method are in [log-diagnosis.md](log-diagnosis.md); read its sections 1 and 2 first. Trigger set-up and its fault table:
[trigger.md](trigger.md) sections 13 and 16. Start fuel: [fuel.md](fuel.md) section 8. Idle air after start: [idle.md](idle.md).
Each block: look, tell apart, setting, smallest change, wrong if.

## 1. Before reading a start log

- Record it: internal log at 100 Hz or the PC live logger, started before cranking; the channel set "First start" in
  [logging.md](logging.md) section 9. A 10 Hz log has 2 to 3 rows per crank turn at 250 rpm and cannot show a sync attempt.
- The trigger logger and scope are the tools for the signal itself; a log only shows their results (counters, voltages)
  [help: settings-diagnostics-trigger_logger, settings-diagnostics-trigger_oscilloscope].
- Read Last error code [71] and Error code count [108] at key-on before cranking. 21, 22 (configuration) and 115 (tune locked to
  another ECU's hardware ID) stop the engine for good, whatever else looks right
  [help: information-error_codes-21, information-error_codes-22, information-error_codes-115].
- CLT [18] at key-on must match the real temperature. All start fuel tables run on it.

## 2. No start

- Look: RPM [61] while cranking, In Sync [38], Trigger counter [36], Fuel pulse primary [63], Fuel cut [100], Ignition cut [101], [584], [585],
  Battery [21], CLT [18], TPS [19] or pedal [206], Fuel pump state [1217], Fuel pressure [499], Ignition angle [60], Real dwell [105], [71].
- Tell apart:
  - [61] = 0 and [36] flat: no trigger signal. Input type, pull-up, polarity, arming, wiring: [trigger.md](trigger.md) section 16.
  - [61] shown, [38] = 0: no sync; no injection and no spark by design [help: solutions_and_faq-trigger_problems]. Go to section 3.
  - Sync good, [100] or [101] at 100: read [584]/[585] ([log-diagnosis.md](log-diagnosis.md) section 2). Error 21 stops the wrongly
    configured output (fuel or ignition), 22 both; 115 is a constant full cut of both
    [help: information-error_codes-21, information-error_codes-22, information-error_codes-115].
  - [100] at 100 only while the pedal is pressed: flood clear has been a fuel cut since 1.157; its trigger level is not documented
    [help: software_releases-1_157]. Crank with the foot off. With manual prime enabled (1.160), a pedal above 95% at 0 rpm fires
    injector pulses [help: settings-fuel-fuel_prime]; pumping the pedal before a start can then wet the plugs.
  - [63] near 0 below the cranking limit: crank table (`Fuel Crank Table`, "% of normal fueling" by CLT; it acts below
    `Engine Crank RPM`, default 300 rpm) [help: settings-fuel-fuel_start_warmup_ase] [mtune: default.MaxxECU-save].
  - [63] large and the plugs wet: crank table too rich at the logged CLT, or a false CLT. An open NTC circuit reads very cold.
    Fail-safe is off in the default tune (`CLTSensor Failsafe` 0); with "default values" it substitutes 30 C, with custom values
    `CLT Custom Failsafe Default` (25 in the default tune), and code 12 forces the fan on
    [mtune: default.MaxxECU-save] [help: information-error_codes-12]. See [protection.md](protection.md) section 8.
  - [105] 0 with sync and [101] 0: no coil output matches the ignition mode (code 21 or 22), or output wiring. [60] shows only what was
    commanded.
  - [21] below about 9 V while cranking: dwell is defined at 14 V and stretched by `Ign Dwell VBattPt`/`Ign Dwell BattcorrPt`;
    injector dead time grows as voltage falls ([fuel.md](fuel.md) section 5).
  - [499] low or 0 with [1217] = 1: supply. [499] is the differential across the injector ([log-diagnosis.md](log-diagnosis.md)
    section 4). No prime from a 1.161 firmware: priming was broken from 1.161 until 1.162 [help: software_releases-1_162].
  - Fires, spits, never runs, timing light right: 360 degrees out; flip the cam signal position ([trigger.md](trigger.md) section 16).
- Cheap decisive tests: timing light on cranking against [60] (it also proves spark); start fluid in the intake.
- Setting: crank table by CLT; `Ign Crank Angle` (default 10 deg) or `Ign CrankAngle Table`; prime (`Primepulse Enable`, `Pump Prime Time`).
- Smallest change: fix only the first failing item. One crank table cell or one crank angle step per attempt.
- Wrong if: start fluid does not make it fire either: not fuel; go back to spark and sync. It fires on fluid but not on the changed
  crank table: fuel is not reaching the cylinder (injector output, pressure, wiring), not a table value.

## 3. Cranks, no sync

- Look: [61], [38], [36] Trigger counter, [37] Home counter, Lost sync count [39], Last sync error [40], Home position [50], Trig/Home voltage max,
  min and arm [82], [83], [405], [84], [85], [406], Lasttooth ticks [41], Lasttooth corr [751], Cnt at sync loss [120], [71] (32 to 39)
  [mtune: ecuRealtimeDataDefinitions.xml].
- Tell apart ([trigger.md](trigger.md) section 16):
  - [36] rises, [37] flat with a home sensor: home input type, pull-up, polarity or the Home signal option.
  - [36] and [37] rise, [38] stays 0: pattern not matched; home edge on top of the crank gap (flip home polarity, gating).
  - Peak voltage [82] below the arm level [405] at cranking: teeth are dropped, arming too high for the cranking amplitude.
    Peak far above arm at speed with errors: arming possibly too low for the noise.
  - [751] not steady: the wheel does not match the tooth settings.
  - Codes [mtune: ecuRealtimeDataDefinitions.xml]: 32 timeout is not a fault (signals stopped, engine stopped)
    [help: information-error_codes-32]; 33 too few and 34 too many teeth before the sync signal, 35 trigger signal too early,
    36 too late (no help text; readings in [trigger.md](trigger.md) section 13); 37, 38 cam pattern; 39 no cam with unsynchronised start.
  - Sync lost cranking only on a small high-compression engine: compression stretches a tooth into a false gap; high-compression
    and tolerance options ([trigger.md](trigger.md) section 16).
  - Sync loss only at one RPM or load: [39] and [120] captured at the loss; error 19 (EMI) points at non-resistor plugs, leads, grounds
    [help: information-error_codes-19].
- Setting: Inputs, Trigger/Home inputs: arming table (`Trig voltage TrigVoltagePt`), polarity (`Trigger Polarity`, `Home Polarity`),
  `Trigger Toothcount`, `Trigger Missingtoothcount`, `Trigger Wheeltype`, `Trigger Firsttoothangle`.
- Smallest change: set input type and polarity from the scope first (cranking at 200 ms sample time); then one arming point
  [help: settings-diagnostics-trigger_oscilloscope]. Do not widen tolerances (`Trigger Adv ...`) without a trigger logger capture showing why.
- Wrong if: the trigger logger at the same RPM shows a clean pattern with the new arming (57 short, 1 long at about 3x for 60-2)
  and [36] still misses: then the fault is the decoder choice, not the signal [help: settings-diagnostics-trigger_logger].

## 4. Starts, then dies

- Look: first 10 s after RPM passes the crank limit: [61], [63], [5] and Lambda corr state [670], [18], Engine runtime [69], [38], Sync without
  cam [497], [584], [585], [71], [499], Idle duties [72], [563], step position [77], Idle target [818], oil pressure [804].
- Tell apart by when it dies:
  - At the hand-over, lean: [5] above [81] for a second or two, then RPM sags. Crank fuel ends at `Engine Crank RPM` unless
    `Fuel Startup Hold Time` and `Fuel Startup Ramp Time` (since 1.154) carry it; after that `Fuel ASE Table` (by runtime [69] and CLT;
    last cell 0, forced to 0 after 300 s) and `Fuel Warmup Table` [help: settings-fuel-fuel_start_warmup_ase, software_releases-1_154].
  - At the hand-over, fuel fine, RPM falls: idle air. Crank duty (`Idle Crank Duty`, default 90%), hold time (`Idle Afterstart Hold Time`,
    default 0.5 s), `Afterstart IdleDutyTable`; [72], [563] or [77] drop as the hand-over happens [help: settings-idle_control-settings]
    [mtune: default.MaxxECU-save].
  - About 6 s after start with code 39: unsynchronised start in the "stops if cam is missing" mode found no cam. The help says 3 s;
    1.144 raised it to 6 s [help: settings-inputs-triggers, information-error_codes-39, software_releases-1_144]. [497] shows the state.
    In the "keeps running" mode the engine stays in 360-degree fuel and wasted spark without VVT or knock control; on an engine tuned
    for 720 degrees, load in that state can be catastrophic [help: settings-inputs-triggers].
  - From about 6 s with code 46: oil pressure cut (minimum run time default 5 s, then cut delay default 1 s) [mtune: default.MaxxECU-save]
    [help: information-error_codes-46]. Its cut has no documented reason bit ([protection.md](protection.md) section 2).
  - Wideband not ready ([5] = 0.001) is not a cause: closed loop waits for `Lambdareg MinRuntime` (default 15 s) and `Lambdareg MinCLT`
    (default 10 C) [help: settings-fuel-lambda_control] [mtune: default.MaxxECU-save].
- Smallest change: one ASE cell at the failing CLT and runtime, or one idle after-start duty cell.
- Wrong if: a restart with idle duty forced up by 5 points still dies at the same second while [5] is on target: not air.

## 5. Voltage and resets

- Look: Battery [21], 12V rails [1250], [395], [1251], 5V [16], ECU temps [143], [78], [71], [108], Log Start nr [157], [105], [501].
- Tell apart:
  - [21] dips on crank and recovers: battery or cable. Dips in step with the fan, pump, or the alternator: supply and grounds.
  - Reset: always-on logging starts a new file at every ECU reset [help: settings-configuration-ecu_logging_settings]; Log Start nr [157] probably
    increments. The help says Engine runtime [69] and ECU on time [124] stop counting at 3200 s, though the definitions allow 65000
    [help: advanced-realtime_data] [mtune: ecuRealtimeDataDefinitions.xml]; check before using them to find a late reset.
  - Over-voltage above 18 or 22 V for 0.2 s cuts fuel and ignition, code 48 [help: settings-advanced_filters_error_codes].
  - Error 92 internal temperature over 100 C with battery above 9 V; error 97, 98: hard fault, watchdog [help: information-error_codes-92, information-error_codes-98].
  - Fuel error that follows [21]: dead time ([log-diagnosis.md](log-diagnosis.md) section 3.2); spark energy that follows [21]: dwell voltage correction (`Ign Dwell BattcorrPt`).
- Smallest change: check wiring and grounds first; only then dwell or dead time points.
- Wrong if: forcing the fan or pump on at idle gives no [21] dip: the dips come from another load.

## 6. Flaws to look for

- A start log at 10 Hz, or started after cranking began.
- CLT fail-safe disabled or set to a plausible value, so a broken sensor floods or starves the start.
- Crank, ASE and warm-up tables changed together between two start attempts.
- Unsynchronised start "keeps running" on an engine tuned for sequential, used beyond limp home.
- Arming or tolerances changed without a scope or trigger logger capture.

# Link G4X and G5: cold start, transient fuel and overrun cut

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Order of the start functions
- 2. Pre-Crank Prime
- 3. Crank Enrichment
- 4. Post-Start Enrichment
- 5. Warm-up Enrichment
- 6. Tuning a cold start from logs
- 7. Acceleration Enrichment
- 8. Asynchronous injection and wall wetting
- 9. Overrun Fuel Cut
- 10. Runtime values to log
- 11. Flaws to look for
- 12. Not documented

Equation, IAT correction and overlays: [fuel.md](fuel.md). Idle speed during warm-up: [idle.md](idle.md). Trigger
faults that look like a fuel problem while cranking: [trigger.md](trigger.md).

## 1. Order of the start functions

| Phase | Function | Unit | Ends |
| --- | --- | --- | --- |
| Before cranking | `Pre-Crank Prime` | ms, injectors open once | after the pulse |
| First engine revolution | `First Crank Prime`, on top of crank enrichment | see note | after one revolution |
| Below 400 RPM | `Crank Enrichment` | % | when speed exceeds 400 RPM plus `Crank Hold Time` |
| Running | `Post-Start Enrichment`: `Hold Time` constant, then linear decay over `Decay Time` | % | when it reaches the warm-up value |
| Rest of the run | `Warm-up Enrichment` | % | never; the table is 0 when hot |

Rows: [help: prestart_prime, crankenrichment, poststartenrichment, warmupenrichment] [img: warmupenrichment.jpg].

- Crank enrichment switches at **400 RPM**; the help gives no setting for it [help: crankenrichment]. An engine
  that cranks above 400 RPM (no plugs, small engine, strong starter) leaves crank enrichment while still on the
  starter. An engine that fires at 380 RPM and stays there never enters post-start.
- Expected order of size: crank > post-start > warm-up at the same temperature
  [help: crankenrichment, poststartenrichment].
- The post-start decay runs **down to the current warm-up value**, not to zero. If post-start equals warm-up at
  that temperature, post-start is skipped [help: poststartenrichment].
- The example diagram has first crank at 400%, crank 250%, post-start 180% and warm-up 80%
  [img: warmupenrichment.jpg]. It shows the shape; it is not a recommendation.
- The four enrichments are percentages of the base pulse width and add to other percent trims
  [assumed: section 1 of fuel.md has the log evidence for crank plus IAT].

**Contradiction in the help.** The crank page says that crank and post-start enrichment operate **at the same
time** during `Crank Hold Time` [help: crankenrichment]. The post-start page and the diagram show post-start
taking over **after** the hold time [help: poststartenrichment] [img: warmupenrichment.jpg]. A log settles it:
look at `Crank Enrich` and `Post Start Enrich` in the first seconds above 400 RPM. If both are non-zero and add,
a crank value of 150% with post-start of 80% gives +230% for the length of the hold. The one CSV log available does
not decide it: `Crank Enrich` stays at 135 to 137% with speed readings up to 1766 RPM and `Post Start Enrich` at 0,
but the speed signal keeps falling to 0 and the post-start table is unknown [web: sample-pc-log-csv]. It does show
that crank enrichment does not vanish at the first reading above 400 RPM.

`First Crank Prime` unit: the diagram labels it as % [img: warmupenrichment.jpg], the settings page only says it
adds to crank enrichment [help: crankenrichment], and a PCLink CSV export lists the runtime `First Crank Prime`
in ms [web: sample-pc-log-csv]. Read the unit in PCLink before you propose a number.

## 2. Pre-Crank Prime

Path: Fuel > Cold Start. `Prime Mode` [help: prestart_prime].

| Option | Trigger |
| --- | --- |
| `OFF` | No prime |
| `Key On` | Every time the ECU is powered up |
| `Ign Start Position` | First time the key goes to start; needs a digital input set to `Start Position` wired to the start terminal |

- The `Pre-Crank Prime Time` table holds an opening time in ms. With one axis use ECT; two axes are possible
  [help: prestart_prime, multi_fuel_setup_guide].
- With `Key On` each power cycle injects again. Repeated key cycles while testing or downloading wet the engine;
  the prime is also given when the pump has not yet built pressure, see
  [outputs-functions-2.md](outputs-functions-2.md) for the pump prime.
- The table is an open time, so injector size and pressure do not scale it. New injectors need a new table in
  every equation mode. Whether dead time is added to it is not stated.
- A prime issue was fixed in 6.25.5 / 7.2.5, `First Crank Prime` was improved in 6.29.5 / 7.6.5, and
  fuel pump prime on the Voodoo Neo after a USB power-up in 7.8.2
  [help: ecu_firmware_version_information].
- `Prime Fuel` keeps showing the prime of the last start while the engine runs [help: fuel_runtimes].

## 3. Crank Enrichment

| Setting | Meaning |
| --- | --- |
| `First Crank Prime` | Extra for the first revolution only; not the pre-crank prime |
| `3D Crank Enrich` | `ON`: table with X and Y axis; `OFF`: X only |
| `Crank Enrichment Table` | %, 18 cells in 10 C steps, linear interpolation; use ECT on the X axis |
| `Crank Hold Time` | Seconds that crank enrichment continues after 400 RPM |

All rows: [help: crankenrichment].

- Runtime `First Crank Prime` shows the value to come while the engine stands and goes to 0 as soon as it turns
  [help: fuel_runtimes]. A 0 in a cranking log is normal.
- Typical use of the Y axis is `Multi Fuel Blend` or `% Ethanol` [help: multi_fuel_setup_guide]. `TPS (Main)` as
  Y axis gives a clear-flood function, as the help describes none; the alternative it names is `Injection Mode`
  `Off` [help: injectionmode].
- In the sample log (`Traditional` by its numbers) 137% crank enrichment, a table value of 55 and 82 kPa gave 17.5 ms
  [web: sample-pc-log-csv]. Compare the pulse width and not only the percentage: the base pulse belongs to low
  speed cells that may never have been tuned.

## 4. Post-Start Enrichment

- `Post Start Enrichment Table`: 2D with ECT in 10 C steps, or 3D with free axes [help: poststartenrichment].
- `Hold Time`: enrichment fixed. `Decay Time`: linear fall to warm-up [help: poststartenrichment].
- Whether the table value is frozen at start or follows ECT during the hold is not stated. "Fixed for a set
  length of time" suggests frozen [help: poststartenrichment].
- Do not run closed loop in this phase: set `Startup Timer Lockout` longer than `Crank Hold Time` + `Hold Time` +
  `Decay Time`; that is the purpose the help gives for it [help: closed_loop_lambda_settings].

## 5. Warm-up Enrichment

- 3D table: one axis `TPS (Main)`, the other ECT, because idle needs much more than half throttle at the same
  temperature [help: warmupenrichment].
- Values are % added to the base pulse; negative values are possible from 6.16.15
  [help: ecu_firmware_version_information]. The area around normal temperature must be 0 [help: warmupenrichment].
- `Single` or `Multi Fuel` mode. In `Multi Fuel` two tables are blended by `Multi Fuel Blend`; only with
  `Modelled - Multi Fuel` [help: warmupenrichment].
- With `Charge Temp Correction` in use start this table at 0: cold air density is then already covered, and only
  wall wetting is left [help: charge_temp_correction].
- The runtime reads 0 while post-start is active or shows the target of the decay: not stated. Log both.

A load axis on MAP instead of TPS also works; the multi fuel guide suggests `TP(Main)` (or MAP) against
`Engine Speed` for the two-table mode [help: multi_fuel_setup_guide]. That axis pair has **no temperature axis**,
and warm-up enrichment would then be active on a hot engine. It contradicts the warm-up page, which requires a
temperature axis [help: warmupenrichment]. Follow the warm-up page.

## 6. Tuning a cold start from logs

1. Set `Run When Stalled` to `Yes` for the cold start work, so that the wideband is hot before the first fire
   [help: lambda_wideband]. Set it back to `No` afterwards. With `No` lambda appears only about 30 seconds after
   the start [web: kb-cold-start-lambda], so crank and post-start enrichment cannot be judged from the log. CAN
   Lambda needs the same, see [lambda.md](lambda.md).
2. Log `Prime Fuel`, `Crank Enrich`, `Post Start Enrich`, `Warm Up Enrichment`, `Injection Effective PW`, `ECT`,
   `IAT`, `Charge Temperature`, `Engine Speed`, `MAP`, `Batt Voltage`, `Injection Deadtime`, `Lambda 1` and its
   status.
3. Tune warm-up first from stable cold idle and light load after post-start has ended. Then post-start, then
   crank and prime. In the other order each later change moves the earlier result.
4. Correction for one phase: needed total multiplier = present total multiplier x measured lambda / target
   lambda. With additive trims: new enrichment % = (1 + sum of trims) x measured / target - 1, less the other
   trims.
5. One cold soak gives one column. Interpolate between tested temperatures and mark untested cells.

| Log picture | Likely cause |
| --- | --- |
| Fires, dies as speed passes 400 RPM | Step from crank to post-start too large; raise post-start or `Crank Hold Time` |
| Runs well, then stumbles after a fixed time | End of `Decay Time`: warm-up value too low, or decay too short |
| Lean at 11 V and right at 13.5 V | Dead times, not enrichment ([fuel-2.md](fuel-2.md)) |
| Hot start rich, cold start good | Crank table not reduced at high ECT, or prime on each key cycle |
| Hot restart lean for a minute, IAT high | Heat soaked IAT or `Charge Temperature` removes fuel |
| `Engine Speed` drops to 0 between readings while cranking | Trigger, not fuel |

## 7. Acceleration Enrichment

`Accel Fuel` = `Accel Sens. Table` x delta of TPS or MAP x `Accel Cold Correction Table` [help: accelenrichment].

| Setting | Meaning |
| --- | --- |
| `Accel Mode` | `OFF`, throttle (`TPS (Main)`) or MAP. Throttle is preferred; MAP only without a usable TPS |
| `Fuel adding type` | Modelled modes only. `Pulse Width`: ms added to the pulse. `Mass of Fuel`: added in the equation as mass, so pressure is taken into account; recommended when differential pressure varies |
| `Accel Sens. Table` | Enrichment per rate of change; larger = more fuel |
| `Accel DeadBand` | Rate that must be exceeded, for example 1 TPS %/100ms |
| `Accel Decay` | Percent of the current enrichment removed at each injection event |
| `Accel Cold Correction Table` | Factor by ECT. 1.0 = warm; cold cells above 1.0 |

All rows: [help: accelenrichment].

- Units: `Accel Fuel` is in ms in `Pulse Width` mode and in "mg/cyl x10" in `Mass of Fuel` mode
  [help: accelenrichment, fuel_runtimes]. **The scale is not explained.** A displayed 50 is probably 5 mg per
  cylinder [assumed: the text can also be read as units of 10 mg]. Compare it with the step in `Fuel per Cylinder`
  before you calculate with it.
- Changing `Fuel adding type` changes the unit of the result; the sensitivity table does not carry over.
- Delta units: `TPS Delta` in %/100ms, `MAP Delta` in kPa/100ms [help: analog_runtimes].
- With an electronic throttle the input is still the throttle plate `TPS (Main)`, so the throttle controller and
  its filtering shape the enrichment. The help does not offer APS here.
- Decay starts as soon as the newly calculated value is below the previous one [help: accelenrichment]. During a
  steady throttle movement enrichment holds; when the movement slows it decays.
- Decay is geometric: after n events (1 - decay)^n is left. 50% gives 4, 2, 1, 0.5 ms [help: accelenrichment].

| `Accel Decay` | Events until 10% is left |
| --- | --- |
| 5% | 45 |
| 10% | 22 |
| 20% | 11 |
| 30% | 7 |
| 50% | 4 |

- The number of events per second rises with speed and depends on the injection rate, injection mode and number
  of cylinders [help: accelenrichment]. The same decay number is therefore shorter in time at high speed, and
  changes after a change of `Injection Mode`.
- `Accel Sens.` became a table in 6.16.15 and must be set up after an update from an older version; mass mode
  came in 6.24.370 / 7.1.370; its decay was wrong until 6.28.1 / 7.5.1 [help: ecu_firmware_version_information].
- A noisy TPS or MAP signal above the dead band adds fuel at steady throttle. MAP filtering delays the signal and
  raises the need for acceleration fuel [help: analog_inputs].

## 8. Asynchronous injection and wall wetting

Both are under Fuel > Fuel Setup > Fuel Main.

- `Asynchronous Injection`: extra pulses after the main pulse when the calculated need rises after the fuel of
  that event was already injected. Without it acceleration fuel waits for the next event and is one engine cycle
  late [help: asynchronous_injection].
- `Minimum Asynchronous Injection`: the smallest calculated extra fuel that triggers a pulse; it prevents many
  tiny pulses [help: asynchronous_injection]. Set below the linear range of the injector it delivers random
  amounts. The help gives no unit and no default.
- Asynchronous fuel is not in `Accumulated Fuel Consumption` [help: fuel_usage_runtimes]. No runtime for it is
  documented, so a lambda dip without a matching `Accel Fuel` can come from here.
- `Wall Wetting Compensation`: when the new fuel amount is larger than the previous one, this percentage of extra
  fuel is added. Works all the time, also at the end of fuel cuts, and should reduce the need for acceleration
  enrichment [help: wall_wetting_compensation].
- The help leaves open whether the percentage applies to the increase or to the whole amount. It acts only on
  increases: there is no matching reduction when fuel falls, so a lift-off rich spike is not addressed by it.
- Added in 6.19.37; it caused starting problems until 6.21.12 [help: ecu_firmware_version_information]. On older
  firmware set it to 0 when a start problem is open.
- Order for tuning: dead times and VE, then wall wetting, then `Accel Sens.`, then asynchronous injection.
  Changing wall wetting late invalidates the acceleration tables.

Reading a throttle step in a log: lean spike at the start of the opening and rich tail means more sensitivity
with faster decay; lean after the opening ends means slower decay; rich at the start and lean later on a staged
engine means secondary travel time ([fuel-extra.md](fuel-extra.md), `Sec Accel Fuel`). Shift the wideband trace
by the exhaust transport delay before you judge.

## 9. Overrun Fuel Cut

Starts when throttle is below `TP/AP Threshold` **and** engine speed is above the
`Overrun Deactivation RPM Table` value [help: overrunfuelcut].

| Setting | Meaning | Vendor starting point |
| --- | --- | --- |
| `Fuel Cut Mode` | `ON` / `OFF` | - |
| `Disable Input` | Input that disables the cut (from 6.26.11 / 7.3.11) | - |
| `TP/AP Threshold` | %; `APS (Main)` with an e-throttle; a mix of APS and TPS with cruise control | 1%, slightly above closed |
| `Activation Delay` | s after the conditions are met | - |
| `Torque Reduction/Introduction Time` | s for the retard to ramp in before the cut, and out after it | - |
| `Ignition Retard` | Full retard, entered negative (-10.0) in the example | - |
| `3D Table` | `Off`: 2D table over ECT; `On`: 3D table with free axes | - |
| `Overrun Deactivation RPM Table` | Speed above which the cut is allowed, higher when cold | 500 RPM above idle; 1500 RPM at 80 to 100 C |

All rows: [help: overrun_fuel_cut_settings, overrunfuelcut].

Sequence of the help's example (threshold 5%, delay 0.5 s, time 2.00 s, retard -10, table 1600 RPM)
[help: overrunfuelcut] [img: hmfile_hash_965d97fe.png].

1. Speed above 1600 RPM and throttle falls below 5%.
2. 0.5 s delay.
3. Retard ramps to -10 degrees over 2.00 s. `Overrun Fuel Cut` status is already `Active` in the diagram, but
   fuel still flows.
4. All injectors off; `% Fuel Cut` = 100%.
5. Speed falls to 1600 RPM: fuel returns at once.
6. Retard ramps back to 0 over 2.00 s; the status stays active until then.

- So fuel is cut only `Activation Delay` + `Torque Reduction/Introduction Time` after lift-off: 2.5 s in the
  example. A short lift in a corner never reaches the cut with such values.
- Judge the cut by `% Fuel Cut`, not by the status.
- The cut ends with fuel at full amount while ignition is still retarded.

Lockouts [help: overrunfuelcut, overrun_fuel_cut_settings].

| Condition | Effect |
| --- | --- |
| Anti-lag status `Armed:AL Active` | Cut disabled |
| Gear shift status `Overrun Up Shift` or `Overrun Down Shift` | Cut suspended |
| Torque request above 0 Nm, from 6.31.2 / 7.8.2 | Cut disabled. **Two different values are named**, see below |
| `Disable Input` active | Cut disabled |

- Torque lockout: the two fuel cut pages and the runtime page name `Combined Minimum Torque Request`
  [help: overrunfuelcut, overrun_fuel_cut_settings, torque_management_runtimes], the release notes of 6.31.2 / 7.8.2
  name `Overall Torque Request` [help: ecu_firmware_version_information] [pdf: pclink-7.8.2-release-notes p1]. The first
  is the largest minimum request (DSC, transmission, other); the second also contains the `Driver Torque Request`
  [help: torque_management_runtimes]. Under the second reading a `Driver Torque Request` table above 0 Nm at closed
  pedal blocks the cut for good. If the cut never starts, log both.
- With an e-throttle the plate must be nearly closed when fuel returns, or the car surges [help: overrunfuelcut].
- Set the deactivation speed above the cold idle target of [idle.md](idle.md) at each temperature. If the table
  is below the idle target, the cut can act at idle, speed falls, fuel returns, and idle hunts.
- During the cut closed loop shows `Engine Cut` [help: cll_runtimes] and the wideband reads lean. Exclude
  `% Fuel Cut` > 0 from any fuel table correction.
- There is no RPM hysteresis setting in the help; the ramp time is what separates the off and on points.
- Overrun retard range was raised in 6.19.60 [help: ecu_firmware_version_information].

## 10. Runtime values to log

| Function | Values |
| --- | --- |
| Start | `Prime Fuel`, `First Crank Prime`, `Crank Enrich`, `Post Start Enrich`, `Warm Up Enrichment`, `ECT`, `Engine Speed`, `Injection Effective PW` |
| Transient | `Accel Fuel`, `TPS Delta`, `MAP Delta`, `TPS (Main)`, `MAP`, `Lambda 1`, `AFR/Lambda Target`, `Injector Duty Cycle` |
| Overrun | `Overrun Fuel Cut` status, `% Fuel Cut`, `Overrun Ignition Trim`, `APS (Main)`, `TPS (Main)`, `Engine Speed`, anti-lag and gear shift status |

Names: [help: fuel_runtimes, analog_runtimes, ignition_runtimes] [img: hmfile_hash_965d97fe.png].

## 11. Flaws to look for

| Finding | Why |
| --- | --- |
| `Warm Up Enrichment` above 0 at 80 to 100 C | Enriches a hot engine and hides VE errors [help: warmupenrichment] |
| Warm-up equal to post-start at some temperatures | Post-start is skipped there [help: poststartenrichment] |
| Warm-up table without a temperature axis | Section 5 |
| Crank table on Y axis `% Ethanol` with a sensor that has not read yet | The last stored value is used during the sensor lockout time [help: e85_sensor], see [fuel-extra.md](fuel-extra.md) |
| `Accel Cold Correction Table` not 1.0 when hot | Warm sensitivity is scaled twice [help: accelenrichment] |
| `Accel DeadBand` 0 | TPS noise becomes fuel [help: accelenrichment] |
| `Accel Mode` MAP with a good TPS | Slower signal; not the vendor's preference [help: accelenrichment] |
| `TP/AP Threshold` below the closed throttle reading | The cut never starts [help: overrun_fuel_cut_settings] |
| Threshold set for TPS on an e-throttle car | The value is compared with `APS (Main)` [help: overrunfuelcut] |
| Deactivation table flat over ECT | Cold idle target may lie above it [help: overrun_fuel_cut_settings] |
| Closed loop active during post-start | `Startup Timer Lockout` or ECT lockout too low [help: closed_loop_lambda_settings] |

## 12. Not documented

- Whether crank and post-start enrichment overlap during `Crank Hold Time` (section 1).
- Whether the crank to run threshold of 400 RPM can be changed, and what happens when speed drops below it again.
  A return to crank enrichment on a stall is likely [assumed: log a stall].
- Units and defaults of `Minimum Asynchronous Injection`; which value the wall wetting percentage refers to.
- Whether an "injection event" of the decay is one per cylinder or one per engine. Test: log a throttle blip at
  two speeds and count.
- ECT sensor failure: the function takes the `Error Value` of the input [help: analog_pin_settings], see
  [sensors.md](sensors.md) section 5. Whether any enrichment does more than that is not stated.

# MaxxECU: fuel extras (staging, aux injection, ethanol sensor)

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Staged injection
- 2. Aux injection
- 3. Ethanol sensor input
- 4. Water/methanol injection output

Split from [fuel.md](fuel.md) (sections 4 and 7 there point here). The fuel model, injector data and extra fuel tables are in fuel.md. MTune 1.162.1 unless a version is named.

## 1. Staged injection

Enable on Fuel general; settings on Fuel > Staged injection [help: settings-fuel-staged_injection]:
- Outputs set to "Secondary injector"; secondary N fires with INJ N. Peak-hold secondaries need REV7+.
- Modes (`SecFuel StageType`):
  - Auto transition: secondaries open when primaries max out. Primaries keep injecting. Tune as one system.
  - Manual control (extra fuel table 1, function "secondary injector fuel amount, % of
    theoretically required"): the secondary amount is set only by that table, and every
    enrichment goes to the primaries. Meant for extra fuel or water/methanol, not dual fuel.
  - Primary/secondary changeover (extra fuel table 1, "distribution"): VE sets the total, the
    table sets the share. 0 % = all primary, 100 % = all secondary. 50 % = equal fuel volume, not
    equal duty. Different fuels and sizes are handled. Flow and dead time must be right for a smooth transition.
- Min secondary pulsewidth (`SecFuel Min PW`, since 1.148): below it the secondaries stay off and the primaries deliver everything [help: software_releases-1_148].
- The secondary system has its own stoich (`SecFuel StoichAFR`, same AFR x 10 coding and 20-220 range as the primary), flow, dead time, drivers and adder [maps: SecFuel StoichAFR, SecFuel Injflow] [mtune: ecuSettingsDefinitions.xml]. E10 and E100 were added for the secondaries in 1.143 [help: software_releases-1_143]. A second ethanol sensor for the secondary fuel system exists since 1.162 [help: software_releases-1_162].
- Before 1.146 cranking fuel went to primaries only; before 1.142 auto mode with 360 fueling staged too early [help: software_releases-1_146, software_releases-1_142].
- Staging is on in 1 base map [maps: SecFuel Enable].

Flaws: extra table 1 also used for something else; changeover mode with wrong secondary flow or dead time (step in lambda at the transition); min secondary PW 0 with big secondaries.

## 2. Aux injection

Since 1.140, up to 8 "Aux injector X" outputs; Fuel > Aux injection [help: settings-fuel-aux_injection, software_releases-1_140]:
- Separate from the fuel model. Output is a pulse-width table (ms) or a duty table (%), same pattern and angle as the primaries.
- Optional corrections: CLT, IAT, ASE and lambda correction %.
- Own dead-time table (`AuxInj Deadtime Table`, 0-32 ms) and P&H settings (SPORT, RACE and PRO only) [mtune: ecuSettingsDefinitions.xml].
- Needs a wired trigger. RPM over CAN does not work.

## 3. Ethanol sensor input

Inputs > Ethanol sensor [help: settings-inputs-ethanol_sensor]. Flex fuel, stoich and sensor failure: [fuel.md](fuel.md) section 4.
- Averaging: SHORT 100 ms, MEDIUM 500 ms, LONG 2000 ms, then an exponential filter (alpha 0.95). `Flexfuel Avg Time` 0 in all maps [maps: Flexfuel Avg Time].
- Hold value at load: above an RPM and a MAP the used value freezes for the reactivation delay (s), for return-line sensors that misread at high flow. RT: Ethanol concentration [246] (sensor), Ethanol concentration used [813]. Maps: 3000 rpm, 120 kPa, 120 s; enabled only on the N54 [maps: Flexfuel Hold RPM, Flexfuel Hold MAP, Flexfuel Hold Delay, Flexfuel Hold Enable].
- Custom calibration (since 1.145): error-below and error-above frequency, frequency at 0 % and at 100 %, for methanol and other fuels [help: settings-inputs-ethanol_sensor, software_releases-1_145].

Adding flex fuel to a petrol tune, table by table:

| Table | What to do |
| --- | --- |
| Fuel stoich | "Flex fuel". The floating stoich then also scales crank and warm-up fuel [help: advanced-flexfuel] |
| VE | Leave it. Trim what is left with an extra fuel table over Ethanol concentration [246] |
| Ignition | Needs a second layer: a 4D axis on [246], or an extra ignition table with a blend table. 4D blends in a straight line between its layers; a blend table can follow a curve [help: mtune-true_4d, settings-tuning-extra_ignition_tables] |
| Lambda target | Same choice, if the fuels need different targets under load |
| Boost | Extra adjustment table on duty, or a target table over [246] [help: advanced-flexfuel] |
| Crank fuel | Check cold starts on each fuel. A 4D axis on [246] is the vendor's own example [help: mtune-true_4d] |

Decide what happens when the sensor fails ([fuel.md](fuel.md) section 4): timing and boost follow the same signal.

## 4. Water/methanol injection output

Output function Water/Methanol Injection drives an external water/methanol controller [help: output_functions-water_methanol_injection].
- Enable (`MethInj Enable`, 1.154): disabled, always, or by the digital input "Water/Methanol injection, enable". The help prints the second option as "Disabled - System activated"; read it as enabled. Default 0, off in all maps [mtune: default.MaxxECU-save] [maps: MethInj Enable].
- Output on above start MAP only (`MethInj StartMAP`, kPa abs, 10 to 800, default 150), whatever the RPM or other conditions [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save].
- Low-level sensor (`MethInj FailMode`): off; error 81 only (output stays on); or error 81, active boost table forced to 0 and pump stopped. The default tune stores 7, outside the three listed options: set it explicitly [mtune: default.MaxxECU-save].
- Fuel correction (`MethInj FuelCorr Enable`, default off): subtracts the pure-methanol flow from `MethInj FuelCorr Flow Table` (l/h, 0 to 300) from the primary pulse after a delay (`MethInj FuelDelay`, 0 to 3 s, default 0.2) for pump pressure build-up. Enter methanol flow only, not the water share [help: output_functions-water_methanol_injection] [mtune: ecuSettingsDefinitions.xml].
- Flaw: fuel correction on with a mix ratio or nozzle change not reflected in the flow table leans the engine the moment the pump starts.

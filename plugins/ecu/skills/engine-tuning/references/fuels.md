# Engine tuning: fuels

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Lambda first
- Property table
- Fuel quantity when switching
- Octane: RON, MON, AKI and sensitivity
- Pump gasoline and race fuels
- Ethanol blends and pump E85
- Flex fuel and blending
- Methanol
- LPG and CNG
- Switching fuel: what to re-check
- Fuel system compatibility and fuel quality
- What to check in a tune

Spark-ignition fuels only. Diesel is in [diesel.md](diesel.md). How to build
and correct the fuel table is in [fuelling.md](fuelling.md). Spark demand per
fuel is in [ignition.md](ignition.md).

## Lambda first

- A wideband sensor measures oxygen excess, so it reads lambda directly. It does
  not know the fuel. An AFR display is lambda times the stoich value typed into
  the meter or ECU [src: hpa-flex-afr-vs-lambda, enginelabs-wideband-realities].
- Pump gasoline with 10 % ethanol has a stoich of about 14.1, not 14.7. A meter
  set to 14.7 is wrong by about half a ratio on it [src: enginelabs-wideband-realities].
- Many tuners leave the meter at 14.7 on every fuel. The meter then acts as a
  lambda meter with a scale factor: "12.5" means lambda 0.85 on any fuel
  [src: hpa-flex-afr-vs-lambda]. Always ask which stoich a log or table uses
  before you read an AFR number.
- Write targets, limits and log analysis in lambda. Give AFR only in brackets
  with the fuel named, for example lambda 0.80 (11.8 AFR gasoline).

## Property table

Typical values. Real fuels vary by batch, season and market. Btu values in the
DOE table were converted at 1 Btu/lb = 2.326 kJ/kg.

| Fuel | Stoich AFR (mass) | Density kg/L | LHV MJ/kg | Latent heat kJ/kg fuel | Latent heat kJ per kg air at lambda 1 | Energy MJ per kg air at lambda 1 | Energy MJ per kg mixture at lambda 1 | RON / MON |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Gasoline (no ethanol) | 14.7; petroleum fuels 14.2 to 15 [src: doe-afdc-properties-of-fuels, mit-261-lec4] | 0.72 to 0.78 [src: doe-afdc-properties-of-fuels] | 41.9 to 44.2 [src: doe-afdc-properties-of-fuels] | about 350 [src: doe-afdc-properties-of-fuels] | about 23 [src: doe-afdc-properties-of-fuels] | 3.00 [src: doe-afdc-properties-of-fuels] | 2.67 to 2.82 (calc) | RON 90 to 100, MON 81 to 90 [src: doe-afdc-properties-of-fuels] |
| E10 | 14.1 (calc below) [src: enginelabs-wideband-realities] | about 0.745 (calc) | | | | | | |
| E85 (85 % by volume) | 9.8 [src: hpa-flex-fuel-characteristics] | about 0.78 [src: hpa-flex-fuel-characteristics] | about 29 (calc) | | | | | EN spec: RON min 104, MON min 88 [src: iea-amf-ethanol] |
| Ethanol | 9.0 [src: doe-afdc-properties-of-fuels, iea-amf-ethanol] | 0.79 [src: iea-amf-ethanol] | 26.7 [src: doe-afdc-properties-of-fuels] | 921 [src: doe-afdc-properties-of-fuels] | 102 [src: doe-afdc-properties-of-fuels] | 2.98 [src: doe-afdc-properties-of-fuels] | 2.67 (calc) | neat 108 / 92; blending RON 120 to 135, MON 100 to 106 [src: doe-afdc-properties-of-fuels, iea-amf-ethanol] |
| Methanol | 6.45 (6.4 in IEA) [src: doe-afdc-properties-of-fuels, iea-amf-methanol] | 0.796 [src: iea-amf-methanol] | 19.9 [src: iea-amf-methanol] | 1160 to 1177 [src: iea-amf-methanol, doe-afdc-properties-of-fuels] | 182 [src: doe-afdc-properties-of-fuels] | 3.09 [src: doe-afdc-properties-of-fuels] | 2.68 (calc) | neat 107 / 92 [src: doe-afdc-properties-of-fuels] |
| Propane | 15.7 [src: doe-afdc-properties-of-fuels] | 0.508 as liquid [src: doe-afdc-properties-of-fuels] | 46.1 [src: doe-afdc-properties-of-fuels] | 449 (liquid only) [src: doe-afdc-properties-of-fuels] | n/a as gas | 2.93 (calc) | 2.76 (calc) | 112 / 97 [src: doe-afdc-properties-of-fuels] |
| Autogas LPG (propane/butane) | 15.4 [src: iea-amf-lpg] | 0.50 to 0.58 as liquid [src: iea-amf-lpg] | | | | | | RON 94 to 112, MON 89 to 98; EN 589 MON min 89 [src: iea-amf-lpg] |
| Natural gas (methane) | 17.2 [src: doe-afdc-properties-of-fuels] | gas | 49.5 [src: doe-afdc-properties-of-fuels] | n/a | n/a | 2.88 (calc) | 2.72 (calc) | (R+M)/2 above 120 [src: doe-afdc-properties-of-fuels] |

How to read it:

- Energy per kg of air at lambda 1 is almost the same for all of them (2.9 to
  3.1 MJ). Changing fuel does not add much power by itself. Alcohol power gains
  come from knock resistance and charge cooling, which allow more spark, boost
  or compression [src: doe-afdc-properties-of-fuels, iea-amf-methanol].
- Methanol gives about 3 % more energy per kg of air than gasoline
  [src: doe-afdc-properties-of-fuels].
- Charge cooling: full evaporation of a lambda 1 mixture in adiabatic air would
  cool it by about 19 deg C for iso-octane, 80 deg C for ethanol and 128 deg C
  for methanol. With port injection most of that heat comes from the port
  walls, so the full charge-cooling gain is mainly a direct-injection effect
  [src: mit-261-lec8].
- The neat-alcohol RON and MON values come from lab methods that do not suit
  neat oxygenates. Do not use them to predict knock-limited compression ratio
  [src: doe-afdc-properties-of-fuels].
- Neat ethanol and methanol RON/MON are pure-component values. Blends behave
  non-linearly (see blending RON).

## Fuel quantity when switching

At equal lambda, fuel mass per kg of air is 1 / stoich. Volume is mass divided
by density. So the volume multiplier against gasoline is:

```
multiplier = (stoich_gasoline / stoich_new) x (density_gasoline / density_new)
```

Worked with gasoline 14.7 and 0.74 kg/L, ethanol 9.0 and 0.79 kg/L, methanol
6.45 and 0.796 kg/L. Blend stoich uses the MASS fraction of ethanol, not the
volume fraction [src: hpa-flex-fuel-characteristics]:

```
E85: ethanol mass = 0.85 x 0.79 = 0.672 kg; gasoline mass = 0.15 x 0.74 = 0.111 kg
     mass fraction ethanol = 0.672 / 0.783 = 0.858
     stoich = 0.858 x 9.0 + 0.142 x 14.7 = 9.81
     multiplier = (14.7 / 9.81) x (0.74 / 0.783) = 1.499 x 0.945 = 1.42
```

| Fuel | Stoich (calc) | Extra mass at equal lambda | Volume multiplier vs gasoline |
| --- | --- | --- | --- |
| E10 | 14.10 | +4 % | 1.04 |
| E30 | 12.91 | +14 % | 1.12 |
| E51 (lowest pump "E85" class) | 11.70 | +26 % | 1.22 |
| E70 | 10.63 | +38 % | 1.32 |
| E85 | 9.81 | +50 % | 1.42 |
| E100 | 9.00 | +63 % | 1.53 |
| M100 | 6.45 | +128 % | 2.12 |

- This matches the common practitioner figure of about 40 % more volume for
  E85 [src: hpa-flex-fuel-characteristics]. Methanol needs a little over twice
  the gasoline volume at the same lambda (calc). Rich methanol targets (see
  that section) push this further: at lambda 0.70 instead of 0.80 that is
  another 14 % (calc, 0.80 / 0.70).
- All multipliers above are at EQUAL LAMBDA. Do not mix them with the
  energy-per-litre comparison (a litre of true E85 holds about 71 % of the
  energy of a litre of gasoline, calc from the table); fuel is metered to air,
  not to energy.
- An injector flows slightly less VOLUME of a denser fuel at the same pressure.
  Orifice flow scales with the square root of (pressure drop / density)
  [src: nasa-stanford-injector-cda]. For E85 against gasoline that is about
  2.7 % less volume (calc). So injector TIME scales by the volume multiplier
  times sqrt(density_new / density_gasoline): about 1.46 for E85 and 2.20 for
  M100 (calc), against 1.42 and 2.12 for volume. The practitioner source puts
  the reduced flow down to viscosity, says it is usually ignored and lets the
  fuel table absorb it [src: hpa-flex-fuel-characteristics]. Size duty with
  the larger number.
- Fuel density falls about 0.1 % per deg C for gasoline, a little more for
  ethanol. A 60 to 70 deg C fuel temperature swing moves fuel mass by about 7 %
  [src: hpa-flex-fuel-characteristics]. Hot returned fuel and heat soak show
  up as lean drift.

## Octane: RON, MON, AKI and sensitivity

- RON and MON are two lab knock tests that differ in operating conditions
  [src: eia-octane-in-depth]. MON is the more severe test, so MON is lower [assumed: ASTM D2699/D2700 test conditions].
- Sensitivity S = RON - MON. Gasoline is typically 8 to 10, ethanol about 14
  [src: iea-amf-ethanol]. Encyclopedic sources give 8 to 12 for gasoline
  [src: wikipedia-octane-rating].
- The US and Canada label pumps with AKI = (RON + MON) / 2
  [src: eia-octane-in-depth]. Most other markets label RON. For the same fuel,
  AKI is 4 to 6 numbers lower than RON [src: wikipedia-octane-rating]. So US
  "91" premium is roughly a 95 to 97 RON fuel, and US "87" roughly 91 to 93
  RON (calc from those figures). Never compare a US number with a European one
  directly.
- Real knock resistance is closer to the octane index OI = RON - K x S
  [src: sandia-oi-fy2017]. K = 0 means RON matters, K = 1 means MON matters.
  Modern engines tested around 2009 gave K of -0.6 to 0.2 [src: anl-hoth-ron-2023].
  A boosted DISI engine at 146 kPa intake gave K = -2.1 [src: sandia-oi-fy2017].
- Consequence: on a modern boosted engine, a high-sensitivity fuel (ethanol
  blends, many oxygenated fuels) resists knock better than its RON suggests,
  and MON understates it. On older or hot-running engines K is higher and MON
  matters more. Treat octane numbers as a ranking, not a timing value. Find
  the spark limit with knock detection ([ignition.md](ignition.md)).

## Pump gasoline and race fuels

- Pump gasoline in many markets contains up to 10 % ethanol, and its stoich is
  then about 14.1 [src: enginelabs-wideband-realities, iea-amf-ethanol]. A
  modern closed-loop engine absorbs this in its trims; an open-loop race tune
  does not.
- Vapour pressure is higher in winter fuel (about 0.75 bar RVP) than summer
  fuel (about 0.61 bar) [src: mit-261-lec7]. Winter fuel starts more easily and
  vaporises more in hot fuel systems. A cold-start or hot-restart calibration
  made in one season may need checking in the other.
- Race fuels: get stoich, specific gravity, oxygen content and lead content
  from the supplier sheet for the exact product. Oxygenated race fuels have a
  lower stoich than gasoline, so the AFR scale moves [src: enginelabs-wideband-realities].
  Never assume a stoich for a race fuel.
- Leaded fuel shortens wideband sensor life (lead, phosphorus, silicon and
  halogens all do) [src: bosch-aftermarket-lsu-catalog] and destroys catalysts.
  It is not road legal in most markets.
- Practitioner reports: turbocharged engines run well near lambda 0.80 at full
  boost on pump gasoline, E85 and common race gasolines alike
  [src: hpa-afr-fuel-type]. Methanol is the exception (see below).

## Ethanol blends and pump E85

- US "E85" may legally contain 51 % to 83 % ethanol depending on region and
  season; it is lower in winter in cold climates to help starting
  [src: afdc-fuel-properties-chart]. Its heating value varies from 83,950
  to 95,450 Btu/gal with that range [src: afdc-fuel-properties-chart].
  Other markets have their own specs (EN 15293 in Europe) [src: iea-amf-ethanol].
- The gasoline part of pump E85 has no octane requirement, so knock resistance
  varies as well as stoich [src: hpa-flex-pump-vs-commercial-e85].
- Size of the risk: an engine tuned to lambda 0.80 on E51 and then filled with
  true E85 runs at about lambda 0.96 at full load [src: hpa-flex-precautions].
  The stoich ratio alone gives 0.80 x 11.70 / 9.81 = 0.954; the same injector
  time delivers about 1 % more mass of the denser E85 (square-root law), so
  about 0.94 (calc). Either way it is a dangerous lean shift under boost.
- Residual fuel dilutes the blend: 5 L of gasoline left in the tank plus 20 L
  of E85 gives about E68 [src: hpa-flex-swapping-fuel]. Lines, filter and rail
  can hold about 2 L more [src: hpa-flex-precautions].
- Without an ethanol content sensor, ask the user to measure the ethanol
  content (test kit) of each fill and to keep margin in lambda, spark and boost.
- Knock resistance rises fastest from E0 to about E35 to E40, more slowly to
  about E70 to E80, and little beyond [src: hpa-flex-ignition, hpa-flex-mixing-blends]. E30 to E40 gives much of the knock benefit with
  only 12 to 16 % more fuel volume (calc above).
- Cold start: neat ethanol will not start below about +12 deg C; at least 15 %
  gasoline is needed [src: iea-amf-ethanol]. At or below 0 deg C, blends above
  about 50 % ethanol are hard to start [src: hpa-flex-cold-start].
- Commercial race E85 has a guaranteed ethanol content and usually a higher
  octane gasoline part [src: hpa-flex-pump-vs-commercial-e85].

## Flex fuel and blending

- An ethanol content sensor (the common Continental/GM type) is a capacitive
  sensor. It outputs a square wave: frequency gives ethanol content, 50 Hz for
  0 % and 150 Hz for 100 %; pulse width gives fuel temperature, 1 ms for
  -40 deg C to 5 ms for 125 deg C [src: hpa-flex-sensors].
- Wiring traps: it needs 9 to 18 V supply (not a 5 V sensor supply) and a
  pull-up on the ECU input; reading the wrong edge gives garbage temperature
  [src: hpa-flex-sensors].
- Fit it where fuel flows steadily. On a return line near pump capacity, the
  reading becomes erratic at high load. A low false reading makes the ECU
  blend back toward gasoline maps and the engine runs lean
  [src: hpa-flex-sensor-flow, hpa-flex-ethanol-hold]. In a full-load log, the
  ethanol reading should move no more than about 1 to 2 % [src: hpa-flex-ethanol-hold].
  A hold or latch function can freeze the value above a load threshold.
- Two common ECU approaches: (a) the ECU knows stoich and density versus
  ethanol content and computes fuel, plus a trim table for residual error;
  (b) the tuner tunes a gasoline and an ethanol table and a blend table
  interpolates between them [src: hpa-flex-fuel-characteristics, hpa-flex-blend-tables]. Check in the ECU skill which one it uses.
- Blend tables do not have to be linear. Spark blending is often aggressive
  from E0 to E40 because knock resistance rises fastest there
  [src: hpa-flex-blend-tables].
- Trap: if boost on ethanol exceeds what was safe on gasoline, the gasoline fuel
  table above that load was never tuned. At intermediate blends the ECU
  interpolates from that untested region. Set the blend table at a load tuned
  on both fuels, then correct the gasoline table above its tuned load range
  [src: hpa-flex-blend-considerations].
- Verify a flex tune at several ethanol contents, not only at the two ends
  [src: hpa-flex-blend-tables].
- Boost targets, cranking, after-start and warm-up enrichment also need a
  blend [src: hpa-flex-cold-start]. Protection limits must not rise with ethanol
  content until the content reading is proven reliable.

## Methanol

- Stoich 6.45; needs about 2.1 times the gasoline volume at the same lambda
  (calc). Plan injectors, pump, lines and regulator for this before tuning.
- Lambda targets are true lambda (measured lambda, not a gasoline-scaled
  AFR); on a meter fixed at 14.7, lambda 0.68 shows as "10.0". One
  practitioner: turbocharged methanol needs about lambda 0.68, and lambda 0.80
  at high boost would most likely end in engine failure [src: hpa-afr-fuel-type].
  The same practitioner, for short drag passes on small-displacement turbo
  engines at up to about 47 psi (3.2 bar) boost, ran 0.72 and richened to
  0.69 to 0.70 at the top end to hold EGT at or below about 750 deg C; big
  displacement Pro Mod engines run 0.50 to 0.55; long full-load events (jet
  sprint, land speed) run richer than drag cars [src: hpa-webinar-240-methanol].
  A second source: about 5:1 methanol AFR (lambda about 0.77) for a high
  compression NA engine with mechanical injection, and 3.4:1 (lambda 0.52) as
  best power on a blown alcohol V8; 3.7:1 (0.57) melted two pistons and 3.1:1
  (0.48) misfired [src: enginelabs-by-the-numbers-lambda].
- So the methanol rich limit is set by misfire, not by power loss; power falls
  little on the rich side [src: hpa-webinar-240-methanol]. Start rich and lean
  only with EGT, plug and engine-builder evidence. Treat these as starting
  points for the stated engines, not as rules.
- Many wideband controllers read only to lambda 0.65 (the LSU 4.9 range
  [src: bosch-motorsport-lsu49]); richer targets need an extended calibration
  or a wider-range sensor [src: hpa-webinar-240-methanol]. A reading pinned at
  the bottom of the range is not a measurement.
- Pre-ignition: methanol has low ignition energy and high laminar flame
  speed, so hot spots ignite it. Sustained pre-ignition comes from overheated
  parts; sporadic pre-ignition from oil droplets; residual gas trapped in the
  spark plug can also start it [src: energies-2024-methanol-preignition].
  M85 was more prone to pre-ignition than gasoline in a lab engine, and
  platinum-tipped plugs were highly susceptible [src: sae-892061-methanol-preignition].
  Use a plug heat range and tip material the fuel supplier or engine builder
  approves. Pre-ignition is not stopped by retarding spark (see
  [ignition.md](ignition.md)).
- Corrosion: methanol attacks the oxide layer that protects aluminium; it is
  hygroscopic and electrically conductive, so absorbed water and
  contaminants raise galvanic corrosion [src: methanol-institute-sgs-properties].
  Magnesium, terne-plated steel and aluminium corroded in bench tests
  [src: methanol-institute-sgs-properties]. Methanol also lubricates poorly
  and can degrade engine oil [src: methanol-institute-sgs-properties].
  Every wetted part must be rated for methanol; flush or store the system as
  the supplier says.
- Toxic by swallowing, breathing or skin contact [src: afdc-fuel-properties-chart].
- A methanol fire burns with a pale blue flame that can be invisible in
  daylight, with no black smoke and little radiated heat. Find it with a
  thermal camera or by sweeping (water spray, broom) before reaching in
  [src: methanol-institute-safe-handling, noaa-cameo-methanol]. Use
  alcohol-resistant foam, dry chemical or CO2 for small fires; a plain water
  stream may not work [src: noaa-cameo-methanol]. Methanol flash point is
  about 11 deg C [src: methanol-institute-safe-handling], so vapour above an
  open container can ignite at room temperature. Treat any leak as a fire.
- The LSU 4.9 data sheet lists gasoline, diesel and E85 as compatible fuels,
  not methanol [src: bosch-motorsport-lsu49]. Ask the wideband maker about
  methanol accuracy and sensor life.

## LPG and CNG

- Gaseous fuels take up intake volume that air would otherwise fill. Port
  injected natural gas lowers volumetric efficiency and power density
  [src: anl-sevik-ng-di-2017]. At lambda 1 the fuel is about 9.5 % of the
  mixture volume for methane and 4 % for propane (calc from stoich and
  molar mass), against about 2 % for fully vaporised gasoline
  [src: doe-afdc-properties-of-fuels]. Expect several percent less full-load
  air (calc, [assumed] size), and so less torque, on port-injected gas. Use a VE or air model that
  accounts for this, or re-tune VE for gas.
- LPG composition varies by country and season: about 60 % propane and 40 %
  butane in the Netherlands, mostly propane in Canada, USA and Sweden. Butane
  vapour pressure is too low to leave the tank in cold weather. Olefins lower
  the octane and form deposits [src: iea-amf-lpg]. Stoich moves between about
  15.4 and 15.7 with the mix [src: iea-amf-lpg, doe-afdc-properties-of-fuels].
- Natural gas composition also varies by supply; check the local gas quality
  data before relying on a stoich of 17.2.
- Gas injector mass flow depends on gas pressure and temperature at the
  injector. Log both, and check in the ECU skill how the gas system corrects
  for them.
- Gas fuels have high octane (propane RON 112 / MON 97; natural gas (R+M)/2
  above 120) [src: doe-afdc-properties-of-fuels], but they burn differently:
  build the spark table from tests, not from the gasoline table plus an
  offset. See [ignition.md](ignition.md).
- Dual-fuel conversions are usually road-certified systems. Changing their
  calibration can affect road legality.

## Switching fuel: what to re-check

| Item | Direction when going gasoline to alcohol | Why |
| --- | --- | --- |
| Stoich setting / fuel constants | Lower (14.7 to 9.8 for E85, 6.45 for methanol) | Fuel mass per air changes [src: hpa-flex-fuel-characteristics] |
| Injector flow, fuel density | Mass flow per ms rises a little, volume per ms falls about 3 % on E85 | Orifice flow depends on density [src: nasa-stanford-injector-cda] |
| Base fuel table (pulse-width ECUs) | Scale up by the injector-time multiplier (about 1.46 for E85, 2.2 for methanol, calc) | The table holds fuel time, not air [src: hpa-efi-fuel-models] |
| VE table (VE-model ECUs) | Should stay if stoich and injector data are right; small trim | VE describes air, not fuel [src: hpa-efi-fuel-models] |
| Injector duty, pump and line capacity | Up about 40 to 46 % for E85, about 2.1 to 2.2 times for methanol | Multiplier table and square-root note; practitioner uses 1.4 for E85 [src: hpa-flex-fuel-system-requirements] |
| Lambda targets | Same for E85 (about 0.80 boosted); much richer for methanol (about 0.68 to 0.72 boosted, see Methanol) | Practitioner data [src: hpa-afr-fuel-type, hpa-webinar-240-methanol] |
| Spark, knock-limited areas | Often more (10 deg or more on boost is common) | Higher knock resistance [src: hpa-flex-ignition] |
| Spark, MBT-limited areas (cruise) | Same or slightly less | Faster burn [src: hpa-flex-ignition] |
| Boost target | May rise, only after fuel and spark are proven | See [forced-induction.md](forced-induction.md) |
| Cranking enrichment | Up; start near 1.5 times the gasoline value and add about 10 % per test | Poor vaporisation [src: hpa-flex-cold-start] |
| After-start and warm-up | Small increase when mild; far more in deep cold, see [driveability.md](driveability.md) | [src: hpa-flex-cold-start] |
| Transient (accel) fuel | Re-tune | Wall-film behaviour differs with fuel; see [driveability.md](driveability.md) |
| Closed-loop trims, learned values | Reset after the change, then watch | Trims would otherwise carry the old fuel |
| Lambda protection limits | Keep in lambda, re-check | AFR limits silently change meaning |
| Wideband meter stoich | Set it, or agree that the scale is fixed at 14.7 | [src: hpa-flex-afr-vs-lambda] |

Change one subject per step (see [method.md](method.md)). Do the fuel quantity
first, confirm lambda, then spark, then boost.

## Fuel system compatibility and fuel quality

- Older fuel systems may have O-rings, hoses or pumps that alcohol attacks.
  Check every wetted part is rated for the fuel [src: hpa-flex-fuel-system-requirements].
- Some commercial E85 contains MTBE, which some aftermarket injectors do not
  tolerate [src: hpa-flex-fuel-system-requirements].
- Ethanol absorbs water. Corroded injectors may keep working but flow less,
  and a weak pump gives low pressure, both making the engine lean at high load
  [src: hpa-flex-precautions]. A practitioner drains E85 from cars stored more
  than one to two weeks [src: hpa-flex-precautions].
- Mixing E85 and gasoline can cause phase separation, especially with
  intermediate blends and at low temperature [src: iea-amf-ethanol].
- Fuel that has been stored for a long time can lose its light ends and
  start poorly. Ask the fuel's age when starting or idle changed for no reason.

## What to check in a tune

| What you see | Why it is wrong | What to do |
| --- | --- | --- |
| Stoich constant 14.7 while the user says E85 (or the reverse) | Every AFR-based number and possibly the fuel maths is off by about 50 % | Ask which fuel and which convention; fix before any other change |
| Targets or limits written in AFR, fuel unknown | Same AFR means a different lambda on each fuel | Convert to lambda with the confirmed stoich |
| Pump-E85 tune with no ethanol sensor and lambda near 0.80 on boost | One fill of E85 at the top of the range can lean it to about 0.95 | Ask for ethanol test results; add margin or fit a sensor |
| Flex blend tables that reach 100 % well below the measured ethanol range | ECU uses ethanol maps on low-ethanol fuel | Check blend axes against real fuel tests |
| Ethanol reading that drops at high load in logs | Sensor flow problem; ECU blends toward gasoline | Fix flow or use a hold function; do not tune around it |
| Methanol tune with gasoline-style lambda targets (0.80 or leaner) under boost | Practitioner data says methanol needs much richer | Ask the engine builder; check EGT and plugs |
| Methanol log pinned at lambda 0.65 | Controller at the end of its range; true lambda unknown | Extended-range calibration or other sensor before tuning |
| Injector duty near the limit after a fuel change | Alcohols need about 45 to 120 % more injector time (calc) | Size the fuel system before tuning load |
| Spark table copied from gasoline and advanced everywhere | Cruise areas may need less, not more | Advance only in proven knock-limited areas, test MBT |
| Cranking tables unchanged after switching to alcohol | Hard starting, flooded plugs | Increase cranking fuel in steps of about 10 % |

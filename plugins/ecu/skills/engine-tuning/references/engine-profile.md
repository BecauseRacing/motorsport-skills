# Engine tuning: engine profile and approach

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Questions to ask
- 2. Approach by aspiration
- 3. Approach by fuel
- 4. Approach by engine type
- 5. Combining them
- 6. Combinations that go wrong

Profile the engine before advising. Pick one row from each of sections 2, 3 and 4,
then combine them with section 5. This file gives direction only. Numbers, with their
conditions and sources, are in the linked files.

## 1. Questions to ask

Ask only what the request needs, in one list. Use what the files already show. Accept
"unknown", write it down, and do not fill it in.

| Ask | Why it matters | If unknown |
| --- | --- | --- |
| Engine: make, code, displacement, cylinders, bore and stroke | Airflow, piston speed, knock frequency, known weak points | Must know |
| Cycle and type: four-stroke, two-stroke, rotary, diesel | Decides which rules apply at all | Must know |
| Compression ratio, chamber, pistons and rods stock or forged | Knock margin, spark demand, torque limit | Assume stock and weak |
| Aspiration: none, turbo, supercharger (type), nitrous; planned boost | Load range, what limits power | Must know before load |
| Charge cooling: none, air, water, water or methanol injection | Knock margin, what a failure does | Assume none |
| Fuel in the tank now: grade with RON or AKI, ethanol content tested or not | Knock limit, fuel flow, lambda scale | Assume the lowest grade it may ever get |
| Fuel system: port, direct or both; injector part number and flow at which pressure; pump; regulator | Fuel supply limit | Must know before load |
| Cams: stock or duration and lift; variable timing; throttle: plenum or individual | Idle, load sensing, VE shape | Assume stock if the owner says so |
| Use: road, track, drag, endurance, towing, marine, aircraft | Heat soak, time at load, margin | Assume long full load |
| Place: altitude, hottest expected day | Pressure ratio, margin | Ask |
| Condition: hours, compression figures, oil use, recent failure | A worn engine has less margin | Assume worn |
| Measurement: wideband (position), knock detection, EGT, fuel and oil pressure, dyno | What may be tuned at all | No knock detection means no high load |
| Protections present and tested | Gate for load | Treat as absent |
| Owner's limits: rpm, power, risk, emissions rules | Where to stop | Must agree before load |

Aircraft engines: explain, but do not propose a calibration. They need approved data
and a licensed person.

## 2. Approach by aspiration

| Aspiration | Usually limited by | What to work on, in order | Traps | Read |
| --- | --- | --- | --- | --- |
| Naturally aspirated, moderate compression | Airflow | Lambda slightly rich of best torque, spark to best torque, cam timing, then intake and exhaust lengths | Chasing spark past best torque; expecting large gains | [naturally-aspirated.md](naturally-aspirated.md) |
| Naturally aspirated, high compression | Knock around peak torque, airflow above | As above, with spark approached from the retarded side | Treating it as knock-free because there is no boost | [naturally-aspirated.md](naturally-aspirated.md), [ignition.md](ignition.md) |
| Individual throttles, very long cams | Load sensing | Choose the load model first, then idle and small openings | Trusting MAP or the wideband at idle | [naturally-aspirated.md](naturally-aspirated.md), [fuelling.md](fuelling.md) |
| Intake restrictor | Choked flow above some speed | Torque below the choke point, fuel and spark for a flat power curve | Raising rpm where airflow no longer rises | [naturally-aspirated.md](naturally-aspirated.md) |
| Turbo | Knock at peak torque; exhaust heat and turbo speed at the top | Wastegate pressure first, fuel, spark, then boost steps | Full boost at low speed; retarding until the turbine overheats | [forced-induction.md](forced-induction.md) |
| Supercharger, positive displacement | Charge temperature and knock from low speed up | Boost set by pulley: start with the smallest ratio, watch charge temperature | No wastegate to reduce boost; heat soak; drive power is not in MAP | [forced-induction.md](forced-induction.md) |
| Supercharger, centrifugal | Boost rises with rpm, so the limit is near the rev limit | Build up by rev limit: raise maximum rpm in steps | The most dangerous cell is the last one, reached last | [forced-induction.md](forced-induction.md) |
| Boost added to a high-compression engine | Knock, at much lower boost than for an engine built for boost | Low boost, best charge cooling and fuel, conservative spark | Copying a map from a low-compression turbo version | [forced-induction.md](forced-induction.md), [ignition.md](ignition.md) |
| Nitrous | Cylinder pressure and fuel supply, worst at low rpm | Perfect base tune first, smallest jet, retard, interlocks | Activation at low rpm or part throttle; fuel side failing alone | [power-adders.md](power-adders.md) |
| Water or methanol injection | The failure case | Decide what happens when flow stops before using the margin | A tune that needs the flow, without a flow check | [power-adders.md](power-adders.md) |
| Diesel, any boost | Smoke, EGT, cylinder pressure | Air first, then fuel by measured air, then injection timing | Using lambda 1 or spark logic | [diesel.md](diesel.md) |

## 3. Approach by fuel

Details, properties and sources: [fuels.md](fuels.md).

| Fuel | What changes against pump gasoline | Priority |
| --- | --- | --- |
| Low or unknown octane pump gasoline | Less knock margin, varies by season and station | Leave margin. Tune on the worst fuel the owner will use |
| High octane pump or race gasoline | More knock margin. Power only if the engine was knock-limited. Some race fuels are oxygenated and need more fuel | Get the data sheet. Write the required fuel into the hand-over |
| E85 and high ethanol blends | Much more fuel volume, strong charge cooling, high knock resistance, harder cold start | Fuel supply first, then test the ethanol content, then fuel tables, then spark. Cold start on its own days |
| Flex fuel | Every table needs two ends and a blend | Tune both ends. Define what happens when the sensor fails |
| Methanol | More than twice the fuel mass of gasoline, rich power mixture, corrosive, prone to pre-ignition on hot surfaces | Fuel system and plugs first. Watch for pre-ignition, not only knock |
| LPG | Good knock resistance, displaces air as vapour, needs a stable vaporiser or liquid injection | Mixture stability under load, then spark |
| CNG | High knock resistance, slow burning, displaces more air, no cooling | More spark than gasoline can be right; confirm with torque. Valve and plug temperature |
| Diesel | No spark, no lambda target, always lean | Use [diesel.md](diesel.md) instead |

## 4. Approach by engine type

| Type | What is different | Read |
| --- | --- | --- |
| Modern four-valve, port injection | The default case for this skill | [fuelling.md](fuelling.md), [ignition.md](ignition.md) |
| Gasoline direct injection | Short injection window, rail pressure and pump limits, pre-ignition at low speed and high load, torque-based ECU | [direct-injection.md](direct-injection.md) |
| Two-valve wedge or other old chamber | Slow burning, so it wants more spark at the same load; poor knock margin | [engine-types.md](engine-types.md), [ignition.md](ignition.md) |
| Distributor | Rotor phasing limits how far timing can move | [engine-types.md](engine-types.md) |
| Rotary | Two plugs per rotor with a split, very hot exhaust, little tolerance of knock, counted differently | [engine-types.md](engine-types.md) |
| Two-stroke | Pipe decides airflow, wideband reading is misleading, oil in the fuel | [engine-types.md](engine-types.md) |
| Air-cooled | Head temperature is the limit and drifts during a run | [engine-types.md](engine-types.md) |
| Single, twin, odd-fire, motorcycle | Pulsing manifold pressure, high rpm, little time per event | [engine-types.md](engine-types.md) |
| Worn or unknown condition | Less margin everywhere, oil in the chamber lowers knock resistance | [engine-types.md](engine-types.md) |
| Diesel | Torque follows fuel, air limits smoke | [diesel.md](diesel.md) |

## 5. Combining them

1. Write the profile in one line, for example "2.0 four-stroke, four-valve, port injection,
   10.5:1, turbo, 98 RON, stock rods, track use".
2. For each area of the map, name the first limit. Use the table in section 2 of the
   skill's main file. Typical areas: idle, cruise, spool or low-speed full load,
   peak torque, maximum power.
3. When two rows disagree, the more restrictive one wins. E85 allows more spark, stock
   rods do not: the rods decide.
4. Margins do not add up freely. High octane, cold charge and rich mixture each reduce
   knock, but losing any one of them must not destroy the engine. Name the single
   failure (fuel grade, sensor, pump, injection flow) that the tune depends on, and what
   protects against it.
5. State the two or three facts that decide your advice and that are still unknown. Ask
   for those first.

## 6. Combinations that go wrong

Flag these as soon as the profile shows them:

- Boost with no knock detection, or a MAP sensor that cannot read the planned boost.
- A change to ethanol or methanol with the gasoline injectors, pump or rubber parts.
- A tune that needs high octane, in a car that may be filled with ordinary fuel.
- Full boost or nitrous at low engine speed on stock rods.
- Higher rev limit with stock valve springs, rods or oil system.
- A small turbo pushed to high boost: exhaust pressure and heat rise faster than airflow.
- Direct injection with a large power increase and no look at the high-pressure pump.
- Long track use with a tune that was made in short dyno pulls.
- Copied base maps: same engine code, different compression, cams, injectors or fuel.
- A road car where the request includes removing a catalyst, particulate filter or EGR.

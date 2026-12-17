# MaxxECU: fuel

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. The fuel model and order of operations
- 2. VE table, MAP and dual VE
- 3. Lambda target table and target limits
- 4. Fuel type, stoich, density and flex fuel
- 5. Injectors: flow, pressure, dead time, small pulses, drivers
- 6. Injection method and angle
- 7. Staged and aux injection
- 8. Start: priming, cranking, warm-up, after-start
- 9. Acceleration enrichment
- 10. IAT, baro and EGT trims
- 11. Extra fuel tables
- 12. Cylinder trims
- 13. Overrun fuel cut
- 14. Fuel pressure sensor and virtual fuel tank
- 15. ITB engines, DI and diesel
- 16. Tuning order
- 17. Flaws to look for

Scope: everything from VE to the injector pulse. Closed loop, fuel adaptation, autotune, sensor setup and VE correction from a log are in [lambda.md](lambda.md). Table editing and 4D axes: [tables.md](tables.md). Lean cut and duty limits: [protection.md](protection.md). Launch, shift-cut, anti-lag and nitrous fuel: [motorsport.md](motorsport.md). Channel IDs: [log-channels.md](log-channels.md). MTune 1.162.1 unless a version is named.

Menu: Fuel > Fuel general (older "Fuel inj general"), Start/warmup/ase, Fuel priming, IAT Trim, Acceleration Enrichment, Baro Trim, Lambda Control, Fuel Adaptation, Overrun Cut, EGT Correction, Cylinder Adjustments, Virtual fuel tank. Tuning > Fuel table (F5), Lambda table (F6), Extra fuel tables [help: settings-fuel-adaptation, settings-fuel-fuel_inj_general].

## 1. The fuel model and order of operations

MaxxECU works in percent of the fuel a theoretically ideal engine would need. The vendor's simplified formula is [help: information-fuel_calc_model]:

    Fuel load % = VE table x MAP x corrections / lambda target

- "Fuel load" can exceed 300 % on turbo engines. It becomes a pulse via displacement, fuel type and injector flow, plus dead time; nearly linear [help: information-fuel_calc_model].
- MAP really multiplies: the vendor's VE screenshot reads 95 at 300 kPa, and in the 57 base maps whose MAP axis reaches 250-400 kPa the top row peaks at 67-151 (median 92), not 2-3x the 100 kPa row. VE is near-physical; boost is carried by MAP [help: mtune-autotune_local] [maps: VE Table 1]. The reference pressure (MAP/100 kPa or MAP/baro) is not documented. [assumed]
- A VE change in % is the same % of fuel load and of effective pulse [568], since every term multiplies. Pulse [63] and duty [64] also hold dead time, so they move less: 1.0 ms dead time + 4.0 ms effective, +5 % VE (60 to 63) gives 5.0 to 5.2 ms, +4 %. Judge it by lambda or [568], not duty.
- The public log has duty, MAP, RPM and lambda but no VE, pulse, dead time or tune, so it cannot separate the MAP term from the VE shape [log].
- No built-in air-temperature density term is documented. The only IAT term in the help is the IAT trim table (section 10). See the flaw list.

Order as far as documented; step 6 and the placement of 9-11 follow from the formula, not from a vendor statement.

| # | Step | Evidence |
|---|------|----------|
| 1 | VE lookup (Fuel table, or VE 1/VE 2 per bank in dual VE) | [help: settings-fuel-fuel_inj_general] |
| 2 | Extra tables "add/multiply % to main fuel table" change VE; RT "Adjusted VE" = VE + enabled adjustment tables | [help: settings-tuning-extra_fuel_tables, advanced-realtime_data] |
| 3 | x MAP if "Use MAP-sensor" = Yes, whatever the VE axis is | [help: settings-fuel-fuel_inj_general] |
| 4 | Lambda target = Lambda table, changed by extra tables, EGT correction (since 1.125) and others, then clamped by the target limits | [help: settings-tuning-lambda_table, settings-fuel-egt_correction, software_releases-1_125] |
| 5 | / lambda target, only if "Multiply lambda" = enabled | [help: settings-fuel-fuel_inj_general] |
| 6 | Stoich from fuel type or the ethanol sensor sets the mass of fuel per % | [help: advanced-flexfuel] |
| 7 | % corrections: warm-up, ASE, IAT, baro, AE, closed loop, long-term trim; cranking: crank table (% of normal fueling) | [help: settings-fuel-fuel_start_warmup_ase, settings-fuel-adaptation] |
| 8 | Cylinder fuel trims, applied after all other compensations | [help: settings-fuel-cylinder_adjustment] |
| 9 | Split between primary and secondary injectors (staging) | [help: settings-fuel-staged_injection] |
| 10 | Pulse = fuel / (flow corrected for pressure, density) + dead time + pulse-width adder; min pulse-width clamp | [help: settings-fuel-fuel_inj_general] |
| 11 | Sequential 360 on 4-stroke: half the load per event; group 360/180 split the pulse in 2/4 | [help: settings-fuel-fuel_inj_general] |
| 12 | Fuel cuts; at 100 % cut the logged pulse reads 0.00 (since 1.150) | [help: software_releases-1_150] |

The order of the percent terms against each other (step 7) is not documented. Whether they add or multiply is not stated either.

Duty: "Fuel duty primary" [64] is open time over cycle time; 100 % means the injector never closes. The help says flow stops being linear at 75-90 % duty [help: information-fuel_calc_model] [log].

Channels [mtune: ecuRealtimeDataDefinitions.xml]: VE table 1 [70], Adjusted VE 1 [93], Fuel load primary [273] (%, to 3200), Total fuel trim [79], CLT trim [67] (= warm-up), ASE trim [68], IAT trim [65], Baro trim [66], EGT trim [26], Acc enrichment [106], Lambda corr A/B [102]/[112], Long term trim 1 [123], Lambda target [81], Lambda [5], Fuel Stoich AFR [125], Fuel pulse primary [63], Fuel pulse effective primary [568], Deadtime primary [501], Fuel duty primary [64], Primary fuel pressure [499] (kPa gauge), Fuel cut [100] (%), Fuel cut reason [584]. 584 is a bit field; 16384 = Overrun, 512 = Leancut, 1 = Revlimit. Lambda 0.001 means "Warmup" and 0.002 "ERROR", not a reading. Since 1.143 cranking fuel shows in total fuel trim and fuel load [help: software_releases-1_143].

## 2. VE table, MAP and dual VE

- Tuning > Fuel table: `VE Table 1`. Everything else is built on it [help: settings-tuning-main_fuel_table].
- Base maps: X RPM [61]; Y MAP [20] in 130, TPS [19] in 33, throttle 1 [204] in 3. About 16 x 11-14. Cells about 28 to 93 (median extremes) [maps: VE Table 1].
- The base maps give VE a one-page 4D axis on Ethanol concentration [246], MTune's default 4D source [help: mtune-true_4d] [maps: VE Table 1] [mtune: ecuRealtimeDataDefinitions.xml].

**Use MAP-sensor** (Fuel general). Yes = MAP multiplies the fuel even when VE is on TPS. Turn it off only when the load axis is TPS and MAP is unusable (wild cams, ITBs) [help: settings-fuel-fuel_inj_general]. Tune name `Fuel Multiply MAP disable`: 0 in 159 maps, 170 in 7. All 7 have VE on TPS or throttle position, so 170 is inferred to mean MAP not used; all 7 also enable the baro trim that a model without MAP needs (section 10) [maps: Fuel Multiply MAP disable, VE Table 1, Barocorr Enable]. Default 0 [mtune: default.MaxxECU-save]. TPS-axis maps with 0 exist: boosted ITB engines (BMW S38, S50) keep MAP in the model [maps: VE Table 1].

**Multiply lambda**: must be on for the VE numbers to be "real" VE, for the lambda table to act as a fuel target, and for autotune [help: settings-fuel-fuel_inj_general, mtune-autotune_local]. `Multiply Lambda` = 1 in 155 maps, 0 in 11 [maps: Multiply Lambda]. With 0, the lambda table is only the closed-loop target and VE holds the enrichment.

**Fueling calculation** `Fuel Inj Type` (Fuel general): VE (default) or DUAL VE (since 1.149). Dual VE gives one VE table per bank, mainly for odd-fire engines. The cylinder-to-table assignment is the lambda sensor bank assignment (Inputs > Lambda sensor). The help says one sensor works (set bank A and B both to CH1); the tooltip says dual VE requires two [help: settings-fuel-fuel_inj_general, software_releases-1_149] [mtune: helpDef.eng.xml]. Autotune only touches bank 1. `VE Table 2` sits in 164 maps as an unused 1 x 1 [maps: VE Table 2].

## 3. Lambda target table and target limits

- Tuning > Lambda table, `Lambda Table 1`. Lambda only, no AFR, so it holds across fuels and flex. Fill it before tuning VE [help: settings-tuning-lambda_table].
- Base maps: RPM [61] by MAP [20] in 130, by TPS [19] in 21. Richest cell median 0.80 (range 0.70-0.96). Leanest median 1.00 (up to 1.25) [maps: Lambda Table 1].
- Table range 0.2-2.4 [mtune: ecuSettingsDefinitions.xml]. Internal clamp 0.35 to 2.4 (since 1.143). The max went to 2.4 in 1.140 for lean-burn [help: software_releases-1_143, software_releases-1_140].
- Dual bank lambda target tables since 1.158 (`Lambda Table 2`, flag `Use Dual LambdaTables`) [help: software_releases-1_158] [maps: Lambda Table 2].
- Target limits (since 1.157): "lambda target limits" on/off, plus a min table (richest allowed) and a max table (leanest allowed). They clamp the final target after extra tables and other corrections [help: settings-tuning-lambda_table, software_releases-1_157]. Off in all maps. The 1.162 default tables are flat 0.80 (min) and 1.20 (max): switched on as is, they clamp any target richer than 0.80 [maps: Lambda Target Limiter Enable] [mtune: default.MaxxECU-save].
- To change the target with CLT or anything else, use an extra fuel table with "multiply to lambda table" or "add % to lambda table" (section 11), or a 4D axis [help: settings-tuning-lambda_table, mtune-true_4d].

## 4. Fuel type, stoich, density and flex fuel

**Fuel stoich AFR** (Fuel general): Gasoline 14.7, E100 9.0, E85 9.7, E75 10.2, Methanol 6.4, flex fuel (needs an ethanol sensor), custom [help: settings-fuel-fuel_inj_general]. E100 was added in 1.136, E10 in 1.143. E10 is not in the help's list [help: software_releases-1_136, software_releases-1_143].

`Fuel StoichAFR` is stored as AFR x 10 (allowed 20-220) [mtune: ecuSettingsDefinitions.xml]: 147 in 119 maps, 97 in 30, 102 in 12, 90 in 1 (the E100 N54) [maps: Fuel StoichAFR]. Value 1, outside that range and so a flag, sits in 4 maps, two of them flex-fuel or ethanol by name. Inferred: 1 = flex fuel. Watch: several maps named "E85" (Audi 5-cyl, M50, LS7, S38) use 102 (E75). Their VE was tuned against 10.2; switching to 9.7 adds about 5 % fuel [maps: Fuel StoichAFR].

**Custom**: table `MainFuel Fuel AFR Table` on any axes, e.g. 14.7/9.3 by a switch [help: settings-fuel-fuel_inj_general]. **Density correction** (`Fuel Primary Density Enable`, table `Fuel Primary Density Table`): fuel density for the flow and mass maths. Without it, 750 kg/m3 is assumed. Offered with custom stoich (help) or custom and flex (1.136 notes) [help: settings-fuel-fuel_inj_general, software_releases-1_136]. The shipped table is ethanol % [246] by fuel temperature [247] (-25 to 75 C), about 700-826 kg/m3 [mtune: default.MaxxECU-save]. It is disabled in all maps [maps: Fuel Primary Density Table, Fuel Primary Density Enable].

**Flex fuel**: set the ethanol sensor as a digital input function, then Fuel stoich AFR = flex fuel. MaxxECU then uses a "floating" stoich, shown as an RT value. It applies to all fuel maths, including cranking and warm-up [help: advanced-flexfuel]. Because stoich already follows ethanol content, the fuel table normally needs little or no ethanol correction. Fine-tune with an extra table and a blend, or a 4D axis [help: settings-tuning-extra_fuel_tables]. A second ethanol sensor for the secondary fuel system exists since 1.162 [help: software_releases-1_162].

Ethanol sensor (Inputs > Ethanol sensor): averaging, hold at load and custom calibration are in [fuel-extra.md](fuel-extra.md) [help: settings-inputs-ethanol_sensor].
- 85 % and 0.0 C = no sensor; 125 C = wrong polarity [help: input_functions-ethanol_sensor].
- **Contradiction on failure.** The input page says the ECU keeps the last ethanol % and uses E85 stoich (9.7) [help: input_functions-ethanol_sensor]. The 1.124 notes say it sets 0.0 % and uses E85 stoich [help: software_releases-1_124]. Either way stoich goes to 9.7. A pump-fuel car then gets about 50 % more fuel (14.7/9.7; lambda near 0.66). Any table on an ethanol axis jumps to its 0 % (or last-known) column. Test by unplugging the sensor.

## 5. Injectors: flow, pressure, dead time, small pulses, drivers

**Injector**: a preset or "User defined". `Fuel InjectorPredef` is the preset file index (10101...). 0 is inferred to be user defined (71 maps) [mtune: predef] [maps: Fuel InjectorPredef]. Preset flows were measured on MaxxECU's E85 bench. Heptane-rated data can differ by 5-10 % [help: settings-fuel-fuel_inj_general]. A preset loads flow, dead-time curve, peak/hold current and P&H flag [mtune: predef].

**Injector flow** `Fuel Injflow`: cc/min at 3 bar, 10-30000, default 819 [help: settings-fuel-fuel_inj_general] [mtune: default.MaxxECU-save]. **Injectors per cylinder** `MainFuel Injectors Per Cylinder` scales the fuel maths. **Injectors per output** `MainFuel Injectors Per Output` sets the driver load. Maximum: 2 peak-and-hold per output on PRO, RACE and V1 rev7+; 3 high-impedance per output on any unit [help: settings-fuel-fuel_inj_general].

**Injector flow tracking** (user defined only):
- Fixed flow with default pressure compensation: built-in correction, 100 % at 3 bar [help: settings-fuel-fuel_inj_general]. The help's wording (lower pressure, more flow, shorter pulse) is physically backwards; check the logged pulse against pressure.
- Flow/pressure list: no built-in correction. Flow vs "Primary fuel pressure" from a table.
- Flow table (since 1.141): flow against any axes, 4D allowed [help: software_releases-1_141]. `Primary Injectors Flow Source` = 0 in all maps [maps: Primary Injectors Flow Source].

**Fuel pressure tracking** `Primary Injectors FuelPressure Source` [help: settings-fuel-fuel_inj_general]. Stored 0 in 148 maps and the default (fixed value); 1 in 6, all with a fuel pressure target set (sensor 1, inferred); 3 in 12, mostly engines with OE returnless fuel (Ducati, KTM, Can-Am, Corvette C6, Yaris): fixed pressure, which was added in 1.112 after the two sensor options of 1.107 (inferred) [maps: Primary Injectors FuelPressure Source, Fuelpressure 1 Target] [help: software_releases-1_107, software_releases-1_112]:
- Fixed value: regulator referenced to MAP 1:1. Differential pressure = the entered "Fuel pressure" (`Fuel pressureadj`, bar, 2.0-7.0, default 3; 3 in 130 maps). The tooltip: it moves preset flow along a theoretical curve [maps: Fuel pressureadj] [mtune: helpDef.eng.xml].
- Fixed value, fixed pressure (since 1.112): no MAP reference. Assumed differential = entered - MAP + baro. In vacuum the ECU assumes more pressure and shortens the pulse.
- Fuel pressure sensor 1/2 tracking: uses the sensor's differential value (section 14). The RT "Primary fuel pressure" should read 0 kPa unpressurised and 300 kPa at 3 bar.

**Dead time**: "list (voltage dependant)" or "table (voltage + fuel pressure dependant)" [help: settings-fuel-fuel_inj_general]. List: `Fuel Injdeadtime BattVPt` (8-18 V in 161 maps) / `Fuel Injdeadtime TimePt` (ms; e.g. 2.68 ms at 8 V to 0.83 ms at 18 V) [maps: Fuel Injdeadtime BattVPt, Fuel Injdeadtime TimePt]. Table: `InjDeadTime Primary Table`, battery voltage [21] by fuel pressure [499] (kPa differential; default axis 300-800, dead time rising with pressure) [maps: InjDeadTime Primary Table] [mtune: default.MaxxECU-save]. List limits 0.1-5 ms at 6-22 V; table 0-30 ms. RT "Deadtime primary" [501] shows the value in use [mtune: ecuSettingsDefinitions.xml]. `Primary Injectors Deadtime Type` = 0 in 165 maps (list, inferred).

**Pulsewidth adder** (`Fuel PW Adder Enable`, `Fuel PW Adder Table`, since 1.113): ms added against pulse width, for the non-linear small-pulse region. The data comes from the injector maker [help: settings-fuel-fuel_inj_general, software_releases-1_113]. Range +/-10 ms. Its axis is Fuel pulse effective primary [568]; the shipped table falls from 0.291 ms at 0.125 ms to almost 0 by 1.4 ms. It is enabled in 7 maps [maps: Fuel PW Adder Table, Fuel PW Adder Enable]. **Min pulsewidth table** (since 1.154, `Fuel PW Min Table`, 0-5 ms): clamps the shortest pulse. 0 in all maps [help: software_releases-1_154] [maps: Fuel PW Min Table].

**Drivers**:
- Peak-Hold drivers `Fuel Injdrv Use PHDriver` must be on below 8 ohm and off for high impedance. It is on in 53 maps [help: settings-fuel-fuel_inj_general] [maps: Fuel Injdrv Use PHDriver].
- MINI and STREET take high-impedance only. Low-impedance injectors need about 4.7 ohm series resistors [pdf: quickstart p9].
- Peak current `Fuel Injdrv Peakcurrent` mA: default 3000, up to 8000 on rev6+ (field allows 10000). Above 5 A only with 2 injectors per output. Hold `Fuel Injdrv Holdcurrent`: 500-3500 mA, 1000 typical [help: settings-fuel-fuel_inj_general]. Maps: 3000/1000 almost everywhere, 1500 hold in 15 [maps: Fuel Injdrv Holdcurrent].
- Peak extension time (GEN2, since 1.160, 0-3 ms): holds peak current for a set time. 0 ms normally; 1 ms for 300 lb/h+ injectors at high pressure. It does not change fueling [help: settings-fuel-fuel_inj_general].
- High/low flyback voltage per injector output (GEN2, since 1.162, Output Modes; `InjOut LowFlybackMode N`) [help: software_releases-1_162] [maps: InjOut LowFlybackMode 1].

## 6. Injection method and angle

**Injection method** `Fuel Injmethod` [help: settings-fuel-fuel_inj_general]:
- Simultaneous 720; Group 720 (odd and even outputs alternate).
- Group 360 and Group 180 (since 1.144, for TBI with fewer injectors than cylinders): the pulse is split in 2 or 4. Better distribution, less usable flow and low-load precision.
- Sequential 360 (4-stroke): every 360 deg, half the load each event.
- Sequential 360 (2-stroke/wankel/rotary): every 360 deg, full load each event.
- Sequential 720: needs a cam sensor. Wrong cycle: change the cam position in Inputs > Trigger.
- Sequential 720 without sync: ignores the cam. The phase can be 360 deg off, decided at each start.
- Manual injection distribution (advanced): output entry method, `FuelInjCtrl E2O ...` items [maps: FuelInjCtrl E2O EntryMethod].

Choice: Sequential 720 with a cam sensor and one output per cylinder. Without a cam, or with one output for 2 cylinders, Sequential 360 gives the more even distribution. With big injectors (over 1500 cc) "720 without sync" usually idles better. For one output per 2 cylinders, wire the second half to the cylinder at TDC together with the first [help: settings-fuel-fuel_inj_general]. The numeric codes are not mapped here: 3 (106 maps) and 4 (52) both appear on cam-synced engines; the default tune has 2 [maps: Fuel Injmethod] [mtune: default.MaxxECU-save]. 6 sits only in the RX-7 map (fits the rotary option; one map, weak). The definitions file says max 3, yet maps hold 6 and 7: its limits on old settings are stale [mtune: ecuSettingsDefinitions.xml].

**Injection angle** (since 1.122) [help: settings-fuel-fuel_inj_general, software_releases-1_122]:
- Angle reference `Inj Event Ref`: degrees before or after TDC of the ignition (firing) phase. Event edge `Inj Event Edge`: start, center or end of the pulse.
- Both are 0 in the default and in 162/138 maps. By option order and the help screenshot ("Before TDC", "Start of injection") 0 = BTDC and start (inferred) [mtune: default.MaxxECU-save] [maps: Inj Event Ref, Inj Event Edge] [help: settings-fuel-cylinder_adjustment].
- `Fuel Injangle Angle Table`: 0-720 deg by RPM [mtune: ecuSettingsDefinitions.xml]. It matters mainly at idle and low RPM. 72 maps leave it all 0; 94 set it, most a flat 360 (the gas-exchange TDC when counted BTDC of firing TDC) [maps: Fuel Injangle Angle Table].
- RT "Fuel angle" [49] (unit BTDC, 0-720) is always the start of injection, whatever the edge [help: software_releases-1_150] [mtune: ecuRealtimeDataDefinitions.xml]. The 1.116 notes say the start-angle RT was then logged ATDC, under a label that read BTDC [help: software_releases-1_116]: check the convention before comparing old logs.
- Fixed timing bugs: end-of-injection mode with uneven pulses (1.158); V10 odd-fire with trims over 20 % (1.162) [help: software_releases-1_158, software_releases-1_162].

## 7. Staged and aux injection

Staged injection (`SecFuel Enable`, modes, min secondary pulse) and aux injection outputs are in [fuel-extra.md](fuel-extra.md). Staging changes how extra fuel table 1 is read (section 11).

## 8. Start: priming, cranking, warm-up, after-start

Fuel priming [help: settings-fuel-fuel_prime]:
- Pump prime time at power-on, default 3 s (`Pump Prime Time`: 3 in 150 maps) [maps: Pump Prime Time].
- Prime pulse `Primepulse Enable`: disabled / on first trigger signal / on sync. Amount from `Primepulse Fuel Table` vs CLT (0-1000, unit not documented) [mtune: ecuSettingsDefinitions.xml]; typical 120 at -30 C to 10 at 90 C [maps: Primepulse Fuel Table]. 1 in 158 maps and the default (by option order "on first trigger"; inferred) [mtune: default.MaxxECU-save]. Before 1.148 it was 10 % of the set amount. Priming was broken from 1.161 until 1.162 [help: software_releases-1_148, software_releases-1_162].
- Manual prime (since 1.160): with the engine at 0 RPM, TPS over 95 % (e.g. a double pedal press) runs the pump, waits, then fires a set number of injector pulses (`ManualPrime Pulse Table`). "Run pump before prime" (s) builds pressure first [help: settings-fuel-fuel_prime, software_releases-1_160].

Cranking [help: settings-fuel-fuel_start_warmup_ase, settings-configuration-engine_settings]:
- Below "Engine Max Crank RPM" (`Engine Crank RPM`, 100-4500, default 300; 300 in 146 maps; max 4500 since 1.151) the crank table replaces the normal tables [help: software_releases-1_151] [maps: Engine Crank RPM].
- `Fuel Crank Table`: "% of normal fueling" vs CLT, range -40 to 3200 % [help: mtune-true_4d] [mtune: ecuSettingsDefinitions.xml]. Typical 320 % at -30 C to 100 % at 90 C [maps: Fuel Crank Table]. A 4D ethanol axis gives E0/E85 cranking.
- Cranking fuel hold time and ramp-out time (`Fuel Startup Hold Time`, `Fuel Startup Ramp Time`; 0-10 s, since 1.154): crank fuel continues after the engine counts as started, then ramps out. Since 1.160 it ramps down to normal fuel instead of adding on top. Both are 0 in the maps [help: software_releases-1_154, software_releases-1_160] [maps: Fuel Startup Hold Time].
- Flood clear has been a fuel cut since 1.157, not a crank-fuel change. Its trigger condition is not documented [help: software_releases-1_157].

Warm-up `Fuel Warmup Table`: % extra fuel vs CLT once running. The rightmost cell must be 0 [help: settings-fuel-fuel_start_warmup_ase]. Typical 54 % at -30 C to 0 at 60 C [maps: Fuel Warmup Table].

After-start (ASE) `Fuel ASE Table`: % extra fuel just after start. The rightmost cell must be 0. ASE is forced to 0 after 300 s [help: settings-fuel-fuel_start_warmup_ase]. The limit was 120 s until 1.145 [help: software_releases-1_122, software_releases-1_145]. Range -50 to 400 %. The table is Engine runtime [69] (s) by CLT [mtune: ecuRealtimeDataDefinitions.xml]. Typical 60 % at 0 s / 0 C, 0 from 20 s [maps: Fuel ASE Table].

## 9. Acceleration enrichment

Fuel > Acceleration Enrichment [help: settings-fuel-fuel_acc_enrich]:
- Enable `AccEnrichment Enable`: disabled / time based / event based (event based since 1.123). Default 2. Event based gives a shorter enrichment at high RPM [help: software_releases-1_123]. Maps: 1 in 102, 2 in 55; the mapping is not confirmed.
- Source `AccEnrichment Source`: TPS/pedal (0 in 146 maps), e-throttle position or e-throttle target. With dual e-throttle, throttle 1 is used.
- Time mode: hold time, then decay time to 0. Maps: hold 0.1 s, decay 0.1 s [maps: AccEnrichment HoldTime, AccEnrichment DecayTime].
- Event mode: hold events, then the decay rate cuts it each event. One event = one cylinder's injection. Maps: 2 events, rate 50 [maps: AccEnrichment Hold Events, AccEnrichment Decay Rate].
- Min TPS rate `AccEnrichment MinTpsDot` (%/s, default 25): the trigger threshold, also used mirrored for negative rates. Maps: 20-30 [maps: AccEnrichment MinTpsDot]. The minimum allowed became 0.0 in 1.142.
- `AccEnrichment Table`: % fuel added of base fuel (-600 to 600), TPS Rate [103] (%/s) by RPM [help: settings-fuel-fuel_acc_enrich]. Typical 80 % at 2000 %/s and 1000 rpm, down to 2-5 % at 6000 rpm [maps: AccEnrichment Table]. Negative-rate rows remove fuel on lift-off. They did not work in event mode until 1.160 [help: software_releases-1_160].
- `AccEnrichment CLTCorr Table` vs CLT: more AE when cold. Typical 120 at -40 C to 0 at 80 C. The unit is undocumented; 0 when warm suggests "+ % of AE", not a multiplier [maps: AccEnrichment CLTCorr Table]. [assumed]

## 10. IAT, baro and EGT trims

**IAT trim** (Fuel > IAT Trim) `Fuel IATCorr Table`: % fuel vs IAT, -50 to 80 % [help: settings-fuel-fuel_iat_trim]. Typical +12 % at -40 C, 0 at 40 C, -8 % at 110 C [maps: Fuel IATCorr Table]. Air density falls about 23 % from 20 to 110 C, so -8 % implies either a hidden built-in density term or a deliberately mild trim. The help does not say which; check a heat-soaked log.

**Baro trim** (Fuel > Baro Trim) `Barocorr Enable`, list `Barocorr BaroPT` / `Barocorr TrimPT` [help: settings-fuel-fuel_baro_trim]:
- Without a baro sensor, baro = MAP sampled at power-on. This goes wrong on a hillclimb.
- With MAP in the model, little or no baro trim is needed. With MAP out of the model (TPS load), the trim must be roughly proportional.
- The shipped list is that proportional shape: 60 kPa -40.8 %, 101.4 kPa 0, 115 kPa +13.4 %. It is off in 152 maps [maps: Barocorr BaroPT, Barocorr TrimPT, Barocorr Enable]. Min breakpoint 20 kPa since 1.148.

**EGT correction** (Fuel > EGT Correction) [help: settings-fuel-egt_correction]:
- Since 1.125 it lowers the lambda target instead of adding fuel directly. Closed loop then chases the richer target too. Logged as a fuel % modifier [help: software_releases-1_125].
- Active above an RPM and a MAP (`EGT Fuelcorr MinRPM`, `EGT Fuelcorr MinMAP`; maps 3000 rpm / 200 kPa abs; tooltip: 200 kPa = 1 bar boost). The minimum MAP setting dropped from 90 to 70 kPa in 1.151 [help: software_releases-1_151].
- List vs highest EGT (`EGT Fuelcorr EGTpt` / `EGT Fuelcorr Corrpt`: 0 % to 900 C, 12 % at 900, 20 % at 950, 30 % from 1000) or a 4D table `EGTCorr Corr Table` (since 1.147, 0-50 %, axis EGT Highest [136]). Enabled in 10 maps [maps: EGT Fuelcorr Corrpt, EGT Fuelcorr Enable].

## 11. Extra fuel tables

Tuning > Extra fuel tables: 9 tables (3 originally, 6 from 1.148, 9 from 1.154), each with a name, a function and an optional blend table [help: settings-tuning-extra_fuel_tables, software_releases-1_148, software_releases-1_154]. Items: `Fuel extra table N func`, `Extra Fuel Table N`, `Extra Fuel Table N Blend`, `ExtraFuelTable N TextName` [maps: Fuel extra table 1 func].

Functions [help: settings-tuning-extra_fuel_tables]:
- Add % to main fuel table: plain, when input active, or with blending table.
- Multiply % to main fuel table: plain, when input active, or with blending table. 100 % = x1.0, 80 % = x0.8. A table of zeros here removes all fuel.
- Add % to lambda table (since 1.148). Multiply to lambda table (90 % = target x 0.9, i.e. richer).
- Secondary injector fuel amount / primary-secondary distribution: staging, table 1 (section 7).
- Blend main VE table to extra table X with blending table: a non-linear crossfade between VE and a full replacement table. True 4D is linear.
- Blend table value 100 % = all of the extra table, 50 % = half.
- "When input active" uses digital inputs "extra fuel table X activation switch" or "extra fuel/ign table activation switch (all selected tables)", or internal outputs.

Read the function before the numbers [maps: Extra Fuel Table 1]. A table of 90-100 under "multiply lambda" is a richer cold target; the same numbers under "add %" would be +90 % fuel.

## 12. Cylinder trims

Fuel > Cylinder Adjustments, `Fuelcyladj Enable` [help: settings-fuel-cylinder_adjustment]:
- Applied after every other fuel correction.
- Disabled / fixed values / tables.
- Fixed: `Fuelcyladj Gain N` (% injector flow, high load, +/-30) and `Fuelcyladj Offset N` (opening time, low load, +/-3.00; ms assumed) [mtune: ecuSettingsDefinitions.xml]. Cylinders 9-12 since 1.123 [help: software_releases-1_123].
- Tables: `Cylinder Fuel Trim N Table`, % on any axes (-100 to +50). Maps: RPM x MAP, all 0 [maps: Cylinder Fuel Trim 1 Table].
- Vendor: use it only with per-cylinder EGT or certainty. On in 10 maps [maps: Fuelcyladj Enable].
- RT: current trim per cylinder (since 1.136) [help: software_releases-1_136].

Per-cylinder injection angle (since 1.154, `Fuel CylInjAngleAdjustment Enable`, `Fuel CylInjAngleAdjustment N Table`, +/-30 deg): offsets on the main angle table [help: settings-fuel-cylinder_adjustment, software_releases-1_154]. **The help contradicts itself on the sign.** It says positive values delay injection. Its own example turns 320 deg BTDC with +20 into 340 deg BTDC, which is earlier. The tooltip repeats "positive = later" [mtune: helpDef.eng.xml]. Check the direction in the RT injection angle before using large offsets.

## 13. Overrun fuel cut

Fuel > Overrun Cut [help: settings-fuel-overrun_fuel_cut]:
- `OverrunFuelCut Enable` (on in 75 maps). Cuts when TPS is below Max TPS (`OverrunFuelCut MaxTPS`, 0.5-1.5 %), MAP is below "Under MAP" (`OverrunFuelCut MaxMAP`, kPa abs, 24-40) and the activation delay has run (`OverrunFuelCut Delay`, 0.3-0.6 s) [maps: OverrunFuelCut MaxTPS, OverrunFuelCut MaxMAP, OverrunFuelCut Delay].
- Set Under MAP between decel MAP and idle MAP (help: idle 35, decel 20, set 25 kPa).
- "Use map signal" off (`OverrunFuelCut IgnoreMAP`, since 1.123) drops the MAP condition. The tune name is inverted: 1 (9 maps) = MAP ignored (inferred from the name) [maps: OverrunFuelCut IgnoreMAP].
- Cut ramp in/out times (s; since 1.127/1.131). 0 in most maps [maps: Overrun Rampin Time].
- Deactivation RPM: fuel returns below it. A CLT list (`OverrunFuelCut RPM CLTpt` / `RPMpt`; typical 3000 rpm at -30 C, 2000 rpm from 40 C) or a 4D table `OverrunFuelCut RPM Table` (since 1.124, 800-18000 rpm) [maps: OverrunFuelCut RPM RPMpt]. A comment in the definitions marks the two lists "not used in 1.124", yet `Overrun TableMode` is 0 in 139 maps and the default. 1 (7 maps, all with a filled table) = table (inferred). 255 sits in 19 maps with an empty 1 x 1 table of 0 rpm: undocumented; set the mode explicitly [mtune: ecuSettingsDefinitions.xml] [maps: Overrun TableMode, OverrunFuelCut RPM Table].
- Overrun ignition retard (since 1.162): ramps timing before the cut and after it, for automatics. Retard angle and ramp times; `Overrun Retard Mode` [help: software_releases-1_162].
- Reactivation enrichment (since 1.157): a % burst when overrun ends. Hold and decay come from acceleration enrichment. Before 1.159 it could stick on if its threshold was below the AE value at re-entry [help: software_releases-1_157, software_releases-1_159].
- Digital input "overrun fuel cut disable" (1.137); a blip request also disables it (1.142). Before 1.136 overrun beat anti-lag [help: software_releases-1_137, software_releases-1_142, software_releases-1_136].
- Overrun uses the closed-loop cut reactivation delay ([lambda.md](lambda.md)).

## 14. Fuel pressure sensor and virtual fuel tank

Fuel > Fuel pressure sensor 1/2. RT "Primary/Secondary fuel pressure" is the differential pressure across the injector. "Fuel pressure error" = actual - target (since 1.113) [help: settings-fuel-pressure_sensor, software_releases-1_113]. Reference mode `Fuelpressure N Type`, sensor in kPa [help: settings-fuel-pressure_sensor]:

| Injector location | Vented sensor | Absolute sensor | Sealed gauge (legacy) |
|---|---|---|---|
| Atmospheric (before throttle, TBI) | sensor | sensor - baro | sensor + 101.3 - baro |
| Manifold | sensor + baro - MAP | sensor - MAP | sensor + 101.3 - MAP |

- Scale the analog input so a vented sensor reads 0 unpressurised. An absolute sensor reads baro (about 101.3 kPa at sea level, 85 kPa at 1500 m).
- Offset `Fuelpressure N Offset` (+/-200), target `Fuelpressure N Target` (100-1200; 300 = 3 bar), kPa gauge. Error channel: Primary fuel pressure error [557] [mtune: ecuRealtimeDataDefinitions.xml].
- Deviation tracking works without fuel correction. The correction needs "fuel pressure sensor tracking" on Fuel general [help: settings-fuel-fuel_inj_general].
- Absolute-sensor modes were added in 1.159 [help: software_releases-1_159].

Virtual fuel tank: tank volume, inc/dec volume and inputs to add, remove or reset; it needs distance counters. `FuelCalc Correction` and `FuelCalc LowFlowCorr` (first 1 ms of opening) calibrate the consumption figures only, not fueling [help: settings-fuel-virtual_fuel_tank]. Consumption bugs before 1.142/1.150/1.151 affected logged values only [help: software_releases-1_150].

## 15. ITB engines, DI and diesel

ITB [help: solutions_and_faq-engines_with_individual_throttle_bodies]:
- VE load axis to throttle position (lambda and ignition too if needed); for boost an extra fuel table on MAP; MAP sensor on a balance chamber joined to every throttle body.
- The FAQ does not mention "Use MAP-sensor". With it on, MAP already multiplies fuel, and a MAP extra table on top double-counts boost. Base maps differ: the turbo S38/S50 ITB maps keep MAP in the model; the NA Ferrari F136 ITB takes it out (`Fuel Multiply MAP disable` = 170) [maps: Fuel Multiply MAP disable]. On TPS load with MAP out, use the proportional baro trim (section 10).

DI (injectors, high-pressure pump) is not supported; port injectors on a DI engine can be run [help: information-direct_injection]. Diesel is not supported [help: information-diesel_engines].

## 16. Tuning order

1. Engine settings, then injectors (flow at 3 bar, dead time, P&H, pressure tracking), fuel type. Autotune is only as good as these [help: mtune-autotune_local].
2. Multiply lambda on, Use MAP-sensor to suit the load axis, lambda table filled [help: settings-tuning-lambda_table].
3. Lambda sensor working; closed loop off or narrow while tuning VE ([lambda.md](lambda.md)).
4. Priming, cranking, ASE. Then warm steady-state VE (no AE, no cut reason).
5. Injection angle and small-pulse adder, AE, overrun, then warm-up and IAT trim.
6. Closed loop, adaptation, staging and flex extras last.

## 17. Flaws to look for

- Multiply lambda off with an enriched lambda table: only closed loop sees the target and fights VE up to its limits.
- Use MAP-sensor on with a TPS VE and a MAP extra table as well (boost counted twice). Or off with MAP load, which leaves VE with no load at all.
- Fuel stoich different from the fuel in the tank. E85 vs E75 is about 5 % (section 4). Flex fuel with no plan for a sensor fault: a gasoline car goes about 50 % rich.
- Injector flow left as the E85-bench preset on a car tuned on heptane data, or the reverse. Flow not at 3 bar in "fixed flow" mode.
- "Fixed value" tracking on a returnless system, or the wrong sensor reference mode (absolute read as gauge is 1 bar off).
- Dead time flat or copied, or a table whose pressure axis misses the real rail pressure.
- P&H on with high-impedance injectors, off with low-impedance. Peak above 5 A on single injectors.
- Sequential 720 without a cam sensor.
- Staging faults: [fuel-extra.md](fuel-extra.md).
- Warm-up or ASE rightmost cell not 0 (enrichment never ends).
- AE min TPS rate too low (enriches on noise), or negative-rate rows on firmware before 1.160 in event mode.
- Extra table function misread: "multiply" with values near 0, "add" with values near 100.
- Lambda target limits on with the default 0.80 min while the lambda table asks for richer at boost.
- Cylinder trims set without per-cylinder EGT or lambda evidence. Large per-cylinder angle offsets of unchecked sign.
- Overrun Under MAP above the idle MAP (cuts at idle when off-throttle), or the deactivation RPM below idle. `Overrun TableMode` 255 left from an old map.
- Fuel duty above 85-90 % at peak power.
- IAT trim not checked against a heat-soaked log (section 10).

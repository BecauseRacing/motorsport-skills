# EMU Black: base maps and first start
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- What base map files exist and how they were read
- Encrypted maps
- Table of maps: identity, engine, fuel
- Table of maps: trigger, MAP, ignition outputs
- Oddities per map
- Choosing a start point for an engine with no base map
- What must be set before first start (V3)
- First-start checklist in order
- V2 and Classic differences
- Flaws to look for

## What base map files exist and how they were read

| Place | Content |
| --- | --- |
| `E/black3/app/Base maps/` (client 3.061) | `AUDIA3_R32_BUB_FW_3_047_V1.emub3` (encrypted), `AUDIA3_R32_BUB_FW_3_057_V1.emub3` (readable), one `.txt` note for each |
| `E/basemaps/black3/` | the 3_057 map again (byte-identical to the client copy), `Ford_Focus_ST225_MK2_FL_FW_3_066_V1.emub3`, `Lexus_is200_1GFE_3_069_V1.emub3` (both encrypted) |
| `E/basemaps/black2/` | 6 V2 `.emub` projects |
| `E/basemaps/classic/` | 25 Classic `.emu` projects |
| `E/basemaps/pnp/` | start maps for plug-in ECUs, all V2 `.emub`: 5 projects, plus an oil temperature sensor pack (see [plug-in-ecus.md](plug-in-ecus.md)) |

- The values below were decoded with a throw-away script that reads each project, picks the definition file of the
  project's `version` attribute (`version3_057.xml` for 3.057, `version2_100.xml` for 2.100) and turns paramList
  numbers into the option texts of that definition [enum: fuelingType; enum2: fuelingType; enum1: fuelingType].
  `emublack_basemap.py` (list, show, rank) does this for the whole set; `emublack_project.py origin` tells which base
  map a project descends from.
- Version `0.000` (M13, M18, M22, M25, M26, M36, M37) and `1.0` (M28, M34, M35): 10 Classic files carry no usable
  version [maps: those files]. The table gives the definition whose symbol set fits the file best (every project symbol
  exists in it, fewest unused definition symbols). That is an inference [assumed]: option texts can differ between
  1_037 and 1_227, so confirm an option in the old client before relying on it.
- Only M1 has a vendor note (`.txt`, 7 lines): stock engine, 350 cc injectors, stock intake manifold, stock exhaust with
  catalytic converters, DQ250 gearbox with the OEM program, 400 kPa built-in MAP sensor
  [client: Base maps/AUDIA3_R32_BUB_FW_3_057_V1.txt]. The 3_047 note is the same text. The 3_057 map file holds an empty
  `commentData` (no project comment) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Other files carry no note, and the V2/Classic projects have no comment field at all.

## Encrypted maps

| File | Where | Zip members (`unzip -l`) | Written |
| --- | --- | --- | --- |
| `AUDIA3_R32_BUB_FW_3_047_V1.emub3` | client `Base maps/` | `projectemublackv3.crypted`, `variables.crypted`, `tables.crypted`, `data.crypted` | 2025-04-01 |
| `Ford_Focus_ST225_MK2_FL_FW_3_066_V1.emub3` | `E/basemaps/black3/` | the same four members | 2026-06-03 |
| `Lexus_is200_1GFE_3_069_V1.emub3` | `E/basemaps/black3/` | the same four members | 2026-09-04 |

- These are zip archives, not XML. Encryption is not tied to a firmware newer than the client: the 3_047 map, older than
  the 3_057 plain one, is encrypted too. The 3_066 and 3_069 maps were made on firmware newer than client 3.061
  [client: XML/Project/version3_061.xml]; whether a newer client opens them is not documented.
- The V3 guide describes password protection of the device and an "encrypted package" that lets a calibrator send a
  client a calibration without revealing its content; the guide says "Load package" is not yet available
  [pdf: guide3 p42]. That the base maps are such packages is a guess [assumed]; the guide does not say.
- Do not try to read or decrypt them. Their engine data (injector size, trigger, outputs) is not available. Ask the user
  for the map in a readable form, or load it in a client that opens it and save the project.
- The migration guide says a V3 firmware for EMU Classic is planned so that base maps can be shared between Classic and
  Black [pdf: migration p3]. No such file exists here.

## Table of maps: identity, engine, fuel

Line by id: M1 = V3 (`.emub3`), M2 to M7 = V2 base maps, M8 to M12 = plug-in start maps (V2), M13 to M37 = Classic.
SD = Speed density. Fuel = `fuelingType` text. Inj = `injectorsSize` (cc/min). RPM = `rpmLimit` (rpm). Definition used: the
one of the version column; "~" means inferred (see above). Every project below is plain XML, readable.

| Id | File | Version | Cyl | Fuel | Inj | RPM |
| --- | --- | --- | --- | --- | --- | --- |
| M1 | AUDIA3_R32_BUB_FW_3_057_V1.emub3 | 3.057 | 6 | SD | 350 | 6600 |
| M2 | Ford_Focus_ST_RS_Mk2_B5254T.emub | 2.056 | 5 | SD | 600 | 7500 |
| M3 | GM_LS3_idle_only.emub | 2.075 | 8 | SD | 400 | 6000 |
| M4 | Honda_Civic_K20A2.emub | 2.100 | 4 | SD | 400 | 9200 |
| M5 | Opel_Astra_OPC_Z20LEH.emub | 2.056 | 4 | SD | 380 | 6400 |
| M6 | Subaru_Impreza_STI_EJ20_(4_triggers).emub | 2.035 | 4 | SD | 500 | 7300 |
| M7 | Toyota_Supra_Mk4_2JZ-GTE.emub | 2.081 | 6 | SD | 550 | 7500 |
| M8 | 2zzdbwstart_pnpECU.emub | 2.075 | 4 | SD | 300 | 8600 |
| M9 | BAM_pnp_startup_135.emub | 2.137 | 4 | SD | 360 | 6900 |
| M10 | bfh_startup_135.emub | 2.135 | 6 | SD | 350 | 6700 |
| M11 | bub_pnp_2153_pattern_fuel_cut.emub | 2.153 | 6 | SD | 350 | 6700 |
| M12 | MiniR53_PNP_ECU.emub | 2.116 | 4 | SD | 343 | 7200 |
| M13 | Audi RS4 ASJ idle only.emu | 0.000 (def ~1.163) | 6 | SD | 440 | 7000 |
| M14 | Audi S2 AAN_ABY idle only.emu | 1.062 | 5 | SD | 340 | 7400 |
| M15 | Audi TT 1.8T BAM idle only.emu | 1.168 | 4 | SD | 440 | 7000 |
| M16 | BMW E36 M50B25 idle only.emu | 1.100 | 6 | Alpha-N | 200 | 4000 |
| M17 | BMW E36 M50B25TU idle only.emu | 1.183 | 6 | Alpha-N | 200 | 4000 |
| M18 | BMW E46 M3 S54B32 partially mapped.emu | 0.000 (def ~1.185) | 6 | Alpha-N | 400 | 6000 |
| M19 | Fiat 500 Abarth 1.4 T-Jet.emu | 1.152 | 4 | SD | 271 | 6700 |
| M20 | Ford Focus ST_RS Mk2 B5254T.emu | 1.161 | 5 | SD | 1000 | 7500 |
| M21 | GM LS2.emu | 1.062 | 8 | SD | 340 | 6400 |
| M22 | GM LS7 idle only.emu | 0.000 (def ~1.119) | 8 | Alpha-N | 430 | 7000 |
| M23 | Honda S2000 F20C.emu | 1.168 | 4 | SD | 360 | 8500 |
| M24 | Mini Cooper S R53 W11.emu | 1.129 | 4 | SD | 343 | 7200 |
| M25 | Mitsubishi Lancer Evo IV–VIII 4G63 idle only.emu | 0.000 (def ~1.114) | 4 | SD | 550 | 7200 |
| M26 | Mitsubishi Lancer Evo IX 4G63 idle only.emu | 0.000 (def ~1.171) | 4 | SD | 550 | 7200 |
| M27 | Mitsubishi Lancer Evo X 4B11 idle only.emu | 1.162 | 4 | SD | 550 | 7000 |
| M28 | Nissan S13 CA18DET.emu | 1.0 (def ~1.037) | 4 | SD | 370 | 7000 |
| M29 | Nissan S14 SR20DET (EU).emu | 1.143 | 4 | SD | 370 | 7200 |
| M30 | Nissan Skyline R33 RB25DET idle only.emu | 1.112 | 6 | SD | 370 | 7200 |
| M31 | Nissan Skyline R33 RB26DETT idle only.emu | 1.120 | 6 | SD | 700 | 8000 |
| M32 | Subaru Impreza STI EJ20 (4 triggers).emu | 1.103 | 4 | SD | 850 | 6300 |
| M33 | Subaru Impreza WRX EJ20 (1997–1999).emu | 1.071 | 4 | SD | 350 | 7000 |
| M34 | Toyota Aristo 2JZ-GTE VVT-i.emu | 1.0 (def ~1.053) | 6 | SD | 630 | 7100 |
| M35 | Toyota Celica ST205 3S-GTE idle only.emu | 1.0 (def ~1.015) | 4 | SD | 550 | 6900 |
| M36 | Toyota Supra Mk3 1JZ-GTE idle only.emu | 0.000 (def ~1.161) | 6 | SD | 640 | 7200 |
| M37 | Toyota Supra Mk4 2JZ-GTE.emu | 0.000 (def ~1.167) | 6 | SD | 550 | 7500 |

Sources: [maps: all rows above; def: fuelingType, injectorsSize, numCylinders, rpmLimit; def2: fuelingType; def1: fuelingType]

## Table of maps: trigger, MAP, ignition outputs

Trigger = `primTrigerType` text (teeth count shown only for the wheel types that use `numTeeth`) and primary sensor type
`primTrigSensorType`. Cam = V3 `secTrigerPattern`, V2/Classic `secTrigerType`. MAP: built-in (`useBuiltInMap` = 1) with the
top point of `mapSensorCal` in kPa, or an external analog input (the paramlist text of that line). "no cal" = the project
has no `mapSensorCal` table (old Classic versions). V3 ignition: `sparkDistribution`, `coilsType`, `ignOutputsMode`
(WS cranking = "Wasted spark only during cranking") and the output number used for cylinder 1..n (`ignCyl1..`). V2/Classic
have no `ignCyl` or `ignOutputsMode`: the table shows the output of `ignitionEvent1..n` in event order ("1+4" = the paired
option) and `ignitionOutputOffset`. "amp" = Coils with built in amplifier, "no amp" = Coils without amplifier.

| Id | Trigger | Cam | MAP | Ignition |
| --- | --- | --- | --- | --- |
| M1 | 2 missing teeth x60, VR | N+1 | built-in to 416.25 kPa | Coils, amp, WS cranking, cyl order out 1,2,3,4,5,6 |
| M2 | 2 missing teeth x60, VR | N+1 | built-in to 250 kPa | Coils, amp, events 1,2,4,5,3, offset 2 |
| M3 | 2 missing teeth x60, Hall | N+1 | ext AIn #2 (B4) | Coils, amp, events 1,2,3,6,1,2,3,6, offset 0 |
| M4 | additional tooth x12, Hall | N+1 | ext AIn #1 (B31) | Coils, amp, events 1,3,6,2, offset 2 |
| M5 | 2 missing teeth x60, VR | Do not use cam sync | built-in to 250 kPa | Coils, no amp, events 1+4,3+2,1+4,3+2, offset 0 |
| M6 | Subaru 36-2-2-2, VR | Subaru EJ20 vvt 3 cam sensors | built-in to 275.12 kPa | Coils, amp, events 1,3,2,6, offset 2 |
| M7 | Multitooth x12, VR | 1 tooth | built-in to 250 kPa | Coils, amp, events 1,5,3,6,2,4, offset 2 |
| M8 | 2 missing teeth x36, VR | Missing tooth | built-in to 250 kPa | Coils, amp, events 1,3,4,2, offset 0 |
| M9 | 2 missing teeth x60, VR | N+1 60% | built-in to 300 kPa | Coils, amp, events 4,2,1,3, offset 0 |
| M10 | 2 missing teeth x60, VR | VW R32 4 teeth | built-in to 300 kPa | Coils, amp, events 1,5,3,6,2,4, offset 3 |
| M11 | 2 missing teeth x60, VR | VW R32 4 teeth | built-in to 250 kPa | Coils, amp, events 1,5,3,6,2,4, offset 3 |
| M12 | 2 missing teeth x60, Hall | 1 tooth | ext AIn #1 (B31) | Coils, amp, events 1,2,1,2, offset 1 |
| M13 | 2 missing teeth x60, VR | 1 tooth | built-in to 250 kPa | Coils, amp, events 1,3,4,2,6,5, offset 3 |
| M14 | Audi trigger 135 teeth, VR | Audi trigger | built-in, no cal | Coils, amp, events 1,2,4,5,3, offset 0 |
| M15 | 2 missing teeth x60, VR | N+1 60% | built-in to 250 kPa | Coils, amp, events 4,2,1,3, offset 0 |
| M16 | 2 missing teeth x60, VR | 1 tooth | built-in, no cal | Coils, no amp, events 1,5,3,6,2,4, offset 0 |
| M17 | 2 missing teeth x60, VR | 1 tooth | built-in to 250 kPa | Coils, no amp, events 1,5,3,6,2,4, offset 5 |
| M18 | 2 missing teeth x60, VR | Missing tooth | built-in to 250 kPa | Coils, no amp, events 1,5,3,6,2,4, offset 0 |
| M19 | 2 missing teeth x60, VR | 1 tooth | built-in to 250 kPa | Coils, no amp, events 1,3,4,2, offset 2 |
| M20 | 2 missing teeth x60, VR | N+1 | built-in to 250 kPa | Coils, amp, events 1,2,4,5,3, offset 2 |
| M21 | 2 missing teeth x60, Hall | Do not use cam sync | ext AIn #1 (B20) | Coils, amp, events 1,2,3,4,1,2,3,4, offset 4 |
| M22 | 2 missing teeth x60, Hall | Do not use cam sync | built-in, no cal | Coils, amp, events 1,2,3,4,1,2,3,4, offset 0 |
| M23 | additional tooth x12, Hall | N+1 | built-in to 250 kPa | Coils, amp, events 1,3,4,2, offset 0 |
| M24 | 2 missing teeth x60, Hall | 1 tooth | ext AIn #1 (B20) | Coils, no amp, events 4,5,4,5, offset 0 |
| M25 | Multitooth x2, Hall | EVO / MX-5 2 teeth | built-in, no cal | Coils, amp, events 1,2,1,2, offset 1 |
| M26 | Multitooth x2, Hall | EVO / MX-5 2 teeth | built-in to 250 kPa | Coils, amp, events 1,2,1,2, offset 1 |
| M27 | Lancer EVO X, Hall | 1 tooth | ext AIn #3 (B11) | Coils, amp, events 1,3,6,2, offset 0 |
| M28 | Nissan trigger, Hall | Nissan trigger | ext AIn #1 (B20) | Coils, no amp, events 2,1,3,4, offset 0 |
| M29 | Nissan trigger, Hall | Nissan trigger | built-in, no cal | Coils, amp, events 2,1,3,4, offset 0 |
| M30 | Nissan trigger, Hall | Nissan trigger | built-in, no cal | Coils, no amp, events 1,5,3,6,2,4, offset 1 |
| M31 | Nissan trigger, Hall | Nissan trigger | built-in, no cal | Coils, amp, events 1,5,3,6,2,4, offset 0 |
| M32 | Subaru 36-2-2-2, VR | Subaru EJ20 vvt 3 cam sensors | ext AIn #3 (B11) | Coils, amp, events 1,3,2,4, offset 2 |
| M33 | Subaru 6 teeth, VR | Subaru 7 teets | built-in, no cal | Coils, amp, events 1,2,1,2, offset 1 |
| M34 | 2 missing teeth x36, VR | 2JZ VVT 3 teeth | built-in, no cal | Coils, amp, events 1,5,3,6,2,4, offset 0 |
| M35 | Multitooth x12, VR | 1 tooth | built-in, no cal | Distributor, amp, events 1,1,1,1, offset 0 |
| M36 | Multitooth x12, VR | 1 tooth | built-in to 250 kPa | Coils, no amp, events 2,4,1,5,3,6, offset 0 |
| M37 | Multitooth x12, VR | 1 tooth | built-in to 250 kPa | Coils, amp, events 2,4,1,5,3,6, offset 0 |

Sources: [maps: all rows above; def: primTrigerType, secTrigerPattern, mapSensorCal, ignCyl1, ignOutputsMode; def2: secTrigerType,
ignitionEvent1, ignitionOutputOffset, mapSensorCal; def1: secTrigerType, ignitionEvent1, ignitionOutputOffset]

- `mapSensorCal` is a table of kPa values on `map5VBins` (volts, divider 51). V3 holds 2 points (0 V and 5 V), V2 and Classic
  4 points (defaults 0.2, 1.73, 3.27, 4.8 V). The V3 map reads 3.38 kPa at 0 V and 416.25 kPa at 5 V, which fits the
  vendor note's "400 kPa" sensor [maps: AUDIA3_R32_BUB_FW_3_057_V1; def: mapSensorCal, map5VBins; def2: map5VBins].
- A 250 kPa top point is the Classic and V2 definition default (`140 605 ADB FA0` = 20, 96.3, 173.7, 250 kPa), so it
  shows the table was not changed, not that the sensor was measured [def2: mapSensorCal; def1: mapSensorCal].
  Non-default tops: M6 275.12 kPa, M9 and M10 300 kPa, M27 330.69 kPa (external input).

## Oddities per map

| Id | Observation |
| --- | --- |
| M1 | Only readable V3 map. Wasted spark during cranking, `ignInvertPhase` 1, `primTrigAdaptive` High, DSG `dsgEnable` = DQ250 Audi S3 8P, `canBusDashType` = Audi / Volkswagen PQ35 |
| M3 | File name says "idle only" (V2); its ignition table still varies (15 to 40 deg, 47 distinct values) |
| M5 | Events are pairs (1+4, 3+2) on 2 coil outputs, `secTrigerType` is Do not use cam sync (`secTrigerType` Do not use cam sync) |
| M6, M32 | "4 triggers" in the name: Subaru 36-2-2-2 with the 3 cam sensor pattern |
| M8 to M12 | Plug-in start maps. No vendor note; the file names carry the firmware (`2zzdbwstart`, `_135`, `_2153`) |
| M13, M22, M25, M26, M36, M37, M18 | Version `0.000` |
| M28, M34, M35 | Version `1.0` |
| M16, M17, M27 | "idle only": the ignition table is one value, 10 deg, in all 320 cells; `rpmLimit` 4000 on M16 and M17 (Alpha-N, 200 cc) |
| M18 | "partially mapped": VE table is 50 % in every cell and the ignition table is 10 deg (stored 20, divider 2) in every cell; Alpha-N |
| M27 | VE table has 16 distinct values (49 to 70 %), ignition fixed at 10 deg |
| M13, M14, M15, M22, M25, M26, M30, M31, M35, M36 | "idle only" in the name but the ignition table has 28 to 79 distinct values: the name does not mean empty tables |
| M35 | Only map with `sparkDistribution` Distributor; all four events on output 1 |
| M21, M22, M3 | 8 cylinders on 4 coil outputs: events repeat 1,2,3,4,1,2,3,4 (M3: 1,2,3,6,1,2,3,6) |
| M25, M26 | Ignition tables have the same minimum (-11.5 deg), maximum (29 deg) and 79 distinct values, but the files differ in the table data |

Sources: [maps: rows named; def: ignInvertPhase, primTrigAdaptive, dsgEnable, canBusDashType; def2: ignitionEvent1, sparkDistribution;
def1: sparkDistribution, secTrigerType]
- Constant-table checks were computed from `veTable` (divider 10, %) and `ignTable` (sbyte, divider 2, deg BTDC): the raw
  value in the file is twice the displayed angle [def: veTable, ignTable; def2: veTable, ignTable].
- Classic: `sparkDistribution` has a fourth option, DLI [enum1: sparkDistribution]; V3 and V2 list three
  (Coils, Distributor, Dual distributor) [enum: sparkDistribution; enum2: sparkDistribution].

## Choosing a start point for an engine with no base map

1. Match what the ECU needs to decode the engine first: crank wheel and cam signal. A wrong trigger type gives no sync;
   the engine does not run. Use the V3 trigger wizard presets if one fits (list below), else the nearest base map with the
   same wheel and cam pattern, then adjust `numTeeth`, `firstTriggerTooth`, `triggerAngle`.
2. Match cylinder count, then ignition type (wasted spark pairs versus sequential coils): see the ignition column.
3. Match the sensor ranges that change calibration: MAP sensor range (top of `mapSensorCal`), TPS range for Alpha-N,
   injector size (cc/min).
4. Only then the engine family. VE and ignition values depend on the engine (cam, compression, manifold, turbo), so a
   base map for another engine gives the ECU a structure, not a tune. The idle-only and constant-table maps (M16, M17,
   M18, M27) give only a fixed spark.
5. When no map fits, start from a project with defaults and set the V3 items below. V3 defaults shown by the definition:
   `numCylinders` 4, `injectorsSize` 240, `triggerAngle` 45, `fuelingType` Speed density, VE table cells 40 %, ignition
   table cells 10 deg (default 20, divider 2) [def: numCylinders, injectorsSize, triggerAngle, fuelingType, veTable, ignTable].
6. The base map set is small (V3: 1 readable, V2: 6, Classic: 25, plug-in: 5). `emublack_basemap.py rank` scores a
   project or an engine description against all of them.

V3 trigger wizard presets (`Ignition/Trigger wizard`, files `XML/triggers/*.xml`) [menu: Ignition/Trigger wizard; client: XML/triggers].
Each is a project fragment (version `1.0`) that sets sensor types, pullups, cylinder count, firing order, ignition and
injector outputs, trigger type, `numTeeth`, `firstTriggerTooth`, `triggerAngle`, cam pattern and edge, and `injAngleCtrl`:

| Preset | Cyl | Primary (type, teeth, first tooth, angle) | Cam pattern, edge | Coils, mode | Invert phase |
| --- | --- | --- | --- | --- | --- |
| 2JZ VVTI | 6 | 2 missing teeth, 36, 9, 63, rising; VR, no pullup | 2JZ VVTi, falling | amp, Sequential | 0 |
| BMW E36 M52B20 | 6 | 2 missing, 60, 47, 43, falling; Hall, pullup 4K7 | 1 tooth, rising | no amp, WS cranking | 0 |
| BMW E46 N42B18 | 4 | 2 missing, 60, 11, 48, falling; Hall, 4K7 | Shorter than factor, rising | no amp, WS cranking | 1 |
| BWM E46 M54B30 | 6 | 2 missing, 60, 45, 54, falling; Hall, pullup 1K | 1 tooth, falling | no amp, WS cranking | 1 |
| FORD FOCUS MK2 ST225 B5254 | 5 | 2 missing, 60, 4, 59, rising; VR, pulldown 4K7 | Shorter than factor, rising | amp, Sequential | 1 |
| LEXUS IS200 1G-FE | 6 | 2 missing, 36, 9, 65, falling; VR | 2JZ VVTi, falling | amp, Sequential | 0 |
| LOTUS ELISE CUP 2ZR-FE | 4 | 2 missing, 36, 14, 73, falling; VR | N-1, falling | amp, WS cranking | 0 |
| MAZDA MX-5 NC | 4 | Subaru 36-2-2-2 (EJ/EZ), 12, 5, 40, falling; Hall, 4K7 | Longer than factor, falling | amp, Sequential | 0 |
| MINI COOPER R50 R53 | 4 | 2 missing, 60, 34, 60, falling; Hall, pullup 1K | 1 tooth, falling | no amp, WS cranking | 0 |
| NISSAN VQ35 | 6 | Nissan 350Z (VQ35), 12, 9, 55, falling; Hall, 4K7 | Factors sequence, falling | amp, Sequential | 1 |
| VW R32 BUB BFH | 6 | 2 missing, 60, 4, 56, falling; VR, adaptive High | N+1, rising | amp, WS cranking | 1 |

Sources: [client: XML/triggers/2JZ VVTI.xml, XML/triggers/BMW E36 M52B20.xml, XML/triggers/BMW E46 N42B18.xml,
XML/triggers/BWM E46 M54B30.xml, XML/triggers/FORD FOCUS MK2 ST225 B5254.xml, XML/triggers/LEXUS IS200 1G-FE.xml,
XML/triggers/LOTUS ELISE CUP 2ZR-FE.xml, XML/triggers/MAZDA MX-5 NC.xml, XML/triggers/MINI COOPER R50 R53.xml,
XML/triggers/NISSAN VQ35.xml, XML/triggers/VW R32 BUB BFH.xml; enum: primTrigerType, secTrigerPattern]
- The 11 presets also set `injAngleCtrl` (End of injection (table) in all but MAZDA MX-5 NC, which uses Start at ignition event).
  The MINI R50 R53 preset maps `ignCyl` 1,2,2,1 (two coils for four cylinders). `ignInvertPhase` is 1 in the BMW E46
  (both), FORD FOCUS, NISSAN VQ35 and VW R32 presets and 0 in the others; the VW R32 file carries the comment that the
  Invert phase parameter (Ignition / Firing order) depends on which cam sensor is on the CAM #1 input
  [client: XML/triggers/VW R32 BUB BFH.xml].
- A preset does not set injector size, sensors, MAP, outputs or any table. It lists sensor setup but not cranking
  fuel. Trigger details and the full list of trigger types: [trigger.md](trigger.md).

## What must be set before first start (V3)

Each item is set in the menu path shown; the subject file has the details.

| Item | Setting (variable) | Menu path | Subject file |
| --- | --- | --- | --- |
| Engine displacement (cc) | `engineDisplacement` | Fueling/General | [fuel.md](fuel.md) |
| Fueling type | `fuelingType`: Speed density, Alpha-N and three Alpha-N variants | Fueling/General | [fuel.md](fuel.md) |
| Injector size (cc/min) | `injectorsSize` | Fueling/General | [fuel.md](fuel.md) |
| Fuel pressure regulator and base pressure | `fuelRailType` (MAP referenced, MAP referenced + fuel pressure sensor, Baro referenced, Baro referenced + fuel pressure sensor), `fuelRailBasepressure` | Fueling/General | [fuel.md](fuel.md) |
| Fuel composition | `fuelComposition`, `ethanolContentPercent` | Fueling/General | [fuel.md](fuel.md) |
| Injector dead time | `injOpeningTimeTbl` through the Injectors wizard (`injectorsType`, `injectorsSize`) | Fueling/Injectors | [fuel.md](fuel.md) |
| Injector phase | `injAngleCtrl`, `injCyl1..8` | Fueling/Injectors/Injectors phase | [fuel.md](fuel.md) |
| IAT and CLT sensors | IAT sensor wizard (`iatSensorType`, `iatTbl`), CLT sensor wizard (`cltSensorType`, `cltTbl`) | Sensors and inputs/IAT, CLT | [sensors.md](sensors.md) |
| Lambda target | `lambdaTable` | Fueling/Fuel tables/Lambda trgt. 1 | [fuel.md](fuel.md), [lambda.md](lambda.md) |
| Oxygen sensor | `oxygenSensorType`, `wboHeaterMode` | Sensors and inputs/Oxygen Sensor | [lambda.md](lambda.md) |
| MAP | `useBuiltInMap`, `mapAnalogIn`, `builtInMAPOffset`, `mapValidVoltageMin/Max`, `failSafeMAPValue`, `baroOption` | Sensors and inputs/MAP, BARO | [sensors.md](sensors.md) |
| TPS | `tpsInputMain`, `tpsMin`, `tpsMax` (volts for 0 % and 100 %) | Sensors and inputs/TPS, PPS | [sensors.md](sensors.md) |
| Trigger inputs | `primTrigSensorType`, `primTrigAdaptive`, `primTrigPullup`, `primTrigInputFilter`, `secTrigSensorType`, `secTrigPullup` | Sensors and inputs/Digital inputs | [trigger.md](trigger.md) |
| Trigger | `primTrigerType`, `primTrigEdge`, `numTeeth`, `firstTriggerTooth`, `triggerAngle`, `secTrigerPattern`, `secTrigerEdge` | Ignition/Triggers | [trigger.md](trigger.md) |
| Firing order | `numCylinders`, `firingOrder1..8`, `ignInvertPhase` | Ignition/Firing order | [trigger.md](trigger.md), [ignition.md](ignition.md) |
| Ignition outputs | `sparkDistribution`, `coilsType`, `ignOutputsMode`, `ignCyl1..8` | Ignition/Coils/Ignition outputs | [ignition.md](ignition.md) |
| Coil dwell | Coils dwell wizard (`coilType`), `dwellTime` | Ignition/Coils | [ignition.md](ignition.md) |
| Cranking | `crankingThreshold`, `crankingIgnAnlge`, `crankingLambdaTarget`, `crankingCorrTbl`, `primePulseTable`, `engineStartDelay` | Engine start/Cranking | [fuel-start.md](fuel-start.md) |
| Rev limit | `rpmLimit` | Engine protection/Fuel cut | [protection.md](protection.md) |
| Throttle (DBW engines) | DBW autotune wizard | DBW/DBW autotune | [dbw.md](dbw.md) |

Sources: [help: Fueling; menu: Fueling/General, Fueling/Injectors, Fueling/Fuel tables, Sensors and inputs, Ignition, Engine start/Cranking,
Engine protection/Fuel cut, DBW/DBW autotune; def: engineDisplacement, fuelRailType, crankingThreshold, tpsMin, tpsMax; enum: fuelRailType]

- The V3 help opens the fueling chapter with this list as the set that must be right before tuning starts: engine
  displacement, injector size, fuel pressure regulator type and base pressure, fuel composition, injector dead time
  calibration, IAT and CLT sensors, lambda target [help: Fueling].
- Cranking: the engine is in INACTIVE, CRANKING, AFTERSTART or RUNNING state. In CRANKING the lambda target comes from
  the cranking parameter, not from the lambda table, and the base dose is the VE dose scaled by the Cranking fuel table.
  Prime pulse is one simultaneous dose on all injectors on the first crank or cam pulses. Wasted spark during cranking
  (`ignOutputsMode`) makes the coils fire in pairs before sync [help: Enginestart].
- Sensors.xml presets: 19 temperature sensors, 127 injectors (curve of dead time as a hex row), 14 coils, 4 pressure sensors.
  The injector presets fill `injOpeningTimeTbl` through the wizard; a name such as "Siemens 15211390 (Mini Cooper S)" or
  "Bosch 0 280 150 447 [@225ccm] - Audi 1.8T AEB (OEM)" ties a preset to an engine, while sizes are not changed by the
  preset; the wizard receives `injectorsSize` as a parameter, whether it writes it is not documented [client: XML/Sensors.xml; menu: Fueling/Injectors/Injectors wizard].
  Pressure presets: ECM/WHP 7 BAR fuel pressure, ECM/WHP 10 BAR oil pressure, MINI COOPER R53 AC pressure, Bosch 0 261 230 340
  oil temp./pres.; temperature presets include "CLT Mini Cooper R53" and "Toyota 1JZ-GTE" [client: XML/Sensors.xml].
- Wizards write several variables at once (injector wizard: calibration table, type, size; sensor wizards: calibration
  table and sensor type) [menu: Fueling/Injectors/Injectors wizard, Sensors and inputs/IAT, CLT/IAT sensor wizard;
  pdf: guide3 p30].

## First-start checklist in order

1. Connect and save the ECU's current project to a file before changing anything (project files are `.emub3`, V2 `.emub`) [pdf: guide3 p73].
2. Load the closest base map or start a project; confirm `numCylinders`, `engineDisplacement`, `fuelingType`.
3. Injectors: pick a preset in the Injectors wizard or enter `injectorsSize` and measure dead time into `injOpeningTimeTbl`;
   set `fuelRailType` and `fuelRailBasepressure`; set `fuelComposition`.
4. Sensors, key off then on, engine stopped: compare CLT and IAT readings to a thermometer, MAP to barometric (about 100 kPa),
   TPS 0 % closed and 100 % open. The plug-in manuals say the same checks, reading the Basic log group
   [pdf: pnp-r53 p7; pnp-r53-old p8; pnp-3sgte p9].
5. Trigger inputs: `primTrigSensorType` (VR or Hall), pullup, `primTrigAdaptive`; then trigger type, edge, teeth, cam pattern.
   Use the preset if one fits.
6. Ignition outputs: `sparkDistribution`, `coilsType`, firing order and `ignCyl`. Test each output with Tools / Output Test
   against a timing light [pdf: howto-trigger p2].
7. Lock ignition: Ignition/Triggers `lockIgnition` on and `lockIgnitionAngle` 0, then adjust `firstTriggerTooth` and
   `triggerAngle` with the timing light until the crank mark meets the TDC mark. Each tooth step moves the angle by the tooth
   pitch (30 deg on a 12-tooth wheel in the example); a larger trigger tooth retards, a larger trigger angle retards
   [pdf: howto-trigger p5-8; menu: Ignition/Triggers/Primary trigger]. Check with a second lock angle (10 deg in the guide).
   Log Trigger Sync Status, Trigger Error, Cam Sync Trigger Tooth and Executed Sparks Count while cranking; fuel and spark
   run only when the status reads Synchronized [pdf: howto-trigger p5].
8. Injection outputs and phase: `injCyl1..8`, `injAngleCtrl`; check injector firing order against the cylinder order.
9. Cranking: `crankingThreshold`, `Cranking fuel 1`, `Prime pulse`, `crankingLambdaTarget`, `crankingIgnAnlge`; afterstart table
   ASE table 1; Warmup [help: Enginestart].
10. Oxygen sensor: `oxygenSensorType`, then check the Lambda channel after warm-up.
11. Throttle (DBW): run the DBW autotune wizard before the first run on a drive-by-wire engine [pdf: pnp-r53 p9].
12. Set `rpmLimit` and the other limits for the engine, remove the base map's values that belong to another engine
    (see "Flaws to look for"), turn the ignition lock off, then tune lambda against the VE table.
13. Make the tables permanent (F2 in the Classic and V2 manuals) and save the project [pdf: pnp-r53-old p6].

Sources: [def: lockIgnition, lockIgnitionAngle, firstTriggerTooth, triggerAngle, rpmLimit; menu: Ignition/Triggers/Primary trigger]

## V2 and Classic differences

- Base maps: V2 and Classic share the definition schema with V3, but about half of the setting names differ between V2 and
  V3 (count from the orchestrator, not rechecked here) [assumed]; a V2 file therefore is not a V3 file. V2 to V3 import is done by the client and the migration guide describes it
  [pdf: migration p3]; see [migration-v2-v3.md](migration-v2-v3.md). Classic to V3 import: not documented (a V3 firmware for
  Classic is only "planned" [pdf: migration p3]).
- Trigger wizard: none in V2 or Classic (the V2 and Classic menus have no `Trigger wizard`) [menu2: Ignition; menu1: Ignition].
  V2 has wizards for IAT, CLT, pressure, temperature, injectors, coils and DBW; Classic for IAT, CLT, injectors, coils, DBW
  [def2: wizard; def1: wizard]. A `XML/Sensors.xml` exists in all three clients [client2: XML/Sensors.xml; client1: XML/Sensors.xml].
- Ignition outputs: V2 and Classic use `ignitionEvent1..12` (paired values like "Ignition output 1 + 4 (G8 + B14)" exist in
  V2) plus `ignitionOutputOffset`; V3 replaced them by `firingOrder1..8`, `ignCyl1..8` and `ignOutputsMode`
  [menu2: Ignition/Coils/Ignition outputs; menu1: Ignition/Coils/Ignition outputs; menu: Ignition/Coils/Ignition outputs].
  Injectors: V2 and Classic use `injectorNPhase` pointing at an ignition event (the plug-in maps show "Ignition event 4"),
  V3 uses `injCylN` pointing at an injector [maps: MiniR53_PNP_ECU; def: injCyl1].
- MAP: V2 and Classic `analogInputs` has no "Internal MAP analog input" option (V3 `analogInputsMAP` value 14); Classic
  has 4 analog inputs (Analog input #1 (B20), #2 (B3), #3 (B11), #4 (B19)), V2 and V3 six (B31, B4, B17, B30, B35, B37).
  `mapSensorCal` has 4 points in V2 and Classic, 2 in V3 [enum: analogInputsMAP; enum2: analogInputs; enum1: analogInputs;
  def2: mapSensorCal; def1: mapSensorCal]. V2 2.169 notes that a plug-in ECU's internal MAP sensor can be calibrated with
  the MAP Cal. table [pdf: changelog2 p10]; `useMapCalibrationForInternalMAPSensorAin` exists in V2 only [def2: useMapCalibrationForInternalMAPSensorAin].
- Pin names in Classic maps (`G8`, `B20`, `G21`) are Classic connector pins, not the Black pins used in V3 and V2; see
  [pinouts.md](pinouts.md).
- Classic's Fueling/General lists `fuelStrategy` ("Fueling strategy") and `tpsRPMTableUse`, which V2's and V3's do not
  [menu1: Fueling/General; menu2: Fueling/General]. `injectorsType` is a plain number (not a paramList) in Classic [def1: injectorsType].
- Version attributes: V2 maps are `2.035` to `2.153`; Classic `1.062` to `1.183` plus `0.000` and `1.0`. The client keeps one
  definition per firmware, so an old base map is decoded by its own version file; the shipped V2 client holds 2_000 to 2_175
  and Classic holds `version0_*` and `version1_*` files (218 in all) [client2: XML/Project; client1: XML/Project].
- Oil temperature calibration pack (plug-in downloads): `Sensors setup - Oil temp_ cal_330Ohm_pullup.emut`, project version
  `1.0`, holds only table `oilTempCal` (16 ubyte points) for a sensor with a 330 ohm pullup on any analog input.
  Its PDF shows the wiring B18 sensor ground, B20 signal, B23 +5 V through 330 ohm [maps: Oil_temp_sensor_calibration_pack].

## Flaws to look for

- `injectorsSize` equals the base map's value while the engine has other injectors; compare with the note (M1: 350 cc) and
  the Injectors wizard type (`injectorsType`) with the real injector. `injOpeningTimeTbl` that equals the preset of another
  injector gives the wrong dead time at low pulse width [def: injectorsSize, injectorsType; menu: Fueling/Injectors].
- `engineDisplacement` default 2000 cc left [def: engineDisplacement].
- VE table, ignition table, lambda target and cranking tables that are identical to the base map in every cell on an engine
  that is not the map's own engine. `emublack_project.py origin` finds the nearest map.
- VE table with a single value (M18: 50 %) or ignition table with a single value (M16, M17, M18, M27 at 10 deg): the file
  is a placeholder, not a calibration.
- `rpmLimit` equal to the base map (M16/M17 4000, M10/M11 6700) or `fuelCutAbovePressure` kept (the BFH/BUB maps: 120 kPa).
- MAP table top at the default 250 kPa (or 416.25 kPa) while the sensor on the car has another range; the vendor note for M1
  says 400 kPa.
- Trigger values copied from a map of another engine, or `triggerAngle` never confirmed with a timing light:
  a locked ignition angle left on (`lockIgnition` = 1) after setup [def: lockIgnition].
- Plug-in start maps (M8 to M12) assign outputs to the stock car (fuel pump, fans, VVT solenoids, A/C): on an engine out of
  that car these outputs drive nothing or the wrong device [maps: MiniR53_PNP_ECU, bfh_startup_135].
- DSG settings kept from M1 or the BFH/BUB maps (`dsgEnable`, `dsgMDNorm` 320, `dsgMaxEngineTorque` 320) when the gearbox or
  torque differs: see [gearbox.md](gearbox.md).
- Classic project with version `0.000` or `1.0`: option names cannot be trusted without the matching old definition.

# rusEFI: engines, triggers and presets by vehicle

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Main table, by make
  - BMW
  - Chrysler, Dodge, Jeep
  - Ford
  - GM
  - Honda, Acura
  - Hyundai, Kia
  - Mazda
  - Mitsubishi
  - Nissan
  - Subaru
  - Toyota
  - VAG, Mercedes, Suzuki, others
- 2. Engines not in the table
- 3. Universal options and when each applies
- 4. When the year or variant is ambiguous
- 5. Presets: what they set and what you must re-enter

Use this when a user names an engine ("2JZ", "LS1", "K20", "EJ25", "1.8T", "Coyote") and you must say what rusEFI
offers for it. How sync and the offset work is in [trigger.md](trigger.md); the base-map build is in
[base-map.md](base-map.md). Rules for this file:

- A cell holds only what a source states. "not found" means the sources do not say. An [assumed] cell says how to confirm.
- Option texts below are copied from `trigger_type` and `vvtMode1` in the TunerStudio definition [ini: trigger_type].
  The text is not always the engine's name: "Miata NB" is the NB2 crank pattern, "Mazda Z5" is the Ford ST170 decoder,
  "Nissan Primera" is the SR20VE decoder, "x2 30 Deg camshaft BTDC" is a 60-degree tooth decoder
  [fw: controllers/trigger/decoders/trigger_structure.cpp:469-905]. The `trigger_type` list has gaps shown as INVALID in the .ini;
  cam-only decoders are reachable only through `vvtMode1`..`vvtMode2` (cam mode) [ini: trigger_type].
- Sensor type (VR or Hall) is almost never stated. Do not guess it: ask the user to read the sensor, or check the shape in a
  tooth log ([trigger.md](trigger.md), [wiki: Trigger-Configuration-Guide]).
- Every offset below is a preset's starting value for ITS engine and board. Confirm with a timing light
  [wiki: How-Do-I-Set-My-Trigger-Offset]. The .ini says well-known triggers want offset 0 [ini: triggerConfiguration],
  yet presets set non-zero values; the code wins, so treat the preset value as a guess for that exact car.

Column key: Speed = what the decoder models (crank-speed or cam-speed wheel), set by the first `initialize` call in each decoder, for example [fw: controllers/trigger/decoders/trigger_mazda.cpp:27-30].
2nd = needs a second trigger input (`triggerInputPins2`, "Secondary channel") [ini: triggerConfiguration].
FO = `firingOrder` option text. Preset = engine type in `engine_type_e` [fw: controllers/algo/engine_type_e.h].

## 1. Main table, by make

### BMW

| Engine | `trigger_type` | Cam `vvtMode1` | FO | Preset and offset | Wiki |
| --- | --- | --- | --- | --- | --- |
| M52, M50, M54 I6 | not found. Preset leaves the default "60-2" [fw: controllers/algo/defaults/default_base_engine.cpp:470]. [assumed] 60-2 crank: count teeth to confirm | not found | "1-5-3-6-2-4" | `BMW_M52`: sets cylinders, 3.0 L, FO, Wasted Spark only; no trigger, no offset [fw: config/engines/bmw.cpp:9-14] | BMW-M52, Hellen-88-BMW |
| N52 | "60-2" | "BMW VANOS Reluctor" (both cam slots) | "1-5-3-6-2-4" | `BMW_N52`, button "BMW N52" on super-uaefi; offset 90; Individual Coils; CAN type E90 [fw: config/engines/bmw.cpp:34-44] | BMW-N52 |
| M73 V12 | "60-2" | "Single Tooth" | "1-7-5-11-3-9-6-12-2-8-4-10" | `PROTEUS_BMW_M73`, `BMW_M73_MRE`: offset 90, 5.4 L [fw: config/engines/bmw_m73.cpp:97-125]. Needs 12-cylinder firmware (`MAX_CYLINDER_COUNT >= 12`) [fw: controllers/algo/engine_type_impl.cpp:256-263] | HOWTO-M73-v12-on-Proteus |
| N54, S54, S52, E39 M62 | not found | not found | not found | none | BMW-e39 (M62) |

### Chrysler, Dodge, Jeep

| Engine | `trigger_type` | Cam `vvtMode1` | Speed | Preset and offset | Wiki |
| --- | --- | --- | --- | --- | --- |
| Neon SOHC 1995 | "Dodge Neon 1995" | not found | crank | `DODGE_NEON_1995`: offset 137, FO "1-3-4-2", Wasted Spark [fw: config/engines/dodge_neon.cpp:21-38] | Dodge-Neon-2003 |
| Neon 2003 (NGC 4 cyl) | "Dodge Neon 2003 Cam" (cam primary) or "Dodge Neon 2003 crank" | not found | cam / crank | `ET_DODGE_NEON_2003`: "Dodge Neon 2003 Cam", offset 38, 1.996 L [fw: config/engines/dodge_neon.cpp:48-58]. Wiki pin table calls both CMP and CKP Hall-effect | Dodge-Neon-2003 |
| NGC 6 cyl, Stratus | "Dodge Stratus" | not found | cam | none | not found |
| NGC 36-2-2 | "probably broken ChryslerNGC 36-2-2": the option text says it may not work [ini: trigger_type] | not found | cam | none | All-Supported-Triggers |
| Ram 5.2 V8 1996 | "Dodge Ram 1+16" (2nd) | not found | cam | `DODGE_RAM`: offset -50, FO "1-8-4-3-6-5-7-2", 5.2 L [fw: config/engines/dodge_ram.cpp:15-28] | not found |
| Hemi 5.7, SRT4 | "Dodge/Chrysler/Jeep V8 5.7L" (V8 phaser); the SRT4 crank wheel is described in the "Dodge Neon 2003 crank" decoder comment [fw: controllers/trigger/decoders/trigger_chrysler.cpp:28-34] | "not working 7736 Chrysler Phaser V8" (option text says not working) | cam / crank | none | All-Supported-Triggers |
| 3.6 Pentastar | "Chrysler Phaser V6 3.6L" | "Chrysler Phaser V6" | cam | none | All-Supported-Triggers |
| Jeep 4.0 I6, 2.5 | "Jeep XJ 4 cyl" (2nd), "Jeep 18-2-2-2" (2nd), "Jeep EVD 36-2-2", "Jeep 66-2-2-2"; Renix: "Renix 44-2-2", "Renix 66-2-2-2" | not found | cam or crank, see decoder | none. Which Jeep year uses which: not found | All-Supported-Triggers |

### Ford

| Engine | `trigger_type` | Cam `vvtMode1` | FO | Preset and offset | Wiki |
| --- | --- | --- | --- | --- | --- |
| 5.0 Coyote | not found. [assumed] crank wheel is a skipped wheel; count teeth | "Ford Coyote" | not found | `FORD_COYOTE` applies nothing: defaults only [fw: controllers/algo/engine_type_impl.cpp:77] | SUPERSEAL-adapters (198-pin adapter) |
| Barra I6 | not found | "Ford Barra 3+1" | not found | none | not found |
| Ecoboost 2.0T | not found | preset sets cam slot 2 to "Bosch Quick Start" only | not found | `FORD_ECOBOOST`, button "Ecoboost 2.0T" (alphax-4k-gdi) [fw: config/engines/ford_ecoboost.cpp:9-12] | not found |
| Zetec/Duratec (Focus) | not found. "Mazda Z5" is the `TT_FORD_ST170` decoder, 5 teeth cam-speed [fw: controllers/trigger/decoders/trigger_structure.cpp:515]. [assumed] a Focus needs a tooth log | "ST 170" | not found | none | not found |
| 4.6, 5.0 pushrod, SHO, Voodoo | not found | not found | FO options exist for "1-5-4-8-3-7-2-6 Voodoo" and "1-5-4-2-6-3-7-8 Mustang" [ini: firingOrder] | none | Mustang-Ford-92-5.0 |
| Aspire / Festiva 1996 | "Ford Aspire" (2nd) | not found | "1-3-4-2" | `FORD_ASPIRE_1996`: offset 175, Single Coil [fw: config/engines/ford_aspire.cpp:18-25] | not found |
| Escort GT 1.8 | "Mazda DOHC 1+4" (2nd) | not found | not found | `FORD_ESCORT_GT`: offset -37, Individual Coils [fw: config/engines/ford_festiva.cpp:23-40] | not found |
| 1995 inline 6 | "custom toothed wheel", 6 teeth, 0 skipped | not found | "1-5-3-6-2-4" | `FORD_INLINE_6_1995`: offset 0, Single Coil, Batch [fw: config/engines/ford_1995_inline_6.cpp:21-44] | not found |
| TFI distributor | "Ford PIP6", "Ford PIP8" | not found | not found | none | All-Supported-Triggers |

### GM

| Engine | `trigger_type` | Cam `vvtMode1` | FO | Preset and offset | Wiki |
| --- | --- | --- | --- | --- | --- |
| LS1 to LS3 (gen3, gen4) | 24x wheel: "GM 24x 3 degree" or "GM 24x 5 degree", which one fits: not found; 58x wheel: "60-2" [assumed] [fw: controllers/trigger/decoders/trigger_gm.cpp:131-152] | "Bosch Quick Start" (called GM 4X in the wiki) | "1-8-7-2-6-5-4-3" | `GM_SBC_GEN3`, `GM_SBC_GEN4`, buttons "GM LS gen3", "GM LS gen4": offset 86, 6.2 L, rpm limit 6000. The preset never sets `trigger_type`, so it stays "60-2" [fw: config/engines/gm_ls_4.cpp:17-143]. [assumed] That suits the 58x wheel (60 minus 2) of most gen4 engines; gen3 engines have the 24x wheel and need a "GM 24x" option. Swapped cranks mix the two: count teeth or read a tooth log | Gen-4-LS, GM-E38, GM-E67, PnP-E92 |
| Small block, HEI distributor | "custom toothed wheel", 8 teeth, 0 skipped, `skippedWheelOnCam` = "On camshaft" | not found | "1-8-4-3-6-5-7-2" | `GM_SBC`, button "Small Block Chevy": offset 24, Single Coil, 5.2 L [fw: config/engines/gm_sbc.cpp:74-140] | not found |
| LT1 Optispark | "GM LT1 Optispark (8-slot only)" | not found | not found | none | not found |
| GM 7X (V6, 4 cyl) | "GM_7X" | not found | not found | none | All-Supported-Triggers |
| Ecotec LCV, LNF, LTG GDI | not set by the preset (default "60-2") | "Bosch Quick Start" | not found | `GM_LCV`, `GM_LNF`, `GM_LTG` (alphax buttons): offset 90, `camSyncOnSecondCrankRevolution` second [fw: config/engines/gm_sbc.cpp:146-250] | not found |
| GM/Daewoo F8CV | "GM 60-2-2-2" (2nd) | not found | not found | none | All-Supported-Triggers |

### Honda, Acura

| Engine | `trigger_type` | Cam `vvtMode1` | FO | Preset and offset | Wiki |
| --- | --- | --- | --- | --- | --- |
| OBD1 D/B distributor (24 cam teeth, 12 crank equivalent) | "12crank/24cam" | "Single Tooth" | not found | `HONDA_OBD1`, button "Honda OBD1": offset 80, 1.645 L, Single Coil [fw: config/engines/honda_obd1.cpp:9-31]. The wiki warns against a custom 24-tooth wheel | uaEFI-Honda-OBD1 |
| K20, K24 | "Honda K 12+1" | intake "Honda K Intake" (cannot sync), exhaust "Honda K Exhaust" | "1-3-4-2" | `HONDA_K`: sync cam "Exhaust First Bank", offset 303, `vvtOffsets1` -21, `vvtOffsets2` 183, 2.4 L. Built only for Proteus and Hellen Honda boards [fw: config/engines/honda_k_dbc.cpp:15-30; controllers/algo/engine_type_impl.cpp:176] | Hellen-125-Honda-K |
| CBR600 | "Honda CBR 600 Cam" | "Honda 600" | "1-3-4-2" | `HONDA_600`: offset 70 [fw: config/engines/honda_600.cpp:15-29] | not found |
| J30A2 | "HONDA J30A2" | not found | not found | none | All-Supported-Triggers |
| B, D, F, H series OBD2 | not found | not found | not found | `HONDA_OBD2A` (Proteus) sets nothing [fw: config/engines/honda_k_dbc.cpp:113] | Honda-Accord-1995, Honda-Prelude-1993 (pin lists) |

### Hyundai, Kia

| Engine | `trigger_type` | Cam | Preset and offset | Wiki |
| --- | --- | --- | --- | --- |
| Hyundai PB preset, 1.6 L | "60-2" | "Single Tooth" both cam slots | `HYUNDAI_PB`, button "Hyundai PB": offset 115, `vvtOffsets1` 227, `vvtOffsets2` 50 [fw: config/engines/hyundai.cpp:39-85]. Genesis Coupe 2.0: offset 360+115, `vvtOffsets1` -154, `vvtOffsets2` 335 [fw: config/engines/hyundai.cpp:278-285] | not found |

### Mazda (Miata)

| Engine and years | `trigger_type` | Cam `vvtMode1` | Preset and offset | Wiki |
| --- | --- | --- | --- | --- |
| NA6 1.6 (1989-93), NA8 1.8 (1994-97) | "Miata NA" (2nd): one decoder holds both crank and cam signals | none | FO "1-3-4-2". `MAZDA_MIATA_NA6`, `MAZDA_MIATA_NA94`, `MAZDA_MIATA_NA96`; button "Miata NA6" on uaefi. No offset set [fw: config/engines/mazda/mazda_miata_1_6.cpp:99-101, :269-295]. The 1.8 signals are called SGC and SGT, the 1.6 NE and G | Miata, Hellen64-Miata-NA6-94, Hellen-NA96, Mazda-Miata-1994 |
| NB1 1999-2000, NB2 2001-05 | "Miata NB" (the decoder is the NB2 crank, a symmetrical crank pattern) [fw: controllers/trigger/decoders/trigger_mazda.cpp:59-78] | "Miata NB2" | `MAZDA_MIATA_NB1`, `NB2` (Hellen NB boards): both share one common setup, `vvtOffsets1` 98, FO "1-3-4-2", Wasted Spark [fw: config/engines/mazda/mazda_miata_vvt.cpp:249-267, :458-485] | Mazda-Miata-1999, Mazda-Miata-2003-alt, Hellen-NB1, Hellen-NB2 |
| NB2 with a 36-1 wheel | "36-1" | "Miata NB2" | `MAZDA_MIATA_NB2_36`: offset 76 [fw: config/engines/mazda/mazda_miata_vvt.cpp:487-492] | not found |
| NC 2006+ | "36_2_2_2" | "Mazda L" | `MAZDA_MIATA_NC`, button "Miata NC" (super-uaefi): 2.0 L; the file says calibrate offset and `vvtOffsets1` on the engine [fw: config/engines/mazda/mazda_miata_nc.cpp:6-16] | Miata-NC |
| Skyactiv | not found | "Mazda Skyactiv" (intake and exhaust cam pattern) [fw: controllers/trigger/decoders/trigger_mazda.cpp:182] | none | not found |
| Protege, 323 | "Mazda SOHC 4", "Mazda DOHC 1+4" (2nd) | not found | none | All-Supported-Triggers |

### Mitsubishi

| Engine | `trigger_type` | Cam `vvtMode1` | Preset | Wiki |
| --- | --- | --- | --- | --- |
| 4G63 | "Mitsu 4G63 Crank" | "Mitsubishi 4G63" | none | All-Supported-Triggers |
| 4G18, 4G93 | "Miata NA" (wiki: "also used on some Mitsubishi") | none | none | All-Supported-Triggers |
| 4B11, 4G15, 4G69 | "36-2-1" | 4G69: "Mitsu 4G69" | none | All-Supported-Triggers |
| 3A92 1.2 L 3 cyl | "36-2-1-1" | "Mitsu 3A92" | `MITSUBISHI_3A92`: offset -360, `vvtOffsets1` 316, FO "1-2-3" [fw: config/engines/mitsubishi_3A92.cpp:4-13] | not found |
| 6G72, 6G75 V6 | wiki says "36-2-1-1" does not seem to work on the V6, and that the 6G72 cam goes with a special 3+0 symmetrical crank; which option that is: not found | "Mitsu 6G72", "Mitsu 6G75" | none | All-Supported-Triggers |

### Nissan

| Engine | `trigger_type` | Cam `vvtMode1` | Preset and offset | Wiki |
| --- | --- | --- | --- | --- |
| VQ35DE and other VQ | "Nissan VQ35" (crank, three groups) | "Nissan VQ" | `HELLEN_121_NISSAN_6_CYL`, `PROTEUS_NISSAN_VQ35`: FO "1-2-3-4-5-6", `vvtOffsets1` 157, `invertCamVVTSignal` set [fw: config/engines/nissan_vq.cpp:34-77] | Nissan-121-variations, Hellen-121-Nissan |
| VQ30 | "Nissan VQ30": the decoder is the CAM shape, not the crank [fw: controllers/trigger/decoders/trigger_nissan.cpp:171] | not found | none | All-Supported-Triggers |
| QR25, QR20 | "Nissan QR25" | "Nissan VQ" | `HELLEN_121_NISSAN_4_CYL`: `vvtOffsets1` 157, `invertCamVVTSignal` set [fw: config/engines/nissan_vq.cpp:16-31] | Nissan-121-variations |
| VK56DE | "Nissan VK56DE (36-1-1)" | "Nissan VK56DE PHASE" | none. The geometry came from one capture; physical TDC is unverified | Nissan-121-variations |
| MR18 | "Nissan MR18 Crank" | "Nissan MR18" | none | All-Supported-Triggers |
| HR12 | "Nissan HR" | "HR12DDR In" | none | All-Supported-Triggers |
| SR20VE (Primera) | "Nissan Primera"; the wiki says the 360-slot trigger is too weird, but the decoder exists | not found | none | All-Supported-Triggers |
| K11 | "Nissan K11" | not found | none | All-Supported-Triggers |
| SR20DET, RB25, VG30, KA24 | not found | not found | none | SUPERSEAL-adapters (RB25 76-pin) |

### Subaru

| Engine | `trigger_type` | Cam `vvtMode1` | FO | Preset and offset | Wiki |
| --- | --- | --- | --- | --- | --- |
| EJ18 (microRusEFI) | "Subaru 7 without 6" | not found | "1-3-2-4" | `MRE_SUBARU_EJ18`: Wasted Spark [fw: config/engines/subaru.cpp:23-40] | not found |
| EJ25 2011+, 2.5 | "36_2_2_2" | "Bosch Quick Start" (both slots) | "1-3-2-4" | `SUBARU_2011`, button "Subaru 2011" (proteus) [fw: config/engines/subaru.cpp:100-110] | SUPERSEAL-adapters |
| EG33, SVX | "Subaru SVX" (2nd) | cam "Subaru 3-1-2-1" is not set by the preset | "1-6-3-2-5-4" | `SUBARU_EG33`: offset 114 [fw: config/engines/subaru.cpp:51-69] | not found |
| EJ20 early Impreza, 7+6 wheels | "Subaru 7+6" (2nd), crank only "Subaru 6 tooth Crank" | "Subaru 3-1-2-1" | not found | none | Subaru-Impreza-1991-1996 |
| EZ30 | "EZ30" | not found | not found | none | All-Supported-Triggers |

### Toyota

| Engine | `trigger_type` | Cam `vvtMode1` | FO | Preset and offset | Wiki |
| --- | --- | --- | --- | --- | --- |
| 2JZ-GTE VVTi | "36-2" | "Toyota 3 Tooth Even/2JZ" (extra settings `camDecoder2jzPosition`, `camDecoder2jzPrecision`) | "1-5-3-6-2-4" | `TOYOTA_2JZ_GTE_VVTi`, button "Toyota 2JZ" on uaefi: offset 155, source comment "todo" [fw: config/engines/toyota_jz.cpp:59-72]. Conflict: the case is compiled only for Frankenso/Nucleo/simulator, so on a uaefi the button may fall to the "Unexpected engine type" error [fw: controllers/algo/engine_type_impl.cpp:427, :449-452]. Test it; do not trust it | All-Supported-Triggers |
| 2JZ with 12-tooth crank | "12crank/24cam" | "Single Tooth" (first half) | "1-5-3-6-2-4" | wiki says offset 65; conflicts with preset 155 | All-Supported-Triggers |
| 1NZ-FE | not set (default "60-2") | "4/1" | not found | `TOYOTA_1NZ_FE`: offset 230, `vvtOffsets1` 316 [fw: config/engines/toyota_1NZ_FE.cpp:3-8] | not found |
| UZ V8 | not found | "Toyota 3 Tooth UZ" | not found | none | All-Supported-Triggers |

### VAG, Mercedes, Suzuki, others

| Engine | `trigger_type` | Cam `vvtMode1` | Preset and offset | Wiki |
| --- | --- | --- | --- | --- |
| 1.8T (AGU, AWP, BEA) | "60-2" per the ABA preset; [assumed] confirm by counting teeth | wiki: "Bosch Quick Start" for the wheel with two wide and two small gaps, "Single Tooth" for a one-tooth cam | `VW_ABA` (Frankenso/Proteus/Nucleo builds): offset 93, 2.0 L, Single Coil [fw: config/engines/vw.cpp:18-47] | Hellen121VAG |
| 2.0 FSI/TFSI (BPY, Passat B6) | "60-2" | "Bosch Quick Start" | `PROTEUS_VW_B6`, `MRE_VW_B6`: offset 90, `vvtOffsets1` 180, `invertCamVVTSignal` set [fw: config/engines/vw_b6.cpp:17-49, :100]. Wiki pin table: VR crank, digital cam | VolkswagenPassatB6 |
| VAG i5 (2.5), VR6, V6, V8 | not set (default "60-2") | not found | `VAG_5_CYL`, button "VAG i5": FO "1-2-4-5-3", 2.5 L only [fw: config/engines/vw.cpp:60-65]. VR6 "1-5-3-6-2-4", V6 "1-4-3-6-2-5", V8 "1-5-4-8-6-3-7-2" | Hellen121VAG |
| Mercedes M111 | not set | "Single Tooth" | `MERCEDES_M111`: offset 109, source says use a timing light [fw: config/engines/m111.cpp:21-45]. Option "Mercedes Two Segment" also exists | Hellen-128-Mercedes (VR crank, Hall cam) |
| Suzuki G13B, G16B, K6A, 36-2-2 | "Suzuki G13B", "Suzuki G16B", "Suzuki K6A" (one VR pickup, 10 teeth, rising edges only), "36-2-2 Suzuki" (offset not established) [fw: controllers/trigger/decoders/trigger_suzuki.cpp:78-85] | not found | none | Suzuki-72-adapter |
| Daihatsu | "Daihatsu 3 cylinder", "Daihatsu 4 cylinder" | not found | none | All-Supported-Triggers |
| Maverick X3 3 cyl | "36-2" | "Single Tooth" | `MAVERICK_X3`: `vvtOffsets1` 116, FO "1-2-3" [fw: config/engines/canam.cpp:14-29] | not found |
| Harley | "32-2" | "Sync by MAP" | `HARLEY`: 2 cyl, FO "1-2" [fw: config/engines/harley.cpp:7-51] | not found |
| Rotary (13B) | "36_2_2_2", `twoStroke` set (test preset only) | not found | `TEST_ROTARY` [fw: config/engines/custom_engine.cpp:426-431] | Mazda-RX8-2004 |
| Other single options | "Rover K", "Skoda Favorit", "FiatIAQ_P8", "60-2-2 F3R" (Renault F), "Kawa KX450F", "Benelli Tre", "Arctic Cat", "Viper" | | none | All-Supported-Triggers |

## 2. Engines not in the table

LS 58x, Coyote crank, Barra crank, N54, SR20DET, RB, VG30, 1JZ, 2ZZ, EJ257, B18/B16, K-swap sensors: no matching option
text. Do this, in order:

1. Ask for the crank tooth count and gap layout from a service manual or a photo of the wheel.
2. Count teeth by capture ([wiki: Unknown-Trigger], [trigger.md](trigger.md)): run the tooth or composite logger while
   cranking, then count rising edges between two long gaps. Teeth = edges + missing teeth.
3. Compute the gap ratio at the long gap (long interval divided by the previous one). A single skipped tooth gives about 2,
   two skipped gives about 3 (60-2 window 2.25-3.75, 36-1 window 1.5-2.5) [fw: controllers/trigger/decoders/trigger_universal.cpp:58].
4. Pick an option from section 3. If the shape has two or more different gaps (such as 36-2-2-2), search the table above
   for a matching name before building a custom one.
5. Last resort is a custom pattern, which needs a firmware change [wiki: Unknown-Trigger]. Gap override only widens the
   ratio windows; it does not change the tooth angles [wiki: Trigger-Configuration-Guide].

## 3. Universal options and when each applies

| Option text | Use when | Notes |
| --- | --- | --- |
| "custom toothed wheel" | Evenly spaced teeth with a count and a missing-tooth count you can enter: `trigger_customTotalToothCount` (1-300), `trigger_customSkippedToothCount` (0-300) | Wheel on cam or crank: `skippedWheelOnCam`. With 0 skipped there is no sync gap: only distributor use [fw: controllers/trigger/decoders/trigger_universal.cpp:64] |
| "60-2", "36-1", "36-2", "32-2" | The wheel is exactly that | "36-2" has its own tolerant gap window [fw: controllers/trigger/decoders/trigger_structure.cpp:704-707] |
| "60-2 Wrong Polarity" | A 60-2 wired the other way | Prefer to swap wires or set `invertPrimaryTriggerSignal` [wiki: Trigger-Configuration-Guide] |
| "Single Tooth", "Half Moon" | One tooth per cycle (cam or distributor). "Half Moon" uses both edges to align phase and needs equal open and closed sections; "Single Tooth" uses rising edges only [fw: controllers/trigger/decoders/trigger_structure.cpp:656-666] | Used for cam-phase inputs through `vvtMode1` "Single Tooth" |
| "1+1" | One crank tooth and one cam tooth, two inputs | Needs the secondary channel |
| "3-0", "6-0", "12crank/24cam" | Crank wheels with N equal teeth and no gap; phase needs a cam input | Honda OBD1 uses "12crank/24cam" |
| "3-1 skipped" | A cam-speed pattern with one skipped tooth | Needs the secondary channel [ini: triggerConfiguration] |

Edge and polarity: set `invertPrimaryTriggerSignal` for the edge you want and check the missing tooth shape in the
log. On MAX992x VR inputs, only the rising edge works [wiki: Trigger-Configuration-Guide].

## 4. When the year or variant is ambiguous

Ask these questions and confirm with a tooth log before saving a trigger:

- Miata: NA (1.6 or 1.8) uses "Miata NA", needs two inputs, no cam option. NB1 and NB2 use "Miata NB" plus cam "Miata NB2". The
  firmware offers one setup for both; whether the NB1 cam differs electrically from the NB2: not found. NC is "36_2_2_2" plus "Mazda L".
  NB2 with an aftermarket 36-1 wheel has its own preset.
- Check cylinder count, crank wheel tooth count, and whether the cam sensor sees one tooth or a pattern, before choosing
  between a "crank-only" and a "crank plus cam" option (Subaru 7+6 vs "Subaru 6 tooth Crank", Neon crank vs cam).
- Two market variants of one engine (for example K24 vs K20) can differ in cam wheels: confirm the cam shape in a composite log.
- If the vendor ECU is a different generation of a family (Hellen 121 Nissan covers 2000s to 2010s), read the pin variation
  table before copying a preset [wiki: Nissan-121-variations].
- Check which boards the preset is built for: a preset exists only in the firmware builds named in
  [fw: controllers/algo/engine_type_impl.cpp:72-452]. On other boards the Base Tunes button can fail.

## 5. Presets: what they set and what you must re-enter

Base Tunes dialog: menu "Controller" then "Base Tunes" [ini: engineTypeDialog]. It sends a command and the page says to reconnect to read the new values
[ini: engineTypeDialog]. The buttons present depend on the board's .ini:

| Board .ini | Buttons |
| --- | --- |
| uaefi, uaefi_pro | Honda OBD1, Miata NA6, Toyota 2JZ, VAG i5, Small Block Chevy, GM LS gen4, Fuel Bench, Stepper IAC |
| super-uaefi | BMW N52, Honda OBD1, Miata NA6, Miata NC, VAG i5, Small Block Chevy, GM LS gen3, GM LS gen4 |
| uaefi121 | Small Block Chevy, GM LS gen4, VAG i5 |
| proteus | Small Block Chevy, Hyundai PB, Subaru 2011, Fuel Bench |
| alphax-8chan | GM LCV 2.5NA, GM LNF 2.0T, GM LTG 2.0T, Small Block Chevy, GM Gen4 SBC, GM Gen5 SBC |
| alphax-4k-gdi | Hyundai PB, GM LCV, GM LNF, GM LTG, Ecoboost 2.0T |
| mre | microRusEFI M111 |

Other presets (Hellen NA/NB/Honda K/Nissan/Mercedes, `engineType` set in the .msq) apply through the same `engineType` list [ini: engineType].
The button command numbers are the engine type numbers [ini: cmd_set_engine_type_miata_na6].

| What presets typically set | Verify or re-enter |
| --- | --- |
| Trigger type, cam mode and offsets (sometimes not the trigger) | Always check `trigger_type`, `vvtMode1`, `globalTriggerAngleOffset`, `vvtOffsets1` against the car |
| `cylindersCount`, `firingOrder`, `displacement`, `ignitionMode`, `injectionMode` | Match the engine; check wasted spark vs coils against hardware |
| `injector_flow`, MAP type (`map_sensor_type`), CLT/IAT sensor curves, TPS range | Re-enter from your parts. Examples: Honda OBD1 flow 248 [fw: config/engines/honda_obd1.cpp:22-34]; Miata NA94 flow 254, NA96 265 [fw: config/engines/mazda/mazda_miata_1_6.cpp:269-280] |
| Fuel, ignition and idle tables, rev limit | Treat as another car's guess. Miata and Honda OBD1 ship 16x16 canned tables; most others only fill defaults |
| Pin assignments for the board it was written for | Check each pin against your harness; a preset for one board can carry pins for another |
| ETB, fan, gear and cranking values | Re-enter: they come from the donor car |

Rules:
1. Presets change many settings at once. Save the current tune first, then burn the preset, reconnect, and compare.
2. A preset is a starting point for that exact engine and board. It does not replace the checks in
   [base-map.md](base-map.md) and [tuning-workflow.md](tuning-workflow.md).
3. "Reset firmware settings" (`cmd_set_engine_type_default`) wipes the tune back to defaults [ini: cmd_set_engine_type_default].

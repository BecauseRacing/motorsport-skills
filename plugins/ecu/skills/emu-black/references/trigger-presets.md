# EMU Black: trigger wizard presets and base map observations
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Trigger wizard and the 11 preset files
- Base map observations
- V2 and Classic differences
- Flaws to look for

Decoder semantics, settings and the timing-light procedure are in [trigger.md](trigger.md), [trigger-tools.md](trigger-tools.md).

## Trigger wizard and the 11 preset files
`Ignition/Trigger wizard` is a wizard window (`eTriggerWizard`) that configures trigger, firing order, coil assignment and injectors for known engines
[menu: Ignition; help: Ignition#Triggerwizard]. Presets are `XML/triggers/*.xml`: 11 files, each a `<project version="1.0">` holding variables and
tables [client: XML/triggers]. 2JZ VVTi was added to the wizard in 3.061 and E46 M54B30 coil assignment was fixed in 3.061 [pdf: changelog3 p1]. Files hold no `primTrigLevelSync`, `lockIgnition`, `disableFuelDelivery` or `scopeTakeSkippedEdges`; whether the wizard leaves existing values for variables a file omits is not documented. Every file repeats `ignCAMToothMax` and `primTrigInputDelay`
(duplicate rows). Notes: `2JZ VVTI.xml` has no sensitivity tables and no `vvtCam2TriggerOffset`; `MINI COOPER R50 R53.xml` has no CAM 2 entries and no `cam2Sensitivity`.
All files: `sparkDistribution` Coils, `ignSyncCrankWithCam` 0, window 0..60, `disableCamSyncOver` 20000, `fireInjectorTwicePerCycle` 0, `nissanCamSyncWindowWidth` 4,
`injCyl1..n` = injector 1..n [client: XML/triggers]. Preset values (F = Falling, R = Rising, gap = Cranking gap detection scale):

| Preset file | prim. type (value) | edge | teeth | first | angle | gap | CAM1 pattern (value) | CAM1 edge | CAM2 pattern | CAM2 edge | CAM2 range | inv |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2JZ VVTI | Toothed wheel with 2 missing teeth (0) | R | 36 | 9 | 63 | 100 | 2JZ VVTi (8) | F | Do not use | F | - | 0 |
| BMW E36 M52B20 | Toothed wheel with 2 missing teeth (0) | F | 60 | 47 | 43 | 100 | 1 tooth (1) | R | Do not use | F | - | 0 |
| BMW E46 N42B18 | Toothed wheel with 2 missing teeth (0) | F | 60 | 11 | 48 | 100 | Shorter than factor (5) | R | Primary teeth window | F | 70-83 | 1 |
| BWM E46 M54B30 | Toothed wheel with 2 missing teeth (0) | F | 60 | 45 | 54 | 100 | 1 tooth (1) | F | Primary teeth window | F | 66-88 | 1 |
| FORD FOCUS MK2 ST225 B5254 | Toothed wheel with 2 missing teeth (0) | R | 60 | 4 | 59 | 100 | Shorter than factor (5) | R | Primary teeth window | R | 40-47 | 1 |
| LEXUS IS200 1G-FE | Toothed wheel with 2 missing teeth (0) | F | 36 | 9 | 65 | 100 | 2JZ VVTi (8) | F | Do not use | F | - | 0 |
| LOTUS ELISE CUP 2ZR-FE | Toothed wheel with 2 missing teeth (0) | F | 36 | 14 | 73 | 100 | N-1 (2) | F | Primary teeth window | F | 2-12 | 0 |
| MAZDA MX-5 NC | Subaru 36-2-2-2 (EJ/EZ) (9) | F | 12 | 5 | 40 | 100 | Longer than factor (4) | F | Do not use | F | - | 0 |
| MINI COOPER R50 R53 | Toothed wheel with 2 missing teeth (0) | F | 60 | 34 | 60 | 100 | 1 tooth (1) | F | - | - | - | 0 |
| NISSAN VQ35 | Nissan 350Z (VQ35) (19) | F | 12 | 9 | 55 | 100 | Factors sequence (22) | F | Primary teeth window | F | 14-17 | 1 |
| VW R32 BUB BFH | Toothed wheel with 2 missing teeth (0) | F | 60 | 4 | 56 | 80 | N+1 (3) | R | Primary teeth window | R | 34-47 | 1 |

Sensors per preset (adaptive Low 0 / High 1; PU = pullup, PD = pulldown; filter text from `ignInputFilter`):

| Preset file | prim.: sensor / adaptive / pull / filter | CAM1: sensor / pull / filter | CAM2: sensor / pull / filter |
|---|---|---|---|
| 2JZ VVTI | VR / Low / None / Low | VR / None / Low | VR / None / None |
| BMW E36 M52B20 | Hall / Low / PU 4K7 / Low | Hall / PU 820R / None | VR / None / None |
| BMW E46 N42B18 | Hall / Low / PU 4K7 / Low | Hall / PU 4K7 / Low | Hall / PU 4K7 / Low |
| BWM E46 M54B30 | Hall / Low / PU 1K / Low | Hall / PU 4K7 / Low | Hall / PU 4K7 / Low |
| FORD FOCUS MK2 ST225 B5254 | VR / Low / PD 4K7 / Low | Hall / PU 4K7 / Low | Hall / PU 4K7 / None |
| LEXUS IS200 1G-FE | VR / Low / None / Medium | VR / PD 4K7 / Low | VR / None / None |
| LOTUS ELISE CUP 2ZR-FE | VR / Low / None / Medium | Hall / PU 820R / Low | Hall / PU 820R / None |
| MAZDA MX-5 NC | Hall / Low / PU 4K7 / Low | Hall / PU 4K7 / Low | VR / None / None |
| MINI COOPER R50 R53 | Hall / Low / PU 1K / Low | Hall / PU 1K / Low | not in file |
| NISSAN VQ35 | Hall / Low / PU 4K7 / None | Hall / PU 4K7 / None | Hall / PU 4K7 / None |
| VW R32 BUB BFH | VR / High / None / Low | Hall / PU 4K7 / None | Hall / PU 4K7 / None |

Outputs and cam extras per preset (`injAngleCtrl`: Start at ignition event 0, End of injection (table) 1, Start of injection (table) 2; coils type `coilsType`:
Coils with built in amplifier 0, Coils without amplifier 1; mode `ignOutputsMode`: Sequential 0, Wasted spark 1, Wasted spark only during cranking 2;
vvt offs = `vvtCam1TriggerOffset` / `vvtCam2TriggerOffset`; long/short = `camLongerFactor` / `camShorterFactor` raw/128):

| Preset file | cyl | firing order | coils type | mode | ignCyl1..n (IGN out) | inj angle ctrl | vvt offs 1/2 | long/short |
|---|---|---|---|---|---|---|---|---|
| 2JZ VVTI | 6 | 1-5-3-6-2-4 | built-in amp | Sequential | 1,2,3,4,5,6 | end (table) | 414/- | 1.5/0.5 |
| BMW E36 M52B20 | 6 | 1-5-3-6-2-4 | no amp | wasted, cranking only | 1,2,3,4,5,6 | end (table) | 0/0 | 1.5/0.5 |
| BMW E46 N42B18 | 4 | 1-3-4-2 | no amp | wasted, cranking only | 1,2,3,4 | end (table) | 409/315 | 1.5/0.547 |
| BWM E46 M54B30 | 6 | 1-5-3-6-2-4 | no amp | wasted, cranking only | 1,2,3,4,5,6 | end (table) | 278/136 | 1.5/0.5 |
| FORD FOCUS MK2 ST225 B5254 | 5 | 1-2-4-5-3 | built-in amp | Sequential | 1,2,3,4,5 | end (table) | 370/89 | 1.5/0.5 |
| LEXUS IS200 1G-FE | 6 | 1-5-3-6-2-4 | built-in amp | Sequential | 1,2,3,4,5,6 | end (table) | 406/0 | 1.5/0.5 |
| LOTUS ELISE CUP 2ZR-FE | 4 | 1-3-4-2 | built-in amp | wasted, cranking only | 1,2,3,4 | end (table) | 413/531 | 1.5/0.5 |
| MAZDA MX-5 NC | 4 | 1-3-4-2 | built-in amp | Sequential | 1,2,3,4 | start at ign | 517/0 | 2.203/0.5 |
| MINI COOPER R50 R53 | 4 | 1-3-4-2 | no amp | wasted, cranking only | 1,2,2,1 | end (table) | -/- | 1.5/0.5 |
| NISSAN VQ35 | 6 | 1-2-3-4-5-6 | built-in amp | Sequential | 1,2,3,4,5,6 | end (table) | 409/315 | 1.5/0.547 |
| VW R32 BUB BFH | 6 | 1-5-3-6-2-4 | built-in amp | wasted, cranking only | 1,2,3,4,5,6 | end (table) | 447/141 | 2.297/1 |

Observations: the VQ35 and E46 N42B18 presets carry identical factor-shorter (0.547) and cam offsets 409/315 and identical sensitivity tables
(`2A 2C 2F 3B 44 4A 4F 53 54 5A 5D 63` = 0.82 V to 1.94 V); the Focus preset sensitivity is `1C 22 27 2B 3C 43 49 4E 51 53 57 57` = 0.55 V to 1.71 V; all others carry the default curve.
The MINI R50/R53 preset assigns 4 cylinders to outputs 1,2,2,1 (two coil outputs, wasted spark) and sets Input delay 50 us, the only non-zero value. VW R32 BUB BFH has the only
Cranking gap scale below 100 (80), and equals the shipped BUB base map on every value the file holds (the map additionally has `primTrigLevelSync` = low level) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
Dwell per preset (the file also sets `dwellTime`, 12 cells over battery voltage 6.0..17.0 V in 1 V steps, M54B30 last bin 18.0 V; value = raw/20 ms) [def: dwellTime, vbattVBins]:

| Preset | dwell ms at 6, 7, 8 ... 17 V |
|---|---|
| 2JZ VVTI | 6.45 5 4.05 3.45 3.1 3 3 3 3 3 3 3 |
| BMW E36 M52B20 | 7 6.25 5.5 5 4.5 4.15 4.05 3.9 3.8 3.45 3.1 2.75 |
| BMW E46 N42B18 | 12.5 9.5 7.25 5.6 4.6 3.9 3.3 2.9 2.6 2.4 2.1 1.9 |
| BWM E46 M54B30 | 12.5 10.7 8.9 6.95 5 4.4 3.75 3.4 3 2.75 2.5 2 |
| FORD FOCUS MK2 ST225 B5254 | 7.2 5.75 4.3 3.95 3.6 3.25 2.9 2.7 2.5 2.35 2.2 2.05 |
| LEXUS IS200 1G-FE | 11.75 8.3 5.85 4.8 3.9 3.25 2.8 2.4 2.05 1.9 1.7 1.6 |
| LOTUS ELISE CUP 2ZR-FE | 12.5 9.05 6.6 5.8 5.15 4.45 3.95 3.7 3.55 3.35 3.15 3.05 |
| MAZDA MX-5 NC | 12.5 9.05 6.6 5.1 4.05 3.5 3 2.65 2.4 2.15 1.95 1.75 |
| MINI COOPER R50 R53 | 10.75 8.55 6.35 5.4 4.45 3.75 3.3 3 2.65 2.25 2.1 1.9 |
| NISSAN VQ35 | 8 6.7 5.7 5.15 4.6 4.2 3.8 3.65 3.5 3.35 3.2 3 |
| VW R32 BUB BFH | 11.25 7.8 5.35 4.3 3.25 3 2.5 2.15 1.8 1.35 1.15 0.95 |

## Base map observations
Only one V3 base map is readable: the shipped Audi A3 R32 BUB map (3.057). The 3.047 copy and the two web maps (Focus ST225 3.066, Lexus IS200 3.069) are encrypted
and were not opened [maps: AUDIA3_R32_BUB_FW_3_057_V1; client: Base maps]. Readable V2 and Classic maps, resolved with the definition of the project's own version (V2 maps 2.035 to 2.153, Classic 1.062 to 1.183):

| Map | Engine, cyl | Primary type | Teeth | First | Angle | CAM 1 / CAM 2 |
|---|---|---|---|---|---|---|
| AUDIA3_R32_BUB_FW_3_057_V1 (V3) | Audi A3 R32 BUB, 6 | 2 missing teeth, falling | 60 | 4 | 56 | N+1 rising / Primary teeth window rising 34-47; level sync low; gap 80; invert phase 1 |
| Ford_Focus_ST_RS_Mk2_B5254T (V2 2.056) | 5 | 2 missing, rising | 60 | 8 | 98 | N+1 rising / Prim Trig tooth range 38-52 |
| GM_LS3_idle_only (V2 2.075) | 8 | 2 missing, falling | 60 | 4 | 52 | N+1 rising / not used |
| Honda_Civic_K20A2 (V2 2.100) | 4 | additional tooth, falling | 12 | 8 | 70 | N+1 falling / Multitooth 2-8; gap 80 |
| Opel_Astra_OPC_Z20LEH (V2 2.056) | 4 | 2 missing, falling | 60 | 9 | 57 | not used |
| Subaru_Impreza_STI_EJ20_(4_triggers) (V2 2.035) | 4 | Subaru 36-2-2-2, falling | 12 | 4 | 70 | Subaru EJ20 vvt 3 cam sensors rising / Prim Trig tooth range 3-9 |
| Toyota_Supra_Mk4_2JZ-GTE (V2 2.081) | 6 | Multitooth, falling | 12 | 2 | 66 | 1 tooth falling / not used |
| bub_pnp_2153_pattern_fuel_cut (V2 2.153) | BUB plug-in, 6 | 2 missing, falling | 60 | 4 | 56 | VW R32 4 teeth rising / tooth range 14-34 |
| MiniR53_PNP_ECU (V2 2.116) | 4 | 2 missing, falling | 60 | 4 | 60 | 1 tooth falling / not used |
| Classic: Audi S2 AAN_ABY | 5 | Audi trigger 135 teeth | 45 | 0 | 70 | Audi trigger / Audi trigger |
| Classic: Nissan S14 SR20DET (EU) | 4 | Nissan trigger | 60 | 8 | 45 | Nissan trigger / not used |
| Classic: Subaru Impreza WRX EJ20 (1997-1999) | 4 | Subaru 6 teeth | 2 | 0 | 65 | Subaru 7 teets / not used |
| Classic: Mitsubishi Lancer Evo X 4B11 | 4 | Lancer EVO X | 12 | 7 | 57 | 1 tooth / Prim Trig tooth range |

[maps: AUDIA3_R32_BUB_FW_3_057_V1, Ford_Focus_ST_RS_Mk2_B5254T, GM_LS3_idle_only, Honda_Civic_K20A2, Opel_Astra_OPC_Z20LEH, Subaru_Impreza_STI_EJ20_(4_triggers), Toyota_Supra_Mk4_2JZ-GTE,
bub_pnp_2153_pattern_fuel_cut, MiniR53_PNP_ECU, Audi S2 AAN_ABY idle only, Nissan S14 SR20DET (EU), Subaru Impreza WRX EJ20 (1997–1999), Mitsubishi Lancer Evo X 4B11 idle only].
These show what shipped for one car, not a recommendation. Patterns they confirm: converted types store the converted tooth count in Num teeth (Subaru 36-2-2-2 stores 12,
Subaru 6 teeth stores 2, Nissan stores 60, Audi 135 stores 45 in Classic while the V3 help says 60 pulses per rev); the same R32 engine has First tooth 4 and Angle 56 in V2 and V3, but CAM 2 range 14-34 with falling edge in V2 against 34-47 rising in V3,
so cam tooth ranges must be re-read after a version change (the CAM 1 decoder also differs: VW R32 4 teeth in V2, N+1 in V3). Both have gap 80.

## V2 and Classic differences
- No Trigger wizard in V2 or Classic, so no preset files. V2 wizards: CLT, IAT, Sensor, Injectors, Coils dwell, DBW; Classic has the same
  without Sensor wizard [menu2: Ignition; menu1: Ignition].
- A preset file cannot be applied to a V2 or Classic project: variable names and lists differ (see [trigger.md](trigger.md)); `firingOrder1..8` and `ignInvertPhase`
  do not exist in V2 (checked: no such symbols in version2_175.xml).
- V2 and Classic trigger values in the map table above are resolved with the definition of the project's own version; maps with version `0.000` were skipped because
  their list numbers could not be resolved [maps: Audi RS4 ASJ idle only].

## Flaws to look for
- A project whose trigger values equal a preset but whose `primTrigLevelSync`, `lockIgnition` or `disableFuelDelivery` differ from what the work intended: presets do not set them [client: XML/triggers].
- Preset applied to a different engine variant: First trigger tooth and Trigger angle are per engine and per crank wheel; always re-verify with a timing light [pdf: howto-trigger p2-p9].
- Copying V2 cam tooth ranges or CAM 2 edge into V3 (R32 example 14-34 falling against 34-47 rising) [maps: bub_pnp_2153_pattern_fuel_cut, AUDIA3_R32_BUB_FW_3_057_V1].
- Wasted spark outputs shared by two cylinders (Mini preset 1,2,2,1) in a project meant to run sequential [client: XML/triggers/MINI COOPER R50 R53.xml].

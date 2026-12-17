# MaxxECU: engines and starting points, makes N to Z

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Makes N to Z
- 2. Trigger page key

Makes A to M, the base map folders, the change checklist and engines not in the tables are in [engines.md](engines.md). Choosing a trigger by pattern is in [trigger.md](trigger.md). Table columns and marker conventions are in section 3 of [engines.md](engines.md).

## 1. Makes N to Z

### Nissan

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Nissan CA18DETT (444cc petrol)` | Engine | `nissan_cas` | `wirings-pluginecu-nissan_s13_ca18` | 4 cyl. Decoder 34 (Nissan CAS, inferred); stored 60-2 = default, idle. CAS engine; same CA18DETT as the S13 plugin. |
| `Nissan Patrol 4.8l auto (2001-2016) - MaxxECU SPORT` | Engine | `nissan_cas` | none | 6 cyl. Decoder 34 (Nissan CAS, inferred); stored 60-2 = default, idle. Patrol 4.8. |
| `Nissan Patrol 4.8l auto-man (2017-2019) - MaxxECU SPORT` | Engine | `nissan_cas` | none | 6 cyl. Decoder 34 (Nissan CAS, inferred); stored 60-2 = default, idle. Patrol 4.8 auto. |
| `Nissan Patrol 4.8l man (2001-2016) - MaxxECU SPORT` | Engine | `nissan_cas` | none | 6 cyl. Decoder 34 (Nissan CAS, inferred); stored 36-1, role unknown. Patrol 4.8 manual. |
| `Nissan R35 base start` | Engine | `nissan-vq35de`, `nissan_vr38dett_cam` | none | 6 cyl. Decoder 41 (Nissan VQ35DE); stored 12-2, role unknown. R35 base; VR38DETT wheel. |
| `Nissan RB25 (850cc E85)` | Engine | `nissan_cas` | none | 6 cyl. Decoder 18 (Nissan CAS, inferred); stored 36-1, role unknown. |
| `Nissan RB26 (1680cc E85)` | Engine | `missing_tooth`, `nissan_cas` | none | 6 cyl. Missingtooth 36-1. |
| `Nissan RB26 ITB (720cc petrol)` | Engine | `nissan_cas` | none | 6 cyl. Decoder 34 (Nissan CAS, inferred); stored 36-1, role unknown. |
| `Nissan SR20 (750cc petrol)` | Engine | `nissan_cas` | none | 4 cyl. Decoder 34 (Nissan CAS, inferred); stored 60-2 = default, idle. SR20; CAS. |
| `Nissan VQ35DE VVTI` | Engine | `nissan-vq35de` | none | 6 cyl. Decoder 41 (Nissan VQ35DE); stored 60-2 = default, idle. |
| `Nissan S13 (CA18DETT) - MaxxECU STREET-RACE Plugin (908,1923)` | Plugin | `nissan_cas` | `wirings-pluginecu-nissan_s13_ca18` | 4 cyl. Decoder 18 (Nissan CAS, inferred); stored 60-2 = default, idle. |
| `Nissan S14 (SR20) 76-pin - MaxxECU STREET-RACE (1475)` | Plugin | `nissan_cas` | `wirings-pluginecu-nissan_s14_sr20_76_pin` | 4 cyl. Decoder 34 (Nissan CAS, inferred); stored 36-1, role unknown. |
| `Nissan S14A S15 (SR20) 64-pin - MaxxECU STREET-RACE Plugin (1854,1855)` | Plugin | `nissan_cas` | `wirings-pluginecu-nissan_s14a_s15_sr20_64-pin` | 4 cyl. Decoder 34 (Nissan CAS, inferred); stored 60-2 = default, idle. |
| `Nissan Skyline R32_33 - MaxxECU STREET-RACE Plugin (1850,1918,1853)` | Plugin | `nissan_cas` | `wirings-pluginecu-nissan_skyline_r32_33` | 6 cyl. Decoder 34 (Nissan CAS, inferred); stored 36-1, role unknown. R32/R33 RB25/RB26. |
| `Nissan Skyline R34 GT-R (RB26) - MaxxECU RACE Plugin (1054)` | Plugin | `nissan_cas` | `wirings-pluginecu-nissan_skyline_r34_gtr_rb26` | 6 cyl. Decoder 34 (Nissan CAS, inferred); stored 36-1, role unknown. |
| `Nissan S13 (CA18DETT) - MaxxECU V1 Plugin` | PluginV1 | `nissan_cas` | `wirings-pluginecu-nissan_s13_ca18` | 4 cyl. Decoder 18 (Nissan CAS, inferred); stored 60-2 = default, idle. |
| `Nissan S14 (SR20) - 76-pin - MaxxECU V1 Plugin` | PluginV1 | `nissan_cas` | `wirings-pluginecu-nissan_s14_sr20_76_pin` | 4 cyl. Decoder 34 (Nissan CAS, inferred); stored 36-1, role unknown. |
| `Nissan S14A S15 (SR20) - 64-pin - MaxxECU V1 Plugin` | PluginV1 | `nissan_cas` | `wirings-pluginecu-nissan_s14a_s15_sr20_64-pin` | 4 cyl. Decoder 34 (Nissan CAS, inferred); stored 60-2 = default, idle. |
| `Nissan S14A S15 JDM (SR20) - 64-pin - MaxxECU V1 Plugin` | PluginV1 | `nissan_cas` | `wirings-pluginecu-nissan_s14a_s15_sr20_64-pin` | 4 cyl. Decoder 34 (Nissan CAS, inferred); stored 60-2 = default, idle. |
| `Nissan Skyline R32 GT-R (RB26) - MaxxECU V1` | PluginV1 | `nissan_cas` | `wirings-pluginecu-nissan_skyline_r32_33` | 6 cyl. Decoder 18 (Nissan CAS, inferred); stored 36-1, role unknown. |
| `Nissan Skyline R32 GTS-T (RB25) - MaxxECU V1 Plugin` | PluginV1 | `nissan_cas` | `wirings-pluginecu-nissan_skyline_r32_33` | 6 cyl. Decoder 18 (Nissan CAS, inferred); stored 36-1, role unknown. |
| `Nissan Skyline R33 GT-R (RB26) - MaxxECU V1 Plugin` | PluginV1 | `nissan_cas` | `wirings-pluginecu-nissan_skyline_r32_33` | 6 cyl. Decoder 18 (Nissan CAS, inferred); stored 36-1, role unknown. |
| `Nissan Skyline R33 GTS-T - MaxxECU V1 Plugin` | PluginV1 | `nissan_cas` | `wirings-pluginecu-nissan_skyline_r32_33` | 6 cyl. Decoder 18 (Nissan CAS, inferred); stored 36-1, role unknown. |
| `Nissan Skyline R34 GT-R (RB26) - MaxxECU V1 Plugin` | PluginV1 | `nissan_cas` | `wirings-pluginecu-nissan_skyline_r34_gtr_rb26` | 6 cyl. Decoder 34 (Nissan CAS, inferred); stored 36-1, role unknown. |

### Opel

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Opel 2.0 C20LET (1000cc E85)` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 60-2. |

### Porsche

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Porsche 996 Turbo ME 7.8 - MaxxECU PRO Plugin (1658)` | Plugin | `missing_tooth`, `trigger_system` | `wirings-pluginecu-porsche_996_2001` | 6 cyl. Missingtooth 60-2. 996 turbo; cam is in the index only. |

### Rover

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Rover 620T (wasted spark)` | Engine | `rover_620` | none | 4 cyl. Decoder 73 (Rover 620); stored 36-2, role unknown. |

### Saab

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `SAAB B204 Turbo (1300cc E85)` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 60-2. |

### Subaru

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Subaru 2.5 EJ207 with 2.0 vvt heads` | Engine | `subaru_2_teeth_cam` | none | 4 cyl. Decoder 25; stored 60-2 = default, idle. Decoder 25 is also on the EJ25 VVT and Toyota K3 maps, so it is not shown to be an EJ207 decoder. Page: 36-2-2-2 crank, 2-pulse cam [help: trigger_system-subaru_2_teeth_cam]. |
| `Subaru EJ20 (early, 1000cc petrol)` | Engine | `subaru_ej20_7_tooth` | none | 4 cyl. Decoder 23 (Subaru EJ20 early, inferred); stored 60-2 = default, idle. Home id 148, as the EJ25. Index: 6 crank + 7 cam teeth [help: trigger_system]. |
| `Subaru EJ25 VVT` | Engine | `subaru_ej25_early_6_on_crank_1_on_cam` | none | 4 cyl. Decoder 25; stored 15-2, role unknown. Home id 148, as the EJ20. Page: early EJ25, 6 crank + 1 cam; decoder 25 is shared with the EJ207 and K3 maps, so it is not shown to be the page's. |

### Suzuki

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Suzuki GSX-R 1100 GSF1200 (550cc Petrol)` | Engine | `suzuki_gsx_digital_sensor` | none | 4 cyl. Decoder 29 (Suzuki GSX digital sensor, inferred); stored 4-2, role unknown. GSX-R 1100, 4 teeth; digital sensor. |
| `Suzuki M15A VVT basetune` | Engine | `suzuki_swift_m15a` | none | 4 cyl. Decoder 59 (Suzuki Swift M15A); stored 36-2, role unknown. M15A VVT base. |
| `Suzuki Swift 1.6 VVT` | Engine | `suzuki_swift_m15a` | none | 4 cyl. Decoder 59 (Suzuki Swift M15A); stored 60-2 = default, idle. |

### Toyota

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `TOYOTA 2ZZGE VVTli` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 36-2. 2ZZ-GE. |
| `Toyota 1FZ-FE` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 36-2. |
| `Toyota 1GR-FE (VVTi) OEM engine` | Engine | `missing_tooth`, `toyota_1gr_fe_3ur_fe` | none | 6 cyl. Missingtooth 36-2. 1GR-FE; cam 2 needs 2.2k pull-up. |
| `Toyota 1JZ (1200cc E75)` | Engine | `multitooth_plus_home` | none | 6 cyl. Multitooth + Home, 12 teeth. |
| `Toyota 1NZ-FE NA (OEM injectors)` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 36-2. |
| `Toyota 1NZ-FE compressor (270cc injectors)` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 36-2. |
| `Toyota 1UZ Turbo (1000cc E85)` | Engine | `multitooth_plus_home` | none | 8 cyl. Multitooth + Home, 12 teeth. |
| `Toyota 2JZ (1000cc E85) A340E auto trans - MaxxECU PRO` | Engine | `multitooth_plus_home` | `wirings-terminated_engine_harness-toyota_2jz` | 6 cyl. Multitooth + Home, 12 teeth. |
| `Toyota 2JZ (600cc petrol)` | Engine | `multitooth_plus_home` | `wirings-terminated_engine_harness-toyota_2jz` | 6 cyl. Multitooth + Home, 12 teeth. |
| `Toyota 2JZ (VVTi, 1600cc E85)` | Engine | `missing_tooth`, `trigger_system` | `wirings-terminated_engine_harness-toyota_2jz` | 6 cyl. Missingtooth 36-2. 2JZ VVTi; cam 3-tooth in index only. |
| `Toyota 2ZZ` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 36-2. |
| `Toyota 4E-FE` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 36-2. |
| `Toyota 7MGTE (1300cc E85)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 36-1. |
| `Toyota K3 NA (175cc petrol)` | Engine | none matched | none | 4 cyl. Decoder 25; stored 60-2 = default, idle. Same decoder 25 as the EJ207 and EJ25 maps. |
| `Toyota MR2 3SGTE (900cc E85)` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 36-1. |
| `Toyota Yaris 1.5L 1NZ-FE (270cc BP95) MaxxECU MINI` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 36-2. 1NZ-FE in Yaris. |
| `Toyota Yaris 2NRFE (DBW, VVTi)` | Engine | `missing_tooth`, `toyota_2nr` | none | 4 cyl. Missingtooth 36-2. Home id 141, as on the Mini R56 map. |
| `Toyota Supra MKIV (2JZ) - MaxxECU STREET-RACE Plugin (1892,1893)` | Plugin | `multitooth_plus_home` | `wirings-pluginecu-toyota_supra_2jz` | 6 cyl. Multitooth + Home, 12 teeth. |
| `Toyota Supra MKIV (2JZ) - MaxxECU V1 Plugin (880)` | PluginV1 | `multitooth_plus_home` | `wirings-pluginecu-toyota_supra_2jz` | 6 cyl. Multitooth + Home, 12 teeth. |
| `2JZ (Non VVTi) (1775)` | TerminatedHarness | `multitooth_plus_home` | `wirings-terminated_engine_harness-toyota_2jz` | 6 cyl. Multitooth + Home, 12 teeth. |
| `2JZ (VVTi) (1775)` | TerminatedHarness | `missing_tooth` | `wirings-terminated_engine_harness-toyota_2jz` | 6 cyl. Missingtooth 36-2. |

### Volvo

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Volvo B18_20 distributor trigger NA BP95` | Engine | `distributor` | none | 4 cyl. Decoder 0 (Distributor); stored 4-1, role unknown. The Distributor decoder gives one pulse per ignition event [help: trigger_system-distributor]. |
| `Volvo B20E 123trigger d-jetronic 500cc@2.0bar` | Engine | `volvo_d_jet_123` | none | 4 cyl. Decoder 110 (Volvo D-jet 123); stored 4-2, role unknown. D-jetronic 123 distributor. |
| `Volvo B230 16V Turbo (1200cc petrol)` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 60-2. |
| `Volvo B230 8V Turbo (440cc petrol)` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 60-2. |
| `Volvo T5 (330cc petrol)` | Engine | `missing_tooth`, `volvo_long_short` | none | 5 cyl. Missingtooth 60-2. T5; cam long-short. |
| `Volvo T6 (VVTi, 1000cc petrol)` | Engine | `missing_tooth`, `volvo_t6_na_cam_b6294s2` | none | 6 cyl. Missingtooth 60-2. T6 VVTi; VVT T6 cam is in the index only. |
| `Volvo T5 (330cc petrol) (1884)` | TerminatedHarness | `missing_tooth`, `volvo_long_short` | `wirings-terminated_engine_harness-volvo_t5` | 5 cyl. Missingtooth 60-2. |
| `Volvo T5 (VVTi 330cc petrol) (1884)` | TerminatedHarness | `missing_tooth`, `volvo_long_short` | `wirings-terminated_engine_harness-volvo_t5` | 5 cyl. Missingtooth 60-2. |

### VW

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `VW Audi 1.8T (AGU)` | Engine | `missing_tooth`, `vw_18t_cam` | none | 4 cyl. Missingtooth 60-2. |
| `VW Golf MK4 V6 (BDE)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `VW Golf MK4 V6 BDE Turbo RACE Deka 630cc` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `VW Golf MK4 V6 BDE` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `VW Golf MK5 R32 (stock engine)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `VW VR6T (470cc petrol)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `GOLF 4 V6_R32 (ME 7.1.1) - GEN2 RACE plugin` | GEN2 Plugin | `missing_tooth` | `wirings-plugin_gen2-audi_me71` | 6 cyl. Missingtooth 60-2. |
| `GOLF 5 R32 (ME 7.1.1) - GEN2 RACE plugin` | GEN2 Plugin | `missing_tooth` | `wirings-plugin_gen2-audi_me71` | 6 cyl. Missingtooth 60-2. |

## 2. Trigger page key

Every trigger help page appears once here: crank and cam pattern in a few words, and the setting or wiring the page demands. The last column counts the base maps in the tables that list the page; a map listing `missing_tooth` uses the generic Missingtooth decoder. A page with 0 is listed by no base map: choose it by pattern ([trigger.md](trigger.md)).

Many pages hold only photos, scope images and logger charts. Cells for those were read from the screenshots; "about" marks counts and intervals read off a chart (axis in us), "not shown" means the image does not show that wheel. Photos show tooth counts only roughly. Set first tooth angle, polarity and arming on your own logger [help: settings-inputs-triggers].

| Page `trigger_system-<stem>.txt` | Crank pattern | Cam or HOME | Setting or wiring the page demands | Base maps |
| --- | --- | --- | --- | ---: |
| `alfa_romeo_twinspark_95` | not shown (photo of the cam pulley only) | cam: same as the VW 1.8T cam (two consecutive short teeth); photo shows a pulley with blade-type shutters | none stated | 1 |
| `alternating_trig_home` | two crank sensors 180 deg apart, alternating signal | none stated | both sensors needed | 0 |
| `amg_c63_v8_cam` | not shown | cam logger repeats short, mid, long, mid intervals (about 54, 122, 192, 122 ms-scale values on a us axis), 8 groups in 32 events; same chart as the BMW M62 cam pattern | none stated | 0 |
| `arctic_cat_catalyst` | bipolar VR crank pattern, 2022+ Catalyst | none stated | bipolar VR setting | 0 |
| `aston_martin_ajv8_am05_08` | scope: VR crank with a gap, two gaps in the view | cam plus VVTi wheel photo with paddle tabs; scope shows 5 bipolar VR cam pulses at uneven spacing | none stated | 0 |
| `audi_5_cylinder` | 135-tooth VR crank (TRIGGER) and 1-tooth VR HOME | digital 1-tooth cam on DIN1 | Audi trigger cam sensor on DIN1; VAG 60-2 conversion has its own page | 6 |
| `bipolar_missing_teeth` | missing tooth with two gaps, sizes vary with rpm | none stated | bipolar missing-teeth mode in advanced trigger options | 0 |
| `bmw_m62` | not shown | cam pattern chart repeats a 4-interval group, short, mid, long, mid (about 54, 122, 192, 122); M62 and M62TU variants in one decoder; photo of the VVT cam plate | none stated; also used by Yaris 1KR and Ford 7.3 | 0 |
| `bmw_n52_n54_s1000r` | not shown | cam logger repeats a group of intervals of three different lengths (about 20, 26 and 35 ms-scale values) | none stated | 2 |
| `bmw_s14_crank_cam` | VR crank on TRIGGER, HOME on HOME input | cam position on a DIN input | HOME+CAM dual sensor, cam sensor; aftermarket cam sensor needed | 0 |
| `bmw_s65` | Missingtooth 60-2 (screenshot) | exhaust cam, rising: screenshot Home signal 'BMW S65 (exhaust, rising)' (tune id 144), Cam signal position Before TDC cylinder 1 (tune 0); logger shows a repeating 6-interval group | screenshot: Advanced trigger options = User settings (`Trigger Adv Enable` 1), Trigger time tolerance = Extra tolerance at low RPM (`Trigger Adv ExtraTolLowRPM` 1) | 1 |
| `buell_xb9_ddfi2` | tabbed cup wheel photo; scope: digital pulses in pairs and triples | cam trigger, 4 cams; drawing marks 45, 67.5 and 157.5 degree tab spacing, with the TDC #1 rising edge where the CAM sync aligns | front cylinder is #1 (Buell convention); 45 degree V-twin | 0 |
| `chrysler_ecc_cam` | drawing: crank pulse groups of about 4 narrow pulses before each TDC (4, 2, 1, 3) | drawing: cam high 210 deg, low 150, high 150, low 210; scope: cam square wave, 3 edges in view | used on the Chrysler ECC engine from 2003 | 0 |
| `crankshaft_deceleration` | missing gap; compression read from the teeth before it | HOME from deceleration, not a cam | tooth offset 1 and 2 and min difference; no unsynchronised start; 1-cyl and odd-fire only | 1 |
| `diahatsu_1krvet` | Suzuki Swift M15A decoder on the crank (page text) | cam: two wheel photos; scope shows cam low pulses of unequal width; logger repeats a short-long group | crank decoder: `suzuki_swift_m15a` | 0 |
| `diahatsu_mira` | 3-cylinder wheel: scope VR trace, one close pulse pair in five pulses | 3+1 on cam (page title): three evenly spaced pulses and one extra close behind one of them | none stated | 0 |
| `diahatsu_mira_jb_on_cam` | not shown | 4+1 on cam (page title): disc photo with 4 notches and one extra tab; logger repeats a 5-interval group (about 18, 7, 25, 25, 25 ms-scale), 6 groups in 32 events | none stated | 0 |
| `diahatsu_mira_kf_ve` | crank decoder is the Suzuki M15A one | Mira KF-VE cam | crank decoder: Suzuki Swift M15A page | 1 |
| `distributor` | one pulse per cylinder event, fixed angle | not used | simultaneous fuel only; one ignition output; cannot drive wasted spark or COP | 1 |
| `dodge_viper` | flywheel ring gear photo; scope: crank pulses arrive as close pairs | cam wheels of 92-95 and 96-02 photographed (a sprocket with 8 holes); GEN1 cam logger repeats a 4-interval group with one very short interval (about 5 ms-scale) | GEN1 cam; see Viper V10 engine specifics | 2 |
| `dodge_viper_gen5_cam` | scope: missing-tooth type crank, two gaps in the view | GEN2 cam wheel photo with two stepped lugs; scope: cam square wave with 8 edges of unequal high and low times | none stated | 2 |
| `dsm_420a` | scope: crank pulses in groups of 3 to 4 narrow pulses, with a wider gap | cam square wave, one high and one low per window; same family as Chrysler ECC | identical to Dodge/Chrysler 420A, intake and exhaust mirrored in other Dodges | 0 |
| `ferrari_maserati_f136` | crank plus HOME | intake cam wheel (adjustable cams) | none stated | 1 |
| `ford_barra_cam` | scope: VR crank with a gap spike twice | exhaust cam wheel photo: 3 evenly spaced tabs, use EVEN TEETH (3); intake cam wheel photo; scope: VR cam gives 3 pulses per window | EVEN teeth setting for exhaust cam | 1 |
| `ford_cosworth` | 4 on crank (page title); the tune uses Missingtooth 36-1 instead | 2 on cam (page title); scope VR trace: crank pulses about 13 in view, cam 3 pulses | none stated; the base map does not use this decoder | 0 |
| `ford_coyote_gen3` | not shown | same as BMW M62 cam (page text); image: four cam traces (VVT In 1, Exh 1, VVT In 2, Exh 2), each a square wave with unequal highs and lows; wheel photo with 3 broad lobes | none stated | 1 |
| `ford_duratec_cam` | scope: VR crank, many teeth | cam wheel photo: short tabs around the rim plus two wide vanes; scope: HOME/CAM with 5 high blocks of unequal length | none stated | 0 |
| `ford_pip` | PIP crank and cam (TFI Signature) | PIP signal | rising polarity gives the even pattern | 0 |
| `ford_st170` | scope: VR crank | cam wheel photo: 5 pins marked; logger repeats 2 short then 3 long intervals (about 18 and 37 ms-scale) | none stated | 0 |
| `generic_3_plus1_extra_tooth_before` | 3+1, extra tooth before the gap | none stated | none stated | 0 |
| `gm_lsj` | scope: VR crank with a larger spike three times in view | cam square wave: 2 narrow then 2 wide highs per window (scope at RPM 199) | none stated | 0 |
| `gm_lt1_optispark` | crank via missing-tooth; cam from Optispark | Optispark cam; TRIGGER and HOME wired | set cam decoder to Nissan CAS V3 | 0 |
| `gm_lt5_gen1` | 8+1 teeth on crank | none stated | none stated | 0 |
| `harley_davidson_evo` | trigger cup photo with one notch | none; logger alternates about 140 and 110 ms-scale intervals | EVO only; not Twin Cam | 0 |
| `honda_cbr1000rr` | crank wheel; reference is first crank edge after the second of two close cam pulses | two close cam pulses | cam falling, crank rising, to keep the edges apart | 0 |
| `honda_f20c_cam` | crank wheel photo: 12 teeth round the rim (S2000 2000-2005); the tune stores Multitooth + Home, 12 teeth | small cam plate with ears; scope: VR cam gives 3 bipolar pulses per window | none stated | 1 |
| `honda_j30a4` | crank ring photo (toothed, with gap region); scope: digital crank in pulse pairs | cam on DIN 1: 3 low pulses in 400 ms at uneven spacing; two cam gear photos | none stated | 0 |
| `honda_k20a2` | crank with stock sensor; accepts weak signals during crank (1.119+) | 4+1 teeth on exhaust cam | cold-start signal fix in MTune 1.119/1.121 | 1 |
| `honda_k20z24` | none: the page has a title and no content | none | none; the index lists 'Honda K20z4 with CAM-sensor' and 'Honda K20 (12+1) without CAM-sensor' as separate decoders | 1 |
| `honda_l15a_l13b` | not shown | L13B cam: square wave with narrow low pulses in pairs and wider lows (scope); logger repeats a 3-interval group | none stated | 1 |
| `honda_trx450r` | crank wheel, bipolar VR | none stated | bipolar VR setting must be used | 0 |
| `hyundai_kia_g6da` | 60-2 (label 'Trigger Teeth 60-2' on the flywheel photo) | cam wheel photo with #1 TDC and rotation marks, notched tabs; logger repeats a group of unequal intervals | none stated | 0 |
| `jaguar_aj16_cam` | missing tooth, one gap per turn (caption); the tune stores 60-1 | cam cup photo with tabs; scope: cam square wave with highs of unequal width (8 edges in view) | none stated | 1 |
| `jeep_cherokee_47_v8` | wheel photo hand-labelled 16 teeth, V-8 4.7L; scope: regular square wave | cam: digital pulses in groups (singles and pairs), scope | crank polarity gives the even pattern; cam polarity so HOME is near 50 % | 0 |
| `jeep_cherokee_mj_xj19` | 18-2-2-2 crank wheel | cam wheel | supported from MTune 1.116 | 0 |
| `jeep_wrangler_2006_36_2_2` | 36-2-2 (title): flywheel photo; scope shows two gap sizes | cam wheel photo (disc with holes and notches); scope: cam pulses in singles and pairs; logger shown | none stated; the base map does not use this decoder | 0 |
| `jeep_yj_25l_1991` | crank wheel, zero-crossing VR | digital cam, falling | crank: zero-crossing VR, rising, automatic tracking | 0 |
| `kawasaki_1100_zrx__1998_2_plus_1` | 2+1 crank, bipolar VR | no cam | VR bipolar, falling, automatic tracking | 0 |
| `kawasaki_jet_ski_1100_di_stx` | fine-toothed drum rim photo, tooth count not readable | none stated | none stated | 0 |
| `ktm_450` | 18 teeth with one offset tooth | none stated | VR bipolar; arming 0.8 V at 700 rpm, 1.5 V at 1600, 3 V at 3000 and above | 1 |
| `lotus_elise_910` | 6+1, extra tooth after the six | single-tooth cam optional for sequential | HOME set to On cam for sequential, On crank for no cam | 0 |
| `ls3_cam` | GM 58x crank, same as 60-2 | LS cam signal | use with a missing-tooth crank | 2 |
| `map_sensor_as_sync_on_itb` | missing-tooth crank; MAP sync | MAP dip as sync | cranking only; MAP must see the vacuum pulse; set MAP dip at 500 Hz logging; no unsynchronised start | 1 |
| `map_sensor_as_sync_on_vtwin` | odd-fire crank; MAP sync | MAP dip as sync | MAP to intake manifold; cranking only; no unsynchronised start | 1 |
| `maserati_ghibli_222_4v` | distributor-style: scope VR crank pulses arrive as close pairs; pulley photo with two drilled marks | cam disc photo with 2 lugs; scope: one VR pulse per window | distributor models only; not the later static system | 0 |
| `mazda2_zy` | crank logger: tooth interval about 2.15 ms, intervals of about 6.5 ms (3x, two teeth missing) at events 8, 24 and 25 | cam wheel photo with 3 lugs; cam logger repeats long (about 53 and 45 ms-scale) and short (about 9) intervals | Mazda Z engine family | 0 |
| `mazda_16_mx5_miata_eunos` | crank wheel | HOME/CAM wheel | none stated | 1 |
| `mazda_mx5_99_05` | crank with 70/110 deg (new) or 80/100 deg (old) angles | cam pattern | reset first tooth angle when changing from old to new; since MTune 1.122 the NB cam works with any missing-tooth crank | 1 |
| `mazda_mx5_na_cam_trigger_with_missing_crank_trigger` | scope: regular digital teeth with one gap per view | NA cam: square wave, one wide high and one narrow high per window | none stated | 1 |
| `mazda_mx5_nc` | scope at 913 rpm: digital crank teeth with gaps | cam logger repeats a 6-interval group (long, mid, short, mid, short, long); photo of two cams | none stated | 0 |
| `mazda_rx8` | crank wheel (RX8 and Suzuki M16A) | none stated | none stated | 1 |
| `mercedes_benz_m119` | scope: VR crank pulse train | VR cam pulse, one per several crank pulses | arming 2 V at 1000 rpm, 4 V at 3000 rpm (caption on the image) | 1 |
| `mercedes_om501_36_1` | 36+1 crank | 12+1 cam | none stated | 0 |
| `mercedes_s600_m120` | crank with two sensors | none stated | two crank sensors must be wired in parallel | 0 |
| `mercury_marine_2500cc_2stroke_v6` | crank wheel, 2-stroke V6 | none stated | OE VR sensor must be replaced with a digital sensor | 0 |
| `mercury_marine_bbc` | 60-1 x 6 (page title): several single missing teeth, arrows on the wheel photo; logger: long intervals about 2x | HOME from the distributor, one of six points; scope: one bipolar VR pulse | HOME tooth must sit outside the crank missing gap | 1 |
| `mini_cooper_spi_mk3` | 36-1-1 distributor wheel | none; single-tooth cam gives sequential | distributor without cam only, unless a cam is added | 0 |
| `missing_tooth` | missing tooth, 2 to 180 teeth, 1 to 4 missing; default gap test is 50 % of previous tooth | optional HOME or cam input | default crank decoder; the 58x of GM LS is this pattern | 91 |
| `missing_tooth_on_cam` | not applicable | missing-tooth wheel on the cam, wired to TRIGGER | sequential fuel and COP possible | 0 |
| `missingtooth_high_compression` | missing tooth; threshold averages tooth before and after the gap | optional HOME or cam input | for high compression with weak starter | 0 |
| `mitsubishi_3a92` | 36-2-1-1 crank wheel | VVTi cam wheel | none stated | 0 |
| `mitsubishi_4_2` | 4/2 pattern (sample output only) | none stated | none stated | 4 |
| `mitsubishi_6g75` | crank pattern chart: even intervals with irregular longer ones | cam wheel photo: about 8 teeth round a wide boss; cam logger shown | none stated | 0 |
| `mitsubishi_evo_x` | logger: tooth interval about 10.5 ms with long intervals of about 21, 32 and 21 ms at events 17, 33 and 50 | cam: digital trace in the scope image | none stated | 1 |
| `mitsubishi_pajero_4a30t` | scope: digital crank, a wide pulse and one or two narrow ones in each group; logger alternates 2 interval lengths | none stated | image says falling; set rising [help: trigger_system-mitsubishi_pajero_4a30t] | 1 |
| `mitsubitshi_4g15t` | crank logger: tooth interval about 1.9 ms with longer intervals of about 2x and 3x (one and two teeth missing) appearing alternately | cam wheel photo: drum with vanes; cam logger repeats a 4 to 5 interval group | also the 4A91 1500 cc engine | 0 |
| `mitsubitshi_6g72` | crank and cam wheels | cam wheel | first tooth 697 deg (cam before TDC, cyl 1) or 337 deg (after TDC) | 1 |
| `multitooth_plus_home` | even teeth on crank (12-1 on 2JZ) | HOME between two crank pulses | HOME position 10-90 %, aim 20-80 %, else flip HOME polarity | 9 |
| `mustang_coyote_v8_cam` | not shown | cam logger repeats a 7-interval group, longest about 31 ms-scale | none stated | 1 |
| `nissan-vq35de` | crank wheel, also VR38DETT | none stated | none stated | 2 |
| `nissan_cas` | virtual crank and cam from the CAS on the intake cam | CAS is the cam signal | use CAS V3 (problem sensors); later decoder from MTune 1.143 | 22 |
| `nissan_cas_gm_lt1_cam_for_missing_tooth_crank` | missing-tooth crank | LT1 Optispark cam | combine with missing-tooth crank | 0 |
| `nissan_qg18` | crank ring photo (TOC mark, rotation arrow); crank logger: one interval of 2x the tooth interval every 17 intervals | HOME/CAM gear photo with notches; scope: cam groups of 1, 3 and 4 pulses | none stated | 0 |
| `nissan_tiida_c11_hr16de` | crank logger: one interval of about 3x the tooth interval (two teeth missing) every 16 intervals (events 12, 28, 44, 60) | cam wheel drawing; cam logger repeats a group of about 9 unequal intervals | none stated | 0 |
| `nissan_vk45de` | photo of a screen: crank digital pulse train | cam: digital with short low pulses in groups | image quality poor (caption) | 0 |
| `nissan_vk56vd` | 36-2-2 crank | 2-2-1-1 cam | page is the 5.6 V8 of the Patrol Y62, not the 4.8 engines | 0 |
| `nissan_vq30de` | 3+1 crank | 2+3+7+4+5 cam pattern | none stated | 0 |
| `nissan_vq30de_cam_with_missing_crank` | missing-tooth crank | VQ30DE cam | combine with missing-tooth crank | 0 |
| `nissan_vr38dett_cam` | not applicable | CAM/VVTi wheel (R36 GT-R) | none stated | 1 |
| `opel_x16xe` | not applicable | cam wheel | none stated | 0 |
| `opel_z22se_crank` | crank web photo with slots cut in the counterweight edge; scope VR pulses in groups of 1, 2, 1, 1 | none stated | added in MTune 1.162 | 0 |
| `polaris_61` | 6-1 crank | none stated | bipolar trigger settings required | 0 |
| `renault_k4m_cam` | not applicable | even 4-tooth VVT wheel | HOME polarity rising; source Trigger Cam Input | 0 |
| `renix_44-2-2` | 44-2-2 flywheel | CAM sync needed unless simultaneous fuel and distributor | without cam: simultaneous fuel, distributor mode | 0 |
| `renix_44-2-2_even` | logger: tooth interval about 1.57 ms, gaps of about 4.35 ms (about 2.8x, two missing teeth) at events 258, 278, 297 | none stated | none stated | 0 |
| `renix_66_2_2_2` | 66-2-2-2 wheel | CAM sync needed unless simultaneous fuel and distributor | without cam: simultaneous fuel, distributor mode | 0 |
| `rotax_850_etec` | crank rim photo with slots; logger: regular intervals of about 6.5 ms with three groups of three short intervals (about 3.2 ms) | none stated | none stated | 0 |
| `rover_4_6_defender_morgan` | missing 36-1 crank | CAM signal | none stated | 0 |
| `rover_620` | flywheel photo with 4 paint marks; logger: long intervals (2x the tooth interval) at events 930, 941, 946, 958, 961, 972, 978, 990, 994 | none stated | none stated | 1 |
| `rover_kseries_lotus_elise` | crank wheel for 1.8 K-series | none stated | Elise 2002 and Gallardo V10 examples | 0 |
| `rover_kseries_vvc_18k4k_cam` | K-series crank | 2-tooth VR cam, about 143 deg apart | none stated | 0 |
| `rover_v8` | 8+1 crank | none stated | none stated | 0 |
| `single_pulse_per_360_degrees` | one pulse per crank rev | no cam | 2 cyl wasted spark, 360 deg sequential fuel | 0 |
| `single_pulse_piggybacktrigger` | one pulse per 720 deg from injector or coil | none | fuel only; piggyback install, TRIGGER input | 0 |
| `skoda_felicia_13_mpi` | flywheel photo (part 047 105 269 A), 3 pins on the rim; scope: wide pulses with one narrow extra pulse | none stated | none stated | 0 |
| `srt8` | 36-2-2 (page text; the help index says 32-2-2) | cam wheel and CAM sync; logger and scope on the page | report sync trouble with adjustable cams to the vendor | 1 |
| `subaru_2_teeth_cam` | 36-2-2-2 (page text, EJ207 2003 Impreza S203) | 2-pulse cam (Camsync/Home: Subaru 2 Pulse); photo: cam plate with 2 lugs circled | none stated | 1 |
| `subaru_ej20_7_tooth` | 6 on crank (help index: early EJ20); scope: crank groups with gaps | 7-tooth cam: VR cam pulses in groups of 3, 1, 3, 1, 3 (scope), 7 teeth in the 3+1+3 groups of one cam turn [inferred from the page title] | none stated | 1 |
| `subaru_ej25_early_6_on_crank_1_on_cam` | 6 teeth on crank; logger repeats a 3-interval group (about 19, 47 and 62 ms-scale); scope: pulses singly and in close pairs | 1 tooth on cam: VR cam pulse, 2 in the scope window | none stated | 1 |
| `subaru_ez30` | VR crank, long intervals (about 3x) every 10 to 18 intervals; firing order 1-6-3-2-5-4, coil on plug (diagram) | digital cam, 3 low pulses per cam turn (scope at 154 rpm) | image marks rising; the trigger is falling [help: trigger_system-subaru_ez30] | 0 |
| `subaru_my06_my14_wrx_sti` | crank wheel | cam signal on HOME | none stated | 0 |
| `subaru_toyota_fa20` | crank wheel | cam pattern changes with rpm | HOME polarity must be FALLING | 0 |
| `subaru_wrx_fa20dit` | crank ring photo with large holes and outer teeth; scope: groups of pulses separated by gaps | intake (top) and exhaust (bottom) cam plates photographed, 4 plates; scope: cam square wave, one high per window | none stated | 0 |
| `suzuki_13b` | modified crank wheel: remove marked teeth | none stated | wheel must be changed | 0 |
| `suzuki_f6a` | 3-cylinder distributor wheel | none stated | none stated | 0 |
| `suzuki_g16b_on_cam` | crank decoder mounted on cam | trigger on cam | none stated | 0 |
| `suzuki_gsx1400_8_plus_1_crank` | 8-point star rotor photo (8 teeth, plate marked 1.4 and 2.3); scope: even VR pulses with one close pair (the +1) | digital, one low pulse of about 25 ms per window | none stated | 0 |
| `suzuki_gsx_digital_sensor` | 4-tooth crank, GSX-R 1100 and Bandit 1200 | none stated | digital sensor required; stock VR does not work | 1 |
| `suzuki_k6a` | 3-cylinder crank | one cam pulse per rev | none stated | 0 |
| `suzuki_swift_k12b` | crank wheel | exhaust cam wheel | settings: Inputs, Trigger/Home | 0 |
| `suzuki_swift_m15a` | crank logger: tooth interval about 2.4 ms with a long interval of about 7.4 ms (3x) at event 4 and again at events 20 and 21 | cam plate photo with tabs; cam logger repeats a 5-interval group | also Daihatsu Mira KF-VE and 1KR-VET crank | 3 |
| `toyota_1gr_fe_3ur_fe` | not applicable | cam 2 read on digital input | needs 2.2k pull-up on the cam input | 1 |
| `toyota_1uz` | not applicable | VVTi bank 1 and bank 2 cam patterns | none stated | 0 |
| `toyota_2nr` | scope at 860 rpm: VR crank, one gap per turn | cam wheel photos: two wheels with 3 lobes each; VR cam gives 3 pulses per window; logger repeats one long and two short intervals | none stated | 1 |
| `trigger_system` | index page: lists all crank and HOME/CAM pages | index | index only | 6 |
| `volvo_b5244s` | not shown | cam disc photo (Volvo part 8658595) with notched tabs | none stated | 0 |
| `volvo_d_jet_123` | distributor 123 signal: trig-trig-home-home (4 cyl), trig x3 home x3 (6 cyl) | two signals 360 deg apart | trig and home same polarity; RPM FAST steady at idle | 1 |
| `volvo_long_short` | not applicable | cam with one long and one short tooth (T5) | none stated | 3 |
| `volvo_t6_na_cam_b6294s2` | scope: VR crank with gaps | NA T6 cam: square wave with narrow low pulses in pairs; logger repeats a 5-interval group (longest about 36 ms-scale) | none stated | 1 |
| `vw_18t_cam` | not applicable | 2 consecutive teeth 25 % shorter (VW 1.8T) | none stated | 5 |
| `vw_tdi_60_2_2` | 60-2-2 crank (VW 1.9 TDI Golf IV) | not applicable | none stated | 0 |
| `vw_tdi_6_uneven_can` | not applicable | 6 uneven teeth on cam (VW 1.9 TDI) | none stated | 0 |
| `yamaha_jetski_waverunner_2010` | scope: VR pulses about 145 ms apart with one closer pair (hand cranked); logger: one second-scale intervals with short ones | HOME: one low block per window | none stated | 0 |
| `yamaha_vmax` | odd-fire V4 (0/180/430/610 deg) crank | none stated | MAP sync on ITB is the alternative | 0 |
| `yamaha_yzf_750r_my_1994` | crank, falling bipolar | none stated | bipolar falling; YZF 1000R uses same pattern | 0 |

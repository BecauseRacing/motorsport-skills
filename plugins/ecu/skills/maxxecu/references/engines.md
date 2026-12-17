# MaxxECU: engines and starting points, makes A to M

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Base map folders
- 2. What to change after loading a base map
- 3. Makes A to M
- 4. Engine not in the tables

Find a named engine here, then its trigger page, wiring page and base map. Makes N to Z, and the key to every trigger page, are in [engines-n-z.md](engines-n-z.md). Choosing a trigger by pattern is in [trigger.md](trigger.md).

## 1. Base map folders

The MTune install ships 172 tunes under `BaseMaps` [maps: folder counts]. Each folder has a different harness or ECU role:

- `Engine`, 120 files. Stand-alone base maps for a MaxxECU that is wired to its own connectors. Hardware saved in the files: RACE 78, SPORT 22, PRO 9, MINI 6, STREET 4, V1 1 [maps: Fileinfo EcuHWType]. Wire to the connector list of the ECU model in its wiring PDF [pdf: race], [pdf: sport], [pdf: street], [pdf: mini], [pdf: pro].
- `Plugin`, 18 files. Plug-ins for GEN1 ECUs: the MaxxECU replaces a factory ECU and an adapter connects to the factory loom. 15 files are RACE, 3 are PRO. The help lists the plug-in models and wiring [help: wirings-plugin_ecu-solutions].
- `PluginV1`, 17 files. Plug-ins for the V1 ECU [pdf: v1]; 15 are V1 and 2 are saved on RACE hardware [maps].
- `GEN2 Plugin`, 5 files. Plug-ins for GEN2 ECUs: 4 GEN2 RACE, 1 GEN2 TRACK. The GEN2 plug-in page lists Audi ME 7.1 and 7.1.1 and 7.5, BMW M54 MS43 and Volvo S60, and says more will follow [help: wirings-plugin_gen2].
- `TerminatedHarness`, 6 files. Engine harnesses built with terminated ends for the MaxxECU I/O; the page gives the I/O per wire. Four engines are documented: BMW M50, GM LSx, Toyota 2JZ, Volvo T5 and T6 [help: wirings-terminated_engine_harness]. The BMW M50 harness is built for a non-VANOS head: the VANOS head's CAM/HOME sensor connection is of another type and will not work unless the sensor is changed or the harness connector is replaced [help: wirings-terminated_engine_harness-bmw_m50].
- `Load in tunes`, 6 files. Not engine maps. They are partial files with CAN input settings (CANchecked MCE18 and TCC files, and one Davis VPS CAN file). Loading one into a CAN input page overwrites user CAN 1 to 14 [help: can-external_devices-canchecked_mce18]. These 6 are left out of the tables.

Save version: 148 of the 172 files were saved with MTune 1.157. Load a base map into the MTune version it was saved with, or a newer one, and check the version in MTune first [maps: Fileinfo Softwareversion].

## 2. What to change after loading a base map

A base map is one car's settings, not a tune for your engine. Check these in order before the first start.

1. Engine block. Cylinder count, displacement and firing order (`Engine Cylcount`, `Engine Volume`, `Engine Fireorder 1` to `12`) [help: settings-configuration-engine_settings]. The tune holds each firing-order slot as a 0-based cylinder number and unused slots as 255 [inferred from the base maps]. The BMW S65 firing order 1-5-4-8-7-2-6-3 is stored as 0,4,3,7,6,1,5,2 in its tune, which fits this reading [help: wirings-engine_specifics-bmw_s65]. The ECU flags a cylinder that is missing or used twice [help: settings-diagnostics-tune_problems-invalid_engine_firing_order].
2. Trigger decoder. Crank teeth and missing teeth (`Trigger Toothcount`, `Trigger Missingtoothcount`, meaningful with the Missingtooth decoder, see section 3), first tooth angle (`Trigger Firsttoothangle`), sensor type, polarity and the cam input. The first tooth angle belongs to one crank wheel and one build; set it on the trigger logger, not from the table [help: settings-inputs-triggers]. If a sequential engine fires 360 degrees off, flip the cam signal position; that is the same as adding 360 degrees to the first tooth angle [help: settings-inputs-triggers].
3. HOME position on even-tooth or multitooth triggers. Keep the HOME signal between 10 and 90 % of the gap on the logger, aim for 20 to 80 %, and flip the HOME polarity if it sits outside [help: trigger_system-multitooth_plus_home].
4. Injectors. `Fuel InjectorPredef` is a preset number from the `predef` folder, and `Fuel Injflow` is its flow. Check the preset name and flow against your injectors, then the peak and hold currents and dead times [maps: Fuel InjectorPredef, Fuel Injflow, Fuel Injdrv Peakcurrent] [mtune: predef].
5. Outputs. Audi S4 2.7 biturbo plug-in only (no other help page says this): base maps are for the EU market; on US models the motor + and - of the outputs are swapped and must be switched in Outputs, Output config [help: wirings-pluginecu-audi_s4_27_biturbo]. On the Viper V10, coil-on-plug wires logically (IGN n to cylinder n); stock coils are preferably wired with the IGN outputs in firing order, 1-10-9-4-3-6-5-8-7-2 in the settings [help: wirings-engine_specifics-dodge_viper_v10].
6. Load axis for individual throttle bodies. Most base maps use MAP as the load axis. On individual throttle bodies, change the main VE axis to throttle position and rescale it; a MAP table can be added for boost. The MAP sensor must sit on an equalizing chamber joined to all throttle bodies [help: solutions_and_faq-engines_with_individual_throttle_bodies].
7. Sensors. `IATSensor Predef` and `CLTSensor Predef` name the sensor the map was saved with [maps]. Set the sensor types and curves for the sensors fitted.
8. Cam control. A wrong trigger pattern, wiring or base map can raise the VVT position error (code 15) [help: information-error_codes-15]. Check the cam trigger on the logger before the VVT tables.
9. Tables. Fuel, ignition, boost and lambda values are what the vendor shipped for one car. They are a starting point for that car, not a recommendation [maps].

## 3. Makes A to M

Each row gives the base map file name in its folder, the trigger help page(s), the wiring help page, and the cylinder count and trigger decoder stored in the file. Page stems are in the key in [engines-n-z.md](engines-n-z.md) section 2, and each is a `trigger_system-<stem>.txt` page. Wiring stems are `wirings-<stem>.txt`. Folder names are as in section 1.

How to read the decoder text [maps: Engine Cylcount, Trigger Wheeltype, Trigger Toothcount, Trigger Missingtoothcount]:

- `Trigger Wheeltype` is the decoder. The tune stores the same `Trigger Toothcount` and `Trigger Missingtoothcount` fields for every decoder. Value 1 is Missingtooth (91 maps, the MTune default [mtune: default.MaxxECU-save]); only there are the two fields certainly the wheel. 2 is Multitooth + Home (11 maps), where the tooth count is the wheel and the missing count varies on identical 2JZ wheels (1 and 2), so it is not read [inferred].
- On the other 64 maps the stored count is read as idle when it is 60-2, the default: the Hemi SRT-8 wheel is 36-2-2 on its page, the Audi 5-cylinder wheel has 135 teeth, and the Mercury BBC wheel is 60-1 x 6, yet all three store 60-2 [help: trigger_system-srt8, trigger_system-audi_5_cylinder, trigger_system-mercury_marine_bbc]. A non-default count on those decoders (12-2, 36-1, 4-1) may be used or left over from the map the file was copied from; the sources do not say, so the tables say "role unknown".
- Decoder ids are numbers in the tune; the help gives lists, not numbers. Names after an id come from the engine of the map and the help list; "inferred" means one engine or a name match only. The id list is in the section of [trigger.md](trigger.md) on how the tune stores the trigger.
- Home ids (`Trigger Missing tooth Camsync`, `Trigger multitooth Camsync`) are named in the same list. 0 is none and 1 is On cam [inferred].

The note column says where the file and the page disagree. Those maps need a trigger logger check before use.

### Alfa Romeo

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Alfa Romeo 2.0TS TwinSpark NA (350cc petrol)` | Engine | `missing_tooth`, `alfa_romeo_twinspark_95` | none | 4 cyl. Missingtooth 60-2. |

### Audi

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Audi 2.7 biturbo (980cc petrol E-throttle) - MaxxECU RACE` | Engine | `missing_tooth` | `wirings-pluginecu-audi_s4_27_biturbo` | 6 cyl. Missingtooth 60-2. Plugin harness for this car; the Engine map is for a standalone ECU. |
| `Audi 5-cyl (VAG 60-2 trigger, 1680cc E85)` | Engine | `missing_tooth`, `audi_5_cylinder` | `wirings-misc-audi_5cyl_trigger_conversion` | 5 cyl. Missingtooth 60-2. VAG 60-2 on the 5-cyl. |
| `Audi RS6 C5` | Engine | `missing_tooth` | none | 8 cyl. Missingtooth 60-2. |
| `Audi RS4 B5 2.7T (ME 7.1.1) - GEN2 RACE plugin` | GEN2 Plugin | `missing_tooth` | `wirings-plugin_gen2-audi_me71` | 6 cyl. Missingtooth 60-2. |
| `Audi S4 B5 2.7T (ME 7.1) - GEN2 RACE plugin` | GEN2 Plugin | `missing_tooth` | `wirings-plugin_gen2-audi_me71` | 6 cyl. Missingtooth 60-2. |
| `Audi 1.8T ME 7.5 - MaxxECU RACE plugin (1889,1920)` | Plugin | `missing_tooth`, `vw_18t_cam` | `wirings-pluginecu-audi_me_75` | 4 cyl. Missingtooth 60-2. |
| `Audi A4 1.8T (AEB) MaxxECU STREET-RACE Plugin (1863,1862)` | Plugin | `missing_tooth`, `vw_18t_cam` | `wirings-pluginecu-audi_a4_aeb` | 4 cyl. Missingtooth 60-2. |
| `Audi S2 (3B) - MaxxECU STREET-RACE Plugin (1860,1861)` | Plugin | `audi_5_cylinder` | `wirings-pluginecu-audi_5_cyl_3b` | 5 cyl. Decoder 17 (Audi 5-cylinder); stored 60-2 = default, idle. S2 3B 5-cyl. |
| `Audi S2 (AAN) - MaxxECU STREET-RACE Plugin (1858,1919,1859)` | Plugin | `audi_5_cylinder` | `wirings-pluginecu-audi_5_cyl_aan` | 5 cyl. Decoder 17 (Audi 5-cylinder); stored 60-2 = default, idle. S2 AAN 5-cyl. |
| `Audi S4 2.7 ME 7.1 - MaxxECU RACE Plugin (1894,1922)` | Plugin | `missing_tooth` | `wirings-pluginecu-audi_s4_27_biturbo` | 6 cyl. Missingtooth 60-2. ME 7.1 2.7T. |
| `Audi 1.8T ME 7.5 - MaxxECU V1 Plugin (1602)` | PluginV1 | `missing_tooth`, `vw_18t_cam` | `wirings-pluginecu-audi_me_75` | 4 cyl. Missingtooth 60-2. |
| `Audi A4 1.8T (AEB) MaxxECU V1 Plugin (1598)` | PluginV1 | `missing_tooth`, `vw_18t_cam` | `wirings-pluginecu-audi_a4_aeb` | 4 cyl. Missingtooth 60-2. |
| `Audi S2 (3B) - MaxxECU V1 Plugin (1053)` | PluginV1 | `audi_5_cylinder` | `wirings-pluginecu-audi_5_cyl_3b` | 5 cyl. Decoder 17 (Audi 5-cylinder); stored 60-2 = default, idle. |
| `Audi S2 (AAN) - MaxxECU V1 Plugin (881 rev 1)` | PluginV1 | `audi_5_cylinder` | `wirings-pluginecu-audi_5_cyl_aan` | 5 cyl. Decoder 17 (Audi 5-cylinder); stored 60-2 = default, idle. S2 AAN; map 881. |
| `Audi S2 (AAN) - MaxxECU V1 Plugin (881 rev2)` | PluginV1 | `audi_5_cylinder` | `wirings-pluginecu-audi_5_cyl_aan` | 5 cyl. Decoder 17 (Audi 5-cylinder); stored 60-2 = default, idle. S2 AAN; map 881 rev 2. |
| `Audi S4 2.7 ME 7.1 - MaxxECU V1 Plugin (1524)` | PluginV1 | `missing_tooth` | `wirings-pluginecu-audi_s4_27_biturbo` | 6 cyl. Missingtooth 60-2. |

### BMW

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `BMW M20 Turbo (895cc E75)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `BMW M30 NA (444cc petrol)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `BMW M30B35 (E28) (turbo, 2 sensors on flywheel)` | Engine | `multitooth_plus_home` | none | 6 cyl. Multitooth + Home, 116 teeth. Name says two flywheel sensors; the Multitooth + Home page mentions 128-131 teeth for the Porsche 944 [help: trigger_system-multitooth_plus_home]. |
| `BMW M50 Turbo (1600cc E85)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `BMW M50B28Turbo E-throttle 8HP70` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. E-throttle, 8HP70 gearbox. |
| `BMW M50B28Turbo E-throttle` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `BMW M52TUB28 no DBW (MS43) - MaxxECU RACE plugin` | Engine | `missing_tooth` | `wirings-pluginecu-bmw_m54` | 4 cyl. Missingtooth 60-2. MS43 plugin wiring (M54 page). |
| `BMW M54 Turbo (VANOS 1800cc E85)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. VANOS; cam decoder set. |
| `BMW M54 turbo (VANOS 2200cc E85)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. VANOS; cam decoder set. |
| `BMW M54B30NA E-throttle 8HP45` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `BMW M60B40 Turbo (875cc E85)` | Engine | `missing_tooth` | none | 8 cyl. Missingtooth 60-2. |
| `BMW N52 (VVTi E-Throttle)` | Engine | `missing_tooth`, `bmw_n52_n54_s1000r` | `wirings-engine_specifics-bmw_n54` | 6 cyl. Missingtooth 60-2. N54 wiring page. |
| `BMW N54 (E-Throttle, VANOS, E100, 1300cc)` | Engine | `missing_tooth`, `bmw_n52_n54_s1000r` | `wirings-engine_specifics-bmw_n54` | 6 cyl. Missingtooth 60-2. |
| `BMW N62 DISA VVTi (blocked valvetronic) NA` | Engine | `missing_tooth` | none | 8 cyl. Missingtooth 60-2. Cam decoder set. |
| `BMW S38 Turbo ITB (1600cc E85)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `BMW S50 Turbo ITB (1330cc flex fuel E70 - E90)` | Engine | `missing_tooth`, `trigger_system` | none | 6 cyl. Missingtooth 60-2. S50 6+1 cam pattern is in the index only. |
| `BMW S50B32 (1100cc E85 VANOS)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `BMW S50B32 NA (VANOS 330cc gasoline)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `BMW S54 NA (VANOS 330cc petrol)` | Engine | `missing_tooth` | `wirings-engine_specifics-bmw_s54` | 6 cyl. Missingtooth 60-2. S54 wiring page. |
| `BMW S54 NA (VANOS E-Throttle 254cc petrol)` | Engine | `missing_tooth` | `wirings-engine_specifics-bmw_s54` | 6 cyl. Missingtooth 60-2. S54 wiring page; E-throttle. |
| `BMW S62 E-Throttle VANOS BP98 - MaxxECU PRO` | Engine | `missing_tooth` | none | 8 cyl. Missingtooth 60-2. S62, PRO only. |
| `BMW S62 NA (VANOS 255cc petrol) - MaxxECU PRO only` | Engine | `missing_tooth` | none | 8 cyl. Missingtooth 60-2. |
| `BMW S65 (VANOS)` | Engine | `missing_tooth`, `bmw_s65` | `wirings-engine_specifics-bmw_s65` | 8 cyl. Missingtooth 60-2. S65 exhaust cam; firing order 1-5-4-8-7-2-6-3. |
| `BMW M54 (MS43) - MaxxECU GEN2 TRACK plugin (2567, 2569)` | GEN2 Plugin | `missing_tooth` | `wirings-plugin_gen2-bmw_m54_ms43` | 6 cyl. Missingtooth 60-2. |
| `BMW M54 (MS43) - MaxxECU RACE Plugin (2001)` | Plugin | `missing_tooth` | `wirings-pluginecu-bmw_m54` | 6 cyl. Missingtooth 60-2. |
| `BMW 325 (M50B25 VANOS) - MaxxECU V1 Plugin (1016)` | PluginV1 | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. M50B25 VANOS; the terminated M50 harness is another route. |
| `BMW M50 (E75 turbo with VANOS) (1950)` | TerminatedHarness | `missing_tooth` | `wirings-terminated_engine_harness-bmw_m50` | 6 cyl. Missingtooth 60-2. |

### Can-Am

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `CAN-AM base with LSU 4.9` | Engine | `missing_tooth` | none | 3 cyl. Missingtooth 36-2. |

### Chevrolet and GM

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Cheva 350 Turbo (2430cc E85)` | Engine | `missing_tooth` | none | 8 cyl. Missingtooth 60-2. |
| `Cheva Smallblock 60-2 trigger DBW 4L80 turbo ethanol - MaxxECU PRO` | Engine | `missing_tooth` | none | 8 cyl. Missingtooth 60-2. |
| `Chevrolet Smallblock Turbo 4L80 E-Throttle Distributor` | Engine | `missing_tooth` | none | 8 cyl. Missingtooth 60-2. File name says distributor; the tune holds Missingtooth 60-2, not the Distributor decoder. |
| `GM LS5.3 with 4L65 turbo petrol` | Engine | `trigger_system` | none | 8 cyl. Decoder 60 (GM LS 24x, inferred); stored 60-2 = default, idle. The 24x decoders are listed only in the index [help: trigger_system]. |
| `GM LS7 Turbo (2430cc E85)` | Engine | `missing_tooth`, `ls3_cam` | none | 8 cyl. Missingtooth 60-2. |
| `GM LSx NA (630cc petrol)` | Engine | `trigger_system` | none | 8 cyl. Decoder 33 (GM LS 24x, inferred); stored 60-2 = default, idle. The 24x decoders are listed only in the index [help: trigger_system]. |
| `Corvette C6 (E38 ECM) - MaxxECU PRO (1962)` | Plugin | `missing_tooth`, `ls3_cam` | `wirings-pluginecu-chevrolet_corvette_c6_e38_ecm` | 8 cyl. Missingtooth 60-2. |
| `GM LS (630cc petrol) E-Throttle NA 24x trigger (1961)` | TerminatedHarness | `trigger_system` | `wirings-terminated_engine_harness-gm_ls` | 8 cyl. Decoder 33 (GM LS 24x, inferred); stored 60-2 = default, idle. File name says 24x trigger. The 24x decoders are listed only in the index [help: trigger_system]. |

### Daihatsu

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Daihatsu Mira KF-VE L275V - GEN1 RACE` | Engine | `diahatsu_mira_kf_ve`, `suzuki_swift_m15a` | none | 3 cyl. Decoder 59 (Suzuki Swift M15A); stored 60-2 = default, idle. |

### Dodge and Chrysler

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Dodge Hemi 5.7 V8 SRT8 NA (550cc E85 TorqueFlite A500 autogearbox)` | Engine | `srt8` | none | 8 cyl. Decoder 35 (Chrysler Hemi SRT-8); stored 60-2 = default, idle. Page: 36-2-2 crank plus cam pattern; the help index writes 32-2-2, the page 36-2-2 [help: trigger_system, trigger_system-srt8]. Home id 114 is the SRT-8 cam entry (inferred). |
| `Dodge Viper GEN1 dual E-Throttle COP - MaxxECU PRO` | Engine | `dodge_viper`, `dodge_viper_gen5_cam` | `wirings-engine_specifics-dodge_viper_v10` | 10 cyl. Decoder 42; stored 10-2, role unknown. Viper pages list gen 1 and gen 2 decoders and do not state ids [help: trigger_system]. |
| `Dodge Viper V10 (320cc petrol) - MaxxECU PRO only` | Engine | `dodge_viper`, `dodge_viper_gen5_cam` | `wirings-engine_specifics-dodge_viper_v10` | 10 cyl. Decoder 32; stored 10-2, role unknown. Same stored 10-2 as the GEN1 map (id 42); which id is Viper gen 1 or gen 2 is not established [help: trigger_system]. |

### Ducati

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Ducati 696` | Engine | `missing_tooth`, `crankshaft_deceleration` | none | 2 cyl. Missingtooth 24-2. Home id 166 = Crankshaft Deceleration (inferred); Home sensor type is Not used. |

### Ferrari

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Ferrari F136 ITB VVTi Petrol` | Engine | `missing_tooth`, `ferrari_maserati_f136` | none | 8 cyl. Missingtooth 60-2. Home id 159 (inferred from this map only). |

### Fiat

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Fiat Puntho HGT (BP98) - MaxxECU SPORT` | Engine | none matched | none | 4 cyl. Decoder 126; stored 60-2 = default, idle. Id 126 is the only map with it. |

### Ford

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Ford Barra (2200cc E85 FG-coils wastespark)` | Engine | `missing_tooth`, `ford_barra_cam` | none | 6 cyl. Missingtooth 36-1. Barra with FG coils, wasted spark. |
| `Ford Cosworth 2.0 Turbo (1200cc E85 36-1 trigger)` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 36-1 (file name: 36-1 trigger), Home On cam (id 1, inferred). The page covers the OEM 4-on-crank, 2-on-cam system, which this tune does not use [help: trigger_system-ford_cosworth]. |
| `Ford Zetec 1.8 NA (444cc petrol)` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 36-1. |
| `Ford Focus RS 2010 ME 9.0 - MaxxECU RACE plugin (1903)` | Plugin | `missing_tooth` | `wirings-pluginecu-ford_focus_rs_2010` | 5 cyl. Missingtooth 60-2. |
| `Ford Mustang GT V8 Coyote 5.0 - MaxxECU PRO Plugin (1713)` | Plugin | `missing_tooth`, `ford_coyote_gen3`, `mustang_coyote_v8_cam` | `wirings-pluginecu-ford_mustang_2011_coyote` | 8 cyl. Missingtooth 36-1. Cam decoder for Coyote. |

### Harley-Davidson

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Harley Davidsson Twin Cam (E-Throttle 1700cc E85)` | Engine | `missing_tooth`, `map_sensor_as_sync_on_vtwin` | none | 2 cyl. Missingtooth 32-2. Home sensor type is MAP and Home id 128 is the V-twin MAP sync (inferred); there is no Twin Cam page [help: trigger_system]. The EVO page is for the EVO only [help: trigger_system-harley_davidson_evo]. |

### Honda

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Honda Accord G7 K24A2 (VVTi) - MaxxECU RACE` | Engine | none matched | none | 4 cyl. Decoder 30; stored 60-2 = default, idle. K24 VVTi. |
| `Honda GSXR1000 320cc injectors` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 24-2. The tune selects Missingtooth 24-2 with Home On cam (id 1, inferred). The CBR1000RR page is a different crank pattern and is not what this tune uses [help: trigger_system-honda_cbr1000rr]. |
| `Honda K20 NA (VVTi, 550cc petrol)` | Engine | `honda_k20a2` | none | 4 cyl. Decoder 21; stored 60-2 = default, idle. Id 21 is on this map only. The index lists a K20 12+1 decoder for no CAM sensor and a K20A2 with CAM [help: trigger_system]. |
| `Honda K20Z4 Turbo (875cc BP95)` | Engine | `honda_k20z24` | none | 4 cyl. Decoder 22 (Honda K20Z4, inferred); stored 12-2, role unknown. Page `honda_k20z24` has a title and no content [help: trigger_system-honda_k20z24]; the index lists 'Honda K20z4 with CAM-sensor' [help: trigger_system]. K20 NA uses id 21 and K24 maps id 30. |
| `Honda K20_24 NA` | Engine | none matched | none | 4 cyl. Decoder 30; stored 60-2 = default, idle. K20/K24 NA. |
| `Honda K24 VVTi turbo` | Engine | none matched | none | 4 cyl. Decoder 30; stored 13-2, role unknown. Id 30 is shared with the K20_24 and K24A2 maps. |
| `Honda L13B (240cc petrol, VVTi, E-Throttle) - MaxxECU RACE` | Engine | `missing_tooth`, `honda_l15a_l13b` | none | 4 cyl. Missingtooth 60-2. L13B cam. |
| `Honda S2000 F20C supercharged (VTEC, 846cc petrol)` | Engine | `honda_f20c_cam` | none | 4 cyl. Multitooth + Home, 12 teeth. F20C page has crank and cam wheels. |

### Jaguar

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Jaguar AJ16S_Stock_Charger_Stock_Injectors` | Engine | `missing_tooth`, `jaguar_aj16_cam` | none | 6 cyl. Missingtooth 60-1. |

### Jeep

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Jeep Wrangler 4.0 Supercharged E-throttle` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 36-1. The tune selects plain Missingtooth 36-1 with Home On cam (id 1, inferred), not the page's 36-2-2 decoder. No source says which decoder fits the 2006 wheel with this tune. |

### KTM

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `KTM450` | Engine | `ktm_450` | none | 2 cyl. Decoder 86 (KTM 450); stored 18-1, role unknown. 18 teeth with offset tooth. |

### Kawasaki

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Kawasaki ZX14 (with MAP sync)` | Engine | `missing_tooth`, `map_sensor_as_sync_on_itb` | none | 4 cyl. Missingtooth 24-2. |

### Lexus

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Lexus 1G-FE (E-Throttle)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 36-2. |

### Mazda

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Mazda MX-5 1.8L NA` | Engine | `mazda_mx5_99_05` | none | 4 cyl. Decoder 19; stored 60-2 = default, idle. Id 19 is shared with the Mitsubishi EVO 1 map, so it is not shown to be the MX-5 NB decoder. |
| `Mazda MX-5 MK1 1.6 (turbo, OE triggers)` | Engine | `mazda_16_mx5_miata_eunos`, `mazda_mx5_na_cam_trigger_with_missing_crank_trigger` | none | 4 cyl. Decoder 38 (Mazda 1.6 MX5); stored 60-2 = default, idle. |
| `Mazda RX7 (720cc and 1680cc)` | Engine | `mazda_rx8` | `wirings-engine_specifics-wankel` | 2 cyl. Multitooth + Home, 12 teeth. No RX-7 page; the RX8 page is the nearest rotary. |

### Mercedes-Benz

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Mercedes M104 (std 12tooth trigger)` | Engine | `multitooth_plus_home` | none | 6 cyl. Multitooth + Home, 3 teeth. Stored 3 teeth, 1 missing; the file name says 12-tooth. No source reconciles them. |
| `Mercedes M104 Turbo (VVT 1300cc E75)` | Engine | `missing_tooth` | none | 6 cyl. Missingtooth 60-2. |
| `Mercedes M119 V8 - MaxxECU RACE` | Engine | `mercedes_benz_m119` | none | 8 cyl. Decoder 107 (Mercedes M119); stored 4-1, role unknown. M119 page gives arming voltage only. |

### Mercury Marine

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Mercury Marine BBC 60-1x6` | Engine | `mercury_marine_bbc` | none | 8 cyl. Decoder 43 (Mercury Marine BBC); stored 60-2 = default, idle. Page: 60-1 x 6 crank, HOME from one of six distributor points [help: trigger_system-mercury_marine_bbc]. |

### Mini

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Mini cooper R56` | Engine | `missing_tooth` | none | 4 cyl. Missingtooth 60-2. Mini_cooper_spi_mk3 is a different (36-1-1) system. |

### Mitsubishi

| Base map (no `.MaxxECU-save`) | Folder | Trigger page(s) | Wiring | Cylinders, decoder and note |
| --- | --- | --- | --- | --- |
| `Mitsubishi EVO 1 (E-Throttle, 1000cc petrol) - MaxxECU RACE` | Engine | none matched | none | 4 cyl. Decoder 19; stored 60-2 = default, idle. Id 19 is shared with the Mazda MX-5 1.8 NA map. |
| `Mitsubishi EVO Turbo (1000cc petrol)` | Engine | `mitsubishi_4_2` (inferred) | none | 4 cyl. Decoder 20 (Mitsubishi 4/2, inferred); stored 12-2, role unknown. |
| `Mitsubishi EVO X (with VVTi) - MaxxECU RACE` | Engine | `mitsubishi_evo_x` | none | 4 cyl. Decoder 27 (Mitsubishi EVO X); stored 36-2, role unknown. Crank logger on the page: gaps of about 2x, 3x and 2x the tooth period [help: trigger_system-mitsubishi_evo_x]. |
| `Mitsubishi GT3000 92-96 6G72` | Engine | `mitsubitshi_6g72` | `wirings-engine_specifics-6g72` | 6 cyl. Decoder 65 (Mitsubishi 6G72); stored 60-2 = default, idle. Page has its own first-tooth angles. |
| `Mitsubishi Pajeor Mini (4A30T)` | Engine | `mitsubishi_pajero_4a30t` | none | 4 cyl. Decoder 106 (Mitsubishi Pajero 4A30T); stored 2-1, role unknown. Page image says falling; the map has rising (polarity 1) [help: trigger_system-mitsubishi_pajero_4a30t]. |
| `Mitubishi EVO 8 JDM (980cc petrol)` | Engine | `mitsubishi_4_2` (inferred) | none | 4 cyl. Decoder 20 (Mitsubishi 4/2, inferred); stored 12-2, role unknown. |
| `Mitsubishi EVO 4-8 - MaxxECU RACE Plugin (1618,1944)` | Plugin | `mitsubishi_4_2` (inferred) | `wirings-pluginecu-mitsubishi_evo_4_to_8` | 4 cyl. Decoder 20 (Mitsubishi 4/2, inferred); stored 12-2, role unknown. |
| `Mitsubishi EVO 7-8 - MaxxECU RACE Plugin (1618,1944)` | Plugin | `mitsubishi_4_2` (inferred) | `wirings-pluginecu-mitsubishi_evo_4_to_8` | 4 cyl. Decoder 20 (Mitsubishi 4/2, inferred); stored 12-2, role unknown. |

## 4. Engine not in the tables

Not every engine has a base map. The tables cover 166 base maps and 53 of the 134 trigger pages; the other pages are listed in the key with 0 base maps.

1. Read the crank wheel: teeth and missing teeth, on the wheel or on the trigger logger [help: settings-diagnostics-trigger_logger]. Count teeth on the whole wheel, including missing ones [help: settings-inputs-triggers].
2. Find the matching decoder in this table, then the page with the same count and sensor type. Counts are from the 91 Missingtooth maps and the 11 Multitooth + Home maps [maps: Trigger Wheeltype, Trigger Toothcount, Trigger Missingtoothcount]:

| Decoder and stored teeth-missing | Maps | Page to try first |
| --- | ---: | --- |
| Missingtooth 60-2 | 65 | `missing_tooth`. Cam or VVT pages differ by engine. |
| Missingtooth 36-2 | 13 | `missing_tooth`. |
| Missingtooth 36-1 | 8 | `missing_tooth`. |
| Missingtooth 24-2 | 3 | `missing_tooth`; the Ducati adds `crankshaft_deceleration` and the ZX14 adds `map_sensor_as_sync_on_itb`. |
| Missingtooth 60-1, 32-2 | 2 | Jaguar AJ16 and Harley Twin Cam, one map each. |
| Multitooth + Home, 12 teeth | 9 | `multitooth_plus_home`: 1JZ, 1UZ, 2JZ, S2000 F20C, RX-7. |
| Multitooth + Home, other | 2 | BMW M30B35 (116 teeth) and Mercedes M104 (3 teeth). |
| Nissan CAS | 21 | `nissan_cas`; ids 18 and 34. |
| Every other decoder | 43 | One to five maps per decoder. Use the row in the tables. |

3. Count cam pulses per cycle. The cam pattern sets the 720-degree sync point on a missing-tooth crank [help: settings-inputs-triggers]. A crank with no cam input needs a page that works without one; `missing_tooth` allows HOME/CAM as optional [help: trigger_system-missing_tooth]. Otherwise mark it [assumed]. Match a cam to a cam page by count and position; the key gives each page's cam pattern.
4. Check for a plug-in or terminated harness first. The plug-in list [help: wirings-plugin_ecu-solutions] and the terminated harness list [help: wirings-terminated_engine_harness] cover more cars than the tables.
5. Start from the base map with the same teeth-missing and cam type. Load it, make the section 2 changes, and set the first tooth angle on the logger. Do not copy the first tooth angle from another engine.
6. If no page has the same pattern, choose by pattern with [trigger.md](trigger.md) and say which page was used and why. Record it as [assumed] until it is checked on the logger.

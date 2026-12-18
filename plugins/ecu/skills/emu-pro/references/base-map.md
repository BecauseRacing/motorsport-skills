# EMU PRO: base maps, presets and first start

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What a base map is and the seven shipped files
- 2. Manifest fields per map
- 3. What each map covers
- 4. Loading a base map
- 5. Part files, import and merge
- 6. Injector presets
- 7. Predefined sensors, injectors, coils in sensors.xml
- 8. First-start checklist
- 9. Flaws to look for

Base map values show what Ecumaster shipped for one car; they are a starting point, not a recommendation. The
vendor says the same: treat a map as a baseline for further refinement [maps: BMW S54B32]. Project file layout:
[project-file.md](project-file.md); direct injection set-up: [gdi.md](gdi.md); versions:
[firmware-versions.md](firmware-versions.md).

## 1. What a base map is and the seven shipped files

- A `.emupro-basemap` is a zip that holds `manifest.xml`, `description.td` (markup text shown in the loader),
  the EMU PRO project (`.emupro`, itself a zip with `project.emupro`), and for GDI or kit maps a `GDIDriver`
  folder (`.bin` firmware, `.ltc-GDIDriver` project, changelog) and for kits `gatewayLite`, `Help/*.td` and
  images [maps: Camaro Gen6 LT1/LT4]. Per the how-to the file carries the project plus firmware and settings
  for extra devices such as the GDI Driver [pdf: howto-basemaps p2].
- Shipped in `Resources/Content/BASE_MAPS/` of the 261.5 client [client: Resources/Content/BASE_MAPS]:

| File | Engine / vehicle |
| --- | --- |
| `BMW B48B20A Gen 1 - v1.0` | BMW B48B20A Gen 1 engine (F20 120i, higher compression variant) |
| `BMW B58TU Gen 2 - v2.0` | BMW B58TU Gen 2 engine |
| `BMW S54B32 - v1.0` | BMW S54B32, race car with sequential gearbox |
| `BMW S65B40 - v1.0` | BMW S65B40, paddle-shift sequential gearbox |
| `Camaro Gen6 LT1 LT4 - v1.3` | Camaro Gen6 PnP kit, LT1 or LT4 |
| `Corvette C7 LT1 LT4 - v1.3` | Corvette C7 PnP kit, LT1 or LT4 |
| `Mini R56 N14 - v2.0` | Mini R56 N14 vehicle |

- The 261.0.1 changelog also lists a Seat Leon III Cupra ST EA888 Gen 3 map; it is not among the shipped files, and
  261.1 says a new EA888 map "will soon be published" through the loader's web download [pdf: changelog p6]
  [pdf: changelog p4].
- User-side storage: `Documents/EMU_PRO/CONTENT` [pdf: howto-basemaps p2]. How the files in the client folder
  reach that folder is not documented.

## 2. Manifest fields per map

`<basemap version="1.0">` with `<file name version requiresClient [productCode] fueling createdAt>`, `<category
name priority>`, `<masterDevice id="EMU_PRO" variants=...>` (`<firmware version>`, `<project name version>` with
`<file name projectName [folder] [partFiles]>`, optional `<option>` groups) and `<lightDevice>` blocks
(firmware file, project file) [maps: Camaro Gen6 LT1/LT4].

| Map | version | requiresClient | fueling | createdAt | category (priority) | `variants` | ECU firmware | light devices |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B48B20A Gen 1 | 1.0 | 261.0 | GDI | 2026-07-07 | Engines (300) | 8 | 261.0 | GDI Driver 4.0 |
| B58TU Gen 2 | 2.0 | 261.0 | GDI | 2026-07-08 | Engines (300) | 8 | 261.0 | GDI Driver 4.0 |
| S54B32 | 1.0 | 261.0 | PORT | 2025-01-17 | Engines (300) | 16 | 216.6 | none |
| S65B40 | 1.0 | 261.0 | PORT | 2025-01-17 | Engines (300) | 16 | 216.6 | none |
| Camaro Gen6 LT1/LT4 | 1.3 | 261.5 | GDI | 2026-11-13 | Kits (100) | 16 | 261.5 | GDI Driver 4.0, Gateway Lite 2.2 |
| Corvette C7 LT1/LT4 | 1.3 | 261.5 | GDI | 2026-11-13 | Kits (100) | 16 | 261.5 | GDI Driver 4.0, Gateway Lite 2.2 |
| Mini R56 N14 | 2.0 | 261.0 | GDI | 2026-07-07 | Vehicles (200) | 8 | 225.4 | GDI Driver 4.0 |

[maps: BMW B48B20A Gen 1] [maps: BMW B58TU Gen 2] [maps: BMW S54B32] [maps: BMW S65B40] [maps: Camaro Gen6 LT1/LT4]
[maps: Corvette C7 LT1/LT4] [maps: Mini R56 N14]. `productCode` is 701 for Camaro and 702 for Corvette.

Header of the inner `project.emupro` (what the project itself says):

| Map | `version` | `family` | `variant` | `clientVersion` |
| --- | --- | --- | --- | --- |
| B48B20A | 0.232 | 0.230 | 16 | 0.232.0 |
| B58TU | 0.232 | 0.230 | 16 | 0.232.0.1 |
| S54B32 | 0.216 | 0.200 | 16 | 0.216.0 |
| S65B40 | 0.216 | 0.200 | 16 | 0.216.0 |
| Camaro / Corvette LT1 and LT4 | 0.261.5 | 0.261 | 16 | 0.261.5 |
| Mini R56 N14 | 0.225 | 0.223 | 8 | 0.225.4 |

- Contradictions inside the files: B48B20A and B58TU say `variants="8"` and "EMU PRO-8" in the description, but
  their project header says `variant="16"`; the manifest `firmware` 261.0 differs from the project family 0.230.
  S65B40's manifest `createdAt` is 2025-01-17 while its description records v1.0 on 2026/06/09. The GDI Driver
  project of the B58TU map is "v1.0" inside a v2.0 map. Which value the client acts on is not documented.
- What the sources say about the variant: without a device the client asks at start whether the project is for
  EMU PRO 8 or EMU PRO 16, and selects it by itself when a device is connected [pdf: guide p7]; offline, File /
  Change target device switches between the two [pdf: guide p8]; the Status field shows Device type
  [pdf: guide p15]; client 91.1 added the PRO-8 limits and 91.2 applied them everywhere in the client
  [pdf: changelog p45-46]. The hardware manual only describes the two units [pdf: manual p3].
- Not documented (guide, hardware manual, changelog, How-to texts, help): whether the project's `variant` or the
  connected unit sets those limits, whether the client changes `variant` when it loads a project, and what
  happens when a variant 16 project is opened on or written to a PRO-8, or the reverse. Proxy check: 30 options
  in the definition carry `hardware="PRO16"` (Injector 9 to 16 among them) [enum: eInjectorOutputIdx];
  `emupro_project.py check` flags them in a variant 8 project. The B48B20A and B58TU projects with `variant` set
  to 8 by hand gave no such finding [maps: BMW B48B20A Gen 1] [maps: BMW B58TU Gen 2].
- In every map `minimumClientVersion` is 0.090 and the base maps keep Logger defaults (see
  [logging.md](logging.md) section 3).
- Camaro and Corvette add options, each applied as a part file on top of the base project:

| Option (manifest) | Choices | Vendor hint in `Help/*.td` |
| --- | --- | --- |
| Transmission | Manual (`Transmission_Manual_v1.0`), Automatic (`Transmission_Automatic8_v1.2`) | description: 6-speed manual or 8-speed automatic (Camaro), 7-speed manual or 8-speed (Corvette) |
| Rail pressure sensor | SENT signal (`RailSensor_SENT_v1.0`), Analog signal (`RailSensor_Analog_v1.0`) | SENT: built 2017 or later, 3-pin connector; analog: up to and including 2016, 4-pin connector |
| Fuel pump | Duty cycle based, Target based (Camaro only); Corvette offers Duty cycle based only | duty cycle based: electronic limited-slip differential (eLSD), RPO code G96; target based: mechanical LSD, RPO G80 |
| Oil sump | Dry sump, Wet sump | dry: dipstick top-left near the windshield; wet: dipstick next to the engine block |

  The vehicle part (`Vehicle\Camaro_v1.0`, `Vehicle\Corvette_v1.0`) is applied with both LT1 and LT4 projects
  [maps: Camaro Gen6 LT1/LT4] [maps: Corvette C7 LT1/LT4].

## 3. What each map covers

Hardware assumed, what the map controls, what it does not. Description text condensed [maps: <name>].

**BMW B48B20A Gen 1 v1.0** [maps: BMW B48B20A Gen 1]
- Engine only: higher compression B48B20A from the F20 120i (184 HP).
- Dyno result stated: 252 HP, 342 Nm, boost 90 kPa (0.9 bar); gauge or absolute is not stated.
- Hardware: EMU PRO-8 with GDI Driver; downpipe LSU 4.9 wideband, exhaust without catalytic converters.
- Controls: GDI injectors, GDI high-pressure pump, LIN alternator, closed-loop oil pressure, electronic throttle,
  knock control, VVT solenoids, electronic thermostat with closed-loop temperature target (position over SENT
  sensor), electronic wastegate.
- Variant: description and manifest say EMU PRO-8, the project inside says `variant="16"` (section 2).
- Limits of the map (description, "Non-mapped or unsupported features" and modifications): no Valvetronic
  control, the valves must be locked at maximum intake opening; no vehicle settings, so low-pressure fuel pump,
  fans, starter and other auxiliaries are not configured; OEM oxygen sensor not supported. The project matches
  this for the low-pressure pump (`outputs/fuelPump/output` 0 "None") but not for fans: coolant fan 1 is set to
  "PWM" on "Auxiliary 3" [maps: BMW B48B20A Gen 1] [enum: eCoolantFanMode].
- Wiring given: EMU injector outputs 1 to 4 (pins A02 to A05) to GDI Driver injector controls A, C, E, G; EMU
  injector output 5 (A06) to Pump 1 control (A08); thermostat position sensor on SENT 1 (A24). The project's
  Rail 1 Pump 1 Valve output is "Injector 5", in line with this [maps: BMW B48B20A Gen 1]
  [enum: eInjectorOutputIdx].

**BMW B58TU Gen 2 v2.0** [maps: BMW B58TU Gen 2]
- Engine only. Boost control uses the pre-turbocharger sensor.
- Variant: description and manifest say EMU PRO-8, the project inside says `variant="16"` (section 2).
- Limits of the map (description): no Valvetronic control, valves locked at maximum intake opening; no vehicle
  settings (low-pressure fuel pump, fans, starter and other auxiliaries not configured); OEM oxygen sensor not
  supported. In the project the low-pressure pump output is "None" and coolant fan 1 is "Disabled"
  [maps: BMW B58TU Gen 2] [enum: eCoolantFanMode].
- The 3-wire valve in the Heat Management Module needs ignition-switched +12 V and ground; unpowered it stops
  coolant flow to the cylinder water jacket, and with no PWM it is fully open when only power is applied.
- Dyno result stated: 315 HP, 450 Nm, boost 40 kPa (0.4 bar). EMU PRO-8, GDI Driver, same LSU 4.9 and exhaust note.
- Controls: the B48 list without the electronic wastegate line (the v2.0 revision note still mentions EWG control), plus
  the fuel rail pressure sensor on SENT.
- Wiring given: EMU injector outputs 1 to 6 (A02 to A07) to GDI injector controls A, D, E, F, C, B; output 7 (A08)
  to Pump 2 control (B13); SENT 1 (A24) thermostat position, SENT 2 (A25) rail pressure.
- Pump naming conflict: Rail 1 type is 1 "Direct - 1 fuel line, 1 pump", and the project sets
  `fuel/rail1/highPressPump/configPump1/controlValveOutput` (Pump 1, Valve output) to "Injector 7", Pump 2's at
  "None", while the description wires Injector 7 to the GDI Driver's Pump 2 control (B13) and Pump 2 high and low
  side (B08, B01) [maps: BMW B58TU Gen 2] [def: fuel/rail1/highPressPump/configPump1] [enum: eFuelRail1Type]. So
  ECU Pump 1 drives driver channel Pump 2 (the B48 uses driver Pump 1). The driver's Pump 1 control input is A8,
  Pump 2 is B13 [pdf: gdi-pinout p3] [pdf: gdi-pinout p4]. Which driver channel the shipped `.ltc-GDIDriver`
  configures cannot be read (binary file). Resolve against the wiring: Tools / Assigned outputs on the ECU side,
  the pump pins on the driver side.
- Revisions: v1.1 corrected GDI Driver pinout (Injector D and E low side); v2.0 changed pinout (sensors, added
  outputs), full thermostat control, better high-pressure pump control, EWG, VVT and knock detection.

**BMW S54B32 v1.0** [maps: BMW S54B32]
- "Fully tuned for the stock engine", from a race car with a sequential gearbox; throttle is driven through an
  external H-bridge module over CAN. EMU PRO-16, 360 cc injectors, sequential gearbox.

**BMW S65B40 v1.0** [maps: BMW S65B40]
- "Fully tuned for the stock engine"; EMU PRO uses a CAN stream to drive the OEM electronic throttle (ITB).
  EMU PRO-16, 192 cc injectors, paddle-shift sequential gearbox.

**Camaro Gen6 LT1/LT4 v1.3 and Corvette C7 LT1/LT4 v1.3** [maps: Camaro Gen6 LT1/LT4] [maps: Corvette C7 LT1/LT4]
- PnP kit maps: EMU PRO-16, GDI Driver, LT1/LT4 adapter; the two descriptions are identical except for vehicle
  name and gearboxes. Dyno result: LT1 450 HP and 620 Nm, LT4 680 HP and 940 Nm.
- Controls: GDI injectors and pump, all OEM sensor calibrations, transmission torque maps (torque reduction and
  blips), alternator, air conditioning, drive-by-wire and electronic throttle, VVT solenoids, fuel pump, coolant
  fan, knock, ignition and fuel maps.
- Not supported: cylinder deactivation, skip shift. Exhaust without catalytic converters and two LSU 4.9 sensors
  in the downpipes (in the kit). Vendor statement: near OEM functionality, performance driving needs
  per-vehicle calibration.
- Revisions: v1.1 Gateway Lite firmware 2.2; v1.3 idle and drivability improvements [pdf: changelog p1].

**Mini R56 N14 v2.0** [maps: Mini R56 N14]
- Vehicle map, EMU PRO-8 with GDI Driver; dyno 200 HP, 300 Nm, boost 90 kPa (0.9 bar). Exhaust without catalytic
  converter. v2.0 changed the GDI firmware to 4.0.
- Controls: GDI injectors, PWM high-pressure pump, OEM sensor calibrations, electronic throttle, thermostat,
  electronic blow-off valve, after-run turbocharger coolant pump (needs the Delayed turn-off set up), fuel pump,
  coolant fan, knock, ignition and fuel maps. CAN integration with ABS, power steering, starting system, air
  conditioning and dashboard; dashboard supports RPM, check engine light, low oil pressure light, not fuel
  consumption.

## 4. Loading a base map

Menu File / Load base map (Ctrl+Shift+L) [pdf: howto-basemaps p2] [pdf: guide p8].

1. The list is grouped by category; the right pane shows the description and what is calibrated and supported;
   below the list the contents (projects and firmware versions) [pdf: howto-basemaps p3].
2. Newest versions only, unless "Show archive versions" is on. "Download updates" asks the Ecumaster server for new
   or changed maps (yellow when available, grey if found earlier and not downloaded). "Import file" adds a map
   downloaded separately [pdf: howto-basemaps p3].
3. Mode: Connected programs the project and firmware into the EMU PRO and the selected peripherals and replaces
   the project in the device; Offline opens the EMU PRO project for editing and loads no peripheral project or
   firmware [pdf: howto-basemaps p4]. Connected mode replaces the current project in the device; the how-to says to
   save a backup first [pdf: howto-basemaps p4].
4. Connected mode: pick the devices to update; only those get the firmware and project the map was built with
   [pdf: howto-basemaps p4].
5. Variant maps (Camaro, Corvette) ask for configuration details; every option must match the physical car;
   an "i" button gives more help [pdf: howto-basemaps p5] [pdf: howto-basemaps p6].
6. A status summary of the devices precedes loading; loading shows selected devices, firmware updates and progress
   [pdf: howto-basemaps p6] [pdf: howto-basemaps p7]. The load must not be interrupted: stable power to the EMU PRO,
   GDI Driver and PC, stable connection throughout [pdf: howto-basemaps p6].
7. After loading, verify Tools / Assigned outputs and Tools / Assigned inputs against the wiring
   [pdf: howto-basemaps p7]. The B48, B58, S54, S65 and Mini descriptions repeat this and say to correct the
   assignments before the map goes to the ECU [maps: BMW S54B32]; the Camaro and Corvette descriptions do not.

## 5. Part files, import and merge

- A part file `.emupropart` has the structure of a `.emupro` and holds selected items only. File / Export part
  (Ctrl+Shift+E) makes it; File / Import part/Merge project (Ctrl+M) reads it or a full project
  [pdf: howto-merge p2] [pdf: guide p8].
- Mergeable items (Smart Grid and Project Tree): parameters, tables, input configuration, output configuration,
  logging frequencies, CANbus receive frames, keyboards, timers, numbers, logical functions, CANbus transmit
  frames, groups [pdf: howto-merge p2].
- The dialog lists incoming items on the left and the resources (inputs, outputs) of the incoming project on the
  right, with those already used in the base project in red [pdf: howto-merge p4]. Selected items go into the
  Smart Grid configuration; Project Tree items are added as additional custom configurations [pdf: howto-merge p4].
- Conflicts [pdf: howto-merge p4]:

| Case | Choices |
| --- | --- |
| Resource used differently in both projects | override: the base project's resource is unassigned and the incoming settings are used; or skip: the incoming items are not merged and must be defined by hand |
| Same name in the Project Tree | the incoming element is renamed with "2" appended |

- Base maps with options are assembled this way: project plus `partFiles` listed in the manifest. The shipped part
  files are XML starting with `<project ... format="3" platform="EMUPRO">` and contain only some scopes (the
  Camaro vehicle part holds `switches` and `resources`; a rail sensor part holds `sensors` and `resources`)
  [maps: Camaro Gen6 LT1/LT4]. Part headers carry their own `version` (0.231 and 0.261.5 in the Camaro map) and their own `variant` (the LT1 fuel pump
  part says 8 inside a variant 16 map).
- Client 230.5 introduced export and import of parts; client 232.0.1 stopped a merge from resetting every channel
  rate [pdf: changelog p11] [pdf: changelog p9].

## 6. Injector presets

Fifteen files `Resources/Content/<part number> - v1.0.emupropreset-Injector`. XML with `<file version createdAt>`,
`<description pn manufacturer model engineCode car>` plus `<equivalents>`, an `<encrypted data=.../>` block
(type `eFuelInjectorSetup`, not read) and a `<lightDevice symbol="GDIDriver" requiredFirmwareVersion="3.0">`
with plain GDI Driver properties [client: Resources/Content]. The injector data inside the encrypted block is not
available; it is applied by the client.

- In the client: Fuel / Rail 1 / Injectors / Setup / Preset opens the Preset Selection window; "(Custom)" allows
  manual entry; after OK the related parameters are hidden. The GDI Driver values in the description must be
  entered by hand in the Light Client for the GDI Driver [help: fuel#rail1/injSetup/preset].
- The preset system arrived in client 225.0; later additions are listed in
  [firmware-versions.md](firmware-versions.md) (226.4, 226.4.1, 261.3) [pdf: changelog p15]. The changelog does not name
  the Porsche 992.2, BMW S58 and Corvette C7 LT4 presets. The help documents the Preset only for Rail 1; the Rail 2 and
  Rail 3 items are unfinished placeholders [help: fuel#rail2/injSetup/preset].
- GDI Driver values per preset (boost voltage V, boost current A, boost duration us, peak current A and duration us,
  hold current A) are plain properties of the file. Whether they equal what a given map's `.ltc-GDIDriver` holds
  was not compared.

| Part number | Maker / model | Engine / car | Equivalent part numbers | Created | Boost V / A / us | Peak A / us | Hold A |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `026150001H` | BOSCH HDEV-5-2 | VW EA888 Gen 3 CJXH / Seat Leon Cupra | 06L.906.036.AK, 06L.906.036.AB, 06L.906.036.AJ, 06L.906.036.AE, 07K906036N, 026150001R | 2025-11-03 | 68 / 11 / 322 | 4.6 / 190 | 2.1 |
| `026150002P` | BOSCH HDEV-5-2 | 4.0 N/A / Porsche 911 GT3 (992.2) | 026150002N, 9GT128615A | 2026-10-02 | 68 / 11 / 360 | 6.4 / 360 | 3.5 |
| `0261500073` | BOSCH | N14 / Mini R56 Cooper S | 0261500102, 0261500157, 0261500494, 9802541680, 13537519623, 13538682350, 13647598785, 13.53.7.519.623, 13.53.7.591.623, 13.53.8.682.350, 13.64.7.598.785, 1984H5, 1984H7, V7.591.62380, V7.598.78580, V759878580 | 2025-11-03 | 68 / 9 / 300 | 4.5 / 220 | 3.3 |
| `0261500109` | BOSCH HDEV-5-2LS | BMW N55 | 0261500110, 13647597870 | 2026-03-20 | 68 / 10.3 / 320 | 5.5 / 320 | 3.5 |
| `0261500136` | BOSCH HDEV-5-2LS | BMW S55 | 0261500137, 13647599876 | 2026-10-01 | 68 / 10.3 / 320 | 5.5 / 320 | 3.5 |
| `0261500155` | BOSCH HDEV-5-1LE | 1.6 EcoBoost / Ford Fiesta ST VI | 1791524, 261500337, CJ5G-9F593-AA, 2138264, CJ5G-9F593-AB | 2025-11-03 | 67 / 8.5 / 290 | 4.1 / 230 | 3.0 |
| `0261500176` | BOSCH HDEV-5-2 | Alfa Romeo Giullia 2.9 V6 | - | 2025-11-03 | 60.8 / 11.2 / 338 | 5.7 / 304 | 3.3 |
| `0261500437` | BOSCH HDEV-6-L | BMW B58 Gen 2 | 0261500438, 135381656548 | 2025-11-03 | 68 / 11.3 / 290 | 5.5 / 250 | 2.8 |
| `0261500484` | BOSCH HDEV-5-2LE | BMW B58 Gen 1 | 0261500140, 0261500141, 0261500258, 0261500259, 0261500479, 0261500482, 0261500483, 0261500539, 0261500540, 0261500541, 0261500542, 13538625396, 13537639990 | 2026-01-14 | 68 / 10.3 / 320 | 5.5 / 320 | 3.5 |
| `0261500502` | BOSCH HDEV-6-L | BMW S58 | 13538671991 | 2026-05-18 | 68 / 11.3 / 290 | 5.5 / 250 | 2.8 |
| `0261500506` | BOSCH HDEV-5-2 | Coyote gen 3 / Ford Mustang GT (gen 6) 2019 | EJ7E-9F593-C, EJ7E-9F593-DC, 2162434 | 2026-10-01 | 68 / 11 / 350 | 5.5 / 650 | 3.5 |
| `06F906036A` | BOSCH HDEV-1-1HF | VW EA113 BWA | 0261500020, 0261500021, 0261500039, 0261500040, 06F906036A, 06F906036G | 2025-11-03 | 65 / 9 / 200 | 6 / 420 | 3.5 |
| `06F906036F` | BOSCH HDEV-1-1 | VW EA113 CDL | 0261500037, 0261500038 | 2026-03-20 | 68 / 11.5 / 250 | 7.0 / 380 | 4.0 |
| `12709473` | - | GM LT4 Gen V / Corvette C7 | - | 2026-05-19 | 68 / 15 / 300 | 3.0 / 100 | 3.0 |
| `19420316` | - | GM LT1 Gen V / Chevrolet Camaro | - | 2025-11-03 | 68 / 15 / 270 | 12 / 600 | 3 |

[preset: 026150001H] [preset: 026150002P] [preset: 0261500073] [preset: 0261500109] [preset: 0261500136]
[preset: 0261500155] [preset: 0261500176] [preset: 0261500437] [preset: 0261500484] [preset: 0261500502]
[preset: 0261500506] [preset: 06F906036A] [preset: 06F906036F] [preset: 12709473] [preset: 19420316]. Empty maker
or model in the file shows as `-`. Notes fields are empty in every file.

## 7. Predefined sensors, injectors, coils in sensors.xml

`Xml/PRO/sensors.xml` holds the lists the wizards offer [client: Xml/PRO/sensors.xml]:

| Section | Entries | Content |
| --- | --- | --- |
| `tempSensors` | 13 | three points per sensor: `temp1/value1`, `temp2/value2`, `temp3/value3` |
| `pressureSensors` | 6 | two points: `voltage1/value1`, `voltage2/value2` and `type` gauge or absolute |
| `injectors` | 127 | name and 12 hex numbers in `data` |
| `coils` | 14 | name and 12 hex numbers in `data` |
| `mafSensors` | 1 | `BOSCH 0 281 002 421`, 20 hex numbers |

- Temperature sensors, the number is the resistance in ohms (the wizard asks "Sensor R # [Ohms]" with a pullup
  value) [pdf: guide p26]: Bosch NTC M12-L 0280130039, M12-H 0281002170, M12 0280130026 (all -40 degC 45313,
  0 degC 5896, 130 degC 89); GM 25036292; GM DAEWOO; Toyota 1JZ-GTE; VW Beetle CLT Sensor; Magneti Marelli
  ATS04/WTS04; Honda OBD1 IAT,ECT; GM 25036751; CLT Mini Cooper R53; Ecumaster oil temp; Bosch 0 261 230 340 oil
  temp./pres. Sensor wizard text for the pressure case: voltage points and pressure points in bar [pdf: guide p27].
- Pressure sensors: ECUMASTER/WHP 7 BAR fuel (0.5 V = 0, 4.5 V = 700.0), ECUMASTER/WHP 10 BAR oil (1000.0),
  MINI COOPER R53 AC pressure (107.8 to 3289.8), Bosch 0 261 230 340 oil pressure (0 to 1000.0), ECUMASTER/WHP
  5 bar MAP (absolute, 0 to 600.0), ECUMASTER MAP-400 (0.2 V = 20.0, 4.8 V = 400.0, absolute). The file gives
  no unit; 700.0 for a 7 bar sensor suggests kPa [assumed]. Gauge sensors feed channels in `kPa g`.
- Injectors, 127 names by maker: Bosch 46, Siemens 15 (plus "Simens" 2, a vendor typo), Deatschwerks 11, Lucas 8,
  Denso 5, Precision 4, Delphi 3, RC 3, SMP 3, and Honda, Subaru, Toyota, TVR, Nissan, FIC, Atomizers, Fiveo,
  Moran, Lancer, GRAMS, Trickflow, ID725 to ID2000, SEP850 to SEP1500 (one or two entries each). The 12 values per
  injector are hex and decrease with index in every entry but one (`RC PL4 1000cc (01D094B)` rises at index 7); the file does not say what the axis is. A dead time versus battery voltage
  curve is the likely content [assumed]; check against the client's injector Dead time table before using.
- Coils, 14 names: Bosch Double Fire (0 221 503 002 and 503 407, 5 A and 7 A variants), Single Fire P35 and P65,
  Magneti Marelli BAE 801 and BAEQ029, NGK U5014 and U5018, BMW Bosch 0 221 504 464, VW 06E 905 115 E; hex values
  of 12 points, meaning not documented (likely dwell versus battery voltage) [assumed].

## 8. First-start checklist

Only steps the sources document. Each line: what to do, where, source. Order follows the documents; the vendor
does not give a single numbered commissioning list.

1. Choose the target device when working offline: File / Change target device, PRO-8 or PRO-16 [pdf: guide p8];
   the client applies the PRO-8 hardware limits to a PRO-8 project [pdf: changelog p46].
2. Load the base map or the project. Select options (transmission, rail sensor, fuel pump, oil sump) to match
   the car [pdf: howto-basemaps p5]. Read the map description first [pdf: howto-basemaps p3].
3. Tools / Assigned outputs and Tools / Assigned inputs: every function lists its pin; compare with the harness
   [pdf: howto-basemaps p7] [pdf: guide p10] [pdf: guide p11]. Connector pin numbers show in these windows and in exported files
   [pdf: changelog p18] [pdf: changelog p13].
4. Tools / Test outputs: switch on and off, set PWM frequency, run per-cylinder test sequences for ignition and
   injector outputs, for auxiliary, H-bridge, injector and ignition groups [pdf: guide p10].
5. Trigger: the Scope panel needs the signal input assignment; Get scope data, run the starter, stop it when the
   graph appears; check pattern and polarity; save the trace for support; read Trigger / Sync state
   [pdf: guide p39] [pdf: guide p40] [enum: eSyncState]. Settings and fault patterns: [trigger.md](trigger.md).
6. Sensors: the temperature and pressure wizards take a predefined sensor and the calibration points and generate the
   table; the temperature wizard also asks for the pullup value [pdf: guide p26] [pdf: guide p27]. The predefined pressure sensors are tagged gauge or
   absolute [client: Xml/PRO/sensors.xml].
7. Throttle and pedal: set Throttles type to DBW Throttles; assign Main and Check inputs and voltage references;
   Tools / APS tuner calibrates the pedal (0 % and 100 % voltages); Tools / DBW tuner calibrates throttle position
   and H-bridge PID, after output, output frequency and current limit are set per the throttle maker
   [pdf: guide p93] [pdf: guide p97] [pdf: guide p98]. Use the same input for Main and Check if there is no check signal.
8. Injectors: apply an injector preset or enter data; GDI Driver values go in by hand in the Light Client
   [help: fuel#rail1/injSetup/preset]. GDI first start: [gdi.md](gdi.md).
9. VVT: set the camshaft Position signal edge, Primary trigger start tooth and the solenoid Duty cycle range
   (Position unit is degrees advance, negative is retard); Tools / VVT tuner can calculate the start tooth;
   Scope "Configure VVT angles" fills the Initial teeth angles from a downloaded scope [pdf: guide p114]
   [pdf: guide p39].
10. Real time clock: Devices / Set Real Time Clock so USB log files get a real date [pdf: howto-usblog p6]; set
    the VIN when OBD diagnostics are used [pdf: guide p10].
11. Logging: FAT32 drive in the USB port; Logger / Enable channel `one`; status `Saving` (6) in
    `logger/flashDrive/state` [pdf: howto-usblog p9] [enum: eFlashDriveState]; see [logging.md](logging.md).
12. Save: F2 Make permanent writes to flash and a QuickSave file in `MyDocuments/EMU_PRO/<DeviceName>/QuickSave`
    [pdf: guide p8]; save the project file from the client as well (File / Save project).
13. Map-specific items: B58TU Heat Management Module valve wiring; Mini R56 Delayed turn-off setup for the
    after-run coolant pump; Camaro/Corvette option choices by RPO code, dipstick position and model year
    [maps: BMW B58TU Gen 2] [maps: Mini R56 N14] [maps: Camaro Gen6 LT1/LT4].
14. Password (optional): All Settings / ECU / Security / Password; files saved to disk are then encrypted
    including QuickSave [pdf: guide p91] [pdf: guide p90].

## 9. Flaws to look for

- Outputs listed in Assigned outputs on pins the harness does not use, or pins with two functions after a
  merge: the merge dialog's resource conflict was resolved the wrong way [pdf: howto-merge p4].
- Injector preset selected and the GDI Driver Light Client left at other values [help: fuel#rail1/injSetup/preset].
- A base map loaded in Offline mode and assumed to have programmed the GDI Driver or Gateway Lite
  [pdf: howto-basemaps p4].
- A Camaro/Corvette option that contradicts the car (SENT rail sensor on a 2016 car, dry sump on a wet sump
  car) [maps: Camaro Gen6 LT1/LT4].
- B48/B58 map used with Valvetronic active: the map assumes the valves are locked at maximum opening
  [maps: BMW B48B20A Gen 1].
- Project `family` 0.230 loaded onto firmware 216.x or the reverse, after copying a map by hand: no source says the
  client or ECU accepts it; the definition of the project's own family is the one to read it with [client:
  Xml/PRO/Project].
- Base map `createdAt` or `variants` taken as the project's real age or hardware; the files disagree
  (section 2). A B48 or B58 project kept at `variant="16"` for a PRO-8: what the client does with it is not
  documented; set the target device and run `emupro_project.py check` [pdf: guide p8].
- B58TU wired to GDI Driver Pump 1 (A8) because the ECU item is called Pump 1: the map uses driver Pump 2
  (B13, B08, B01) [maps: BMW B58TU Gen 2].
- B48 coolant fan 1 on "Auxiliary 3" left active although the description says fans are not configured
  [maps: BMW B48B20A Gen 1].
- Dyno figures in the description read as limits: they are the result on one car with exhaust without
  catalytic converters.

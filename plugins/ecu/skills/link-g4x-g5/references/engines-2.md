# Link G4X and G5: engine setup pages, Mazda and Mitsubishi, plus engine wiring
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents
- 1. Mazda
- 2. Mitsubishi
- 3. BMW VANOS wiring
- 4. Trigger and cam sensor wiring by engine
- 5. Nissan 360 opto sensor
- 6. Firmware changes that touch engine setup
- 7. Runtime values to log
- 8. Flaws to look for
- 9. Not documented

Conventions of the engine blocks (defaults left out, T1, T2, arming, "to be set", "Blank") are in
[engines.md](engines.md), section 1. Makes N to Z: [engines-n-z.md](engines-n-z.md).

## 1. Mazda
### Mazda 13B S4+S5 [help: mazda13bs4]
- 2 rotors, `Engine Type` `Rotary`, firing `1-2`, `Wasted Leading`, delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Crank, `Tooth Count` 12, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- T2: `Reluctor`, `Sync Mode` `Crank`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- The wheel has 24 teeth, but the distributor drive turns at half crank speed, so 12 is the crank speed count.
- Knock filter, Bosch aftermarket sensor: 3.5kHz Narrow Band Filter.
### Mazda 13B S6+S7+S8 [help: mazda13bs6]
- 2 rotors, `Engine Type` `Rotary`, firing `1-2`, `Wasted Leading`, delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Crank, `Tooth Count` 12, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- T2: `Reluctor`, `Sync Mode` `Crank`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- Knock filter, Bosch aftermarket sensor: 3.5kHz Narrow Band Filter.
### Mazda 20B [help: mazda13bs6_20b]
- 3 rotors, `Engine Type` `Rotary`, firing `1-2-3`, `Direct Spark`, `Spark Edge` depends on the igniters used,
  delay to be set.
- `Trigger Mode`: blank.
- All other trigger fields are empty: the page gives no pattern.
- Knock filter, Bosch aftermarket sensor: 3.5kHz Narrow Band Filter.
### Mazda 26B [help: mazda13bs6_26b]
- 4 rotors, `Engine Type` `Rotary`, firing `1-3-2-4`, `Direct Spark`, `Spark Edge` depends on the igniters used,
  delay to be set.
- `Trigger Mode`: blank.
- All other trigger fields are empty: the page gives no pattern.
- Knock filter, Bosch aftermarket sensor: 3.5kHz Narrow Band Filter.
### Mazda 3 [help: mazda_3]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Mazda 3`.
- T1 and T2: `Optical/Hall`, edge `Falling`.
- Blank: `Spark Edge`, `Trigger 1 Pull-up`, `Trigger 2 Pull-up`.
### Mazda MX5 / Miata / GT-X [help: mazdamx5_na]
- 4 cyl, firing `1-3-4-2`, `Distributed` (GT-X), `Wasted Spark` (Miata / MX-5), delay to be set.
- `Trigger Mode`: `Mazda MX5`.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `All`.
- Page subject: pre-OBDII, about pre-1996. Non-start on the NA6 pattern fixed in G4X 6.21.14
  [help: ecu_firmware_version_information].
### Mazda MX5 / Miata / GT-X OBD2 [help: mazdamx5]
- 4 cyl, firing `1-3-4-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Mazda MX5 OBD2`.
- T1: `Optical/Hall`, pull-up On, edge `Rising`.
- T2: `Optical/Hall`, pull-up On, edge `Falling`.
### Mazda MX5 / Miata VVTi [help: mazda_mx5___miata_vvt]
- 4 cyl, firing `1-3-4-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Mazda MX5 VVTi`.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `Rising`.
- VVT: mode `MX5 VVTi`; 300 Hz.
- G4X 6.20.15 fixed this mode sometimes not syncing [help: ecu_firmware_version_information].
### Mazda RX8 [help: mazdarx8]
- 2 rotors, `Engine Type` `Rotary`, firing `1-2`, `Rotary Leading Direct`, delay to be set.
- `Trigger Mode`: `Mazda RX-8`.
- T1: `Reluctor`, arming 0.5, 2.5, 4, 4, 4, 4, 4, 4.
- No Trigger 2 on the page.
- Knock filter, Bosch aftermarket sensor: 3.5kHz Narrow Band Filter.

For the rotaries:

- Mode names: `Wasted Leading` = `Rotary - Leading Wasted`, `Rotary Leading Direct` = `Rotary - Leading Direct`
  [assumed]. The generic `Direct Spark` or `Wasted Spark` must not be used on a rotary
  [help: rotary_ignition_wiring], which contradicts the `Direct Spark` on the 20B and 26B pages.
- `Rotary - Leading Wasted` cannot run an odd number of rotors, so a 20B needs leading direct
  [help: ignitionsetup].
- Model limits: 3 rotors have no rotary ignition mode on Atom and Monsoon. With 4 rotors, Atom and Monsoon have
  none, Fury and Voodoo Neo 4 only leading wasted; Storm, Xtreme, Neo 6, Pro and Pro V2 also leading direct
  [help: engine_configuration].
- 13B leading wasted: Ign 1 both leading, Ign 2 rotor 1 trailing, Ign 3 rotor 2 trailing [help: ignitionsetup].
  Plug-in ECUs have Ign 2 on the rear and Ign 3 on the front rotor and so need a `Trigger Offset` of about 180
  [help: mazda_13b_ignition_wiring], **or** `Ignition Drive Reallocation` (channel 2 to drive 3, channel 3 to
  drive 2) [help: ignitionsetup]. One of the two, not both [assumed]: [ignition-2.md](ignition-2.md) section 7.
- 26B leading wasted: one page pairs L1 with L3 and L2 with L4 [help: rotary_ignition_wiring], the other rotor 1
  with 2 and 3 with 4 [help: ignitionsetup]. The firing order `1-3-2-4` above supports the second, 1+2 and 3+4
  [assumed: only rotors half a cycle apart can share a drive]. Settle it with a timing light on every leading plug.
- Rotary offset procedure: injection off, `Trailing Split` table at -20, lock timing to 0, light on the front
  rotor's trailing plug, adjust to the 20 degrees ATDC mark; repeat running at about 2000 rpm. Check leading and
  trailing, and again after changing between leading wasted and leading direct [help: trigger_calibration_full].

## 2. Mitsubishi
### Mitsubishi Evolution I to VI [help: mitsubishievo1to6]
- 4 cyl, firing `1-3-4-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Mitsubishi EVO 1-6`.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `All`.
- Knock filter, Bosch aftermarket sensor: 6kHz Narrow Band Filter.
- Sync fixed or improved in G4X 6.17.8 and 6.21.14 [help: ecu_firmware_version_information].
### Mitsubishi Evolution VII to VIII [help: mitsubishievo7to8]
- 4 cyl, firing `1-3-4-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Mitsubishi EVO 7-9`.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `All`.
- Knock filter, Bosch aftermarket sensor: 6kHz Narrow Band Filter. Knock filter, factory sensor: 13kHz Narrow
  Band Filter.
- EVO7-9 sync fixed in G4X 6.23.6 [help: ecu_firmware_version_information].
### Mitsubishi Evolution IX [help: mitsubishievo9]
- 4 cyl, firing `1-3-4-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Mitsubishi EVO 7-9`.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `All`.
- VVT: mode `EVO 9 VVT`; 300 Hz; Bank 1 inlet cam sensor: pull-up ON, edge `Rising`.
- Knock filter, Bosch aftermarket sensor: 6kHz Narrow Band Filter.
### Mitsubishi Evolution X [help: mitsubishievo10]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Mitsubishi EVO 10`.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `EVO 10 VVT`.
- Blank: `Frequency`.
- Built-in offset jumps by 360 degrees across firmware: a tune from a firmware between 6.26.11 / 7.3.11 and
  6.29.5 / 7.6.5 needs `Trigger Offset` moved by 360 when the ECU goes to 6.29.5 / 7.6.5 or newer
  [help: ecu_firmware_version_information].
### Mitsubishi Galant VR4 [help: mitsubishi_galant_vr4_engine_info]
- 4 cyl, firing `1-3-4-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Mitsubishi Evo 1- 6`.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `All`.
- Page subject: pre 96 4 cylinder models. The mode is the one the Evolution page spells `Mitsubishi EVO 1-6`
  [assumed].
### Mitsubishi GTO [help: mitsubishigto]
- 6 cyl, firing `1-2-3-4-5-6`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Mitsubishi GTO`.
- T1: `Optical / Hall`, filtering `Level 1`, pull-up On, edge `All`.
- T2: `Optical / Hall`, filtering `Level 1`, pull-up On, edge `Falling`.

## 3. BMW VANOS wiring
- Each cam has an advance and a retard solenoid: set `Valve Type` to `Dual Solenoid` and use two auxiliary outputs
  per cam [help: bmw_vanos_solenoids]. The `Min DC Clamp` table then needs negative values [help: vvt_settings].
- The preset PWM frequency for S52 and S54 is 50 Hz, against a typical 250 to 300 Hz for other systems
  [help: bmws52, bmws54, vvt_settings].
- From G4X 6.24.370 / G5 7.1.370 dual solenoid VVT goes to full bleed in lockout with the engine running
  [help: ecu_firmware_version_information].

| Engine | Wiring and modification |
| --- | --- |
| Single VANOS | Drawn on Aux 3 inlet retard (brown), Aux 4 inlet advance (green); red and black to +12V ignition switched. Factory solenoid connectors must be replaced [img: hmfile_hash_ce5e9c66.png] |
| S50 dual | Aux 1 inlet retard, Aux 2 inlet advance, Aux 3 exhaust retard, Aux 4 exhaust advance, common +12V ignition switched [img: hmfile_hash_fea0c9c2.png]. The plugs contain diodes: cut them off and fit other connectors [help: bmw_vanos_solenoids] |
| S50 B32 (Z3 M) | Same outputs. T1 crank, T2 exhaust cam, DI 1 inlet cam, all reluctor; inlet and exhaust cam sensors have opposite polarity, which is intended. Coils need an igniter. Colours from a 1999 car [img: hmfile_hash_efe997dd.png] |
| S54 | Remove four diodes inside the VANOS module; feed connector pins 2 and 5 with 12V key on instead of the factory ground, possibly through a relay [help: bmw_vanos_solenoids], photo of the diodes [img: hmfile_hash_e9b1e102.png] |
| S62 | Diodes left in place on the test car, solenoids driven high side by a Link Razor PDM over CAN [help: bmws62] |

## 4. Trigger and cam sensor wiring by engine
Read from the drawings; colours can differ by model year [assumed]. Reluctor polarity matters: the ECU uses the
falling edge after arming [help: trigger_setup]. General rules: [wiring.md](wiring.md).

| Engine | Connections |
| --- | --- |
| Audi 5 cylinder | Three pins in order: shield, sensor ground, reluctor + to trigger [img: hmfile_hash_d2a31d2d.png] |
| BMW M50 crank, cam | Three pins in order: + to trigger, - sensor ground, shield [img: hmfile_hash_2d3d53ee.png] |
| GM LS1 | Crank and cam: +8V supply, ground, signal. Crank to T1, cam to T2; signal sits opposite the +8V pin [img: hmfile_hash_f815cba8.png] |
| GM LS2/LS4/LS7 58X | +5V supply. Pin order is reversed between crank and cam plug: crank T1, ground, +5V; cam +5V, ground, T2 [img: hmfile_hash_796da89c.png] |
| Honda 24 tooth (H22A distributor) | T1, T2, two grounds, Ignition 1 on the 8 way plug; +12V and tacho on the 2 way [img: hmfile_hash_22e7124e.png] |
| Honda Civic EK 1600 | Only T1 is wired; ignition signal is marked inverted; +12V from main relay, two grounds [img: hmfile_hash_46038e56.png] |
| Honda S2000 | T2 = left cam sensor; crank plug has two sensor grounds and T1 [img: hmfile_hash_73386ed8.png] |
| Honda K20A | T1 crank, T2 exhaust cam, DI 1 inlet cam, all hall on +12V; Aux 1 inlet cam solenoid. VTEC solenoid is 12V switched, so it needs a relay [img: hmfile_hash_d334ba46.png] |
| Mazda 13B S4, S5 | Red T1, white ground, green T2, white/black ground [img: hmfile_hash_170f7a79.png] |
| Mazda 13B S6 to S8 | Crank: black + to T1, green -. Sync: white + to T2, red - [img: hmfile_hash_70edd6b5.png] |
| Mazda MX5 NA6 | Pin 1 signal ground, 2 +12V ignition switched, 3 T1, 4 T2 [help: mazda_mx5] |
| Mazda MX5 1.8 VVT | Cam: +12V, T2, sensor ground. Crank: sensor ground, T1, +12V [img: hmfile_hash_7e3a3e00.png] |
| Mazda 323 distributor, Mitsubishi VR4 4G63 | In order: T2, T1, +12V, ground [img: hmfile_hash_f0a90d2e.png, hmfile_hash_4a794c43.png] |
| Mitsubishi FTO, GTO | Crank and cam sensor on +12V; crank to T1, cam to T2 [img: hmfile_hash_0f0118b4.png] |
| Nissan ECCS CAS | In order: T2, T1, +12V, ground for G3, G4, G4+; T1 and T2 swapped for G1, G2. G4X and G5 are not named [img: hmfile_hash_91fa3f9e.png]; the 360 slot signal must reach T1 [help: specific_trigger_modes] |
| Nissan SR20DE distributor | Signal ground, +12V, T1 (360), T2 (sync), engine block ground, Ignition 1; coil and igniter are inside [img: hmfile_hash_ce814b11.png] |
| Nissan VH41, VH45 | In order: T2, T1, sensor supply, sensor ground; captioned for G3, G4, G4+ [img: hmfile_hash_5fdba5b0.png, hmfile_hash_4468d3d0.png] |
| Subaru EJ two wire | Crank yellow or white + to T1, cam blue + to T2, screen braid to sensor ground [img: hmfile_hash_7e5af49a.png] |
| Subaru EJ three wire | Red + to T1 or T2, white and black joined to sensor ground [img: hmfile_hash_63ffad12.png] |
| Subaru EJ20/25 dual, quad AVCS | T1 crank (reluctor), T2 left inlet, DI 2 right inlet (hall), DI 3 left exhaust, DI 4 right exhaust (reluctor); Aux 1 to 4 solenoids in the same order [img: hmfile_hash_f4533b48.png] |
| Subaru EZ30 AVCS | T1 crank (reluctor), T2 left inlet cam, any DI right inlet cam (hall); Aux 1 left, Aux 2 right cam solenoid; one Aux for both lift solenoids [img: hmfile_hash_adf61fc5.png] |
| Toyota 1UZ-FE | Crank red + to T1, white -. Cam white -, the + colour is marked "?" [img: hmfile_hash_c46f7f84.png] |
| Toyota 2UZ-FE VVT | T1 crank, T2 separate sync sensor, DI 1 left, DI 2 right inlet cam, all reluctor; Aux 1 left, Aux 2 right solenoid, Aux 3 inlet runner. No engine page exists [img: hmfile_hash_8a746347.png] |
| Toyota 24 tooth distributor | 24 tooth to T1, sync #2 not connected, sync #1 to T2, sensor ground [img: hmfile_hash_ac994d93.png] |
| Toyota 2GR-FE cam | Pin 1 signal, 2 sensor ground, 3 +5V; 2.2k between pins 1 and 3 [img: hmfile_hash_13ce1920.png] |

## 5. Nissan 360 opto sensor
- `Nissan 360 Opto`: coil on plug engines; of the 4, 6 or 8 slots one is wider, and the ECU derives the slot sizes
  from the cylinder count. `Nissan 360 Opto with Distributor`: one wider slot, the rest equal (for example RB20E,
  RB30ET). `Nissan 360 Opto Widest Slot`: only if neither works; it needs `ECCS Widest Slot`, counted on a trigger
  scope [help: specific_trigger_modes].
- The optical sensor is prone to trigger faults at very high rpm and with aftermarket cams or valve springs. They
  show as misfires or as a limiter that seems to cut early. Best fix: crank trigger with cam sync. Most common:
  aftermarket disc in the sensor or aftermarket cam sensor. Keeping the factory sensor: remove play in belt,
  tensioner, spline and shaft O-ring [help: specific_trigger_modes].
- G4X 6.19.37 widened the 360 opto tolerance and fixed the V8 pattern and the widest slot sync; 6.20.15 made the
  mode work with VVT on the intake cam (HKS V Cam) [help: ecu_firmware_version_information].

## 6. Firmware changes that touch engine setup
All from [help: ecu_firmware_version_information]; G5 numbers exist from 7.1.370 on.

| Firmware G4X / G5 | Change |
| --- | --- |
| 6.31.2 / 7.8.2 | `BMW S62` mode added. Mitsubishi Colt mode fixed: set T1 edge Falling, T2 edge Rising, redo the offset |
| 6.29.5 / 7.6.5 | EVO 10 built-in offset corrected by 360 degrees. Engine speed rate fixed for Subaru V1-6 |
| 6.28.1 / 7.5.1 | Daihatsu Hijet mode added |
| 6.27.6 / 7.4.6 | BMW S52 and S54 modes improved |
| 6.26.11 / 7.3.11 | Daihatsu KF-VE and Honda Insight added. Rover K 14-3-13-2 sync improved |
| 6.24.370 / 7.1.370 | Jeep Cherokee 2005, Dodge Hellcat, Honda J32a2 added. Suzuki K6A sync improved |
| 6.23.6 | Chev LT5 added. Rover K 1L6 gains two cam sync modes. EVO7-9 sync fixed |
| 6.22.13 | Daihatsu K3-VE (VVT) and Jeep Cherokee added |
| 6.22.8 | RZR XP and Baleno G16 added |
| 6.21.14, 6.21.12 | Occasional non-start on MX5 (NA6) and EVO1-6 fixed; NB MX5 36-2 and Honda J30/J35 added |
| 6.20.33 | Honda E07Z added. Renault and EVO10 VVT fixed |
| 6.20.15 | **Offset must be checked after the update** (sync on first gap was wrong). VQ35 improved and VR38 supported, Barra half sync, Rover K cam sensor, MX5 VVTi sync |
| 6.19.56, 6.19.37 | Honda J30A4 added, 4-1 missing tooth pattern fixed; MX5 sync fixed |
| 6.18.8 | PT Cruiser modes added |
| 6.17.8 | First arming cell moved from 0 to 500 rpm: check the 500 rpm voltage. `MAP Level` sync added to multi/missing. Subaru V7-10 VVT, Subaru V1-6, MX5 and EVO1-6 fixes |
| 6.16.27 | JB-DET and Thundercat added. Subaru V7-10 offset shifted by 360 degrees |
| 6.15.18 | Reluctor edge fixed: verify the offset on every reluctor engine |

Modes in this table without an engine block (Colt, Hijet, KF-VE, K3-VE, Insight, J30/J35, J32a2, E07Z, LT5, Jeep,
Hellcat, Thundercat, NB 36-2, Baleno G16) have no settings page in the help.

## 7. Runtime values to log
- `Trigger 1 Signal Status`, `Trigger 2 Signal Status`: No or Yes. `Trigger 1 Error Counter`: may rise when
  cranking starts; a rise at other times means setup, wiring or sensor. `Engine Speed`: erratic values mean a
  trigger fault [help: trigger_runtimes]. In logs and in the parameter list these are `Trig1 Signal`, `Trig2 Signal`,
  `Trig1 Err Counter`; `Trigger 1 State` is `Trigger 1 State RTS` in the list only [pclink: DefaultParameterConfig.rtcr].
- VVT signal, system status and error counter per cam [help: vvt_control_runtimes]. Log headings: `Inlet Bank 1 Signal`,
  `Exhaust Bank 2 Sys Status`, `Inlet Bank 1 Err Counter`, `Inlet Bank 1 Position`, `Inlet Bank 1 Target`
  [web: sample-pc-log-csv]. Parameter list names: `Inlet / LH Signal`,
  `Inlet RH Signal`, `Exh / LH Signal`, `Exh RH Signal`, and the same four with `Sys Status` and `Err Counter`;
  position against target as `Cam Exhaust Bank 1 Position`, `Cam Exhaust Bank 1 Target` and so on; measured tooth
  angles `Cam Angle #1` to `#16` [pclink: DefaultParameterConfig.rtcr].

## 8. Flaws to look for
- `Trigger Mode` changed but type, pull-up, edge, arming or offset left at the reset values.
- Offset copied from a block or sample tune with no timing light check, or carried over one of the updates in
  section 6.
- An arming cell of 0 at 1000 rpm (15x JetSki, 2ZZ-GE blocks) or a curve that falls with rpm (2JZ-GTE T2).
- A mode newer than the ECU firmware, for example `BMW S62` below 6.31.2 / 7.8.2.
- `Direct Spark` on 6, 8 or 10 cylinders on an ECU model that does not offer it.
- VQ35DE with one inlet cam sensor missing, or VQ35HR/VQ37 without the bank 2 inlet sensor.
- Internal pull-up ON on a 2GR-FE or 1GR-FE cam sensor.
- Rotary with generic `Direct Spark` or `Wasted Spark`.

## 9. Not documented
- The full `Trigger Mode` and `Cam Control Mode` lists: read them from PCLink.
- Tooth patterns behind the named modes, their built-in offsets, and cam tooth offsets. The cam angle test of
  [vvt.md](vvt.md) and a trigger scope show them.
- 20B and 26B trigger data; Viper custom TDC points; S65 and F40 specifics.
- The new offset after the Clio wheel modification.

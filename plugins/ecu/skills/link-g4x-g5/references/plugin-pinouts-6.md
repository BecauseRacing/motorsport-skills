# Link G4X and G5: plug-in ECU pinouts 6 (Subaru V10 to VA)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section of your ECU):

- 1. WRXLink (04) (Subaru WRX V10, 2004-2006)
- 2. WRXLink (07) (Subaru WRX V10, 2006-2007)
- 3. WRXLink (11) (Subaru WRX V11 and VA, not USDM pinout)
- 4. WRX11USDM (Subaru WRX STI, USA and Canada)

How to read the tables, shared rules, conflicts and channels with special hardware:
[plugin-pinouts.md](plugin-pinouts.md). Jumpers and installation: [plugins-2.md](plugins-2.md), sensors and throttle
conversion: [plugins-setup-2.md](plugins-setup-2.md), faults per vehicle: [plugin-issues.md](plugin-issues.md).

## 1. WRXLink (04) (Subaru WRX V10, 2004-2006)

G4X. Source of the pin data: [help: subaru_v102_pinout] [img: hmfile_hash_786ae91a.png]. Plugs A (34), B (35), C
(35) and D (31), numbered from right to left. The page title of the table is "2004 - 2006".

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A1 | DI 4 | Clutch Switch | A8 | Aux 8 | Tumble Valves Close |
| A9 | Linked to A10 | TGV wired in series | A10 | Linked to A9 | TGV wired in series |
| A11 | Aux 7 | Tumble Valves Open | A14 | Inj 5 (Aux) | Purge Solenoid |
| A15 | Inj 6 (Aux) | Cruise Light | A17 | Inj 8 (Aux) | CE Light |
| A23 | Aux 3 | Tacho | A28 | Aux 2 | Bank 1 (RH) AVCS Solenoid |
| A29 | Aux 1 | Bank 2 (LH) AVCS Solenoid | A32 | Aux 5 | Wastegate Solenoid |
| B2 | Inj 7 (Aux) | Rear Oxy Heater | B8 | Trig 2 | Bank 2 (LH) Cam Position |
| B9 | DI 2 | Bank 1 (RH) Cam Position | B10 | Trig 1 | Trig 1 (Crank) |
| B15 | Ign 4 | Ignition | B16 | Ign 3 | Ignition |
| B17 | Ign 2 | Ignition | B18 | Ign 1 | Ignition |
| B24 | Ign 5 (Aux) | AC Fan | B25 | Ign 7 (Aux) | Engine Fan |
| B26 | Aux 6 (04) / DI 1 (05-06) | FP Speed (04) / Vehicle Speed (05-06) | B27 | DI 1 (04) / Aux 6 (05-06) | Vehicle Speed (04) / FP Speed (05-06) |
| B33 | Ign 6 (Aux) | AC Relay | B35 | Ign 8 (Aux) | E-Throttle Relay |
| C3 | Inj 4 | Injection | C4 | Inj 3 | Injection |
| C5 | Inj 2 | Injection | C6 | Inj 1 | Injection |
| C7 | DI 10 | Cruise Main | C9 | DI 5 | Brake Switch (NC) |
| C10 | DI 6 | Cruise Cancel OR Resume | C11 | DI 7 | Cruise Set OR Cancel |
| C12 | An Temp 3 | Fuel Temperature | C13 | An Temp 2 | IAT from MAF |
| C14 | An Temp 1 | ECT | C17 | An Volt 10 | APS (Main) |
| C18 | An Volt 2 | TPS (Main) | C22 | An Volt 1 | MAP |
| C23 | An Volt 8 | MAF Signal | C25 | Knock 1 | Knock |
| C26 | An Volt 4 | Left TGV Position | C27 | An Volt 5 | Right TGV Position |
| C28 | An Volt 9 | APS (Sub) | C29 | An Volt 3 | TPS (Sub) |
| D4 | Aux 9 | EThrottle Motor + | D5 | Aux 10 | EThrottle Motor - |
| D8 | DI 8 | Start Signal | D9 | DI 9 | Neutral Signal |
| D10 | An Volt 6 | Power Steer Switch | D14 | Ignition Switch (05-06) | Controls Main Relay (05-06) |
| D15 | Ignition Switch (04) | Controls Main Relay (04) | D16 | DI 3 (04) / Main Relay (05-06) | AC Request (04) / Ground when on (05-06) |
| D17 | Main Relay (04) / DI 3 (05-06) | Ground when on (04) / AC Request (05-06) | D25 | An Volt 7 | Rear Oxy Signal |

- **Supplies**: +14V Out - AVCS Solenoid: A 18, 19; +14V Main Relay - ECU Power: B 5, 6; +5V Out: C 15, 16; +14V
  EThrottle - From EThrottle Relay: D 6.
- **Grounds**: Ground: A 6, 25; B 1, 4, 12; D 3, 7; Ground (Signal): A 34; C 35; D 1, 2; Ground (Cams): B 22;
  Ground (Crank Shield): B 31; Ground (AFM): C 31; Ground (AFM Shield): C 32; Ground (Knock Shield): C 33; Ground
  (APS): C 34; Ground (Shield): D 31.
- **nc with a named factory wire**: A16 Cruise Set Light; C8 Brake NO.
- **nc**: A 2-5, 7, 12, 13, 20-22, 24, 26, 27, 30, 31, 33; B 3, 7, 11, 13, 14, 19-21, 23, 28-30, 32, 34; C 1, 2,
  19-21, 24, 30; D 11-13, 18-24, 26-30.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = nc; 4 = nc; 5 = An Volt 12; 6 = nc;
  7 = An Temp 4; 8 = An Volt 11.

Notes:
- Year jumpers swap pin pairs: B26/B27 (pump speed and vehicle speed), D14/D15 (ignition switch) and D16/D17
  (main relay and A/C request). They must be set before installation [help: subaru_v102_pinout]
  [help: subaru_v10_ecu_bss].
- The table gives two functions for each cruise input: C10 cancel or resume, C11 set or cancel. It does not say
  which car has which [help: subaru_v102_pinout].
- **Conflict on `An Temp 3` (C12):** the pinout says fuel temperature [help: subaru_v102_pinout]; the IAT page says
  the factory IAT near the throttle body of some STI is on `An Temp 3` [help: subaru_v102_iat]. Identify the sensor
  before using it as IAT. The AFM IAT is on `An Temp 2`. Cars without a fuel temperature sensor: turn that input
  off, or the false reading affects fuelling [help: subaru_v10_known_issues].
- Which ECU: loom pins A1, A2 and A3 without wires = 2007 version, with wires = 2004-2006 version. Some 2006 cars
  need the 2007 ECU [help: subaru_v10_compat].
- The throttle is factory: motor on `Aux 9` and `Aux 10`, relay on `Ign 8` [help: subaru_v102_e-throttle].
- The page says that the diagram is a support reference and points to the dealer for specific pin information
  [help: subaru_v102_pinout].

## 2. WRXLink (07) (Subaru WRX V10, 2006-2007)

G4X. Source of the pin data: [help: subaru_v102_pinout] [img: hmfile_hash_786ae91a.png]. Same drawing as the
2004-2006 version. The page title of the table is "2006-2007".

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A6 | An Volt 1 | MAP (Factory) | A11 | DI 2 | Bank 1 (RH) Cam Position |
| A13 | Trig 1 | Trig 1 (Crank) | A15 | Knock 1 | Knock |
| A16 | An Volt 4 | Left TGV Position | A18 | An Volt 2 | TPS (Main) |
| A21 | Trig 2 | Bank 2 (LH) Cam Position | A26 | An Volt 5 | Right TGV Position |
| A28 | An Volt 3 | TPS (Sub) | A33 | An Volt 6 | Power Steer Switch |
| A34 | An Temp 1 | ECT | B4 | An Volt 7 | Rear Oxy Signal |
| B6 | Inj 6 (Aux) | Cruise Light | B12 | DI 10 | Cruise Main |
| B13 | DI 6 | Cruise Cancel OR Resume | B17 | An Temp 3 | Fuel Temperature |
| B18 | An Temp 2 | IAT from MAF | B19 | Ignition Switch | Controls Main relay |
| B20 | DI 5 | Brake (NC) | B23 | An Volt 10 | APS (Main) |
| B24 | DI 7 | Cruise Set OR Cancel | B26 | An Volt 8 | MAF Signal |
| B31 | An Volt 9 | APS (Sub) | B33 | Aux 6 (06) / nc (07) | FP Speed (06) |
| C4 | Inj 7 (Aux) | Rear Oxy Heater | C9 | Ign 6 (Aux) | AC Relay |
| C11 | Inj 8 (Aux) | CE Light | C12 | nc (06) / Aux 6 (07) | FP Speed (07) |
| C13 | DI 1 | Vehicle Speed | C18 | Ign 7 (Aux) | Engine Fan |
| C21 | Ign 8 (Aux) | E-Throttle Relay | C22 | Aux 3 | Tacho |
| C23 | DI 3 (06) / Main Relay (07) | A/C Request (06) / Ground when on (07) | C24 | Main Relay (06) / DI 3 (07) | Ground when on (06) / A/C Request (07) |
| C25 | DI 4 | Clutch Switch | C27 | CAN 2 High | |
| C29 | Ign 5 (Aux) | AC Fan | C31 | DI 9 | Neutral Signal |
| C32 | DI 8 | Start Signal | C35 | CAN 2 Low | |
| D4 | Aux 9 | EThrottle Motor + | D5 | Aux 10 | EThrottle Motor - |
| D8 | Inj 1 | Injection | D9 | Inj 2 | Injection |
| D10 | Inj 3 | Injection | D11 | Inj 4 | Injection |
| D12 | Linked to D23 | TGV wired in series | D13 | Aux 8 | Tumble Valves Close |
| D14 | Aux 1 | Bank 2 (LH) AVCS Solenoid | D16 | Aux 2 | Bank 1 (RH) AVCS Solenoid |
| D18 | Ign 1 | Ignition | D19 | Ign 2 | Ignition |
| D20 | Ign 3 | Ignition | D21 | Ign 4 | Ignition |
| D22 | Aux 7 | Tumble Valves Open | D23 | Linked to D12 | TGV wired in series |
| D27 | Aux 5 | Wastegate Solenoid | D29 | Inj 5 (Aux) | Purge Solenoid |

- **Supplies**: +14V Main Relay - ECU Power: A 7; B 2; +5V Out: A 19; +5V Out (APS Main): B 21; +5V Out (APS
  Sub): B 22; +14V EThrottle - From EThrottle Relay: C 1; +14V Out - AVCS Solenoid: D 15, 17.
- **Grounds**: Ground: A 5; D 1-3, 7, 26; Ground (Crank): A 14; Ground (Cams): A 22; Ground (Crank Shield): A 24;
  Ground (Knock Shield): A 25; Ground (Signal): A 29; B 30; C 15; Ground (O2 Shield): B 1; Ground (APS Main): B
  29; Ground (AFM): B 34; Ground (AFM Shield): B 35; Ground (Shield): C 6.
- **nc with a named factory wire**: B3 Cruise Set Light; B5 +12V constant; B8 Front O2 Signal -; B9 Front O2
  Signal +; B10 Fuel Level Sensor; B28 brake NO; B32 Fuel Tank Pressure; C2 Front O2 Heater; C3 Front O2 Heater.
- **nc**: A 1-4, 8-10, 12, 17, 20, 23, 27, 30-32; B 7, 11, 14-16, 25, 27; C 5, 7, 8, 10, 14, 16, 17, 19, 20, 26,
  28, 30, 33, 34; D 6, 24, 25, 28, 30, 31.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 11; 4 = Aux 13; 5 = An Volt 11; 6 = Aux 12;
  7 = An Temp 4; 8 = Aux 11.

Notes:
- Year jumpers swap B33/C12 (pump speed on `Aux 6`) and C23/C24 (main relay and A/C request) between 2006 and
  2007 [help: subaru_v102_pinout] [help: subaru_v10_ecu_bss].
- The pin letters do not match the 2004-2006 table: the same function sits in another plug (for example `Trig 1`
  on A13, not B10) [help: subaru_v102_pinout].
- **Conflict on `An Temp 3` (B17):** fuel temperature in this table, factory IAT of some STI on the IAT page
  [help: subaru_v102_pinout, subaru_v102_iat]. See the note under WRXLink (04).
- Which ECU: loom pins A1, A2 and A3 without wires = 2007 version, with wires = 2004-2006 version. Some 2006 cars
  need the 2007 ECU [help: subaru_v10_compat].
- The throttle is factory: motor on `Aux 9` and `Aux 10`, relay on `Ign 8` [help: subaru_v102_e-throttle].
- The page says that the diagram is a support reference and points to the dealer for specific pin information
  [help: subaru_v102_pinout].

## 3. WRXLink (11) (Subaru WRX V11 and VA, not USDM pinout)

G4X. Source of the pin data: [help: wrx11_pinout] [img: hmfile_hash_786ae91a.png]. Plugs A (34), B (35), C (35)
and D (31).

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A4 | An Temp 3 | IAT | A6 | An Volt 1 | MAP |
| A11 | DI 1 | R/H Intake Cam Sensor | A12 | DI 3 | R/H Exhaust Cam Sensor |
| A13 | Trig 1 | Crank Sensor | A15 | Knock 1 | Knock Sensor |
| A16 | An Volt 4 | Left TGV Pos (Jumper dependent) | A18 | An Volt 2 | TPS (Main) |
| A21 | Trig 2 | L/H Intake Cam Sensor | A26 | An Volt 5 | Right TGV Pos (Jumper dependent) |
| A28 | An Volt 3 | TPS (Sub) | A31 | DI 2 | L/H Exhaust Cam Sensor |
| A33 | An Volt 6 | Power Steer Sw | A34 | An Temp 1 | ECT |
| B4 | An Volt 7 | Rear O2 Signal (Jumper dependent) | B12 | DI 10 | Cruise Main Sw |
| B13 | DI 6 | Start Signal | B18 | An Temp 2 | MAF Temp |
| B19 | Ignition Sw | Used to Control Main Relay | B20 | DI 5 | Brake Sw NC |
| B23 | An Volt 10 | APS (Main) | B24 | An Volt 11 | Cruise Switches |
| B26 | An Volt 8 | MAF (Jumper dependent) | B31 | An Volt 9 | APS (Sub) |
| C4 | Inj 7 (Aux) | Rear O2 Heater | C9 | Ign 6 (Aux) | AC Relay |
| C11 | Aux 11 | CE Light | C12 | Aux 6 | Fuel Pump Speed |
| C18 | Ign 7 (Aux) | Sub Fan Relay | C20 | Aux 12 | Starter Relay |
| C21 | Aux 13 | E-Throttle Relay | C22 | Ign 8 (Aux) | Tacho |
| C23 | Main Relay Control | Triggered by B19 | C24 | DI 7 | AC Request (2007-2011) |
| C25 | DI 4 | Clutch Sw | C27 | CAN2 H | |
| C29 | Ign 5 (Aux) | Main Fan Relay | C31 | DI 9 | Neutral Sw |
| C32 | DI 8 | 2nd Start Signal | C35 | CAN2 L | |
| D4 | Aux 9 | E-Throttle Motor + | D5 | Aux 10 | E-Throttle Motor - |
| D8 | Inj 1 | Injection | D9 | Inj 2 | Injection |
| D10 | Inj 3 | Injection | D11 | Inj 4 | Injection |
| D12 | Linked to Pin D23 | L/H TGV Motor + | D13 | Aux 8 | L/H TGV Motor - |
| D14 | Aux 1 | L/H Intake AVCS Solenoid | D16 | Aux 2 | R/H Intake AVCS Solenoid |
| D18 | Ign 1 | Ignition | D19 | Ign 2 | Ignition |
| D20 | Ign 3 | Ignition | D21 | Ign 4 | Ignition |
| D22 | Aux 7 | R/H TGV Motor + | D23 | Linked to Pin D12 | R/H TGV Motor - |
| D24 | Aux 4 | R/H Exhaust AVCS Solenoid | D27 | Aux 5 | Wastegate Solenoid |
| D29 | Aux 14 | Purge Solenoid | D30 | Aux 3 | L/H Exhaust AVCS Solenoid |

- **Supplies**: +14V - ECU Power: A 7; B 2; +5V Out: A 19; +5V Out (APS Main): B 21; +5V Out (APS Sub): B 22;
  +14V E-Throttle: C 1; +14V Out - L/H Intake AVCS Solenoid: D 15; +14V Out - R/H Intake AVCS Solenoid: D 17;
  +14V Out - R/H Exhaust AVCS Solenoid: D 25; +14V Out - L/H Exhaust AVCS Solenoid: D 31.
- **Grounds**: Ground: A 5, 29; B 30; C 6, 14, 15; D 1-3, 7, 26; Ground (Crank Sensor): A 14; Ground (Cam
  Sensor): A 22; Ground (Crank Shield): A 24; Ground (Knock Shield): A 25; Ground (O2 Shield): B 1; Ground (APS
  Main): B 29; Ground (MAF): B 34; Ground (MAF Shield): B 35; Ground (Ignition): D 6.
- **nc with a named factory wire**: B5 Constant +12V; B8 Front O2 Signal -; B9 Front O2 Signal +; B28 Brake Sw
  NO; C2 Front O2 Sensor Heater; C3 Front O2 Sensor Heater; C10 Alternator Control; C19 Secondary Air Valve.
- **nc**: A 1-3, 8-10, 17, 20, 23, 27, 30, 32; B 3, 6, 7, 10, 11, 14-17, 25, 27, 32, 33; C 5, 7, 8, 13, 16, 17,
  26, 28, 30, 33, 34; D 28.
- **Expansion connector**: 1 = Aux 16; 2 = DI 11; 3 = An Temp 4; 4 = Knock 2; 5 = Inj 6; 6 = Inj 5; 7 = +5V Out;
  8 = Ground; 9 = +14V Out; 10 = nc; 11 = +5V; 12 = Ground; 13 = An Volt 8 (by jumper); 14 = An Volt 7 (by
  jumper); 15 = An Volt 5 (by jumper); 16 = An Volt 4 (by jumper).
- **One channel on several pins**: An Volt 4 = A16, Expansion 16; An Volt 5 = A26, Expansion 15; An Volt 7 = B4,
  Expansion 14; An Volt 8 = B26, Expansion 13.

Notes:
- Four jumpers move `An Volt 4`, `An Volt 5`, `An Volt 7` and `An Volt 8` from the main header to the expansion
  connector [help: wrx11_pinout] [help: wrx11_bss].
- `An Volt 6` (A33) and `An Volt 11` (B24) have pull-ups and are no normal analog inputs [help: wrx11_pinout].
- `Ign 8` has a pull-up and is not usable for ignition. The note says pin C19; the table has it on C22 as tacho
  [help: wrx11_pinout].
- `Inj 8` is not exposed, so staged injection works only with group secondaries [help: wrx11_pinout].
- The A/C request comes in as `CAN DI 5` instead of `DI 7` on 2015 and later cars [help: wrx11_pinout].
- WRX11 or WRX11USDM: wires in plug B134 positions 1, 2 and 3 mean USDM, none mean WRX11
  [help: subaru_v11_compat].
- **Conflict**: the throttle page for the 04, 07 and 11 ECUs names `Ign 8` as throttle relay
  [help: subaru_v102_e-throttle]; on this ECU the pinout has the relay on `Aux 13` and the tacho on `Ign 8`
  [help: wrx11_pinout].
- Pin C32 (`DI 8`) is a second start signal next to B13 (`DI 6`) [help: wrx11_pinout].

## 4. WRX11USDM (Subaru WRX STI, USA and Canada)

G4X. Source of the pin data: [help: wrx11_pinout] [img: hmfile_hash_786ae91a.png]. Same drawing as the WRX11. The
page title of the table is "WRX11 USDM Pinout".

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A1 | Aux 9 | E-Throttle Motor + | A2 | Aux 10 | E-Throttle Motor - |
| A10 | Inj 1 | Injection | A11 | Inj 2 | Injection |
| A12 | Inj 3 | Injection | A13 | Inj 4 | Injection |
| A14 | Aux 3 | L/H Exhaust AVCS Solenoid | A15 | Aux 4 | R/H Exhaust AVCS Solenoid |
| A16 | Aux 1 | L/H Intake AVCS Solenoid | A18 | An Volt 2 | TPS (Main) |
| A21 | Ign 1 | Ignition | A22 | Ign 2 | Ignition |
| A23 | Linked to Pin A26 | L/H TGV Motor + | A24 | Aux 8 | L/H TGV Motor - |
| A25 | Aux 7 | R/H TGV Motor + | A26 | Linked to Pin A23 | R/H TGV Motor - |
| A27 | Aux 2 | R/H Intake AVCS Solenoid | A28 | An Volt 3 | TPS (Sub) |
| A31 | Ign 3 | Ignition | A32 | Ign 4 | Ignition |
| A33 | Aux 5 | Wastegate Solenoid | B6 | Aux 16 | Rear O2 Heater |
| B9 | DI 4 | Clutch Sw | B11 | Ign 7 (Aux) | Sub Fan Relay |
| B12 | Ign 5 (Aux) | Main Fan Relay | B13 | Main Relay Control | Triggered by C30 |
| B15 | Ign 8 (Aux) | Tacho | B17 | Aux 13 | E-Throttle Relay |
| B23 | An Volt 10 | APS (Main) | B26 | Aux 12 (also on B32) | Starter Relay |
| B31 | An Volt 9 | APS (Sub) | B32 | Aux 12 (also on B26) | Accessory Cut Request |
| B33 | Aux 11 | CE Light | B35 | Ign 6 (Aux) | AC Relay |
| C7 | DI 6 | AC Pressure Sw | C12 | An Volt 11 | Cruise Switches |
| C13 | DI 10 | Cruise Main Sw | C15 | DI 5 | Brake Sw NC |
| C16 | DI 8 | Start Signal | C17 | CAN2 H | |
| C20 | An Volt 7 | Rear O2 Signal (Jumper dependent) | C22 | An Volt 8 | MAF (Jumper dependent) |
| C28 | CAN2 L | | C29 | DI 7 | AC Request (2007-2011) |
| C30 | An Volt 12 | Ignition Sw, Used to Control Main Relay | C31 | An Temp 2 | IAT |
| C33 | Aux 6 | Fuel Pump Speed | C35 | DI 9 | Neutral Sw |
| D2 | Knock 1 | Knock Sensor | D6 | Aux 14 | Purge Solenoid |
| D10 | An Volt 4 | Left TGV Pos (Jumper dependent) | D11 | An Volt 5 | Right TGV Pos (Jumper dependent) |
| D16 | Trig 2 | L/H Intake Cam Sensor | D17 | Trig 1 | Crank Sensor |
| D20 | An Volt 1 | MAP | D22 | An Temp 1 | ECT |
| D23 | DI 3 | R/H Exhaust Cam Sensor | D24 | DI 1 | R/H Intake Cam Sensor |
| D28 | An Volt 6 | Power Steer Sw | D29 | DI 2 | L/H Exhaust Cam Sensor |

- **Supplies**: +14V Out - AVCS Solenoid: A 5, 7, 17, 34; +5V Out: A 19; +14V E-Throttle: B 7; +5V Out (APS
  Main): B 21; +5V Out (APS Sub): B 22; +14V - ECU Power: C 1; D 7.
- **Grounds**: Ground: A 3, 4, 6; C 4; D 1, 3; Ground (Sensor): A 29; B 30; Ground (APS Main): B 29; Ground (O2
  Shield): C 9; Ground (MAF Shield): C 10; Ground (MAF): C 11; Ground (Knock Shield): D 8; Ground (Crank Sensor):
  D 25; Ground (Cam Sensor): D 30; Ground (Crank Shield): D 31.
- **nc with a named factory wire**: B4 ELCM/Evap Valve; B8 Sec Air Valve Relay 1; B10 FP Diag; B14 OBD2/SSM; B20
  Sec Air Valve Relay 2; B24 Immobiliser Signal; B25 Immobiliser Signal; B27 Sec Air Pump Relay; B34 Starter Cut
  Relay; C2 Constant +12V; C3 Brake NO; C18 Front O2 Signal -; C19 Front O2 Signal +; C21 ELCM Pressure Signal;
  C23 Fuel Temperature; C27 Starter Active; C34 Delivery Mode Fuse; D9 Sec Air Pipe Pressure; D12 Blow-by/leak
  diag; D15 Purge Valve 1; D27 ELCM Pump.
- **nc**: A 8, 9, 20, 30; B 1-3, 5, 16, 18, 19, 28; C 5, 6, 8, 14, 24-26, 32; D 4, 5, 13, 14, 18, 19, 21, 26.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V; 3 = An Temp 4; 4 = An Temp 3; 5 = An Volt 4 (by jumper);
  6 = An Volt 5 (by jumper); 7 = An Volt 7 (by jumper); 8 = An Volt 8 (by jumper); 9 = Ground (Signal); 10 = +5V;
  11 = Knock 2; 12 = DI 11; 13 = Inj 5; 14 = Inj 6; 15 = Inj 7; 16 = Inj 8.
- **One channel on several pins**: Aux 12 = B26, B32; An Volt 7 = C20, Expansion 7; An Volt 8 = C22, Expansion 8;
  An Volt 4 = D10, Expansion 5; An Volt 5 = D11, Expansion 6.

Notes:
- Four jumpers move `An Volt 4`, `An Volt 5`, `An Volt 7` and `An Volt 8` from the main header to the expansion
  connector [help: wrx11_pinout] [help: wrx11_bss].
- `An Volt 6` and `An Volt 11` have pull-ups and are no normal analog inputs [help: wrx11_pinout]. The note gives
  their pins as A33 and B24, copied from the WRX11; in this table they are D28 and C12.
- `Ign 8` has a pull-up and is not usable for ignition [help: wrx11_pinout]. The note says C19; the table has it
  on B15 as tacho.
- `Inj 5`-`Inj 8` are on the expansion connector for sequential staged injection [help: wrx11_pinout].
- The A/C request comes in as `CAN DI 5` instead of `DI 7` on 2012 and later cars [help: wrx11_pinout].
- `Aux 16` (rear O2 heater): low disables the heater, floating enables it [help: wrx11_pinout].
- The main relay follows the ignition switch on C30, which is also readable as `An Volt 12` [help: wrx11_pinout].
- The throttle relay is `Aux 13` (B17); see the conflict under WRX11.

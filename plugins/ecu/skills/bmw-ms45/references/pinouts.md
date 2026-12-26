# BMW MS45: pinouts

Contents (read only the section you need):

- Sources and where they disagree
- X60001 power (9 pin)
- X60002 lambda, gearbox CAN, main relay (24 pin)
- X60003 engine (52 pin)
- X60004 vehicle (40 pin)
- X60005 ignition (9 pin)
- Unused pins
- Logging, wideband and added sensors
- Flaws to look for

## Sources and where they disagree

Five connectors, X60001 to X60005. Both MS45.0 and MS45.1 unless the pin says otherwise. Tables follow [wiki: Siemens MS45 Pinout] and [pdf: MS45.X_Pinout_v1.0], which give the same pin, signal name and wire colour on every pin except X60004 pin 1. Colours come from E46 wiring diagrams; pins differ between M54 and M56 and between MS45.0 and MS45.1 [wiki: Siemens MS45 Pinout]. No source gives an E60 pinout. Check an E60 against its own diagram.

Disagreements and errors:

| Pin | What differs | Use |
| --- | --- | --- |
| X60002 3, 4 | PDF description says 3 = CAN high, 4 = CAN low; names say `D_CAN_L`, `D_CAN_H` | 3 = low (GE/BR), 4 = high (GE/SW). Same as [wiki: CanTCU Integration#Integration] |
| X60002 23 | wiki: main relay control; PDF: "supply terminal 87" | relay control output (`S_HR`, DME relay) |
| X60003 45 | PDF: "rear seat heating relay" on `M_TOEL` | oil temperature sensor ground |
| X60003 8, 27, 28; X60004 10; X60002 20-22 | wiki type column has the direction wrong or says Ground | injector 6 and pump relay are outputs, the sensor pins inputs |
| X60003 42, 43 | [wiki: Siemens MS45 PCB Components] puts the throttle motor on 43 and 44 | 42, 43. Both pinouts agree and 44 is the oil temperature signal |
| X60004 1 | only the wiki fills it (Z4 sport button) | Z4 MS45.0 only. The switch `lc_var_sof_swi` is 1 in the 18 BO images `0A*`, `0B*`, `0C*`, 0 in all others [xdf450: lc_var_sof_swi]; [bin: 4560BO*, 4570LO*] |
| X60004 30 | wiki text "leakage pump", PDF "leakage valve", name `S_DMTLV` | valve; the pump is pin 20 |

[wiki: Siemens MS45.0 Pinout] is partial: X60002 and X60003 are empty. Its X60001, X60004 and X60005 rows differ from the above:

- X60004 20 is a 0-5 V DMTL input (above: pump output, "MS45.1 only"); 30 is the DMTL pump (above: valve); 34 is a fuel cap switch input (above: empty).
- It fills secondary air MAF pins 5 and 15 and does not say they are MS45.1 only. The same wiki says only MS45.1 has a MAF in the secondary air system [wiki: Siemens MS45].
- It lacks pins 1, 2, 19, 21, 25, 31, 35 and 40. It calls pin 26 "terminal 15 supply" from fuse F29 and limits the exhaust flap to M54B25xi and M54B30.

"DMTL only on MS45.1" does not fit the images: nine 4560BO00 calibrations have `c_conf_dmtl` = 1 [bin: 4560BO00S0BK2O, 4560BO00S0CH2R, 4560BO00S0CO0R, 4560BO00S0KK2B, 4560BO00S0KK4B, 4560BO00S0LK2B, 4560BO00S0LK4B, 4560BO00S0NK2B, 4560BO00S0NK4B]. Ring out pins 20 and 30 on a US MS45.0 car before relying on either table [assumed: those are US calibrations].

## X60001 power (9 pin)

| Pin | Name | Wire | Function |
| --- | --- | --- | --- |
| 1 | U_15 | 0.5 GN | from the injector relay |
| 3 | D_TXD2 | 0.5 WS/VI | K-line to gearbox controller |
| 4 | 31E | 1.5 BR/OR | ground, E-box support point |
| 5, 6 | 31L | 1.5 BR | ground |
| 7 | 30H | 1.5 RT | permanent B+ |
| 8 | U_HR | 1.0 RT/WS/GE | switched supply from engine electronics fuse carrier |

## X60002 lambda, gearbox CAN, main relay (24 pin)

| Pin | Name | Wire | Function |
| --- | --- | --- | --- |
| 1, 2 | T_LHV1, T_LHV2 | 0.5 GN | heater, pre-cat sensor 1, 2 (ground switched) |
| 6, 12 | T_LHH1, T_LHH2 | 0.5 BR | heater, post-cat sensor 1, 2 |
| 3, 4 | D_CAN_L, D_CAN_H | 0.5 GE/BR, GE/SW | gearbox CAN low, high (AT and SMG) |
| 7, 9 | M_LSV1, M_LSV2 | 0.5 SW | pre-cat 1, 2 negative signal |
| 10, 8 | M_LSH1, M_LSH2 | 0.5 SW | post-cat 1, 2 negative signal |
| 13, 15 | I_LSVP1, I_LSVP2 | 0.5 BL | pre-cat 1, 2 signal, MS45.1 only |
| 16, 14 | A_LSH1, A_LSH2 | 0.5 GE | post-cat 1, 2 signal |
| 19, 21 | A_LSVP1, A_LSVP2 | 0.5 OR | pre-cat 1, 2, MS45.1 only |
| 20, 22 | A_LSVR1, A_LSVR2 | 0.5 GE | pre-cat 1, 2 signal line |
| 23 | S_HR | 0.5 BR/SW | main relay control |

Sensor 1 is bank 1 (cylinders 1-3) [assumed: BMW numbering / heater pin traced to the sensor].

## X60003 engine (52 pin)

| Pin | Name | Wire | Function |
| --- | --- | --- | --- |
| 1 | A_HFM | 0.5 GE | MAF signal |
| 4 | U_HFMREF | 0.5 RT/GN | MAF supply (reference) |
| 14 | M_ANALOG | 0.5 SW | MAF analogue ground |
| 27 | A_TANS | 0.5 GE/BL | intake air temperature (in the MAF) |
| 3, 37 | P_KWG, M_KWG | 0.5 GE, 0.5 BR | crankshaft signal, ground |
| 29, 36 | P_NWGE1, M_NWGE1 | 0.5 GE, 0.5 BR | camshaft sensor I signal, ground |
| 30, 49 | P_NWGA1, M_NWGA1 | 0.5 GE, 0.5 BR | camshaft sensor II signal, ground |
| 28, 35 | A_TMOT, M_TMOT | 0.5 BR/RT, GR/BR | coolant temperature signal, ground |
| 44, 45 | A_TOEL, M_TOEL | 0.5 RT/BL, GR/BR | oil temperature signal, ground |
| 50 | F_OLN | 0.5 GR/BL | oil level sensor |
| 16 | S_OLD | 0.5 BR/GN | oil pressure switch |
| 46, 33 | A_KS1A, A_KS1B | 0.5 GE, 0.5 SW | knock sensor 1 |
| 47, 34 | A_KS2A, A_KS2B | 0.5 GN, 0.5 BR | knock sensor 2 |
| 31, 32 | A_DKG1, A_DKG2 | 0.5 BR/VI, BR/BL | throttle position 1, 2 |
| 5, 15 | U_DKG, M_DKG | 0.5 BR/WS, BR/GR | throttle sensor supply, ground |
| 42, 43 | T_MDK1, T_MDK2 | 0.75 GR/WS, BR/SW | throttle motor |
| 13, 6, 26 | P_EVZ1, 2, 3 | 0.75 BR/WS, BR/RT, BR/GE | injectors 1, 2, 3 |
| 7, 11, 8 | P_EVZ4, 5, 6 | 0.75 BR/BL, BR/GN, BR/VI | injectors 4, 5, 6 |
| 10 | T_NWE1 | 0.5 GN/BL | intake VANOS solenoid |
| 9 | T_NWA1 | 0.5 GN/VI | exhaust VANOS solenoid |
| 12 | S_KFK | 0.5 GR/BR | map thermostat heater |
| 19 | D_BSD | 0.5 BL | alternator serial line |
| 21 | T_TEV | 0.5 BR | tank vent (purge) valve |
| 22, 23 | T_LLFSS, T_LLFSO | 0.5 WS/GN, WS/GE | idle actuator |
| 39 | S_SLV | 0.5 BR/WS | secondary air valve |
| 40 | S_DISA | 0.5 BR/BL | DISA valve |
| 38, 51 | D_LOCANH, D_LOCANL | 0.5 SW, 0.5 GE | LOCAN terminating resistor, M56 only |

## X60004 vehicle (40 pin)

| Pin | Name | Wire | Function |
| --- | --- | --- | --- |
| 1 | A_FDC1 | SW/RT/GE | sport button, Z4 MS45.0 only (wiki only) |
| 2 | S_DMTLH | SW/RT | DMTL heater, MS45.1 |
| 3 | S_SLP | BR/BL | secondary air pump relay |
| 4 | T_ELUE | SW/GN | electric fan (PWM) |
| 5, 15 | M_SHFM, A_SHFM | SW/GE, SW/RT | secondary air MAF ground, signal (MS45.1) |
| 7, 8, 9 | M_FWG1, A_FWG1, U_FWG1 | BR/GN, WS, GE | pedal sensor 1 ground, signal, supply |
| 12, 13, 14 | M_FWG2, A_FWG2, U_FWG2 | BR, WS/GN, GE/GN | pedal sensor 2 ground, signal, supply |
| 10 | S_EKP | SW/VI | fuel pump relay |
| 17 | TD | SW | engine speed output to OBD socket |
| 18 | S_AKL | GR/VI | exhaust flap solenoid |
| 19 | S_EBOXL | BR/OR | E-box fan |
| 20 | S_DMTLP | BR/BL | DMTL pump, MS45.1 |
| 30 | S_DMTLV | SW/GN | DMTL valve, MS45.1 |
| 21 | S_GLF | BR/WS | radiator shutter solenoid |
| 22 | F_DFAHR | WS/GN | rear right wheel speed, processed |
| 23 | S_KUP | BL/BR | clutch switch |
| 24, 28 | S_BLS, S_BLTS | BL/RT, BR/GR | brake light switch, brake light test switch |
| 25 | S_EAC | BL/GE | EAC sensor, M56 only |
| 26 | 15 | GN/SW | terminal 15 wake-up |
| 27 | FGRS | BL/SW | steering wheel buttons data line |
| 29 | S_KOREL | SW/BL | AC compressor relay |
| 31, 35 | D_LOCANL, D_LOCANH | GN, BL/GN | LOCAN to fuel pump control (EKPS), M56 only |
| 32 | D_TXD2 | WS/VI | K-line to OBD socket |
| 33 | D_EWS | SW/VI | immobiliser data line (EWS or CAS) |
| 36, 37 | D_CAN_H, D_CAN_L | GE/RT, GE/BR | vehicle CAN high, low |
| 38, 39 | M_TKA, A_TKA | SW/GN, SW/GR | radiator outlet temperature ground, signal |
| 40 | S_START | GE/BR | start signal from CAS, not used on E46 |

The wheel speed wire comes from connector X10186 [wiki: Siemens MS45 Pinout]. MS45.1 has the second CAN (LOCAN) and wideband hardware; MS45.0 boards leave them unpopulated [wiki: Siemens MS45 PCB Components].

## X60005 ignition (9 pin)

| Pin | Function | Wire |
| --- | --- | --- |
| 6, 7, 4 | coil 1, 2, 3 (`P_ZSZ1` to `3`) | 1.5 SW/WS, SW/RT, SW/GE |
| 8, 1, 9 | coil 4, 5, 6 (`P_ZSZ4` to `6`) | 1.5 SW/BL, SW/RT/WS, SW/VI |
| 5 | ground 31L, E-box support point | 2.5 BR |

## Unused pins

Empty in both full sources. Whether the board routes them anywhere is not known.

| Connector | Empty pins |
| --- | --- |
| X60001 | 2, 9 |
| X60002 | 5, 11, 17, 18, 24 |
| X60003 | 2, 17, 18, 20, 24, 25, 41, 48, 52 |
| X60004 | 6, 11, 16, 34 (34: see the fuel cap switch note) |
| X60005 | 2, 3 |

## Logging, wideband and added sensors

- The sport button input X60004 1 is analogue: valid 0.6 to 4.0 V, on between 1.2 and 2.5 V [xdf450: c_v_sof_swi_*]. Only the button uses it.
- No source shows a free analogue input, a patch that reads one, or a boost or MAP sensor input on MS45. Do not promise a tuner an added sensor on the DME.
- Extra sensors (boost, fuel pressure, lambda, EGT) go to an external logger or gauge. Sync with a DME log on engine speed [assumed: working method].
- MS45.1 reads wideband pre-cat sensors (Bosch LSU 4.2 on CJ120 controllers) [wiki: Siemens MS45 PCB Components]. MS45.0 is narrowband [wiki: Siemens MS45#Fuel Injection Maps]: full load fuelling on it needs an external wideband. Put it in the exhaust in an extra bung, not in place of a control sensor.
- Signals that exist and are electrically interesting: post-cat inputs `A_LSH1/2` (0-1 V class), secondary air MAF input `A_SHFM` (MS45.1, free only if that sensor is gone). Feeding another signal into them changes diagnosis and, for the post-cat sensors, lambda trim. No MS45 source tests this [assumed: unused without a definition item and a bench test].
- `TD` (X60004 17) gives an engine speed signal for external loggers.
- K-line (X60004 32) is the diagnosis and logging port; see [logging.md](logging.md).

## Flaws to look for

- A wiring change planned from the MS45.0 page alone: it is incomplete.
- MS43 pin numbers assumed for an MS45 swap. Use only the tables above.
- Gearbox CAN wired with high and low swapped because of the PDF descriptions.
- MS45.1 wideband pins expected on an MS45.0 DME.

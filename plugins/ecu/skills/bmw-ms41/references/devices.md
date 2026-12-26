# BMW MS41: purge, leak test, secondary air, flap, A/C, fuel pump, gearbox coding

Contents (read only the section you need):

- Control bytes
- Gearbox coding
- Canister purge
- Fuel tank leak test
- Secondary air
- Exhaust flap
- A/C compressor
- Fuel pump
- Running losses valve
- Spark plug cleaning
- Flaws to look for
- What a log shows

Component descriptions from the BMW training document are for US MS41.1 and MS41.2 cars. Fault codes are in [dtc.md](dtc.md).

## Control bytes

All families: five bytes at calibration offsets 0x04 to 0x08. Each has a raw "Byte n" item and switch views with state names. [dio: ID41/Byte 4, ID41/Byte 5, ID41/Byte 6 - O2 Feedback, ID41/Byte 7, ID41/Byte 8] Values per image, hexadecimal [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]:

| Image | Byte 4 | Byte 5 | Byte 6 | Byte 7 | Byte 8 |
| --- | --- | --- | --- | --- | --- |
| ID41-328i | 26 | AC | 1C | 09 | 0F |
| ID59 | 26 | AC | 08 | 09 | 8F |
| ID42-alpina | 26 | AB | 14 | 09 | 25 |
| ID60-328i | 26 | EC | 14 | 09 | 1E |
| ID60-528i | 30 | EC | 14 | 09 | 26 |
| ID12-M3 | 26 | C0 | 14 | 09 | 16 |

The ID59 image has byte 8 bit 7, "EWS removed", set: it is not a factory immobiliser state [assumed: a collector's or tool edit / compare a second ID59 read].

Bits that matter for this page. The names are Diolum's.

| Byte, bit | Name | Families |
| --- | --- | --- |
| 4, 0 and 1 | A/C request and switch inputs not inverted | all |
| 4, 2 | A/C switch input used for the idle speed (bit 3 = 0) | all |
| 4, 4 | A/C pressure sensor instead of the inputs | all |
| 4, 5 | VANOS present (bits 6 and 7 = 0) | all |
| 6, 5 | CAN monitoring forced on | all |
| 7, 0 | ABS/ASC interface by wires (bits 1 and 2 = 0) | all |
| 7, 2 | CAN monitoring on, no ABS/ASC wire interface | all |
| 7, 3 | canister purge active | all |
| 8, 2 | idle valve diagnosis | all |
| 8, 3 | exhaust flap (DTC 52) | all |
| 8, 0 | MIL not driven by the OBD logic | ID42, ID60, ID12, ID85 |
| 8, 1 | faster confirmation of flagged faults | ID42, ID60, ID12, ID85 |
| 8, 4 | OBD-II on plus EVAP leak test | ID42, ID60, ID12 |
| 8, 5 | OBD-II on plus purge flow test (bit 4 = 0) | ID42, ID60, ID12 |
| 8, 6 | OBD-II on | ID42, ID60, ID12 |

[dio: ID41/Byte 4 - A/C and VANOS - Bits (new), ID41/Byte 6 - CAN Monitoring / EWS Input (new), ID41/Byte 7 - ABS/ASC / Purge / CRC (new), ID41/Byte 8 - OBD / EWS (new), ID42/Byte 8 - OBD / EWS (new), ID60/Byte 8 - OBD / EWS (new), ID12/Byte 8 - OBD / EWS (new)] ID85 names bits 4, 5 and 6 all "OBD-II on + canister purge" [dio: ID85/Byte 8 - OBD / EWS (new)].

Read with these names, the images fit the cars. ID60-328i and ID12-M3 run the leak test (bit 4), ID60-528i and ID42-alpina the purge flow test (bit 5). The flap bit is set in ID41-328i, ID59 and ID60-328i and clear in ID60-528i, ID42-alpina and ID12-M3; the training document shows the flap on the E36 only. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] [train: 79, 103] The 528i byte 4 value 30 is the state "VANOS + A/C with pressure sensor" [dio: ID60/Byte 4 - A/C and VANOS (new)].

Byte 7 bit 4 disables the calibration checksum check, and byte 6 sets the lambda sensors: [flashing.md](flashing.md), [lambda.md](lambda.md).

## Gearbox coding

All families. The state names of byte 5, "Byte 5 - Transmission (new)", are the same in all seven [dio: ID41/Byte 5 - Transmission (new), ID43/Byte 5 - Transmission (new), ID59/Byte 5 - Transmission (new), ID42/Byte 5 - Transmission (new), ID60/Byte 5 - Transmission (new), ID12/Byte 5 - Transmission (new), ID85/Byte 5 - Transmission (new)]:

| Value | State |
| --- | --- |
| 0x80, 0xC0 | manual gearbox |
| 0xAB, 0xEB | automatic, gearbox control on CAN |
| 0xAC, 0xEC | auto-detection |
| 0x00, 0x2B, 0x2C | manual, automatic, auto-detection, **no knock control** |

Bit 7 is "Knock control active" in all seven families [dio: ID41/Byte 5 - Options (new), ID43/Byte 5 - Options (new), ID59/Byte 5 - Options (new), ID42/Byte 5 - Options (new), ID60/Byte 5 - Options (new), ID12/Byte 5 - Options (new), ID85/Byte 5 - Options (new)]. It is set in all six images [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]. The names in this one definition are the only source [assumed: the bit does what its name says / log knock retard with the bit cleared]. A manual swap coded as 0x00 clears it. Use 0x80 or 0xC0.

Bit 6 (the C0, EB, EC set) is named "Propagation of the stored-fault state" in ID41, ID43 and ID59 and only "bit 6 set" in ID42, ID60, ID12 and ID85. Keep the bit 6 value the image came with.

The images: ID41 and ID59 auto-detect, ID42-alpina automatic, ID60 auto-detect with bit 6, ID12-M3 manual with bit 6 [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3].

A gearbox change also touches maps with separate manual and automatic versions (idle targets, VANOS load limits, and on ID12 the rev limiter): [idle.md](idle.md), [vanos.md](vanos.md), [limits.md](limits.md). On a car without the automatic's CAN partner, 216, 217 and 219 are the codes to watch [dtc.md](dtc.md).

## Canister purge

All families. The ECM grounds the purge valve. [train: 66] On the US cars it purges when lambda control is active, coolant is above 67 C and there is load. It opens in up to 16 stages and closes in 16, which takes about 6 minutes, then pauses 1 minute and starts again. It is fully open at full throttle and shut in overrun cut. [train: 79]

| Item | What it is | Value or axes |
| --- | --- | --- |
| `c_tco_min_cp` | minimum coolant | 62.25 C; ID12-M3 50.25 C [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] |
| `ip_cppwm_max__n__maf` | maximum duty, 7 rpm x 8 load, % | ID60-328i: about 1 to 7 % at 192 rpm, up to 99.6 % [bin: ID60-328i] |
| `ip_cppwm_min__n__maf`, `ip_cppwm_min_cat_var__n__maf` | minimum duty, with and without lambda control | 7 x 8 |
| `ip_cppwm_cps__cppwm` | valve duty by purge level | 5 points |
| `ip_cps_vb_add__vb` | battery correction of the duty | 8 points |
| `ip_fac_inc_cp__maf_kgh`, `ip_fac_dec_cp__maf_kgh` | purge level step up and down by air flow | 8 points |
| `ip_lam_cp__n__maf_cor` | flow limit, rpm x load | 7 x 8 |
| `c_t_cp_1`, `c_t_cp_2` | purge and adaptation phase timers | 285 s, 125 s in the images |

[xdf: c_tco_min_cp, ip_cppwm_max__n__maf, ip_cppwm_min__n__maf, ip_cps_vb_add__vb, c_t_cp_1, c_t_cp_2] [bin: ID41-328i, ID12-M3, ID60-328i] `c_t_cp_2_cat_var` is the variant without lambda control: 1200 s in ID41 and ID60, 200 s in ID42 [bin: ID41-328i, ID60-328i, ID42-alpina]. ID12 has no `_cat_var` purge items. ID59 has only the `_cat_var` titles, one table and one timer (125 s) [bin: ID59]. The lambda adaptation phase timers `c_t_ti_ad_1` share the rhythm, see [lambda.md](lambda.md).

Removing the valve: clear byte 7 bit 3 and set `c_abc_inc_cps` to 0 (DTC 68) [assumed: bit name and counter / log purge duty and code 68 after the change]. Purge vapour enters the trims, so a base fuel log is cleaner with purge off.

## Fuel tank leak test

MS41.1 and MS41.2 calibrations only. ID41 and ID43 have no leak test items; ID59 has one purge step factor "after Leak Test" and no test limits. [dio: ID59/Canister Purge - Adaptation Step Factor after Leak Test (new)]

Two hardware types:

| Type | Cars in the document | Parts | Calibration |
| --- | --- | --- | --- |
| Vacuum, engine idling at standstill | E36, Z3 | tank pressure sensor, shut-off valve, purge valve | "EVAP Leak Test - ..." items in ID42, ID60, ID12 |
| Pressure pump (LDP) | 1998 E39 | pump with reed switch, barometric pressure sensor on the 528i | "LDP - ..." items in ID85 |

[train: 65-67, 74-78] [dio: ID60/EVAP Leak Test - Leak Limit (Mode 06) (new), ID85/LDP - *] The match of ID85 to the pump car is read from the item set [assumed: LDP, baro sensor and P0441 items exist only there / identify the car of an ID85 DME].

Vacuum test conditions: no evaporative fault stored, coolant above 80 C, altitude below 2500 m, more than 360 s of purge in this drive, vehicle stopped, idle. Sequence: purge and shut-off valves closed about 8 s, read pressure rise, purge 3 s, read again, close 8 s. [train: 74-75]

LDP test: runs at cold start, pumps to about 25 mbar, decides between 38 and 63 s, done by 100 s. A stroke rate above the limit means a leak. [train: 76-78]

Limits in the ID60, ID12 and ID42 images, scaled Pa [dio: ID60/EVAP Leak Test - Large Leak Limit (Mode 06) (new), ID60/EVAP Leak Test - Leak Limit (Mode 06) (new), ID60/EVAP Leak Test - Small Leak Limit P0442 (Mode 06) (new)] [bin: ID60-328i, ID12-M3, ID42-alpina]:

| Item | Value |
| --- | --- |
| "EVAP Leak Test - Large Leak Limit (Mode 06) (new)" | 350 |
| "EVAP Leak Test - Leak Limit (Mode 06) (new)" | 200 |
| "EVAP Leak Test - Small Leak Limit P0442 (Mode 06) (new)" | 150, ID12-M3 160 |

Codes: 11 (P0451), 51 (P1403), 253 (P0446) on the vacuum type, 196, 197 on ID85 [dtc.md](dtc.md). Switch: byte 8 bit 4 (leak test), bit 5 (purge flow test instead) in ID42, ID60 and ID12 [dio: ID42/Byte 8 - OBD / EWS (new), ID60/Byte 8 - OBD / EWS (new), ID12/Byte 8 - OBD / EWS (new)]. The E39 purge flow check looks for a lambda shift, then pulses the valve at idle and watches rpm [train: 79].

## Secondary air

MS41.1 and MS41.2 only. ID41, ID43 and ID59 have no secondary air items or codes. [dio: ID41/*] [dio: ID43/*] [dio: ID59/*]

Hardware: electric pump with relay, vacuum solenoid that opens a non-return valve, pipes to both banks. [train: 72] It runs after a cold start between -10 and 40 C for about 90 s, single speed. Below -10 C it runs briefly. The front O2 sensors must go lean within about 16 s, else a fault is stored per bank (328i E36 and E39). [train: 82]

| Item, ID60/ID12/ID42 | ID60 and ID12 images | ID42 image |
| --- | --- | --- |
| "Secondary Air - Min Coolant Temperature (new)" | -9.75 C | 20.25 C |
| "Secondary Air - Max Coolant Temperature (new)" | 70.5 C | 140.2 C |
| "Secondary Air Pump - Max RPM (new)" | 4000 | 4000 |
| "Secondary Air Pump - Max Run Count (new)" | 20 | 20 |
| "Secondary Air - Bank 2 Monitor Enable (new)" | 0 | 0 |
| "Secondary Air Monitor - Fail Count Limit (new)" | 4 | 4 |

[dio: ID60/Secondary Air*] [bin: ID60-328i, ID60-528i, ID12-M3, ID42-alpina] The tables "Secondary Air Param vs ECT (new)" and "Secondary Air Param3 vs ECT (new)" hold 118 s between -9.75 and 42.75 C coolant in the ID60-328i image [bin: ID60-328i]. At -12 C both hold 2.5 s, which fits the short run below -10 C [bin: ID60-328i] [train: 82]. Their exact role is not documented. The training document names the air temperature sensor in the air meter for the temperature window, the calibration titles say coolant [train: 82].

Removing the system: codes 35 and 62 (and the monitor's 245 to 247 in the mixed list, not proven) need their parts or their step items at 0. Rustle has a switch for the pump, "Secondary Air Pump - Logic" (Enabled = eight words 0x0001, Disabled = all 0xFF), for ID60 and ID12 [rr: ID60/Secondary Air Pump - Logic, ID12/Secondary Air Pump - Logic]. It covers the 16 bytes that Diolum calls "Secondary Air Duration vs ECT (new)", 0.1 s in every cell of the images [dio: ID60/Secondary Air Duration vs ECT (new), ID12/Secondary Air Duration vs ECT (new)] [bin: ID60-328i, ID12-M3]. The two titles disagree: as a duration, 0xFFFF would mean 6553 s of running. [assumed: the table is a delay before the start / watch the pump relay on a cold start after the change] The monitor also biases fuel through "Fuel Enrichment - Additive Factor (Secondary Air Inactive) (new)" and, on ID60 and ID85, "Lambda Rich Bias - Duration after Secondary Air (new)" [dio: ID60/Fuel Enrichment - Additive Factor (Secondary Air Inactive) (new), ID60/Lambda Rich Bias - Duration after Secondary Air (new)].

## Exhaust flap

E36 cars, to meet European noise limits. A solenoid feeds vacuum to the flap: powered means closed. Closed from idle to 2500 rpm and in overrun, open when accelerating above 2500 rpm. [train: 103]

| Item | What it is | In the images |
| --- | --- | --- |
| `ip_pvs_min_ef__n__tco` ("Muffler Flap Solenoid") | throttle angle by rpm (11) and coolant (5) | at 90 C: 112.5 deg at 2464 rpm (never reached), about 47 from 2560, 0.47 from 3520. At -9.75 C 112.5 up to 4032 rpm, 0.47 from 4544. ID42-alpina has other values, 1.9 to 117 deg |
| `c_thr_hys_ef` | throttle hysteresis | 5.2 deg; ID42-alpina 0 |
| `c_t_ef_ast` | delay after start | 2 s |
| `c_vs_min_ivvt` | minimum speed by its title "Exhaust Flap - Minimum Vehicle Speed (new)"; the name says VANOS | 0 km/h |

[xdf: ip_pvs_min_ef__n__tco, c_thr_hys_ef, c_t_ef_ast, c_vs_min_ivvt] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] Above the table's throttle angle the flap opens. All cells 0 keep it open at all times. [rr: ID60/Muffler Flap Solenoid]

Flap removed: byte 8 bit 3 is the flap's switch ("Exhaust flap (DTC 52)") [dio: ID41/Byte 8 - OBD / EWS (new)]. Or set `c_abc_inc_ef` to 0.

## A/C compressor

All families. The climate control asks through the refrigerant pressure switches; the DME switches the compressor relay, adjusts spark and idle, and drops the compressor at wide open throttle at low speed. [train: 99]

| Item | What it is | ID41-328i | ID12-M3 | ID60-328i | ID60-528i |
| --- | --- | --- | --- | --- | --- |
| `c_accin_dly_1` | WOT cut-off time, s | 10 | 7 | 10 | 4 |
| `c_accin_dly_4` | cut-off at start, s | 0.2 | 0.2 | 0.2 | 3 |
| `c_vs_max_accin` | WOT cut-off below this speed, km/h | 15 | 230 | 15 | 15 |
| `c_vs_max_accin_cat_var` | same, no lambda control | 130 | no item | 130 | 130 |
| "AC - WOT Cut-off Re-trigger Lockout (new)" | s | no item | 24 | 24 | 15 |
| "AC - Compressor Restart Inhibit Time (new)" | s | no item | 0.1 | 6.2 | 3 |

[xdf: c_accin_dly_1, c_accin_dly_4, c_vs_max_accin, c_vs_max_accin_cat_var] [bin: ID41-328i, ID12-M3, ID60-328i, ID60-528i] The ID42-alpina image has 15 for both speeds. The ID12-M3 image drops the compressor at full throttle at nearly any speed.

- `ip_accin_dly_2__n` and `ip_accin_dly_3__n` are on and off delays by rpm: 0.36 to 0.05 s and 0.25 to 0.01 s in ID60-328i [bin: ID60-328i].
- ID43 alone has "AC - Compressor Cut-off ECT (ID43) (new)" with hysteresis [dio: ID43/AC - Compressor Cut-off ECT (ID43) (new)]. No ID43 image, values unknown.
- Idle air pre-control and targets with A/C on: [idle.md](idle.md). Codes 74 (relay) and 16 (PWM signal): [dtc.md](dtc.md).

## Fuel pump

All families. The DME grounds the fuel pump relay. With ignition on it primes briefly; it keeps the relay on only while the crankshaft sensor gives a signal. [train: 30]

| Item | Title | In the images |
| --- | --- | --- |
| `c_t_efp_prev` | "Fuel Pump - Prime Time (Ignition On) (new)" | 1.5 s; ID12-M3 2 s; ID59 2.5 s |
| `c_t_efp` | "Fuel Pump - Run-On After Last Crank Signal (new)" | 0.1 s |

[xdf: c_t_efp, c_t_efp_prev] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] The XDF and the wiki call `c_t_efp` the delay after ignition off [xdf: c_t_efp] [wiki: Siemens MS41#Upgraded Fuel Pumps]. Diolum's title counts from the last crank signal, and the training document says the relay drops when that signal is missing [train: 30]. At 0.1 s the two readings differ only when the engine stalls with the ignition on. Code 69 is the relay. Delivery and pressure limits: [fuel.md](fuel.md) and [injectors.md](injectors.md).

## Running losses valve

US MS41.1 and MS41.2 with the 3/2 way valve. The solenoid is energised for 20 s after start to send full flow through the rail, and briefly on a detected misfire. Otherwise the surplus returns before the rail. [train: 22] Code 50 (P1145). No calibration item for the 20 s was found in any definition. A car plumbed without the valve needs "DTC 50 (P1145) - Debounce Step (new)" at 0 [dio: ID60/DTC 50 (P1145) - Debounce Step (new)].

## Spark plug cleaning

All families. Items: `c_fac_plug_cln_cycnr` (duration), `c_fac_plug_cln_dec`, `c_tco_min_plug_cln`, `c_tco_max_plug_cln` and the timing table `ip_iga_plug_cln__n__maf` [xdf: c_tco_min_plug_cln, c_tco_max_plug_cln, ip_iga_plug_cln__n__maf]. In the images the coolant window is -39.75 to -39 C [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3], so the function never runs on a real engine [assumed: the window is one count at the bottom of the scale / log timing against the table]. Timing side: [ignition.md](ignition.md).

## Flaws to look for

- Byte 5 set to 0x00, 0x2B or 0x2C: knock control off.
- A whole control byte pasted from another family. The same value has other bits named per family.
- Byte 8 changed to silence one test and taking others with it. Compare bit by bit.
- A device deleted by code only (step 0) while its duty tables and switch stay on.
- Purge still active on a car without canister or valve, or an open hose left where the valve was: unmetered air and trim drift.
- `c_t_efp_prev` lowered, or left short with a pump or lines that lose pressure.
- Exhaust flap or A/C items edited on the assumption that the car has the part: E39 has no flap.

## What a log shows

- Purge: the logger's "EVAP Purge Duty" [ldef: EVAP Purge Duty]. Judge base fuel with it at 0.
- Secondary air: both front sensors lean right after a cold start.
- Pump: fuel pressure gauge, not the log. No DME channel reports pressure.
- A/C: an rpm dip or idle air step at compressor engagement, and the compressor dropping in a standing start pull.
- Nothing on this page was run on a car by us.

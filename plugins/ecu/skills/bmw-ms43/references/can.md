# BMW MS43: CAN bus

Contents (read only the section you need):

- Bus and message boxes
- DME1 0x316
- DME2 0x329
- DME3 0x338 and DME4 0x545
- Frames the DME receives
- Other frames on the bus
- Missing modules in a swap
- Calibration items
- Torque values for a CAN gearbox (CanTCU)
- Custom frames and patches
- Aftermarket dash
- Flaws to look for
- What a log shows

## Bus and message boxes

Holds for stock 430069, MS43X001 and MS42 (0110C6).

- 500 kbit/s. The C167 has 15 message boxes. [wiki: Siemens MS43 CAN Bus, Siemens MS42 CAN Bus]
- 11-bit IDs. Bytes are numbered from 0, bit 0 is the LSB. [wiki: Siemens MS43 CAN Bus]

Box setup as read from the stock images. IDs, lengths (DLC) and direction are identical in all 18 published 430069 images and all 5 MS43X001 images; MS42 is identical in all 16 stock images. [bin: MS43_MS430069_*, MS43_MS43X001_*, MS42_0110C6_*]

| Box | ID | Name | Dir | DLC MS43 | DLC MS42 |
|---|---|---|---|---|---|
| 1 | 0x43F | EGS1 | rx | 8 | 5 |
| 2 | 0x613 | ICL2 | rx | 8 | 8 |
| 3 | 0x615 | ICL3 | rx | 5 | 5 |
| 4 | 0x153 | ASC1 | rx | 8 | 8 |
| 5 | 0x1F3 | ASC3 | rx | 5 | 5 |
| 6 | 0x43D | AMT1 (SMG) | rx | 8 | unused |
| 7 | 0x1F5 | LWS1 | rx | 8 | unused |
| 12 | 0x545 | DME4 | tx | 8 | 4 |
| 13 | 0x329 | DME2 | tx | 8 | 7 |
| 14 | 0x316 | DME1 | tx | 8 | 8 |

Boxes 8 to 11 and 15 are unused. The wiki lists box 11 as DME3 0x338 (Alpina only); no stock 430069 image has it configured. [bin: MS43_MS430069_*; wiki: Siemens MS43 CAN Bus]

The table sits in the program area: 16 bytes per box from 0x6C494 (MS43, MS43X001) or 0x52000 (MS42) in the 512K image. In a box, bytes 2-3 hold the ID as `ID*32` high byte first (0x316 is 62 C0), byte 6 is MCFG: bits 7-4 DLC, bit 3 transmit. The patchlists define it as two tables. Editing it changes the program checksum (see [flashing.md](flashing.md)). [patch43: CAN Bus Initialization Table, CAN Bus ARBID Table; patch42: CAN Bus Initialization Table, CAN Bus ARBID Table; bin: MS43_MS430069_E46_M54B30_EU4_LHD]

## DME1 0x316

Holds for stock 430069 and MS43X001 (same box setup), 10 ms. [wiki: Siemens MS43 CAN Bus#DME1 0x316]

| Byte | Signal | Meaning and scaling |
|---|---|---|
| 0 bit 0 | LV_SWI_IGK | terminal 15 on |
| 0 bit 1 | LV_F_N_ENG | crank sensor error |
| 0 bit 2 | LV_ACK_TCS | 1 = ASC1 received within 500 ms and plausible |
| 0 bit 3 | LV_ERR_GC | 1 = gear change possible |
| 0 bits 4-5 | SF_TQD | torque intervention: 0 done in full or none, 1 ignition retard limit, 2 charge actuators closed, 3 limited dynamics (throttle or idle valve fault) |
| 0 bit 7 | LV_F_SUB_TQI | MAF error |
| 1 | TQI_TQR_CAN | torque after all interventions, raw * 0.390625 % of `c_tq_stnd` |
| 2-3 | N_ENG | rpm = raw * 0.15625, low byte first (rpm * 6.4) |
| 4 | TQI_CAN | indicated torque from pedal model, raw * 0.390625 % |
| 5 | TQ_LOSS_CAN | friction, A/C and electrical loss, raw * 0.390625 % |
| 6 bits 6-7 | ERR_AMT_CAN | SMG error |
| 7 | TQI_MAF_CAN | torque from MAF and ignition angle, raw * 0.390625 % |

MS42: the wiki MS42 page is copied from MS43 and says so. It puts TQI_MAF_CAN in byte 6 and ERR_AMT_CAN in byte 7 bits 0-1, and gives rpm as `MSB*256+LSB` with no factor. Do not trust either without a bus capture. [wiki: Siemens MS42 CAN Bus] Use 0.15625 rpm/bit. [assumed: a tach on the same frame would read 6.4 times high otherwise; capture at known rpm]

## DME2 0x329

Holds for stock 430069, MS43X001 and MS42, 10 ms. MS42 sends 7 bytes (0-6). [wiki: Siemens MS43 CAN Bus#DME2 0x329, Siemens MS42 CAN Bus#DME2 0x329; bin: MS42_0110C6_*]

| Byte | Signal | Meaning and scaling |
|---|---|---|
| 0 bits 6-7 | MUX_CODE | selects what bits 0-5 hold: 0 CAN_LEVEL (0x11 on MS43), 2 OBD_STEUER, 3 MD_NORM |
| 0 bits 0-5 | MUX_INFO | MD_NORM = `c_tq_stnd` in 16 Nm steps, max 1008 Nm |
| 1 | TEMP_ENG | coolant, raw * 0.75 - 48 C |
| 2 | AMP_CAN | ambient pressure, raw * 2 + 598 hPa; 0xFF error |
| 3 bit 0 | LV_SWI_CLU | clutch pressed |
| 3 bit 1 | LV_LEVEL_IS | idle controller state |
| 3 bit 2 | LV_ACK_CRU_AD_ECU | cruise message acknowledge |
| 3 bit 3 | LV_ERU_CAN | engine running |
| 3 bit 4 | unclear | wiki marks it with question marks |
| 3 bits 5-7 | STATE_MSW_CAN | cruise buttons: 0 none, 1 set/+, 2 -, 3 resume, 4 off, 7 error |
| 4 | TPS_VIRT_CRU_CAN | cruise virtual pedal, raw * 0.390625 % |
| 5 | TPS_CAN | accelerator pedal, raw * 0.390625 %; 0xFF sensor error |
| 6 bit 0 | LV_BS | brake pressed |
| 6 bit 1 | LV_ERR_BS | brake switch fault |
| 6 bit 2 | LV_KD_CAN | kickdown |
| 6 bits 3-5 | STATE_CRU_CAN | 0 cruise inactive, 1 constant, 3 resume, 5 accelerate, 7 decelerate |
| 6 bits 6-7 | REQ_SHIFTLOCK | 3 = throttle, idle valve or idle setpoint actuation active |

## DME3 0x338 and DME4 0x545

Holds for stock 430069 and MS43X001; MS42 differences below.

DME3 (Alpina Roadster): byte 2 STATE_SOF_CAN sport button, 0 on (SMG request), 1 off, 2 on, 3 error; 1000 ms and on change. [wiki: Siemens MS43 CAN Bus#DME3 0x338] Stock 430069 images do not configure it, see the box table.

DME4, 10 ms: [wiki: Siemens MS43 CAN Bus#DME4 0x545]

| Byte | Meaning |
|---|---|
| 0 | bit 1 check engine lamp, bit 3 cruise main switch, bit 4 EML lamp, bit 6 fuel cap lamp |
| 1-2 | FCO fuel consumption counter, low byte first; unit not documented |
| 3 | bits 0-2 oil level lamps (consumption, loss, sensor fault), bit 3 coolant overheat lamp, bits 4-6 M cluster warm-up LEDs, bit 7 upshift lamp |
| 4 | oil temperature, raw - 48 C |
| 5 | bit 0 battery charge lamp (Alpina only) |
| 6 | oil level, MSS54HP only, not this DME |
| 7 | bit 0 tyre pressure (MSS54 only), bit 7 oil pressure low |

The overheat lamp threshold is `c_tco_tmot_sta`. [wiki: Siemens MS43 CAN Bus#DME4 0x545; xdf43: c_tco_tmot_sta]

MS42 sends only bytes 0-3: no oil temperature, no byte 7. Fuel cap (byte 0 bit 6) and upshift lamp (byte 3 bit 7) are unused there. [bin: MS42_0110C6_*; wiki: Siemens MS42 CAN Bus#DME4 0x545]

## Frames the DME receives

MS43 receives all seven. MS42 receives only EGS1, ICL2, ICL3, ASC1 and ASC3. [bin: MS43_MS430069_*, MS42_0110C6_*]

**ASC1 0x153**, 10 ms from ASC, 20 ms from DSC [wiki: CAN Bus ID 0x153 ASC1]
- Byte 0: bit 0 ASC intervention request, 1 MSR (drag torque) request, 2 ASC passive, 3 shift influence, 4 brake light switch, 5 BAS, 6 EBV, 7 ABS lamp.
- Bytes 1-2: vehicle speed, 0.0625 km/h per bit, low part in byte 1 bits 3-7, high part in byte 2; raw minimum 0x160 = 0 km/h, so subtract 0x160 first (without that a parked car reads 22 km/h). The page's formula does not say how the two parts join; check on a capture.
- Byte 3 ASC torque, byte 4 MSR torque, byte 6 ASC torque for the filling (air) path, all raw * 0.390625 %. For bytes 3 and 6, 0xFF = no reduction. [assumed: "LM" in the byte 6 name MD_IND_ASC_LM means air mass, as in the MS42 torque item names; confirm on a capture during an ASC event] For byte 4, 0 = no increase.
- Byte 7: alive counter 0x0-0xF.

**ASC3 0x1F3**, 20 ms from DSC: flags and references for brake assist and stability (longitudinal and lateral references in bytes 3-5). No scalings published. [wiki: CAN Bus ID 0x1F3 ASC3]

**EGS1 0x43F**, 10 ms [wiki: CAN Bus ID 0x43F EGS1]
- Byte 0: bits 0-2 gear (0 N, 1-6, 7 R), bit 3 shift active, bit 4 OBD fault, bit 5 gearbox protection, bits 6-7 converter clutch.
- Byte 1: bits 0-3 lever display, bits 4-7 TCU OBD state.
- Byte 3: TQI_ETCU_CAN torque request, raw * 0.390625 %; 0xFF none, 0 full reduction. If it does not return to 0xFF within `c_t_max_tqr_etcu_diag` it is ignored until the next init.
- Byte 4: output shaft speed (no scaling published).
- The wiki also lists an "SMG2" layout of 0x43F sent by MSS54 (M3). It is not for this DME.

**AMT1 0x43D** (SMG), 10 ms, MS43 only [wiki: CAN Bus ID 0x43D AMT1]
- Byte 0: bits 0-2 gear, bit 3 shift active, bits 4-5 shift state, bit 7 engine stop request.
- Byte 3: target torque; byte 4: part to be met by filling; byte 6: complement of the target; all % of `c_tq_stnd`.
- Byte 5: bit 0 gearbox protection (speed limit `c_vs_max_amt`), bits 2-5 message counter, bits 6-7 clutch state (0 open, 1 creep, 2 launch, 3 closed).
- Byte 7: rev limit override during the shift.

**LWS1 0x1F5** (steering angle), 10 ms, MS43 only [wiki: CAN Bus ID 0x1F5 LWS1]
- Bytes 0-1 angle, bytes 2-3 angle rate, signed, 0.04394 deg (deg/s) per bit. The page labels byte 0 as MSB but puts the sign bit in the "LSB" byte; confirm byte order on a capture.
- Byte 4 sensor ID, byte 5 status (bits 0-3) and counter (bits 4-7).

**ICL2 0x613**, 200 ms: bytes 0-1 odometer (raw * 10 km, low first), byte 2 bits 0-6 fuel level and bit 7 reserve, bytes 3-4 running clock in minutes, byte 5 bits 0-5 driver side fuel level. [wiki: CAN Bus ID 0x613 ICL2]

**ICL3 0x615**, 200 ms [wiki: CAN Bus ID 0x615 ICL3]
- Byte 0: bits 0-4 A/C compressor torque 0-31 Nm, bit 5 lower coolant target request, bit 6 compressor on, bit 7 A/C request.
- Byte 1: bit 0 heat request, 1 trailer mode, 2 lights, 3 hood switch, bits 4-7 cooling fan stage request.
- Byte 2 bit 6 raised idle request; byte 3 ambient temperature (no scaling published); byte 4 bit 0 door, bit 1 handbrake, bits 2-3 suspension switch.

The DME takes vehicle speed for its limiters from the hard wire from the ABS unit (rear right wheel, X60004.22), not from these frames. [wiki: Siemens MS43#Engine Speed Limiter, Siemens MS43 Pinout#X60004 - Vehicle]

## Other frames on the bus

Not in the DME's box table; useful to a logger.

- **ASC2 0x1F0**, 10/20 ms: four wheel speeds, 2 bytes each, low byte first, km/h = (raw - 44) / 15.875. [wiki: CAN Bus ID 0x1F0 ASC2]
- **ASC4 0x1F8**, 20 ms, MK60E5 (E85) only: byte 2 brake pressure, 1 bar/bit. [wiki: CAN Bus ID 0x1F8 ASC4]
- **EGS2 0x443**, 20 ms, page marked unverified: byte 0 gearbox oil temperature, bytes 1-2 turbine speed raw / 8. [wiki: CAN Bus ID 0x443 EGS2]
- **ICL1 0x610**: the cluster sends part of the VIN when asked. [wiki: CAN Bus ID 0x610 ICL1]
- 0x0CE, 0x130 and 0x1A0 pages are BN2000 frames (later chassis), not this bus. [wiki: CAN Bus ID 0x0CE, CAN Bus ID 0x130, CAN Bus ID 0x1A0]

## Missing modules in a swap

Holds for stock 430069 and MS43X001; MS42 has no SMG or steering angle frames.

The DME learns what is fitted and stores it in EEPROM. Clear the "Learned Variants" adaptation after adding or removing a module. [wiki: Siemens MS43#Gearbox Variant Detection, Siemens MS43#Air Conditioning System Detection, Siemens MS43#Steering Angle Sensor Detection]

| Module absent | What the DME does | Timeout counter items |
|---|---|---|
| EGS and SMG | EGS1 seen = automatic, SSG1 (AMT1) seen = SMG, neither = manual | `c_abc_inc_tout_etcu_1`, `c_abc_inc_tout_amt_1` |
| Cluster (ICL3) | A/C logic off (detected by INSTR3); no fuel level, ambient temperature, heat or fan requests | `c_abc_inc_tout_icl_2`, `c_abc_inc_tout_icl_3` |
| Steering angle (LWS1) | steering angle logic off | `c_abc_inc_tout_pste_1` |
| ASC/DSC | LV_ACK_TCS stays 0; no ASC or MSR torque requests | `c_abc_inc_tout_asr_1`, `c_abc_inc_tout_asr_3` |

[wiki: Siemens MS43#Variants Configuration, CAN Bus ID 0x615 ICL3, Siemens MS43 CAN Bus#DME1 0x316; xdf43: c_abc_inc_tout_*]

- MS42 has the same items for EGS, ICL and ASC. [xdf42: c_abc_inc_tout_*]
- Setting an increment to 0 stops the fault counting; see [dtc.md](dtc.md). [wiki: Siemens MS43#Suppressing Diagnostic Trouble Codes]
- No vehicle speed (no ABS unit feeding X60004.22) puts the engine on `c_n_max_vs_diag`: 5248 rpm on M54B25 and B30 MS43 and on M52TUB28 MS42, 6560 rpm on M54B22 and on MS42 B20, B24 and B25. Raise it or provide a speed signal. [wiki: Siemens MS43#Engine Speed Limiter; bin: MS43_MS430069_E46_M54B22_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B30_EU4_LHD, MS42_0110C6_*]

## Calibration items

Holds for stock 430069; MS43X001 uses the same names. Values from the M54B30 image, the same on B22 and B25. [bin: MS43_MS430069_E46_M54B*_EU4_LHD, MS43_MS430069_E46_M54B*_US, MS43_MS430069_E53_M54B30_US]

| Item | Stock | Function |
|---|---|---|
| `c_t_min_can_diag` | 750 ms | delay before timeout diagnosis starts |
| `c_vb_min_can_diag` | 9.99 V | below this no timeout diagnosis |
| `c_asr_1_cycnr_max`, `c_asr_3_cycnr_max`, `c_etcu_1_cycnr_max`, `c_amt_1_cycnr_max`, `c_pste_1_cycnr_max` | 10 | missed messages per debounce increment |
| `c_icl_2_cycnr_max`, `c_icl_3_cycnr_max` | 10; US E46 and E53 images 20 and 25 | same, cluster frames |
| `c_t_tco_can_ast` | 10 s | delay before coolant temperature is sent after start |
| `c_conf_can_cal` | 1 | "CAN-bus calibration logic" switch; effect not documented |
| `c_abc_inc_can_boff`, `c_abc_max_can_boff` | 1, 10 | bus-off fault debounce |

[xdf43: c_t_min_can_diag, c_vb_min_can_diag, c_*_cycnr_max, c_t_tco_can_ast, c_conf_can_cal, c_abc_inc_can_boff, c_abc_max_can_boff]

MS42 has these except `c_amt_1_cycnr_max`, `c_pste_1_cycnr_max` and `c_conf_can_cal`. [xdf42: c_t_min_can_diag, c_*_cycnr_max, c_t_tco_can_ast]

## Torque values for a CAN gearbox (CanTCU)

Holds for stock MS43 and MS42, and wherever a gearbox controller reads DME torque. Table tuning is in [torque-throttle.md](torque-throttle.md).

CanTCU (Canformance) runs a ZF 8HP or Getrag DCT from this bus. It needs 12 V, ground and CAN. [wiki: CanTCU Integration#Integration]

Wiring [wiki: CanTCU Integration#Integration]
- CAN at X60002 pin 3 (low) and pin 4 (high), or the gearbox connector X70004 pin 36 (high) and 37 (low), to CanTCU CAN3.
- A car that was manual needs the reversing light driven by a CanTCU output.
- If CanTCU and gearbox are fed from the DME main relay, set `c_t_max_ecu` to 45 s (stock 8 s) so adaptations reach EEPROM. With OEM+ gearbox firmware the stock value is enough. [xdf43: c_t_max_ecu; bin: MS43_MS430069_E46_M54B30_EU4_LHD]

Coding [wiki: CanTCU Integration#Automatic, CanTCU Integration#SMG (MS43 only)]
- Code the car as automatic (S205A) or SMG (S206A) and load DME software with automatic coding.
- Manual coding items: cluster GETRIEBEART = automatik, MK20/MK60 GETRIEBE = automatik, EWS PARK/NEUTRAL_EINGANG = nicht_aktiv unless a CanTCU output feeds the EWS (else no crank).
- Blip on downshift needs SMG mode: MS43 430056 or newer (or MS45), CanTCU v1.0.141 or newer. Delete the variant adaptations first so the DME listens for AMT1. MS42 has no SMG protocol. In SMG mode CanTCU sends both EGS1 and AMT1; the DME gives AMT1 priority.

Torque items [wiki: CanTCU Integration#MS42 & MS43 Torque Model]

| Item (MS43) | Role | MS42 item |
|---|---|---|
| `c_tq_stnd` | 100 % reference, stock 400 Nm | `c_tq_stnd` |
| `ip_tqi_pvs__n__pvs` | torque model behind the sent value | `ip_tqi_pvs_tco_1__n__pvs`, `ip_tqi_pvs_tco_2__n__pvs` |
| `ip_pvs_tqi__n__tqi` | throttle limit during a torque request | `ip_pvs_tqi_tco_1__n__tqi`, `ip_pvs_tqi_tco_2__n__tqi` |
| `ip_iga_tqr__n__maf` | retard limit for torque reduction | same name |
| `ip_iga_tqr_amt__n__maf` | same, SMG coding | none |
| `ip_iga_optm_tco_1__n__maf`, `ip_iga_optm_tco_2__n__maf` | best-torque ignition reference | same names |

[xdf43: ip_tqi_pvs__n__pvs, ip_pvs_tqi__n__tqi, ip_iga_tqr_amt__n__maf, c_tq_stnd; xdf42: ip_tqi_pvs_tco_*, ip_pvs_tqi_tco_*, ip_iga_tqr__n__maf, ip_iga_optm_tco_*; bin: MS43_MS430069_E46_M54B30_EU4_LHD]

- Set `c_tq_stnd` slightly above the engine's maximum torque, best as a multiple of 16. Torque above it cannot be sent. Every percentage on the bus rescales, and every consumer must use the new base. [wiki: CanTCU Integration#MS42 & MS43 Torque Model]
- Extend the torque table axes to the real rpm and pedal range. Extend `ip_iga_tqr__n__maf` axes to the real rpm and load. Start around -10 to -13 deg CRK at full load for shift retard. [wiki: CanTCU Integration#MS42 & MS43 Torque Model]
- Extrapolate `ip_iga_optm_tco_1__n__maf` and `ip_iga_optm_tco_2__n__maf` to the axes of the main ignition maps. The DME computes the torque of a retard from them, so do not copy the running ignition into them. [wiki: CanTCU Integration#MS42 & MS43 Torque Model] On MS43, where the optimum itself changes, change the monitor copies `ip_iga_ref_mon` and `ip_iga_ref_mon2` with it: [torque-throttle.md](torque-throttle.md). MS42 has none. [xdf43: ip_iga_ref_mon*]
- Shift reduction goes ignition first, then throttle, then fuel cut. Retard raised exhaust manifold pressure by about 70-80 kPa in the authors' logs: on a turbo build let the throttle take part of the reduction. [wiki: CanTCU Integration#MS42 & MS43 Torque Model]

Limits: clusters based on E38 cannot show gears above 5; gear display does not work with an M3 cluster (its checksum uses the same bit as the torque request); no support for the stock automatic selector. [wiki: CanTCU Integration#Limitations]

## Custom frames and patches

- **OLM boost gauge** (patchlist, 430069 and MS42): puts `ov_map` in 0x545 so a Bosch cluster with the OILSERVICE display (coding index 07/08, or 23/24 on M3) shows boost in bar. Code OELNIVEAU_M3 = "aktiv". Which byte is used is not documented. [patch43: Custom CAN - OLM Boost Gauge; patch42: Custom CAN - OLM Boost Gauge; wiki: TunerPro MS43 Community Patchlist#Custom CAN - OLM Boost Gauge]
- On MS42 it needs the M cluster patch first, which also extends 0x545 from 4 to 8 bytes (oil temperature). [patch42: M Cluster LED Support, Custom CAN - OLM Boost Gauge]
- The wiki documents a frame **GCU1 0x33C**, 10 ms: bytes 0-1 secondary air MAF voltage (raw * 0.00488 V), bytes 2-3 DMTL voltage (same), bytes 4-5 bank 1 injection time (raw * 0.0053333 ms), byte 6 intake air temperature (raw * 0.75 - 48), byte 7 ignition angle cyl 1 (raw * 0.375 - 23.625 deg), words low byte first. No stock box sends 0x33C and patchlist v2.9.2 has no patch with that name, so treat it as a layout, not a feature you can switch on. [wiki: Siemens MS43 Custom CAN Messages]
- MS43X001 adds no CAN frame: its box table equals stock. [bin: MS43_MS43X001_*]

## Aftermarket dash

Holds for stock MS43 and MS43X001; MS42 where the byte exists.

- Listen at 500 kbit/s; DME1, DME2 and DME4 need no request. [wiki: Siemens MS43 CAN Bus]
- rpm: 0x316 bytes 2-3 / 6.4. Pedal: 0x329 byte 5 * 0.390625. Coolant: 0x329 byte 1 * 0.75 - 48. Oil: 0x545 byte 4 - 48 (not MS42 stock). Lamps: 0x545 bytes 0 and 3. [wiki: Siemens MS43 CAN Bus]
- Torque in Nm = raw * 0.390625 / 100 * `c_tq_stnd`. [wiki: CanTCU Integration#MS42 & MS43 Torque Model]
- Gear (0x43F) and wheel speeds (0x1F0) exist only if those modules are fitted. [wiki: CAN Bus ID 0x43F EGS1, CAN Bus ID 0x1F0 ASC2]
- No manifold pressure, lambda, knock or injection time on the stock frames. Use DS2 logging ([logging.md](logging.md)) or separate sensors. [wiki: Siemens MS43 CAN Bus]

## Flaws to look for

- Swap without ABS speed wire and `c_n_max_vs_diag` still stock: limiter at 5248 rpm.
- Gearbox controller fitted or removed without clearing learned variants: DME keeps the old gearbox type.
- Engine torque above `c_tq_stnd` with a CAN gearbox: the gearbox sees a clipped value and undersizes clamp pressure. [assumed: follows from the 8-bit percentage; confirm with the gearbox log]
- Torque tables left stock on a modified or boosted engine, or "maxed out" as if they were a limiter.
- Timeout counters zeroed for a module that is fitted: a broken bus goes unreported.
- MS42 dash configured for oil temperature without the M cluster patch.
- ID table edited without the program checksum corrected.

## What a log shows

- DS2 value `tqi_etcu_can` (AT torque request) and `STATE_TQ_INTV` (ASC/DSC intervention) show what the DME received. [adx43: tqi_etcu_can, STATE_TQ_INTV]
- A CAN capture: 0x316 byte 0 bit 2 = 0 means the DME does not accept ASC1; 0x329 byte 0 with bits 6-7 = 3 gives the torque base actually sent. [wiki: Siemens MS43 CAN Bus#DME1 0x316, Siemens MS43 CAN Bus#DME2 0x329]

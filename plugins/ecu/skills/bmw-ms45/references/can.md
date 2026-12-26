# BMW MS45: CAN bus

Contents (read only the section you need):

- Modes and what selects them
- Wiring
- CAN11h: what the DME sends
- CAN11h: what the DME reads
- BN2000: what the DME sends
- BN2000: what the DME reads
- Configuration items
- Timeouts and missing modules
- Gearbox and CanTCU
- Flaws to look for
- What a log shows

## Modes and what selects them

Both MS45.0 and MS45.1. 500 kbit/s in both modes [wiki: Siemens MS45 CAN Bus (CAN11h)]; [wiki: Siemens MS45 CAN Bus (BN2000)].

| Mode | Chassis | `lc_var_bn2000` | Seen in |
| --- | --- | --- | --- |
| CAN11h | E46, E83, E85 | 0 | all 39 4560BO00 and 33 4570LO00 images |
| BN2000 | E60 | 1 | all 5 4560BN00 images |

Chassis per mode [wiki: Siemens MS45 CAN Bus (CAN11h)]; [wiki: Siemens MS45 CAN Bus (BN2000)]. Values [bin: 4560BO*, 4570LO*, 4560BN*]. State names 0 = CAN11H, 1 = BN2000 [rr: 4560BN00/CAN Variant].

- `lc_var_veh` is for BN2000 only: 0 = no power module (E60), 1 = with power module (E65) [rr: 4560BO00/Vehicle Variant (E60/E65)]. It is 0 in the 77 images above [bin: 4560BO*, 4570LO*, 4560BN*].
- Addresses differ per family (partial): `lc_var_bn2000` 0x4ABB BO, 0x4A25 LO, 0x4A6F BN [rr: 4560BO00/CAN Variant], [rr: 4570LO00/CAN Variant], [rr: 4560BN00/CAN Variant]. The RomRaider file has no such table for 4570LN00.
- The switch alone does not convert a car. Frames, fault entries and partner modules all differ [assumed: no source describes a conversion / a bench test of one would confirm].

## Wiring

Both. See [pinouts.md](pinouts.md) for all pins.

| Bus | High | Low | Partner |
| --- | --- | --- | --- |
| Vehicle CAN | X60004 pin 36 (GE/RT) | X60004 pin 37 (GE/BR) | chassis bus |
| Gearbox branch | X60002 pin 4 (GE/SW) | X60002 pin 3 (GE/BR) | AT or SMG controller |
| LOCAN, M56 only | X60004 pin 35, X60003 pin 38 | X60004 pin 31, X60003 pin 51 | fuel pump control (EKPS); terminating resistor |

[wiki: Siemens MS45 Pinout]; [pdf: MS45.X_Pinout_v1.0]. The PDF prints "CAN high" on X60002 pin 3 and "CAN low" on pin 4 against its own names `D_CAN_L` and `D_CAN_H`. Pin 3 is low: name, the GE/BR low colour also used on pin 37, the wiki pin table and [wiki: CanTCU Integration#Integration] agree. The CanTCU page calls these pins the chassis CAN, so treat them as a branch of the vehicle CAN [assumed: measure continuity to X60004 pins 36 and 37]. LOCAN is the second controller, fitted on MS45.1 boards only [wiki: Siemens MS45 PCB Components]. Colours are from E46 diagrams [wiki: Siemens MS45 Pinout]; no source here gives E60 wiring.

## CAN11h: what the DME sends

Both. All bytes [wiki: Siemens MS45 CAN Bus (CAN11h)]. Byte numbers start at 0. That page is community text and reuses some MS43-era signal names; `ip_tqi_pvs__n__pvs` and `ip_tqi_maf__n__maf`, which it names for torque bytes, are not in the MS45 definitions [xdf451: ip_tqi_*].

| ID | Name | Rate |
| --- | --- | --- |
| 0x316 | DME1 | 10 ms |
| 0x329 | DME2 | 10 ms |
| 0x338 | DME3 | 1000 ms and on change |
| 0x545 | DME4 | 10 ms |

### 0x316 DME1

| Byte | Content | Scaling |
| --- | --- | --- |
| 0 | b0 ignition on; b1 crank sensor error; b2 ASC1 received in the last 500 ms and plausible; b3 gear change possible; b4-5 state of the torque intervention (0 possible, 1 ignition retard limit, 2 charge actuators closed, 3 limited dynamics); b7 MAF error | bits |
| 1 | indexed torque including interventions | x 0.39 % of `c_tq_stnd` |
| 2-3 | engine speed, low byte first | x 0.15625 rpm |
| 4 | indicated torque | x 0.39 % |
| 5 | torque loss (friction, AC, electrical) | x 0.39 % |
| 6 | b6-7 AMT error | bits |
| 7 | torque from MAF and ignition angle | x 0.39 % |

### 0x329 DME2

| Byte | Content | Scaling |
| --- | --- | --- |
| 0 | multiplexed: b0-5 value, b6-7 code (0 CAN level, 2 gearbox diagnosis status, 3 torque reference) | torque reference in 16 Nm steps, 0 to 1008 Nm |
| 1 | coolant temperature | x 0.75 - 48 degC |
| 2 | ambient pressure, 0xFF error | x 2 + 598 hPa |
| 3 | b0 clutch; b1 idle below threshold; b2 cruise message acknowledge; b3 engine running; b5-7 multifunction wheel button (1 set/up, 2 down, 3 resume, 4 off, 7 error) | bits |
| 4 | virtual pedal value of cruise control | x 0.390625 % |
| 5 | accelerator pedal, 0xFF pedal error | x 0.390625 % |
| 6 | b0 brake; b1 brake switch fault; b2 kickdown; b3-5 cruise state; b6-7 shift lock request | bits |

### 0x338 DME3

Byte 2 only: sport button state requested by SMG (0 and 2 on, 1 off, 3 error; init 1).

### 0x545 DME4

| Byte | Content | Scaling |
| --- | --- | --- |
| 0 | b1 MIL; b3 cruise main switch; b4 EML lamp; b6 fuel cap lamp | bits |
| 1-2 | fuel consumption, low byte first | scaling not given |
| 3 | b0-2 oil level lamp states; b3 coolant overheat lamp; b4-6 warm-up LEDs; b7 shift indicator | bits |
| 4 | oil temperature | x 1 - 48 degC |
| 5 | b0 charge lamp (Alpina roadster) | bit |
| 6 | oil level, documented for MSS54HP only | n/a |
| 7 | b7 oil pressure low | bit |

- The coolant lamp threshold is `c_tco_tmot_sta` (item name [wiki: Siemens MS45 CAN Bus (CAN11h)]). Stock 125.25 degC in LO except `0LJ2B`, `0LQ3B`, `0LQ4B`, `0NJ2B`, `0NQ3B`, `0NQ4B` (121.5); BO is 121.5 in the `0K*`, `0L*`, `0N*` images and 125.25 in `0A*`, `0B*`, `0C*` [xdf451: c_tco_tmot_sta]; [bin: 4570LO*, 4560BO*].
- Torque bytes are percentages of `c_tq_stnd` = 400 Nm in every BO and LO image, scaling 0.03125 Nm/bit [xdf450: c_tq_stnd]; [bin: 4560BO*, 4570LO*]. A percentage byte tops out at 255 x 0.39 = 99.45 %, about 398 Nm with 400. Above that the reported torque clips [assumed: arithmetic on the wiki scaling / log byte 1 on a dyno]. [torque-throttle.md](torque-throttle.md) covers the torque model.
- `c_tqi_stnd_mon` = 400 Nm, 2 Nm/bit, is the monitoring's scale for torque demands received over CAN [xdf450: c_tqi_stnd_mon]; [bin: 4560BO*, 4570LO*]. If you change `c_tq_stnd`, decide on this one in the same edit. It is inside the monitoring sum area, see [flashing.md](flashing.md#checksums-and-signature).

## CAN11h: what the DME reads

Both. The DME reads these when the module is in the car [wiki: Siemens MS45 CAN Bus (CAN11h)]:

| ID | Name | Source |
| --- | --- | --- |
| 0x43F, 0x443 | EGS1, EGS2 | automatic gearbox |
| 0x43D | AMT1 | SMG |
| 0x153, 0x1F3, 0x1F8 | ASC1, ASC3, ASC4 | traction control |
| 0x613, 0x615 | ICL2, ICL3 | instrument cluster |
| 0x1F5 | LWS1 | steering angle sensor |

The page also lists ASC2 0x1F0, TXU1 0x445 and ICL1 0x610 as present on the bus but unused by the DME. It says MS45 uses the same CAN11h protocol as MS42 and MS43 with a few more messages; it does not say which. Byte layouts of received frames are not covered here.

## BN2000: what the DME sends

E60 (both MS45.0 BN and MS45.1 LN hardware). All from [wiki: Siemens MS45 CAN Bus (BN2000)]. Not checked against any log.

| ID | Name | Rate |
| --- | --- | --- |
| 0x0A8 | TORQUE_1 | 10 ms |
| 0x0A9 | TORQUE_2 (no byte layout given) | 10 ms |
| 0x0AA | TORQUE_3 | 10 ms |
| 0x1D0 | ENGINE_1 | 100 ms |
| 0x1AA, 0x1B6, 0x200, 0x322, 0x334, 0x3B4, 0x529, 0x5C3 | service data, heat flow, cruise speed, engine speed, power management, check control, request | not given |

| 0x0A8 byte | Content |
| --- | --- |
| 0 | checksum |
| 1 | low nibble alive counter (0 to 14); high nibble = bits 0-3 of actual torque |
| 2 | bits 4-11 of actual torque |
| 3 | low nibble torque status; high nibble = bits 0-3 of gearbox torque |
| 4 | bits 4-11 of the torque for the gearbox controller |
| 5 | b0-3 `ECU_INTV_IMME`, b4-5 `ST_DMEA_SWO`, b6-7 `RCPT_ACC_SWO_SYS_DME`: signal names only, no meaning given |
| 6 | reception status of ACC, ARS, DSC, EGS (0 ok, 1 plausibility or activity error, 2 timeout; ACC 3 = not installed) |
| 7 | b0-4 gearbox OBD status; b5-7 brake pedal status |

Torque is one signed 12-bit number over two bytes, 0.5 Nm per bit of the whole number: `((byte2 << 4) | (byte1 >> 4))`, minus 4096 if 2048 or more, x 0.5. Byte 2 alone steps 8 Nm, so reading it as x 0.5 Nm is 16 times too low [assumed: from the bit list and the 0x800 range on the page / a log against known torque].

| 0x0AA byte | Content |
| --- | --- |
| 0 | checksum |
| 1 | low nibble alive counter; high nibble = bits 0-3 of torque |
| 2 | bits 4-11 of torque, same coding as above |
| 3 | pedal, x 0.39063 % |
| 4-5 | engine speed, low byte first, x 0.25 rpm |
| 6 | b0-1 speed signal error (0 ok, 1 sensor, 3 invalid); b2-3 idle (0 idle, 1 not); b4-7 cruise state |
| 7 | required fuel amount, l/h (factor not given) |

| 0x1D0 byte | Content |
| --- | --- |
| 0 | coolant, x 1 - 48 degC |
| 1 | oil temperature, x 1 - 48 degC |
| 2 | b0-3 alive counter; b4-5 engine off / starting / running; b6-7 warm-up state |
| 3 | air pressure, x 2 + 598 hPa |
| 4-5 | injected fuel amount, ul, low byte first |
| 6 | b0-1 shift lock request |
| 7 | target idle speed, x 5 rpm |

## BN2000: what the DME reads

E60. When present [wiki: Siemens MS45 CAN Bus (BN2000)]. IDs that the page gives:

- DSC: 0x0B6 torque request, 0x0CE wheel speeds, 0x19E status, 0x1A0 speed
- Gearbox: 0x0B5 torque request, 0x0BA and 0x1A2 gearbox data
- Others: 0x0B7 ACC, 0x130 CAS terminal status, 0x0C4 steering angle, 0x194 cruise stalk, 0x1AC ARS, 0x1B4, 0x310, 0x330, 0x5E0 cluster, 0x1B5 IHKA, 0x334, 0x3B4 power module

AFS, SMG, further CAS and SZM, reversing light, fuel pump and fan request frames are named without an ID.

## Configuration items

Partial addresses BO / LO. Values over all BO and LO images [bin: 4560BO*, 4570LO*].

| Item | Address | Stock | Meaning |
| --- | --- | --- | --- |
| `lc_var_bn2000` | 0x4ABB / 0x4A25 | 0 | CAN mode [rr: 4560BO00/CAN Variant] |
| `lc_var_veh` | 0x4ABF / 0x4A2A | 0 | E60 or E65, BN2000 only |
| `c_gs_ena_inc_dec` | 0x1625 / 0x166F | 1 | gearbox torque intervention: 0 none, 1 reduce only, 2 increase only, 3 both [rr: 4570LO00/Torque Intervention]; [xdf451: c_gs_ena_inc_dec] |
| `lc_var_gs_eobd` | 0x4ABC / 0x4A27 | LO 0; BO 0 or 1 | shift signal diagnosis: 1 EOBD, 0 US [xdf450: lc_var_gs_eobd] |
| `c_t_max_ecu` | 0x5C8C / 0x5D04 | 8 s | delay before the DME powers off [rr: 4560BO00/Time delay to switch off the ECU] |
| `lc_pow_cord_inh` | 0x4A7A / 0x49DF | 0 | 1 shuts off the alternator power management [rr: 4570LO00/Alternator Powermanagment] |

- `lc_var_gs_eobd` is 0 in the nine BO images `0BK2O`, `0CH2R`, `0CO0R`, `0KK2B`, `0KK4B`, `0LK2B`, `0LK4B`, `0NK2B`, `0NK4B` and 1 in the other 30 [bin: 4560BO*]. The same nine have `c_conf_dmtl` = 1, so they look like US calibrations [assumed: pattern only / part numbers per market would confirm].
- The other `c_conf_*` items (catalyst, DMTL, MIL, oil level sensor, EKPS output) select hardware, not bus partners [xdf451: c_conf_*]. See [devices.md](devices.md) and [dtc.md](dtc.md).
- No item in the definitions is described as "manual or automatic" coding. The DME seems to learn which partners exist: the wiki says to clear the variant adaptations before changing a car from AT to SMG [wiki: CanTCU Integration#Coding], `lc_ad_clr_can` resets stored CAN data and `lc_ad_clr_var` stored variants, both 0 in all BO and LO images [xdf451: lc_ad_clr_can, lc_ad_clr_var]; [bin: 4560BO*, 4570LO*]. This also fits manual cars that carry the EGS1 timeout below without a fault [assumed: clear, drive, read faults]. BMW coding and programming the DME as automatic is what the CanTCU page relies on [wiki: CanTCU Integration#Coding].

## Timeouts and missing modules

Both, CAN11h. Debounce: after `c_<node>_cycnr_max` missing messages the counter rises by `c_abc_inc_tout_<node>`; `c_abc_max_tout_<node>` is its limit [xdf451: c_*_cycnr_max, c_abc_inc_tout_*, c_abc_max_tout_*]. Values identical in all BO and LO images unless noted [bin: 4560BO*, 4570LO*].

| Node | cycnr | inc / max | Fault entry, stored values [xdf451: fmy_id_tout_*] |
| --- | --- | --- | --- |
| EGS1 `etcu_1` | 10 | 20 / 80 | 5649, 10220 |
| EGS2 `etcu_2` | 1 | 0 / 1 | 5529, 10219 |
| Cluster `icl_2` | 10 | 20 / 80 | 5650, 10240 |
| Cluster `icl_3` | 10 | 20 / 80 | 5650, 10249 |
| ASC1 `asr_1` | 10 | 20 / 80 | 5651, 10251 |
| ASC3 `asr_3` | 10 | 20 / 80 | 5651, 10252 |
| ASC4 `asr_4` | 1 | 0 / 1 | 5651, 10255 |
| LWS1 `pste_1` | 10 | 20 / 80 | 12886, 10253 |
| SMG `amt_1` | 10 | 20 / 80 | 5649, 10254 |
| EKPS `efp` | 1; M56 10 | 0 / 1; M56 20 / 80 | 5832, 10267 |

- M56 means the six LO images `0OI2N`, `0OI3N`, `0OP3N`, `0PI2N`, `0PI3N`, `0PP3N` (BMW assembly list puts the OI3N, OP3N, PI3N, PP3N ones on M56B25) [wiki: Firmware Files] [bin: 4570LO*]. They also run `c_abc_inc_locan_boff` / `c_abc_max_locan_boff` 10 / 10 (others 0 / 1) and `c_abc_max_tq_req_can` 40 (other LO 80, BO 40): M56 is the engine with the EKPS on LOCAN.
- The values are the non-zero cells of `fmy_id_tout_*.dtc[0]`. 5649, 5650, 5651 read in hex are 1611, 1612, 1613, the usual P1611 to P1613 numbers [assumed: hex reading / read the code with a tester]. See [dtc.md](dtc.md).
- An increment of 0 means the counter never fills, so that timeout is off [assumed: counter logic; the RomRaider text says the same for `c_abc_inc_tam_can`] [rr: 4570LO00/Ambient Temperature CAN Anti-Bounce Counter Increment (TAM_CAN)].
- Conditions for timeout diagnosis: `c_t_min_can_diag` = 750 ms and `c_vb_min_can_diag` = 9.99 V [xdf451: c_t_min_can_diag, c_vb_min_can_diag].
- ASC1: `c_max_msg_miss_asr_can` = 10 messages and `c_t_ctr_max_asr_can` = 0.5 s [xdf451: c_max_msg_miss_asr_can, c_t_ctr_max_asr_can]. The 0.5 s matches the ASC flag in 0x316 byte 0.
- Bus off: `c_abc_inc_can_boff` / `c_abc_max_can_boff` = 10 / 10. Ambient temperature (`tam_can`): inc/max 1/254 in LO; BO is 0/75 in 30 images and 1/254 in the nine listed above [bin: 4560BO*, 4570LO*].
- Fallback values and torque limits used after a timeout are not in the sources. Do not assume the engine runs unrestricted without a module.

To remove a module (swap, race car): set that node's `c_abc_inc_tout_*` to 0, then confirm with a fault memory read and a log that no limitation remains [assumed: from the counter logic above; untested]. This silences the entry. It does not supply the missing signal (vehicle speed, AC torque, cluster data).

## Gearbox and CanTCU

Both, E46 and E83 style cars. Facts from [wiki: CanTCU Integration]:

- CanTCU drives ZF 8HP or Getrag DCT boxes and talks to the DME as a factory gearbox controller. Wire it to gearbox CAN (X60002 pins 3 and 4) or the existing gearbox plug wires, X70004 pin 36 high and pin 37 low.
- The car must be coded as automatic (S205A) or SMG (S206A), and the DME programmed with automatic software.
- Downshift blip needs MS43 or MS45, CanTCU firmware v1.0.141 or newer and SMG coding in its configurator. The page contradicts itself: the SMG section is headed "MS43 only", the requirements list names MS45 too. Treat blips on MS45 as unproven.
- If the gearbox supply hangs on the DME main relay, the page raises the shut-off delay to 45 s so adaptations get stored. It names this for MS42/MS43; on MS45 the item of the same name is `c_t_max_ecu`, stock 8 s [assumed: same purpose / check the box keeps its adaptations].
- CAN11h torque is a percentage of the DME's torque reference. After a tune that raises torque, the box gets low values unless the torque model is re-calibrated ([torque-throttle.md](torque-throttle.md)) and the reference covers the peak. The page's rule: `c_tq_stnd` slightly above peak torque and a multiple of 16 Nm, because 0x329 sends it in 16 Nm steps. Top of that field is 1008 Nm.

Related items: `c_gs_ena_inc_dec` = 3 for blips [rr: 4570LO00/Torque Intervention]. A torque increase request then runs into its own limits, each with a monitor copy: `ip_tq_max_tq_gs_inc` 50 Nm at 1000 to 2000 rpm falling to 10 Nm at 6000, `c_t_max_tq_gs_inc` 2 s, `c_int_max_tq_gs_inc` 100 Nms, `c_vs_min_tq_gs_inc` 5 km/h. The plausibility counter `c_abc_inc_tq_gs_inc_plaus` is 0 [xdf451: *_tq_gs_inc, *_tq_gs_inc_mon, c_abc_inc_tq_gs_inc_plaus]; [bin: 4560BO*, 4570LO*]. Fuel cut for gear shift requests is inhibited: `lc_inh_fcut_gs` and `lc_inh_fcut_gs_iga` = 1 [xdf451: lc_inh_fcut_gs, lc_inh_fcut_gs_iga]; [bin: 4560BO*, 4570LO*]. `lc_eff_scc_sp_man` enables single cylinder cut for faster upshifts, 0 in all BO and LO images [rr: 4570LO00/Single Cylinder Cut]; [bin: 4560BO*, 4570LO*]. Transient torque filters are the `ip_t_dec_tra_*` and `ip_t_inc_tra_*` families with `_at` and `_mt` variants [xdf451: ip_t_dec_tra_*, ip_t_inc_tra_*].

## Flaws to look for

- `lc_var_bn2000` not matching the car (1 in an E46/E83, 0 in an E60).
- `c_abc_inc_tout_*` zeroed for a module that is fitted: a real bus fault then goes unreported.
- `c_tq_stnd` changed without the torque tables or `c_tqi_stnd_mon` being considered.
- Raised torque tables with reported torque clipping at 99 % of the reference.
- `c_gs_ena_inc_dec` left at 1 on a car whose gearbox controller is expected to blip.
- Any edit under 0x240 to 0x7C7 (`_mon` items) without the monitoring sum and CRC corrected ([flashing.md](flashing.md#checksums-and-signature)).

## What a log shows

- A CAN sniff on 0x316: byte 2-3 against the DME's own speed, byte 1 against dyno torque as a share of `c_tq_stnd`.
- 0x329 byte 6 and 0x316 byte 0 bits 4-5 during a shift show whether the torque request was accepted.
- On BN2000, byte 6 of 0x0A8 reports which partner the DME considers timed out.
- DME-side channel names and TunerPro logging are in [logging.md](logging.md) and [log-channels.md](log-channels.md).

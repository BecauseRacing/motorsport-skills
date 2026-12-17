# rusEFI: CAN bus and communications

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Mechanism in one paragraph
- 2. Buses, pins, transceivers, termination
- 3. Global settings (TunerStudio: CAN-bus > CAN Bus Settings, dialog "CAN Bus Communication")
- 4. rusEFI verbose broadcast
- 5. Built-in dash and cluster protocols (`canNbcType`)
- 6. CAN wideband controllers
- 7. Other CAN inputs the firmware decodes
- 8. OBD-II, UDS, TunerStudio over CAN, firmware update
- 9. Bench/QC protocol: dangerous on a car bus
- 10. Bus load
- 11. Decision procedure: devices present -> what to configure
- 12. Questionnaire to ask the user
- 13. Fault finding
- 14. Logging and sniffing CAN
- 15. Usual bitrates and default IDs of common devices
- 16. Taking over an OEM cluster or body bus
- 17. CANopen ID planning

Use this file to plan the CAN side of an install from the list of devices on the bus. Work through
section 12 (questionnaire) and section 11 (decision procedure), then check conflicts with
`scripts/rusefi_can.py conflicts`. Device defaults: section 15; OEM takeover: section 16; CANopen IDs: section 17.
Lua details are in [lua.md](lua.md). Pinouts are in
[hardware.md](hardware.md). Log setup is in [logging.md](logging.md).

## 1. Mechanism in one paragraph

Each bus has a receive thread and there is one shared transmit thread. The transmit thread runs a
fixed 5 ms cycle (200 Hz). Every periodic message is sent on a multiple of that cycle: 5, 10, 20, 50,
100, 200, 250, 500 or 1000 ms [fw: controllers/can/can_tx.cpp:168]. Every received frame goes
through every consumer in turn: registered listeners (wideband, CAN EGT, TS-over-CAN, IO-box), CAN
VSS, IMU, the bench/QC handler, Lua filters, OBD-II, UDS, the GDI4 heartbeat, the wideband bootloader
and the OpenBLT reboot check [fw: controllers/can/can_rx.cpp:248]. Most listeners compare the ID
value only, not standard vs extended, and many accept the ID from any bus
[fw: controllers/can/can_listener.h:51]. Transmit frames go into a 32-frame queue per bus. A full
queue drops the frame. A frame that has not left the controller within 100 ms is discarded
[fw: hw_layer/drivers/can/can_msg_tx.cpp:292].

## 2. Buses, pins, transceivers, termination

| Item | Fact |
| --- | --- |
| Bus count | 2 by default (`EFI_CAN_BUS_COUNT`). uaEFI and uaEFI Pro inis also define a third bus (`can3BaudRate`, `can3ListenMode`, `verboseCan3`) [fw: config/boards/hellen/uaefi/board_configuration.cpp:88] |
| Names | "Primary CAN" = CAN1 = bus index 0 = Lua bus 1. "Secondary CAN" = CAN2 = index 1 = Lua bus 2 [fw: integration/rusefi_config.txt:351] |
| Default pins | Proteus CAN1 D1/D0, CAN2 B13/B12. Hellen family CAN2 B13/B12. uaEFI uses the MM100 module CAN pins. microRusEFI CAN1 TX B6 [fw: config/boards/proteus/board_configuration.cpp:136] [fw: config/boards/hellen/hellen_common.cpp:20] |
| CAN2 hidden in the ini | Most Hellen/AlphaX boards, microRusEFI, M74.9 and s105 hide it (`ts_show_can2 false`); Proteus and uaEFI show it [fw: config/boards/microrusefi/prepend.txt:17]. Hidden does not mean the hardware is absent |
| Pin settings | `canTxPin`/`canRxPin`, `can2TxPin`/`can2RxPin` in "CAN Bus Communication". Two buses set to the same peripheral give a critical error [fw: hw_layer/drivers/can/can_hw.cpp:312] |
| Transceiver, termination | Board specific. The code and wiki do not list on-board terminators per board. Ask, or measure: power off, ohmmeter CAN-H to CAN-L. About 60 ohm = two terminators, 120 = one, 40 = three. [wiki: CAN-Broadcast-for-Dashboards] says one 120 ohm at each physical end |
| Nissan OEM buses | Can have three terminators [wiki: Nissan-121-variations] |
| uaEFI (F4) CAN2 | Not usable as delivered: the second transceiver (TJA1051T and passives) is a solder option on the base board, fitted on uaEFI PRO [wiki: uaEFI]. Firmware defaults `can2TxPin` = PB13, `can2RxPin` = PB12 (MCU pins) [fw: config/boards/hellen/hellen_common.cpp:20]; keep those. Do not confuse them with connector pins B12/B13, which are coil 3 and coil 5 [fw: config/boards/hellen/uaefi/connectors/B.yaml:83]. The connector yaml lists only one CAN pair, D7 CAN-H / D8 CAN-L (CAN1) [fw: config/boards/hellen/uaefi/connectors/D.yaml:45]; where CAN2-H/L leave the board after fitting the transceiver is not in the yaml or wiki: read the schematic. Without the transceiver, CAN2 settings and Lua `txCan(2, ...)` raise no error but nothing reaches the wire ("CAN: Tx err" rises). Plan every bus on a base uaEFI as one bus (CAN1) unless the user confirms the solder work |

A board with no CAN2 pins still accepts "Secondary CAN" in menus. Any transmit to a bus with no
configured device raises a critical error ("CAN2 device not configured")
[fw: hw_layer/drivers/can/can_msg_tx.cpp:449]. Check `canBroadcastUseChannel`,
`widebandOnSecondBus` and Lua `txCan(2, ...)` against the board.

## 3. Global settings (TunerStudio: CAN-bus > CAN Bus Settings, dialog "CAN Bus Communication")

| Setting | Default | Effect |
| --- | --- | --- |
| `canReadEnabled` "CAN read enabled" | on [fw: controllers/algo/engine_configuration.cpp:340] | Starts the receive threads. Off = no wideband, no CAN VSS, no Lua RX, no OBD answers |
| `canWriteEnabled` "CAN write enabled" | on | Gates every periodic broadcast. The TX thread still runs for Lua, ISO-TP and replies [fw: hw_layer/drivers/can/can_startup.h:39] |
| `canBaudRate`, `can2BaudRate`, `can3BaudRate` | 500 kbps [fw: controllers/algo/engine_configuration.cpp:333] | 33.33, 50, 83.33, 100, 125, 250, 500, 666, 1000 kbps [fw: integration/rusefi_config.txt:1397]. 666k added February 2026 [changelog: February 2026] |
| `can1ListenMode`, `can2ListenMode` | no | Silent mode: no ACK, no TX at protocol level. Only in "Experimental/Broken". Needs power cycle. Different from `canWriteEnabled`, which still ACKs |
| `verboseCan`, `verboseCan2`, `verboseCan3` "Verbose Can" | off | Print every RX and TX frame of that bus to the rusEFI console. For debugging only |
| `canNbcType` "CAN dash type" | None | Dash or cluster emulation, section 5 |
| `enableVerboseCanTx` "Enable rusEFI CAN broadcast" | off | rusEFI broadcast, section 4 |
| `canBroadcastUseChannel` "rusEFI CAN data bus" | Primary CAN | Bus for the verbose broadcast AND the AiM preset. TunerStudio shows the field only while `enableVerboseCanTx` is on [fw: tunerstudio/generated/rusefi_uaefi.ini:12187]: to move AiM to CAN2, turn verbose on, set the bus, turn verbose off again; the value stays |
| `enableExtendedCanBroadcast` "Board state broadcast" | off | Factory-test telemetry on 0x770000+ ext, section 9. Leave off in a car |
| `imuType` "Inertia Measurement Unit" | None | CAN IMU input, section 7 |

Console command `caninfo` prints pins, bitrate, TX error count, queue drops and listen-only state
per bus, plus rx/tx counters [fw: hw_layer/drivers/can/can_hw.cpp:195]. Log channels "CAN: Rx"
(`canReadCounter`), "CAN: Tx OK" (`canWriteOk`), "CAN: Tx err" (`canWriteNotOk`).

## 4. rusEFI verbose broadcast

Enabled by `enableVerboseCanTx` (and `canWriteEnabled`). Base `verboseCanBaseAddress` default
0x200 = 512 [fw: integration/rusefi_config.txt:312]. 11-bit unless `rusefiVerbose29b` = "29 bit".
Bus `canBroadcastUseChannel`. Period `canSleepPeriodMs` default 50 ms, rounded down to the cycle
list (49 ms becomes 20 ms) [fw: controllers/can/can_tx.cpp:66]. While TunerStudio talks over CAN,
the period is multiplied by 5 [fw: controllers/can/can_tx.cpp:94]. All fields little-endian (Intel),
struct copied byte for byte [fw: controllers/can/can_verbose.cpp:255]. Official DBC:
`firmware/controllers/can/rusEFI_CAN_verbose.dbc` (base 0x200; shift IDs if you move the base).

| ID | Bytes: signal (scale, unit, sign) |
| --- | --- |
| base+0 | 0-1 warning counter; 2-3 last error code; 4 bits: 0 any fuel or spark cut active (not only the rev limiter), 1 main relay, 2 fuel pump, 3 CEL, 4 O2 heater, 5 lambda protection, 6 fan, 7 fan 2; 5 detected gear; 6-7 distance 0.1 km (needs the odometer module) |
| base+1 | 0-1 RPM; 2-3 timing 0.02 deg signed (advance positive; angles above 360 are sent minus 720); 4 injector duty 0.5 %; 5 coil duty 0.5 %; 6 VSS kph; 7 ethanol % |
| base+2 | 0-1 pedal, 2-3 TPS1, 4-5 TPS2, 6-7 wastegate position: each 0.01 %, signed, -1.00 % (raw -100) when the sensor is invalid |
| base+3 | 0-1 MAP 1/30 kPa; 2 CLT, 3 IAT, 4 aux temp 1, 5 aux temp 2, 6 MCU temp: each degC + 40; 7 fuel level 0.5 % |
| base+4 | 0-1 unused; 2-3 oil pressure 1/30 kPa (unsigned field; the code stores -1 kPa when invalid, the wire value is not defined by the code); 4 oil temp +40; 5 fuel temp +40; 6-7 battery 0.001 V |
| base+5 | 0-1 cylinder air mass mg; 2-3 airflow 0.01 kg/h; 4-5 injector pulse 1/300 ms; 6-7 knock count |
| base+6 | 0-1 fuel used g; 2-3 fuel flow 0.005 g/s; 4-5, 6-7 STFT bank 1, 2: 0.01 %, signed |
| base+7 | 0-1 lambda 1, 2-3 lambda 2: 0.0001; 4-5 low fuel pressure 1/30 kPa; 6-7 high fuel pressure 0.1 bar |
| base+8 | VVT actual/target, signed deg: B1 intake act, tgt, B1 exhaust act, tgt, B2 intake act, tgt, B2 exhaust act, tgt |
| base+9 | EGT1, EGT2 at 5 degC/bit. Bytes 2-7 always 0: the DBC lists EGT3-8 but the code fills only two [fw: controllers/can/can_verbose.cpp:252] |
| base+10 | per-cylinder knock level, signed dB, cylinders 1-8 |
| base+11 | DLC 1: bit 0 brake pedal |

Load: 12 frames per period. At 50 ms that is 240 frames/s, about 6 % of a 500 kbit/s bus
(see section 10). Temperature bytes are degC + 40 in one unsigned byte: only -40 to 215 degC is meaningful.

## 5. Built-in dash and cluster protocols (`canNbcType`)

All are 11-bit. All go to CAN1 regardless of other settings, except AiM, which follows
`canBroadcastUseChannel` [fw: controllers/can/can_dash.cpp:626]. Counters and fixed bytes are
generated by the firmware; values not listed are constants.

| `canNbcType` | IDs (period) | What it carries |
| --- | --- | --- |
| BMW E46 | 0x316, 0x329 (10 ms) [fw: controllers/can/can_dash.cpp:93] | RPM, CLT (cluster scaling). No speed |
| BMW E90 | 0x130, 0x34F, 0x175, 0x1D0 (50 ms); 0x0D7, 0x19E, 0x0C0, 0x349, 0x1D2, 0x1A6 (100 ms); 0x39E once | Ignition on, RPM with counter, CLT and oil temp from aux temp 1, counters for seat belt/ABS/brake, fuel, gear, speed, clock [fw: controllers/can/can_dash.cpp:307] |
| VAG | 0x280, 0x288, 0x420, 0x3D0 (10 ms) | RPM x4, CLT, immobiliser byte [fw: controllers/can/can_dash.cpp:191] |
| VAG MQB | 0x3C0, 0x107 (50 ms) | Ignition status and RPM |
| FIAT | 0x561 (50 ms) | CLT, RPM |
| MAZDA RX8 | 0x201, 0x212, 0x300, 0x420 (50 ms) | RPM, speed (big-endian), CLT, warning lamps off |
| W202 | 0x308 (20 ms), 0x608 (100 ms), 0x210, 0x310 (200 ms) | RPM, CLT |
| Nissan VQ35 | 0x1F9, 0x23D, 0x551 (50 ms) [fw: controllers/can/can_dash_nissan.cpp:53] | RPM, pedal, CLT, rolling byte |
| Genesis Coupe | 0x316, 0x329 (50 ms) | RPM, CLT |
| Honda K | 0x039, 0x158, 0x166, 0x17C, 0x18E, 0x1A4, 0x1DC, 0x324, 0x333 (20 ms) [fw: controllers/can/can_dash_honda.cpp:46] | Tach, speed, CEL, CLT, airbag/EPS/VSA/TPMS "OK" frames with Honda nibble checksum and 2-bit counter |
| Haltech | 38 IDs in 0x360-0x376, 0x3E0-0x3EF, 0x470-0x472 at 20 ms (9), 50 ms (18), 100 ms (6), 200 ms (5) [fw: controllers/can/can_dash_haltech.cpp:14] | Haltech dash protocol. 16-bit values most-significant byte first. The code raises a critical error unless `canBaudRate` is 1 Mbps [fw: controllers/can/can_dash_haltech.cpp:15] |
| AiM | 0x5F0-0x5F7 (10 ms) [fw: controllers/can/can_dash.cpp:597] | RPM, TPS, pedal, VSS, temps, MAP/baro, oil/fuel pressure, boost, battery, gear, fuel level, lambda and target |
| MS Simplified Broadcast | 0x5E8-0x5EC (10 ms), base fixed at 1512 [fw: controllers/can/can_dash_ms.cpp:117] | MAP, RPM, CLT degF, TPS, PW, IAT, timing, AFR target and AFR, battery, knock, VSS |

Gotchas:
- Haltech: `can_dash_haltech.dbc` in the firmware tree declares Intel byte order, but the code
  writes most-significant byte first. Do not decode Haltech frames with that DBC as is.
- AiM and MS: the structs are copied in MCU byte order (little-endian)
  [fw: controllers/can/can_dash_ms.cpp:126]. Both published protocols are probably
  big-endian [assumed; confirm with a capture and `rusefi_can.py watch` before trusting a dash].
- E90 sends speed and RPM with counters; E90, Nissan, Honda also send frames an OEM module
  normally owns. On a bus where that module is still present, each such frame is a duplicate ID (section 13).
- A dash preset does not stop the verbose broadcast. Both run if both are enabled.

### 5.1 AiM and MS byte layouts as sent

Configure the dash from these tables, not from the vendor's protocol sheet: every 16-bit field is
little-endian (low byte first), unsigned unless marked, raw = value x factor, rounded
[fw: controllers/can/can_dash.cpp:462] [lib: util/include/rusefi/scaled_channel.h:43]. Fields sent as
constant 0 are marked 0. A negative value in an unsigned field has no defined wire value.

| AiM ID | bytes 0-1 | bytes 2-3 | bytes 4-5 | bytes 6-7 |
| --- | --- | --- | --- | --- |
| 0x5F0 | RPM x1 | TPS1 % x650 | pedal % x650 | vehicle speed kph x100 |
| 0x5F1 | 0 (wheel FR) | 0 (FL) | 0 (RR) | 0 (RL) |
| 0x5F2 | (IAT degC + 45) x190 | (CLT + 45) x190 | (fuel temp + 45) x190 | (oil temp + 45) x190 |
| 0x5F3 | MAP mbar x10 | baro mbar x10 | oil pressure bar x1000 | injector fuel pressure bar x20 |
| 0x5F4 | boost (MAP - baro) bar x10000, vacuum undefined | battery V x3200 | fuel flow L/h x100 | detected gear, signed |
| 0x5F5 | 0 | 0 | 0 | fuel level % x100 |
| 0x5F6 | lambda 1 x2000 | lambda 2 x2000 | 0 | 0 |
| 0x5F7 | 0 | 0 | target lambda x2000 | target lambda x2000 |

| MS ID (base 1512 fixed) | bytes 0-1 | bytes 2-3 | bytes 4-5 | bytes 6-7 |
| --- | --- | --- | --- | --- |
| 0x5E8 | MAP kPa x10, signed | RPM x1 | CLT degF x10, signed | TPS % x10, signed |
| 0x5E9 | injection duration ms x1000 | same again (pw2) | IAT degF x10, signed | timing deg x10, signed |
| 0x5EA | byte 0 AFR target x10, byte 1 AFR x10 (lambda x 14.7) | short-term trim factor x10, signed: 1.00 = no trim is sent as 10, not as a percent | 0 (EGT) | injection duration ms x10, signed |
| 0x5EB | battery V x10 | 0 | 0 | byte 6 knock level x10, byte 7 0 |
| 0x5EC | vehicle speed kph x10 | 0 | 0 | 0 |

[fw: controllers/can/can_dash_ms.cpp:23]. A dash that expects the big-endian MS or AiM protocol
shows wrong values: set it to little-endian (Intel) per channel, or use the verbose broadcast with
the DBC, or write the frames in Lua [assumed: dash vendors' expected order not checked here].

## 6. CAN wideband controllers

Settings: "CAN O2 sensors" dialog (Sensors and CAN-bus menus). `enableAemXSeries` "Enable CAN
Wideband" needs both `canReadEnabled` and `canWriteEnabled`, else a critical error
[fw: init/sensor/init_lambda.cpp:51]. It also refuses an analog AFR input at the same time
[fw: init/sensor/init_sensors.cpp:52]. `widebandOnSecondBus` picks CAN1/CAN2 for all widebands.
Per sensor: `canWbo1_type`/`canWbo2_type` = RusEFI, AEM X-series, Disabled/Analog;
`canWbo1_reId`, `canWbo1_aemId` (same for 2).

| Type | Data IDs | Notes |
| --- | --- | --- |
| rusEFI WBO | 11-bit 0x190 [wbo: for_rusefi/wideband_can.h:45] + 2 x index (data) and +1 (diagnostic) [fw: controllers/sensors/impl/AemXSeriesLambda.cpp:34] | ID1 = 0x190/191, ID2 = 0x192/193 ... ID16 = 0x1AE/1AF. The ini labels for ID9-ID16 say "0x200/201".."0x20E/20F": that is wrong, the firmware uses 0x1A0-0x1AF. Standard frame must be DLC 8; lambda 0.0001/bit [wiki: rusEFI-Wideband-Controller] |
| AEM X-series | 29-bit 0x180 + index [fw: controllers/sensors/impl/AemXSeriesLambda.cpp:39] | Lambda big-endian 0.0001/bit; byte 6 bit 7 valid; byte 7 bit 6 fault [fw: controllers/sensors/impl/AemXSeriesLambda.cpp:171] |

ECU to WBO: 29-bit 0x0EF50000, DLC 2, every 50 ms on the wideband bus: byte 0 battery x10,
byte 1 bit 0 heater allowed [fw: controllers/can/rusefi_wideband.cpp:203]. The frame is sent only when
`enableAemXSeries` is on and `canWriteEnabled` is on. The wiki says the rusEFI broadcast must be on
for the WBO to work; the code does not need `enableVerboseCanTx`. Heater allowed follows the ECU's
O2 heater logic (engine running); `forceO2Heating` overrides it (bench only).

Timeout: no frame for 3 WBO periods (`WBO_TX_PERIOD_MS`, 10 ms [wbo: for_rusefi/wideband_can.h:48]) marks the sensor silent and invalid
[fw: controllers/sensors/impl/AemXSeriesLambda.cpp:12]. A protocol version newer or older than the
firmware supports raises a firmware error "Wideband controller index N has ... protocol version".
Fix: update ECU or WBO firmware [fw: controllers/sensors/impl/AemXSeriesLambda.cpp:204].

State codes, log "WBO1: State code" (`wb1stateCode`): 0 preheat, 1 warmup, 2 closed loop, 3 failed to
heat, 4 overheat, 5 underheat, 6 not heating (heater not allowed), 7 CAN silent. AEM units have no real state: 2 when valid, 1 when not valid, 8 when the fault bit is set [fw: controllers/sensors/impl/AemXSeriesLambda.cpp:112].
Other channels: "WBO1: Heater duty", "WBO1: Pump duty", "WBO1: Temperature", "WBO1: Nernst Voltage",
"WBO1: ESR", "WBO1: isValid", "WBO1: canSilent", "WBO1: fwUnsupported". Lambda reaches fuel logic as
"Lambda" (`lambdaValue`), smoothed by `afrExpAverageAlpha` (1 = no filter).

Index and firmware: dialog "rusEFI Wideband Tools" (only when CAN read and write are on). 2025/2026
WBO firmware: set "Target device HW ID" and "Required CAN ID", then "Set Index"; "Update to 2026-01
Firmware" or "Flash FW from SD card"; "Restart all WBO". Legacy 2023 firmware: connect exactly one WBO
and use "Update 2023 Firmware to 2026". Auto remap at start: `canWbo1_enableRemap` with
`canWbo1_reHwidx` (rusEFI type only). Bootloader traffic uses 29-bit 0x0EF0xxxx-0x0EF7xxxx and the
ACK 0x727573 [fw: controllers/can/rusefi_wideband.cpp:46]. Two WBOs with the same index both write
the same IDs: lambda jumps between banks. Set distinct indexes with only one WBO powered.

## 7. Other CAN inputs the firmware decodes

| Input | Settings | IDs and decoding |
| --- | --- | --- |
| CAN EGT (AEM X-series EGT or rusEFI WBO EGT) | `enableAemXSeriesEgt` "CAN EGT sensors"; needs `canReadEnabled` | 29-bit 0x000A0305 + n for EGT1-6, big-endian degC, 300 ms timeout, any bus [fw: controllers/sensors/impl/AemXSeriesEgt.cpp:6]. Leave the first two EGTs for CAN if SPI EGTs are also used |
| CAN VSS | `enableCanVss`, `canVssNbcType`, `canVssScaling` (dialog "CAN Vehicle Speed") | BMW_e46 0x1F0; W202 0x200; BMW E8x/E9x MK60e5 0x1A0; Nissan 350 0x284 (+0x285 rear axle for slip ratio); Hyundai PB 0x1F1 [fw: controllers/can/can_vss.cpp:45]. Speed times `canVssScaling`, 500 ms timeout, any bus |
| CAN VSS "Honda Civic9" | same | Selectable, filters 0x309, but the decoder has no Honda case: no speed, only "vss unsupported can option" prints [fw: controllers/can/can_vss.cpp:136]. Firmware bug at this commit; use Lua |
| `canInputBCM` "Read RPM matching VSS profile" | Experimental 2 | Registers an RPM ID (Honda Civic9 0x17C, Nissan 350 0x23D) but the handler is empty [fw: controllers/can/can_vss.cpp:199]. With the BMW, W202 or Hyundai VSS types it raises a firmware error instead [fw: controllers/can/can_vss.cpp:28]. Leave off |
| IMU | `imuType` MM5.10: 0x174, 0x178, 0x17C; Mercedes A0065422618 variant 0x150/0x151 | Ignored when `useSpiImu` is on [fw: controllers/can/can_rx.cpp:271]. "VAG" type decodes nothing |
| MS IO-box | `msIoBox0_id` ID1 0x200 / ID2 0x220 / ID3 0x240, `msIoBox0_vss` | Remote outputs, ADC and tach inputs, on CAN1 only, base..base+0x0E [fw: hw_layer/drivers/gpio/can_gpio_msiobox.cpp:597]. ID1 collides with the verbose broadcast default 0x200 |
| `canGpioType` | Experimental | DRT/MS protocol selector, parking-lot only |
| GDI4 module | automatic | Heartbeat watched by the limp manager [fw: controllers/can/can_rx.cpp:301] |
| Anything else | Lua | [lua.md](lua.md): sensors, keypads, OEM modules |

## 8. OBD-II, UDS, TunerStudio over CAN, firmware update

- OBD-II mode 01: always answers 11-bit 0x7DF requests with 0x7E8 on the bus the request came from
  (no setting to disable) [fw: controllers/can/obd2.cpp:210]. PIDs: supported lists, status, fuel
  system, load, CLT, STFT 1/2, MAP, RPM, speed, timing, IAT, MAF, TPS, lambda, fuel rate, module
  voltage, ethanol, oil temp. For gauges and apps, not diagnosis [wiki: CAN].
- UDS identity: 0x7E0 ReadDataByIdentifier F1A4 answers "rEFI" on 0x7E8, only in builds with
  `EFI_UDS` (M74.9) [fw: controllers/can/uds.cpp:7].
- TunerStudio over CAN: ISO-TP, PC to ECU 0x710, ECU to PC 0x720, on CAN1 unless the board overrides
  [fw: integration/rusefi_config.txt:2972]. The wiki overview lists 0x100/0x102, which is outdated. TunerStudio
  cannot talk to a CAN adapter itself; use rusEFI console "Tools > TunerStudio via CAN Proxy" then
  connect TunerStudio to localhost port 29001 [wiki: TS-over-CAN]. PCAN (Windows, macOS with MacCAN)
  or SocketCAN. `verboseIsoTp` prints ISO-TP debug.
- OpenBLT firmware update over CAN: host 29-bit 0x10667, ECU 0x107E1, 500 kbit/s, CAN1
  [fw: hw_layer/openblt/efi_blt_ids.h:17]. A frame 0x10667 with DLC 2 and data FF 00 on CAN1 makes the
  running ECU jump to the bootloader at once (engine stops) [fw: controllers/can/can_rx.cpp:35].

## 9. Bench/QC protocol: dangerous on a car bus

Extended IDs from 0x770000 [fw: controllers/can/can_bench_test.cpp:336]. Any frame on any bus with
29-bit ID 0x770002 and byte 0 = 0x66 puts the ECU into QC mode: firmware stops driving every output
until reboot. 0x77000C with 0x66 runs the TunerStudio bench-menu command set (byte 2-3 subsystem, 4-5 index): spark, injector, solenoid and Lua-output tests when the engine is stopped, clear warnings, wideband index changes and flashing, even engine-type preset changes [fw: controllers/bench_test.cpp:835].
0x770011 (set calibration) does nothing; 0x770012 returns a setting by hash [fw: controllers/bench_test.cpp:766]. No setting
disables these listeners. A foreign device using this range is unlikely but could stop every output:
always run `conflicts` on a capture of an unknown bus. `enableExtendedCanBroadcast` sends
0x770000/01/03/04/06/08/13/14 and 0x770017 (TS-over-CAN announcement) on CAN1.

## 10. Bus load

Worst-case bits per frame, including stuffing and interframe space: 11-bit = 47 + 8n + (34 + 8n - 1)/4;
29-bit = 67 + 8n + (54 + 8n - 1)/4, n = data bytes. An 8-byte 11-bit frame is about 135 bits:
500 kbit/s carries at most about 3700 such frames/s.

| Source | Frames/s | Load at 500 kbit/s |
| --- | --- | --- |
| Verbose, 50 ms | 240 | 6.5 % |
| Verbose, 10 ms (`canSleepPeriodMs` 10) | 1200 | 32 % |
| Haltech preset | 895 | 24 % (at its usual 1 Mbit/s: 12 %) |
| AiM preset | 800 | 22 % |
| Honda K preset | 450 | 12 % |
| rusEFI WBO | 2 frames per WBO every 10 ms (data + diagnostic) = 200/s [wbo: for_rusefi/wideband_can.h:48] [wbo: firmware/can.cpp:253] | about 5.4 % per WBO |

Keep total load under about 50 % [assumed; common practice so that low-priority IDs still get
through]. `rusefi_can.py summary` prints load of a capture, `conflicts` adds rusEFI's share.

## 11. Decision procedure: devices present -> what to configure

1. Does the device need data from rusEFI or send data to it? For each device write: direction,
   IDs, bitrate, 11/29-bit, byte order, rate, counters/checksums, timeout behaviour.
2. Device speaks a built-in protocol (rusEFI WBO, AEM wideband/EGT, a `canNbcType` cluster, AiM,
   Haltech, MS dash, OBD-II app): use the built-in option. Least load on the CPU, no script.
3. Device can import a DBC or be configured per channel (most aftermarket dashes, PDMs, loggers,
   RealDash): enable the verbose broadcast and give it `rusEFI_CAN_verbose.dbc`, shifted to the base.
4. Device has a fixed protocol rusEFI does not speak (OEM cluster not in the list, ABS, TCU, BCM,
   keypad, PDM inputs) or rusEFI must consume a value (wheel speed, gear, AC request, keypad
   buttons): Lua, see [lua.md](lua.md). Budget tick rate and RX queue (32 frames on F4).
5. OEM bus with original modules: put rusEFI on its own bus if the board has two. Keep the OEM
   bus for frames that mimic the old ECU; put aftermarket devices (WBO, dash, PDM) on the other bus.
   Never leave the original engine ECU on the same bus while rusEFI sends its IDs.
6. Choose bitrates: OEM bus fixed by the car (usually 500k). Aftermarket bus: 500k or 1M to suit
   the devices; every node on one bus at one rate.
7. Assign IDs: move `verboseCanBaseAddress` away from any used block (0x200-0x20B default overlaps
   MS IO-box ID1, W202 VSS 0x200, Mazda 0x201, rusEFI WBO ID9+). Check with `conflicts`.
8. Decide who terminates: exactly two 120 ohm at the two physical ends.
9. Write the change list (settings + Lua) and the verification: `caninfo`, "CAN: Tx err" stays 0,
   capture shows expected IDs at expected rates, the device displays plausible values.

## 12. Questionnaire to ask the user

- Board and firmware date; how many CAN buses are wired; which connector pins.
- For each device on each bus: make/model, does it terminate, bitrate, does it send, receive or both.
- Is any original factory module still on the bus (ECU, TCU, ABS, BCM, cluster, immobiliser)?
- Dash: which product; can it import a DBC; which channels must it show?
- Wideband: rusEFI WBO (which firmware year) or AEM; how many; which bus; indexes set?
- PDM/keypad: protocol (CANopen keypad, vendor protocol), which buttons map to what?
- Does anything need vehicle speed, gear or torque from the ECU, or send it to the ECU?
- Is a capture of the bus available (.trc, candump, SavvyCAN CSV, asc, BUSMASTER log)? Get one with
  the key on and engine off, and one idling.
- Any device docs or DBC from the vendor?

## 13. Fault finding

| Symptom | Likely cause | Check |
| --- | --- | --- |
| "CAN: Tx err" rises, `caninfo` err > 0, nothing received by others | No ACK: no other powered node, wrong bitrate, CAN-H/L swapped, listen-only on | Second node present and powered; `canBaudRate`; `can1ListenMode` |
| "CAN: Rx" stays 0 | `canReadEnabled` off, wrong pins, bitrate, termination, other nodes asleep | Ohmmeter 60 ohm; capture with a PC adapter |
| Rx counts but WBO "CAN silent" | Wrong `widebandOnSecondBus`, index, or type; DLC not 8 | Capture: 0x190 + 2n present? |
| Bus error frames, intermittent data | Missing or extra terminator, long stubs, unshielded runs near coils | Measure resistance; scope |
| Dash shows wrong scale or swapped bytes | DBC base or byte order wrong | `rusefi_can.py decode --dbc ... --base` |
| Two values fight (gauge flickers) | Duplicate ID from two senders | `conflicts`; same ID twice the rate in `summary` |
| OEM cluster shows faults although rusEFI sends the right value | Missing counter or checksum, or a frame the cluster also expects is absent | `summary` shows "cnt"/"chk" guesses; copy the pattern in Lua |
| ECU reboots when a tool connects | Tool sends 0x10667 FF 00 (OpenBLT) | Disconnect the flasher |
| Outputs dead until power cycle | QC mode via 0x770002 | Section 9 |
| Critical error "CAN2 device not configured" | Bus selected that has no pins | Section 2 |

Counters and checksums on OEM buses: modules reject frames whose rolling counter does not
advance or whose checksum is wrong. Common forms: 4-bit counter in a nibble, XOR of the other bytes
(seen on CanAm captures in the wiki tree), sum of bytes, Honda nibble sum, SAE J1850 CRC8 (Lua has
`crc8_j1850`). Identify with `rusefi_can.py summary` and confirm by watching the byte.

## 14. Logging and sniffing CAN

| Method | Where | Format | Notes |
| --- | --- | --- | --- |
| `verboseCan` / `verboseCan2` | rusEFI console | "CAN1 RX: ID 1f9(505) DLC 8: ..." and "... Sending CAN1 message: ID=1f9/l=8 ..." | No timestamps you can trust; heavy on busy buses |
| Built-in SLCAN sniffer | Second USB serial port, boards with two USB CDC (uaEFI Pro, purple-gateway); dialog "CAN Bus sniffer" | Lawicel text; with `canSnifferIncludeBus` CAN2 lines start with &, CAN3 with $ | Per bus, enable `canSniffer1_read` ("Listen bus (excl. ECU messages)", frames from other nodes) and/or `canSniffer1_listenOurs` ("Include frames we send"); same for bus 2. Defaults are not established in the code. Turn `canSnifferIncludeBus` off for SavvyCAN or slcand. Host must send C, S6, O [fw: controllers/can/can_sniffer.md] |
| rusEFI console SLCAN tab "Record" | PC | candump -L, buses can0/can1/can2 or canUnknown | Wall-clock time from the PC |
| PC adapter (PCAN, CANable, Kvaser...) | PC | .trc, candump, SavvyCAN CSV, .asc | Best timing; needed when rusEFI is not on the bus |
| SD card | ECU | none | The SD logger writes MLG output channels or trigger data, not CAN frames |
| Lua print | console | text | Max about 245 characters per line, lines dropped when flooded; not a data channel |

All of these formats are read by `scripts/rusefi_can.py`. Typical use:
`summary capture.trc`, `compare off.trc on.trc --labels off,on`, `watch capture.trc --id 1F9 --bytes 2-3 --be`,
`decode capture.trc --dbc rusEFI_CAN_verbose.dbc --base 0x300` (add `--ext` when `rusefiVerbose29b` = "29 bit"), `conflicts capture.trc --msq tune.msq`,
`find capture.trc --series log.csv --column RPM --offset-search`.

## 15. Usual bitrates and default IDs of common devices

Confirm every row against the device manual or a capture; many are configurable.

| Device | Bitrate | IDs | Source |
| --- | --- | --- | --- |
| rusEFI WBO (F0 module, also on-board on Hellen/uaEFI) | 500 kbit/s fixed in its firmware | 11-bit 0x190 + 2 x index, +1; ECU status 0x0EF50000 (29-bit) | [wbo: firmware/boards/f0_module/port_shared.cpp:15] [wbo: for_rusefi/wideband_can.h:45] |
| AEM X-series UEGO / EGT | 500 kbit/s [assumed] | 29-bit 0x180 + n (UEGO), 0x000A0305 + n (EGT) | [fw: controllers/sensors/impl/AemXSeriesLambda.cpp:39] |
| Haltech-protocol dash | 1 Mbit/s, enforced by the rusEFI preset | 0x360-0x3EF, 0x470-0x472 | [fw: controllers/can/can_dash_haltech.cpp:15] |
| AiM dash on the rusEFI AiM preset | set the dash to the bus rate; 1 Mbit/s and 500 kbit/s are both common [assumed] | 0x5F0-0x5F7 | section 5.1 |
| MS-broadcast dash | 500 kbit/s [assumed] | 0x5E8-0x5EC | section 5.1 |
| OBD-II tools | 500 kbit/s | request 0x7DF, reply 0x7E8 | [fw: controllers/can/obd2.h:11] |
| CANopen keypad, Grayhill 3K | 250 kbit/s default | node set in the keypad | [fw: controllers/lua/examples/canopen-keypad.lua:1] |
| CANopen keypad, Blink Marine PKP | 125 kbit/s, node 0x15 out of the box | 0x195 buttons, 0x215 LEDs, 0x715 heartbeat | [assumed; vendor defaults, check the manual] |
| OEM powertrain buses (Ford, VAG, BMW PT-CAN, Nissan, Honda) | mostly 500 kbit/s | car specific | [assumed]; read the header of a capture |

All nodes on one bus share one bitrate: a 125k keypad cannot sit on a 1M AiM bus. Change the
keypad's rate (CANopen LSS or the vendor tool) or give it its own bus.

## 16. Taking over an OEM cluster or body bus

1. Capture the bus with the original ECU fitted: key on engine off, idle, a drive or rev sweep
   (`.trc`, candump, SavvyCAN). Then capture key on with the original ECU unplugged.
2. `rusefi_can.py compare with_ecu.trc no_ecu.trc --labels ecu,noecu`: IDs present only with the
   ECU are the frames rusEFI (or Lua) must send. IDs present in both belong to other modules: never
   send those.
3. `rusefi_can.py signals with_ecu.trc`: ranks smooth 16-bit fields, groups of four (wheel
   speeds, with an offset hint) and correlated pairs with their raw ratio; RPM and speed stand out
   (RPM/speed changes in steps with the gear). Confirm with `watch --id ... --bytes ... --be`. If a
   rusEFI log of the same drive exists, `find` correlates against "RPM". `summary` warns about clock
   jumps and silent gaps; when it does, rates are lower bounds.
4. For each ECU-only ID: rate, DLC, which bytes change, counter and checksum (`summary`). Replay bytes
   that never change as constants copied from the capture.
5. Prefer a `canNbcType` preset when the car is on the list. Otherwise write the frames in Lua
   ([lua.md](lua.md) 8.5): same ID, same DLC, same period, counters advancing, checksum computed.
   Check the plan with `conflicts capture --tx-id ID:bus:period` for every Lua frame.
6. Immobiliser, airbag, ABS and EPS frames often carry challenge-response or checksum schemes that a
   replay cannot satisfy: expect warning lamps; the original immobiliser function is lost. Do not
   copy a challenge-response frame byte for byte.
7. Verify with a new capture: no duplicate IDs, period within a few ms of the original, the cluster
   needle moves, no new warning lamps after 5 minutes.

## 17. CANopen ID planning

CANopen derives IDs from the node ID n (1..127): NMT 0x000; SYNC 0x080; EMCY 0x080 + n; TPDO1-4
0x180/0x280/0x380/0x480 + n; RPDO1-4 0x200/0x300/0x400/0x500 + n; SDO 0x580 + n and 0x600 + n;
boot-up and heartbeat 0x700 + n [assumed; CiA 301 predefined connection set]. Collisions with rusEFI:

| Node IDs | Frames | Collides with |
| --- | --- | --- |
| 0x10-0x1F | TPDO1 0x190-0x19F | rusEFI WBO data 0x190-0x19F |
| 0x20-0x2F | TPDO1 0x1A0-0x1AF | rusEFI WBO ID9-16 |
| 0x00-0x0B | RPDO1 0x200-0x20B | verbose broadcast at default base, MS IO-box ID1 |
| 0x68-0x6C | SDO 0x5E8-0x5EC | MS dash preset |
| 0x70-0x77 | SDO 0x5F0-0x5F7 | AiM preset |
| 0x60-0x76 | RPDO2 0x360-0x376 | Haltech preset |

Pick a node ID whose whole block (0x080+n ... 0x700+n) is clear of every ID in the plan, for
example 0x30-0x5F with rusEFI defaults, and run `rusefi_can.py conflicts` with `--tx-id` for every
frame Lua will send. The ECU must send NMT start (0x000, data 01 n) after the keypad boots, or the
keypad stays pre-operational and sends no button frames. The keypad's 0x700 + n frame is the
boot-up message (data 00) once, then a periodic heartbeat (data 05 operational, 7F pre-operational):
react to 00 and 7F, not to every frame.

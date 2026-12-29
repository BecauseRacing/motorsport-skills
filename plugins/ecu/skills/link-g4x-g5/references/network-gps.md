# Link G4X and G5: Wi-Fi, Ethernet and GPS

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Which ECU has what
- 2. Connecting PCLink over a network
- 3. IP settings
- 4. Wi-Fi
- 5. Wifi Status and status LEDs
- 6. GPS settings
- 7. GPS states and values
- 8. Dead reckoning calibration
- 9. GPS over CAN
- 10. Clock (RTC)
- Runtime values to log
- Flaws to look for
- Not documented

## 1. Which ECU has what

| ECU | Wi-Fi | Ethernet | Internal GPS |
| --- | --- | --- | --- |
| G4X, all | no [assumed: the help describes Wi-Fi for G5 only] | no [assumed] | no; some GPS runtimes exist for data from CAN [help: ecu_firmware_version_information] |
| Voodoo Pro | yes, AP and Client [help: wifi] | no: USB or Wi-Fi [pdf: g5-voodoo-pro-quickstart-guide p2] | yes [help: ecu_firmware_version_information] |
| Voodoo Pro V2 | yes [pdf: g5-voodoo-pro-v2-quickstart-guide p2] | yes [pdf: g5-voodoo-pro-v2-quickstart-guide p2] | connector fitted [pdf: g5-voodoo-pro-v2-quickstart-guide p5] |
| Voodoo Neo 4, Neo 6 | yes [pdf: neo4-quickstart-guide p2, neo6-quickstart-guide-2025-06 p2] | yes [pdf: neo4-quickstart-guide p2, neo6-quickstart-guide-2025-06 p2] | connector fitted [pdf: neo4-quickstart-guide p8, neo6-quickstart-guide-2025-06 p6] |
| G5 plug-ins such as Patrol Y61 | plug fitted [help: g5plugin_connections] | plug fitted | plug fitted |
| GT86/BRZ plug-in | section excluded for this ECU [help: g5plugin_connections] | excluded | excluded |

- GPS antenna plug: SMA, socket centre on the ECU. Wi-Fi: RP-SMA, pin centre on the ECU. The two look alike and do
  not fit each other properly. Antennas for both come with the G5 plug-ins, the Ethernet cable does not
  [help: g5plugin_connections].
- Ethernet plug WEiPU SF810B/P8: 1 Orange/White, 2 Orange, 3 Green/White, 4 Green, 5 Blue/White, 6 Blue, 7
  Brown/White, 8 Brown [img: hmfile_hash_9bcdf858.jpg].
- Wi-Fi came with G5 7.2.5, internal GPS with G5 7.1.370, Ethernet with G5 7.6.5
  [help: ecu_firmware_version_information].

## 2. Connecting PCLink over a network

- PCLink `Options` > `Connection` > `Connection Port`: `Auto` searches Ethernet, WiFi, USB and COM; `Network`
  searches Ethernet and WiFi only; `USB` finds only USB [help: options, network]. The Wi-Fi page calls the choice
  `WIFI` [help: wifi]; the option list does not have it.
- F3 opens the search window with serial number and IP address of each ECU found [help: wifi].
- USB and WiFi can be connected at the same time by two devices [help: wifi].
- **Firmware updates are disabled over WiFi** [help: wifi].

## 3. IP settings

`Network` folder of the ECU settings; valid for Ethernet and Wi-Fi [help: network].

| Setting | Options | Meaning |
| --- | --- | --- |
| `IP Acquisition Mode` | `Automatic`, `Static` | Automatic: the network gives the address. Static: the ECU uses `IP Address`, and does not connect if it is taken or invalid |
| `IP Address` | four numbers | shows the address in Automatic, sets it in Static |
| `Netmask` | four numbers, visible in Static only | 255 = this part must be equal on all devices, 0 = free |

With a direct cable from ECU to laptop nothing hands out addresses unless the ECU or laptop does. If `Automatic`
finds nothing, try `Static` on both sides with the same netmask [assumed].

## 4. Wi-Fi

`Network` > `WiFi` folder [help: network]. Off by default, so the first setup needs USB [help: wifi].

| Setting | Options | Note [help: wifi] |
| --- | --- | --- |
| `Connection Mode` | `Disabled`, `AP`, `Client` | AP: the ECU makes its own network. Client: the ECU joins an existing one; **Client only on Voodoo Pro** |
| `SSID Display Status` | shown or hidden | AP only |
| `SSID`, `Password` | text | AP: the ECU's own. Client: those of the existing network |

- Every change needs a Store (F4) **and** an ECU power cycle [help: wifi].
- Wi-Fi settings are not part of the tune file [help: wifi]. Loading a tune does not carry them over.
- Known problems: PCLink sometimes does not find the ECU, press `refresh` until it does; some laptop adapters work
  badly with the Voodoo Pro, try a USB adapter [help: wifi].

## 5. Wifi Status and status LEDs

Runtime `Wifi Status` [help: wifi]:

| State | Meaning |
| --- | --- |
| Setup | internal set-up running |
| Discovering | ready, waiting for PCLink |
| Connected | PCLink is connected over WiFi |
| Disconnected | not connectable, for example `Connection Mode` = Disabled |
| Unavailable | this ECU has no WiFi |

Middle LED (LED 2). The meaning depends on the communication board's firmware ("Comms Firmware", shown in PCLink
when connected [assumed]) [help: ecu_fault_codes].

| LED 2 | Voodoo Pro, Comms 1.5.xx or newer | Voodoo Pro, Comms before 1.5.xx | Neo 4, Neo 6, Pro V2, G5 Core plug-ins |
| --- | --- | --- | --- |
| off | no USB, WiFi off | WiFi off | no USB, no Ethernet, WiFi off |
| solid blue | USB in, PCLink not connected | Client mode, joined the network | USB in, PCLink not connected |
| flashing blue | - | Client mode | - |
| solid orange | Client mode, joined, PCLink not connected | - | - |
| solid white | AP mode, PCLink not connected | client connected over TCP/IP | WiFi on, PCLink not connected |
| solid purple | - | - | Ethernet in, PCLink not connected |
| flashing green | - | AP mode | - |
| solid green | PCLink connected | AP mode, PCLink connected over WiFi | PCLink connected |
| changing colours | several ways to connect are ready | - | same |

The help contradicts itself on colours. The Wi-Fi page gives AP flashing green, then solid green with PCLink;
Client solid blue, then solid white with PCLink. That matches the pre-1.5.xx column, not the newer ones
[help: wifi, ecu_fault_codes].

Right LED (LED 3), all these G5 ECUs [help: ecu_fault_codes]:

| ECU logging | GPS off | GPS enabled | GPS locked | GPS error |
| --- | --- | --- | --- | --- |
| Off | off | flashing blue | solid blue | flashing purple |
| Armed | flashing green | flashing white | alternating blue/white | flashing purple |
| Running | solid green | alternating green/white | solid white | flashing purple |
| Error | flashing yellow | flashing yellow | flashing yellow | flashing red |

## 6. GPS settings

`GPS` folder [help: gps_settings]:

| Setting | Options | Note |
| --- | --- | --- |
| `GPS Source` | CAN bus or the internal module | chooses only whether the internal module runs. **CAN data still overwrites the runtimes** when the internal module is selected |
| `Time Zone Offset` | offset | applied to the `GPS Time` hour. Internal GPS only. No daylight saving. Must be set again when a tune from before 7.6.5 is loaded [help: pclink_version_information] |
| `RTC Source` | `PCLink`, `GPS UTC Time` | section 10 |

- Constellations: GPS, GLONASS, Galileo, BeiDou if the antenna supports them [help: gps_settings].
- Antenna on the centre of a steel roof, logo side up, clear view of the sky; under the windscreen works with less
  signal [help: gps_settings].
- With sensor fusion (satellites plus accelerometer and gyroscope) the update rate reaches 50 Hz
  [help: gps_settings].

## 7. GPS states and values

| `GPS Status` [help: gps_runtimes] | Meaning |
| --- | --- |
| Off | GPS function off |
| Fault | module error |
| Acquiring | searching |
| Locked | gives navigation data, see `GPS Fix Status` |
| Loss of Signal | works from the last position; look at `GPS Fix Status` for dead reckoning |
| Signal Fault | antenna fault or no antenna |

| `GPS Fix Status` [help: gps_runtimes] | What is usable |
| --- | --- |
| None | nothing |
| Dead Reckoning | estimate from the sensors, no satellites |
| 2D Fix | position, no height; `GPS Speed` ignores climb and descent |
| 3D Fix | all, but the dead reckoning calibration is not finished |
| GNSS and Dead Reckoning | all, calibrated |
| Time Only | time only |

| Runtime [help: gps_runtimes] | Meaning |
| --- | --- |
| `Latitude` | degrees north positive, south negative, 7 decimals |
| `Longitude` | degrees east positive, west negative, 7 decimals |
| `GPS Height` | above the WGS84 ellipsoid, not exactly sea level |
| `GPS Speed` | speed through 3D space |
| `GPS Heading` | direction of travel, 0 = true north |
| `GPS Horizontal Accuracy`, `GPS Vertical Accuracy` | uncertainty of position and of height |
| `GPS UTC Time` | Help: seconds since the start of 1 January **1960**, no time zone (Unix time = value - 315,619,200 [assumed: arithmetic]). Logs differ, see below |
| `GPS Number of Satellites` | satellites used for the fix |
| `GPS Time Hour`, `Minute`, seconds | from UTC; hour and minute include `Time Zone Offset`. The help prints the seconds entry as a second "GPS Time Hour" |

**`GPS UTC Time` in real logs.** In two ECU logs of a Voodoo Pro (7.2.5), named 2024-03-14 and 2024-03-22, it starts at
410,144,608 and 496,551,328 and rises by about 1000 per second [web: sample-ecu-log-llg5]. As seconds since 1960 that is
1972 and 1975. As milliseconds of the GPS week, which starts on Sunday, it is Thursday 17:55:44 and Friday 17:55:51: the
weekdays of both dates [assumed: arithmetic]. The times of day do not confirm it: the files are named 2;04;31 pm
and 11;20;32 am, and if those are recording times no single time zone fits both. Look at the size
and the rate of the value before you convert it.

`GPS Speed` can be a speed source and the source of the `Acceleration` parameter [help: speed_sources], and the
source of the idle speed lockout [help: idle_lockouts]. The `GPS Plot` view draws the track from a log
[help: gpsplot].

## 8. Dead reckoning calibration

Needed once for sensor fusion and dead reckoning; kept by backup power [help: gps_settings].

1. Stand still in the open until `GPS Fix Status` is `3D Fix`.
2. Drive about 10 turns of at least 90 degrees, left or right in any order, and at least 100 m straight at 40 km/h
   or more.
3. Finished when the status is `GNSS and Dead Reckoning`. If not, repeat.

The orientation is learned, so move the ECU and it has to be done again [assumed].

## 9. GPS over CAN

- Most GPS runtimes can be written by a user stream since G4X 6.29.5 / G5 7.6.5, and a selection is visible on G4X
  [help: ecu_firmware_version_information].
- `Latitude` and `Longitude` have a built-in factor of 10^7: 90.0000001 deg is 900000001 on the bus with multiplier
  and divider 1 [help: gps_runtimes]. Use a signed 32 bit field [assumed]. Rules in [can-stream.md](can-stream.md).
- Time over CAN: each time runtime is written separately with its own offset, `Time Zone Offset` does not apply
  [help: gps_settings].
- A stream that writes GPS values must be off when the internal module is used, otherwise both write the same
  runtimes [help: gps_settings].

## 10. Clock (RTC)

Only on Voodoo Neo 4, Neo 6, Pro, Pro V2 and G5 Core plug-ins: `RTC Time Year`, `Month`, `Day`, `Hour`, `Minute`,
seconds [help: rtc_runtimes].

- `PCLink`: set from the computer at each connection. `GPS UTC Time`: updated while `GPS Status` is `Locked`, runs
  on from the last time without a fix, and includes `Time Zone Offset` [help: gps_settings, rtc_runtimes].
- The log download window tags files with this clock on Neo 4 and Neo 6 only [help: pclink_version_information]. A
  wrong laptop clock then gives wrong file times.

## Runtime values to log

`GPS Status`, `GPS Fix Status`, `GPS Speed`, `Latitude`, `Longitude`, `GPS Heading`, `GPS Horizontal Accuracy`,
`GPS Number of Satellites`; `Wifi Status` when a connection fails.

## Flaws to look for

- `GPS Speed` used for traction or acceleration while `GPS Fix Status` is `Dead Reckoning` or `2D Fix`: the value
  is an estimate or lacks climb.
- GPS values jump between two positions: a CAN stream writes them while the internal module runs.
- `Signal Fault`: antenna missing, or on the Wi-Fi plug.
- Fix never gets past `3D Fix`: calibration drive not done.
- Wi-Fi changed but not active: no Store, or no power cycle.
- `Client` chosen on an ECU other than the Voodoo Pro.
- Log times an hour off: `Time Zone Offset` not changed for daylight saving, or not set again after the 7.6.5
  update.

## Not documented

- Wi-Fi standard, frequency band and default SSID or password; IP address of the ECU in AP mode.
- Satellite-only update rate, and the rate of the GPS runtimes in a log.
- Whether Client mode also exists on Voodoo Pro V2: the help names only "G5 Voodoo Pro".

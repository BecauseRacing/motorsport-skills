# BMW MS41: logging

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- What to use
- Connection
- Frame format
- Ways to read values
- Sample rate
- One row is not one moment
- Byte order
- Tools and their files
- What to log per job
- What a log shows
- Flaws to look for
- What is not known

All sections hold for MS41.0, MS41.1 and MS41.2 unless they say otherwise. Everything marked [measured] comes from one car with a 1429373 DME (ID59, MS41.0). The channels themselves: [log-channels.md](log-channels.md).

## What to use

MS41 is logged over the diagnosis line (K-line) with BMW's DS2 protocol. The stock program answers memory reads, so no patch is needed. [log: car-live-once.jsonl] The addresses are RAM addresses of the program, so the part number of the program decides which ones are right, not the calibration in the DME. Read the part number first.

| Tool | Gives | Note |
| --- | --- | --- |
| BimmerStein ECU Tool | CSV | its logger definition has all channels for 1429861, 1437806, 1406464 and MS41.3, only the shared ones for other numbers [repo: CAATZ/BimmerStein-ECU-Tool/logger_definitions/BimmerStein MS41 Logger Definitions.xml]. Its standard telegram list also records load, trims, battery and injection time for every other number, from a column that may be wrong [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py]: see [log-channels.md](log-channels.md#channels-that-move-with-the-part-number) |
| BimmerStein Tuning Suite | CSV | needs a logger definition from you [repo: CAATZ/bimmerstein-tuning-suite/manual/USER_MANUAL.md] |
| e36cli | CSV or JSONL | profiles for nine part numbers and MS41.3; only the one for 1429373 was checked on a car, and only in part [repo: jjshoots/e36cli/README.md, jjshoots/e36cli/data/profiles/*] |
| RomRaider Logger | not in the sources | supports DS2 [repo: jjshoots/e36cli/research/ds2-protocol.md]; the BimmerStein file has the layout of a RomRaider logger definition [assumed: from its elements / load it in RomRaider] |
| Logger.S | SD card | ESP32 board for the K-line; its firmware is closed [wiki: Logger.S] |

There is no published TunerPro log definition for MS41: the wiki section is empty. [wiki: Logger Definition Files#Siemens MS41] MS42 and MS43 definitions do not work. The "extended logging" of those DMEs is a patch that MS41 does not have.

## Connection

- 9600 baud, 8 data bits, even parity, 1 stop bit, DME address 0x12. [ldef: Engine RPM] [repo: jjshoots/e36cli/research/ds2-protocol.md] BimmerStein's code opens the port with 2 stop bits by default, its own logger definition says 1. [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py] The second stop bit is only idle time on the line, so both work.
- No wake-up sequence: open the port and send. [repo: jjshoots/e36cli/research/ds2-protocol.md] Ignition on is enough. [log: car-koeo-live-all.jsonl]
- Cable: KKL cable (VAG 409.1) with an FTDI chip, or an INPA K+DCAN cable with OBD pins 7 and 8 joined. [repo: jjshoots/e36cli/README.md] [wiki: How to connect#INPA K+DCAN Communication Issues] An ELM327 does not speak DS2. [repo: jjshoots/e36cli/research/ds2-protocol.md]
- Plug: the round 20-pin connector in the engine bay, or the OBD-II connector. Pins of the round connector, not of the DME:

| Pin | Line | Reaches |
| --- | --- | --- |
| 17 | TXD II | engine, transmission and EML control modules, and pin 2 for the OBD-II connector when the cap is on |
| 20 | TXD | ABS/ASC and the other control modules |
| 15 | RXD | the same modules as pin 20, "limited use" |

[train: 90] So BMW's drawing for MS41.1 and MS41.2 puts the DME on pin 17. The e36cli README names pin 20 as the K-line; its own notes list both pins as K-lines and give a wiring from OBD pin 7 to round pin 17 as proven. [repo: jjshoots/e36cli/README.md, jjshoots/e36cli/research/ds2-protocol.md] Start with pin 17. An adapter that carries only pin 20 may reach the body modules and not the DME [assumed: from the drawing / identify request on each pin]. For MS41.0 there is no drawing here.
- The OBD-II connector reaches the DME only with the cap on the 20-pin connector: the cap joins its pins 2 and 17. [train: 90]
- FTDI cable on Linux: set the latency timer from 16 ms to 1 ms. [repo: jjshoots/e36cli/README.md]
- Faster transfer modes of the flashing tools do not apply here: diagnosis runs at 9600 baud. [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md]
- One program at a time. A second one on the same port breaks both. [repo: jjshoots/e36cli/car/log.md]

## Frame format

`address, length, data ..., checksum`. The length counts the whole frame, the checksum is the XOR of all bytes before it. The line echoes every byte you send: drop the echo. The third byte of a reply is the status: 0xA0 is good. [repo: jjshoots/e36cli/research/ds2-protocol.md] [log: car-live-once.jsonl]

| Job | Request | Reply |
| --- | --- | --- |
| Identify | `12 04 00 16` | 46 bytes; the first 7 characters behind the status are the part number |
| Read 12 bytes of RAM from 0xDA2A | `12 09 06 00 00 DA 2A 0C E1` | `12 10 A0`, 12 bytes, checksum |
| Status block | `12 05 0B 03 1F` | 29 bytes, 25 of them data |

[log: car-live-once.jsonl] for the first two, [repo: jjshoots/e36cli/research/ms41-data.md] for the last. The reply to identify also holds the serial number: remove it before you pass a capture on. [repo: jjshoots/e36cli/car/README.md]

## Ways to read values

### Memory read, 0x06

`12 09 06`, then the address in 4 bytes, high byte first, then the count. BimmerStein uses up to 247 bytes per read. [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py] The largest complete read in the captures is 112 bytes; reads of 248 bytes ran into the time limit of the tool. [log: car-ram-dump.jsonl] Any RAM address can be asked for, so this is the way to test a doubtful channel. Values come as they lie in memory: little-endian. [log: car-live-once.jsonl]

### Batch telegram, 0x0B 0x01 and 0x0B 0x00

The list of addresses is sent once, then a 5-byte request returns all values.

- Setup: `12, 6 + 5 x N, 0B 01, N`, then per value one type byte (0 = one byte, 1 = word) and 4 address bytes, high byte first, then the checksum. Up to 49 values. Words need an even address. The DME answers with an empty 4-byte reply.
- Poll: `12 05 0B 00 1C`. The reply holds the values in the order of the list, words high byte first.

[repo: CAATZ/BimmerStein-ECU-Tool/ds2.py] Example for engine speed, air mass and throttle: `12 15 0B 01 03 01 00 00 DA 2A 01 00 00 DA 34 00 00 00 E8 D0 28`.

An older description of this telegram speaks of a "session number 0x1A", two header entries and 2-byte group headers in the reply. [repo: jjshoots/e36cli/research/ms41-data.md] The author of the tool has since corrected it: 0x1A was the number of entries. [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py]

No capture of the car uses the telegram, so it is not [measured] here.

### Status block, 0x0B 0x03

A fixed set of 17 values in one reply, words high byte first. It needs no RAM address, so it is the first choice for a part number without published addresses. The traces with a known variant come from MS41.1. [repo: jjshoots/e36cli/research/ds2-protocol.md, jjshoots/e36cli/research/ms41-data.md] Layout: [log-channels.md](log-channels.md).

### Single analog input, 0x0B 0x02

`12 09 0B 02 0E 00 00`, channel, checksum: one input per request. Channel 1 is the front lambda sensor of bank 1, 2 of bank 2, 4 the throttle, 6 the mass air flow meter. [repo: jjshoots/e36cli/research/ds2-protocol.md] Channel 7 is the battery voltage. [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py] The memory read of the same inputs is faster because one request returns all of them.

## Sample rate

A byte takes 1.15 ms at 9600 baud (11 bits). The waiting time of the DME comes on top, so the number of requests per row decides the rate more than the number of values.

| Case | Rate | Source |
| --- | --- | --- |
| Memory read of 1 byte | 51 to 75 ms until the reply is complete | [log: car-live-once.jsonl] |
| Memory read of 112 bytes | 223 ms | [log: car-ram-dump.jsonl] |
| e36cli, 31 channels, 12 memory reads per row | 0.96 rows/s | [log: car-coldstart.csv, car-koeo-live-all.jsonl] |
| e36cli, 11 channels | 2.1 rows/s | [log: car-revtest.csv] |
| Status block | 8 to 10 per second reported | [repo: jjshoots/e36cli/research/ds2-protocol.md] |
| Telegram with 24 values | about 9 per second reported | [repo: jjshoots/e36cli/research/ms41-data.md] |

- The telegram figure fits the arithmetic: 43 bytes need 49 ms, plus the waiting time.
- What limits the row rate of memory reads is how far apart the addresses are. Channels between 0xDA2A and 0xDA63 come with one request. Add the injection time and the trims, and every further block costs about 0.1 s.
- To tell a wrong air mass curve from wrong map cells, hold each meter voltage, in steps of about 0.1 V, at three speeds or more that are not all neighbouring rows of the map. Two speeds are weak: two cells wrong by the same amount look like a curve. Go on until the error is gone at both ends of the voltage range, or the corrected curve steps back to the old one and falls. A block of cells three rows high still looks like a curve: only a speed outside it shows the difference. The map interpolates, so cells beside a wrong one show part of its error. [assumed: arithmetic of the map]
- 9 rows/s give one row per 110 ms: a pull in second gear from 3000 to 6500 rpm has about 30 rows [assumed: a pull of 3 to 4 s]. At 1 row/s it has 3 or 4. Do not judge ignition or fuel over engine speed from such a log.
- The adapter of the logged car dropped off the USB port under continuous traffic. Closing and reopening the port every 40 rows got through that session; the author has not yet proven it on a long run. [repo: jjshoots/e36cli/car/log.md]

## One row is not one moment

With memory reads the values of a row are collected one after the other: with 31 channels the last one is up to a second younger than the first. [log: car-coldstart.csv] At idle this does not matter. In a throttle movement do not divide one channel by another unless both came in the same request. Values of one telegram or one status block belong together.

Air mass over engine speed does not give the cylinder filling in a fast throttle movement either, because the air that fills the manifold passes the meter too [assumed: general engine behaviour]. The first row of the blip log: 119.5 kg/h at 794 rpm would be 836 mg/stroke. [log: car-revtest.csv] There the two values can also be from different moments.

## Byte order

| Way | Words |
| --- | --- |
| Memory read | little-endian |
| Telegram, status block, analog input | big-endian |

A logger definition marks its words as little-endian, because it describes the memory. A tool that uses it for a telegram has to swap the bytes. Swapped engine speed is easy to see: 705 rpm is 0x02C1, the wrong order gives 49410. Swapped trims are not: 0x8011 is +0.03 %, 0x1180 is -43 %. If trims jump between large values while the engine runs smoothly, suspect the byte order.

The one-byte short trim of the telegram: BimmerStein's standard list of 24 values reads only the high byte of the short trim, at the address of the word + 1. Scale it as `(x-128)*100/256`. A step is 0.39 %. [repo: CAATZ/BimmerStein-ECU-Tool/ds2.py]

## Tools and their files

| | e36cli | BimmerStein ECU Tool | BimmerStein Tuning Suite |
| --- | --- | --- | --- |
| First column | `t`, seconds, 3 decimals | `Time`, seconds from the first row, 3 decimals | `Time (msec)` from the first row, or `Time` with absolute time in ms |
| Second column | first channel | `Datetime`, `2026-01-31 12:00:00.000` | first channel |
| Channel header | short name, `?` behind it if the author did not verify it: `inj_pw?` | name of the logger definition, `Engine RPM`; the unit follows in square brackets if it is not the usual one: `Name [unit]` | `Name (unit) [id]`, for example `Engine RPM (RPM) [P8]` |
| Missing value | empty | empty | empty |
| Gap | row with a time and no values: the link was lost | rows are missing or cells are empty | not described |
| File name | chosen by the user | in the folder `logs/` | `ecueditorlog_<date>_<time>.csv`, a free word may stand before the date |

[repo: jjshoots/e36cli/src/e36cli/datalog.py] [repo: CAATZ/BimmerStein-ECU-Tool/live_data.py, CAATZ/BimmerStein-ECU-Tool/live_log.py] [repo: CAATZ/bimmerstein-tuning-suite/ecueditor/core/logger/recorder.py]

- All three write UTF-8 with commas and decimal points.
- States in a BimmerStein file can be words such as `Active` or `Off` instead of 1 and 0. [repo: CAATZ/BimmerStein-ECU-Tool/live_log.py]
- e36cli also writes JSONL: one object per row with `t` and `params`, each with `value` and `verified`. The raw captures are another JSONL form with `dir` (`tx` or `rx`) and the bytes as hex. [repo: jjshoots/e36cli/src/e36cli/datalog.py] [log: car-live-once.jsonl]
- Column names of e36cli changed between versions. `knock_retard` became `ignition_angle`, `ltft_b1` became `lambda_integrator_b1`, and the scaling of `load`, `knock_retard_global` and the lambda channels changed with them. The three CSV captures have the old names. [log: car-coldstart.csv] [repo: jjshoots/e36cli/data/profiles/ms41.0-1429373.toml] `load`, `knock_retard_global` and `o2_front_b1` kept their names, so look at the neighbours: a file with `ltft_b1` or `knock_retard` has the old scalings, one with `lambda_integrator_b1` or `ignition_angle` the new ones. The values show it too: lambda channels in volts (old, up to 4.9) or percent (new), load at idle 1 to 2 (old) or about 100 (new).
- The format of a RomRaider log is not in the sources. Ask for the header line and one data row.

## What to log per job

Log few channels, and those that need the fewest requests. Always log engine speed, air mass and coolant temperature: they lie in one block and show what the engine was doing.

| Job | Add |
| --- | --- |
| Mass air flow meter curve | meter voltage, all trims of both banks, load |
| Base fuel map | injection time, load, all trims, lambda sensor voltages, throttle, an external wideband |
| Full load | external wideband, injection time, load, throttle, battery voltage, ignition angle |
| Ignition and knock | "Ignition Advance" (0xE989), "Knock Retard" (0xE98D) and "Knock Retard (Global)" (0xE9D9), all raw; load, intake air temperature |
| Idle | throttle voltage, idle controller value, ignition angle, trims |
| Injector change | injection time, battery voltage, trims at idle and at part load |

- The stock front sensors are not wideband sensors: they switch around lambda 1, see [log-channels.md](log-channels.md). Log a wideband with its own recorder and align both files at a clear event, for example a lift from the throttle.
- Alternatively read a spare voltage input: a rear lambda input on a car without rear sensors is only a voltage to the DME, 0 to 5 V in 1023 steps. [repo: jjshoots/e36cli/data/profiles/ms41.0.toml] The input is made for a titania sensor, so compare the logged voltage with the wideband's display at two points. Limits and monitors to change in ID42, ID60, ID12 and ID85: [lambda.md](lambda.md#wideband).

Ask with every log: part number (from the identify reply or from the file at 0x6025), the bin that was in the DME, the tool with its version, the logger definition, and what is changed on the car.

## What a log shows

From the one car, neutral, at most 4074 rpm. [log: car-coldstart.csv, car-revtest.csv, car-b1fixed.csv]

| Event | Pattern |
| --- | --- |
| Ignition on, engine off | speed, air mass and injection time 0; coolant and intake air at the same value after a night; dead or open lambda channel 4.9 V |
| Start | battery voltage drops (9.99 V logged), injection time 7.0 ms in the first row at 30 deg C coolant, 8.7 ms in the next |
| Open loop | short trim word exactly 32768 (0 %), lambda voltage does not switch |
| Closed loop | lambda voltage switches between about 0.5 and 4.8 V; the controller adds fuel at high voltage (lean) and takes fuel away at low voltage (rich) |
| Overrun fuel cut | after the lift at 4074 rpm: throttle closed, lambda voltage 4.80 to 4.82 V, total fuel factor back at the adaptation alone (+11.99 %), so the controller is at 0. The short trim word holds its last value |
| Lift without fuel cut | after the lifts at 2362 and 2230 rpm: throttle closed, lambda voltage 0.44 to 0.61 V (rich) for 3 to 6 s, total fuel factor falls slowly |
| Dead front sensor | voltage constant at 4.87 to 4.90 V in every state, short trim of that bank exactly 0; its adaptation still acts |

## Flaws to look for

- Part number does not match the address column the tool used. Channels that then look plausible: engine speed, temperatures, air mass, throttle. Wrong: load, battery voltage and trims; injection time too between MS41.0 and the later programs. [ldef: *]
- Load far below 50 mg/stroke at idle: wrong address. See the check formulas in [log-channels.md](log-channels.md).
- A channel that never changes, engine off included. 0xE989 is one on the logged car.
- Knock retard of 10 to 20 deg positive at idle, or of -48 deg: the channel holds something else or the offset is wrong.
- Long trims near -43 %: a value in 1/4096 steps shown with the scaling for 1/65536 steps.
- "Full load" active at idle: see the state bits in [log-channels.md](log-channels.md).
- Rows after a gap: the time runs on, the engine state may have changed.
- Two rows with the same value in all channels: the poll returned old data [assumed: not seen in the captures].

## What is not known

- Rates of the telegram and the status block on a car: the figures above are reported, not taken from a capture.
- Channels under load, at full throttle and with knock.
- Whether addresses for 1429861, 1437806 and 1406464 are right. They are published and plausible, but no capture of such a DME was available.
- The header of a RomRaider log for MS41.

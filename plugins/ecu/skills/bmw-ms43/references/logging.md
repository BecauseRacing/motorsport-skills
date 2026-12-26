# BMW MS43: logging

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- The link
- Logging command and patch
- Baud rate and connecting
- Sample rate
- Logging tools
- Wideband and analog inputs
- What to ask for per job
- Reading logs with ms43_log.py
- What a log shows
- Flaws to look for

Channel ids and meanings are in [log-channels.md](log-channels.md).

## The link

Holds for stock 430069, MS43X001 and MS42.

- DS2 over the K-line, through the OBD socket. ECU address byte 0x12. [adx43: *]
- Interface: an INPA K+DCAN compatible USB cable, or a Logger.S. [wiki: How to connect#Communication Hardware]
- E46: pins 7 and 8 must be joined on the OBD plug of the cable. Some cables need a switch set or a solder bridge for that. [wiki: How to connect#INPA K+DCAN Communication Issues]
- Bench: K-line is X60001 pin 3, with X60004 pin 32 as the alternative some units need. 12 V on X60001 pins 1, 7, 8, ground on 4, 5, 6. [wiki: How to connect#Bench Setup]
- The log definitions open the port at 9600 baud, even parity. [adx43: *; adx43x: *; adx42: *; repo: raph559/MS43_TUNER/src/MS43Logger.Core/AdxDefinition.cs]

## Logging command and patch

The fast channel set is one custom request, `0B B0`. The logger sends `12 05 0B B0 AC` and gets one packet with all values. [adx43: *; adx43x: *; adx42: *]

| Software | How `0B B0` gets there | Log definition | Reply header, payload |
| --- | --- | --- | --- |
| stock 430069 | patchlist item DS2 Logging Feature Enhancement | v2.9, per engine B22, B25, B30 | `12 56 A0`, 82 bytes |
| extended load 430069 | that image and its own patchlist | the v2.9 Extended_Load ADX | same as stock 430069; one load count is 0.04239 mg/stk, not 0.0212 |
| MS43X001 | built in | MS43X001 Logging | `12 4D A0`, 73 bytes |
| MS42 0110C6 | patch from the MS42 patchlist | v1.7, per engine TUB25, TUB28 | `12 49 A0`, 69 bytes |

[patch43: DS2 Logging Feature Enhancement; patch42: DS2 Logging Feature Enhancement; adx43: *; adx43x: *; adx42: *; wiki: Logger Definition Files; wiki: Siemens MS43 Extended Load Limit; wiki: MS43X Custom Firmware#Data Logging]

- Older MS43 ADX files are for patchlist v2.5 and before. They expect a shorter packet. [wiki: Logger Definition Files#MS43]
- There is no patch for 430037, 0055, 0056, 0064 or 0066 in this patchlist. Update the car to 430069 first, see [flashing.md](flashing.md). The page says it is compatible only with the normal 430069 software. [wiki: TunerPro MS43 Community Patchlist]
- The ADX must match the program, not only the engine. The normal v2.9 ADX on the extended load image decodes without complaint and shows half the load, because header and offsets are the same. A v2.9 ADX on MS43X001 waits for another reply header, so expect no data. [adx43: LOADMG/STK; adx43x: MAFMES] [assumed: headers and factors compared in the files / connect once with the wrong ADX]
- The three engine variants of v2.9 have the same channels and equations. Their history-table axes differ, so take the one for the engine. [wiki: Logger Definition Files] [assumed: compared the three files / diff them again after a new release]
- After patching: program bytes changed, so the program checksum changes. See [patchlist.md](patchlist.md) and [flashing.md](flashing.md).

Stock logging without the patch (other DS2 commands, INPA, generic tools) is slower and has fewer values. The MS4X authors added their command because stock DS2 gives only a small set. [wiki: TunerPro MS43 Community Patchlist#DS2 Logging Extensions]

## Baud rate and connecting

The ADX raises the link from 9600 to 125000 baud on connect and sets it back on disconnect. Request `12 08 91 01 E8 48 00 2A` (0x01E848 = 125000). [adx43: *]

| Software | Baud change with the engine running |
| --- | --- |
| stock and MS42, no bypass patch | refused. Key on, engine off, connect, then start |
| with the patchlist item DS2 Baudrate Switch Engine Stopped Bypass | allowed |
| MS43X001 | allowed |

[wiki: TunerPro Data Logging#Logging Views / Connection; wiki: TunerPro MS43 Community Patchlist#DS2 Logging Extensions; patch43: DS2 Baudrate Switch Engine Stopped Bypass; patch42: DS2 Baudrate Switch Engine Stopped Bypass; wiki: MS43X Custom Firmware#Serial Communication]

- Patch all three DS2 items together on a tuning car: logging command, speed increase, baud bypass. The speed patch makes the ECU serve DS2 more often. [patch43: DS2 Speed Increase, DS2 Logging Feature Enhancement, DS2 Baudrate Switch Engine Stopped Bypass]
- Without the bypass, a dropped connection on the road needs a stop: engine off, reconnect.

## Sample rate

| Source | Figure |
| --- | --- |
| Good K+DCAN cable | 25 Hz reached; some cheap cables do not [wiki: How to connect#Communication Hardware] |
| MS43 Tuner | about 25 samples a second on a real line [repo: raph559/MS43_TUNER/src/MS43Logger.Core/Backlog.cs] |
| Logger.S firmware 0.6 | up to 33 Hz on MS43 and MS42 [wiki: Logger.S#Firmware] |

At 9600 baud with even parity, the 5-byte request and 86-byte v2.9 reply take about 104 ms on the wire, so under 10 Hz. At 125000 they take about 8 ms and the ECU's response sets the pace. [assumed: 11 bits per byte / compare the sample rate from `info` before and after the baud switch]

What follows for analysis at 25 Hz (40 ms per row):

- One row covers about 2 engine cycles at 6000 rpm and two thirds of one at 2000 rpm. A single knock or misfire event can fall between rows. [assumed: arithmetic]
- Read trends over 0.3 s or more. Do not read timing between two channels closer than a row.
- RomRaider, TunerPro on a slow cable or a long channel list can be slower. `ms43_log.py info` prints the rate of the file in hand.

## Logging tools

| Tool | Records | Notes |
| --- | --- | --- |
| TunerPro RT (paid TunerPro) | its own recording file; CSV by export | dashboard, lists, history tables, monitors. Press Record, or nothing replayable is kept |
| RomRaider 1.2.0 | CSV | logs MS41, MS42, MS43 over DS2 [web: romraider-rel] |
| MS43 Tuner | CSV | stock 430069-family with the patch, or MS43X001; ignition on, pick `b22`, `b25`, `b30` or `ms43x` |
| Logger.S | SD card | 4 own analog inputs 0-5 V, can log CAN at the same time |

[wiki: TunerPro Data Logging; wiki: Logger.S; repo: raph559/MS43_TUNER/README.md]

TunerPro set-up: open the bin, its XDF and the matching ADX; set the COM port under Tools > Preferences > Data Acq. / Emulation; open the views; Connect; Record; Stop saves the file. [wiki: TunerPro Data Logging#Configuring Tuner Pro RT]

- Ask the customer for the recording file and a CSV export. The wiki calls the recording ADL; a third-party tool reads "TunerPro XDL v3". The raw recording can be re-decoded after a conversion is fixed; a CSV cannot. [wiki: TunerPro Data Logging#Record A Logfile; repo: handmade0octopus/ms43x-ve-auto-tuner/README.md]
- TunerPro CSV may start with a title line and carry a units row under the header. [repo: handmade0octopus/ms43x-ve-auto-tuner/core/logs.py]
- RomRaider's channel list for the MS4X packet was not verified. Check that the log has per-cylinder timing and load before relying on it.
- Send with each log: the bin that was running, the ADX, the wideband scaling and position, fuel, ambient temperature, gear and what was done.

## Wideband and analog inputs

The stock narrowbands cannot measure full-load mixture. Every fuel or VE job needs a wideband before the catalyst.

Ways to get it into the log, best first:

1. Analog output of the wideband controller into a free ECU input. It shares the packet's time base.
2. Logger.S analog input. [wiki: Logger.S#Hardware]
3. Controller's own log, aligned afterwards by rpm. Weakest: two clocks.

| Input | Pin | Needs | Stock v2.9 channel | MS43X001 channel |
| --- | --- | --- | --- | --- |
| Rear O2 bank 1, 2 | X60002.16, .18 | calibration change | `VOLTAGEDLS1`, `VOLTAGEDLS2` | `LSDOWNINPUT1`, `LSDOWNINPUT2` |
| DMTL signal | X60004.20 (the logging article says X60003.51, which the pinout has as the DMTL heater output) | nothing, but free only without a DMTL module | `DTMLINPUTVOLTA` | `DTMLINPUT` |
| Secondary air MAF | X60004.15 | nothing; 4.7 kOhm pull-down, too low for a sensor that drives only 0.2 mA (B48, B58 TMAP): fit over 20 kOhm | `SAPMAFINPUTVOL` | MAP sensor lives here |
| Fuel cap switch | X60004.34 | nothing; 4.7 kOhm pull-up to 5 V | `FUELCAPVOLTAGE` | `FUCINPUT` |
| EGT pre-cat bank 1 | X60002.02 | solder | `VEGTUP1` | flex fuel sensor lives here |
| EGT pre-cat bank 2 | X60002.05 | solder | `VEGTUP2` | `TEGUPINPUT2` |
| EGT post-cat bank 2 | X60002.17 | solder | `VEGTDOWN2` | `TEGDOWNINPUT2` |

[wiki: Additional Analog Inputs For Logging With MS43; wiki: Siemens MS43 Pinout, MS43X Custom Firmware#Designated I/O, MS43X Custom Firmware#Data Logging; adx43: VOLTAGEDLS1, DTMLINPUTVOLTA, SAPMAFINPUTVOL, FUELCAPVOLTAGE, VEGTUP1, VEGTUP2, VEGTDOWN2; adx43x: LSDOWNINPUT1, DTMLINPUT, FUCINPUT, TEGUPINPUT2, TEGDOWNINPUT2]

- All take 0 to 5 V. A 12 V signal needs a divider. Stock resolution 4.88 mV; MS43X001 logs them in steps of 19.5 mV. [wiki: Additional Analog Inputs For Logging With MS43; adx43: VOLTAGEDLS1; adx43x: LSDOWNINPUT1]
- EGT post-cat bank 1 (X60002.12) is used for pencil coil detection on cars that have it from the factory. Leave it. [wiki: Additional Analog Inputs For Logging With MS43#Additional Inputs Available With Hardware Modification]
- Rear O2 inputs: `c_conf_cat` 0 (single bank) or 1 (twin), on MS43X001 5 or 6, `c_abc_inc_vls_down` and `c_abc_inc_vls_down_t` 0, then clear variant adaptations. Wiring and controller scalings are in [sensors.md](sensors.md). [xdf43: c_conf_cat, c_abc_inc_vls_down, c_abc_inc_vls_down_t; xdf43x: c_conf_cat]
- MS42 has only the two rear O2 inputs as spares. Its other such inputs watch lambda heater current. In the v1.7 log definition the bank 2 channel is broken, see [log-channels.md](log-channels.md#analog-inputs). [wiki: TunerPro MS42 Community Patchlist#DS2 Logging Extensions; adx42: VOLTAGEDLS1, VOLTAGEDLS2]
- The patchlist page counts 8 or 9 spare inputs on MS43, depending on the pencil coil circuit. [wiki: TunerPro MS43 Community Patchlist#DS2 Logging Extensions]

Record for every wideband: volts-to-lambda line, the AFR scale it assumes, sensor position, which bank. A collector sensor reads the mix of three cylinders; bank 1 correction applied to both banks hides a bank difference.

## What to ask for per job

Always: rpm, load, coolant and intake temperature, ambient pressure, battery voltage, pedal, throttle, gear, speed. One `0B B0` packet has them all (MS42: no gear channel, and voltage at the ignition key only), so log everything and filter later.

| Job | Extra channels | Conditions |
| --- | --- | --- |
| MAF curve | `MAF`, both trims, wideband | steady points idle to mid load, warm, then WOT pulls |
| Part-load fuel, stock | `ENGINELOADTI`, `FUELPULSE1`, `FUELPULSE2`, `LAMBDA1%`, `LAMBDA2%` | warm, 10 s or more per point; long-term adaptation off and cleared |
| Full-load fuel | wideband, `ENGINELOADTI`, `LOADMG/STK`, `MAPCALCULATED`, `FUELPULSEAVG`, `DUTYCYCLE%`, `FD42.2` | 3rd or 4th gear, 2000 rpm to limiter |
| Ignition and knock, stock | `IGNITION1` to `IGNITION6`, `ENGINELOADIGA`, `KNOCK1VOLT`, `KNOCK2VOLT` (noise of cylinders 3 and 4 only), `RONADFACTOR`, IAT | full-load pulls, same road, same fuel |
| Ignition and knock, MS43X001 | `IGA1` to `IGA6`, `IGAKNK1` to `IGAKNK6`, `MAFIGA`, `RONADFAC` | same |
| VANOS | `VANOSINTAKE`, `VANOSEXHAUST`, `ENGINELOADIVVT`, `ACTIVEVALVEOVE`, oil temperature | cam sweeps at held rpm and load |
| VE, MS43X001 | `MAP`, `ACTIVEVE`, `MAFTI`, `TPS`, `AFTARGET`, `LAM1`, `LAM2`, `TIADFAC1`, `TIADFAC2`, `TIADADD1`, `TIADADD2`, wideband | warm, long steady and slow ramps through the MAP range |
| Boost, MS43X001 | `MAP`, `MAPREQ`, `BCDC`, `AMP`, wideband | full-load pulls in one gear |
| Tip-in and overrun | pedal, `TPS`, load, `FUELPULSE1`, wideband, fuel cut bit | quick and slow pedal steps, lift from 4000 rpm |
| Idle | `IDLEDUTY%`, ignition, `MAF`, trims | cold start to warm, loads switched one at a time |
| Cooling | `COOLANTTEMP`, `COOLANTTEMPEX`, `OILTEMP`, `ENGINECOOLINGF` | the drive that shows the fault |

[adx43: *; adx43x: *]

- Stock v2.9 has no knock retard channel and no long-term trim channel. MS42 v1.7 has knock retard per cylinder. [adx43: IGNITION1, KNOCK1VOLT, LAMBDA1%; adx42: ovigaknk1, ovigaknkavg]
- Stock knock work: compare the six logged angles with each other and with the map value at that load. One cylinder below the others at the same row is retard, unless a correction table explains it. [assumed: inference / log the same pull on low-octane and high-octane fuel]
- Long-term adaptations work at full load too. To keep them out of a stock MAF or fuel log, raise `c_tco_ti_ad_min` (stock 72 C, B22 78) to about 140 C, clear adaptations, and log. Short-term control keeps running. Put the old value back afterwards. [wiki: Siemens MS43#Injection, Siemens MS43#Lambda Adaptation; xdf43: c_tco_ti_ad_min; bin: MS43_MS430069_E46_M54B30_EU4_LHD] [assumed: clearing, so that old values do not stay / read the adaptations with a diagnostic tool before the log]
- There is a second learned trim, per cylinder, -10 to +10 %, active below `c_n_max_cyl_lam` (stock 4000 rpm; 64 in the E46 M54B30 RHD images, so off there). No log shows it. With non-factory manifolds it can learn wrong values; 0 turns it off. [wiki: Siemens MS43#Lambda Adaptation; xdf43: c_n_max_cyl_lam; bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B30_EU*_RHD]
- The application multipliers `t_ti_as_0` to `t_ti_as_5` do not show in logged injection time: at 1.2 the injector opens longer than the log says, at 0.8 shorter. Logged duty is off the same way. Set them to 1.0 before a fuel log. [wiki: Siemens MS43#Aftermarket Injector Scaling; xdf43: t_ti_as_0, t_ti_as_5]
- MS42: logged injection time and duty may read a third too high, the scale is unsettled. See [log-channels.md](log-channels.md#fuel-and-lambda).

## Reading logs with ms43_log.py

`scripts/ms43_log.py` reads TunerPro CSV, RomRaider CSV, MS43 Tuner CSV and `.xdl` with `--adx`. It has been run on synthetic logs only, not on a log from a car. Start with `info` and read the mapping it prints.

```
python3 scripts/ms43_log.py info log.csv --xdf ECU.xdf --bin car.bin
python3 scripts/ms43_log.py channels log.csv --adx ECU.adx
python3 scripts/ms43_log.py events log.csv --xdf ECU.xdf --bin car.bin
python3 scripts/ms43_log.py stats log.csv --where "rpm > 5000 and pedal > 80"
python3 scripts/ms43_log.py trims log.csv --xdf ECU.xdf --bin car.bin
python3 scripts/ms43_log.py histogram log.csv iga --table ip_iga_ron_98_pl_ivvt__n__maf --xdf ECU.xdf --bin car.bin
python3 scripts/ms43_log.py ve log.xdl --adx ECU.adx --xdf ECU.xdf --bin car.bin --wb-volts 10,2 --wb-unit afr --out ve.json
```

- `info`, `events`, `trims`, `histogram` and `ve` take `--xdf` and `--bin`; `channels`, `stats` and `show` do not. `info` then names the software and load source of the image and warns when the channels belong to another ECU.
- `--adx` on a CSV gives its columns their units. An ADX that does not name the columns of the log is not used.
- `events` ends with exit code 1 when it lists a problem (marked `!`), 0 when not, 2 on bad input.
- Read the notes under the result. Every guess is stated there: unit taken from the size of the numbers, target read as AFR or lambda, fuel cut taken from a closed pedal.
- `--map rpm="Engine RPM"` when a column is not recognised. An unrecognised column is listed, not guessed. A column whose unit contradicts the channel (load in %, gauge pressure) is left out with a note.
- `--xdf` must be made for the version and the size of `--bin`: a 64K partial needs the 64K definition. A title without a version gives a note, and `ve` then wants `--xdf-is 43X001`. Load thresholds at twice or half their usual value give a WARNING (normal and extended load mixed up), and `ve` refuses the pair.
- `histogram` and `trims` use the load that addresses the table given with `--table`.
- `--wb-volts A,B` with `--wb-unit` when the wideband is logged as volts: value = A + B x volts. 0 V and 5 V count as no reading.
- Each wideband is corrected with the trims of its own bank. One sensor where both banks mix: `--bank avg`. Two widebands more than 5 % apart are refused until `--bank 1` or `--bank 2` is given.
- `ve` is for MS43X001. It refuses a bin with `c_conf_load` = 1 (MAF) unless `--allow-maf` is given, because the VE tables then steer only the manifold model. See [ms43x.md](ms43x.md). [xdf43x: c_conf_load]
- `ve` prints `measured > written / weighted samples / log rows` per cell. One step changes a cell by 5 % at most, so the written value can be the smaller one. It warns when changed cells border cells without samples, which leaves a step in the table. It also warns when most rows gave nothing, because the pull was a ramp or the holds were too short: hold each rpm and MAP point for 2 s or more.
- `ve` writes a changes file for `ms43_bin.py apply`. Read it before applying. Logged long-term trims are moved into VE, so clear adaptations after flashing or they are applied twice. [assumed: arithmetic of the correction / STFT plus LTFT near 0 in the next log]
- `--target-lambda` is one value for one state. Under 0.97 it is compared at full load only, otherwise only outside full load. A note says how full load was recognised: the full load flag, pedal above `id_pvs_fl__n`, or throttle at 80 % of its highest value [assumed]. Without it and without a logged target, `events` takes 1/(1+x) of the file's own `ip_ti_fl__n`, says so in each event, and calls the target suspect under lambda 0.71. [xdf43: id_pvs_fl__n, ip_ti_fl__n]
- `trims` marks cells at the controller limit with `!`. That table is not a correction: the true error is larger than shown. `ve --source trims` leaves such rows out.
- `--delay` (0.2 s) stands for injection-to-sensor time. It is longer at idle and shorter at high flow. [assumed: transport delay / step the fuel at two rpm points and read the lag] With rows over 0.5 s apart, `events` reads lambda in the row nearest to it; `ve` rejects rows whose next reading is over 0.5 s past the delay.

### MAP sensor fault on MS43X001 (load-fault)

`events` reports a probable switch to `ip_maf_1_diag__n__tps_av` in either of two cases:

- MAP falls by 15 % or more in one or two rows, from within 5 % of `c_map_max_diag` or above it, with the throttle still open.
- Load / (MAP x VE) changes by more than 25 % for 1 s.

It prints the time, MAP and load before and after, and the load the throttle table gives there. It needs `c_conf_load` = 0. [xdf43x: c_map_max_diag, ip_maf_1_diag__n__tps_av, c_conf_load] [assumed: the thresholds / compare with a log that has DTC 8 stored]

- `ve` leaves out all rows from there to the end of the log or to a restart (0 rpm for 1 s) and says how many. `--keep-fault-rows` uses them. `trims` only warns, when such rows are in its cells. Lambda and trim events after it start with "fallback".
- `events` reports that MAP really fell (boost leak, valve, sensor signal) when load still follows MAP after the step and one more thing holds: load does not match the throttle table, or MAP is back within 1 s. `ve` then keeps the rows.
- A gap or a join in the log may hide a restart. The event names it: `ve --keep-fault-rows --from T` then takes the rest.
- Without the active VE table in the log only the step of MAP is checked; `ve --ve-table N` checks both.
- Not measured: how many samples the ECU waits, what the MAP channel shows during the fallback, and whether it ends before the ignition is switched off. [assumed: a value calculated back from load, until the restart / log MAP and load past the limit, then read the codes]
- What to do about it: [log-diagnosis.md](log-diagnosis.md#fallback-to-alpha-n-on-ms43x001).

### Calculated MAP at the top of the VO tables (model-top)

On 430069 and MS42, `events` looks for calculated MAP resting at the last value of the VO tables' MAP axis (`ldpm_map_1`, 1250 hPa stock) while `ENGINELOADTI` falls behind `LOADMG/STK`. It lists per 250 rpm: both loads, their ratio, lambda over 1/(1+x) of `ip_ti_fl__n`, lambda over the target, and duty. [xdf43: ldpm_map_1, ip_maf_vo_1__map__n, ip_ti_fl__n; adx43: ENGINELOADTI, LOADMG/STK, MAPCALCULATED]

- Lambda ratio equals load ratio: the missing fuel is the load gap. Extend the axis and all eight VO tables, not `ip_ti_fl__n`. [assumed: injected fuel follows the injection load / log again after the change, the ratio must be 1]
- The two differ: there is a second cause, or the base map is not lambda 1 there.

## What a log shows

| Symptom | Reading |
| --- | --- |
| Connect works only with the engine off | bypass patch missing (stock, MS42) |
| Baud switches, then no data | ADX does not match the software, or logging patch missing |
| Rate near 10 Hz or lower | stuck at 9600 baud, weak cable, or speed patch missing [assumed: from the wire time above] |
| All load values half of what the XDF axis suggests | normal v2.9 ADX on an extended load image |
| Values plausible but one channel nonsense | ADX of another packet version |
| Long gaps | cable contact, laptop power saving, or ECU reset; check battery voltage around them |

[adx43: LOADMG/STK; adx43x: MAFMES]

## Flaws to look for

- Log sent without the bin and ADX it was made with.
- Wideband channel with no stated scaling, or a gauge that reads differently from the logged value at idle (ground offset).
- Second rear input wired to nothing, or still to a narrowband, while the analysis averages both banks. MS43X001 logs always contain both columns.
- `VOLTAGEDLS` read as narrowband voltage while a wideband is wired there, or the reverse.
- Trims near their limit (`c_lam_min` -28, `c_lam_max` +28 stock B30): the correction is incomplete and the true error is larger. [bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- Log from a cold engine used for fuel or VE correction.
- Fuel log taken with the application multipliers or a cold-start factor still active.
- Comparing logs taken in different gears as if load and intake temperature were equal.

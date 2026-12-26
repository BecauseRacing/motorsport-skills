# BMW MS45: logging

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- What you need
- The two ADX files
- How the request works
- Connecting
- Sample rate
- Adding or removing a channel
- Logging tools
- Wideband and analog inputs
- What to ask for per job
- Reading logs with ms45_log.py
- What the events mean
- What a log shows
- Flaws to look for

All sections hold for MS45.0 and MS45.1 unless they say otherwise. The channels themselves: [log-channels.md](log-channels.md).

## What you need

- K-line access. The diagnosis line is `D_TXD2`, X60004 pin 32, to the OBDII socket. X60001 pin 3 carries the same name and goes to the gearbox control unit. [pdf: MS45.X_Pinout_v1.0]
- An INPA K+DCAN cable. OBD pins 7 and 8 must be joined, by a switch or a wire inside the plug. [wiki: How to connect#INPA K+DCAN Communication Issues]
- TunerPro RT, the paid version. [wiki: TunerPro Data Logging]
- One of the two ADX files below, and the XDF and the bin of the software that runs in the car.

There is no DME-side logging patch and none is needed: the ADX asks for the values through a standard diagnosis service. [adx: *] MS42 and MS43 definitions do not work here: other protocol, other packet.

## The two ADX files

Both are in `Rustle333/Siemens-MS45.1`, author Murray (BTS), made for MS45 in E46, E83 and E60 according to their own text. Same 35 values, same positions, same scalings. [repo: Rustle333/Siemens-MS45.1/BMW MS45 - 125000 baud.adx; repo: Rustle333/Siemens-MS45.1/BMW MS45 - 125000 baud - periodic.adx]

| | `125000 baud` | `125000 baud - periodic` |
| --- | --- | --- |
| Session opened with | 10 81 06, speed 125000 | 10 81, then 10 82 06, speed 125000 |
| Channel list sent | after the speed change | before it, at 9600 |
| Data | the tester asks for every packet | asked for once, then the DME sends by itself |
| Disconnect | nothing is sent | 10 82 at 125000 ends it |
| Written | 2021-08-16 15:42 | 2021-08-16 19:46 |

Start with the first one. It is the simple request and reply pattern, and a lost packet costs one row. The periodic file is meant to be faster, since no request goes out. Its reply entry still looks for the bytes of the request in front of the data, and those bytes appear on the wire once. [repo: Rustle333/Siemens-MS45.1/BMW MS45 - 125000 baud - periodic.adx] If it shows one row and then stands still, that is the likely reason: use the other file. [assumed: read from the file / run it for 10 s]

## How the request works

Frames are `B8 12 F1 length data checksum`. 12 is the DME, F1 the tester, the checksum is the XOR of all bytes before it. [adx: *] [assumed: address roles as usual in BMW diagnosis]

1. **Setup, once.** Service 2C, "define a list", with the local identifier F0. Then 35 entries of six bytes: 02 (define by a common identifier), position in the list, size, identifier (41xx), 01. Position minus one is the byte offset of the value, for all 35.
2. **Request, per row.** Service 21, "read local identifier", with F0.
3. **Reply.** 48 bytes: 6 of header, 41 of data, 1 checksum. K-line is one wire, so the tester also hears its own request in front of it.

[repo: Rustle333/Siemens-MS45.1/BMW MS45 - 125000 baud.adx] [assumed: service names after KWP2000, which the byte pattern fits; no copy of the standard among the sources]

The list lives in the DME until the session ends. After an ignition cycle or a timeout it is gone, and requests fail until you connect again. [assumed: KWP2000 behaviour / switch the ignition off during a log]

## Connecting

1. Ignition on, engine off. Load the ADX, XDF and bin. Set the COM port. Cable latency 1 ms if the driver allows it: the MS45 Flasher asks for that too. [repo: terraphantm/MS45-Flasher/README.md]
2. Connect. The file starts at 9600 baud, orders 125000, waits, then sends the channel list.
3. Wait until coolant and battery voltage move, then start the engine.
4. Press Record. Without it only the history tables of the session are kept. TunerPro stores the raw stream, so a wrong scaling can be corrected in the ADX later and the log replayed. [wiki: TunerPro Data Logging]
5. For analysis export CSV with time, titles and units.

- **Connect before you drive.** `c_n_max_kwp` is 3000 rpm and `c_vs_max_kwp` 5 km/h in all images of both families. Their texts call them the maximum engine speed and vehicle speed for accepting the service. [xdf450: c_n_max_kwp, c_vs_max_kwp; xdf451: c_n_max_kwp, c_vs_max_kwp; bin: 4560BO00*, 4570LO00*] Which services they guard is not stated. If only the setup is refused, a running log continues past both. [assumed: the ADX is made for driving / connect at 6 km/h and again at standstill]
- The wiki's rule that the speed change must come before the engine start is written for MS41 to MS43. Do the same here, it costs nothing. [wiki: TunerPro Data Logging]
- **E60 and E65.** The ADX author names the E60. The source code of the MS45 Flasher says that E60 and E65 cars with MS45 talk at 115200 from the start. [repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs] Both cannot be the whole truth: an ADX that opens at 9600 gets no answer from a DME that listens at 115200. The flasher also names another protocol for these cars, "BMW-FAST". [repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs] A changed opening speed alone may therefore not be enough, the frames of the ADX may have to change too. [assumed: untested contradiction / try the ADX on an E60 as it is; if silent, open at 115200 without the speed change; if still silent, it is the frame format]
- On the bench the DME needs its supply pins and X60004 pin 32. See [pinouts.md](pinouts.md).

## Sample rate

Wire time for one row is 7 bytes of request and 48 of reply. [adx: *]

| Speed | Wire time per row | Upper bound with the 30 ms pause of the ADX |
| --- | --- | --- |
| 125000 baud | about 5 ms | about 28 rows/s |
| 9600 baud | about 63 ms | about 10 rows/s |

[assumed: arithmetic with 11 bits per byte (parity is on in the ADX); the answer time of the DME comes on top / read the rate with `ms45_log.py info`]

- A rate near 10 rows/s means the speed change did not happen.
- In a pull that gains 800 rpm per second, 25 rows/s is one row per 32 rpm, the step of the engine speed channel. More rows would not sharpen the ramp.
- Knock lasts for single combustions. At 25 rows/s and 6000 rpm there are 12 combustions between two rows. A log without a knock peak proves nothing. [assumed: arithmetic]
- Fewer channels help little at 125000 baud: the pause is the larger part. Shorten the pause first. [assumed: arithmetic / lower the 30 ms step by step until packets fail]

## Adding or removing a channel

Nobody has published a list of the 41xx identifiers. The known ones are in the "Local" column of [log-channels.md](log-channels.md).

Edit a copy of the ADX. For a new channel add one entry `02 position size 41xx 01` to the setup bytes and correct four things: the length byte, the checksum, the expected sizes of the replies, and the ADX value with its offset. The length byte is 212 of at most 255, so 7 more entries fit. Whether the DME accepts a longer list is unknown. [adx: *] [assumed: from the structure of the file / add a channel that is already in the list a second time and compare both]

Several identifiers end in the number of the OBD value with the same meaning: 04 load, 06 and 08 short-term trims, 0A fuel pressure, 0B manifold pressure, 0D speed, 0E timing. [adx: CALCULATEDLOAD, STFTBANK1, STFTBANK2, FUELPRESSURE, MANIFOLDPRESSU, VEHICLESPEED, IGNITIONTIMING] By that pattern 4107 and 4109 would be the long-term trims and 410C the engine speed in quarter rpm. These three would fill the largest holes in the log. [assumed: pattern only, untested / request one of them alone; an unknown identifier may make the DME refuse the whole list]

A changed ADX makes shifted bytes likely. Afterwards check the packet with the five tests under "Checks between channels" in [log-channels.md](log-channels.md#checks-between-channels).

## Logging tools

| Tool | MS45 | Source |
| --- | --- | --- |
| TunerPro RT with the ADX files above | yes, the only one with a public definition | [adx: *] |
| Bimmer Tuning Tools MS45 Quickflash | the wiki lists logging, reading and clearing codes and adaptations. Channels and rate are not described | [wiki: Siemens MS45#Flashing software] |
| Logger.S | firmware 0.6 lists KWP2000 and own JSON definitions, 4 analog inputs 0 to 5 V, SD card. No MS45 definition was found | [wiki: Logger.S, Logger.S#Firmware] |
| MS45 Flasher | reads and writes flash; its README names no logging | [repo: terraphantm/MS45-Flasher/README.md] |
| RomRaider Logger | no MS45 definition found among the sources. The RomRaider files for MS45 are for editing maps | [assumed: absence / look for a logger definition with the target MS45] |
| OBD scan tool | should show the standard values the DME declares, slowly. Read with the OBD numbering, both variants declare the learned trims, which the ADX lacks, and MS45.1 the lambda of both pre-cat sensors | [xdf450: c_mod_1_pid_1_diag; xdf451: c_mod_1_pid_1_diag, c_mod_1_pid_7_diag] [assumed: bit order and numbers after SAE J1979 / read them with a scan tool] |

The wiki's page of log definitions covers MS41 to MS43 only. [wiki: Logger Definition Files]

## Wideband and analog inputs

**MS45.1** has a wideband sensor before the catalyst on each bank, and the ADX logs both as AFR. [wiki: Siemens MS45#Fuel Injection Maps; adx: AFR-BANK1, AFR-BANK2] An external one is still needed when lambda goes under 0.71, the end of the sensor curve. [xdf451: ip_lamb; bin: 4570LO00S04J2R] Check them once against an external wideband before tuning full load with them. [assumed: scaling of the channel, see [log-channels.md](log-channels.md#afr-channels-on-ms450-and-ms451) / one pull with both]

**MS45.0** has narrowband sensors. [wiki: Siemens MS45#Fuel Injection Maps] It needs an external wideband for every full load job. No source describes a spare input or a patch for one on MS45. Three ways, best first:

1. **External logger** with a wideband, an engine speed signal and, on a boosted car, pressure. Join it with the DME log by engine speed. `TD`, X60004 pin 17, is a speed signal at the OBDII socket. [pdf: MS45.X_Pinout_v1.0]
2. **Logger.S** with its four analog inputs, so both streams share one clock. It needs an MS45 definition that you write from the ADX. [wiki: Logger.S]
3. **An input of the DME.** `SAFVOLTS` reads the secondary air meter, `A_SHFM` on X60004 pin 15, on MS45.1 only. [pdf: MS45.X_Pinout_v1.0; adx: SAFVOLTS] A 0 to 5 V signal there would appear in the log in steps of 19.5 mV. The secondary air diagnosis would see it too. [assumed: untested / feed 1, 2 and 3 V on the bench and read the channel]

Joining two logs: resample both to one time base, shift one until engine speed or a throttle blip matches, and name the column "Wideband (lambda)" or "Wideband (AFR)". In a pull that gains 800 rpm per second, an offset of 0.2 s is 160 rpm.

A voltage column needs the scaling from the controller's manual, for example 10 + 2 x V. Ask which AFR scale the gauge uses: stoichiometric 14.7 or, for ethanol, about 9.8. Test: in warm closed loop cruise it must show lambda 1. If the whole log is off by one factor, the scale is wrong, not the fuel. Compare the logged value with the gauge at idle: a difference that is constant in volts is a ground offset.

## What to ask for per job

| Job | Ask for | Needs |
| --- | --- | --- |
| Base fuelling, MAF scaling | 20 min of warm driving with slow pedal, each rpm and load held for 2 s or more; learned trims from INPA before and after | trims, load, air mass, MAF voltage, coolant |
| Full load fuel | one pull in third or fourth gear from 2000 rpm to the limiter, pedal at the stop, engine warm | lambda (external on MS45.0), short-term trims on MS45.1, injection time, battery, air mass |
| Timing | the same pull, two or three times, and intake temperature stated | timing, load, six knock voltages, intake and coolant temperature |
| VANOS | the pull plus steady driving at 2000 and 3000 rpm | both cams, oil temperature, battery |
| Boost | the pull, and the pressure from an external sensor | load up to the axis ends, injection time, lambda |
| Idle | 5 min from cold start to warm, consumers on and off | engine speed, load, timing, trims, throttle |
| Torque limit, closing throttle | the pull that shows it, with gear | pedal, throttle, timing, speed, gear |

With every log: the bin that was in the car, the XDF, the ADX, fuel, engine, injectors, what was changed since the last log.

## Reading logs with ms45_log.py

The script reads CSV, not `.xdl` or `.adl`: open those in TunerPro and export. It has only been run on synthetic logs, on their own and against the stock images of 4560BO and 4570LO. No log from a car was available. **Every threshold is [assumed].**

```
python3 scripts/ms45_log.py info log.csv --xdf ECU.xdf --bin car.bin
python3 scripts/ms45_log.py channels log.csv
python3 scripts/ms45_log.py events log.csv --xdf ECU.xdf --bin car.bin
python3 scripts/ms45_log.py events log.csv --xdf ECU.xdf --bin car.bin --map wb1="Wideband (AFR)"
python3 scripts/ms45_log.py stats log.csv --where "rpm > 5000 and pedal > 80"
python3 scripts/ms45_log.py show log.csv --from 40 --to 50 -c rpm,load,iga,afr1
python3 scripts/ms45_log.py trims log.csv --xdf ECU.xdf --bin car.bin
python3 scripts/ms45_log.py histogram log.csv iga --xdf ECU.xdf --bin car.bin
```

- Start with `info`. It prints which column became which channel, the rate, the gaps, and sensor faults marked `!`.
- `events` ends with exit code 1 when it lists a problem (marked `!`), 0 when not, 2 on bad input.
- `--json` of `trims` and `histogram` names the map and gives `row` and `col` of each cell as a changes file of `ms45_bin.py` wants them. Maps differ: rows are rpm in `ip_iga_bas_ron_98__n__maf` and load in `ip_mff_cor_1`. Without an image there is no map, so there are no indices. [xdf450: ip_iga_bas_ron_98__n__maf, ip_mff_cor_1]
- Read the notes. They say what was guessed and what was not checked.
- Without `--xdf` and `--bin` there are no lambda targets, timing maps, cam maps or limits. A definition of another software is refused.
- `AFR-BANK1` and `AFR-BANK2` count as measured only on MS45.1. The image decides, or `--variant ms45.1` without one.
- `trims` shows the short-term trim by cell, on the axes of `ip_mff_cor_1`. It leaves out cold rows, pedal movement, fuel cut, full load, open loop, rows with a sensor fault, rows with air mass at the end of `id_maf_tab` and rows with a trim at the controller limit. It names what it left out. The learned trims are not in the log, so its result is only part of the correction.
- A cell with trims at the controller limit shows `limit!` instead of a number, with NOT A CORRECTION under the table. The limits come from the image; without one -25 and +28 % count. With both banks, a row in which one bank rests at 0 is left out: use `--bank 1`.
- `trims` and `histogram` stop when a fault covers the log. `--anyway` shows the numbers with the fault named.
- With `--bin` the script compares the logged MAF voltage, read through `id_maf_tab`, with the logged air mass. More than 12 % apart means that another image or curve was running. [assumed: the voltage byte is the index of the curve]
- Joined recordings are read when their headers name the same columns in the same units, in any order. What follows another header is left out with a warning.
- Export with units and without thousands separators. A cell such as `3,500` is left out with a warning when nothing in the file proves the decimal mark. Air mass in g/s, lb/min, lb/h or kg/min is converted; an unknown unit is named. Load without a unit and without air mass, lambda without a unit, or coolant over 112 without a unit is refused, not guessed.
- Expected lambda: `ip_lamb_fl__n` when the pedal is above `ip_pv_max_fl__n`, `ip_lamb_bas_1` elsewhere. Rows without a pedal reading are not checked, and a log without a pedal column gets no lambda check. Other functions such as `ip_lamb_cop` can ask for more fuel, so a "rich" event is a question and a "lean" event at full load is an alarm. [xdf450: ip_lamb_fl__n, ip_pv_max_fl__n, ip_lamb_bas_1, ip_lamb_cop]

## What the events mean

| Event | Rule, all thresholds [assumed] | First suspect |
| --- | --- | --- |
| lambda | 5 % off target for 0.3 s, read 0.2 s later (rows over 0.5 s apart: in the row nearest to that). A reading at the end of its range in a fuel cut is normal | lean: fuel supply, MAF curve, injector constant |
| trim | short-term over 10 % for 1 s | leak, MAF, injector data |
| pull | pedal at full load (`ip_pv_max_fl__n`, 80 % without an image) for 1 s while rpm rises by 500; the throttle is not part of the rule, see `throttle`. Prints gear, rpm, speed, largest cam distance to the full load maps | information only; `info` counts the pulls |
| fuel-time | injection time at full throttle against the time the file gives for that load, per 500 rpm; MS45.0 only | an observation. One factor at all rpm is the size of the learned trim, which no channel shows, or another file runs in the car. A factor that changes with rpm is something else: rail pressure, `ip_mff_cor_1` |
| knock | one cylinder at 1.8 times its own median at that rpm and load, the others quiet. The line prints that median and the factor. A cylinder louder by the same factor everywhere, also in fuel cut, gets a note: not knock | knock, or a mechanical noise there |
| timing | pedal over 50 % and 1500 rpm, 3 deg under the RON98 map; a problem when under the RON91 map | octane adaptation, knock retard, temperature, torque request |
| load-axis | load past the last column of `ip_iga_bas_ron_98__n__maf` or `ip_mff_cor_1`, or air mass at the end of `id_maf_tab`, with what lambda and trim do in those rows | boost, wrong MAF scaling |
| air | measured load at full throttle over 12 % away from `ip_eff_vol_slop_max` x ambient pressure; a smaller gap is a note. It adds how the trims move with air mass | an observation: meter, curve, restriction, hot air, or a table that is not of this engine. The line itself is good to about 10 % |
| duty | injection time x rpm / 1200 at 85 % or more | injector too small, fuel pressure |
| vanos | cam 8 deg outside all setpoint maps for 1.5 s | solenoid, oil, battery under `c_vb_min_ivvt`, wrong bin |
| throttle | under 78 deg at 95 % pedal, over 2000 rpm; fully open reads 80 to 90 deg. A limiter is named only when the throttle starts to close at its speed. Two pulls in different gears tell whether it follows rpm or gear | rev or speed limiter, torque limit, DSC, limp mode |
| limiter | within 64 rpm of `id_n_max_mt`, of `id_n_max_at` with `--gearbox at`, or `id_n_max_amt` with `--gearbox amt` (SMG) | information only |
| battery | under 12 V for 1 s | alternator, supply |
| sensor | no change for 3 s while rpm moves 500 (gaps in the log do not count; a trim also needs 20 equal readings, and counts again from its next other reading), except a trim at the controller limit and air mass or its voltage at the end of `id_maf_tab` in a pull; end of range; substitute value for 20 s; load off air mass / rpm by 25 %; a wrong unit | the sensor, or the ADX |
| overrun, gap | no injection time, or a released pedal above 1200 rpm; no rows for 0.5 s, or the clock goes back | information; a joined log is marked |

[xdf450: ip_iga_bas_ron_98__n__maf, ip_mff_cor_1, id_maf_tab, c_vb_min_ivvt, id_n_max_mt, id_n_max_at, ip_eff_vol_slop_max, ip_cam_sp_2_in_fl__n]

- Durations count rows without a break: a gap over 1 s (three row steps in a slow log) or a joined recording starts them again. The frozen-signal check of `sensor` adds up the time on both sides instead.
- Empty cells between two readings up to 1 s apart (three row steps in a slow log) hold the last reading, so a slower wideband joined with the log is still judged. A note names the columns. A `WARNING: no reading in` note names columns with longer empty stretches: nothing is checked there, and exit code 0 says nothing about them. `trims` counts only rows with a trim reading of their own.
- "Its own median" needs about ten rows per cylinder in the same 500 rpm and 150 mg/stk. A cylinder that knocks in every pull raises its own median and hides. Compare with a log on better fuel.
- Injector duty uses the logged time as it is. Whether that includes dead time is unknown.
- `vanos` takes the span of four maps, so it finds a stuck cam, not a slow one. The `pull` line gives the distance to the full load map.
- On MS45.0 the note about the AFR channels says whether this log proves that they repeat the setpoint.
- A lambda column that never goes over 1.1 in fuel cuts of 1 s or more is rejected as a setpoint or a dead sensor. Without such a cut it is used, with a warning that it is not proven.
- A lambda column more than 10 % off the target in warm closed loop cruise is rejected as a wrong scale: 20 % without trims or coolant in the log.

## What a log shows

| Symptom | Reading |
| --- | --- |
| No connection at all | pins 7 and 8 open, COM port, or an E60 at 115200 |
| Connects, first row only | periodic ADX, see above; or the setup was refused |
| Connects at standstill, not while driving | `c_vs_max_kwp`, `c_n_max_kwp` |
| About 10 rows/s | still at 9600 baud |
| Values plausible but one or two nonsense | edited ADX with shifted offsets |
| Throttle reads 320 to 360 deg | scaling four times too high, see [log-channels.md](log-channels.md#where-adx-and-xdf-disagree) |
| All channels stand still for seconds | packets lost, TunerPro repeats the last one |
| Long gaps | cable contact, power saving, DME reset; look at battery voltage around them |

## Flaws to look for

- Log sent without the bin and the ADX it was made with.
- Full load fuel judged on MS45.0 from the AFR channels or the trims.
- Full load fuel on MS45.1 called right because lambda meets the target, without a look at the trim in the same rows. The wiki says that MS45.1 corrects towards the full load table, see [lambda.md](lambda.md). [wiki: Siemens MS45#Fuel Injection Maps] [assumed: that the short-term trim shows it]
- Trims at the controller limit used as a correction. On MS45.1 the lower limit is -25 % in some images, see [log-channels.md](log-channels.md#fuel-and-lambda).
- A trim table taken as total correction although the learned trims were never read.
- Two logs joined into one file, with the second one from another bin.
- Knock declared absent because six voltages look calm in a 25 rows/s log.
- Log from a cold engine used for fuel, VANOS or timing work.
- An external wideband shifted in time against the DME log.
- Pulls in different gears or intake temperatures compared as equal.

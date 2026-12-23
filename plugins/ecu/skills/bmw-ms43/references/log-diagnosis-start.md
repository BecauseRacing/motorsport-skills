# BMW MS43: diagnosis, no start to unstable idle
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Sort the case first
- No communication
- Checksum or failed flash
- Wrong image or variant
- Immobiliser
- Cranks, does not fire
- Fires, then stalls
- Cranking fuel after an injector change
- Idle hunting
- MS43X001: extra causes
- What a log shows
- Flaws to look for

Engine that runs: [log-diagnosis.md](log-diagnosis.md). Channel ids are those of the v2.9 ADX for 430069, the MS43X001 id after a slash.

## Sort the case first

Ask one question before all others: **did it run before the last flash or the last part change?** Then:

| Situation | Go to |
| --- | --- |
| Tool gets no answer | No communication |
| Ran, was flashed, now cranks and does not fire | Checksum or failed flash; Wrong image or variant |
| Other DME, other car, or a file written in boot mode | Immobiliser |
| Does not crank at all | battery, starter signal, EWS. Not a map |
| Ran, parts changed, not flashed | sensors and wiring: Cranks, does not fire |
| Fires and dies within seconds | Fires, then stalls |
| Runs only with the pedal pressed | Idle hunting |

Fastest separating test after a flash: write the last file that ran. If it starts, the fault is in the new file. If not, the flash is innocent.
Read the fault memory before that write.

Log a crank: key on, engine off, connect, start the recording, then crank. 430069 and MS42 refuse the fast baud rate with the engine running, unless the bypass patch is in.
[wiki: TunerPro MS43 Community Patchlist#DS2 Logging Extensions]

## No communication

| Check | Detail |
| --- | --- |
| Key position 2 | needed for OBD programming [wiki: How to connect#How to connect] |
| Cable pins 7 and 8 joined | switch or solder on K+DCAN cables [wiki: How to connect#INPA K+DCAN Communication Issues] |
| COM port latency 16 ms | in the driver settings [wiki: How to connect#How to connect] |
| DME powered | X60001 pins 1, 7, 8 at 12 V, 4, 5, 6 ground. Pin 8 comes from the main relay [wiki: How to connect#K-Line Connection; wiki: Siemens MS43 Pinout#X60001 - Voltage Supply] |
| K-line pin on the bench | X60001.3; if it fails, X60004.32 [wiki: How to connect#K-Line Connection] |
| Another program holds the port | close the logger before the flasher |

Narrow it down:

- Tool connects at 9600 baud and fails at the fast rate: engine running without the bypass patch, or a weak cable. [adx43: *]
- Logger connects but shows no values: ADX does not fit the software, or the logging patch is missing. [patch43: DS2 Logging Feature Enhancement]
- Reading refused, writing possible: the DME is read-locked. Read it in boot mode. [wiki: MS4x Flasher#Read From ECU]
- Other modules answer, the DME does not: supply or DME. None answers: cable or OBD socket.
- No answer after a broken write: power cycle first, then try OBD again. Only then boot mode: read first, and write only the car's own boot mode backup or a file merged into that read, see [flashing.md](flashing.md#recovery-after-a-failed-write). [wiki: How to connect#OBD Programming]

## Checksum or failed flash

Pattern: starter turns, rpm is seen, no injection. The ECU refuses to run with a wrong checksum. [wiki: Siemens MS43#Checksums]

| Step | Reading |
| --- | --- |
| 1. `ms43_bin.py info FILE` on the file that was written | `MISMATCH`: bytes were changed or another tool wrote it. The flasher may still have corrected it on the way |
| 2. Which tool wrote it? | MS4x Flasher corrects all checksums unless switched off [wiki: MS4x Flasher#Checksum Correction]. Boot mode tools do not. The Chipster MSS5X flasher can get the program sum wrong [wiki: TunerPro MS43 Community Patchlist] |
| 3. Was a `_mon` item or an ICV table changed? | the 32-bit monitor sum must be corrected before the CRC [wiki: Siemens MS43#Checksums]. A tool that knows only the CRC leaves a car that does not start |
| 4. Checksum bypass in the file? | `lc_swi_cal_mon_cks` 165 and the program bytes belong together. Bypassed program with a normal calibration gives a permanent error [wiki: TunerPro MS43 Community Patchlist#Checksum Bypass] |
| 5. Read back and compare | a read that differs from the file is a failed write |

- `ms43_bin.py apply` corrects the calibration monitor sum and the calibration CRC, never the program area. After a program patch the program sum and CRC must come from the flasher: [flashing.md](flashing.md#checksums).
- Write broken off: power cycle, write again over OBD. The bootloader stays intact. [wiki: How to connect#OBD Programming]
- Low battery voltage during a write resets the ECU. [wiki: MS4x Flasher#Settings] Charger on.
- After a boot mode write: bytes 0x00, 0x04, 0x08 and 0x0C must read 0xFA, otherwise the pin was still grounded. [wiki: How to connect#How to connect]

Recovery table: [flashing.md](flashing.md#recovery-after-a-failed-write).

## Wrong image or variant

| Pattern | Cause | Proof |
| --- | --- | --- |
| No start after writing a partial | calibration of another software version than the program [wiki: First steps and requirements] | calibration ID against program ID in `ms43_bin.py info` |
| After an update from the modified 430056 file by Daniel_F, the engine does not start (the sources say both "won't crank" and "non starting") | left over from that file [assumed: an immobiliser delete written in boot mode] | an unmodified 430069 in boot mode, or the patch `Daniel_F. 430056 Update Fix`: [flashing.md](flashing.md#updating-old-software) [wiki: TunerPro MS43 Community Patchlist#Daniel_F 430056 Update Fix; patch43: Daniel_F. 430056 Update Fix] |
| Starts, runs badly at all loads, VANOS faults | file of another engine | `diff` against the images: B30 has `c_cam_ini_in` 126, B25, B22 and MS42 120 |
| Loads half or double, runs very rich or lean | extended-load or MS43X001 calibration mixed with stock, or MAF patch without its table | `LOADMG/STK` at warm idle against the stock car |
| Runs, but gear, A/C, coils or fan act wrong | learned variants of the old set-up | clear learned variants [wiki: Siemens MS43#Gearbox Variant Detection, Siemens MS43#Ignition Coil Detection] |
| Ambient pressure `HPA` wrong after a boot mode clone | sensor type is stored in the boot section [wiki: Siemens MS43#Ambient Pressure Sensor Detection] | key-on value against local pressure |
| Secondary air, rear sensor or fuel cap faults | EU2, EU4 or US file in another car | `c_conf_cat` 4 on EU4, 3 on US; `c_conf_sap` |

[bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD, MS43_MS430069_E46_M54B30_US; adx43: LOADMG/STK, HPA]

## Immobiliser

The EWS module releases the starter and sends the DME a rolling code. The DME compares it with its own secret (ISN) and blocks the engine when it does not fit.

| Pattern | Reading |
| --- | --- |
| P1660, P1666 | EWS answered, code refused [wiki: Diagnostic Trouble Code Translation] |
| P1661, P1662 | no message from the EWS: wire X60004.33, module missing in a swap [wiki: Diagnostic Trouble Code Translation, Siemens MS43 Pinout#X60004 - Vehicle] |
| Started before a **boot mode** write of a file from another DME | the ISN was overwritten [wiki: How to connect#Up- / Downgrading Software Version] |
| Starts normally after an OBD write | the boot section is not written by OBD, so the ISN is not the cause |
| No starter, no rpm | EWS side or starter wiring; the DME is not involved |

- MS43X001 has the check removed. If it does not start there, stop looking at the EWS for injection. The starter release is still the car's own. [wiki: MS43X Custom Firmware#Immobilizer]
- 430069 and MS42: the patchlists have `Immobilizer Bypass`. It is a program patch, so the full image must be written. A bypassed car may need a longer first crank.
  [patch43: Immobilizer Bypass; wiki: TunerPro MS43 Community Patchlist#Immobilizer Bypass]
- Is the bypass already in the file? See [patchlist.md](patchlist.md#ms43-patches-is-it-applied).
- DTC 128 with a running, bypassed engine: `Immobilizer Bypass DTC Fix`. [patch43: Immobilizer Bypass DTC Fix]
- Pairing a DME with an EWS module is the job of the flasher or diagnostic tool. Way out for a swap: [engine-swaps.md](engine-swaps.md#immobiliser-and-learned-variants).

## Cranks, does not fire

Work down. Each line needs the one above.

| # | Look at | Fails when | Then |
| --- | --- | --- | --- |
| 1 | `RPM` / `N` while cranking | 0 or jumping | crank sensor, tone wheel, P0335, P0339 [wiki: Diagnostic Trouble Code Translation] |
| 2 | `BATTERYVOLTAGE` / `VB`, MS42 `VOLTIGNITIONKE` | under 8 V | battery. The ECU adds dead time for low voltage: 1.15 ms at 10 V, 1.88 at 8 V on the B30 in the 430069 definition. With other injectors a wrong curve shows here first |
| 3 | `FDC8.5` / `EFPRLYSTATE`, rail pressure | relay off or no pressure | relay, pump, fuse, P0231, P0232 |
| 4 | `FUELPULSE1`, `FUELPULSE2` / `TIBANK1`, `TIBANK2` | 0 with rpm present | immobiliser (not X001), checksum, X001 `OBPROTSTATE` |
| 5 | `COOLANTTEMP` / `TCO` | not the real temperature | wrong cranking fuel. The B30 cranking time at -30 C is 13 times the one at 90 C |
| 6 | spark tester | no spark with injection | coil supply, ground, coil variant |
| 7 | plugs | wet | too much fuel: clear flood, then the next section |
| 8 | plugs | dry | injector supply X60001.1, dead time or scale far off |
| 9 | long cranking, then starts | | cam sensor P0340 (the ECU needs it to find the cylinder), pressure loss when parked: `c_t_efp_prev` |

[adx43: RPM, BATTERYVOLTAGE, FDC8.5, FUELPULSE1, FUELPULSE2, COOLANTTEMP; adx43x: N, VB, EFPRLYSTATE, TIBANK1, TIBANK2, TCO, OBPROTSTATE; adx42: VOLTIGNITIONKE; bin: MS43_MS430069_E46_M54B30_EU4_LHD; xdf43: ip_ti_add_dly__vb; wiki: Siemens MS43#Upgraded Fuel Pumps]

Timing during cranking is small, 1 to 12 degrees (`ip_iga_st__n` on the B30). It is not a reason for a no-start on a stock file. [bin: MS43_MS430069_E46_M54B30_EU4_LHD]

## Fires, then stalls

| Pattern | Cause | Item or check |
| --- | --- | --- |
| Dies after 1 to 3 s, lean | after-start fuel or its decay too small | `ip_ti_cast__tia__tco`, `ip_ti_cr_cast__cyc__tco` |
| Dies after 1 to 3 s, rich and black | the same, too big after an injector change | `ip_ti_lgrd_ast__tco` |
| Dies at once, every time, no difference with pedal | EWS code refused, or pump relay drops | P1660; `FDC8.5` |
| Dies when the cams start to move, 1.2 s on the B30, 3 s on others | cam constants or VANOS wiring | `VANOSINTAKE` against home, unplug one solenoid for a test |
| Lives only with the pedal pressed | idle air: valve, base duty, ICV delete table | Idle hunting |
| Dies when the pedal is released from 2000 rpm | undershoot | `ip_n_max_inf__tco` 1248, `c_isapwm_add_i`, `ip_n_min_puc__tco` |
| Good cold, dies hot | rail pressure loss, oil over the VANOS limit, or a rich hot restart | gauge; `ip_ti_st_rest__tco` |
| Dies when the fan or A/C starts | load step without its air | `ip_isapwm_acin__tco`, `ip_isapwm_ecf_add__ecfpwm` |

[xdf43: ip_ti_cr_cast__cyc__tco, ip_ti_lgrd_ast__tco, ip_isapwm_ecf_add__ecfpwm; bin: MS43_MS430069_E46_*M54*; adx43: FDC8.5, VANOSINTAKE]

The ECU treats a start as a restart when the stop was under 150 s and coolant moved by less than 3 C. A start test 2 minutes after the last one therefore tests other
items than the morning start. [xdf43: c_t_max_rest, c_tco_dif_max_rest; bin: MS43_MS430069_E46_*M54*]

## Cranking fuel after an injector change

Holds for 430069 and MS42; on MS43X001 the ms tables stay the same names plus the `_ron98` and `_e85` pairs.

Start with old flow / new flow at equal pressure, on all of these:

| Order | Item | Judges |
| --- | --- | --- |
| 1 | `ip_tipr_cst__tco` | first shot. Starts on the second or third turn: right |
| 2 | `ip_ti_cst__n__tco` | keeps cranking alive |
| 3 | `ip_ti_cr_cst__cyc__tco` | factor: leave it at first |
| 4 | `ip_ti_cast__tia__tco`, `ip_ti_cr_cast__cyc__tco` | factor: leave at first |
| 5 | `ip_ti_lgrd_ast__tco` | ms per segment: scale it too, the wiki list omits it |

[wiki: Siemens MS43#Engine Start, Siemens MS43#Aftermarket Injector Scaling; xdf43: ip_ti_cr_cst__cyc__tco, ip_ti_lgrd_ast__tco]
X001 names: `ip_ti_cst_ron98__n__tco`, `ip_ti_cst_e85__n__tco`, `ip_tipr_cst__tco`. `c_inj_flow` does not scale them.
[xdf43x: ip_ti_cst_ron98__n__tco, ip_ti_cst_e85__n__tco, ip_tipr_cst__tco] [assumed: they are in ms / change `c_inj_flow` alone and log the cranking pulse]

- Reference on the B30: pre-injection 32.5 ms and cranking 28.2 ms at 30 C and 80 rpm; 11.1 and 9.24 at 90 C. [bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- Black smoke and slow firing when hot, fine when cold: hot columns not scaled. Fine hot, dead cold: too much was taken out, or dead time at low voltage is wrong.
- Read the logged pulse during cranking: it must be the stock value times the scale at that temperature and rpm.
- Change only the temperature column that was tested. One cold start per day gives one point.
- E85 needs its own cold columns: [fuel.md](fuel.md#e85).

## Idle hunting

First: integrators, learned trims, leaks. An idle that hunts with lambda is a mixture fault, one that hunts with steady lambda is air or spark.

| Pattern | Cause | Item or check |
| --- | --- | --- |
| Slow swing, `IDLEDUTY%` swings behind rpm | I part too strong | `ip_isapwm_pos_i_is__n_dif_cor`, `ip_isapwm_neg_i_is__n_dif_kor` |
| Fast swing, `IGNITIONAVG` mirrors rpm | ignition correction too strong, or base angle near best torque | `ip_iga_n_dif_is__n_dif_cor`, base angle |
| Duty far under 10 % on the warm B30, trims + | false air | smoke test |
| Duty high, rpm under target | valve dirty, or base duty stock after a target change | clean; `ip_isapwm__tco` |
| rpm saws upward from the overrun entry speed (1024 rpm on the warm B30, 1056 on B25 and B22) with closed pedal | overrun cut enters and leaves at idle: false air or an open throttle | `FD2C.9` toggles; leak, ICV delete table |
| rpm hangs, never settles, no learning | idle state never reached | pedal rest over `c_thr_is` 0.60 degrees; `FD2C.6IDLE` |
| Fine at standstill, dips or hangs while rolling | integrator range is 1 % there on the B30 | base duty |
| Good for days, then wrong after an idle change | old learned value on the new base | clear idle adaptations [wiki: Siemens MS43#Idle Control Valve Delete] |
| Lumpy, one cylinder goes dead | misfire detection on big cams | `c_n_min_er`, `c_mis_max_nr_off_iv` |
| `ACTIVEVALVEOVE` high at warm idle | ghost cam, or cams not at target | [vanos.md](vanos.md) |
| After an ICV delete: high idle, no control | port left open, or the table of a B30 on another throttle body | plug; [idle.md](idle.md#icv-removal-on-ms43) |
| Target near 1470 | throttle limp home, `c_n_sp_is_lih` 1472 | fault memory |

[adx43: IDLEDUTY%, IGNITIONAVG, FD2C.9, FD2C.6IDLE, ACTIVEVALVEOVE; bin: MS43_MS430069_E46_*M54*; wiki: Siemens MS43#Idlespeed]

Order of repair: leak, throttle and pedal adaptation, mixture, base duty, integrator, spark. Set-up method: [idle.md](idle.md#setting-up-idle-on-a-modified-engine).

## MS43X001: extra causes

| Pattern | Cause |
| --- | --- |
| No start, `MAP` 0 or more than 3 kPa from `AMP` with key on | `c_conf_load` 0 and no working MAP sensor. In MAF mode `MAP` is calculated and proves nothing. It should fall back on `ip_maf_1_diag__n__tps_av` once DTC 8 is set. For the test set `c_conf_load` 1 with a MAF fitted |
| Sensor reads low, dead or drifts | 5 V for the MAP sensor needs a board bridge or the throttle body supply [wiki: MS43X Custom Firmware#Hardware Prerequisites] |
| Floods at idle, very rich everywhere, B22 image in MAF mode | image error: MAF table reads four times too much air. See [ms43x.md](ms43x.md#errors-in-the-published-images) |
| Fires and dies, almost no pulse at idle, B22 image in MAP mode | image error: VE table 1 is a copy of table 8. Convert the stock VO tables: [ms43x.md](ms43x.md#convert-vo-tables-to-ve) |
| Rich at idle, lean at full throttle with the stock regulator, B30 about +10 and -8 % | `ip_ti_fac_map__map` 1.0 and `c_inj_flow` 272 as shipped. Change both: factor 0.887 at 5 kPa, 0.935 at 50, 1.0 at 100, and flow 254. The wiki table starts at 0.789 and is too lean: [ms43x.md](ms43x.md#fuel-pressure-reference) |
| All loads half or double | file edited with the 430069 definition: [software.md](software.md#loads-read-half-or-double) |
| Injection 0 with a healthy engine | `OBPROTSTATE` on: overboost threshold too low or the MAP curve wrong |
| Wrong start fuel, flex fuel off | substitute blend is not 0 (shipped 0): `c_ff_fac_ti_diag_sub`. The wiki prints the name without `_fac` |

[adx43x: MAP, AMP, OBPROTSTATE; xdf43x: c_conf_load, c_ff_fac_ti_diag_sub, c_inj_flow, ip_ti_fac_map__map; bin: MS43_MS43X001_E46_M54B30_EU4_LHD, MS43_MS43X001_E46_M54B22_EU4_LHD; wiki: MS43X Custom Firmware#Flex Fuel, MS43X Custom Firmware#Sensor Diagnostics]

## What a log shows

Good start of a stock warm engine, as a yardstick:

| Moment | Channel | Expect |
| --- | --- | --- |
| Key on | `MAF`, `HPA`, temperatures | near 0 kg/h, local pressure, one temperature on a cold engine |
| Cranking | `RPM`, `BATTERYVOLTAGE`, `FD2C.5` | steady 150 to 300 rpm, above 9 V, start bit on |
| First pulses | `FUELPULSE1` | near the `ip_ti_cst__n__tco` cell (X001 `ip_ti_cst_ron98__n__tco`) |
| Catch | `RPM` | passes 1000, falls to target without going under it |
| 5 to 130 s | `LAMBDACONTROL1` | closed loop starts, by start temperature |
| Warm | `IDLEDUTY%` | near 10.6 on the B30, 10.3 on the B25, 8.7 on the B22 |

[adx43: MAF, HPA, RPM, BATTERYVOLTAGE, FD2C.5, FUELPULSE1, LAMBDACONTROL1, IDLEDUTY%; bin: MS43_MS430069_E46_*M54*; xdf43: id_t_max_ls__tco_st]
Log rate matters here: a crank lasts under 2 s. At 10 samples per second it is 20 lines, enough for the state, not for single injections.

## Flaws to look for

- Cranking tables retuned while the real fault was rail pressure, voltage or a coolant sensor.
- Checksums blamed after every no-start, although MS4x Flasher wrote the file. Test with the last good file instead.
- EWS work on a car that lost its start by an OBD flash. OBD does not write the ISN.
- Immobiliser codes read in a car with the bypass: they show that no EWS talks, not why the engine is dead.
- Hot and cold start fuel changed in one step.
- Idle controller retuned on an engine with a leak: perfect until the leak is fixed.
- Learned variants and idle adaptations not cleared after a swap of file, gearbox or throttle.

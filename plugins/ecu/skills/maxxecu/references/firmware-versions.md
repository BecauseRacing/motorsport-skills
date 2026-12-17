# MaxxECU: firmware versions
Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. MTune, firmware and tune versions
- 2. Where the version shows in a tune
- 3. Updating, rolling back and hardware
- 4. ECU lock
- 5. Setting version tags
- 6. Changes that alter an existing tune, newest first
- 7. Flaws to look for

Read this before comparing a tune with a firmware, or before updating an ECU. Every group in section 6 names the help page it came from. The release pages read are the per-version pages `software_releases-<n>` from 1.162.1 back to 1.109, all 60 of them. The combined `software_releases` page and `changelog` repeat them and were used only as a check.

## 1. MTune, firmware and tune versions

- MTune is the PC program. Its installer carries the ECU firmware files in its Firmware folder. The manual update uses the file there [help: settings-configuration-manual_firmware_update].
- The release notes number MTune and firmware together: "ECU firmware 1.160" is quoted in the error 114 page [help: information-error_codes-114]. The help does not say that every MTune release ships new firmware.
- Only one MTune version can be installed on a computer [help: settings-configuration-manual_firmware_update].
- Other versions have their own numbers: TCU firmware (8HP binary4, binary5), PDM firmware, slave CPU and bootloader. Each is updated separately [help: advanced-8hp-clutchkick], [help: settings-configuration-manual_firmware_update].
- Test versions of MTune are numbered like releases. Section 3 covers moving from a test version to the release.

Tune file fields that carry versions are in section 2.

## 2. Where the version shows in a tune

Read from the `<Fileinfo>` block at the top of a `.MaxxECU-save` file. The base maps were checked with the parser: 172 files, all carry `Softwareversion` [maps: Fileinfo].

| Field | Meaning | Seen in base maps | Marker |
|---|---|---|---|
| `Softwareversion` | MTune version that saved the file | 1.157 in 148 of 172; 1.162 in 6; 1.112 to 1.161 in the rest | [maps: Fileinfo] |
| `ECUFWVersion` | Firmware the tune was read from. Can carry a build number, e.g. `1.159.19312` | Differs from `Softwareversion` in 9 files: a build suffix, or older firmware than the MTune that saved it | [maps: Fileinfo] |
| `ECUHWVersion` | Hardware revision number (REV) | 2 to 13 | [maps: Fileinfo] |
| `EcuHWType` | Model: RACE 100, SPORT 22, V1 18, PRO 12, MINI 11, STREET 4, GEN2 RACE 4, GEN2 TRACK 1 | 172 files | [maps: Fileinfo] |
| `ECUFeatures`, `ECUSerial`, `Edittime` | Feature bits, serial of the source ECU, save time. Meaning of `ECUFeatures` not stated | Present in all | [maps: Fileinfo] |

Compare the first numbers only: `1.159.19312` is firmware 1.159. The parser `maxxecu_save.py` reads these into `Tune.info`.

Logs: a `.MaxxECU-Zip-Log` holds the tune with the log, a feature from 1.116 [help: software_releases-1_116]. A bare `.MaxxECU-Log` does not.

## 3. Updating, rolling back and hardware

Update steps (help):
1. Connect MTune. Configuration, Manual firmware update, pick the firmware file from the MTune folder, confirm, reboot the ECU [help: settings-configuration-manual_firmware_update].
2. Disconnect high-current loads (fuel pump, fans, nitrous). Keep the supply stable. Stop or remove Bluetooth peripherals; MDash can crash during the update [help: settings-configuration-manual_firmware_update].
3. Interrupted update, usually low battery: restart, pick the ECU file (not the PDM file), force flash. Repeat as needed [help: settings-configuration-manual_firmware_update].
4. Quick guides: updates are optional, free, advisable but not mandatory. Do not update just before a competition. Disconnect all outputs first [pdf: race-gen2 p2], [pdf: quickstart p4].

Rollback and downgrade:
- Downgrading from 1.109 or newer to 1.108 or older corrupts the tune in the ECU, because 1.108 has no dynamic 4D tables. Save the tune, downgrade, reload it [help: settings-configuration-manual_firmware_update], [help: software_releases-1_109].
- The manual update can install an older ECU firmware. Advanced options (bootloader, slave CPU, test settings) show only with "show advanced development settings" enabled. Test settings can change without notice [help: settings-configuration-manual_firmware_update].
- From an old firmware, update in steps. Listed MTune steps: 1.79, 1.90, 1.97, 1.104, 1.108, 1.110 (then reorganise memory), 1.120, 1.130, 1.144 (then reorganise memory), 1.154, then the latest. The page calls 1.161.3 the latest; the release notes show 1.162.1 [help: settings-configuration-manual_firmware_update], [help: software_releases-1_162_1].
- Test to release: save the tune, remove the test MTune, update the ECU to the latest firmware, write the default base tune (sets all new settings to default), then write the saved tune back [help: information-mtune_upgrade_test_version_to_the_same_release_version].

Bootloader and slave CPU:
- RACE and PRO: updating from before 1.146 to 1.159 or later could brick the slave CPU. Fixed in 1.160.2 [help: software_releases-1_160_2].
- Error 94 recovery: manual firmware update, then bootloader, slave CPU, slave bootloader [help: information-error_codes-94].
- Some startup output fixes need a bootloader update (1.147) or a slave CPU update (1.146) [help: software_releases-1_147], [help: software_releases-1_146].
- A manual bootloader update on a SPORT could show it as a V1 until 1.147 fixed it [help: software_releases-1_147].

Hardware and support:
- GEN2 firmware 1.160 or newer needs a one-time hardware key. Online: Get Key Online, then Set Key. Offline: copy the ECU HWID and ask MaxxECU support for the key [help: settings-configuration-manual_firmware_update], [help: information-error_codes-114].
- GEN2 support added: GEN2 RACE in 1.158, GEN2 TRACK in 1.161, GEN2 SPORT in 1.162 [help: software_releases-1_158], [help: software_releases-1_161], [help: software_releases-1_162].
- Not stated: no help page gives the last firmware for V1, MINI, STREET, SPORT, RACE or PRO. The V1 handbook is filed under a "Discontinued" path on the vendor site [sources.md]. Do not assume a cut-off version.
- Discontinued CAN modules: Traction (2016), Output (2016), E-throttle (2017). The Traction CAN module lost support in 1.154; the last version with it was 1.153 [help: can-modules_traction], [help: can-modules_output], [help: can-modules_e-throttle], [help: settings-diagnostics-tune_problems-discontinued_tracmod_support].
- Pierburg CWA400 pumps: since about March 2024 they take LIN only, not PWM [help: output_functions-electric_waterpump_control_pwm].

## 4. ECU lock

Changes in lock features, from the lock page and release notes [help: settings-configuration-ecu_lock]:
- 1.103: pages lock behind a tuner password.
- 1.146: password-protected hard cut RPM. Changing it needs the password. A value above 18000 or below 1000 removes it. Above the value the ECU cuts 100%.
- 1.154: security layer improved.
- 1.157: full ECU communication lock. Without the password, no communication and no firmware update. The password cannot be recovered; the only way back is a reset to default. Older MTune cannot connect.
- 1.161.1: unlock fixed for a password set before 1.158 with the lock set later [help: software_releases-1_161_1].
- 1.161: permanent ECU RPM lock. It is stored in the ECU, not in the tune. Loading another tune or a default reset does not remove it. Set the lock RPM to 0 with the password to remove it [help: settings-configuration-ecu_lock], [help: software_releases-1_161].
- 1.162: tune locked to a hardware ID (HWID). It runs only on that ECU. On another ECU error 115 gives 100% fuel and ignition cut [help: software_releases-1_162], [help: information-error_codes-115].

Tune fields (names only; values are not recorded here): `ECU Lock Password`, `ECU Lock Dealer`, `ECU Lock Bits`, `ECU Lock Set`, `ECU Lock Com CRC`, `RPM Lock Password`, `RPM Lock RPM` appear in about 80 base maps. `ECU Lock HWID` appears in 4. `ECU RPM Lock RPM Read` in 4 [maps: ECU Lock Password].

For the tuner: the password is shared with the customer. MaxxECU HQ cannot unlock a tune whose password is lost [help: settings-configuration-ecu_lock].

## 5. Setting version tags

`ecuSettingsDefinitions.xml` (MTune installed file) has one `<ECUSetting>` entry per setting, about 10,000 in all [mtune: ecuSettingsDefinitions.xml]. Its `version` attribute gives the firmware that introduced the setting:
- A setting tagged 1.148 did not exist in firmware 1.147. A tune from older firmware has no value for it, so the value is the default or the setting is missing. [assumed] Check on the ECU before relying on it.
- Use it to date a setting: a tune with no value for a setting older than its tag was saved before the setting existed.
- Use it to check a tune against firmware: a setting tagged above the firmware version is not there yet [assumed].
- Tag 1.160 is the largest group, about 1,480 entries. It includes the expansion module settings (for example `Expmod 1 Output Func 1`), so it is not only a GEN2 group.
- About 410 entries have no version tag.
- The `gen="2"` attribute is on 1,436 entries, not all. The attribute is not a complete GEN2 flag.
- An older copy, `ecuSettingsDefinitions_v108.xml`, has 3,552 entries with older tags. The counts and tags above are from the current file only.

## 6. Changes that alter an existing tune, newest first

Each group heading names the release page for every line under it (`software_releases-<n>`); a line with its own marker also uses that page. "New" lines matter only if the option is set; the default is not stated unless the line gives it. The page version is the MTune release; the matching firmware has the same number.

### 1.162.1 [help: software_releases-1_162_1]
- Single driven wheel sensor: the highest wheel speed is used, not the sum. Driven speed and driveshaft RPM change
- LUA `can.recv` bus numbers now 1/2 (were 0/1). `can.send` on bus 2 fixed. Old scripts need new numbers
- Invalid lambda controller settings from a firmware update now deactivate correction (was HOLD)
- Ford PIP trigger adjusted. Re-check sync
### 1.162 [help: software_releases-1_162]
- PDM custom low-power timeout was 10x too short. Old timeouts now run 10x longer
- ECU lock to HWID added; error 115 [help: information-error_codes-115]
- Knock: per-cylinder sensitivity tables, window length table, transient hold, RT Knock Control Active. Fill of old tunes not stated
- External accelerometer overrides the internal one on GEN2 and GEN1 PRO
- Overrun cut ignition retard ramp option (new). E-throttle target error threshold (new). Lambda pressure correction from exhaust backpressure (new). Default not stated for each
- GP output 13/14 names were swapped on GEN2; fixed
- User CAN input unsigned 8-bit decode fixed. Values from such inputs change
- E-throttle I-term held when gain is zero (was reset) in table mode
- Anti-lag cooldown fuel drop could be overridden by the rev limiter; fixed
- Fuel timing for overlapping injection starts (V10, odd-fire, trims 20%+) fixed
- Traction control: falling slip target no longer triggers TC
- Fuel priming was broken from 1.161; fixed
- Target Boost Ramp Rate table used kPa when MTune was set to PSI; fixed
- VVTi PID tables were cleared by Clear unused tables in the manual firmware update; fixed
- Staged injector settings did not import correctly when a predefined injector was chosen; fixed
- VVT oil temperature thresholds with BMW BSD oil sensors fixed
- Lambda correction range was not updated while the lambda controller was in HOLD; fixed
- High and low flyback voltage settings added for GEN2 injector outputs. Default not stated
### 1.161.3 [help: software_releases-1_161_3]
- `can.send` ignored the bus argument and always used the module bus. Now uses the bus given
### 1.161.2 [help: software_releases-1_161_2]
- 1.161 held lambda correction through throttle changes. New options: keep or disable. Check them [help: software_releases-1_161]
- Oil pressure cut: negative readings were read as large positive, so cut never fired. Fixed
### 1.161.1 [help: software_releases-1_161_1]
- RT "Inj Drv Temp" removed. Log channel gone
### 1.161 [help: software_releases-1_161]
- Default coolant temperature when no input updates: 70 to 125 C. A CLT with no input now reads 125 C
- VVTi: minimum oil temperature to activate (new); 3 C hysteresis on coolant and oil thresholds
- User and internal outputs: disabled output counts as condition false, so an inverted output stays on
- RT renamed: BSD Oil Level to Engine Oil Level; External MAP to MAP. Log names and scripts change
- AIN voltage correction methods adjusted (see Calibration). Readings may shift
- Oil pressure cut did not work correctly with a 0.0 s delay; fixed
- Hella oil pressure was capped at 300 kPa; fixed
- Boost control I-limiter table mode defaulted to fixed value; fixed
- Knock control and Time After Shift did not work in Reverse; fixed
- PI rev limiter added, with throttle ramp option. Default not stated
- Siemens Deka 875 injector preset had the P&H driver on by accident; fixed. Check tunes built from it
- E-throttle 2 fault detection fixed under certain conditions (no detail)
- GEN2 PWM duty and flex-fuel sensor temperature were wrong at low frequencies; fixed
### 1.160.2 [help: software_releases-1_160_2]
- Vortec 4200 trigger: cam reference point moved. Re-check cam sync
### 1.160.1 [help: software_releases-1_160_1]
- Knock control was disabled when Time After Shift reset from non-shift inputs; fixed
### 1.160 [help: software_releases-1_160]
- Cranking fuel hold: fuel ramps down to normal fuelling (was added on top). Cranking fuel is lower; retune
- Vehicle CAN: brake, clutch, speed, ESP, AC and cruise inputs now have enable options (were always auto-captured). Each protocol listens on its own bus
- Clutch, transmission and wheel slip are now calculated as slip %; the page says the old value was a ratio. Numbers differ from older logs
- Knock retard held at shiftcuts; hold improved through ignition and fuel cuts
- GEN2 knock readings normalised to GEN1 levels by setting (new). Default not stated
- Mazda MX5 NB (99-05) trigger replaced: reset first tooth angle when switching
- Negative acceleration enrichment fixed in event mode; bar boost scaling of I-limiter table fixed
- GEN2 firmware 1.160 or newer needs the hardware key (error 114) [help: information-error_codes-114]
- GEN2 weak heating of lambda sensors fixed
- False EGT short-circuit errors (code 79) on GEN2 fixed
- Multitooth + Home defaulted to the Honda J35A3 pattern in the background, giving wrong missing-tooth reading in some cases; fixed
- Nissan QG18: rare 90 degree misalignment with no start after shutdown fixed
- Local autotune from a log ignored locked cells; fixed
- Glitches in the fuel and knock trim tables when writing while the ECU updated them; fixed
### 1.159 [help: software_releases-1_159]
- Target-boost check removed from closed-loop boost. What it did is not stated; check boost
- Digital inputs no longer fire momentarily at startup (bug since 1.157)
- Overrun reactivation enrichment could stay on when threshold was below accel enrichment; fixed
- GEN2 random trigger error 36 fixed
- A cylinder set to not used in the firing order caused problems; unused cylinders still updated knock values. Both fixed
### 1.158 [help: software_releases-1_158]
- Lambda filter added (Filters/error codes). Default not stated
- AIN filters: smoothing options renamed; CLT/IAT failsafe auto-set with hidden settings; 5 V tracking removed
- RPM readings up to 0.5% off fixed
- End-of-injection angle error with large pulse-width spread fixed
### 1.157 [help: software_releases-1_157]
- Full ECU communication lock (section 4)
- BARO lowest accepted value 40 to 30 kPa
- Knock control and its safety functions are off during launch control, or when ignition or fuel cut exceeds 20%, and for another 200 ms afterwards [help: advanced-built_in_knock_control]
- Flood clear is now a fuel cut, not a cranking-fuel adjustment
- EGT calibration user value was 10x; fixed. Old values read differently
- Lambda min and max target limits added. Out-of-range targets: not stated
- AIN table interpolation could be off by 0.1 units; fixed
### 1.155 [help: software_releases-1_155]
- BARO sampled from MAP at power-on: improved
- Output hysteresis with Fahrenheit channels fixed
### 1.154 [help: software_releases-1_154]
- Trigger too-early and too-late thresholds adjusted: fewer codes 35 and 36
- Traction CAN module support removed; tune warning "TracMod no longer supported"
- PDM internal output invert and latch were inverted; fixed. Tunes with these set behaved reversed
- Wheel slip calculated always, even with stationary undriven wheels (traction on ice and grass)
- VVT error from enabled but unused VVT outputs; fixed
- PDM starter max crank RPM 300 to 500 (via 400 in 1.149) [help: software_releases-1_149]
- Cranking fuel hold time with ramp-out added (see the 1.160 fix)
- Minimum injector opening time parameter added. Default not stated
- Fixed: knock sensing on odd-fire V6, Aux injection stopping while lambda control was active, idle oscillation after a gradual RPM drop, small adjustments blocked in the main ignition table, broken EVO X trigger
### 1.152 [help: software_releases-1_152]
- Battery voltage default calibration changed; user offset added
- AIN internal timeout 1 s to 3 s
- Boost cut: choose fuel or ignition cut (new). Default not stated
- Knock counted double the cylinders on Wankel and 2-stroke; fixed
### 1.151 [help: software_releases-1_151]
- Logged fuel consumption was wrong in 360-degree fuelling modes (log only); fixed
- 8HP manual downshift prevention now from MaxxECU rev limit. Needs TCU firmware update
- Max engine crank RPM 2500 to 4500
- EGT fuel correction minimum MAP 90 to 70 kPa
- Honda K20A2 trigger was 360 degrees off since 1.149; fixed. Recheck phase on tunes from 1.149-1.150
- Boost ramping applied even when disabled; fixed
- Launch via clutch or DIN with disable speed 0 fixed
- Unsynchronized start did not re-sync after sync was lost at RPM; fixed
- PDM undercurrent faults did not always work; fixed
- Temporary low ethanol reading at ECU startup fixed
### 1.150 [help: software_releases-1_150]
- Logged fuel flow and consumption were wrong above 3 bar fuel pressure (log only); fixed. Fuel pulse now reads 0.00 in a 100% fuel cut
- Min engine volume 100 cc to 25 cc
- RT "FUEL ANGLE" renamed "FUEL angle", always start of injection
- Launch speed signals ignored when launch speed is 0 (except always-active mode)
- Alternator control min frequency 50 to 8 Hz
- Boost ramping option: increasing only, or both directions (new)
- SENT inputs caused throttle sensor errors even when unused; fixed
- Lambda error when internal channel 1 used as B; fixed
- CAM patterns fixed: VOLVOT5, VOLVOT5ALT, VOLVO_B5244S, RENAULT_K4M, 2GR, 2GR_ALT, and the EVO CAM. Re-check phase on tunes that use them
### 1.149 [help: software_releases-1_149]
- IAT, CLT and BARO filters improved
- DCT torque min/max limit (M3 TCU goes to N above 800 Nm). GEN2 DCT shift strategy changed
- PDM starter max crank RPM 300 to 400
- User frequency and duty minimum 5 Hz to 1 Hz
- Lambda deviation warning was firing above 9 kPa instead of 90; fixed
- Single wheel speed setup read both sensors; fixed
- PWM frequency accuracy fixed on low-frequency outputs when other outputs ran high frequencies
- Lean power cut issue fixed (no detail given)
- Odd-fire fuel calculation with dual VE added
### 1.148 [help: software_releases-1_148]
- Fuel baro trim minimum 60 to 20 kPa
- Auto transmission shiftcut now on upshifts only (was both)
- Fuel prime pulse was 10% of intended, dead time missing; fixed
- Knock filters for bores 125-200 mm fixed
- Closed-loop boost baro correction: new option; off keeps old behaviour
- Shiftcut status now 1 = upshift, 2 = downshift
- Nitrous "interpolate retard based on solenoid duty" did not work; fixed
- MAP-sync could fail with some MAP filter settings; fixed
### 1.147 [help: software_releases-1_147]
- Bosch temperature sensor calibration definition fixed
### 1.146 [help: software_releases-1_146]
- Min shiftcut RPM 800 to 600
- Line pressure 100% now from transbrake input, not launch input (auto trans)
- Cranking fuel always on primary injectors; staged injection now applies during cranking
- Log values stored in metric
- Lean power cut could activate during a shiftcut; fixed
- Broken sensor lean error added, with code 112
### 1.145 [help: software_releases-1_145]
- Closed-loop boost: before 1.145 MAP had to exceed 120 kPa to pulse. Activation MAP (`ClosedBoost Activation MAP`, 20-200 kPa abs) is a setting since 1.145. Default: the help page says 120 kPa [help: advanced-boost_control_closed_loop], the 1.162 default tune holds 110 [mtune: default.MaxxECU-save, ecuSettingsDefinitions.xml]. The open loop twin `BoostCtrl Activation MAP` is the same: 120 on its page, 110 in the default tune [help: settings-boost_control-open_loop]
- ASE trim maximum 120 to 300 s (1.122 zeroed ASE after 120 s) [help: software_releases-1_122]
- Unsync start option: starts in wasted spark and keeps running if cam is lost [help: settings-inputs-triggers]
### 1.144 [help: software_releases-1_144]
- Cranking PW limit 100 to 200 ms
- Unsync start cam window 3 s to 6 s. Error 39 page still says 3 s [help: information-error_codes-39]
- Pulse width above 65 ms was logged wrong (16-bit); fixed. Old logs cap it
- Sporadic early cut with GP limiters fixed
### 1.143 [help: software_releases-1_143]
- User CAN lambda limit 1.7 to 2.4. Internal lambda limits 0.35 to 2.4 added
- Cranking fuel shown in total trim and fuel load (logged)
- Lambda heater power raised in cold high-flow exhaust
- Ignition outputs inverted at power-up; fixed
- Error 39 could be set falsely when stopping the engine from a digital input; fixed
### 1.142 [help: software_releases-1_142]
- Max MAP 700 to 2000 kPa
- Throttle blip request disables overrun fuel cut
- Turbo speed sensor scale changed for 10 kHz
- Secondary injectors started at low primary duty (auto and 360 modes); fixed
- Nitrous protection could activate on a stage at 0% PWM duty; fixed
- Lambda sensor overheating option added to ignore that error
### 1.141 [help: software_releases-1_141]
- GPO 1 set to Always on turned off during cranking; fixed
### 1.140 [help: software_releases-1_140]
- Max lambda 2.4 system-wide. Ignition angle range increased. Max crank RPM 2500
- The math function ((A*B)/C)-D was a typing error for ((A*B)/C)+D (the page's wording; unclear whether the label or the calculation)
- Injection staging distribution above 100% behaved wrongly; fixed
- Nitrous extra adjustment table with a negative value larger than the main duty misbehaved; fixed
### 1.139 [help: software_releases-1_139]
- Ignition outputs in duty % mode caused no start; fixed
### 1.138 [help: software_releases-1_138]
- Hotfix: some output functions did not work. The page does not name the broken version; 1.137 came out the day before, so 1.137 is the likely one [assumed]
### 1.137 [help: software_releases-1_137]
- Radiator fan idle-up added duty even when conditions not met; fixed
- Subaru MY06-14 sync reverted to 1.135 code
### 1.136 [help: software_releases-1_136]
- Overrun fuel cut had priority over anti-lag. Now anti-lag has priority
- Starter input turns the engine off if pressed while running
- Speed limiter minimum 10 to 5 km/h. Rolling launch overrides the speed limiter
- Digital input long push 1 s to 0.5 s
- CLT, IAT and TPS sensor errors delayed at startup
- Autotune on 4D tables acts on the active page (was page 1)
- NTC resistance range extended. Battery voltage inaccuracy and EGT per-channel calibration fixed
- BARO was not sampled in some situations; fixed
### 1.135 [help: software_releases-1_135]
- Fuel adaptation could run away when lambda correction exceeded plus or minus 32.7%; fixed
### 1.134 [help: software_releases-1_134]
- Boost controller min/max duty and dead-time correction did not work; fixed
- PDM turned off always-on outputs during CAN errors (default setting); fixed
### 1.133 [help: software_releases-1_133]
- Boost solenoid used user min/max duty even with a preset; fixed
- Delay option added for lambda sensor warm-up and its error detection
### 1.131 [help: software_releases-1_131]
- Fuel pump priming time was shorter than set in some cases; fixed
- Missed ignition events on triggers with few teeth; fixed
### 1.130 [help: software_releases-1_130]
- 1.129 broke outputs INJ13-16 on PRO; fixed
### 1.129 [help: software_releases-1_129]
- Ignition cylinder trim applied by firing order, not cylinder order; fixed
- Boost gear adjustment can now add boost. Idle closed-loop disable RPM changed
- E-throttle sensor error detection outside calibrated range improved
- User table enable setting was ignored; fixed
### 1.128 [help: software_releases-1_128]
- VVT stopped working after updating to 1.127 if the new feed-forward option was not enabled; fixed
### 1.127 [help: software_releases-1_127]
- Rev limiter stability improved (visible on rolling launch)
### 1.126 [help: software_releases-1_126]
- Autotune ran without a valid lambda; fixed
- Error 95 (table CRC) occasionally appeared without cause; fixed
### 1.125 [help: software_releases-1_125]
- Up to 20% engine cut allowed before lambda control deactivates
- EGT trim applies to lambda target, not direct fuel
### 1.124 [help: software_releases-1_124]
- Ethanol sensor failsafe sets ethanol to 0.0% and uses E85 AFR. Conflicts with error 28, which says it keeps the last ethanol % [help: information-error_codes-28]
- Fuel and ignition inhibit separated on configuration errors
### 1.123 [help: software_releases-1_123]
- CLT warning minimum 80 to 40 C
- Accel enrichment hold and decay can count events, not only time (option)
- Error 97 appeared at power on without cause; fixed
### 1.122 [help: software_releases-1_122]
- Injection timing edge option (start, centre, end) and BTDC or ATDC reference
- Over-voltage engine cut added (error 48)
- Accel enrichment detection toned down from 1.121
- Codes 38, 97 and 121 added
- Injector duty and staging were wrong on Wankel and 2-stroke engines; fixed
- Second rev-limit mode used the first mode's cut type; fixed
- CLT and IAT could be 1.0 C wrong; fixed
### 1.121 [help: software_releases-1_121]
- Error 84 was set falsely on some vehicles' CAN buses; fixed
### 1.120 [help: software_releases-1_120]
- GP RPM limit could block an engine start in rare cases; fixed
### 1.119 [help: software_releases-1_119]
- VVT errors hidden when no VVT is enabled
- Cranking idle duty with After Start Duty as table; fixed
### 1.118 [help: software_releases-1_118]
- Knock control did not work properly in earlier builds; critical fix. Shiftcut min enable RPM 800
### 1.116 [help: software_releases-1_116]
- Local autotune changes only the closest cell (was four)
- Advanced warning minimum cut RPM changed, so warnings work at idle and start
- Lowest MAP 20 to 0 kPa
- RPM-limit DIN switches Power Management and Traction off and uses the secondary limit
- Code 29 (MAP sensor) and the option to hide infrequent trigger errors added
### 1.115 [help: software_releases-1_115]
- Lean power cut activated incorrectly; fixed
### 1.114 [help: software_releases-1_114]
- Rolling launch could trigger lean power cut; fixed
### 1.113 [help: software_releases-1_113]
- Dual-mode rev limiter (new): the secondary mode can use another cut type. The page's example cuts ignition instead of fuel; it is not a fixed rule
- Lean power cut can compare with the lambda target table
- +5 V reference sensitivity changed (could give error 14)
### 1.112 [help: software_releases-1_112]
- Injector dead-time table scaling fixed
### 1.110 [help: software_releases-1_110]
- Internal MAP used as BARO automatically when external MAP is enabled
- Reactivation conditions after EGT, lean and boost cut (new options)
### 1.109 [help: software_releases-1_109]
- True 4D tables in all tables; all ECU memory relocated. 1.110 fixed the 4D axis update from earlier encrypted tunes [help: software_releases-1_110]
- Nitrous rework: six stages. Note says check all nitrous settings after update
- Downgrade from 1.109+ to 1.108 corrupts the tune
### 1.108 [help: software_releases-1_108]
- No trigger errors during cranking; they show after cranking if the engine did not start
- After Launch Power Limit replaced by Power management; some settings deprecated, check them

Left out: pages 1.156, 1.153, 1.132 and 1.117 (fixes to MTune only), and on every other page the new functions, vehicle CAN and trigger additions and MTune screen changes. Grep the page for a feature not listed here.

## 7. Flaws to look for

Changes most likely to alter how an existing tune runs or protects, by when the tune was last used on a firmware:
- Tune moved from before 1.109: all memory was relocated and nitrous was reworked. The page says to check every nitrous setting after the update. Downgrading across 1.109 corrupts the tune (section 3).
- Closed-loop boost: activation MAP is a setting since 1.145 (default 120 kPa on the help page, 110 kPa in the 1.162 default tune; before 1.145 the output pulsed only above 120 kPa) [help: advanced-boost_control_closed_loop] [mtune: default.MaxxECU-save]. A tune carried from before 1.145 gets whatever value the update writes: check it. 1.159 removed the target-boost check. 1.161 fixed an I-limiter table mode that defaulted to fixed value. Review boost on any tune carried across these.
- Lambda correction: 1.161 held correction through throttle changes by mistake; 1.161.2 added keep or disable options for throttle changes and cuts; 1.162.1 deactivates correction instead of HOLD when firmware-update settings are invalid. Check those options on a tune written before 1.161.2.
- Cranking fuel: 1.160 ramps the hold down to normal fuelling instead of adding on top. Cranking fuel is lower than before; retune cranking and flood clear (a fuel cut since 1.157).
- Protection that misbehaved: lean power cut activated falsely (during rolling launch 1.114, cause not stated 1.115, during a shiftcut 1.146; 1.149 fixed an unspecified issue); oil pressure cut did not work with a 0.0 s delay (fixed 1.161) and never fired on negative readings (fixed 1.161.2); knock control did not function properly before 1.118 and not in Reverse before 1.161.
- Defaults that moved: coolant with no input reads 125 C since 1.161 (was 70 C); BARO floor 30 kPa since 1.157; battery voltage calibration 1.152; wheel speed from a single driven sensor is the highest, not the sum, since 1.162.1.
- PDM: invert and latch on internal outputs acted the wrong way round before 1.154 (a tune that worked around it now acts opposite [assumed]). Custom low-power timeouts set before 1.162 run 10 times longer.
- Trigger phase: Honda K20A2 (360 degrees off in 1.149-1.150, fixed 1.151), Mazda MX5 NB (new trigger in 1.160; reset first tooth angle), Vortec 4200 (cam reference moved 1.160.2), Ford PIP (1.162.1), the CAM patterns fixed in 1.150. Re-check phase with a timing light.
- Lock fields in the tune (section 4). A tune with `ECU Lock HWID` set will not run on another ECU (error 115).
- Ethanol failsafe: 1.124 and error 28 disagree on the ethanol value. Check the ECU's actual behaviour in a log.
- Unsync start window: 3 s in the error 39 and triggers pages, 6 s since 1.144. Check the firmware before judging a no-cam start.
- Logged values that differ from current builds: cranking fuel in total trim (1.143), PW above 65 ms (1.144), EGT calibration (1.157), fuel flow above 3 bar (1.150), 360-fuel consumption (1.151).
- 1.138 was a hotfix for a build whose output functions did not work. The page does not name it; avoid 1.137 [assumed it is the broken one].

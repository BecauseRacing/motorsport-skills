# MaxxECU: protection, cuts and limits

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How cuts work and where they show
- 2. Cut and retard reason codes
- 3. Rev limit
- 4. GP limiters, user cut tables, speed limiter
- 5. Boost cut, lean power cut, EGT power cut, oil pressure cut
- 6. Advanced warning system
- 7. Other cuts: nitrous, over-voltage, RPM lock, e-throttle
- 8. Sensor fail-safe, per sensor
- 9. What the 172 base maps switch on
- 10. How protections go blind
- 11. Fault -> what this ECU does
- 12. Contradictions in the help
- Flaws to look for

Every limit and cut in MTune 1.162.1, its tune-file names, the numbers a log shows, and what the
vendor's own base maps leave on or off. Error code details are in [error-codes.md](error-codes.md); the
log channels in [log-channels.md](log-channels.md); the tables in [tables.md](tables.md).

The reason bit values and channel names come from MTune's data files [mtune: ecuRealtimeDataDefinitions.xml]; the help gives none.

## 1. How cuts work and where they show

- A cut is a percentage, 0-100, of fuel events or ignition events skipped. Two channels hold it:
  Fuel cut [100] and Ignition cut [101] [mtune: ecuRealtimeDataDefinitions.xml]. The same two values go out on
  the default CAN stream as `FuelCut` and `IgnitionCut`, in percent [dbc: 0x521, 0x522]. At 100% fuel cut
  the injector pulse shows 0.00 [help: software_releases-1_150].
- A cut reason is a separate channel: Fuel cut reason [584] and Ignition cut reason [585]. The value is a sum
  of bits, so two reasons at once add up (section 2) [mtune: ecuRealtimeDataDefinitions.xml].
- Status bits for the main limiters go out on CAN message 0x526: Revlimit active (set when RPM >= current
  limit), Shiftcut, Launch, Antilag, Traction power limiter, Speed limit, GP limiter, User cut, Nitrous active (a stage on,
  not a cut); plus the live limit RevLimit_RPM [dbc: 0x526].
- Two cut shapes exist. Rev limit (control band) ramps the cut from 0 to 100% over the control range; the RPM
  regulator and the speed limiter set the percent with a PI loop
  [help: settings-limits-rev_limit, settings-wheel_transmission_speed-limiters]. Boost, lean (after its optional
  soft cut), EGT, oil, warning system and over-voltage are steps: they cut once a delay has passed
  [help: settings-limits-boost_cut, settings-limits-lean_power_cut, settings-advanced_filters_error_codes].
- What each cut acts on. You choose: rev limit (fuel, ignition, or one then the other 100 rpm later), GP
  limiter and user cut (fuel, ignition, both), speed limiter and boost cut (fuel or ignition). Fixed: over-voltage
  and a tune locked to another ECU cut both [help: settings-advanced_filters_error_codes, information-error_codes-115].
  Lean cut: the vendor screenshot shows 100% fuel cut, reason Leancut, ignition cut reason None; its caption says fuel
  and ignition [help: mtune-engine_cut_and_retard_reasons]. EGT, oil, warning system: not documented, no setting.
- Rev limit "Cut pattern" decides how a percentage is spread over events. "Sequential" (since MTune 1.113)
  also changes every other cut that uses a percentage: launch control, traction control and so on
  [help: settings-limits-rev_limit].
- Most protection cuts also store an error code (section 11). The log keeps only the last code [71] and a
  count [108], so two faults in one run leave one code [log].

## 2. Cut and retard reason codes

Fuel cut reason [584] and Ignition cut reason [585] share one bit list. Retard reason [590] has its own
[mtune: ecuRealtimeDataDefinitions.xml].

| Bit value | Cut reason (584 and 585) | Bit value | Retard reason (590) |
| --- | --- | --- | --- |
| 0 | None | 0 | None |
| 1 | Revlimit | 1 | Antilag |
| 2 | Antilag | 2 | Extra table |
| 4 | Traction | 4 | CLT correction |
| 8 | Blip/Revmatch | 8 | IAT correction |
| 16 | Speed limiter | 16 | Launch |
| 32 | Launch | 32 | Rolling launch |
| 64 | Boost-cut | 64 | Revlimit |
| 128 | EGT-cut | 128 | Traction |
| 256 | Warning Sys cut | 256 | Shiftcut |
| 512 | Leancut | 512 | Nitrous |
| 1024 | Shiftcut | 1024 | Idle |
| 2048 | Throttle Safety | 2048 | Knock |
| 4096 | Commanded Engine Stop | 4096 | Crank |
| 8192 | GP Limit | 8192 | Locked |
| 16384 | Overrun | 16384 | Acc |
| 32768 | Other | 32768 | Overrun |

- Read a logged value by splitting it into powers of two. Example: retard reason 12 = CLT correction (4) +
  IAT correction (8). MTune shows the same text, for example "CLT corr, IAT corr"
  [help: mtune-engine_cut_and_retard_reasons].
- The sample log holds fuel cut reason 1 in six of 11,528 samples, all at 7,780-8,010 rpm and 0% throttle:
  Revlimit [log]. Ignition cut reason and the last error code stay 0 for the whole file [log].
- There is no separate bit for oil pressure cut, over-voltage cut or the ECU-lock hard cut. They fall under
  "Other" (32768) or have no reason shown; no source says which [mtune: ecuRealtimeDataDefinitions.xml].
  The error code is the only reliable trace for those.
- "Throttle Safety" (2048) exists as a cut reason, yet the e-throttle fault pages say no other ECU limit is
  applied when an e-throttle code is set [help: information-error_codes-61]. What triggers 2048 is not documented.
- Nitrous has its own channel, Nitrous Protection [789]: 1 General, 2 EGT, 4 Lambda
  [mtune: ecuRealtimeDataDefinitions.xml].
- Bugs fixed: the live logger showed the real-time reason instead of the logged one (1.118); the nitrous reason
  was wrong (1.118); lean soft cut showed no reason (1.142) [help: software_releases-1_118, software_releases-1_142]. Logs from
  older firmware can show these bugs.

## 3. Rev limit

MTune: Limits -> Rev limit [help: settings-limits-rev_limit]. Tune names start `Revlimit` [maps: Revlimit RPM].

- **Source** (`Revlimit Rpm Type`): single value, two values switched by a digital input (secondary RPM), or
  a table with your own axes (`RevLimit Table`). An option (`Revlimit Secondary disable traction`, 1.116, off in
  all base maps) makes the secondary limit also turn off traction control and power management, for burnouts
  [help: settings-limits-rev_limit][mtune: ecuSettingsDefinitions.xml].
- **Control band.** Cut starts at the limit and reaches 100% at limit + control range (`Revlimit Ctrlrange`).
  Help example: 7000 rpm limit, 400 rpm range: 50% at 7200, 100% at 7400. Recommended 200-400 rpm; a small
  range is a "hard" limit that can damage the driveline [help: settings-limits-rev_limit]. Range 10-2,000 rpm,
  default 200 [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save].
- **Rev limit type** (`Revlimit Type`): Fuel, Ignition, Fuel + ignition 100 rpm later, Ignition +
  fuel 100 rpm later. The help page calls fuel the smoothest; the tooltip calls fuel + ignition the smoothest
  [help: settings-limits-rev_limit][mtune: helpDef.eng.xml]. The tune stores a bare number (default 0); in list
  order 0-3 is a likely reading, not confirmed [maps: Revlimit Type].
- **Ignition retard** and **fuel enrichment** while limiting: `Revlimit IgnAdjust New` (degrees, negative = retard),
  `Revlimit FuelAdjust New`. Enrichment is not used while fuel is being cut [help: settings-limits-rev_limit].
- **Dual mode** (`Revlimit DualMode Enable`, since 1.113): a second set of type, range, retard and enrichment,
  switched by the input "RPM limit, use secondary mode". Help example: ignition cut in gears 1-2 for noise,
  fuel cut elsewhere [help: settings-limits-rev_limit, software_releases-1_113].
- **Predictive limiter** (`Revlimit Pred Enable`): lowers the limit while RPM is rising fast; the live limit is
  channel Rev-limit RPM [487] [help: settings-limits-rev_limit].
- **RPM regulator** (new in 1.161): a PI loop (`RevLimit CutRegulator PGain`, `IGain`) sets the cut percent to hold
  the limit. RPM source "RPM fast" (every tooth) is recommended; plain RPM updates once per 360 degrees (720 on
  odd-fire). Optional **throttle control** closes the e-throttle to cut less: needs e-throttle and the regulator,
  target cut 10-30%, close speed 40-150%, open speed 100-400%. Turbo engines: keep retard small, because
  retard builds boost that fights the throttle [help: settings-limits-rev_limit, software_releases-1_161].
- Hard RPM lock: section 7.

## 4. GP limiters, user cut tables, speed limiter

**GP RPM limiters** (3, since 1.116): MTune Limits -> GP RPM limiter [help: settings-limits-gp_rpm_limiters].
- Mode: disabled, enabled by digital input "RPM limit, enable GP limiter X", always active. Output: ignition,
  fuel or both. Minimum engine run time; separate activation increase and decrease delays (1.136).
  The limit is a table on any axes [help: settings-limits-gp_rpm_limiters, software_releases-1_136].
- Names: `GP RPM Limit 1 Enable`, `GP RPM Limit 1 CutMode`, `GP RPM Limit 1 Table`. Live limits are
  GP Limiter 1/2/3 RPM [586-588]; CAN bit GP_limiter_active [dbc: 0x526]. Reason bit 8192.
- Fixed bugs: sporadic early cut (1.144), prevented starts in rare cases (1.120), wrong with injector cut (1.119)
  [help: software_releases-1_144, software_releases-1_120, software_releases-1_119].

**User cut tables** (2, since 1.127): MTune Limits -> User Cut tables [help: settings-limits-user_cut_tables].
- Mode: disabled, enabled by input "User Cut Table X, enable", always active. Method: fuel, ignition or both.
  The table gives cut percent against any axis. Help example: battery voltage, 80% at 18.8 V and 100% at 22 V.
  Help says the normal way to limit RPM is the rev limit.
- Names: `User Cut 1 Enable`, `User Cut 1 CutMode`, `User Cut 1 Table`. CAN bit User_cut_active
  [dbc: 0x526]. No dedicated reason bit; "Other" is likely.

**Speed limiter** (MTune Wheel/transmission/speed -> Limiters) [help: settings-wheel_transmission_speed-limiters].
- Source: driven wheel, undriven wheel or VSS. Method: fuel or ignition cut (help prefers fuel). PI gains,
  minimum engine RPM below which it is off. Optional open-loop throttle limit table.
- Top speed limit: fixed value or table. Up to 3 switched limits by input "Speed limit X enable/set", either
  active while the input is on, or latched until "speed limit reset". Minimum limit value 5 km/h (was 10).
  Rolling launch overrides it [help: software_releases-1_136].
- Names: `SpeedLimiter Enable`, `SpeedLimiter Method`, `SpeedLimiter Speed 1`...`4`, `SpeedLimiter Topspeedmode`.
  Channels: Speed Limiter Active [1107], Speed Limiter Current [1117]; reason bit 16; CAN bit Speed_limit_active.

## 5. Boost cut, lean power cut, EGT power cut, oil pressure cut

Boost, lean and EGT cut share a reactivation rule (1.110): after a cut, power returns only when TPS falls below
a set value (default 10%). In mode "Below fixed TPS or throttle change %" it also returns when TPS changes by a set
percent (default 20%) from where the fault occurred (`BoostCut React Mode`,
`LeanCut React TPS`, `EGTCut React TPS Delta` and so on) [help: settings-limits-boost_cut, settings-limits-lean_power_cut,
settings-limits-egt_power_cut][mtune: default.MaxxECU-save]. Oil cut has none; it uses its own cut behaviour. With e-throttle,
TPS here is the pedal position [help: settings-ethrottle-throttle_position]. A driver who stays flat on the
pedal stays cut.

**Boost cut** (MTune Limits -> Boost cut; `BoostCut ...`) [help: settings-limits-boost_cut].
- Mode (`BoostCut Enable`): disabled, fuel cut, ignition cut; 0/1/2 in list order [inferred]. Ignition cut came in
  1.152; before that only fuel [help: software_releases-1_152]. MTune default 0, off [mtune: default.MaxxECU-save].
- Limit: fixed (`BoostCut MAP level`) or a table (`BoostLimiter Table`, since 1.106). Delay (`BoostCut Delay`, 0-5 s,
  default 0.4) allows overshoot, for example in lower gears.
- Level is kPa absolute, 120-2,000, default 200 (about 1 bar boost at sea level) [mtune: ecuSettingsDefinitions.xml].
- Error 41. Reason bit 64.

**Lean power cut** (Limits -> Lean power cut; `LeanPowerCut ...`) [help: settings-limits-lean_power_cut].
- Needs a wideband. Watches all connected wideband sensors; any one reading lean triggers it. `LeanPowerCut Enable`
  is 1 (on) in the MTune default tune: 0.90 lambda, 180 kPa, 3,000 rpm, 80% TPS [mtune: default.MaxxECU-save].
  No fuel/ignition setting; see section 1. Active only when MAP, RPM and TPS are all above their minimums
  (`LeanPowerCut Min MAP`, `LeanPowerCut Min RPM`, `LeanPowerCut Min TPS`).
- Threshold: fixed max lambda (`LeanPowerCut Lambda`), or lambda target table + a deviation
  (`Leancut Use LambdaTable`, `Leancut LambdaTable Deviation`, since 1.113). Help prefers the table. Example:
  target 0.84, deviation 0.04, cut above 0.88.
- Sequence: lambda lean for `LeanPowerCut Soft Time` -> soft cut (misfire, a partial cut); lean for `LeanPowerCut Time` -> full cut. Soft
  time must be shorter. Help: soft 0.5 s, full 0.5-1.0 s; do not go lower, lambda needs time to settle.
- Error 42. Reason bit 512 (soft cut showed no reason before 1.142). Also fixed: false activation (1.115,
  1.149), activation during a shiftcut (1.146), triggering from rolling launch (1.114).
- Digital input "Lean power cut, enable" gates it when the mode is "enabled by digital input" (1.142).

**EGT power cut** (Limits -> EGT power cut; `EGT Cut ...`) [help: settings-limits-egt_power_cut].
- Uses the highest of the EGT sensors. Works only with sensors on the ECU's own thermocouple amplifiers.
  An external amplifier on an analog input must go through the advanced warning system instead.
- Min MAP, min RPM, delay, cut temperature (600-1,200 C, default 1000). Error 43. Reason bit 128. Input "EGT power
  cut, enable" (1.142). Each on-board channel must be switched on (`EGT CH1 Enable`...`CH12`, "typ-k connected")
  [mtune: helpDef.eng.xml]. Probe error codes need `EGT CEL Enable` (default 0, off) [mtune: helpDef.eng.xml].
- A table of cut temperatures exists (`EGTCut Table Enable`, `EGTCut Temp Table`, 1.147); the help does not
  describe it [maps: EGTCut Temp Table].
- GEN2 RACE hid the settings before 1.161 [help: software_releases-1_161].

**Oil pressure cut** (Limits -> Oil pressure cut; `OilPressureCut ...`, since 1.145) [help: settings-limits-oil_pressure_cut].
- Minimum oil pressure is a table (kPa gauge) on your axes; base maps use RPM [mtune: ecuSettingsDefinitions.xml].
  Needs a sensor set as the engine oil pressure class on an analog input.
- Behaviour (`OilPressureCut Latch`, 1.146): "cut until pressure is OK", or "shut down, restart required" (ECU power
  cycle). Minimum run time (default 5 s) and cut delay (default 1 s) [mtune: default.MaxxECU-save].
- Error 46. The page says 46 was once nitrous protection [help: information-error_codes-46].
- Fixed: negative pressure read as large positive (1.161.2); a 0 s delay (1.161); no output test while active (1.148)
  [help: software_releases-1_161_2, software_releases-1_161, software_releases-1_148].

## 6. Advanced warning system

MTune Limits -> Advanced warning outputs (`WarnSys ...`; from 1.107 the page shows with no warning light output set) [help: settings-limits-advanced_warning_outputs].
- Up to 16 channels (`WarnSys CH1 Index` ... `CH16`). Any real-time value can be a channel [help: settings-limits-advanced_warning_outputs].
- Per channel: condition, level 1, level 2, delay for each. Conditions: too low, too high, each also "on load"
  and "not during launch control". "On load" uses the load conditions (min RPM, TPS, MAP). The tune stores
  low = 0 and high = 1 in base maps (inferred); 128, 129, 192 and 193 also occur and the help does not explain them.
  They look like flag bits on 0/1; EGT Difference channels use 129, matching the help's "not during launch" note
  [inferred][maps: WarnSys CH1 LowHigh].
- Outputs: either one light per level, or one light flashing at level 1 and constant at level 2. Optionally set
  a check-engine code and notify the MDash app.
- Engine cut at level 2: global enable (disabled, enabled, enabled by input "Advanced Warning System, Enable Cut"),
  per-channel cut flag (`WarnSys CH1 CutEnable`), cut delay, cut above RPM, cut above TPS. The global switch
  and the channel flag must both be on. Minimum engine run time before any channel can fire.
- Codes: 44 level 1, 45 level 2, and per channel 221-229 and 231-237 (CH1-CH9, CH10-CH16; 230 is skipped).
  Older pages say 101-116 [help: information-error_codes-221, information-error_codes-101]. Reason bit 256.
- Level 1 or 2 can also drive an e-throttle position limiter table (1.160) [help: settings-ethrottle-throttle_targets].
- MTune "Warnings" (Limits -> Warnings) flash a value on the screen: RPM, MAP, CLT, lambda (above 90 kPa
  and 1,200 rpm), injector duty, EGT, voltage. They also switch the "Warning light" output function. They cut nothing
  [help: settings-limits_warnings]. They are stored in every base map (`Warning RPM`...) and are easy to mistake for protection.

## 7. Other cuts: nitrous, over-voltage, RPM lock, e-throttle

**Nitrous protection** (Nitrous -> Protection; `N2O ...`) [help: settings-nitrous-protection, settings-nitrous-general].
- Minimum CLT, max RPM (all stages off above it), "disable nitrous at rev limit" (help: highly recommended),
  "disable nitrous at fuel/ignition cuts" (backfire protection), safety reactivation delay.
- EGT protection (max temperature, delay) and lambda protection (max lambda, delay) abort nitrous. Channel
  Nitrous Protection [789] says which. Both are off by default in the base maps (section 9).
- Rev/cut disables: `N2O Safety RPM Limit disable`, `N2O Safety Cut disable`. 1 = nitrous is switched off at the
  rev limit / at cuts (safety active): the tooltips describe the setting that way and the MTune default is 1
  [mtune: helpDef.eng.xml, default.MaxxECU-save]; 1 in 161 of 166 maps. Fixed: nitrous lambda protection acted before the nitrous
  system (1.122); protection acted on a stage at 0% duty (1.142) [help: software_releases-1_122, software_releases-1_142].

**Over-voltage cut** (Advanced -> Filters/error codes) [help: settings-advanced_filters_error_codes].
- Disabled, 18 V (12 V batteries), or 22 V (16 V batteries). Above the threshold for 0.2 s: full fuel and ignition
  cut. Error 48. In the tune `Voltage Cut Enable` (1.122) holds the volts: 18 is the MTune default and is in 164 base
  maps, 0 (off) in one; 22 for the 16 V mode is inferred [mtune: default.MaxxECU-save][maps: Voltage Cut Enable].

**RPM lock / hard cut** (Configuration -> ECU lock) [help: settings-configuration-ecu_lock].
- Tune-file version (1.146): a password-protected hard cut RPM. Above it, 100% cut with the current fuel/ign
  setting. Removed by a value above 18,000 or below 1,000 rpm.
- ECU version: stored in the ECU, survives map loads and factory reset, removable only with the password;
  0 rpm disables it. If the password is lost there is no recovery.
- Example in the help: limit starts at 8,000 with 500 range (1% at 8,001, 100% at 8,500), lock at 8,500.
- ECU lock to a hardware ID (1.162): a tune locked to another ECU gives error 115, a constant 100% fuel and
  ignition cut [help: information-error_codes-115].

**E-throttle faults** [help: information-error_codes-61, settings-ethrottle-throttle_control, settings-ethrottle-throttle_position].
- On any e-throttle code (61-65), all e-throttle outputs switch off and the body returns to its spring rest
  position. The help says no other ECU limit is applied. A raised idle is normal in this state.
- Sensor error: main and backup disagree by more than the allowed error (default delay 0.1 s;
  `DBW ErrorTime Sensor`), or the input floats or shorts. Target error: actual differs from target by more than
  the threshold for the delay (default 1 s, 0.5 s or less once tuned; `DBW ErrorTime Target`; threshold new in 1.162).
  Channels: Pedal position sensor error [373], Throttle 1 position sensor error [374], Throttle 1 target error [489].
- "Disable TPS and pedal errors" (`DBW Disable TPSFPS Errors`) switches all of it off. The help says not to
  drive with it on.
- Voltage outside the calibrated range is detected from 1.129 [help: software_releases-1_129].

## 8. Sensor fail-safe, per sensor

| Sensor | Detects | Value the ECU uses | Code |
| --- | --- | --- | --- |
| IAT | Voltage below/above a threshold | Mode "default": 30 deg C. Mode "custom": your value | 11 |
| CLT | Same | Same 30 deg C; the engine fan is switched on | 12 |
| TPS (mechanical throttle) | Failure detection switch | Not documented | 13 |
| E-throttle TPS, pedal | Main vs backup mismatch | No value: motor off, spring position | 61, 62, 64 |
| MAP | Only at power-up, engine off, reading at or below 40 kPa | Not documented | 29 |
| Wideband (internal) | Heater, reference, pump, cold, hot | Not documented | 23-27, 54-57 |
| Wideband too lean | Leaner than your threshold for your delay, engine running | Lambda control disabled | 112 |
| CAN wideband module | Module error (181-188), comms error (196) | Not documented | 181-188, 196 |
| EGT (thermocouple) | Probe error; 79 = short; only with `EGT CEL Enable` on | Not documented | 66-79 |
| Ethanol (flex) | Sensor error or contaminated fuel | Contradicted, section 12; E85 stoich 9.7 | 28 |
| Any analog input | Voltage below/above your thresholds | Your fail-safe value, and/or code | 121-175 |
| Battery voltage | Above 18 or 22 V for 0.2 s | Full cut | 48 |

- IAT and CLT [help: settings-inputs-sensors]: modes disabled, "enabled, default values" and "enabled, custom
  thresholds" (error below volts, error above volts, output value). With no IAT sensor set, 30 deg C is used in the
  VE model. 1.158 auto-configures these and hides unused fields. Custom fields: `IAT Custom Failsafe Min Volt`
  and its Max Volt and Default siblings (same for CLT). MTune default for `IATSensor Failsafe` and `CLTSensor Failsafe` is 0
  (disabled); `TPS Faildetect` defaults to 1 [mtune: default.MaxxECU-save].
- Analog inputs [help: settings-analog_inputs]: error detection default is disabled. Modes: fail-safe value, set
  error code, both. Thresholds are volts. The ECU does not guess a value for you.
- Mechanical TPS: error code 13 does not apply to e-throttle cars [help: information-error_codes-13].
- Dual MAP sensor setups and the BARO source are in [help: settings-analog_inputs]; BARO is read from the internal
  MAP at power-on unless an external one is set.
- Lambda module codes: heater, reference and pump faults are mostly wiring [help: information-error_codes-191].

## 9. What the 172 base maps switch on

172 files; 6 of them are "Load in tunes" CAN-only files with no limit settings. Counts below are out of the
other 166 unless stated; "enabled" is the tune value 1 [maps: names as shown]. Number meanings for options are
inferred from list order.

| Protection | Setting | On | Detail |
| --- | --- | --- | --- |
| Rev limit | `Revlimit RPM` | 166 | 3,500-14,500 rpm; 7000 in 31, 6000 in 30. Type value 0 in 97, 2 in 41, 1 in 15, 3 in 13 |
| Control range | `Revlimit Ctrlrange` | 166 | 200 rpm in 115; under 200 in 29 (100: 19, 50: 8, 150: 1, 0: 1) |
| Sequential cut pattern | `Revlimit Cut Type` | 22 | random in 143; absent in TOYOTA 2ZZGE VVTli |
| Dual mode / predictive | `Revlimit DualMode Enable`, `Revlimit Pred Enable` | 1 / 4 | |
| GP limiter 1 / 2 / 3 | `GP RPM Limit n Enable` | 4 / 2 / 1 | non-zero values |
| User cut 1 / 2 | `User Cut n Enable` | 2 / 0 | value 255 in 36 / 40; those tables are all zero |
| Boost cut | `BoostCut Enable` | 127 | all value 1 (fuel); level 200 in 95, 300 in 20; delay 0.4 s in 137; table limit in 4. The 39 off are NA engines |
| Lean power cut | `LeanPowerCut Enable` | 140 | off in 26; soft cut on in 159 |
| EGT power cut | `EGT Cut Enable` | 24 | off in 142; limit 1000 deg C in 148; delay 1 s in 157 |
| Oil pressure cut | `OilPressureCut Enable` | 4 | off in 161; absent in the same map; all 4 use "cut until OK" (latch 0) |
| Warning system | `WarnSys Enable` | 39 | global cut `WarnSys Cut Enable` on in 7 of those 39 (and in 7 maps with the system off) |
| Over-voltage cut | `Voltage Cut Enable` | 164 | 18 V; off in 1; absent in 1 |
| Speed limiter | `SpeedLimiter Enable` | 1 | |
| Broken-sensor lean error | `LeanError Enable` | 3 | threshold 0 in 161 |
| Nitrous | `N2O Enable` | 3 | EGT protection 0, lambda protection 2 |
| Throttle error checks off | `DBW Disable TPSFPS Errors` | 8 | 1 means checks disabled |
| IAT / CLT fail-safe | `IATSensor Failsafe` | 132 / 134 | custom in 6 / 4; disabled in 28 / 28 |
| TPS fail detect | `TPS Faildetect` | 147 | |
| Analog-input fail-safe | `USERAIN n Failsafe Enable` | 14 maps | any input; 0 everywhere else |

- At least one of boost cut, lean cut, EGT cut, oil cut, warning system: 153 of 166. None of the five: 13.
  Exactly one: 24; two: 79; three: 48; four: 2; all five: 0.
- Typical lean-cut setup: fixed 0.90 lambda in 128 maps; min MAP 180 kPa in 76; min RPM 3000 in 86; min TPS 80%
  in 158; full cut 0.8 s in 115, soft 0.4 s in 141. Table mode with deviation: 13 maps (0.15 in 9).
- Reactivation: reactivation mode 0 ("below fixed TPS", inferred from list order) in all 166 for boost, lean and EGT
  cut; the TPS threshold is 10% in 163 (boost) and 162 (lean).
- Oil table, all four maps: RPM axis 1,000-8,000, from 90-100 kPa at 1,000 to 250-400 kPa at 6,000-8,000.
  Run time 5 s in all four, delay 1 s in three and 3 s in one.
- Warning system, 39 maps: used channels 3 in 16 maps, 2 in 12, 4 in 5, 1 in 3, 5 in 3. Most common: CLT too high (36), IAT too high (28),
  RPM too high (13), User AIN4 too low (8). Cut channels in the 7 cut-enabled maps: CLT 6, User AIN4 6,
  User AIN1 4, IAT 3, coolant pressure 1. Cut above 2000 rpm, delay 0.6 s in 163 maps.
- EGT cut is on in 24 maps but only 5 of them enable any of the 12 `EGT CH1 Enable`... flags (the on-board
  channel switch, per its tooltip). Only 1 of the 24 has `EGT CEL Enable` on. See section 10.
- Fail-safe custom fields (`IAT Custom Failsafe Default`, `IAT Custom Failsafe Max Volt`) hold 25 deg C and 4.9 V in
  most maps, but the help says default mode uses 30 deg C. Check the mode first.

## 10. How protections go blind

1. **MAP fault while running is not detected.** Code 29 fires only at power-up with the engine off
   [help: information-error_codes-29]. A stuck or leaking MAP reading defeats boost cut, lean cut minimum MAP,
   EGT cut minimum MAP, and the VE lookup together.
2. **Lean cut depends on the lambda reading.** It needs a working wideband. What lean cut does while the
   sensor is in warm-up or error is not documented. Closed-loop lambda is switched off on a broken-sensor lean error,
   but nothing says the cut follows [help: settings-inputs-lambda_sensor].
3. **Thresholds are gated by conditions.** Lean cut needs MAP > min, RPM > min and TPS > min. An 80% TPS minimum
   (158 maps) never protects a part-throttle lean spot; with an e-throttle, TPS is the pedal, not the plate
   [help: settings-ethrottle-throttle_position].
4. **Fixed lean threshold ignores the target.** At 0.90 against a boost target of 0.80, the engine can run
   12% leaner than target before the timer starts. Table mode ties it to the target [help: settings-limits-lean_power_cut].
5. **EGT cut works only on on-board amplifiers.** 19 base maps have it enabled with no on-board EGT channel on
   [maps: EGT Cut Enable], and with `EGT CEL Enable` off a broken probe sets no code. A sensor on an analog input never triggers it [help: settings-limits-egt_power_cut].
6. **Cut enable switches are layered.** Warning system: global switch, then per-channel switch, then cut above RPM
   and TPS, then delay. 32 of the 39 base maps that have the system on do not have the global cut on.
7. **Fail-safe values feed the protections.** A CLT fail-safe of 30 deg C reads as a cold engine, so CLT "too high"
   warning channels stay quiet (the fan is still forced on by code 12) [help: information-error_codes-12].
   An analog fail-safe value on an oil pressure input can sit above
   the oil-cut table [assumed]. Pick fail-safe values that trip the protection.
8. **Default analog error detection is off**, and 152 of 166 base maps leave all user analog inputs without it.
9. **Disabled e-throttle checks.** `DBW Disable TPSFPS Errors` = 1 removes sensor and pedal error handling.
10. **Reactivation lets the pedal re-open.** Release below 10% TPS and the cut ends; a rolling driver can
   re-trigger repeatedly. Each retrigger sets the code again; only the last code is logged.
11. **Soft cuts are partial.** Lean soft cut and rev control band are partial cuts. They can mask a sustained
   fault for as long as `LeanPowerCut Soft Time` or the control range allows.
12. **Overrides.** With its option on, the secondary rev limit turns off traction and power management; rolling
   launch overrides the speed limiter [help: settings-limits-rev_limit, software_releases-1_136].
13. **Hidden codes.** `Ignore Some TriggerErrors` holds 170 in 156 maps and in the MTune default; the definitions
   allow 0-4, so what 170 selects is unknown [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save]. EMI and 12V2
   warnings can be suppressed (`Supress EMI Warning`) [help: settings-advanced_filters_error_codes]. Trigger code 32
   (timeout) is normal at engine stop.
14. **Logging only keeps the last code.** Channels [71] and [108] hold one code and a count. To prove a
   cause, log the reason channels [584], [585], [590] at the full rate [log].
15. **Cam loss.** With unsynchronised start set to "keeps running if cam is missing", the engine runs on 360-degree
   fueling and wasted spark when no cam is seen within 6 s (3 s before 1.144; error 39); VVT and knock control do not work. The help calls
   it limp home and says load on an engine tuned for 720 can be catastrophic. The "stops if cam is missing" option
   stops the engine instead [help: settings-inputs-triggers, information-error_codes-39].

## 11. Fault -> what this ECU does

| Fault | Code | ECU action | Source |
| --- | --- | --- | --- |
| IAT open/short | 11 | 30 deg C (default mode) or custom value | settings-inputs-sensors |
| CLT open/short | 12 | 30 deg C; fan on | information-error_codes-12 |
| Mech. TPS | 13 | Not documented | information-error_codes-13 |
| E-throttle overtemp or overcurrent (over 175 C, over 9 A per channel) | 14 | Not documented; power below 5 V counts | information-error_codes-14 |
| VVT sensor / control | 15, 16 | Not documented | information-error_codes-15 |
| 5 V output overload | 17 | Not documented | information-error_codes-17 |
| EMI | 19 | Code only (can be hidden) | information-error_codes-19 |
| Wrong fuel/ign mode or cylinder count | 21, 22 | 21 stops the misconfigured one, 22 stops both; no start | information-error_codes-21, information-error_codes-22 |
| MAP at or below 40 kPa at power-up | 29 | Code; no fail-safe value documented | information-error_codes-29 |
| Boost over level | 41 | Fuel or ignition cut (your choice) until reactivation | settings-limits-boost_cut |
| Lean power cut | 42 | Soft cut, then full cut (fuel in the vendor screenshot) until reactivation | settings-limits-lean_power_cut |
| EGT over limit | 43 | Cut (output not documented) until reactivation | settings-limits-egt_power_cut |
| Warning level 1 / 2 | 44, 45 | Output, code; cut at level 2 if enabled | settings-limits-advanced_warning_outputs |
| Low oil pressure | 46 | Cut until OK, or shut down to restart | settings-limits-oil_pressure_cut |
| External lambda error | 47 | Code | information-error_codes-47 |
| Over-voltage | 48 | Full fuel and ignition cut | settings-advanced_filters_error_codes |
| Injector output overload | 51 | Code | information-error_codes-51 |
| E-throttle sensor, pedal or position fault | 61-65 | Motor off, spring position, no other limit | information-error_codes-61 |
| EGT probe | 66-79 | Code; 79 with no probe means damaged circuit | information-error_codes-79 |
| Water/methanol low | 81 | Code (1 s input delay); optionally boost table 0 and pump off | information-error_codes-81, output_functions-water_methanol_injection |
| CAN module lost | 82-87 | Code | information-error_codes-82 |
| Internal temp over 100 C (battery over 9 V) | 92 | Code | information-error_codes-92 |
| Slave CPU | 94 | Connector 2 of RACE/PRO (e-throttle, EGT) dead | information-error_codes-94 |
| Table CRC, hard fault, watchdog | 95, 97, 98 | Code; reorganise memory (95) | information-error_codes-95 |
| Broken wideband (lean) | 112 | Lambda control off | settings-inputs-lambda_sensor |
| Hardware key missing (GEN2, 1.160+) | 114 | Update blocked until verified | information-error_codes-114 |
| Tune locked to other ECU | 115 | Constant 100% cut | information-error_codes-115 |
| Analog input error | 121-175 | Fail-safe value and/or code | information-error_codes-121 |
| DCT clutch slip | 211 | Engine cut, on by default | information-error_codes-211 |
| Warning channel n | 221-237 | Code (cut if configured) | information-error_codes-221 |

Reading the code live: MTune shows Last error code [71] as text (1.157); the log holds the number
[help: software_releases-1_157].

## 12. Contradictions in the help

- **Code 46.** The index lists "46 - Protection: N2O"; the page for 46 says low oil pressure cut, and that old
  versions used it for nitrous [help: information-error_codes, information-error_codes-46].
- **Ethanol sensor error.** The page for 28 says the ECU keeps the last ethanol percent and uses E85 stoich
  9.7; release 1.124 says ethanol is set to 0.0% and E85 AFR is used. Newer release text wins, but test it
  [help: information-error_codes-28, software_releases-1_124].
- **Warning system codes.** 101-116 on one page, 221-237 on the other. Firmware sets 221-237; the lookup in the
  definitions file also has 221-237 [help: information-error_codes-101, information-error_codes-221].
- **Code 12 page** calls the CLT fault a "throttle sensor" [help: information-error_codes-12]. A typo.
- **Throttle limiter.** The list of options names "on warning system level 1" twice, probably level 2 for the second
  [help: settings-ethrottle-throttle_targets].
- **Options in the tune.** `IATSensor Failsafe` has 0, 1 and 2 in maps; the definitions file allows 0-1
  [maps: IATSensor Failsafe].
- **Lean cut output.** The screenshot caption says fuel and ignition cut; the screenshot shows ignition cut reason
  None [help: mtune-engine_cut_and_retard_reasons]. **Smoothest rev limit type**: fuel (help page) or fuel +
  ignition (tooltip) [help: settings-limits-rev_limit][mtune: helpDef.eng.xml].
- **Version.** The help describes 1.162.1; 148 of the 166 maps were saved with 1.157. Newer settings are missing
  from them (`DBW Position Error Threshold` is in 6 maps) [maps: Softwareversion].

## Flaws to look for

1. Rev limit control range under 200 rpm (29 base maps do it), or an ignition-type limiter with no retard set
   (16 of the 28 ignition-type base maps).
2. Boost cut off on a turbo map (all 39 base maps with it off are NA), or a level far above the boost target.
3. Lean cut off, soft time longer than full time, or TPS minimum high enough to skip part throttle.
4. Fixed lean threshold far above the lambda target at boost; or table mode with deviation 0.
5. EGT cut enabled with a sensor that is not on an on-board channel.
6. Oil cut off on an engine with a pressure sensor; or table values that are never reached at low RPM.
7. Warning system with cut channels that are not also globally enabled, or cut above RPM higher than the
   engine's dangerous range.
8. IAT/CLT fail-safe disabled, or a fail-safe value that makes a warning stay quiet.
9. `DBW Disable TPSFPS Errors` on.
10. Over-voltage cut off, nitrous without the rev and cut safeties, nitrous EGT and lambda protection off.
11. No hard RPM lock where the customer can edit the tune.
12. Protections copied from a base map for a different engine: boost 200 kPa, lean 0.90, EGT 1000 deg C.
13. Reason channels [584], [585], [590] missing from the log set.

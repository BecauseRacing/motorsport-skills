# Link G4X and G5: converter lockup, line pressure, overrun clutch

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Torque converter lockup
- 2. Line pressure
- 3. Overrun clutch and accumulator
- 4. Runtime values to log
- 5. Flaws to look for
- 6. Contradictions in the help
- 7. Not documented

Part of `Automatic Control`. Gear decision, shift tables, shift timing, manual and dyno mode:
[transmission.md](transmission.md). Factory solenoid types and duty values:
[transmission-modes.md](transmission-modes.md), [transmission-modes-2.md](transmission-modes-2.md). All groups here
are visible only while the automatic control `Mode` is not `Off` [help: autocontrol_torqueconvlockup,
autocontrol_linepressure].

## 1. Torque converter lockup

`Mode`: `OFF`, `Switched`, `PWM`, `GM PWM and Switched TCC` [help: autocontrol_torqueconvlockup]. `Output` is the
switched solenoid, `PWM Output` with `Frequency` the PWM solenoid [help: autocontrol_torqueconvlockup].

Conditions. All must be met for the whole `Validation Time` before locking starts
[help: autocontrol_torqueconvlockup].

| Condition | Blocks locking | Unlocks when locked | Bypassed by Force Enable or Dyno Mode |
| --- | --- | --- | --- |
| Automatic Control Status is `Waiting` | yes | yes, by shift delay, without ramp | no |
| `Gear` is a forward gear 1 to 8 | yes | yes | no |
| `Force Disable` input inactive | yes | yes | no, it beats `Force Enable` |
| `Gear` at or above `Min Gear` | yes | yes | yes |
| `Transmission Temperature` at or above `Min Transmission Temperature` | yes | **no** | yes |
| Speed at or above `Min Speed` (row 0 when not locked, row 1 when locked, X = gear) | yes | yes | yes |
| Pedal at or above `APS/TPS Low Lockout` | yes | **no** | yes |
| Pedal at or below `APS/TPS High Lockout` | yes | yes | yes |
| `Load Parameter` at or below `Max Load When Unlocked` (X = gear) | yes | no, see next row | yes |
| `Load Parameter` at or below `Max Load When Locked` (X = gear) | no | yes | yes |
| Clutch/TC Slip at or below `Max Slip` | yes | yes | yes |

- Pedal value: `APS (Main)` if its source is not `None`, else `TPS (Main)` [help: autocontrol_torqueconvlockup].
- X axis of the two pedal lockout tables is the active shift table: 1, 2, 3; blend of cells 1 and 2 when
  interpolating; cell `0` for `Manual Control` [help: autocontrol_torqueconvlockup]. A cell 0 left at 0 in the high
  lockout table keeps the converter open in manual mode.
- Hysteresis is made by the tables: row 1 of the speed table lower than row 0; `Max Load When Locked` at or above
  `Max Load When Unlocked` [help: autocontrol_torqueconvlockup].
- `Validation Time` includes the shifting lockout, so it runs after the `Re-Activation Timeout`
  [help: autocontrol_torqueconvlockup, autocontrol_settings].

Sequences [help: autocontrol_torqueconvlockup].

| Mode | Locking | Unlocking |
| --- | --- | --- |
| `Switched` | output on | output off |
| `PWM` | jump to `Start Locking DC%`, ramp to `Hold DC%` over `Locking Ramp Duration`, `Hold DC%` for `Hold Duration`, jump to `Locked DC%` | jump to `Hold DC%`, ramp to `Unlocked DC%` over `Unlocking Duration` |
| `GM PWM and Switched TCC` | switched solenoid on; PWM 0% for `Off Duration`; then as PWM | jump to `Hold DC%`, ramp to 0% over `Unlocking Duration`, 0% for `Off Duration`, switched solenoid off, PWM back to `Unlocked DC%` |

[img: hmfile_hash_2903c0e9.png] [img: hmfile_hash_17f745f2.png]. In the GM mode the PWM solenoid is at 0% while the
minimum speed is not met and at `Unlocked DC%` while waiting for the other conditions
[img: hmfile_hash_17f745f2.png].

- A lockout during `Locking` unlocks at once. If a lockout disappears during `Unlocking`, the ECU goes back to
  `Locking` from the point it had reached [help: autocontrol_torqueconvlockup].
- A shift unlocks instantly and ignores `Unlocking Duration` [help: autocontrol_torqueconvlockup].
- `Torque Converter Shift Delay` table (rows `-1` down, `1` up; column = gear before the shift; column 0 unused):
  positive = unlock now and delay the shift by this time; negative = shift now and unlock this time after the shift
  start. Applies only if the status is `Locked`, `Locking` or `Unlocking`; not for shifts to or from P, R, N
  [help: autocontrol_torqueconvlockup].

## 2. Line pressure

**More duty = more bleed = less pressure.** The closed loop always assumes this. The output's Active State can
invert the drive, but the PID sense does not change [help: autocontrol_linepressure]. A failed or disconnected
solenoid thus gives full pressure [assumed: bleed happens when the solenoid is powered].

- `Mode`: `OFF`, `Open Loop` (tables only), `Closed Loop` (needs a pressure sensor; feed-forward tables plus PID)
  [help: autocontrol_linepressure]. The sensor input (`Source`, `Calibration`, `Error Value`) works in every mode,
  also with automatic control off [help: autocontrol_linepressure].
- Duty = `Line Pressure DC Table` or `Line Pressure Shifting DC Table`, plus
  `Line Pressure Temperature Offset Table` (added), plus PID in closed loop, limited by `Min DC Clamp` and
  `Max DC Clamp` [help: autocontrol_linepressure].
- `Line Pressure Target Table` and `Line Pressure Shifting Target Table` for closed loop
  [help: autocontrol_linepressure].
- The normal tables act in `Waiting` and `Re-Activation Timeout`, the shifting tables in `Shifting`
  [help: autocontrol_linepressure, autocontrol_shifting].
- Pressure too low lets clutches and bands slip; higher pressure makes firmer shifts
  [help: autocontrol_linepressure].
- Subaru 4EAT: with no bleed at all the overrun clutch does not work. Set `Min DC Clamp` above zero
  [help: autocontrol_linepressure, autocontrol_overrunclutch].
- Whether the target is gauge or absolute depends on the sensor calibration; the help does not say.

## 3. Overrun clutch and accumulator

- Overrun clutch: engine braking on closed throttle. Lockup stops the engine from turning faster than the shaft; the
  overrun clutch stops it from turning slower [help: autocontrol_overrunclutch].
- Settings: `Output`; `Max APS/TPS` (Jatco and Toyota modes only); `Mode` `Normal` or `Extra Engine Braking` (Jatco
  mode only, always acts as in manual mode) [help: autocontrol_overrunclutch]. When the output is active in which
  gear differs per mode: see the mode sections in the two transmission-modes files.
- `Active` is probably not "engine braking on" in every mode [assumed]: see the Jatco table in
  [transmission-modes.md](transmission-modes.md).
- 4L60E: this output drives the 3-2 solenoid. 4L80E: no function, settings hidden [help: autocontrol_overrunclutch].
- Accumulator: `Output`, `Frequency`, `Standby Duty` when not shifting (about 15% typical for the JZS161 A340E),
  `Accumulator Table` during `Shifting`. More bleed = softer shift [help: autocontrol_accumulator].
- `Transmission Temperature` is a plain input (source, calibration); it works with the mode `Off`. The only named
  user is `Min Transmission Temperature` of the lockup [help: autocontrol_transtemp]. The line pressure temperature
  offset table exists for oil viscosity [help: autocontrol_linepressure]; set its axis to this value
  [assumed: the help does not name the axis].

## 4. Runtime values to log

`Torque Converter Status`, `Torque Converter Lockout`, `Clutch/TC Slip`, `Automatic Control Status`, `Gear`,
`Active Shift Table`, the speed source, `APS (Main)` or `TPS (Main)`, the selected `Load Parameter`,
`Line Pressure`, `Line Pressure Target`, `Transmission Temperature`, Engine Speed, and the duty of the solenoid
outputs [help: chassis_and_body_runtimes]. States and `DataId` numbers: [transmission.md](transmission.md) sections
10 and 11.

`Torque Converter Lockout` shows one state at a time; the help gives no order of priority. Clear one lockout and the
next one may appear. `Shifting Lockout` in every shift is normal.

| Seen | Read as |
| --- | --- |
| Slip rises under load with the converter `Locked` | lockup clutch or gear clutch slips; compare line pressure with its target |
| `Locked` and `Unlocking` alternate | row 0 and row 1 of the speed table equal, or load limits without gap, or slip near `Max Slip` |
| Never leaves `Validation Time` | a lockout flickers and restarts the time |
| `Line Pressure` below target, duty at `Min DC Clamp` | pump, valve body or leak limit, or the clamp is too high |
| `Line Pressure` above target, duty at `Max DC Clamp` | bleed capacity used up, clamp too low, or solenoid not driven |
| Lockup felt as a bump | `Hold DC%` far from `Locked DC%` with a short `Hold Duration`, or ramp too short |

These readings follow from the rules above [assumed: no log of this function was available].

## 5. Flaws to look for

- Line pressure table drawn as "more is more pressure" (section 2).
- `Min DC Clamp` 0% on a 4EAT with a missing overrun function (section 2).
- Closed loop line pressure with an implausible sensor: the loop pushes duty to a clamp. With a sensor reading too
  high, duty goes to maximum and pressure falls (section 2).
- `Min Transmission Temperature` or the pedal low lockout expected to unlock a locked converter: they do not
  (section 1).
- Row 1 of the minimum speed table at or above row 0, or `Max Load When Locked` below `Max Load When Unlocked`: the
  converter locks and unlocks in a loop (section 1).
- Cell `0` of `APS/TPS High Lockout` at 0 with manual mode in use: no lockup in manual (section 1).
- `Max Slip` below the normal open converter slip at cruise: the condition also applies before locking, so the
  converter can never lock (section 1).
- `Max Slip` tuned with wrong gear ratios: the slip value has an offset that differs per gear (section 1).
- `PWM` mode with an output that cannot PWM: Aux 5 to 8 do not PWM as high side outputs
  [help: autotrans_bd-bg_legacy_na].
- `Min Speed` so low that the engine is pulled below its clean torque range after locking. Engine speed after lock =
  speed x gear ratio, times the normalise ratio for a speed source ([transmission.md](transmission.md) section 4).
- `Accumulator Table` raised to make shifts firmer: more duty bleeds more and softens them (section 3).

## 6. Contradictions in the help

- **Line pressure tables:** the runtime list on the line pressure page says the shifting tables are used in
  `Waiting`. The table descriptions on the same page and the shifting page say `Shifting`
  [help: autocontrol_linepressure, autocontrol_shifting]. Take `Shifting`.
- **Lockup ramps:** the text for `Locking Ramp Duration` says the ramp ends at `Locked DC%`, as does the label in
  the `PWM` diagram, and the text for `Unlocking Duration` repeats the locking ramp. The summary, the drawn lines of
  both diagrams and the GM diagram label show a locking ramp that ends at `Hold DC%` and an unlocking ramp that
  starts there [help: autocontrol_torqueconvlockup] [img: hmfile_hash_2903c0e9.png]
  [img: hmfile_hash_17f745f2.png]. Section 1 follows the drawn lines.
- **`High Load Lockout`:** the runtime page applies `Max Load When Unlocked` to a locked converter and
  `Max Load When Locked` to an unlocked one [help: chassis_and_body_runtimes]. The settings page says the opposite,
  as the names suggest [help: autocontrol_torqueconvlockup]. The runtime page also compares the
  `APS/TPS High Lockout` state with the Low Lockout setting; the settings page uses the High setting.

## 7. Not documented

- Whether `Force Enable` also skips `Validation Time`.
- Unit of `Line Pressure Target` and the sense of the `Error Value` on a sensor fault (does the closed loop keep
  running on the error value?). Test: unplug the sensor and watch the duty.
- PID gain scaling and the control rate of the line pressure loop.
- Which duty the accumulator and line pressure outputs have between ignition on and engine start; only "not
  operated".
- Default values; send screenshots of the groups `Torque Converter Lockup` and `Line Pressure`.

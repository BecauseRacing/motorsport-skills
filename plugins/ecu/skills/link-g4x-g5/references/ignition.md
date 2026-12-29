# Link G4X and G5: ignition angle, corrections and setup

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents

- 1. How the angle is built
- 2. What overwrites the angle
- 3. Ignition Table
- 4. ECT and IAT trims
- 5. 4D and 5D tables
- 6. Dual Ign Table
- 7. Individual cylinder trim
- 8. Transient Ign Retard
- 9. Trailing Split Table (rotary)
- 10. Ignition Setup settings
- 11. Dwell
- 12. Setting Ignition Delay
- 13. Firmware changes that matter
- 14. Runtime values to log
- 15. Flaws to look for
- 16. Not documented

Ignition modes, drive wiring, reallocation and engine configuration: [ignition-2.md](ignition-2.md).
Base timing and trigger offset: [trigger.md](trigger.md). Knock retard: [knock.md](knock.md).

## 1. How the angle is built

All angles are crankshaft degrees BTDC: larger number = more advance, negative = after TDC
[help: ignitiontable, ignition_runtimes]. Trims are added, so a negative trim retards
[help: 4dignitiontable, ignition_ect_trim].

`Ignition Angle` is normally the Ignition Table value plus all ignition trims
[help: ignition_runtimes]. Per cylinder, two more trims are applied on top and are **not** in
`Ignition Angle`: [help: ignition_runtimes]

    fired angle of cylinder n = Ignition Angle + ITrim Cylinder n + knock trim of its allocation

`Knock I-Trim Cyl X` is numbered by **allocation**, not by cylinder [help: knock_control_runtimes]: with shared
knock tables, look up `Cylinder n Allocation` first ([knock.md](knock.md) section 11).

So a log that shows a clean `Ignition Angle` does not prove what each cylinder received. Add the
`ITrim Cylinder` and `Knock I-Trim Cyl` values before you compare with a target.

| Contribution | Source | Runtime name in the help | Sign and notes |
| --- | --- | --- | --- |
| Base | Ignition Table 1 and / or 2 | `Ignition Table 1 & 2` | degrees BTDC [help: ignition_runtimes] |
| 4D, 5D | overlay tables | `4D & 5D Ignition Trim` | added [help: 4dignitiontable] |
| Dual table as overlay | Ignition Table 2 | `Ignition Table 2` | added, same behaviour as 4D/5D [help: dualigntables] |
| Coolant | ECT Ign Trim Table | `ECT Ignition Trim` | positive advances [help: ignition_runtimes] |
| Air | IAT Ign Trim Table | `IAT Ignition Trim` | positive advances [help: ignition_runtimes] |
| Transient | Transient Ign Retard Table | `Transient Ignition Trim` | negative [help: transientignitionretard] |
| Limits and Torque Management | limit settings | `Limit Ignition Trim` | see the rule below [help: ignition_runtimes] |
| Launch | launch settings | `Launch Ignition Trim` | see the rule below [help: ignition_runtimes] |
| Gear shift | shift tables | `Gear Shift Ignition Trim` | offset, -5 retards 5 deg [help: gear_shift_control_settings] |
| Anti-lag | AL retard table | `Anti-lag Ign Trim` | negative = retarded **by** that amount [help: antilagruntimes] |
| Overrun | overrun fuel cut | `Overrun Ignition Trim` | a retard; ramps in and out [help: ignition_runtimes, overrun_fuel_cut_settings] |
| Nitrous | stage tables | `Nitrous Ignition Trim` | sum of all active stages [help: nitrouscontrol_runtimes] |
| Power Management | speed error and open loop tables | `Power Management Ign Trim` | can advance as well as retard [help: powermanagementrt, powermanagement] |
| Cylinder trim | individual trim | `ITrim Cylinder #1-12` | not in `Ignition Angle` [help: ignition_runtimes] |
| Knock | knock control | `Knock I-Trim Cyl X` | not in `Ignition Angle` [help: ignition_runtimes] |

Rules between trims:

- `Limit Ignition Trim` and `Launch Ignition Trim` do not add up: only "the greater" of the two is
  applied [help: ignition_runtimes]. "Greater" is read as the larger retard [assumed]. The help does not say if
  it compares magnitude, and retards are negative numbers, so a numeric comparison would pick the **smaller**
  retard. A log with both active settles it: `Ignition Angle` minus table value and other trims.
- `Torque Reduction Ignition Trim` is fed into `Limit Ignition Trim`; do not add both
  [help: torque_management_runtimes].
- `Estimated Torque` uses `Limit Ignition Trim` [help: torque_management_runtimes]. The page names no
  other trim there, so retard from other sources is not seen by the estimate [assumed].
- `Maximum Advance` clips `Ignition Angle`; for cylinder and knock trims the help leaves it open: section 10.

Consistency check on a log line: `Ignition Angle` minus the active table value should equal the sum
of the logged trims. A remainder means a contribution that was not logged, an overwrite from
section 2, or the `Maximum Advance` clip [assumed]. In the sample export, with all trims 0, the angle equals
`Ignition Table1` in every row with a non-zero angle; at 0 RPM the angle reads 0 while the table value stays
[web: sample-pc-log-csv]. Leave stopped-engine rows out of the check.

## 2. What overwrites the angle

These set the angle instead of trimming it, so the table and the trims inside `Ignition Angle` are ignored while
they act. Individual cylinder trim and knock trim **still apply** on top of an absolute angle
[help: ignition]; whether also in the Set Base Timing window is not stated:

| Function | Condition | Result |
| --- | --- | --- |
| Idle Ignition Control | control active | the angle is set to `Idle Ignition Angle`, overwriting the calculated angle [help: ignition_runtimes] |
| Launch | launch retard mode `Degrees Absolute` | the angle is set to `Launch Ignition Trim`; no decay on leaving launch [help: ignition_runtimes, launch_adjustments] |
| Anti-lag | retard mode `Degrees Absolute`, value not 0 | the angle is set to that value; a table value of 0 means normal timing, not TDC [help: antilagruntimes, antilagretardtable] |
| Set Base Timing window | while the window is open | timing is locked to `Lock Ignition Timing To` [help: trigger_calibration_full] |

Anti-lag and cyclic idle override idle ignition, whose status then shows `Inactive`
[help: isc_runtimes]. No other ranking is given. Details: [idle.md](idle.md),
[motorsport.md](motorsport.md), [trigger.md](trigger.md).

Idle ignition starts from `Ignition Idle Target`, works between `Ignition Min Clamp` and
`Ignition Max Clamp`, and uses the same lockouts as the idle speed control
[help: idle_ignition_control]. `Ignition Idle Status` is `Active` while it controls, `Min Ignition` or
`Max Ignition` at a clamp [help: isc_runtimes]. So changes to idle cells of the Ignition Table show no effect
in these states, but they do set the angle outside the idle lockouts.

## 3. Ignition Table

`Ignition > Ignition Table`. X axis engine speed, Y axis load; the number is degrees BTDC, negative
means after TDC. At most **22** speed columns and **20** load rows; axes are changed with the X key or
right click > `Axis Setup` [help: ignitiontable]. Axis rules and interpolation: [tables.md](tables.md).

The values are the timing before every trim. When you compare with a dyno or timing-light value,
subtract the trims that were active [assumed].

## 4. ECT and IAT trims

`Ignition > Ignition Corrections > ECT Ign Trim` and `> IAT Ign Trim`. Both work the same:
[help: ignition_ect_trim, ignition_iat_trim]

| Setting | Options | Effect |
| --- | --- | --- |
| `ECT Trim Mode`, `IAT Trim Mode` | `OFF`, `2D Table`, `3D Table` | with `3D Table` both axes are free, so the table need not depend on ECT or IAT at all |
| table | degrees added; negative removes advance | one row in 2D |

- A "3D" ECT or IAT trim may be used for something else. Ask for its axes before you interpret
  `ECT Ignition Trim` as a temperature effect.
- The help's example for both trims is negative values above about 100 deg C
  [help: ignition_ect_trim, ignition_iat_trim]. For IAT that is copied from the ECT page and is no
  guide to where air temperature retard should start.

## 5. 4D and 5D tables

`Ignition > Ignition Corrections > 4D/5D Ign Table`: [help: 4dignitiontable]

- `4D/5D Ign Mode`: `ON` or `OFF`, for each of the two tables.
- `Table Activation`: input or output that must be active; `Always ON` for permanent use. Only
  visible with the mode `ON`. Any switching output works, for example a nitrous solenoid.
- Values are degrees BTDC **added** to the main table: 25 in the main table and -5 in 4D gives 20.
- X and Y axes are free. Vendor use case: throttle position on the load axis where the main table uses
  MAP, for multi-throttle turbo engines.

## 6. Dual Ign Table

`Ignition > Ignition Corrections > Dual Ign Table`, setting `Dual Table Mode` [help: dualigntables]:

| Mode | What the ECU does | `Table Activation` |
| --- | --- | --- |
| `OFF` | table not used | - |
| `Dual Table` | uses Ignition Table 2 **instead of** table 1 while the activation is true | visible |
| `Overlay Table` | adds Ignition Table 2 like a 4D/5D table; it is larger than those | visible |
| `Interpolate Between` | blends both with the `Ignition Table Ratio Table`: 0.0 = table 1 only, 50.0 = half each, 100.0 = table 2 only | not visible |

- The ratio table is 2D with a free axis; common are % Ethanol, `Multi Fuel Blend Ratio` or an
  `An Volt` channel [help: dualigntables]. The multi fuel guide suggests an axis other than the fuel
  blend, such as ethanol %, when timing should not track the fuel blend
  [help: multi_fuel_setup_guide].
- The runtime statuses `Ignition Table 1` and `Ignition Table 2` show `OFF` or `Active`; in
  `Interpolate Between` both show active [help: ignition_runtimes].
- The numbers in table 2 mean total timing in `Dual Table` and `Interpolate Between`, but trim in
  `Overlay Table`. Switching to `Overlay Table` with a full timing map in table 2 roughly doubles
  the advance, up to `Maximum Advance` [assumed from the modes above].
- Blend arithmetic: 24 deg in table 1, 32 deg in table 2, ratio 25.0 gives 26 deg [assumed].

## 7. Individual cylinder trim

`Ignition > Individual Cyl Ign Trim`, setting `Indiv Ignition Mode`:
[help: individual_cylinder_ignition_trim]

| Mode | Effect |
| --- | --- |
| `OFF` | all cylinders the same |
| `Single` | one constant per cylinder in the `Individual Cylinder Ignition Trim Table`, whole operating range |
| `Table` | each cylinder points to a 3D table with `Cyl X Allocation`; up to 12 tables |
| `Table Disabled` | no trim, tables stay allocated and visible |

- Positive advances, negative retards, 0 no change.
- Tables can be shared, for example `Cyl3 Allocation` = `Cyl2 ITrim Table`. The table number is then
  not the cylinder number: read the allocation first. A cylinder without a table gets no trim.
- It works in every ignition mode, also distributor and wasted spark, if the triggers give full sync
  [help: individual_cylinder_ignition_trim]. Without full sync the values "could be half an engine
  cycle out", so the trim can land on the cylinder 360 deg away [help: ignition_runtimes].

## 8. Transient Ign Retard

Retards on a fast change of throttle or MAP, against knock on sudden load. `Mode`: `OFF`, `ON` or
`Disabled` (table kept, nothing applied) [help: transientignitionretard].

| Setting | Meaning |
| --- | --- |
| Transient Ign Retard Table | negative numbers retard; one axis should be `TPS Delta` or `MAP Delta` |
| `Hold Time` | engine cycles for which the full retard is held |
| `Decay Rate` | degrees restored **per engine cycle** after the hold |

Example: -12 deg, hold 5, decay 1 gives the full 12 deg at once, 5 cycles of hold, then 12 cycles of
decay: 17 cycles in total [help: transientignitionretard]. In time on a four-stroke, one cycle is
120 / RPM seconds, so 17 cycles are 0.68 s at 3000 rpm and 0.29 s at 7000 rpm: the same settings act
longer at low speed.

`TPS Delta Max` and `Transient Ignition Trim` are the values for setting it up
[help: transientignitionretard, ignition_runtimes].

## 9. Trailing Split Table (rotary)

Visible only with `Engine Type` = `Rotary` [help: trailing_split].

- The main table sets the **leading** spark. The split is the offset of the trailing spark in
  eccentric shaft degrees: **negative = trailing after leading**, positive = trailing first.
- Main 20, split -6: trailing at 14 deg BTDC. Main 17, split +4: trailing at 21 deg BTDC
  [help: trailing_split].
- `Trailing Split` is the runtime [help: ignition_runtimes]. During rotary trigger calibration the table is
  overwritten with -20; make sure it was put back: [trigger.md](trigger.md).

## 10. Ignition Setup settings

`Ignition > Ignition Setup`: [help: ignitionsetup]

| Setting | What it does |
| --- | --- |
| `Ignition Mode` | coil arrangement, see [ignition-2.md](ignition-2.md) |
| `Spark Edge` | `Falling`: coil charges while the output is high and fires when it falls. `Rising`: charges while low, fires when it rises (some Honda, Ford, MSD) |
| `Ignition Delay` | compensates circuit delay, microseconds, see section 12 |
| `Minimum Spark Duration` | shortest time the coil is left to fire before dwell may start again; typically 0.5 to 1.0 ms |
| `Maximum Advance` | upper limit for the total angle |
| `Ignition Test` | pulses one channel at 10 Hz with 5 ms dwell, only at 0 RPM |
| `Ignition Drive Reallocation` | moves channels to other drives, see [ignition-2.md](ignition-2.md) |

- **`Spark Edge`** is about the output and has nothing to do with the trigger edges
  [help: ignitionsetup]. The wiring page calls the same choice "Dwell Edge", named after the edge that **starts**
  the charge, so the word is the opposite: `Spark Edge` `Falling` = Dwell Edge Rising, `Rising` = Dwell Edge
  Falling [help: igniter_requirements, bmws54, hondab16]. The setup page has only `Spark Edge`. If a tuner reports
  "dwell edge", convert before you judge it.
  With the wrong edge the coil is charged for most of the cycle and fires at the start of the
  intended dwell, so the spark comes early by the dwell time [assumed].
- **`Maximum Advance`** only clips the angle and cuts nothing. It protects against trims adding up
  or a typing error in a cell [help: ignitionsetup]. The status `Max Ignition` shows that the clip is
  active, and `Ignition Angle` then equals `Maximum Advance` [help: ignition_runtimes]. Open point: the setup
  page speaks of the most advance that will ever reach the engine, but the status is tied to `Ignition Angle`,
  which excludes cylinder and knock trims. Do not count on the clip to stop a positive cylinder trim.
- **`Minimum Spark Duration`** shortens dwell at high rpm in distributor systems, where the time
  between sparks is too short for full dwell [help: ignitionsetup]. Time between sparks of a four-stroke
  distributor: 120000 / (RPM x cylinders) ms. For 8 cylinders at 7000 rpm that is 2.14 ms; with
  1.0 ms spark duration 1.14 ms is left for dwell.
- **`Ignition Test`** pulses the *channel*, so with reallocation on, the tested pin is the one from
  the reallocation table [help: ignitionsetup]. Since G4X 6.30.2 and G5 7.7.2 all test modes are forced
  off at power up [help: ecu_firmware_version_information].

## 11. Dwell

The help has **no page for the dwell table**. Link's knowledge base gives the place, `Ignition > Dwell Control Table`
[web: kb-configuring-a-tune]. What the help does say:

- The runtime `Dwell Time` is the **measured** coil dwell in ms,
  not the table value [help: ignition_runtimes]. A difference between both points to the
  `Minimum Spark Duration` limit or a lack of time between sparks [assumed].
- In the sample export the value holds its last reading at 0 RPM. With the engine turning it is mostly 4.2 to
  5.1 ms, but about one row in ten reads 10 to 17 ms, up to 1370 rpm [web: sample-pc-log-csv]. So single high
  readings at low speed are no proof of a wrong dwell table [assumed].
- Dwell is compensated for supply voltage: the coil supply and the ECU supply must come from the same
  source or the compensation is wrong [help: power_supplies]. A battery voltage axis on the table is
  therefore likely, with engine speed as a possible second axis [assumed: ask the tuner for the axes].
- The required dwell depends on the inductance of the coil; more dwell does not always give more
  energy. Primary resistance should typically be 0.4 to 1.0 ohm [help: coil_requirements].
- PCLink's default display for `Dwell Time` runs 0 to 8 ms, with warning at 7 and error at 7.5 ms
  [pclink: DefaultParameterConfig.rtcr]. These are display colours, not coil limits.
- `Ignition Test` uses 5 ms at 10 Hz no matter what the coil needs [help: ignitionsetup].

Dwell values for some Ford and Subaru coils are in [wiring-outputs-2.md](wiring-outputs-2.md).
Ask for the coil data (charge time against voltage), the dwell table with its axes, and a log of
`Dwell Time` with `Batt Voltage` before you suggest a dwell change.

## 12. Setting Ignition Delay

Each stage between trigger input and coil adds a delay of 20 to 200 microseconds. Together they show as a
small retard, usually a few degrees, that grows with rpm [help: ignitionsetup].

Error in crank degrees = delay (us) x RPM x 0.000006. 60 us is 0.36 deg at 1000 rpm and 2.9 deg at
8000 rpm.

1. Open `Set Base Timing` (`Triggers > Calibrate`), set the delay to 0, press Enter
   [help: ignitionsetup].
2. Raise engine speed with a timing light on the mark; if the mark moves to retard, raise the delay and
   repeat until it stays put over the whole range [help: ignitionsetup]. Click `Done` and store; `Cancel`
   restores the old values [help: trigger_calibration_full].
3. Most systems end at **40 to 80 us** [help: ignitionsetup, trigger_calibration_full]. Some engine
   pages of the help name higher values: 100 to 115 us for Subaru engines, 115 us for the BMW M50 TU and the
   1UZ-FE VVT (there "must check") [help: subaruv10, subaruez30, subaruv7-9, bmw_m50tub25, toyota1uzfe_vvt].

- The timing light has its own delay [help: ignitionsetup]. A digital light with an advance knob can
  add its own error.
- The delay is not a tool for mechanical shift such as belt stretch [help: ignitionsetup]. A mark that
  moves by several degrees, or that advances, points to the trigger: [trigger.md](trigger.md).
- Set the trigger offset first at low speed and check it again after the delay. Both are in the same
  window.

## 13. Firmware changes that matter

All from [help: ecu_firmware_version_information]:

| Firmware | Change |
| --- | --- |
| G4X 6.16.15 | idle ignition to table transition smoothed |
| G4X 6.16.15 | without an idle actuator, idle ignition uses the `Ignition Idle Target` during engine start |
| G4X 6.16.27 | outputs go high during stall if `Spark Edge` is `Rising` |
| G4X 6.19.37 | gear shift trim was applied **twice** before this version; so a tune from older firmware shifts with half the retard after the update [assumed]. Handling of trims with several limits improved |
| G4X 6.19.60 | larger maximum for the overrun retard |
| G4X 6.20.15 | on an update to this or a newer version from an older one, the **trigger offset must be checked** with a timing light |
| G4X 6.22.8 | idle ignition obeys the engine speed lockout in the startup and startup decay idle states |
| G4X 6.24.370, G5 7.1.370 | injection and ignition drive reallocation added; 2D idle ignition target table added |
| G4X 6.30.2, G5 7.7.2 | ignition test modes forced off at power up |

## 14. Runtime values to log

Names differ between the help, the parameter list and exports. The CSV column shows the names in one
public G4X sample export [web: sample-pc-log-csv]; check against the tuner's file.

| Help name | Name in [pclink: DefaultParameterConfig.rtcr] | CSV export |
| --- | --- | --- |
| `Ignition Angle` | `Ign Angle` | `Ignition Angle` |
| `Ignition Table 1 & 2` | `Ign Table1`, `Ign Table2` | `Ignition Table1`, `Ignition Table2` (each twice: value and status) |
| `Dwell Time` | `Dwell Time` | `Dwell Time` |
| `4D & 5D Ignition Trim` | `4D Ign Trim`, `5D Ign Trim` | `4D Ignition Trim`, `5D Ignition Trim` |
| `ECT Ignition Trim`, `IAT Ignition Trim` | `ECT Ign Trim`, `IAT Ign Trim` | as the help |
| `Transient Ignition Trim` | `Transient Ign Trim` | as the help |
| `Limit Ignition Trim`, `Launch Ignition Trim` | `Limit Ign Trim`, `Launch Ign Trim` | as the help |
| `Torque Reduction Ignition Trim` | `Torque Reduction Ign Trim` | as the help |
| `Anti-lag Ign Trim` | `Anti-Lag Ign Trim` | `Anti-Lag Ignition Trim` |
| `Gear Shift Ignition Trim` | `Gear Cut Ign Trim` | as the help |
| `Overrun Ignition Trim` | `Overrun Ign Trim` | as the help |
| `Idle Ignition Angle` | `Idle Ign Angle` | as the help |
| `ITrim Cylinder #1-12` | `ITrim Cyl #1 RTV` ... `#8 RTV`, `ITrim Cyl #9` ... `#12` | `ITrim Cylinder 1` to `8`, `ITrim Cylinder #9` to `#12` |
| `Max Ignition (Status)` | `Max Ignition` | `Max Ignition` |
| `Nitrous Ignition Trim` | `Nitrous Ignition Trim RTV` | not in the sample |
| `Power Management Ign Trim` | `Power Management Ignition Trim RTV` | as the help |
| `Trailing Split` | `Trailing Split` | `Trailing Split` |

Minimum set: `Engine Speed`, load, `Ignition Angle`, both table values, every trim that is switched on,
`Max Ignition`, the knock trims, `Dwell Time`, `Batt Voltage`, `% Ignition Cut`, `Trig1 Err Counter`.

## 15. Flaws to look for

- `Maximum Advance` set far above the highest planned timing: it no longer catches a wrong cell or
  stacked trims. Set below the table: `Max Ignition` shows active and the table has no effect there.
- `Dual Table Mode` changed between `Dual Table` and `Overlay Table` without a new table 2.
- ECT or IAT trim in `3D Table` mode with axes that repeat rpm and load: a second hidden timing map.
- The same cause counted twice, for example MAP in the main table and again in a 4D table with MAP as
  axis, or IAT retard plus an overlay with an IAT axis.
- Anti-lag in `Degrees Absolute` with 0 in cells where the tuner expected TDC: the ECU uses normal
  timing there.
- Timing cells "do not respond" at idle: Idle Ignition Control is active.
- Per-cylinder trims with a trigger setup that has no full sync.
- Transient table without a delta axis: it then acts as a permanent retard, or never.
- Positive numbers in the Transient table: they advance, because the table holds signed trim [assumed].
- `Ignition Delay` left at 0 or copied from another engine, with timing checked at one speed only.
- Compare of timing between two logs without the knock and cylinder trims.
- A distributor engine with a dwell table tuned for coil-per-cylinder time.

## 16. Not documented

- Axes and size of the dwell table. A screenshot of the dwell settings settles it.
- If `Maximum Advance` limits the fired angle after knock and cylinder trims. Test: set `Maximum Advance` a few
  degrees below the table value, add a positive trim on cylinder 1, compare with a timing light on cylinder 1.
- Any minimum angle limit (maximum total retard). The help names none, so stacked retards may go far
  after TDC.
- Precedence between launch absolute, anti-lag absolute and idle ignition with launch.
- Table value and size limits of the 4D, 5D and trim tables.

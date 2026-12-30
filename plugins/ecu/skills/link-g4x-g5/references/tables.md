# Link G4X and G5: tables, axes, units and settings views

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How the ECU reads a table
- 2. Off the end of a table
- 3. Table size and axis choice
- 4. Axis Setup and the interpolation prompt
- 5. Allocation: a function needs a free table
- 6. How tables combine
- 7. What a table view shows
- 8. Markers and colours
- 9. Editing functions
- 10. Quick Trim
- 11. Units
- 12. Settings view and searching settings
- 13. Runtime views and warnings
- 14. Shortcuts that matter for the work
- 15. How to write a table change for the tuner
- 16. Runtime values to log
- 17. Flaws to look for
- 18. Not documented

Export, import and the `.lte` file: [pclink.md](pclink.md). Quick Tune, Mixture Map and Quick Trim:
[lambda-2.md](lambda-2.md). Logging: [logging.md](logging.md). GP outputs and math: [outputs.md](outputs.md).

## 1. How the ECU reads a table

- Row and column labels are cell **centres**, not cell edges [help: using_tables]. At the exact centre the ECU uses
  the cell number; anywhere else it interpolates between the surrounding cells [help: using_tables, fuel_runtimes].
- Help example: half way between cells of 50.0 and 51.0 the fuel table value is 50.5 [help: fuel_runtimes]. A warm-up
  table with centres at -10 and 0 °C is interpolated at -6 °C [help: linear].
- With two axes four cells take part unless the point sits on a row or column [assumed: bilinear; the help describes
  linear interpolation "between the cells that the engine is operating between"].

Arithmetic for one point, with x between X0 and X1 and y between Y0 and Y1:

```text
fx = (x - X0) / (X1 - X0)      fy = (y - Y0) / (Y1 - Y0)
value = (1-fy) * ((1-fx)*C00 + fx*C01) + fy * ((1-fx)*C10 + fx*C11)
```

Use it to check a logged table output (such as the active fuel table value) against a table export [assumed]. A
mismatch means a different table is active, a different axis unit, or an un-exported edit.

Consequences:

- The cell nearest to the operating point, the **active cell**, has the most influence, not the only influence
  [help: using_tables]. Correcting one cell from one steady point moves the result only by that cell's share.
- A spike in one cell acts as a tent as wide as both neighbours, not as a step.
- A switched input on an axis (0 or 1) has nothing between its cells. A raw voltage from a rotary switch does: use a
  `GP Rotary Switch` input, which turns the voltage into an integer, as table axis [help: gp_rotary_switch].

## 2. Off the end of a table

| Object | Beyond the first or last centre |
| --- | --- |
| Calibration tables (`Cal Table`) | Held at the end value, linear between cells [help: calibration_tables] |
| `Linear Calibration` | **Extrapolated** beyond both set points [help: calibration_tables] |
| E-throttle target table | "Up to and including" the first column uses the first column's values [help: e-throttle_first_time] |
| All other tables | The help does not state a rule. Held at the edge value [assumed: by the two lines above] |

So a fuel table that ends at 180 kPa gives the same number at 220 kPa. The pressure of `Equation Load Source` still
enters the fuel equation separately, in every equation mode; see [fuel.md](fuel.md) before calling it lean. Check that the
logged peak load and RPM lie inside the axes of every table: fuel, ignition, lambda target, boost, dead time.

A linear calibration entered from two points near each other gives large errors far away, and a failed sensor can
report an extreme value instead of a held one. Error high and low limits are covered in [sensors.md](sensors.md).

## 3. Table size and axis choice

- Fuel table: at most **22 columns and 20 rows** [help: fueltable]. Ignition table: the same 22 and 20
  [help: ignitiontable].
- Fuel and ignition table 2 are larger than the 4D and 5D tables, so the help prefers table 2 for overlays
  [help: dualfueltables, dualigntables, 4dfueltable]. The help gives no numbers for the other tables.
- `Most tables can have their axis parameters and row/column centers adjusted` [help: table_axis_setup]. Some have
  fixed axes [help: using_tables, importing_and_exporting_tables], for example the crank enrichment table with 18
  cells in 10 °C steps [help: crankenrichment].
- Set an axis to `None` for a smaller table: X `None` = one column, Y `None` = one row, both = one cell
  [help: table_axis_setup].
- From 6.18.8 (PCLink 6.18.20) the axis list includes **every** runtime value and status
  [help: ecu_firmware_version_information]. A status is its number: read the numbers in
  [log-channels.md](log-channels.md).
- Centres do not need equal spacing; the Axis Setup window draws the relative spacing [help: table_axis_setup].
- For fuel the help wants RPM on X and, depending on the engine, MGP or TPS (Main) on Y. It says MAP is not
  recommended as fuel table load axis in any of its examples [help: fueltable]; details in [fuel.md](fuel.md).

**MGP against MAP axes.** MGP is manifold gauge pressure, so 0 is atmosphere; MAP is absolute. The help's own examples
use MGP rows from -100 to 150 kPa [img: axissetup01.png, hmfile_hash_97d3fc3a.png] and MAP rows from 0 to 240 kPa
[img: hmfile_hash_f7da9d8f.png]. Read the axis title on every screenshot: 100 on one is not 100 on the other. PCLink
before 7.6.6 handled a change between MAP and MGP differently with imperial pressure units than with metric ones
[help: pclink_version_information]. Check axis values that were changed in psi with an older version.

## 4. Axis Setup and the interpolation prompt

Open with `X` or right click, `Axis Setup` [help: table_axis_setup].

- `X Axis Parameter`, `Y Axis Parameter`; the plus and red cross buttons insert and delete a row or column;
  `Init Axis` fills typical values for the parameter [help: table_axis_setup] [img: axissetup01.png].
- Nothing reaches the table until it is applied. The page speaks of `Apply` and `Close`, then of `OK`; the window in
  the screenshot has only `Ok` and `Cancel` [help: table_axis_setup] [img: axissetup01.png].
- On OK, PCLink asks whether to interpolate the table values. Yes: the new rows and columns get values that keep the
  shape of the old table. `Cancel`: numbers stay where they are [help: table_axis_setup].
- **The trap.** After a change of centres without interpolation, the same numbers sit at other RPM or load points. The
  map is shifted although no cell shows as edited. After `Init Axis` this can be the whole axis.
- The reverse case is legal: when typing a whole new map, answer `Cancel` so that PCLink does not resample.
- Changing the axis **parameter** (MAP to MGP, TPS to MAP) cannot be repaired by interpolation, because the numbers of
  the axis change meaning. Expect to enter new centres and values [assumed: the help does not describe this case; the
  7.6.6 note above shows PCLink converts something for MAP and MGP].

## 5. Allocation: a function needs a free table

- Many functions take their tables from a shared pool. The ECU allocates a slot when the function is selected and
  frees it when it is deselected. `Table Allocation` in the settings menu only displays this; it cannot be edited.
  Look there for spare slots before enabling a function [help: table_allocation].
- `Table Allocation (Status)` shows a fault while allocating tables [help: ecu_status_runtimes].
- **`OFF` and `Disabled` are different.** Launch Control, Individual Cylinder Fuel and E-Throttle have a `Disabled`
  option whose purpose is to keep the settings and table values while the function does nothing [help: launchcontrol,
  individual_cylinder_fuel_correction, e-throttle_first_time]. Setting a function to OFF and back gives an empty or
  default table [assumed: by that purpose]. For an A/B test choose `Disabled` where it exists, or export the table
  first.
- GP Tables are the general pool. Users in the help include launch activation, nitrous trims and duty, individual
  cylinder trims and the 3D overrun fuel cut table [help: launchcontrol, nitrouscontrol,
  individual_cylinder_fuel_correction, overrun_fuel_cut_settings]. Atom, Monsoon and Storm can use all 45 GP Tables
  only from 6.18.10 [help: ecu_firmware_version_information].

## 6. How tables combine

| Table | Combination |
| --- | --- |
| 4D / 5D fuel | Percent of the base pulse width: 50 with -10 % is 45 [help: 4dfueltable] |
| 4D / 5D ignition | Degrees **added** to the main table: 25 with -5 is 20 ° BTDC [help: 4dignitiontable] |
| Table 2 as `Overlay Table` | Behaves like the 4D and 5D table of its kind [help: dualfueltables, dualigntables] |
| `Interpolate Between` | Blend of table 1 and 2 set by a ratio table: 0 % = table 1, 100 % = table 2 [help: dualfueltables, dualigntables, boost_control_settings] |
| Switched tables | One or the other; the runtime status of each table says which is active [help: fuel_runtimes] |

"Overlay" tables of other functions do not all add: read the page of the function. For anything that looks wrong at
one operating point, list every active table at that point first; a perfect main table does not help when a 4D trim is
active.

## 7. What a table view shows

| Item | Meaning [help: using_tables] |
| --- | --- |
| Cross hairs | Exact live operating point |
| Active cell | Cell closest to the cross hairs |
| Snake trail | Where the engine has just been: a fixed number of samples; its length is the PC logging `Samples` history [help: pc_logging] |
| Editing cell | The selected cell or block. `Space` jumps to the active cell, `F5` makes it follow |
| Logged value cross hairs | Position at the log cursor, if a log is open |

- The logged cross hairs are right only if the open tune is the one the log was made with, and if both axis parameters
  were logged [help: using_tables]. If the X or Y channel is missing the point cannot be trusted.
- For an agent the best screenshot is a table with the log cursor on the event: it shows the cell and its neighbours
  at once.
- In a table title, `- Active` marks an active table [img: hmfile_hash_97d3fc3a.png].
- Views: `K` switches between grid and graph. A 2D graph lets cells be dragged with the mouse; the graph has no snake
  trail [help: table_graphing].

## 8. Markers and colours

| Marker (default colour) | Meaning | Key | Priority |
| --- | --- | --- | --- |
| Runtime marker (red) | A place marked while running, for example a misfire. `B` also puts a marker in a running PC log | `B`, `N` | 1 (highest) |
| Tuned (green) | Finished. Quick Tune does not retune a cell marked as tuned | `Z` | 2 |
| Part tuned (orange) | Tuned but not final | `Y` | 3 |
| Changed (aqua) | Differs from its original value | automatic | 4 (lowest) |

[help: using_tables] [img: hmfile_hash_f7da9d8f.png]. A cell shows only its highest marker [help: using_tables], so a
green cell may also have changed. `Shift + M` clears one table, `F9` all tables [help: using_tables]. The callout
"Untuned cell marker" in the image is the red runtime marker of the text.

- Red numbers or cells in **Compare** mean "different", not "marked" [help: compare_base_map]
  [img: fuelmapcompare.png].
- The colour gradient (`H`) shows low, middle and high values [help: using_tables, colour_themes]. All colours can be
  changed in `Options > Colour Theme`, so do not rely on them with a customised theme [help: colour_themes].

## 9. Editing functions

- Select with `Shift` and arrows or click, a whole row or column by its label, the whole table by its top left corner
  [help: using_tables].
- Block operations: type a value, `+` `-` `*` `/`, `%` (change by percent), copy by `Ctrl + arrow`, fill right
  `Ctrl + F`, smooth `O`, copy and paste [help: using_tables, keyboard_shortcuts].
- **Interpolate** draws a straight line between the *edges of the selection* and overwrites what is inside:
  `Shift + H` horizontal, `Shift + V` vertical, `Ctrl + I` row, column or block (for a block it uses the four corners)
  [help: using_tables, keyboard_shortcuts] [img: hmfile_hash_97d3fc3a.png]. Edges must be right before use.
- **Extrapolate** continues the slope between the selection and the row or column before it, in one chosen direction
  [help: using_tables]. It continues to the end of the table [img: hmfile_hash_68acbdec.png]. The slope is per cell:
  in the help's picture steps of 20 kPa give +5 and the step of 10 kPa (60 to 70) also gives +5
  [img: hmfile_hash_68acbdec.png].
- **Interpolation and extrapolation count cells, not axis units.** Link states for the interpolation that it treats
  the cells as evenly spaced, whatever the axis values [web: kb-table-hotkeys]. Between rows with uneven spacing the
  result is not the straight line that the ECU itself would draw: compute such cells by axis value and type them. This
  does not affect how the ECU reads the table (section 1).
- The using tables page gives paste as `Ctrl + P`; the shortcut page says `Ctrl + V`
  [help: using_tables, keyboard_shortcuts].
- `-` at the top of the keyboard sets a negative number in one table of the shortcuts page and subtracts in another;
  the numeric keypad versions do arithmetic [help: keyboard_shortcuts].

## 10. Quick Trim

Corrects selected **main fuel table** cells from a target and a measured lambda, for engines that cannot be held at a
steady point [help: quick_trim, keyboard_shortcuts]. Key `M`.

- Fields: `Target lambda`, `Measured lambda`, `CL Lambda Fuel Corr.` [img: quicktrim.png]. Target and measured are
  filled in from the open log at the cursor, or from live values if no log is open [help: quick_trim].
- The closed loop value is filled in only if CLL is on in single bank mode, else it is 0.0 %. It can be typed, -50 to
  50 %, for example to add a long term trim [help: quick_trim]. The field exists from PCLink 7.3.11
  [help: pclink_version_information]. With two banks the tuner must enter it by hand.
- The formula is not given. Expected: new = old * measured / target * (1 + correction / 100)
  [assumed: check with one known cell]. Percent trims add, so this is exact only when no other percent trim is
  active ([fuel.md](fuel.md) section 1).
- A block gets one common correction, so use it only where target and measured are alike [help: quick_trim].
- AFR input was wrong before PCLink 6.23.22 ("Fixed Quick Trim use with values in AFR") and the AFR conversion was
  fixed again in 7.3.11 [help: pclink_version_information]. With older versions use lambda.
- It assumes that the fuel error comes from the cell. Dead time, fuel pressure and enrichment errors are written into
  the table too.

## 11. Units

`Options > Units`: one choice for `Metric`, one for `Imperial`; `U` switches between the two sets [help: options].

| Quantity | Choices [img: hmfile_hash_219c124f.png] |
| --- | --- |
| Pressure | kPa, psi |
| DI/Brake Pressure | kPa, psi, bar, MPa (separate from PCLink 7.7.2 [help: pclink_version_information]) |
| Lambda | lambda, AFR |
| Temperature | °C, °F |
| Speed | kph, mph. Also sets volume, long distance and consumption: km, l, l/100km or mi, gal(US), mpg(US) [help: options] |
| Distance | m, ft |

- **Two people may look at the same tune in different units.** Always ask for or read the unit in the axis title and
  the cell title. `Metric` can be set to psi and AFR, so the word metric proves nothing.
- A value typed is taken in the displayed unit [help: calibration_tables].
- In `Modelled - Multi Fuel` PCLink always uses lambda units [help: options].
- AFR shown by PCLink depends on the stoichiometric ratio. The help converts 9.0 and 19.0 AFR to 0.612 and 1.293
  lambda at 14.7 [help: calibration_tables]. Exchange lambda, not AFR, when the fuel is not petrol. The help does not
  say which stoichiometric setting the display uses.
- CAN Test Calculator shows base units from PCLink 7.8.2, what the ECU holds and sends, not the chosen display units
  [help: pclink_version_information].
- `Linear Calibration` and `Cal Table` values follow the selected unit if `Output Units` is set to that quantity
  [help: calibration_tables]. `High Pressure` follows the DI/Brake unit (7.7.2) [help: pclink_version_information].

## 12. Settings view and searching settings

- `S` opens the ECU Settings menu, `T` the same with tables only. Three buttons: categories, tables, alphabetical; a
  search box finds settings by part of the name [help: settings_menu].
- Every numeric setting has its own minimum, maximum and number of decimals [help: settings_view]. A value that "does
  not take" is clamped or rounded there [assumed].
- A changed value turns the changed colour and returns to normal when set back. Markers can be cleared without undoing
  the change [help: settings_view], so no blue is not proof of no edit.
- Many settings and tables are only visible when another setting enables them. When a tuner cannot find a name from
  these files, ask for the mode setting of that function first.
- Double click on a pin function opens the function that uses the pin (PCLink 6.16.26, repaired in 7.6.6)
  [help: pclink_version_information].
- `Shift` + click on a menu item opens it in a new window; a view with its padlock closed keeps its setting
  [web: kb-new-settings-views].
- Right click, `What's This?` or `F1` opens the help page of the setting [help: user_manual].

## 13. Runtime views and warnings

- Gauges and lists change colour at the soft and hard warning values of the parameter config [help: parameters_menu].
  These are PC display settings, not ECU protections; see [pclink.md](pclink.md).
- A gauge can use its own range and warnings (`Manual`) instead of the parameter ones [help: view_gauge_setup], so two
  gauges of one value may colour differently.
- **Runtime views are live only when connected; log views follow the log cursor.** While scrolling through a log,
  runtime views keep showing live or last saved values [web: kb-runtime-views]. Ask for a `Parameter List` screenshot
  when log values are wanted.
- A gauge **stops at its minimum or maximum** when the value is beyond [help: view_gauge_setup]. Read the number, not
  the needle. The gauge `Multiplier` (/100 to x1000) changes the printed number: 3500 RPM at x100 shows 35
  [help: view_gauge_setup].
- A parameter with a grey icon is not sent by the connected ECU [help: adding_runtime_values]: the function or pin
  does not exist on this model or firmware.
- Lists can have groups that appear only when a given table is active [help: adding_runtime_values], so a value can be
  missing on one screenshot and present on the next.
- `Target Gauge` compares two parameters; the bar size is the error [help: target_gauge].
- `Vehicle Plan`, live or from a log: wheel speeds, slip, steering, pedal, brake, G [help: vehicle_plan].

## 14. Shortcuts that matter for the work

| Key | Action [help: keyboard_shortcuts] |
| --- | --- |
| `F2` / `F3` / `F4` | Save file / connect / Store |
| `F` / `I` / `Shift + T` | Active fuel table / active ignition table / AFR target table |
| `X` / `K` / `H` | Axis Setup / graph / colour gradient [help: using_tables] |
| `Ctrl + Shift + C` / `Ctrl + Shift + V` | Export / import whole table by clipboard |
| `Ctrl + Z` | Undo the last user change |
| `B` | Marker in all tables and in a running PC log |
| `F8` / `D` | Start and stop PC log / download ECU logs |
| `F10` / `F11` / `M` | Quick Tune / reset its cell / Quick Trim |
| `U` | Metric or imperial [help: options] |
| `F12` / `E` / `Ctrl + D` / `Ctrl + M` | Runtime values / Event Log / statistics / memo |
| `Q`, `A` (with `Shift`: large step) | Raise, lower the value |

`F` and `I` show the **active** tables and toggle if two are active [help: keyboard_shortcuts]: a quick way to see
which of two tables runs.

## 15. How to write a table change for the tuner

1. Table name exactly as PCLink shows it, with its unit and both axis parameters.
2. The cells by axis values ("4000 to 5500 RPM, 80 to 120 kPa MGP"), never by column number: Compare and exports count
   positions.
3. Old value, new value, or an operation PCLink has (`%`, `*`, `+`), so that it can be typed on a block.
4. Which neighbours to smooth or interpolate, since they carry part of the value.
5. What to log to confirm it, and the reminder `F4` Store plus `F2` save.

## 16. Runtime values to log

- Both axis parameters of every table under review, else the cell cannot be found later.
- The table's own value and status where one exists, for example `Fuel Table 1` value and status
  [help: fuel_runtimes], and the 4D and 5D trims [help: 4dfueltable, 4dignitiontable].
- The ratio of blended tables. Names: [log-channels.md](log-channels.md).

## 17. Flaws to look for

- Logged peak load or RPM beyond the last row or column (section 2).
- Two equal or nearly equal centres, or a centre far outside the engine's range, which wastes one of 22 columns.
- Coarse rows where the engine runs: straight lines are drawn between them.
- A table whose axis was re-initialised without interpolation: smooth numbers, wrong places (section 4).
- 4D or 5D table active with values left from another setup, or without a zero row or column where it should do
  nothing.
- `Interpolate Between` with a ratio table that never reaches 0 or 100 %, so that the "pure" table is never used.
- A trim typed with the wrong sign: ignition trims add degrees BTDC, fuel trims add percent.
- MGP numbers entered in a MAP axis: everything shifted by about 100 kPa.
- Active tables switched in the middle of the log: compare only samples with the same table status.

## 18. Not documented

- Behaviour of ordinary tables beyond their axes. Test: a GP output table with one axis, watch its value beyond the
  last cell.
- Sizes of tables other than fuel and ignition, and the total number of table slots per ECU model. The Table
  Allocation view shows them.
- Resolution and range of the cells of each table.
- The Quick Trim and `Smooth` formulas.
- Whether interpolation happens before or after limits that a function puts on the table output.

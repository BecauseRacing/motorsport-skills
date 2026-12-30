# Link G4X and G5: sensor calibrations

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents:

- 1. Calibration: linear, table, built in
- 2. Built-in calibration values
- 3. Flaws to look for
- 4. Not documented

Pin settings, fault handling, analog and digital functions: [sensors.md](sensors.md).

## 1. Calibration: linear, table, built in

[help: calibration_tables]

| | `Linear Cal` | `Cal Table` |
| --- | --- | --- |
| Number available | 3 | 10 |
| Use | Straight line sensors | Curved sensors, such as NTC |
| Input unit | Volts | `Input Units`: Ohms or voltage |
| Points | `Input Value A/B`, `Output Value A/B` | Table, axis can be edited |
| Outside the points | **Extrapolates** | **Holds the end value** |
| Between the points | Straight line | Straight line |

- `Output Units` set the resolution and range, and let the values convert when the PCLink unit changes (key `U`). Check
  which unit the screen shows before you judge a number.
- `High Pressure` as an output unit came with 6.30.2 / 7.7.2 [help: ecu_firmware_version_information].
- Resistance input lets the ECU take the pull-up into account, so the table does not depend on it.
- A frequency MAF with a custom table: set the input unit to Ohms, to get a wide enough axis [help: analog_inputs].
- Calibration `None` passes a CAN Analog value straight through [help: analog_inputs]. Cal tables and linear cals work on CAN
  Analogs from 6.22.8 [help: ecu_firmware_version_information].
- Vendor example: 0 V = 9.0, 5 V = 19.0 AFR becomes 0.612 and 1.293 lambda at stoichiometric 14.7.

Conversion: `value = A_out + (V - A_in) x (B_out - A_out) / (B_in - A_in)`. For an NTC with pull-up Rp to 5 V:
`V = 5 x R / (R + Rp)`. The volt table of the help follows this with Rp = 1 kOhm (recomputed; largest difference 0.001 V).

## 2. Built-in calibration values

All from [help: temperature_sensor_calibration] unless marked. Compare with the sensor data sheet.

**Temperature, resistance in Ohm**

| Deg C | Std Bosch NTC | Bosch 280 130 017 | Hella 6PT 009 109 041 | Delphi AC IAT | Delphi AC ECT | Autronic KTY83 |
| --- | --- | --- | --- | --- | --- | --- |
| -40 | 45313 | 22000 | 65500 | 65500 | 65500 | 577 |
| -30 | 26114 | 15000 | 65000 | 51791 | 52594 | 632 |
| -20 | 15462 | 10000 | 55000 | 28146 | 28582 | 691 |
| -10 | 9397 | 6070 | 29556 | 15873 | 16120 | 754 |
| 0 | 5896 | 3770 | 17644 | 9256 | 9399 | 850 |
| 10 | 3792 | 2450 | 10773 | 5572 | 5658 | 889 |
| 20 | 2500 | 1650 | 6600 | 3457 | 3511 | 962 |
| 30 | 1707 | 1070 | 4077 | 2205 | 2240 | 1039 |
| 40 | 1175 | 726 | 2600 | 1443 | 1465 | 1118 |
| 50 | 834 | 527 | 1800 | 965 | 980 | 1202 |
| 60 | 596 | 370 | 1260 | 660 | 671 | 1288 |
| 70 | 436 | 272 | 878 | 462 | 469 | 1379 |
| 80 | 323 | 204 | 626 | 329 | 334 | 1472 |
| 90 | 243 | 157 | 459 | 238 | 242 | 1569 |
| 100 | 187 | 120 | 353 | 175 | 178 | 1670 |
| 110 | 144 | 93 | 267 | 131 | 133 | 1774 |
| 120 | 113 | 80 | 205 | 99 | 101 | 1882 |
| 130 | 89 | 69 | 165 | 76 | 78 | 1993 |
| 140 | 72 | 61 | 130 | 59 | 60 | 2107 |
| 150 | 55 | 55 | 110 | 47 | 48 | 2225 |

KTY83 is a PTC. Its 0 deg C value (850) is out of line with its neighbours (754 and 889). Several cold end values stop at
65500.

**Voltage at the pin with 1 kOhm to 5 V**, for reading a log or a multimeter

| Deg C | Std Bosch NTC | Bosch 280 130 017 | Hella | Delphi AC IAT | Delphi AC ECT | KTY83 |
| --- | --- | --- | --- | --- | --- | --- |
| -20 | 4.696 | 4.545 | 4.911 | 4.828 | 4.831 | 2.043 |
| 0 | 4.275 | 3.952 | 4.732 | 4.512 | 4.519 | 2.297 |
| 20 | 3.571 | 3.113 | 4.342 | 3.878 | 3.892 | 2.452 |
| 40 | 2.701 | 2.103 | 3.611 | 2.953 | 2.972 | 2.639 |
| 60 | 1.867 | 1.350 | 2.788 | 1.988 | 2.008 | 2.815 |
| 80 | 1.221 | 0.847 | 1.925 | 1.238 | 1.252 | 2.977 |
| 100 | 0.788 | 0.536 | 1.305 | 0.745 | 0.756 | 3.127 |
| 120 | 0.508 | 0.370 | 0.851 | 0.450 | 0.459 | 3.265 |

**Link MAP sensors** (absolute pressure)

| PCLink calibration | Low point | High point | kPa per V (computed) |
| --- | --- | --- | --- |
| `Link 1.15 Bar` | 0.2 V = 15 kPa | 4.7 V = 115 kPa | 22.2 |
| `Link 2.5 Bar` | 0.2 V = 20 kPa | 4.9 V = 250 kPa | 48.9 |
| `Link 3 Bar` | 0.3 V = 20 kPa | 4.9 V = 300 kPa | 60.9 |
| `Link 4 Bar` | 0.2 V = 20 kPa | 4.8 V = 400 kPa | 82.6 |
| `Link 5 Bar` | 0.5 V = 0 kPa | 4.361 V = 500 kPa | 129.5 |
| `Link 6.5 Bar` | 0.5 V = 0 kPa | 4.5 V = 689.476 kPa | 172.4 |

- **`Link 3 Bar` changed at 6.24.370 / 7.1.370.** The release note says only this: the pressure at 4.75 V went from 290
  to 300 kPa, correct the tune as required [help: ecu_firmware_version_information]. So that firmware and later read
  300 kPa at 4.75 V, older firmware 290. The help's table (above) was not updated: its line gives 290.9 kPa at 4.75 V
  [help: temperature_sensor_calibration], the old curve. The new low point and slope are not published.
- **Two-point check for it**, or for any MAP calibration:
  1. Key on, engine stopped: `MAP` against `BAP`, within 1 kPa after the offset calibration [help: map_sensor_calibration].
     This point hardly separates the two curves: under 3 kPa apart at 100 kPa if the low point stayed [assumed].
  2. A known pressure near the top of the range, from a regulated supply and a gauge (gauge reading plus `BAP`), against
     `MAP`. This proves sensor and calibration together.
  - Which curve the ECU uses, from a log alone: take two pairs of pin voltage (`An Volt n`) and `MAP` far apart and extend
    the line to 4.75 V: about 290 or 300 kPa [assumed: arithmetic]. Allow for the offset of `MAP Sensor Calibration`, which
    moves the whole line. The offset does not correct a slope: correct the tune and check the limits
    ([firmware-versions.md](firmware-versions.md) section 3).
- Subaru STI (red) Omni 4 bar: 0.6 V = 30 kPa, 4.75 V = 400 kPa absolute, from 6.25.5 / 7.2.5
  [help: ecu_firmware_version_information]. Variohm Euro 5 and 8 bar were added in 6.22.8.

**Names for other sensors:** `Link NTC12 & IATB`, `Link NTC1-8 & IAT1-8` [help: linktempsensors];
`Bosch 10Bar 0 261 230 340` with `Bosch NTC 0 261 230 340`, also for 0 261 230 482 [help: combinedpresstemp];
`Bosch 140Bar 0 261 545 053` [help: link140bar]; `Honda Type A` for L15A ECT and L15B ECT and IAT.

**Analog wideband controllers**

| Calibration | Low point | High point |
| --- | --- | --- |
| `Innovate LC1` | 0 V = 0.500 (7.35) | 5 V = 1.523 (22.39) |
| `NGX AFX` | 0 V = 0.612 (9.00) | 5 V = 1.088 (16.00) |
| `Autronic 0-5 V` | 0 V = 0.680 (10.00) | 5 V = 2.041 (30.00) |
| `Autronic 0-1 V` | 0 V = 0.680 (10.00) | 1 V = 2.041 (30.00) |
| `Zeitronix Zt-3` | 0 V = 0.653 (9.60) | 5 V = 1.333 (19.60) |
| `AEM X-Series` | below 0.50 V = 0.58 (8.50) | above 4.50 V = 1.23 (18.00) |

Lambda first, gasoline AFR in brackets. The controller's output must be set to match [help: lambda_wideband]. The AEM X-Series
calibration was corrected in 6.17.8 [help: ecu_firmware_version_information].

## 3. Flaws to look for

- Cal Table that ends at -20 deg C or 130 deg C: it holds the end value beyond that.
- Values copied from the help's Cal Table screenshot: it has 18 Ohm at 130 deg C and 25582 Ohm at -20 deg C
  [img: hmfile_hash_6c77819c.png], where the Delphi AC ECT list it resembles has 78 and 28582.
- `External Pull-up resistor` left at the wrong value: the computed resistance is off by the same factor at every
  temperature.
- The wrong NTC curve on ECT: compare the pin voltage with the second table. Std Bosch and Bosch 280 130 017 differ by
  about 15 degrees at 80 deg C (1.221 V is 80 on one curve and about 65 on the other).
- A MAP that sits flat while speed rises or the target is higher has reached the end of the sensor or of its
  calibration. Compare the pin voltage with the table above: near 4.9 V the sensor is at its end, clearly below
  that the calibration, or the pressure really is steady. Above that level load, MAP limit and boost control work
  with a too low number: fuel runs lean with MAP as load, and closed loop boost adds duty. Table rows from there up
  cannot be judged from that log. Cure: a sensor with range above the target, its calibration, then the same sweep
  again (`link_log.py clipped`).
- The calibration of another range (4 bar chosen for a 7 bar sensor): the reading is scaled, not clipped. A curve for a
  smaller range normally reads low, so load, `MAP Limit` and boost control all see too little [assumed: arithmetic].
- A MAP reading that is right at key on but wrong under boost: `MAP Sensor Calibration` corrects only an offset
  [help: map_sensor_calibration_full], so a wrong slope survives it.

## 4. Not documented

- Curves of many built-in calibrations (Omni excepted), for example Bosch 10 bar, 140 bar, Honda Type A, Link NTC.
- What a built-in curve does beyond its last point.

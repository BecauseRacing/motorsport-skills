# ECUMaster shared: sensors and switches sold by ECUMaster

Citations: see [sources.md](sources.md). No marker means [assumed].

Shared file: identical in every ECUMaster skill of this repository. It describes ECUMaster products in general, not one ECU.

Contents (read only the section you need):

- 1. Overview and client presets
- 2. MAP-400 (400 kPa absolute MAP)
- 3. 5 Bar Sensor (1/8" NPT, absolute)
- 4. 7 bar fuel and 10 bar oil pressure presets, pressure calibration pack
- 5. Ecumaster oil temperature sensor (NTC)
- 6. Exhaust temperature sensor (K-type thermocouple)
- 7. Rotary switches (12-position, 8-position)
- 8. Lambda to CAN analog outputs
- 9. Flaws to look for

PDF keys used here beyond the common ones: `map400` (MAP-400__ds), `5bar` (5Bar_sensor_ds), `presscal-en` (`oil fuel
sensor manual en ver02.pdf` inside `pressure-sensors-calibrations.zip`), `exhaust-temp`
(Exhaust_Temperature_Sensor_Manual), `egt-can` (EgtToCanManual), `rotary12` (12-Position_Rotary_Switch_Datasheet),
`switchboard` (switchboardManual), `lambda-can` (lambdaManual), `catalogue` (ECUMASTER_CATALOGUE_2026_WEB, PDF page
index), `pmu` (PMU_Manual), `adu` (adu_manual_en).

## 1. Overview and client presets

Every ECUMaster-branded sensor found in the PDFs and client folders, with what is published about it.
"Derived" numbers are arithmetic on the cited figures, not vendor statements.

| Product | Signal | Published transfer data | Client preset |
| --- | --- | --- | --- |
| MAP-400 | 0.2-4.8 V, absolute | formula and 5-point table [pdf: map400 p1] | `ECUMASTER MAP-400` (EMU PRO only) |
| 5 Bar Sensor | 0.5-4.5 V, absolute | formula and 4-point table [pdf: 5bar p1] | `ECUMASTER/WHP 5 bar MAP, 1/8 NPT` (PRO only) |
| 7 bar fuel pressure | 0.5-4.5 V, gauge | preset only, no datasheet | `ECUMASTER/WHP 7 BAR Fuel pressure` (PRO), Black |
| 10 bar oil pressure | 0.5-4.5 V, gauge | preset; example [pdf: presscal-en p2] | `ECUMASTER/WHP 10 BAR Oil pressure` (PRO), Black |
| Oil temperature | NTC resistance | 3-point preset only, no datasheet | `Ecumaster oil temp` (EMU PRO, EMU Black) |
| EGT probe | K-type thermocouple | wire colours only [pdf: exhaust-temp p1] | none (thermocouple input) |
| 12-Position Rotary Switch | analog voltage | positions-to-voltage not documented | none |
| 8-Position Rotary Switch | analog | catalogue text only [pdf: catalogue p30] | none |

Preset sources: [client: Xml/PRO/sensors.xml] for EMU PRO; `XML/Sensors.xml` in the EMU Black clients
(folders `black2`, `black3`) and the EMU Classic client (folder `classic`) [black: XML/Sensors.xml].
The catalogue names no further ECUMaster sensor with a transfer function: its sensor pages are MAP-400, the
two rotary switches and EGT probes "available on request" [pdf: catalogue p26, p29, p30, p32]. No ECUMaster
2.5, 3 or 4 bar external MAP sensor, coolant or air temperature sensor, or ECUMaster wideband sensor is
documented in the local sources. "Built-in 4 bar MAP sensor" in the catalogue belongs to an ECU product, not a
separate sensor [pdf: catalogue p12, p14].

How presets are used on EMU PRO: the client's table context menu has `Run temperature sensor wizard`, which builds a
calibration table from a predefined sensor [pdf: guide p23]. On EMU PRO the temperature wizard takes a pull-up value
`Rx value (pullup) [Ohms]` and three points `Temperature point # [°C]` / `Sensor R # [Ohms]`; the pressure wizard takes
two points `Voltage # [V]` / `Pressure # [bar]` [pdf: guide p26, p27]. So the `value#` numbers of temperature presets
are ohms. Pressure preset `value#` numbers are kPa on EMU PRO: the MAP-400 preset ends at 400, matching the 400 kPa
datasheet. The guide labels the wizard field [bar]; how the wizard converts the file's kPa for display (fixed or by
project unit setting) is not documented.

Preset attributes on EMU PRO: `voltage1`, `value1`, `voltage2`, `value2`, `type` = `gauge` or `absolute`
[client: Xml/PRO/sensors.xml].

## 2. MAP-400 (400 kPa absolute MAP)

Source for this section: [pdf: map400 p1] unless marked.

| Item | Value |
| --- | --- |
| Measures | absolute pressure, 20 to 400 kPa |
| Transfer function | Vout = 5.0 x (0.002421 x P - 0.00842), P in kPa absolute |
| Inverse (derived) | P [kPa] = 82.61 x Vout + 3.478 |
| Supply | 5.0 V, under 10 mA; maximum 5.5 V |
| Full scale span / sensitivity | 4.6 V / 12.1 mV per kPa |
| Accuracy | +/- 1.5 % (reference not stated) |
| Operating temperature | -25 to 125 °C |
| Maximum pressure | 1600 kPa (232 psi) |
| Output load | maximum +/- 0.5 mA |
| Enclosure | PA6-GF15 plastic, IP67 |
| Pins | 1 = +5 V, 2 = MAP out, 3 = Ground; pin names are stamped on the housing |
| Connector / terminals | housing 1-1670917-1, terminals 7-1452656-3 |
| Hose | 6 mm nipple, short vacuum hose |
| Mounting | above the manifold, nipple pointing down; not made for liquids |

Published points:

| Pressure (kPa) | 20 | 100 | 200 | 300 | 400 |
| --- | --- | --- | --- | --- | --- |
| Voltage (V) | 0.20 | 1.17 | 2.38 | 3.59 | 4.80 |

The formula reproduces the table within 0.01 V (derived: 100 kPa gives 1.168 V, 400 kPa gives 4.800 V). The
datasheet states boost up to 300 kPa gauge; the catalogue repeats the specification table
[pdf: catalogue p32].

EMU PRO preset `ECUMASTER MAP-400`: 0.2 V = 20.0 kPa, 4.8 V = 400.0 kPa, `type="absolute"`
[client: Xml/PRO/sensors.xml]. That line is identical to the datasheet formula (derived slope 82.61 kPa/V,
offset 3.478 kPa). EMU PRO client 230.5.1 beta (2026-04-10) lists "Corrected Ecumaster MAP-400 pressure sensor
calibration" as a fix [pdf: changelog p9]; the old values are not documented, so a project calibrated before
that release may carry a different line. Not present in the EMU Black or Classic `Sensors.xml`
[black: XML/Sensors.xml].

## 3. 5 Bar Sensor (1/8" NPT, absolute)

Source for this section: [pdf: 5bar p1] unless marked.

| Item | Value |
| --- | --- |
| Measures | absolute pressure, 0 to 600 kPa; air, oil or fuel; the text states boost up to 5 bar (500 kPa) gauge |
| Transfer function | Vout = 0.006695 x P + 0.496233, P in kPa absolute |
| Inverse (derived) | P [kPa] = 149.37 x Vout - 74.12 |
| Supply | 5.0 V, under 5 mA; maximum 6 V |
| Full scale span / sensitivity | 4 V / 6.67 mV per kPa |
| Accuracy | 0.5 % of full scale |
| Operating temperature | -25 to 125 °C |
| Maximum pressure | 660 kPa |
| Output load | maximum +/- 0.5 mA |
| Body | SAE 304 stainless steel, 1/8" NPT thread, 17 mm hex, 63 mm long (drawing) |
| Pins | 1 = +5 V, 2 = Analog out, 3 = Ground |
| Connector option 1 | Pull-to-Seat (Metri-Pack): housing 12065287, terminal 12089290, AWG 20-22 |
| Connector option 2 | Standard (Push-to-Seat): housing 13846842, terminal 12191818, AWG 20-22 |

Published points:

| Pressure (kPa) | 0.0 | 182.4 | 414.7 | 600.0 |
| --- | --- | --- | --- | --- |
| Voltage (V) | 0.5 | 1.7 | 3.3 | 4.5 |

Derived from the formula: 0 kPa gives 0.496 V, 101.3 kPa gives 1.174 V, 600 kPa gives 4.513 V. The output
is absolute, so an oil or fuel line at zero gauge pressure reads about 1.17 V and about 101 kPa (derived).

EMU PRO preset `ECUMASTER/WHP 5 bar MAP, 1/8 NPT`: 0.5 V = 0.0 kPa, 4.5 V = 600.0 kPa, `type="absolute"`
[client: Xml/PRO/sensors.xml]. The preset is a rounded line (150 kPa/V, offset -75 kPa, derived); against the
datasheet formula it differs by 0.6 kPa at 0.5 V and 2.0 kPa at 4.5 V (derived). That the preset is the same
product as the datasheet is [assumed] from name, thread and range. Not in the EMU Black or Classic files
[black: XML/Sensors.xml].

## 4. 7 bar fuel and 10 bar oil pressure presets, pressure calibration pack

EMU PRO presets [client: Xml/PRO/sensors.xml]:

| Preset name | 0.5 V | 4.5 V | Type | Slope, offset (derived) |
| --- | --- | --- | --- | --- |
| `ECUMASTER/WHP 7 BAR Fuel pressure` | 0.0 kPa | 700.0 kPa | gauge | 175 kPa/V, -87.5 kPa |
| `ECUMASTER/WHP 10 BAR Oil pressure` | 0.0 kPa | 1000.0 kPa | gauge | 250 kPa/V, -125 kPa |

No datasheet for these two sensors is among the local PDFs: supply, connector, accuracy and maximum pressure
are not documented. The same file holds non-ECUMaster pressure presets (`MINI COOPER R53 AC pressure`,
`Bosch 0 261 230 340 Oil temperature/pressure`) and one MAF preset [client: Xml/PRO/sensors.xml].

EMU Black clients (both folders) name them `ECM/WHP 7 BAR Fuel pressure` and `ECM/WHP 10 BAR Oil pressure`,
stored as `temp1="128" value1="0" temp2="1152" value2="1792"` (7 bar) and `value2="2560"` (10 bar)
[black: XML/Sensors.xml]. The encoding is not documented; the numbers fit 256 counts per
volt and 1/256 bar per count, which gives the same 0.5 V / 4.5 V and 7 / 10 bar end points [assumed]. The
Black files have no `type` attribute, and no MAP-400 or 5 bar entry. The Classic file has no pressure
section at all.

`pressure-sensors-calibrations.zip` (ECUMaster download, 2014) holds two PDFs and no importable calibration
file:

| File | Pages | Content |
| --- | --- | --- |
| `oil fuel sensor manual en ver02.pdf` | 2 | wiring, sensor pin-out drawing, two example tables |
| `instrukcja czujnik ciÿnienia oleju paliwa pl.pdf` | 3 | the same in Polish, plus a page on the old `Others - oil press cut` |

The English PDF [pdf: presscal-en p1, p2]:

- Wiring for an EMU of that period (model not named): +5 V from B23, signal into B3, B11, B20 or B19,
  ground to B18. The common sensor pin-out is drawn as Out, GND, +5V on a 3-pin plug.
- Example calibrations for a 10 bar sensor, linear from 0.5 V to 4.5 V, shown as screenshots of the old
  client's `Sensors setup` tables `Oil press. cal.` and `Fuel press. cal.` (16 cells, bar). The values must be
  typed into the calibration table; the screenshots show the table window's open and save buttons, but no file
  to load ships in the zip.

| Voltage (V) | 0.0 | 0.3 | 0.7 | 1.0 | 1.3 | 1.7 | 2.0 | 2.3 | 2.7 | 3.0 | 3.3 | 3.7 | 4.0 | 4.3 | 4.7 | 5.0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Oil (bar) | 0.0 | 0.0 | 0.4 | 1.3 | 2.1 | 2.9 | 3.8 | 4.6 | 5.4 | 6.3 | 7.1 | 7.9 | 8.8 | 9.6 | 10.4 | 11.3 |
| Fuel (bar) | 0.0 | 0.0 | 0.4 | 1.3 | 2.1 | 2.9 | 3.7 | 4.6 | 5.4 | 6.2 | 7.0 | 7.9 | 8.0 | 8.0 | 8.0 | 8.0 |

The fuel table stops at 8.0 bar from 4.0 V up; the oil table continues the 10 bar line past 4.5 V. Both
match 2.5 bar per volt from 0.5 V within the screenshot rounding (derived).

## 5. Ecumaster oil temperature sensor (NTC)

Preset `Ecumaster oil temp`, three resistance points [client: Xml/PRO/sensors.xml]:

| Temperature (°C) | 0 | 51 | 106 |
| --- | --- | --- | --- |
| Resistance (ohm) | 3985 | 501 | 100 |

The same line, character for character, is in both EMU Black clients (`black2`, `black3`); the EMU Classic
`Sensors.xml` has no such entry [black: XML/Sensors.xml]. The unit is ohms because on EMU PRO the
temperature wizard fills `Sensor R # [Ohms]` from the preset [pdf: guide p26].

Derived from the three points (not vendor data): the Beta value is about 3600 K between 0 and 51 °C and
between 51 and 106 °C, so a single-Beta model fits. Steinhart-Hart coefficients
A = 1.35882e-3, B = 2.77641e-4, C = 7.925e-10 give:

| °C | -20 | 0 | 20 | 25 | 40 | 60 | 80 | 100 | 120 | 140 | 150 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ohm | 11286 | 3985 | 1622 | 1320 | 740 | 371 | 201 | 116 | 71 | 46 | 37 |

Values outside 0 to 106 °C are extrapolated. Part number, thread, connector, accuracy and range: not
documented in the local sources. To confirm the curve, measure resistance in a heated oil bath at a few
temperatures and compare with the table.

## 6. Exhaust temperature sensor (K-type thermocouple)

Source for this section: [pdf: exhaust-temp p1, p2] unless marked.

- The probe is a type K thermocouple. The extension from the probe to the device must be K-type thermocouple cable,
  or accuracy is lost.
- Wire colours by standard:

| Lead | IEC | ANSI | BS | DIN | NFC | JIS |
| --- | --- | --- | --- | --- | --- | --- |
| NiCr (+) | green | yellow | brown | red | yellow | red |
| NiAl (-) | white | red | blue | green | purple | white |

- ECUMaster's own probes use green for + and white for - [pdf: egt-can p3].
- Mounting (drawing): M10x1 fitting; the drawing marks Min 20 mm between the fitting nut and the
  probe-to-cable transition. Standard installation puts the tip in the centre of the pipe; on turbocharged,
  supercharged and nitromethane engines the tip goes no more than 6 mm into the pipe. Fit close to the exhaust ports.
- Probe range, response time and sheath diameter: not documented.
- On EMU Black: EGT #1 to B2, EGT #2 to B15, both negatives to sensor ground B38 or B39. On EMU Classic: EGT #1
  to B1, EGT #2 to B9, negatives to B18.
- On EMU PRO the probe connects straight to a `Precision analog` input (4 on EMU PRO-8, 8 on EMU PRO-16): 16 bit,
  40 Hz, cold junction compensation for type K, single-ended to analog ground or differential across adjacent
  inputs (1+2, 3+4, and on PRO-16 also 5+6, 7+8) [pdf: pinout8 p3] [pdf: pinout16 p3]. On EMU PRO the pinouts
  give a 0-512 mV or 0-5 V range, but the 261 definition offers only " 512" (mV): 0-5 V is not selectable
  [enum: ePrecisionAnalogRange]. The sensor source option is `Thermocouple K` = 7 [enum: eTemperatureSourceBase].
  Details: sensors.md.
- EGT to CAN module: 8 K-type inputs, cold junction compensation, 0-1250 °C input range [pdf: catalogue p26]
  [pdf: egt-can p3].

## 7. Rotary switches (12-position, 8-position)

12-Position Rotary Switch [pdf: rotary12 p1, p2]:

| Item | Value |
| --- | --- |
| Switch | Grayhill 56DP30-01-1-AJN on an ECUMaster board |
| Positions | 2 to 12, set by stop pins; 30° index; 1 deck, 1 pole |
| Modes | continuous (no pin), 12-position (one pin), limited (two pins) |
| Pins | 1 = +5 V, 2 = Analog output signal, 3 = Ground |
| Rating | 200 mA, 30 V DC |
| Size | 15.5 x 19 x 29 mm |
| Knob | bushing included, knob sold separately, 1.3 mm hex grub screw |

Resistor values and the output voltage per position are not documented in the datasheet, the catalogue or
any other local source. To settle the voltages: supply 5.0 V, log or measure pin 2 at each position, and
set the receiving device's thresholds from the measured values.

Stop pin setup, from the Grayhill excerpt: shaft flat opposite position 2; first pin half a position
counter-clockwise of position 1 (seen from the shaft end); a second pin clockwise of the desired last
position limits travel.

8-Position Rotary Switch: catalogue text only (mode changes, any free analog input of ECUMaster products);
no datasheet among the local PDFs [pdf: catalogue p30].

How the receiving device turns voltage into position:

- PMU and ADU: an analog input of type `Rotary switch`; the number of positions comes from Min value / Max value
  [pdf: pmu p72] [pdf: adu p111].
- CAN Switch Board: `R#: resistors count` (resistors in the network, used to calculate position) and
  `R#: offset` [pdf: switchboard p8].
- On EMU PRO: `Custom rotary 1`..`4` under Switches [def: switches/customRotarySwitch], `Source`
  [enum: eRotarySwitchSource]; `None` = 0, `Input` = 1, `Custom voltage channel` = 2, `CAN I/O` = 5.
  `Value min` 0-1 (default 0), `Value max` 1-255 (default 1), `Valid voltage min` / `max` raw 0-4095 with
  divider 819 (0 to 5.0 V, defaults 0 and 4095) [def: switches/customRotarySwitch]. How voltage is split into
  positions between the valid limits is not documented (the help items carry no text).

## 8. Lambda to CAN analog outputs

The Lambda to CAN controller drives a Bosch LSU 4.9 and has 0-5 V analog outputs (two on rev. 1, one on
rev. 2), lambda range 0.5 to 8.0 [pdf: lambda-can p3, p4, p5, p7]. Each output is a two-point line set in Light
Client; the manual's example is lambda 0 = 1 V and lambda 5 = 4 V, interpolated between [pdf: lambda-can p7].
Lambda 0 is only a point that sets the line (0.6 V per lambda): a real reading of 0.5 gives 1.3 V, and the line
passes 5 V near lambda 6.7 [assumed: linear past the upper point]. Output above 5 V is not documented.
There is no fixed factory transfer function: read the device's configured points before calibrating the
receiving input. CAN frame layout: [shared-can-modules.md](shared-can-modules.md).

## 9. Flaws to look for

- A pressure input with the 5 Bar Sensor used for oil or fuel reads about 100 kPa with the engine off: the
  sensor is absolute (section 3). Protection thresholds set as gauge values are then off by atmospheric pressure.
- `ECUMASTER/WHP 7 BAR` or `10 BAR` (gauge) preset applied to a 5 Bar Sensor, or the 5 bar preset on a gauge
  sensor: the 0.5 V point means 0 kPa in both, but one is absolute and one gauge (sections 3, 4).
- MAP-400 calibration whose 0.2 V / 4.8 V points are not 20 / 400 kPa, in a project made before EMU PRO
  client 230.5.1: the preset was corrected in that release (section 2).
- MAP-400 calibrated with the 5 bar line (0.5 V = 0 kPa) or the reverse: at 35 kPa the MAP-400 gives 0.38 V,
  which the 5 bar line reads as about -18 kPa (derived from sections 2 and 3).
- Oil temperature table generated from a different preset than the fitted sensor, or with an `Rx value (pullup)`
  that is not the pull-up of the input used (section 5).
- EGT offset or reading backwards: extension not made with K-type cable, or + and - swapped (green + and white -
  on ECUMaster probes) (section 6).
- Fuel pressure table copied from the 2014 example: it clamps at 8.0 bar from 4.0 V, so any pressure above
  about 8 bar is shown as 8.0 (section 4).
- Rotary switch position flicker or wrong position: thresholds guessed instead of measured, since the
  voltages per position are not published (section 7).

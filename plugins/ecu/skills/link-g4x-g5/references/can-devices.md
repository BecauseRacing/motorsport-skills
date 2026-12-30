# Link G4X and G5: CAN devices

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Common steps
- 2. Dashes and gauges that receive from the ECU
- 3. Lambda devices
- 4. Thermocouple boxes
- 5. Switch panels, input boxes and dynos
- 6. Link CAN-Lambda
- 7. Lambda error codes
- 8. CAN keypads: setup
- 9. CAN keypads: button functions
- 10. CAN keypads: LED states
- 11. Link Razor PDM
- 12. Link DI Driver
- 13. Stream files in the PCLink CAN folder
- Runtime values to log
- Flaws to look for
- Not documented

Byte layouts are in [can-stream.md](can-stream.md) and [can-stream-2.md](can-stream-2.md). The CAN Setup window
itself is in [can.md](can.md).

## 1. Common steps

Every device below uses the same path [help: device_specific_can_informatio]:

1. `ECU Controls` > `CAN Setup`, pick the CAN module, `Mode` = `User Defined`, set `Bit Rate`.
2. Pick a spare channel and give it the channel mode, ID, format and transmit rate from the tables.
3. If the device uses an `.lcs` file: channel mode `Receive User Stream X` (or `Transmit`), then `Streams` tab,
   select Stream X, `Load Stream`, choose the file from the `CAN` folder of the PCLink install.
4. `Apply`, `Ok`, then Store (F4).

The help says "Normal" for a standard 11 bit ID, as the window does. No other channel may use the same ID. All IDs
are decimal in PCLink. Facts in sections 2 to 5 are [help: device_specific_can_informatio] unless marked.

## 2. Dashes and gauges that receive from the ECU

| Device | Channel mode | Bit rate | ID | Rate | Notes |
| --- | --- | --- | --- | --- | --- |
| Any configurable dash | `Transmit Generic Dash` | as the dash | as the dash | 20 Hz or as the dash | Layout in [can-stream.md](can-stream.md) |
| DisplayLink | `Transmit Generic Dash` | 1 Mbit/s | 1000 | not stated | In the display: ECU Type `Link G4 UCAN`, same ID. Solid green light = communicating |
| AiM MXS Strada, MXG Strada, MXL Pista | `Transmit Link AIM MXS Strada Dash` | 1 Mbit/s | 1000 | 20 Hz | MXL Pista: Race Studio 2, ECU Manufacturer Link, ECU Model `CAN_BUS_BASE_LCC`, then power cycle |
| Race Technology Dash2Pro, Generic Dash 2 | `DASH2PRO` | 1 Mbit/s by Link default | 1000, uses 1000-1003 | fixed 20 Hz | Needs `DASH2PRO Generic Dash 2.cmg` in the display, preloaded in Link branded units. Without the CAN upgrade it shows 15 parameters at a time |
| Link 52mm CAN Gauge, gaugeART CAN Gauge | `Transmit Generic Dash` | 1 Mbit/s | 56 | 20 Hz | Extra channels: second channel `Link CAN Gauge Extra`, ID 49, 20 Hz; it sends on 49 to 55, so not on a bus with KMS EGT (49) |
| Haltech IC7 (receive) | `Haltech IC7` | 1 Mbit/s | any non-zero, IDs fixed | 50 Hz | IC7 sends back on 832-836 and 1667, see [can-stream-2.md](can-stream-2.md) |
| KMS Display | `Transmit KMS CAN Display` | 1 Mbit/s | 40 | 20 Hz | Sends Engine Speed, Oil Pressure, ECT, IAT, MAP, CAN TC Cyl 1 and 2, Gear, Batt Voltage, TPS, Inj Actual PW, Lambda 1, Lambda 2, Ign Angle, Injector PW (Sec), BAP |
| MicroTech LTC Dash | `Transmit Microtech LTC Dash` | 1 Mbit/s | 16 | fixed 25 Hz | Dash CAN mode "MicroTech" (menu 15-04), not "Link CAN". Aux 1-4 not sent; a custom stream on ID 20 can add them |
| MoTeC ADL, SDL | `Transmit Generic Dash` | 1 Mbit/s | as the dash | not stated | Link's dash file expects 1000; MoTeC's standard ID is 1520 |
| RacePak IQ3 | `Transmit Generic Dash` | 1 Mbit/s | 1000 | 50 Hz | Needs V-Net module 230-VM-EFILINK |
| Toucan Dash | `Transmit Generic Dash` | 1 Mbit/s | 1500 | 20 Hz | Sends back CAN DI 1-8 on 1501 with `Toucan CAN DI.lcs`; the dash can switch tables this way |
| Mainline dyno (receives ECU data) | `Transmit Generic Dash` | 1 Mbit/s | 1000 | 50 Hz | Dyno to ECU in section 5 |
| Dynon Skyview | `CAN Aerospace` | 125 kbit/s | any non-zero, IDs fixed | 10 Hz | Pressures in hPa, temperatures in kelvin |

Dash2Pro channel names for Link values that do not match by name: Gear = Fuel inj 8 cut, Fuel Cut % = Fuel inj 1
cut, Ignition Cut % = Ignition cut, Injector Pulse Width (Actual) = Fuel inj 1 PW, Fault Code Count = Fuel inj 6
cut, Knock Level Global = Fuel inj 7 cut, MGP = Boost Pressure {pressure 5}, BAP = Ambient air pressure {pressure
1}.

The help says the `DASH2PRO Generic Dash 2.cmg` file and a MoTeC dash setup file are in the PCLink `CAN` folder.
The folder of PCLink 7.8.2 as unpacked holds only `.lcs` files [pclink: CAN]. The installer may place them
elsewhere [assumed: look on a real install].

## 3. Lambda devices

| Device | Channel mode or file | Bit rate | ID, format | Arrives as |
| --- | --- | --- | --- | --- |
| Link CAN-Lambda | `Link CAN-Lambda` | 1 Mbit/s default | 950, Normal | Lambda 1-8, section 6 |
| AEM X-Series UEGO gauge | `AEM X-Series UEGO Gauge Receive.lcs` (the help drops "Receive") | 500 kbit/s | 384 for gauge ID 1, 385 for 2, 386 for 3, **Extended** | Lambda 1; edit the stream for Lambda 2 |
| Ecotrons ALM | `Ecotrons ALM.lcs` | 250 kbit/s | 218038273, **Extended** | Lambda 1 |
| Ecotrons Dual ALM | `Ecotrons ALM.lcs` and `Ecotrons ALM Dual.lcs` | 250 kbit/s | 218038273 and 218038274, **Extended** | Lambda 1 and 2 |
| EFI Technology Xw4 | `EFI Technology Xw4 Lambda` | 1 Mbit/s | 1536 (0x600), Normal | Lambda 1 and 2 |
| KMS UEGO | `Receive KMS UEGO CAN` | 1 Mbit/s | 32 | Lambda 1 |
| MoTeC LTC, PLM | `MoTeC LTC 1120.lcs` | 1 Mbit/s | 1120 | Lambda 1 |
| MoTeC LTCD | add `MoTeC LTC 1121.lcs` | 1 Mbit/s | 1121 | Lambda 2 |
| Mainline dyno widebands | `Mainline CCS Dyno Lambdas Rx ID 1729.lcs` | 1 Mbit/s | 1729, Normal | Lambda 1 and 2; change the dyno to 3 and 4 if the car already sends 1 and 2 |

- For Lambda 1 and 2 to follow the bus, `Analog Inputs` > `Lambda 1` (`Lambda 2`) must be set to `Link CAN`. The
  help calls the setting `Lambda 1 Input` on some device pages and `Lambda Sensor Control` on others, with the
  value `Link CAN Lambda` once [help: device_specific_can_informatio, lambda_wideband].
- Alternative: write the stream to a `CAN Analog`, select that as the source, and use calibration `None` for a
  value that is already lambda [help: lambda_wideband].
- Lambda 3 to 12 can only be written over CAN [help: analog_inputs]. Another page says 3-8 [help: lambda_wideband];
  9-12 came later. More in [lambda.md](lambda.md).

## 4. Thermocouple boxes

All write to `CAN TC Cyl` channels. Only as many need to be used as are fitted.

| Device | Channel mode or file | Bit rate | ID | Arrives as |
| --- | --- | --- | --- | --- |
| AEM EGT 30-2224 | `AEM EGT 30-2224 Stream 1 Extended ID 47616.lcs`, `... Stream 2 Extended ID 47617.lcs` | 500 kbit/s | 47616, 47617, **Extended** | CAN TC Cyl 1 to 8 |
| CANchecked TCC04/06/08/10 | `CANchecked_TCCxx_1-4_id1797.lcs`, `_5-8_id1798`, `_9-10_id1799` | 1 Mbit/s | 1797 (0x705), 1798, 1799 | by file name CAN TC 1-10 |
| DIYAutoTune CAN-EGT | `Receive DIYAutoTune CAN-EGT` | 500 kbit/s | any 1-2047, IDs fixed; device `Main Controller CAN ID` 1 | CAN TC Cyl 1 to 8 |
| ECUMaster 8Ch EGT to CAN | `Ecumaster Egt2CAN Stream1 ID1552.lcs`, `Stream2 ID1553.lcs` | 1 Mbit/s | 1552 (ch 1-4), 1553 (ch 5-8) | by channel |
| Haltech TCA4 | box A `Haltech_TCA4_A_id716.lcs`, box B `Haltech_TCA4_B_id717.lcs` | 1 Mbit/s | 716 or 717 | A: Cyl 1-4, B: Cyl 5-8 |
| Haltech TCA8 | `Haltech_TCA8_1to4_id716.lcs`, `_5to8_id717.lcs` | 1 Mbit/s | 716, 717 | CAN TC Cyl 1 to 8 |
| Haltech TCA8, other ID set | `Haltech_TC8_1to4_id730.lcs`, `Haltech_TC8_5to8_id731.lcs` | 1 Mbit/s | 730, 731 | CAN TC Cyl 1 to 8 |
| KMS EGT | `Receive KMS EGT CAN` | 1 Mbit/s | 49 | CAN TC Cyl 1 to 4 |

- Haltech TCA4: the help tells you to set ID 716 for both boxes, while the file for box B is named 717. Use 717 for
  box B [assumed: by the file name].
- Two CANchecked boxes: give the second another base ID and edit its streams to other CAN TC numbers. CANchecked's
  app takes the ID in hex, PCLink in decimal.

## 5. Switch panels, input boxes and dynos

| Device | Channel mode or file | Bit rate | ID | Arrives as |
| --- | --- | --- | --- | --- |
| MoTeC E888 | `Receive from MoTeC E888` | 1 Mbit/s | 240 | CAN Analog 1-8, CAN TC Cylinder 1-8, CAN DI 1-6, CAN DI Frequency 1-4. Its outputs cannot be driven |
| ECUMaster CAN Switch Board V3 | three `ECUMaster Switchboard V3 ...` files | as the board | base 1600 (0x640): receive 1600 and 1601, transmit 1603 | as mapped in the file, editable |
| Haltech IC7, IC-10 inputs | `Haltech_IC7 Receive ...` files | 1 Mbit/s | 832-836, 1667 | see [can-stream-2.md](can-stream-2.md) |
| DYNOLYZE | four `DYNOLYZE Receive ID ...` files | 500 kbit/s | 2016-2019, Normal | `Dyno` runtimes [assumed: by the file names] |
| Mainline | `Mainline CCS Dyno Power & Torque Rx ID 1728.lcs` | 1 Mbit/s | 1728, Normal | dyno power and torque |

- IC7 and IC-10 files write buttons to `CAN DI 1-6`, DPI 1-3 states to `CAN DI 7-9` and their frequencies to
  `CAN Freq 7, 8, 6`. A button or DPI assigned to a dash function is sent as not available, "generic conditions"
  excepted [help: device_specific_can_informatio].

- E888 analog values changed by a factor of 1000 in G4X 6.18.8 [help: ecu_firmware_version_information]. A
  calibration made before that is wrong by 1000.
- "GEMS EVO ACD Controller" is a serial port mode, not a CAN device, but it fills `CAN Freq 1-4` (wheel speeds LF,
  RF, LR, RR) and `CAN An 1-4` (Demand Pressure, Accumulator Pressure, Running Mode, Diff Mode)
  [help: engine_configuration]. It collides with any CAN device that writes the same inputs.

## 6. Link CAN-Lambda

- One channel with mode `Link CAN-Lambda`, ID 950, Normal, serves all modules. The rate is built in
  [help: device_specific_can_informatio].
- Up to eight sensors, one module each. Modules ship as Lambda 1 at 1 Mbit/s
  [help: device_specific_can_informatio].
- Give each module its number in the `CAN Devices` tab: `Find Devices`, choose the parameter and bit rate, `Send`,
  then power cycle the module, not the ECU. Program one at a time and the one for Lambda 1 last, because every new
  module answers as Lambda 1. Modules with mixed bit rates on one bus: none of them appears [help: usercansetup].
- `Exhaust Pressure` must read zero at all times when compensation is not used, otherwise the lambda value is
  corrected by a false pressure [help: device_specific_can_informatio]. Without a sensor it can read minus `BAP`:
  [lambda.md](lambda.md) section 5.
- The modules take IDs 950 to 957 (their data) and 958 (from the ECU). Heater on above 400 rpm, off below 10 rpm
  [help: device_specific_can_informatio].
- `Run When Stalled` = `Yes` heats the sensors with the engine stopped by sending 500 rpm. The custom equivalent is
  `Link CAN Lambda Transmit false speed.lcs` on ID 958 (1000 rpm) [help: device_specific_can_informatio].
- Without an engine speed message within 2 seconds of power up the module turns on by itself
  [pdf: can-lambda-manual p15]. So modules that heat with the engine stopped while `Run When Stalled` is not `Yes`
  suggest that the ECU's message on 958 does not reach them [assumed].
- The module has **no** terminating resistor [pdf: can-lambda-manual p13]. Supply: controller 7.5-20 V, sensor
  10.8-16.5 V, heater up to 8 A; measuring range 0.67 to 10 lambda [pdf: can-lambda-manual p5]. Plug: 1 Power, 2
  GND, 3 CAN L, 4 CAN H [pdf: can-lambda-manual p8]. Fuse 10 A; optional 22uF 35V capacitor on the supply
  [pdf: can-lambda-quickstart-guide p1].
- Only Lambda 1 and 2 show temperature, status and error in PCLink. For modules 3 to 8 a fault appears only as
  lambda 0 [pdf: can-lambda-manual p14, p17]; decode ID 952 to 957 for the code.

## 7. Lambda error codes

The same list applies to internal controllers and Link CAN Lambda [help: device_specific_can_informatio,
ecu_fault_codes]. The CAN Lambda manual differs: it calls all of 17 to 25 internal errors
[pdf: can-lambda-manual p17].

| Code | Meaning | Vendor's cause or check |
| --- | --- | --- |
| OFF | control off, or no CAN Lambda on this channel | settings, wiring |
| OK | no error; sent as 1 on the bus [pdf: can-lambda-manual p17] | - |
| 2-8, 12, 19-25, 27-32, 51, 52 | internal control error (51 Can't Read Switch On, 52 Can't Read Diagnostics) | not user serviceable |
| 9 | Heater Control Failure | - |
| 10-11, 15 | Calibration Error | - |
| 13 | Calibration Resistor Error | open or short in the calibration resistor circuit |
| 14 | Internal Error | hardware |
| 16 | Heated Too Long | heater, wiring; on CAN Lambdas usually a bad supply, a 22uF capacitor across the module's supply can fix it |
| 17-18 | Invalid Pump Current | very rich or lean gas, or failing sensor; lambda invalid while active |
| 26 | Battery Under Voltage | below 10.8 V, may occur when cranking |
| 33 | Open Circuit APE-IPE | pump cell loop |
| 34 | Open Circuit RE-IPE | Nernst cell loop |
| 35 | Open Circuit RComp | typical with no sensor connected |
| 36 | RComp Invalid | resistor value out of range |
| 37, 38, 39 | IPE, RE, APE Short to Gnd | wiring, sensor |
| 40 | IPE or APE Error | short or open |
| 41, 42 | MES Under Voltage, Over Voltage | shorted to ground, over 9 V |
| 43, 44 | RE Under Voltage, Over Voltage | same |
| 45, 46 | IPE Under Voltage, Over Voltage | same |
| 47, 48 | APE Under Voltage, Over Voltage | same |
| 49, 50 | Overheat Or Pump Cell (Nernst Cell) Resistance Too Low | sensor too hot or failing |
| 53 | Controller Not Found! | hardware |
| 54 | Excess Pump Current | reads more oxygen than air holds, sensor faulty |

ECU fault codes 60 and 61 (`Lambda 1/2 Signal Error`) are raised when a CAN lambda device reports an error
[help: ecu_fault_codes]; look up the number here.

## 8. CAN keypads: setup

- Up to two keypads, CANopen only, no J1939 [help: can_keypads]. Built in since G4X 6.22.8
  [help: ecu_firmware_version_information].
- Tested by Link: BLink Marine PKP-2200-SI, 2400-SI, 2500-SI, 2600-SI, 3500-SI-MT, Racepad; Grayhill 3K208.
  Selectable but untested: PKP-1500-LI, 2200-LI, 2300-SI, 2400-LI, 3500-SI; Grayhill 3K206, 3K212, 3K215
  [help: can_keypads].
- Channel mode `CAN Keypad 1` (or `CAN Keypad 2`), ID = 384 + Node Id (default Node Id 21 gives 405),
  `Transmit Rate` 50 Hz, bit rate as the keypad, often 1 Mbit/s [help: can_keypads]. The screenshot in the help
  still shows 10 Hz [img: cankeypadsetup.png]; 50 Hz became the typical rate with G4X 6.24.370 / G5 7.1.370
  [help: ecu_firmware_version_information].
- Then `CAN` > `CAN Keypads` > `CAN Keypad 1` > `Keypad Model` in the ECU settings. The button settings appear only
  after the model is chosen [help: can_keypads].
- A keypad not bought from Link needs `CAN Devices` > `Find Devices` > `Configure Device` >
  `Send Default Coms Setup`: heartbeat off, periodic state transmission on at 1500 ms, boot-up message off, active
  at power up, demo mode off. The 1500 ms period keeps the inputs inside the ECU's 2 second timeout
  [help: can_keypads, can_inputs_outputs]. Bit rate, Node Id, colours and brightness stay as they are.
- `Change Brightness Input` switches backlight and key brightness, 0-63, between two sets, and two colours. Blink
  Marine only. The power-up level comes from the keypad's own configuration [help: can_keypads].

## 9. CAN keypads: button functions

| Function | Drives | Behaviour [help: can_keypads] |
| --- | --- | --- |
| `Simple Button` | a CAN DI | `Input On LED State` is shown while the DI is active |
| `Table Button` | a CAN DI | LED state from a table of any runtime (`LED Parameter`). The axis is fixed; decimals are rounded down |
| `Increment Button` | a CAN Analog | + 1 on **release**; held 1.5 s resets to 0; a press at `Max Value` returns to 0 |
| `Up/Down Button` | a CAN Analog | + 1 or - 1 on **press**; stops at 0 and at the max; both pressed together, and power up, give `Initial/Reset Value`. Both buttons must be on the same keypad |

- `Reset Input`: when it becomes active, a DI goes inactive, an Increment value goes to 0, an Up/Down value goes to
  `Initial/Reset Value` [help: can_keypads].
- A button is momentary unless the CAN DI latch is on (see [can.md](can.md)).
- Test a mode switch in a log with the `CAN Analog` value, not with the LED: the LED only shows what the table
  says.

## 10. CAN keypads: LED states

| Value | Blink Marine | Grayhill | Value | Blink Marine |
| --- | --- | --- | --- | --- |
| 0 | Off | none | 8 | Flashing Red |
| 1 | Red | left | 9 | Flashing Green |
| 2 | Green | middle | 10 | Flashing Blue |
| 3 | Blue | right | 11 | Flashing Yellow |
| 4 | Yellow | left and middle | 12 | Flashing Cyan |
| 5 | Cyan | right and middle | 13 | Flashing Violet |
| 6 | Violet | left and right | 14 | Flashing White |
| 7 | White | all three | | Grayhill: 8 to 14 = none |

Source [help: can_keypads].

## 11. Link Razor PDM

- ECU side: channel mode `Link Razor PDM`, a free ID with the next 8 also free, 20 Hz, up to four PDMs on one
  channel [help: link_razor_pdm_can].
- PDM side (PDMLink, `CAN Setup` > `CAN Channels`) [help: link_razor_pdm_can]:

| PDMLink channel mode | Purpose | ID | Rate |
| --- | --- | --- | --- |
| `CAN Function` | receive the CAN Aux states | ECU ID | None |
| `IO Status Stream` | send pin status and current | ECU ID + 1, + 3, + 5, + 7 for PDM 1 to 4 | 20 Hz |
| `Keypad Counts` | send the PDM's keypad values | ECU ID + 2, + 4, + 6, + 8 | 20 Hz |

- To drive a PDM output: assign the ECU function to a `CAN Aux`, then in PDMLink assign that CAN Aux to a CAN
  Function and that to an output [help: link_razor_pdm_can].
- To use a PDM input in the ECU: `CAN` > `PDM 1` (to 4), set the ADIO or Keypad Function to an unused `CAN Freq`,
  `CAN An` or `CAN DI`. Only ADIO 5-8 work as frequency inputs. A Keypad Function on a `CAN DI` is active at a
  value of 1 or more [help: link_razor_pdm_can].
- Both ends at one bit rate, often 1 Mbit/s [help: link_razor_pdm_can].

## 12. Link DI Driver

Up to three drivers on one channel, mode `Link DI Driver`. The ID is free but the next two must be free too, and it
must match the driver; bit rate as the driver, often 1 Mbit/s [help: di_driver_can]. The ECU only receives status
according to this page; injector and pump drive settings are made in the driver's own `DI Link` software
[web: kb-di-driver-4-configuration]. Fault code 123 `DI Driver Fault` means one of them reports a fault
[help: ecu_fault_codes]. PCLink's display limits flag DCDC% at 85 (warning) and 95 (error), temperature at 70 and
90 deg C [pclink: DefaultParameterConfig.rtcr].

At `DCDC%` 100 the injectors stop operating. Over temperature and DCDC faults count in `Number of Faults` but set
no bit in the fault words [help: can_runtimes].

## 13. Stream files in the PCLink CAN folder

53 files, all `.lcs`, names only readable [pclink: CAN]. The purpose is from the help where a section above covers
the device, else from the file name.

| Files | Purpose |
| --- | --- |
| `AEM EGT 30-2224 Stream 1/2 Extended ID 47616/47617` | AEM 8 channel EGT |
| `AEM X-Series UEGO Gauge Receive` | AEM wideband |
| `CANchecked_TCCxx_1-4_id1797`, `_5-8_id1798`, `_9-10_id1799` | CANchecked EGT |
| `Configurable_Generic_Dash_Stream` | Generic Dash as an editable user stream |
| `Configurable_Generic_Dash2_Stream_1` to `_4` | Generic Dash 2 as editable user streams, one per ID |
| `DYNOLYZE Receive ID 2016`, `2017`, `2018`, `2019` | power and torque, hub RPM, engine RPM, hub torque |
| `ECUMaster Switchboard V3 Receive Stream 1 Use ID 1600`, `Receive Stream 2 Use ID 1601`, `Transmit Stream 3 Use ID 1603` | ECUMaster switch board |
| `Ecotrons ALM`, `Ecotrons ALM Dual` | Ecotrons lambda |
| `Ecumaster Egt2CAN Stream1 ID1552`, `Stream2 ID1553` | ECUMaster EGT |
| `GaugeART_CAN_Gauge_Extra_ID49` to `ID55` | the Gauge Extra stream as editable user streams |
| `Haltech_IC7 Receive AVI1-4 ID 832`, `AVI5-8 ID 833`, `AVI9-10 ID 834`, `SPI1-4 State ID 835`, `SPI1-4 Frequency ID 836`, `Buttons and DPIs ID 1667` | IC7 and IC-10 inputs |
| `Haltech_TC8_1to4_id730`, `_5to8_id731`, `Haltech_TCA4_A_id716`, `_B_id717`, `Haltech_TCA8_1to4_id716`, `_5to8_id717` | Haltech EGT |
| `Link CAN Lambda 1 Receive`, `Link CAN Lambda 2 Receive` | custom receive on 950 and 951, built-in mode off |
| `Link CAN Lambda Current and Voltage Data CAN_V1-2-3` | the Data 0 = 51 packet to CAN Analog 1-3 [assumed: by the name] |
| `Link CAN Lambda Transmit false speed` | sends 1000 rpm on 958 |
| `Link G4X Altezza Plug-in Transmit`, `Receive`; `Link G4X JZX100 Plugin Transmit` | plug-in ECUs, see [can-vehicle.md](can-vehicle.md) |
| `Mainline CCS Dyno Lambdas Rx ID 1729`, `Mainline CCS Dyno Power & Torque Rx ID 1728` | Mainline dyno |
| `MoTeC LTC 1120`, `MoTeC LTC 1121` | MoTeC lambda |
| `Toucan CAN DI` | Toucan dash switches |

## Runtime values to log

`CAN DI 1` to `16`, `CAN Analog 1` to `16`, `CAN DI 1` to `8 Frequency`, `CAN TC Cylinder 1` to `12` with
`CAN TC Maximum`, `CAN TC Minimum`, `CAN TC Average`; `PDM 1-4 Fault & Status Flags`, `PDM 1-4 HP Out 1-4 Current`,
`PDM 1-4 Temperature`; `DI Driver 1-3 Number of Faults`, `Inj1-2A/B Faults`, `FP Faults`, `DCDC%`, `Temperature`
[help: can_runtimes]. Logs shorten them: `CAN An 1`, `CAN Freq 1`, `CAN TC 1` [web: sample-pc-log-csv].

## Flaws to look for

- Lambda 1 stays at 0 with the stream set up: the Lambda 1 input is not on `Link CAN`.
- AEM or Ecotrons devices silent: format left on `Normal`; their IDs are extended.
- Two devices write the same `CAN TC`, `CAN DI` or `CAN An`: the value flickers between two numbers
  [help: device_specific_can_informatio]. E888, vehicle modes, IC7 and keypads all start at number 1.
- Two CAN Lambda modules both left as Lambda 1.
- Keypad inputs drop to `Fault` every few seconds: periodic state transmission off or slower than 2 s.
- An Increment Button used for a map switch: a hold of 1.5 s sends the value to 0, and so does one press at the
  maximum.
- PDM currents read 0 while outputs work: `IO Status Stream` missing or on the wrong ID offset.

## Not documented

- Which `CAN TC` or runtime each `.lcs` file writes, except where stated above. Open the file in the `Streams` tab.
- Transmit rate for DisplayLink and MoTeC ADL; behaviour of a PDM output when the ECU's CAN Aux message stops (a
  PDMLink setting, outside this help).

# Link G4X and G5: pin index and moving between models

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Pin index per model
- 2. Supplies and grounds
- 3. Moving a loom or a tune between models
- 4. Flaws to look for

Full header tables, wire colours, communication connectors and shared pins: [pinouts.md](pinouts.md).
Output limits: [hardware.md](hardware.md).

## 1. Pin index per model

Made by script from the tables in [pinouts.md](pinouts.md). Read `5=B4` as channel 5 on header B, pin 4.

**Atom X**

| Signal | Channel=pin |
| --- | --- |
| `Inj` | 1=A4, 2=A3, 3=A2, 4=A1 |
| `Ign` | 1=A13, 2=A12, 3=A11, 4=A10 |
| `Aux` | 1=A21, 2=A20, 3=A19, 4=A18 |
| `An Volt` | 1=A17, 2=A22, 3=A33 |
| `Temp` | 1=A15, 2=A16 |
| `DI` | 1=A30, 2=A31 |
| `Knock` | 1=A6 |
| `Trig` | 1=A8, 2=A9 |

**Monsoon X**

| Signal | Channel=pin |
| --- | --- |
| `Inj` | 1=A4, 2=A3, 3=A2, 4=A1 |
| `Ign` | 1=A13, 2=A12, 3=A11, 4=A10 |
| `Aux` | 1=A21, 2=A20, 3=A19, 4=A18, 5=A27, 6=A26 |
| `An Volt` | 1=A17, 2=A22, 3=A33, 4=A14 |
| `Temp` | 1=A15, 2=A16 |
| `DI` | 1=A30, 2=A31, 3=A23, 4=A6 |
| `Knock` | 1=A6 |
| `Trig` | 1=A8, 2=A9 |

**Storm X**

| Signal | Channel=pin |
| --- | --- |
| `Inj` | 1=A4, 2=A3, 3=A2, 4=A1, 5=B4, 6=B3, 7=B2, 8=B1 |
| `Ign` | 1=A13, 2=A12, 3=A11, 4=A10, 5=B13, 6=B12, 7=B11, 8=B10 |
| `Aux` | 1=A21, 2=A20, 3=A19, 4=A18, 5=A29, 6=A28, 7=A27, 8=A26 |
| `An Volt` | 1=A17, 2=A22, 3=A33, 4=A14, 5=B33, 6=B15, 7=B16, 8=B23 |
| `Temp` | 1=A15, 2=A16, 3=B6 |
| `DI` | 1=A30, 2=A31, 3=A23, 4=B21, 5=B20, 6=B19, 7=B30, 8=B29 |
| `Knock` | 1=B9, 2=B8 |
| `Trig` | 1=A8, 2=A9 |

**Fury X**

| Signal | Channel=pin |
| --- | --- |
| `Inj` | 1=A4, 2=A3, 3=A2, 4=A1, 5=B4, 6=B3, 7=B2, 8=B1 |
| `Ign` | 1=A13, 2=A12, 3=A11, 4=A10, 5=B13, 6=B12 |
| `Aux` | 1=A21, 2=A20, 3=A19, 4=A18, 5=A29, 6=A28, 7=A27, 8=A26, 9=B18, 10=B26 |
| `An Volt` | 1=A17, 2=A22, 3=A33, 4=A14, 5=B33, 6=B15, 7=B16, 8=B23, 9=B24 |
| `Temp` | 1=A15, 2=A16, 3=B6, 4=B7 |
| `DI` | 1=A30, 2=A31, 3=A23, 4=B21, 5=B20, 6=B19, 7=B30, 8=B29, 9=B28, 10=B27 |
| `Knock` | 1=B9, 2=B8 |
| `Trig` | 1=A8, 2=A9 |

**Xtreme X**

| Signal | Channel=pin |
| --- | --- |
| `Inj` | 1=A4, 2=A3, 3=A2, 4=A1, 5=B4, 6=B3, 7=B2, 8=B1 |
| `Ign` | 1=A13, 2=A12, 3=A11, 4=A10, 5=B13, 6=B12, 7=B11, 8=B10 |
| `Aux` | 1=A21, 2=A20, 3=A19, 4=A18, 5=A29, 6=A28, 7=A27, 8=A26, 9=B18, 10=B26 |
| `An Volt` | 1=A17, 2=A22, 3=A33, 4=A14, 5=B33, 6=B15, 7=B16, 8=B23, 9=B24, 10=B31, 11=B32 |
| `Temp` | 1=A15, 2=A16, 3=B6, 4=B7 |
| `DI` | 1=A30, 2=A31, 3=A23, 4=B21, 5=B20, 6=B19, 7=B30, 8=B29, 9=B28, 10=B27 |
| `Knock` | 1=B9, 2=B8 |
| `Trig` | 1=A8, 2=A9 |

**Voodoo Neo 4**

| Signal | Channel=pin |
| --- | --- |
| `Inj` | 1=A4, 2=A3, 3=A2, 4=A1, 5=B4, 6=B3, 7=B2, 8=B1 |
| `Ign` | 1=A13, 2=A12, 3=A11, 4=A10, 5=B13, 6=B12 |
| `Aux` | 1=A21, 2=A20, 3=A18, 4=A26, 5=B18, 6=B26, 7=A19, 8=A29, 9=A28, 10=A27, 11=B30, 12=B29 |
| `ADIO` | 1=A14, 2=B33, 3=B15, 4=B16, 5=B23, 6=B24 |
| `An Volt` | 1=A17, 2=A22, 3=A33 |
| `Temp` | 1=A15, 2=A16, 3=B6, 4=B7 |
| `DI` | 1=A30, 2=A31, 3=A23, 4=B21, 5=B20, 6=B19, 7=A19, 8=A29, 9=A28, 10=A27 |
| `Knock` | 1=B9, 2=B8 |
| `Trig` | 1=A8, 2=A9 |

**Voodoo Neo 6**

| Signal | Channel=pin |
| --- | --- |
| `Inj` | 1=A4, 2=A3, 3=A2, 4=A1, 5=B4, 6=B3, 7=B2, 8=B1, 9=A19, 10=A29, 11=A28, 12=A27 |
| `Ign` | 1=A13, 2=A12, 3=A11, 4=A10, 5=B13, 6=B12, 7=B30, 8=B29 |
| `Aux` | 1=A21, 2=A20, 3=A18, 4=A26, 5=B18, 6=B26 |
| `ADIO` | 1=A14, 2=B33, 3=B15, 4=B16, 5=B23, 6=B24 |
| `An Volt` | 1=A17, 2=A22, 3=A33 |
| `Temp` | 1=A15, 2=A16, 3=B6, 4=B7 |
| `DI` | 1=A30, 2=A31, 3=A23, 4=B21, 5=B20, 6=B19, 7=A19, 8=A29, 9=A28, 10=A27 |
| `Knock` | 1=B9, 2=B8 |
| `Trig` | 1=A8, 2=A9 |

**Voodoo Pro**

| Signal | Channel=pin |
| --- | --- |
| `Inj` | 1=A4, 2=A3, 3=A2, 4=A1, 5=B4, 6=B3, 7=B2, 8=B1, 9=E4, 10=E3, 11=E2, 12=E1, 13=E11, 14=E10, 15=E9, 16=E8 |
| `Ign` | 1=A13, 2=A12, 3=A11, 4=A10, 5=B13, 6=B12, 7=B11, 8=B10, 9=E11, 10=E10, 11=E9, 12=E8 |
| `Aux` | 1=A21, 2=A20, 3=A19, 4=A18, 5=A29, 6=A28, 7=A27, 8=A26, 9=B18, 10=B26, 11=E14, 12=E20, 13=E15, 14=E22 |
| `An Volt` | 1=A17, 2=A22, 3=A33, 4=A14, 5=B33, 6=B15, 7=B16, 8=B23, 9=B24, 10=B31, 11=B32, 12=E12, 13=E13, 14=B14 |
| `Temp` | 1=A15, 2=A16, 3=B6, 4=B7 |
| `DI` | 1=A30, 2=A31, 3=A23, 4=B21, 5=B20, 6=B19, 7=B30, 8=B29, 9=B28, 10=B27 |
| `Knock` | 1=B9, 2=B8 |
| `Trig` | 1=A8, 2=A9 |

**Voodoo Pro V2**

| Signal | Channel=pin |
| --- | --- |
| `Inj` | 1=A4, 2=A3, 3=A2, 4=A1, 5=B4, 6=B3, 7=B2, 8=B1, 9=E4, 10=E3, 11=E2, 12=E1, 13=E11, 14=E10, 15=E9, 16=E8 |
| `Ign` | 1=A13, 2=A12, 3=A11, 4=A10, 5=B13, 6=B12, 7=B11, 8=B10, 9=E11, 10=E10, 11=E9, 12=E8 |
| `Aux` | 1=B18, 2=B26, 3=E14, 4=E20, 5=E15, 6=E22 |
| `ADIO` | 1=A21, 2=A20, 3=A19, 4=A18, 5=A29, 6=A28, 7=A27, 8=A26 |
| `An Volt` | 1=A17, 2=A22, 3=A33, 4=A14, 5=B33, 6=B15, 7=B16, 8=B23, 9=B24, 10=B31, 11=B32, 12=E12, 13=E13, 14=B14 |
| `Temp` | 1=A15, 2=A16, 3=B6, 4=B7 |
| `DI` | 1=A30, 2=A31, 3=A23, 4=B21, 5=B20, 6=B19, 7=B30, 8=B29, 9=B28, 10=B27 |
| `Knock` | 1=B9, 2=B8 |
| `Trig` | 1=A8, 2=A9 |

## 2. Supplies and grounds

| Function | G4X | G5 |
| --- | --- | --- |
| Main supply | A5 | A5 |
| Ignition switch input | none, use a `DI` if hold power is wanted | A6 |
| H-bridge supply | B5 on Fury X and Xtreme X | B5 |
| Power ground | A25, A34; with header B also B25, B34 | A25, A34, B25, B34; with header E also E7, E21 |
| Sensor ground | A24; B22 with header B | A24, B22 |
| Shield ground | A7; B17 with header B | A7, B17 |
| +5V out | A32 | A32 |
| +8V out | A6 on Storm X, Fury X, Xtreme X | none |

The ground pins are drawn as power grounds in the supply diagrams
[img: hmfile_hash_6718ffea.png, hmfile_hash_b7bada5b.png].

## 3. Moving a loom or a tune between models

All wire-in ECUs use the same A connector, and the help calls the pinout "almost identical"
[help: ecu_a_loom_compatibility]. The differences decide whether a swap works:

| Pin | Atom X | Monsoon X | Storm, Fury, Xtreme X, Voodoo Pro | Voodoo Pro V2 | Neo 4 | Neo 6 |
| --- | --- | --- | --- | --- | --- | --- |
| A6 | Knock | `DI 4` / Knock | +8V out (G4X), `Ign Sw` (Pro) | `Ign Sw` | `Ign Sw` | `Ign Sw` |
| A14 | - | `An Volt 4` | `An Volt 4` | `An Volt 4` | `ADIO 1` | `ADIO 1` |
| A18 | `Aux 4` | `Aux 4` | `Aux 4` | `ADIO 4` | `Aux 3` | `Aux 3` |
| A19 | `Aux 3` | `Aux 3` | `Aux 3` | `ADIO 3` | `Aux 7`/`DI 7` | `Inj 9`/`DI 7` |
| A20 | `Aux 2` | `Aux 2` | `Aux 2` | `ADIO 2` | `Aux 2` | `Aux 2` |
| A21 | `Aux 1` | `Aux 1` | `Aux 1` | `ADIO 1` | `Aux 1` | `Aux 1` |
| A23 | - | `DI 3` | `DI 3` | `DI 3` | `DI 3` | `DI 3` |
| A26 | - | `Aux 6` | `Aux 8` | `ADIO 8` | `Aux 4` | `Aux 4` |
| A27 | - | `Aux 5` | `Aux 7` | `ADIO 7` | `Aux 10`/`DI 10` | `Inj 12`/`DI 10` |
| A28 | CAN 1 H | CAN 1 H | `Aux 6` | `ADIO 6` | `Aux 9`/`DI 9` | `Inj 11`/`DI 9` |
| A29 | CAN 1 L | CAN 1 L | `Aux 5` | `ADIO 5` | `Aux 8`/`DI 8` | `Inj 10`/`DI 8` |

Source [help: ecu_a_loom_compatibility]; A24, A7 and all other A pins are the same on every model.

- **G4X to G5**: A6 becomes the ignition switch input. Feed it from an ignition switched +12 V source. On Storm X,
  Fury X and Xtreme X it was an 8 V output: move any sensor fed from it to +12 V or +5 V [help: power_supplies]. On
  Atom X and Monsoon X it was knock or `DI 4`: move that signal; G5 knock inputs are B8 and B9.
- **Header B, Fury X to a two-wideband Voodoo**: the Fury wideband pins B10, B11, B14, B31, B32 become `Ign 8`,
  `Ign 7`, `An Volt 14`, `An Volt 10`, `An Volt 11`. The sensor must move to header E. Fury X to Neo 4 or Neo 6 keeps
  the wideband pins (compare sections 4 and 5 of [pinouts.md](pinouts.md)).
- **Header B, CAN 2**: Fury X, Xtreme X and Storm X have it on B27 and B28; on Voodoo Pro and Pro V2 these pins are
  only `DI 10` and `DI 9`, and CAN 2 is on E5 and E6. Neo 4 and Neo 6 keep CAN 2 on B27 and B28.
- **H-bridge numbering on the same wires (B18, B26)**: `Aux 9/10` on Fury X, Xtreme X and Voodoo Pro, `Aux 1/2` on
  Voodoo Pro V2, `Aux 5/6` on Neo 4 and Neo 6.
- PCLink moves output pin assignments by itself when a G5 Voodoo Pro or G4X tune is loaded into a Voodoo Pro V2
  (added with G5 firmware 7.8.2) [help: ecu_firmware_version_information]. The help states this for that direction
  only, and for outputs only. After a swap to a Neo, go through each function's pin [assumed].

## 4. Flaws to look for

- CAN devices dead after an Atom X or Monsoon X was replaced: A28 and A29 are now auxiliary outputs, and the bus
  must move to header B, header E or the communication connector.
- G5 on a G4X loom with no life at key on: A6 has no switched feed. If +8 V sensors hung on A6, they now get
  whatever feeds A6 or nothing.
- A loom moved to a Neo without a pin check: the G4X `Aux 4` wire (A18) lands on Neo `Aux 3`, the `Aux 3` wire (A19)
  on `Aux 7` (Neo 4) or `Inj 9` (Neo 6), and `Aux 4` is now on A26. A18 and A26 are H-bridge halves, only ever driven
  high or low [help: output_limitations].
- A Fury X tune that names `Ign 7`, `Ign 8`, `An Volt 10` or `An Volt 11`: no such pins.
- `DI 9` or `DI 10` used on a Fury X or Xtreme X that also runs CAN 2.
- `Aux 13` or `Aux 14` (Voodoo Pro), `Aux 5` or `Aux 6` (Pro V2) given a job while the internal wideband of that bank
  is in use.
- CAN Low wired to pin 4 of a 4-pin WEiPU plug: that pin is a 14 V, 3 A output of the ECU
  [pdf: neo4-quickstart-guide p5].

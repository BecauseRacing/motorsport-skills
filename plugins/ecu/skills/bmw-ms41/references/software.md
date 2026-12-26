# BMW MS41: software families, files, control bytes and checksums

Contents (read only the section you need):

- Families
- Identify a file
- File order and offsets
- Which definition fits which family
- Control bytes
- Checksums
- Flaws to look for

## Families

A family is one program layout. A definition address is valid for one family only. Version names: MS41.0 = M52, MS41.1 = M52 OBD-II, MS41.2 = S52 US [wiki: Siemens MS41].

| Family | Version | Part number | Calibration text | Market | Image checked |
|---|---|---|---|---|---|
| ID41 | MS41.0 | 1429861 | 0641 | Europe | partial only |
| ID43 | MS41.0 | 7505858 | 0643 | Europe | none |
| ID59 | MS41.0 | 1429373 | 0659 | Europe | full |
| ID42 | MS41.1 | 1430144 | 0942 | US | full |
| ID60 | MS41.1 | 1437806 | 0960 | US | full |
| ID85 | MS41.1 | 1437804 | 0985 | US, E39 ORVR | none |
| ID12 | MS41.2 | 1406464 | 0912 | US, M3 S52 | full |

Source of the table: [repo: Diolum/Siemens-MS41-definitive-definitions/README.md]. "Image checked" says what was available for the offset and checksum tests on these pages.

- ID59 is the first flashable MS41.0 software; ID41 is its successor [repo: Diolum/Siemens-MS41-definitive-definitions/README.md].
- One image per family at most (two ID60). A value read from an image is that file's value, not proven stock. Engine labels on the images come from the collectors' file names.
- ID43 and ID85: definition exists, nothing on these pages was tested against a file.
- **0941** (part 1432402, Alpina B3 3.2 image): no definition fits. Not supported. Do not apply ID42 or ID60 addresses to it [bin: 0941-alpina]. Diolum lists 1432402 among early US MS41.1 programs it still lacks [repo: Diolum/Siemens-MS41-definitive-definitions/README.md].
- **MS41.3** is community firmware (SS1v2) on top of ID12, not a factory family. Not documented here. Rustle carries entries for it [rr: SHINDE1/*]. Its calibration text reads like ID12. The marker is the text "SS1" at calibration offset 0x33BB (file 0x173BB); a file that has it is not a plain ID12 [repo: CAATZ/MS41-BSL-Unbricker/ms41_variant.py]. The ID12-M3 image holds 0xFF there [bin: ID12-M3].

Disagreement on ID42 and ID85:

- MS41.1: Diolum [repo: Diolum/Siemens-MS41-definitive-definitions/README.md]; the Alpina page for 1430144 [wiki: Alpina Firmware Preservation#Alpina B3 3.2].
- MS41.0: the Rustle entry labels [rr: ID42/*] [rr: ID85/*]; the BSL Unbricker variant map [repo: CAATZ/MS41-BSL-Unbricker/ms41_variant.py].
- These pages use MS41.1: ID42 and ID85 are OBD-II software, which is what the wiki calls MS41.1. A tool that keys on its own variant map may still report MS41.0 for them.

Other part numbers in published lists:

| Part number | What the list says | Source |
|---|---|---|
| 1432401 | ID41 index 00, same calibration layout | [repo: Diolum/Siemens-MS41-definitive-definitions/README.md] |
| 1440176 | ID60 EOBD, Europe M52B25, program text 096001 | [repo: Diolum/Siemens-MS41-definitive-definitions/README.md] |
| 1405854 | ID12 index 01, program text 091201 | [repo: Diolum/Siemens-MS41-definitive-definitions/README.md] |
| 1438068 | MS41.1, ID60 entry | [repo: CAATZ/MS41-BSL-Unbricker/ms41_variant.py] |
| 1438137 | S52B32 calibration (Alpina B10 3.2) opened by the ID85 partial definition | [repo: Diolum/Siemens-MS41-definitive-definitions/README.md] |
| 1744598, 1427703, 1427704, 1744897, 1429999 | Euro MS41.0 that cannot be flashed | [web: openms41] |

Rustle uses 1438137 as the ECU id of its ID85 24 KB entry and the variant map calls it MS41.0. Treat a 1438137 file as unidentified until its axes pass the test below.

## Identify a file

Holds for all families.

| Size | What it is | Calibration text at | Program text at | Part number at |
|---|---|---|---|---|
| 24,576 | partial (calibration only) | 0x000C | not in the file | not in the file |
| 262,144, file order | full read or programmer read, ".bin" | 0x1400C | 0x6007 | 0x6025 |
| 262,144, CPU order | memory read, ".mem" | 0x1000C | 0x2007 | 0x2025 |

Addresses of the three definition variants: [repo: Diolum/Siemens-MS41-definitive-definitions/README.md]. File positions were read in the images [bin: ID59, ID42-alpina, ID60-328i, ID12-M3].

| Family | Calibration text | Program text | Last checksum slot (cal offset) |
|---|---|---|---|
| ID41 | 064101.. | 064101 (index 00: 064100) | 0x2D4A in the ID41-328i image |
| ID43 | 064301.. | 064300 | not checked |
| ID59 | 065901.. | 065900 | 0x2A92 |
| ID42 | 094201.. | 094201 | 0x354C |
| ID60 | 096001.. | 096000 (EOBD: 096001) | 0x36CE |
| ID85 | 098502.. | 098500 | not checked |
| ID12 | 091201.. | 091202 (index 01: 091201) | 0x33AE |

Text strings: [dio: ID41/*] [dio: ID43/*] [dio: ID59/*] [dio: ID42/*] [dio: ID60/*] [dio: ID85/*] [dio: ID12/*] match on these identification strings. Slots: [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]. 0941 has calibration text 09410111, program text 094100 and last slot 0x354A [bin: 0941-alpina].

Procedure:

1. Check the size. Anything else is not a plain MS41 image.
2. Read the calibration text. Its first four characters give the family.
3. In a full file read the program text too. It must belong to the same family. A mismatch is a hybrid file ([flashing.md](flashing.md)).
4. If the text says ID12, look for the "SS1" marker (MS41.3, above).
5. Never identify a partial by part number: it has none. Never identify by file name.

## File order and offsets

Holds for all families.

The board inverts one address line, so a 256 KB file in file order is the CPU image with each pair of 16 KB blocks swapped: file address = CPU address XOR 0x4000 [repo: CAATZ/MS41-BSL-Unbricker/README.md].

Calibration is CPU 0x10000-0x15FFF [wiki: Siemens MS41#Memory Layout]:

| Calibration offset | Partial | Full, file order | Full, CPU order |
|---|---|---|---|
| 0x0000-0x3FFF | same as offset | 0x14000 + offset | 0x10000 + offset |
| 0x4000-0x5FFF | same as offset | 0x10000 + (offset - 0x4000) | 0x10000 + offset |

- Definition addresses on these pages are calibration offsets (= partial file addresses).
- All Diolum table and constant addresses are below 0x3800 [dio: ID85/*], so in a file-order image add 0x14000.
- Slicing `full[0x14000:0x1A000]` does not give a partial: it loses the block at file 0x10000-0x11FFF [repo: CAATZ/MS41-BSL-Unbricker/README.md].
- Values are little endian [web: openms41].

## Which definition fits which family

| Definition | Families | Notes |
|---|---|---|
| Siemens-named XDF for 1429861 (English and German; 24 KB and 256 KB) | ID41 only | the only source of Siemens names [repo: ms4x-net/ms41/README.md] |
| Diolum RomRaider XML | ID59, ID41 (two indexes), ID43, ID42, ID60 (US, EOBD), ID85, ID12 (two indexes) | one entry each for partial, full read, memory read |
| Rustle RomRaider XML | all seven, unevenly | full for ID41, ID60, ID12; only a few dozen tables for ID59, ID42, ID85 |

MS41.0 and MS41.1 are three families each, so "a definition for MS41.1" says too little: ask for the family. A single-family file such as the ID41 XDF or an extract with ID60 alone is of no use on the others. For ID42, ID59 and ID85 take Diolum's file: Rustle's has only a few dozen tables there.

Item counts in Diolum's partial definitions: ID59 669, ID41 691, ID43 693, ID42 961, ID60 990, ID85 1001, ID12 954 [repo: Diolum/Siemens-MS41-definitive-definitions/README.md].

Addresses move between families. In the partial definitions ID41 and ID60 share 672 titles, 16 of them at the same offset. ID12 and ID60 share 938, 16 at the same offset [dio: ID41/*] [dio: ID60/*] [dio: ID12/*]. Example: "Ignition Timing - Base" is at 0x0E26 (ID41), 0x0D34 (ID59), 0x0F50 (ID42), 0x0F72 (ID60), 0x0E7E (ID12) [dio: ID60/Ignition Timing - Base].

Proof method, run it before editing any file:

1. Each axis has its element count stored directly before it: one byte for an 8-bit axis, a little-endian word for a 16-bit axis.
2. For every table of the candidate definition, compare that stored count with the definition's axis length, and check the axis values rise.
3. The right pair passes on all of them. On the five imaged families (ID41, ID59, ID42, ID60, ID12) Diolum passed with no exception, and every axis was monotonic. With a wrong Diolum definition only 10-43 % of the axes rise and at most 6 % of the stored counts fit, so the count is the sharper test [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3].

Rustle address errors found by that test and by comparison with Diolum (check any Rustle address before writing). The test finds only wrong axis addresses. It does not see a swapped axis, another valid axis, a wrong title or a wrong size: those rows were found by comparison only.

| Family | Item (Rustle title) | Error |
|---|---|---|
| ID59 | "Fuel Injection - Base", "Fuel Injection - Open Loop Enrichment", "Detection - Open Loop Enrichment", "Ignition Timing - Base", "Ignition Timing - Base - VANOS Correction" | axis 2 bytes early (0x074C and 0x0766 should be 0x074E and 0x0768) [rr: ID59/Fuel Injection - Base] |
| ID41 | "Fuel Restore - RPM" (and AC on) | axis 0x1C43 should be 0x1C44 [rr: ID41/Fuel Restore - RPM] |
| ID41 | knock window start, cylinders 2 and 3 | 0x272D and 0x26A0 are not table starts; Diolum's are 0x272E and 0x26A6 [dio: ID41/*] |
| ID41 | "Fuel Enrichment - Increasing Load - Reduction Gradient (Normal ECT)" and its "(Low ECT)" twin | addresses swapped against Diolum (0x176E, 0x1776) [rr: ID41/Fuel Enrichment - Increasing Load - Reduction Gradient (Low ECT)] |
| ID41, ID60 | "Fuel Enrichment - Increasing TPS - Initial" | wrong table: 0x18FE (ID41) and 0x1A4A (ID60) are the deactivation duration in segments. The enrichment is at 0x1968 (ID41) and 0x1AB4 (ID60) [rr: ID60/Fuel Enrichment - Increasing TPS - Initial] [dio: ID60/Fuel Enrichment - Increasing TPS - Deactivation Duration] |
| ID41, ID60 | "Ignition Retard - ASC" | load and rpm axes swapped. Load is 0x0758 (ID41), 0x08A4 (ID60); rpm is 0x075D, 0x08A9 [rr: ID41/Ignition Retard - ASC, ID60/Ignition Retard - ASC] [xdf: ip_iga_tcs__n__maf] |
| ID12 | "Ignition Retard - Fast Decreasing TPS (Closed)" | axis 0x1488, Diolum has 0x149A. The count test passes on both [rr: ID12/Ignition Retard - Fast Decreasing TPS (Closed)] |
| ID41, ID59, ID42, ID60 | "VANOS - On/Off (Heavy Throttle) (MS41.1/MS41.0)" | shown as 7x5, the table has 7 values. The other 28 cells belong to the next items: do not write them [rr: ID60/VANOS - On/Off (Heavy Throttle) (MS41.1/MS41.0)] [dio: ID60/VANOS - On/Off (Heavy Throttle) (MS41.1/MS41.0)] |
| ID60, ID12 | "Secondary Air Pump - Logic" | shown as 16 bytes, it is 8 words over coolant temperature [rr: ID60/Secondary Air Pump - Logic] [dio: ID60/Secondary Air Duration vs ECT (new)] |
| ID41 | "Nominal Idle Speed (A/T in Drive andA/C on)" | shown as one value, the table has 6 [rr: ID41/Nominal Idle Speed (A/T in Drive andA/C on)] |
| ID12 | "Closed Loop Delay XXX" | read as 8 bits at 0x00CE, Diolum has a 16-bit timer there [rr: ID12/Closed Loop Delay XXX] [dio: ID12/Lambda - Switch Monitor Timer (new)] |
| ID41 | the "MAF Plausibility Check" rpm thresholds | 0x0410 and 0x0411 are the first cells of Diolum's "Engine Speed Limiter - IACV Fault (vs TPS) (new)" [rr: ID41/MAF Plausibility Check*] |
| ID12 | "Multiplicative Fuel Learning - Minimum Load" | 0x02A7 against Diolum 0x02A6 [rr: ID12/Multiplicative Fuel Learning - Minimum Load] |
| ID41, ID60, ID12 | "Fuel Economy Gauge - Scaling Factor 2" | reads only the high byte (0x0073, 0x00AB, 0x00A7) of a 16-bit value that starts one byte earlier [rr: ID60/Fuel Economy Gauge - Scaling Factor 2] |

**Knock tables per cylinder.** At one address Rustle and Diolum name different cylinders. In memory the six tables follow the firing order, 0x44 bytes apart. Address = first address + 0x44 x slot.

| Slot | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Cylinder, Diolum and XDF | 1 | 5 | 3 | 6 | 2 | 4 |
| Rustle, threshold factor | 6 | 2 | 4 | 1 | 5 | 3 |
| Rustle, window start and end | 4 | 1 | 5 | 3 | 6 | 2 |

| First address (slot 0) | ID41 | ID59 | ID42 | ID60 | ID12 |
|---|---|---|---|---|---|
| Threshold factor | 0x2442 | 0x21C8 | 0x256C | 0x26AE | 0x240C |
| Window start | 0x25DA | 0x2360 | 0x2704 | 0x2846 | 0x25A4 |
| Window end | 0x2772 | 0x24F8 | 0x289C | 0x29DE | 0x273C |

- Use the Diolum order. The XDF for ID41 names the cylinder in each description and agrees with Diolum on all 18 tables [xdf: id_fac_knk_*, id_knkwb_*, id_knkwe_*] [dio: ID41/Knock Detection*]. Rustle is off by three slots on one set and by one slot on the other, so it contradicts itself [rr: ID60/Knock Detection*]. For the other families the order is Diolum's alone.
- Rustle has the threshold tables for ID41, ID59, ID60 and ID12, the windows for ID41, ID60 and ID12, none for ID42 and ID85.

What the tables do: [knock.md](knock.md). Units and factor traps: [naming.md](naming.md).

## Control bytes

Calibration offsets 0x0004-0x0008 are "Byte 4" to "Byte 8". Change single bits, keep the rest, then correct the calibration checksum (the first segment covers these bytes).

Values in the images (hex, Byte 4 to Byte 8):

| Image | B4 | B5 | B6 | B7 | B8 |
|---|---|---|---|---|---|
| ID41-328i | 26 | AC | 1C | 09 | 0F |
| ID59 | 26 | AC | 08 | 09 | 8F |
| ID42-alpina | 26 | AB | 14 | 09 | 25 |
| ID60-328i | 26 | EC | 14 | 09 | 1E |
| ID60-528i | 30 | EC | 14 | 09 | 26 |
| ID12-M3 | 26 | C0 | 14 | 09 | 16 |
| 0941-alpina | 26 | EB | 14 | 19 | 17 |

Rows: [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3, 0941-alpina]. The ID59 image has Byte 8 bit 7 set; Diolum names that bit "EWS removed" for ID59 itself [dio: ID59/Byte 8 - OBD / EWS (new)]. Whether it left the factory or was edited is unknown.

Bit meanings are Diolum's, read per family [dio: ID41/Byte 8 - OBD / EWS (new), ID59/Byte 8 - OBD / EWS (new), ID42/Byte 8 - OBD / EWS (new), ID60/Byte 8 - OBD / EWS (new), ID12/Byte 8 - OBD / EWS (new)]. "All" means all seven definitions, ID43 and ID85 included. Rustle publishes only raw bytes and the Byte 6 oxygen sensor switch; its text numbers bits 0-7 from the right and gives Byte 8 bit 7 as EWS delete, with an MS41.2 example (0x16 to 0x96) [rr: ID12/Byte 8].

| Byte.bit | Meaning when set | Families |
|---|---|---|
| 4.0 | A/C compressor request input not inverted | all |
| 4.1 | A/C switch input not inverted | all |
| 4.2 | A/C switch input used for idle speed (bit 3 = 0) | all |
| 4.4 | A/C pressure sensor instead of the two inputs | all |
| 4.5 | VANOS present (bits 6-7 = 0) | all |
| 5.0-5.5 | transmission code, see below | all |
| 5.6 | propagation of the stored-fault state | named for ID41, ID43, ID59 only |
| 5.7 | knock control active | all |
| 6.0 | EWS removed: external immobiliser input on the satellite (bit 1 = 0) | all |
| 6.2-6.4 | oxygen sensor setup, see below | all |
| 6.5 | CAN monitoring forced on | all |
| 7.0 | ABS/ASC interface by wires P1.12-P1.14 (bits 1-2 = 0) | all |
| 7.2 | CAN monitoring on (no ABS/ASC wire interface) | all |
| 7.3 | canister purge active | all |
| 7.4 | calibration CRC check disabled | all |
| 8.0 | MIL not driven by the OBD logic | ID42, ID60, ID85, ID12 |
| 8.1 | OBD: faster confirmation of flagged faults | ID42, ID60, ID85, ID12 |
| 8.2 | idle valve diagnosis | all |
| 8.3 | exhaust flap (DTC 52) | all |
| 8.4 | OBD-II on + EVAP leak test | ID42, ID60, ID12 |
| 8.5 | OBD-II on + purge flow test (bit 4 = 0) | ID42, ID60, ID12 |
| 8.6 | OBD-II on | ID42, ID60, ID12 |
| 8.7 | EWS removed | all |

On ID85 bits 8.4, 8.5 and 8.6 are all labelled "OBD-II on + canister purge" [dio: ID85/Byte 8 - OBD / EWS (new)].

Byte 4 values: 0x26 VANOS + A/C wired, 0x30 VANOS + pressure sensor, 0x20 VANOS no A/C, 0x06, 0x10, 0x00 the same three without VANOS [dio: ID60/Byte 4 - A/C and VANOS (new)].

Byte 5 values [dio: ID60/Byte 5 - Transmission (new)]:

| Gearbox | Plain | Bit 6 set | No knock control |
|---|---|---|---|
| manual | 0x80 | 0xC0 | 0x00 |
| automatic, EGS on CAN | 0xAB | 0xEB | 0x2B |
| auto-detection | 0xAC | 0xEC | 0x2C |

Diolum marks as stock: 0xAC (ID41, ID43, ID59), 0xEC (ID42, ID60, ID85), 0xC0 (ID12). The ID42 image holds 0xAB.

Byte 6 whole-byte values [dio: ID41/Byte 6 - O2 Feedback] [dio: ID59/Byte 6 - O2 Feedback] [dio: ID60/Byte 6 - O2 Feedback]:

| Family | 1 sensor | 2 sensors | No lambda control |
|---|---|---|---|
| ID41, ID43 (Diolum) | 0x18 auto-detect, 0x00 coded | 0x1C auto-detect (stock), 0x08 coded | 0x04 |
| ID41, ID42 (Rustle) | 0x18 | 0x1C | 0x04, experimental |
| ID59 (Diolum) | 0x00 or 0x0C | 0x08 or 0x14 | 0x04 |
| ID59 (Rustle) | 0x18 | 0x08 | 0x04, experimental |
| ID42, ID60, ID85 (Diolum) | 0x0C (marked stock) | 0x14 | none listed |
| ID12 (Diolum) | 0x0C | 0x14 (stock) | none listed |
| ID60, ID12 (Rustle) | 0x0C | 0x14 | 0x04, experimental, only in the 256 KB entries |
| ID85 (Rustle) | 0x0C | 0x14 | none listed |

Rustle rows: [rr: ID41/Byte 6 - O2 Feedback] [rr: ID59/Byte 6 - O2 Feedback] [rr: ID60/Byte 6 - O2 Feedback]. Add 0x20 for CAN monitoring. Disagreements: Diolum marks 0x0C stock for ID42 and ID60, the ID42 and ID60 images hold 0x14. Rustle gives ID42 the ID41 codes; the ID42 image fits Diolum's [rr: ID42/Byte 6 - O2 Feedback] [bin: ID42-alpina].

The "no lambda control" value on ID60 and ID12 also needs a program byte: 0x0C becomes 0x11 at file 0x2E311 (ID60) or 0x2DF95 (ID12), otherwise the DME falls back to two sensors [repo: CAATZ/BimmerStein-ECU-Tool/ecu_config.py] [rr: ID60/O2 Feedback Disable (Experimental)]. Both images still hold 0x0C there [bin: ID60-328i, ID12-M3]. A program edit needs a full write and the program checksum.

BimmerStein's configuration screen reads the same bits and credits a RomRaider "Control Bits" thread [repo: CAATZ/BimmerStein-ECU-Tool/ecu_config.py]. Where BimmerStein differs from Diolum:

- Byte 7 bit 0: BimmerStein says ASC ignition retard, Diolum the ABS/ASC wire interface.
- Byte 7 bit 7: BimmerStein says ORVR (0 = off), Diolum lists no bit 7.
- Byte 8 bit 2: BimmerStein says IACV, Diolum idle valve diagnosis. Do not clear it expecting to remove the valve function.
- Byte 8 bits 4 and 5: BimmerStein says EVAP faults (0x10 allowed, 0x20 not allowed, 0x00 disabled), Diolum names two different tests.

The same tool also installs program patches, among them Ignition Cut and Launch Control, which its manual calls highly experimental and not validated in a vehicle [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md]. They are not calibration items and no definition here shows them.

The 2048 kg/h mode of the air mass curve is a program byte too. Its offset depends on the program text, not only on the family: [load.md](load.md).

## Checksums

Three sums. What holds on which image is noted at each.

**Calibration chain** (all families, inside the 24 KB):

- The word at the start of a segment is the offset of its stored sum. The next segment starts 2 bytes after that sum. 0xFFFF ends the chain.
- CRC-16, reflected, polynomial 0xA001. Initial value = the two bytes at offset 0x0E read big endian (text "41" gives 0x3431). Stored little endian.
- 15 segments on ID41 and ID59, 16 on ID42, ID60, ID12. First segment 0x0000-0x004E (control bytes), second 0x0050-0x0064.
- All pass on every supported image; all 16 fail on 0941 [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3, 0941-alpina].
- After the last slot the area is 0xFF up to 0x5DFD; 0x5DFE-0x5E23 holds a short list of offsets.

**Boot** (file order): bytes 0x4000-0x5C13, initial value 0x4711, stored little endian at 0x5C80. Holds on all full images including 0941 [bin: ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3, 0941-alpina].

**Program** (file order): initial value big endian at 0x6066, stored at 0x6050. Run the same CRC over, in this order: 0x6100 to the end of the 0x7FFF region, 0x0000 to the end of the 0x3FFF region, then 0x20000-0x3FFFF with the two 16 KB blocks of each pair swapped. Trim trailing 0xFF from each of the three parts. Holds on the five full images of supported families, not on 0941 [bin: ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3].

BimmerStein takes the three end points from a table at file 0x634E instead of trimming: three 32-bit little-endian CPU addresses, each the first byte after its part [repo: CAATZ/BimmerStein-ECU-Tool/checksum.py]. The Unbricker trims [repo: CAATZ/MS41-BSL-Unbricker/ms41_checksum.py]. Table and trimmed end are equal in all six full images [bin: ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3, 0941-alpina]. They differ once a patch adds code behind the old end. Then use the table: added code does not extend the range the DME sums [repo: CAATZ/BimmerStein-ECU-Tool/checksum.py].

Disable switches:

| Switch | Value | Effect | Families |
|---|---|---|---|
| Byte 7 bit 4 (cal offset 0x0007, mask 0x10) | 1 | calibration CRC check off | all [dio: ID60/Byte 7 - ABS/ASC / Purge / CRC (new)] |
| file 0x605C | 0x30 | program check on | all |
| file 0x605C | 0xFF | program check off | all |

Source for 0x605C: [rr: ID60/Checksum - Program Code Section] and [repo: CAATZ/BimmerStein-ECU-Tool/ecu_config.py]. All full images hold 0x30. Only the 0941 image has the calibration check switched off.

Tools and which sums they correct: [flashing.md](flashing.md).

## Flaws to look for

- A definition applied to the wrong family: axes not monotonic, stored axis count differs, maps look like noise.
- Calibration text and program text of different families in one full file.
- Partial cut out of a full file as one straight 24 KB slice.
- A memory read (CPU order) opened with file-order addresses, or the reverse.
- A calibration edit without corrected segments: verify every segment, not only the one you touched, unless Byte 7 bit 4 is already set.
- A Rustle address from the error table above used without checking.
- A knock table edited for the cylinder Rustle names.
- An MS41.3 file handled as ID12 because its calibration text says so.
- Control byte "cleaned up" to a published stock value: compare with the file's own original first.

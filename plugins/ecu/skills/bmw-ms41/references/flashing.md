# BMW MS41: flashing and recovery

Contents (read only the section you need):

- What flashes over the K-line
- Tools and checksums
- Partial and full writes
- Byte order and family traps
- Boot sector
- Recovery
- Immobiliser and identity
- Flaws to look for

A human flashes. This page says what to check in the file and what a tool will and will not do. Families and checksum layout: [software.md](software.md).

## What flashes over the K-line

| Unit | K-line programming |
|---|---|
| Euro MS41.0 1744598, 1427703, 1427704, 1744897, 1429999 | not possible [web: openms41] |
| Units with the other, older memory version | not flashable [wiki: Siemens MS41] |
| Other units | the BimmerStein manual supports MS41.0, .1, .2 and .3 over the K-line and has no list of part numbers [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md]. Read the hardware number and check it against the rows above first |

- 1427703 is listed by Diolum as the hardware number of the first, non-flashable MS41 [repo: Diolum/Siemens-MS41-definitive-definitions/README.md].
- BMW's own programming: the flash can be updated up to 13 times, and an unprogrammed module will not let the engine start [train: 107]. Its bulletin SI 12 16 99 is titled "Reprogramming of Engine Control Module May Not Be Possible" [train: 109].
- The stock ID59 program limits K-line memory reads to 0x2FFFF [repo: Diolum/Siemens-MS41-definitive-definitions/README.md]. A DS2 full read from such a unit is not a complete backup of the program.

Normal K-line speed is 9600 baud; fast routes go up to 187,500 [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md].

## Tools and checksums

Claims are each tool's own documentation or code. None was run for these pages.

| Tool | Reads and writes | Checksums |
|---|---|---|
| BimmerStein ECU Tool | full 256 KB and 24 KB tune over K-line; MS41.0-.3 | corrects boot, program and calibration by default; can be switched off [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md] |
| BimmerStein Tuning Suite | file editor only | Save and Save As correct all three on 256 KB files; 24 KB partial supported [repo: CAATZ/bimmerstein-tuning-suite/manual/USER_MANUAL.md] |
| MS41 BSL Unbricker | bench recovery, not K-line | verifies; refuses a bad sum whose check is on; `--fix-checksums` corrects; `--force` overrides [repo: CAATZ/MS41-BSL-Unbricker/README.md] |
| pyms41 | `rom convert` (.bin and .mem) cannot run as published: it calls functions the package does not contain | its `rom checksum` command only loads the file and corrects nothing, whatever its help text says; program check is commented out [repo: OpenMS41/pyms41/pyms41/cli/rom.py] [repo: OpenMS41/pyms41/pyms41/rom_utils.py] |
| Siemens_MS41_Checksum (kimfreding) | offline corrector | boot, program and calibration [repo: kimfreding/Siemens_MS41_Checksum/README.md] |
| MS41 Quickflash | not examined | said to correct all sums including program [web: openms41] |

- Do not assume any other editor corrects the program sum. After a save, verify all three with the rules in [software.md](software.md).
- A RomRaider edit of a program byte (for example the oxygen sensor gate) changes the program sum.

## Partial and full writes

Holds for all families.

| Write | Changes | Use for |
|---|---|---|
| partial / "Write Tune" | 24 KB calibration only | maps, constants, control bytes |
| full / "Write Full" | the supported regions of the image, boot kept under separate control | program bytes (0x605C switch, 2048 kg/h air mass mode, program patches), changing software |

- "Write Tune" in the BimmerStein tool accepts a tune or a matching full ROM and programs only the calibration [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md].
- A program-region change delivered as a partial does nothing: file addresses such as 0x605C, 0x2DF95 and 0x2E311 are not in the 24 KB.
- Keep a full read and an EEPROM copy from the unit before the first write. A ROM read does not contain the EEPROM, and normal ROM flashing does not write it [repo: CAATZ/BimmerStein-ECU-Tool/docs/MS41_EEPROM.md].

## Byte order and family traps

**Order.** A ".bin" (file order) and a memory read (".mem", CPU order) differ by a swap of each pair of 16 KB blocks. A CPU-order image flashed as a file-order one gets swapped twice and bricks the DME [repo: CAATZ/MS41-BSL-Unbricker/ms41_variant.py]. Check where the calibration text sits ([software.md](software.md)) before handing a file over.

**What the wrong order looks like in an editor.** The other order has empty flash (FF) where the calibration is expected. A file-order entry on a memory read then shows the end of every number format: 349.52 ms in all fuel cells, about 72 deg in all spark cells, 8160 rpm on every limiter. That is no lock and no blanked map. A value saved through such an entry lands 0x4000 too high, in empty flash (an offset of 0x2000 or more: behind the calibration). It reads back as written, does nothing, and the sums stay right; `ms41_bin.py info` lists such bytes. Take the entry for the order of the file, or turn the file with `ms41_bin.py apply --order file`. [dio: ID60/Fuel Injection - Base, ID60/Ignition Timing - Base, ID60/Engine Speed Limiter (Hard Limiter)] [assumed: FF through the scalings]

**Partials come in one layout.** The 24 KB tune is in CPU/DS2 order (memory 0x10000-0x15FFF). A slice of 0x14000-0x19FFF cut from a .bin is not a partial [repo: CAATZ/MS41-BSL-Unbricker/README.md]. Cut it with a tool or join the two pieces as in [software.md](software.md).

**Family mix.** Program and calibration must be the same family.

- MS41.0/.1 program with MS41.2/.3 calibration, or the reverse, bricks the DME [repo: CAATZ/MS41-BSL-Unbricker/ms41_variant.py].
- The BimmerStein tool blocks mixed program/calibration files from normal flashing [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md].
- The Unbricker refuses a calibration whose variant differs from the DME's; a blank DME has nothing to compare and is accepted [repo: CAATZ/MS41-BSL-Unbricker/README.md].
- The guard compares versions, not families [repo: CAATZ/MS41-BSL-Unbricker/ms41_variant.py]. Its map puts ID41, ID59, ID42 and ID85 under MS41.0, ID60 under MS41.1, ID12 under MS41.2.
  - A mix among ID41, ID59, ID42 and ID85 passes without a word, although their addresses differ.
  - The program side is read from the part number. 1430144 (ID42) and 1437804 (ID85) are not in the map, so with such a program no mix at all is reported.
  - Compare the four-character family yourself.

A conversion to another version is a full write with matching program and calibration, not a calibration write.

## Boot sector

- The lower 32 KB (CPU 0x00000-0x07FFF: boot loader, identity fields, immobiliser data) can only be written from 0xFF once in normal operation. The wiki first says a programmed byte can only be changed with the chip desoldered, then notes that a solderless method exists since 2026, the BimmerStein tool [wiki: Siemens MS41#Memory Layout]. The bootstrap route below also writes this region in circuit [repo: CAATZ/MS41-BSL-Unbricker/README.md].
- Boot-region writes in the BimmerStein tool need a separate confirmation; an interrupted one can leave the DME unbootable [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md].
- BimmerStein "Write Full" of a TOP-marked image with "Write boot" off keeps the 8 KiB boot region and identity of the unit [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md].
- A tune never needs a boot write.
- On a 28F200 the hardware-locked boot block unlocks with the same 12 V that programming needs on this board [repo: CAATZ/MS41-BSL-Unbricker/README.md].

## Recovery

What exists, in general terms:

| Situation | Route |
|---|---|
| write failed, tool session still open | the tool's retry. Keep ignition on, do not reconnect or change baud [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md] |
| DME no longer answers on the K-line | the C166 bootstrap loader over test points on the board (not connector pin 88). Works with a corrupt, cross-flashed or blank chip [repo: CAATZ/MS41-BSL-Unbricker/README.md] |
| no bootstrap contact either | flash chip desoldered, read and written in a programmer [wiki: Siemens MS41#Memory Layout] |

Before a recovery write: the right chip family (Intel needs 12 V, AMD/JEDEC must not get it), a file-order reference of the right family, and a dry run. The Unbricker does nothing to the DME without `--arm` [repo: CAATZ/MS41-BSL-Unbricker/README.md].

## Immobiliser and identity

- MS41 works with EWS2 (EWS II); the engine-side number is the DME ISN [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md] [train: 100]. The immobiliser sends the number at each ignition on, and it must match before the DME releases the engine [train: 100]. Control bits 8.7 (EWS removed) and 6.0 (external immobiliser input) change what the software expects ([software.md](software.md)).
- The BimmerStein tool has an EWS2 alignment function and VIN editing [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md]. Their use is outside these pages.
- Swapping in another unit or a foreign full image changes identity data as well as software.

## Flaws to look for

- File of the wrong size or order: check calibration and program text positions.
- Full image whose program text and calibration text name different families.
- Calibration sum stale after an edit; program sum stale after a program edit; 0x605C set to 0xFF to hide it.
- A knock or fuel tune judged with old learned values: the BimmerStein tool can read fuel and knock adaptations and reset selected ones [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md]. Reset them after the write.
- A tune delivered as a full image with someone else's program and identity: deliver the 24 KB partial instead.
- A program patch "applied" by a partial write.
- A unit on the non-flashable list booked for K-line work.

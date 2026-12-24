# BMW MS43: flashing, checksums and recovery

The agent prepares files. The human flashes.

Contents (read only the section you need):

- Full and partial images
- Tools
- K-line or boot mode
- Updating old software
- Checksums
- Immobiliser
- Recovery after a failed write
- Flash emulators
- To MS43X001 and back
- Flaws to look for

## Full and partial images

| Image | Size | Covers | Software |
| --- | --- | --- | --- |
| full | 524,288 bytes | whole flash | MS43, MS43X001, MS42 |
| partial | 65,536 bytes | full 0x70000-0x7FFFF, stored from 0 | MS43, MS43X001 |
| partial | 32,768 bytes | full 0x48000-0x4FFFF, stored from 0 | MS42 |

[wiki: Siemens MS43#Memory Layout; wiki: Siemens MS42#Memory Layout; xdf43: *; xdf42: *]

- Maps, limits and switches live in the partial. [wiki: First steps and requirements]
- A full write is needed when program bytes change: patchlist features, a software
  version change, MS43X001, extended load. [wiki: First steps and requirements; wiki: Siemens MS43 Extended Load Limit]
- MS4x Flasher can take a full file and write only its calibration ("write partial").
  This keeps one file per car. [wiki: MS4x Flasher#Write To ECU]
- That shortcut is wrong when the file's program part differs from the DME's, for
  example after adding a patch. Write full then.
  [assumed: the flasher skips program code; compare with the last full write]
- Never put a calibration of one software version on another: the engine does not start.
  [wiki: First steps and requirements]
- Extended load: never combine its full file with a stock partial, or the reverse.
  Nothing checks it. [wiki: Siemens MS43 Extended Load Limit]

## Tools

| Tool | Link | Reads / writes | Checksums |
| --- | --- | --- | --- |
| MS4x Flasher | OBD (K-line, DS2) | 64 KiB in about 20 s, 512 KiB in about 120 s | corrects all while writing, also fixes local files |
| JMGarage Flasher | boot mode only | 512 KiB only, includes boot section | none |
| MS43 Tuner, desktop | logging, file editing | writes no flash; live values go to RAM | its author leaves correction to MS4x Flasher |
| MS43 Tuner, Android | OBD | experimental calibration write and full recovery | see its docs |
| WinKFP | OBD, BMW factory data | BMW program and data sets by ZUSB number | factory files |

[wiki: Flashing Tools; wiki: MS4x Flasher; repo: raph559/MS43_TUNER/README.md; wiki: Firmware Finder]

MS4x Flasher also does: DTC read and clear, adaptation reset, DS2 command sender, EWS
sync and reset (beta, not always working). It runs on Windows and Linux and needs a
licence file tied to the computer's hardware ID. It supports MS42, MS43 and some gearbox
controllers.
[wiki: MS4x Flasher]

- MS4x Flasher settings can switch off checksum correction and the low voltage check.
  Voltage dropping in a write resets the DME and can force a boot mode recovery.
  [wiki: MS4x Flasher#Settings]
- The Chipster MSS5X flasher can compute the program checksum wrongly.
  [wiki: TunerPro MS43 Community Patchlist]
- WinKFP: the wiki's ZUSB list has an MS43 heading with no entries, so no ZUSB number
  here is sourced. [wiki: Firmware Finder#Siemens MS43 M54]

Cable: an INPA style K+DCAN USB cable with OBD pins 7 and 8 joined (switch or solder).
[wiki: How to connect#Communication Hardware, How to connect#INPA K+DCAN Communication Issues]

## K-line or boot mode

| | OBD (K-line) | Boot mode |
| --- | --- | --- |
| Boot section | not written; a full read omits a small area with the ECU keys | read and written |
| Safety checks | bootloader verifies program and calibration | none |
| Needs | ignition position 2 | DME out, lid off, CPU pin grounded |

[wiki: How to connect#OBD Programming, How to connect#Boot Mode Programming; wiki: Flashing Tools]

Boot mode is needed for:

- a 1:1 backup including the boot section
- recovery of a DME that does not answer over OBD
- a DME that is read-locked against DS2 reading
- immobiliser data, VIN, a modified bootloader, or resetting the ambient sensor learning

[wiki: How to connect#Boot Mode Programming; wiki: MS4x Flasher#Read From ECU; wiki: Siemens MS43#Ambient Pressure Sensor Detection]

Everything else, including a software version change, works over OBD.
[wiki: TunerPro MS43 Community Patchlist; wiki: How to connect#Up- / Downgrading Software Version]

**Never use a boot mode tool to write a 512 KiB file that was read over OBD.** The missing
area is then deleted from the DME, and only an earlier boot mode backup restores it.
[wiki: How to connect#Boot Mode Programming]

Boot mode entry (the human does this):

1. Power off. Ground C167 pin 104 (P0L.4) at the test pad left of the pin.
2. Power up, hold the ground about 10 s, remove it, then connect with the tool.
3. A pin left grounded corrupts reads and writes. Check a read: bytes 0x00, 0x04,
   0x08 and 0x0C must all be 0xFA.

Set the cable's COM port latency timer to 16 ms.
[wiki: How to connect#Boot Pin Location, How to connect#How to connect, How to connect#Boot Mode Programming; wiki: WTF is boot mode?]

Bench power and K-line: +12 V on X60001 pins 1, 7, 8; ground on 4, 5, 6; K-line on
pin 3, or X60004 pin 32 if pin 3 gives trouble. [wiki: How to connect#K-Line Connection]

## Updating old software

Target 430069 (MS43) or 0110C6 (MS42). These are what the patchlists and public files
support. [wiki: First steps and requirements; patch43: *; patch42: *]

1. Full read of the car. Keep it untouched.
2. Take the stock 430069 (or 0110C6) full file for the engine and market
   ([hardware.md](hardware.md)).
3. Write it as a 512 KiB file over OBD. The boot section, with VIN and ISN, stays.
   [wiki: How to connect#Up- / Downgrading Software Version]
4. Redo the tune (below). Then clear adaptations and let variants relearn.
   [assumed: stored adaptations belong to the old calibration]

What must be redone:

- Calibration changes, carried over by item name and physical value with the 430069
  definition. Addresses move: from 430066 to 430069 only 435 of 3,732 common items
  keep their address. Never paste bytes or a partial across versions.
  [xdf66: *; xdf43: *]
- Items that the newer software added or removed ([software.md](software.md)).
- Program patches, from the patchlist for 430069. [patch43: *]
- Log definition: the ADX must match the software and the logging patch.
  [wiki: Logger Definition Files]

One trap: a DME that carries an old boot mode "EWS delete" for 430056. Write the car's own
original back in boot mode before flashing 430069. Without that step, the engine may not start
after the update from the modified 430056 file by Daniel_F (the sources say both "won't crank"
and "non starting"). There are two ways out: an unmodified 430069 in boot mode, or the
patchlist entry `Daniel_F. 430056 Update Fix`. Use the patch only on a DME that held that file
and only when it does not start. In boot mode a public 430069 also replaces VIN and ISN: take
0x00000-0x0FFFF from the car's own original read, or use the patch if that read does not exist.
[assumed: from the memory layout, see [Recovery](#recovery-after-a-failed-write)]
[wiki: TunerPro MS43 Community Patchlist#Daniel_F 430056 Update Fix; patch43: Daniel_F. 430056 Update Fix]

Public stock files hold no valid VIN. That matters only for a boot mode write.
[wiki: Firmware Files]

## Checksums

A wrong checksum stops the engine from starting. [wiki: Siemens MS43#Checksums]

CRC16 (MS43, MS43X001, MS42):

| Area | MS43 stored at | MS42 stored at |
| --- | --- | --- |
| boot | 0x3C24 | 0x3C24 |
| program | 0x6FDE0 | 0x50306 |
| calibration | 0x73FE0 | 0x4FEE0 |

[wiki: Siemens MS43#Checksums; wiki: Siemens MS42#Checksums]

How the program and calibration CRCs are built [assumed: recomputed with our own script;
every program CRC of 39 public images matched and 38 calibration CRCs, the one failure
being a stock MS43 image; a flasher's correction log would confirm]:

- CRC-16, polynomial 0xA001 reflected, no final XOR.
- At the descriptor: u16 stored CRC, u8 range count, then that many (start, end) u32
  pairs, little-endian, end included. Mask addresses with 0x7FFFF to get file offsets.
- Seed: a little-endian u16 made of two ASCII bytes of an ID string. MS42: at 0x4800C
  (calibration) and 0x50032 (program). MS43: at the u32 pointers stored at 0x6ED5A
  (calibration) and 0x6ED42 (program).

A calibration mismatch means bytes changed or another tool wrote them, not that the
file is bad.

MS43 also has two 32-bit additive sums over the monitoring parameters: program at
0x6FDAE, calibration at 0x72FFC. They lie inside the CRC areas, so correct them before
the CRCs. [wiki: Siemens MS43#Checksums]

- Editing a monitoring item (the wiki's example is `ip_pvs_isa_isapwm__isapwm`) needs the
  calibration addition sum corrected. MS4x Flasher does this.
  [wiki: Siemens MS43#Idle Control Valve Delete]
- `scripts/ms43_bin.py apply` corrects the calibration sum and then the calibration CRC. The
  rules were reproduced on 430069 and MS43X001 (MS42: CRC only, it has no such sum). For other
  MS43 versions it writes them only if its calculation gives the values stored in the input
  file, else it says so. [assumed: recomputed; the flasher's correction log would confirm]
- It never changes the program area. After a program patch, the program sum and CRC must come
  from MS4x Flasher. `info` shows every sum and CRC, stored and calculated, except the boot CRC.

Disabling the calibration checksums (factory bypass, for old tools that cannot correct):

- The `Checksum Bypass` patch changes two program bytes (0x6FFB0 to A8, 0x63595 to 94),
  the calibration word at 0x73FFE (to FFFF) and `lc_swi_cal_mon_cks` at 0x70E07 (to A5,
  165). Both sections must be written together.
  [patch43: Checksum Bypass; xdf43: lc_swi_cal_mon_cks]
- Writing an unpatched calibration afterwards gives a permanent checksum error.
  [wiki: TunerPro MS43 Community Patchlist#Checksum Bypass]
- It does not disable program or boot checksums. With MS4x Flasher it is not needed.
  [wiki: TunerPro MS43 Community Patchlist#Checksum Bypass]

## Immobiliser

The DME is paired with the EWS3 module by a secret code (ISN) stored in the boot section,
with rolling codes. Writes over OBD leave it in place. MS43X001 has the immobiliser
check removed. For stock 430069 an immobiliser bypass patch exists
(`Immobilizer Bypass`). It changes program bytes and `c_abc_inc_tout_imob`, so write the
full file. A boot mode write of another DME's file replaces the ISN
and desyncs the car. [wiki: How to connect#Up- / Downgrading Software Version; wiki: MS43X Custom Firmware#Immobilizer; patch43: Immobilizer Bypass]

## Recovery after a failed write

| State | Action |
| --- | --- |
| OBD write failed or interrupted | power cycle the DME, write again over OBD |
| no OBD answer, also after a power cycle and a new try | boot mode: read first, then write the car's **own boot mode backup**. None made: see below. Never a public file or an OBD read as it is |
| boot mode write failed (laptop died, tool hung) | power down, enter boot mode again, write again |
| does not start, checksums suspect | correct the file with MS4x Flasher, write again |

[wiki: How to connect#OBD Programming, How to connect#Boot Mode Programming, How to connect#How to connect; wiki: MS4x Flasher#Checksum Correction]

A boot mode write replaces the whole flash. A public file has no valid VIN and not this car's
ISN. An OBD read lacks the area with the DME's keys, and writing it in boot mode deletes them
for good. [wiki: How to connect#Boot Mode Programming, How to connect#Up- / Downgrading Software Version; wiki: Firmware Files]

**No boot mode backup exists.** A failed OBD write does not touch the boot section, so the
keys are still in the DME. [wiki: How to connect#OBD Programming]

1. Read the DME in boot mode before any write. Check that bytes 0x00, 0x04, 0x08 and 0x0C are
   0xFA, else read again. Keep this file untouched: it is now the only copy of the keys.
   [wiki: How to connect#How to connect]
2. Build the file to write: 0x00000-0x0FFFF from this read, 0x10000-0x7FFFF (program and
   calibration) from a good full file of one software version. An OBD read of this car or a
   public file will do for that part: the blocked area and the VIN lie in the boot section.
   The same split holds for MS42. [wiki: Siemens MS43#Memory Layout; wiki: Siemens MS42#Memory Layout]
   [assumed: from the memory layout, no source describes the merge / compare the first 64 KiB with the read]
3. Correct the checksums of the merged file with MS4x Flasher, the boot mode tool does not.
   Then write it. [wiki: MS4x Flasher#Checksum Correction]
4. A tool that writes only from 0x10000 up needs no merge, but keep the read of step 1.
   JMGarage handles 512 KiB only. [wiki: Flashing Tools]

If an OBD read or another DME's file was already written in boot mode, the keys are gone.
Only an older boot mode backup brings them back; without one the DME must be paired with the
EWS again. [wiki: How to connect#Boot Mode Programming, How to connect#Up- / Downgrading Software Version]

JMGarage may show "not responding" while it is still working. Wait.
[wiki: How to connect#How to connect]

## Flash emulators

Live tuning on stock software means emulating the whole flash; the DME has too little
free RAM to hold the calibration. [wiki: Live Tuning Options]

- Devices named for MS43: Flash Online (CobraRTP), Siemens Online (JMGarage, beta),
  OLS300 (EVC). [wiki: Live Tuning Options]
- The DME must run with all checksums off and the immobiliser bypassed.
  [wiki: Live Tuning Options]
- The MS4X site has emulation-only files with that done, for 430069 and 0110C6, and a
  patchlist to convert your own file (update it to that version first). Do not leave such
  a file in a car as the final tune. [wiki: Flash Emulator Firmware] [assumed: with checks off nothing catches a corrupt file]

MS43X001 alternative: an overlay by a third party copies chosen maps to RAM and takes
edits over K-line (MS43 Tuner). The values are lost at power off until written to
flash. [repo: raph559/MS43_TUNER/README.md]

## To MS43X001 and back

To MS43X001 (from stock or patched 430069):

1. Full read, keep it.
2. Start from the MS43X001 full file for the engine and market; only some variants have
   one ([hardware.md](hardware.md)). [bin: MS43_MS43X001_*]
   The E46 M54B22 image is faulty as published: the MAF table reads four times too much air, 22 load items
   stand at twice the stock load and VE table 1 is a copy of table 8. Correct them before the first start:
   [ms43x.md](ms43x.md#errors-in-the-published-images).
3. Carry over your changes by physical value with the MS43X001 XDF. Patchlists do not
   apply. [wiki: MS43X Custom Firmware#Downloads]
4. Write 512 KiB over OBD. Use the MS43X001 XDF and ADX from then on.
   [wiki: MS43X Custom Firmware#Downloads]

Before step 3, know that: [xdf43: *; xdf43x: *]

- 150 stock item names are gone (VO tables, `ip_ti_tco_*` fuel time maps, cam and
  ignition maps under old names) and 181 are new (VE, AFR target, boost, flex).
- 3,594 names are common, but 163 of them convert differently. 146 load and airflow
  items have double the factor, so copied raw bytes read twice as high. The MAF table
  has four times the factor (4096 kg/h scale), so its raw bytes read four times as high.
- Ambient and MAP pressure items read in kPa, not hPa.
- `ip_ti_add_dly__vb` has another factor (0.032 against 0.042667): the same bytes show
  a different dead time. Check [injectors.md](injectors.md) before copying it.

Feature setup is in [ms43x.md](ms43x.md). Hardware work is in [hardware.md](hardware.md).

Back to stock: write a stock 430069 full file, or the car's first read, over OBD, and go
back to the 430069 XDF and ADX. The boot section was never touched, so the immobiliser
data is still there. [wiki: How to connect#OBD Programming] [assumed: not tested on a car]

## Flaws to look for

- A file for a boot mode write whose first 64 KiB do not come from a boot mode read of this DME.
  [wiki: How to connect#Boot Mode Programming]
- A calibration or partial from another software version than the program.
  Check the ID at 0x70008 and 0x70042. [bin: MS43_MS430069_*]
- A 64 KiB file opened or flashed as a full one, or an MS42 32 KiB partial on MS43.
- Patch bytes present in a full file but only the partial was flashed: the feature does
  nothing. [assumed: inference from partial writing]
- Only part of the checksum bypass present (0x6FFB0, 0x63595, 0x73FFE,
  `lc_swi_cal_mon_cks`).
  [patch43: Checksum Bypass]
- Extended load program with a stock partial, or the reverse: every load value is off by
  a factor of two. [wiki: Siemens MS43 Extended Load Limit; xdf43: ip_maf_1_diag__n__tps_av; xdf43ext: ip_maf_1_diag__n__tps_av]
- A file with bad checksums about to go to a boot mode tool, which will not fix them.
  [wiki: First steps and requirements#Checksum correction]

# BMW MS45: flashing, checksums and recovery

The agent prepares files. The human flashes.

Contents (read only the section you need):

- Which files there are
- Tools
- OBD or BDM
- Take a full backup
- Write a calibration
- Write a program
- Match flash and MPC
- Checks before a file leaves you
- Checksums and signature
- The 2048 kg/h patch in the MPC file
- Immobiliser
- Recovery
- Flaws to look for

## Which files there are

Both MS45.0 and MS45.1.

| File | Bytes | Written by a normal tune |
| --- | --- | --- |
| calibration ("116K", "tune", "partial") | 118,784 | yes |
| external flash ("1024K", `_Flash`) | 1,048,576 | no, only its 0x40000-0x5CFFF part |
| CPU flash (`_MPC`) | 458,752 | no |

[repo: terraphantm/MS45-Flasher/README.md]; [bin: 4560BO00S0LA2B, 4570LO00S01J2R]

All maps, limits and switches are in the calibration. A program write is needed for another software version or for a program patch only. Memory map: [hardware.md](hardware.md).

## Tools

Both. What the sources say; nothing was tested.

| Tool | Way in | Can do | Checksums |
| --- | --- | --- | --- |
| MS45 Flasher (open source) | OBD, INPA cable | read and write calibration and program | calibration CRC, program CRCs, signatures. **Not the monitoring sum** |
| Bimmer Tuning Tools MS45 Quickflash | OBD, FTDI cable | read and write partial and full, logging, fault codes, adaptations, EWS delete | not stated |
| Frieling Racing | OBD, own adapter | for licensed tuners; own `.mod` files | CRC only, not the monitoring sum |
| bimmerlabs.com | makes a `.0da` for WinKFP | turns a `.bin` into a BMW data file | all |
| WinKFP | OBD, BMW data files | factory program and calibration by assembly number | factory files |
| Renovelo ByteTuner | OBD | edits and flashes own tunes, updates the program; no `.bin` | all |
| BimTun BimmerFlasher | Android | flashing for MS41 to MSV70 | not stated |
| BDM100 | port on the board | "full access to all of the onboard flash", DME on the bench | none by itself |

[wiki: Siemens MS45#Flashing software]; [wiki: Siemens MS45#Tuning software]; [repo: terraphantm/MS45-Flasher/README.md]; [repo: terraphantm/MS45-Flasher/MS45 Flasher/Checksums_Signatures.cs]. "None by itself" is [assumed: BDM is raw access / the tool's manual].

MS4x Flasher and JMGarage Flasher are for MS42 and MS43. Do not use them here [wiki: Flashing Tools].

The MS45 Flasher README says it corrects checksums. Its source corrects the CRC and signs, and has no code for the monitoring sum. So correct that sum in the file first: `ms45_bin.py apply` does it, also for a file that already came with a wrong sum. See Checksums and signature.

## OBD or BDM

Both.

| | OBD | BDM |
| --- | --- | --- |
| DME stays in the car | yes | no, opened on the bench |
| Needs a working boot program in the DME | yes | no |
| Signature | must be valid, or the DME refuses the new data [wiki: Siemens MS45#Checksums and Signatures] | not checked while writing [assumed: raw access / a bench test] |
| CRC and monitoring sum | must be right | must be right |
| Writes 0x00000-0x3FFFF (boot, car data) | MS45 Flasher: never | yes |
| Use for | every tune | recovery, a dead DME |

The BDM port has a 1.27 mm pitch [wiki: Siemens MS45 PCB Components#7. BDM Port]. The wiki says BDM gives access to all flash of the DME [wiki: Siemens MS45#Flashing software]. Read the MPC flash too and check that it has 458,752 bytes.

MS45 Flasher setup [repo: terraphantm/MS45-Flasher/README.md]; [repo: terraphantm/MS45-Flasher/MS45 Flasher/App.config]:

- Windows, .NET 4.5.2, an INPA cable with its latency set to 1 ms.
- Edit `MS45 Flasher.exe.config`: `Port` (default COM1), `ecuPath` (default `C:\Ediabas\Ecu`), `defaultSGBD` (default `D_MOTOR.GRP`).
- It needs `MS450DS0.prg` or `10MDS45.prg` from the BMW data files. The author tested mostly with `MS450DS0.prg`. If the group file does not resolve, enter that name as `defaultSGBD`.
- "Security Access Denied" or "Erase failed" on the screen does not stop the program: it goes on to the next step. Judge a write by the last message and by a read-back [repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs].
- E60 DMEs talk at 115200 baud from the start. The others start at 9600 and are raised to 115200 for reading and flashing [repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs]. A cable that identifies the DME but fails at the first read is a cable or latency problem at the higher speed [assumed: the speed changes at that point / try another cable].

## Take a full backup

Both. Do it once per DME, before the first write.

1. "Ident DME". Note hardware reference, data reference and programming status.
2. Tick "full binary", then "Read DME".
3. Save **both** files: `_Flash` and `_MPC`. One without the other cannot restore the DME [repo: terraphantm/MS45-Flasher/README.md].
4. Check sizes: 1,048,576 and 458,752 bytes.
5. Check that the number at 0x60310 of the flash file is 500 higher than the one at 0x100 of the MPC file.
6. Run `python scripts/ms45_bin.py info FILE` on the flash file: calibration CRC, monitoring sum and signature must be right. A read with a wrong CRC is a bad read or an edited car. Read again and compare the two files byte by byte.
7. Cut out 0x40000-0x5CFFF as the 116K file for the tune.

The full read holds the car's own data below 0x20000. Do not pass it on as a "stock file".

## Write a calibration

Both. With MS45 Flasher [repo: terraphantm/MS45-Flasher/README.md]; [repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs]:

1. "Ident DME", "Load File", "Flash Tune".
2. With "full binary" off it accepts 118,784 to 131,072 bytes. A full file needs "full binary" ticked and an MPC file loaded too. "Flash Tune" then takes only 0x40000-0x5CFFF of it.
3. With a 116K file it compares 12 characters at +0x10 (for example `0044560BO00S`) with the software in the DME. On a mismatch it only asks. **Answer no.** The calibration belongs to another program and every map lands at a wrong address. **With a full file this test does not run**: only the hardware number of the program is compared. So write tunes from a 116K file: `ms45_bin.py apply FULL changes.json --def D.xdf --cal-only -o cal.bin` cuts it out of a full one.
4. It logs in, erases the calibration block, corrects the CRC, signs, writes, lets the DME check the signature, and resets the DME. The erase comes before the file is prepared.
5. Status must end with "Flash successful".

What it leaves alone: program, MPC flash, boot and car data. So a failed calibration write leaves the program in place.

The file on disk is not changed. The DME holds another CRC and signature than your file. Compare a read-back by item, or skip +0x100 to +0x103 and +0x174 to +0x1B3.

## Write a program

Both. For a software update or a program patch.

1. Full backup first.
2. Tick "Full Binary". Load the flash file, then the MPC file with "Load File 2 (MPC)". Both of the same program.
3. "Flash Program" writes flash 0x60000-0xFFF3F, then the CPU flash 0x00000-0x6FFFF. The erase takes the whole program area at once. It corrects two program CRCs and signs.
4. **It does not write the calibration.** If the program version changed, do "Flash Tune" right after it. Until then the DME holds a new program with old data.
5. Read back and compare.

[repo: terraphantm/MS45-Flasher/README.md]; [repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs]; [repo: terraphantm/MS45-Flasher/MS45 Flasher/Checksums_Signatures.cs]

- The two parts are written one after the other. If the first fails, the source still goes on to the second, and the final message then shows the result of the second. Read the messages in between and read back both parts.
- This is the step that can kill the DME: between the start of the erase and the end of the MPC write no complete program is present. Stable supply and no sleeping laptop matter here more than for a tune.
- With WinKFP the program and calibration come as one assembly number [wiki: Firmware Files#457LO02S]. Pick it from [software.md](software.md). A tune goes on afterwards.

## Match flash and MPC

Both. Three tests, weakest first:

| Test | Where | Shows |
| --- | --- | --- |
| hardware | program id at 0x6031C starts with `0044560` or `0044570`, same as the DME | right hardware |
| number | flash 0x60310 minus MPC 0x100 = 500 | same version by label |
| program CRC | value at 0x60000 | same bytes |

[repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs]; [repo: terraphantm/MS45-Flasher/MS45 Flasher/Checksums_Signatures.cs]

- The program CRC runs over the whole MPC file and then over flash 0x60608-0xFFF3F. It is right on all full reads here that came with their MPC file [bin: 4570LO*, 4570LN*, 4560BN*, 4560BL30*].
- MS45 Flasher does the first two tests and only warns. It then writes a fresh CRC over whatever pair it was given. So after a wrong pair is flashed the CRC is right and the program still does not work. **Test the CRC before you give the files away, not after.**
- A patched pair has a wrong CRC until it is flashed or corrected. That is the one normal reason.

## Checks before a file leaves you

Both.

1. Size 118,784 (or 1,048,576).
2. Family and hardware equal to the DME.
3. Byte difference against the starting file: only the items you meant to change, plus sums. Name every item.
4. Items sharing an axis checked, see [software.md](software.md).
5. Monitoring sum corrected, then the CRC, then the signature. Order matters: each one covers the one before.
6. Signature: will be wrong in your file after an edit. Normal, if the flashing tool signs. State this to the human.
7. Deliver the changed file and the untouched original with clear names.

## Checksums and signature

Both. Offsets from the start of the calibration area. In a full file add 0x40000.

| Order | Check | Covers | Stored at |
| --- | --- | --- | --- |
| 1 | monitoring sum, 64 bit | +0x240 to +0x7C7 | `val_mo3_cal_cks_high`, `val_mo3_cal_cks_low` |
| 2 | CRC-32 | +0x200 to +0x1CFFF | +0x100 |
| 3 | RSA signature, 64 bytes | +0x000 to +0x16F and +0x200 to +0x1CFFF | +0x174 |

[wiki: Siemens MS45#Checksums and Signatures]; [repo: terraphantm/MS45-Flasher/MS45 Flasher/Checksums_Signatures.cs]; [xdf450: val_mo3_cal_cks_high, val_mo3_cal_cks_low]; [xdf451: val_mo3_cal_cks_high, val_mo3_cal_cks_low]

### Monitoring sum

- 0x0123456789ABCDEF plus the sum of all 32-bit big-endian words from +0x240 to +0x7C7, kept to 64 bits. The high half goes first [assumed: found by us; it gives the stored value in every BO, LO, BN, LN, LM and BL image, not in BG20 and LG23 / a write to a car].
- Storage address:

| Family | Address of the 8 bytes |
| --- | --- |
| `4560BO00` | +0x5820 |
| `4570LO00` | +0x57DC |
| `4560BN00` | +0x57AC |
| `4570LN00` | +0x5740 |
| `4560BL00`, `4560BL30` | +0x587C, +0x589C |
| `4570LM00` | +0x5714 |

  [bin: 4560BO*, 4570LO*, 4560BN*, 4570LN*, 4560BL*, 4570LM*]
- It covers the process monitoring data: all 188 items whose names end in `_mon`, in either XDF, such as the second copy of the driver torque map. A tune that leaves them alone leaves the sum alone. Names ending in `_mon2` lie outside it.
- The wiki offers to switch the check off: `val_mo3_swi_cal_cks` = 0xA5. It is 0 in all BO and LO images [bin: 4560BO*, 4570LO*]. Correcting the sum is better: the check then still finds a damaged file.
- The wiki calls it the "additional checksum" and compares it with MS43. The method is not the MS43 one.
- Skipping it shows as a control unit monitoring fault, not as a failed flash [assumed: the DME checks it at run time / a car with a wrong sum]. See [dtc.md](dtc.md).

### CRC

Polynomial 0x04C11DB7, start value 0xFFFFFFFF (read from +0x110), not reflected, no final XOR, stored high byte first. Reproduced on every production image here [wiki: Siemens MS45#Checksums and Signatures]. The sum of step 1 lies inside its range, so do step 1 first.

### Signature

The DME checks it at the end of an OBD write. An unsigned file is refused after the erase, so the old calibration is gone by then [assumed: order of steps in the flasher source / a test on a bench DME]. The wiki gives its address as 0x40170. The 64 bytes themselves start at 0x40174 [bin: 4570LO00S01J2R]. `scripts/ms45_bin.py` verifies, it does not sign.

## The 2048 kg/h patch in the MPC file

The air mass table ends at 1024 kg/h. The RomRaider file has a patch for the MPC file that doubles the range [rr: 4570LO00/MAF Sensor Scaling (2048 kg/hr)]; [repo: pazi88/Siemens_ms45_RR-definitions/RR-definitions/MS45 ECU Definitions.xml].

| MPC file | Patch address | Definition fits |
| --- | --- | --- |
| program `4570LO02S` | 0x2C6C8 | yes |
| program `4560BN00S` | 0x2C57C | **no** |
| program `4560BL30S` | 0x2C160 | **no** |

- The switch writes 44 bytes. Its bytes are from `4570LO02S`. In the other two MPC files 5 of the 11 words are different by nature. Using the switch there puts foreign code into the program, in the "stock" state too [bin: 4560BN00S0FA0N, 4560BL30S0KE1B].
- Only the first and the last word differ between the "stock" and the "2048" state. On BN and BL30 change those two words by hand (55 6B 0B FC to 60 00 00 00 at +0 and +40) and leave the 36 bytes between them [assumed: both words match in all three files / run it on a bench DME].
- There is no patch address for `456BO02S`, and no MPC file of it was available. There is none for `4570LN00S` either.
- Steps: patch the MPC file, write flash and MPC, then read the calibration and scale the air mass table with the 2048 version. The same bytes now mean twice the flow. **Halve the whole raw table at once**, or the engine gets about twice the fuel.
- The flasher must correct the program CRC afterwards. MS45 Flasher does.
- "O2 sensor configuration" at 0x423CC is a second patch, only for `4570LO02S`: last byte 1A to 18 for one pre-cat sensor. See [lambda.md](lambda.md#one-wideband-for-a-turbo-manifold).

## Immobiliser

Both. What it is, not how to defeat it.

| Car | Partner module | Link |
| --- | --- | --- |
| E46, E83, E85 | EWS | one wire, X60004.33 |
| E60 | CAS | CAS cars have an extra start signal at X60004.40 |

[wiki: Siemens MS45 Pinout]; [pdf: MS45.X_Pinout_v1.0]. The chassis split is [assumed: pin names / the wiring diagram].

- DME and module share a secret (ISN on EWS cars). The DME releases injection only when they agree [assumed: general BMW design / fault codes of a mismatched pair].
- A calibration or program write over OBD does not touch it, because the car data below 0x20000 stays.
- After a DME swap or a whole-chip write from another car the engine cranks and does not start. That is this check, not the tune. Look for the immobiliser faults in [dtc.md](dtc.md). The definition holds four of them, `fmy_id_imob_1` to `fmy_id_imob_4` [xdf451: fmy_id_imob_*].
- Clearing a mismatch is a job for a dealer tool or a specialist with the car present. The wiki says Quickflash can "delete EWS" [wiki: Siemens MS45#Flashing software]. A later program update may undo it [assumed: if it sits in program code / read back and compare].

## Recovery

Both. **No source describes an MS45 recovery.** The steps are [assumed: from what the tools write / a bench test].

| State | Likely cause | Next step |
| --- | --- | --- |
| "Flash failed at ..." in a tune write | cable, supply, laptop sleep | do not switch off. Ident, then write the tune again |
| "Signature check failed" | bad transfer. MS45 Flasher always signs, so with it the file is not the cause | write again; with another tool, one that signs |
| Ident works, engine does not start | wrong family or a missing calibration | write a known calibration of the right family |
| Ident works, throttle limited, monitoring fault | monitoring sum | correct it, write again |
| Cranks, no injection, immobiliser fault | swapped DME or foreign car data | restore the car's own full read |
| No answer after a program write | program or MPC part incomplete | BDM: write the backup, flash and MPC |
| No answer at all, no program write before | supply, ground, K-line | check X60001 and X60004.32 first |

- While Ident answers, the DME still talks, so try OBD before BDM.
- With no backup a program from another source needs flash and MPC of the same version. Over OBD the car data below 0x20000 stays the car's own. A whole-chip write from another car brings foreign car data, and the immobiliser refuses it.
- Keep the failing file. Compare it with the backup before writing again.

## Flaws to look for

- An item between +0x240 and +0x7C7 changed and the monitoring sum not.
- CRC corrected before the monitoring sum.
- A full file sent with "Flash Tune": the flasher did not compare its calibration with the DME.
- Someone relied on "the flasher corrects all checksums".
- Full backup without the MPC file.
- MPC file from another program version, "but the flasher took it".
- New program, old calibration.
- 2048 kg/h table used without the patch: the engine runs on half the real air mass. Patch without the new table: on double.
- `val_mo3_swi_cal_cks` = 0xA5 in a customer file: somebody hid a wrong sum. Correct the sum and set it back to 0.
- WinKFP or a dealer update after the tune: the calibration is factory again.

# BMW MS45: hardware

Contents (read only the section you need):

- Which DME is it
- Which cars have it
- MS45.0 against MS45.1
- Board
- CPU, flash and the MPC file
- Memory map of the external flash
- Connectors
- Swap a DME or change the engine
- Flaws to look for

## Which DME is it

Both. Use the first of these that is available:

| Look at | MS45.0 | MS45.1 |
| --- | --- | --- |
| hardware reference read over OBD | `0044560` | `0044570` |
| calibration id in a file | starts `0044560` | starts `0044570` |
| pre-cat sensors | narrowband | wideband LSU4.2 |
| pins X60002.13, .15, .19, .21 | empty | used |
| board | no Bosch CJ120 chips | two CJ120 |

[repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs]; [wiki: Siemens MS45 PCB Components]; [wiki: Siemens MS45 Pinout]; [bin: 4560BO*, 4570LO*]

A sticker on the metal case names the model [wiki: First steps and requirements]. A swapped DME or a reflashed one makes the car's build date useless as proof. The id text and the sensors still count as proof.

## Which cars have it

M54 came with MS43 or MS45, by production date and market [wiki: First steps and requirements]. The wiki says MS45.1 "was only used in north american cars" [wiki: Siemens MS45]. No source gives a full list of cars. The table shows what the sources and images prove, not where MS45 was fitted.

| Chassis | MS45.0 | MS45.1 | Evidence |
| --- | --- | --- | --- |
| E46 | no evidence | M54B25, M54B30, M56, US, from 03/2003 | assembly list with dates [wiki: Firmware Files#457LO02S]; images |
| E83 (X3) | M54B25, M54B30 [assumed: engine from the values / the assembly number] | M54B30, US, from 08/2004 | [wiki: Definition Files#Siemens MS45.0]; [wiki: Firmware Files#457LO02S]; images |
| E85 (Z4) | M54B22, M54B25, M54B30 [assumed: engine from the values / the assembly number] | no evidence | [wiki: Definition Files#Siemens MS45.0]; sport button pin [wiki: Siemens MS45 Pinout]; engine sizes from the values |
| E60 | M54B22, M54B25, M54B30, Europe | M54B25, M54B30 [assumed: injector constant and RomRaider's label "E60, USDM" / the car's assembly number] | [wiki: Firmware Files#4560BN02S]; images `4570LN00` |
| E53 (X5) | one file name only | no evidence | see below |

Also [bin: 4560BO*, 4570LO*, 4560BN*, 4570LN*].

- **US cars with MS45.0 exist.** Nine `4560BO00` calibrations have the US switches: `c_conf_dmtl` 1, `c_conf_cat` 2, `c_obd_req` 1. They cover Z4 B25 and B30 and E83 B25 and B30 [bin: 4560BO00S0BK2O, 4560BO00S0CH2R, 4560BO00S0KK2B, 4560BO00S0LK2B, 4560BO00S0NK2B]. So "US" does not mean MS45.1. Reading these switches as US is [assumed: all MS45.1 images, which are US, hold the same three values / the assembly number in the parts catalogue].
- **M56** (SULEV version of the 2.5) appears with MS45.1 in the E46 only: coupe, sedan and touring [wiki: Firmware Files#457LO02S]. An older image is named "2002 325i m56" [bin: 4570LG23S0OI6M]. That year is before the 03/2003 of the list, so M56 may have had MS45.1 earlier [assumed: one file name / a car's build sheet].
- **E53**: one image is named "MS45 X5 M54B30 Automatic" [repo: pazi88/Siemens_ms45_RR-definitions/Stock ROMs/MS45 X5 M54B30 Automatic.bin]. Its code `0LA3B` has the letters of the E83 3.0 [bin: 4560BL00S0LA3B]. The RomRaider base entry also names an X5. "X5" may be a mistake for X3. Treat an E53 with MS45 as unproven until its DME is identified.
- E65: the CAN switch `lc_var_veh` has a state for it [rr: 4560BO00/Vehicle Variant (E60/E65)], the MS45 Flasher README lists E65 data files, and a comment in its source speaks of "E60/E65 MS45" [repo: terraphantm/MS45-Flasher/README.md]; [repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs]. No E65 image was found.
- E39: only prototype software is known. Not covered.

## MS45.0 against MS45.1

MS45.1 is mainly an emissions version [wiki: Siemens MS45].

| Subject | MS45.0 | MS45.1 |
| --- | --- | --- |
| pre-cat sensors | narrowband, heater and signal pins only | wideband LSU4.2, driven by two CJ120 |
| secondary air | no air flow meter | own air flow meter, X60004.5 and .15 |
| second CAN (LOCAN) | not fitted | fitted; used for the M56 fuel pump control |
| exhaust gas sensor inputs for logging | narrowband | real lambda from the pre-cat sensors |

[wiki: Siemens MS45]; [wiki: Siemens MS45 PCB Components]; [wiki: Siemens MS45 Pinout]. M56 use of the LOCAN pins [pdf: MS45.X_Pinout_v1.0].

- The software knows the difference. 546 items exist only in MS45.1 and 297 only in MS45.0, mostly lambda control, diagnosis and secondary air [xdf450: *]; [xdf451: *].
- MS45.1 software on an MS45.0 board would drive chips that are not there. Do not cross-flash [assumed: board differences above / nobody describes a success].
- The wiki pinout says the leak test pump pins (DMTL) are MS45.1 only. The US images of MS45.0 have `c_conf_dmtl` 1, so those DMEs should drive one too [assumed: from the switch / ring out X60004 pins 20 and 30]. See [pinouts.md](pinouts.md).
- Sensor details: [sensors.md](sensors.md). Lambda control: [lambda.md](lambda.md).

## Board

Both unless noted. Numbers are those of the wiki photo [wiki: Siemens MS45 PCB Components].

| No. | Part | Job |
| --- | --- | --- |
| 1 | 6x Fairchild V3040S IGBT | ignition coils. Top = cylinder 6, bottom = cylinder 1 |
| 2 | TLE4276GV | 5 V regulator |
| 3 | Infineon pressure sensor | ambient pressure |
| 4, 5 | 2x ATM46C3 (AMIS, Siemens marking) | function not stated |
| 6 | 4 MHz crystal | clock |
| 7 | BDM port, 1.27 mm pitch | direct access to the flash |
| 8 | TVS diode | protects the vehicle CAN |
| 11 | ATIC39S2 output stage | oxygen sensor heaters. The page names the two of bank 1, X60002.1 and .6 |
| 12 | MC33186DH H-bridge | throttle motor |
| 13 | ATIC39S2 output stage | other outputs |
| 14 | TVS diode, MS45.1 only | protects the second CAN |
| 15, 16 | 2x Bosch CJ120, MS45.1 only | one per LSU4.2 |
| back | Motorola MPC555 | CPU |
| back | AMD AM29BL802CB | external flash, 1 MB |

Use in fault finding [assumed: from the part jobs / measure on the board]:

- One cylinder without spark, coil and wiring good: its IGBT. The coil output pin tells which.
- All 5 V sensors implausible at once: a short on a sensor supply line or the regulator.
- Both throttle motor directions dead with a good motor: the H-bridge.
- One heater fault: the wire or sensor first. Several heater faults: the output stage or the shared supply.
- The ambient pressure sensor sits on the board. It reads the pressure in the E-box, not in the manifold. Boost cannot be read with it.
- The wiki names X60003.43 and .44 as throttle motor pins on this board page. Both pin tables say 42 and 43 [wiki: Siemens MS45 Pinout]; [pdf: MS45.X_Pinout_v1.0]. Use 42 and 43. Pin 44 is the oil temperature signal.
- RomRaider's base entry gives the CPU as C167. That is wrong.

## CPU, flash and the MPC file

Both. The program is split over two memories.

| Memory | Size | File | Holds |
| --- | --- | --- | --- |
| external flash | 1,048,576 bytes | `_Flash`, 1024K | boot and car data, calibration, most of the program |
| flash inside the MPC555 | 458,752 bytes | `_MPC` | the rest of the program |

[repo: terraphantm/MS45-Flasher/README.md]; [bin: 4570LO00S01J2R]

- The program in the external flash calls code in the CPU flash. One program version needs one exact MPC content. A DME with parts of two versions does not boot [repo: terraphantm/MS45-Flasher/README.md].
- They are matched by a 10-digit number: 0x60310 in the flash file, 0x100 in the MPC file. The flash number is the MPC number plus 500 [repo: terraphantm/MS45-Flasher/MS45 Flasher/MainWindow.xaml.cs].

| Program | Flash number | MPC number |
| --- | --- | --- |
| `4570LO02S` | 6577365637 | 6577365137 |
| `4570LN00S` | 6577365631 | 6577365131 |
| `4560BN00S` | 6577365630 | 6577365130 |
| `4560BL30S` | 6577365624 | 6577365124 |

  Read from the files [bin: 4570LO*, 4570LN*, 4560BN*, 4560BL30*].
- The program CRC at 0x60000 covers both memories, so it proves the match better than the number. See [flashing.md](flashing.md).
- The calibration is in the external flash only. A normal tune never touches the MPC file. The exceptions are the 2048 kg/h air mass patch and the single O2 sensor patch, see [flashing.md](flashing.md#the-2048-kgh-patch-in-the-mpc-file).

## Memory map of the external flash

Both. Addresses in a 1024K file. The contents were compared over all full reads [bin: 4560B*, 4570L*].

| Range | Content |
| --- | --- |
| 0x00000-0x17FFF | boot area. Nearly always the same for one hardware type |
| 0x18000-0x1FFFF | 0xFF up to 0x1F7FF. From 0x1F800: car data, differs per car |
| 0x20000-0x3FFFF | the same in every read |
| 0x40000-0x5CFFF | calibration, equal to a 116K file |
| 0x40010 | calibration id |
| 0x40100, 0x40174 | calibration CRC, signature |
| 0x60000-0xFFF3F | program. Id text at 0x6031C |
| 0xFFF40-0xFFFFF | differs per read, not part of the program |

- The wiki ends the parameter area at 0x5CF7F and a full read at 0xFFF3F [wiki: Siemens MS45#Software & Tools]. Tools write the area up to 0x5CFFF. The rest is filler.
- The calibration is not full. The last used byte is near +0x15190 in `4560BO00`, +0x15480 in `4570LO00`, +0x15060 in `4560BN00`, +0x152A0 in `4570LN00`. Above that is 0xFF [bin: 4560BO*, 4570LO*, 4560BN*, 4570LN*].
- **The 25 full files of the wiki's zip all hold the same car data area**, the one of a single read [bin: 4570LO*]. Their program and calibration are usable, their first 0x40000 bytes belong to another car.
- The car data area is why a full file of another car is a poor base. MS45 Flasher does not write below 0x40000, so over OBD that area stays with the DME. A BDM write of the whole chip replaces it [assumed: a BDM tool writes what it is given / read back and compare].

## Connectors

Both unless noted. Overview only, pins are in [pinouts.md](pinouts.md).

| Connector | Pins | Carries |
| --- | --- | --- |
| X60001 | 9 | supply, ground, K-line to the gearbox (pin 3) |
| X60002 | 24 | oxygen sensors, gearbox CAN, main relay |
| X60003 | 52 | engine: sensors, injectors, VANOS, throttle, DISA |
| X60004 | 40 | vehicle: pedal, CAN, fan, pump, diagnosis |
| X60005 | 9 | ignition coils |

[wiki: Siemens MS45 Pinout]; [pdf: MS45.X_Pinout_v1.0]

| Need | Pin |
| --- | --- |
| K-line for diagnosis and flashing | X60004.32 |
| immobiliser signal (EWS) | X60004.33 |
| start signal, CAS cars only | X60004.40 |
| permanent and switched supply | X60001.7 and .8 |

The colours in the pin tables are from E46 diagrams. No source here gives E60 wiring.

The air mass meter is not the MS43 part. It has the intake air temperature sensor built in [wiki: Aftermarket Upgrade Sensor Data]. Do not use an MS43 curve or MS43 injector data just because the engine is the same.

## Swap a DME or change the engine

Both.

- Same family and engine, other DME: write the car's own calibration. The immobiliser must accept the DME, see [flashing.md](flashing.md).
- Another engine size, same chassis and DME: use the calibration of that engine in the same program family. E46 B25 to B30 on MS45.1 is `05J2R` to `01J2R`, 682 items plus 35 axes. Changing the injector constant alone is not an engine swap [bin: 4570LO00S05J2R, 4570LO00S01J2R].
- Final drive changed: `c_gr_rax_sp` and the gear detection table `id_gr_mt__n_vs_ratio` belong together with the real gears [xdf450: c_gr_rax_sp, id_gr_mt__n_vs_ratio]; [xdf451: c_gr_rax_sp, id_gr_mt__n_vs_ratio].
- MS43 car to MS45: other plugs, other air mass meter, other software. See [from-ms43.md](from-ms43.md).

## Flaws to look for

- "US car, so MS45.1": check the hardware reference.
- MS45.1 calibration for a car whose pre-cat sensors are narrowband, or the reverse.
- A full file and an MPC file whose numbers do not differ by 500.
- A full file taken from another car written over BDM, with the car data of that other car.
- Ambient pressure used as boost pressure.
- Throttle wires moved to pins 43 and 44 after the board page.
- A claim about an E53 or E65 with MS45 without a read id.

# EMU Black: V2 and Classic throttle presets (DBW)
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- What the files are
- Table of files

Companion of [dbw.md](dbw.md).

## What the files are

V3 ships none: `XML/dbw` holds only `autotune.definition` [client: XML/dbw/autotune.definition]. V2 (86 files) and Classic
(77 files) ship projects in `XML/DBW`; 56 file names are in both folders, with identical values. All are `version="1.0"`
old-algorithm projects with symbols the 2_175 memory map lacks (`etcPositivekI`, `etcPowerMaxLimit`, `dbwType`; in V2 `dbwType`
is only the field `DBW type` of the DBW wizard) [menu2: DBW/DBW wizard]. `.emub` = Black calibration, `.emu` = EMU calibration
[help2: dbwConnectors.html].

All carry the same constants: `etcNegativekP` 16, `etcPositivekI` 4, `etcPositivekD` 1, `etcNegativekI` 4, `etcNegativekD` 1,
`etcPowerMaxLimit` 95 (%) [def1: etcPowerMaxLimit, etcNegativekP, etcPositivekI]. Where stored, frequency is 1000 Hz (one file
2000, one 3000), motor invert 0, `dbwDCRefTableType` 1 except 0 in `VDO_A2C59511705` (39 files store neither). `dbwType`
(wizard throttle id) is 0 except: `BOSCH 0 280 750 047.emub` 13, `GM 12 570 790 (Corvette).emu` 17, `Subaru 16112AA170.emub` 11,
`VDO-Audi 408-238-329-003.emub` 64, `VDO_A2C59511705.emub` 10. Wiring pinouts per body are in `dbwConnectors.html` in both
help sets [help2: dbwConnectors.html; help1: dbwConnectors.html].

Columns: in Where, B = V2 folder, C = Classic folder; idle = `etcIdleRange` raw (/2 %); int. lim =
`etcPositiveIntegralLimit`/`etcNegativeIntegralLimit` raw (/2); pos = `etcPositionMin`-`etcPositionMax` raw (/51 V);
notes: `typeN` = `dbwType`, `emucompN` = `etcEMUComaptibility`, `fN` = frequency, `dcref0`, `opening tbl` = holds `etcOpening`,
`no friction tbl` = lacks `etcFriction`.

## Table of files

| File | Where | Idle | Int. lim | Pos | Notes |
| --- | --- | --- | --- | --- | --- |
| BMW 7728929.emu | BC | 13 | 40 | 25-214 |  |
| BMW M3 E46.emu | BC | 10 | 50 | 20-200 |  |
| BMW M5 E39.emu | BC | 10 | 60 | 24-207 |  |
| BMW_408238425001.emu | C | 10 | 28 | 27-240 | opening tbl, no friction tbl |
| BMW_408238426001.emu | C | 20 | 50/32 | 26-236 | opening tbl, no friction tbl |
| BOSCH 0 132 010 453.emu | BC | 20 | 20 | 19-199 |  |
| BOSCH 0 205 003 037.emub | B | 13 | 30 | 27-230 |  |
| Bosch 0 205 003 040.emub | BC | 7 | 40 | 26-224 |  |
| BOSCH 0 205 003 048.emub | B | 10 | 30 | 26-230 |  |
| BOSCH 0 205 003 052.emub | B | 12 | 30 | 27-242 |  |
| BOSCH 0 250 750 474 @.emu | BC | 32 | 24 | 29-234 | opening tbl, no friction tbl |
| BOSCH 0 280 750 006.emub | BC | 11 | 30 | 29-233 |  |
| BOSCH 0 280 750 007.emu | BC | 12 | 30 | 26-239 |  |
| BOSCH 0 280 750 009.emub | B | 13 | 30 | 26-230 |  |
| BOSCH 0 280 750 014.emu | BC | 10 | 40 | 29-230 |  |
| BOSCH 0 280 750 030 @.emu | C | 32 | 28 | 27-232 | opening tbl, no friction tbl |
| BOSCH 0 280 750 030.emub | B | 22 | 38 | 15-237 |  |
| BOSCH 0 280 750 032.emu | BC | 10 | 40 | 29-230 |  |
| BOSCH 0 280 750 036.emu | BC | 14 | 20 | 26-214 |  |
| BOSCH 0 280 750 036.emub | B | 10 | 40 | 29-230 |  |
| BOSCH 0 280 750 047.emu | BC | 10 | 40 | 29-214 |  |
| BOSCH 0 280 750 047.emub | BC | 10 | 40 | 29-214 | type13, emucomp1 |
| BOSCH 0 280 750 074.emub | B | 10 | 32 | 28-230 |  |
| BOSCH 0 280 750 085.emub | BC | 12 | 40 | 26-230 |  |
| Bosch 0 280 750 086.emub | BC | 10 | 40 | 26-230 |  |
| Bosch 0 280 750 097.emub | BC | 10 | 40 | 26-230 |  |
| BOSCH 0 280 750 101.emu | BC | 12 | 50 | 28-230 |  |
| BOSCH 0 280 750 103 @.emu | BC | 32 | 20 | 26-225 | opening tbl, no friction tbl |
| BOSCH 0 280 750 105.emu | BC | 12 | 40 | 26-230 |  |
| BOSCH 0 280 750 127.emub | B | 10 | 30 | 31-230 |  |
| BOSCH 0 280 750 137.emu | BC | 26 | 20 | 13-217 |  |
| BOSCH 0 280 750 146.emu | BC | 16 | 20 | 25-230 |  |
| BOSCH 0 280 750 146.emub | BC | 14 | 40 | 28-230 |  |
| BOSCH 0 280 750 148.emub | B | 20 | 24 | 26-235 |  |
| BOSCH 0 280 750 149 @.emu | BC | 32 | 40 | 26-232 | opening tbl, no friction tbl |
| BOSCH 0 280 750 236.emub | B | 11 | 30 | 28-235 |  |
| BOSCH 0 280 750 246.emub | B | 8 | 30 | 28-235 |  |
| BOSCH 0 280 750 460.emub | BC | 10 | 30 | 26-240 |  |
| BOSCH 0 280 750 474.emub | B | 10 | 30 | 29-230 |  |
| BOSCH 0 280 750 475 @.emu | BC | 32 | 20/40 | 26-239 | opening tbl, no friction tbl |
| BOSCH 0 280 750 546.emub | B | 8 | 40 | 28-230 |  |
| BOSCH 0 280 750 622.emub | B | 20 | 36 | 26-230 |  |
| bosch0132010453.emu | C | 20 | 20 | 19-199 | opening tbl |
| bosch_0250750474.emu | C | 32 | 24 | 29-234 | opening tbl, no friction tbl |
| bosch_0280750030.emu | C | 32 | 28 | 27-232 | opening tbl, no friction tbl |
| bosch_0280750036.emu | C | 14 | 20 | 26-214 | opening tbl |
| bosch_0280750085.emu | C | 32 | 30/24 | 24-236 | opening tbl, no friction tbl |
| bosch_0280750103.emu | C | 32 | 20 | 26-225 | opening tbl, no friction tbl |
| bosch_0280750146.emu | C | 16 | 24 | 25-230 | opening tbl |
| bosch_0280750149.emu | C | 32 | 40 | 26-232 | opening tbl, no friction tbl |
| bosch_0280750475.emu | C | 32 | 20/40 | 26-239 | opening tbl, no friction tbl |
| EVO10.emu | BC | 27 | 24 | 23-219 | opening tbl |
| Ford 4H23-9F911-BC.emub | B | 17 | 34 | 30-204 |  |
| Ford 4M5G.emu | BC | 27 | 12 | 88-194 |  |
| Ford 7G9G-AB.emub | B | 18 | 24 | 28-194 |  |
| Ford 8R29-9F991-AA.emub | B | 32 | 36 | 77-168 |  |
| Ford_4M5G.emu | C | 27 | 20 | 88-194 | opening tbl |
| GM 12 570 790 (Corvette).emu | BC | 13 | 20 | 30-223 | type17 |
| GM 12 570 800.emu | BC | 33 | 30 | 27-224 |  |
| GM Chevrolet V8 LSA.emub | B | 37 | 30 | 28-233 |  |
| HITACHI SERA576-01.emu | BC | 10 | 20 | 22-204 |  |
| Honda GMB1A.emub | BC | 18 | 40 | 29-214 |  |
| KEIHIN GMB6A.emu | B | 15 | 30 | 31-218 |  |
| KEIHIN GMD0A.emu | B | 18 | 16 | 30-197 |  |
| KEIHIN ITB K2DAIC21.emub | B | 10 | 30 | 61-210 |  |
| KEIHN GMB6A.emu | C | 15 | 30 | 31-218 |  |
| KEIHN GMD0A.emu | C | 18 | 16 | 30-197 |  |
| LEXUS_3UZFE.emu | BC | 15 | 16 | 36-204 | opening tbl |
| MagnetiMarelli 40SMF10.emu | BC | 12 | 16 | 21-214 |  |
| MagnetiMarelli 57SMI1.emu | BC | 28 | 20 | 26-219 |  |
| MagnetiMarelli VW - 07K 133 062 A.emu | BC | 13 | 30 | 26-230 |  |
| Mazda N3H1 13 6B0 C @.emu | BC | 32 | 16 | 75-219 | opening tbl, no friction tbl |
| mazda_N3H1136B0C.emu | C | 32 | 16 | 75-219 | opening tbl, no friction tbl |
| Mikuni 57020.emu | BC | 27 | 30 | 23-219 |  |
| Mikuni ITB 1KB8 00 M1Y5.emu | BC | 20 | 20 | 36-209 |  |
| Mikuni ITB 4081 00 M6X4.emub | B | 20 | 20 | 27-214 |  |
| Polaris RZR ITB @.emu | BC | 32 | 40 | 26-143 | opening tbl, no friction tbl |
| polarisRZR.emu | C | 32 | 40 | 26-143 | opening tbl, no friction tbl |
| Renault H8200794258 @.emu | BC | 32 | 28/16 | 26-239 | opening tbl, no friction tbl |
| renault_H8200794258.emu | C | 32 | 28/16 | 26-239 | opening tbl, no friction tbl |
| Saab 93176028.emub | B | 64 | 40 | 33-230 |  |
| Subaru 16112AA020.emub | BC | 14 | 40 | 30-209 |  |
| Subaru 16112AA170.emub | BC | 16 | 40 | 28-215 | type11 |
| subaru_16112AA170.emu | C | 32 | 12 | 31-215 | opening tbl, no friction tbl |
| Suzuki 57K0 2J09 1070.emu | BC | 15 | 20 | 30-194 |  |
| Toyota 22030-22030.emub | BC | 14 | 24 | 33-217 |  |
| Toyota 22030-31010.emu | BC | 16 | 20 | 34-209 |  |
| Toyota 22030-38041.emub | B | 15 | 24 | 34-219 |  |
| Toyota 22030-46160.emub | BC | 8 | 30 | 31-203 | f2000 |
| Toyota 22030-50160.emub | BC | 15 | 24 | 27-199 |  |
| Toyota 22030-50190.emu | BC | 15 | 16 | 36-204 |  |
| Toyota 22030-UB010.emub | B | 15 | 30 | 36-209 |  |
| Toyota22030_31010.emu | C | 16 | 20 | 34-209 | opening tbl |
| VDO 03D 133 062 E.emu | BC | 18 | 16 | 27-209 |  |
| VDO 96 526 826 80.emub | BC | 18 | 20 | 25-230 |  |
| VDO-Audi 408-238-329-003.emu | BC | 13 | 30 | 25-227 |  |
| VDO-Audi 408-238-329-003.emub | BC | 13 | 40 | 25-227 | type64 |
| VDO-BMW 408-238-424-001 @.emu | BC | 32 | 24 | 27-231 | opening tbl, no friction tbl |
| VDO-BMW 408-238-425-001.emu | BC | 13 | 30 | 26-227 |  |
| VDO-BMW 408-238-426-001.emu | BC | 23 | 32 | 77-189 |  |
| VDO-BMW 408-238-426-002.emub | B | 16 | 50 | 26-230 |  |
| VDO-BMW 7 556 119 0 02.emub | B | 16 | 30 | 27-235 |  |
| VDO-BMW MINI 408-238-623-002.emub | BC | 18 | 30 | 26-230 |  |
| VDO-Renault 408-238-822-001.emub | B | 10 | 36 | 26-235 |  |
| vdo_408238424001.emu | C | 32 | 24 | 27-231 | opening tbl, no friction tbl |
| VDO_A2C59511705.emub | B | 0 | 40 | 24-238 | f3000, type10, dcref0, opening tbl |
| XW93.emub | B | 9 | 36 | 33-209 |  |

[client2: XML/DBW/*.emub; client1: XML/DBW/*.emu; def2: etcIdleRange, etcPositionMin, etcPositiveIntegralLimit]

Values are what ECUMaster stored per throttle body, a starting point for a V2 or Classic project; they are not a V3 input
(V3 uses scalar PID gains, spring and friction tables written by its calibration tool, see [dbw.md](dbw.md)).
The help requires firmware 2.023 or later to use these calibrations on EMU Black [help2: dbwConnectors.html].


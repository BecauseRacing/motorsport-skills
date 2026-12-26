# BMW MS41: differences for someone who knows MS43 and MS42

Contents (read only the section you need):

- How to read this page
- Files and flashing
- Load and fuel
- Throttle, idle and VANOS
- Spark, limiters and monitoring
- Logging and fault codes
- Names that exist in both
- Flaws to look for

## How to read this page

All MS41 families unless a line says otherwise. The MS43 column is a summary of the `bmw-ms43` skill (stock 430069 unless it says MS42); check it there before editing an MS43 file. MS41 statements carry their sources. Never copy an address or a raw value across.

## Files and flashing

| Topic | MS43 / MS42 | MS41 |
| --- | --- | --- |
| Full / calibration file | 512 KiB / 64 KiB, MS42 32 KiB | 256 KB / 24 KB [wiki: Siemens MS41#Memory Layout] |
| File order | definition offsets differ between full and partial by a fixed base | a full file in file order has 16 KB block pairs swapped, file = CPU XOR 0x4000. The calibration is in two pieces, so a straight slice is not a partial: [software.md](software.md#file-order-and-offsets) |
| Checksums | CRC-16 poly 0xA001 over ranges listed in a descriptor, plus sums | CRC-16 poly 0xA001, a chain of 15 or 16 calibration segments with a start value stored in the file, separate boot and program sums: [software.md](software.md#checksums) |
| Definition per version | each software has its XDF | each family has its own addresses; Siemens names only for ID41 [repo: ms4x-net/ms41/README.md] |
| Flashing, immobiliser | see `bmw-ms43` | see [flashing.md](flashing.md) |

## Load and fuel

| Topic | MS43 / MS42 | MS41 |
| --- | --- | --- |
| Fuel base unit | injection time, ms | injection time, ms: `ip_tib__n__maf`, 16 x 12, same factor 349.52 / 65535 [xdf: ip_tib__n__maf] |
| Which map runs | `ip_ti_tco_*` base maps; `ip_tib__n__maf` is the VANOS fault map on 430069 (and the cold map on MS42) | `ip_tib__n__maf` is the base map [wiki: Siemens MS41#Base Injection Maps]. `ip_ti_ivvt__n__maf` is the VANOS deviation on top |
| Load ceiling | 1389 mg/stroke, 1024 kg/h | the same two number formats; most axes end far earlier: [load.md](load.md) |
| Load model | MAF, plus pressure model (VO) tables that cap injection load | no VO tables or pressure model in the definitions [dio: ID60/*]. MAF with AlphaN fallback |
| MAF curve | 16 x 16 words, kg/h = raw / 64 | same shape and factor, top cell 725 kg/h in the images (ID42 838) [xdf: id_maf_tab__v_maf*] [bin: ID41-328i, ID42-alpina] |
| Full load enrichment | `ip_ti_fl__n`, triggered by pedal (`id_pvs_fl__n`) | `ip_ti_fl__n`, 16 rpm points, additive factor; `id_pvs_fl__n` is throttle angle [xdf: ip_ti_fl__n, id_pvs_fl__n] |
| Dead time | `ip_ti_add_dly__vb`, factor not settled | `ip_ti_add_dly__vb`, 8 points, 0.0426 ms per count in all three definitions, not tested on a car: [injectors.md](injectors.md) [xdf: ip_ti_add_dly__vb] [dio: ID41/Fuel Injector - Dead Time / Latency] [rr: ID41/Fuel Injector - Dead Time / Latency] |

The MS42 pulse step of 0.004 ms does not apply here: compare in ms.

## Throttle, idle and VANOS

| Topic | MS43 / MS42 | MS41 |
| --- | --- | --- |
| Throttle | MS43: pedal sensor and throttle motor, torque model. MS42: cable plus motor on one throttle body | cable throttle without a motor, idle air through the idle valve [train: 10-13]. US cars with ASC have a second, normally open throttle in front of it that the ASC unit closes [train: 106] |
| `pvs` in names | accelerator pedal | the throttle sensor angle; there is no pedal [xdf: id_pvs_fl__n] |
| Torque maps, limits, `_mon` copies | several | no pedal map and no `_mon` copies to keep in step. A small torque reduction set exists for gearbox and traction requests, in the category "CAN / Torque Interface (new)": `ip_tqr_max__n__maf`, `ip_iga_tqr__n__maf`, `ip_fac_tqr__fac_iga_tqr`, `ip_fac_iga_tqr__iga_dif`, `ip_maf_tqz__n`. It works through spark [assumed: from the names, titles and units / log spark in a shift] [xdf: ip_tqr_max__n__maf, ip_iga_tqr__n__maf, ip_fac_tqr__fac_iga_tqr, ip_fac_iga_tqr__iga_dif, ip_maf_tqz__n] |
| Intake manifold flap (DISA) | yes | no items [dio: ID60/*] |
| VANOS | intake and exhaust, continuous | intake only, two positions, 12.5 deg at the cam [train: 101-102], travel `c_ivvt_ang` 24.75 deg crank [xdf: c_ivvt_ang] [bin: ID41-328i, ID60-328i, ID12-M3] |

See [idle.md](idle.md) and [vanos.md](vanos.md).

## Spark, limiters and monitoring

| Topic | MS43 / MS42 | MS41 |
| --- | --- | --- |
| Base spark | maps by VANOS state and fuel grade, plus torque model reference maps | `ip_igab__n__maf`, 16 x 12, deg = raw x 0.375 - 23.625, with `ip_iga_ivvt__n__maf`. No optimum-angle maps to follow. `ip_iga_tqr__n__maf` holds only the latest angle for torque reduction [xdf: ip_igab__n__maf, ip_iga_ivvt__n__maf, ip_iga_tqr__n__maf] |
| Main rpm limiter | by gear and gearbox, soft and hard stages. MS42 by rpm per km/h instead of gear | `c_n_max`, one byte x 32 rpm: 6496 (ID42 7008), with `c_n_max_max` above it. ID12 has no single value but curves over vehicle speed for manual (6496 to 6720 in the image) and automatic (6496) [xdf: c_n_max, c_n_max_max] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] [dio: ID12/Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Manual (new)] |
| No speed signal | `c_n_max_vs_diag` 5248 rpm on 430069, 6560 on the M54B22 | same name: 5248 (ID41, ID60), 6560 (ID42, ID59), 6816 (ID12) in the images [xdf: c_n_max_vs_diag] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] |
| Speed limiter | items per gearbox up to 255 km/h, a second stage a few km/h above | `c_vs_max`, one byte in km/h, 255 is the top. In the images 255 (ID41, ID59), 254 (ID42), 223 (ID12), 210 (ID60) [xdf: c_vs_max] [bin: ID41-328i, ID59, ID42-alpina, ID12-M3, ID60-328i, ID60-528i] |

Details: [limits.md](limits.md), [ignition.md](ignition.md), [knock.md](knock.md).

## Logging and fault codes

| Topic | MS43 / MS42 | MS41 |
| --- | --- | --- |
| Protocol | DS2 9600 8E1; the fast channel set uses its own request | DS2 9600 8E1; values are read as RAM addresses, which differ per part number [repo: jjshoots/e36cli/research/ds2-protocol.md]. See [logging.md](logging.md) |
| Fault codes | the MS4X wiki translation to P codes is for MS42 and MS43 | one-byte internal codes; do not use the MS42/43 translation: [dtc.md](dtc.md) |

## Names that exist in both

Same name, different value or role. Compare before reusing a habit.

| Item | MS43 430069 | MS41 images |
| --- | --- | --- |
| `c_thr_min_maf_diag` | 11.25 deg | 5.2 deg [xdf: c_thr_min_maf_diag] |
| `c_n_min_maf_diag` | 1600 rpm | 1216 rpm [xdf: c_n_min_maf_diag] |
| `c_n_min_knk_diag` | 2848 (2496 in one variant) | 2496, ID60 2976 [xdf: c_n_min_knk_diag] |
| `c_tco_min_igcfb` | 75.75 C | 84.75 C [xdf: c_tco_min_igcfb] |
| `c_n_max_igcfb_diag` | 4512 rpm | 4512 rpm [xdf: c_n_max_igcfb_diag] |
| `ip_tib__n__maf` | fault or cold map | the base map |

MS41 values: [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3].

Burn time: MS43 uses id_t_igcfb_min_300__n__maf and a _pc table, MS41 has one `id_t_igcfb_min__n__maf`, as MS42 does [xdf: id_t_igcfb_min__n__maf].

## Flaws to look for

- An MS43 habit of editing a `_tco_` base map that does not exist here, or of treating `ip_tib__n__maf` as a fallback copy.
- A partial cut out of a full MS41 file by slicing one range.
- A checksum fixed by an MS43 tool: it knows nothing of the segment chain.
- A P code read from the MS42/43 table for an MS41 internal code.

# Link G4X and G5: log file formats (CSV export and binary log)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. CSV export: exact layout
- 2. The binary log (.llgx, .llg5)
- 3. Reading rules for both formats

How logs are made, export options and the views: [logging.md](logging.md). Channel names and status numbers:
[log-channels.md](log-channels.md).

## 1. CSV export: exact layout

Read from one real PC log export of 2023 [web: sample-pc-log-csv]. The file does not name the ECU; its channel list
fits a G4X [assumed].

```text
"Name","PC Datalog - 2023-11-13 7;12;17 pm"
"Section Time","","APS (Main)","APS (Sub)","Altitude","Batt Voltage",...
"s","","%","%","m","V",...
(empty line)
"-1.602","0","0","0","1660","12.056",...
"-1.577","0","0","0","1660","12.056",...
```

| Point | Observed [web: sample-pc-log-csv] |
| --- | --- |
| Encoding | UTF-8 without BOM (`°C` is two bytes). A third-party converter for Japanese PCLink also allows for Shift-JIS and translated channel names |
| Quoting | **Every** cell in double quotes, separator comma, decimal point |
| Line 1 | `Name` and the log name. With the detail options more `"label","value"` lines follow [assumed] |
| Next line | Channel names; the first column is `Section Time` and/or `File Time` |
| Next line | Units, then one empty line, then data |
| Time | Seconds, constant step (0.025 s = 40 Hz), negative during the history |
| Rows | 2,069 data rows, 754 columns, no empty cell, one common time grid: values repeat [assumed: last value held] |
| Statuses | Numbers only, no text: decode with [log-channels.md](log-channels.md) |
| Column 2 | Name and unit empty, value 0. Link calls it an unnamed padding column; it is present in PC logs and a user reports it missing in ECU logs [web: forum-mlvhd-export]. It matches parameter id 0 at the head of the default list [pclink: LoggingOptions.xml]. Ignore it |
| Other programs | The empty heading stops MegaLogViewer HD from importing: put any character into it [web: forum-mlvhd-export] |

How to find the header safely: skip two-cell lines until a line whose first cell is `File Time` or `Section Time`; the
next line has the units. Do not count lines.

**Traps in the columns** [web: sample-pc-log-csv]:

- **Duplicate names.** 37 names occur twice. `An Volt 1 - Lambda 1` appears once without unit (pin status 0, 1
  or 2) and once with `V` (voltage). `MAP Limit` appears as a status and as a pressure. A script that uses names as
  keys loses one of them. Name plus unit is still not unique: 12 CAN error channels (`Bus Off`, `CRC Error` and
  others) repeat both. Key by position.
- **Names carry the pin function**: `An Volt 3 - MAP`, `DI 3 Freq - Wheel Speed`, `Aux 1 Duty - ISC Solenoid Open`.
  They tell the wiring setup for free and change from tune to tune. Match by prefix.
- **Units follow the PCLink display setting and are mixed.** That file has `MAP` in psi, `MAP Delta` in `kPa/100ms`,
  speeds in mph, `Gear Ratio Calc.` in `RPM/kph`, temperatures in °C and lambda as AFR. Read the unit row for each
  column.
- Some units have a leading space (` BTDC`, ` RPM`, ` %`): strip them.
- MAP is absolute and MGP gauge: with a stopped engine at 1,660 m the file shows MAP 12.2 psi and MGP 0.
- `ATDC`, ` BTDC`, `BTDC` and `deg Adv` occur side by side: check the sign convention for each angle.
- The number of decimals varies by channel; three at most were seen.

## 2. The binary log (.llgx, .llg5)

Not described by Link. The layout below was checked by parsing three `.llg5` files (Voodoo Pro, firmware 7.2.5) and
one older `.llg` (a G4+ Xtreme PC log) to the last byte, and is the one that public log readers use for `.llgx`
[web: sample-ecu-log-llg5] [assumed: for `.llgx`, no G4X file was available]. Useful when a tuner sends the log itself
instead of a CSV. Little endian; every block starts with its size (uint32, including these 4 bytes) and a 3 letter tag.

| Block | Size | Content (offset from block start) |
| --- | --- | --- |
| `lf3` | 0xD7 | uint32 at 0x07 channel count, uint32 at 0xD3 marker count |
| `ld2` | 0x1C27 | Details as UTF-16LE text in fixed slots: ECU 0x25F, Firmware Version 0x183F, Software Version 0x1907, Data Source 0x19CF, Serial Number 0x1A97, Name 0x1B5F |
| `lm1`, one per marker | 0x1B1 | Byte at 7: 0 = section, 1 = marker; name UTF-16LE at 8; time as double at 0xD0 |
| `ds3`, one per channel | 0x285 | uint32 at 0x07 sample count; uint32 at 0xD3 parameter id; name UTF-16LE at 0xD7; unit at 0x19F; byte 0x267; period in s as double at 0x26C |

After each `ds3` block follow `sample count` pairs of float32: time in seconds, value.

- The parameter id is the `DataId` of `DefaultParameterConfig.rtcr` (1000 = `Engine Speed`, 1001 = `MAP`), so channels
  can be matched without names; see [pclink-2.md](pclink-2.md).
- Where byte 0x267 is 1, the unit field holds a quantity (`Pressure`, `Temperature`, `Lambda`, `Speed`, `Distance`)
  and the values are in **base units**: kPa, °C, lambda, kph
  [assumed: plausible in all samples; ECT 89.2, MAP 60.5, Lambda 0.92]. The user's display units do not matter here,
  unlike in the CSV.
- Every channel has its own time stamps. In the one PC log (the G4+ `.llg`) unchanged points are missing: most
  channels have only two points over 23 s. The three ECU logs keep every sample. Hold the last value, do not draw a
  line between far points.
- ECU sample periods found: 0.002, 0.01, 0.02, 0.05 and 0.2 s. About once a second one step is shorter than the period
  by 1 ms or more (the 0.002 s channels step 0.001 s). Do not assume a fixed step.
- A channel can hold a filler value that looks like data: in ECU Log 2024-03-14 2;04;31 pm.llg5 `LF Wheel Speed` and
  `RF Wheel Speed` read a constant 2559.4 kph at idle [assumed: input not fitted or not valid].

Python to read it (tested on the four samples; keep the file untouched, read only):

```python
import struct
def read_link_log(path):
    b = open(path, "rb").read(); at = 0; channels = []; markers = []
    text = lambda o: b[o:o + 200].decode("utf-16-le", "replace").split("\0")[0]
    while at + 7 <= len(b):
        size, tag = struct.unpack_from("<I", b, at)[0], b[at + 4:at + 6]
        if tag not in (b"lf", b"ld", b"lm", b"ds") or size < 7:
            break
        if tag == b"lm":
            markers.append((struct.unpack_from("<d", b, at + 0xD0)[0], text(at + 8)))
        end = at + size
        if tag == b"ds":
            n, pid = struct.unpack_from("<I", b, at + 7)[0], struct.unpack_from("<I", b, at + 0xD3)[0]
            data = list(struct.iter_unpack("<ff", b[end:end + 8 * n]))
            channels.append((pid, text(at + 0xD7), text(at + 0x19F), data))
            end += 8 * n
        at = end
    return channels, markers
```

**Damaged data exists.** In the sample ECU Log 2024-03-22 11;20;32 am.llg5 unrelated channels turn to nonsense in
the last 0.8 s (from 50.0 s of 50.8 s): RPM -48, battery 4116 V, values of one channel showing up in another. No such
values were found before that. If several unrelated channels become impossible at the same sample, cut the log
there; it is a file problem, not an electrical one.

## 3. Reading rules for both formats

1. List the channels and units, the time range and the real step first. State what is missing for the question.
2. Check for `Record Resume` or `ECU Reconnected` markers. The CSV does not show markers in that sample, so look for
   jumps in slow channels (ECT, battery, `Engine Starts`).
3. In a CSV every channel looks equally fast: a value repeated over many rows was logged slower or did not change.
4. Lambda lags the cylinder by transport and sensor time. Compare it with earlier RPM and load, not with the same row.
5. Zero can mean "not fitted", "in error" or "engine off". Read the status channel of the sensor next to it.
6. Take a target and its actual value from the same file and unit.

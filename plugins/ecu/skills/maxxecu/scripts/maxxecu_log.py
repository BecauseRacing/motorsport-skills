#!/usr/bin/env python3
"""Read and analyse MaxxECU logs: .MaxxECU-Log / .maxxlog (tab), .csv export, .MaxxECU-Zip-log.

Offline, standard library only. Never talks to an ECU and never overwrites an input file.

Subcommands
  info          duration, sample rate, gaps, engine-run segments, units in doubt, tune in the zip
  channels      channel ID, name, min/mean/max, constant, stuck, out of range, status codes
  extract-tune  write the .MaxxECU-save inside a .MaxxECU-Zip-log
  match         does this log belong to this tune? lambda target, ignition, VVT, e-throttle, rev limit
  stats         min/mean/percentiles of chosen channels where a condition holds
  show          chosen channels as a downsampled table
  events        cuts (reasons decoded), voltage, oil and fuel pressure, lean, knock, duty, errors, sync,
                time gaps, joined logs and ECU restarts
  ve            VE table proposal from measured vs target lambda; changes JSON for maxxecu_tune.py apply
  track         target vs actual: lambda, boost, etb, vvt, idle
  tipin         throttle transients and the lambda response
  decode        no log needed: what a number in a state channel means, e.g. decode 585 2112

Channels are matched by the numeric ID in the header ("RPM [61]"), never by name: names can be
renamed by the user and differ between MTune versions. Aliases (rpm, map, lambda...) map to IDs;
`channels --aliases` lists them. --where takes a small safe expression, never eval:
  rpm > 3000 and map > 80        "[61]" > 3000        abs(lambda_err) > 0.05
  d(tps) > 100   (rate per second)        bit(fuel_cut_reason, 0)
Operators: and or not, < <= > >= == !=, + - * /, ( ). A channel is an alias, [ID], or the
quoted log name.

The time axis is built from channel 498 "Log Timestamp", which holds the ms since the previous
sample. Every threshold is an option whose help says [assumed] when it is a rule of thumb; the
output repeats the thresholds in force. Lambda 0.000/0.001/0.002 (no reading, warm-up, error) and
cam 999.9 (invalid) are states, never measurements.

Reads text only: tab (.MaxxECU-Log/.maxxlog), comma or semicolon CSV, a decimal comma in tab or
semicolon files, and those inside a zip log. A binary log (the compressed format of MTune 1.154 and
newer is not documented) stops with how to save it again as text from MTune's log viewer.

Exit codes: 0 ok; 1 findings (match: the log does not fit the tune, events: a problem event, tipin:
a lean or rich response); 2 bad input (one line on stderr).
"""

from __future__ import annotations

import argparse
import bisect
from array import array
from collections import Counter
import json
import math
import re
import sys
import zipfile
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import maxxecu_save as ms  # noqa: E402  tune parser, same folder
import maxxecu_defs  # noqa: E402  MTune definition files, read only when --mtune is given

DEFS = None  # maxxecu_defs.Defs from --mtune DIR: every channel's unit, range and value meanings

MAX_LOG = 512 * 1024 * 1024        # uncompressed log size we accept
MAX_MEMBERS = 64                   # entries in a zip log
MAX_RATIO = 400                    # uncompressed / compressed for a large member: a bomb above this
LOG_SUFFIXES = (".maxxecu-log", ".maxxlog", ".csv", ".txt", ".log")


class LogError(Exception):
    """Bad input: printed as one line, exit code 2."""


# ============================================================================ channel catalogue
# id: (alias, unit, kind, low, high). Names, units, ranges: ecuRealtimeDataDefinitions.xml in MTune.
# kind: temp / abs (absolute pressure) / rel (gauge pressure) / lambda: units the user may change.
CH: Dict[int, Tuple[str, str, str, float, float]] = {
    61: ("rpm", "rpm", "", 0, 18000), 20: ("map", "kPa", "abs", 0, 2000), 19: ("tps", "%", "", 0, 100),
    17: ("iat", "C", "temp", -40, 300), 18: ("clt", "C", "temp", -40, 300), 21: ("vbat", "V", "", 6, 22),
    95: ("baro", "kPa", "abs", 20, 120), 5: ("lambda", "", "lambda", 0.3, 2.4),
    110: ("lambda_a", "", "lambda", 0.3, 2.4), 111: ("lambda_b", "", "lambda", 0.3, 2.4),
    404: ("afr", "", "", 3, 25), 103: ("tps_rate", "%/s", "", -3000, 3000),
    1314: ("map_rate", "kPa/s", "", -2000, 2000), 76: ("rpm_rate", "rpm/s", "", -30000, 30000),
    69: ("runtime", "s", "", 0, 65000), 124: ("ecu_on", "s", "", 0, 65000), 487: ("revlimit", "rpm", "", 0, 16000),
    60: ("ign", "deg BTDC", "", -50, 60), 1382: ("ign2", "deg BTDC", "", -50, 60),
    80: ("ign_corr", "deg", "", -20, 20), 1368: ("ign_main", "deg", "", -20, 80),
    101: ("ign_cut", "%", "", 0, 100), 585: ("ign_cut_reason", "", "", 0, 65535),
    590: ("retard_reason", "", "", 0, 65535), 105: ("dwell", "ms", "", 0, 30),
    479: ("knock_corr", "deg", "", -20, 20), 486: ("knock_acc", "deg", "", 0, 20),
    488: ("knock_count", "", "", 0, 65535), 669: ("knock", "", "", 0, 65535),
    656: ("knock_peak", "", "", 0, 65535), 815: ("knock_sens", "", "", 0, 65535),
    655: ("knock_cyl", "", "", 0, 65535), 1620: ("knock_active", "", "", 0, 65535),
    63: ("fuel_pw", "ms", "", 0, 32), 64: ("duty", "%", "", 0, 100), 263: ("duty2", "%", "", 0, 100),
    273: ("fuel_load", "%", "", 0, 3200), 70: ("ve", "%", "", 0, 500), 93: ("ve_adj", "%", "", 0, 500),
    81: ("lambda_target", "", "lambda", 0.4, 2.4), 1371: ("lambda_target2", "", "lambda", 0.4, 2.4),
    589: ("lambda_err", "", "", -1, 1), 100: ("fuel_cut", "%", "", 0, 100),
    584: ("fuel_cut_reason", "", "", 0, 65535), 670: ("lambda_corr_state", "", "", 0, 2),
    102: ("lambda_corr_a", "%", "", -100, 100), 112: ("lambda_corr_b", "%", "", -100, 100),
    806: ("fuel_target_err", "%", "", -100, 100), 664: ("fuel_target_err_a", "%", "", -100, 100),
    665: ("fuel_target_err_b", "%", "", -100, 100), 106: ("acc_enrich", "%", "", 0, 300),
    501: ("deadtime", "ms", "", 0, 50), 79: ("fuel_trim", "%", "", -100, 1000), 67: ("clt_trim", "%", "", -50, 400),
    68: ("ase_trim", "%", "", -50, 400), 123: ("ltft", "%", "", -30, 30),
    499: ("fuel_press", "kPa", "rel", 0, 3000), 557: ("fuel_press_err", "kPa", "rel", -1000, 1000),
    804: ("oil_press", "kPa", "rel", 0, 3000), 805: ("oil_temp", "C", "temp", -40, 300),
    247: ("fuel_temp", "C", "temp", -40, 125), 246: ("ethanol", "%", "", 0, 100),
    38: ("in_sync", "", "", 0, 32000), 36: ("trig_count", "", "", 0, 32000), 39: ("lost_sync", "", "", 0, 32000),
    40: ("sync_err", "", "", 0, 100), 280: ("boost_target", "kPa", "abs", 0, 2000),
    119: ("boost_duty", "%", "", 0, 100), 496: ("boost_err", "kPa", "rel", -300, 300),
    818: ("idle_target", "rpm", "", 0, 18000), 562: ("idle_err", "rpm", "", -18000, 18000),
    72: ("idle_ign", "%", "", 0, 100), 563: ("idle_air", "%", "", 0, 100),
    188: ("cam_in1", "deg", "", -100, 100), 189: ("cam_ex1", "deg", "", -100, 100),
    192: ("cam_in1_duty", "%", "", -100, 100), 193: ("cam_ex1_duty", "%", "", -100, 100),
    198: ("cam_in_target", "deg", "", -100, 100), 199: ("cam_ex_target", "deg", "", -100, 100),
    1667: ("cam_in1_err", "deg", "", -100, 100), 1668: ("cam_ex1_err", "deg", "", -100, 100),
    1404: ("cam_in1_active", "", "", 0, 1), 204: ("etb", "%", "", 0, 100), 208: ("etb_target", "%", "", 0, 100),
    206: ("pedal", "%", "", 0, 100), 207: ("pedal_backup", "%", "", 0, 100), 489: ("etb_err", "%", "", -100, 100),
    388: ("etb_duty", "%", "", -100, 100), 16: ("vref", "V", "", 0, 5), 78: ("cpu_temp", "C", "temp", -20, 125),
    108: ("err_count", "", "", 0, 100), 71: ("last_err", "", "", 0, 255), 136: ("egt_max", "C", "temp", 0, 1200),
    90: ("gear", "", "", -3, 10), 89: ("speed", "km/h", "", 0, 3000), 498: ("timestamp", "ms", "", 0, 655.35),
}
ALIAS = {v[0]: k for k, v in CH.items()}
CAM_IDS = (188, 189, 190, 191)                    # 9999 raw (999.9) = invalid
LAMBDA_IDS = (5, 110, 111, 1194, 1195, 1196, 1197, 1198, 1199)  # 0.000/0.001/0.002 = ---/warmup/ERROR
LAMBDA_STATUS = {0.0: "no reading (---)", 0.001: "sensor warming up", 0.002: "sensor ERROR"}
CUT_BITS = ["Revlimit", "Antilag", "Traction", "Blip/Revmatch", "Speed limiter", "Launch", "Boost-cut",
            "EGT-cut", "Warning system", "Lean cut", "Shift cut", "Throttle safety", "Commanded engine stop",
            "GP limit", "Overrun", "Other"]
RETARD_BITS = ["Antilag", "Extra table", "CLT corr", "IAT corr", "Launch", "Rolling", "Revlimit", "Traction",
               "Shift cut", "Nitrous", "Idle", "Knock", "Crank", "Locked", "Acc", "Overrun"]
ERROR_CODES = {  # short form of the help's error code list
    11: "IAT sensor", 12: "CLT sensor", 13: "TPS", 14: "e-throttle overtemp/short", 15: "VVT position sensor",
    16: "VVT control", 17: "5 V output", 18: "12V2 missing", 19: "EMI detected", 21: "config: fuel/ign mode",
    22: "config: cylinder count", 23: "O2 reference short", 24: "O2 drive signal", 25: "O2 heater",
    26: "O2 too cold", 27: "O2 too hot", 28: "flex fuel sensor", 29: "MAP sensor", 32: "trigger timeout",
    33: "trigger: too few teeth before sync", 34: "trigger: too many teeth before sync",
    35: "trigger too early", 36: "trigger too late", 37: "trigger pattern", 38: "trigger/cam pattern expected",
    39: "no cam signal", 41: "boost limit", 42: "lean power cut", 43: "EGT cut", 44: "warning level 1",
    45: "warning level 2", 46: "N2O (help) / oil pressure cut (MTune lookup)", 47: "external lambda", 48: "overvoltage cut",
    51: "injector output load", 61: "ETB TPS 1", 62: "ETB pedal", 63: "ETB throttle 1 position control",
    64: "ETB TPS 2", 65: "ETB throttle 2 position control", 79: "EGT short to ground",
    81: "water/methanol low", 82: "CAN: no input module", 83: "CAN: no PWM module", 84: "CAN: PWM module overtemp",
    85: "CAN: no e-throttle module", 86: "CAN: no expansion module (traction module before 1.160)", 87: "CAN: no PDM", 91: "internal I2C",
    92: "internal high temperature", 94: "slave CPU", 95: "table CRC", 97: "hard fault", 98: "watchdog reset",
    99: "bootloader", 111: "too many PWM channels", 112: "lambda signal too lean", 189: "SENT protocol",
    191: "lambda module reference", 192: "lambda module pump", 193: "lambda module heater",
    194: "lambda module too cold", 195: "lambda module too hot", 196: "lambda module comms",
}


def error_name(code: int) -> str:
    if code in ERROR_CODES:
        return ERROR_CODES[code]
    if 54 <= code <= 57:
        return "O2 sensor 2"
    if 66 <= code <= 78:
        return "EGT sensor"
    if 121 <= code <= 175:
        return "analog input"
    if 181 <= code <= 188:
        return f"wideband module {code - 180}"
    if 211 <= code <= 241:
        return "transmission / warning system"
    return "not in the help list"


def meaning(cid: int, v: float) -> Optional[str]:
    """What a logged value means: from --mtune when given, else from the small built-in tables."""
    if not finite(v):
        return None
    if DEFS is not None and cid in DEFS.channels:
        text = DEFS.channels[cid].decode(v)
        if text:
            return text
    if cid in (584, 585):
        return bits(v, CUT_BITS)
    if cid == 590:
        return bits(v, RETARD_BITS)
    if cid == 71:
        return f"{int(v)} {error_name(int(v))}" if v else None
    if cid == 670:
        return {0: "Off", 1: "Active", 2: "Hold"}.get(int(v))
    if cid in LAMBDA_IDS:
        return LAMBDA_STATUS.get(round(v, 3))
    if cid in CAM_IDS and cam_invalid(v):
        return "Invalid"
    return None


def cmd_decode(args) -> int:
    text = meaning(args.channel, args.value)
    if not text:
        raise LogError(f"channel {args.channel} value {args.value:g}: no meaning known"
                       + ("" if DEFS else "; try with --mtune"))
    name = DEFS.channels[args.channel].name if DEFS and args.channel in DEFS.channels else \
        {71: "Last error code", 584: "Fuel cut reason", 585: "Ignition cut reason", 590: "Retard reason"}.get(args.channel, "channel")
    print(f"{name} [{args.channel}] {args.value:g}: {text}")
    return 0


def ch_info(cid: int) -> Tuple[str, Optional[float], Optional[float]]:
    """Unit and defined range of a channel; --mtune wins over the built-in catalogue."""
    if DEFS is not None and cid in DEFS.channels:
        c = DEFS.channels[cid]
        return c.unit, c.minimum, c.maximum
    if cid in CH:
        return CH[cid][1], float(CH[cid][3]), float(CH[cid][4])
    return "", None, None


def cam_invalid(v: float) -> bool:
    return abs(v - 999.9) < 0.05


def bits(value: float, names: List[str]) -> str:
    v = int(value) if math.isfinite(value) else 0
    if v == 0:
        return "none"
    return "+".join(n for k, n in enumerate(names) if v >> k & 1) or str(v)


# ============================================================================ reading

class Log:
    def __init__(self, path: str):
        self.path = path
        self.fmt = ""
        self.names: List[str] = []           # header label without the [ID]
        self.ids: List[Optional[int]] = []
        self.cols: List[array] = []           # one array('d') per header cell
        self.time: List[float] = []
        self.issues: List[str] = []
        self.time_source = ""
        self.tune_bytes: Optional[bytes] = None
        self.tune_name = ""
        self.by_id: Dict[int, int] = {}
        self.restarts: List[int] = []        # rows where a repeated header joined a second log

    @property
    def n(self) -> int:
        return len(self.time)

    def col(self, cid: int) -> Optional[List[float]]:
        k = self.by_id.get(cid)
        return None if k is None else self.cols[k]

    def label(self, cid: int) -> str:
        k = self.by_id.get(cid)
        return f"{self.names[k]} [{cid}]" if k is not None else f"[{cid}]"


def _read_member(archive: zipfile.ZipFile, info: zipfile.ZipInfo, limit: int) -> bytes:
    if info.file_size > limit:
        raise LogError(f"{info.filename}: {info.file_size} bytes unpacked, above the {limit} limit")
    if info.file_size > 1_000_000 and info.file_size > MAX_RATIO * max(info.compress_size, 1):
        raise LogError(f"{info.filename}: compression ratio above {MAX_RATIO}, refusing (zip bomb?)")
    out = bytearray()
    with archive.open(info) as handle:  # stream with a hard cap: the header may lie
        while True:
            chunk = handle.read(1 << 20)
            if not chunk:
                break
            out += chunk
            if len(out) > limit:
                raise LogError(f"{info.filename}: unpacks past the {limit} byte limit")
    return bytes(out)


LOG_FIRST = (".maxxecu-log", ".maxxlog", ".csv")  # inside a zip, these win over .txt / .log
EXPORT_HINT = ("open it in MTune's log viewer and save it again as .MaxxECU-Log (tab text) or export CSV "
               "(metric units) [help: mtune-file_formats, software_releases-1_122]")


def read_log(path: str, rate_hz: Optional[float] = None) -> Log:
    p = Path(path)
    if not p.is_file():
        raise LogError(f"{path}: no such file")
    log = Log(path)
    try:
        if zipfile.is_zipfile(p):
            with zipfile.ZipFile(p) as archive:
                infos = [i for i in archive.infolist() if not i.is_dir()]
                if len(infos) > MAX_MEMBERS:
                    raise LogError(f"{path}: {len(infos)} entries in the zip, expected a log and a tune")
                names = [i.filename.lower() for i in infos]
                logs = [i for i, n in zip(infos, names) if n.endswith(LOG_FIRST)] or \
                       [i for i, n in zip(infos, names) if n.endswith(LOG_SUFFIXES)]
                tunes = [i for i, n in zip(infos, names) if n.endswith(ms.SUFFIX)]
                if len(logs) != 1:
                    raise LogError(f"{path}: {len(logs)} log files in the zip, expected 1 (entries: "
                                   f"{', '.join(i.filename for i in infos[:8])})")
                raw = _read_member(archive, logs[0], MAX_LOG)
                log.fmt = "zip: " + Path(logs[0].filename).name
                if len(tunes) == 1:
                    try:  # a bad tune must not hide the log
                        log.tune_bytes = _read_member(archive, tunes[0], ms.MAX_BYTES)
                        log.tune_name = tunes[0].filename
                    except LogError as error:
                        log.issues.append(f"tune in the zip not read: {error}")
                elif tunes:
                    log.issues.append(f"{len(tunes)} tunes in the zip; none used")
        else:
            if p.stat().st_size > MAX_LOG:
                raise LogError(f"{path}: larger than {MAX_LOG} bytes")
            raw = p.read_bytes()
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as error:
        raise LogError(f"{path}: {error}") from error
    lines = _lines(log, raw)
    del raw  # the bytes are not needed past this point; a log can be hundreds of MB
    _parse_lines(log, lines)
    _build_time(log, rate_hz)
    return log


HEADER = re.compile(r"^(.*?)\s*\[(-?\d+)\]\s*$")


def _binary(raw: bytes) -> bool:
    head = raw[:4096]
    return b"\0" in head or sum(b < 9 or 13 < b < 32 for b in head) > 0.02 * len(head)


def _cells(line: str, sep: str, width: int) -> List[str]:
    parts = line.split(sep)
    while len(parts) > width and not parts[-1].strip():
        parts.pop()  # the trailing tab or comma
    return parts


def _lines(log: Log, raw: bytes) -> List[str]:
    """The non-empty text lines of a text log; LogError for a binary file."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        raw = raw.decode("utf-16").encode("utf-8")  # a CSV re-saved as "Unicode text"
        raw = b"\xef\xbb\xbf" + raw
    if raw[:4] == b"PK\x03\x04":
        raise LogError(f"{log.path}: a zip inside the log or a damaged zip; unpack it and give the log")
    if _binary(raw):
        raise LogError(f"{log.path}: binary data, not a text log. MTune 1.154 and newer can write a compressed log "
                       f"format that is not documented [help: software_releases-1_154, software_releases-1_158]: "
                       + EXPORT_HINT)
    text = raw.decode("utf-8-sig", "replace") if raw[:3] == b"\xef\xbb\xbf" else raw.decode("latin-1")
    return [ln for ln in text.splitlines() if ln.strip()]


def _number(x: str, sep: str) -> float:
    """A cell: empty = missing (NaN); tab or ; files may use a decimal comma. ValueError when not a number."""
    x = x.strip()
    return float(x if sep == "," else x.replace(",", ".")) if x else math.nan


def _parse_lines(log: Log, lines: List[str]) -> None:
    if len(lines) < 2:
        raise LogError(f"{log.path}: no data rows")
    head = lines[0]
    sep = "\t" if "\t" in head else ";" if head.count(";") > head.count(",") else ","
    cells = _cells(head, sep, 0)
    if not any(HEADER.match(c.strip()) for c in cells):
        raise LogError(f"{log.path}: header has no 'Name [ID]' columns; not a MaxxECU log")
    widths = Counter(len(_cells(ln, sep, 0)) for ln in lines[1:50])  # without trailing empty cells
    usual = max(widths, key=widths.get)
    if sep == "," and usual != len(cells):
        merged, part = [], ""  # a user label with a comma in it splits a CSV header cell
        for c in cells:
            part = f"{part},{c}" if part else c
            if HEADER.match(part.strip()):
                merged.append(part)
                part = ""
        if len(merged) < len(cells) and usual <= len(merged) and not part:
            cells = merged
        elif usual > len(cells):
            raise LogError(f"{log.path}: rows have more cells than the header: the comma is both separator and "
                           "decimal mark (localized CSV). " + EXPORT_HINT)
    cells = [c.strip() for c in cells]
    for c in cells:
        m = HEADER.match(c)
        log.names.append(m.group(1) if m else c)
        log.ids.append(int(m.group(2)) if m else None)
    if not log.fmt:
        log.fmt = "tab" if sep == "\t" else "csv"
    missing = [n for n, i in zip(log.names, log.ids) if i is None]
    if missing:
        log.issues.append(f"{len(missing)} columns without [ID], ignored by the analysis: {', '.join(missing[:5])}")
    for k, cid in enumerate(log.ids):
        if cid is not None:
            if cid in log.by_id:
                log.issues.append(f"ID {cid} appears twice; the first column is used")
            else:
                log.by_id[cid] = k
    width = len(cells)
    flat = array("d")
    bad_rows = bad_cells = 0
    for n in range(1, len(lines)):
        ln, lines[n] = lines[n], ""
        parts = _cells(ln, sep, width)
        if len(parts) != width:
            bad_rows += 1
            continue
        if HEADER.match(parts[0].strip()) and parts[0].strip() == cells[0]:
            log.restarts.append(len(flat) // width)  # a second header: two logs joined
            continue
        try:  # fast path: every cell a number
            flat.extend(list(map(float, parts)) if sep == "," or "," not in ln else [_number(x, sep) for x in parts])
            continue
        except ValueError:
            pass
        row = []
        for x in parts:
            try:
                row.append(_number(x, sep))
            except ValueError:
                row.append(math.nan)
                bad_cells += 1
        flat.extend(row)
    del lines[:]
    cols = [flat[k::width] for k in range(width)]
    del flat
    if bad_rows:
        log.issues.append(f"{bad_rows} rows with the wrong number of cells skipped")
    if bad_cells:
        log.issues.append(f"{bad_cells} cells are not numbers (read as missing)")
    if log.restarts:
        log.issues.append(f"the header repeats at row(s) {', '.join(map(str, log.restarts[:5]))}: several logs joined; "
                          "time runs on across each join")
    if not cols or not cols[0]:
        raise LogError(f"{log.path}: no readable data rows")
    empty = [log.names[k] for k, c in enumerate(cols) if log.ids[k] is not None and not any(map(math.isfinite, c))]
    if empty:
        log.issues.append(f"{len(empty)} channels hold no numbers at all: {', '.join(empty[:5])}")
    log.cols = cols


def _build_time(log: Log, rate_hz: Optional[float]) -> None:
    n = len(log.cols[0])
    ts = log.col(498)
    if ts is None:
        hz = rate_hz or 10.0
        log.time = [i / hz for i in range(n)]
        log.time_source = f"row number at {hz:g} Hz"
        log.issues.append(f"no Log Timestamp [498]: time assumes {hz:g} Hz" +
                          ("" if rate_hz else " (set --rate); every duration is a guess"))
        return
    starts = set(log.restarts) | {0}  # the first step of each log is garbage such as -0.01
    good = sorted(v for i, v in enumerate(ts) if i not in starts and math.isfinite(v) and v > 0)
    if not good and n > 1:
        raise LogError(f"{log.path}: Log Timestamp [498] holds no usable step")
    med = good[len(good) // 2] if good else 100.0
    t, fixed = [0.0], 0
    for i in range(1, n):
        v = ts[i]
        if i in starts or not (math.isfinite(v) and v > 0):
            v, fixed = med, fixed + (i not in starts)
        t.append(t[-1] + v / 1000.0)
    log.time = t
    log.time_source = "Log Timestamp [498], ms since the previous row"
    if fixed:
        log.issues.append(f"{fixed} timestamp steps were zero, negative or missing; replaced by the median {med:g} ms")
    over = sum(v > 655.35 for v in good)
    if over:
        log.issues.append(f"{over} timestamp steps above 655.35 ms, the most the ECU channel holds: kept as read")


def tune_for(args, log: Log, required: bool = True):
    if getattr(args, "tune", None):
        try:
            return ms.load(args.tune), args.tune
        except ms.SaveError as error:
            raise LogError(str(error)) from error
    if log.tune_bytes:
        try:
            return ms.parse(log.tune_bytes, log.tune_name), f"tune inside the zip ({log.tune_name})"
        except ms.SaveError as error:
            raise LogError(str(error)) from error
    if required:
        raise LogError("give --tune (the log has no tune inside)")
    return None, ""


# ============================================================================ helpers

def finite(v: float) -> bool:
    return v is not None and math.isfinite(v)


def valid(cid: int, v: float) -> bool:
    """A measured value: not missing, not a lambda status (0.000/0.001/0.002), not cam 999.9 (invalid)."""
    if not finite(v):
        return False
    if cid in LAMBDA_IDS:
        return v > 0.0025
    return not (cid in CAM_IDS and cam_invalid(v))


CLIP_IDS = (20, 214, 499, 804, 1230)  # pressures whose sensor or calibration can saturate


def flat_top(log: "Log", cid: int, run: List[bool],
             min_s: float = 0.5) -> Optional[Tuple[float, float, Tuple[int, int]]]:
    """(value, seconds, longest (first, last) row) when the channel sits exactly at its maximum for min_s or longer while running:
    a sensor or calibration at its limit, so the true value above it is unknown."""
    col = log.col(cid)
    vals = [v for v, r in zip(col or [], run) if r and finite(v)]
    if not vals or max(vals) - min(vals) < 1e-9:
        return None
    top, t = max(vals), log.time
    at = [r and finite(v) and v >= top - 1e-9 for v, r in zip(col, run)]
    spans = runs(at)
    a, b = max(spans, key=lambda s: t[s[1]] - t[s[0]])
    return (top, sum(t[j] - t[i] for i, j in spans), (a, b)) if t[b] - t[a] >= min_s else None


def pressure_fit(log: "Log", run: List[bool]) -> Optional[Tuple[float, List[float]]]:
    """Slope of Primary fuel pressure [499] over MAP while running, and the fitted value per row.

    [499] is the pressure across the injector [help: settings-fuel-pressure_sensor]: a slope of
    about 0 means a MAP-referenced regulator, about -1 a fixed one."""
    fp, mp = log.col(499), log.col(20)
    pairs = [(m, f) for m, f, r in zip(mp or [], fp or [], run) if r and finite(m) and finite(f)]
    if len(pairs) <= 20:
        return None
    mx, my = sum(m for m, _ in pairs) / len(pairs), sum(f for _, f in pairs) / len(pairs)
    var = sum((m - mx) ** 2 for m, _ in pairs)
    slope = sum((m - mx) * (f - my) for m, f in pairs) / var if var else 0.0
    return slope, [my + slope * (m - mx) if finite(m) else math.nan for m in mp]


def resolve(log: Log, key: str) -> Optional[int]:
    """Alias, [ID], ID, or exact log name -> channel ID present in the log."""
    k = key.strip()
    m = re.fullmatch(r"\[?(\d+)\]?", k)
    cid = int(m.group(1)) if m else ALIAS.get(k.lower())
    if cid is None:
        low = re.sub(r"\s*\[\d+\]$", "", k).lower()
        for name, i in zip(log.names, log.ids):
            if i is not None and name.lower() == low:
                cid = i
                break
    return cid if cid in log.by_id else None


def suggest(log: Log, key: str) -> str:
    low = key.lower()
    hits = [f"{n} [{i}]" for n, i in zip(log.names, log.ids) if i is not None and low in n.lower()][:5]
    hits += [f"{a} [{i}]" for a, i in ALIAS.items() if low in a and i in log.by_id][:5]
    return ("did you mean: " + ", ".join(hits)) if hits else "run `channels` to list IDs"


def must(log: Log, cid: int, why: str) -> List[float]:
    c = log.col(cid)
    if c is None:
        name = CH.get(cid, ("",))[0]
        raise LogError(f"{why} needs channel [{cid}] {name}, which is not in the log")
    return c


def first(log: Log, *cids: int) -> Tuple[Optional[int], Optional[List[float]]]:
    """First channel among cids that is logged and not constant."""
    fallback = (None, None)
    for cid in cids:
        c = log.col(cid)
        if c is None:
            continue
        vals = [v for v in c if finite(v)]
        if vals and max(vals) - min(vals) > 1e-9:
            return cid, c
        if fallback[0] is None:
            fallback = (cid, c)
    return fallback


def rate(log: Log, col: Sequence[float], window: float = 0.1) -> List[float]:
    """Per-second derivative over about +/- window s; logged values are step-held, so not finer."""
    t, n = log.time, len(col)
    out = [0.0] * n
    window = max(window, 1.01 * median_step(t, 0.0))
    j0 = j1 = 0
    for i in range(n):
        while j0 < i and t[i] - t[j0] > window:
            j0 += 1
        j1 = max(j1, i)
        while j1 + 1 < n and t[j1 + 1] - t[i] <= window:
            j1 += 1
        dt = t[j1] - t[j0]
        if dt > 0 and finite(col[j1]) and finite(col[j0]):
            out[i] = (col[j1] - col[j0]) / dt
    return out


def median_step(t: List[float], default: float) -> float:
    """Median time between rows, s; `default` for a log of one row."""
    return pct([b - a for a, b in zip(t, t[1:])], 50) if len(t) > 1 else default


def pct(vals: List[float], p: float) -> float:
    if not vals:
        return math.nan
    s = sorted(vals)
    k = (len(s) - 1) * p / 100
    lo = int(k)
    return s[lo] + (s[min(lo + 1, len(s) - 1)] - s[lo]) * (k - lo)


def fmt(v, digits: int = 3) -> str:
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "-"
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e9:
            return str(int(v))
        return f"{v:.0f}" if abs(v) >= 1000 else f"{v:.{digits}f}".rstrip("0").rstrip(".")
    return str(v)


def table(rows: List[List[str]], header: List[str]) -> str:
    w = [max(len(str(r[k])) for r in rows + [header]) for k in range(len(header))]
    line = lambda r: "  ".join(str(c).ljust(w[k]) for k, c in enumerate(r)).rstrip()  # noqa: E731
    return "\n".join([line(header)] + [line(r) for r in rows])


def runs(mask: Sequence[bool]) -> List[Tuple[int, int]]:
    out, start = [], None
    for i, m in enumerate(mask):
        if m and start is None:
            start = i
        elif not m and start is not None:
            out.append((start, i - 1))
            start = None
    if start is not None:
        out.append((start, len(mask) - 1))
    return out


def running(log: Log, min_rpm: float) -> List[bool]:
    rpm = log.col(61)
    if rpm is None:
        return [True] * log.n
    return [finite(r) and r >= min_rpm for r in rpm]


def emit(obj) -> None:
    def clean(o):
        if isinstance(o, float):
            return None if not math.isfinite(o) else round(o, 5)
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        return o
    print(json.dumps(clean(obj), indent=1))


# ============================================================================ filter expressions

class ExprError(LogError):
    pass


_TOK = re.compile(r"""\s*(?:(?P<num>\d+\.\d*|\.\d+|\d+)|(?P<id>\[\d+\])|(?P<str>"[^"]*"|'[^']*')|
    (?P<op><=|>=|==|!=|[<>()+\-*/,])|(?P<name>[A-Za-z_][A-Za-z0-9_]*))""", re.X)


class Expr:
    """Compile a filter to a function row -> float. Never uses eval."""

    def __init__(self, text: str, log: Log):
        self.log, self.toks, self.p = log, [], 0
        s, pos = text.strip(), 0
        while pos < len(s):
            m = _TOK.match(s, pos)
            if not m or m.end() == pos:
                raise ExprError(f"cannot read the filter near {s[pos:pos + 20]!r}")
            pos = m.end()
            kind, val = m.lastgroup, m.group(m.lastgroup)
            if kind in ("str", "id"):
                kind, val = "name", val[1:-1] if kind == "str" else val
            elif kind == "name" and val.lower() in ("and", "or", "not"):
                kind, val = "op", val.lower()
            self.toks.append((kind, val))
            while pos < len(s) and s[pos].isspace():
                pos += 1
        if not self.toks:
            raise ExprError("empty filter")
        self.fn = self._or()
        if self.p != len(self.toks):
            raise ExprError(f"unexpected {self.toks[self.p][1]!r} in the filter")

    def _peek(self):
        return self.toks[self.p] if self.p < len(self.toks) else ("eof", "")

    def _take(self, val=None):
        tok = self._peek()
        if val is not None and tok[1] != val:
            raise ExprError(f"expected {val!r} in the filter, found {tok[1] or 'the end'!r}")
        self.p += 1
        return tok

    def _binary(self, sub, ops, make):
        a = sub()
        while self._peek()[0] == "op" and self._peek()[1] in ops:
            op = self._take()[1]
            a = make(op, a, sub())
        return a

    def _or(self):
        return self._binary(self._and, ("or",), lambda o, a, b: lambda i: float(bool(a(i)) or bool(b(i))))

    def _and(self):
        return self._binary(self._not, ("and",), lambda o, a, b: lambda i: float(bool(a(i)) and bool(b(i))))

    def _not(self):
        if self._peek() == ("op", "not"):
            self._take()
            a = self._not()
            return lambda i: 0.0 if a(i) else 1.0
        return self._cmp()

    def _cmp(self):
        cmp = {"<": lambda x, y: x < y, "<=": lambda x, y: x <= y, ">": lambda x, y: x > y,
               ">=": lambda x, y: x >= y, "==": lambda x, y: abs(x - y) < 1e-9, "!=": lambda x, y: abs(x - y) >= 1e-9}
        return self._binary(self._sum, tuple(cmp), lambda o, a, b: lambda i: float(cmp[o](a(i), b(i))))

    def _sum(self):
        return self._binary(self._prod, ("+", "-"),
                            lambda o, a, b: (lambda i: a(i) + b(i)) if o == "+" else (lambda i: a(i) - b(i)))

    def _prod(self):
        return self._binary(self._unary, ("*", "/"), lambda o, a, b: (lambda i: a(i) * b(i)) if o == "*"
                            else (lambda i: a(i) / b(i) if b(i) else math.nan))

    def _unary(self):
        if self._peek() == ("op", "-"):
            self._take()
            a = self._unary()
            return lambda i: -a(i)
        return self._atom()

    def _atom(self):
        kind, val = self._take()
        if kind == "num":
            v = float(val)
            return lambda i: v
        if (kind, val) == ("op", "("):
            a = self._or()
            self._take(")")
            return a
        if kind == "name":
            if val.lower() in ("abs", "d", "bit", "min", "max") and self._peek() == ("op", "("):
                return self._func(val.lower())
            c = self._channel(val)
            return lambda i: c[i]
        raise ExprError(f"unexpected {val!r} in the filter")

    def _channel(self, key: str) -> List[float]:
        cid = resolve(self.log, key)
        if cid is None:
            raise ExprError(f"unknown channel {key!r}; {suggest(self.log, key)}")
        return self.log.col(cid)

    def _func(self, name: str):
        self._take("(")
        if name == "d":
            kind, val = self._take()
            if kind != "name":
                raise ExprError("d() takes a channel")
            dc = rate(self.log, self._channel(val))
            self._take(")")
            return lambda i: dc[i]
        args = [self._or()]
        while self._peek() == ("op", ","):
            self._take()
            args.append(self._or())
        self._take(")")
        if name == "abs":
            return lambda i: abs(args[0](i))
        if name == "bit":
            if len(args) != 2:
                raise ExprError("bit() takes (channel, bit number)")
            a, b = args
            return lambda i: float(int(a(i)) >> int(b(i)) & 1) if finite(a(i)) else 0.0
        f = min if name == "min" else max
        return lambda i: f(x(i) for x in args)

    def mask(self) -> List[bool]:
        out = []
        for i in range(self.log.n):
            try:
                v = self.fn(i)
            except (ValueError, OverflowError, TypeError, ZeroDivisionError):
                v = 0.0
            out.append(bool(v) and finite(v))
        return out


def select(log: Log, args) -> List[bool]:
    m = [True] * log.n
    t0, t1 = getattr(args, "t_from", None), getattr(args, "t_to", None)
    if t0 is not None or t1 is not None:
        m = [(t0 is None or t >= t0) and (t1 is None or t <= t1) for t in log.time]
    if getattr(args, "where", None):
        m = [a and b for a, b in zip(m, Expr(args.where, log).mask())]
    return m


# ============================================================================ units and plausibility

def unit_doubts(log: Log, min_rpm: float = 400) -> List[str]:
    """Channels whose values look like another unit system (MTune before 1.146 could log imperial)."""
    run = running(log, min_rpm)
    out = []

    def vals(cid, mask=None):
        c = log.col(cid)
        if c is None:
            return []
        return [v for k, v in enumerate(c) if finite(v) and (mask is None or mask[k])]
    clt = vals(18, run)
    if clt and pct(clt, 50) > 125:
        out.append(f"CLT [18] median {pct(clt, 50):.0f} while running: looks like F, the analysis expects C")
    off = [not r for r in run]
    for cid, name in ((20, "MAP"), (95, "Baro")):
        engine_off = cid == 95 or any(off)  # baro, or MAP with the engine stopped: about 100 kPa
        v = vals(cid, off if cid == 20 and any(off) else None)
        if not v:
            continue
        med = pct(v, 50)
        if med < 3:
            out.append(f"{name} [{cid}] median {med:.2f}: looks like bar, the analysis expects kPa")
        elif med < 16:  # below 16 kPa absolute even a running engine on overrun does not stay
            out.append(f"{name} [{cid}] median {med:.1f}" + (" with the engine off" if engine_off else " while running")
                       + ": looks like psi, expected kPa")
        elif 18 < med < 32 and engine_off:
            out.append(f"{name} [{cid}] median {med:.1f}: looks like inHg, expected kPa")
    for cid, name, low in ((499, "fuel pressure", 90), (804, "oil pressure", 60)):
        v = vals(cid, run)
        if v and pct(v, 95) < 12:
            out.append(f"{name} [{cid}] p95 {pct(v, 95):.1f} while running: looks like bar, expected kPa")
        elif v and pct(v, 95) < low:
            out.append(f"{name} [{cid}] p95 {pct(v, 95):.0f} while running: low for kPa; psi?")
    lam = vals(5, run)
    if lam and pct(lam, 50) > 5:
        out.append(f"Lambda [5] median {pct(lam, 50):.1f}: an AFR, not lambda")
    return out


def channel_flags(log: Log, cid: int, col: List[float], run: List[bool]) -> List[str]:
    vals = [v for v in col if finite(v)]
    flags = []
    if not vals:
        return ["no numbers"]
    bad = sum(map(cam_invalid, vals)) if cid in CAM_IDS else 0
    if bad == len(vals):
        return ["always 999.9 = invalid (no cam signal or not set up)"]
    if bad:
        flags.append(f"{bad} rows invalid (999.9)")
        vals = [v for v in vals if not cam_invalid(v)]
    if cid in LAMBDA_IDS:
        codes = Counter(what for v in vals for code, what in LAMBDA_STATUS.items() if abs(v - code) < 1e-6)
        flags += [f"{n} rows {what}" for what, n in codes.items()]
        vals = [v for v in vals if valid(cid, v)]
    if 675 <= cid <= 700 and any(abs(v + 0.1) < 1e-6 for v in vals):
        flags.append("PDM output fault (-0.1) seen")
    if not vals:
        return flags
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-9:
        flags.append("constant")
    elif cid in (61, 20, 5, 17, 18, 21, 64, 60, 499, 804):
        live = [v for v, r in zip(col, run) if r and finite(v)]
        if len(live) > 20 and max(live) - min(live) < 1e-9:
            flags.append("stuck while the engine runs")
    top = flat_top(log, cid, run) if cid in CLIP_IDS else None
    if top:
        flags.append(f"flat at its maximum {fmt(top[0])} for {top[1]:.1f} s: sensor or calibration at its limit?")
    _, low, high = ch_info(cid)
    if cid not in CAM_IDS and (low is not None and lo < low - 1e-6 or high is not None and hi > high + 1e-6):
        if low is not None and high is not None:
            flags.append(f"outside the defined range {fmt(float(low))}..{fmt(float(high))}")
    return flags


# ============================================================================ info / channels / show / stats

def cmd_info(args) -> int:
    log = read_log(args.log, args.rate)
    t = log.time
    steps = [b - a for a, b in zip(t, t[1:])]
    med = median_step(t, math.nan)
    gaps = [(t[i], s) for i, s in enumerate(steps) if s > args.gap]
    run = running(log, args.min_rpm)
    cuts = {i + 1 for i, s in enumerate(steps) if s > args.gap} | set(log.restarts)  # a segment ends at a gap or join
    split = [r and i not in cuts for i, r in enumerate(run)]
    segs = [(t[a], t[b]) for a, b in runs(split) if t[b] - t[a] >= args.min_seg]
    rpm = log.col(61)
    tune, tsrc = (None, "")
    if log.tune_bytes:
        try:
            tune, tsrc = tune_for(args, log, required=False)
        except LogError as error:
            log.issues.append(str(error))
    doubts = unit_doubts(log, args.min_rpm)
    missing = [f"{CH[c][0]} [{c}]" for c in (61, 20, 5, 81, 60, 64, 18, 21, 498) if c not in log.by_id]
    out = {
        "file": log.path, "format": log.fmt, "rows": log.n, "channels": len(log.names),
        "duration_s": t[-1] if t else 0, "time_source": log.time_source,
        "median_step_ms": med * 1000, "rate_hz": 1 / med if med else math.nan,
        "gaps": [{"at_s": a, "length_s": s} for a, s in gaps[: args.max_gaps]], "gap_count": len(gaps),
        "running_s": sum(s for i, s in enumerate(steps) if run[i] and run[i + 1] and i + 1 not in cuts),
        "joined_logs_at_rows": log.restarts,
        "max_rpm": max((v for v in rpm if finite(v)), default=math.nan) if rpm else None,
        "segments": [{"from_s": a, "to_s": b} for a, b in segs],
        "unit_doubts": doubts, "issues": log.issues, "missing_core_channels": missing,
        "tune": ({"source": tsrc, **tune.info} if tune else None),
    }
    if args.json:
        emit(out)
        return 0
    print(f"{log.path}  [{log.fmt}]")
    print(f"rows {log.n}, channels {len(log.names)}, duration {out['duration_s']:.1f} s, "
          f"median step {med * 1000:.1f} ms ({out['rate_hz']:.1f} Hz); time from {log.time_source}")
    print(f"engine running (RPM >= {args.min_rpm:g}) {out['running_s']:.1f} s, max RPM {fmt(out['max_rpm'])}")
    print(f"steps longer than {args.gap:g} s: {len(gaps)}" +
          "".join(f"\n  at {a:.2f} s: {s:.2f} s" for a, s in gaps[: args.max_gaps]))
    print(f"running segments of at least {args.min_seg:g} s: {len(segs)}")
    for a, b in segs[: args.max_segments]:
        print(f"  {a:8.1f} .. {b:8.1f} s  ({b - a:.1f} s)")
    if missing:
        print("core channels not logged: " + ", ".join(missing))
    for d in doubts:
        print("UNITS? " + d)
    for i in log.issues:
        print("note: " + i)
    if tune:
        print(f"tune: {tsrc}: " + ", ".join(f"{k} {v}" for k, v in tune.info.items() if k != "ECUSerial"))
    return 0


def cmd_channels(args) -> int:
    log = read_log(args.log, args.rate)
    if args.aliases:
        for a, cid in sorted(ALIAS.items(), key=lambda x: x[1]):
            print(f"{cid:5d}  {a:20s} {CH[cid][1]}" + ("   (in this log)" if cid in log.by_id else ""))
        return 0
    run = running(log, args.min_rpm)
    mask = select(log, args)
    rows, out, every = [], [], all(mask)
    try:
        pat = re.compile(args.pattern, re.I) if args.pattern else None
    except re.error as error:
        raise LogError(f"bad pattern {args.pattern!r}: {error}") from None
    for k, (name, cid) in enumerate(zip(log.names, log.ids)):
        if cid is None or (pat and not pat.search(f"{name} {cid} {CH.get(cid, ('',))[0]}")):
            continue
        flags = channel_flags(log, cid, log.cols[k], run)
        if args.changing and "constant" in flags:
            continue
        # lambda states and cam 999.9 are not measurements
        picked = log.cols[k] if every else [v for v, m in zip(log.cols[k], mask) if m]
        if cid in LAMBDA_IDS or cid in CAM_IDS:
            vals = [v for v in picked if valid(cid, v)]
        else:
            vals = list(filter(math.isfinite, picked))
        unit = ch_info(cid)[0]
        codes = sorted(v for v in set(vals) if meaning(cid, v))
        if codes and len(codes) <= 8:
            flags = flags + ["values: " + ", ".join(f"{fmt(v)}={meaning(cid, v)}" for v in codes)]
        mean = sum(vals) / len(vals) if vals else math.nan
        repeat = sum(1 for a, b in zip(vals, vals[1:]) if a == b) / max(len(vals) - 1, 1)
        rec = {"id": cid, "name": name, "alias": CH.get(cid, ("",))[0], "unit": unit, "min": min(vals, default=math.nan),
               "mean": mean, "max": max(vals, default=math.nan), "repeated": repeat, "flags": flags}
        out.append(rec)
        rows.append([str(cid), name[:34], rec["alias"], unit, fmt(rec["min"]), fmt(mean), fmt(rec["max"]),
                     f"{repeat * 100:.0f}%", "; ".join(flags)])
    if args.json:
        emit({"channels": out, "unit_doubts": unit_doubts(log, args.min_rpm)})
        return 0
    if not rows:
        print("no channel matches")
        return 0
    print(table(rows[: None if args.all else args.limit],
                ["id", "name", "alias", "unit", "min", "mean", "max", "same", "flags"]))
    if not args.all and len(rows) > args.limit:
        print(f"... {len(rows) - args.limit} more (--all)")
    print("same = share of rows equal to the previous row: high is normal for slow channels; "
          "the ECU stores only changes [help: settings-configuration-ecu_logging_settings]")
    for d in unit_doubts(log, args.min_rpm):
        print("UNITS? " + d)
    return 0


def pick(log: Log, spec: Optional[str], default: Sequence[int]) -> List[int]:
    if not spec:
        return [c for c in default if c in log.by_id]
    out = []
    for key in spec.split(","):
        cid = resolve(log, key)
        if cid is None:
            raise LogError(f"unknown channel {key!r}; {suggest(log, key)}")
        out.append(cid)
    return out


CORE = (61, 20, 19, 204, 5, 81, 60, 64, 18, 17, 21, 499, 804)


def cmd_stats(args) -> int:
    log = read_log(args.log, args.rate)
    mask = select(log, args)
    out = []
    for cid in pick(log, args.channels, CORE):
        vals = [v for v, m in zip(log.col(cid), mask) if m and valid(cid, v)]
        out.append({"id": cid, "name": log.label(cid), "n": len(vals), "min": min(vals, default=math.nan),
                    "p5": pct(vals, 5), "p50": pct(vals, 50), "mean": sum(vals) / len(vals) if vals else math.nan,
                    "p95": pct(vals, 95), "max": max(vals, default=math.nan)})
    if args.json:
        emit({"rows": sum(mask), "stats": out})
        return 0
    print(f"{sum(mask)} of {log.n} rows selected; lambda status values and cam 999.9 left out")
    print(table([[o["name"], str(o["n"])] + [fmt(o[k]) for k in ("min", "p5", "p50", "mean", "p95", "max")]
                 for o in out], ["channel", "n", "min", "p5", "p50", "mean", "p95", "max"]))
    return 0


def cmd_show(args) -> int:
    log = read_log(args.log, args.rate)
    cids = pick(log, args.channels, (61, 20, 204, 5, 81, 60, 64))
    idx = [i for i, m in enumerate(select(log, args)) if m]
    if args.every:
        keep, last = [], -1e18
        for i in idx:
            if log.time[i] - last >= args.every:
                keep.append(i)
                last = log.time[i]
        idx = keep
    if len(idx) > args.max_rows:
        step = len(idx) / args.max_rows
        idx = [idx[int(k * step)] for k in range(args.max_rows)]
    rows = [[f"{log.time[i]:.2f}"] + [fmt(log.col(c)[i]) for c in cids] for i in idx]
    if args.json:
        emit({"columns": ["time_s"] + [log.label(c) for c in cids], "rows": rows})
        return 0
    print(table(rows, ["t s"] + [CH[c][0] if c in CH else str(c) for c in cids]))
    return 0


def write_out(path: Path, data: bytes, force: bool, hint: str) -> None:
    """Create the file, or replace it with --force; created exclusively, so no other writer is overwritten."""
    try:
        with open(path, "wb" if force else "xb") as fh:
            fh.write(data)
    except FileExistsError:
        raise LogError(f"{path} exists ({hint})") from None
    except OSError as error:
        raise LogError(f"{path}: {error.strerror or error}") from None


def cmd_extract_tune(args) -> int:
    log = read_log(args.log)
    if not log.tune_bytes:
        raise LogError(f"{args.log}: no .MaxxECU-save inside (only a .MaxxECU-Zip-log has one)")
    out = Path(args.out) if args.out else Path(args.log).with_suffix(".MaxxECU-save")
    if out.resolve() == Path(args.log).resolve():
        raise LogError("the output would replace the input")
    ms.parse(log.tune_bytes, log.tune_name)  # refuse to write something that is not a tune
    write_out(out, log.tune_bytes, args.force, "use --force or --out")
    print(f"wrote {out} ({len(log.tune_bytes)} bytes) from {Path(log.tune_name).name}")
    return 0


# ============================================================================ tune lookups

def table_track(log: Log, tbl: "ms.Table", why: str) -> Tuple[Optional[Callable[[int], float]], List[str]]:
    """Return row -> table value using the axes' AxisDataSource channels from the log."""
    need = [(tbl.x.source, len(tbl.x.values)), (tbl.y.source, len(tbl.y.values)), (tbl.z.source, len(tbl.z.values))]
    cols, missing = [], []
    for src, size in need:
        if size <= 1:
            cols.append(None)
        elif src in log.by_id:
            cols.append(log.col(src))
        else:
            cols.append(None)
            missing.append(f"[{src}] {CH.get(src, ('',))[0]}".strip())
    if missing:
        return None, [f"{why}: axis channel(s) not logged: {', '.join(missing)}"]
    def f(i: int) -> float:
        vals = [c[i] if c is not None else 0.0 for c in cols]
        if not all(finite(v) for v in vals):
            return math.nan
        return tbl.lookup(*vals)
    return f, []


def lambda_table(tune) -> Optional["ms.Table"]:
    return tune.table("Lambda Table 1") or tune.table("Lambda Table")


def _compare(rows: List[int], logged: List[float], expect: Callable[[int], float], tol: float) -> Optional[dict]:
    diffs = []
    for i in rows:
        e = expect(i)
        if finite(e) and finite(logged[i]):
            diffs.append(logged[i] - e)
    if len(diffs) < 20:
        return None
    absd = [abs(d) for d in diffs]
    return {"n": len(diffs), "within": sum(a <= tol for a in absd) / len(diffs), "median_abs": pct(absd, 50),
            "median": pct(diffs, 50), "p95_abs": pct(absd, 95), "tol": tol}


def cmd_match(args) -> int:
    log = read_log(args.log, args.rate)
    tune, tsrc = tune_for(args, log)
    run = running(log, args.min_rpm)
    rows = [i for i, r in enumerate(run) if r]
    checks: List[dict] = []

    def add(name, verdict, detail, strong=False):
        checks.append({"check": name, "verdict": verdict, "detail": detail, "strong": strong})
    if not rows:
        raise LogError("the engine never runs in this log (RPM [61] below --min-rpm)")
    cut = cut_mask(log)
    cuts = [i for i in rows if cut[i]]
    clean = sorted(set(rows) - set(cuts))
    # 1 lambda target
    lt, tgt = lambda_table(tune), log.col(81)
    if lt is None:
        add("lambda target", "unknown", "tune has no Lambda Table 1")
    elif tgt is None:
        add("lambda target", "unknown", "Lambda target [81] not logged")
    else:
        f, miss = table_track(log, lt, "Lambda Table 1")
        c = _compare(clean, tgt, f, args.lambda_tol) if f else None
        if c is None:
            add("lambda target", "unknown", "; ".join(miss) or "too few rows")
        else:
            v = "fits" if c["within"] >= 0.8 else "differs" if c["within"] < 0.4 else "partly"
            add("lambda target", v, f"Lambda target [81] vs Lambda Table 1 lookup: {c['within'] * 100:.0f}% of "
                f"{c['n']} rows within {args.lambda_tol:g}, median diff {c['median']:+.3f} (log - tune). "
                "Extra fuel tables set to modify the lambda target and target limits also move [81]", True)
    # 2 ignition
    it, ign = tune.table("IgnAdv Table 1"), log.col(60)
    if it is None or ign is None:
        add("ignition", "unknown", "no IgnAdv Table 1 in the tune" if it is None else "Ignition angle [60] not logged")
    else:
        f, miss = table_track(log, it, "IgnAdv Table 1")
        corr = log.col(80)
        if f and corr is not None:
            g = lambda i: f(i) + corr[i]  # noqa: E731  [assumed] angle = main table + total correction
        else:
            g = f
        c = _compare(clean, ign, g, args.ign_tol if corr is not None else args.ign_tol * 3) if g else None
        if c is None:
            add("ignition", "unknown", "; ".join(miss) or "too few rows")
        else:
            v = "fits" if c["within"] >= 0.7 else "differs" if c["within"] < 0.3 else "partly"
            add("ignition", v, f"Ignition angle [60] vs IgnAdv Table 1" + (" + Total ignition correction [80]"
                if corr is not None else " (no [80] logged: wider tolerance)") +
                f": {c['within'] * 100:.0f}% of {c['n']} rows within {c['tol']:g} deg, median diff {c['median']:+.1f}",
                True)
    # 3 VE channel
    vt, vech = tune.table("VE Table 1"), log.col(70)
    if vt is not None and vech is not None:
        f, miss = table_track(log, vt, "VE Table 1")
        c = _compare(clean, vech, f, 0.6) if f else None
        if c:
            add("VE", "fits" if c["within"] >= 0.8 else "differs" if c["within"] < 0.4 else "partly",
                f"VE table 1 [70] vs lookup: {c['within'] * 100:.0f}% within 0.6", True)
    # 4 rev limit
    rpm = log.col(61)
    lim_name, lim = ms.rev_limit(tune)
    if lim and rpm:
        top = max(rpm[i] for i in rows)
        reasons = [c for c in (log.col(584), log.col(585)) if c]
        at = [rpm[i] for i in rows if any(finite(c[i]) and int(c[i]) & 1 for c in reasons)]
        rng = tune.number("Revlimit Ctrlrange", 0) or 0
        if top > lim + rng + 300:
            add("rev limit", "differs", f"RPM reaches {top:.0f}, above {lim_name} {lim:.0f} + range {rng:.0f}")
        elif at and abs(pct(at, 50) - lim) > max(rng, 200) + 300:
            add("rev limit", "differs", f"cut reason Revlimit at about {pct(at, 50):.0f} RPM, tune limit {lim:.0f} "
                "(a secondary, CLT or launch limit can also cause this)")
        else:
            add("rev limit", "fits" if at else "unknown", f"max RPM {top:.0f}, {lim_name} {lim:.0f}" +
                (f", cut reason Revlimit at about {pct(at, 50):.0f} RPM" if at else ""))
    # 5 VVT
    cam = log.col(188)
    if cam is not None and any(map(finite, cam)) and tune.number("VVT1 Enable") is not None:
        seen = [v for v in cam if finite(v) and not cam_invalid(v)]
        if tune.number("VVT1 Enable") and not seen:
            add("VVT", "differs", "VVT1 Enable is on but Intake cam 1 position [188] is invalid (999.9) in every row: "
                "different tune, or no cam signal")
        elif not tune.number("VVT1 Enable") and seen and max(seen) - min(seen) > 3:
            add("VVT", "differs", "VVT1 Enable is off but the intake cam position moves")
        else:
            add("VVT", "fits", "VVT1 Enable and cam position [188] agree")
    # 6 e-throttle
    etb = log.col(204)
    e = [v for v in etb or [] if finite(v)]
    if e and tune.number("DBW Enable") is not None:
        moving = max(e) - min(e) > 5
        on = bool(tune.number("DBW Enable"))
        add("e-throttle", "fits" if on == moving else "differs",
            f"DBW Enable {int(on)}, Main throttle 1 position [204] {'moves' if moving else 'does not move'}")
    # 7 logging list
    logged = {i for i in log.ids if i is not None} - {498}
    best = None
    for prefix, count in (("LoggingV2 CH", "LoggingV2"), ("Logging CH", "Logging")):
        lst = {int(v) for k, v in ((k, tune.number(k)) for k in tune.items if re.fullmatch(re.escape(prefix) + r"\d+", k))
               if v} - {498}
        if lst:
            j = len(lst & logged) / len(lst | logged)
            if best is None or j > best[0]:
                best = (j, count, len(lst))
    if best and tune.number("Logging Everything Enable"):  # name says "all values" (GEN2 TRACK/RACE) [inferred]
        add("logged channel list", "unknown", "Logging Everything Enable is on: the ECU logs every channel, "
            "so its channel list proves nothing")
    elif best:
        j, name, size = best
        v = "fits" if j > 0.95 else "differs" if j < 0.5 else "partly"
        add("logged channel list", v, f"log channels vs the tune's {name} list ({size} IDs): overlap {j * 100:.0f}%. "
            "Only an ECU-internal log must match; a PC log records all channels")
    doubts = unit_doubts(log, args.min_rpm)
    strong_bad = [c for c in checks if c["verdict"] == "differs" and c["strong"]]
    bad = [c for c in checks if c["verdict"] == "differs"]
    good = [c for c in checks if c["verdict"] == "fits" and c["strong"]]
    verdict = ("does not fit" if strong_bad or len(bad) >= 2 else "fits" if good and not bad else "undecided")
    if args.json:
        emit({"tune": tsrc, "verdict": verdict, "checks": checks, "unit_doubts": doubts})
    else:
        print(f"tune: {tsrc}")
        for c in checks:
            print(f"  {c['verdict']:8s} {c['check']}: {c['detail']}")
        for d in doubts:
            print("  UNITS? " + d)
        print(f"verdict: {verdict} (log against this tune)")
        if verdict == "does not fit":
            print("what differs: " + "; ".join(c["check"] for c in bad))
    return 1 if verdict == "does not fit" else 0


# ============================================================================ events

class Ev:
    def __init__(self, t0, t1, kind, text, severity="problem"):
        self.t0, self.t1, self.kind, self.text, self.severity = t0, t1, kind, text, severity


def _cond(log: Log, mask: List[bool], kind: str, text: Callable[[int, int], str], min_len: float = 0.0,
          severity: str = "problem") -> List[Ev]:
    t = log.time
    return [Ev(t[a], t[b], kind, text(a, b), severity) for a, b in runs(mask) if t[b] - t[a] >= min_len]


def _peak(col, a, b, f=max):
    vals = [v for v in col[a:b + 1] if finite(v)]
    return f(vals) if vals else math.nan


def find_events(log: Log, args) -> List[Ev]:
    ev: List[Ev] = []
    t, n = log.time, log.n
    run = running(log, args.min_rpm)
    rpm = log.col(61) or [math.nan] * n
    # cuts and their reasons (bit fields)
    for cid, kind, names in ((584, "fuel-cut", CUT_BITS), (585, "ign-cut", CUT_BITS), (590, "retard", RETARD_BITS)):
        c = log.col(cid)
        if c is None:
            continue
        state = [int(v) if finite(v) else 0 for v in c]
        for a, b in runs([s != 0 for s in state]):
            codes = sorted(set(state[a:b + 1]))
            ev.append(Ev(t[a], t[b], kind, f"{log.label(cid)} = {', '.join(meaning(cid, x) or str(x) for x in codes)} "
                         f"(raw {','.join(map(str, codes))}), RPM up to {_peak(rpm, a, b):.0f}",
                         "info" if kind == "retard" else "problem"))
    for cid, kind in ((100, "fuel-cut"), (101, "ign-cut")):
        c = log.col(cid)
        if c is not None and log.col(cid + 484) is None:  # amount, only when the reason is not logged
            ev += _cond(log, [finite(v) and v > 0 for v in c], kind,
                        lambda a, b, c=c, cid=cid: f"{log.label(cid)} up to {_peak(c, a, b):.0f}%")
    # a sensor at its limit: the curve looks steady, the real value is unknown
    for cid in CLIP_IDS:
        top = flat_top(log, cid, run) if cid in log.by_id else None
        if top:
            a, b = top[2]
            ev.append(Ev(t[a], t[b], "sensor-limit", f"{log.label(cid)} sits exactly at its maximum "
                         f"{fmt(top[0])} for {top[1]:.1f} s in total: sensor or calibration at its limit, the real "
                         "pressure can be higher"))
    # voltage
    vb = log.col(21)
    if vb:
        ev += _cond(log, [r and finite(v) and v < args.vbat_low for v, r in zip(vb, run)], "voltage",
                    lambda a, b: f"battery {_peak(vb, a, b, min):.2f} V while running (< {args.vbat_low:g})", 0.2)
        ev += _cond(log, [finite(v) and v > args.vbat_high for v in vb], "voltage",
                    lambda a, b: f"battery {_peak(vb, a, b):.2f} V (> {args.vbat_high:g})", 0.2)
    # oil pressure
    op = log.col(804)
    if op:
        low = [r and finite(v) and finite(x) and x > args.oil_rpm and v < args.oil_min for v, x, r in zip(op, rpm, run)]
        ev += _cond(log, low, "oil-pressure", lambda a, b: f"oil pressure {_peak(op, a, b, min):.0f} kPa above "
                    f"{args.oil_rpm:g} RPM (< {args.oil_min:g})", 0.2)
    # A drop below the fitted line is a delivery problem (pump, filter), not the regulator type.
    fp, mp = log.col(499), log.col(20)
    fitted = pressure_fit(log, run)
    if fitted:
        slope, fit = fitted
        kind = ("MAP-referenced regulator" if abs(slope) < 0.3 else "fixed regulator (differential falls as MAP rises)"
                if -1.3 < slope < -0.6 else "regulator type unclear")
        ev.append(Ev(t[0], t[0], "fuel-pressure", f"{log.label(499)} (differential over the injector) changes "
                     f"{slope:+.2f} kPa per kPa MAP: {kind}", "info"))
        ev += _cond(log, [r and finite(f) and finite(e) and f < e * (1 - args.fuel_drop / 100)
                          for f, e, r in zip(fp, fit, run)], "fuel-pressure",
                    lambda a, b: f"differential fuel pressure {_peak(fp, a, b, min):.0f} kPa, "
                    f"{args.fuel_drop:g}% or more below its trend over MAP ({_peak(fit, a, b, min):.0f}); "
                    f"MAP up to {_peak(mp, a, b):.0f} kPa", 0.3)
    fpe = log.col(557)
    if fpe:
        ev += _cond(log, [r and finite(v) and abs(v) > args.fuel_err for v, r in zip(fpe, run)], "fuel-pressure",
                    lambda a, b: f"Primary fuel pressure error up to {_peak(fpe, a, b, lambda x: max(x, key=abs)):.0f} kPa", 0.2)
    # lambda
    lam, tgt = log.col(5), log.col(81)
    if lam:
        st = [any(abs(v - c) < 1e-6 for c in LAMBDA_STATUS) if finite(v) else False for v in lam]
        ev += _cond(log, [s and r for s, r in zip(st, run)], "lambda-sensor",
                    lambda a, b: f"Lambda [5] reports {LAMBDA_STATUS.get(round(lam[a], 3), 'status')} while running", 0.5)
    if lam and tgt:
        cut = cut_mask(log)
        mp = log.col(20)
        lean = [r and not c and valid(5, l) and finite(g) and l - g > args.lean and
                (mp is None or (finite(mp[i]) and mp[i] >= args.lean_map))
                for i, (l, g, r, c) in enumerate(zip(lam, tgt, run, cut))]
        ev += _cond(log, lean, "lean", lambda a, b: f"lambda {_peak(lam, a, b):.3f} vs target "
                    f"{_peak(tgt, a, b, min):.3f} at MAP {_peak(mp, a, b) if mp else math.nan:.0f} kPa", args.lean_time)
    # knock
    for cid, what in ((669, "Knock Detected"), (479, "Knock correction")):
        c = log.col(cid)
        if c:
            ev += _cond(log, [finite(v) and v != 0 for v in c], "knock",
                        lambda a, b, c=c, cid=cid: f"{log.label(cid)} {_peak(c, a, b, lambda x: max(x, key=abs)):g} at "
                        f"RPM {_peak(rpm, a, b):.0f}")
    kc = log.col(488)
    if kc:
        ev += _cond(log, [i > 0 and finite(kc[i]) and finite(kc[i - 1]) and kc[i] > kc[i - 1] for i in range(n)],
                    "knock", lambda a, b: f"Knock Count rose to {kc[b]:g}")
    # injector duty
    for cid in (64, 263):
        c = log.col(cid)
        if c:
            ev += _cond(log, [finite(v) and v > args.duty_max for v in c], "duty",
                        lambda a, b, c=c, cid=cid: f"{log.label(cid)} {_peak(c, a, b):.1f}% (> {args.duty_max:g})")
    # error codes
    cnt, last = log.col(108), log.col(71)
    if cnt or last:
        seq = [(cnt[i] if cnt else 0, last[i] if last else 0) for i in range(n)]
        prev = seq[0]
        if any(prev) and all(finite(x) for x in prev):
            ev.append(Ev(t[0], t[0], "error-code", f"at start: {int(prev[0])} stored, last code "
                         f"{meaning(71, prev[1]) or int(prev[1])}"))
        for i in range(1, n):
            if seq[i] != prev and all(finite(x) for x in seq[i]) and any(seq[i]):
                code = int(seq[i][1])
                ev.append(Ev(t[i], t[i], "error-code", f"Error code count {int(seq[i][0])}, last code "
                             f"{meaning(71, code) or code} [help: information-error_codes]"))
            prev = seq[i]
    # sync
    ls = log.col(39)
    if ls:
        ev += _cond(log, [i > 0 and finite(ls[i]) and finite(ls[i - 1]) and ls[i] > ls[i - 1] for i in range(n)],
                    "sync", lambda a, b: f"Lost sync count rose to {ls[b]:g} (last sync error "
                    f"{fmt(log.col(40)[b]) if log.col(40) else '-'})")
    insync = log.col(38)
    if insync:
        ev += _cond(log, [r and finite(v) and v == 0 for v, r in zip(insync, run)], "sync",
                    lambda a, b: "In Sync [38] is 0 while RPM is above --min-rpm"
                    + (f"; lambda up to {_peak(lam, a, b):.2f} here is a misfire reading, not the mixture" if lam else ""))
    if ls is None and insync is None and log.col(61):
        drop = [i for i in range(1, n) if finite(rpm[i - 1]) and rpm[i - 1] > args.stall_rpm and rpm[i] == 0
                and t[i] - t[i - 1] < 0.5]
        ev += [Ev(t[i], t[i], "rpm-drop", f"RPM {rpm[i - 1]:.0f} -> 0 in one row: sync loss or stall? "
                  "(log In Sync [38] and Lost sync count [39] to tell)") for i in drop]
    # temperatures
    for cid, lim in ((18, args.clt_max), (805, args.oil_temp_max)):
        c = log.col(cid)
        if c:
            ev += _cond(log, [finite(v) and v > lim for v in c], "temperature",
                        lambda a, b, c=c, cid=cid, lim=lim: f"{log.label(cid)} {_peak(c, a, b):.1f} (> {lim:g})", 1.0)
    # time gaps, joined logs, ECU restarts (ECU on time [124] falls back)
    for i in range(1, n):
        if t[i] - t[i - 1] > args.gap:
            ev.append(Ev(t[i - 1], t[i], "gap", f"no rows for {t[i] - t[i - 1]:.2f} s", "info"))
    ev += [Ev(t[i], t[i], "restart", "the header repeats here: a second log starts", "info") for i in log.restarts]
    on = log.col(124)
    if on:
        ev += [Ev(t[i], t[i], "restart", f"ECU on time [124] falls from {on[i - 1]:g} to {on[i]:g} s: "
                  "the ECU restarted (power loss, brown-out or reset)") for i in range(1, n)
               if i not in log.restarts and finite(on[i]) and finite(on[i - 1]) and on[i] < on[i - 1] - 0.5]
    ev.sort(key=lambda e: e.t0)
    return ev


def cut_mask(log: Log) -> List[bool]:
    cs = [c for c in (log.col(584), log.col(585), log.col(100), log.col(101)) if c]
    return [any(finite(c[i]) and c[i] != 0 for c in cs) for i in range(log.n)]


def cmd_events(args) -> int:
    log = read_log(args.log, args.rate)
    ev = find_events(log, args)
    if args.t_from is not None or args.t_to is not None:
        ev = [e for e in ev if (args.t_from is None or e.t1 >= args.t_from) and (args.t_to is None or e.t0 <= args.t_to)]
    if args.kind:
        kinds = set(args.kind.split(","))
        ev = [e for e in ev if e.kind in kinds]
    counts: Counter = Counter()
    shown = []
    for e in ev:
        counts[e.kind] += 1
        if args.all or counts[e.kind] <= args.per_kind:
            shown.append(e)
    shown = shown if args.all else shown[: args.limit]
    assumed = (f"assumed (options): running RPM >= {args.min_rpm:g}, battery < {args.vbat_low:g} or > "
               f"{args.vbat_high:g} V, "
               f"oil < {args.oil_min:g} kPa above {args.oil_rpm:g} RPM, fuel pressure {args.fuel_drop:g}% under its trend "
               f"or error > {args.fuel_err:g} kPa, lean > target + {args.lean:g} at MAP >= {args.lean_map:g} kPa for "
               f"{args.lean_time:g} s, duty > {args.duty_max:g}%, CLT > {args.clt_max:g}, oil temp > "
               f"{args.oil_temp_max:g}, gap > {args.gap:g} s")
    if args.json:
        emit({"counts": counts, "events": [vars(e) for e in shown], "unit_doubts": unit_doubts(log, args.min_rpm),
              "assumed": assumed})
    else:
        print(assumed)
        print("counts: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "no events"))
        for e in shown:
            span = f"{e.t0:8.2f}" + (f"-{e.t1:.2f}" if e.t1 - e.t0 > 0.001 else "")
            print(f"{span:18s} {e.kind:14s} {e.text}")
        if len(shown) < len(ev):
            print(f"... {len(ev) - len(shown)} more (--all, --kind, --per-kind)")
        for d in unit_doubts(log, args.min_rpm):
            print("UNITS? " + d)
    return 1 if any(e.severity == "problem" for e in ev) else 0


# ============================================================================ ve

VE_LIMITS = (("max_tps_rate", "Lambdareg Max TPSRate New", 25.0), ("max_map_rate", "Lambdareg Max MAPRate New", 40.0),
             ("settle", "Lambdareg ReactTimer", 0.5))


def ve_inputs(log: Log, tune, tbl: "ms.Table", tsrc: str, args, run: List[bool]):
    """(axis columns, lambda, target, correction, transient limits, notes); LogError when a needed input is missing."""
    notes = [f"tune: {tsrc}"]
    doubts = unit_doubts(log, args.min_rpm)
    if doubts and not args.ignore_units:
        raise LogError("units in doubt, the axes would not line up: " + "; ".join(doubts) + " (--ignore-units)")
    f_axes = []
    for label, ax in zip("XYZ", (tbl.x, tbl.y, tbl.z)):
        if len(ax.values) <= 1:
            f_axes.append(None)
            continue
        if ax.source not in log.by_id:
            raise LogError(f"{args.table} axis {label} uses channel [{ax.source}], which is not in the log")
        col = log.col(ax.source)
        f_axes.append(col)
        live = [v for v, r in zip(col, run) if r and finite(v)]
        if live and max(live) - min(live) < 1e-9:
            notes.insert(0, f"WARNING: axis {label} channel {log.label(ax.source)} is constant at {fmt(live[0])} while "
                            "running: every row lands on one line of the table (e-throttle engines often log TPS [19] "
                            "as 0; the table may want another channel)")
        top = flat_top(log, ax.source, run) if ax.source in CLIP_IDS else None
        if top:
            notes.insert(0, f"WARNING: axis {label} channel {log.label(ax.source)} sits at its maximum {fmt(top[0])} for "
                            f"{top[1]:.1f} s: rows above that pressure are booked to the {fmt(top[0])} column")
    fitted = pressure_fit(log, run)
    if fitted and fitted[0] < -0.6:
        notes.insert(0, f"WARNING: fuel pressure across the injector [499] falls {-fitted[0]:.2f} kPa per kPa MAP. Unless "
                        "the tune tracks it, the engine goes lean with boost and a VE change only hides that: settle "
                        "the regulator and the pressure tracking setting first")
    if len(tbl.z.values) > 1:
        notes.append(f"4D table: Z axis is {log.label(tbl.z.source)}; cells are split by Z weight. "
                     "MTune's own autotune ignores the 4D axis [help: mtune-autotune_local]")
    if tune.number("Multiply Lambda") == 0:
        notes.append("Multiply Lambda is off: the lambda table is not in the fuel equation and MTune autotune "
                     "does not work [help: mtune-autotune_local]; the ratio below still aims at the logged target")
    lam = must(log, {0: 5, 1: 110, 2: 111}[args.bank], "ve")
    tgt = log.col(81)
    if tgt is None:
        lt = lambda_table(tune)
        f, miss = table_track(log, lt, "Lambda Table 1") if lt else (None, ["no Lambda Table 1"])
        if f is None:
            raise LogError("Lambda target [81] not logged and the lambda table cannot be looked up: " + "; ".join(miss))
        tgt = [f(i) for i in range(log.n)]
        notes.append("Lambda target [81] not logged: target from Lambda Table 1 only (no extra tables or limits)")
    elif lambda_table(tune) is not None:  # is this the tune that ran? the logged target must follow its table
        f, _ = table_track(log, lambda_table(tune), "Lambda Table 1")
        cut = cut_mask(log)
        live = [i for i, r in enumerate(run) if r and not cut[i]]
        c = _compare(live, tgt, f, 0.015) if f else None
        if c and c["within"] < 0.5 and not args.trust_tune:
            raise LogError(f"Lambda target [81] follows this tune's Lambda Table 1 in only {c['within'] * 100:.0f}% "
                           "of rows: probably not the tune that ran (run `match`; --trust-tune to go on)")
    corr_id = {0: 102, 1: 102, 2: 112}[args.bank]
    corr = log.col(corr_id)
    if corr is None:
        state = [v for v in log.col(670) or [] if finite(v)]
        active = any(v > 0 for v in state)
        notes.insert(0, ("WARNING: " if active or not state else "") + f"Lambda corr [{corr_id}] not logged: the "
                     "proposal assumes closed loop added nothing" + (", but Lambda corr state [670] shows it active: "
                     "the proposal misses that correction" if active else "" if state else
                     "; if it was active, every cell is off by the correction it held"))
    else:
        notes.append(f"Lambda corr [{corr_id}] logged: measured lambda already includes it, so the factor is "
                     "(lambda / target) x (1 + corr/100) [help: mtune-autotune_local, advanced-realtime_data]")
    lim = {}
    for attr, setting, fallback in VE_LIMITS:
        lim[attr] = getattr(args, attr)
        if lim[attr] is None:  # by default the closed-loop controller's own transient limits
            value = tune.number(setting)
            lim[attr] = value if value else fallback
            notes.append(f"--{attr.replace('_', '-')} {lim[attr]:g} from "
                         + (f"the tune's {setting}" if value else "the built-in default [assumed]"))
    notes.append(f"assumed: lambda delay {args.delay:g} s, CLT >= {args.min_clt:g}, lambda {args.lambda_min:g}.."
                 f"{args.lambda_max:g}, >= {args.min_seconds:g} s per cell, change capped at {args.max_change:g}% "
                 "(all options)")
    return f_axes, lam, tgt, corr, lim, notes


def ve_skip(log: Log, args, lim: dict) -> Tuple[List[bool], List[bool], Counter]:
    """(disturbed, settling, reasons): rows in a transient, a cut or overrun, and rows settling after one."""
    rpm, acc, duty = log.col(61), log.col(106), log.col(64)
    tps, mp = first(log, 19, 204, 206)[1], log.col(20)
    r_tps = rate(log, tps) if tps else None
    r_map = rate(log, mp) if mp else None
    cut = cut_mask(log)
    t, n = log.time, log.n
    disturb, reasons, restarts = [False] * n, Counter(), set(log.restarts)
    for i in range(n):
        why = None
        if i in restarts or (i and t[i] - t[i - 1] > args.delay + 0.5):
            why = "time gap or log restart"
        elif cut[i]:
            why = "fuel/ignition cut"
        elif acc and finite(acc[i]) and acc[i] > 0:
            why = "acceleration enrichment"
        elif r_tps and abs(r_tps[i]) > lim["max_tps_rate"]:
            why = "throttle moving"
        elif r_map and abs(r_map[i]) > lim["max_map_rate"]:
            why = "MAP moving"
        elif duty and finite(duty[i]) and duty[i] <= 0 and finite(rpm[i]) and rpm[i] > args.min_rpm:
            why = "overrun (no fuel)"
        if why:
            disturb[i] = True
            reasons[why] += 1
    last_bad, settle = -1e18, [False] * n
    for i in range(n):
        if disturb[i]:
            last_bad = t[i]
        elif t[i] - last_bad < lim["settle"]:
            settle[i] = True
    return disturb, settle, reasons


def ve_collect(log: Log, tbl: "ms.Table", args, lim: dict, f_axes, lam, tgt, corr, disturb, settle):
    """Weight of every cell and weighted sum of the fuel factors: (weights, sums, rejected, used, VE mismatches)."""
    nz, ny, nx = tbl.shape
    rpm, clt, vech, sel = log.col(61), log.col(18), log.col(70), select(log, args)
    t, n = log.time, log.n
    acc_w = [[[0.0] * nx for _ in range(ny)] for _ in range(nz)]
    acc_f = [[[0.0] * nx for _ in range(ny)] for _ in range(nz)]
    rej: Counter = Counter()
    mism = used = 0
    for i in range(n):
        why = ("--where/--from/--to" if not sel[i] else
               "engine not running" if not finite(rpm[i]) or rpm[i] < args.min_rpm else
               f"cold (CLT < {args.min_clt:g})" if clt and finite(clt[i]) and clt[i] < args.min_clt else
               "transient, cut or overrun" if disturb[i] else
               f"settling (< {lim['settle']:g} s after a transient)" if settle[i] else None)
        if why:
            rej[why] += 1
            continue
        k = bisect.bisect_left(t, t[i] + args.delay)  # exhaust transport and sensor delay
        if k >= n or t[k] - t[i] > args.delay + 0.5:
            rej["no lambda after the delay"] += 1
            continue
        lm, tg = lam[k], tgt[i]
        if not (finite(lm) and finite(tg)) or not (args.lambda_min <= lm <= args.lambda_max) or tg <= 0:
            rej["lambda missing, status code or out of range"] += 1
            continue
        c = corr[i] if corr is not None and finite(corr[i]) else 0.0
        factor = lm / tg * (1 + c / 100.0)
        axes = [ax[i] if ax is not None else 0.0 for ax in f_axes]
        if not all(finite(a) for a in axes):
            rej["axis value missing"] += 1
            continue
        if any(ax.source in CAM_IDS and cam_invalid(v) for ax, v in zip((tbl.x, tbl.y, tbl.z), axes)):
            rej["cam position invalid (999.9)"] += 1
            continue
        if vech is not None:
            exp = tbl.lookup(*axes)
            if finite(vech[i]) and abs(exp - vech[i]) > max(1.0, 0.03 * exp):
                mism += 1
        used += 1
        for zi, zw in ms.weights(tbl.z.values, axes[2]):
            for yi, yw in ms.weights(tbl.y.values, axes[1]):
                for xi, xw in ms.weights(tbl.x.values, axes[0]):
                    w = zw * yw * xw
                    acc_w[zi][yi][xi] += w
                    acc_f[zi][yi][xi] += w * factor
    return acc_w, acc_f, rej, used, mism


def ve_cells(tbl: "ms.Table", args, acc_w, acc_f, step: float):
    """(changed cells for the changes file, grid of (factor, seconds, old, new) or None, cells capped)."""
    nz, ny, nx = tbl.shape
    cells, grid, capped = [], [], 0
    for zi in range(nz):
        block = []
        for yi in range(ny):
            line = []
            for xi in range(nx):
                w = acc_w[zi][yi][xi] * step
                if w < args.min_seconds:
                    line.append(None)
                    continue
                f = acc_f[zi][yi][xi] / acc_w[zi][yi][xi]
                limited = min(max(f, 1 - args.max_change / 100), 1 + args.max_change / 100)
                capped += limited != f
                f = limited
                old = tbl.data[zi][yi][xi]
                new = round(old * f, 1)
                line.append((f, w, old, new))
                if abs(new - old) >= args.min_step:
                    cell = {"row": yi, "col": xi, "value": new}
                    if nz > 1:
                        cell["z"] = zi
                    cells.append(cell)
            block.append(line)
        grid.append(block)
    return cells, grid, capped


def cmd_ve(args) -> int:
    log = read_log(args.log, args.rate)
    tune, tsrc = tune_for(args, log)
    tbl = tune.table(args.table)
    if tbl is None:
        raise LogError(f"tune has no table {args.table!r}")
    nz, ny, nx = tbl.shape
    run = running(log, args.min_rpm)
    f_axes, lam, tgt, corr, lim, notes = ve_inputs(log, tune, tbl, tsrc, args, run)
    must(log, 61, "ve")
    disturb, settle, reasons = ve_skip(log, args, lim)
    acc_w, acc_f, rej, used, mism = ve_collect(log, tbl, args, lim, f_axes, lam, tgt, corr, disturb, settle)
    if used == 0:
        raise LogError("no usable rows: " + ", ".join(f"{k} {v}" for k, v in rej.items()))
    if log.col(70) is not None and mism > 0.2 * used:
        notes.insert(0, f"WARNING: VE table 1 [70] differs from the tune's table in {mism} of {used} rows: "
                        "this is probably not the tune that ran. Run `match` first")
    # weights count rows: x step = seconds
    cells, grid, capped = ve_cells(tbl, args, acc_w, acc_f, median_step(log.time, 0.1))
    if capped:
        notes.insert(0, f"WARNING: {capped} cell(s) hit the {args.max_change:g}% cap (--max-change). The real error is "
                        "larger: look for its cause before changing VE")
    if args.out:
        out = Path(args.out)
        if out.resolve() in (Path(args.log).resolve(), Path(args.tune).resolve() if args.tune else None):
            raise LogError("--out would replace an input")
    if args.out and not cells:
        notes.append("no cell needs changing: --out not written")
    elif args.out:
        data = {"title": f"VE proposal from {Path(args.log).name}",
                "changes": [{"name": tbl.name, "cells": cells,
                             "reason": f"measured/target lambda over {used} filtered rows, at least "
                                       f"{args.min_seconds:g} weighted s per cell, change capped at "
                                       f"{args.max_change:g}%"}]}
        write_out(out, (json.dumps(data, indent=1) + "\n").encode("utf-8"), args.force, "use --force")
        notes.append(f"wrote {out} ({len(cells)} cells) for maxxecu_tune.py apply")
    if args.json:
        emit({"table": tbl.name, "used_rows": used, "rejected": rej, "transients": reasons, "notes": notes,
              "cells": [{"z": zi, "row": yi, "col": xi, "factor": c[0], "seconds": c[1], "old": c[2], "new": c[3]}
                        for zi, b in enumerate(grid) for yi, ln in enumerate(b) for xi, c in enumerate(ln) if c]})
        return 0
    print(f"{tbl.name}: {nz}x{ny}x{nx} (Z x Y x X), X [{tbl.x.source}] Y [{tbl.y.source}]"
          + (f" Z [{tbl.z.source}]" if nz > 1 else ""))
    print(f"used {used} rows; rejected: " + ", ".join(f"{k} {v}" for k, v in sorted(rej.items())))
    for note in notes:
        print("note: " + note)
    for zi, block in enumerate(grid):
        if nz > 1:
            print(f"-- Z = {fmt(tbl.z.values[zi])}")
        head = ["Y\\X"] + [fmt(x) for x in tbl.x.values]
        rows = []
        for yi in reversed(range(ny)):
            rows.append([fmt(tbl.y.values[yi])] + [f"{(c[0] - 1) * 100:+.1f}%/{c[1]:.1f}" if c else "."
                                                    for c in block[yi]])
        print(table(rows, head))
    print(f"cell = proposed change / weighted seconds of data; '.' = under {args.min_seconds:g} s. "
          f"{len(cells)} cells change by at least {args.min_step:g}.")
    return 0


# ============================================================================ track and tipin

TRACKS = {  # name: (target id, actual id, default deadband, unit)
    "lambda": (81, 5, 0.02, ""), "boost": (280, 20, 10.0, "kPa"), "etb": (208, 204, 3.0, "%"),
    "vvt": (198, 188, 3.0, "deg"), "vvt-ex": (199, 189, 3.0, "deg"), "idle": (818, 61, 75.0, "rpm"),
}


def cmd_track(args) -> int:
    log = read_log(args.log, args.rate)
    tid, aid, dead, unit = TRACKS[args.what]
    target, actual = must(log, tid, f"track {args.what}"), must(log, aid, f"track {args.what}")
    dead = args.deadband if args.deadband is not None else dead
    run = running(log, args.min_rpm)
    sel = select(log, args)
    cut = cut_mask(log)
    t, n = log.time, log.n
    delay = args.delay if args.what == "lambda" else 0.0
    step = median_step(t, 0.1)
    tps = first(log, 19, 204, 206)[1]
    pair: Dict[int, int] = {}  # target row -> row of the actual value (later by the sensor delay for lambda)
    for i in range(n):
        j = bisect.bisect_left(t, t[i] + delay - 1e-9)
        if j >= n or t[j] - t[i] > delay + 1.5 * step or any(i < r <= j for r in log.restarts):
            continue  # past the end, or across a time gap or a log join
        a, g = actual[j], target[i]
        if not (sel[i] and run[i] and valid(aid, a) and finite(g)):
            continue
        if args.what == "lambda" and cut[i]:
            continue
        if args.what == "boost" and g <= 0:
            continue
        if args.what == "idle" and (g <= 0 or (tps and finite(tps[i]) and tps[i] > args.idle_tps)):
            continue
        pair[i] = j
    rows = list(pair)
    if len(rows) < 10:
        raise LogError(f"fewer than 10 usable rows for {args.what} (target [{tid}], actual [{aid}])")
    err = {i: actual[j] - target[i] for i, j in pair.items()}
    absd = [abs(e) for e in err.values()]
    bad = [abs(err[i]) > dead if i in err else False for i in range(n)]
    worst = sorted(((t[b] - t[a], a, b) for a, b in runs(bad)), reverse=True)[: args.limit]
    res = {"what": args.what, "target": log.label(tid), "actual": log.label(aid), "rows": len(rows),
           "mean_error": sum(err.values()) / len(rows), "median_abs": pct(absd, 50), "p95_abs": pct(absd, 95),
           "within": sum(a <= dead for a in absd) / len(rows), "deadband": dead, "delay_s": delay,
           "worst": [{"from_s": t[a], "to_s": t[b], "max_error": max((err[i] for i in range(a, b + 1) if i in err),
                                                                    key=abs)} for _, a, b in worst]}
    top = flat_top(log, aid, run) if aid in CLIP_IDS else None
    if top and any(target[i] >= top[0] - dead for i in rows):
        res["clipped"] = {"value": top[0], "seconds": top[1]}
    extra = {"etb": 489, "vvt": 1667, "vvt-ex": 1668, "boost": 496, "idle": 562}.get(args.what)
    if extra in log.by_id:
        vals = [log.col(extra)[i] for i in rows if finite(log.col(extra)[i])]
        res["ecu_error_channel"] = {"id": extra, "median_abs": pct([abs(v) for v in vals], 50)}
    if args.json:
        emit(res)
        return 0
    print(f"{args.what}: {res['actual']} vs {res['target']}" + (f", lambda taken {delay:g} s later" if delay else "")
          + f"; deadband +/-{dead:g} {unit} [assumed]")
    if "clipped" in res:
        print(f"WARNING: {res['actual']} sits at its maximum {fmt(top[0])} for {top[1]:.1f} s while the target reaches "
              "it: sensor or calibration at its limit, so the error there is unknown, not small")
    print(f"rows {len(rows)}, mean error {res['mean_error']:+.3g} {unit} (actual - target), median |error| "
          f"{res['median_abs']:.3g}, p95 |error| {res['p95_abs']:.3g}, within +/-{dead:g}: {res['within'] * 100:.0f}%")
    if "ecu_error_channel" in res:
        print(f"ECU's own error channel [{extra}]: median |error| {res['ecu_error_channel']['median_abs']:.3g}")
    for w in res["worst"]:
        print(f"  {w['from_s']:8.2f}-{w['to_s']:.2f} s  error up to {w['max_error']:+.3g}")
    return 0


def cmd_tipin(args) -> int:
    log = read_log(args.log, args.rate)
    tid, tps = first(log, 19, 204, 206)
    if tps is None:
        raise LogError("tipin needs Throttle position [19], Main throttle 1 position [204] or Main pedal [206]")
    lam, tgt = must(log, 5, "tipin"), log.col(81)
    r = rate(log, tps)
    t, n = log.time, log.n
    run = running(log, args.min_rpm)
    acc = log.col(106)
    cut = cut_mask(log)
    out, i = [], 1
    while i < n:
        up = r[i] > args.rate_min and r[i - 1] <= args.rate_min
        down = args.tipout and r[i] < -args.rate_min and r[i - 1] >= -args.rate_min
        if not (run[i] and (up or down)):
            i += 1
            continue
        k = bisect.bisect_right(t, t[i] + args.window)
        seg = range(i, min(k, n))
        diffs = [(lam[j] - (tgt[j] if tgt else 1.0), j) for j in seg
                 if t[j] - t[i] >= args.delay and valid(5, lam[j]) and not cut[j]]
        if diffs:
            hi, lo = max(diffs), min(diffs)
            verdict = []
            if hi[0] > args.lean:
                verdict.append(f"lean +{hi[0]:.3f} at +{t[hi[1]] - t[i]:.2f} s")
            if lo[0] < -args.rich:
                verdict.append(f"rich {lo[0]:.3f} at +{t[lo[1]] - t[i]:.2f} s")
            out.append({"t": t[i], "kind": "tip-in" if up else "tip-out", "throttle_from": tps[i - 1],
                        "throttle_to": _peak(tps, i, seg[-1]) if up else _peak(tps, i, seg[-1], min),
                        "rate": r[i], "max_lean": hi[0], "max_rich": lo[0],
                        "acc_enrich_max": _peak(acc, i, seg[-1]) if acc else None, "verdict": verdict or ["ok"]})
        i = max(k, i + 1)
    if args.json:
        emit({"throttle": log.label(tid), "events": out[: args.limit]})
        return 0
    print(f"throttle channel {log.label(tid)}; lambda vs {'Lambda target [81]' if tgt else 'lambda 1.0 (no target logged)'}; "
          f"assumed (options): event above {args.rate_min:g} %/s, lean > +{args.lean:g}, rich < -{args.rich:g}, "
          f"watched {args.delay:g} to {args.window:g} s after; rows with a cut skipped")
    if not out:
        print(f"no throttle change faster than {args.rate_min:g} %/s while running")
    for e in out[: args.limit]:
        ae = f", acc enrich up to {e['acc_enrich_max']:.1f}%" if e["acc_enrich_max"] is not None else ""
        print(f"{e['t']:8.2f} s {e['kind']:7s} {fmt(e['throttle_from'])} -> {fmt(e['throttle_to'])} % at "
              f"{e['rate']:.0f} %/s: {', '.join(e['verdict'])}{ae}")
    return 1 if any(e["verdict"] != ["ok"] for e in out) else 0


# ============================================================================ command line

def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="maxxecu_log.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def base(name, helptext, where=True):
        p = sub.add_parser(name, help=helptext, description=helptext)
        p.add_argument("log", help=".MaxxECU-Log, .maxxlog, .csv or .MaxxECU-Zip-log")
        p.add_argument("--rate", type=float, help="Hz to assume when Log Timestamp [498] is missing (default 10)")
        p.add_argument("--min-rpm", type=float, default=400, help="RPM counted as running (default 400) [assumed]")
        p.add_argument("--json", action="store_true", help="machine-readable output")
        p.add_argument("--mtune", help="MTune program folder: channel units, ranges and value meanings "
                                       "from its ecuRealtimeDataDefinitions.xml (optional)")
        if where:
            p.add_argument("--where", help="filter expression, e.g. \"rpm > 3000 and map > 80\"")
            p.add_argument("--from", dest="t_from", type=float, help="start time s")
            p.add_argument("--to", dest="t_to", type=float, help="end time s")
        return p

    p = base("info", "duration, rate, gaps, engine segments, units in doubt, embedded tune", where=False)
    p.add_argument("--gap", type=float, default=0.3, help="report steps longer than s (default 0.3)")
    p.add_argument("--max-gaps", type=int, default=10)
    p.add_argument("--min-seg", type=float, default=2.0, help="list running segments at least s long (default 2)")
    p.add_argument("--max-segments", type=int, default=20)
    p.set_defaults(fn=cmd_info)

    p = base("channels", "channel ID, name, min/mean/max, stuck or implausible values")
    p.add_argument("pattern", nargs="?", help="regular expression on name, ID or alias")
    p.add_argument("--changing", action="store_true", help="hide constant channels")
    p.add_argument("--limit", type=int, default=80)
    p.add_argument("--all", action="store_true")
    p.add_argument("--aliases", action="store_true", help="list the aliases and their IDs, then stop")
    p.set_defaults(fn=cmd_channels)

    p = sub.add_parser("extract-tune", help="write the tune inside a .MaxxECU-Zip-log",
                       description="Write the .MaxxECU-save stored in a .MaxxECU-Zip-log. The output name never "
                                   "comes from the zip, so a crafted entry name cannot write elsewhere.")
    p.add_argument("log")
    p.add_argument("--out", help="output file (default: log name with .MaxxECU-save)")
    p.add_argument("--force", action="store_true", help="replace an existing output (never the input)")
    p.set_defaults(fn=cmd_extract_tune)

    p = base("match", "does this log belong to this tune? lambda target, ignition, VVT, ETB, rev limit, log list")
    p.add_argument("--tune", help=".MaxxECU-save (default: the tune inside a zip log)")
    p.add_argument("--lambda-tol", type=float, default=0.015, help="lambda target tolerance (default 0.015) [assumed]")
    p.add_argument("--ign-tol", type=float, default=1.0, help="ignition tolerance deg (default 1.0) [assumed]")
    p.set_defaults(fn=cmd_match)

    p = base("stats", "statistics of channels where a condition holds")
    p.add_argument("--channels", "-c", help="comma-separated aliases, IDs or [ID]s (default: a core set)")
    p.set_defaults(fn=cmd_stats)

    p = base("show", "chosen channels as a downsampled table")
    p.add_argument("--channels", "-c", help="comma-separated aliases, IDs or [ID]s")
    p.add_argument("--max-rows", type=int, default=60)
    p.add_argument("--every", type=float, help="at most one row per this many s")
    p.set_defaults(fn=cmd_show)

    p = base("events", "cuts with decoded reasons, voltage, oil/fuel pressure, lean, knock, duty, errors, sync")
    p.add_argument("--kind", help="comma-separated kinds: fuel-cut, ign-cut, retard, voltage, oil-pressure, "
                                  "fuel-pressure, lambda-sensor, lean, knock, duty, error-code, sync, rpm-drop, "
                                  "temperature, gap, restart, sensor-limit")
    p.add_argument("--limit", type=int, default=60)
    p.add_argument("--per-kind", type=int, default=12)
    p.add_argument("--all", action="store_true")
    p.add_argument("--vbat-low", type=float, default=12.0, help="V while running (default 12.0) [assumed]")
    p.add_argument("--vbat-high", type=float, default=15.5, help="V (default 15.5) [assumed]")
    p.add_argument("--oil-min", type=float, default=100, help="kPa (default 100) [assumed]")
    p.add_argument("--oil-rpm", type=float, default=2500, help="check oil pressure above this RPM (default 2500) [assumed]")
    p.add_argument("--fuel-drop", type=float, default=10, help="%% below the fuel pressure trend over MAP (default 10) [assumed]")
    p.add_argument("--fuel-err", type=float, default=30, help="kPa of Primary fuel pressure error [557] (default 30) [assumed]")
    p.add_argument("--lean", type=float, default=0.05, help="lambda above target (default 0.05) [assumed]")
    p.add_argument("--lean-map", type=float, default=80, help="only at MAP >= kPa (default 80) [assumed]")
    p.add_argument("--lean-time", type=float, default=0.3, help="s (default 0.3) [assumed]")
    p.add_argument("--duty-max", type=float, default=85, help="injector duty %% (default 85) [assumed]")
    p.add_argument("--stall-rpm", type=float, default=1000, help="RPM before a one-row drop to 0 (default 1000) [assumed]")
    p.add_argument("--clt-max", type=float, default=105, help="C (default 105) [assumed]")
    p.add_argument("--oil-temp-max", type=float, default=135, help="C (default 135) [assumed]")
    p.add_argument("--gap", type=float, default=0.3, help="s without rows (default 0.3)")
    p.set_defaults(fn=cmd_events)

    p = base("ve", "VE table proposal from measured vs target lambda, with the tune's own axes")
    p.add_argument("--tune", help=".MaxxECU-save that was running (default: the tune inside a zip log)")
    p.add_argument("--table", default="VE Table 1 data", help="table name (default 'VE Table 1 data')")
    p.add_argument("--bank", type=int, default=0, choices=[0, 1, 2],
                   help="0 = Lambda [5] (average) and Lambda corr A, 1 = Lambda A [110], 2 = Lambda B [111]")
    p.add_argument("--delay", type=float, default=0.15, help="lambda transport delay s (default 0.15) [assumed]")
    p.add_argument("--settle", type=float, help="s to skip after a transient (default: the tune's Lambdareg "
                                                "ReactTimer, else 0.5)")
    p.add_argument("--max-tps-rate", type=float, help="throttle %%/s that counts as a transient (default: the tune's "
                                                      "Lambdareg Max TPSRate New, else 25)")
    p.add_argument("--max-map-rate", type=float, help="kPa/s that counts as a transient (default: the tune's "
                                                      "Lambdareg Max MAPRate New, else 40)")
    p.add_argument("--min-clt", type=float, default=70, help="C (default 70) [assumed]")
    p.add_argument("--lambda-min", type=float, default=0.6, help="ignore lambda below (default 0.6)")
    p.add_argument("--lambda-max", type=float, default=1.4, help="ignore lambda above (default 1.4)")
    p.add_argument("--min-seconds", type=float, default=1.0, help="weighted seconds of data per cell, the same at "
                                                                  "any log rate (default 1) [assumed]")
    p.add_argument("--max-change", type=float, default=15, help="cap per cell %% (default 15; MTune autotune caps at 30)")
    p.add_argument("--min-step", type=float, default=0.3, help="leave cells that change less (default 0.3)")
    p.add_argument("--ignore-units", action="store_true", help="run although units look non-metric")
    p.add_argument("--trust-tune", action="store_true", help="go on when the logged lambda target does not follow "
                                                            "the tune's Lambda Table 1")
    p.add_argument("--out", help="write a changes JSON for maxxecu_tune.py apply")
    p.add_argument("--force", action="store_true", help="replace an existing --out (never an input)")
    p.set_defaults(fn=cmd_ve)

    p = base("track", "target vs actual: lambda, boost, etb, vvt, vvt-ex, idle")
    p.add_argument("what", choices=list(TRACKS))
    p.add_argument("--deadband", type=float, help="acceptable error (defaults: lambda 0.02, boost 10 kPa, etb 3%%, "
                                                  "vvt 3 deg, idle 75 rpm) [assumed]")
    p.add_argument("--delay", type=float, default=0.15, help="lambda only: sensor delay s (default 0.15) [assumed]")
    p.add_argument("--idle-tps", type=float, default=3, help="idle only: max throttle %% (default 3) [assumed]")
    p.add_argument("--limit", type=int, default=8)
    p.set_defaults(fn=cmd_track)

    p = base("tipin", "throttle transients and the lambda response")
    p.add_argument("--rate-min", type=float, default=150, help="throttle %%/s that starts an event (default 150) [assumed]")
    p.add_argument("--window", type=float, default=1.0, help="s to watch lambda (default 1)")
    p.add_argument("--delay", type=float, default=0.1, help="s before lambda can respond (default 0.1) [assumed]")
    p.add_argument("--lean", type=float, default=0.08, help="lean above target (default 0.08) [assumed]")
    p.add_argument("--rich", type=float, default=0.12, help="rich below target (default 0.12) [assumed]")
    p.add_argument("--tipout", action="store_true", help="also list tip-outs")
    p.add_argument("--limit", type=int, default=40)
    p.set_defaults(fn=cmd_tipin)

    p = sub.add_parser("decode", help="meaning of a value of a state channel, without a log",
                       description="Reason bits (584, 585, 590), error codes (71) and, with --mtune, every channel "
                                   "that has value meanings.")
    p.add_argument("channel", type=int, help="channel ID")
    p.add_argument("value", type=float, help="value as shown in the log")
    p.add_argument("--mtune", help="MTune program folder (optional)")
    p.set_defaults(fn=cmd_decode)

    args = ap.parse_args(argv)
    global DEFS
    DEFS = None
    try:
        if getattr(args, "mtune", None):
            try:
                DEFS = maxxecu_defs.load(args.mtune)
            except maxxecu_defs.DefsError as error:
                raise LogError(str(error)) from error
        return args.fn(args)
    except LogError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    sys.exit(main())

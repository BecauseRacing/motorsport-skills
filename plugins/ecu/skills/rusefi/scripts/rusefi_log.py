#!/usr/bin/env python3
"""Read and analyse rusEFI logs: .mlg (MLVLG v1/v2), .msl and .csv.

Offline, standard library only. Never talks to an ECU and never overwrites an input file.
Output is compact text for an AI or a human to read; most subcommands accept --json.

Subcommands
  info          duration, sample rate, gaps and resets, engine-run segments, embedded tune
  channels      channel list with unit, min/mean/max and suspicious values
  extract-tune  write the tune embedded in a v2 .mlg to an .msq
  match         does this log belong to this tune? (VE, target lambda, timing, limits, signature)
  stats         min/mean/max/percentiles of chosen channels where a condition holds
  show          chosen channels as a downsampled table
  events        timestamped problems: sync loss, warnings, cuts, dips, lean, knock, duty...
  ve            proposed VE table corrections from measured vs target lambda
  track         target-vs-actual tracking: idle, boost, vvt, etb, lambda
  tipin         throttle transients (tip-in / tip-out) and the lambda response

Filter expressions (--where) are parsed by a small safe parser, never eval:
  RPM > 3000 and TPS > 80          "Fuel: VE" < 40 or not dfco
  abs(STFT1) > 5                   d(TPS) > 100        (rate per second)
  bit(Engine, 1)                   (bit 1 of the Engine status byte = cranking)
Names are log labels (quote names with spaces or colons) or the short aliases listed by
`channels --aliases`. Operators: and or not, < <= > >= == !=, + - * /, ( ).

Every built-in threshold is a named option whose default is printed as [assumed]: it is a
rule of thumb, not a firmware value. Check it against the engine before acting on it.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import json
import math
import re
import struct
import sys
from array import array
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import rusefi_msq  # noqa: E402  shared parser module (same folder)
except ImportError:  # pragma: no cover - only when the module is missing
    rusefi_msq = None


class LogError(Exception):
    """User-facing error: printed as one line, exit code 2."""


# =============================================================================== reading

MLG_TYPES = {  # type id -> (struct code, size)
    0: ("B", 1), 1: ("b", 1), 2: ("H", 2), 3: ("h", 2), 4: ("I", 4), 5: ("i", 4),
    6: ("q", 8), 7: ("f", 4),
    10: ("B", 1), 11: ("H", 2), 12: ("I", 4),  # v2 bit fields
}


class Log:
    def __init__(self, path: str):
        self.path = path
        self.fmt = ""             # "mlg v2", "mlg v1", "msl", "csv"
        self.names: List[str] = []
        self.units: List[str] = []
        self.cols: List[Sequence[float]] = []    # array("d") per channel
        self.time: List[float] = []
        self.info = ""            # header text (first lines / info block)
        self.tune_bytes: Optional[bytes] = None
        self.markers: List[Tuple[float, str]] = []
        self.issues: List[str] = []
        self._index: Dict[str, int] = {}
        self._loose: Dict[str, int] = {}

    @property
    def n(self) -> int:
        return len(self.time)

    def build_index(self) -> None:
        seen: Dict[str, int] = {}
        for i, nm in enumerate(self.names):
            key = nm.strip()
            if key.lower() in seen:
                # duplicate labels: keep the first, rename the rest
                k = 2
                while f"{key}#{k}".lower() in seen:
                    k += 1
                key = f"{key}#{k}"
                self.names[i] = key
            seen[key.lower()] = i
        self._index = seen
        self._loose = {}
        for i, nm in enumerate(self.names):
            self._loose.setdefault(_loose(nm), i)

    def find(self, name: str) -> Optional[int]:
        i = self._index.get(name.strip().lower())
        if i is None:
            # TunerStudio rewrites some characters in .msl headers ("(low)" -> "_low", "AE: Active"
            # -> "AE Active"); fall back to letters and digits only.
            i = self._loose.get(_loose(name))
        return i

    def col(self, name: str) -> Optional[List[float]]:
        i = self.find(name)
        return None if i is None else self.cols[i]

    def firmware(self) -> str:
        m = re.search(r'"?(rusEFI[^"\n]*)"?', self.info)
        return m.group(1).strip() if m else ""


def _loose(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def read_log(path: str) -> Log:
    p = Path(path)
    try:
        data = p.read_bytes()
    except OSError as e:
        raise LogError(f"{path}: cannot read ({e.strerror or e})")
    if not data:
        raise LogError(f"{path}: file is empty")
    if data[:5] == b"MLVLG":
        log = _read_mlg(path, data)
    else:
        log = _read_text(path, data)
    log.build_index()
    if log.n == 0:
        raise LogError(f"{path}: no data records")
    return log


def _cstr(b: bytes) -> str:
    return b.split(b"\0", 1)[0].decode("latin-1").strip()


def _read_mlg(path: str, data: bytes) -> Log:
    log = Log(path)
    if len(data) < 24:
        raise LogError(f"{path}: truncated MLG header")
    version = struct.unpack(">H", data[6:8])[0]
    if version == 1:
        hdr, fsize = 22, 55
        _ts, info_start, data_begin, rec_len, nfields = struct.unpack(">IHIHH", data[8:22])
    elif version == 2:
        hdr, fsize = 24, 89
        _ts, info_start, data_begin, rec_len, nfields = struct.unpack(">IIIHH", data[8:24])
    else:
        raise LogError(f"{path}: unsupported MLVLG version {version} (only 1 and 2)")
    log.fmt = f"mlg v{version}"
    desc_end = hdr + fsize * nfields
    if nfields == 0 or desc_end > len(data) or data_begin < desc_end or data_begin > len(data):
        raise LogError(f"{path}: invalid MLG header (fields={nfields}, data begins at {data_begin})")
    codes, scales = [], []
    total = 0
    for i in range(nfields):
        d = data[hdr + i * fsize: hdr + (i + 1) * fsize]
        typ = d[0]
        if typ not in MLG_TYPES:
            raise LogError(f"{path}: field {i} has unknown MLG type {typ}")
        name, unit = _cstr(d[1:35]), _cstr(d[35:45])
        scale, transform = struct.unpack(">ff", d[46:54])
        if typ >= 10 or not math.isfinite(scale) or scale == 0:
            scale, transform = 1.0, 0.0
        if not math.isfinite(transform):
            transform = 0.0
        code, size = MLG_TYPES[typ]
        codes.append(code)
        scales.append((scale, transform))
        total += size
        log.names.append(name or f"field{i}")
        log.units.append(unit)
    if total != rec_len:
        log.issues.append(f"header record length {rec_len} != sum of field sizes {total}; using {total}")
        rec_len = total
    # Info block: text lines, then optional NEW_INFO_PROVIDER sections (tune embedded by
    # TunerStudio / rusEFI console). SD-card logs written by the ECU leave it empty.
    if info_start and desc_end <= info_start < data_begin:
        info = data[info_start:data_begin]
    else:
        info = data[desc_end:data_begin]
    log.info, log.tune_bytes = _parse_info(info)
    rec = struct.Struct(">" + "".join(codes))
    cols = [array("d") for _ in range(nfields)]    # 8 bytes a value; lists need about 4x
    tvals: List[float] = []
    stamp_steps = 0
    prev_stamp = None
    pos = data_begin
    n = len(data)
    bad_crc = 0
    zero_tail = False
    # v1 files may or may not carry block headers; detect from the first record.
    blocks = True
    if version == 1 and n - pos >= rec_len and data[pos] not in (0, 1):
        blocks = False
    while pos < n:
        if not blocks:
            if pos + rec_len > n:
                log.issues.append(f"truncated last record ({n - pos} bytes ignored)")
                break
            vals = rec.unpack_from(data, pos)
            pos += rec_len
            stamp = None
        else:
            btype = data[pos]
            if btype == 1:  # marker: type, counter, stamp(2), 50-byte message
                if pos + 54 > n:
                    break
                msg = _cstr(data[pos + 4:pos + 54])
                log.markers.append((tvals[-1] if tvals else 0.0, msg))
                pos += 54
                continue
            if btype != 0:
                log.issues.append(f"unknown block type {btype} at byte {pos}; stopped reading")
                break
            if pos + 4 + rec_len + 1 > n:
                if n - pos > 0:
                    log.issues.append(f"truncated last record ({n - pos} bytes ignored)")
                break
            stamp = (data[pos + 2] << 8) | data[pos + 3]
            body = data[pos + 4:pos + 4 + rec_len]
            crc = data[pos + 4 + rec_len]
            if (sum(body) & 0xFF) != crc:
                bad_crc += 1
            if crc == 0 and not any(body) and stamp == 0:
                # pre-allocated file that was never closed cleanly: zero tail
                zero_tail = True
                break
            vals = rec.unpack_from(body, 0)
            pos += 4 + rec_len + 1
        for i, v in enumerate(vals):
            s, t = scales[i]
            cols[i].append((v + t) * s)
        if stamp is not None:
            if prev_stamp is not None:
                stamp_steps += (stamp - prev_stamp) & 0xFFFF
            prev_stamp = stamp
            tvals.append(stamp_steps * 1e-5)
    if bad_crc:
        log.issues.append(f"{bad_crc} record(s) failed the checksum (values kept)")
    if zero_tail:
        log.issues.append("file ends in zero-filled space (logging stopped without a clean close; "
                          "power loss or card removed)")
    log.cols = cols
    ti = next((i for i, nm in enumerate(log.names) if nm.lower() == "time"), None)
    if ti is not None:
        log.time = cols[ti]
    elif tvals:
        log.time = tvals
        log.issues.append("no Time field; time rebuilt from 16-bit block stamps (gaps over 0.65 s "
                          "are not visible)")
    else:
        log.time = [float(i) for i in range(len(cols[0]))]
        log.issues.append("no time information; using the record number as time")
    return log


def _parse_info(info: bytes) -> Tuple[str, Optional[bytes]]:
    text_parts: List[str] = []
    tune = None
    off = 0
    prov = re.compile(rb"NEW_INFO_PROVIDER,([^,]+),Type:([^,]+?)Visible:(true|false)Length:([0-9]+)")
    while off < len(info):
        end = off
        while end < len(info) and info[end] not in (10, 0):
            end += 1
        line = info[off:end].strip()
        off = end + 1
        m = prov.fullmatch(line)
        if m:
            length = int(m.group(4))
            body = info[off:off + length]
            if m.group(1) == b"LogStart_MAIN_TUNE" and m.group(2) == b"msq" and len(body) == length:
                tune = body
            off += length
            continue
        if line:
            text_parts.append(line.decode("latin-1"))
    return "\n".join(text_parts), tune


def _read_text(path: str, data: bytes) -> Log:
    log = Log(path)
    if data.startswith(b"\xef\xbb\xbf"):  # UTF-8 byte-order mark (rusEFI's MslToCsv strips it too)
        data = data[3:]
    text = data.decode("latin-1")
    lines = text.splitlines()
    info, i = [], 0
    while i < len(lines) and (_is_info_line(lines[i]) or lines[i].startswith("#")
                              or not lines[i].strip()):
        if lines[i].strip() and lines[i].strip() != "#":
            info.append(lines[i].strip().strip('"'))
        i += 1
    if i >= len(lines):
        raise LogError(f"{path}: no header row found (expected a .msl, .csv or .mlg log)")
    head = lines[i]
    sep = "\t" if "\t" in head else ("," if "," in head else (";" if ";" in head else None))
    if sep is None:
        raise LogError(f"{path}: cannot find the column separator in the header row")
    log.fmt = "msl" if sep == "\t" else "csv"
    names = [h.strip() for h in _split_cells(head, sep)]
    i += 1
    units = [""] * len(names)
    # optional units row: mostly non-numeric
    has_units_row = False
    if i < len(lines):
        parts = _split_cells(lines[i], sep)
        if not _looks_numeric_row(parts):
            units = [u.strip() for u in parts] + [""] * max(0, len(names) - len(parts))
            units = units[:len(names)]
            has_units_row = True
            i += 1
    # rusEFI's MslToCsv (MCP convert_log_to_csv) folds the units row into the header as
    # "name (unit)" [repo: java_console/mcp_ecu/src/main/java/com/rusefi/mcp/MslToCsv.java:240-242].
    # Recognised by its "Time (s)" column; split the units back out so names and aliases resolve.
    split = [_UNIT_SUFFIX.fullmatch(nm) for nm in names]
    if not has_units_row and any(m and m.group(1).lower() == "time" for m in split):
        for k, m in enumerate(split):
            if m:
                names[k], units[k] = m.group(1), m.group(2)
    cols = [array("d") for _ in names]
    bad = 0
    for ln in lines[i:]:
        if not ln.strip():
            continue
        if ln.startswith("MARK") or ln.startswith('"') or ln.startswith("#"):
            log.markers.append((cols[0][-1] if cols[0] else 0.0, ln.strip()))
            continue
        parts = ln.split(sep)
        if len(parts) < len(names):
            bad += 1
            continue
        row = []
        ok = True
        for x in parts[:len(names)]:
            x = x.strip()
            try:
                row.append(float(x) if x else math.nan)
            except ValueError:
                ok = False
                break
        if not ok:
            bad += 1
            continue
        for c, v in zip(cols, row):
            c.append(v)
    if bad:
        log.issues.append(f"{bad} malformed line(s) skipped")
    log.names, log.units, log.cols = names, units, cols
    log.info = "\n".join(info)
    ti = next((k for k, nm in enumerate(names) if nm.lower() == "time"), None)
    if ti is None:
        log.time = [float(k) for k in range(len(cols[0]) if cols else 0)]
        log.issues.append("no Time column; using the line number as time")
    else:
        log.time = cols[ti]
    return log


_UNIT_SUFFIX = re.compile(r"(.*\S)\s+\(([^()]*)\)")


def _split_cells(line: str, sep: str) -> List[str]:
    """One header/units row, honouring CSV quoting ("a, b" stays one cell)."""
    return next(csv.reader([line], delimiter=sep), [])


def _is_info_line(line: str) -> bool:
    """A quoted line before the header is info text ("rusEFI ...", "Capture Date: ..."),
    unless it holds several quoted cells: then it is a quoted CSV header row."""
    if not line.startswith('"'):
        return False
    return all(len(_split_cells(line, s)) == 1 for s in ("\t", ",", ";"))


def _looks_numeric_row(parts: Sequence[str]) -> bool:
    good = 0
    for p in parts:
        try:
            float(p)
            good += 1
        except ValueError:
            pass
    return good >= max(1, len(parts) // 2)


# =============================================================================== channels

# Logical name -> candidate log labels (current label first, then older/TunerStudio forms).
ALIASES: Dict[str, List[str]] = {
    "rpm": ["RPM", "rpm"],
    "map": ["MAP", "MAPValue"],
    "tps": ["TPS", "TPSValue", "TP", "TPS1"],
    "pedal": ["Throttle pedal position", "pedal", "PPS"],
    "clt": ["CLT", "coolant", "Coolant"],
    "iat": ["Intake Air IAT", "IAT", "MAT", "intake"],
    "vbatt": ["VBatt", "Batt V", "Battery", "vBatt"],
    "lambda": ["Lambda", "lambdaValue", "Lambda 1", "Front Lambda"],
    "lambda2": ["Lambda 2", "lambdaValue2", "Rear Lambda"],
    "afr": ["Air/Fuel Ratio", "AFR", "AFRValue"],
    "afr2": ["Air/Fuel Ratio 2", "AFR 2", "AFRValue2"],
    "target_lambda": ["Fuel: target lambda", "targetLambda"],
    "target_afr": ["Fuel: target AFR", "targetAFR", "AFR Target", "afrTarget"],
    "stoich": ["Fuel: Stoich ratio", "stoichiometricRatio"],
    "ve": ["Fuel: VE", "fuel: VE", "currentVe", "VE"],
    "fuel_load": ["Fuel: Load", "fuelingLoad", "Engine Load"],
    "ign_load": ["Ignition: load", "ignitionLoad"],
    "stft1": ["STFT: Bank 1", "stftCorrection1", "Fuel: Trim bank 1"],
    "stft2": ["STFT: Bank 2", "stftCorrection2", "Fuel: Trim bank 2"],
    "ltft1": ["LTFT: Bank 1", "ltftCorrection1"],
    "ltft2": ["LTFT: Bank 2", "ltftCorrection2"],
    "stft_state": ["STFT: stftCorrectionState", "stftCorrectionState"],
    "knock_fuel": ["Knock: Fuel trim when knock", "m_knockFuelTrimMultiplier"],
    "clt_corr": ["Fuel: CLT correction", "running_coolantTemperatureCoefficient"],
    "iat_corr": ["Fuel: IAT correction", "running_intakeTemperatureCoefficient"],
    "post_crank": ["Fuel: Post cranking mult", "running_postCrankingFuelCorrection"],
    "baro_corr": ["Fuel: Barometric pressure mult", "baroCorrection"],
    "total_corr": ["Fuel: Total correction", "totalFuelCorrection"],
    "ae_active": ["Fuel: TPS AE: Active", "Fuel: TPS AE Active", "isAboveAccelThreshold"],
    "ae_fuel": ["Fuel: TPS AE (ms or fraction)", "tpsAccelFuel", "Fuel: TPS acceleration add fuel ms",
                "Fuel: TPS acceleration add fuel m", "Fuel: TPS AE add fuel ms"],
    "wall_corr": ["Fuel Wall: correction", "Fuel: wall correction", "wallFuelCorrection"],
    "dfco": ["dfcoActive", "DFCO: active"],
    "baro": ["baroPressure", "Baro pressure", "Barometric pressure"],
    "engine": ["Engine", "engine"],
    "fuel_cut": ["Fuel: Cut Code", "fuelCutReason"],
    "spark_cut": ["Ign: Cut Code", "sparkCutReason"],
    "duty": ["Fuel: injector duty cycle", "injectorDutyCycle", "fuel: injector duty cycle", "DutyCycle1"],
    "pw": ["Fuel: Last inj pulse width", "actualLastInjection", "fuel: last injection", "PW"],
    "base_fuel": ["Fuel: base cycle mass", "running_baseFuel"],
    "timing": ["Ignition: Timing: ignition", "correctedIgnitionAdvance", "Timing: ignition",
               "Ignition: Timing", "timing", "SparkAdv"],
    "timing_base": ["Ignition: Timing: base ignition", "baseIgnitionAdvance", "Timing: base ignition"],
    "dwell": ["Ignition: coil charge time", "sparkDwell", "Dwell"],
    "knock_retard": ["Knock: Retard", "m_knockRetard", "knockRet"],
    "knock_count": ["Knock: Count", "m_knockCount", "knock: counter"],
    "knock_level": ["Knock: Current level", "m_knockLevel", "knock: current level"],
    "trig_err": ["Trigger Error Counter", "totalTriggerErrorCounter", "trg err"],
    "ordering_err": ["orderingErrorCounter"],
    "sync": ["Sync: We have sync", "m_hasSynchronizedCrank"],
    "phase": ["Sync: We Know Engine Phase", "m_hasSynchronizedPhase"],
    "resync": ["Sync: Phase Re-Sync Counter", "phaseResyncCounter", "sync: Phase Re-Sync Counter"],
    "warn_last": ["Warning: last", "lastErrorCode"],
    "warn_count": ["Warning: counter", "warningCounter"],
    "idle_target": ["Idle: Target RPM", "idleTarget"],
    "idle_pos": ["Idle: Position", "currentIdlePosition", "Idle Air Valve"],
    "idling": ["Idle: idling", "isIdling"],
    "idle_timing": ["Idle: Timing adjustment", "timingPidCorrection"],
    "idle_cl": ["Idle: Closed loop active", "isIdleClosedLoop"],
    "boost_target": ["Boost: Target", "boostControlTarget"],
    "boost_out": ["Boost: Output", "boostOutput"],
    "boost_active": ["Boost: isBoostControlled", "isBoostControlled"],
    "etb_target": ["ETB1: final target", "etb1m_adjustedTarget", "etb1ETB: final target",
                   "etb1Adjusted target", "ETB Target", "ETB: target with idle0"],
    "etb_duty": ["ETB: Duty", "etb1DutyCycle"],
    "etb_err": ["ETB1: etbErrorCode", "etb1etbErrorCode", "etbErrorCode0"],
    "vvt_b1i": ["VVT: bank 1 intake", "vvtPositionB1I", "VVT position"],
    "vvt_b1e": ["VVT: bank 1 exhaust", "vvtPositionB1E"],
    "vvt_b2i": ["VVT: bank 2 intake", "vvtPositionB2I"],
    "vvt_b2e": ["VVT: bank 2 exhaust", "vvtPositionB2E"],
    "vvt_t1": ["vvtTargets 1", "vvtTargets1"],
    "vvt_t2": ["vvtTargets 2", "vvtTargets2"],
    "vvt_t3": ["vvtTargets 3", "vvtTargets3"],
    "vvt_t4": ["vvtTargets 4", "vvtTargets4"],
    "uptime": ["Uptime", "seconds", "SecL"],
    "tune_crc": ["Tune CRC16", "tuneCrc16"],
    "transition": ["transitionEventCode"],
    "lambda_cut": ["Lambda Monitor: lambdaMonitorCut", "lambdaMonitorCut"],
    "oil": ["Oil Pressure", "oilPressure", "Oil Press"],
    "fuel_press": ["Fuel pressure (low)", "lowFuelPressure"],
    "speed": ["Vehicle Speed", "vehicleSpeedKph"],
    "err_tps": ["Error: TPS", "isTpsError"],
    "err_clt": ["Error: CLT", "isCltError"],
    "err_map": ["Error: MAP", "isMapError"],
    "err_iat": ["Error: IAT", "isIatError"],
    "err_trigger": ["Error: Trigger", "isTriggerError"],
    "err_pedal": ["Error: Pedal", "isPedalError"],
    "revs": ["revolutionCounterSinceStart"],
    "launch": ["Launch: Triggered", "isLaunchCondition", "Launch Control Triggered"],
    "firmware_id": ["firmware", "firmwareVersion"],
}


def resolve(log: Log, key: str) -> Optional[int]:
    """Exact label first (case-insensitive), then alias list."""
    i = log.find(key)
    if i is not None:
        return i
    for cand in ALIASES.get(key.lower(), []):
        i = log.find(cand)
        if i is not None:
            return i
    return None


def get(log: Log, key: str) -> Optional[List[float]]:
    i = resolve(log, key)
    return None if i is None else log.cols[i]


def name_of(log: Log, key: str) -> str:
    i = resolve(log, key)
    return log.names[i] if i is not None else key


def must(log: Log, key: str, why: str = "") -> List[float]:
    c = get(log, key)
    if c is None:
        cands = ", ".join(f'"{x}"' for x in ALIASES.get(key, [key])[:3])
        raise LogError(f"log has no {key} channel (looked for {cands}){': ' + why if why else ''}")
    return c


def lambda_col(log: Log, bank: int = 1) -> Optional[List[float]]:
    c = get(log, "lambda" if bank == 1 else "lambda2")
    if c is not None:
        return c
    a = get(log, "afr" if bank == 1 else "afr2")
    if a is None:
        return None
    st = get(log, "stoich")
    return [x / (s if s and s > 5 else 14.7) for x, s in zip(a, st or [14.7] * len(a))]


def target_lambda_col(log: Log) -> Optional[List[float]]:
    c = get(log, "target_lambda")
    if c is not None:
        return c
    a = get(log, "target_afr")
    if a is None:
        return None
    st = get(log, "stoich")
    return [x / (s if s and s > 5 else 14.7) for x, s in zip(a, st or [14.7] * len(a))]


def trim_mult(log: Log, key: str) -> Optional[List[float]]:
    """Fuel trim as a multiplier (1.05 = +5 %). rusEFI logs STFT/LTFT in percent (raw ratio with
    scale 100, offset -1), so the value is read as percent unless the unit says it is a ratio."""
    i = resolve(log, key)
    if i is None:
        return None
    c, unit = log.cols[i], log.units[i].strip().lower()
    if unit in ("ratio", "mult", "multiplier", "x"):
        return [v if math.isfinite(v) else 1.0 for v in c]
    return [1 + v / 100 if math.isfinite(v) else 1.0 for v in c]


def driver_intent(log: Log) -> Optional[List[float]]:
    """Pedal when it is logged and moves (ETB cars), else TPS: like the firmware's driver intent."""
    p = get(log, "pedal")
    if p is not None:
        f = [v for v in p if math.isfinite(v)]
        if f and max(f) - min(f) > 5:
            return p
    return get(log, "tps") or p


def idling_col(log: Log) -> Optional[List[float]]:
    c = get(log, "idling")
    if c is not None:
        return c
    c = log.col("notIdling")
    return None if c is None else [0.0 if v >= 1 else 1.0 for v in c]


def engine_bit(log: Log, bit: int) -> Optional[List[bool]]:
    c = get(log, "engine")
    if c is None:
        return None
    return [bool(int(v) >> bit & 1) if math.isfinite(v) else False for v in c]


# =============================================================================== filter

class ExprError(LogError):
    pass


_TOK = re.compile(r"""\s*(?:
    (?P<num>\d+\.\d*|\.\d+|\d+)|
    (?P<str>"[^"]*"|'[^']*'|`[^`]*`)|
    (?P<op><=|>=|==|!=|&&|\|\||[<>()+\-*/,!])|
    (?P<name>[A-Za-z_][A-Za-z0-9_.#]*)
)""", re.X)


def _tokens(s: str) -> List[Tuple[str, str]]:
    out, pos = [], 0
    s = s.strip()
    while pos < len(s):
        m = _TOK.match(s, pos)
        if not m or m.end() == pos:
            raise ExprError(f"cannot parse filter near: {s[pos:pos + 20]!r}")
        pos = m.end()
        kind = m.lastgroup
        val = m.group(kind)
        if kind == "str":
            kind, val = "name", val[1:-1]
        elif kind == "name" and val.lower() in ("and", "or", "not"):
            kind, val = "op", val.lower()
        elif kind == "op":
            val = {"&&": "and", "||": "or", "!": "not"}.get(val, val)
        out.append((kind, val))
        while pos < len(s) and s[pos].isspace():
            pos += 1
    return out


class Expr:
    """Compile a filter into a function row_index -> float (truth = nonzero)."""

    FUNCS = ("abs", "bit", "d", "min", "max")

    def __init__(self, text: str, log: Log):
        self.log = log
        self.toks = _tokens(text)
        self.p = 0
        self._deriv: Dict[int, List[float]] = {}
        if not self.toks:
            raise ExprError("empty filter")
        self.fn = self._or()
        if self.p != len(self.toks):
            raise ExprError(f"unexpected {self.toks[self.p][1]!r} in filter")

    def _peek(self):
        return self.toks[self.p] if self.p < len(self.toks) else ("eof", "")

    def _take(self, val=None):
        t = self._peek()
        if val is not None and t[1] != val:
            raise ExprError(f"expected {val!r} in filter, found {t[1] or 'end'!r}")
        self.p += 1
        return t

    def _or(self):
        a = self._and()
        while self._peek() == ("op", "or"):
            self._take()
            b = self._and()
            a = (lambda x, y: lambda i: 1.0 if (x(i) or y(i)) else 0.0)(a, b)
        return a

    def _and(self):
        a = self._not()
        while self._peek() == ("op", "and"):
            self._take()
            b = self._not()
            a = (lambda x, y: lambda i: 1.0 if (x(i) and y(i)) else 0.0)(a, b)
        return a

    def _not(self):
        if self._peek() == ("op", "not"):
            self._take()
            a = self._not()
            return lambda i: 0.0 if a(i) else 1.0
        return self._cmp()

    def _cmp(self):
        a = self._sum()
        t = self._peek()
        if t[0] == "op" and t[1] in ("<", "<=", ">", ">=", "==", "!="):
            self._take()
            b = self._sum()
            op = {"<": lambda x, y: x < y, "<=": lambda x, y: x <= y, ">": lambda x, y: x > y,
                  ">=": lambda x, y: x >= y, "==": lambda x, y: abs(x - y) < 1e-9,
                  "!=": lambda x, y: abs(x - y) >= 1e-9}[t[1]]
            return (lambda f, x, y: lambda i: 1.0 if f(x(i), y(i)) else 0.0)(op, a, b)
        return a

    def _sum(self):
        a = self._prod()
        while self._peek()[0] == "op" and self._peek()[1] in ("+", "-"):
            op = self._take()[1]
            b = self._prod()
            a = (lambda x, y: lambda i: x(i) + y(i))(a, b) if op == "+" else \
                (lambda x, y: lambda i: x(i) - y(i))(a, b)
        return a

    def _prod(self):
        a = self._unary()
        while self._peek()[0] == "op" and self._peek()[1] in ("*", "/"):
            op = self._take()[1]
            b = self._unary()
            if op == "*":
                a = (lambda x, y: lambda i: x(i) * y(i))(a, b)
            else:
                a = (lambda x, y: lambda i: x(i) / y(i) if y(i) else math.nan)(a, b)
        return a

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
        if kind == "op" and val == "(":
            a = self._or()
            self._take(")")
            return a
        if kind == "name":
            if val.lower() in self.FUNCS and self._peek() == ("op", "("):
                return self._func(val.lower())
            return self._channel(val)
        raise ExprError(f"unexpected {val!r} in filter")

    def _channel(self, name: str):
        idx = resolve(self.log, name)
        if idx is None:
            raise ExprError(f"unknown channel {name!r}; " + suggest(self.log, name))
        c = self.log.cols[idx]
        return lambda i: c[i]

    def _func(self, fname: str):
        self._take("(")
        if fname == "d":
            kind, val = self._take()
            if kind != "name":
                raise ExprError("d() takes a channel name")
            idx = resolve(self.log, val)
            if idx is None:
                raise ExprError(f"unknown channel {val!r}; " + suggest(self.log, val))
            self._take(")")
            dc = rate(self.log, self.log.cols[idx])
            return lambda i: dc[i]
        args = [self._or()]
        while self._peek() == ("op", ","):
            self._take()
            args.append(self._or())
        self._take(")")
        if fname == "abs":
            a = args[0]
            return lambda i: abs(a(i))
        if fname == "bit":
            if len(args) != 2:
                raise ExprError("bit() takes (channel, bit number)")
            a, b = args
            return lambda i: float((int(a(i)) >> int(b(i))) & 1) if math.isfinite(a(i)) else 0.0
        if fname in ("min", "max"):
            f = min if fname == "min" else max
            return lambda i: f(x(i) for x in args)
        raise ExprError(f"unknown function {fname}")

    def mask(self) -> List[bool]:
        out = []
        for i in range(self.log.n):
            try:
                v = self.fn(i)
            except (ValueError, OverflowError, TypeError):
                v = 0.0
            out.append(bool(v) and not (isinstance(v, float) and math.isnan(v)))
        return out


def suggest(log: Log, name: str) -> str:
    low = name.lower()
    hits = [n for n in log.names if low in n.lower()][:6]
    if not hits:
        import difflib
        hits = difflib.get_close_matches(name, log.names, n=5, cutoff=0.5)
    return ("did you mean: " + ", ".join(f'"{h}"' for h in hits)) if hits else \
        "run `channels` to list names"


def rate(log: Log, col: List[float], window: float = 0.1) -> List[float]:
    """Per-second derivative using samples about +/- window seconds apart.

    The window never spans a time reset (ECU reboot or appended file): each run of
    non-decreasing time is differentiated on its own."""
    t = log.time
    n = len(col)
    out = [0.0] * n
    window = max(window, 1.01 * median_dt(t))
    j0 = j1 = 0
    for i in range(n):
        if i and t[i] < t[i - 1]:  # time went back: start a new segment
            j0 = j1 = i
        while j0 < i and t[i] - t[j0] > window:
            j0 += 1
        if j1 < i:
            j1 = i
        while j1 + 1 < n and t[j1 + 1] >= t[j1] and t[j1 + 1] - t[i] <= window:
            j1 += 1
        dt = t[j1] - t[j0]
        if dt > 0 and math.isfinite(col[j1]) and math.isfinite(col[j0]):
            out[i] = (col[j1] - col[j0]) / dt
    return out


def time_mask(log: Log, t_from: Optional[float], t_to: Optional[float]) -> List[bool]:
    return [(t_from is None or t >= t_from) and (t_to is None or t <= t_to) for t in log.time]


def build_mask(log: Log, args) -> List[bool]:
    m = time_mask(log, getattr(args, "t_from", None), getattr(args, "t_to", None))
    if getattr(args, "where", None):
        w = Expr(args.where, log).mask()
        m = [a and b for a, b in zip(m, w)]
    return m


# =============================================================================== helpers

def fmt(v: Optional[float], digits: int = 3) -> str:
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "-"
    if v == int(v) and abs(v) < 1e7:
        return str(int(v))
    a = abs(v)
    if a >= 1000:
        return f"{v:.0f}"
    if a >= 100:
        return f"{v:.1f}"
    if a >= 10:
        return f"{v:.2f}"
    return f"{v:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{v:.0f}"


def table(rows: List[List[str]], header: Optional[List[str]] = None, right: Optional[set] = None) -> str:
    allr = ([header] if header else []) + rows
    if not allr:
        return ""
    w = [max(len(r[i]) for r in allr if i < len(r)) for i in range(max(len(r) for r in allr))]
    right = right if right is not None else set(range(1, len(w)))
    out = []
    for k, r in enumerate(allr):
        cells = []
        for i, c in enumerate(r):
            cells.append(c.rjust(w[i]) if i in right else c.ljust(w[i]))
        out.append("  ".join(cells).rstrip())
        if header and k == 0:
            out.append("  ".join("-" * x for x in w))
    return "\n".join(out)


def pct(sorted_vals: List[float], p: float) -> float:
    if not sorted_vals:
        return math.nan
    k = (len(sorted_vals) - 1) * p
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def median_dt(t: List[float]) -> float:
    d = sorted(b - a for a, b in zip(t, t[1:]) if b > a)
    return d[len(d) // 2] if d else 0.0


def segments(t: List[float]) -> Tuple[List[int], List[int]]:
    """Per row, the [lo, hi) index range of its run of non-decreasing time.

    Time goes back at an ECU reboot or an appended file; bisect on log.time is only
    valid inside one such run."""
    n = len(t)
    lo, hi = [0] * n, [n] * n
    start = 0
    for i in range(1, n + 1):
        if i == n or t[i] < t[i - 1]:
            for k in range(start, i):
                lo[k], hi[k] = start, i
            start = i
    return lo, hi


def runs(mask: Sequence[bool]) -> List[Tuple[int, int]]:
    """Inclusive index ranges where mask is true."""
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


def ft(t: float) -> str:
    return f"{t:.2f}"


def emit_json(obj) -> None:
    print(json.dumps(obj, indent=1, default=str))


def _clean(o):
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    return o


# =============================================================================== segments

STATE_ORDER = ["off", "cranking", "idle", "part", "wot", "overrun"]


def classify(log: Log, args) -> List[str]:
    rpm = get(log, "rpm")
    if rpm is None:
        return ["unknown"] * log.n
    tps = driver_intent(log)
    crank = engine_bit(log, 1)
    idling = idling_col(log)
    intent = driver_intent(log)
    dfco = get(log, "dfco")
    out = []
    for i in range(log.n):
        r = rpm[i]
        if not math.isfinite(r) or r < args.off_rpm:
            out.append("off")
        elif (crank[i] if crank is not None else r < args.crank_rpm):
            out.append("cranking")
        elif dfco is not None and dfco[i] >= 1:
            out.append("overrun")
        elif tps is not None and math.isfinite(tps[i]) and tps[i] >= args.wot_tps:
            out.append("wot")
        elif (idling is not None and idling[i] >= 1) or \
                (tps is not None and tps[i] < args.idle_tps and r < args.idle_rpm):
            out.append("idle")
        elif tps is not None and tps[i] < args.idle_tps:
            out.append("overrun")
        else:
            out.append("part")
    return out


def add_segment_args(p) -> None:
    g = p.add_argument_group("engine state thresholds [assumed]")
    g.add_argument("--off-rpm", type=float, default=50, help="below = engine off (default 50)")
    g.add_argument("--crank-rpm", type=float, default=400,
                   help="below = cranking when the log has no Engine status byte (default 400)")
    g.add_argument("--idle-tps", type=float, default=2.0, help="TPS/pedal below = closed throttle (default 2)")
    g.add_argument("--idle-rpm", type=float, default=1300, help="closed throttle below = idle (default 1300)")
    g.add_argument("--wot-tps", type=float, default=85, help="TPS at or above = WOT (default 85)")


# =============================================================================== info

def cmd_info(args) -> int:
    log = read_log(args.log)
    t = log.time
    mdt = median_dt(t)
    gap_thr = max(args.gap, 5 * mdt)
    gaps, resets = [], []
    for i in range(1, log.n):
        d = t[i] - t[i - 1]
        if d < 0:
            resets.append((i, t[i - 1], t[i]))
        elif d > gap_thr:
            gaps.append((t[i - 1], d))
    uptime = get(log, "uptime")
    if uptime is not None:
        for i in range(1, log.n):
            if uptime[i] + 1 < uptime[i - 1] and not any(r[0] == i for r in resets):
                resets.append((i, t[i - 1], t[i]))
    breaks = sorted({r[0] for r in resets})
    # Time restarts at a reset, so measure each run between resets on its own. Each row stands for
    # one median step, as in the per-state seconds below, so the shares add up to 100 %.
    pieces = zip([0] + breaks, breaks + [log.n])
    dur = sum(t[e - 1] - t[b] + mdt for b, e in pieces if e > b) if log.n > 1 else 0.0
    states = classify(log, args)
    totals: Dict[str, float] = {}
    segs = []
    for s, e in _state_runs(states, breaks):
        st = states[s]
        d = (t[e] - t[s]) + mdt
        totals[st] = totals.get(st, 0.0) + d
        segs.append((st, t[s], d))
    starts = sum(1 for a, b in zip(states, states[1:]) if a in ("off", "cranking") and
                 b in ("idle", "part", "wot", "overrun"))
    crc = get(log, "tune_crc")
    crcs = sorted({int(v) for v in crc if math.isfinite(v)}) if crc else []
    trans = get(log, "transition")
    burns = [t[i] for i in range(1, log.n) if trans and trans[i] == 1 and trans[i - 1] != 1]
    res = {
        "file": log.path, "format": log.fmt, "firmware": log.firmware(),
        "header": log.info.splitlines()[:3], "channels": len(log.names), "records": log.n,
        "start_s": t[0], "duration_s": dur, "median_dt_s": mdt,
        "rate_hz": (1 / mdt if mdt else None), "gaps": gaps, "time_resets": resets,
        "embedded_tune": log.tune_bytes is not None, "markers": log.markers[:20],
        "issues": log.issues, "state_seconds": totals, "engine_starts": starts,
        "tune_crc16_values": crcs, "tune_burns_at_s": burns,
        "segments": [s for s in segs if s[2] >= args.min_seg],
    }
    if args.json:
        emit_json(_clean(res))
        return 0
    print(f"file        {log.path}")
    print(f"format      {log.fmt}, {len(log.names)} channels, {log.n} records")
    if log.firmware():
        print(f"firmware    {log.firmware()}")
    for ln in log.info.splitlines()[1:3]:
        print(f"header      {ln}")
    print(f"time        {ft(t[0])} .. {ft(t[-1])} s  ({dur:.1f} s = {dur / 60:.1f} min)")
    print(f"rate        median step {mdt * 1000:.1f} ms" + (f" = {1 / mdt:.1f} Hz" if mdt else ""))
    print(f"tune        embedded .msq: {'yes (use extract-tune)' if log.tune_bytes else 'no'}"
          + (f"; Tune CRC16 values in log: {', '.join(map(str, crcs[:6]))}" if crcs else ""))
    if len(crcs) > 1:
        print("            WARNING: tune CRC changed during the log; analyse each part with its own tune")
    if burns:
        print(f"            tune burns (transitionEventCode=1) at s: {', '.join(ft(b) for b in burns[:10])}")
    print(f"gaps        {len(gaps)} gap(s) longer than {gap_thr * 1000:.0f} ms"
          + ("" if not gaps else ": " + ", ".join(f"{ft(a)}s(+{d:.2f}s)" for a, d in gaps[:8])))
    print(f"resets      {len(resets)} time/uptime reset(s)"
          + ("" if not resets else " at s: " + ", ".join(ft(b) for _, _, b in resets[:8]))
          + ("  -> ECU rebooted or a new file was appended" if resets else ""))
    for iss in log.issues:
        print(f"issue       {iss}")
    if log.markers:
        print(f"markers     {len(log.markers)}: " + "; ".join(f"{ft(a)}s {m}" for a, m in log.markers[:5]))
    print(f"starts      {starts} engine start(s) seen (off/cranking -> running)")
    print("time in state (thresholds [assumed], see --help):")
    rows = [[k, f"{totals.get(k, 0):.1f}", f"{100 * totals.get(k, 0) / max(dur, 1e-9):.0f}%"]
            for k in STATE_ORDER + ["unknown"] if k in totals]
    print(table(rows, ["state", "seconds", "share"]))
    shown = [s for s in segs if s[2] >= args.min_seg]
    print(f"segments >= {args.min_seg:g} s: {len(shown)} (showing {min(len(shown), args.max_segments)})")
    if shown:
        rows = [[st, ft(a), f"{d:.1f}"] for st, a, d in shown[:args.max_segments]]
        print(table(rows, ["state", "start_s", "dur_s"]))
    return 0


def _state_runs(states: List[str], breaks: Sequence[int] = ()) -> List[Tuple[int, int]]:
    """Inclusive index ranges of equal state; a run also ends before each index in breaks."""
    out = []
    s = 0
    brk = set(breaks)
    for i in range(1, len(states) + 1):
        if i == len(states) or states[i] != states[s] or i in brk:
            out.append((s, i - 1))
            s = i
    return out


# =============================================================================== channels

PLAUSIBLE = {  # alias -> (low, high, note)  physical plausibility, [assumed]
    "clt": (-40, 140, "coolant outside -40..140 C"),
    "iat": (-40, 120, "intake air outside -40..120 C"),
    "map": (5, 400, "MAP outside 5..400 kPa"),
    "tps": (-2, 102, "TPS outside 0..100 %"),
    "pedal": (-2, 102, "pedal outside 0..100 %"),
    "vbatt": (6, 16.5, "battery outside 6..16.5 V"),
    "lambda": (0.5, 1.6, "lambda outside 0.5..1.6 (0 = sensor not ready/invalid)"),
    "lambda2": (0.5, 1.6, "lambda outside 0.5..1.6"),
    "duty": (0, 100, "injector duty over 100 %"),
}


def cmd_channels(args) -> int:
    if args.aliases:
        rows = [[k, ", ".join(f'"{x}"' for x in v)] for k, v in ALIASES.items()]
        print(table(rows, ["alias", "log labels tried (first match wins)"], right=set()))
        return 0
    if not args.log:
        raise LogError("channels needs a log file (or --aliases)")
    log = read_log(args.log)
    pat = re.compile(args.pattern, re.I) if args.pattern else None
    mask = build_mask(log, args)
    running = None
    rpm = get(log, "rpm")
    if rpm is not None:
        running = [math.isfinite(r) and r > 300 for r in rpm]
    alias_of = {}
    for k in PLAUSIBLE:
        i = resolve(log, k)
        if i is not None:
            alias_of[i] = k
    out = []
    for i, nm in enumerate(log.names):
        if pat and not pat.search(nm) and not pat.search(log.units[i]):
            continue
        vals = [v for v, m in zip(log.cols[i], mask) if m and math.isfinite(v)]
        flags = []
        if not vals:
            flags.append("no data")
            out.append({"name": nm, "unit": log.units[i], "min": None, "mean": None, "max": None,
                        "flags": flags})
            continue
        lo, hi, mean = min(vals), max(vals), sum(vals) / len(vals)
        if lo == hi:
            flags.append("constant" + (" zero" if lo == 0 else ""))
        nan = sum(1 for v, m in zip(log.cols[i], mask) if m and not math.isfinite(v))
        if nan:
            flags.append(f"{nan} NaN")
        if i in alias_of and lo != hi:
            plo, phi, note = PLAUSIBLE[alias_of[i]]
            cnt = sum(1 for k, (v, m) in enumerate(zip(log.cols[i], mask))
                      if m and math.isfinite(v) and (v < plo or v > phi)
                      and (running is None or running[k]))
            if cnt:
                flags.append(f"{cnt} implausible while running: {note} [assumed]")
        if alias_of.get(i) in ("clt", "iat", "map") and running is not None:
            z = sum(1 for k, v in enumerate(log.cols[i]) if mask[k] and running[k] and v == 0)
            if z:
                flags.append(f"{z} exact zeros while running (an invalid sensor logs 0)")
        out.append({"name": nm, "unit": log.units[i], "min": lo, "mean": mean, "max": hi,
                    "flags": flags})
    if args.changing:
        out = [o for o in out if o["min"] is not None and o["min"] != o["max"]]
    if args.json:
        emit_json(_clean(out))
        return 0
    total = len(out)
    lim = out if args.all else out[:args.limit]
    rows = [[o["name"], o["unit"], fmt(o["min"]), fmt(o["mean"]), fmt(o["max"]), "; ".join(o["flags"])]
            for o in lim]
    print(table(rows, ["channel", "unit", "min", "mean", "max", "flags"], right={2, 3, 4}))
    if total > len(lim):
        print(f"... {total - len(lim)} more; use a PATTERN, --changing, --limit or --all")
    return 0


# =============================================================================== extract-tune

def cmd_extract_tune(args) -> int:
    log = read_log(args.log)
    if log.tune_bytes is None:
        raise LogError(f"{args.log}: no embedded tune (ECU-written SD logs do not carry one; "
                       "TunerStudio/console v2 .mlg logs do)")
    out = Path(args.out) if args.out else Path(args.log).with_suffix(".msq")
    if out.resolve() == Path(args.log).resolve():
        raise LogError("output would overwrite the input log")
    if out.exists() and not args.force:
        raise LogError(f"{out} exists; pass --force to replace it or choose --out")
    if rusefi_msq is not None:
        try:
            t = rusefi_msq.parse_msq(log.tune_bytes, str(out))
            sig = t.signature
        except rusefi_msq.FileError as e:
            raise LogError(f"embedded tune is not a valid .msq: {e}")
    else:
        sig = "?"
    out.write_bytes(log.tune_bytes)
    print(f"wrote {out} ({len(log.tune_bytes)} bytes, signature {sig or '?'})", file=sys.stderr)
    return 0


def load_tune(args, log: Log):
    if rusefi_msq is None:
        raise LogError("rusefi_msq.py must sit next to this script to read tunes")
    try:
        if getattr(args, "tune", None):
            return rusefi_msq.load_msq(args.tune), args.tune
        if log.tune_bytes is not None:
            return rusefi_msq.parse_msq(log.tune_bytes, "embedded tune"), "embedded tune in log"
    except rusefi_msq.FileError as e:
        raise LogError(str(e))
    raise LogError("no tune: pass --tune FILE.msq (the log has no embedded tune)")


# =============================================================================== stats/show

def pick_channels(log: Log, spec: Optional[str], default: List[str]) -> List[int]:
    names = [s.strip() for s in spec.split(",")] if spec else default
    idx = []
    for nm in names:
        if not nm:
            continue
        i = resolve(log, nm)
        if i is None:
            if spec:
                raise LogError(f"unknown channel {nm!r}; " + suggest(log, nm))
            continue
        idx.append(i)
    if not idx:
        raise LogError("none of the requested channels are in this log")
    return idx


DEFAULT_SHOW = ["rpm", "map", "tps", "lambda", "target_lambda", "ve", "stft1", "timing", "clt", "vbatt"]


def cmd_stats(args) -> int:
    log = read_log(args.log)
    mask = build_mask(log, args)
    idx = pick_channels(log, args.channels, DEFAULT_SHOW)
    sel = [i for i in range(log.n) if mask[i]]
    mdt = median_dt(log.time)
    res = {"rows": len(sel), "seconds": len(sel) * mdt, "channels": []}
    for i in idx:
        v = sorted(log.cols[i][k] for k in sel if math.isfinite(log.cols[i][k]))
        if not v:
            res["channels"].append({"name": log.names[i], "unit": log.units[i], "n": 0})
            continue
        res["channels"].append({
            "name": log.names[i], "unit": log.units[i], "n": len(v), "min": v[0],
            "p5": pct(v, .05), "mean": sum(v) / len(v), "p50": pct(v, .5), "p95": pct(v, .95),
            "max": v[-1]})
    if args.json:
        emit_json(_clean(res))
        return 0
    print(f"{len(sel)} of {log.n} records match (about {len(sel) * mdt:.1f} s)")
    rows = [[c["name"], c["unit"]] + [fmt(c.get(k)) for k in ("min", "p5", "mean", "p50", "p95", "max")]
            for c in res["channels"]]
    print(table(rows, ["channel", "unit", "min", "p5", "mean", "p50", "p95", "max"], right=set(range(2, 8))))
    return 0


def cmd_show(args) -> int:
    log = read_log(args.log)
    mask = build_mask(log, args)
    idx = pick_channels(log, args.channels, DEFAULT_SHOW)
    sel = [i for i in range(log.n) if mask[i]]
    if args.every:
        keep, last = [], -1e18
        for i in sel:
            if log.time[i] < last:
                last = -1e18  # time reset: restart the spacing in the new run
            if log.time[i] - last >= args.every:
                keep.append(i)
                last = log.time[i]
        sel = keep
    if len(sel) > args.max_rows:
        step = len(sel) / args.max_rows
        sel = [sel[int(k * step)] for k in range(args.max_rows)]
    if args.json:
        emit_json(_clean({"columns": ["Time"] + [log.names[i] for i in idx],
                          "rows": [[log.time[k]] + [log.cols[i][k] for i in idx] for k in sel]}))
        return 0
    head = ["Time"] + [log.names[i] for i in idx]
    rows = [[ft(log.time[k])] + [fmt(log.cols[i][k]) for i in idx] for k in sel]
    print(table(rows, head, right=set(range(len(head)))))
    print(f"{len(rows)} rows shown of {sum(mask)} matching (use --max-rows/--every/--from/--to)")
    return 0


# =============================================================================== events

CUT_REASONS = {
    0: "none", 1: "fatal error", 2: "setting disabled (injection/ignition off)", 3: "RPM hard limit",
    4: "ETB fault RPM limit", 5: "boost cut", 6: "oil pressure", 7: "stop requested",
    8: "ETB problem", 9: "launch control", 10: "max injector duty", 11: "flood clear",
    12: "no engine phase/sync", 13: "kick start", 14: "ignition off (no IGN voltage)", 15: "Lua",
    16: "ACR", 17: "lambda protection", 18: "GDI comms", 19: "brake", 20: "fatal-error RPM limit",
    21: "GDI limits", 22: "GDI pump limit", 23: "immobilizer",
}

WARN_NAMES = {
    90: "fuel pressure sensor missing", 105: "MAP circuit", 106: "MAP timeout", 107: "MAP low",
    108: "MAP high", 110: "IAT timeout", 111: "IAT config", 112: "IAT low", 113: "IAT high",
    115: "CLT timeout", 117: "CLT low", 118: "CLT high", 120: "TPS1 timeout", 121: "TPS1 config",
    122: "TPS1 low", 123: "TPS1 high", 171: "too lean bank 1 (lambda protection)",
    220: "TPS1 secondary timeout", 222: "TPS1 secondary low", 223: "TPS1 secondary high",
    225: "TPS2 timeout", 227: "TPS2 low", 228: "TPS2 high", 234: "overboost (boost cut)",
    300: "random misfire", 335: "crank sensor circuit", 341: "cam sensor range",
    520: "oil pressure sensor", 560: "system voltage", 562: "system voltage low / cranking on low battery",
    606: "processor fault", 638: "throttle actuator range/performance (ETB)",
    641: "sensor 5V ref A open", 642: "sensor 5V ref A low", 643: "sensor 5V ref A high",
    2125: "pedal timeout", 2127: "pedal low", 2128: "pedal high", 2130: "pedal 2 timeout",
    2132: "pedal 2 low", 2133: "pedal 2 high OR wideband firmware mismatch (shared number)",
    2135: "TPS1/TPS2 correlation", 2136: "TPS2 correlation", 2137: "pedal correlation",
    2226: "baro circuit", 2227: "baro range", 2900: "wideband 1 fault", 2901: "wideband 2 fault",
    6005: "need cam phase", 6006: "not firing until cam sync", 6030: "NaN injection pulse",
    6031: "negative injection pulse", 6032: "zero dwell", 6033: "dwell angle too long",
    6037: "impossibly short injection", 6098: "invalid dwell", 6145: "SD card mount/open failed",
    6730: "Lua error", 8000: "SD/MMC error", 8900: "CAN error",
    9000: "trigger sync failed", 9001: "trigger shape invalid", 9002: "too many crank teeth",
    9003: "not enough crank teeth", 9004: "too many cam teeth", 9005: "not enough cam teeth",
    9006: "doubled trigger edge", 9007: "tooth early", 9008: "tooth late",
    9009: "skipped spark (scheduler)", 9012: "coil out of order", 9013: "injection too long / duty cut",
}
for _k in range(201, 213):
    WARN_NAMES[_k] = f"injector {_k - 200} circuit"
for _k in range(351, 363):
    WARN_NAMES[_k] = f"ignition {_k - 350} circuit"
for _k in range(9351, 9363):
    WARN_NAMES[_k] = f"coil {_k - 9350} overcharge"

ETB_STATUS = {0: "none", 1: "engine stopped", 2: "TPS error", 3: "pedal error", 4: "intermittent TPS",
              5: "autotune", 6: "Lua", 7: "autocalibrate", 8: "not configured", 9: "redundancy",
              10: "intermittent pedal", 11: "jam detected"}


def warn_name(code: int) -> str:
    return WARN_NAMES.get(code, "see obd_error_codes.h")


class Ev:
    def __init__(self, kind, t0, t1, detail, sev="warn"):
        self.kind, self.t0, self.t1, self.detail, self.sev = kind, t0, t1, detail, sev

    def as_dict(self):
        return {"kind": self.kind, "t": self.t0, "dur": self.t1 - self.t0, "sev": self.sev,
                "detail": self.detail}


def _cond_events(log: Log, mask: List[bool], kind: str, describe: Callable[[int, int], str],
                 min_dur: float = 0.0, merge_gap: float = 0.3, sev: str = "warn") -> List[Ev]:
    t = log.time
    seg_lo, _ = segments(t)
    # split runs at time resets so no event spans one
    spans = []
    for s, e in runs(mask):
        for k in range(s + 1, e + 1):
            if seg_lo[k] != seg_lo[k - 1]:
                spans.append((s, k - 1))
                s = k
        spans.append((s, e))
    out: List[Ev] = []
    for s, e in spans:
        if (out and out[-1].kind == kind and seg_lo[s] == seg_lo[out[-1]._e]
                and t[s] - out[-1].t1 <= merge_gap):
            prev = out.pop()
            s0 = prev._s
        else:
            s0 = s
        ev = Ev(kind, t[s0], t[e], "", sev)
        ev._s, ev._e = s0, e
        out.append(ev)
    res = []
    for ev in out:
        if ev.t1 - ev.t0 + 1e-9 >= min_dur:
            ev.detail = describe(ev._s, ev._e)
            res.append(ev)
    return res


def _peak(col, s, e, f=max):
    v = [x for x in col[s:e + 1] if math.isfinite(x)]
    return f(v) if v else math.nan


def find_events(log: Log, args) -> List[Ev]:
    t = log.time
    n = log.n
    ev: List[Ev] = []
    rpm = get(log, "rpm")
    running = [math.isfinite(r) and r > args.run_rpm for r in rpm] if rpm else [True] * n
    crank = engine_bit(log, 1)
    # --- time resets / gaps
    mdt = median_dt(t)
    for i in range(1, n):
        d = t[i] - t[i - 1]
        if d < 0:
            ev.append(Ev("reset", t[i], t[i], f"time went back {t[i - 1]:.2f} -> {t[i]:.2f} s "
                                               "(ECU reboot or appended file)", "error"))
        elif mdt and d > max(0.5, 10 * mdt):
            ev.append(Ev("gap", t[i - 1], t[i], f"no records for {d:.2f} s", "info"))
    up = get(log, "uptime")
    if up:
        for i in range(1, n):
            if up[i] + 1 < up[i - 1]:
                ev.append(Ev("reset", t[i], t[i], f"Uptime fell {up[i - 1]:.0f} -> {up[i]:.0f} s: "
                                                   "ECU rebooted (power dip, watchdog, fatal error)", "error"))
    # --- trigger / sync
    te = get(log, "trig_err")
    if te:
        for i in range(1, n):
            d = te[i] - te[i - 1]
            if d > 0:
                kind = "noise-like (+100 steps: sync gap ratio far off)" if d >= 100 else \
                    "tooth count mismatch (+1 steps)"
                ev.append(Ev("trigger-error", t[i], t[i],
                             f'"{name_of(log, "trig_err")}" +{d:.0f} ({kind}) at {fmt(rpm[i]) if rpm else "?"} rpm',
                             "error"))
    oe = get(log, "ordering_err")
    if oe:
        for i in range(1, n):
            if oe[i] > oe[i - 1]:
                ev.append(Ev("trigger-error", t[i], t[i],
                             f"ordering error +{oe[i] - oe[i - 1]:.0f} (same edge twice: noise/polarity)", "error"))
    sync = get(log, "sync")
    if sync and rpm:
        for i in range(1, n):
            if sync[i - 1] >= 1 and sync[i] < 1 and rpm[i - 1] > args.run_rpm:
                ev.append(Ev("sync-loss", t[i], t[i], f"crank sync lost at {fmt(rpm[i - 1])} rpm", "error"))
    rs = get(log, "resync")
    if rs:
        for i in range(1, n):
            d = (rs[i] - rs[i - 1]) % 256
            if 0 < d < 128 and running[i] and not (crank and crank[i]):
                ev.append(Ev("phase-resync", t[i], t[i], f"cam phase re-synced (+{d:.0f}) while running", "warn"))
    # --- RPM spikes
    if rpm:
        _, seg_hi = segments(t)
        for i in range(1, n):
            dt = t[i] - t[i - 1]
            if dt > 0 and running[i - 1]:
                r = (rpm[i] - rpm[i - 1]) / dt
                if abs(r) > args.rpm_spike and abs(rpm[i] - rpm[i - 1]) >= args.rpm_jump:
                    # does RPM come back (a spike) or stay at the new level (a single step)?
                    k = min(seg_hi[i] - 1, bisect.bisect_left(t, t[i] + 0.2, i, seg_hi[i]))
                    later = rpm[k]
                    stays = abs(later - rpm[i]) < abs(rpm[i] - rpm[i - 1]) / 3
                    what = ("single step: RPM stays at the new value, so it is a time discontinuity in the "
                            "log (records dropped or files joined) or a real sudden change, not trigger noise"
                            if stays else "spike that returns: trigger noise if no matching TPS/MAP change")
                    ev.append(Ev("rpm-spike", t[i], t[i],
                                 f"{fmt(rpm[i - 1])} -> {fmt(rpm[i])} rpm in {dt * 1000:.0f} ms "
                                 f"({r:+.0f} rpm/s > {args.rpm_spike:g} [assumed]); {what}", "warn"))
    # --- warnings
    wl = get(log, "warn_last")
    codes_seen: Dict[int, float] = {}
    slot_cols = [log.col(f"Warning code {k}") or log.col(f"recentErrorCode{k}") for k in range(1, 9)]
    slot_cols = [c for c in slot_cols if c]
    for i in range(n):
        active = set()
        for c in slot_cols:
            if math.isfinite(c[i]) and c[i] > 0:
                active.add(int(c[i]))
        if wl and i > 0 and wl[i] != wl[i - 1] and wl[i] > 0:
            active.add(int(wl[i]))
        if i == 0 and wl and wl[0] > 0:
            active.add(int(wl[0]))
        for code in active:
            if code not in codes_seen or t[i] - codes_seen[code] > args.warn_repeat:
                ev.append(Ev("warning", t[i], t[i], f"code {code}: {warn_name(code)}",
                             "error" if code in (606, 9000, 9001) else "warn"))
            codes_seen[code] = t[i]
    # --- cuts
    for key, what in (("fuel_cut", "fuel"), ("spark_cut", "spark")):
        c = get(log, key)
        if not c:
            continue
        m = [math.isfinite(v) and v > 0 for v in c]

        def d_cut(s, e, c=c, what=what):
            codes = sorted({int(v) for v in c[s:e + 1] if v > 0})
            txt = ", ".join(f"{k}={CUT_REASONS.get(k, '?')}" for k in codes)
            r = f" rpm {fmt(_peak(rpm, s, e, min))}..{fmt(_peak(rpm, s, e))}" if rpm else ""
            return f"{what} cut: {txt};{r}"
        for e_ in _cond_events(log, m, f"{what}-cut", d_cut, merge_gap=0.2):
            codes = {int(v) for v in c[e_._s:e_._e + 1] if v > 0}
            e_.sev = "info" if codes <= {3, 9, 7, 11, 2, 14} else "error"
            if codes <= {14, 2} and not any(running[e_._s:e_._e + 1]):
                continue  # key-on, engine not turning: normal
            ev.append(e_)
    lc = get(log, "lambda_cut")
    if lc:
        ev += _cond_events(log, [v >= 1 for v in lc], "lambda-protection",
                           lambda s, e: "lambda protection cut active", sev="error")
    # --- voltage
    vb = get(log, "vbatt")
    if vb:
        m = [math.isfinite(v) and 0 < v < (args.vbatt_crank if (crank and crank[i]) else args.vbatt_min)
             and (running[i] or (crank and crank[i])) for i, v in enumerate(vb)]
        ev += _cond_events(log, m, "voltage-dip",
                           lambda s, e: f"VBatt min {fmt(_peak(vb, s, e, min))} V (limit {args.vbatt_min:g} running /"
                                        f" {args.vbatt_crank:g} cranking [assumed])")
    # --- sensor errors
    for key in ("err_tps", "err_clt", "err_map", "err_iat", "err_trigger", "err_pedal"):
        c = get(log, key)
        if c:
            nm = name_of(log, key)
            ev += _cond_events(log, [v >= 1 for v in c], "sensor-error",
                               lambda s, e, nm=nm: f'"{nm}" set', sev="error")
    for key in ("clt", "iat", "map"):
        c = get(log, key)
        if c and any(running):
            nm = name_of(log, key)
            m = [False] * n
            for i in range(1, n):
                # a jump to exactly 0 from a real reading: invalid sensors are logged as 0
                if running[i] and c[i] == 0 and (abs(c[i - 1]) > 5 or (m[i - 1])):
                    m[i] = True
            ev += _cond_events(log, m, "sensor-dropout",
                               lambda s, e, nm=nm: f'"{nm}" jumped to exactly 0 while running '
                                                   '(invalid sensor logs 0)', sev="error")
    # --- lean under load
    lam = lambda_col(log, 1)
    tl = target_lambda_col(log)
    mp = get(log, "map")
    tp = get(log, "tps")
    if lam and tl:
        dfco = get(log, "dfco")
        fc = get(log, "fuel_cut")

        def loaded(i):
            return (mp is not None and mp[i] >= args.load_map) or (tp is not None and tp[i] >= args.load_tps)
        m = [running[i] and loaded(i) and 0.5 < lam[i] < 2 and tl[i] > 0
             and lam[i] - tl[i] > args.lean
             and not (dfco and dfco[i] >= 1) and not (fc and fc[i] > 0) for i in range(n)]
        ev += _cond_events(log, m, "lean-under-load",
                           lambda s, e: f"lambda up to {fmt(_peak(lam, s, e))} vs target "
                                        f"{fmt(_peak(tl, s, e, min))} (> +{args.lean:g} [assumed]), "
                                        f"MAP {fmt(_peak(mp, s, e)) if mp else '-'} TPS {fmt(_peak(tp, s, e)) if tp else '-'}"
                                        f" rpm {fmt(_peak(rpm, s, e)) if rpm else '-'}",
                           min_dur=args.lean_time, sev="error")
    # --- knock
    kc = get(log, "knock_count")
    kr = get(log, "knock_retard")
    if kc:
        inc = [False] + [kc[i] > kc[i - 1] for i in range(1, n)]
        never_retard = kr is None or not any(v > 0.1 for v in kr if math.isfinite(v))

        def d_knock(s, e):
            cnt = kc[e] - kc[s - 1] if s > 0 else kc[e] - kc[s]
            txt = (f"knock count +{cnt:.0f} at {fmt(_peak(rpm, s, e, min)) if rpm else '?'}.."
                   f"{fmt(_peak(rpm, s, e)) if rpm else '?'} rpm, MAP up to {fmt(_peak(mp, s, e)) if mp else '?'}")
            if never_retard:
                txt += "; no retard anywhere in the log (knock control off, or noise/threshold not calibrated)"
            return txt
        ev += _cond_events(log, inc, "knock", d_knock, merge_gap=1.0)
    if kr:
        ev += _cond_events(log, [v > 0.1 for v in kr], "knock-retard",
                           lambda s, e: f"knock retard up to {fmt(_peak(kr, s, e))} deg")
    # --- duty
    du = get(log, "duty")
    if du:
        ev += _cond_events(log, [v > args.max_duty for v in du], "injector-duty",
                           lambda s, e: f"injector duty up to {fmt(_peak(du, s, e))} % (> {args.max_duty:g} [assumed])",
                           sev="error")
    # --- boost overshoot
    bt = get(log, "boost_target")
    if bt and mp:
        m = [math.isfinite(bt[i]) and bt[i] > 0 and mp[i] - bt[i] > args.boost_over for i in range(n)]
        ev += _cond_events(log, m, "boost-overshoot",
                           lambda s, e: f"MAP {fmt(_peak(mp, s, e))} kPa vs target {fmt(_peak(bt, s, e))} "
                                        f"(> +{args.boost_over:g} kPa [assumed])", min_dur=0.1)
    # --- ETB
    ee = get(log, "etb_err")
    if ee:
        m = [math.isfinite(v) and int(v) not in (0, 1, 5, 7, 8) for v in ee]
        ev += _cond_events(log, m, "etb-fault",
                           lambda s, e: "ETB status " + ", ".join(
                               f"{int(k)}={ETB_STATUS.get(int(k), '?')}" for k in sorted({v for v in ee[s:e + 1] if math.isfinite(v)})),
                           sev="error")
    # --- sensor at its range limit
    ev += _saturation_events(log, args, running)
    # --- tune changes
    tr = get(log, "transition")
    if tr:
        for i in range(1, n):
            if tr[i] == 1 and tr[i - 1] != 1:
                ev.append(Ev("tune-burn", t[i], t[i], "tune written to ECU during the log", "info"))
    crc = get(log, "tune_crc")
    if crc:
        for i in range(1, n):
            if crc[i] != crc[i - 1]:
                ev.append(Ev("tune-change", t[i], t[i], f"Tune CRC16 {crc[i - 1]:.0f} -> {crc[i]:.0f}", "info"))
    for tm, msg in log.markers:
        ev.append(Ev("marker", tm, tm, msg, "info"))
    ev.sort(key=lambda e: (e.t0, e.kind))
    return ev


def _pressure_kpa(tune, name: str) -> Optional[float]:
    v = tune.num(name, None)
    if v is None:
        return None
    return v / rusefi_msq.KPA_TO_PSI if rusefi_msq.is_imperial(tune) else v


OVERRUN_TPS = 10.0  # throttle/pedal % below which the engine may be on overrun [assumed]
BARO_MARGIN = 15.0  # kPa above baro for a MAP plateau to count as boost [assumed]


def map_sensor_max(tune) -> Tuple[Optional[float], str]:
    """Highest pressure the configured MAP sensor can report, kPa (shared table in rusefi_msq)."""
    return rusefi_msq.map_sensor_max(tune)


def _saturation_events(log: Log, args, running: List[bool]) -> List[Ev]:
    """MAP flat at a ceiling while it should still rise; lambda pinned at a limit."""
    out: List[Ev] = []
    t, n = log.time, log.n
    mp, rpm = get(log, "map"), get(log, "rpm")
    intent = driver_intent(log)
    fc, dfco = get(log, "fuel_cut"), get(log, "dfco")
    tune = getattr(args, "tune_obj", None)
    if mp and rpm and intent:
        ceiling, src = map_sensor_max(tune) if tune is not None else (None, "")
        from_tune = ceiling is not None
        bt = get(log, "boost_target")
        hot = [i for i in range(n) if running[i] and intent[i] >= args.sat_tps and math.isfinite(mp[i])]
        if ceiling is None and hot:
            # no tune: a plateau at the highest MAP in the log [assumed]
            ceiling = max(mp[i] for i in hot)
            src = f"plateau at the log maximum {ceiling:.1f} kPa (no --tune, so the sensor range is unknown) [assumed]"
        if ceiling:
            band = max(1.0, 0.02 * ceiling)
            # The ceiling is an estimate (line to 4.8 V [assumed]); a real sensor flattens a little
            # above or below it, so measure the plateau at the logged peak when it is near the ceiling.
            peak_hot = max((mp[i] for i in hot), default=0.0)
            level = peak_hot if ceiling - band <= peak_hot <= ceiling * 1.1 else ceiling
            m = [False] * n
            for i in hot:
                m[i] = mp[i] >= level - band
            lam = lambda_col(log)
            for e in _cond_events(log, m, "map-saturated", lambda s, e: "", min_dur=args.sat_time, sev="error"):
                d_rpm = rpm[e._e] - rpm[e._s]
                spread = max(mp[e._s:e._e + 1]) - min(mp[e._s:e._e + 1])
                if abs(d_rpm) < 300 or spread > 2 * band:
                    continue
                lean = ""
                if lam:
                    l0, l1 = lam[e._s], _peak(lam, e._s, e._e)
                    if math.isfinite(l0) and l1 - l0 > 0.03:
                        lean = f"; lambda leans {l0:.3f} -> {l1:.3f}"
                # A healthy NA engine at WOT sits at about baro: only a plateau clearly above baro,
                # or a lean trend at the sensor ceiling, counts. [assumed: 15 kPa margin]
                baro_c = get(log, "baro")
                bvals = [v for v in (baro_c or []) if math.isfinite(v) and 50 < v < 120]
                baro = sorted(bvals)[len(bvals) // 2] if bvals else 101.3
                plateau = _peak(mp, e._s, e._e)
                if plateau > baro + BARO_MARGIN:
                    why_sat = f"plateau {plateau - baro:.0f} kPa above baro ({baro:.0f} kPa"
                    why_sat += ", logged)" if bvals else ", assumed 101.3)"
                elif lean and from_tune:
                    why_sat = "lean trend while MAP sits at the sensor ceiling"
                else:
                    continue
                if not from_tune:
                    # without the sensor range a flat MAP may be boost control holding its target,
                    # or an NA engine at WOT: demand boost-level MAP, lean drift, and no target tracking
                    tracking = bt is not None and abs(_peak(mp, e._s, e._e) - bt[e._e]) < 5
                    if ceiling < 130 or not lean or tracking:
                        continue
                cut = ""
                if tune is not None:
                    bc = _pressure_kpa(tune, "boostCutPressure")
                    if bc and bc > ceiling - band:
                        cut = f"; boostCutPressure {bc:g} kPa is at or above the ceiling, so it can never trigger"
                e.detail = (f"MAP flat at {fmt(_peak(mp, e._s, e._e))} kPa while RPM goes "
                            f"{fmt(rpm[e._s])} -> {fmt(rpm[e._e])} at full throttle{lean}. Why: {why_sat}. "
                            f"Ceiling: {src}. "
                            "Real boost above this is unknown: fuel stops rising (lean) and a boostCutPressure "
                            f"above the ceiling can never trigger{cut}")
                out.append(e)
    lam = lambda_col(log)
    if lam and rpm:
        live = [v for i, v in enumerate(lam) if running[i] and 0.3 < v < 3]
        if live:
            lo, hi = min(live), max(live)
            m = [False] * n
            for i in range(n):
                v = lam[i]
                if not running[i] or (fc and fc[i] > 0) or (dfco and dfco[i] >= 1):
                    continue
                if (abs(v - hi) < 0.002 and v > args.pin_lean) or (abs(v - lo) < 0.002 and v < args.pin_rich):
                    m[i] = True
            has_cut = fc is not None or dfco is not None
            for e in _cond_events(log, m, "lambda-pinned", lambda s, e: "", min_dur=args.sat_time,
                                  sev="error" if has_cut else "warn"):
                if abs(rpm[e._e] - rpm[e._s]) < 200 and not (intent and abs(intent[e._e] - intent[e._s]) > 5):
                    continue
                if intent and max(intent[e._s:e._e + 1]) < OVERRUN_TPS:
                    continue  # overrun: lean reading is fuel cut, not a stuck sensor
                e.detail = (f"lambda stuck at {lam[e._s]:.3f} (the most extreme value in the log) while the engine "
                            "changes state: the wideband is at the end of its range or not reporting; the real "
                            "mixture is unknown [assumed]"
                            + ("" if has_cut else ". No cut-code/DFCO channel in the log, so a fuel cut cannot be "
                               "ruled out (warn only)"))
                out.append(e)
    return out


def cmd_events(args) -> int:
    log = read_log(args.log)
    args.tune_obj = None
    if args.tune or log.tune_bytes is not None:
        args.tune_obj, _ = load_tune(args, log)
    ev = find_events(log, args)
    if args.t_from is not None or args.t_to is not None:
        ev = [e for e in ev if (args.t_from is None or e.t1 >= args.t_from) and
              (args.t_to is None or e.t0 <= args.t_to)]
    if args.kind:
        kinds = {k.strip() for k in args.kind.split(",")}
        ev = [e for e in ev if e.kind in kinds]
    if args.json:
        emit_json(_clean([e.as_dict() for e in ev]))
        return 0
    counts: Dict[str, int] = {}
    for e in ev:
        counts[e.kind] = counts.get(e.kind, 0) + 1
    print(f"{len(ev)} event(s) in {log.path}")
    if counts:
        print("by kind: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda x: -x[1])))
    # show: per kind at most --per-kind, total --limit
    shown, per = [], {}
    for e in ev:
        if not args.all:
            if per.get(e.kind, 0) >= args.per_kind:
                continue
            if len(shown) >= args.limit:
                break
        per[e.kind] = per.get(e.kind, 0) + 1
        shown.append(e)
    rows = [[ft(e.t0), f"{e.t1 - e.t0:.2f}", e.sev, e.kind, e.detail] for e in shown]
    if rows:
        print(table(rows, ["t_s", "dur_s", "sev", "kind", "detail"], right={0, 1}))
    if len(shown) < len(ev):
        print(f"... {len(ev) - len(shown)} more hidden (use --all, --kind, --per-kind, --from/--to)")
    return 0


def add_event_args(p) -> None:
    g = p.add_argument_group("event thresholds [assumed]")
    g.add_argument("--run-rpm", type=float, default=400, help="RPM above = running (default 400)")
    g.add_argument("--rpm-spike", type=float, default=15000,
                   help="RPM change per second between two records that counts as a spike (default 15000)")
    g.add_argument("--rpm-jump", type=float, default=300,
                   help="...and the step must be at least this many rpm (default 300)")
    g.add_argument("--vbatt-min", type=float, default=11.5, help="running voltage floor (default 11.5)")
    g.add_argument("--vbatt-crank", type=float, default=8.0, help="cranking voltage floor (default 8)")
    g.add_argument("--lean", type=float, default=0.05, help="lambda above target by more = lean (default 0.05)")
    g.add_argument("--lean-time", type=float, default=0.2, help="minimum lean duration s (default 0.2)")
    g.add_argument("--load-map", type=float, default=90, help="MAP kPa at or above = under load (default 90)")
    g.add_argument("--load-tps", type=float, default=60, help="TPS at or above = under load (default 60)")
    g.add_argument("--max-duty", type=float, default=85, help="injector duty limit %% (default 85)")
    g.add_argument("--boost-over", type=float, default=15, help="MAP over boost target kPa (default 15)")
    g.add_argument("--sat-tps", type=float, default=80,
                   help="throttle %% at or above which MAP should keep rising (default 80)")
    g.add_argument("--sat-time", type=float, default=0.3, help="minimum flat time s for map-saturated (default 0.3)")
    g.add_argument("--pin-lean", type=float, default=1.3, help="lambda-pinned: stuck value above this (default 1.3)")
    g.add_argument("--pin-rich", type=float, default=0.7, help="lambda-pinned: stuck value below this (default 0.7)")
    g.add_argument("--warn-repeat", type=float, default=10, help="re-report a warning code after s (default 10)")


# =============================================================================== VE

def _interp_weights(bins: List[float], x: float) -> List[Tuple[int, float]]:
    """Clamped linear interpolation weights over an axis, like the firmware lookup."""
    n = len(bins)
    if not math.isfinite(x):
        return []       # blank cell in the log: no weights
    if n == 1 or x <= bins[0]:
        return [(0, 1.0)]
    if x >= bins[-1]:
        return [(n - 1, 1.0)]
    k = bisect.bisect_right(bins, x) - 1
    span = bins[k + 1] - bins[k]
    f = (x - bins[k]) / span if span else 0.0
    return [(k, 1 - f), (k + 1, f)]


def cell_weights(ybins: List[float], xbins: List[float], y: float, x: float) -> List[Tuple[int, int, float]]:
    """(row, col, weight) of the cells a 2-D firmware lookup blends at (y, x)."""
    return [(r, c, wr * wc) for r, wr in _interp_weights(ybins, y) for c, wc in _interp_weights(xbins, x)
            if wr * wc > 0]


def lookup2d(tbl: List[List[float]], ybins: List[float], xbins: List[float], y: float, x: float) -> float:
    weights = cell_weights(ybins, xbins, y, x)
    return sum(w * tbl[r][c] for r, c, w in weights) if weights else math.nan


def _flat(v) -> List[float]:
    if isinstance(v, list):
        return [r[0] if isinstance(r, list) else r for r in v] if v and isinstance(v[0], list) and \
            len(v[0]) == 1 else [x for row in v for x in (row if isinstance(row, list) else [row])]
    return []


def _str(tune, name: str, default: str = "") -> str:
    v = tune.get(name)
    return v.strip().strip('"') if isinstance(v, str) else default


def _on(tune, name: str) -> bool:
    """Boolean setting via the shared label parser in rusefi_msq."""
    return bool(rusefi_msq.parse_bool(tune.get(name)))


def _to_psi(col: List[float]) -> List[float]:
    return [v * rusefi_msq.KPA_TO_PSI if math.isfinite(v) else v for v in col]


def ve_axis(log: Log, tune, imperial_psi: bool = True) -> Tuple[List[float], str]:
    """Values for the VE table Y axis in the units of the .msq bins, and a description.

    imperial_psi=False keeps MAP in kPa on Imperial tunes, for bins with a fixed scale
    of 1 such as idleVeLoadBins."""
    override = _str(tune, "veOverrideMode", "None")
    algo = _str(tune, "fuelAlgorithm", "Speed Density")
    if override == "MAP":
        col, why = must(log, "map", "veOverrideMode = MAP"), '"MAP" (veOverrideMode = MAP)'
    elif override == "TPS":
        col, why = must(log, "tps", "veOverrideMode = TPS"), '"TPS" (veOverrideMode = TPS)'
    else:
        c = get(log, "fuel_load")
        if c is not None:
            col, why = c, f'"{name_of(log, "fuel_load")}" (fuelAlgorithm = {algo})'
        elif algo.startswith("Alpha"):
            col, why = must(log, "tps"), '"TPS" (Alpha-N, no "Fuel: Load" channel)'
        elif algo.startswith("Speed"):
            col, why = must(log, "map"), '"MAP" (Speed Density, no "Fuel: Load"; ignores useCompensatedMap)'
        else:
            raise LogError(f'fuelAlgorithm {algo}: the log needs the "Fuel: Load" channel')
    if imperial_psi and rusefi_msq.load_axis_is_map(tune, "ve") and rusefi_msq.is_imperial(tune):
        col = _to_psi(col)
        why += ", converted kPa -> psi (Imperial tune)"
    return col, why


def lambda_target_from_tune(log: Log, tune, rpm: List[float]) -> List[float]:
    """Target lambda from lambdaTable on its own load axis (afrOverrideMode)."""
    lt = tune.get("lambdaTable")
    lyb, lxb = _flat(tune.get("lambdaLoadBins")), _flat(tune.get("lambdaRpmBins"))
    if not isinstance(lt, list) or not lyb or not lxb:
        raise LogError("log has no target lambda channel and the tune has no lambdaTable/axes")
    override = _str(tune, "afrOverrideMode", "None")
    algo = _str(tune, "fuelAlgorithm", "Speed Density")
    if override == "MAP":
        load = must(log, "map", "afrOverrideMode = MAP")
    elif override == "TPS":
        load = must(log, "tps", "afrOverrideMode = TPS")
    elif override == "Acc Pedal":
        load = must(log, "pedal", "afrOverrideMode = Acc Pedal")
    elif override == "None":
        load = get(log, "fuel_load") or must(log, "map" if algo.startswith("Speed") else "tps")
    else:
        raise LogError(f"afrOverrideMode {override}: the log needs a target lambda channel")
    if rusefi_msq.load_axis_is_map(tune, "afr") and rusefi_msq.is_imperial(tune):
        load = _to_psi(load)
    tl = [lookup2d(lt, lyb, lxb, load[i], rpm[i]) for i in range(log.n)]
    if rusefi_msq.is_afr(tune):
        # the AFR view of lambdaTable is always lambda x 14.7, whatever the fuel
        tl = [v / rusefi_msq.LAMBDA_TABLE_STOICH for v in tl]
    return tl


def cmd_ve(args) -> int:
    log = read_log(args.log)
    tune, tune_src = load_tune(args, log)
    tname = args.table
    if tname not in tune.constants:
        raise LogError(f"{tname} not in the tune")
    ybn, xbn = ("idleVeLoadBins", "idleVeRpmBins") if tname == "idleVeTable" else ("veLoadBins", "veRpmBins")
    tbl = tune.get(tname)
    ybins, xbins = _flat(tune.get(ybn)), _flat(tune.get(xbn))
    if not isinstance(tbl, list) or not ybins or not xbins:
        raise LogError(f"tune lacks {tname}/{ybn}/{xbn}")
    if len(tbl) != len(ybins) or len(tbl[0]) != len(xbins):
        raise LogError(f"{tname} is {len(tbl)}x{len(tbl[0])} but axes are {len(ybins)}x{len(xbins)}")
    digits = tune.constants[tname].digits
    digits = 1 if digits is None else digits
    notes: List[str] = []
    sep_idle = _on(tune, "useSeparateVeForIdle")
    idle_thr = tune.num("idlePidDeactivationTpsThreshold", None)
    if tname == "idleVeTable":
        if not sep_idle:
            raise LogError("useSeparateVeForIdle is disabled: idleVeTable is not used by the firmware")
        if idle_thr is None:
            raise LogError("tune lacks idlePidDeactivationTpsThreshold (needed to find pure idle rows)")
        ov = _str(tune, "idleVeOverrideMode", "None")
        if ov == "TPS":
            ycol = must(log, "tps")
        elif ov == "MAP":
            ycol = must(log, "map")
        else:  # the idle table then uses the main VE load, but its bins stay in kPa on Imperial
            ycol, _ = ve_axis(log, tune, imperial_psi=False)
        why = f"idle VE axis (idleVeOverrideMode = {ov}; idleVeLoadBins are plain load units)"
    else:
        ycol, why = ve_axis(log, tune)
    rpm = must(log, "rpm")
    lam = lambda_col(log, 1 if args.bank != 2 else 2)
    if lam is None:
        raise LogError("log has no Lambda/AFR channel")
    if args.bank == 0:
        l2 = lambda_col(log, 2)
        if l2:
            lam = [(a + b) / 2 if 0.5 < b < 2 else a for a, b in zip(lam, l2)]
    live = [v for v, r in zip(lam, rpm) if math.isfinite(v) and math.isfinite(r) and r > args.min_rpm]
    if live and max(live) - min(live) < 0.005:
        raise LogError(f"lambda never moves while running (always {live[0]:.3f}): no wideband connected, "
                       "sensor not ready, or the wrong channel; VE cannot be computed")
    tl = target_lambda_col(log)
    if tl is None:
        tl = lambda_target_from_tune(log, tune, rpm)
        notes.append("target lambda looked up from the tune lambdaTable (log has no target channel; "
                     "ignores blends and WOT enrichment)")
    bank = 2 if args.bank == 2 else 1
    stft = trim_mult(log, f"stft{bank}")
    ltft = trim_mult(log, f"ltft{bank}")
    kft = get(log, "knock_fuel")
    vech = get(log, "ve")
    clt = get(log, "clt")
    cltc = get(log, "clt_corr")
    pcm = get(log, "post_crank")
    # AE gate: the added fuel itself when logged; the "Active" flag only tells deltaTps > threshold
    ae_fuel = get(log, "ae_fuel")
    ae = [1.0 if abs(v) > 1e-6 else 0.0 for v in ae_fuel] if ae_fuel else get(log, "ae_active")
    dfco = get(log, "dfco")
    fc = get(log, "fuel_cut")
    sc = get(log, "spark_cut")
    crank = engine_bit(log, 1)
    accel_bits = engine_bit(log, 4)
    decel_bits = engine_bit(log, 5)
    tps = get(log, "tps") or get(log, "pedal")
    mp = get(log, "map")
    idling = idling_col(log)
    intent = driver_intent(log)
    if stft is None:
        notes.append("no STFT channel: assuming closed loop was off (trim 1.0)")
    if ltft is None:
        notes.append("no LTFT channel: assuming LTFT 1.0")
    if vech is None:
        notes.insert(0, 'WARNING: the log has no "Fuel: VE" channel, so nothing checks that this tune is the '
                        "one that ran. A wrong tune gives wrong corrections. Confirm the tune by hand "
                        '(Tune CRC16, date) or log "Fuel: VE"')
    if sep_idle and tname == "veTable":
        if idling is None:
            notes.append("useSeparateVeForIdle is on but the log has no idling flag: rows with throttle below "
                         "idlePidDeactivationTpsThreshold are excluded instead")
        else:
            notes.append("useSeparateVeForIdle is on: samples while idling are excluded from veTable")
    if tname == "idleVeTable":
        notes.append(f"only idling rows with throttle at or below {idle_thr / 2:g} % (half of "
                     "idlePidDeactivationTpsThreshold, where the firmware uses the idle table alone)")
    t = log.time
    n = log.n
    r_rpm = rate(log, rpm)
    r_tps = rate(log, tps) if tps else None
    r_map = rate(log, mp) if mp else None
    user = Expr(args.where, log).mask() if args.where else None
    tm = time_mask(log, args.t_from, args.t_to)
    # 1) rows that disturb the mixture (and start a settle window)
    disturb: List[Optional[str]] = [None] * n
    reason_count: Dict[str, int] = {}
    for i in range(n):
        why_d = None
        if crank and crank[i]:
            why_d = "cranking"
        elif (ae and ae[i] >= 1) or (accel_bits and not ae_fuel and accel_bits[i]):
            why_d = "accel enrichment active"
        elif (decel_bits and decel_bits[i]) or (dfco and dfco[i] >= 1):
            why_d = "DFCO/decel"
        elif (fc and fc[i] > 0) or (sc and sc[i] > 0):
            why_d = "fuel/spark cut"
        elif abs(r_rpm[i]) > args.max_rpm_rate:
            why_d = "RPM changing"
        elif r_tps and abs(r_tps[i]) > args.max_tps_rate:
            why_d = "TPS changing"
        elif r_map and abs(r_map[i]) > args.max_map_rate:
            why_d = "MAP changing"
        disturb[i] = why_d
    last_bad = -1e18
    settle_bad = [False] * n
    for i in range(n):
        if i and t[i] < t[i - 1]:  # time reset: a transient before it can't settle rows after it
            last_bad = -1e18
        if disturb[i]:
            last_bad = t[i]
        elif t[i] - last_bad < args.settle:
            settle_bad[i] = True
    # 2) lambda delayed by transport time
    def lam_at(tq: float) -> float:
        k = bisect.bisect_left(t, tq)
        if k >= n:
            return math.nan
        if k == 0 or t[k] == tq:
            return lam[k]
        a, b = t[k - 1], t[k]
        if b - a > 0.5:
            return math.nan
        f = (tq - a) / (b - a)
        return lam[k - 1] + (lam[k] - lam[k - 1]) * f

    acc_w = [[0.0] * len(xbins) for _ in ybins]
    acc_f = [[0.0] * len(xbins) for _ in ybins]
    acc_f2 = [[0.0] * len(xbins) for _ in ybins]
    used = 0
    mism = 0

    def rej(k):
        reason_count[k] = reason_count.get(k, 0) + 1

    monotonic = all(b >= a for a, b in zip(t, t[1:]))
    if not monotonic:
        notes.append("time is not monotonic (reset/appended file): lambda delay uses nearest sample only")
    for i in range(n):
        if not tm[i]:
            rej("outside --from/--to")
            continue
        if user is not None and not user[i]:
            rej("--where filter")
            continue
        if not math.isfinite(rpm[i]) or rpm[i] < args.min_rpm:
            rej("engine not running")
            continue
        if disturb[i]:
            rej("transient: " + disturb[i])
            continue
        if settle_bad[i]:
            rej(f"settling (< {args.settle:g} s after transient)")
            continue
        if clt is not None and (not math.isfinite(clt[i]) or clt[i] < args.min_clt):
            rej(f"CLT below {args.min_clt:g}")
            continue
        if cltc is not None and abs(cltc[i] - 1) > args.max_corr:
            rej("CLT fuel correction not ~1")
            continue
        if pcm is not None and abs(pcm[i] - 1) > args.max_corr:
            rej("post-cranking enrichment active")
            continue
        if tname == "veTable" and sep_idle:
            if (idling[i] >= 1) if idling is not None else \
                    (intent is not None and idle_thr is not None and intent[i] < idle_thr):
                rej("idling (separate idle VE)")
                continue
        if tname == "idleVeTable":
            is_idle = idling[i] >= 1 if idling is not None else True
            if not is_idle or intent is None or not (intent[i] <= idle_thr / 2):
                rej("not pure idle (idling flag off or throttle above half the idle threshold)")
                continue
        lm = lam_at(t[i] + args.lambda_delay) if monotonic else lam[i]
        if not (args.lambda_min <= lm <= args.lambda_max) or not (0.5 < tl[i] < 2):
            rej("lambda or target invalid/out of range")
            continue
        y, x = ycol[i], rpm[i]
        if not math.isfinite(y):
            rej("load axis invalid")
            continue
        ve_tbl = lookup2d(tbl, ybins, xbins, y, x)
        if vech is not None and ve_tbl > 0 and math.isfinite(vech[i]) and \
                abs(vech[i] / ve_tbl - 1) > args.ve_match:
            mism += 1
            rej("logged VE != tune VE (blend/second table/idle VE/other tune)")
            continue
        # knock fuel trim is logged as an added fraction (0 = none); fuel uses 1 + it
        # [fw: controllers/engine_cycle/knock_controller.cpp:131]
        # a blank cell (NaN) means no knock trim, like a blank STFT/LTFT cell in trim_mult
        k = kft[i] if kft and math.isfinite(kft[i]) else 0.0
        trim = (stft[i] if stft else 1.0) * (ltft[i] if ltft else 1.0) * (1.0 + k)
        f = (lm / tl[i]) * trim
        used += 1
        for r, c, w in cell_weights(ybins, xbins, y, x):
            acc_w[r][c] += w
            acc_f[r][c] += w * f
            acc_f2[r][c] += w * f * f
    if vech is not None and used + mism > 0 and mism > 0.5 * (used + mism):
        notes.append(f"WARNING: {mism} samples had logged VE different from the tune: wrong tune for this log?")
    mdt = median_dt(t) or 0.01
    min_w = args.min_samples
    changes = []
    grid_chg: List[List[Optional[float]]] = [[None] * len(xbins) for _ in ybins]
    cells_out = []
    for r in range(len(ybins)):
        for c in range(len(xbins)):
            w = acc_w[r][c]
            if w <= 0:
                continue
            mean = acc_f[r][c] / w
            var = max(0.0, acc_f2[r][c] / w - mean * mean)
            sd = math.sqrt(var)
            old = tbl[r][c]
            cell = {"row": r, "col": c, "load": ybins[r], "rpm": xbins[c], "weight": w,
                    "seconds": w * mdt, "factor": mean, "sd": sd, "old": old}
            if w < min_w:
                cell["status"] = "too little data"
            elif sd > args.max_sd:
                cell["status"] = "inconsistent (spread too high)"
            else:
                fcl = min(max(mean, 1 - args.max_change / 100), 1 + args.max_change / 100)
                new = round(old * fcl, digits)
                cell["new"] = new
                if abs(new / old - 1) * 100 < args.deadband if old else True:
                    cell["status"] = "within deadband"
                else:
                    cell["status"] = "change" + (" (clamped)" if fcl != mean else "")
                    grid_chg[r][c] = (new / old - 1) * 100
                    changes.append({"row": r, "col": c, "value": new})
            cells_out.append(cell)
    reason = (f"VE from log {Path(args.log).name}: measured/target lambda x trims, "
              f"delay {args.lambda_delay:g}s, min weight {min_w:g}, max change {args.max_change:g}%")
    res = {"table": tname, "tune": tune_src, "axis": why, "rows_used": used, "rejected": reason_count,
           "notes": notes, "cells": cells_out, "changes": len(changes)}
    if args.out:
        try:
            rusefi_msq.write_changes(
                args.out, f"{tname} corrections from {Path(args.log).name}",
                [{"name": tname, "cells": changes, "reason": reason}] if changes else [],
                force=args.force, inputs=(args.log, args.tune))
        except rusefi_msq.FileError as e:
            raise LogError(str(e))
    if args.json:
        emit_json(_clean(res))
        return 0
    print(f"table      {tname} {len(ybins)}x{len(xbins)} from {tune_src}")
    print(f"Y axis     {why}")
    print(f"method     factor = lambda(t+{args.lambda_delay:g}s) / target(t) x STFT x LTFT"
          f"{' x (1 + knock trim)' if kft else ''}; new = old x weighted mean factor")
    print(f"filters    rpm>={args.min_rpm:g}, CLT>={args.min_clt:g}, |dRPM|<={args.max_rpm_rate:g}/s, "
          f"|dTPS|<={args.max_tps_rate:g}%/s, |dMAP|<={args.max_map_rate:g}kPa/s, settle {args.settle:g}s,"
          f" lambda {args.lambda_min:g}..{args.lambda_max:g}  [assumed defaults]")
    print(f"samples    {used} used of {n}")
    if reason_count:
        print("rejected   " + ", ".join(f"{k}: {v}" for k, v in sorted(reason_count.items(), key=lambda x: -x[1])))
    for nt in notes:
        print(f"note       {nt}")
    print(f"\nproposed change % (blank = no data, ~ = too little/inconsistent, . = within ±{args.deadband:g}%)."
          " Rows: load high->low, columns: RPM")
    print(_grid(ybins, xbins, cells_out, "chg"))
    print("\nsample weight per cell (1 = one record fully in the cell)")
    print(_grid(ybins, xbins, cells_out, "w"))
    if args.out:
        print(f"\nwrote {args.out}: {len(changes)} cell change(s) for {tname}")
    else:
        print(f"\n{len(changes)} cell(s) would change; pass --out FILE.json to write a changes file")
    print("A human must review the cells: data from one log, sensor lag and trims limit accuracy. "
          "Repeat the drive after applying, until changes stay within the deadband.")
    return 0


def _grid(ybins, xbins, cells, mode) -> str:
    by = {(c["row"], c["col"]): c for c in cells}
    head = ["load\\rpm"] + [fmt(x) for x in xbins]
    rows = []
    for r in reversed(range(len(ybins))):
        row = [fmt(ybins[r])]
        for c in range(len(xbins)):
            cell = by.get((r, c))
            if not cell:
                row.append("")
            elif mode == "w":
                row.append(f"{cell['weight']:.0f}" if cell["weight"] >= 0.5 else "")
            elif "new" not in cell:
                row.append("~")
            elif cell["status"] == "within deadband":
                row.append(".")
            else:
                row.append(f"{(cell['new'] / cell['old'] - 1) * 100:+.1f}" if cell["old"] else "?")
        rows.append(row)
    return table(rows, head, right=set(range(len(head))))


def add_ve_args(p) -> None:
    p.add_argument("--tune", help=".msq tune that was running (default: tune embedded in the log)")
    p.add_argument("--table", default="veTable", choices=["veTable", "idleVeTable"],
                   help="table to correct (default veTable)")
    p.add_argument("--bank", type=int, default=1, choices=[0, 1, 2],
                   help="lambda sensor: 1, 2, or 0 = average of both with bank 1 trims (default 1)")
    p.add_argument("--out", help="write a changes file (JSON) for rusefi_tune.py apply")
    p.add_argument("--force", action="store_true", help="replace an existing --out file (never an input)")
    g = p.add_argument_group("filters and limits [assumed defaults: rules of thumb, adjust per engine]")
    g.add_argument("--lambda-delay", type=float, default=0.1,
                   help="transport + sensor delay in s: lambda at t+delay is matched to the row at t (default 0.1; "
                        "longer at idle, shorter at high flow)")
    g.add_argument("--min-rpm", type=float, default=500, help="ignore rows below this RPM (default 500)")
    g.add_argument("--min-clt", type=float, default=70, help="warm engine, C (default 70)")
    g.add_argument("--max-corr", type=float, default=0.02,
                   help="reject when CLT or post-crank fuel multiplier differs from 1 by more (default 0.02)")
    g.add_argument("--max-rpm-rate", type=float, default=400, help="rpm/s (default 400)")
    g.add_argument("--max-tps-rate", type=float, default=15, help="%%/s (default 15)")
    g.add_argument("--max-map-rate", type=float, default=25, help="kPa/s (default 25)")
    g.add_argument("--settle", type=float, default=0.5, help="s to skip after any transient (default 0.5)")
    g.add_argument("--lambda-min", type=float, default=0.6, help="ignore measured lambda below (default 0.6)")
    g.add_argument("--lambda-max", type=float, default=1.35, help="ignore measured lambda above (default 1.35)")
    g.add_argument("--ve-match", type=float, default=0.03,
                   help="reject rows where logged VE differs from the tune lookup by more (default 0.03)")
    g.add_argument("--min-samples", type=float, default=20, help="minimum weight per cell (default 20)")
    g.add_argument("--max-sd", type=float, default=0.08, help="max spread of the factor in a cell (default 0.08)")
    g.add_argument("--max-change", type=float, default=10, help="max change per cell per pass %% (default 10)")
    g.add_argument("--deadband", type=float, default=1.0, help="ignore changes smaller than %% (default 1)")


# =============================================================================== match

def _axis_load(log: Log, tune, override_name: str, what: str) -> Tuple[Optional[List[float]], str]:
    """Load values for a table whose Y axis follows `override_name` (veOverrideMode style)."""
    override = _str(tune, override_name, "None")
    algo = _str(tune, "fuelAlgorithm", "Speed Density")
    if override == "MAP":
        col, why = get(log, "map"), '"MAP"'
    elif override == "TPS":
        col, why = get(log, "tps"), '"TPS"'
    elif override == "Acc Pedal":
        col, why = get(log, "pedal"), '"Throttle pedal position"'
    elif override == "None":
        # logged load first, else the channel the load comes from, as the VE and target lambda checks do
        keys = (["ign_load"] if what == "ign" else []) + ["fuel_load"]
        keys += ["map"] if algo.startswith("Speed") else ["tps"] if algo.startswith("Alpha") else []
        key = next((k for k in keys if get(log, k) is not None), "fuel_load")
        col, why = get(log, key), f'"{name_of(log, key)}"'
    else:
        return None, f"{override_name} = {override} is not in the log"
    if col is not None and rusefi_msq.load_axis_is_map(tune, override_name[:-len("OverrideMode")]) and rusefi_msq.is_imperial(tune):
        col = _to_psi(col)
        why += " in psi"
    return col, why


def _compare(rows: List[int], logged: List[float], expect: Callable[[int], float], tol: float,
             relative: bool) -> Optional[dict]:
    diffs = []
    for i in rows:
        a, b = logged[i], expect(i)
        if not (math.isfinite(a) and math.isfinite(b)):
            continue
        diffs.append(abs(a / b - 1) if relative and b else abs(a - b))
    if not diffs:
        return None
    diffs.sort()
    within = sum(1 for d in diffs if d <= tol) / len(diffs)
    return {"rows": len(diffs), "within": within, "median_diff": pct(diffs, .5), "p95_diff": pct(diffs, .95),
            "tolerance": tol, "relative": relative}


def _signature_core(sig: str) -> str:
    m = re.search(r"rusEFI\s+([^:\s\"]+)", sig or "")
    return m.group(1) if m else ""


def cmd_match(args) -> int:
    log = read_log(args.log)
    if rusefi_msq is None:
        raise LogError("rusefi_msq.py must sit next to this script")
    try:
        tune = rusefi_msq.load_msq(args.tune)
    except rusefi_msq.FileError as e:
        raise LogError(str(e))
    rpm = must(log, "rpm")
    running = [math.isfinite(r) and r > 400 for r in rpm]
    idling = idling_col(log)
    intent = driver_intent(log)
    sep_idle = _on(tune, "useSeparateVeForIdle")
    idle_thr = tune.num("idlePidDeactivationTpsThreshold", 2.0) or 2.0
    fc = get(log, "fuel_cut")
    evidence = []  # (check, verdict, detail) verdict in match / mismatch / unknown / info

    def add(check, verdict, detail, strong=False):
        evidence.append({"check": check, "verdict": verdict, "detail": detail, "strong": strong})

    # 1. signatures
    log_sig = _signature_core(log.info)
    emb_sig = ""
    if log.tune_bytes is not None:
        try:
            emb_sig = rusefi_msq.parse_msq(log.tune_bytes).signature
        except rusefi_msq.FileError:
            pass
    tsig = _signature_core(tune.signature)
    for label, other in (("log header firmware", log_sig), ("embedded tune signature", _signature_core(emb_sig))):
        if not other or not tsig:
            add(label, "unknown", f"not available (tune: {tune.signature or '-'})")
        elif other == tsig:
            add(label, "match", f"same build {tsig}")
        else:
            add(label, "mismatch", f"log {other} vs tune {tsig}: different firmware build (the tune may "
                                   "still be right if it was carried over)")
    if log.tune_bytes is not None:
        try:
            emb = rusefi_msq.parse_msq(log.tune_bytes)
            a, b = emb.get("veTable"), tune.get("veTable")
            if isinstance(a, list) and isinstance(b, list):
                fa = [x for r in a for x in r]
                fb = [x for r in b for x in r]
                if len(fa) != len(fb):
                    add("embedded tune veTable", "mismatch", "different table shape from the given tune")
                else:
                    diff = sum(1 for x, y in zip(fa, fb) if abs(x - y) > 1e-6)
                    if diff == 0:
                        add("embedded tune veTable", "match", "identical to the given tune")
                    elif diff <= len(fa) // 2:
                        add("embedded tune veTable", "changed",
                            f"same car, tune changed since: {diff} of {len(fa)} cells differ")
                    else:
                        add("embedded tune veTable", "mismatch",
                            f"{diff} of {len(fa)} cells differ: probably another tune")
        except rusefi_msq.FileError:
            pass

    # rows usable for table comparisons: running, no cut, not in a pure-idle blend zone
    base_rows = [i for i in range(log.n) if running[i] and not (fc and fc[i] > 0)]

    # 2. VE
    vech = get(log, "ve")
    tbl = tune.get("veTable")
    yb, xb = _flat(tune.get("veLoadBins")), _flat(tune.get("veRpmBins"))
    if vech is None:
        add("VE", "unknown", 'log has no "Fuel: VE" channel')
    elif not (isinstance(tbl, list) and yb and xb):
        add("VE", "unknown", "tune has no veTable/axes")
    else:
        try:
            ycol, why = ve_axis(log, tune)
        except LogError as e:
            ycol, why = None, str(e)
        if ycol is None:
            add("VE", "unknown", why)
        else:
            rows = [i for i in base_rows if not (sep_idle and ((idling[i] >= 1) if idling is not None else
                                                                (intent is not None and intent[i] < idle_thr)))]
            c = _compare(rows, vech, lambda i: lookup2d(tbl, yb, xb, ycol[i], rpm[i]), args.ve_tol, True)
            _verdict(add, "VE", c, f'"{name_of(log, "ve")}" vs veTable on {why}; VE blends or a second '
                                   "VE table also change the logged value", strong=True)

    # 3. target lambda
    tlog = target_lambda_col(log)
    if tlog is None:
        add("target lambda", "unknown", "log has no target lambda/AFR channel")
    elif not isinstance(tune.get("lambdaTable"), list):
        add("target lambda", "unknown", "tune has no lambdaTable")
    else:
        try:
            exp = lambda_target_from_tune(log, tune, rpm)
            c = _compare(base_rows, tlog, lambda i: exp[i], args.lambda_tol, False)
            _verdict(add, "target lambda", c, "logged target vs lambdaTable (AFR blends and WOT enrichment "
                                              "also move it)", strong=True)
        except LogError as e:
            add("target lambda", "unknown", str(e))

    # 4. ignition
    tcol = get(log, "timing_base") or get(log, "timing")
    itbl = tune.get("ignitionTable")
    iyb, ixb = _flat(tune.get("ignitionLoadBins")), _flat(tune.get("ignitionRpmBins"))
    if tcol is None or not (isinstance(itbl, list) and iyb and ixb):
        add("ignition", "unknown", "no timing channel or no ignitionTable")
    elif _str(tune, "timingMode", "dynamic").lower().startswith("fixed"):
        add("ignition", "unknown", "timingMode is fixed")
    else:
        lcol, why = _axis_load(log, tune, "ignOverrideMode", "ign")
        if lcol is None:
            add("ignition", "unknown", why)
        else:
            rows = [i for i in base_rows if not (idling is not None and idling[i] >= 1)]
            c = _compare(rows, tcol, lambda i: lookup2d(itbl, iyb, ixb, lcol[i], rpm[i]), args.timing_tol, False)
            _verdict(add, "ignition", c, f'"{name_of(log, "timing_base") if get(log, "timing_base") else name_of(log, "timing")}" '
                                         f"vs ignitionTable on {why}. The logged timing already includes CLT, IAT, idle "
                                         f"and (final timing) knock and limiter corrections, so the tolerance is "
                                         f"±{args.timing_tol:g} deg [assumed] and this check is weaker", strong=False)

    # 5. constants visible through behaviour
    fcut = get(log, "fuel_cut")
    scut = get(log, "spark_cut")
    lim = tune.num("rpmHardLimit", None)
    clt_lim = _on(tune, "useCltBasedRpmLimit")
    no_cut_ch = fcut is None and scut is None
    if lim and no_cut_ch:
        add("rpmHardLimit", "unknown", "log has no cut-code channel (\"Fuel: Cut Code\"/\"Ign: Cut Code\")")
    elif lim:
        cuts3 = [rpm[i] for i in range(log.n) if (fcut and fcut[i] == 3) or (scut and scut[i] == 3)]
        top = max((r for r in rpm if math.isfinite(r)), default=0)
        if cuts3 and not clt_lim:
            first = min(cuts3)
            ok = abs(max(cuts3) - lim) < 300 or first > lim - (tune.num("rpmHardLimitHyst", 0) or 0) - 300
            add("rpmHardLimit", "match" if ok else "mismatch",
                f"cut code 3 seen at {fmt(min(cuts3))}..{fmt(max(cuts3))} rpm, rpmHardLimit {lim:g}", strong=True)
        elif top > lim + 200 and not clt_lim:
            add("rpmHardLimit", "mismatch", f"RPM reached {fmt(top)} above rpmHardLimit {lim:g} with no cut code 3", strong=True)
        else:
            add("rpmHardLimit", "info", f"RPM max {fmt(top)}, limit {lim:g}"
                + (" (useCltBasedRpmLimit on: not checked)" if clt_lim else ": limit not reached, no evidence"))
    bc = _pressure_kpa(tune, "boostCutPressure")
    mp = get(log, "map")
    if bc and mp and fcut is None:
        add("boostCutPressure", "unknown", "log has no \"Fuel: Cut Code\" channel")
    elif bc and mp:
        cuts5 = [mp[i] for i in range(log.n) if fcut and fcut[i] == 5]
        over = max((v for v, r in zip(mp, running) if r and math.isfinite(v)), default=0)
        if cuts5:
            ok = max(cuts5) >= bc - 10
            add("boostCutPressure", "match" if ok else "mismatch",
                f"boost cut at MAP {fmt(max(cuts5))} kPa, setting {bc:g} kPa", strong=True)
        elif over > bc + 5:
            add("boostCutPressure", "mismatch", f"MAP reached {fmt(over)} kPa above boostCutPressure {bc:g} "
                                                "with no boost cut (code 5)", strong=True)
        else:
            add("boostCutPressure", "info", f"MAP max {fmt(over)} kPa, setting {bc:g} kPa: not reached, no evidence")
    stoich = get(log, "stoich")
    sp = tune.num("stoichRatioPrimary", None)
    if stoich and sp:
        v = [x for x in stoich if math.isfinite(x) and x > 0]
        if v:
            med = sorted(v)[len(v) // 2]
            add("stoichRatioPrimary", "match" if abs(med - sp) < 0.15 else "info",
                f'"{name_of(log, "stoich")}" median {med:.2f}, tune {sp:g}'
                + ("" if abs(med - sp) < 0.15 else " (differs: flex fuel blend, or another tune)"))

    # Core checks (VE, target lambda) decide; limits, signatures, ignition and the embedded tune support.
    core = [e for e in evidence if e["check"] in ("VE", "target lambda")]
    core_mis = [e for e in core if e["verdict"] == "mismatch"]
    core_part = [e for e in core if e["verdict"] == "partial"]
    core_ok = [e for e in core if e["verdict"] == "match"]
    weak_mis = [e for e in evidence if e not in core and e["verdict"] == "mismatch"]
    changed = [e for e in evidence if e["verdict"] == "changed"]
    if core_mis:
        verdict = "mismatch"
    elif core_part:
        verdict = "cannot tell"
    elif core_ok:
        verdict = "match"
    else:
        verdict = "cannot tell"
    notes = []
    if changed:
        notes.append(changed[0]["detail"])
    if core_part:
        notes.append("partial agreement on " + ", ".join(e["check"] for e in core_part))
    if weak_mis:
        notes.append(("supporting contrary evidence: " if verdict != "mismatch" else "also: ")
                     + ", ".join(e["check"] for e in weak_mis))
    note = "; ".join(notes)
    res = {"log": log.path, "tune": args.tune, "verdict": verdict, "note": note, "evidence": evidence}
    if args.json:
        emit_json(_clean(res))
        return 0
    print(f"verdict: {verdict.upper()}  (log {Path(log.path).name} vs tune {Path(args.tune).name})"
          + (f"; {note}" if note else ""))
    print("deciding checks: VE, target lambda (MATCH needs one of them); supporting: embedded tune, limits "
          "seen acting, signatures, ignition")
    rows = [[e["check"], e["verdict"], e["detail"]] for e in evidence]
    print(table(rows, ["check", "result", "evidence"], right=set()))
    if verdict == "mismatch":
        print("Do not tune from this log with this tune: ask for the tune that was running when the log was "
              "recorded (or the log recorded with this tune).")
    elif verdict == "cannot tell":
        print("No strong evidence either way: log \"Fuel: VE\" and \"Fuel: target lambda\", or confirm the tune "
              "by hand.")
    return 0


def _verdict(add, check: str, c: Optional[dict], what: str, strong: bool) -> None:
    if c is None:
        add(check, "unknown", "no comparable rows (engine not running, cuts, idle)")
        return
    tol = f"{c['tolerance'] * 100:g} %" if c["relative"] else f"{c['tolerance']:g}"
    med = f"{c['median_diff'] * 100:.1f} %" if c["relative"] else f"{c['median_diff']:.3g}"
    detail = (f"{c['within'] * 100:.0f}% of {c['rows']} rows within {tol}, median difference {med}. {what}")
    if c["within"] >= 0.9:
        add(check, "match", detail, strong)
    elif c["within"] < 0.3:
        add(check, "mismatch", detail, strong)
    else:
        add(check, "partial", detail, strong)


# =============================================================================== track

TRACKS = {
    "idle": ("idle_target", "rpm", "idling", 25.0, "rpm"),
    "boost": ("boost_target", "map", "boost_active", 5.0, "kPa"),
    "etb": ("etb_target", "tps", None, 1.0, "%"),
    "lambda": ("target_lambda", "lambda", None, 0.02, "lambda"),
    "vvt1": ("vvt_t1", "vvt_b1i", None, 2.0, "deg"),
    "vvt2": ("vvt_t2", "vvt_b1e", None, 2.0, "deg"),
    "vvt3": ("vvt_t3", "vvt_b2i", None, 2.0, "deg"),
    "vvt4": ("vvt_t4", "vvt_b2e", None, 2.0, "deg"),
}


def cmd_track(args) -> int:
    log = read_log(args.log)
    tkey, akey, gate, dead, unit = TRACKS[args.what]
    tgt = target_lambda_col(log) if tkey == "target_lambda" else get(log, tkey)
    act = lambda_col(log) if akey == "lambda" else get(log, akey)
    if tgt is None or act is None:
        raise LogError(f"log lacks {'target' if tgt is None else 'actual'} channel for {args.what} "
                       f"({ALIASES.get(tkey, [tkey])[0]} / {ALIASES.get(akey, [akey])[0]})")
    dead = args.deadband if args.deadband is not None else dead
    mask = build_mask(log, args)
    rpm = get(log, "rpm")
    g = get(log, gate) if gate else None
    gate_name = f'"{name_of(log, gate)}"=1' if g is not None else None
    if args.what == "idle" and g is None:
        g = idling_col(log)
        gate_name = '"notIdling"=0' if g is not None else None
        if g is None:
            di = driver_intent(log)
            if di is not None:
                g = [1.0 if v < 2 else 0.0 for v in di]
                gate_name = "throttle < 2 % [assumed]"
    t = log.time
    n = log.n
    if args.what == "lambda" and args.delay:
        _, seg_hi = segments(t)
        shifted = []
        for i in range(n):
            # the delayed sample must come from the same run of time as row i
            k = bisect.bisect_left(t, t[i] + args.delay, i, seg_hi[i])
            shifted.append(act[k] if k < seg_hi[i] else math.nan)
        act = shifted
    sel = []
    for i in range(n):
        if not mask[i] or not (math.isfinite(tgt[i]) and math.isfinite(act[i])):
            continue
        if rpm and rpm[i] < 300:
            continue
        if g is not None and g[i] < 1:
            continue
        if args.what == "boost" and g is None and tgt[i] <= 0:
            continue
        if args.what == "lambda" and not (0.5 < act[i] < 2 and 0.5 < tgt[i] < 2):
            continue
        if args.what.startswith("vvt") and tgt[i] == 0 and act[i] == 0:
            continue
        sel.append(i)
    if not sel:
        raise LogError(f"no rows where {args.what} control is active")
    err = [act[i] - tgt[i] for i in sel]
    se = sorted(abs(e) for e in err)
    # oscillation: sign changes of error outside deadband, per second of active time
    flips, last = 0, 0
    for e in err:
        s = 1 if e > dead else (-1 if e < -dead else 0)
        if s and last and s != last:
            flips += 1
        if s:
            last = s
    mdt = median_dt(t) or 0.01
    active_s = len(sel) * mdt
    osc_hz = flips / 2 / active_s if active_s else 0
    within = sum(1 for e in err if abs(e) <= dead) / len(err)
    res = {"what": args.what, "target": name_of(log, tkey), "actual": name_of(log, akey),
           "rows": len(sel), "seconds": active_s, "mean_error": sum(err) / len(err),
           "mae": sum(se) / len(se), "p95_abs": pct(se, .95), "max_over": max(err), "max_under": min(err),
           "within_deadband": within, "deadband": dead, "oscillation_hz": osc_hz}
    extra = {}
    for k in (("idle", "idle_pos"), ("idle", "idle_timing"), ("boost", "boost_out"), ("etb", "etb_duty")):
        if k[0] == args.what:
            c = get(log, k[1])
            if c:
                v = sorted(c[i] for i in sel if math.isfinite(c[i]))
                if v:
                    extra[name_of(log, k[1])] = {"min": v[0], "mean": sum(v) / len(v), "max": v[-1]}
    res["outputs"] = extra
    # error by target band
    bands: Dict[float, List[float]] = {}
    tv = sorted(tgt[i] for i in sel)
    lo, hi = tv[0], tv[-1]
    step = (hi - lo) / 5 if hi > lo else 1
    for i, e in zip(sel, err):
        b = lo + step * min(4, int((tgt[i] - lo) / step)) if hi > lo else lo
        bands.setdefault(b, []).append(e)
    res["by_target"] = [{"target_from": b, "n": len(v), "mean_error": sum(v) / len(v),
                         "mae": sum(abs(x) for x in v) / len(v)} for b, v in sorted(bands.items())]
    if args.json:
        emit_json(_clean(res))
        return 0
    print(f'{args.what}: "{res["target"]}" vs "{res["actual"]}"'
          + (f" while {gate_name}" if gate_name else "") + f", {len(sel)} rows ({active_s:.1f} s)")
    print(f"error (actual - target, {unit}): mean {fmt(res['mean_error'])}, mean abs {fmt(res['mae'])}, "
          f"p95 abs {fmt(res['p95_abs'])}, max over {fmt(res['max_over'])}, max under {fmt(res['max_under'])}")
    print(f"within ±{fmt(dead)} {unit} [assumed deadband]: {within * 100:.0f}% of the time; "
          f"oscillation about {osc_hz:.2f} Hz (sign flips beyond the deadband)")
    for k, v in extra.items():
        print(f'output "{k}": min {fmt(v["min"])} mean {fmt(v["mean"])} max {fmt(v["max"])}')
    rows = [[fmt(b["target_from"]), str(b["n"]), fmt(b["mean_error"]), fmt(b["mae"])] for b in res["by_target"]]
    print(table(rows, ["target from", "rows", "mean err", "mean abs"]))
    hints = []
    if osc_hz > 0.3 and within < 0.6:
        hints.append("hunting: error keeps changing sign; usually too much P/I gain, or a dead time the "
                     "controller cannot follow [assumed]")
    if abs(res["mean_error"]) > dead and within < 0.5:
        hints.append("steady offset: open-loop/feed-forward part is off or the I term is limited [assumed]")
    for h in hints:
        print("hint: " + h)
    return 0


# =============================================================================== tipin

def cmd_tipin(args) -> int:
    log = read_log(args.log)
    tps = get(log, "tps") or get(log, "pedal")
    if tps is None:
        raise LogError("log has no TPS or pedal channel")
    lam = lambda_col(log)
    tl = target_lambda_col(log)
    rpm = get(log, "rpm")
    mp = get(log, "map")
    ae = get(log, "ae_fuel")
    wall = get(log, "wall_corr")
    t = log.time
    n = log.n
    r = rate(log, tps, 0.05)
    mask = build_mask(log, args)
    seg_lo, seg_hi = segments(t)
    events = []
    i = 0
    while i < n:
        if mask[i] and abs(r[i]) >= args.rate and (not rpm or rpm[i] > 400):
            sign = 1 if r[i] > 0 else -1
            j = i
            while j + 1 < seg_hi[i] and r[j + 1] * sign > args.rate * 0.3 and t[j + 1] - t[i] < 1.0:
                j += 1
            k0 = bisect.bisect_left(t, t[i] - 0.2, seg_lo[i], i + 1)
            k1 = bisect.bisect_right(t, t[j] + args.window, j, seg_hi[i])
            ev = {"t": t[i], "kind": "tip-in" if sign > 0 else "tip-out",
                  "tps_from": tps[max(i - 1, 0)], "tps_to": tps[j], "max_rate": max(abs(x) for x in r[i:j + 1]),
                  "rpm": rpm[i] if rpm else None, "map_from": mp[i] if mp else None,
                  "map_to": max(mp[i:k1]) if mp and sign > 0 else (min(mp[i:k1]) if mp else None)}
            if lam:
                seg = [lam[k] for k in range(i, k1) if 0.5 < lam[k] < 2]
                ev["lambda_before"] = lam[k0] if 0.5 < lam[k0] < 2 else None
                ev["lambda_max"] = max(seg) if seg else None
                ev["lambda_min"] = min(seg) if seg else None
                ev["target"] = tl[i] if tl else None
                tgt = tl[i] if tl and 0.5 < tl[i] < 2 else 1.0
                if seg and sign > 0 and max(seg) - tgt > args.lean:
                    ev["verdict"] = "lean spike: more AE or wall-wetting fuel [assumed]"
                elif seg and sign > 0 and tgt - min(seg) > args.rich:
                    ev["verdict"] = "rich dip: AE too large [assumed]"
                elif seg and sign < 0 and tgt - min(seg) > args.rich:
                    ev["verdict"] = "rich on tip-out: wall fuel left over / decel enleanment needed [assumed]"
                elif seg and sign < 0 and max(seg) - tgt > args.lean * 2:
                    ev["verdict"] = "lean on tip-out (normal if DFCO follows)"
                else:
                    ev["verdict"] = "ok"
            if ae:
                ev["ae_max"] = max(ae[i:k1]) if k1 > i else None
            if wall:
                ev["wall_corr_max"] = max(wall[i:k1]) if k1 > i else None
            if sign > 0 or args.tipout:
                events.append(ev)
            i = max(j + 1, bisect.bisect_right(t, t[j] + args.window / 2, j, seg_hi[i]))
        else:
            i += 1
    if args.json:
        emit_json(_clean(events))
        return 0
    print(f"{len(events)} throttle event(s) with |dTPS| >= {args.rate:g} %/s [assumed]; "
          f"lambda window {args.window:g} s")
    rows = []
    for e in events[:args.limit]:
        rows.append([ft(e["t"]), e["kind"], f'{fmt(e["tps_from"])}->{fmt(e["tps_to"])}', fmt(e["max_rate"]),
                     fmt(e["rpm"]), f'{fmt(e["map_from"])}->{fmt(e["map_to"])}',
                     fmt(e.get("lambda_before")), fmt(e.get("lambda_min")), fmt(e.get("lambda_max")),
                     fmt(e.get("target")), fmt(e.get("ae_max")), e.get("verdict", "")])
    print(table(rows, ["t_s", "kind", "TPS", "%/s", "rpm", "MAP", "lam0", "lam_min", "lam_max", "target",
                       "AE_max", "verdict"], right={0, 3, 4, 6, 7, 8, 9, 10}))
    if len(events) > args.limit:
        print(f"... {len(events) - args.limit} more (--limit)")
    v = [e.get("verdict", "") for e in events if e["kind"] == "tip-in"]
    if v:
        lean = sum(1 for x in v if x.startswith("lean"))
        rich = sum(1 for x in v if x.startswith("rich"))
        print(f"tip-ins: {len(v)}, lean {lean}, rich {rich}. Wideband lag hides fast spikes; "
              "confirm by feel (stumble/bog) [assumed]")
    return 0


# =============================================================================== CLI

def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="rusefi_log.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, where=True):
        p.add_argument("log", help=".mlg, .msl or .csv log")
        p.add_argument("--json", action="store_true", help="machine-readable output")
        if where:
            p.add_argument("--where", help='filter, e.g. "RPM > 3000 and TPS > 80"')
            p.add_argument("--from", dest="t_from", type=float, help="start time in s (log Time)")
            p.add_argument("--to", dest="t_to", type=float, help="end time in s")

    p = sub.add_parser("info", help="duration, rate, gaps, resets, engine segments, embedded tune")
    common(p, where=False)
    p.add_argument("--gap", type=float, default=0.2, help="report time steps longer than s (default 0.2)")
    p.add_argument("--min-seg", type=float, default=2.0, help="list segments at least s long (default 2)")
    p.add_argument("--max-segments", type=int, default=25)
    add_segment_args(p)
    p.set_defaults(fn=cmd_info)

    p = sub.add_parser("channels", help="list channels with unit, min/mean/max and suspicious values")
    p.add_argument("log", nargs="?", help=".mlg, .msl or .csv log")
    p.add_argument("pattern", nargs="?", help="regular expression on name or unit")
    p.add_argument("--json", action="store_true")
    p.add_argument("--where")
    p.add_argument("--from", dest="t_from", type=float)
    p.add_argument("--to", dest="t_to", type=float)
    p.add_argument("--changing", action="store_true", help="hide channels that never change")
    p.add_argument("--limit", type=int, default=80)
    p.add_argument("--all", action="store_true")
    p.add_argument("--aliases", action="store_true", help="print the short alias names and exit")
    p.set_defaults(fn=cmd_channels)

    p = sub.add_parser("extract-tune", help="write the tune embedded in a v2 .mlg to an .msq")
    p.add_argument("log")
    p.add_argument("--out", help="output .msq (default: log name with .msq)")
    p.add_argument("--force", action="store_true", help="replace an existing output (never the input)")
    p.set_defaults(fn=cmd_extract_tune)

    p = sub.add_parser("stats", help="statistics of channels where a condition holds")
    common(p)
    p.add_argument("--channels", "-c", help="comma-separated labels or aliases (default: a core set)")
    p.set_defaults(fn=cmd_stats)

    p = sub.add_parser("show", help="print channels as a downsampled table")
    common(p)
    p.add_argument("--channels", "-c", help="comma-separated labels or aliases")
    p.add_argument("--max-rows", type=int, default=60)
    p.add_argument("--every", type=float, help="at most one row per this many seconds")
    p.set_defaults(fn=cmd_show)

    p = sub.add_parser("events", help="timestamped problems found in the log")
    p.add_argument("log")
    p.add_argument("--json", action="store_true")
    p.add_argument("--from", dest="t_from", type=float)
    p.add_argument("--to", dest="t_to", type=float)
    p.add_argument("--kind", help="comma-separated kinds to keep (e.g. trigger-error,warning)")
    p.add_argument("--limit", type=int, default=60)
    p.add_argument("--per-kind", type=int, default=12)
    p.add_argument("--tune", help=".msq: gives the MAP sensor range for map-saturated (default: embedded tune)")
    p.add_argument("--all", action="store_true")
    add_event_args(p)
    p.set_defaults(fn=cmd_events)

    p = sub.add_parser(
        "ve", help="propose VE table corrections from measured vs target lambda",
        formatter_class=argparse.RawDescriptionHelpFormatter, description=(
            "Per row: factor = lambda(t + delay) / target lambda(t) x STFT x LTFT x (1 + knock fuel trim)\n"
            "(the multipliers the firmware applies after the VE lookup). Rows are spread over the 4\n"
            "surrounding cells with the same bilinear weights as the firmware lookup. New cell = old x\n"
            "weighted mean factor, limited by --max-change. Y axis follows veOverrideMode/fuelAlgorithm:\n"
            "\"Fuel: Load\" (MAP, or MAP/baro with useCompensatedMap), raw MAP, or TPS. Rows are dropped\n"
            "when cranking, in AE, DFCO, cuts, fast RPM/TPS/MAP change (plus --settle), cold, warm-up or\n"
            "post-crank enrichment active, idling with a separate idle VE, or when the logged \"Fuel: VE\"\n"
            "does not match the tune (wrong tune, VE blend or second table active)."))
    common(p)
    add_ve_args(p)
    p.set_defaults(fn=cmd_ve)

    p = sub.add_parser("match", help="does this log belong to this tune? evidence per channel")
    p.add_argument("log")
    p.add_argument("--tune", required=True, help=".msq to check against the log")
    p.add_argument("--json", action="store_true")
    g = p.add_argument_group("tolerances [assumed]")
    g.add_argument("--ve-tol", type=float, default=0.02, help="relative VE difference (default 0.02)")
    g.add_argument("--lambda-tol", type=float, default=0.01, help="target lambda difference (default 0.01)")
    g.add_argument("--timing-tol", type=float, default=3.0, help="ignition degrees (default 3)")
    p.set_defaults(fn=cmd_match)

    p = sub.add_parser("track", help="target vs actual: idle, boost, etb, lambda, vvt1..vvt4")
    p.add_argument("what", choices=list(TRACKS), help="controller (vvt1..4 = B1 intake, B1 exhaust, "
                   "B2 intake, B2 exhaust)")
    common(p)
    p.add_argument("--deadband", type=float, help="acceptable error (default per controller) [assumed]")
    p.add_argument("--delay", type=float, default=0.1, help="lambda only: sensor delay s (default 0.1)")
    p.set_defaults(fn=cmd_track)

    p = sub.add_parser("tipin", help="throttle transients and the lambda response")
    common(p)
    p.add_argument("--rate", type=float, default=150, help="TPS rate %%/s that starts an event (default 150) [assumed]")
    p.add_argument("--window", type=float, default=1.0, help="s after the event to watch lambda (default 1)")
    p.add_argument("--lean", type=float, default=0.08, help="lean spike above target (default 0.08) [assumed]")
    p.add_argument("--rich", type=float, default=0.12, help="rich dip below target (default 0.12) [assumed]")
    p.add_argument("--tipout", action="store_true", help="also list tip-outs")
    p.add_argument("--limit", type=int, default=40)
    p.set_defaults(fn=cmd_tipin)

    args = ap.parse_args(argv)
    try:
        return args.fn(args) or 0
    except LogError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""List, check and decode the CAN setup of an EMU PRO project; read .dbc files. Offline, read only.

Subcommands
  project   FILE                 buses (speed, termination), user receive frames with their channels
                                 (ID hex and decimal, bytes, bits, byte order, scaling, timeout and
                                 default), transmit frames, keyboards, and the built-in streams and
                                 devices that are switched on (EMU Black stream, BT stream, GPS to
                                 CAN, CAN I/O / switch board, SENT over CAN and GDI Driver, Dual
                                 H-Bridge throttle, Shiftec, vehicle stream ...), named from the
                                 definition of the project's version
  conflicts FILE                 IDs used twice, reserved IDs, limits, ID clashes with the documented
                                 default IDs of ECUMaster devices; every rule prints its source;
                                 exit 1 when an error is found
  decode    FILE ID BYTES...     decode one frame with the project's receive and transmit frames
  dbc       FILE.dbc [--decode ID BYTES...] [--project FILE]
                                 list a DBC file, decode a frame with it, or list the DBC IDs a
                                 project already uses

Examples
  emupro_can.py project car.emupro --client ~/EMU_PRO/app
  emupro_can.py conflicts "BASE_MAPS/BMW S65B40 - v1.0.emupro-basemap" --client DIR
  emupro_can.py decode car.emupro 0x640 0F A0 0B B8 00 00 13 88 --client DIR
  emupro_can.py dbc module.dbc --decode 0x664 05 1E 80 1A 03 E8 00 00
  emupro_can.py dbc module.dbc --project car.emupro --client DIR

FILE is a .emupro, .emupropart, plain XML project or .emupro-basemap (FILE#TEXT picks one project
inside a base map). --client DIR is the EMU PRO client folder (holds Xml/PRO), or set EMUPRO_CLIENT;
project, conflicts and decode need it, because which built-in function is active and what its
settings are called comes from the definition. IDs: 0x640 or 640h is hex, plain digits are decimal
(the reply shows both). BYTES: hex, as "0F A0 0B", "0FA00B", "0F:A0" or "0x0F,0xA0".

What the project file holds (base maps of client 261.5 and the definition XML):
  * User frames are <uarrayVariable> lists in scope custom: canbusReceiveFrames (struct
    eCanbusReceiveFrame: canbusID, timeout /100 s, type Normal/Compound, subFrames with muxValue and
    channels), canbusTransmitFrames (eCanbusTransmitFrame: canbusID, dlc, frequency, canifChannel,
    endian, formats/channels/multipliers x8), canbusKeyboards. [def: struct eCanbusReceiveFrame]
  * A receive frame has no bus field: the bus is picked in the frame dialog and where it is stored
    is not documented. Receive IDs are therefore checked against both buses.
  * Receive channel: physical = raw x factor + offset [pdf: guide p46]. Bit count is stored minus 1.
    Bit positions [inferred from the base maps against the device manuals, not documented]: the frame
    is padded to 8 bytes and read as one 64-bit number, big endian (byte 0 most significant) when
    isLittleEndian is 0, little endian when 1; startBit counts from bit 0 of that number. This puts
    the CAN Switch Board V3 analog 1 (bytes 0-1, big endian) at startBit 48, as the S65 and S54 maps
    store it, and the GPS to CAN latitude (bytes 0-3) at 32. [maps: BMW S65B40] [pdf: switchboard p10-12]
  * Transmit slots follow each other in channel order; slot size from the format (0x07/0x27 8 bit,
    0x0F/0x2F 16, 0x1F/0x3F 32, bit 5 = signed); a sent value is channel value x multiplier
    [enum: eCanbusTransmitChannelFormat] [pdf: guide p50]. Other format codes (Custom) are not
    documented and not decoded.
  * .canx: not supported. Its structure is not documented in the Software Guide or in any manual,
    and no .canx file was available. Export the stream as .dbc instead (the EMU PRO transmit
    dialog can save .dbc [pdf: guide p51]).

DBC: the standard text format (BO_, SG_ with multiplexing M / mN, VAL_). Intel (@1) and Motorola
(@0) signals; the Motorola start bit is the MSB in DBC numbering.

Exit codes: 0 ok, 1 conflicts found an error, 2 bad input, 3 internal error (a bug: please report
the command).
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import emupro_defs as ed  # noqa: E402

MAX_DBC = 32 * 1024 * 1024
CAN1_SPEED = "1 Mbps (fixed) [help: communication#communication]"


ToolError = ed.ToolError
die = ed.die


def hexid(v: Optional[int]) -> str:
    return "-" if v is None else f"0x{v:03X} ({v})"


def fmt(v: Optional[float]) -> str:
    if v is None:
        return "-"
    return ed.fmt_number(v) if v == 0 or abs(v) >= 1e-3 else f"{v:.10g}"


# --------------------------------------------------------------------------- project model


@dataclass
class RxChannel:
    name: str
    path: str
    mux: Optional[int]
    fmt: int
    bits: int
    start: int
    little: bool
    signed: bool
    is_float: bool
    custom: bool
    factor: float
    offset: float
    unit: str
    default: Optional[int]
    timeout_value: Optional[int]
    hold: bool
    rate: Tuple[str, str]


@dataclass
class RxFrame:
    index: int
    name: str
    can_id: Optional[int]
    timeout_s: Optional[float]
    type_text: str
    compound: bool
    channels: List[RxChannel]


@dataclass
class TxSlot:
    fmt: int
    fmt_text: str
    bits: Optional[int]
    signed: bool
    channel: str
    multiplier: Optional[int]


@dataclass
class TxFrame:
    index: int
    name: str
    can_id: Optional[int]
    bus: Optional[int]
    bus_text: str
    dlc: Optional[int]
    freq: Optional[int]
    trigger: str
    little: bool
    endian_text: str
    slots: List[TxSlot]


@dataclass
class DeviceUse:
    """One ID range of a built-in function. direction: 'rx' the ECU receives, 'tx' it sends."""
    device: str
    setting: str
    bus: Optional[int]
    first: int
    count: int
    direction: str
    cite: str
    note: str = ""


@dataclass
class Setup:
    label: str
    version: str
    defs: ed.Defs
    buses: List[str]
    rx: List[RxFrame]
    tx: List[TxFrame]
    keyboards: List[dict]
    devices: List[dict]
    uses: List[DeviceUse]
    notes: List[str] = field(default_factory=list)


def value(p: ed.Project, path: str) -> Optional[str]:
    e = p.entries.get(path)
    return e.value if e is not None else None


def ival(p: ed.Project, path: str) -> Optional[int]:
    return ed.integer(value(p, path))


def items(p: ed.Project, path: str) -> List[str]:
    e = p.entries.get(path)
    return list(e.items or []) if e is not None else []


def option_text(defs: ed.Defs, type_name: str, raw: Optional[int]) -> str:
    if raw is None:
        return "-"
    pl = defs.paramlist(type_name)
    text = pl.text(raw) if pl else None
    return f"{text} ({raw})" if text else str(raw)


def collect_values(p: ed.Project) -> Dict[str, int]:
    out = {k: ed.integer(e.value) for k, e in p.entries.items() if e.kind == "variable"}
    out = {k: v for k, v in out.items() if v is not None}
    for k, e in p.entries.items():
        if e.kind == "array" and e.items:
            for n, v in enumerate(e.items, 1):
                if ed.integer(v) is not None:
                    out[f"{k}[{n}]"] = ed.integer(v)
    return out


def setting_active(defs: ed.Defs, p: ed.Project, path: str, hidden: Dict[str, str]) -> bool:
    """Not hidden by a rule, and not nested in a bool setting that is off or a channel setting that
    is empty (gpsToCan/hrIMUCanID under useHRIMU; the APS 'Source CAN frame ID' under its channel)."""
    if ed.is_inactive(path, hidden):
        return False
    it = defs.item(path)
    if it is not None and it.help_path.count("/") >= 2:
        parent = path.rsplit("/", 1)[0] + "/" + it.help_path.rsplit("/", 2)[-2]
        pit = defs.item(parent)
        if pit is not None and pit.kind == "variable":
            v = value(p, parent)
            if pit.type == "bool" and ed.integer(v) == 0:
                return False
            if pit.type == "channel" and not (v or "").strip():
                return False
    return True


def rx_frames(p: ed.Project, defs: ed.Defs) -> List[RxFrame]:
    out = []
    n = 1
    while f"custom/canbusReceiveFrames[{n}]" in p.entries:
        fp = f"custom/canbusReceiveFrames[{n}]"
        tval = ival(p, f"{fp}/timeout")
        tdef = defs.struct_field("eCanbusReceiveFrame", "timeout", f"{fp}/timeout")
        timeout = tdef.display(tval) if (tdef is not None and tval is not None) else None
        ftype = ival(p, f"{fp}/type")
        chans = []
        s = 1
        while f"{fp}/subFrames[{s}]" in p.entries:
            sp = f"{fp}/subFrames[{s}]"
            mux = ival(p, f"{sp}/muxValue")
            c = 1
            while f"{sp}/channels[{c}]" in p.entries:
                cp = f"{sp}/channels[{c}]"

                def g(k: str, cp: str = cp) -> Optional[str]:
                    return value(p, f"{cp}/{k}")

                def gi(k: str, cp: str = cp) -> Optional[int]:
                    return ed.integer(value(p, f"{cp}/{k}"))

                factor = ed.number(g("factor"))
                chans.append(RxChannel(
                    name=g("name") or f"channel {c}", path=cp, mux=mux if ftype == 1 else None,
                    fmt=gi("format") or 0, bits=(gi("bitCountMinus1") or 0) + 1, start=gi("startBit") or 0,
                    little=gi("isLittleEndian") == 1, signed=gi("isSigned") == 1, is_float=gi("isFloat") == 1,
                    custom=gi("isCustom") == 1, factor=1.0 if factor is None else factor,
                    offset=ed.number(g("offset")) or 0.0, unit=(g("unitx") or "").split("|")[-1],
                    default=gi("defaultValue"), timeout_value=gi("timeoutValue"), hold=gi("holdPrevious") == 1,
                    rate=p.channels.get(cp, ("", ""))))
                c += 1
            s += 1
        out.append(RxFrame(n, value(p, f"{fp}/name") or f"frame {n}", ival(p, f"{fp}/canbusID"), timeout,
                           option_text(defs, "eCanbusReceiveFrameType", ftype), ftype == 1, chans))
        n += 1
    return out


def tx_format(defs: ed.Defs, code: Optional[int]) -> Tuple[str, Optional[int], bool]:
    """Text, bit count, signed. A bit count only for the codes of the definition list."""
    pl = defs.paramlist("eCanbusTransmitChannelFormat")
    opt = pl.get(code) if (pl and code is not None) else None
    if opt is None:
        return f"{code} (not in the list: Custom or unknown, not decoded)", None, False
    bits = (code & 0x1F) + 1
    return f"{opt.name} (0x{code:02X})", bits if bits in (8, 16, 32) else None, bool(code & 0x20)


def tx_frames(p: ed.Project, defs: ed.Defs) -> List[TxFrame]:
    out = []
    n = 1
    while f"custom/canbusTransmitFrames[{n}]" in p.entries:
        fp = f"custom/canbusTransmitFrames[{n}]"
        formats = [ed.integer(v) for v in items(p, f"{fp}/formats")]
        chans = items(p, f"{fp}/channels")
        mults = [ed.integer(v) for v in items(p, f"{fp}/multipliers")]
        slots = []
        for i, code in enumerate(formats):
            text, bits, signed = tx_format(defs, code)
            slots.append(TxSlot(code if code is not None else -1, text, bits, signed,
                                chans[i] if i < len(chans) else "", mults[i] if i < len(mults) else None))
        bus = ival(p, f"{fp}/canifChannel")
        endian = ival(p, f"{fp}/endian")
        el = defs.paramlist("eCanbusDataEndian")
        etext = (el.text(endian) if el and endian is not None else None) or str(endian)
        trig = value(p, f"{fp}/triggerChannel") or ""
        edge = ival(p, f"{fp}/triggerEdge")
        out.append(TxFrame(n, value(p, f"{fp}/name") or f"frame {n}", ival(p, f"{fp}/canbusID"), bus,
                           option_text(defs, "eCanBus", bus), ival(p, f"{fp}/dlc"), ival(p, f"{fp}/frequency"),
                           f"{trig}, edge {option_text(defs, 'eEdge', edge)}" if trig else "",
                           etext.upper().startswith("LITTLE"), etext, slots))
        n += 1
    return out


def keyboards(p: ed.Project, defs: ed.Defs) -> List[dict]:
    out = []
    n = 1
    while f"custom/canbusKeyboards[{n}]" in p.entries:
        kp = f"custom/canbusKeyboards[{n}]"
        rx = ival(p, f"{kp}/canbusID")
        out.append({"name": value(p, f"{kp}/name") or f"keyboard {n}",
                    "rx_id": 0x195 if rx is None else rx,  # struct default [def: struct eCanbusKeyboard]
                    "bus": ival(p, f"{kp}/canifChannel"),
                    "type": option_text(defs, "eCanbusKeyboardType", ival(p, f"{kp}/type")),
                    "tx_enabled": ival(p, f"{kp}/transmitEnabled") == 1, "tx_id": ival(p, f"{kp}/transmitCanbusID"),
                    "tx_bus": ival(p, f"{kp}/transmitCanifChannel")})
        n += 1
    return out


# Frames per built-in function, by the definition path of its ID setting:
#   path: (frames, direction, citation, note). A count of 1: the source gives only that ID.
DEVICE_FRAMES = {
    # EMU Black stream: base+0 .. base+7, sent by the ECU [pdf: guide p77] [pdf: guide p78]
    "communication/emuBlackStreamBaseID": (8, "tx", "[pdf: guide p77] [pdf: guide p78]", ""),
    # BT stream: base fixed at 0x7DB; the frame count is not documented [def: communication/emuBtCanStreamBaseID]
    "communication/emuBtCanStreamBaseID": (1, "tx", "[def: communication/emuBtCanStreamBaseID]",
                                           "frame count not documented, base only"),
    # GPS to CAN, Ecumaster format base+0 .. base+4 [pdf: gps2 p12, p13]; high rate IMU 2 frames [pdf: gps2 p14]
    "communication/gpsToCan/baseCanID": (5, "rx", "[pdf: gps2 p12, p13]", ""),
    "communication/gpsToCan/hrIMUCanID": (2, "rx", "[pdf: gps2 p14]", ""),
    # CAN Switch Board V3: base+0 .. base+2 sent by the board [pdf: switchboard p10-12],
    # base+3 sent to it [pdf: switchboard p13]
    "communication/canSwBoard/baseCanID": (3, "rx", "[pdf: switchboard p10-12]", ""),
    # SENT over CAN: one frame per SENT pair; GDI Driver output stream base+0 .. base+3 [pdf: gdi-driver p23-p25]
    "communication/sentOverCAN/canFrameIdSent12": (1, "rx", "[def: communication/sentOverCAN/canFrameIdSent12]", ""),
    "communication/sentOverCAN/canFrameIdSent34": (1, "rx", "[def: communication/sentOverCAN/canFrameIdSent34]", ""),
    "communication/sentOverCAN/canDriverOutBaseId": (4, "rx", "[pdf: gdi-driver p23-p25]", ""),
    # Dual H-Bridge: stream CAN ID .. CAN ID+3 received, input ID sent by the ECU [pdf: hbridge p15, p26]
    "dbw/throttles/dualHBridgeCanId": (4, "rx", "[pdf: hbridge p15, p26]", ""),
    "dbw/throttles/dualHBridgeCanInputId": (1, "tx", "[pdf: hbridge p15, p26]", ""),
}

# Default IDs of ECUMaster devices (shared-can-modules.md, shared-can-io.md): (first, last, device, citation)
MODULE_DEFAULTS = [
    (0x664, 0x665, "Lambda to CAN (Ecumaster profile)", "[pdf: lambda-can p8, p9]"),
    (0x663, 0x663, "Wheel Speed to CAN, EMU speed output", "[pdf: wheelspeed p11-p17]"),
    (0x400, 0x404, "GPS to CAN, Ecumaster format", "[pdf: gps2 p12, p13]"),
    (0x408, 0x409, "GPS to CAN, high rate IMU", "[pdf: gps2 p14]"),
    (0x420, 0x427, "CAN Thermal Camera", "[pdf: tiretemp p9, p10]"),
    (0x770, 0x774, "Dual H-Bridge (stream 0x770-0x773, input 0x774)", "[pdf: hbridge p15, p26]"),
    (0x6A0, 0x6A1, "Battery Isolator", "[pdf: battisol p17, p18]"),
    (0x640, 0x643, "CAN Switch Board V3", "[pdf: switchboard p10-12]"),
    (0x6F0, 0x6F3, "GDI Driver output stream", "[pdf: gdi-driver p23-p25]"),
]
RESERVED = [(0x012, 0x017, "EMU PRO Client"), (0x032, 0x035, "Light Client")]  # CAN 1 only [pdf: guide p51]
TX_RECOMMENDED = [(0x500, 0x50F), (0x520, 0x57F)]  # [pdf: guide p48]
RX_ID_LIMIT = 20          # [pdf: guide p69]
TX_RATE_LIMIT = 500       # frames per second per bus [pdf: guide p48]


def device_uses(p: ed.Project, defs: ed.Defs, hidden: Dict[str, str]) -> Tuple[List[dict], List[DeviceUse]]:
    """Built-in CAN functions, found in the definition by type: a bus setting (eCanBus,
    eCanBusOrBoth) or an ID setting (radix 16) outside the user scope, that is in use here."""
    cand = {path: it for path, it in defs.items.items() if it.kind == "variable" and it.scope != "custom"
            and (it.type in ("eCanBus", "eCanBusOrBoth") or it.attrs.get("radix") == "16")}
    # One device per definition group: a container can hold several (Communication holds the EMU
    # Black stream and the BT stream, each with its own bus setting).
    groups: Dict[Tuple[str, str], List[str]] = {}
    by_container: Dict[str, List[str]] = {}
    for path in p.entries:
        if ed.strip_index(path) in cand:
            container = path.rsplit("/", 1)[0]
            shown = defs.display(path, defs.item(path) or cand[ed.strip_index(path)])
            label = shown.rsplit(" / ", 1)[0] if " / " in shown else (defs.display(container) or container)
            groups.setdefault((container, label), []).append(path)
            by_container.setdefault(container, []).append(path)

    def is_bus(x: str) -> bool:
        return cand[ed.strip_index(x)].type in ("eCanBus", "eCanBusOrBoth")

    devices, uses = [], []
    for (container, label), paths in sorted(groups.items()):
        bus_paths = ([x for x in paths if is_bus(x)] or [x for x in by_container[container] if is_bus(x)]
                     # the bus setting one level up (Shiftec frame IDs)
                     or [x for x in by_container.get(container.rsplit("/", 1)[0], []) if is_bus(x)])
        if bus_paths and not any(setting_active(defs, p, b, hidden) for b in bus_paths):
            continue
        active = [x for x in paths if setting_active(defs, p, x, hidden)]
        if not active:
            continue
        bus = ival(p, bus_paths[0]) if bus_paths else None
        bus_type = cand[ed.strip_index(bus_paths[0])].type if bus_paths else ""
        rows = []
        for x in active:
            it = defs.item(x) or cand[ed.strip_index(x)]
            raw = ival(p, x)
            if is_bus(x):
                rows.append((defs.display(x, it) or x, x, option_text(defs, it.type, raw)))
                continue
            rows.append((defs.display(x, it) or x, x, hexid(raw)))
            plain = ed.strip_index(x)
            count, direction, cite, note = DEVICE_FRAMES.get(
                plain, (1, "?", "[def" + f": {plain}]",  # marker built at run time
                        "frame count and direction not documented"))
            switch_board = plain == "communication/canSwBoard/baseCanID"
            if switch_board and ival(p, f"{container}/mode") != 2:
                count, note = 1, "frame layout documented for Switch Board V3 only; base checked"
            if raw is None:
                continue
            for b in ([0, 1] if (bus_type == "eCanBusOrBoth" and bus == 2) else [bus]):
                uses.append(DeviceUse(label, x, b, raw, count, direction, cite, note))
                if switch_board and count == 3:
                    uses.append(DeviceUse(label, x + " +3", b, raw + 3, 1, "tx", "[pdf: switchboard p13]"))
        devices.append({"device": label, "container": container, "settings": rows})
    return devices, uses


def load_setup(file_arg: str, args) -> Setup:
    client = ed.client_of(args, "setting names, option texts and which built-in function is active come from the "
                                "client's definition files")
    project = ed.open_selected(file_arg)
    defs, notes = ed.defs_for(client, project)
    hidden = ed.inactive_paths(defs, collect_values(project))
    speed = ival(project, "communication/can2/busSpeed")
    term = ival(project, "communication/can2/terminationRes")
    devices, uses = device_uses(project, defs, hidden)
    buses = [f"CAN 1: {CAN1_SPEED}, no termination inside the ECU (external 120 ohm) [pdf: manual p4]",
             f"CAN 2: {option_text(defs, 'eCanBusSpeed', speed)}, termination resistor "
             f"{'on' if term == 1 else 'off' if term == 0 else '-'} [def: communication/can2/terminationRes]"]
    setup = Setup(project.label(), project.version, defs, buses, rx_frames(project, defs),
                  tx_frames(project, defs), keyboards(project, defs), devices, uses, notes)
    if project.others:
        setup.notes.append(f"base map holds other projects too: {', '.join(project.others)} (FILE#TEXT picks one)")
    return setup


# --------------------------------------------------------------------------- decoding


def parse_id(text: str) -> int:
    t = text.strip().lower()
    try:
        if t.startswith("0x"):
            return int(t, 16)
        if t.endswith("h"):
            return int(t[:-1], 16)
        return int(t, 10)
    except ValueError:
        die(f"CAN ID '{text}': write 0x640, 640h or decimal 1600")
    return 0


def is_hex_id(text: str) -> bool:
    t = text.strip().lower()
    return t.startswith("0x") or t.endswith("h")


def parse_bytes(parts: List[str]) -> bytes:
    out = bytearray()
    for t in [t for t in re.split(r"[\s,:;]+", " ".join(parts).strip()) if t]:
        t = t[2:] if t.lower().startswith("0x") else t
        if not re.fullmatch(r"[0-9a-fA-F]+", t) or (len(t) > 2 and len(t) % 2):
            die(f"data byte '{t}' is not hex")
        out += bytes([int(t, 16)]) if len(t) <= 2 else bytes.fromhex(t)
    if len(out) > 8:
        die(f"{len(out)} data bytes; a classic CAN frame has at most 8")
    return bytes(out)


def signed_of(raw: int, bits: int) -> int:
    return raw - (1 << bits) if raw >> (bits - 1) & 1 else raw


def rx_raw(ch: RxChannel, data: bytes) -> Optional[float]:
    """Raw value of a receive channel (bit positions as the module docstring says)."""
    if ch.start + ch.bits > 64:
        return None
    whole = int.from_bytes(data + bytes(8 - len(data)), "little" if ch.little else "big")
    raw = whole >> ch.start & ((1 << ch.bits) - 1)
    if ch.is_float:
        return struct.unpack(">f", raw.to_bytes(4, "big"))[0] if ch.bits == 32 else None
    return float(signed_of(raw, ch.bits) if ch.signed else raw)


def rx_bytes(ch: RxChannel) -> str:
    lo, hi = ch.start, ch.start + ch.bits - 1
    b0, b1 = (lo // 8, hi // 8) if ch.little else (7 - hi // 8, 7 - lo // 8)
    return f"{b0}" if b0 == b1 else f"{b0}-{b1}"


def tx_decode(f: TxFrame, data: bytes) -> List[dict]:
    out, pos = [], 0
    for i, s in enumerate(f.slots, 1):
        if s.bits is None:
            out.append({"slot": i, "channel": s.channel, "note": f"format {s.fmt_text}"})
            break
        n = s.bits // 8
        if pos + n > len(data):
            out.append({"slot": i, "channel": s.channel, "note": f"bytes {pos}-{pos + n - 1} not in the data"})
            break
        raw = int.from_bytes(data[pos:pos + n], "little" if f.little else "big")
        raw = signed_of(raw, s.bits) if s.signed else raw
        row = {"slot": i, "bytes": f"{pos}-{pos + n - 1}", "channel": s.channel or "(none)", "raw": raw,
               "multiplier": s.multiplier}
        if s.multiplier:
            row["value"] = raw / s.multiplier
        else:
            row["note"] = "multiplier 0 or empty: meaning not documented"
        out.append(row)
        pos += n
    return out


# --------------------------------------------------------------------------- conflicts


@dataclass
class Use:
    can_id: int
    bus: Optional[int]          # None: not stored (receive frames)
    direction: str              # rx: the ECU receives it, tx: the ECU sends it, ?: not documented
    owner: str


@dataclass
class Finding:
    severity: str
    text: str
    cite: str

    def line(self) -> str:
        return f"{self.severity:5}  {self.text} {self.cite}"


def all_uses(s: Setup) -> List[Use]:
    out = [Use(f.can_id, None, "rx", f"receive frame {f.index} '{f.name}'") for f in s.rx if f.can_id is not None]
    out += [Use(f.can_id, f.bus, "tx", f"transmit frame {f.index} '{f.name}'") for f in s.tx if f.can_id is not None]
    for k in s.keyboards:
        out.append(Use(k["rx_id"], k["bus"], "rx", f"keyboard '{k['name']}'"))
        if k["tx_enabled"] and k["tx_id"] is not None:
            out.append(Use(k["tx_id"], k["tx_bus"], "tx", f"keyboard '{k['name']}' export"))
    for u in s.uses:
        for n in range(u.count):
            out.append(Use(u.first + n, u.bus, u.direction,
                           f"built-in {u.device}: {u.setting.rsplit('/', 1)[-1]}{f' +{n}' if n else ''}"))
    return out


def bus_text(b: Optional[int]) -> str:
    return "bus not stored" if b is None else f"CAN {b + 1}"


def find_conflicts(s: Setup) -> List[Finding]:
    f: List[Finding] = []
    uses = all_uses(s)
    for i, a in enumerate(uses):
        for b in uses[i + 1:]:
            if a.can_id != b.can_id or not (a.bus is None or b.bus is None or a.bus == b.bus):
                continue
            if a.owner.split(":")[0] == b.owner.split(":")[0] and a.owner.startswith("built-in"):
                continue
            unsure = a.bus is None or b.bus is None
            where = f"0x{a.can_id:03X} ({a.can_id}) on {bus_text(b.bus if a.bus is None else a.bus)}"
            if a.direction == "tx" and b.direction == "tx":
                # Two senders on one ID [pdf: guide p48]
                f.append(Finding("error", f"{where}: sent by {a.owner} and by {b.owner}", "[pdf: guide p48]"))
            elif {a.direction, b.direction} == {"tx", "rx"}:
                # One ID both sent by the ECU and received from another device: two senders [pdf: guide p48]
                f.append(Finding("warn" if unsure else "error",
                                 f"{where}: {a.owner} ({a.direction}) and {b.owner} ({b.direction}): the ECU and "
                                 f"another device send one ID{' if both are on one bus' if unsure else ''}",
                                 "[pdf: guide p48]"))
            else:
                # Two receivers of one ID: whether both get the frame is not documented. A user frame on the
                # ID of a built-in receiver is what the GDI base maps ship (0x6F0-0x6F2) [maps: Camaro Gen6 LT1 LT4]
                builtin = a.owner.startswith("built-in") or b.owner.startswith("built-in")
                f.append(Finding("info" if builtin else "warn", f"{where}: received by {a.owner} and by {b.owner}"
                                 f"{' (if on one bus)' if unsure else ''}; whether both get it is not documented"
                                 f"{'; the shipped GDI base maps do the same' if builtin else ''}",
                                 "[maps: Camaro Gen6 LT1 LT4]" if builtin else "[def: struct eCanbusReceiveFrame]"))
    for u in uses:
        for lo, hi, who in RESERVED:
            if lo <= u.can_id <= hi and u.bus in (None, 0):
                # Reserved on CAN 1, not configurable [pdf: guide p51]
                f.append(Finding("error" if u.bus == 0 else "warn",
                                 f"0x{u.can_id:03X}: {u.owner} uses an ID reserved for the {who} on CAN 1"
                                 f"{' (error if the frame is on CAN 1)' if u.bus is None else ''}", "[pdf: guide p51]"))
    for t in s.tx:
        if t.can_id is not None and not any(lo <= t.can_id <= hi for lo, hi in TX_RECOMMENDED):
            # Recommended user transmit IDs 0x500-0x50F, 0x520-0x57F [pdf: guide p48]
            f.append(Finding("info", f"transmit frame '{t.name}' 0x{t.can_id:03X} is outside the recommended "
                             f"0x500-0x50F and 0x520-0x57F", "[pdf: guide p48]"))
    rx_ids = {r.can_id for r in s.rx if r.can_id is not None}
    if len(rx_ids) > RX_ID_LIMIT:
        # 20 CAN IDs for reception [pdf: guide p69]
        f.append(Finding("error", f"{len(rx_ids)} receive IDs; the limit is {RX_ID_LIMIT}", "[pdf: guide p69]"))
    for bus in (0, 1):
        rate = sum(t.freq or 0 for t in s.tx if t.bus == bus and not t.trigger)
        if rate > TX_RATE_LIMIT:
            # 500 transmit frames per second per bus [pdf: guide p48]
            f.append(Finding("error", f"CAN {bus + 1}: cyclic user transmit frames add up to {rate} frames/s; "
                             f"the limit is {TX_RATE_LIMIT}", "[pdf: guide p48]"))
    for u in uses:
        if u.owner.startswith("built-in"):
            continue
        for lo, hi, dev, cite in MODULE_DEFAULTS:
            if lo <= u.can_id <= hi:
                if u.direction == "tx":
                    # A device left at its default ID sends there too (shared-can-modules.md, Flaws)
                    f.append(Finding("warn", f"0x{u.can_id:03X}: {u.owner} sends on the default ID of {dev}; two "
                                     f"senders if that device is on {bus_text(u.bus)}", cite))
                else:
                    f.append(Finding("info", f"0x{u.can_id:03X}: {u.owner} receives on the default ID of {dev}",
                                     cite))
    for d in s.uses:
        it = s.defs.item(ed.strip_index(d.setting.split(" ")[0]))
        default = ed.integer(it.default) if it is not None else None
        if d.first > 0x0F and default is not None and default != d.first and int(str(d.first), 16) == default:
            # Base ID typed in decimal: raw 600 shows as 0x258 [maps: BMW S54B32]
            f.append(Finding("warn", f"{d.device}: {d.setting.rsplit('/', 1)[-1]} = 0x{d.first:03X} ({d.first}); the "
                             f"default is 0x{default:03X}: looks typed as decimal", "[maps: BMW S54B32]"))
    by_container: Dict[str, Dict[str, DeviceUse]] = {}
    for d in s.uses:
        by_container.setdefault(d.setting.rsplit("/", 1)[0], {})[d.setting.rsplit("/", 1)[-1]] = d
    for cont, ids in by_container.items():
        stream, inp = ids.get("dualHBridgeCanId"), ids.get("dualHBridgeCanInputId")
        if stream and inp and stream.first <= inp.first <= stream.first + 3:
            # A bridge stream frame whose ID equals its input ID is not sent [pdf: hbridge p15, p26]
            f.append(Finding("warn", f"{cont}: Dual H-Bridge CAN Input ID 0x{inp.first:03X} lies in the bridge stream "
                             f"0x{stream.first:03X}-0x{stream.first + 3:03X}; that stream frame is then not sent",
                             "[pdf: hbridge p15, p26]"))
    for k in s.keyboards:
        if k["bus"] == 0:
            # Ecumaster keypads default to 500 kbps, CAN 1 runs 1 Mbps [pdf: guide p52]
            f.append(Finding("info", f"keyboard '{k['name']}' on CAN 1 (1 Mbps): only for a keypad set to 1 Mbps",
                             "[pdf: guide p52]"))
    for d in s.devices:
        if d["container"] == "vehicle/canStream":
            if any(p.endswith("/canBus") and t.startswith("CAN 1") for _, p, t in d["settings"]):
                # CAN 1 cannot follow a vehicle bus at another speed [help: vehicle#canStream/canBus]
                f.append(Finding("warn", "vehicle CAN stream on CAN 1 (fixed 1 Mbps): works only on a 1 Mbps "
                                 "vehicle bus", "[help: vehicle#canStream/canBus]"))
            f.append(Finding("info", "vehicle CAN stream: the IDs of each vehicle type are not documented; not checked",
                             "[enum: eVehicleCANStreamType]"))
    order = {"error": 0, "warn": 1, "info": 2}
    unique = list({x.line(): x for x in f}.values())
    return sorted(unique, key=lambda x: order[x.severity])


# --------------------------------------------------------------------------- DBC


@dataclass
class DbcSignal:
    name: str
    start: int
    length: int
    little: bool
    signed: bool
    factor: float
    offset: float
    unit: str
    mux: str = ""               # "M" multiplexor, "m<n>" multiplexed by value n
    values: Dict[int, str] = field(default_factory=dict)


@dataclass
class DbcMessage:
    can_id: int
    extended: bool
    name: str
    dlc: int
    sender: str
    signals: List[DbcSignal] = field(default_factory=list)


BO = re.compile(r"^BO_\s+(\d+)\s+(\w+)\s*:\s*(\d+)\s+(\w+)")
SG = re.compile(r"^SG_\s+(\w+)\s*(M|m\d+M?)?\s*:\s*(\d+)\|(\d+)@([01])([+-])\s*\(\s*([^,]+),\s*([^)]+)\)\s*"
                r"\[[^\]]*\]\s*\"([^\"]*)\"")
VAL = re.compile(r"^VAL_\s+(\d+)\s+(\w+)\s+(.*);")


def read_dbc(path: str) -> List[DbcMessage]:
    p = Path(path)
    if p.suffix.lower() == ".canx":
        die(f"{p.name}: .canx is not supported. Its structure is not documented in the EMU PRO Software Guide or "
            f"the device manuals and no sample was available; export the stream as .dbc instead")
    try:
        raw = p.read_bytes()
    except OSError as error:
        die(f"{path}: {error.strerror or error}")
    if len(raw) > MAX_DBC:
        die(f"{path}: larger than {MAX_DBC // 2**20} MB")
    text = raw.decode("utf-8-sig", "replace") if raw.startswith(b"\xef\xbb\xbf") else raw.decode("cp1252", "replace")
    if not re.search(r"^\s*BO_ ", text, re.M):
        die(f"{path}: no BO_ message lines; not a DBC file")
    msgs: Dict[int, DbcMessage] = {}
    current: Optional[DbcMessage] = None
    for line in text.splitlines():
        s = line.strip()
        m = BO.match(s)
        if m:
            raw_id = int(m.group(1))
            current = DbcMessage(raw_id & 0x1FFFFFFF, bool(raw_id & 0x80000000), m.group(2), int(m.group(3)),
                                 m.group(4))
            msgs[raw_id] = current
            continue
        m = SG.match(s)
        if m and current is not None:
            mux = m.group(2) or ""
            try:
                current.signals.append(DbcSignal(m.group(1), int(m.group(3)), int(m.group(4)), m.group(5) == "1",
                                                 m.group(6) == "-", float(m.group(7)), float(m.group(8)),
                                                 m.group(9), "M" if mux == "M" else mux.rstrip("M")))
            except ValueError:
                die(f"{path}: cannot read signal line: {s[:80]}")
            continue
        if s and not s.startswith("SG_"):
            current = None
        m = VAL.match(s)
        if m and int(m.group(1)) in msgs:
            pairs = re.findall(r"(-?\d+)\s+\"([^\"]*)\"", m.group(3))
            for sig in msgs[int(m.group(1))].signals:
                if sig.name == m.group(2):
                    sig.values = {int(k): v for k, v in pairs}
    return sorted(msgs.values(), key=lambda x: x.can_id)


def dbc_raw(sig: DbcSignal, data: bytes) -> Optional[int]:
    padded = data + bytes(max(0, 8 - len(data)))
    total = len(padded) * 8
    if sig.little:
        if sig.start + sig.length > total:
            return None
        raw = int.from_bytes(padded, "little") >> sig.start & ((1 << sig.length) - 1)
    else:
        msb = (sig.start // 8) * 8 + (7 - sig.start % 8)      # counted from the first bit sent
        lsb = msb + sig.length - 1
        if lsb >= total:
            return None
        raw = int.from_bytes(padded, "big") >> (total - 1 - lsb) & ((1 << sig.length) - 1)
    return signed_of(raw, sig.length) if sig.signed else raw


def dbc_decode(msg: DbcMessage, data: bytes) -> List[dict]:
    mux_sig = next((s for s in msg.signals if s.mux == "M"), None)
    mux_val = dbc_raw(mux_sig, data) if mux_sig else None
    out = []
    for s in msg.signals:
        if s.mux.startswith("m") and (mux_val is None or int(s.mux[1:]) != mux_val):
            continue
        raw = dbc_raw(s, data)
        row = {"signal": s.name, "raw": raw, "unit": s.unit}
        if raw is None:
            row["note"] = "bits outside the data given"
        else:
            row["value"] = raw * s.factor + s.offset
            if raw in s.values:
                row["text"] = s.values[raw]
        out.append(row)
    return out


# --------------------------------------------------------------------------- output


def emit(args, data, lines: List[str]) -> None:
    if getattr(args, "json", False):
        print(json.dumps(ed.clean(data), indent=1, ensure_ascii=False))
    else:
        print("\n".join(lines))


def rx_lines(f: RxFrame) -> List[str]:
    lines = [f"  rx {f.index} '{f.name}': ID {hexid(f.can_id)}, {f.type_text}, timeout {fmt(f.timeout_s)} s, "
             f"bus not stored in the file, {len(f.channels)} channel(s)"]
    for c in f.channels:
        kind = "float" if c.is_float else "signed" if c.signed else "unsigned"
        width = {0: "8", 1: "16", 2: "32"}.get(c.fmt, str(c.fmt))
        rate = f"log {c.rate[0] or 'off'}/{c.rate[1] or 'off'} Hz" if any(c.rate) else "not logged"
        lines.append(f"     {c.name}: bytes {rx_bytes(c)}, bits {c.start}..{c.start + c.bits - 1} ({c.bits} bit, "
                     f"format {width}{', custom' if c.custom else ''}), {'little' if c.little else 'big'} endian, "
                     f"{kind}, x {fmt(c.factor)} + {fmt(c.offset)}{' ' + c.unit if c.unit else ''}, default "
                     f"{fmt(c.default)}, on timeout {'hold last value' if c.hold else 'set ' + fmt(c.timeout_value)}"
                     f"{f', mux 0x{c.mux:X}' if c.mux is not None else ''}; {rate}")
    return lines


def tx_lines(f: TxFrame) -> List[str]:
    mode = f"triggered by {f.trigger}" if f.trigger else f"{fmt(f.freq)} Hz"
    lines = [f"  tx {f.index} '{f.name}': ID {hexid(f.can_id)}, {f.bus_text}, DLC {fmt(f.dlc)}, {mode}, "
             f"{f.endian_text} endian"]
    pos: Optional[int] = 0  # None after a slot of undocumented size: tx_decode stops there too
    for i, s in enumerate(f.slots, 1):
        if not s.bits:
            span = "position not documented" if pos is not None else "position not known"
            pos = None
        elif pos is None:
            span = "position not known"
        else:
            span = f"bytes {pos}-{pos + s.bits // 8 - 1}"
            pos += s.bits // 8
        lines.append(f"     slot {i}: {span}, {s.fmt_text}, channel {s.channel or '(none)'}, x {fmt(s.multiplier)}")
    if any(not s.channel for s in f.slots):
        lines.append("     note: fewer channels than formats are stored; which slot an empty channel leaves is "
                     "not documented (listed in file order)")
    return lines


def cmd_project(args) -> int:
    s = load_setup(args.file, args)
    lines = [f"project: {s.label} (version {s.version}), definition project0_{s.defs.key}.xml", "buses:"]
    lines += [f"  {b}" for b in s.buses]
    lines.append("built-in CAN functions in use (found in the definition; settings the project hides are left out):")
    lines += ["  none"] if not s.devices else []
    for d in s.devices:
        lines.append(f"  {d['device']}")
        lines += [f"     {name.rsplit(' / ', 1)[-1]}: {text}   [{path}]" for name, path, text in d["settings"]]
    if s.uses:
        lines.append("ID ranges of those functions (rx: the ECU receives, tx: the ECU sends, ?: not documented):")
    for u in s.uses:
        span = f"0x{u.first:03X}" + (f"-0x{u.first + u.count - 1:03X}" if u.count > 1 else "")
        lines.append(f"  {span} {u.direction} {bus_text(u.bus)}: {u.device} {u.cite}{'; ' + u.note if u.note else ''}")
    lines.append(f"user receive frames: {len(s.rx)} (limit {RX_ID_LIMIT} IDs [pdf: guide p69])")
    for f in s.rx:
        lines += rx_lines(f)
    if s.rx:
        lines.append("  bytes and bits: read the way the base maps store them (inferred, see --help); "
                     "physical = raw x factor + offset [pdf: guide p46]")
    lines.append(f"user transmit frames: {len(s.tx)}")
    for f in s.tx:
        lines += tx_lines(f)
    lines.append(f"keyboards: {len(s.keyboards)}")
    for k in s.keyboards:
        lines.append(f"  {k['name']}: {k['type']}, receive ID {hexid(k['rx_id'])} on {bus_text(k['bus'])}, export "
                     f"{'on, ID ' + hexid(k['tx_id']) if k['tx_enabled'] else 'off'}")
    lines += [f"note: {n}" for n in s.notes]
    emit(args, {"project": s.label, "version": s.version, "buses": s.buses, "devices": s.devices,
                "device_ids": [asdict(u) for u in s.uses], "rx": [asdict(f) for f in s.rx],
                "tx": [asdict(f) for f in s.tx], "keyboards": s.keyboards, "notes": s.notes}, lines)
    return 0


RULES = ("rules: two senders on one ID [pdf: guide p48]; IDs reserved on CAN 1 [pdf: guide p51]; at most 20 receive "
         "IDs [pdf: guide p69]; 500 transmit frames/s per bus [pdf: guide p48]; recommended transmit IDs "
         "[pdf: guide p48]; default IDs of ECUMaster devices (shared-can-modules.md); built-in stream ranges (see "
         "project); IDs that look typed in decimal [maps: BMW S54B32]; Dual H-Bridge input inside its stream "
         "[pdf: hbridge p15, p26]")


def cmd_conflicts(args) -> int:
    s = load_setup(args.file, args)
    found = find_conflicts(s)
    lines = [f"project: {s.label} (version {s.version})",
             f"IDs in use: {len(all_uses(s))}; receive frames have no bus in the file, so they are checked against "
             f"both buses"]
    lines += [x.line() for x in found] or ["no conflicts found by the rules below"]
    lines.append(RULES)
    lines += [f"note: {n}" for n in s.notes]
    emit(args, {"project": s.label, "findings": [asdict(x) for x in found], "rules": RULES, "notes": s.notes}, lines)
    return 1 if any(x.severity == "error" for x in found) else 0


def cmd_decode(args) -> int:
    s = load_setup(args.file, args)
    cid = parse_id(args.id)
    data = parse_bytes(args.data)
    lines = [f"frame ID {hexid(cid)}, {len(data)} byte(s): {data.hex(' ').upper()}"]
    if not is_hex_id(args.id):
        lines.append(f"note: '{args.id}' read as decimal; write 0x{args.id} for hex")
    out: dict = {"id": cid, "data": data.hex(), "rx": [], "tx": [], "devices": []}
    hits = 0
    for f in [f for f in s.rx if f.can_id == cid]:
        hits += 1
        lines.append(f"receive frame {f.index} '{f.name}' (bit positions inferred, see --help):")
        chans = f.channels
        if f.compound and chans:
            mux = rx_raw(chans[0], data)
            lines.append(f"  compound frame: MUX from the first channel = {fmt(mux)} [pdf: guide p44]; the storage of "
                         f"sub-frames was not seen in any sample")
            chans = [chans[0]] + [c for c in chans[1:] if mux is not None and c.mux == int(mux)]
        for c in chans:
            raw = rx_raw(c, data)
            v = None if raw is None else raw * c.factor + c.offset
            unit = f" {c.unit}" if c.unit else ""
            lines.append(f"  {c.name}: raw {fmt(raw)} -> {fmt(v)}{unit} (bytes {rx_bytes(c)})")
            out["rx"].append({"frame": f.name, "channel": c.name, "raw": raw, "value": v, "unit": c.unit})
    for f in [f for f in s.tx if f.can_id == cid]:
        hits += 1
        lines.append(f"transmit frame {f.index} '{f.name}' ({f.endian_text} endian):")
        for row in tx_decode(f, data):
            extra = f" -> {fmt(row['value'])} (raw / multiplier)" if "value" in row else f" ({row.get('note', '')})"
            lines.append(f"  slot {row['slot']} {row.get('bytes', '')} {row['channel']}: "
                         f"raw {fmt(row.get('raw'))}{extra}")
            out["tx"].append({"frame": f.name, **row})
    for u in s.uses:
        if u.first <= cid < u.first + u.count:
            hits += 1
            lines.append(f"built-in: {u.device} frame +{cid - u.first} ({u.direction}) {u.cite}; layout: "
                         f"can.md and shared-can-modules.md")
            out["devices"].append(asdict(u))
    if not hits:
        lines.append("no frame of this project uses this ID")
    emit(args, out, lines)
    return 0


def cmd_dbc(args) -> int:
    msgs = read_dbc(args.file)
    out: dict = {"file": args.file, "messages": []}
    if args.decode:
        if len(args.decode) < 2:
            die("--decode needs an ID and data bytes")
        cid = parse_id(args.decode[0])
        data = parse_bytes(args.decode[1:])
        lines = [f"frame ID {hexid(cid)}, {len(data)} byte(s): {data.hex(' ').upper()}"]
        hits = [m for m in msgs if m.can_id == cid]
        if not hits:
            lines.append("no message with this ID in the DBC")
        for m in hits:
            rows = dbc_decode(m, data)
            lines.append(f"{m.name} (DLC {m.dlc}, sender {m.sender}):")
            for r in rows:
                lines.append(f"  {r['signal']}: raw {fmt(r['raw'])} -> {fmt(r.get('value'))} {r['unit']}"
                             f"{' ' + repr(r['text']) if 'text' in r else ''}"
                             f"{' (' + r['note'] + ')' if 'note' in r else ''}")
            out["messages"].append({"name": m.name, "id": m.can_id, "signals": rows})
        emit(args, out, lines)
        return 0
    lines = [f"{args.file}: {len(msgs)} message(s)"]
    for m in msgs:
        lines.append(f"  {hexid(m.can_id)}{' extended' if m.extended else ''} {m.name}: DLC {m.dlc}, sender {m.sender}")
        for sg in m.signals:
            lines.append(f"     {sg.name}{' [' + sg.mux + ']' if sg.mux else ''}: start {sg.start}, {sg.length} bit, "
                         f"{'Intel' if sg.little else 'Motorola'}, {'signed' if sg.signed else 'unsigned'}, "
                         f"x {fmt(sg.factor)} + {fmt(sg.offset)} {sg.unit}".rstrip())
        out["messages"].append(asdict(m))
    if args.project:
        s = load_setup(args.project, args)
        lines.append(f"IDs the project {s.label} already uses:")
        n = 0
        for m in msgs:
            for u in [u for u in all_uses(s) if u.can_id == m.can_id]:
                n += 1
                # Two senders on one ID [pdf: guide p48]
                lines.append(f"  0x{m.can_id:03X} {m.name}: {u.owner} ({u.direction}, {bus_text(u.bus)})"
                             f"{'; two senders if on one bus [pdf: guide p48]' if u.direction == 'tx' else ''}")
        lines += [] if n else ["  none"]
        out["project"] = s.label
    emit(args, out, lines)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="emupro_can.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    ed.add_client_arg(common)
    common.add_argument("--json", action="store_true", help="machine-readable output")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("project", parents=[common], help="buses, user frames, keyboards, built-in CAN functions",
                       epilog="example: emupro_can.py project car.emupro --client ~/EMU_PRO/app")
    s.add_argument("file")
    s.set_defaults(func=cmd_project)
    s = sub.add_parser("conflicts", parents=[common], help="IDs used twice, reserved IDs, limits; exit 1 on errors",
                       epilog="example: emupro_can.py conflicts car.emupro --client DIR")
    s.add_argument("file")
    s.set_defaults(func=cmd_conflicts)
    s = sub.add_parser("decode", parents=[common], help="decode one frame with the project's frames",
                       epilog="example: emupro_can.py decode car.emupro 0x640 0F A0 0B B8 00 00 13 88 --client DIR")
    s.add_argument("file")
    s.add_argument("id", help="CAN ID: 0x640 or 640h hex, else decimal")
    s.add_argument("data", nargs="+", help="data bytes in hex")
    s.set_defaults(func=cmd_decode)
    s = sub.add_parser("dbc", parents=[common], help="list a .dbc, decode a frame with it, compare with a project",
                       epilog="example: emupro_can.py dbc module.dbc --decode 0x664 05 1E 80 1A 03 E8 00 00")
    s.add_argument("file", help=".dbc file (.canx is not supported, see --help)")
    s.add_argument("--decode", nargs="+", metavar="ID_AND_BYTES", help="ID, then the data bytes")
    s.add_argument("--project", metavar="FILE", help="list the DBC IDs this project already uses (needs --client)")
    s.set_defaults(func=cmd_dbc)
    return ap


def main(argv=None) -> int:
    return ed.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())

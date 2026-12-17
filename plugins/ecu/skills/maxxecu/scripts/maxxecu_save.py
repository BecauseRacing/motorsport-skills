#!/usr/bin/env python3
"""Read and edit MaxxECU tune files (.MaxxECU-save). Library for the other scripts.

File layout, observed in the 172 base maps shipped with MTune 1.162.1:
  * XML that declares UTF-16 but is stored as plain single-byte text with CRLF.
  * <Fileinfo>: MTune version, ECU type and hardware revision, firmware, serial, edit time.
  * <ECUSettingsItem name="...">: one setting; a list (curve) is comma separated.
  * <DynamicTable>: axes X, Y and Z, then one <DynamicTableData> per Z value, each
    with Y rows of X values. Z is the "4D axis" in MTune. Row 0 is the first (normally lowest) Y value.
  * AxisDataSource is a real-time channel ID, the number in [brackets] in a log header.
  * <MiniScript> / user scripts: source text plus compiled bytecode.
  * A file may be partial and hold only some settings.

Edits replace text in place, so everything that is not changed stays byte-identical.
"""

from __future__ import annotations

import bisect
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

SUFFIX = ".maxxecu-save"
DECLARATION = re.compile(rb"^\s*<\?xml.*?\?>", re.DOTALL)
MAX_BYTES = 64 * 1024 * 1024  # a real tune is about 1 MB; refuse decompression bombs


class SaveError(ValueError):
    """The file is not a readable tune, or an edit is not possible."""


@dataclass
class Axis:
    source: int  # real-time channel ID
    values: list[float]


@dataclass
class Table:
    name: str
    x: Axis
    y: Axis
    z: Axis
    data: list[list[list[float]]]  # data[z][y][x], file order

    @property
    def shape(self) -> tuple[int, int, int]:
        return len(self.z.values), len(self.y.values), len(self.x.values)

    def lookup(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> float:
        """Linear interpolation; outside an axis the edge value is held [assumed]."""
        total = 0.0
        for zi, zw in weights(self.z.values, z):
            for yi, yw in weights(self.y.values, y):
                for xi, xw in weights(self.x.values, x):
                    total += zw * yw * xw * self.data[zi][yi][xi]
        return total


def weights(axis: list[float], value: float) -> list[tuple[int, float]]:
    if len(axis) == 1 or value <= axis[0]:
        return [(0, 1.0)]
    if value >= axis[-1]:
        return [(len(axis) - 1, 1.0)]
    low = bisect.bisect_right(axis, value) - 1
    part = (value - axis[low]) / (axis[low + 1] - axis[low])
    return [(low, 1.0 - part), (low + 1, part)] if part else [(low, 1.0)]


@dataclass
class Tune:
    path: str
    text: str  # latin-1 view of the bytes, so that it writes back unchanged
    info: dict[str, str]
    items: dict[str, str]
    tables: dict[str, Table]
    scripts: dict[str, str] = field(default_factory=dict)  # non-empty source text only
    encoding: str = "utf-8"  # how non-ASCII bytes in the file are read; see decode_body()

    def number(self, name: str, default: float | None = None) -> float | None:
        try:
            return float(self.items[name])
        except (KeyError, ValueError):
            return default

    def numbers(self, name: str) -> list[float]:
        """The values of a curve setting; empty when absent or not numeric."""
        try:
            return [float(v) for v in self.items.get(name, "").split(",") if v.strip()]
        except ValueError:
            return []

    def table(self, name: str) -> Table | None:
        """Find a table with or without the ' data' ending used in the file."""
        return self.tables.get(name) or self.tables.get(f"{name} data")


def _floats(text: str | None) -> list[float]:
    return [float(v) for v in re.split(r"[,\s]+", text or "") if v]


def parse(raw: bytes, path: str = "") -> Tune:
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):  # really UTF-16: not seen so far, but declared
        raw = raw.decode("utf-16").encode("latin-1", "xmlcharrefreplace")
    if len(raw) > MAX_BYTES:
        raise SaveError(f"{path}: larger than {MAX_BYTES} bytes, not a tune")
    body = DECLARATION.sub(b"", raw, count=1)
    if b"<!DOCTYPE" in body or b"<!ENTITY" in body:
        raise SaveError(f"{path}: contains a DTD, which a tune never does")
    text = raw.decode("latin-1")
    try:
        encoding, body_text = decode_body(body)
        root = ET.fromstring(body_text)
    except ET.ParseError as error:
        raise SaveError(f"{path}: not valid XML ({error})") from error
    if root.tag != "MaxxECUSettingsFile":
        raise SaveError(f"{path}: root element is <{root.tag}>, not <MaxxECUSettingsFile>")

    info = {e.tag: (e.text or "").strip() for e in root.iterfind("Fileinfo/*")}
    items, tables, scripts = {}, {}, {}
    for element in root:
        name = element.get("name", "")
        if element.tag == "ECUSettingsItem":
            items[name] = (element.text or "").strip()
        elif element.tag == "DynamicTable":
            tables[name] = parse_table(element, name, path)
        elif element.tag != "Fileinfo":
            source = element.findtext("ScriptText")
            source = (source if source is not None else "".join(element.itertext())).strip()
            if source:
                scripts[name or element.tag] = source
    return Tune(path, text, info, items, tables, scripts, encoding)


def decode_body(body: bytes) -> tuple[str, str]:
    """Return (encoding, text). The base maps are pure ASCII. A tune saved on a Windows PC
    may hold names typed by the user in the Windows code page (cp1252, e.g. 0xB0 for the
    degree sign), which is not valid UTF-8: decoding it as UTF-8 would garble those names."""
    try:
        return "utf-8", body.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return "cp1252", body.decode("cp1252")
        except UnicodeDecodeError:  # 0x81, 0x8D, 0x8F, 0x90, 0x9D are unassigned in cp1252
            return "latin-1", body.decode("latin-1")


def view_text(value: str, encoding: str) -> str:
    """A new value as it must appear in Tune.text (the latin-1 view of the file bytes)."""
    return value.encode(encoding).decode("latin-1")


def rev_limit(tune: Tune) -> tuple[str, float | None]:
    """The rev limit in force and where it is set: with `Revlimit Rpm Type` 2 [inferred] the
    table rules (its highest cell is returned) and `Revlimit RPM` is ignored."""
    if tune.items.get("Revlimit Rpm Type") == "2":
        table = tune.table("RevLimit Table")
        return "RevLimit Table", max(v for b in table.data for r in b for v in r) if table else None
    return "Revlimit RPM", tune.number("Revlimit RPM")


def parse_table(element: ET.Element, name: str, path: str) -> Table:
    axes = {"X": Axis(0, [0.0]), "Y": Axis(0, [0.0]), "Z": Axis(0, [0.0])}
    try:
        for axis in element.findall("DynamicTableAxis"):
            axes[axis.get("name", "")] = Axis(int(axis.get("AxisDataSource", "0")), _floats(axis.text) or [0.0])
        blocks = [_floats(block.text) for block in element.findall("DynamicTableData")]
    except ValueError as error:
        raise SaveError(f"{path}: table '{name}' holds a value that is not a number ({error})") from error
    nx, ny, nz = (len(axes[a].values) for a in "XYZ")
    if [len(block) for block in blocks] != [nx * ny] * nz:
        sizes = ", ".join(str(len(block)) for block in blocks) or "none"
        raise SaveError(f"{path}: table '{name}' needs {nz} blocks of {nx * ny} values, found: {sizes}")
    data = [[block[y * nx:(y + 1) * nx] for y in range(ny)] for block in blocks]
    return Table(name, axes["X"], axes["Y"], axes["Z"], data)


def load(path: str | Path) -> Tune:
    """Read a .MaxxECU-save, or the tune inside a .MaxxECU-Zip-log."""
    path = Path(path)
    try:
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as archive:
                names = [i for i in archive.infolist() if i.filename.lower().endswith(SUFFIX)]
                if len(names) != 1:
                    raise SaveError(f"{path}: the archive holds {len(names)} tunes, expected 1")
                if names[0].file_size > MAX_BYTES:
                    raise SaveError(f"{path}: {names[0].filename} is too large for a tune")
                return parse(archive.read(names[0]), f"{path}!{names[0].filename}")
        return parse(path.read_bytes(), str(path))
    except (OSError, zipfile.BadZipFile) as error:
        raise SaveError(f"{path}: {error}") from error


def number_text(value: float) -> str:
    """Write a number the way MTune does: 7 significant digits, 0.00001 as 1E-05."""
    value = float(value)
    if value == int(value) and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.7g}".replace("e", "E")


def _replace_once(text: str, pattern: str, new: str, what: str) -> str:
    # A name inside a script or note could look like an element: insist on exactly one match.
    found = list(re.finditer(pattern, text, re.DOTALL))
    if len(found) != 1:
        raise SaveError(f"{what}: found {len(found)} times in the file, expected 1")
    return text[: found[0].start(1)] + new + text[found[0].end(1):]


def set_item(text: str, name: str, value: str) -> str:
    """Return the file text with one setting replaced."""
    pattern = rf'<ECUSettingsItem name="{re.escape(escape(name))}">([^<]*)</ECUSettingsItem>'
    return _replace_once(text, pattern, escape(value, quote=False), f"setting '{name}'")


def set_table(text: str, table: Table) -> str:
    """Return the file text with the data and axis values of one table replaced.

    The size must stay the same: the file also stores ECU memory addresses, so
    adding rows or columns has to be done in MTune.
    """
    head = re.escape(escape(table.name))
    found = list(re.finditer(rf'<DynamicTable name="{head}".*?</DynamicTable>', text, re.DOTALL))
    if len(found) != 1:
        raise SaveError(f"table '{table.name}': found {len(found)} times in the file, expected 1")
    old = new = found[0].group(0)
    for label, axis in (("X", table.x), ("Y", table.y), ("Z", table.z)):
        pattern = rf'<DynamicTableAxis name="{label}"[^>]*>([^<]*)</DynamicTableAxis>'
        new = _splice(new, pattern, [[axis.values]], f"table '{table.name}' axis {label}")
    pattern = r"<DynamicTableData[^>]*>([^<]*)</DynamicTableData>"
    new = _splice(new, pattern, table.data, f"table '{table.name}' data")
    return text if new == old else text[: found[0].start()] + new + text[found[0].end():]


def _splice(text: str, pattern: str, blocks: list[list[list[float]]], what: str) -> str:
    """Replace each matched group by its block; leave it as it was if the values are equal."""
    found = list(re.finditer(pattern, text))
    if len(found) != len(blocks):
        raise SaveError(f"{what}: {len(found)} blocks in the file, {len(blocks)} given")
    for match, block in reversed(list(zip(found, blocks))):
        flat = [value for row in block for value in row]
        old = _floats(match.group(1))
        if len(old) != len(flat):
            raise SaveError(f"{what}: size changed from {len(old)} to {len(flat)}; resize it in MTune")
        if old != flat:
            newline = "\r\n" if "\r\n" in match.group(1) else "\n"
            rows = newline.join(",".join(number_text(v) for v in row) for row in block)
            text = text[: match.start(1)] + rows + text[match.end(1):]
    return text


def write(path: str | Path, text: str) -> None:
    """Write a new file; never overwrite."""
    with open(path, "xb") as handle:
        handle.write(text.encode("latin-1"))

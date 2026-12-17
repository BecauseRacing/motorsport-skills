#!/usr/bin/env python3
"""Read the definition files in the user's own MTune program folder. Library.

They are to a MaxxECU tune what the .ini is to a TunerStudio tune [mtune: ecuSettingsDefinitions.xml]:
  ecuSettingsDefinitions.xml      limits, scale, unit class, first version of every setting
  pdmSettingsDefinitions.xml      the same for a PDM
  helpDef.eng.xml                 the tooltip of a setting
  ecuRealtimeDataDefinitions.xml  ID, name, unit and value meaning of every log channel
  default.MaxxECU-save            a tune with all settings at their defaults (default2: GEN2)

They do not contain the option texts of the drop-down lists. Nothing is copied into
this skill: without the MTune folder the scripts fall back to maxxecu_names.json.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

MAX_BYTES = 64 * 1024 * 1024
UNITS = {"abspressure": "kPa abs", "relpressure": "kPa gauge", "pressureramp": "kPa/s", "temp": "C",
         "tempRel": "C difference", "speed": "km/h", "flow": "cc/min", "volumeL": "L",
         "distanceKM": "km", "distanceM": "m"}  # [assumed] metric base units of the unit classes


class DefsError(ValueError):
    """The folder is not a usable MTune program folder."""


@dataclass
class Setting:
    name: str
    kind: str  # uint8, int16, string, dynamicTable, ...
    minimum: float | None = None
    maximum: float | None = None
    scale: float | None = None  # resolution of one step
    unit: str = ""
    version: str = ""  # first firmware that has the setting
    length: int = 1
    gen2_only: bool = False
    help: str = ""
    raw: bool = False  # spec="noscalesave": the file holds the raw integer of the channel it compares with
    scale_link: str = ""  # scaleLink: the setting whose value sets this one's scale


@dataclass
class Channel:
    id: int
    name: str
    unit: str = ""
    group: str = ""
    minimum: float | None = None
    maximum: float | None = None
    scale: float | None = None
    bitfield: bool = False
    lookup: dict[int, str] = field(default_factory=dict)

    def decode(self, shown: float) -> str | None:
        """Meaning of a logged value, when the definitions give one.

        A lookup applies to the raw number, so the logged value is divided by the scale:
        lambda 0.001 is raw 1, 'Warmup'.
        """
        if not self.lookup:
            return None
        raw = round(shown / (self.scale or 1))
        if abs(raw * (self.scale or 1) - shown) > 1e-6:
            return None
        if self.bitfield and raw:
            names = [text for bit, text in self.lookup.items() if bit and raw & bit]
            rest = raw & ~sum(bit for bit in self.lookup if bit)
            return " + ".join(names + ([f"unknown bit {rest}"] if rest else []))
        return self.lookup.get(raw)


@dataclass
class Defs:
    folder: Path
    settings: dict[str, Setting]
    channels: dict[int, Channel]

    def setting(self, name: str) -> Setting | None:
        return self.settings.get(name) or self.settings.get(f"{name} data")


def _number(text: str | None) -> float | None:
    try:
        return float(text) if text else None
    except ValueError:
        return None


def read_xml(path: Path) -> ET.Element:
    """An MTune data file. They declare Windows-1252, but the injector files are UTF-8 with a BOM."""
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise DefsError(f"{path}: {error}") from error
    if len(raw) > MAX_BYTES or b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise DefsError(f"{path}: not an MTune data file")
    try:
        text = raw[3:].decode("utf-8", "replace") if raw.startswith(b"\xef\xbb\xbf") else raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    try:
        return ET.fromstring(re.sub(r"^\s*<\?xml.*?\?>", "", text, count=1, flags=re.DOTALL))
    except ET.ParseError as error:
        raise DefsError(f"{path}: not valid XML ({error})") from error


def _lookup(text: str) -> tuple[dict[int, str], bool]:
    pairs = re.findall(r"(-?\d+)\s*=\s*([^;]*)", text)
    return {int(k): v.strip() for k, v in pairs}, text.startswith("bitfields")


def load(folder: str | Path) -> Defs:
    folder = Path(folder)
    if not (folder / "ecuSettingsDefinitions.xml").is_file():
        raise DefsError(f"{folder}: no ecuSettingsDefinitions.xml here; give the MTune program folder")
    texts = {}
    if (folder / "helpDef.eng.xml").is_file():
        texts = {e.get("name", ""): " ".join("".join(e.itertext()).split())
                 for e in read_xml(folder / "helpDef.eng.xml").iter("HelpDef")}
    settings: dict[str, Setting] = {}
    for file in ("ecuSettingsDefinitions.xml", "pdmSettingsDefinitions.xml"):
        if not (folder / file).is_file():
            continue
        for e in read_xml(folder / file).iter("ECUSetting"):
            name = e.get("name", "")
            settings.setdefault(name, Setting(
                name, e.get("type", ""), _number(e.get("minValue")), _number(e.get("maxValue")),
                _number(e.get("scale")), UNITS.get(e.get("unitClass", ""), e.get("unitClass", "")),
                e.get("version", ""), int(_number(e.get("length")) or 1), e.get("gen") == "2",
                texts.get(name, ""), "noscalesave" in e.get("spec", ""), e.get("scaleLink", "")))
    channels: dict[int, Channel] = {}
    if (folder / "ecuRealtimeDataDefinitions.xml").is_file():
        root = read_xml(folder / "ecuRealtimeDataDefinitions.xml")
        groups = {e.get("groupID"): e.get("name", "") for e in root.iter("ECURealtimeGroupDesc")}
        owner = {id(item): groups.get(g.get("groupID"), "") for g in root.iter("ECURealtimeGroup") for item in g}
        for e in root.iter("ECURealtimeDataItem"):
            number = _number(e.get("index"))
            if number is None:
                continue
            lookup, bitfield = _lookup(e.get("lookup", ""))
            unit = e.get("unit") or UNITS.get(e.get("unitClass", ""), e.get("unitClass", ""))
            channels.setdefault(int(number), Channel(
                int(number), e.get("name", ""), unit, owner.get(id(e), ""), _number(e.get("minValue")),
                _number(e.get("maxValue")), _number(e.get("scale")), bitfield, lookup))
    return Defs(folder, settings, channels)

#!/usr/bin/env python3
"""Read the EMU PRO client's definition files and EMU PRO project files. Library.

The client folder (--client DIR: the folder that holds Xml/PRO, or Xml/PRO itself) has, per
firmware version, the files that are to a project what a TunerStudio .ini is to a tune:
  Xml/PRO/Project/project0_<key>.xml   every setting, table and channel: id, name, type, unit,
                                       divider, min, max, default, axes, drop-down lists (<paramlist>)
  Xml/PRO/Log/log0_<key>.xml           log frame and more drop-down lists (states, error flags)
  Resources/Help/Content/<family>/     the built-in help, one file per top scope, items by id path
<key> is "216" for project version "0.216" and "261_05" for "0.261.5". Nothing is copied into
the skill: option texts, names and scaling are read at run time.

Public API (other scripts import this module)
  DefsError, ProjectError                 raised with a one-line message on bad input
  find_client(path) -> Path               normalise --client (client folder, Xml or Xml/PRO)
  client_from_args(value) -> Path | None  --client value, else $EMUPRO_CLIENT, else None
  definition_keys(client) -> list[str]    available keys, oldest first ("090" ... "261_05")
  version_key(version) -> str             "0.216" -> "216", "0.261.5" -> "261_05"
  pick_key(client, version) -> (key, note)   exact file, else the nearest older one and a note
  load(client, version) -> Defs           version: a project version ("0.261.5") or a key
  Defs.item(path) -> Item | None          id path such as "fuel/lambdaTarget/base"; array
                                          elements as "resources/analogInputs[3]/pullupdn" (1-based)
  Defs.find(pattern) -> list[Item]        exact id path (any kind, channels with numbers included),
                                          else glob or substring on the id path or the display path
  Defs.paramlist(name) -> Paramlist | None   drop-down list from the Project or the Log definition
  Defs.channel(path) -> Item | None       a channel (axis input, log channel) by id path
  Defs.help(path) -> HelpItem | None      built-in help of an id path; HelpItem.text(defs) renders it
  Defs.enum_help(name) -> dict            per-option help text of a drop-down, by value
  Defs.display(path) -> str               display path with array numbers ("... / Analog 3 / ...")
  Defs.struct_field(struct, id, path)     a <struct> field as an Item (user elements)
  Defs.resource_slot(kind, value)         ("resources/analogInputs[3]", Item) for an input/output value
  Defs.control_rules                      visibility rules (<control>), see inactive_paths()
  inactive_paths(defs, values) -> dict    paths hidden by <control> rules for given raw values
  Item.display(raw) / Item.raw_value(shown) / Item.text(raw)   raw <-> displayed value
  open_project(path, select=None) -> Project   .emupro, .emupropart, .emupro-basemap, plain XML
  parse_project(xml_bytes, label) -> (root, entries, channels, encrypted paths)
  basemap_projects(zipfile) -> list[str]  .emupro members of a base map
  Item.default_cells                      a table's default cell data (<v data> of the definition, raw)
  Project.entries (id path -> Entry), Project.channels (log rates), Project.header
  split_selector(arg) -> (path, select)   "FILE#LT4" selects a project inside a base map
  strip_index(path) -> str                "a/b[2]/c" -> "a/b/c"
  parse_quota("5K768") -> 5888            quota values in the definition header
  defs_for(client, project) -> (Defs, notes)   the definition of a project's version; the newest
                                          when the project has no version attribute
Shared by the command-line scripts
  ToolError, die(msg)                     bad input: run_main prints one line and returns 2
  run_main(build_parser, argv)            stdout set-up, exit codes 0/1/2 and 3 (internal error)
  add_client_arg(parser), client_of(args, needed="")   --client DIR / EMUPRO_CLIENT
  open_selected("FILE#TEXT", client=None) open_project with the #TEXT selector split off; with a
                                          client, FILE may be a shipped base map name or part of it
  resolve_file_arg(arg, client) -> str    that lookup alone: 'PATH[#TEXT]' or ProjectError
  Project.resolved                        'NAME resolved to PATH' when open_selected looked FILE up, else ''
  int_type_range(type) -> (lo, hi) | None the range of an integer type (u8, s16, s32a2 ...)
  project_values(project) -> dict         raw integers of variables and array elements, for inactive_paths
  setting_active(defs, p, path, hidden)   not hidden by a rule nor under a switch that is off
  can_device_groups(p, defs, hidden)      built-in CAN functions in use (emupro_can.py, check)
  basemap_files(folder)                   the .emupro-basemap files of a folder
  clean(obj, digits=None)                 JSON-safe copy: NaN/inf -> null, floats rounded

Facts this reader relies on (checked on the 7 base maps shipped with client 261.5):
  * A project is XML with <scopes><scope id>. A nested <scope> of the definition is written as a
    <variable id type="e..."> container; <channel> and <group> of the definition add no level,
    nor does a <variable> nested in a <variable>; a <variable> whose type is a <struct> does.
  * Values are raw integers. Displayed value = raw * multiplier / divider + offset (attributes
    of the definition element, multiplier 1, divider 1 and offset 0 when absent). min, max and
    default in the definition are raw too.
  * An enum variable carries its <paramlist> name in its own type attribute.
  * <arrayVariable> holds <item value>, or <item> with the fields of a struct.
  * <table> holds <x>/<y>/<z size signed channel data> and <v data>; X runs fastest, so <v> is
    row after row, row 0 = first Y value; layers by Z [inferred: 2D tables of the base maps].
  * Axis values are raw values of the axis channel, scaled by that channel's divider.
  * Elements whose tag starts with "u" (uvariable, uarrayVariable, utable, uchannel) are user
    elements (CAN frames, logic blocks, timers) defined by <struct>s of the same name.
  * <encrypted data> replaces the fields of an injector preset; it cannot be read.
Unknown tags (the definition has a misspelt <cotrnol>) are ignored.
"""

from __future__ import annotations

import dataclasses
import fnmatch
import html
import io
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, NoReturn, Optional, Tuple

MAX_BYTES = 64 * 1024 * 1024
NUMERIC = re.compile(r"^[us](8|12|16|32)(a\d+)?$")
INDEX = re.compile(r"\[(\d+)\]")


class DefsError(ValueError):
    """The client folder or a definition file is not usable."""


class ProjectError(ValueError):
    """A project file cannot be read."""


class ToolError(Exception):
    """Bad command-line input; run_main() prints it as one line and returns 2."""


def die(msg: str) -> NoReturn:
    raise ToolError(msg)


# --------------------------------------------------------------------------- small helpers


def parse_quota(text: str) -> Optional[int]:
    """'5K768' -> 5*1024+768. The definition header writes sizes this way."""
    m = re.fullmatch(r"\s*(\d+)\s*(?:K\s*(\d*))?\s*", text or "")
    if not m:
        return None
    return int(m.group(1)) * 1024 + int(m.group(2) or 0) if "K" in text.upper() else int(m.group(1))


def number(text) -> Optional[float]:
    try:
        v = float(text)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def integer(text) -> Optional[int]:
    v = number(text)
    return int(v) if v is not None and v == int(v) else None


def int_tokens(text: str, where: str, error: type = ProjectError) -> List[int]:
    """Whitespace-separated integers of a data attribute; any other token is an error naming it."""
    out = []
    for token in (text or "").split():
        try:
            out.append(int(token))
        except ValueError:
            raise error(f"{where}: '{token}' is not an integer") from None
    return out


def children(e: Optional[ET.Element]) -> List[ET.Element]:
    return list(e) if e is not None else []


def strip_index(path: str) -> str:
    return INDEX.sub("", path)



def split_selector(arg: str) -> Tuple[str, Optional[str]]:
    """'map.emupro-basemap#LT4' -> (file, 'LT4') unless the whole string names a file."""
    if "#" in arg and not Path(arg).exists():
        path, _, select = arg.rpartition("#")
        return path, select or None
    return arg, None


def fmt_number(v: float, decimals: Optional[int] = None) -> str:
    if decimals is not None:
        text = f"{v:.{max(decimals, 0)}f}"
    else:
        text = f"{v:.6f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") or re.fullmatch(r"-0\.?0*", text) else text


def read_xml(source, label: str = "") -> ET.Element:
    """Parse vendor XML: BOM, a tab inside the XML declaration, no DTDs. A stray '&' or '<' in
    attribute text is escaped and parsing retried once, so a file that is not quite well
    formed still loads."""
    if isinstance(source, (str, Path)):
        label = label or str(source)
        try:
            raw = Path(source).read_bytes()
        except OSError as error:
            raise DefsError(f"{label}: {error.strerror or error}") from error
    else:
        raw = bytes(source)
    if len(raw) > MAX_BYTES:
        raise DefsError(f"{label}: larger than {MAX_BYTES // 2**20} MB")
    if b"<!DOCTYPE" in raw[:4096] or b"<!ENTITY" in raw:
        raise DefsError(f"{label}: DTDs are not accepted")
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    text = re.sub(r"^\s*<\?xml.*?\?>", "", text, count=1, flags=re.DOTALL)
    try:
        return ET.fromstring(text)
    except ET.ParseError as first:
        repaired = re.sub(r"&(?!(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]\w*);)", "&amp;", text)
        repaired = re.sub(r'="([^"]*)"', lambda m: '="' + m.group(1).replace("<", "&lt;") + '"', repaired)
        try:
            return ET.fromstring(repaired)
        except ET.ParseError:
            raise DefsError(f"{label}: not well-formed XML ({first})") from first


# --------------------------------------------------------------------------- definitions


@dataclass
class Option:
    value: int
    name: str
    id: str = ""
    hardware: str = ""      # "PRO16": only on that variant
    experimental: bool = False
    status: str = ""        # "removed" (<removed-item>), "no-item" (<no-item>), "" = offered

    def label(self) -> str:
        notes = [n for n in (self.status, f"{self.hardware} only" if self.hardware else "",
                             "experimental" if self.experimental else "") if n]
        return self.name + (f" ({', '.join(notes)})" if notes else "")


@dataclass
class Paramlist:
    name: str
    options: Dict[int, Option]
    bitfield: bool = False
    resource_type: str = ""  # "input" / "output" for lists of pins and resources
    source: str = "Project"  # "Project" or "Log" definition
    base: List[str] = field(default_factory=list)

    def get(self, value: int) -> Optional[Option]:
        return self.options.get(value)

    def bits(self, value: int) -> Tuple[List[Tuple[int, Option]], int]:
        """Bit field: the (bit, option) pairs set in value, and the set bits no option names."""
        named = [(bit, o) for bit, o in sorted(self.options.items()) if bit >= 0 and value >> bit & 1]
        return named, value & ~sum(1 << b for b in self.options if b >= 0)

    def text(self, value: int) -> Optional[str]:
        if self.bitfield:
            if value == 0:
                return "none set"
            named, rest = self.bits(value)
            return " + ".join([o.name for _, o in named] + ([f"unknown bits 0x{rest:x}"] if rest else []))
        o = self.options.get(value)
        return o.label() if o else None

    def by_symbol(self, symbol: str) -> Optional[int]:
        """Option of a symbol used in <control> rules: the item's id, else its name in capitals
        with each run of other characters as '_' ('Two-way/Off' -> TWO_WAY_OFF) [inferred: this gives
        every symbol the 261.5 rules use]."""
        for value, o in self.options.items():
            if o.id == symbol:
                return value
        for value, o in self.options.items():
            if re.sub(r"[^A-Za-z0-9]+", "_", o.name.strip()).upper() == symbol:
                return value
        return None

    def offered(self, variant: str = "") -> List[Option]:
        return [o for o in self.options.values()
                if not o.status and not (o.hardware and variant and o.hardware != f"PRO{variant}")]


@dataclass
class Item:
    path: str                 # id path without indices
    kind: str                 # scope, struct, variable, table, channel
    name: str
    names: Tuple[str, ...]    # display path: names of scopes, groups, channels, variables above
    type: str = ""
    unit: str = ""
    divider: float = 1.0
    multiplier: float = 1.0
    offset: float = 0.0
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    default: str = ""
    count: int = 0            # > 0: an array (variable count=, channel $)
    count_limit: str = ""     # countLimitId: the setting that limits how many elements are used
    bins: Dict[str, str] = field(default_factory=dict)        # x/y/z -> channel id path
    default_axes: Dict[str, List[int]] = field(default_factory=dict)
    default_cells: List[int] = field(default_factory=list)   # table <v data> of the definition (raw)
    precision: Optional[int] = None
    allowed: str = ""         # "0..7" / "0..5,7": the options allowed here
    help_path: str = ""       # id inside Resources/Help/Content/<family>/<scope>.xml, with the scope
    hidden: bool = False
    transient: bool = False
    struct: str = ""          # struct type when kind == "struct"
    own_channel: Optional["Item"] = None   # the struct's channel id="^"
    item_overrides: Dict[int, Dict[str, dict]] = field(default_factory=dict)
    attrs: Dict[str, str] = field(default_factory=dict)

    @property
    def display_path(self) -> str:
        return " / ".join(self.names)

    @property
    def scope(self) -> str:
        return self.path.split("/", 1)[0]

    def decimals(self) -> Optional[int]:
        if self.precision is not None:
            return self.precision
        step = self.multiplier / self.divider
        if step >= 1 and step == int(step):
            return 0
        return max(0, min(6, -math.floor(math.log10(step) + 1e-9))) if step > 0 else None

    def display(self, raw: float) -> float:
        return raw * self.multiplier / self.divider + self.offset

    def raw_value(self, shown: float) -> Tuple[int, float]:
        """(raw integer, displayed value it gives). The caller decides about rounding."""
        exact = (shown - self.offset) * self.divider / self.multiplier
        raw = int(round(exact))
        return raw, self.display(raw)

    def raw_for(self, shown: float) -> Optional[int]:
        """Raw integer of a displayed value: an exact multiple of the step, or the value as the
        scripts print the nearest raw (0.100 V for raw 82 / 819). None when it is neither."""
        raw, back = self.raw_value(shown)
        if abs(back - shown) <= abs(self.multiplier / self.divider) * 1e-6 + 1e-9:
            return raw
        d = self.decimals()
        if d is not None and abs(float(fmt_number(back, d)) - shown) <= 1e-9 * max(1.0, abs(shown)):
            return raw
        return None

    def exact_text(self, raw: int) -> str:
        """Displayed value of a raw integer with enough digits that raw_for() gives it back."""
        for digits in range(max(self.decimals() or 0, 0), 10):
            text = fmt_number(self.display(raw), digits)
            if self.raw_for(float(text)) == raw:
                return text
        return fmt_number(self.display(raw))

    def scaled(self) -> bool:
        return self.divider != 1 or self.multiplier != 1 or self.offset != 0

    def range_text(self) -> str:
        parts = []
        for label, v in (("min", self.minimum), ("max", self.maximum)):
            if v is not None:
                parts.append(f"{label} {fmt_number(self.display(v), self.decimals())}")
        return ", ".join(parts)


@dataclass
class HelpItem:
    scope: str
    id: str
    name: str
    body: str
    header: str
    defaults: List[Tuple[str, str, str]]   # (kind, type, text): ChannelEnum/VariableEnum/AxesDescription
    links: Dict[str, str]

    def marker(self) -> str:
        return f"{self.scope}#{self.id}"


@dataclass
class ControlRule:
    container: str            # def path of the container the rule sits in
    condition: str
    show: List[str]           # ids listed without '!': used only while the condition holds
    hide: List[str]           # ids listed with '!': unused while the condition holds
    children: List["ControlRule"] = field(default_factory=list)


class Defs:
    """One firmware version's definitions, plus help, from a client folder."""

    def __init__(self, client: Path, key: str, note: str = ""):
        self.client = client
        self.key = key
        self.notes: List[str] = [note] if note else []
        self.project_file = client / "Xml/PRO/Project" / f"project0_{key}.xml"
        self.log_file = client / "Xml/PRO/Log" / f"log0_{key}.xml"
        root = read_xml(self.project_file)
        if root.tag != "project" or root.find("configuration") is None:
            raise DefsError(f"{self.project_file}: not an EMU PRO project definition")
        self.family = (root.find("family").get("value", "") if root.find("family") is not None else "")
        self.help_family = (root.find("help").get("value", "") if root.find("help") is not None else self.family)
        self.quotas = {q.tag: q.get("value", "") for q in children(root.find("quotas"))}
        self.structs = {s.get("name", ""): s for s in children(root.find("structures")) if s.tag == "struct"}
        self.paramlists: Dict[str, Paramlist] = {}
        self._read_paramlists(root.find("paramlists"), "Project")
        if self.log_file.is_file():
            log = read_xml(self.log_file)
            for lists in log.iter("paramlists"):
                self._read_paramlists(lists, "Log")
        self.items: Dict[str, Item] = {}
        self.groups: Dict[str, List[str]] = {}       # "container/groupId" -> member paths
        # channels with '$' in the id ("retardCylinder$", "injChip$State"): container -> [(regex, path)]
        self.numbered_channels: Dict[str, List[Tuple[re.Pattern, str]]] = {}
        self.control_rules: List[ControlRule] = []
        self.resources: List[Tuple[str, int, int, str]] = []  # (kind, first value, count, array path)
        self._walk(root.find("configuration"), "", (), "", {})
        self._by_name: Optional[Dict[str, List[Item]]] = None
        self._help: Optional[Dict[Tuple[str, str], HelpItem]] = None
        self._enum_help: Dict[str, Dict[int, Tuple[str, str]]] = {}
        self.help_dir = self._help_dir()

    # ----------------------------------------------------------------- paramlists

    def _read_paramlists(self, lists: Optional[ET.Element], source: str) -> None:
        if lists is None:
            return
        raw: Dict[str, ET.Element] = {p.get("name", ""): p for p in lists if p.tag == "paramlist"}
        for name, p in raw.items():
            if name in self.paramlists and source == "Log":
                continue
            options: Dict[int, Option] = {}
            for child in p:
                if child.tag == "clear":
                    options.clear()
                    continue
                if child.tag not in ("item", "removed-item", "no-item"):
                    continue
                value = integer(child.get("value"))
                if value is None and re.fullmatch(r"0[xX][0-9a-fA-F]+", child.get("value", "").strip()):
                    value = int(child.get("value", "").strip(), 16)  # eCanbusTransmitChannelFormat: "0x0F"
                if value is None:  # value="default": the text for any other value
                    continue
                status = {"removed-item": "removed", "no-item": "no-item"}.get(child.tag, "")
                options[value] = Option(value, child.get("name", "").strip(), child.get("id", ""),
                                        child.get("hardware", ""), child.get("experimental") == "1", status)
            bases = [b.strip() for b in p.get("base", "").split(",") if b.strip()]
            self.paramlists[name] = Paramlist(name, options, p.get("bitfield") == "1",
                                              p.get("resourceType", ""), source, bases)

    def paramlist(self, name: str) -> Optional[Paramlist]:
        """The list with the options of its base lists merged in (base first, own items last)."""
        p = self.paramlists.get(name)
        if p is None or not p.base:
            return p
        merged: Dict[int, Option] = {}
        for b in p.base:
            bp = self.paramlist(b) if b != name else None
            if bp:
                merged.update(bp.options)
        merged.update(p.options)
        return Paramlist(p.name, merged, p.bitfield, p.resource_type, p.source, [])

    def resource_type(self, type_name: str) -> str:
        p = self.paramlists.get(type_name)
        return p.resource_type if p else ""

    # ----------------------------------------------------------------- definition tree

    def _item(self, e: ET.Element, kind: str, path: str, names: Tuple[str, ...], help_path: str,
              override: Optional[dict] = None) -> Item:
        a = dict(e.attrib)
        if override:
            a.update(override)
        name = a.get("name", "") or a.get("id", "")
        it = Item(path=path, kind=kind, name=name, names=names + ((name,) if name else ()),
                  type=a.get("type", ""), unit=a.get("unit", ""),
                  divider=number(a.get("divider")) or 1.0, multiplier=number(a.get("multiplier")) or 1.0,
                  offset=number(a.get("offset")) or 0.0, minimum=number(a.get("min")),
                  maximum=number(a.get("max")), default=a.get("default", ""),
                  count=int(number(a.get("count")) or 0), count_limit=a.get("countLimitId", ""),
                  precision=integer(a.get("precision")), allowed=a.get("allowed", ""),
                  help_path=help_path, hidden=a.get("hidden") == "1", transient=a.get("transient") == "1",
                  attrs=a)
        for axis in ("x", "y", "z"):
            if a.get(f"{axis}Bins"):
                it.bins[axis] = a[f"{axis}Bins"]
            sub = e.find(axis)
            if sub is not None and sub.get("data"):
                it.default_axes[axis] = int_tokens(sub.get("data", ""), f"{self.project_file.name}: {path} <{axis} data>",
                                                   DefsError)
        v = e.find("v")
        if kind == "table" and v is not None and v.get("data", "").strip():
            it.default_cells = int_tokens(v.get("data", ""), f"{self.project_file.name}: {path} <v data>", DefsError)
        return it

    def _overrides(self, e: ET.Element) -> Tuple[Dict[str, dict], Dict[int, Dict[str, dict]]]:
        flat: Dict[str, dict] = {}
        per_item: Dict[int, Dict[str, dict]] = {}
        index = 0
        for c in e:
            if c.tag.startswith("override-") and c.tag != "override-item":
                attrs = {k: v for k, v in c.attrib.items() if k != "id"}
                flat.setdefault(c.get("id", ""), {}).update(attrs)
            elif c.tag == "override-item":
                index += 1
                for o in c:
                    if o.tag.startswith("override-"):
                        per_item.setdefault(index, {}).setdefault(o.get("id", ""), {}).update(
                            {k: v for k, v in o.attrib.items() if k != "id"})
        return flat, per_item

    def struct_children(self, type_name: str, seen: Tuple[str, ...] = ()) -> List[ET.Element]:
        s = self.structs.get(type_name)
        if s is None or type_name in seen:
            return []
        out: List[ET.Element] = []
        for b in [b.strip() for b in s.get("base", "").split(",") if b.strip()]:
            out += self.struct_children(b, seen + (type_name,))
        return out + list(s)

    def _walk(self, e: ET.Element, path: str, names: Tuple[str, ...], hpath: str,
              overrides: Dict[str, dict], children: Optional[List[ET.Element]] = None) -> None:
        def join(base: str, part: str) -> str:
            return f"{base}/{part}" if base else part

        for c in (children if children is not None else list(e)):
            tag, cid = c.tag, c.get("id", "")
            ov = overrides.get(cid) if cid else None
            if tag == "scope":
                p = join(path, cid)
                it = self._item(c, "scope", p, names, join(hpath, cid))
                self.items[p] = it
                self._walk(c, p, it.names, it.help_path, {})
            elif tag == "variable":
                type_name = (ov or {}).get("type") or c.get("type", "")
                count = "0" if c.get("count") else ""
                if type_name in self.structs:
                    p = join(path, cid)
                    it = self._item(c, "struct", p, names, join(hpath, cid + count), ov)
                    it.struct = type_name
                    flat, per_item = self._overrides(c)
                    it.item_overrides = per_item
                    self.items[p] = it
                    self._walk(c, p, it.names, it.help_path, flat, self.struct_children(type_name))
                    own = [x for x in c if not x.tag.startswith("override")]
                    if own:
                        self._walk(c, p, it.names, it.help_path, flat, own)
                    channel = self.items.pop(p + "/^", None)
                    if channel:
                        if "^" in flat:
                            channel = self._item_with(channel, flat["^"])
                        it.own_channel = channel
                else:
                    if cid:
                        p = join(path, cid)
                        it = self._item(c, "variable", p, names, join(hpath, cid + count), ov)
                        self.items.setdefault(p, it)
                    sub = [x for x in c if not x.tag.startswith("override")]
                    if sub:
                        self._walk(c, path, names + ((c.get("name", ""),) if c.get("name") else ()),
                                   join(hpath, cid) if cid else hpath, overrides, sub)
            elif tag == "channel":
                if cid:
                    plain = cid.replace("$", "")
                    p = join(path, plain) if cid != "^" else join(path, "^")
                    it = self._item(c, "channel", p, names, join(hpath, cid.replace("$", "0")), ov)
                    self.items.setdefault(p, it)
                    if "$" in cid:  # the project and the log write the number in place of '$'
                        before, _, after = cid.partition("$")
                        rx = re.compile(re.escape(before) + r"(\d+)" + re.escape(after.replace("$", "")))
                        self.numbered_channels.setdefault(path, []).append((rx, p))
                    self._walk(c, path, it.names if c.get("name") else names, hpath, overrides)
                else:
                    self._walk(c, path, names, hpath, overrides)
            elif tag == "group":
                gnames = names + ((c.get("name", ""),) if c.get("name") else ())
                before = set(self.items)
                self._walk(c, path, gnames, hpath, overrides)
                if c.get("resourceType"):
                    var = next((x for x in c if x.tag == "variable" and x.get("count")), None)
                    if var is not None:
                        self.resources.append((c.get("resourceType", ""), int(number(c.get("resourceIndex")) or 0),
                                               int(number(var.get("count")) or 0), join(path, var.get("id", ""))))
                if cid:
                    self.groups[join(path, cid)] = [p for p in self.items if p not in before]
            elif tag == "table":
                p = join(path, cid)
                self.items.setdefault(p, self._item(c, "table", p, names, join(hpath, cid), ov))
            elif tag == "control":
                rule = self._control(c, path)
                if rule:
                    self.control_rules.append(rule)
            # other tags (override-*, x, v, master, cotrnol, ...) carry no settings

    def _item_with(self, it: Item, attrs: dict) -> Item:
        e = ET.Element("x", {**it.attrs, **attrs})
        new = self._item(e, it.kind, it.path, it.names[:-1] if it.name else it.names, it.help_path)
        new.bins, new.default_axes, new.default_cells = it.bins, it.default_axes, it.default_cells
        return new

    def _control(self, e: ET.Element, container: str) -> Optional[ControlRule]:
        text = " ".join((e.text or "").split())
        tails = " ".join(" ".join((c.tail or "").split()) for c in e)
        if ":" not in text:
            return None
        condition, _, listed = text.partition(":")
        words = (listed + " " + tails).split()
        rule = ControlRule(container, condition.strip(), [w for w in words if not w.startswith("!")],
                           [w[1:] for w in words if w.startswith("!")])
        rule.children = [r for r in (self._control(c, container) for c in e if c.tag == "control") if r]
        return rule

    # ----------------------------------------------------------------- lookups

    def instance(self, path: str) -> Tuple[str, List[Tuple[str, int]]]:
        """'a/b[2]/c' -> ('a/b/c', [('a/b', 2)])."""
        indices: List[Tuple[str, int]] = []
        plain_parts: List[str] = []
        for part in path.strip("/").split("/"):
            m = re.fullmatch(r"(.*?)\[(\d+)\]", part)
            if m:
                plain_parts.append(m.group(1))
                indices.append(("/".join(plain_parts), int(m.group(2))))
            else:
                plain_parts.append(part)
        return "/".join(plain_parts), indices

    def in_range(self, array_path: str, index: int) -> bool:
        """An element number (1-based) fits the count of the array at array_path; True for
        paths the definition does not hold as an array (user elements, nested struct arrays)."""
        arr = self.items.get(array_path)
        return arr is None or not arr.count or 1 <= index <= arr.count

    def item(self, path: str) -> Optional[Item]:
        """Definition of an id path; array indices ([n], 1-based) select <override-item>s.
        None when an index is beyond the array's count."""
        plain, indices = self.instance(path)
        it = self.items.get(plain)
        if it is None or not all(self.in_range(a, n) for a, n in indices):
            return None
        for array_path, index in indices:
            arr = self.items.get(array_path)
            if arr is not None and arr.item_overrides.get(index):
                rest = plain[len(array_path) + 1:]
                attrs = arr.item_overrides[index].get(rest.split("/")[-1]) if rest else None
                if attrs:
                    it = self._item_with(it, attrs)
        return it

    def item_by_id(self, path: str) -> Optional[Item]:
        """Fallback for a project path the definition files elsewhere: the only item with the
        same last id under the same top scope (some projects keep settings of an older layout)."""
        plain = strip_index(path)
        found = self.item(path)
        if found:
            return found
        scope, last = plain.split("/", 1)[0], plain.rsplit("/", 1)[-1]
        parent = plain.rsplit("/", 1)[0]
        hits = [it for p, it in self.items.items()
                if p.startswith(parent + "/") and p.rsplit("/", 1)[-1] == last and it.kind != "channel"]
        if not hits:
            hits = [it for p, it in self.items.items()
                    if p.split("/", 1)[0] == scope and p.rsplit("/", 1)[-1] == last and it.kind != "channel"]
        return hits[0] if len(hits) == 1 else None

    def channel(self, path: str) -> Optional[Item]:
        """A channel by the id path the project uses for axes and channel settings. Array
        elements are written with a 1-based number glued to the id ('sensors/tps1/mainValue');
        a scope or struct stands for its own value channel (id="^")."""
        for candidate in self._channel_candidates(path.strip("/")):
            it = self.item(candidate)
            if it is None:
                continue
            found = None
            if it.kind == "struct" and it.own_channel is not None:
                found = it.own_channel
            elif it.kind in ("scope", "struct"):
                found = self.items.get(strip_index(candidate) + "/^")
            elif it.kind in ("channel", "table", "variable"):
                found = it
            if found is None:
                continue
            if "[" in candidate:  # number the array names ("Throttle 1 position")
                shown = self.display(candidate, it).split(" / ")
                names = tuple(shown) + found.names[len(it.names):] if found is not it else tuple(shown)
                found = dataclasses.replace(found, names=names)
            return found
        for candidate in self._channel_candidates(path.strip("/")):
            found = self._numbered_channel(candidate)
            if found is not None:
                return found
        return None

    def _numbered_channel(self, path: str) -> Optional[Item]:
        """'knock/action/retardCylinder3' -> the channel defined as id="retardCylinder$"."""
        parent, _, last = path.rpartition("/")
        for rx, plain in self.numbered_channels.get(strip_index(parent), []):
            m = rx.fullmatch(last)
            if not m:
                continue
            it = self.item(f"{parent}/{plain.rsplit('/', 1)[-1]}" if parent else plain)
            n = int(m.group(1))
            if it is None or (it.count and not 1 <= n <= it.count):
                continue
            names = it.names[:-1] + (it.names[-1].replace("$", str(n)),) if it.names else it.names
            return dataclasses.replace(it, names=names)
        return None

    def _channel_candidates(self, path: str) -> List[str]:
        out = [path]
        parts = path.split("/")
        for n, part in enumerate(parts):
            m = re.fullmatch(r"(.*?)(\d+)", part)
            if m and m.group(1):
                prefix = "/".join([strip_index(x) for x in parts[:n]] + [m.group(1)])
                arr = self.items.get(prefix)
                if arr is not None and arr.count and 1 <= int(m.group(2)) <= arr.count:
                    out.append("/".join(parts[:n] + [f"{m.group(1)}[{m.group(2)}]"] + parts[n + 1:]))
        greedy, base = [], ""  # numbers of any length: "sentCh11" = element 1 of array "sentCh1"
        for part in parts:
            choice = part
            digits = re.search(r"\d+$", part)
            for k in range(1, len(digits.group(0)) + 1 if digits else 0):
                stem, num = part[:-k], int(part[-k:])
                arr = self.items.get(f"{base}/{stem}" if base else stem) if stem else None
                if arr is not None and arr.count and 1 <= num <= arr.count:
                    choice = f"{stem}[{num}]"
                    break
            greedy.append(choice)
            base = f"{base}/{strip_index(choice)}" if base else strip_index(choice)
        if "/".join(greedy) not in out:
            out.append("/".join(greedy))
        if len(out) > 1:  # several numbered parts: convert all of them
            converted = []
            for n, part in enumerate(parts):
                m = re.fullmatch(r"(.*?)(\d+)", part)
                prefix = "/".join([re.sub(r"\d+$", "", x) for x in parts[:n]] + [m.group(1)]) if m and m.group(1) else ""
                arr = self.items.get(prefix) if prefix else None
                converted.append(f"{m.group(1)}[{m.group(2)}]" if arr is not None and arr.count
                                 and 1 <= int(m.group(2)) <= arr.count else part)
            out.append("/".join(converted))
        return out

    def find(self, pattern: str, kinds: Iterable[str] = ("variable", "table", "struct", "scope")) -> List[Item]:
        """Items whose id path or display path matches. A glob when it has * ? or [, a prefix of
        the id path ('fuel/lambdaTarget'), else a case-insensitive substring of either path."""
        kinds = set(kinds)
        pat = pattern.strip().lower()
        plain = strip_index(pattern.strip())
        exact = self.items.get(plain)
        if exact is not None and plain != pattern.strip() and self.item(pattern.strip()) is None:
            return []  # an element number beyond the array's count
        if exact is not None:
            return [exact]  # an exact id path names one element, whatever its kind
        if not any(ch in pat for ch in "*?"):
            ch = self.channel(pattern.strip())  # "sensors/tps1/mainValue", "knock/action/retardCylinder3"
            if ch is not None:
                return [ch]
            head, _, rest = pattern.strip().partition("/")
            if head in self.structs and rest and "/" not in rest:  # a field of a <struct>: "eTimer/elapsed"
                field_item = self.struct_field(head, rest, f"{head}/{rest}")
                if field_item is not None:
                    return [dataclasses.replace(field_item, names=(head, field_item.name))]
        out = []
        for p, it in self.items.items():
            if it.kind not in kinds:
                continue
            ids, shown = p.lower(), it.display_path.lower()
            if any(ch in pat for ch in "*?["):
                hit = fnmatch.fnmatchcase(ids, pat) or fnmatch.fnmatchcase(shown, pat)
            else:
                hit = ids.startswith(pat.rstrip("/") + "/") or pat in ids or pat in shown
            if hit:
                out.append(it)
        return out

    def display(self, path: str, item: Optional[Item] = None) -> str:
        """Display path of an id path; '$' (or nothing) in array names becomes the element number."""
        it = item or self.item(path)
        if it is None:
            return ""
        names = list(it.names)
        for array_path, index in self.instance(path)[1]:
            arr = self.items.get(array_path)
            if arr is not None and arr.name in names:
                k = len(names) - 1 - names[::-1].index(arr.name)
                names[k] = arr.name.replace("$", str(index)) if "$" in arr.name else f"{arr.name} {index}"
        return " / ".join(names)

    def struct_field(self, struct: str, field_id: str, path: str) -> Optional[Item]:
        """A field of a <struct> by id, as an Item at `path` (used for user elements, whose
        arrays name their struct in the project's type attribute)."""
        for child in self.struct_children(struct):
            if child.get("id") == field_id and child.tag in ("variable", "table", "channel"):
                return self._item(child, child.tag, path, (), "")
        return None

    def resource_slot(self, kind: str, value: int) -> Optional[Tuple[str, Item]]:
        """The resources/<array>[n] element behind an input or output value, from the
        <group resourceType resourceIndex> blocks of the Resources scope."""
        for rkind, first, count, array in self.resources:
            if rkind == kind and first <= value < first + count:
                it = self.items.get(array)
                if it is not None:
                    return f"{array}[{value - first + 1}]", it
        return None

    # ----------------------------------------------------------------- help

    def _help_dir(self) -> Optional[Path]:
        base = self.client / "Resources/Help/Content"
        if not base.is_dir():
            return None
        if (base / self.help_family).is_dir():
            return base / self.help_family
        families = sorted((int(d.name), d) for d in base.iterdir() if d.is_dir() and d.name.isdigit())
        want = integer(self.help_family) or 0
        older = [d for n, d in families if n <= want]
        if older:
            self.notes.append(f"help folder {self.help_family} missing; using {older[-1].name}")
            return older[-1]
        return None

    def _load_help(self) -> Dict[Tuple[str, str], HelpItem]:
        if self._help is not None:
            return self._help
        self._help = {}
        if self.help_dir is None:
            return self._help
        for f in sorted(self.help_dir.glob("*.xml")):
            try:
                root = read_xml(f)
            except DefsError as error:
                self.notes.append(str(error))
                continue
            scope = f.stem
            for it in root.iter("item"):
                hid = it.get("id")
                if not hid or it.find("bodyTD") is None and it.find("headerTD") is None:
                    continue
                defaults = [(d.tag, d.get("text", ""), d.get("type", "")) for d in children(it.find("defaults"))]
                links = {x.get("id", ""): x.get("linkText", "") for x in children(it.find("links"))}
                self._help[(scope, hid)] = HelpItem(scope, hid, it.get("name", ""),
                                                    (it.findtext("bodyTD") or ""), it.findtext("headerTD") or "",
                                                    defaults, links)
            for enums in list(root.iter("variableEnums")) + list(root.iter("channelEnums")):
                for en in enums:
                    table = self._enum_help.setdefault(en.get("id", ""), {})
                    for opt in en:
                        v = integer(opt.get("value"))
                        if v is not None:
                            table.setdefault(v, (opt.get("name", ""), "".join(opt.itertext())))
        return self._help

    def help(self, path: str) -> Optional[HelpItem]:
        """Help of an id path. Tries the definition's help id (arrays as 'id0', nested
        variables included), then the plain id path, then a unique id suffix in the scope file."""
        helps = self._load_help()
        it = self.item(path)
        plain = strip_index(path)
        scope = plain.split("/", 1)[0]
        candidates = []
        if it is not None:
            candidates.append(it.help_path)
        candidates += [plain, re.sub(r"\[(\d+)\]", "0", path)]
        for c in candidates:
            sid = c.split("/", 1)[1] if "/" in c else c
            if (scope, sid) in helps:
                return helps[(scope, sid)]
        last = "/" + plain.rsplit("/", 1)[-1]
        hits = [h for (s, hid), h in helps.items() if s == scope and ("/" + hid).endswith(last)]
        return hits[0] if len(hits) == 1 else None

    def enum_help(self, name: str) -> Dict[int, Tuple[str, str]]:
        self._load_help()
        return self._enum_help.get(name, {})

    def render_help(self, h: HelpItem, listed: str = "") -> str:
        """Help text as plain text: links become id paths, {#n} the referenced list or axes
        (a list named `listed` is only referred to, the caller prints it already)."""
        def links(text: str) -> str:
            text = re.sub(r"\[Auto\]\(help://([^)]+)\)", r"<\1>", text)
            text = re.sub(r"\[([^\]]*)\]\(help://([^)]+)\)", r"\1 <\2>", text)
            return text

        body = h.body
        for n, (tag, text, kind) in enumerate(h.defaults, 1):
            if tag in ("ChannelEnum", "VariableEnum") and text == listed:
                block = f"(options of {text}: see above)"
            elif tag in ("ChannelEnum", "VariableEnum"):
                p = self.paramlist(text)
                block = f"Options of {text}:\n" + "\n".join(
                    f"  {v} = {o.label()}" for v, o in sorted(p.options.items())) if p else f"(list {text})"
            else:
                block = text
            body = body.replace("{#%d}" % n, block)
        for lid, text in h.links.items():
            body = body.replace("{%s}" % lid, text)
        body = links(html.unescape(body))
        body = re.sub(r"!\[[^\]]*\]\(([^)\s]+)[^)]*\)", r"[image: \1]", body)
        body = re.sub(r"<br\s*/?>", "\n", body)
        body = body.replace("&emsp", " ").replace("**", "").replace("__", "")
        body = re.sub(r"\{#?\d+\}", "", body)
        body = re.sub(r"\n{3,}", "\n\n", body)
        return body.strip()


# --------------------------------------------------------------------------- versions


def find_client(path) -> Path:
    p = Path(path).expanduser()
    for candidate, ok in ((p, True), (p.parent, p.name == "Xml"), (p.parent.parent, p.name == "PRO")):
        if ok and (candidate / "Xml/PRO/Project").is_dir():
            return candidate
    raise DefsError(f"{path}: no Xml/PRO/Project folder here; give the EMU PRO client folder")


def client_from_args(value: Optional[str]) -> Optional[Path]:
    value = value or os.environ.get("EMUPRO_CLIENT")
    return find_client(value) if value else None


def _key_tuple(key: str) -> Tuple[int, int]:
    major, _, minor = key.partition("_")
    return int(major), int(minor) if minor else -1


def definition_keys(client: Path) -> List[str]:
    keys = [m.group(1) for f in (client / "Xml/PRO/Project").glob("project0_*.xml")
            if (m := re.fullmatch(r"project0_(\d+(?:_\d+)?)\.xml", f.name))]
    return sorted(keys, key=_key_tuple)


def newest_key(client: Path) -> str:
    keys = definition_keys(client)
    if not keys:
        raise DefsError(f"{client}: no project0_*.xml definition files")
    return keys[-1]


def version_key(version: str) -> str:
    """Project attribute version -> definition file key."""
    v = version.strip()
    if re.fullmatch(r"\d+(_\d+)?", v):
        return v
    m = re.fullmatch(r"0\.(\d+)(?:\.(\d+))?", v)
    if not m:
        raise DefsError(f"version '{version}' is not like 0.216 or 0.261.5")
    major = f"{int(m.group(1)):03d}"
    return major if m.group(2) is None else f"{major}_{int(m.group(2)):02d}"


def pick_key(client: Path, version: str) -> Tuple[str, str]:
    keys = definition_keys(client)
    if not keys:
        raise DefsError(f"{client}: no project0_*.xml definition files")
    want = version_key(version)
    if want in keys:
        return want, ""
    w = _key_tuple(want)
    same = [k for k in keys if _key_tuple(k)[0] == w[0]]
    if same:
        older = [k for k in same if _key_tuple(k) <= w] or same
        pick = older[-1]
    else:
        older = [k for k in keys if _key_tuple(k) < w]
        pick = older[-1] if older else keys[0]
    return pick, (f"no definition file for project version {version} (project0_{want}.xml); "
                  f"using project0_{pick}.xml, names and scaling may differ")


_CACHE: Dict[Tuple[str, str], Defs] = {}


def load(client, version: str) -> Defs:
    client = find_client(client)
    key, note = pick_key(client, version)
    cached = _CACHE.get((str(client), key))
    if cached is not None:
        return cached
    defs = Defs(client, key, note)
    _CACHE[(str(client), key)] = defs
    return defs


def defs_for(client, project: "Project") -> Tuple[Defs, List[str]]:
    """The definition of the project's version attribute, and notes. A project without one is
    read with the newest definition of the client, and a note says so."""
    if project.version:
        defs = load(client, project.version)
        return defs, list(defs.notes)
    defs = load(client, newest_key(find_client(client)))
    return defs, list(defs.notes) + [f"{project.label()}: no version attribute; read with project0_{defs.key}.xml "
                                     f"(the newest in the client), names and scaling may differ"]


# --------------------------------------------------------------------------- projects


@dataclass
class Axis:
    name: str                 # x, y, z
    channel: str
    signed: bool
    values: List[int]
    order: int                # document order of the <x>/<y>/<z> element


@dataclass
class Table:
    axes: Dict[str, Axis]
    values: List[int]
    v_order: int

    @property
    def shape(self) -> Tuple[int, int, int]:
        """(layers, rows, cols): Z, Y, X sizes, 1 when the axis is absent."""
        def size(a: str) -> int:
            return len(self.axes[a].values) if a in self.axes else 1
        return size("z"), size("y"), size("x")

    def cell(self, z: int, row: int, col: int) -> int:
        _, rows, cols = self.shape
        return self.values[(z * rows + row) * cols + col]


@dataclass
class Entry:
    path: str                 # id path, array elements as name[n] (1-based)
    kind: str                 # variable, array, table, container
    type: str
    value: Optional[str] = None       # raw text for variables
    items: Optional[List[str]] = None  # raw texts of a scalar array
    table: Optional[Table] = None
    user: bool = False
    order: int = -1           # document order of the element (for writing)
    item_orders: Optional[List[int]] = None
    encrypted: bool = False


@dataclass
class Project:
    file: Path
    member: str               # zip member or base map path, '' for plain XML
    container: str            # "zip", "basemap", "xml"
    header: Dict[str, str]
    root: ET.Element
    xml: bytes
    entries: Dict[str, Entry]
    channels: Dict[str, Tuple[str, str]]   # log rates: path -> (base, custom)
    encrypted: List[str]
    zipinfo: Optional[zipfile.ZipInfo] = None
    others: List[str] = field(default_factory=list)   # other projects in the same base map
    comment: str = ""
    resolved: str = ""        # 'NAME resolved to PATH' when open_selected looked the name up

    @property
    def version(self) -> str:
        return self.header.get("version", "")

    @property
    def variant(self) -> str:
        return self.header.get("variant", "")

    def get(self, path: str) -> Optional[Entry]:
        return self.entries.get(path)

    def raw(self, path: str) -> Optional[int]:
        e = self.entries.get(path)
        return integer(e.value) if e and e.value is not None else None

    def label(self) -> str:
        return f"{self.file.name}" + (f" [{self.member}]" if self.member and self.container == "basemap" else "")


def parse_project(xml: bytes, label: str) -> Tuple[ET.Element, Dict[str, Entry], Dict[str, Tuple[str, str]], List[str]]:
    try:
        root = read_xml(xml, label)
    except DefsError as error:
        raise ProjectError(f"{error}. A project saved while a password is set is encrypted on disk "
                           f"(Software Guide, password protection); this reader cannot open those") from error
    if root.tag != "project":
        raise ProjectError(f"{label}: root element is <{root.tag}>, not <project>")
    if root.find("scopes") is None:
        raise ProjectError(f"{label}: no <scopes>; not a readable EMU PRO project (encrypted or another format?)")
    order = {id(e): n for n, e in enumerate(root.iter())}
    entries: Dict[str, Entry] = {}
    channels: Dict[str, Tuple[str, str]] = {}
    encrypted: List[str] = []

    def axis(e: ET.Element, name: str, where: str) -> Optional[Axis]:
        a = e.find(name)
        if a is None:
            return None
        return Axis(name, a.get("channel", ""), a.get("signed") == "1",
                    int_tokens(a.get("data", ""), f"{label}: {where} <{name} data>"), order[id(a)])

    def walk(e: ET.Element, path: str, user: bool) -> None:
        for c in e:
            tag = c.tag[1:] if c.tag.startswith("u") and c.tag[1:] in (
                "variable", "arrayVariable", "table", "channel") else c.tag
            u = user or tag != c.tag
            cid = c.get("id", "")
            p = f"{path}/{cid}" if path else cid
            if tag == "scope":
                entries[p] = Entry(p, "container", "scope", user=u, order=order[id(c)])
                walk(c, p, u)
            elif tag == "variable":
                if c.get("value") is not None:
                    entries[p] = Entry(p, "variable", c.get("type", ""), c.get("value"), user=u, order=order[id(c)])
                else:
                    entries[p] = Entry(p, "container", c.get("type", ""), user=u, order=order[id(c)])
                    walk(c, p, u)
            elif tag == "arrayVariable":
                items = [i for i in c if i.tag == "item"]
                scalar = [i for i in items if i.get("value") is not None]
                entry = Entry(p, "array", c.get("type", ""), user=u, order=order[id(c)])
                if scalar or not items:
                    entry.items = [i.get("value", "") for i in scalar]
                    entry.item_orders = [order[id(i)] for i in scalar]
                entries[p] = entry
                for n, i in enumerate(items, 1):
                    if i.get("value") is None:
                        entries[f"{p}[{n}]"] = Entry(f"{p}[{n}]", "container", c.get("type", ""), user=u,
                                                     order=order[id(i)])
                        walk(i, f"{p}[{n}]", u)
            elif tag == "table":
                v = c.find("v")
                values = int_tokens(v.get("data", "") if v is not None else "", f"{label}: {p} <v data>")
                axes = {a.name: a for a in (axis(c, n, p) for n in ("x", "y", "z")) if a}
                table = Table(axes, values, order[id(v)] if v is not None else -1)
                entries[p] = Entry(p, "table", c.get("type", ""), table=table, user=u, order=order[id(c)])
            elif tag == "channel":
                channels[p if cid != "^" else path] = (c.get("base", ""), c.get("custom", ""))
            elif tag == "encrypted":
                encrypted.append(path)
                if path in entries:
                    entries[path].encrypted = True

    walk(root.find("scopes"), "", False)
    return root, entries, channels, encrypted


def _zip_members(data: bytes, label: str) -> zipfile.ZipFile:
    try:
        return zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as error:
        raise ProjectError(f"{label}: not a zip archive ({error})") from error


def _read_member(z: zipfile.ZipFile, info: zipfile.ZipInfo, label: str) -> bytes:
    if info.file_size > MAX_BYTES:
        raise ProjectError(f"{label}: member {info.filename} larger than {MAX_BYTES // 2**20} MB")
    try:
        return z.read(info)
    except (RuntimeError, zipfile.BadZipFile, NotImplementedError) as error:
        raise ProjectError(f"{label}: cannot read {info.filename} ({error})") from error


def basemap_projects(z: zipfile.ZipFile) -> List[str]:
    return sorted(n for n in z.namelist() if n.lower().endswith(".emupro"))


def read_member(z: zipfile.ZipFile, name: str, label: str) -> bytes:
    """A zip member by name, with the size cap."""
    return _read_member(z, z.getinfo(name), label)


def basemap_files(folder: Path) -> List[Path]:
    return sorted(folder.glob("*.emupro-basemap")) if folder.is_dir() else []


BASEMAP_DIR = "Resources/Content/BASE_MAPS"


def resolve_file_arg(file_arg: str, client: Optional[Path] = None) -> str:
    """'FILE' or 'FILE#TEXT' with FILE an existing path, returned as given. Otherwise, with a client
    folder, FILE may name a shipped base map: its file name ("BMW S54B32 - v1.0.emupro-basemap"),
    the name without suffix, or a part of the name that only one base map has (case ignored),
    looked up in <client>/Resources/Content/BASE_MAPS. Only a FILE without a directory separator
    is looked up: a path that does not exist is an error, not a base map. Returns the resolved
    'PATH[#TEXT]'. ProjectError (naming the base maps that exist) when nothing or several match."""
    path, select = split_selector(file_arg)
    if Path(path).expanduser().exists():
        return file_arg
    tail = f"#{select}" if select else ""
    if any(sep and sep in path for sep in ("/", os.sep, os.altsep)):
        raise ProjectError(f"{path}: no such file")
    if client is None:
        raise ProjectError(f"{path}: no such file (with --client DIR a base map name, or a unique part of it, "
                           f"is looked up in {BASEMAP_DIR})")
    folder = find_client(client) / BASEMAP_DIR
    maps = basemap_files(folder)
    want = Path(path).name.strip().lower()
    hits = [m for m in maps if want in (m.name.lower(), m.stem.lower())] or \
        [m for m in maps if want and want in m.name.lower()]
    if len(hits) == 1:
        return f"{hits[0]}{tail}"
    names = "; ".join(m.name for m in (hits or maps)) or "none"
    why = f"matches {len(hits)} base maps" if hits else "is neither a file nor the name of a base map"
    raise ProjectError(f"{path}: {why}; base maps in {folder}: {names}")


def open_selected(file_arg: str, client: Optional[Path] = None) -> Project:
    """open_project on 'FILE' or 'FILE#TEXT' (a project inside a base map). With a client folder,
    FILE may also be a base map name or a unique part of it (resolve_file_arg); the project's
    resolved field then says what the name was resolved to."""
    given = file_arg
    file_arg = resolve_file_arg(file_arg, client)
    path, select = split_selector(file_arg)
    project = open_project(path, select)
    if file_arg != given:
        project.resolved = f"{split_selector(given)[0]} resolved to {path}"
    return project


def open_project(path, select: Optional[str] = None) -> Project:
    """Read a project. Zip with one XML member (.emupro, as the client writes it), plain XML
    (.emupropart as shipped in base maps, or an unzipped project), or a .emupro-basemap holding
    one or more .emupro (select picks one by a substring of its path inside the base map)."""
    path = Path(path)
    label = str(path)
    try:
        data = path.read_bytes()
    except OSError as error:
        raise ProjectError(f"{label}: {error.strerror or error}") from error
    if len(data) > MAX_BYTES:
        raise ProjectError(f"{label}: larger than {MAX_BYTES // 2**20} MB")
    if data[:2] != b"PK":
        if data.lstrip(b"\xef\xbb\xbf \t\r\n")[:1] != b"<":
            raise ProjectError(f"{label}: neither a zip archive nor XML. A project saved while a password "
                               f"is set is encrypted on disk (Software Guide, password protection)")
        root, entries, channels, enc = parse_project(data, label)
        return Project(path, "", "xml", dict(root.attrib), root, data, entries, channels, enc,
                       comment=root.findtext("comment") or "")
    z = _zip_members(data, label)
    inner = basemap_projects(z)
    if "manifest.xml" in z.namelist() or (inner and not any(n == "project.emupro" for n in z.namelist())):
        if not inner:
            raise ProjectError(f"{label}: a base map without a .emupro inside")
        exact = [n for n in inner if select and n.lower() == select.lower()]
        chosen = exact or ([n for n in inner if select.lower() in n.lower()] if select else inner)
        if not chosen:
            raise ProjectError(f"{label}: no project matching '{select}'; inside: {', '.join(inner)}")
        member = chosen[0]
        sub = _zip_members(_read_member(z, z.getinfo(member), label), f"{label}#{member}")
        project = _from_zip(path, sub, f"{label}#{member}")
        project.member, project.container = member, "basemap"
        project.others = [n for n in inner if n != member]
        return project
    return _from_zip(path, z, label)


def _from_zip(path: Path, z: zipfile.ZipFile, label: str) -> Project:
    infos = [i for i in z.infolist() if not i.is_dir()]
    if not infos:
        raise ProjectError(f"{label}: empty zip archive")
    info = next((i for i in infos if i.filename == "project.emupro"), infos[0])
    data = _read_member(z, info, label)
    root, entries, channels, enc = parse_project(data, f"{label}:{info.filename}")
    return Project(path, info.filename, "zip", dict(root.attrib), root, data, entries, channels, enc,
                   zipinfo=info, comment=root.findtext("comment") or "")


# --------------------------------------------------------------------------- control rules


def rule_mode(defs: Defs, container: str) -> str:
    """ruleEvaluation of the scope or struct a rule sits in ("showNotHidden" or "")."""
    it = defs.items.get(container)
    if it is None:
        return ""
    if it.kind == "struct" and it.struct in defs.structs:
        return defs.structs[it.struct].get("ruleEvaluation", "")
    return it.attrs.get("ruleEvaluation", "")


def inactive_paths(defs: Defs, values: Dict[str, int]) -> Dict[str, str]:
    """Paths (index-free def paths, or project instance paths for struct arrays) that the
    <control> rules hide for these raw values, mapped to the rule text.

    Reading of a rule 'cond: a !b' [inferred from the definition files, not documented]:
    while cond holds, a is used and b is not; while it does not hold, a is not used. Nested
    rules apply only while the outer condition holds; while it does not, what nested rules
    list without '!' is not used either.
    Several rules of one container naming the same element (setting or group) are combined:
      * default: the setting is unused when any rule hides it ('output: invertOutput' with
        'output!=CAN: invertOutput' [def: outputs/mainRelay]);
      * ruleEvaluation="showNotHidden": it is used when any rule shows it (a VVT solenoid
        'output' listed for single and for dual low-side solenoids [def: vvt/timing/intakeCam]).
    A condition that cannot be evaluated (unknown id or symbol) counts as showing what it lists
    and what its nested rules list: a setting is only reported unused when that is certain."""
    instances: Dict[str, List[str]] = {}
    for p in values:
        parts = p.split("/")
        for n in range(1, len(parts)):
            inst = "/".join(parts[:n])
            instances.setdefault(strip_index(inst), [])
            if inst not in instances[strip_index(inst)]:
                instances[strip_index(inst)].append(inst)

    def resolve(container: str, ref: str) -> str:
        if ref.startswith("../") or ref == "..":
            parts = container.split("/")
            while ref.startswith(".."):
                parts = parts[:-1]
                ref = ref[3:] if ref.startswith("../") else ""
            return "/".join(parts + ([ref] if ref else []))
        if "/" in ref and ref.split("/", 1)[0] in {p.split("/", 1)[0] for p in defs.items}:
            return ref
        return f"{container}/{ref}" if container else ref

    def atom(container: str, text: str) -> Optional[bool]:
        m = re.fullmatch(r"\s*([\w./]+)\s*(==|!=|≻=|≺=|>=|<=|≻|≺|>|<)\s*([\w.-]+)\s*", text)
        ref = m.group(1) if m else text.strip()
        target = resolve(container, ref)
        v = values.get(target)
        if v is None:
            return None
        if not m:
            return bool(v)
        rhs = integer(m.group(3))
        if rhs is None:
            it = defs.item(target)
            p = defs.paramlist(it.type) if it else None
            rhs = p.by_symbol(m.group(3)) if p else None
            if rhs is None:
                rhs = values.get(resolve(container, m.group(3)))
            if rhs is None:
                return None
        op = m.group(2)
        return {"==": v == rhs, "!=": v != rhs, "≻=": v >= rhs, ">=": v >= rhs, "≺=": v <= rhs,
                "<=": v <= rhs, "≻": v > rhs, ">": v > rhs, "≺": v < rhs, "<": v < rhs}[op]

    def condition(container: str, text: str) -> Optional[bool]:
        anys = []
        for alt in text.split("||"):
            alls = [atom(container, a) for a in alt.split("@@")]
            if any(a is False for a in alls):
                anys.append(False)
            elif all(a is True for a in alls):
                anys.append(True)
            else:
                anys.append(None)
        if any(a is True for a in anys):
            return True
        return False if all(a is False for a in anys) else None

    def targets(plain: str, container: str, name: str) -> List[str]:
        full = f"{plain}/{name}" if plain else name
        members = defs.groups.get(full) or [full]
        return [container + t[len(plain):] if t.startswith(plain) else t for t in members]

    # per (rule container instance, listed id): verdicts "show", "unknown" or ("hide", why).
    # Rules are combined per listed element (a group or a setting); a hidden group hides its
    # members whatever rules name them, a shown group does not overrule a rule on a member.
    verdicts: Dict[Tuple[str, str, str], List] = {}

    def note(container: str, plain: str, names: List[str], verdict) -> None:
        for name in names:
            verdicts.setdefault((container, plain, name), []).append(verdict)

    def apply(rule: ControlRule, container: str, plain: str, outer: Optional[bool], why_outer: str) -> None:
        ok = condition(container, rule.condition) if outer else outer
        why = why_outer or f"rule '{rule.condition}' {'holds' if ok else 'does not hold'}"
        if outer is None or ok is None:  # this or an outer condition cannot be evaluated
            note(container, plain, rule.show, "unknown")
        elif outer is False:  # outer condition false: what is listed without '!' is unused
            note(container, plain, rule.show, ("hide", why))
        elif ok:
            note(container, plain, rule.show, "show")
            note(container, plain, rule.hide, ("hide", why))
        else:
            note(container, plain, rule.show, ("hide", why))
        inner = None if (outer is None or ok is None) else (False if outer is False or not ok else True)
        for child in rule.children:
            apply(child, container, plain, inner, why if inner is False else "")

    for rule in defs.control_rules:
        insts = instances.get(rule.container, []) if rule.container else [""]
        for inst in insts:
            apply(rule, inst, rule.container, True, "")

    out: Dict[str, str] = {}
    modes: Dict[str, str] = {}
    for (container, plain, name), vs in verdicts.items():
        if plain not in modes:
            modes[plain] = rule_mode(defs, plain)
        hides = [v[1] for v in vs if isinstance(v, tuple)]
        if not hides:
            continue
        if modes[plain] == "showNotHidden" and any(not isinstance(v, tuple) for v in vs):
            continue
        for t in targets(plain, container, name):
            out.setdefault(t, hides[0])
    return out


def is_inactive(path: str, hidden: Dict[str, str]) -> Optional[str]:
    """Rule text when this path or a parent of it is hidden."""
    for p in (path, strip_index(path)):
        parts = p.split("/")
        for n in range(len(parts), 0, -1):
            why = hidden.get("/".join(parts[:n]))
            if why:
                return why
    return None



INT_TYPE = re.compile(r"([us])(8|12|16|32)(a\d+)?")


def int_type_range(type_name: str) -> Optional[Tuple[int, int]]:
    """(lowest, highest) raw value of an integer type: u8 0..255, s32a2 -2^31..2^31-1; None for
    other types (bool, enums, strings, float)."""
    m = INT_TYPE.fullmatch(type_name or "")
    if not m:
        return None
    bits = int(m.group(2))
    return (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if m.group(1) == "s" else (0, (1 << bits) - 1)


def project_values(p: "Project") -> Dict[str, int]:
    """Raw integers of a project's variables and array elements (path[n], 1-based), the input of
    inactive_paths()."""
    out = {k: integer(e.value) for k, e in p.entries.items() if e.kind == "variable"}
    out = {k: v for k, v in out.items() if v is not None}
    for k, e in p.entries.items():
        if e.kind == "array" and e.items:
            for n, v in enumerate(e.items, 1):
                if integer(v) is not None:
                    out[f"{k}[{n}]"] = integer(v)
    return out


def setting_active(defs: Defs, p: "Project", path: str, hidden: Dict[str, str]) -> bool:
    """Not hidden by a rule, and not nested in a bool setting that is off or a channel setting that
    is empty (gpsToCan/hrIMUCanID under useHRIMU; the APS 'Source CAN frame ID' under its channel)."""
    if is_inactive(path, hidden):
        return False
    it = defs.item(path)
    if it is not None and it.help_path.count("/") >= 2:
        parent = path.rsplit("/", 1)[0] + "/" + it.help_path.rsplit("/", 2)[-2]
        pit = defs.item(parent)
        if pit is not None and pit.kind == "variable":
            e = p.entries.get(parent)
            v = e.value if e is not None else None
            if pit.type == "bool" and integer(v) == 0:
                return False
            if pit.type == "channel" and not (v or "").strip():
                return False
    return True


@dataclass
class CanDevice:
    """A built-in CAN function in use: its definition group, bus settings and active settings."""
    container: str
    label: str
    bus_paths: List[str]
    active: List[str]
    candidates: Dict[str, Item]     # plain id path -> definition item of each bus / ID setting


def can_device_groups(p: "Project", defs: Defs, hidden: Dict[str, str]) -> List[CanDevice]:
    """Built-in CAN functions, found in the definition by type: a bus setting (eCanBus,
    eCanBusOrBoth) or an ID setting (radix 16) outside the user scope, that is in use here. One
    device per definition group: a container can hold several (Communication holds the EMU Black
    stream and the BT stream, each with its own bus setting)."""
    cand = {path: it for path, it in defs.items.items() if it.kind == "variable" and it.scope != "custom"
            and (it.type in ("eCanBus", "eCanBusOrBoth") or it.attrs.get("radix") == "16")}
    groups: Dict[Tuple[str, str], List[str]] = {}
    by_container: Dict[str, List[str]] = {}
    for path in p.entries:
        if strip_index(path) in cand:
            container = path.rsplit("/", 1)[0]
            shown = defs.display(path, defs.item(path) or cand[strip_index(path)])
            label = shown.rsplit(" / ", 1)[0] if " / " in shown else (defs.display(container) or container)
            groups.setdefault((container, label), []).append(path)
            by_container.setdefault(container, []).append(path)

    def is_bus(x: str) -> bool:
        return cand[strip_index(x)].type in ("eCanBus", "eCanBusOrBoth")

    out = []
    for (container, label), paths in sorted(groups.items()):
        bus_paths = ([x for x in paths if is_bus(x)] or [x for x in by_container[container] if is_bus(x)]
                     # the bus setting one level up (Shiftec frame IDs)
                     or [x for x in by_container.get(container.rsplit("/", 1)[0], []) if is_bus(x)])
        if bus_paths and not any(setting_active(defs, p, b, hidden) for b in bus_paths):
            continue
        active = [x for x in paths if setting_active(defs, p, x, hidden)]
        if active:
            out.append(CanDevice(container, label, bus_paths, active, cand))
    return out

# --------------------------------------------------------------------------- command-line helpers


def add_client_arg(parser) -> None:
    parser.add_argument("--client", metavar="DIR", help="EMU PRO client folder (holds Xml/PRO); or set EMUPRO_CLIENT")


def client_of(args, needed: str = "") -> Optional[Path]:
    """The client folder of --client or EMUPRO_CLIENT; with `needed`, a missing one is an error
    whose text says why it is needed."""
    client = client_from_args(getattr(args, "client", None))
    if client is None and needed:
        die(f"needs --client DIR (or EMUPRO_CLIENT): {needed}")
    return client


def clean(o, digits: Optional[int] = None):
    """JSON-safe copy: NaN and infinities become null, floats rounded to `digits` when given."""
    if isinstance(o, float):
        if not math.isfinite(o):
            return None
        return round(o, digits) if digits is not None else o
    if isinstance(o, dict):
        return {k: clean(v, digits) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v, digits) for v in o]
    return o


def run_main(build_parser: Callable, argv=None) -> int:
    """Parse, run args.func and map errors to exit codes: ToolError, DefsError, ProjectError and
    file errors 2; a closed pipe 0; anything unexpected 3 with a one-line 'internal error'."""
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # units such as λ and °
    except (AttributeError, ValueError):
        pass
    args = build_parser().parse_args(argv)
    try:
        code = args.func(args)
        sys.stdout.flush()
        return code
    except (ToolError, DefsError, ProjectError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except FileExistsError as e:
        print(f"error: {e.filename}: exists; this tool never overwrites", file=sys.stderr)
        return 2
    except BrokenPipeError:  # output piped into head: stop quietly
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except OSError as e:
        print(f"error: {e.filename or ''}: {e.strerror or e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 - last resort: one line, not a traceback
        print(f"internal error: {type(e).__name__}: {e}", file=sys.stderr)
        return 3

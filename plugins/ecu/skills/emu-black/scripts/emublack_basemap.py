#!/usr/bin/env python3
"""List, describe and rank EMU Black V3 / V2 and EMU Classic base maps, and list the start material the
clients ship (trigger wizard presets, DBW throttle presets, sensor presets).

Subcommands
  list                         every base map in the client "Base maps" folders and in --maps DIR
                               (recursive): file, line, version, readable or encrypted, engine facts with
                               the vendor's option texts, the .txt note next to it
  show NAME                    one map in full: facts and the whole note (NAME = file name or a unique
                               part of it)
  rank [--cylinders N] [--line V3|V2|Classic] [--trigger TEXT] [--fueling TEXT]
       [--firing-order 1-5-3-6-2-4] [--injector CC] [--top N]
                               maps ordered by how many of the given facts match, with the reason for each
                               point. Encrypted maps are listed as unreadable, never as a start point
  presets [--kind triggers|dbw|sensors] [--search TEXT]
                               trigger wizard presets (V3 client XML/triggers), DBW throttle presets (V2
                               and Classic clients XML/DBW) and sensor presets (XML/Sensors.xml) with what
                               each sets

--client DIR is a client program folder (V3, V2 or Classic; repeat for several, or set EMUBLACK_CLIENT).
Maps are read from <client>/Base maps; --maps DIR adds folders (searched recursively for .emub3, .emub
and .emu). Without --client, values are raw numbers.

An encrypted map (a zip holding *.crypted members) is listed with its member names and never opened
further; this tool never decrypts. Values in a base map are what ECUMaster shipped for one car, not
recommendations. A project with version 1.0 or 0.000 has no definition file of its own: the definition
whose symbol set fits best is used, and the note says it is a guess.

Exit codes: 0 ok, 1 nothing matched, 2 bad input, 3 internal error (a bug: please report the command).
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

sys.dont_write_bytecode = True  # no __pycache__ next to the skill scripts
sys.path.insert(0, str(Path(__file__).resolve().parent))

import emublack_defs as ed  # noqa: E402

die = ed.die
MAX_NOTE = 64 * 1024
TRIGGER_FACTS = ("numCylinders", "primTrigerType", "numTeeth", "primTrigSensorType", "secTrigerPattern",
                 "secTrigerType", "secTrigSensorType", "sparkDistribution", "coilsType", "ignInvertPhase")
# Trigger types that count wheel teeth in numTeeth (the shipped maps show a count for these; the rules of the
# definition do not disable numTeeth for fixed patterns such as "Subaru 36-2-2-2"): a script choice, not documented
TEETH_RX = re.compile(r"missing teeth|missing tooth|additional tooth|multitooth", re.IGNORECASE)
NOTE = "Values in a base map are what ECUMaster shipped for one car, not recommendations."


@dataclass
class MapInfo:
    path: Path
    root: str = ""                 # where it was found (a client folder or a --maps folder)
    sha: str = ""
    same_as: str = ""
    readable: bool = False
    error: str = ""                # why it cannot be read
    members: List[str] = field(default_factory=list)
    line: str = ""
    version: str = ""
    definition: str = ""
    def_notes: List[str] = field(default_factory=list)
    cylinders: Optional[int] = None
    fueling: str = ""
    injector: Optional[float] = None
    rpm_limit: str = ""
    trigger: str = ""
    cam: str = ""
    map_source: str = ""
    firing: List[int] = field(default_factory=list)
    note_file: Optional[Path] = None

    @property
    def name(self) -> str:
        return self.path.name


# --------------------------------------------------------------------------- reading


def sibling_note(path: Path) -> Optional[Path]:
    for p in path.parent.iterdir() if path.parent.is_dir() else []:
        if p.is_file() and p.suffix.lower() == ".txt" and p.stem.lower() == path.stem.lower():
            return p
    return None


def read_note(path: Optional[Path]) -> str:
    if path is None:
        return ""
    try:
        with open(path, "rb") as f:
            return f.read(MAX_NOTE).decode("utf-8", "replace").lstrip("\ufeff").strip()
    except OSError:
        return ""


def option(defs: Optional[ed.Defs], p: ed.Project, name: str) -> str:
    v = p.raw(name)
    if v is None:
        return ""
    s = defs.symbol(name) if defs else None
    if s is None:
        return str(v)
    if s.paramlist_name:
        t = defs.option_text(s, v)
        return t if t is not None else f"{v} (not an option)"
    return s.text_of(v) + (f" {s.unit}" if s.unit and not s.unit.isdigit() else "")


def project_facts(info: MapInfo, p: ed.Project, defs: Optional[ed.Defs]) -> None:
    info.readable = True
    info.line = p.line
    info.version = p.version
    info.definition = defs.path.name if defs else ""
    n = p.raw("numCylinders")
    info.cylinders = n
    info.fueling = option(defs, p, "fuelingType")
    inj = p.raw("injectorsSize")
    if inj is not None:
        s = defs.symbol("injectorsSize") if defs else None
        info.injector = s.display(inj) if s else float(inj)
    info.rpm_limit = option(defs, p, "rpmLimit")
    trig = option(defs, p, "primTrigerType")
    states = defs.rule_states(p.values()) if defs else {}
    if trig and p.raw("numTeeth") is not None and "numTeeth" not in states and TEETH_RX.search(trig):
        trig += f" x{p.raw('numTeeth')}"
    sensor = option(defs, p, "primTrigSensorType")
    info.trigger = ", ".join(x for x in (trig, sensor) if x)
    cam_var = "secTrigerPattern" if "secTrigerPattern" in p.variables else "secTrigerType"
    info.cam = option(defs, p, cam_var)
    if p.raw("useBuiltInMap") is not None:
        if p.raw("useBuiltInMap") == 1:
            t = p.tables.get("mapSensorCal")
            sym = defs.symbol("mapSensorCal") if defs else None
            top = (f", calibration table top point {ed.fmt_number(sym.display(t.values[-1]), 2)} kPa"
                   + (" (definition default)" if t.values == sym.default_values() else "")) \
                if t is not None and sym is not None and t.values else (", no calibration table" if t is None else "")
            info.map_source = "built-in" + top
        else:
            info.map_source = "external: " + (option(defs, p, "mapAnalogIn") or "input not stored")
    if n:
        order = [p.raw(f"firingOrder{i}") for i in range(1, n + 1)]
        info.firing = [v for v in order if v is not None] if len(order) and None not in order else []


def read_map(path: Path, root: str, clients: Sequence[Path], seen: Dict[str, str]) -> MapInfo:
    info = MapInfo(path, root)
    info.note_file = sibling_note(path)
    try:
        data = ed.read_project_bytes(path)
    except ed.ProjectError as e:
        info.error = str(e).split(": ", 1)[-1]
        return info
    info.sha = hashlib.sha1(data).hexdigest()
    if info.sha in seen:
        info.same_as = seen[info.sha]
    else:
        seen[info.sha] = str(path)
    try:
        p = ed.project_from_bytes(data, path)
    except ed.EncryptedError as e:
        info.error = str(e).split(": ", 1)[-1]
        info.members = e.members
        return info
    except ed.ProjectError as e:
        info.error = str(e).split(": ", 1)[-1]
        return info
    defs, notes = None, []
    if clients:
        try:
            defs, notes = ed.defs_for(clients, p)
        except ed.DefsError as e:
            notes = [str(e)]
    info.def_notes = notes
    project_facts(info, p, defs)
    return info


def load_maps(args) -> Tuple[List[MapInfo], List[Path]]:
    clients = ed.clients_from_args(getattr(args, "client", None))
    folders: List[Tuple[Path, str, List[Path]]] = []
    for c in clients:
        b = ed.ci_path(c, "Base maps")
        if b is not None and b.is_dir():
            folders.append((b, f"client {c.parent.name}/{c.name}", ed.project_files(b)))
    for m in getattr(args, "maps", None) or []:
        folders.append((Path(m).expanduser(), "--maps", ed.project_files(m)))
    if not folders:
        die("no base map folder: give --client DIR (its 'Base maps' folder) or --maps DIR")
    seen: Dict[str, str] = {}
    maps = [read_map(f, label, clients, seen) for _, label, files in folders for f in files]
    if not maps:
        die("no .emub3, .emub or .emu file in " + ", ".join(str(d) for d, _, _ in folders))
    return maps, clients


# --------------------------------------------------------------------------- output


def facts_lines(m: MapInfo) -> List[str]:
    if not m.readable:
        out = [f"  ENCRYPTED or unreadable: {m.error}" if m.members or "crypt" in m.error else
               f"  unreadable: {m.error}"]
        if m.members:
            out.append(f"  zip members: {', '.join(m.members)}; never opened further, not a start point")
        return out
    eng = [f"{m.cylinders} cylinders" if m.cylinders is not None else "cylinders ?",
           f"fueling {m.fueling or '?'}",
           f"injectors {ed.fmt_number(m.injector)} cc/min" if m.injector is not None else "injectors ?",
           f"RPM limit {m.rpm_limit or '?'}"]
    out = ["  engine: " + ", ".join(eng),
           f"  trigger: {m.trigger or '?'}" + (f"; cam: {m.cam}" if m.cam else ""),
           f"  MAP: {m.map_source or '?'}"]
    if m.firing:
        out.append("  firing order: " + "-".join(str(v) for v in m.firing))
    out += [f"  note: {n}" for n in m.def_notes]
    return out


def head(m: MapInfo) -> str:
    kind = f"{m.line or '?'} {m.version or '-'}" if m.readable else "encrypted" if m.members else "unreadable"
    d = f", definition {m.definition}" if m.definition else ""
    dup = f"  (same bytes as {m.same_as})" if m.same_as else ""
    return f"{m.path}  [{kind}{d}; {m.root}]{dup}"


def first_lines(text: str, n: int = 3) -> str:
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    return " / ".join(lines[:n]) + (" ..." if len(lines) > n else "")


def cmd_list(args) -> int:
    maps, clients = load_maps(args)
    for m in maps:
        print(head(m))
        print("\n".join(facts_lines(m)))
        note = read_note(m.note_file)
        if note:
            print(f"  vendor note ({m.note_file.name}): {first_lines(note)}")
        print()
    enc = sum(1 for m in maps if m.members)
    print(f"{len(maps)} file(s): {sum(1 for m in maps if m.readable)} readable, {enc} encrypted, "
          f"{len(maps) - enc - sum(1 for m in maps if m.readable)} unreadable for another reason. {NOTE}")
    if not clients:
        print("note: no --client: option texts not looked up (raw numbers)")
    return 0


def pick(maps: Sequence[MapInfo], name: str) -> List[MapInfo]:
    w = name.lower()
    exact = [m for m in maps if m.name.lower() == w or m.path.stem.lower() == w]
    if exact:
        return exact[:1] if len({m.sha for m in exact}) == 1 else exact
    hits = [m for m in maps if w in m.name.lower()]
    return hits[:1] if len({m.sha for m in hits}) == 1 else hits


def cmd_show(args) -> int:
    maps, clients = load_maps(args)
    hits = pick(maps, args.name)
    if not hits:
        print(f"no base map matches '{args.name}'; files: {', '.join(sorted({m.name for m in maps}))}")
        return 1
    if len(hits) > 1:
        print(f"'{args.name}' matches {len(hits)} different files; give more of the name:")
        print("\n".join(f"  {n}" for n in sorted({m.name for m in hits})))
        return 1
    m = hits[0]
    print(head(m))
    print("\n".join(facts_lines(m)))
    note = read_note(m.note_file)
    print(f"vendor note ({m.note_file.name}):\n{note}" if note else "vendor note: none next to the file")
    if m.readable:
        print(f"all settings: emublack_project.py show '{m.path}' <name> --client DIR; origin of a project: "
              f"emublack_project.py origin")
    print(NOTE)
    return 0


def share(a: float, b: float) -> float:
    return max(0.0, 1 - abs(a - b) / max(abs(b), 1.0))


def cmd_rank(args) -> int:
    given = [k for k in ("cylinders", "line", "trigger", "fueling", "firing_order", "injector")
             if getattr(args, k) is not None]
    if not given:
        die("give at least one fact: --cylinders, --line, --trigger, --fueling, --firing-order or --injector")
    want_order: List[int] = []
    if args.firing_order is not None:
        try:
            want_order = [int(x) for x in re.split(r"[-, ]+", args.firing_order.strip()) if x]
        except ValueError:
            die(f"--firing-order {args.firing_order!r}: expected cylinder numbers like 1-5-3-6-2-4")
        if not want_order:
            die("--firing-order is empty")
    maps, clients = load_maps(args)
    rows, unreadable = [], []
    for m in maps:
        if not m.readable:
            unreadable.append(m)
            continue
        if m.same_as:
            continue
        score, why = 0.0, []

        def mark(ok: Optional[bool], label: str) -> None:
            nonlocal score
            if ok is None:
                why.append(f"{label}: unknown")
                return
            score += 1 if ok else 0
            why.append(f"{label}: {'yes' if ok else 'no'}")

        if args.cylinders is not None:
            mark(None if m.cylinders is None else m.cylinders == args.cylinders,
                 f"cylinders {m.cylinders if m.cylinders is not None else '-'}")
        if args.line is not None:
            mark(m.line == args.line, f"line {m.line}")
        if args.trigger is not None:
            text = f"{m.trigger}; {m.cam}"
            mark(args.trigger.lower() in text.lower() if m.trigger else None, f"trigger '{m.trigger or '-'}'")
        if args.fueling is not None:
            mark(args.fueling.lower() in m.fueling.lower() if m.fueling else None, f"fueling '{m.fueling or '-'}'")
        if args.firing_order is not None:
            mark(m.firing == want_order if m.firing else None,
                 f"firing order {'-'.join(map(str, m.firing)) if m.firing else 'not stored (V2 and Classic use ignition events)'}")
        if args.injector is not None:
            if m.injector is None:
                mark(None, "injector size")
            else:
                s = share(m.injector, args.injector)
                score += s
                why.append(f"injectors {ed.fmt_number(m.injector)} cc/min ({s * 100:.0f}% close)")
        rows.append((score, m, why))
    rows.sort(key=lambda r: (-r[0], r[1].name.lower()))
    print(f"{len(rows)} readable map(s), {len(given)} fact(s) given; one point per matching fact "
          f"(injector size by closeness). {NOTE}")
    for score, m, why in rows[:args.top]:
        print(f"{score:4.1f}  {m.name}  [{m.line} {m.version}]")
        print("      " + "; ".join(why))
        print(f"      engine: {m.cylinders} cyl, {m.fueling}, trigger {m.trigger}, MAP {m.map_source}")
    if len(rows) > args.top:
        print(f"... {len(rows) - args.top} more (--top N)")
    if unreadable:
        print(f"unreadable, not a start point ({len(unreadable)}): " + ", ".join(
            f"{m.name} ({'encrypted' if m.members else 'unreadable'})" for m in unreadable))
    if not clients:
        print("note: no --client: option texts not looked up, --trigger and --fueling compare raw numbers")
    return 0 if rows else 1


# --------------------------------------------------------------------------- presets


def client_line(c: Path) -> str:
    keys = ed.line_keys([c])
    return ed.key_line(keys[-1]) if keys else ""


def preset_facts(path: Path, clients: Sequence[Path], names: Sequence[str]) -> Tuple[str, str]:
    """(one line of values, note) for a preset project; the firingOrderN values are joined in one item."""
    p = ed.open_project(path)
    defs, notes = ed.defs_for(clients, p) if clients else (None, [])
    parts = []
    order = [p.raw(f"firingOrder{i}") for i in range(1, 9) if f"firingOrder{i}" in p.variables]
    if order and p.raw("numCylinders"):
        used = [str(v) for v in order[:p.raw("numCylinders")]]
        parts.append("firing order " + "-".join(used))
    for n in names or [v for v in p.variables if not re.fullmatch(r"firingOrder\d", v)]:
        if n in p.variables:
            parts.append(f"{n} = {option(defs, p, n) or p.variables[n].value}")
    tables = ", ".join(f"{t.name} {t.width}x{t.height}" for t in p.tables.values())
    return "; ".join(parts) + (f"; tables: {tables}" if tables else ""), "; ".join(notes)


def keep(text: str, search: Optional[str]) -> bool:
    return not search or search.lower() in text.lower()


def presets_triggers(args, clients: Sequence[Path]) -> int:
    n = 0
    for c in clients:
        d = ed.ci_path(c, "XML", "triggers")
        if d is None or not d.is_dir():
            continue
        print(f"== trigger wizard presets [{client_line(c) or c.name} client, {d}]")
        notes: List[str] = []
        for f in sorted(d.glob("*.xml")):
            try:
                line, note = preset_facts(f, clients, () if args.all else TRIGGER_FACTS)
            except (ed.ProjectError, ed.DefsError) as e:
                line, note = f"unreadable: {e}", ""
            if keep(f"{f.stem} {line}", args.search):
                n += 1
                print(f"{f.stem}: {line}")
                if note and note not in notes:
                    notes.append(note)
        print("".join(f"note: {x}\n" for x in notes), end="")
    if n == 0:
        print("no trigger wizard preset (the V3 client ships XML/triggers/*.xml)" + (f" matching '{args.search}'" if args.search else ""))
    return n


def presets_dbw(args, clients: Sequence[Path]) -> int:
    n = 0
    for c in clients:
        d = ed.ci_path(c, "XML", "DBW")
        files = sorted(f for f in d.iterdir() if f.suffix.lower() in (".emub", ".emu")) \
            if d is not None and d.is_dir() else []
        if not files:
            if client_line(c) == "V3":
                print(f"== DBW presets [{client_line(c)} client]: no throttle presets (XML/dbw holds only "
                      f"autotune.definition, not a preset)")
            continue
        print(f"== DBW throttle presets [{client_line(c) or c.name} client, {d}, {len(files)} file(s)]")
        notes: List[str] = []
        for f in files:
            try:
                line, note = preset_facts(f, clients, ())
            except (ed.ProjectError, ed.DefsError) as e:
                line, note = f"unreadable: {e}", ""
            if keep(f"{f.name} {line}", args.search):
                n += 1
                print(f"{f.name}: {line}")
                if note and note not in notes:
                    notes.append(note)
        print("".join(f"note: {x}\n" for x in notes), end="")
    if n == 0:
        print("no DBW preset (V2 and Classic clients ship XML/DBW/*.emub|*.emu)" + (f" matching '{args.search}'" if args.search else ""))
    return n


def presets_sensors(args, clients: Sequence[Path]) -> int:
    n = 0
    printed: Dict[Tuple[str, str, str], str] = {}
    for c in clients:
        f = ed.ci_path(c, "XML", "Sensors.xml")
        if f is None or not f.is_file():
            continue
        try:
            root = ed.read_xml(f)
        except ed.DefsError as e:
            print(f"{f}: {e}")
            continue
        print(f"== sensor presets [{client_line(c) or c.name} client, {f}]")
        skipped = 0
        for group in root:
            for item in group:
                name = " ".join((item.get("name") or "").split())
                d = item.find("definition")
                vals = dict(d.attrib) if d is not None else {}
                text = ", ".join(f"{k}={v}" for k, v in vals.items())
                key = (group.tag, name, text)
                if key in printed:
                    skipped += 1
                    continue
                printed[key] = c.name
                if keep(f"{group.tag} {name} {text}", args.search):
                    n += 1
                    print(f"{group.tag}: {name}: {text}")
        if skipped:
            print(f"({skipped} entr{'y' if skipped == 1 else 'ies'} identical to a client listed above, not repeated)")
    if n == 0:
        print("no sensor preset" + (f" matching '{args.search}'" if args.search else ""))
    else:
        print("sensor values are written as the file has them; their units are not documented in the file "
              "(temperature sensors: three temperature/value points; injectors and coils: 12 data words, hex)")
    return n


def cmd_presets(args) -> int:
    clients = ed.clients_of(args, "trigger, DBW and sensor presets live in the client folders")
    kinds = [args.kind] if args.kind else ["triggers", "dbw", "sensors"]
    total = 0
    for k in kinds:
        total += {"triggers": presets_triggers, "dbw": presets_dbw, "sensors": presets_sensors}[k](args, clients)
    return 0 if total else 1


# --------------------------------------------------------------------------- command line


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="emublack_basemap.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    ed.add_client_arg(common)
    maps = argparse.ArgumentParser(add_help=False, parents=[common])
    maps.add_argument("--maps", action="append", metavar="DIR", help="folder (searched recursively) or file of base "
                      "maps; repeatable")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("list", parents=[maps], help="every base map with engine facts and its note",
                       epilog="example: emublack_basemap.py list --client ~/EMUBlack/app --maps ~/basemaps")
    s.set_defaults(func=cmd_list)
    s = sub.add_parser("show", parents=[maps], help="one map in full, with its note",
                       epilog="example: emublack_basemap.py show AUDIA3 --client DIR")
    s.add_argument("name", help="file name or a unique part of it")
    s.set_defaults(func=cmd_show)
    s = sub.add_parser("rank", parents=[maps], help="maps ordered by matching engine facts",
                       epilog="example: emublack_basemap.py rank --cylinders 6 --trigger 'missing teeth' "
                              "--firing-order 1-5-3-6-2-4 --injector 440 --client DIR")
    s.add_argument("--cylinders", type=int)
    s.add_argument("--line", choices=ed.LINE_NAMES)
    s.add_argument("--trigger", help="text in the primary trigger type, sensor type or cam pattern")
    s.add_argument("--fueling", help="text in the fueling type, e.g. 'Speed density'")
    s.add_argument("--firing-order", help="cylinder numbers (V3 maps store the order; V2 and Classic do not)")
    s.add_argument("--injector", type=float, help="injector size in cc/min")
    s.add_argument("--top", type=int, default=10)
    s.set_defaults(func=cmd_rank)
    s = sub.add_parser("presets", parents=[common], help="trigger, DBW and sensor presets of the clients",
                       epilog="example: emublack_basemap.py presets --kind triggers --search VW --client DIR")
    s.add_argument("--kind", choices=["triggers", "dbw", "sensors"])
    s.add_argument("--search", help="text in the preset name or its values")
    s.add_argument("--all", action="store_true", help="trigger presets: every value, not the key ones")
    s.set_defaults(func=cmd_presets)
    return ap


def main(argv=None) -> int:
    return ed.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())

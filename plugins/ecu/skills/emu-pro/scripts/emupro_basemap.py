#!/usr/bin/env python3
"""List, describe and rank the EMU PRO base maps and injector presets of a client folder.

Subcommands
  list       [--folder DIR]           every base map: manifest data (engine, ECU variant, firmware,
                                      fueling, required client, add-on devices) and the projects inside
  show       NAME [--folder DIR]      one base map in full: manifest, description, options, and per
                                      project version, variant, cylinders, displacement, firing order
  rank       [--cylinders N] [--fueling PORT|GDI] [--variant 8|16] [--displacement CC]
             [--firing-order 1-5-3-6-2-4] [--engine-type TEXT] [--trigger TEXT] [--text WORD]
                                      base map projects ordered by how many of the given facts match
  injectors  [--search WORD]          injector presets by their description block: part number,
                                      maker, model, engine code, car, equivalent part numbers

--client DIR is the EMU PRO client folder (holds Xml/PRO and Resources), or set EMUPRO_CLIENT.
Base maps are read from <client>/Resources/Content/BASE_MAPS; --folder adds another folder
(the client also keeps base maps in Documents/EMU_PRO/CONTENT, Software Guide p162).

A .emupro-basemap is a zip: manifest.xml, description.td, one or more .emupro projects (zips
themselves), optional .emupropart files (plain XML) and add-on device files (GDI Driver, Gateway
Lite). The manifest's variants attribute and the variant attribute of the project inside can
differ; both are printed, with a line saying that which one the client uses on load is not
documented (Software Guide p7-p8). Base map values are what ECUMaster shipped for one car, not
recommendations.

Injector presets (.emupropreset-Injector) hold their values as <encrypted data>. Only the
description block is readable; this script never tries to decrypt the rest.

Exit codes: 0 ok, 1 nothing matched (show, injectors), 2 bad input, 3 internal error (a bug: please
report the command).
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

sys.dont_write_bytecode = True  # no __pycache__ next to the skill scripts
sys.path.insert(0, str(Path(__file__).resolve().parent))

import emupro_defs as ed  # noqa: E402


ToolError = ed.ToolError
die = ed.die


@dataclass
class ProjectFacts:
    member: str
    version: str = ""
    variant: str = ""
    cylinders: Optional[int] = None
    displacement: Optional[float] = None
    displacement_unit: str = ""
    firing: List[str] = field(default_factory=list)       # option texts (raw values without --client)
    firing_raw: List[Optional[int]] = field(default_factory=list)
    texts: Dict[str, str] = field(default_factory=dict)   # path -> option text
    error: str = ""


@dataclass
class BaseMap:
    file: Path
    manifest: Dict[str, str]
    category: str
    device: Dict[str, str]
    firmware: str
    projects: List[Dict[str, str]]
    options: List[Dict[str, object]]
    light_devices: List[Dict[str, str]]
    description: str
    members: List[str]
    inner: List[str] = field(default_factory=list)     # the .emupro projects inside
    facts: List[ProjectFacts] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.manifest.get("name") or self.file.stem


TEXT_FACTS = {"engine/type": "engine type", "trigger/primary/pattern": "primary trigger",
              "trigger/secondary/pattern": "secondary trigger", "fuel/rail1/type": "rail 1 injection",
              "fuel/rail1/fuelType": "rail 1 fuel"}


def read_basemap(path: Path) -> BaseMap:
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            if "manifest.xml" not in names:
                die(f"{path}: no manifest.xml inside")
            manifest = ed.read_member(z, "manifest.xml", str(path))
            desc_raw = ed.read_member(z, "description.td", str(path)) if "description.td" in names else b""
            inner = ed.basemap_projects(z)
    except (zipfile.BadZipFile, OSError) as error:
        raise ToolError(f"{path}: not a base map zip ({error})") from error
    try:
        root = ed.read_xml(manifest, f"{path}:manifest.xml")
    except ed.DefsError as error:
        die(str(error))
    f = root.find("file")
    master = root.find("masterDevice")
    projects, options = [], []
    if master is not None:
        for project in master.findall("project"):
            for file in project.findall("file"):
                projects.append({**{k: v for k, v in file.attrib.items()}, "project": project.get("name", ""),
                                 "projectVersion": project.get("version", "")})
        for option in master.findall("option"):
            options.append({"name": option.get("name", ""), "help": option.get("help", ""),
                            "files": [(x.get("name", ""), x.get("partFiles", "")) for x in option.findall("file")]})
    light = []
    for dev in root.findall("lightDevice"):
        fw, pr = dev.find("firmware"), dev.find("project")
        light.append({"id": dev.get("id", ""), "name": dev.get("name", ""),
                      "firmware": fw.get("version", "") if fw is not None else "",
                      "firmwareFile": fw.get("file", "") if fw is not None else "",
                      "project": pr.get("file", "") if pr is not None else ""})
    desc = desc_raw.decode("utf-8", "replace").lstrip("\ufeff")
    fw = master.find("firmware") if master is not None else None
    cat = root.find("category")
    return BaseMap(path, dict(f.attrib) if f is not None else {}, cat.get("name", "") if cat is not None else "",
                   dict(master.attrib) if master is not None else {}, fw.get("version", "") if fw is not None else "",
                   projects, options, light, desc, names, inner)


def project_facts(path: Path, member: str, client: Optional[Path]) -> ProjectFacts:
    out = ProjectFacts(member)
    try:
        p = ed.open_project(path, member)
    except ed.ProjectError as error:
        out.error = str(error)
        return out
    out.version, out.variant = p.version, p.variant
    defs = None
    if client is not None:
        try:
            defs = ed.defs_for(client, p)[0]
        except ed.DefsError as error:
            out.error = str(error)
    out.cylinders = p.raw("engine/cylindersCount")
    disp = p.raw("engine/displacement")
    if disp is not None:
        it = defs.item("engine/displacement") if defs else None
        out.displacement = it.display(disp) if it else float(disp)
        out.displacement_unit = it.unit if it else "raw"
    order = p.get("engine/firingOrder")
    if order is not None and order.items is not None:
        used = order.items[:out.cylinders] if out.cylinders else order.items
        plist = defs.paramlist(order.type) if defs else None
        out.firing_raw = [ed.integer(v) for v in used]
        out.firing = [(plist.text(int(v)) if plist and ed.integer(v) is not None else None) or v for v in used]
    for path_id in TEXT_FACTS:
        e = p.get(path_id)
        if e is None or e.value is None:
            continue
        plist = defs.paramlist(e.type) if defs else None
        n = ed.integer(e.value)
        out.texts[path_id] = (plist.text(n) if plist and n is not None else None) or f"{e.value} ({e.type})"
    return out


def find_basemaps(client: Optional[Path], folders: List[str]) -> List[Path]:
    dirs = [client / "Resources/Content/BASE_MAPS"] if client else []
    dirs += [Path(f).expanduser() for f in folders]
    files: List[Path] = []
    for d in dirs:
        if not d.is_dir():
            if d in dirs[:1] and client:
                continue
            die(f"{d}: not a folder")
        files += ed.basemap_files(d)
    if not files:
        die("no .emupro-basemap found; give --client DIR (or EMUPRO_CLIENT) or --folder DIR")
    return files


def load_all(args, with_facts: bool) -> List[BaseMap]:
    client = ed.client_of(args)
    maps = [read_basemap(f) for f in find_basemaps(client, args.folder or [])]
    if with_facts:
        for m in maps:
            m.facts = [project_facts(m.file, member, client) for member in m.inner]
    return maps


def summary(m: BaseMap) -> List[str]:
    mf = m.manifest
    lines = [f"{m.name}  (file {m.file.name})",
             f"  version {mf.get('version', '-')}, category {m.category or '-'}, fueling {mf.get('fueling', '-')}, "
             f"requires client {mf.get('requiresClient', '-')}, created {mf.get('createdAt', '-')}"
             + (f", product code {mf['productCode']}" if mf.get("productCode") else ""),
             f"  ECU: {m.device.get('id', '-')} variants {m.device.get('variants', '-')} (manifest), "
             f"firmware {m.firmware or '-'}"]
    for p in m.projects:
        lines.append(f"  project: {p.get('name', '')} -> {p.get('folder', '') + '/' if p.get('folder') else ''}"
                     f"{p.get('projectName', '')}.emupro" + (f" + parts {p['partFiles']}" if p.get("partFiles") else ""))
    for o in m.options:
        lines.append(f"  option {o['name']}: " + "; ".join(f"{n} ({parts})" for n, parts in o["files"]))
    for d in m.light_devices:
        lines.append(f"  add-on device: {d['name'] or d['id']} firmware {d['firmware'] or '-'}"
                     + (f", project {d['project']}" if d["project"] else ""))
    return lines


def variant_note(m: BaseMap, f: ProjectFacts) -> Optional[str]:
    """One line when the manifest's variants and the project's variant attribute differ."""
    manifest, project = m.device.get("variants", ""), f.variant
    if not manifest or not project or manifest == project:
        return None
    named = f"PRO-{manifest}" if manifest in ("8", "16") else f"variants {manifest}"
    return (f"variant: manifest says {named}, project says variant {project}; which one the client uses on load is "
            f"not documented [pdf: guide p7-p8], check with emupro_project.py check")


def facts_lines(m: BaseMap) -> List[str]:
    out = []
    for f in m.facts:
        if f.error:
            out.append(f"  {f.member}: {f.error}")
            continue
        disp = f"{ed.fmt_number(f.displacement)} {f.displacement_unit}" if f.displacement is not None else "-"
        out.append(f"  {f.member}: project version {f.version}, variant {f.variant or '-'}, "
                   f"{f.cylinders or '-'} cylinders, {disp}")
        note = variant_note(m, f)
        if note:
            out.append(f"    {note}")
        if f.firing:
            out.append(f"    firing order: {', '.join(f.firing)}")
        for path_id, label in TEXT_FACTS.items():
            if path_id in f.texts:
                out.append(f"    {label}: {f.texts[path_id]}")
    return out


def cmd_list(args) -> int:
    maps = load_all(args, with_facts=True)
    for m in maps:
        print("\n".join(summary(m) + facts_lines(m)))
        print()
    print(f"{len(maps)} base map(s). Values in them are what ECUMaster shipped for one car, not recommendations.")
    return 0


def plain_description(text: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\(([^)\s]+)[^)]*\)", r"[image: \1]", text)
    return "\n".join(line.rstrip() for line in text.replace("\t", "    ").splitlines()).strip()


def cmd_show(args) -> int:
    maps = load_all(args, with_facts=True)
    want = args.name.lower()
    hits = [m for m in maps if want in m.name.lower() or want in m.file.name.lower()]
    if not hits:
        print(f"no base map matches '{args.name}'; names: {', '.join(m.name for m in maps)}")
        return 1
    for m in hits:
        print("\n".join(summary(m) + facts_lines(m)))
        print("  files inside: " + ", ".join(m.members))
        print("\ndescription (description.td):")
        print(plain_description(m.description) or "(none)")
        print()
    return 0


def cmd_rank(args) -> int:
    given = {k: v for k, v in vars(args).items()
             if k in ("cylinders", "fueling", "variant", "displacement", "firing_order", "engine_type", "trigger", "text")
             and v is not None}
    if not given:
        die("give at least one fact: --cylinders, --fueling, --variant, --displacement, --firing-order, "
            "--engine-type, --trigger or --text")
    maps = load_all(args, with_facts=True)
    rows = []
    for m in maps:
        for f in m.facts:
            score, notes = 0.0, []

            def mark(ok: Optional[bool], label: str, weight: float = 1.0) -> None:
                nonlocal score
                if ok is None:
                    notes.append(f"{label}: unknown")
                    return
                score += weight if ok else 0
                notes.append(f"{label}: {'yes' if ok else 'no'}")

            if "cylinders" in given:
                mark(f.cylinders == args.cylinders if f.cylinders is not None else None,
                     f"cylinders {f.cylinders if f.cylinders is not None else '-'}")
            if "fueling" in given:
                fueling = m.manifest.get("fueling", "")
                mark(fueling.upper() == args.fueling.upper() if fueling else None, f"fueling {fueling or '-'} (manifest)")
            if "variant" in given:
                variants = {m.device.get("variants", ""), f.variant}
                mark(str(args.variant) in variants if any(variants) else None,
                     f"variant manifest {m.device.get('variants', '-')}, project {f.variant or '-'}")
            if "displacement" in given:
                if f.displacement is None:
                    mark(None, "displacement")
                else:
                    share = max(0.0, 1 - abs(f.displacement - args.displacement) / max(args.displacement, 1))
                    score += share
                    notes.append(f"displacement {ed.fmt_number(f.displacement)} {f.displacement_unit} "
                                 f"({share * 100:.0f}% close)")
            if "firing_order" in given:
                # raw values of the firing order list: value n is 'Cylinder n' [enum: eFiringCylinder]
                try:
                    want = [int(x) for x in re.split(r"[-, ]+", args.firing_order.strip()) if x]
                except ValueError:
                    die(f"--firing-order {args.firing_order!r}: expected cylinder numbers like 1-3-4-2")
                mark(f.firing_raw == want if f.firing_raw else None,
                     f"firing order {'-'.join('?' if v is None else str(v) for v in f.firing_raw) or '-'}")
            if "engine_type" in given:
                t = f.texts.get("engine/type")
                mark(args.engine_type.lower() in t.lower() if t else None, f"engine type {t or '-'}")
            if "trigger" in given:
                t = " / ".join(x for x in (f.texts.get("trigger/primary/pattern"), f.texts.get("trigger/secondary/pattern")) if x)
                mark(args.trigger.lower() in t.lower() if t else None, f"trigger {t or '-'}")
            if "text" in given:
                blob = f"{m.name} {m.description} {f.member}".lower()
                mark(args.text.lower() in blob, f"text '{args.text}'")
            rows.append((score, m, f, notes))
    rows.sort(key=lambda r: -r[0])
    print(f"{len(rows)} base map projects, {len(given)} fact(s) given; score = facts matched "
          f"(displacement counts by closeness)")
    for score, m, f, notes in rows[:args.top]:
        print(f"{score:4.1f}  {m.name} :: {f.member}")
        print("      " + "; ".join(notes))
        note = variant_note(m, f)
        if note:
            print(f"      {note}")
    if ed.client_of(args) is None:
        print("note: no --client: option texts (firing order, engine type, trigger) not looked up")
    print("Base map values are what ECUMaster shipped for one car, not recommendations.")
    return 0


def cmd_injectors(args) -> int:
    client = ed.client_of(args)
    folders = [client / "Resources/Content"] if client else []
    folders += [Path(f).expanduser() for f in (args.folder or [])]
    files = sorted(f for d in folders if d.is_dir() for f in d.glob("*.emupropreset-Injector"))
    if not files:
        die("no .emupropreset-Injector found; give --client DIR or --folder DIR")
    shown = 0
    for path in files:
        try:
            root = ed.read_xml(path)
        except ed.DefsError as error:
            print(f"{path.name}: {error}")
            continue
        d = root.find("description")
        fi = root.find("file")
        if d is None:
            print(f"{path.name}: no description block")
            continue
        equivalents = [e.get("pn", "") for e in d.iter("equivalent")]
        node = d.find("notes")
        notes = " ".join("".join(node.itertext()).split()) if node is not None else ""
        fields = [d.get("pn", ""), d.get("manufacturer", ""), d.get("model", ""), d.get("engineCode", ""),
                  d.get("car", ""), *equivalents, notes]
        if args.search and not any(args.search.lower() in x.lower() for x in fields):
            continue
        shown += 1
        var = root.find("variable")
        enc = var is not None and var.find("encrypted") is not None
        print(f"{d.get('pn', '?')}: {d.get('manufacturer') or '-'} {d.get('model') or '-'}; "
              f"engine {d.get('engineCode') or '-'}; car {d.get('car') or '-'}"
              + (f"; equivalents {', '.join(equivalents)}" if equivalents else "")
              + (f"; notes {notes}" if notes else ""))
        print(f"    file {path.name}, preset version {fi.get('version', '-') if fi is not None else '-'}, "
              f"created {fi.get('createdAt', '-') if fi is not None else '-'}, "
              f"type {var.get('type', '-') if var is not None else '-'}"
              + (", values encrypted" if enc else ""))
    if not shown:
        print(f"no injector preset matches '{args.search}'")
        return 1
    print(f"{shown} preset(s). Flow, dead times and currents are encrypted in the preset files and "
          f"cannot be read here; load the preset in the client to see them.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="emupro_basemap.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    ed.add_client_arg(common)
    common.add_argument("--folder", action="append", metavar="DIR", help="another folder with base maps/presets")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("list", parents=[common], help="all base maps with manifest data and project facts",
                       epilog="example: emupro_basemap.py list --client ~/EMU_PRO/app")
    s.set_defaults(func=cmd_list)
    s = sub.add_parser("show", parents=[common], help="one base map in full, with its description",
                       epilog="example: emupro_basemap.py show S54 --client DIR")
    s.add_argument("name", help="substring of the base map name or file name")
    s.set_defaults(func=cmd_show)
    s = sub.add_parser("rank", parents=[common], help="base map projects ordered by matching engine facts",
                       epilog="example: emupro_basemap.py rank --cylinders 6 --fueling PORT --firing-order 1-5-3-6-2-4 "
                              "--displacement 3200 --client DIR")
    s.add_argument("--cylinders", type=int)
    s.add_argument("--fueling", choices=["PORT", "GDI", "port", "gdi"], help="manifest fueling attribute")
    s.add_argument("--variant", choices=["8", "16"])
    s.add_argument("--displacement", type=float, help="in the project's unit (ccm)")
    s.add_argument("--firing-order", help="cylinder numbers, e.g. 1-5-3-6-2-4 (compared with the raw values of the "
                   "project's firing order list)")
    s.add_argument("--engine-type", help="substring of the engine type option text")
    s.add_argument("--trigger", help="substring of the primary or secondary trigger pattern text")
    s.add_argument("--text", help="word in the name or description")
    s.add_argument("--top", type=int, default=10)
    s.set_defaults(func=cmd_rank)
    s = sub.add_parser("injectors", parents=[common], help="injector presets by their description block",
                       epilog="example: emupro_basemap.py injectors --search B58 --client DIR")
    s.add_argument("--search", help="substring of part number, maker, model, engine code, car or equivalents")
    s.set_defaults(func=cmd_injectors)
    return ap


def main(argv=None) -> int:
    return ed.run_main(build_parser, argv)


if __name__ == "__main__":
    sys.exit(main())

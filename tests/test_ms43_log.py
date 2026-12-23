"""Tests for plugins/ecu/skills/bmw-ms43/scripts/ms43_log.py.

Every log, ADX, XDF and bin here is synthetic, built from the formats. None was recorded from a car
or taken from a definition file, so these tests show the script reads the formats as understood, not
that it was tried on a real log.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/bmw-ms43/scripts"
sys.path.insert(0, str(SCRIPTS))

import ms43_log as ml  # noqa: E402

VE_RPM = [1000, 3000, 5000, 6500]
VE_MAP = [30, 50, 70, 100]
INJ_RPM = [1000, 3000, 5000]
INJ_LOAD = [100, 250, 400, 550]
VE_SCALE = 0.001
HZ = 25


# ---------------------------------------------------------------------------- synthetic XDF and bin

def xdf_item(name, addr, rows, cols, eq="X", x=None, y=None, unit="", constant=False, width=16):
    emb = (f'<EMBEDDEDDATA mmedtypeflags="0x02" mmedaddress="{addr:#x}" mmedelementsizebits="{width}" '
           f'mmedrowcount="{rows}" mmedcolcount="{cols}"/>')
    math_ = f'<MATH equation="{eq}"><VAR id="X"/></MATH>'
    if constant:
        return f'<XDFCONSTANT uniqueid="{addr:#x}"><title>{name}</title>{emb}{math_}</XDFCONSTANT>'
    axes = ""
    for which, link in (("x", x), ("y", y)):
        if link:
            count, uid, axis_unit = link
            axes += (f'<XDFAXIS id="{which}"><units>{axis_unit}</units><indexcount>{count}</indexcount>'
                     f'<embedinfo type="3" linkobjid="{uid:#x}"/></XDFAXIS>')
        else:
            axes += f'<XDFAXIS id="{which}"><indexcount>1</indexcount><LABEL index="0" value="0"/></XDFAXIS>'
    return (f'<XDFTABLE uniqueid="{addr:#x}"><title>{name}</title>{axes}<XDFAXIS id="z">{emb}'
            f'<units>{unit}</units>{math_}</XDFAXIS></XDFTABLE>')


def build_definition(folder, title="MS43X001", ident=b"43X00101", conf_load=0, ve=1.0, full=False, extra=""):
    """A 64 KiB partial image, or a full one, and its XDF: VE tables, one injection table, limiter and constants."""
    image = bytearray(0x10000)
    image[8:16] = ident
    items = []

    def put(addr, values, width=2):
        for k, v in enumerate(values):
            image[addr + k * width:addr + (k + 1) * width] = int(v).to_bytes(width, "little")

    def axis(name, addr, values, unit):
        put(addr, values)
        items.append(xdf_item(name, addr, len(values), 1, unit=unit))

    axis("ldpm_ve_n", 0x100, VE_RPM, "rpm")
    axis("ldpm_ve_map", 0x120, VE_MAP, "kPa")
    axis("ldpm_n_11", 0x140, INJ_RPM, "rpm")
    axis("ldpm_maf_8", 0x160, INJ_LOAD, "mg/stk")
    for k in range(1, 9):
        addr = 0x1000 + 0x40 * k
        put(addr, [round(ve / VE_SCALE)] * 16)
        items.append(xdf_item(f"ip_map_ve_{k}__map__n", addr, 4, 4, f"{VE_SCALE} * X",
                              x=(4, 0x100, "rpm"), y=(4, 0x120, "kPa")))
    put(0x2000, [300] * 12)
    items.append(xdf_item("ip_ti_tco_2_pl_ivvt_1__n__maf", 0x2000, 4, 3, "0.01*X",
                          x=(3, 0x140, "rpm"), y=(4, 0x160, "mg/stk")))
    put(0x2100, [6400, 6528])
    items.append(xdf_item("id_n_max_mt__gear", 0x2100, 2, 1))
    put(0x2200, [conf_load], 1)
    put(0x2201, [147], 1)
    put(0x2202, [98], 1)
    items.append(xdf_item("c_conf_load", 0x2200, 1, 1, constant=True, width=8))
    items.append(xdf_item("c_af_stoich_ron98", 0x2201, 1, 1, "0.1 * X", constant=True, width=8))
    items.append(xdf_item("c_af_stoich_e85", 0x2202, 1, 1, "0.1 * X", constant=True, width=8))
    text = (f'<XDFFORMAT version="1.60"><XDFHEADER><deftitle>{title}</deftitle>'
            f'<BASEOFFSET offset="{0x70000 if full else 0}" subtract="0"/><DEFAULTS lsbfirst="1" signed="0"/></XDFHEADER>'
            + "".join(items) + extra + "</XDFFORMAT>")
    xdf, image_path = folder / "def.xdf", folder / "car.bin"
    xdf.write_text(text, encoding="utf-8")
    image_path.write_bytes(bytes(0x70000 if full else 0) + image)
    return str(xdf), str(image_path)


# ---------------------------------------------------------------------------- synthetic logs

# MS43X001 definition ids, as a CSV export named after them
BASE_ROW = {"Time": 0.0, "N": 3000, "MAP": 50.0, "ACTIVEVE": 4.0, "AFTARGET": 14.7, "Wideband": 1.0, "LAM1": 0.0,
            "LAM2": 0.0, "TIADFAC1": 0.0, "TIADFAC2": 0.0, "TCO": 90.0, "PVS": 20.0, "TIAVG": 5.0, "MAFTI": 250.0}


def rows(seconds=4.0, start=0.0, hz=HZ, **values):
    out = []
    for i in range(int(seconds * hz)):
        r = dict(BASE_ROW, Time=round(start + i / hz, 4))
        r.update({k: (v(i) if callable(v) else v) for k, v in values.items()})
        out.append(r)
    return out


def jitter(value, step=0.002):
    """A live sensor: three neighbouring values with this mean."""
    return lambda i: round(value + (i % 3 - 1) * step, 6)


def chain(*points):
    """Operating points (dicts of rows() arguments) logged one after another."""
    out, start = [], 0.0
    for p in points:
        block = rows(start=start, **p)
        out += block
        start = block[-1]["Time"] + 1 / HZ
    return out


def write_csv(path, data, sep=",", decimal=".", head=None, units=None, title=None):
    keys = list(data[0])
    lines = [title] if title else []
    lines.append(sep.join((head or {}).get(k, k) for k in keys))
    if units:
        lines.append(sep.join(units.get(k, "") for k in keys))
    for r in data:
        lines.append(sep.join(str(r[k]).replace(".", decimal) if isinstance(r[k], float) else str(r[k])
                              for k in keys))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(path)


# ---------------------------------------------------------------------------- synthetic ADX and XDL

ADX = """<ADXFORMAT version="1.01">
<ADXHEADER><DEFAULTS datasizeinbits="8" signed="0" lsbfirst="0"/></ADXHEADER>
<ADXVALUE id="N" idhash="0x1"><flags>0x00000002</flags><parentcmdidhash>0xDAA83ACD</parentcmdidhash>
 <units>Engine Speed (rpm)</units><packetoffset>0x00</packetoffset><sizeinbits>16</sizeinbits>
 <MATH equation="X&amp;8191"><VAR varID="X" type="native"/></MATH></ADXVALUE>
<ADXVALUE id="TIBANK1" idhash="0x2"><parentcmdidhash>0xDAA83ACD</parentcmdidhash>
 <units>Injection Time Bank 1 (ms)</units><packetoffset>0x02</packetoffset><sizeinbits>16</sizeinbits>
 <MATH equation="0.005*X"><VAR varID="X" type="native"/></MATH></ADXVALUE>
<ADXVALUE id="INJDC" idhash="0x3"><parentcmdidhash>0xDAA83ACD</parentcmdidhash>
 <units>Duty (%)</units><packetoffset>0x02</packetoffset>
 <MATH equation="(TI*RPM)/1200"><VAR varID="TI" type="link" linkIDHash="0x2"/>
 <VAR varID="RPM" type="link" linkIDHash="0x1"/></MATH></ADXVALUE>
<ADXVALUE id="LUTIS" idhash="0x4"><parentcmdidhash>0xDAA83ACD</parentcmdidhash><packetoffset>0x04</packetoffset>
 <MATH equation="X&amp;6" lookupidhash="0x9"><VAR varID="X" type="native"/></MATH></ADXVALUE>
<ADXVALUE id="NIS" idhash="0x5"><parentcmdidhash>0xDAA83ACD</parentcmdidhash><packetoffset>0x00</packetoffset>
 <MATH equation="X*I"><VAR varID="X" type="native"/><VAR varID="I" type="link" linkIDHash="0x4"/></MATH></ADXVALUE>
<ADXBITMASK id="PUCSTATE" idhash="0x6"><parentcmdidhash>0xDAA83ACD</parentcmdidhash>
 <packetoffset>0x04</packetoffset><operand>0x00000010</operand><result>0x00000010</result></ADXBITMASK>
<ADXCLISTENPACKET id="DATAREPLY" idhash="0xDAA83ACD"><packetsize>5</packetsize></ADXCLISTENPACKET>
</ADXFORMAT>"""


def xdl_bytes(packets, step_ms=40):
    commands = [(0x11111111, b"DATAREQUEST"), (0xDAA83ACD, b"DATAREPLY")]
    header = 44 + 51 * len(commands)
    out = bytearray(header)
    struct.pack_into("<II", out, 0, 3, header)
    struct.pack_into("<I", out, 40, len(commands))
    for k, (ident, name) in enumerate(commands):
        entry = struct.pack("<I", ident) + name + b"\0"
        out[44 + 51 * k:44 + 51 * k + len(entry)] = entry
    frames = [(0, b"\x12\x05")] + [(1, p) for p in packets]
    for k, (command, payload) in enumerate(frames):
        end = len(out) + 12 + len(payload)
        out += struct.pack("<II", 0 if k == len(frames) - 1 else end, k * step_ms) + bytes([command, 0, 0, 0]) + payload
    return bytes(out)


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ml.main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def json_cli(self, *args, codes=(0,)):
        code, out, err = self.run_cli(*args, "--json")
        self.assertIn(code, codes, err)
        return json.loads(out)


class Formats(Base):
    def test_tunerpro_semicolon_decimal_comma_with_title_and_units(self):
        head = {"Time": "Time", "N": "Engine Speed", "MAP": "Manifold Air Pressure(Calculated)",
                "TCO": "Coolant Temperature"}
        data = [{"Time": i * 0.04, "N": 3000, "MAP": 505.5, "TCO": 90.25} for i in range(30)]
        path = write_csv(self.dir / "tp.csv", data, ";", ",", head, title="TunerPro Engine data log recorded today",
                         units={"Time": "s", "N": "rpm", "MAP": "hPa", "TCO": "C"})
        log = ml.read_log(path)
        self.assertEqual((log.n, log.col("rpm")[0], log.col("clt")[0]), (30, 3000, 90.25))
        self.assertAlmostEqual(log.col("map")[0], 50.55)
        self.assertAlmostEqual(log.time[-1], 29 * 0.04)

    def test_romraider_milliseconds_and_stock_ids(self):
        data = [{"Time (msec)": i * 50, "Engine Speed (rpm)": 2000, "Throttle Body Position (%)": 5.0}
                for i in range(20)]
        log = ml.read_log(write_csv(self.dir / "rr.csv", data))
        self.assertEqual(log.fmt, "RomRaider CSV")
        self.assertAlmostEqual(log.time[-1], 0.95)
        self.assertEqual(sorted(log.keys), ["rpm", "time", "tps"])

    def test_ms43_tuner_iso_time_state_columns_and_text(self):
        data = [{"timestamp_utc": f"2026-03-01T10:00:00.{i:03d}0000+00:00", "sample_index": i, "RPM": 850,
                 "LAMBDA1%": -1.5, "LOADMG/STK": 90.0, "PUCSTATE": "", "faults": "none"} for i in range(0, 400, 40)]
        log = ml.read_log(write_csv(self.dir / "mt.csv", data))
        self.assertEqual(log.fmt, "MS43 Tuner CSV")
        self.assertAlmostEqual(log.time[1] - log.time[0], 0.04, places=4)
        self.assertEqual((log.col("stft1")[0], log.col("load")[0]), (-1.5, 90.0))

    def test_map_override_and_unknown_column(self):
        path = write_csv(self.dir / "a.csv", [{"t": i, "revs": 3000} for i in range(5)])
        data = self.json_cli("stats", path, "--map", "rpm=revs", "--channels", "rpm")
        self.assertEqual(data["stats"][0]["max"], 3000)
        code, _, err = self.run_cli("info", path, "--map", "rpm=nothing")
        self.assertEqual(code, 2)
        self.assertIn("no column", err)

    def test_ambiguous_decimal_comma_is_refused(self):
        path = self.dir / "bad.csv"
        path.write_text("rpm,load\n3000,5,200,1\n3000,6,201,2\n", encoding="utf-8")
        code, _, err = self.run_cli("info", path)
        self.assertEqual(code, 2)
        self.assertIn("decimal", err)

    def test_title_line_with_commas(self):
        path = write_csv(self.dir / "t.csv", rows(1), title="Engine data log recorded on Monday, March 3, 2026, 10:00")
        self.assertEqual(ml.read_log(path).n, HZ)

    def test_one_second_time_stamps_keep_the_real_rate(self):
        data = [dict(r, Time=int(r["Time"])) for r in rows(20)]
        log = ml.read_log(write_csv(self.dir / "s.csv", data))
        self.assertAlmostEqual(log.time[-1], 19.96)
        self.assertTrue(any("spread evenly" in n for n in log.notes))

    def test_joined_logs_are_kept_apart(self):
        log = ml.read_log(write_csv(self.dir / "j.csv", rows(2) + rows(2)))
        self.assertGreater(log.time[50] - log.time[49], 1.5)
        self.assertTrue(any("joined" in n for n in log.notes))

    def test_columns_of_one_name_are_reported(self):
        data = [dict(r, W2=0.7) for r in rows(1)]
        log = ml.read_log(write_csv(self.dir / "d.csv", data, head={"W2": "Wideband"}))
        self.assertEqual(log.col("wb1")[0], 1.0)
        self.assertTrue(any("2 columns are named 'Wideband'" in n for n in log.notes))

    def test_quoted_commas_are_reported(self):
        path = self.dir / "q.csv"
        path.write_text("rpm,load\n" + '"3,000",200\n' * 5, encoding="utf-8")
        self.assertTrue(any("not as thousands" in n for n in ml.read_log(str(path)).notes))

    def test_info_does_not_take_row_filters_it_would_ignore(self):
        with self.assertRaises(SystemExit):
            self.run_cli("info", "x.csv", "--from", "3")

    def test_info_lists_mapping_and_gap(self):
        data = rows(2) + rows(2, start=10.0)
        out = self.json_cli("info", write_csv(self.dir / "g.csv", data))
        self.assertEqual(out["gap_count"], 1)
        self.assertEqual(out["mapping"]["vetable"], "ACTIVEVE")
        self.assertEqual(out["mapping"]["load_ti"], "MAFTI")
        self.assertEqual(out["mapping"]["wb1"], "Wideband")


class Xdl(Base):
    def files(self):
        packets = [struct.pack("<H", 0x2000 | 3000) + struct.pack(">H", 1000) + bytes([0x10 if i == 2 else 0])
                   for i in range(5)]
        log, adx = self.dir / "a.xdl", self.dir / "a.adx"
        log.write_bytes(xdl_bytes(packets))
        adx.write_text(ADX, encoding="utf-8")
        return log, adx

    def test_decode_with_links_masks_endianness_and_skipped_lookups(self):
        log, adx = self.files()
        data = ml.read_log(str(log), str(adx))
        self.assertEqual(data.names, ["Time", "N", "TIBANK1", "INJDC", "PUCSTATE"])
        self.assertEqual(data.col("rpm")[0], 3000)          # LSB first and masked
        self.assertEqual(data.col("ti1")[0], 5.0)           # MSB first
        self.assertEqual(data.col("duty")[0], 12.5)         # linked values
        self.assertEqual(data.col("puc"), [0, 0, 1, 0, 0])
        self.assertAlmostEqual(data.time[-1], 0.16)

    def test_channel_past_the_packet_is_left_out_and_named(self):
        log, adx = self.files()
        extra = ('<ADXVALUE id="VOLTAGEDLS2" idhash="0x7"><parentcmdidhash>0xDAA83ACD</parentcmdidhash>'
                 '<packetoffset>0x04</packetoffset><sizeinbits>16</sizeinbits><MATH equation="X">'
                 '<VAR varID="X" type="native"/></MATH></ADXVALUE></ADXFORMAT>')
        adx.write_text(ADX.replace("</ADXFORMAT>", extra), encoding="utf-8")
        data = ml.read_log(str(log), str(adx))
        self.assertNotIn("VOLTAGEDLS2", data.names)
        self.assertTrue(any("VOLTAGEDLS2" in note and "past" in note for note in data.notes))

    def test_needs_adx_and_matching_adx(self):
        log, adx = self.files()
        self.assertIn("--adx", self.run_cli("info", log)[2])
        adx.write_text(ADX.replace("<packetsize>5<", "<packetsize>9<"), encoding="utf-8")
        code, _, err = self.run_cli("info", log, "--adx", adx)
        self.assertEqual(code, 2)
        self.assertIn("not the one that recorded", err)

    def test_truncated_frame_keeps_earlier_rows(self):
        log, adx = self.files()
        log.write_bytes(log.read_bytes()[:-2])
        data = ml.read_log(str(log), str(adx))
        self.assertEqual(data.n, 4)
        self.assertTrue(any("cut off" in n for n in data.notes))

    def test_unusable_value_width_is_refused(self):
        log, adx = self.files()
        adx.write_text(ADX.replace("<sizeinbits>16<", "<sizeinbits>4096<"), encoding="utf-8")
        code, _, err = self.run_cli("info", log, "--adx", adx)
        self.assertEqual(code, 2)
        self.assertIn("4096 bits", err)
        for text in (ADX.replace('id="N" ', ""), ADX.replace("0xDAA83ACD", "0x1DAA83ACD")):
            adx.write_text(text, encoding="utf-8")
            self.assertEqual(self.run_cli("info", log, "--adx", adx)[0], 2)

    def test_doctype_is_refused(self):
        log, adx = self.files()
        adx.write_text('<!DOCTYPE x [<!ENTITY a "b">]>' + ADX, encoding="utf-8")
        self.assertIn("DTD", self.run_cli("info", log, "--adx", adx)[2])


class Definition(Base):
    def test_axes_from_bin_partial_and_full(self):
        for full in (False, True):
            x = ml.Xdf(*build_definition(self.dir, full=full))
            self.assertEqual(x.table("ip_map_ve_8__map__n").x, VE_RPM)
            self.assertEqual(x.axes("ip_ti_tco_2_pl_ivvt_1__n__maf").y, INJ_LOAD)

    def test_full_definition_with_base_zero(self):
        xdf, image = build_definition(self.dir, full=True)
        text = re.sub(r'mmedaddress="(\w+)"', lambda m: f'mmedaddress="{int(m[1], 16) + 0x70000:#x}"',
                      Path(xdf).read_text(encoding="utf-8")).replace(f'offset="{0x70000}"', 'offset="0"')
        Path(xdf).write_text(text, encoding="utf-8")
        self.assertEqual(ml.Xdf(xdf, image).table("ip_map_ve_1__map__n").y, VE_MAP)

    def test_definition_for_the_other_size_is_refused(self):
        partial = Path(build_definition(self.dir)[1]).read_bytes()
        xdf, image = build_definition(self.dir, full=True)
        Path(image).write_bytes(partial)
        with self.assertRaisesRegex(ml.LogError, "made for a 512K full file"):
            ml.Xdf(xdf, image)

    def test_definition_of_another_version_is_refused(self):
        with self.assertRaisesRegex(ml.LogError, "made for 430056"):
            ml.Xdf(*build_definition(self.dir, title="MS430056", ident=b"43006901"))

    def test_title_without_a_version(self):
        xdf, image = build_definition(self.dir, title="my map")
        path = write_csv(self.dir / "v.csv", rows(4, Wideband=1.04))
        pair = ("--xdf", xdf, "--bin", image)
        notes = self.json_cli("trims", path, *pair)["notes"]
        self.assertTrue(any("names no software version" in n for n in notes))
        code, _, err = self.run_cli("ve", path, *pair)
        self.assertEqual(code, 2)
        self.assertIn("--xdf-is 43X001", err)
        self.assertEqual(len(self.json_cli("ve", path, *pair, "--xdf-is", "43X001")["changes"]), 1)
        self.assertIn("not a version", self.run_cli("ve", path, *pair, "--xdf-is", "mine")[2])
        self.assertIn("its title says", self.run_cli("ve", path, "--xdf", build_definition(self.dir)[0], "--bin", image,
                                                     "--xdf-is", "430069")[2])

    def test_other_load_scale_is_a_warning_and_stops_ve(self):
        # the thresholds that every 430069 and MS43X001 image shares, read at twice their value
        marks = "".join(xdf_item(name, 0x3000 + 2 * k, 1, 1, "2*X", constant=True)
                        for k, name in enumerate(ml.md.LOAD_MARKS))
        xdf, image = build_definition(self.dir, extra=marks)
        data = bytearray(Path(image).read_bytes())
        for k, value in enumerate(ml.md.LOAD_MARKS.values()):
            struct.pack_into("<H", data, 0x3000 + 2 * k, value)
        Path(image).write_bytes(data)
        path, out_file = write_csv(self.dir / "v.csv", rows(4, Wideband=1.04)), self.dir / "c.json"
        pair = ("--xdf", xdf, "--bin", image)
        for command in ("trims", "events"):
            notes = self.json_cli(command, path, *pair, codes=(0, 1))["notes"]
            self.assertTrue(any(n.startswith("WARNING") and "read twice the value" in n for n in notes), command)
        code, _, err = self.run_cli("ve", path, *pair, "--out", out_file)
        self.assertEqual((code, out_file.exists()), (2, False))
        self.assertIn("read twice the value", err)
        out = self.json_cli("ve", path, *pair, "--out", out_file, "--xdf-is", "43X001")
        self.assertTrue(any("read twice the value" in n for n in out["notes"]) and out_file.exists())

    def test_item_whose_equation_uses_another_item(self):
        linked = xdf_item("ip_target", 0x2000, 4, 3, "S*X*0.01", x=(3, 0x140, "rpm"), y=(4, 0x160, "mg/stk"))
        linked = linked.replace('<VAR id="X"/>', f'<VAR id="X"/><VAR id="S" type="link" linkid="{0x2201:#x}"/>')
        x = ml.Xdf(*build_definition(self.dir, extra=linked.replace(f'uniqueid="{0x2000:#x}"', 'uniqueid="0x9000"')))
        self.assertAlmostEqual(x.table("ip_target").data[3][2], 14.7 * 300 * 0.01)

    def test_ambiguous_and_long_names(self):
        extra = xdf_item("ip_twin", 0x3000, 1, 1, constant=True) + xdf_item("ip_twin", 0x3010, 1, 1, constant=True) \
            + xdf_item("id_maf_tab (MAF Hack)", 0x3020, 1, 1, constant=True)
        x = ml.Xdf(*build_definition(self.dir, extra=extra))
        with self.assertRaisesRegex(ml.LogError, "ambiguous"):
            x.item("ip_twin")
        self.assertEqual(x.item("ip_twin@0x3010").address, 0x3010)
        self.assertFalse(x.has("id_maf_tab"))
        self.assertTrue(x.has("id_maf_tab (MAF Hack)"))

    def test_interpolation_weights(self):
        self.assertEqual(ml.weights(VE_MAP, 10), [(0, 1.0)])
        self.assertEqual(ml.weights(VE_MAP, 40), [(0, 0.5), (1, 0.5)])
        self.assertEqual(ml.table_weights(8.0), [(7, 1.0)])
        self.assertEqual([(k, round(w, 2)) for k, w in ml.table_weights(4.3)], [(3, 0.7), (4, 0.3)])


class Units(Base):
    def test_stock_calculated_map_title_is_hpa_even_at_idle(self):
        data = [{"Time": i * 0.04, "Manifold Air Pressure(Calculated)": 340.0} for i in range(10)]
        log = ml.read_log(write_csv(self.dir / "m.csv", data))
        self.assertAlmostEqual(log.col("map")[0], 34.0)

    def read(self, head, **values):
        return ml.read_log(write_csv(self.dir / "u.csv", rows(1, **values), head=head))

    def test_a_column_in_another_unit_is_not_mapped(self):
        log = self.read({"MAFTI": "Engine Load (%)", "Wideband": "Lambda 1 (%)"}, MAFTI=40.0)
        self.assertFalse(log.has("load") or log.has("wb1"))
        self.assertTrue(any("'Engine Load (%)' is not used as load" in n for n in log.notes))

    def test_map_in_bar_and_gauge_pressure(self):
        log = self.read({"MAP": "Manifold Pressure"}, MAP=jitter(0.5))
        self.assertAlmostEqual(log.col("map")[1], 50.0)
        self.assertTrue(any("read as bar" in n and "[assumed]" in n for n in log.notes))
        log = self.read({"MAP": "Manifold Pressure (psig)"}, MAP=-7.4)
        self.assertFalse(log.has("map"))

    def test_coolant_in_fahrenheit(self):
        self.assertAlmostEqual(self.read({"TCO": "Coolant Temperature (\u00b0F)"}, TCO=194.0).col("clt")[0], 90.0)

    def test_trims_as_factors_and_at_the_end_of_the_raw_range(self):
        head = {"LAM1": "STFT 1", "LAM2": "STFT 2", "TIADFAC1": "LTFT1", "TIADFAC2": "LTFT2"}
        log = self.read(head, LAM1=1.04, LAM2=0.98, TIADFAC1=1.0, TIADFAC2=1.0)
        self.assertAlmostEqual(log.col("stft1")[0], 4.0)
        self.assertAlmostEqual(log.col("stft2")[0], -2.0)
        self.assertTrue(any("factors around 1" in n for n in log.notes))
        self.assertEqual(self.read({}, LAM1=1.04, LAM2=1.0, TIADFAC1=1.0, TIADFAC2=1.0).col("stft1")[0], 1.04)
        log = self.read({}, LAM2=-50.0)
        self.assertFalse(any(map(ml.finite, log.col("stft2"))))
        self.assertTrue(any("end of its raw range" in n for n in log.notes))

    def test_gear_without_the_rpm_bits(self):
        data = [dict(r, GEAR=3.22) for r in rows(1)]
        self.assertEqual(ml.read_log(write_csv(self.dir / "g.csv", data)).col("gear")[0], 3)

    def test_round_numbers_keep_their_zeros(self):
        self.assertEqual([ml.fmt(v, 0) for v in (99.99, 100.0, 29.6)], ["100", "100", "30"])


class Filters(Base):
    def test_where_keys_columns_and_rate(self):
        data = chain({"seconds": 1, "N": 2000}, {"seconds": 1, "N": 6000, "PVS": 90.0})
        path = write_csv(self.dir / "a.csv", data)
        out = self.json_cli("stats", path, "-c", "rpm", "--where", 'rpm > 5000 and "PVS" > 50')
        self.assertEqual(out["rows"], HZ)
        self.assertGreater(self.json_cli("stats", path, "-c", "rpm", "--where", "d(pedal) > 40")["rows"], 0)

    def test_no_eval(self):
        path = write_csv(self.dir / "a.csv", rows(1))
        for text in ("__import__('os').system('x')", "rpm.real > 0", "nothing > 1"):
            code, _, err = self.run_cli("stats", path, "--where", text)
            self.assertEqual(code, 2, text)
        with self.assertRaises(ml.LogError):
            ml.compile_eq("__import__('os')")


class Events(Base):
    def events(self, data, *extra):
        xdf, image = build_definition(self.dir)
        path = write_csv(self.dir / "e.csv", data)
        out = self.json_cli("events", path, "--xdf", xdf, "--bin", image, "--all", *extra, codes=(0, 1))
        return out, {e["kind"] for e in out["events"]}

    def test_clean_log_has_no_problem(self):
        data = chain({"Wideband": 1.0}, {"N": 3100})
        for r in data:  # nothing stuck: small noise on the live channels
            k = int(r["Time"] * HZ) % 3
            r.update(MAP=50 + k, MAFTI=250 + k, TIAVG=5 + k / 100, Wideband=1.0 + k / 1000)
        out, kinds = self.events(data)
        self.assertFalse(any(e["problem"] for e in out["events"]), out["events"])

    def test_planted_faults(self):
        data = chain({"seconds": 2}, {"seconds": 1, "N": 6420, "MAFTI": 600.0, "Wideband": 1.2, "PVS": 100.0},
                     {"seconds": 1, "TIAVG": 0.0, "PVS": 0.0}, {"seconds": 1, "TCO": -48.0})
        for i, r in enumerate(data):
            r["IGAKNK3"] = -3.0 if 55 <= i < 60 else 0.0
        data += rows(1, start=30.0, IGAKNK3=0.0)
        out, kinds = self.events(data)
        for kind in ("knock", "lambda", "limiter", "load-axis", "overrun", "tip-in", "sensor", "gap"):
            self.assertIn(kind, kinds)
        knock = next(e for e in out["events"] if e["kind"] == "knock")
        self.assertIn("-3.00 deg", knock["text"])
        self.assertIn("550", next(e for e in out["events"] if e["kind"] == "load-axis")["text"])
        self.assertIn("6400", next(e for e in out["events"] if e["kind"] == "limiter")["text"])

    def test_lean_beyond_the_wideband_range_is_a_problem(self):
        out, kinds = self.events(rows(2, AFTARGET=12.6, PVS=80.0, Wideband=lambda i: 1.45 if i > 25 else 0.86))
        self.assertIn("1.450", next(e for e in out["events"] if e["kind"] == "lambda")["text"])

    def test_air_after_a_fuel_cut_is_no_lambda_problem(self):
        data = chain({"seconds": 2}, {"seconds": 1, "TIAVG": 0.0, "Wideband": 1.5}, {"seconds": 2})
        for r in data[75:85]:
            r["Wideband"] = 1.5
        self.assertNotIn("lambda", self.events(data)[1])

    def test_trims_are_checked_when_the_wideband_reads_on_target(self):
        out, kinds = self.events(rows(3, LAM1=22.0))
        self.assertEqual([e["text"][:18] for e in out["events"] if e["kind"] == "trim"], ["bank 1 trim +22.0%"])

    def test_clipped_load(self):
        out, kinds = self.events(rows(4, N=lambda i: 3000 + 30 * i, MAFTI=lambda i: min(250.0 + 5 * i, 500.0)))
        self.assertIn("500", next(e for e in out["events"] if e["kind"] == "clipped")["text"])

    def test_unknown_kind_is_refused(self):
        path = write_csv(self.dir / "k.csv", rows(2, LAM1=20.0))
        for text in ("trims", "trim,lamda", ""):
            with self.assertRaises(SystemExit) as stop:
                self.run_cli("events", path, "--kind", text)
            self.assertEqual(stop.exception.code, 2)
        self.assertEqual(self.json_cli("events", path, "--kind", "knock, trim", codes=(1,))["counts"], {"trim": 1})

    def test_every_kind_found_is_a_known_kind(self):
        source = Path(ml.__file__).read_text(encoding="utf-8")
        used = set(re.findall(r"ev\.(?:add|where)\(\"([\w-]+)\"", source))
        self.assertEqual(used, set(ml.EVENT_KINDS))

    def test_unusable_wideband_does_not_stop_the_other_checks(self):
        path = write_csv(self.dir / "s.csv", rows(2, LAM1=20.0), head={"Wideband": "Wideband (V)"})
        code, out, _ = self.run_cli("events", path)
        self.assertEqual(code, 1)
        self.assertIn("--wb-volts", out)

    def test_exit_code_and_missing_knock_channel_is_said(self):
        path = write_csv(self.dir / "s.csv", rows(2, Wideband=1.3))
        code, out, _ = self.run_cli("events", path)
        self.assertEqual(code, 1)
        self.assertIn("knock retard not checked", out)
        self.assertIn("rev limiter not checked", out)

    def test_trim_out_of_range_without_wideband(self):
        data = rows(3, LAM1=14.0)
        for r in data:
            r.pop("Wideband")
        out = self.json_cli("events", write_csv(self.dir / "t.csv", data), codes=(1,))
        self.assertIn("trim", out["counts"])


class CommandLine(Base):
    def test_show_json_holds_numbers(self):
        data = rows(1, N=lambda i: 1234.5678 if i else "")
        out = self.json_cli("show", write_csv(self.dir / "s.csv", data), "-c", "rpm,map")
        self.assertEqual(out["rows"][:2], [[0.0, None, 50.0], [0.04, 1234.5678, 50.0]])

    def test_numbers_that_cannot_work_are_refused(self):
        path = write_csv(self.dir / "s.csv", rows(1))
        for args in (("show", "--max-rows", "0"), ("events", "--wb-stoich", "0"), ("events", "--stoich", "-1"),
                     ("trims", "--min-samples", "0"), ("ve", "--ve-table", "0"), ("ve", "--ve-table", "9"),
                     ("info", "--rate", "0"), ("info", "--gap", "nan"), ("events", "--limit-rpm", "inf"),
                     ("ve", "--target-lambda", "0"), ("ve", "--min-samples", "0")):
            with self.assertRaises(SystemExit) as stop:
                self.run_cli(args[0], path, *args[1:])
            self.assertEqual(stop.exception.code, 2, args)
        self.assertEqual(self.run_cli("trims", path, "--rpm-bins", "1000,nan")[0], 2)

    def test_bad_input_is_not_an_internal_error(self):
        cases = {"huge.csv": "Time,N\n" + "9" * 400 + ":00,3000\n0:01,3000\n",
                 "field.csv": "Time,N\n0,3000\n1," + "9" * 140000 + "\n2,3000\n",
                 "late.csv": "Time,N\n" + "0,3000\n" * 60 + "1," + "9" * 140000 + "\n",
                 "empty.csv": "", "header.csv": "Time,N\n", "units.csv": "Time,N\ns,rpm\n"}
        for name, text in cases.items():
            (self.dir / name).write_text(text, encoding="utf-8")
            code, _, err = self.run_cli("info", self.dir / name)
            self.assertEqual((code, err[:6]), (2, "error:"), (name, err))

    def test_a_bug_is_reported_as_internal_error(self):
        path = write_csv(self.dir / "s.csv", rows(1))
        with mock.patch.object(ml, "guess_firmware", side_effect=ValueError("a bug")):
            code, _, err = self.run_cli("info", path)
        self.assertEqual((code, err), (3, "internal error: ValueError: a bug\n"))

    def test_ascii_terminal(self):
        path = write_csv(self.dir / "s.csv", rows(1), head={"TCO": "Coolant Temperature (\u00b0C)"})
        run = subprocess.run([sys.executable, "-B", ml.__file__, "channels", path], capture_output=True,
                             env={**os.environ, "PYTHONIOENCODING": "ascii", "PYTHONUTF8": "0"})
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("(\u00b0C)", run.stdout.decode("utf-8"))


class Trims(Base):
    def test_sum_by_cell_with_ecu_axes(self):
        xdf, image = build_definition(self.dir)
        data = chain({"N": 3000, "MAFTI": 250.0, "LAM1": 4.0, "LAM2": 6.0, "TIADFAC1": 2.0, "TIADFAC2": 2.0},
                     {"N": 5000, "MAFTI": 400.0, "LAM1": -3.0, "LAM2": -3.0},
                     {"N": 5000, "MAFTI": 400.0, "LAM1": 20.0, "TIAVG": 0.0})  # fuel cut: not averaged
        out = self.json_cli("trims", write_csv(self.dir / "t.csv", data), "--xdf", xdf, "--bin", image,
                            "--table", "ip_ti_tco_2_pl_ivvt_1__n__maf")
        cells = {(c["load"], c["rpm"]): c["trim"] for c in out["cells"]}
        self.assertAlmostEqual(cells[250, 3000], 7.0)
        self.assertAlmostEqual(cells[400, 5000], -3.0)
        self.assertEqual(out["load_channel"], "load_ti")

    def bins(self, data, *extra, codes=(0,)):
        return self.json_cli("trims", write_csv(self.dir / "t.csv", data), "--rpm-bins", "1000,3000", "--load-bins",
                             "100,250", *extra, codes=codes)

    def test_banks_that_cancel_are_reported(self):
        out = self.bins(rows(2, LAM1=15.0, LAM2=-15.0))
        self.assertAlmostEqual(out["cells"][0]["trim"], 0.0)
        self.assertTrue(any("bank 1 mean +15.0%, bank 2 -15.0%" in n for n in out["notes"]))

    def test_one_bank_in_open_loop_is_not_averaged_in(self):
        data = [dict(r, LAMCTRL1=1, LAMCTRL2=0 if r["Time"] < 1 else 1) for r in rows(2, LAM1=10.0)]
        for r in data:
            r["LAM2"] = 10.0 * r["LAMCTRL2"]
        out = self.bins(data)
        self.assertEqual((out["cells"][0]["trim"], out["rejected"]["lambda control off"]), (10.0, HZ))

    def test_trim_at_its_limit_and_rows_past_the_axis(self):
        out = self.bins(rows(2, LAM1=28.0, LAM2=28.0, MAFTI=600.0))
        self.assertTrue(any("at its limit" in n for n in out["notes"]))
        self.assertTrue(any("above the last breakpoint 250" in n for n in out["notes"]))

    def test_load_channel_follows_the_table(self):
        log = ml.read_log(write_csv(self.dir / "l.csv", [dict(r, MAFIGA=200.0, MAFIVVT=210.0) for r in rows(1)]))
        for axis, table, key in (("ldpm_maf_iga_2", "ip_iga_ron98_pl__n__maf", "load_ign"),
                                 ("ldpm_maf_12_1", "ip_igab__n__maf", "load_ign"),
                                 ("ldpm_maf_8", "ip_ti_tco_2_pl_ivvt_1__n__maf", "load_ti"),
                                 ("ldpm_maf_ivvt_2", "ip_cam_sp_ron98_in_pl__n__maf_ivvt", "load_ivvt")):
            self.assertEqual(ml.load_key(log, "maf", axis, table), (key, ""))
        key, note = ml.load_key(log, "maf", "ldpm_maf_5", "ip_fac_knk_0__n__maf")
        self.assertIn("[assumed]", note)

    def test_map_table_without_map_in_the_log(self):
        data = [{k: v for k, v in r.items() if k != "MAP"} for r in rows(2)]
        xdf, image = build_definition(self.dir)
        code, _, err = self.run_cli("trims", write_csv(self.dir / "t.csv", data), "--xdf", xdf, "--bin", image)
        self.assertEqual(code, 2)
        self.assertIn("needs the manifold pressure", err)

    def test_bins_without_definition_are_labelled(self):
        path = write_csv(self.dir / "t.csv", rows(2, LAM1=1.0))
        code, out, err = self.run_cli("trims", path)
        self.assertEqual(code, 0, err)
        self.assertIn("NOT the ECU's axes", out)

    def test_histogram(self):
        path = write_csv(self.dir / "h.csv", chain({"N": 3000, "IAT": 30.0}, {"N": 5000, "IAT": 50.0}))
        out = self.json_cli("histogram", path, "IAT", "--rpm-bins", "3000,5000", "--load-bins", "250", "--stat", "max")
        self.assertEqual([c["value"] for c in out["cells"]], [30.0, 50.0])


class Ve(Base):
    def ve(self, data, *extra, definition=None, codes=(0,)):
        xdf, image = definition or build_definition(self.dir)
        path = write_csv(self.dir / "v.csv", data)
        return self.json_cli("ve", path, "--xdf", xdf, "--bin", image, *extra, codes=codes)

    def test_lean_reading_raises_the_active_table_and_writes_changes(self):
        out_file = self.dir / "changes.json"
        out = self.ve(rows(4, ACTIVEVE=3.0, Wideband=1.04), "--out", out_file)
        self.assertEqual([c["name"] for c in out["changes"]], ["ip_map_ve_3__map__n"])
        self.assertEqual(out["changes"][0]["cells"], [{"row": 1, "col": 1, "value": 1.04}])
        written = json.loads(out_file.read_text(encoding="utf-8"))
        self.assertEqual(set(written), {"title", "changes"})
        self.assertEqual(set(written["changes"][0]), {"name", "cells", "reason"})

    def test_fractional_table_is_split(self):
        out = self.ve(rows(4, ACTIVEVE=4.25, Wideband=1.03))
        samples = {c["table"]: c["samples"] for c in out["cells"]}
        self.assertAlmostEqual(samples["ip_map_ve_4__map__n"] / samples["ip_map_ve_5__map__n"], 3.0)

    def test_trims_count_and_cap(self):
        out = self.ve(rows(4, Wideband=1.0, LAM1=3.0, LAM2=3.0, TIADFAC1=1.0, TIADFAC2=1.0))
        self.assertAlmostEqual(out["cells"][0]["factor"], 1.04)
        out = self.ve(rows(4, Wideband=jitter(1.2)))
        self.assertEqual(out["cells"][0]["new"], 1.05)
        self.assertTrue(any("cap" in n for n in out["notes"]))

    def test_wideband_delay(self):
        # the reading lags 0.2 s: each point shows the previous point's error for its first 5 samples
        lean = rows(4, Wideband=1.04)
        rich = rows(4, start=4.0, MAP=70.0, Wideband=lambda i: 1.04 if i < 5 else 0.96)
        out = self.ve(lean + rich, "--delay", "0.2")
        factors = {c["map_kpa"]: c["factor"] for c in out["cells"]}
        self.assertAlmostEqual(factors[50], 1.04, places=4)
        self.assertAlmostEqual(factors[70], 0.96, places=4)

    def test_volts_and_afr_target(self):
        data = rows(4, AFTARGET=13.23, Wideband=0.9)  # target lambda 0.9; 0.9 x 14.7 = 13.23 AFR
        for r in data:
            r["LSDOWNINPUT1"] = round((13.23 * 1.03 - 10.0) / 2.0, 6)
            del r["Wideband"]
        out = self.ve(data, "--wb-volts", "10,2", "--wb-unit", "afr")
        self.assertAlmostEqual(out["cells"][0]["factor"], 1.03, places=4)

    def test_volts_without_scaling_are_refused(self):
        xdf, image = build_definition(self.dir)
        path = write_csv(self.dir / "v.csv", rows(2), head={"Wideband": "Wideband (V)"})
        code, _, err = self.run_cli("ve", path, "--xdf", xdf, "--bin", image)
        self.assertEqual(code, 2)
        self.assertIn("--wb-volts", err)

    def test_trims_source_needs_no_wideband(self):
        data = rows(4, LAM1=-4.0, LAM2=-4.0)
        for r in data:
            del r["Wideband"]
        out = self.ve(data, "--source", "trims")
        self.assertAlmostEqual(out["cells"][0]["factor"], 0.96)

    def test_too_few_samples_and_axis_overrun(self):
        out = self.ve(rows(0.4))
        self.assertEqual(out["changes"], [])
        out = self.ve(rows(4, Wideband=jitter(1.0)) + rows(4, start=4.0, MAP=130.0, Wideband=jitter(1.0)))
        self.assertIn("MAP above the last breakpoint 100 kPa", out["rejected"])

    def test_maf_mode_refused_and_inputs_protected(self):
        xdf, image = build_definition(self.dir, conf_load=1)
        path = write_csv(self.dir / "v.csv", rows(4, Wideband=1.04))
        code, _, err = self.run_cli("ve", path, "--xdf", xdf, "--bin", image)
        self.assertEqual(code, 2)
        self.assertIn("c_conf_load", err)
        code, _, err = self.run_cli("ve", path, "--xdf", xdf, "--bin", image, "--allow-maf", "--out", image, "--force")
        self.assertEqual(code, 2)
        self.assertIn("replace an input", err)

    def test_existing_out_needs_force(self):
        out_file = self.dir / "c.json"
        out_file.write_text("keep", encoding="utf-8")
        xdf, image = build_definition(self.dir)
        path = write_csv(self.dir / "v.csv", rows(4, Wideband=1.04))
        code, _, err = self.run_cli("ve", path, "--xdf", xdf, "--bin", image, "--out", out_file)
        self.assertEqual((code, out_file.read_text(encoding="utf-8")), (2, "keep"), err)

    def ve_error(self, data, *extra):
        xdf, image = build_definition(self.dir)
        code, _, err = self.run_cli("ve", write_csv(self.dir / "v.csv", data), "--xdf", xdf, "--bin", image, *extra)
        self.assertEqual(code, 2)
        return err

    def volts(self, bank1, bank2, **values):
        """Rows as MS43X001 always logs them: both rear inputs, wired or not."""
        data = rows(4, **values)
        for i, r in enumerate(data):
            del r["Wideband"]
            r.update(LSDOWNINPUT1=bank1(i), LSDOWNINPUT2=bank2(i))
        return data

    VOLTS = ("--wb-volts", "10,2", "--wb-unit", "afr")

    def test_direction_of_every_part(self):
        for lam, short, learned, factor in ((1.02, 0.0, 0.0, 1.02), (0.98, 0.0, 0.0, 0.98), (1.0, 3.0, 0.0, 1.03),
                                            (1.0, -3.0, 0.0, 0.97), (1.0, 0.0, 3.0, 1.03), (0.98, 3.0, 1.0, 0.98 * 1.04)):
            out = self.ve(rows(4, Wideband=lam, LAM1=short, LAM2=short, TIADFAC1=learned, TIADFAC2=learned))
            self.assertAlmostEqual(out["cells"][0]["factor"], factor, places=4)
            self.assertEqual(out["cells"][0]["new"] > 1, factor > 1)

    def test_one_step_finds_the_true_ve(self):
        # the table asks for 1.0, the engine needs 1.12; target lambda 0.9, the trims already add 6 + 2 %
        lam = 0.9 * 1.12 / 1.08
        out = self.ve(rows(4, AFTARGET=13.23, Wideband=lam, LAM1=6.0, LAM2=6.0, TIADFAC1=2.0, TIADFAC2=2.0),
                      "--max-change", "20")
        self.assertAlmostEqual(out["cells"][0]["new"], 1.12, places=3)
        self.assertTrue(any("clear the adaptations" in n for n in out["notes"]))

    def test_row_is_map_and_col_is_rpm(self):
        cell = self.ve(rows(4, N=5000, MAP=50.0, Wideband=1.03))["changes"][0]["cells"][0]
        self.assertEqual((cell["row"], cell["col"]), (VE_MAP.index(50), VE_RPM.index(5000)))

    def test_open_second_input_is_left_out(self):
        out = self.ve(self.volts(jitter(2.35), lambda i: 0.0), *self.VOLTS)
        self.assertAlmostEqual(out["cells"][0]["factor"], 1.0, places=3)
        self.assertTrue(any("bank 2" in n and "left out" in n for n in out["notes"]))

    def test_dead_wideband_is_refused(self):
        self.assertIn("no usable wideband", self.ve_error(self.volts(lambda i: 0.0, lambda i: 0.0), *self.VOLTS))
        moving = rows(8, N=lambda i: 3000 + 10 * i, Wideband=0.96)
        self.assertIn("never changes", self.ve_error(moving))

    def test_narrowband_on_the_second_input_is_refused(self):
        narrow = self.volts(jitter(2.35), lambda i: 0.1 if i % 2 else 0.8)
        self.assertIn("--bank 1", self.ve_error(narrow, *self.VOLTS))
        self.assertAlmostEqual(self.ve(narrow, *self.VOLTS, "--bank", "1")["cells"][0]["factor"], 1.0, places=3)

    def test_volts_scaling_on_a_lambda_column_is_refused(self):
        path_rows = [dict(r, Lambda=jitter(1.0)(i)) for i, r in enumerate(rows(4))]
        for r in path_rows:
            del r["Wideband"]
        self.assertIn("leave --wb-volts out", self.ve_error(path_rows, *self.VOLTS))

    def test_each_wideband_goes_with_its_own_trims(self):
        data = [dict(r, W2=1.0) for r in rows(4, Wideband=1.04, LAM1=0.0, LAM2=4.0)]
        out = self.json_cli("ve", write_csv(self.dir / "v.csv", data, head={"Wideband": "Lambda 1", "W2": "Lambda 2"}),
                            *sum(zip(("--xdf", "--bin"), build_definition(self.dir)), ()))
        self.assertAlmostEqual(out["cells"][0]["factor"], 1.04)
        data = rows(4, LAM1=4.0, LAM2=0.0)
        self.assertAlmostEqual(self.ve(data)["cells"][0]["factor"], 1.04)
        self.assertAlmostEqual(self.ve(data, "--bank", "avg")["cells"][0]["factor"], 1.02)

    def test_target_column_is_read_by_the_size_of_its_numbers(self):
        for name, value in (("Target AFR", 1.0), ("Lambda Target", 14.7)):
            xdf, image = build_definition(self.dir)
            path = write_csv(self.dir / "v.csv", rows(4, AFTARGET=value), head={"AFTARGET": name})
            out = self.json_cli("ve", path, "--xdf", xdf, "--bin", image)
            self.assertAlmostEqual(out["cells"][0]["factor"], 1.0)
            self.assertTrue(any("size of its numbers" in n for n in out["notes"]))
        self.assertIn("--stoich", self.ve_error(rows(4, AFTARGET=9.0)))
        self.assertIn("not a lambda", self.ve_error(rows(4), "--target-lambda", "12.6"))

    def test_wideband_at_the_end_of_its_range(self):
        out = self.ve(rows(8, Wideband=lambda i: 1.3 if i >= 100 else jitter(1.0)(i)))
        self.assertAlmostEqual(out["cells"][0]["factor"], 1.0, places=3)
        self.assertTrue(any("end of its range" in n for n in out["notes"]))

    def test_overrun_without_a_flag_or_injection_time(self):
        data = chain({"seconds": 4, "Wideband": jitter(1.0)},
                     {"seconds": 4, "PVS": 0.0, "MAP": 30.0, "Wideband": jitter(1.25)})
        for r in data:
            del r["TIAVG"]
        out = self.ve(data)
        self.assertEqual([c["map_kpa"] for c in out["cells"]], [50])
        self.assertTrue(any("closed pedal" in n for n in out["notes"]))

    def test_missing_coolant_is_said(self):
        data = rows(4)
        for r in data:
            del r["TCO"]
        self.assertTrue(any("coolant temperature not logged" in n for n in self.ve(data)["notes"]))

    def test_far_neighbour_is_left_alone(self):
        out = self.ve(rows(60, N=1100, Wideband=jitter(1.04)))  # 5 % of the way to 3000 rpm, many rows
        self.assertEqual({c["rpm"] for c in out["cells"]}, {1000})

    def test_dead_or_clipped_map(self):
        ramp = {"N": lambda i: 3000 + 10 * i, "Wideband": jitter(1.03)}
        self.assertIn("never changes", self.ve_error(rows(8, **ramp)))
        out = self.ve(rows(8, MAP=lambda i: 90.0 if i < 50 else 106.0, **{**ramp, "MAFTI": 250.0}), "--over-axis", "10")
        self.assertGreater(out["rejected"]["MAP flat at its highest value"], 100)

    def test_rev_limiter_rows_are_left_out(self):
        self.assertIn("at the rev limiter", self.ve_error(rows(4, N=6500, Wideband=1.05)))

    def test_trims_source_leaves_enrichment_and_open_loop_out(self):
        data = rows(4, AFTARGET=12.6, TIADFAC1=6.0, TIADFAC2=6.0)
        self.assertIn("target is not lambda 1", self.ve_error(data, "--source", "trims"))
        self.assertIn("open loop", self.ve_error(rows(4, TIADFAC1=6.0, TIADFAC2=6.0), "--source", "trims"))

    def test_log_without_the_ve_channel_is_questioned(self):
        data = rows(4)
        for r in data:
            del r["ACTIVEVE"]
        self.assertIn("active VE table is not logged", self.ve_error(data))
        self.assertTrue(any("MS43X001" in n and "WARNING" in n for n in self.ve(data, "--ve-table", "8")["notes"]))

    def test_definition_maximum_never_lowers_a_cell(self):
        xdf, image = build_definition(self.dir)
        text = Path(xdf).read_text(encoding="utf-8")
        at = text.index("ip_map_ve_4__map__n")
        text = text[:at] + text[at:].replace('<XDFAXIS id="z">', '<XDFAXIS id="z"><max>0.5</max>', 1)
        Path(xdf).write_text(text, encoding="utf-8")
        out = self.ve(rows(4, Wideband=1.04), definition=(xdf, image))
        self.assertEqual((out["cells"][0]["new"], out["changes"]), (1.0, []))


if __name__ == "__main__":
    unittest.main()

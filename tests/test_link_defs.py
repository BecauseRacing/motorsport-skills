"""Tests for link_defs.py, and the generators of synthetic Link files that the other link tests use.

No vendor or third-party file is used: CSV exports, native logs and .lte tables are built here in the layout
described in logging-2.md and pclink-2.md.
"""

from __future__ import annotations

import contextlib
import io
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the skill's scripts folder
SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/link-g4x-g5/scripts"
sys.path.insert(0, str(SCRIPTS))

import link_defs as ld  # noqa: E402


def csv_bytes(times, channels, title="PC Datalog - test", time_name="File Time", padding=True, delim=",", details=(),
              newline="\n", encoding="utf-8", comma=False):
    """channels: list of (name, unit, values). The layout of a PCLink export, every cell quoted."""
    def line(cells):
        return delim.join(f'"{c}"' for c in cells) + newline

    def num(v):
        text = str(v)
        return text.replace(".", ",") if comma else text
    pad = [("", "", [0] * len(times))] if padding else []
    cols = pad + list(channels)
    out = line(["Name", title]) + "".join(line(d) for d in details)
    out += line([time_name] + [c[0] for c in cols]) + line(["s"] + [c[1] for c in cols]) + newline
    for i, t in enumerate(times):
        out += line([num(t)] + [num(c[2][i]) for c in cols])
    return out.encode(encoding)


def native_bytes(channels, markers=(("Record Start", 0.0, 0),), ecu="G5 Test ECU", firmware="7.8.2"):
    """channels: list of (id, name, unit, is_quantity, period, [(t, v), ..]). The block layout of a .llg5."""
    def put(block, off, text):
        raw = text.encode("utf-16-le")
        block[off:off + len(raw)] = raw

    def head(size, tag):
        b = bytearray(size)
        struct.pack_into("<I", b, 0, size)
        b[4:7] = tag
        return b
    lf = head(0xD7, b"lf3")
    struct.pack_into("<I", lf, 7, len(channels))
    struct.pack_into("<I", lf, 0xD3, len(markers))
    det = head(0x1C27, b"ld2")
    put(det, 0x25F, ecu)
    put(det, 0x183F, firmware)
    put(det, 0x1907, "7.8.2.1")
    out = bytes(lf + det)
    for name, t, kind in markers:
        b = head(0x1B1, b"lm1")
        b[7] = kind
        put(b, 8, name)
        struct.pack_into("<d", b, 0xD0, t)
        out += bytes(b)
    for cid, name, unit, quantity, period, pairs in channels:
        b = head(0x285, b"ds3")
        struct.pack_into("<I", b, 7, len(pairs))
        struct.pack_into("<I", b, 0xD3, cid)
        put(b, 0xD7, name)
        put(b, 0x19F, unit)
        b[0x267] = 1 if quantity else 0
        struct.pack_into("<d", b, 0x26C, period)
        out += bytes(b) + b"".join(struct.pack("<ff", t, v) for t, v in pairs)
    return out


def lte_text(xs, ys, cells, x_id=1000, y_id=1091, x_pad=0, y_pad=0, newline="\r\n", one_line=True):
    """cells: rows of numbers or of ready texts."""
    def join(v):
        return ",".join(x if isinstance(x, str) else ld.fmt(x, 6) for x in v)
    attrs = [f'XAxisFunction="{x_id}"', f'YAxisFunction="{y_id}"', f'ColumnCount="{len(xs)}"',
             f'CellValues="{join(v for row in cells for v in row)}"',
             f'XAxisValues="{join(list(xs) + [xs[-1]] * x_pad)}"',
             f'YAxisValues="{join(list(ys) + [ys[-1]] * y_pad) if ys else ""}"', 'TableLockedToFocused="false"/>']
    gap = " " if one_line else newline + "\t\t"
    return newline.join(['<?xml version="1.0"?>', '<LinkStorage Version="100" Type=".lte">',
                         "\t<LinkTableImportExportInfoV2" + gap + gap.join(attrs), "</LinkStorage>", ""])


def run_tool(module, *args):
    """(exit code, stdout, stderr) of a script's main()."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = module.main([str(a) for a in args])
        except SystemExit as e:      # argparse
            code = e.code
    return code, out.getvalue(), err.getvalue()


class FolderTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def file(self, name, data):
        path = self.dir / name
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return path


TIMES = [round(k * 0.025 - 0.05, 3) for k in range(40)]


class CsvTest(FolderTest):
    def channels(self):
        n = len(TIMES)
        return [("Engine Speed", "RPM", [1000 + k for k in range(n)]), ("MAP", "psi", [14.5] * n),
                ("ECT", "°F", [212] * n), ("MAP Limit", "", [0] * n), ("MAP Limit", "psi", [26.1] * n),
                ("An Volt 3 - MAP", "", [1] * n), ("An Volt 3 - MAP", "V", [2.5] * n),
                ("CL Lambda  Fuel  Corr.", "%", [1.5] * n), ("Ignition Angle", " BTDC", [20] * n),
                ("Bus Off", "", [0] * n), ("Bus Off", "", [1] * n)]

    def test_layout_units_and_duplicate_names(self):
        log = ld.read_log(self.file("a.csv", csv_bytes(TIMES, self.channels())))
        self.assertEqual((log.n, len(log.channels)), (40, 11))          # the unnamed padding column is left out
        self.assertAlmostEqual(log.time[0], -0.05)
        self.assertEqual(log.find("ign").unit, "BTDC")
        self.assertEqual(log.held(log.find("cl"))[0], 1.5)              # double spaces in the heading
        self.assertAlmostEqual(log.in_base(log.find("map"))[0], 99.974, 2)
        self.assertAlmostEqual(log.in_base(log.find("ect"))[0], 100.0)
        self.assertEqual(log.held(log.find("MAP Limit"))[0], 26.1)      # the one with a unit
        self.assertEqual(log.held(log.find("MAP Limit#state"))[0], 0)
        self.assertEqual(log.find("An Volt 3").unit, "V")
        self.assertEqual([log.held(log.find(f"Bus Off#{k}"))[0] for k in (1, 2)], [0, 1])   # name and unit both equal

    def test_channel_matching(self):
        log = ld.read_log(self.file("a.csv", csv_bytes(TIMES, self.channels())))
        self.assertEqual(log.find("engine sp", loose=True).name, "Engine Speed")
        self.assertIsNone(log.find("engine sp"))
        self.assertIsNone(log.find("no such channel"))
        with self.assertRaisesRegex(ld.ToolError, "fits 2 channels"):
            ld.find([ld.Channel("Lambda 1", "", [], []), ld.Channel("Lambda 2", "", [], [])], "lamb", loose=True)

    def test_selector_of_a_kind_that_is_not_logged(self):
        value, state = ld.Channel("MAP Limit", "kPa", [], []), ld.Channel("MAP Limit", "", [], [])
        other = ld.Channel("MAP Limit Active Table", "", [], [])
        for chans, key in (([state], "MAP Limit#value"), ([value], "MAP Limit#state"), ([other], "MAP Limit#value")):
            self.assertIsNone(ld.find(chans, key, loose=True), key)
        self.assertIs(ld.find([value, state], "map limit#state", loose=True), state)

    def test_prefix_of_a_name_logged_twice(self):
        value, state = ld.Channel("MAP Limit", "kPa", [], []), ld.Channel("MAP Limit", "", [], [])
        second = ld.Channel("MAP Limit", "psi", [], [])
        for chans in ([value, state], [state, value], [value, second, state]):
            for key in ("MAP Limit", "map lim"):
                self.assertIs(ld.find(chans, key, loose=True), value, key)

    def test_absent_channel_is_absent(self):
        chans = [ld.Channel(n, "", [], []) for n in ("MAP Limit", "Fuel Pressure Target", "Lambda 1 Status")]
        for key in ("map", "MAP", "Fuel Pressure", "lambda1", "bap", "gear"):
            self.assertIsNone(ld.find(chans, key), key)
        self.assertIsNone(ld.find(chans, "map", loose=True))

    def test_dialects(self):
        for kind in ({"delim": ";", "comma": True}, {"newline": "\r\n"}, {"encoding": "utf-16"}, {"padding": False},
                     {"details": (("ECU", "G4X Test"), ("Serial Number", "1"))}):
            with self.subTest(kind):
                log = ld.read_log(self.file("d.csv", csv_bytes(TIMES, self.channels()[:3], **kind)))
                self.assertAlmostEqual(log.held(log.find("map"))[0], 14.5)
                self.assertAlmostEqual(log.time[1], -0.025)

    def test_section_time_that_starts_again_is_cut(self):
        times = [0, 0.1, 0.2, 0, 0.1, 0.2]
        log = ld.read_log(self.file("s.csv", csv_bytes(times, [("Engine Speed", "RPM", range(6))], time_name="Section Time")))
        self.assertEqual(log.piece, [0, 0, 0, 1, 1, 1])
        self.assertTrue(all(b > a for a, b in zip(log.time, log.time[1:])))
        self.assertIn("starts again", log.notes[0])

    def test_degree_sign_of_windows_text(self):
        data = csv_bytes(TIMES, [("ECT", "°C", [88] * 40), ("IAT", "°F", [77] * 40)], encoding="cp1252")
        log = ld.read_log(self.file("w.csv", data))
        self.assertEqual((log.details["encoding"], log.find("ect").unit, log.find("iat").quantity),
                         ("CP1252", "°C", "temperature"))
        data = csv_bytes(TIMES, [("ECT", "C", [88] * 40), ("エンジン回転数", "RPM", [900] * 40)],
                         encoding="shift_jis")
        self.assertEqual(ld.read_log(self.file("j.csv", data)).channels[1].name, "エンジン回転数")

    def test_decimal_comma_with_a_first_row_of_whole_numbers(self):
        for delim in (";", ","):
            data = csv_bytes([0, 0.025, 0.05], [("MAP", "kPa", [100, 100.5, 101.5])], delim=delim, comma=True)
            log = ld.read_log(self.file("c.csv", data))
            self.assertEqual(list(log.held(log.find("map"))), [100, 100.5, 101.5])

    def test_unreadable_time_is_refused(self):
        for bad in ("", "abc"):
            data = csv_bytes([0, bad, 0.05], [("MAP", "kPa", [1, 2, 3])])
            with self.assertRaisesRegex(ld.ToolError, "time column"):
                ld.read_log(self.file("t.csv", data))

    def test_free_air_in_afr_is_not_damage(self):
        n = 400
        lean = [147.0 if 100 < k < 200 else 14.7 for k in range(n)]
        times = [k / 20 for k in range(n)]
        chans = [("Engine Speed", "RPM", [3000] * n)] + [(f"Lambda {k}", "AFR", lean) for k in ("1", "2", "Avg")]
        log = ld.read_log(self.file("l.csv", csv_bytes(times, chans)))
        self.assertEqual((log.n, log.notes), (n, []))
        chans = [(name, "Lambda", [900 if 100 < k < 200 else 1 for k in range(n)]) for name in ("Lambda 1", "Lambda 2", "Lambda Avg")]
        self.assertEqual(ld.read_log(self.file("l.csv", csv_bytes(times, chans))).n, n)       # one witness, not three
        pair = [(name, "%", [900 if k > 100 else 1 for k in range(n)]) for name in ("TPS (Main)", "APS (Main)", "% Fuel Cut", "% Ignition Cut")]
        self.assertEqual(ld.read_log(self.file("l.csv", csv_bytes(times, pair))).n, n)        # two witnesses

    def test_refusals(self):
        for name, data, text in (("a.csv", b"x,y,z\n1,2,3\n", "File Time"), ("b.csv", b"", "no header row"),
                                 ("t.pcl5", b"\x01\x02", "G5 tune file"), ("t.pclx", b"\x01", "G4X tune file"),
                                 ("t.lcs", b"\x01", "Streams tab"), ("e.llg5", b"\x09" * 50, "not a Link log")):
            with self.subTest(name), self.assertRaisesRegex(ld.ToolError, text):
                ld.read_log(self.file(name, data))

    def test_unit_is_never_guessed(self):
        c = ld.Channel("MAP", "", [0], [1])
        with self.assertRaisesRegex(ld.ToolError, "not guessed"):
            ld.need(c, "pressure")

    def test_metric_leaves_afr(self):
        path = self.file("m.csv", csv_bytes(TIMES, self.channels() + [("Lambda 1", "AFR", [14.7] * 40)]))
        log = ld.read_log(path, metric=True)
        self.assertEqual((log.find("map").unit, log.find("lambda1").unit), ("kPa", "AFR"))
        self.assertIn("stoichiometric", " ".join(log.notes))


class NativeTest(FolderTest):
    def test_channels_with_their_own_times(self):
        data = native_bytes([(1000, "Engine Speed", "RPM", False, 0.01, [(k / 100, 900 + k) for k in range(100)]),
                             (1001, "MAP", "Pressure", True, 0.05, [(k / 20, 60 + k) for k in range(20)]),
                             (1004, "ECT", "Temperature", True, 0.2, [(0, 89.2), (0.99, 89.2)])])
        log = ld.read_log(self.file("a.llg5", data))
        self.assertEqual(log.details["ECU"], "G5 Test ECU")
        self.assertEqual(log.details["bytes"], f"{len(data)} of {len(data)} read")
        self.assertEqual((log.n, log.sampled_rows), (100, 122))
        self.assertEqual(log.find("map").unit, "kPa")
        self.assertEqual(log.held(log.find("@1001"))[7], 61)     # held from 0.05 s
        self.assertEqual(log.held(log.find("ect"))[50], 89.2)    # a float32 value without its noise
        self.assertEqual(log.notes, [])

    def test_record_resume_cuts_the_time(self):
        data = native_bytes([(1000, "Engine Speed", "RPM", False, 0.1, [(k / 10, k) for k in range(10)])],
                            markers=(("Record Start", 0.0, 0), ("Record Resume", 0.5, 0)))
        log = ld.read_log(self.file("a.llg5", data))
        self.assertEqual(log.piece, [0] * 5 + [1] * 5)
        self.assertAlmostEqual(sum(log.dt()), 0.8)

    def test_damaged_tail_is_left_out(self):
        def ch(cid, name, unit, good, bad):
            return cid, name, unit, False, 0.01, [(k / 100, good if k < 300 else bad) for k in range(400)]
        data = native_bytes([ch(1000, "Engine Speed", "RPM", 3000, -48), ch(1081, "Batt Voltage", "V", 14, 4116),
                             ch(1680, "% Fuel Cut", "%", 0, 4.9e8), ch(1650, "APS (Main)", "%", 20, 20)])
        path = self.file("a.llg5", data)
        log = ld.read_log(path)
        self.assertLess(log.time[-1], 3.0)
        self.assertIn("DAMAGED DATA", log.notes[0])
        self.assertAlmostEqual(ld.read_log(path, keep_damaged=True).time[-1], 3.99, 3)

    def test_time_that_starts_again_is_not_damage(self):
        def ch(cid, name, step):
            one = [(k * step, 1000 + k) for k in range(int(5 / step))]
            return cid, name, "RPM", False, step, one * 3
        log = ld.read_log(self.file("a.llg5", native_bytes([ch(1000, "Engine Speed", 0.01), ch(1700, "Other", 0.05)])))
        self.assertEqual((log.n, max(log.piece)), (1500, 2))
        self.assertIn("time axis starts again 2 times", log.notes[0])
        self.assertNotIn("DAMAGED", " ".join(log.notes))
        v = log.held(log.find("rpm"))
        self.assertEqual((v[500], v[1000]), (1000, 1000))

    def test_damage_ends_where_the_time_starts_again(self):
        def ch(cid, name, unit, good, bad):
            return cid, name, unit, False, 0.01, [(k / 100, good if k < 300 else bad) for k in range(400)] * 2
        data = native_bytes([ch(1000, "Engine Speed", "RPM", 3000, -48), ch(1081, "Batt Voltage", "V", 14, 4116),
                             ch(1680, "% Fuel Cut", "%", 0, 4.9e8)])
        log = ld.read_log(self.file("a.llg5", data))
        self.assertEqual(log.n, 2 * 290)
        self.assertEqual(max(log.held(log.find("vbat"))), 14)

    def test_two_logs_in_one_file(self):
        one = native_bytes([(1000, "Engine Speed", "RPM", False, 0.1, [(0, 1), (1, 2)])])
        log = ld.read_log(self.file("a.llg5", one + one))
        self.assertEqual(len(log.channels), 1)
        self.assertIn("second log", " ".join(log.notes))

    def test_one_impossible_channel_is_not_damage(self):
        data = native_bytes([(1000, "Engine Speed", "RPM", False, 0.01, [(k / 100, 57000 if k == 50 else 900)
                                                                         for k in range(100)])])
        self.assertEqual(ld.read_log(self.file("a.llg5", data)).notes, [])

    def test_cut_file_is_read_up_to_the_cut(self):
        data = native_bytes([(1000, "Engine Speed", "RPM", False, 0.1, [(0, 1), (1, 2)]),
                             (1001, "MAP", "Pressure", True, 0.1, [(0, 1), (1, 2)])])
        log = ld.read_log(self.file("a.llg5", data[:-6]))
        self.assertEqual(len(log.channels), 1)
        self.assertIn("cut short", log.notes[0])

    def test_untested_and_foreign_formats_say_so(self):
        data = native_bytes([(1000, "Engine Speed", "RPM", False, 0.1, [(0, 1), (1, 2)])])
        self.assertIn("UNTESTED FORMAT", ld.read_log(self.file("a.llgx", data)).notes[0])
        self.assertIn("OUT OF SCOPE", ld.read_log(self.file("a.llg", data)).notes[0])

    def test_filler_value(self):
        data = native_bytes([(1437, "LF Wheel Speed", "Speed", True, 0.1, [(0, 2559.4), (1, 2559.4)]),
                             (1438, "LR Wheel Speed", "Speed", True, 0.1, [(0, 5.6), (1, 5.6)])])
        log = ld.read_log(self.file("a.llg5", data))
        self.assertIn("LF Wheel Speed", log.notes[0])
        self.assertNotIn("LR Wheel Speed", log.notes[0])

    def test_rate(self):
        data = native_bytes([(1000, "Engine Speed", "RPM", False, 0.001, [(k / 1000, k) for k in range(1001)])])
        log = ld.read_log(self.file("a.llg5", data), rate=10)
        self.assertEqual(log.n, 11)
        self.assertEqual(log.held(log.find("rpm"))[5], 500)

    def test_rate_keeps_the_pauses_of_a_csv(self):
        for pause in (1.5, 60):
            times = [k / 40 for k in range(200)] + [5 + pause + k / 40 for k in range(200)]
            path = self.file("p.csv", csv_bytes(times, [("Engine Speed", "RPM", [3000] * 200 + [1000] * 200)]))
            for rate in (None, 40, 10):
                with self.subTest(pause=pause, rate=rate):
                    log = ld.read_log(path, rate=rate)
                    rpm = log.held(log.find("rpm"))
                    self.assertEqual(sorted(set(log.piece)), [0, 1])
                    self.assertEqual({(p, v) for p, v in zip(log.piece, rpm)}, {(0, 3000), (1, 1000)})
                    self.assertFalse([t for t in log.time if 5 <= t < 5 + pause])
                    self.assertAlmostEqual(sum(log._dt), 9.8 if rate == 10 else 9.95)


class TextTest(unittest.TestCase):
    def test_states_differ_by_family(self):
        for name, number, text in (
                ("RPM Limit", 2, "2 Off"), ("Launch Limit", 2, "2 Off"), ("Launch Control Status", 2, "2 Inactive"),
                ("Launch Control Status", 0, "0 OFF"), ("RPM Limit", 4, "4 Cut Decay Time?"), ("DI 3 - Wheel Speed", 3, "3 Fault"),
                ("Aux 7 - Fuel Pump", 3, "3 Fault?"), ("Fuel Table 1", 2, "2 OFF?"), ("Lambda 1 Status", 6, "6 Operating"),
                ("CL Lambda Status 1", 3, "3 Max Clamp?"), ("Trigger 1 State", 11, "11 Tooth After Gap?"),
                ("Idle Status", 18, "18"), ("Engine Speed", 2, "2")):
            self.assertEqual(ld.state_text(name, number), text, name)

    def test_flags_and_faults(self):
        self.assertEqual(ld.flag_names(2050), ["MAP Limit", "GP RPM Limit 1"])
        for code, text in ((10, "An Volt 1 above"), (41, "An Volt 11 below"), (101, "An Volt 12 above"),
                           (114, "An Volt 16 below"), (155, "An Volt 23 below"), (43, "An Temperature 1 above"),
                           (53, "An Temperature 4 below"), (126, "ADIO 1 above"), (141, "ADIO 8 below"),
                           (59, "Oil Pressure Signal Error"), (73, "no entry")):
            self.assertIn(text, ld.fault_text(code))

    def test_no_code_the_help_does_not_list(self):
        absent = {1, 2, 4, 9, 12, 15, 18, 54, 55, 73, 80, 83, 88, 99, 100, 103, 115, 117, 156}
        self.assertFalse(absent & set(ld.FAULTS))

    def test_fmt(self):
        self.assertEqual([ld.fmt(v) for v in (100, 0.0, -10.5, 0.8999999, float("nan"), 1e-12)],
                         ["100", "0", "-10.5", "0.9", "-", "0"])


class LteTest(FolderTest):
    def test_filler_is_ignored(self):
        t = ld.parse_lte(lte_text([500, 1000, 2000], [-80, 0], [[10, 20, 30], [40, 50, 60]], x_pad=19, y_pad=18).encode(),
                         "t")
        self.assertEqual((t.shape, t.xs, t.ys, t.x_len, t.y_len), ((2, 3), [500, 1000, 2000], [-80, 0], 22, 20))
        self.assertEqual((t.axis("x"), t.axis("y")), ("Engine Speed", "MGP"))
        self.assertAlmostEqual(t.at(750, -40), 30.0)
        self.assertEqual((t.at(0, -200), t.at(9000, 99)), (10, 60))

    def test_one_row(self):
        t = ld.parse_lte(lte_text([8, 10, 12], [], [["8.90000042272732", 5, 4]], x_id=1081, y_id=0).encode(), "t")
        self.assertAlmostEqual(t.at(9), 6.95, 4)

    def test_refusals(self):
        good = lte_text([500, 1000], [0, 50], [[1, 2], [3, 4]])
        for data, text in ((good.replace("1,2,3,4", "1,2,3"), "do not fill"), (good.replace("500,1000", "1000,500"), "rise"),
                           (good.replace("1,2,3,4", "1,2,x,4"), "not a number"), (good.replace(".lte", ".xml"), "not a table"),
                           ("<!DOCTYPE a>" + good, "document type"), ("<LinkStorage", "XML"),
                           (good.replace("1,2,3,4", "1,2,nan,4"), "not finite"), (good.replace("ColumnCount", "Count"), "missing")):
            with self.subTest(text), self.assertRaisesRegex(ld.ToolError, text):
                ld.parse_lte(data.encode(), "t")

    def test_rtcr(self):
        def par(cid, name, hi):
            return (f'<Parameter DataId="{cid}" Name="{name}"><Properties><Property Name="DisplayMin" Value="0"/>'
                    f'<Property Name="DisplayMax" Value="300"/><Property Name="LowError" Value="-1"/>'
                    f'<Property Name="HighError" Value="{hi}"/></Properties></Parameter>')
        self.file("DefaultParameterConfig.rtcr", '<LinkStorage Type=".xml"><Parameters>' + par(1001, "MAP", 280)
                  + par(7, "Unused", 65500) + "</Parameters></LinkStorage>")
        r = ld.Rtcr(self.dir)
        self.assertEqual(r.names[1001], "MAP")
        self.assertEqual(r.limits[1001][1], 280)
        self.assertFalse(ld.finite(r.limits[7][1]))
        with self.assertRaisesRegex(ld.ToolError, "no DefaultParameterConfig"):
            ld.Rtcr(self.dir / "none")

    def test_new_file_never_overwrites(self):
        path = self.file("a.txt", "x")
        with self.assertRaisesRegex(ld.ToolError, "exists"):
            ld.write_new(path, b"y")
        with self.assertRaisesRegex(ld.ToolError, "is an input"):
            ld.write_new(path, b"y", [path])
        self.assertEqual(path.read_text(), "x")


if __name__ == "__main__":
    unittest.main()

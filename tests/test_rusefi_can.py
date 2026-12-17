"""Tests for plugins/ecu/skills/rusefi/scripts/rusefi_can.py using tiny synthetic captures."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/rusefi/scripts"
sys.path.insert(0, str(SCRIPTS))

import rusefi_can as can  # noqa: E402

PCAN11 = (
    "garbage;$FILEVERSION=1.1\n;$STARTTIME=1\n;   Message Number\n;---+--\n"
    "     1)      2960.3  Rx         0081  8  FF 01 00 00 00 00 00 00 \n"
    "     2)      2961.3  Tx         0CFF6213  2  AA BB \n"
    "     3)      2962.3  Error      0000  0  \n"
    "     4)      2963.3  Rx         0081  8  FF 02 00 00 00 00 00 00 \n"
    "this is not a frame\n"
)
PCAN20 = (
    ";$FILEVERSION=2.0\n;$COLUMNS=N,O,T,I,d,l,D\n;   PCANLight_USB_16@pcan_usb  500 kBit/s\n"
    "      1         3.225 DT 0CFF6213 Rx 8  D2 7F 01 80 0A AF FF BF \n"
    "      2         4.225 DT 0081 Rx 2  01 02 \n"
    "      3         5.225 ER 0000 Rx 0  \n"
    "      4         6.225 RR 0081 Rx 0  \n"
)
CANHACKER = (
    "@ TEXT @ 3 @ 64 @ 0 @ 9039 @ 8937 @ 00:00:08.937 @\r"
    "58,500000\t1\t0004\t4B0\t8\t27 10 27 10 27 10 27 10\t00000000\t' '\t\r"
    "59,500000\t1\t0004\t4B0\t8\t27 11 27 10 27 10 27 10\t00000000\t' '\t\r"
    "00,500000\t1\t0004\t18DAF110\t2\t01 02\t00000000\t..\t\r"
    "@ TEXT @ 3 @ 64 @ 0 @ 9039 @ 8937 @ 00:00:08.937 @\r"
    "01,500000\t1\t00000004\t4B0\t8\t27 12 27 10 27 10 27 10\t00000000\t' '\t\r"
)
CANDUMP_L = (
    "(1721070301.000000) can0 329#00262600000C0000\n"
    "(1721070301.010000) can0 123#R8\n"
    "(1721070301.020000) can1 12345678#AABB\n"
    "(1721070301.030000) can0 123##1AABB\n"
    "(1721070301.040000) canUnknown 100#01\n"
)
CANDUMP_SCREEN = "  can0  329   [8]  00 26 26 00 00 0C 00 00\n (1.500000)  can0  18FEF100   [2]  01 02\n"
SAVVY = ("Time Stamp,ID,Extended,Dir,Bus,LEN,D1,D2,D3,D4,D5,D6,D7,D8\n"
         "18445081462440220125,000000F1,false,Rx,0,4,00,99,00,40,00,00,00,00,\n"
         "18445081462440222125,0x18FEF100,true,Tx,1,2,AA,BB,00,00,00,00,00,00,\n")
SNAPSHOT = ("Bus;Dir;ID;Count;Time;Len;D0;D1;D2;D3;D4;D5;D6;D7;Period\n"
            "CAN 1;In;0x540;24557;567.5958;8;10;00;FF;00;FF;00;02;46;0.0100\n"
            "CAN 1;Out;0x38A;14275;567.5989;4;7C;00;7C;00;;;;;0.0200\n")
BUSMASTER = ("***BUSMASTER Ver 3.2.2***\n***DEC***\n***START CHANNEL BAUD RATE***\n"
             "***CHANNEL 1 - Canary1 - 500000 bps***\n***END CHANNEL BAUD RATE***\n"
             "15:22:33:7520 Rx 1 0734 s 8 000 000 000 000 000 000 021 204\n"
             "15:22:33:7620 Tx 1 419361024 x 2 255 016\n")
BUSMASTER_HEX = ("***BUSMASTER Ver 3.2.2***\n***HEX***\n"
                 "21:27:52:3380 Rx 1 0x316 s 7 3F FF 3F FF 00 00 00\n"
                 "21:27:52:3390 Rx 1 0x18FEF100 x 2 01 02\n")
VECTOR = ("date Fri Aug 22 04:06:40.786 pm 2025\nbase hex  timestamps absolute\ninternal events logged\n"
          "Begin Triggerblock Fri Aug 22 04:06:40.786 pm 2025\n   0.000000 Start of measurement\n"
          "   0.011984 1  1fa             Rx   d 8 00 00 00 00 00 00 80 4F   Length = 0 BitCount = 0 ID = 506\n"
          "   0.021984 1  18FEF100x       Tx   d 2 01 02   Length = 0\n"
          "   0.031984 1  ErrorFrame\n")
SLCAN_TS = "t1232AABB0010\rT000001232AABB0020\r&r12300025\r$t1001FF0030\rt1232AABB0005\r"
SLCAN_RAW = "t1232AABB\nT000001232AABB\nr1238\n"
CONSOLE = ("12:00:01 CAN1 RX: ID 1f9(505) DLC 2: 00 26 26 00 00 0c 00 00\n"
           "CAN2 RX: ID 0cff621 DLC 8: 01 02 03 04 05 06 07 08\n"
           "NBC Sending CAN1 message: ID=1f9/l=8 0 26 26 0 0 c 0 0\nother noise\n")
KVASER = "Chn Identifier Flg   DLC  D0...1...2...3...4...5...6..D7       Time     Dir\n 0        1200         2  39  16     129.543420 R\n"
IDLIST = "ID=80,Type=D,Length=4,Data=00A468CC\nID=640,Type=D,Length=8,Data=0117000019133319\n"


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = can.main([str(a) for a in argv])
        except SystemExit as e:
            rc = e.code
    return rc, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, name, text):
        p = self.dir / name
        p.write_bytes(text.encode("latin-1"))
        return str(p)

    def load(self, text, name="x.txt"):
        return can.load_capture(self.write(name, text))


class ParserTest(Base):
    def test_pcan11_junk_prefix_error_and_unparsed(self):
        c = self.load(PCAN11)
        self.assertEqual(c.fmt, "pcan trc v1.1")
        self.assertEqual(len(c.frames), 3)
        self.assertEqual(c.error_frames, 1)
        self.assertEqual(c.unparsed, 1)
        f = c.frames[1]
        self.assertTrue(f.ext)
        self.assertEqual((f.id, f.dlc, f.data, f.dir), (0x0CFF6213, 2, b"\xAA\xBB", "tx"))
        self.assertAlmostEqual(c.frames[2].t, 0.003, places=6)
        self.assertEqual(c.frames[0].data[:2], b"\xFF\x01")

    def test_pcan20_columns_bitrate_remote_error(self):
        c = self.load(PCAN20)
        self.assertEqual(c.bitrate, 500000)
        self.assertEqual(len(c.frames), 3)
        self.assertEqual(c.error_frames, 1)
        self.assertTrue(c.frames[0].ext)
        self.assertFalse(c.frames[1].ext)
        self.assertTrue(c.frames[2].rtr)
        self.assertAlmostEqual(c.frames[1].t, 0.001)

    def test_canhacker_wrap_second_header_flags(self):
        c = self.load(CANHACKER)
        self.assertEqual(c.fmt, "canhacker trc (@ TEXT @)")
        self.assertEqual(len(c.frames), 4)
        ts = [f.t for f in c.frames]
        self.assertEqual(ts, sorted(ts))
        self.assertAlmostEqual(ts[-1] - ts[0], 3.0, places=5)
        self.assertTrue(c.frames[2].ext)
        self.assertFalse(c.frames[0].ext)
        self.assertEqual(c.frames[0].data, bytes.fromhex("2710271027102710"))

    def test_canhacker_out_of_order_frames_are_sorted(self):
        row = "%s\t1\t0004\t190\t1\t%s\t00000000\t \t"
        times = [("59,990000", "01"), ("0,010000", "03"), ("59,999000", "02"), ("0,020000", "04")]
        c = self.load("\r".join(["@ TEXT @ 3 @"] + [row % x for x in times]))
        self.assertEqual([f.data[0] for f in c.frames], [1, 2, 3, 4])
        self.assertAlmostEqual(c.frames[-1].t, 0.03, places=5)
        self.assertTrue(any("out of time order" in w for w in c.warnings))

    def test_candump_log_rtr_fd_unknown_bus(self):
        c = self.load(CANDUMP_L)
        self.assertEqual(len(c.frames), 4)
        self.assertEqual(c.skipped["CAN FD"], 1)
        self.assertTrue(c.frames[1].rtr)
        self.assertEqual(c.frames[1].dlc, 8)
        self.assertTrue(c.frames[2].ext)
        self.assertEqual(c.frames[2].bus, "can1")
        self.assertIsNone(c.frames[3].bus)
        self.assertEqual(c.frames[0].data.hex(), "00262600000c0000")

    def test_candump_screen_form(self):
        c = self.load(CANDUMP_SCREEN)
        self.assertEqual(len(c.frames), 2)
        self.assertFalse(c.has_time)   # first line has no timestamp
        self.assertTrue(c.frames[1].ext)

    def test_savvy_absurd_timestamps_and_ext(self):
        c = self.load(SAVVY, "s.csv")
        self.assertEqual(len(c.frames), 2)
        self.assertAlmostEqual(c.frames[1].t, 0.002, places=6)
        self.assertTrue(any("relative" in w for w in c.warnings))
        self.assertTrue(c.frames[1].ext)
        self.assertEqual(c.frames[1].id, 0x18FEF100)
        self.assertEqual(c.frames[1].dir, "tx")

    def test_snapshot_inventory(self):
        c = self.load(SNAPSHOT, "snap.csv")
        self.assertEqual(c.fmt, "snapshot table (per-ID inventory)")
        self.assertEqual(c.inventory[("CAN 1", 0x540, False)]["count"], 24557)
        self.assertAlmostEqual(c.inventory[("CAN 1", 0x540, False)]["period_ms"], 10.0)
        self.assertEqual(c.frames[1].dlc, 4)

    def test_busmaster_dec(self):
        c = self.load(BUSMASTER)
        self.assertEqual(c.bitrate, 500000)
        self.assertEqual(c.frames[0].data, bytes([0, 0, 0, 0, 0, 0, 21, 204]))
        self.assertEqual(c.frames[0].id, 734)  # DEC mode writes the ID in decimal too
        self.assertEqual(c.frames[1].id, 0x18FEF100)
        self.assertTrue(c.frames[1].ext)
        self.assertAlmostEqual(c.frames[1].t, 0.01, places=6)
        self.assertEqual(c.frames[1].dir, "tx")

    def test_busmaster_hex(self):
        c = self.load(BUSMASTER_HEX)
        self.assertEqual(len(c.frames), 2)
        self.assertEqual(c.frames[0].id, 0x316)
        self.assertEqual(c.frames[0].data, bytes([0x3F, 0xFF, 0x3F, 0xFF, 0, 0, 0]))
        self.assertEqual(c.frames[1].id, 0x18FEF100)
        self.assertTrue(c.frames[1].ext)

    def test_vector_asc(self):
        c = self.load(VECTOR)
        self.assertEqual(len(c.frames), 2)
        self.assertEqual(c.error_frames, 1)
        self.assertEqual(c.frames[0].id, 0x1FA)
        self.assertTrue(c.frames[1].ext)
        self.assertEqual(c.frames[1].id, 0x18FEF100)
        self.assertEqual(c.frames[0].data[-1], 0x4F)

    def test_slcan_with_timestamps_and_prefix(self):
        c = self.load(SLCAN_TS)
        self.assertEqual(c.fmt, "slcan raw (rusEFI sniffer)")
        self.assertEqual(len(c.frames), 5)
        self.assertEqual([f.bus for f in c.frames], ["can0", "can0", "can1", "can2", "can0"])
        self.assertTrue(c.frames[1].ext)
        self.assertTrue(c.frames[2].rtr)
        self.assertEqual(c.frames[3].id, 0x100)
        self.assertEqual(c.frames[0].data, b"\xAA\xBB")
        self.assertTrue(c.has_time)
        self.assertAlmostEqual(c.frames[0].t, 0.0)

    def test_slcan_without_timestamps(self):
        c = self.load(SLCAN_RAW)
        self.assertFalse(c.has_time)
        self.assertEqual(len(c.frames), 3)
        self.assertIsNone(c.frames[0].bus)
        self.assertTrue(any("no timestamps" in w for w in c.warnings))

    def test_slcan_timestamp_wrap(self):
        # rusEFI sniffer: us mod 65536 [fw: controllers/can/can_sniffer.cpp:87]
        c = self.load("t100100FFF0\rt1001000010\rt1001000020\r")
        self.assertEqual([round(f.t * 1e6) for f in c.frames], [0, 32, 48])
        self.assertTrue(any("us mod 65536" in w for w in c.warnings))

    def test_slcan_rusefi_rate(self):
        # 200 frames every 10 ms, timestamps written as the firmware does
        text = "".join("t1F9100%04X\r" % ((k * 10000) % 65536) for k in range(200))
        c = self.load(text)
        self.assertAlmostEqual(c.frames[-1].t - c.frames[0].t, 1.99, places=6)

    def test_slcan_ms_format(self):
        c = can.load_capture(self.write("x.txt", "t100100EA5F\rt1001000001\rt1001000002\r"), "slcan-ms")
        self.assertEqual([round(f.t, 3) for f in c.frames], [0.0, 0.002, 0.003])
        self.assertIn("ms timestamps", c.fmt)

    def test_rusefi_console(self):
        c = self.load(CONSOLE)
        self.assertEqual(len(c.frames), 3)
        a, b, tx = c.frames
        self.assertEqual((a.id, a.ext, a.dlc, a.data, a.bus, a.dir), (0x1F9, False, 2, b"\x00\x26", "can0", "rx"))
        self.assertEqual((b.id, b.ext, b.bus), (0x0CFF621, True, "can1"))
        self.assertEqual((tx.id, tx.dir, tx.data), (0x1F9, "tx", bytes([0, 0x26, 0x26, 0, 0, 0xC, 0, 0])))
        self.assertEqual(c.unparsed, 1)

    def test_kvaser_and_idlist(self):
        k = self.load(KVASER)
        self.assertEqual((k.frames[0].id, k.frames[0].data, k.frames[0].dir), (1200, bytes([39, 16]), "rx"))
        i = self.load(IDLIST)
        self.assertEqual((i.frames[1].id, i.frames[1].dlc), (640, 8))

    def test_forced_format_and_garbage(self):
        p = self.write("g.bin", "hello\nworld\n")
        with self.assertRaises(can.ToolError):
            can.load_capture(p)
        with self.assertRaises(can.ToolError):
            can.load_capture(p, "pcan")


def synth_log(frames):
    """frames: list of (t, id_hex, data_hex[, bus]) -> candump -L text."""
    return "".join("(%.6f) %s %s#%s\n" % (f[0], f[3] if len(f) > 3 else "can0", f[1], f[2]) for f in frames)


class GuessTest(unittest.TestCase):
    def frames(self, datas, cid=0x100, ext=False):
        return [can.Frame(i * 0.01, None, cid, ext, len(d), bytes(d), None, False) for i, d in enumerate(datas)]

    def test_crc_known_vectors(self):
        self.assertEqual(can.crc8(b"123456789", 0x1D, 0xFF, 0xFF), 0x4B)    # SAE J1850
        self.assertEqual(can.crc8(b"123456789", 0x2F, 0xFF, 0xFF), 0xDF)    # AUTOSAR 8H2F

    def test_counter_nibble_and_byte(self):
        fr = self.frames([[0x10, (i % 16) | 0xA0, 0, 0] for i in range(40)])
        self.assertEqual(can.guess_counter(fr), "cnt b1lo 0-15")
        fr = self.frames([[i % 256, 7] for i in range(300)])
        self.assertEqual(can.guess_counter(fr), "cnt b0 0-255")
        fr = self.frames([[(i % 16) << 4, 1] for i in range(40)])
        self.assertEqual(can.guess_counter(fr), "cnt b0hi 0-15")
        fr = self.frames([[(i * 37) % 251, 1] for i in range(40)])
        self.assertIsNone(can.guess_counter(fr))

    def test_checksum_algorithms(self):
        import random
        rnd = random.Random(1)
        rows = [[rnd.randrange(256) for _ in range(7)] for _ in range(60)]
        sum8 = self.frames([r + [sum(r) & 0xFF] for r in rows])
        self.assertIn("sum8", can.guess_checksum(sum8))
        x = self.frames([r + [can._xor(bytes(r))] for r in rows])
        self.assertIn("xor8", can.guess_checksum(x))
        j = self.frames([r + [can.crc8(bytes(r), 0x1D, 0xFF, 0xFF)] for r in rows])
        self.assertIn("crc8-j1850", can.guess_checksum(j))
        a = self.frames([[can.crc8(bytes(r), 0x2F, 0xFF, 0xFF)] + r for r in rows])
        self.assertIn("first=crc8-autosar", can.guess_checksum(a))
        h = []
        for r in rows:
            r = r[:7]
            s = can._nib_sum(bytes(r)) + can._nib_sum((0x1A4).to_bytes(2, "big"))
            h.append(r + [(8 - s) & 0xF])
        self.assertIn("honda-nibble(8-sum+id)", can.guess_checksum(self.frames(h, cid=0x1A4)))
        noise = self.frames([[rnd.randrange(256) for _ in range(8)] for _ in range(60)])
        self.assertIsNone(can.guess_checksum(noise))

    def test_bits_formula(self):
        self.assertEqual(can.frame_bits(False, 8), 47 + 64 + (34 + 64 - 1) // 4)
        self.assertEqual(can.frame_bits(True, 0), 67 + (54 - 1) // 4)


class SummaryTest(Base):
    def test_summary_text_and_json(self):
        fr = [(i * 0.01, "100", "%02X%02X0000" % (i % 256, (i % 16) | 0x80)) for i in range(60)]
        fr += [(i * 0.1, "18FEF100", "AABB") for i in range(10)]
        p = self.write("a.log", synth_log(fr))
        rc, out, err = run("summary", p)
        self.assertEqual(rc, 0, err)
        self.assertIn("candump", out)
        self.assertIn("not derivable", out)
        self.assertIn("bits/frame", out)
        self.assertIn("[assumed]", out)
        rc, out, err = run("summary", p, "--json")
        d = json.loads(out)
        ids = {(r["id"], r["ext"]): r for r in d["ids"]}
        self.assertEqual(ids[(0x100, False)]["count"], 60)
        self.assertAlmostEqual(ids[(0x100, False)]["period_ms"], 10.0, places=3)
        self.assertEqual(ids[(0x100, False)]["changing"], "XX..")
        self.assertTrue(any("cnt" in n for n in ids[(0x100, False)]["notes"]))
        self.assertIn("can0", d["bus_load"])

    def test_declared_bitrate_and_limit(self):
        p = self.write("a.trc", PCAN20)
        rc, out, _ = run("summary", p, "--limit", "1")
        self.assertIn("500000 bit/s declared", out)
        self.assertIn("more IDs not shown", out)
        self.assertEqual(run("summary", p, "--all")[0], 0)

    def test_bus_filter_and_unknown_bus(self):
        p = self.write("a.log", CANDUMP_L)
        rc, out, _ = run("summary", p, "--bus", "can1", "--json")
        self.assertEqual([r["id"] for r in json.loads(out)["ids"]], [0x12345678])
        rc, _, err = run("summary", p, "--bus", "can9")
        self.assertEqual(rc, 2)

    def test_verbose_shows_unparsed(self):
        p = self.write("a.trc", PCAN11)
        _, out, _ = run("summary", p, "--verbose")
        self.assertIn("1 unparsed lines", out)
        self.assertIn("this is not a frame", out)

    def test_snapshot_summary(self):
        p = self.write("s.csv", SNAPSHOT)
        rc, out, err = run("summary", p)
        self.assertEqual(rc, 0, err)
        self.assertIn("24557", out)
        self.assertIn("100.0", out)


class CompareTest(Base):
    def make(self, name, b2, extra=False):
        fr = [(i * 0.01, "200", "0011%02X0000000000" % b2[i % len(b2)]) for i in range(50)]
        if extra:
            fr += [(i * 0.1, "300", "0102") for i in range(5)]
        return self.write(name, synth_log(fr))

    def test_compare_ranks_clean_byte(self):
        a = self.make("a.log", [0x00])
        b = self.make("b.log", [0x3C], extra=True)
        c = self.make("c.log", [0x7F])
        rc, out, err = run("compare", a, b, c, "--labels", "off,on,more")
        self.assertEqual(rc, 0, err)
        self.assertIn("00 | 3C | 7F", out)
        self.assertIn("clean", out)
        self.assertIn("300 in: on", out)
        d = json.loads(run("compare", a, b, "--json")[1])
        self.assertEqual(d["differences"][0]["pos"], 2)
        self.assertEqual(d["differences"][0]["sep"], 1.0)
        self.assertEqual(len(d["only_in_some"]), 1)

    def test_bit_level_and_rate_change(self):
        # byte varies in both files but bit 7 separates them
        a = self.write("a.log", synth_log([(i * 0.01, "200", "%02X" % ((i % 8) | (0x80 if i % 25 == 0 else 0)))
                                           for i in range(100)]))
        b = self.write("b.log", synth_log([(i * 0.05, "200", "%02X" % ((i % 8) | (0 if i % 25 == 0 else 0x80)))
                                           for i in range(100)]))
        d = json.loads(run("compare", a, b, "--json")[1])
        kinds = {x["kind"] for x in d["differences"]}
        self.assertIn("bit7", kinds)
        self.assertEqual(len(d["rate_changes"]), 1)

    def test_needs_two_files(self):
        self.assertEqual(run("compare", self.make("a.log", [0]))[0], 2)


class WatchTest(Base):
    def test_changes_only_and_decode(self):
        fr = [(i * 0.1, "1F9", "00%02X%02X" % (0x10 + (i // 3), 0x80 if i % 2 else 0x00)) for i in range(30)]
        p = self.write("w.log", synth_log(fr))
        rc, out, err = run("watch", p, "--id", "0x1F9", "--bytes", "1-2", "--be", "--max-rows", "5", "--json")
        self.assertEqual(rc, 0, err)
        d = json.loads(out)
        self.assertEqual(d["rows_total"], 30)
        self.assertEqual(len(d["rows"]), 5)
        self.assertEqual(d["rows"][0]["value"], 0x1000)
        rc, out, _ = run("watch", p, "--id", "1F9", "--bytes", "1-2", "--le", "--scale", "0.5", "--max-rows", "3")
        self.assertIn("little-endian", out)
        self.assertIn("(skipped 27)", out)
        rc, out, _ = run("watch", p, "--id", "1F9", "--bytes", "0", "--max-rows", "50")
        self.assertIn("1 rows (changes only)", out)

    def test_missing_id(self):
        p = self.write("w.log", synth_log([(0, "1F9", "00")]))
        rc, _, err = run("watch", p, "--id", "0x5")
        self.assertEqual(rc, 2)
        self.assertEqual(len(err.strip().splitlines()), 1)


DBC = """VERSION ""
BU_: ECU
BO_ 512 BASE0: 8 ECU
 SG_ WarningCounter : 0|16@1+ (1,0) [0|0] "" ECU
BO_ 513 BASE1: 8 ECU
 SG_ RPM : 0|16@1+ (1,0) [0|0] "RPM" ECU
 SG_ Clt : 16|16@1+ (0.01,0) [0|0] "C" ECU
 SG_ Neg : 32|8@1- (1,0) [0|0] "" ECU
BO_ 600 MOTO: 8 ECU
 SG_ Be16 : 7|16@0+ (1,0) [0|0] "" ECU
 SG_ Cross12 : 27|12@0+ (1,0) [0|0] "" ECU
 SG_ BeNeg : 39|16@0- (1,0) [0|0] "" ECU
 SG_ Lbl : 56|2@1+ (1,0) [0|3] "" ECU
BO_ 601 MUXED: 8 ECU
 SG_ Sel M : 0|8@1+ (1,0) [0|0] "" ECU
 SG_ A m0 : 8|8@1+ (1,0) [0|0] "" ECU
 SG_ B m1 : 8|8@1+ (10,0) [0|0] "" ECU
BO_ 2364539904 EXTMSG: 8 ECU
 SG_ Spd : 0|8@1+ (2,1) [0|0] "" ECU
VAL_ 600 Lbl 0 "zero" 1 "one" ;
CM_ SG_ 600 Lbl "ignored";
"""


class DbcTest(Base):
    def setUp(self):
        super().setUp()
        self.dbc = self.write("t.dbc", DBC)
        self.msgs = can.parse_dbc(self.dbc)

    def dec(self, mid, data, ext=False, only=None):
        return can.decode_message(self.msgs[(mid, ext)], bytes.fromhex(data), only)

    def test_parse(self):
        self.assertEqual(len(self.msgs), 5)
        self.assertIn((0x0CF00400, True), self.msgs)
        self.assertEqual(self.msgs[(600, False)].signals[3].values[1], "one")

    def test_intel(self):
        self.assertEqual(self.dec(513, "3412000000000000")["RPM"][0], 0x1234)
        self.assertAlmostEqual(self.dec(513, "00000A0000000000")["Clt"][0], 0.10)

    def test_intel_signed(self):
        self.assertEqual(self.dec(513, "00000000FF000000")["Neg"][0], -1)

    def test_motorola_vectors(self):
        v = self.dec(600, "1234000000000000")
        self.assertEqual(v["Be16"][0], 0x1234)
        # 12 bit, MSB at bit 27 (byte3 bit3) crossing into byte 4
        v = self.dec(600, "0000000ABC000000")
        self.assertEqual(v["Cross12"][0], 0xABC)
        # signed big-endian 16 bit at bits 39..: bytes 4-5 = FF 38 -> -200
        v = self.dec(600, "00000000FF380000")
        self.assertEqual(v["BeNeg"][0], -200)

    def test_motorola_signal_beyond_data_is_skipped(self):
        self.assertNotIn("BeNeg", self.dec(600, "123456"))

    def test_value_labels(self):
        v = self.dec(600, "0000000000000001")
        self.assertEqual(v["Lbl"], (1.0, "one"))

    def test_mux(self):
        v = self.dec(601, "0005000000000000")
        self.assertEqual(v["A"][0], 5)
        self.assertNotIn("B", v)
        v = self.dec(601, "0105000000000000")
        self.assertEqual(v["B"][0], 50)
        self.assertNotIn("A", v)

    def test_extended_id_decode_and_cli(self):
        self.assertEqual(self.dec(0x0CF00400, "0A00000000000000", ext=True)["Spd"][0], 21)
        p = self.write("c.log", synth_log([(0.0, "0CF00400", "0A"), (0.1, "0CF00400", "14"), (0.2, "201", "0000")]))
        rc, out, err = run("decode", p, "--dbc", self.dbc, "--json")
        self.assertEqual(rc, 0, err)
        sig = {s["signal"]: s for s in json.loads(out)["signals"]}
        self.assertEqual(sig["Spd"]["min"], 21)
        self.assertEqual(sig["Spd"]["max"], 41)
        self.assertEqual(sig["Spd"]["count"], 2)

    def test_verbose_style_rpm_capture_and_base_shift(self):
        rows = [(0.0, "301", "A00F000000000000"), (0.05, "301", "7017000000000000")]   # 4000 and 6000 rpm (LE)
        p = self.write("v.log", synth_log(rows))
        rc, out, err = run("decode", p, "--dbc", self.dbc, "--base", "0x300", "--signal", "RPM", "--json")
        self.assertEqual(rc, 0, err)
        s = json.loads(out)["signals"]
        self.assertEqual((s[0]["signal"], s[0]["min"], s[0]["max"]), ("RPM", 4000, 6000))
        rc, out, _ = run("decode", p, "--dbc", self.dbc, "--base", "0x300", "--signal", "RPM", "--rows", "5")
        self.assertIn("RPM=4000", out)
        rc, out, _ = run("decode", p, "--dbc", self.dbc)
        self.assertIn("nothing decoded", out)

    def test_decode_rows_one_per_frame_without_timestamps(self):
        p = self.write("n.txt", "".join("ID=769,Type=D,Length=8,Data=%s\n" % d for d in
                                        ("A00F000000000000", "7017000000000000", "401F000000000000")))
        rc, out, err = run("decode", p, "--dbc", self.dbc, "--base", "0x300", "--signal", "RPM",
                           "--rows", "2", "--format", "idlist")
        self.assertEqual(rc, 0, err)
        self.assertIn("decoded series: 3 frames, showing 2", out)
        rows = [ln for ln in out.splitlines() if "RPM=" in ln]
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(ln.count("RPM=") == 1 for ln in rows), rows)

    def test_bad_dbc(self):
        p = self.write("c.log", synth_log([(0.0, "100", "00")]))
        empty = self.write("e.dbc", "VERSION \"\"\n")
        self.assertEqual(run("decode", p, "--dbc", empty)[0], 2)
        self.assertEqual(run("decode", p, "--dbc", str(self.dir / "nope.dbc"))[0], 2)


class ConflictsTest(Base):
    def setUp(self):
        super().setUp()
        frames = [(0.0, "201", "0000000000000000"), (0.1, "7DF", "0201000000000000"),
                  (0.2, "7E8", "00"), (0.3, "1F0", "00")]
        frames += [(0.4, "00770002", "6600000000000000"), (0.5, "0077000C", "0100000000000000"),
                   (0.6, "00010667", "FF00")]
        self.cap = self.write("c.log", synth_log(frames))

    def rows(self, *flags):
        rc, out, err = run("conflicts", self.cap, "--json", "--all", *flags)
        self.assertEqual(rc, 0, err)
        return {(r["id"], r["ext"]): r for r in json.loads(out)["rows"]}

    def test_verbose_overlap(self):
        r = self.rows("--verbose-base", "0x200")
        self.assertEqual(r[(0x201, False)]["verdict"], "CONFLICT")
        self.assertEqual(r[(0x200, False)]["verdict"], "ok")
        self.assertEqual(len([k for k in r if 0x200 <= k[0] <= 0x20B and not k[1]]), 12)
        self.assertEqual(r[(0x20B, False)]["dlc"], 1)
        self.assertEqual(r[(0x200, False)]["period_ms"], 50)

    def test_verbose_period_rounding_and_29bit(self):
        r = self.rows("--verbose-base", "0x200", "--verbose-period", "75", "--verbose-ext")
        self.assertEqual(r[(0x200, True)]["period_ms"], 50)
        self.assertEqual(r[(0x201, True)]["verdict"], "ok")      # 29-bit ID is not the same frame
        self.assertEqual([can.verbose_period(x) for x in (5, 10, 49, 50, 99, 100, 249, 250, 999, 1000, 5000)],
                         [5, 10, 20, 50, 50, 100, 200, 250, 500, 1000, 1000])

    def test_aem_wideband_uses_its_own_id_setting(self):
        msq = self.write("aem.msq", """<?xml version="1.0" encoding="UTF-8"?>
<msq xmlns="http://www.msefi.com/:msq"><page number="0" size="1">
<constant name="enableAemXSeries">"yes"</constant>
<constant name="canWbo1_type">"AEM"</constant>
<constant name="canWbo1_reId">"ID1 0x190/0x191"</constant>
<constant name="canWbo1_aemId">"ID3 0x0000182"</constant>
</page></msq>""")
        self.assertEqual(can.settings_from_msq(msq).wbo, [("aem", 2)])

    def test_capture_as_other_bus(self):
        r = self.rows("--verbose-base", "0x200", "--verbose-bus", "1", "--capture-as", "0")
        self.assertIn("no conflict", r[(0x201, False)]["verdict"])
        r = self.rows("--verbose-base", "0x200", "--verbose-bus", "1", "--capture-as", "1")
        self.assertEqual(r[(0x201, False)]["verdict"], "CONFLICT")

    def test_danger_flags(self):
        r = self.rows()
        self.assertTrue(r[(0x770002, True)]["verdict"].startswith("DANGER"))
        self.assertTrue(r[(0x77000C, True)]["verdict"].startswith("LISTEN-HIT"))   # byte0 != 0x66
        self.assertTrue(r[(0x10667, True)]["verdict"].startswith("DANGER"))
        self.assertTrue(r[(0x7DF, False)]["verdict"].startswith("LISTEN-HIT"))

    def test_vss_and_load(self):
        r = self.rows("--vss", "e46")
        self.assertEqual(r[(0x1F0, False)]["verdict"], "LISTEN-HIT")
        rc, out, _ = run("conflicts", self.cap, "--dash", "BMW E46")
        self.assertIn("2 IDs, 200.0 frames/s", out)
        self.assertIn("Lua", out)

    def test_dash_ids(self):
        self.assertEqual(len(can.DASH_FRAMES["Haltech"]), 9 + 18 + 6 + 5)
        self.assertEqual([f[0] for f in can.DASH_FRAMES["AiM"]], list(range(0x5F0, 0x5F8)))

    def test_msq_labels(self):
        msq = self.write("t.msq", """<?xml version="1.0" encoding="UTF-8"?>
<msq xmlns="http://www.msefi.com/:msq"><page number="0" size="10">
<constant name="enableVerboseCanTx">"yes"</constant>
<constant name="verboseCanBaseAddress" units="">512</constant>
<constant name="canBroadcastUseChannel">"Secondary CAN"</constant>
<constant name="canSleepPeriodMs" units="ms">20.0</constant>
<constant name="canNbcType">"Honda K"</constant>
<constant name="rusefiVerbose29b">"11 bit"</constant>
<constant name="canWriteEnabled">"enable"</constant>
</page></msq>""")
        r = self.rows("--msq", msq)
        self.assertEqual(r[(0x201, False)]["bus"], 1)
        self.assertEqual(r[(0x201, False)]["period_ms"], 20)
        self.assertIn((0x1DC, False), r)
        s = can.settings_from_msq(msq)
        self.assertEqual((s.vbus, s.dash, s.v29), (1, "Honda K", False))
        self.assertEqual(run("conflicts", self.cap, "--msq", str(self.dir / "none.msq"))[0], 2)


class FindTest(Base):
    def test_correlates_with_lag_and_units_row(self):
        frames, rows = [(0.0, "300", "00")], ['"Time","RPM","Junk"', '"s","rpm","x"']
        for i in range(600):
            t = i * 0.01
            rpm = 1000 + 500 * (1 + __import__("math").sin(t * 2.0))
            raw = int(rpm / 0.25)
            frames.append((t + 0.3, "2A0", "%02X%02X00" % (raw & 0xFF, raw >> 8)))      # little-endian, scale 0.25
            frames.append((t + 0.3, "2B0", "%02X" % ((i * 7) % 256)))
        cap = self.write("c.log", synth_log(frames))
        for k in range(0, 590, 5):
            t = k * 0.01
            rows.append("%.2f,%.3f,%d" % (t, 1000 + 500 * (1 + __import__("math").sin(t * 2.0)), k % 3))
        ser = self.write("s.csv", "\n".join(rows) + "\n")
        rc, out, err = run("find", cap, "--series", ser, "--column", "RPM", "--offset-search", "--json", "--top", "3")
        self.assertEqual(rc, 0, err)
        top = json.loads(out)["results"][0]
        self.assertEqual((top["id"], top["pos"], top["width"], top["big_endian"]), (0x2A0, 0, 2, False))
        self.assertGreater(top["r"], 0.999)
        self.assertAlmostEqual(top["scale"], 0.25, places=2)
        self.assertAlmostEqual(top["lag_s"], 0.3, places=1)
        rc, out, _ = run("find", cap, "--series", ser, "--column", "RPM", "--lag", "0.3", "--top", "2")
        self.assertIn("[assumed]", out)

    def test_series_without_time_needs_rate(self):
        cap = self.write("c.log", synth_log([(i * 0.01, "100", "%02X" % i) for i in range(30)]))
        ser = self.write("s.csv", "RPM\n" + "\n".join(str(i) for i in range(30)) + "\n")
        rc, _, err = run("find", cap, "--series", ser, "--column", "RPM")
        self.assertEqual(rc, 2)
        self.assertIn("--rate", err)
        self.assertEqual(run("find", cap, "--series", ser, "--column", "RPM", "--rate", "100")[0], 0)
        self.assertEqual(run("find", cap, "--series", ser, "--column", "NOPE", "--rate", "100")[0], 2)


class CliTest(Base):
    def test_garbage_and_missing_exit_2_one_line(self):
        p = self.write("junk.bin", "\x00\x01\x02 not can\n")
        for cmd in (["summary", p], ["summary", str(self.dir / "missing")], ["watch", p, "--id", "1"],
                    ["conflicts", p], ["find", p, "--series", p, "--column", "x"]):
            rc, out, err = run(*cmd)
            self.assertEqual(rc, 2, cmd)
            self.assertEqual(len(err.strip().splitlines()), 1)
            self.assertNotIn("Traceback", err)

    def test_help_mentions_formats(self):
        for args in (["--help"], ["summary", "--help"], ["decode", "--help"], ["conflicts", "--help"]):
            rc, out, _ = run(*args)
            self.assertEqual(rc, 0)
            self.assertTrue(out.strip())
        self.assertIn("PCAN-View", run("--help")[1])
        self.assertIn("counter", run("summary", "--help")[1])

    def test_json_every_subcommand(self):
        p = self.write("a.log", synth_log([(i * 0.01, "100", "%02X00" % i) for i in range(30)]))
        dbc = self.write("t.dbc", DBC)
        ser = self.write("s.csv", "Time,RPM\n" + "\n".join("%.2f,%d" % (i * 0.02, i) for i in range(15)) + "\n")
        for cmd in (["summary", p], ["compare", p, p], ["watch", p, "--id", "100"], ["decode", p, "--dbc", dbc],
                    ["conflicts", p], ["find", p, "--series", ser, "--column", "RPM"]):
            rc, out, err = run(*cmd, "--json")
            self.assertEqual(rc, 0, (cmd, err))
            json.loads(out)

    def test_input_not_modified(self):
        p = self.write("a.log", CANDUMP_L)
        before = Path(p).read_bytes()
        run("summary", p)
        self.assertEqual(Path(p).read_bytes(), before)
        self.assertEqual(sorted(x.name for x in self.dir.iterdir()), ["a.log"])


class SignalsTest(Base):
    def make(self):
        import math
        fr = []
        for i in range(800):
            t = i * 0.0125
            kph = 60 * (1 - math.cos(math.pi * t / 10)) / 2
            rpm = int(800 + kph * 45)
            sp = int(kph * 100)
            wheels = [10000 + int(kph * 100 * k) for k in (1.0, 1.003, 0.998, 1.001)]
            fr.append((t, "201", "%04X0000%04X0000" % (rpm, sp)))
            fr.append((t, "4B0", "".join("%04X" % w for w in wheels)))
            fr.append((t, "300", "%02X%02X" % (i % 16, 0x55)))      # counter + constant
            fr.append((t, "301", "%02X" % ((i * 37) % 256) + "00"))    # jumpy noise
        return self.write("f.log", synth_log(fr))

    def test_ranks_known_fields_groups_and_offset(self):
        rc, out, err = run("signals", self.make(), "--json", "--top", "12")
        self.assertEqual(rc, 0, err)
        d = json.loads(out)
        top = [(f["id"], f["pos"], f["width"], f["big"]) for f in d["fields"]]
        self.assertIn((0x201, 0, 2, True), top[:6])
        self.assertIn((0x201, 4, 2, True), top[:6])
        for pos in (0, 2, 4, 6):
            self.assertIn((0x4B0, pos, 2, True), top)
        self.assertFalse(any(t[0] in (0x300, 0x301) for t in top))
        g = d["groups"][0]
        self.assertEqual((g["id"], len(g["fields"]), g["offset_hint"]), (0x4B0, 4, 10000))
        pair = [x for x in d["pairs"] if {x["a"][:3], x["b"][:3]} == {"201"}]
        self.assertTrue(pair)
        self.assertGreater(pair[0]["r"], 0.95)
        rc, out, _ = run("signals", self.make())
        self.assertIn("offset ~10000?", out)
        self.assertIn("[assumed]", out)

    def test_id_filter_and_untimed(self):
        p = self.make()
        d = json.loads(run("signals", p, "--id", "0x201", "--json")[1])
        self.assertTrue(all(f["id"] == 0x201 for f in d["fields"]))
        self.assertEqual(run("signals", self.write("c.txt", CONSOLE))[0], 2)


class ExtraTest(Base):
    def test_tx_id_conflict_load_and_29bit(self):
        cap = self.write("c.log", synth_log([(0.0, "300", "00"), (0.1, "18FEF100", "00"), (0.2, "1F0000", "00")]))
        rc, out, err = run("conflicts", cap, "--json", "--all", "--tx-id", "0x300:0:20", "--tx-id", "18FEF100",
                           "--tx-id", "300x:1:10")
        self.assertEqual(rc, 0, err)
        d = json.loads(out)
        rows = {(r["id"], r["ext"], r["bus"]): r for r in d["rows"]}
        self.assertTrue(rows[(0x300, False, 0)]["verdict"].startswith("CONFLICT"))
        self.assertTrue(rows[(0x18FEF100, True, None)]["verdict"].startswith("CONFLICT"))
        self.assertEqual(rows[(0x300, True, 1)]["verdict"], "ok")      # 29-bit 0x300 is a different frame
        self.assertAlmostEqual(d["tx_frames_per_s"], 50 + 100)
        self.assertEqual(run("conflicts", cap, "--tx-id", "zz")[0], 2)
        self.assertEqual(run("conflicts", cap, "--tx-id", "300:7")[0], 2)

    def test_msq_missing_setting_is_not_invented(self):
        msq = self.write("t.msq", """<?xml version="1.0" encoding="UTF-8"?>
<msq xmlns="http://www.msefi.com/:msq"><page number="0" size="10">
<constant name="enableVerboseCanTx">"yes"</constant>
<constant name="verboseCanBaseAddress" units="">512</constant>
</page></msq>""")
        cap = self.write("c.log", synth_log([(0.0, "201", "00")]))
        rc, out, _ = run("conflicts", cap, "--msq", msq, "--json", "--all")
        d = json.loads(out)
        self.assertFalse(any(0x200 <= r["id"] <= 0x20B and not r["ext"] for r in d["rows"]))
        self.assertIn("nothing assumed", run("conflicts", cap, "--msq", msq)[1])

    def test_summary_gaps_backsteps_and_declared_duration(self):
        fr = [(i * 0.01, "100", "00") for i in range(100)] + [(3.0 + i * 0.01, "100", "00") for i in range(100)]
        d = json.loads(run("summary", self.write("g.log", synth_log(fr)), "--json")[1])
        self.assertEqual(len(d["silent_gaps"]), 1)
        self.assertAlmostEqual(d["silent_gaps"][0]["length_s"], 3.0 - 0.99, places=2)
        _, out, _ = run("summary", self.write("g.log", synth_log(fr)))
        self.assertIn("rates are lower bounds", out)
        trc = ("@ TEXT @ 3 @ 64 @ 0 @ 10 @ 57500 @ 00:00:57.500 @\r"
               "01,000000\t1\t0004\t100\t1\t00\t00000000\t.\t\r02,000000\t1\t0004\t100\t1\t00\t00000000\t.\t\r"
               "01,500000\t1\t0004\t100\t1\t00\t00000000\t.\t\r")
        p = self.write("h.trc", trc)
        c = can.load_capture(p)
        self.assertEqual(c.backsteps, 1)
        self.assertAlmostEqual(c.declared_duration, 57.5)
        rc, out, _ = run("summary", p)
        self.assertIn("time steps backwards in file order: 1", out)
        self.assertIn("header declares 57.500 s", out)
        self.assertIn("rates uncertain", out)



class ReviewFixTest(Base):
    def test_decode_29bit_with_ext_and_high_base(self):
        dbc = self.write("v.dbc", DBC)
        p = self.write("e.log", synth_log([(1.0, "00000201", "0102030405060708")]))
        rc, out, _ = run("decode", p, "--dbc", dbc)
        self.assertIn("nothing decoded", out)
        rc, out, err = run("decode", p, "--dbc", dbc, "--ext", "--signal", "RPM")
        self.assertEqual(rc, 0, err)
        self.assertIn("1 signals decoded", out)
        p = self.write("h.log", synth_log([(1.0, "01000001", "0102030405060708")]))
        rc, out, err = run("decode", p, "--dbc", dbc, "--base", "0x1000000", "--signal", "RPM")
        self.assertIn("1 signals decoded", out)

    def test_vector_relative_timestamps(self):
        text = ("date Fri Aug 22 04:06:40.786 pm 2025\nbase hex  timestamps relative\n"
                + "   0.010000 1  1fa             Rx   d 1 00\n" * 6)
        c = self.load(text, "r.asc")
        self.assertEqual([round(b.t - a.t, 3) for a, b in zip(c.frames, c.frames[1:])], [0.01] * 5)

    def test_candump_error_frames_are_counted_not_data(self):
        c = self.load("(1.000000) can0 20000004#0004000000000000\n(1.010000) can0 123#01\n"
                      "can0  20000004   [8]  00 04 00 00 00 00 00 00\n")
        self.assertEqual(len(c.frames), 1)
        self.assertEqual(c.error_frames, 2)


if __name__ == "__main__":
    unittest.main()

"""Tests for the reader of MTune definition files, on small synthetic files."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "plugins/ecu/skills/maxxecu/scripts"
sys.path.insert(0, str(SCRIPTS))

import maxxecu_defs as defs  # noqa: E402

SETTINGS = """<?xml version="1.0" encoding="Windows-1252" ?>
<ECUSettingsDefinitions version="1">
<!-- Varvtalsbegr\xe4nsare -->
<ECUSetting name="Limit A" minValue="600" maxValue="18000" scale="1" type="uint16" length="1" address="1" version="1.57"/>
<ECUSetting name="Limit B" minValue="120" maxValue="2000" scale="0.1" type="uint16" length="1" address="seq" unitClass="abspressure" gen="2"/>
<ECUSetting name="Level" type="int16" length="1" address="seq" spec="noscalesave"/>
</ECUSettingsDefinitions>"""
HELP = '<MaxxECUHelpfile><HelpDef name="Limit A">Two\nlines.</HelpDef></MaxxECUHelpfile>'
CHANNELS = """<ECURealtimeDataDefinitions version="1">
<ECURealtimeGroupDesc groupID="2" name="Engine"/>
<ECURealtimeGroup groupID="2">
<ECURealtimeDataItem name="Mixture" index="5" scale="0.001" type="int16" lookup="0=---;1=Warmup;2=ERROR"/>
<ECURealtimeDataItem name="Reason" index="584" scale="1" type="uint16" lookup="bitfields;0=None;1=Rev;64=Boost"/>
<ECURealtimeDataItem name="Gear" index="904" scale="1" type="int16" lookup="-3=Park;-1=Reverse;0=Neutral"/>
</ECURealtimeGroup></ECURealtimeDataDefinitions>"""


class DefsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "ecuSettingsDefinitions.xml").write_bytes(SETTINGS.encode("cp1252"))
            (folder / "helpDef.eng.xml").write_text(HELP, encoding="utf-8")
            (folder / "ecuRealtimeDataDefinitions.xml").write_text(CHANNELS, encoding="utf-8")
            cls.defs = defs.load(folder)

    def test_settings(self):
        a, b = self.defs.setting("Limit A"), self.defs.setting("Limit B")
        self.assertEqual((a.minimum, a.maximum, a.version, a.help, a.gen2_only), (600, 18000, "1.57", "Two lines.", False))
        self.assertEqual((b.unit, b.scale, b.gen2_only, b.raw), ("kPa abs", 0.1, True, False))
        self.assertTrue(self.defs.setting("Level").raw)

    def test_lookup_uses_the_raw_number(self):
        mixture = self.defs.channels[5]
        self.assertEqual((mixture.group, mixture.decode(0.001), mixture.decode(0.002)), ("Engine", "Warmup", "ERROR"))
        self.assertIsNone(mixture.decode(0.95))

    def test_bitfield(self):
        reason = self.defs.channels[584]
        self.assertEqual([reason.decode(v) for v in (0, 1, 65, 67)],
                         ["None", "Rev", "Rev + Boost", "Rev + Boost + unknown bit 2"])

    def test_negative_codes_keep_their_sign(self):
        gear = self.defs.channels[904]
        self.assertEqual([gear.decode(v) for v in (-3, -1, 0, 3)], ["Park", "Reverse", "Neutral", None])

    def test_wrong_folder(self):
        with tempfile.TemporaryDirectory() as name, self.assertRaises(defs.DefsError):
            defs.load(name)


if __name__ == "__main__":
    unittest.main()

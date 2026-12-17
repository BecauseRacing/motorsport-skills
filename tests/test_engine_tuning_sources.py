"""The engine-tuning skill cites sources by key; every key must lead somewhere."""

import re
import unittest

from support import REPO

REFERENCES = REPO / "plugins/ecu/skills/engine-tuning/references"
MARKER = re.compile(r"\[src:\s*([^\]]+)\]")
ROW = re.compile(r"^\| `([a-z0-9-]+)` \| \[.+?\]\((https?://\S+)\) \| .+ \| ([ABC]) \|$")


class EngineTuningSourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = "\n".join(path.read_text(encoding="utf-8") for path in sorted(REFERENCES.glob("sources*.md")))
        cls.lines = [line for line in text.splitlines() if line.startswith("| `") and "src:" not in line]
        cls.rows = [match for line in cls.lines if (match := ROW.match(line))]
        cls.cited = {}
        for path in REFERENCES.glob("*.md"):
            if path.name.startswith("sources"):
                continue
            for marker in MARKER.findall(path.read_text(encoding="utf-8")):
                for key in marker.split(","):
                    cls.cited.setdefault(key.strip(), set()).add(path.name)

    def test_rows_are_well_formed_and_unique(self):
        self.assertEqual(len(self.rows), len(self.lines), "malformed row in sources.md")
        for group, what in ((1, "key"), (2, "link")):
            values = [row[group] for row in self.rows]
            self.assertEqual({v for v in values if values.count(v) > 1}, set(), f"duplicate {what}")

    def test_every_citation_has_a_source(self):
        known = {row[1] for row in self.rows}
        missing = {key: sorted(files) for key, files in self.cited.items() if key not in known}
        self.assertEqual(missing, {})

    def test_every_source_is_cited(self):
        self.assertEqual(sorted({row[1] for row in self.rows} - self.cited.keys()), [])


if __name__ == "__main__":
    unittest.main()

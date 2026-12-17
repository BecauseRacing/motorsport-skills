import subprocess
import unittest
from unittest import mock

from support import RepoTestCase

import check_discovery


class CheckDiscoveryTest(RepoTestCase):
    def check(self, stdout: str, returncode: int = 0) -> int:
        self.skill("acme-one")
        self.skill("acme-two")
        result = subprocess.CompletedProcess([], returncode, stdout, "")
        with mock.patch.object(check_discovery, "run_cli", return_value=result):
            return self.run_tool(check_discovery)[0]

    def test_parse_count(self):
        self.assertEqual(check_discovery.parse_count("Found \x1b[32m12\x1b[39m skills\x1b[?25h"), 12)
        self.assertEqual(check_discovery.parse_count("Found 1 skill\n"), 1)
        self.assertIsNone(check_discovery.parse_count("No skills found"))

    def test_matching_count_passes(self):
        self.assertEqual(self.check("Found 2 skills"), 0)

    def test_failures(self):
        self.assertEqual(self.check("Found 1 skill"), 1)
        self.assertEqual(self.check("Found 3 skills"), 1)
        self.assertEqual(self.check("No skills found"), 1)
        self.assertEqual(self.check("Found 2 skills", returncode=1), 1)


if __name__ == "__main__":
    unittest.main()

"""Build throwaway repositories for the tool tests."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True  # the tests import skill scripts; keep their folders free of __pycache__
REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))


class RepoTestCase(unittest.TestCase):
    """Gives each test an empty repository at self.root."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / "plugins").mkdir()

    def write(self, path: str, text: str = "") -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def skill(self, name: str = "acme-one", *, plugin: str = "ecu", folder: str | None = None,
              extra: str = "", body: str = "# Skill\n") -> Path:
        """Create a valid skill; the arguments introduce faults."""
        text = f"---\nname: {name}\ndescription: A test skill.\nlicense: MIT\n{extra}---\n{body}"
        return self.write(f"plugins/{plugin}/skills/{folder or name}/SKILL.md", text).parent

    def run_tool(self, module, *args: str) -> tuple[int, str]:
        """Run a tool against the temporary repository; return exit code and output."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = module.main(list(args), root=self.root)
        return code, output.getvalue()

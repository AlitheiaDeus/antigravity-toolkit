#!/usr/bin/env python3
"""Unit tests for init_project_ctl.py."""

import tempfile
import unittest
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import init_project_ctl as ctl  # noqa: E402


class TestInitProjectCtl(unittest.TestCase):
    def test_creates_shell_with_self_curating_agents_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "fresh"
            result = ctl.init_project(target, blank=False, use_git=False)

            self.assertEqual(result["target"], str(target.resolve()))
            self.assertTrue((target / ".gitignore").is_file())
            self.assertTrue((target / "AGENTS.md").is_file())
            self.assertIn("agents-md-curator", (target / "AGENTS.md").read_text(encoding="utf-8"))
            self.assertTrue((target / "README.md").is_file())
            self.assertIn(f"# {target.name}", (target / "README.md").read_text(encoding="utf-8"))
            self.assertTrue((target / ".agents" / "skills" / ".gitkeep").is_file())
            self.assertTrue((target / ".agents" / "rules" / ".gitkeep").is_file())
            self.assertTrue((target / ".agents" / "handoff.md").is_file())
            self.assertEqual((target / ".agents" / "handoff.md").read_text(encoding="utf-8"), "")
            self.assertFalse((target / ".git").exists())

    def test_blank_flag_writes_empty_agents_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            ctl.init_project(target, blank=True, use_git=False)
            self.assertEqual((target / "AGENTS.md").read_text(encoding="utf-8"), "")

    def test_does_not_overwrite_existing_files_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "AGENTS.md").write_text("# My Custom Bible\n", encoding="utf-8")
            ctl.init_project(target, blank=True, use_git=False, force=False)
            self.assertEqual((target / "AGENTS.md").read_text(encoding="utf-8"), "# My Custom Bible\n")

    def test_force_overwrites_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "AGENTS.md").write_text("# Old\n", encoding="utf-8")
            ctl.init_project(target, blank=True, use_git=False, force=True)
            self.assertEqual((target / "AGENTS.md").read_text(encoding="utf-8"), "")

    def test_git_init_creates_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            ctl.init_project(target, blank=False, use_git=True)
            self.assertTrue((target / ".git").is_dir())


if __name__ == "__main__":
    unittest.main()

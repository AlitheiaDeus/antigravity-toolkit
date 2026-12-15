#!/usr/bin/env python3
"""Unit tests for session-handoff/scripts/handoff_ctl.py."""

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import handoff_ctl  # noqa: E402


def _init_git_repo(root: Path, with_gitignore: bool = True) -> None:
    subprocess.run(["git", "init"], cwd=str(root), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(root), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=str(root), check=True, capture_output=True)
    if with_gitignore:
        (root / ".gitignore").write_text(".agents/\n", encoding="utf-8")
    (root / "README.md").write_text("# Demo\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=str(root), check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=str(root), check=True, capture_output=True)


class TestHandoffCtl(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_write_and_read_with_gitignore_ok(self) -> None:
        _init_git_repo(self.root, with_gitignore=True)
        (self.root / "kanban.md").write_text("## In Progress\n- [FEAT-01] Add auth\n", encoding="utf-8")

        rc = handoff_ctl.main([
            "write",
            "--root", str(self.root),
            "--goal", "Fix token refresh",
            "-b", "Waiting on test fixture",
            "-d", "Tried mock clock, broke async loop",
            "-n", "Update auth.py:42",
        ])
        self.assertEqual(rc, 0)

        handoff = self.root / ".agents" / "handoff.md"
        self.assertTrue(handoff.exists())
        text = handoff.read_text(encoding="utf-8")
        self.assertIn("Fix token refresh", text)
        self.assertIn("Waiting on test fixture", text)
        self.assertIn("Tried mock clock, broke async loop", text)
        self.assertIn("Update auth.py:42", text)
        self.assertIn("[FEAT-01] Add auth", text)

        ignored, _ = handoff_ctl.check_gitignore(self.root)
        self.assertTrue(ignored)

    def test_warns_when_agents_not_in_gitignore(self) -> None:
        _init_git_repo(self.root, with_gitignore=False)
        ignored, _ = handoff_ctl.check_gitignore(self.root)
        self.assertFalse(ignored)

        # Non-git directory without .gitignore also warns
        plain_dir = self.root / "plain"
        plain_dir.mkdir()
        ignored_plain, _ = handoff_ctl.check_gitignore(plain_dir)
        self.assertFalse(ignored_plain)

        # Adding .agents/ to .gitignore in non-git dir clears warning
        (plain_dir / ".gitignore").write_text(".agents/\n", encoding="utf-8")
        ignored_plain_ok, _ = handoff_ctl.check_gitignore(plain_dir)
        self.assertTrue(ignored_plain_ok)

    def test_single_slot_overwrite(self) -> None:
        (self.root / ".gitignore").write_text(".agents/\n", encoding="utf-8")
        handoff_ctl.main(["write", "--root", str(self.root), "--goal", "First goal"])
        handoff_ctl.main(["write", "--root", str(self.root), "--goal", "Second goal"])
        text = (self.root / ".agents" / "handoff.md").read_text(encoding="utf-8")
        self.assertNotIn("First goal", text)
        self.assertIn("Second goal", text)

    def test_staleness_detection_branch_head_and_age(self) -> None:
        _init_git_repo(self.root, with_gitignore=True)
        handoff_ctl.main(["write", "--root", str(self.root), "--goal", "Check staleness"])

        # Advance HEAD and switch branch
        (self.root / "extra.txt").write_text("hi\n", encoding="utf-8")
        subprocess.run(["git", "add", "extra.txt"], cwd=str(self.root), check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", "second"], cwd=str(self.root), check=True, capture_output=True)
        subprocess.run(["git", "checkout", "-b", "feature/new"], cwd=str(self.root), check=True, capture_output=True)

        handoff_path = self.root / ".agents" / "handoff.md"
        text = handoff_path.read_text(encoding="utf-8")
        meta = handoff_ctl.parse_handoff_meta(text)
        warnings = handoff_ctl.check_staleness(meta, self.root, stale_days=3)
        self.assertTrue(any("Branch changed" in w for w in warnings))
        self.assertTrue(any("HEAD moved" in w for w in warnings))

        # Test age threshold
        old_ts = (datetime.now(timezone.utc).astimezone() - timedelta(days=5)).isoformat(timespec="seconds")
        warnings_old = handoff_ctl.check_staleness({"timestamp": old_ts}, self.root, stale_days=3)
        self.assertTrue(any("days old" in w for w in warnings_old))

    def test_clear_preserves_other_agents_files(self) -> None:
        (self.root / ".gitignore").write_text(".agents/\n", encoding="utf-8")
        skills_marker = self.root / ".agents" / "skills" / "keep.txt"
        skills_marker.parent.mkdir(parents=True)
        skills_marker.write_text("keep", encoding="utf-8")

        handoff_ctl.main(["write", "--root", str(self.root), "--goal", "Temp"])
        self.assertTrue((self.root / ".agents" / "handoff.md").exists())

        handoff_ctl.main(["clear", "--root", str(self.root)])
        self.assertFalse((self.root / ".agents" / "handoff.md").exists())
        self.assertTrue(skills_marker.exists())

    def test_read_and_status_when_missing(self) -> None:
        rc_read = handoff_ctl.main(["read", "--root", str(self.root)])
        rc_status = handoff_ctl.main(["status", "--root", str(self.root)])
        self.assertEqual(rc_read, 0)
        self.assertEqual(rc_status, 0)


if __name__ == "__main__":
    unittest.main()

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_manifest_ctl  # noqa: E402


class TestBuildManifestCtl(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

        (self.root / "README.md").write_text("# Demo Repo\nDoes cool stuff.\n", encoding="utf-8")
        (self.root / ".gitignore").write_text("ignored_dir/\n*.secret\n", encoding="utf-8")

        # Real source module
        (self.root / "src").mkdir()
        (self.root / "src" / "engine.py").write_text(
            '"""Core engine."""\nclass Runner:\n    def start(self, mode):\n        pass\n\ndef compute(x, y):\n    return x + y\n',
            encoding="utf-8",
        )

        # Scrappy bits that MUST be excluded
        (self.root / "debug_probe.py").write_text("print('scrappy')\n", encoding="utf-8")
        (self.root / "tmp_notes.py").write_text("x = 1\n", encoding="utf-8")
        (self.root / "package-lock.json").write_text("{}", encoding="utf-8")
        (self.root / "scratch").mkdir()
        (self.root / "scratch" / "junk.py").write_text("x = 2\n", encoding="utf-8")
        (self.root / "ignored_dir").mkdir()
        (self.root / "ignored_dir" / "hidden.py").write_text("x = 3\n", encoding="utf-8")

        # Test file
        (self.root / "tests").mkdir()
        (self.root / "tests" / "test_engine.py").write_text("def test_ok(): pass\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_harvest_excludes_scrappy_and_gitignored(self) -> None:
        data = build_manifest_ctl.harvest_repo(self.root)
        paths = [m["path"] for m in data["modules"]]
        self.assertIn("src/engine.py", paths)
        self.assertNotIn("debug_probe.py", paths)
        self.assertNotIn("tmp_notes.py", paths)
        self.assertNotIn("scratch/junk.py", paths)
        self.assertNotIn("ignored_dir/hidden.py", paths)
        self.assertEqual(data["test_count"], 1)

    def test_harvest_extracts_python_symbols(self) -> None:
        data = build_manifest_ctl.harvest_repo(self.root)
        engine = next(m for m in data["modules"] if m["path"] == "src/engine.py")
        self.assertEqual(engine["doc"], "Core engine.")
        self.assertIn("Runner(start)", engine["classes"])
        self.assertIn("compute(x, y)", engine["functions"])

    def test_ensure_gitignore_idempotent(self) -> None:
        changed1 = build_manifest_ctl.ensure_gitignore(self.root)
        changed2 = build_manifest_ctl.ensure_gitignore(self.root)
        self.assertTrue(changed1)
        self.assertFalse(changed2)
        gi_text = (self.root / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".agents/manifest*.md", gi_text)

    def test_cli_harvest_json_and_out(self) -> None:
        out_file = self.root / ".agents" / "raw.json"
        rc = build_manifest_ctl.main(["harvest", str(self.root), "--json", "--out", str(out_file)])
        self.assertEqual(rc, 0)
        parsed = json.loads(out_file.read_text(encoding="utf-8"))
        self.assertEqual(parsed["module_count"], 1)


if __name__ == "__main__":
    unittest.main()

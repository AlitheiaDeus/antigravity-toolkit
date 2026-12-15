import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import awooga_ctl  # noqa: E402


class TestAwoogaCtl(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

        # Create a sample skill
        skill_dir = self.root / "skills" / "sample-mapper"
        (skill_dir / "scripts").mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(
            "---\nname: sample-mapper\ndescription: >-\n  Maps architecture diagrams and telemetry.\n---\n# Sample\n",
            encoding="utf-8",
        )
        (skill_dir / "scripts" / "mapper_ctl.py").write_text(
            '"""Telemetry scout."""\ndef run_telemetry():\n    pass\n',
            encoding="utf-8",
        )

        # Create a sample standalone module
        src_dir = self.root / "src"
        src_dir.mkdir()
        (src_dir / "vibe_engine.py").write_text(
            '"""Evaluate semantic vibes and rank ideas."""\nclass VibeRanker:\n    pass\n',
            encoding="utf-8",
        )

        # Create a sample .roadmap/board.json
        roadmap_dir = self.root / ".roadmap"
        roadmap_dir.mkdir()
        (roadmap_dir / "board.json").write_text(
            json.dumps({
                "cards": {
                    "TKT-01": {"id": "TKT-01", "title": "Add telemetry export", "column": "todo", "kano": "performance"}
                }
            }),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_scout_collects_skills_modules_and_roadmap(self) -> None:
        report = awooga_ctl.scout_repo(self.root, query="telemetry architecture diagram")
        self.assertEqual(report["skill_count"], 1)
        self.assertGreaterEqual(report["module_count"], 2)
        self.assertEqual(report["roadmap_card_count"], 1)
        kinds = {item["kind"] for item in report["overlap_candidates"]}
        self.assertIn("skill", kinds)
        self.assertIn("roadmap_card", kinds)

    def test_scout_ignores_tests_and_hidden_dirs(self) -> None:
        tests_dir = self.root / "tests"
        tests_dir.mkdir()
        (tests_dir / "test_ignore.py").write_text("def test_x(): pass\n", encoding="utf-8")
        report = awooga_ctl.scout_repo(self.root)
        paths = [m["path"] for m in report["modules"]]
        self.assertFalse(any("test_ignore.py" in p for p in paths))

    def test_tiers_has_five_canonical_tiers(self) -> None:
        names = [t["tier"] for t in awooga_ctl.TIERS]
        self.assertEqual(
            names,
            ["AWOOGA", "Neuron Activation", "Double-Take", "It's Background", "Eternal Slop"],
        )

    def test_cli_scout_json_and_tiers(self) -> None:
        rc_tiers = awooga_ctl.main(["tiers", "--json"])
        self.assertEqual(rc_tiers, 0)
        rc_scout = awooga_ctl.main(["scout", str(self.root), "--query", "vibe rank", "--json"])
        self.assertEqual(rc_scout, 0)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Unit tests for cadence_gen.py."""

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import cadence_gen


class TestCadenceGen(unittest.TestCase):
    def test_ui_and_prose_targets(self):
        ui = cadence_gen.generate_cadence(target="ui", energy=0.8, divergence=0.6, clusters=3, seed="0xCA")
        self.assertEqual(len(ui["clusters"]), 3)
        for c in ui["clusters"]:
            self.assertIn("ui_motion", c)
            self.assertNotIn("prose_sequence_pacing", c)
            self.assertTrue(c["ui_motion"]["cubic_bezier"].startswith("cubic-bezier("))
            self.assertGreaterEqual(c["ui_motion"]["duration_ms"], 110)

        prose = cadence_gen.generate_cadence(target="prose", energy=0.3, divergence=0.7, clusters=2, seed="0xCA")
        for c in prose["clusters"]:
            self.assertIn("prose_sequence_pacing", c)
            self.assertNotIn("ui_motion", c)
            self.assertEqual(len(c["prose_sequence_pacing"]["sentence_word_contour"]), 5)

    def test_cli_output(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cadence_gen.main(["--target", "sequence", "--clusters", "2", "--seed", "beat", "--format", "json"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertIn("ui_motion", data["clusters"][0])
        self.assertIn("prose_sequence_pacing", data["clusters"][0])

        buf_md = io.StringIO()
        with redirect_stdout(buf_md):
            rc_md = cadence_gen.main(["--target", "any", "--clusters", "1", "--seed", "beat", "--format", "md"])
        self.assertEqual(rc_md, 0)
        self.assertIn("Cadence & Timing Roll", buf_md.getvalue())


if __name__ == "__main__":
    unittest.main()

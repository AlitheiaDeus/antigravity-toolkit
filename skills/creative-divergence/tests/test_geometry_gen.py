#!/usr/bin/env python3
"""Unit tests for geometry_gen.py."""

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import geometry_gen


class TestGeometryGen(unittest.TestCase):
    def test_determinism_and_clip_path_output(self):
        a = geometry_gen.generate_geometry(divergence=0.65, tactility=0.7, clusters=3, seed="0xA11CE")
        b = geometry_gen.generate_geometry(divergence=0.65, tactility=0.7, clusters=3, seed="0xA11CE")
        self.assertEqual(a, b)
        self.assertEqual(len(a["clusters"]), 3)
        for c in a["clusters"]:
            self.assertTrue(c["css"]["clip_path"].startswith("polygon("))
            self.assertTrue(c["css"]["clip_path"].endswith(")"))
            self.assertEqual(len(c["parameters"]["corners_mask"]), 4)
            ratios = c["proportions"]["grid_columns_ratio"]
            self.assertAlmostEqual(sum(ratios), 1.0, places=2)

    def test_cli_modes(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = geometry_gen.main(["--seed", "slate", "--clusters", "2", "--format", "json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(len(parsed["clusters"]), 2)

        buf_md = io.StringIO()
        with redirect_stdout(buf_md):
            rc_md = geometry_gen.main(["--seed", "slate", "--clusters", "1", "--format", "md"])
        self.assertEqual(rc_md, 0)
        self.assertIn("Geometry Divergence Roll", buf_md.getvalue())


if __name__ == "__main__":
    unittest.main()

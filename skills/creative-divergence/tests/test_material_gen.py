#!/usr/bin/env python3
"""Unit tests for material_gen.py."""

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import material_gen


class TestMaterialGen(unittest.TestCase):
    def test_seven_channel_anatomy_present(self):
        res = material_gen.generate_material(divergence=0.5, medium="mineral", clusters=3, seed="0x505")
        self.assertEqual(len(res["clusters"]), 3)
        expected_keys = {
            "1_silhouette_cut",
            "2_shadow_ground_coupling",
            "3_microstructure_law",
            "4_edge_rim_behavior",
            "5_optical_transport",
            "6_legibility_guard",
            "7_overlay_fx",
        }
        for c in res["clusters"]:
            ch = c["channels"]
            self.assertEqual(set(ch.keys()), expected_keys)
            self.assertGreaterEqual(ch["6_legibility_guard"]["min_text_contrast_ratio"], 4.5)
            self.assertGreater(ch["5_optical_transport"]["ior"], 1.0)

    def test_high_divergence_can_recombine_pseudo_physics(self):
        res = material_gen.generate_material(divergence=0.95, medium="any", clusters=8, seed="0x7777")
        modes = {c["synthesis_mode"] for c in res["clusters"]}
        self.assertIn("recombined_pseudo_physics", modes)

    def test_cli_json_and_md(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = material_gen.main(["--medium", "paper", "--clusters", "2", "--seed", "washi"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(len(data["clusters"]), 2)

        buf_md = io.StringIO()
        with redirect_stdout(buf_md):
            rc_md = material_gen.main(["--medium", "metal", "--clusters", "1", "--seed", "brass", "--format", "md"])
        self.assertEqual(rc_md, 0)
        self.assertIn("Material Physics Roll", buf_md.getvalue())


if __name__ == "__main__":
    unittest.main()

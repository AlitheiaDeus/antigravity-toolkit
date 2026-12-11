#!/usr/bin/env python3
"""Unit tests for lexico_gen.py."""

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import lexico_gen
from _divergence_lib import load_json_resource


class TestLexicoGen(unittest.TestCase):
    def test_all_ten_profiles_and_weighted_blends(self):
        phon = load_json_resource("phonotactics.json")["profiles"]
        self.assertGreaterEqual(len(phon), 10)
        for prof_name in phon:
            res = lexico_gen.generate_lexico(
                profiles_spec=prof_name,
                familiarity=0.75,
                sonority=0.65,
                syllables="2-3",
                per_cluster=4,
                clusters=1,
                seed=f"prof-{prof_name}",
            )
            cands = res["clusters"][0]["candidates"]
            self.assertEqual(len(cands), 4)
            for item in cands:
                tok = item["token"]
                self.assertTrue(tok[0].isupper())
                self.assertTrue(tok.isalpha())
                self.assertNotIn("kkk", tok.lower())
                self.assertNotIn("ttt", tok.lower())

        # Weighted blend test
        blended = lexico_gen.generate_lexico(
            profiles_spec="hellenic:0.6,uralic:0.4",
            familiarity=0.5,
            sonority=0.4,
            clusters=2,
            seed="0x99",
        )
        blend_names = [b["profile"] for b in blended["clusters"][0]["profile_blend"]]
        self.assertEqual(blend_names, ["hellenic", "uralic"])

    def test_soft_attractor_differentiation(self):
        attr_names = load_json_resource("attractor_weights.json")["names"]
        paul = lexico_gen._score_word_attractor("Paul", attr_names)
        jacob = lexico_gen._score_word_attractor("Jacob", attr_names)
        vance = lexico_gen._score_word_attractor("Vance", attr_names)
        sterling = lexico_gen._score_word_attractor("Sterling", attr_names)
        elara = lexico_gen._score_word_attractor("Elara", attr_names)

        self.assertEqual(paul["tier"], "baseline_common")
        self.assertEqual(jacob["tier"], "baseline_common")
        self.assertLess(paul["attractor_weight"], 0.35)
        self.assertEqual(vance["tier"], "slop_attractor")
        self.assertEqual(sterling["tier"], "slop_attractor")
        self.assertGreater(elara["attractor_weight"], 0.90)

    def test_cli_baby_name_preset(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = lexico_gen.main([
                "--familiarity", "0.9",
                "--sonority", "0.85",
                "--cadence", "soft-open",
                "--clusters", "2",
                "--seed", "0x2026",
            ])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(len(data["clusters"]), 2)
        self.assertEqual(len(data["clusters"][0]["root_splices"]), 2)
        for c in data["clusters"]:
            for item in c["candidates"]:
                # High-familiarity soft-open names should not contain jarring 4-consonant walls
                self.assertNotRegex(item["token"].lower(), r"[bcdfghjklmnpqrstvwxz]{4,}")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Unit tests for chroma_gen.py."""

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import chroma_gen
from _divergence_lib import contrast_ratio


class TestChromaGen(unittest.TestCase):
    def test_determinism_and_cluster_structure(self):
        a = chroma_gen.generate_chroma(divergence=0.7, polarity="dark", warmth=0.4, clusters=3, seed="0xBEEF")
        b = chroma_gen.generate_chroma(divergence=0.7, polarity="dark", warmth=0.4, clusters=3, seed="0xBEEF")
        self.assertEqual(a, b)
        self.assertEqual(len(a["clusters"]), 3)
        for c in a["clusters"]:
            self.assertEqual(c["polarity"], "dark")
            self.assertEqual(len(c["swatches"]), 5)

    def test_wcag_contrast_guarantees_across_polarities(self):
        for pol in ("light", "dark", "twilight"):
            res = chroma_gen.generate_chroma(divergence=0.8, polarity=pol, clusters=3, seed=f"pol-{pol}")
            for c in res["clusters"]:
                roles = c["roles"]
                self.assertGreaterEqual(contrast_ratio(roles["ink_primary"], roles["bg_surface"]), 6.0)
                self.assertGreaterEqual(contrast_ratio(roles["ink_muted"], roles["bg_surface"]), 3.2)
                self.assertGreaterEqual(contrast_ratio(roles["accent_ink"], roles["accent_primary"]), 4.5)

    def test_cli_json_and_md_output(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = chroma_gen.main(["--seed", "0x1234", "--clusters", "2", "--swatches", "6", "--format", "json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(len(parsed["clusters"]), 2)
        self.assertEqual(len(parsed["clusters"][0]["swatches"]), 6)

        buf_md = io.StringIO()
        with redirect_stdout(buf_md):
            rc_md = chroma_gen.main(["--seed", "0x1234", "--clusters", "1", "--format", "md"])
        self.assertEqual(rc_md, 0)
        self.assertIn("Chroma Divergence Roll", buf_md.getvalue())


if __name__ == "__main__":
    unittest.main()

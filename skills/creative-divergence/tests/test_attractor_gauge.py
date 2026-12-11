#!/usr/bin/env python3
"""Unit tests for attractor_gauge.py."""

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import attractor_gauge


class TestAttractorGauge(unittest.TestCase):
    def test_ordinary_commons_vs_synthetic_slop_weights(self):
        commons = attractor_gauge.evaluate_text("Paul and Jacob sorted linen ledgers under brass oil lamps.")
        self.assertEqual(commons["summary_counts"]["slop_attractors"], 0)
        self.assertGreaterEqual(commons["summary_counts"]["baseline_commons"], 2)
        self.assertLess(commons["overall_gravity"], 0.25)

        slop = attractor_gauge.evaluate_text(
            "Elara Vance and Sterling gazed into a crystal ball bathed in #6366f1 glow as a rich tapestry quietly hummed."
        )
        self.assertGreaterEqual(slop["summary_counts"]["slop_attractors"], 4)
        self.assertGreaterEqual(slop["summary_counts"]["genre_tropes"], 1)
        self.assertGreater(slop["overall_gravity"], 0.70)

    def test_metaphor_bleed_across_markdown_sections(self):
        doc = (
            "# Intro\nThe clockwork bellows drove every valve.\n\n"
            "## Mechanics\nBrass clockwork gears ratchet forward.\n\n"
            "## Naming\nThe clockwork guild stamps tokens.\n"
        )
        res = attractor_gauge.evaluate_text(doc)
        stems = [b["stem"] for b in res["metaphor_bleed"]]
        self.assertIn("clockw", stems)

    def test_non_blocking_default_exit_and_opt_in_strict(self):
        slop_text = "Elara Vance Sterling Aether Nexus #6366f1 rich tapestry quietly hummed."
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_default = attractor_gauge.main(["--text", slop_text, "--format", "json"])
        self.assertEqual(rc_default, 0)
        parsed = json.loads(buf.getvalue())
        self.assertGreater(parsed["overall_gravity"], 0.75)

        buf_strict = io.StringIO()
        with redirect_stdout(buf_strict):
            rc_strict = attractor_gauge.main(["--text", slop_text, "--strict", "--threshold", "0.75"])
        self.assertEqual(rc_strict, 1)


if __name__ == "__main__":
    unittest.main()

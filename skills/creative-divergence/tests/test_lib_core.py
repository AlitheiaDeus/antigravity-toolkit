#!/usr/bin/env python3
"""Unit tests for _divergence_lib (PRNG, OKLCH color math, WCAG contrast, IO)."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _divergence_lib import (
    clamp,
    contrast_ratio,
    derive_rng,
    ensure_contrast,
    fnv1a_32,
    get_user_cache_dir,
    hex_to_oklch,
    load_json_resource,
    load_jsonl_resource,
    oklab_distance,
    oklch_to_hex,
    relative_luminance,
    resolve_seed,
    soft_weighted_choice,
    soft_weighted_sample,
)


class TestPrngAndSeeds(unittest.TestCase):
    def test_resolve_seed_determinism_across_formats(self):
        s_hex, lbl_hex = resolve_seed("0x4F2A")
        self.assertEqual(s_hex, 0x4F2A)
        self.assertEqual(lbl_hex, "0x00004F2A")

        s_int, lbl_int = resolve_seed("20266")
        self.assertEqual(s_int, 20266)
        self.assertEqual(lbl_int, "0x00004F2A")

        s_str1, lbl_str1 = resolve_seed("kiln-glaze")
        s_str2, lbl_str2 = resolve_seed("kiln-glaze")
        self.assertEqual(s_str1, s_str2)
        self.assertEqual(lbl_str1, lbl_str2)
        self.assertNotEqual(fnv1a_32("a"), fnv1a_32("b"))

    def test_resolve_seed_random_when_omitted(self):
        s, lbl = resolve_seed(None)
        self.assertGreater(s, 0)
        self.assertTrue(lbl.startswith("0x"))

    def test_soft_weighted_sampling_no_hard_cutoffs(self):
        rng = derive_rng(12345, "test")
        items = ["rare", "common"]
        # Even at low temperature and tiny weight, soft sampling stays safe and deterministic
        picked = soft_weighted_choice(rng, items, [0.001, 0.999], temperature=1.0)
        self.assertIn(picked, items)

        sample = soft_weighted_sample(rng, ["a", "b", "c"], [0.2, 0.3, 0.5], k=2, temperature=1.2)
        self.assertEqual(len(sample), 2)
        self.assertEqual(len(set(sample)), 2)

    def test_clamp_swaps_bounds_if_inverted(self):
        self.assertEqual(clamp(5.0, 10.0, 2.0), 5.0)
        self.assertEqual(clamp(12.0, 0.0, 1.0), 1.0)


class TestColorMath(unittest.TestCase):
    def test_oklch_roundtrip_and_gamut_clamp(self):
        for target_hex in ("#2c3d55", "#b84a39", "#faf6ee", "#141110", "#3fa396"):
            L, C, H = hex_to_oklch(target_hex)
            rebuilt = oklch_to_hex(L, C, H)
            self.assertLess(oklab_distance(target_hex, rebuilt), 0.015)

        # Extreme out-of-gamut chroma must still clamp into valid #rrggbb
        clamped = oklch_to_hex(0.65, 0.45, 145.0)
        self.assertRegex(clamped, r"^#[0-9a-f]{6}$")

    def test_wcag_luminance_and_ensure_contrast(self):
        self.assertAlmostEqual(relative_luminance("#000000"), 0.0, places=5)
        self.assertAlmostEqual(relative_luminance("#ffffff"), 1.0, places=5)
        self.assertAlmostEqual(contrast_ratio("#000000", "#ffffff"), 21.0, places=2)

        # Low-contrast grey on light paper gets nudged to >= 4.5:1
        fixed_light = ensure_contrast("#faf6ee", "#b5b0a6", min_ratio=4.5)
        self.assertGreaterEqual(contrast_ratio("#faf6ee", fixed_light), 4.5)

        # Low-contrast slate on dark lacquer gets nudged to >= 6.0:1
        fixed_dark = ensure_contrast("#141110", "#454240", min_ratio=6.0)
        self.assertGreaterEqual(contrast_ratio("#141110", fixed_dark), 6.0)


class TestIoUtils(unittest.TestCase):
    def test_bundled_resources_load(self):
        phon = load_json_resource("phonotactics.json")
        self.assertIn("profiles", phon)
        self.assertGreaterEqual(len(phon["profiles"]), 10)

        spool = load_jsonl_resource("bootstrap_spool.jsonl")
        self.assertGreaterEqual(len(spool), 80)

    def test_cache_dir_env_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("CREATIVE_DIVERGENCE_CACHE_DIR")
            os.environ["CREATIVE_DIVERGENCE_CACHE_DIR"] = tmp
            try:
                resolved = get_user_cache_dir()
                self.assertEqual(resolved, Path(tmp))
            finally:
                if old is None:
                    os.environ.pop("CREATIVE_DIVERGENCE_CACHE_DIR", None)
                else:
                    os.environ["CREATIVE_DIVERGENCE_CACHE_DIR"] = old


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Unit tests for concept_walker.py (offline spool, mocked 2-hop walk, fallback)."""

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import concept_walker


class TestConceptWalker(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.old_cache = os.environ.get("CREATIVE_DIVERGENCE_CACHE_DIR")
        os.environ["CREATIVE_DIVERGENCE_CACHE_DIR"] = self.tmp_dir.name

    def tearDown(self):
        if self.old_cache is None:
            os.environ.pop("CREATIVE_DIVERGENCE_CACHE_DIR", None)
        else:
            os.environ["CREATIVE_DIVERGENCE_CACHE_DIR"] = self.old_cache
        self.tmp_dir.cleanup()

    def test_offline_bootstrap_orthogonal_clusters(self):
        res = concept_walker.walk_concepts(
            mode="offline",
            items_per_cluster=3,
            clusters=3,
            seed="0x4F2A",
        )
        self.assertEqual(res["live_fetched"], 0)
        self.assertGreaterEqual(res["spool_size"], 80)
        self.assertEqual(len(res["clusters"]), 3)
        for c in res["clusters"]:
            self.assertEqual(len(c["anchors"]), 3)
            self.assertEqual(len(set(c["domains_drawn"])), 3)

    def test_mocked_two_hop_live_walk_and_spool_persistence(self):
        def fake_fetcher(url: str, timeout: float):
            if "wikipedia.org" in url and "list=random" in url:
                return {"query": {"random": [{"title": "Astrolabe"}]}}
            if "wikipedia.org" in url and "titles=Astrolabe" in url:
                return {
                    "query": {
                        "pages": {
                            "1": {
                                "extract": "An astrolabe projects celestial stereographic coordinates onto engraved brass tympans calibrated by latitude.",
                                "links": [{"title": "Stereographic projection"}],
                            }
                        }
                    }
                }
            if "wikipedia.org" in url and "Stereographic_projection" in url:
                return {
                    "query": {
                        "pages": {
                            "2": {
                                "extract": "Stereographic projection preserves local angles conformally while mapping circles on the sphere to circles or lines on a flat brass plate.",
                                "links": [],
                            }
                        }
                    }
                }
            if "wiktionary.org" in url and "list=random" in url:
                return {"query": {"random": [{"title": "crazing"}]}}
            if "wiktionary.org" in url and "prop=extracts" in url:
                return {
                    "query": {
                        "pages": {
                            "3": {
                                "extract": "Crazing refers to a network of fine hairline cracks across ceramic glaze caused by thermal contraction mismatch."
                            }
                        }
                    }
                }
            if "metmuseum.org" in url and "search" in url:
                return {"objectIDs": [4041]}
            if "metmuseum.org" in url and "objects/" in url:
                return {
                    "title": "Brass Mariner Quadrant",
                    "medium": "Cast and engraved brass with plumb bob",
                    "culture": "European",
                    "dimensions": "14.2 x 14.2 cm",
                }
            if "openlibrary.org" in url:
                return {
                    "docs": [
                        {
                            "title": "Treatise on Horological Escapements",
                            "first_publish_year": 1887,
                            "subject": ["Horology", "Pendulums"],
                        }
                    ]
                }
            if "gbif.org" in url:
                return {
                    "results": [
                        {
                            "key": 99123,
                            "scientificName": "Erodium cicutarium",
                            "kingdom": "Plantae",
                            "family": "Geraniaceae",
                            "taxonomicStatus": "ACCEPTED",
                        }
                    ]
                }
            return {}

        res = concept_walker.walk_concepts(
            mode="harvest",
            hops=2,
            harvest_count=5,
            seed="mock-walk",
            fetcher=fake_fetcher,
        )
        self.assertGreater(res["harvested_count"], 0)
        self.assertGreater(res["newly_cached"], 0)
        spool_file = Path(self.tmp_dir.name) / "concept_spool.jsonl"
        self.assertTrue(spool_file.exists())

        # Re-running same harvest should deduplicate instead of duplicating entries
        res2 = concept_walker.walk_concepts(
            mode="harvest",
            hops=2,
            harvest_count=5,
            seed="mock-walk",
            fetcher=fake_fetcher,
        )
        self.assertEqual(res2["newly_cached"], 0)

    def test_auto_mode_graceful_fallback_on_network_error(self):
        def failing_fetcher(url: str, timeout: float):
            raise urllib.error.URLError("sandbox blocked")

        res = concept_walker.walk_concepts(
            mode="auto",
            hops=2,
            items_per_cluster=3,
            clusters=2,
            seed="offline-safe",
            fetcher=failing_fetcher,
        )
        self.assertEqual(res["live_fetched"], 0)
        self.assertEqual(len(res["clusters"]), 2)
        self.assertEqual(len(res["clusters"][0]["anchors"]), 3)

    def test_cli_offline_md_and_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = concept_walker.main(["--mode", "offline", "--clusters", "2", "--seed", "0x55", "--format", "json"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(len(data["clusters"]), 2)

        buf_md = io.StringIO()
        with redirect_stdout(buf_md):
            rc_md = concept_walker.main(["--mode", "offline", "--clusters", "1", "--seed", "0x55", "--format", "md"])
        self.assertEqual(rc_md, 0)
        self.assertIn("Concept Walker Roll", buf_md.getvalue())


if __name__ == "__main__":
    unittest.main()

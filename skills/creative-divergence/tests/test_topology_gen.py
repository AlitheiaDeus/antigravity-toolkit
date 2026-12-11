#!/usr/bin/env python3
"""Unit tests for topology_gen.py."""

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import topology_gen


class TestTopologyGen(unittest.TestCase):
    def test_divination_and_narrative_domains(self):
        div = topology_gen.generate_topology(domain="divination", complexity=0.75, clusters=3, seed="0x19")
        self.assertEqual(len(div["clusters"]), 3)
        for c in div["clusters"]:
            self.assertEqual(len(c["state_modifiers"]), 2)
            self.assertIn("[READING_MEDIUM]", c["neutral_slot_skeleton"])

        nar = topology_gen.generate_topology(domain="narrative", complexity=0.3, clusters=2, seed="0x19")
        self.assertEqual(len(nar["clusters"]), 2)
        for c in nar["clusters"]:
            self.assertEqual(len(c["state_modifiers"]), 1)
            self.assertIn("[SCARCITY_DRIVER]", c["neutral_slot_skeleton"])

    def test_cli_output(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = topology_gen.main(["--domain", "game", "--clusters", "2", "--seed", "0x77", "--format", "json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(len(parsed["clusters"]), 2)

        buf_md = io.StringIO()
        with redirect_stdout(buf_md):
            rc_md = topology_gen.main(["--domain", "architecture", "--clusters", "1", "--seed", "0x77", "--format", "md"])
        self.assertEqual(rc_md, 0)
        self.assertIn("Topology Divergence Roll", buf_md.getvalue())


if __name__ == "__main__":
    unittest.main()

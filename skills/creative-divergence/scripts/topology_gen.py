#!/usr/bin/env python3
"""
topology_gen.py - Relational, Causal & Structural System Skeleton Generator.

Escapes default hierarchies (4 classical elements, binary good/evil, linear
3-act escalation) by emitting concrete partition geometries, causal loops,
state modifiers, and neutral slot skeletons.
"""

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _divergence_lib import clamp, derive_rng, emit_output, resolve_seed, soft_weighted_choice

PARTITION_GEOMETRIES = [
    {
        "id": "five_node_nontransitive_ring",
        "domains": ["divination", "game", "narrative"],
        "slots": 5,
        "structure": "Non-transitive 5-suit cycle where every node dominates two distant neighbors and yields to two adjacent ones.",
    },
    {
        "id": "asymmetric_3x3_cross_ledger",
        "domains": ["divination", "architecture", "game"],
        "slots": 9,
        "structure": "3x3 matrix crossing physical phase (solid/fluid/vapor or fixed/drift/fracture) against social custody (oath/toll/leak).",
    },
    {
        "id": "double_entry_counterfoil",
        "domains": ["divination", "narrative", "architecture"],
        "slots": 6,
        "structure": "Split ledger pairing 3 visible claims against 3 hidden offsets; meaning arises strictly from residue between paired halves.",
    },
    {
        "id": "waxing_waning_decad",
        "domains": ["divination", "narrative", "game"],
        "slots": 10,
        "structure": "10-step directional ladder where ranks 1-5 accumulate tension and ranks 6-10 invert cost onto whoever holds position.",
    },
    {
        "id": "concentric_quorum_shells",
        "domains": ["architecture", "game", "narrative"],
        "slots": 4,
        "structure": "4 nested concentric rings: inner core dictates invariant law, outer perimeter absorbs noisy external shock.",
    },
    {
        "id": "triadic_arbitration_court",
        "domains": ["narrative", "divination", "game"],
        "slots": 3,
        "structure": "Three mutually suspicious authorities where any two can overrule the third, forcing rotating unstable coalitions.",
    },
]

CAUSAL_ENGINES = [
    {
        "id": "depleting_shared_reservoir",
        "domains": ["narrative", "game", "divination"],
        "mechanic": "Every draw or action drains a single shared communal pool; late participants inherit warped high-stakes remainder states.",
    },
    {
        "id": "split_custody_lock",
        "domains": ["narrative", "game", "architecture"],
        "mechanic": "No single actor holds complete authority or truth; reconciliation requires physically reuniting mismatched halves held by rivals.",
    },
    {
        "id": "delayed_side_effect_debt",
        "domains": ["narrative", "game", "divination"],
        "mechanic": "Immediate relief registers cleanly now while compounding an invisible structural offset that triggers three turns later.",
    },
    {
        "id": "observer_mutated_evidence",
        "domains": ["divination", "narrative", "game"],
        "mechanic": "Inspecting or consulting a record alters its future state so repeated queries yield shifted readings.",
    },
    {
        "id": "irreversible_ratchet_scar",
        "domains": ["narrative", "game", "architecture"],
        "mechanic": "Progress locks forward via permanent notches; backtracking is impossible, forcing actors to repurpose old commitments.",
    },
    {
        "id": "calibration_drift_brokerage",
        "domains": ["architecture", "narrative", "divination"],
        "mechanic": "Measurement tools slowly drift out of alignment unless periodically cross-checked against an external neutral benchmark.",
    },
]

STATE_MODIFIERS = [
    ("neighbor_contagion", "Adjacent slots bleed properties into neighbors across shared borders."),
    ("occlusion_reading", "What is covered, absent, or unplayed carries stronger weight than what is visible."),
    ("threshold_inversion", "Passing a fixed saturation cap flips the sign of accumulated bonuses into liabilities."),
    ("axis_rotation", "Orienting a piece 90 degrees swaps its actor role into a passive environmental constraint."),
    ("parity_resonance", "Matching odd/even ranks across non-adjacent positions triggers delayed secondary coupling."),
    ("provenance_decay", "Each handoff degrades fidelity by one tier unless re-anchored to a physical token."),
]

DOMAIN_SLOT_TEMPLATES = {
    "divination": ["[READING_MEDIUM]", "[SUIT_OR_AXIS_SET]", "[RANK_PROGRESSION]", "[REVERSAL_OR_NOISE_RULE]", "[LOOKUP_TABLE_KEY]"],
    "narrative": ["[SCARCITY_DRIVER]", "[FACTION_FAULT_LINE]", "[ESCALATION_RATCHET]", "[HIDDEN_COST_LEDGER]", "[RESOLUTION_COST]"],
    "game": ["[CORE_RESOURCE_LOOP]", "[ASYMMETRY_RULE]", "[INFO_FOG_MECHANIC]", "[RECOVERY_OR_LOCK]", "[ENDSTATE_TRIGGER]"],
    "architecture": ["[BOUNDARY_CONTRACT]", "[STATE_OWNERSHIP]", "[DRIFT_DETECTION]", "[ISOLATION_SHELL]", "[FAILURE_CONTAINMENT]"],
    "any": ["[PRIMARY_MEDIUM]", "[PARTITION_AXES]", "[CAUSAL_TENSION]", "[MODIFIER_RULE]", "[OUTPUT_SHAPE]"],
}


def generate_topology(
    domain: str = "any",
    complexity: float = 0.55,
    clusters: int = 3,
    seed: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate structural topologies, causal dynamics, and neutral slot skeletons."""
    seed_int, seed_label = resolve_seed(seed)
    comp = clamp(complexity, 0.0, 1.0)
    n_clusters = int(clamp(clusters, 1, 8))

    out_clusters: List[Dict[str, Any]] = []
    for idx in range(n_clusters):
        rng = derive_rng(seed_int, f"topology:{idx}")

        p_weights = [
            3.5 if (domain == "any" or domain in p["domains"]) else 0.4 + comp * 0.4
            for p in PARTITION_GEOMETRIES
        ]
        part = soft_weighted_choice(rng, PARTITION_GEOMETRIES, p_weights, temperature=0.75 + comp * 0.65)

        c_weights = [
            3.5 if (domain == "any" or domain in c["domains"]) else 0.4 + comp * 0.4
            for c in CAUSAL_ENGINES
        ]
        causal = soft_weighted_choice(rng, CAUSAL_ENGINES, c_weights, temperature=0.75 + comp * 0.65)

        n_mods = 1 if comp < 0.45 else 2
        mod_pool = list(STATE_MODIFIERS)
        rng.shuffle(mod_pool)
        modifiers = [{"id": m[0], "rule": m[1]} for m in mod_pool[:n_mods]]

        slots = list(DOMAIN_SLOT_TEMPLATES.get(domain, DOMAIN_SLOT_TEMPLATES["any"]))

        out_clusters.append({
            "cluster_id": idx + 1,
            "domain": domain,
            "partition_geometry": {
                "id": part["id"],
                "slot_count": part["slots"],
                "structure": part["structure"],
            },
            "causal_engine": {
                "id": causal["id"],
                "mechanic": causal["mechanic"],
            },
            "state_modifiers": modifiers,
            "neutral_slot_skeleton": slots,
        })

    return {
        "generator": "topology_gen",
        "seed_id": seed_label,
        "params": {"domain": domain, "complexity": round(comp, 2)},
        "clusters": out_clusters,
    }


def _render_md(payload: Dict[str, Any]) -> str:
    lines = [f"# Topology Divergence Roll (`{payload['seed_id']}`)", ""]
    for c in payload["clusters"]:
        pg = c["partition_geometry"]
        ce = c["causal_engine"]
        lines.append(f"## Cluster {c['cluster_id']}: `{pg['id']}` + `{ce['id']}`")
        lines.append(f"- **Partition ({pg['slot_count']} slots)**: {pg['structure']}")
        lines.append(f"- **Causal Engine**: {ce['mechanic']}")
        for m in c["state_modifiers"]:
            lines.append(f"- **Modifier (`{m['id']}`)**: {m['rule']}")
        lines.append(f"- **Neutral Slots**: `{'`, `'.join(c['neutral_slot_skeleton'])}`")
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate non-default relational, causal, and table topologies."
    )
    parser.add_argument(
        "--domain",
        choices=["any", "narrative", "divination", "game", "architecture"],
        default="any",
    )
    parser.add_argument("--complexity", type=float, default=0.55, help="Structural density dial [0.0..1.0]")
    parser.add_argument("--clusters", type=int, default=3, help="Number of clusters [1..8]")
    parser.add_argument("--seed", default=None, help="Deterministic seed (hex, int, or string)")
    parser.add_argument("--format", choices=["json", "md"], default="json")
    args = parser.parse_args(argv)

    payload = generate_topology(
        domain=args.domain,
        complexity=args.complexity,
        clusters=args.clusters,
        seed=args.seed,
    )
    emit_output(payload, fmt=args.format, md_renderer=_render_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

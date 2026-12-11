#!/usr/bin/env python3
"""
cadence_gen.py - Physical Motion Timing & Narrative/Sequence Pacing Generator.

Replaces default `ease-in-out 200ms` UI transitions and monotonous medium-length
LLM prose triplets with physical oscillator parameters and asymmetric rhythm contours.
"""

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _divergence_lib import clamp, derive_rng, emit_output, resolve_seed, soft_weighted_choice

MOTION_PROFILES = [
    {
        "id": "underdamped_spring",
        "feel": "Crisp snap with subtle physical overshoot and clean settle.",
        "bezier_base": [0.22, 1.18, 0.36, 1.00],
        "mass": (0.8, 1.2),
        "stiffness": (260, 420),
        "damping": (18, 26),
        "contour": "short-burst -> micro-rebound -> steady hold",
    },
    {
        "id": "clockwork_detent",
        "feel": "Deadbeat mechanical click locking firmly into discrete stops without recoil.",
        "bezier_base": [0.16, 1.00, 0.24, 1.00],
        "mass": (0.6, 0.9),
        "stiffness": (420, 620),
        "damping": (34, 46),
        "contour": "clip-short -> crisp pause -> clip-short",
    },
    {
        "id": "viscous_capillary",
        "feel": "Weighted fluid glide with deliberate launch resistance and damped tail.",
        "bezier_base": [0.32, 0.08, 0.14, 1.00],
        "mass": (1.4, 2.2),
        "stiffness": (140, 220),
        "damping": (28, 38),
        "contour": "long-draw -> unhurried drift -> quiet rest",
    },
    {
        "id": "ballistic_arrest",
        "feel": "Rapid initial impulse decelerating sharply against a physical stop.",
        "bezier_base": [0.06, 0.92, 0.18, 1.00],
        "mass": (0.9, 1.3),
        "stiffness": (340, 520),
        "damping": (26, 36),
        "contour": "punch-opener -> compressed run -> sudden halt",
    },
    {
        "id": "hydraulic_counterweight",
        "feel": "Measured balanced transfer suited to heavy drawers, panels, and scene pivots.",
        "bezier_base": [0.42, 0.04, 0.20, 1.00],
        "mass": (1.8, 2.8),
        "stiffness": (110, 190),
        "damping": (24, 34),
        "contour": "build-clause -> counterweight turn -> clipped close",
    },
]

POLYRHYTHMS = ["3:2", "5:4", "7:4", "4:3", "5:3", "8:5"]


def generate_cadence(
    target: str = "any",
    energy: float = 0.5,
    divergence: float = 0.55,
    clusters: int = 3,
    seed: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate physical UI motion profiles and narrative/sequence pacing contours."""
    seed_int, seed_label = resolve_seed(seed)
    eng = clamp(energy, 0.0, 1.0)
    div = clamp(divergence, 0.0, 1.0)
    n_clusters = int(clamp(clusters, 1, 8))

    out_clusters: List[Dict[str, Any]] = []
    for idx in range(n_clusters):
        rng = derive_rng(seed_int, f"cadence:{idx}")
        weights = [
            1.0 + (0.6 * eng if p["id"] in ("underdamped_spring", "ballistic_arrest", "clockwork_detent") else 0.5 * (1.0 - eng))
            for p in MOTION_PROFILES
        ]
        prof = soft_weighted_choice(rng, MOTION_PROFILES, weights, temperature=0.7 + div * 0.7)

        # Compute UI physics timing scaled by energy
        base_ms = 420.0 - eng * 230.0
        duration_ms = int(round(clamp(base_ms + rng.uniform(-35, 45) * (0.4 + div), 110, 680)))
        stagger_ms = int(round(clamp((48.0 - eng * 26.0) + rng.uniform(-6, 10), 12, 90)))
        bz = [
            round(clamp(prof["bezier_base"][0] + rng.uniform(-0.04, 0.04) * div, 0.02, 0.95), 2),
            round(clamp(prof["bezier_base"][1] + rng.uniform(-0.06, 0.06) * div, 0.0, 1.35), 2),
            round(clamp(prof["bezier_base"][2] + rng.uniform(-0.04, 0.04) * div, 0.05, 0.95), 2),
            1.0,
        ]
        mass = round(rng.uniform(*prof["mass"]), 2)
        stiffness = int(round(rng.uniform(*prof["stiffness"]) * (0.85 + eng * 0.35)))
        damping = int(round(rng.uniform(*prof["damping"])))

        # Compute prose / sequence prosody metrics
        poly = soft_weighted_choice(rng, POLYRHYTHMS, [1.0] * len(POLYRHYTHMS), temperature=0.8 + div * 0.6)
        base_len = 16.0 - eng * 5.0
        wave = [
            int(round(clamp(base_len * mult + rng.uniform(-2, 3), 3, 34)))
            for mult in (0.45, 1.35, 0.70, 1.60, 0.35)
        ]
        pause_density = round(clamp(0.45 - eng * 0.25 + rng.uniform(-0.08, 0.12), 0.10, 0.70), 2)

        entry: Dict[str, Any] = {
            "cluster_id": idx + 1,
            "oscillator_profile": prof["id"],
            "feel": prof["feel"],
        }
        if target in ("any", "ui", "sequence"):
            entry["ui_motion"] = {
                "duration_ms": duration_ms,
                "stagger_ms": stagger_ms,
                "cubic_bezier": f"cubic-bezier({bz[0]}, {bz[1]}, {bz[2]}, {bz[3]})",
                "spring": {"mass": mass, "stiffness": stiffness, "damping": damping},
            }
        if target in ("any", "prose", "sequence"):
            entry["prose_sequence_pacing"] = {
                "polyrhythm_ratio": poly,
                "contour_shape": prof["contour"],
                "sentence_word_contour": wave,
                "pause_rest_density": pause_density,
            }
        out_clusters.append(entry)

    return {
        "generator": "cadence_gen",
        "seed_id": seed_label,
        "params": {"target": target, "energy": round(eng, 2), "divergence": round(div, 2)},
        "clusters": out_clusters,
    }


def _render_md(payload: Dict[str, Any]) -> str:
    lines = [f"# Cadence & Timing Roll (`{payload['seed_id']}`)", ""]
    for c in payload["clusters"]:
        lines.append(f"## Cluster {c['cluster_id']}: `{c['oscillator_profile']}`")
        lines.append(f"- **Feel**: {c['feel']}")
        if "ui_motion" in c:
            ui = c["ui_motion"]
            lines.append(
                f"- **UI Motion**: `{ui['duration_ms']}ms` (`stagger {ui['stagger_ms']}ms`), "
                f"`{ui['cubic_bezier']}`, spring `{ui['spring']}`"
            )
        if "prose_sequence_pacing" in c:
            pr = c["prose_sequence_pacing"]
            lines.append(
                f"- **Prose / Sequence Pacing**: polyrhythm `{pr['polyrhythm_ratio']}`, "
                f"word contour `{pr['sentence_word_contour']}` ({pr['contour_shape']}), "
                f"rest density `{pr['pause_rest_density']}`"
            )
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate physical UI timing and asymmetric narrative/sequence pacing profiles."
    )
    parser.add_argument("--target", choices=["any", "ui", "prose", "sequence"], default="any")
    parser.add_argument("--energy", type=float, default=0.5, help="Kinetic intensity dial [0.0..1.0]")
    parser.add_argument("--divergence", type=float, default=0.55, help="Divergence dial [0.0..1.0]")
    parser.add_argument("--clusters", type=int, default=3, help="Number of clusters [1..8]")
    parser.add_argument("--seed", default=None, help="Deterministic seed (hex, int, or string)")
    parser.add_argument("--format", choices=["json", "md"], default="json")
    args = parser.parse_args(argv)

    payload = generate_cadence(
        target=args.target,
        energy=args.energy,
        divergence=args.divergence,
        clusters=args.clusters,
        seed=args.seed,
    )
    emit_output(payload, fmt=args.format, md_renderer=_render_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

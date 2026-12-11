#!/usr/bin/env python3
"""
geometry_gen.py - Parametric Contour, Edge Geometry & Spatial Proportion Generator.

Outputs continuous mathematical silhouette parameters (Lamé superellipses,
Fourier harmonics, chamfers, notches, deckled edges), CSS clip-paths, and
typographic/layout ratio systems. Zero external dependencies.
"""

import argparse
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _divergence_lib import clamp, derive_rng, emit_output, resolve_seed, soft_weighted_choice

CONTOUR_FAMILIES = [
    ("superellipse", 1.0, "Continuous Lamé superellipse balancing machined and organic tension."),
    ("harmonic_wave", 0.85, "Superellipse modulated by multi-frequency Fourier perimeter waves."),
    ("chamfer_slab", 0.95, "Symmetric 45-degree beveled corners for instrument and architectural slabs."),
    ("notched_housing", 0.90, "Asymmetric opposing corner cuts for technical housings and tabs."),
    ("deckled_perimeter", 0.80, "Irregular micro-stepped perimeter modeling torn paper or cleft stone."),
    ("stepped_ledge", 0.75, "Terraced asymmetric corner ledges inspired by cleaved mineral strata."),
]

TYPE_SCALES = [
    ("minor_third", 1.200),
    ("major_third", 1.250),
    ("perfect_fourth", 1.333),
    ("golden_section", 1.618),
    ("silver_ratio", 1.414),
    ("augmented_fourth", 1.414),
    ("major_second", 1.125),
    ("subharmonic_step", 1.272),
]


def _pts_to_clip_path(pts: Sequence[Tuple[float, float]]) -> str:
    formatted = ", ".join(f"{x * 100:.2f}% {y * 100:.2f}%" for x, y in pts)
    return f"polygon({formatted})"


def _is_corner_active(theta: float, mask: Sequence[bool]) -> bool:
    c = math.cos(theta)
    s = math.sin(theta)
    if c < 0 and s < 0:
        return mask[0]
    if c >= 0 and s < 0:
        return mask[1]
    if c >= 0 and s >= 0:
        return mask[2]
    return mask[3]


def _build_superellipse(exponent_n: float, mask: Sequence[bool], samples: int = 48) -> str:
    exp = 2.0 / clamp(exponent_n, 1.4, 14.0)
    pts: List[Tuple[float, float]] = []
    for i in range(samples):
        theta = (i / samples) * math.pi * 2.0
        c = math.cos(theta)
        s = math.sin(theta)
        if not _is_corner_active(theta, mask):
            m = max(abs(c), abs(s)) or 1.0
            pts.append((clamp(0.5 + 0.5 * c / m, 0.0, 1.0), clamp(0.5 + 0.5 * s / m, 0.0, 1.0)))
            continue
        lx = math.copysign(abs(c) ** exp, c)
        ly = math.copysign(abs(s) ** exp, s)
        pts.append((clamp(0.5 + lx * 0.5, 0.0, 1.0), clamp(0.5 + ly * 0.5, 0.0, 1.0)))
    return _pts_to_clip_path(pts)


def _build_harmonic_wave(
    exponent_n: float, amp: float, p1: float, p2: float, mask: Sequence[bool], samples: int = 56
) -> str:
    exp = 2.0 / clamp(exponent_n, 2.0, 10.0)
    pts: List[Tuple[float, float]] = []
    for i in range(samples):
        theta = (i / samples) * math.pi * 2.0
        c = math.cos(theta)
        s = math.sin(theta)
        if not _is_corner_active(theta, mask):
            m = max(abs(c), abs(s)) or 1.0
            pts.append((clamp(0.5 + 0.5 * c / m, 0.0, 1.0), clamp(0.5 + 0.5 * s / m, 0.0, 1.0)))
            continue
        bx = math.copysign(abs(c) ** exp, c)
        by = math.copysign(abs(s) ** exp, s)
        wave = amp * (0.65 * math.sin(theta * 4.0 + p1) + 0.35 * math.cos(theta * 7.0 + p2))
        pts.append((
            clamp(0.5 + bx * (0.5 - amp) + c * wave, 0.0, 1.0),
            clamp(0.5 + by * (0.5 - amp) + s * wave, 0.0, 1.0),
        ))
    return _pts_to_clip_path(pts)


def _build_chamfer_slab(amt: float) -> str:
    cx = clamp(amt, 0.010, 0.075)
    cy = clamp(cx * 1.15, 0.010, 0.090)
    return _pts_to_clip_path([
        (cx, 0.0), (1.0 - cx, 0.0), (1.0, cy), (1.0, 1.0 - cy),
        (1.0 - cx, 1.0), (cx, 1.0), (0.0, 1.0 - cy), (0.0, cy),
    ])


def _build_notched_housing(amt: float, flip: bool) -> str:
    c = clamp(amt * 1.15, 0.012, 0.085)
    cy = clamp(c * 1.25, 0.014, 0.10)
    if not flip:
        return _pts_to_clip_path([
            (0.0, 0.0), (1.0 - c, 0.0), (1.0, cy),
            (1.0, 1.0), (c, 1.0), (0.0, 1.0 - cy),
        ])
    return _pts_to_clip_path([
        (c, 0.0), (1.0, 0.0), (1.0, 1.0 - cy),
        (1.0 - c, 1.0), (0.0, 1.0), (0.0, cy),
    ])


def _build_deckled_perimeter(rng, amp: float, steps: int = 12) -> str:
    pts: List[Tuple[float, float]] = []
    jitter = lambda: rng.uniform(0.0, amp)
    for i in range(steps + 1):
        pts.append((clamp(i / steps, 0.0, 1.0), clamp(amp * 0.6 if i in (0, steps) else jitter(), 0.0, 0.04)))
    for i in range(1, steps + 1):
        pts.append((clamp(1.0 - (amp * 0.6 if i == steps else jitter()), 0.96, 1.0), clamp(i / steps, 0.0, 1.0)))
    for i in range(1, steps + 1):
        pts.append((clamp(1.0 - i / steps, 0.0, 1.0), clamp(1.0 - (amp * 0.6 if i == steps else jitter()), 0.96, 1.0)))
    for i in range(1, steps):
        pts.append((clamp(jitter(), 0.0, 0.04), clamp(1.0 - i / steps, 0.0, 1.0)))
    return _pts_to_clip_path(pts)


def _build_stepped_ledge(amt: float) -> str:
    s1 = clamp(amt * 0.7, 0.01, 0.05)
    s2 = clamp(amt * 1.3, 0.02, 0.09)
    return _pts_to_clip_path([
        (0.0, 0.0), (1.0 - s2, 0.0), (1.0 - s2, s1), (1.0, s1),
        (1.0, 1.0), (s2, 1.0), (s2, 1.0 - s1), (0.0, 1.0 - s1),
    ])


def generate_geometry(
    divergence: float = 0.55,
    tactility: float = 0.45,
    clusters: int = 3,
    seed: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate parametric silhouette contours, CSS geometry, and layout proportions."""
    seed_int, seed_label = resolve_seed(seed)
    div = clamp(divergence, 0.0, 1.0)
    tact = clamp(tactility, 0.0, 1.0)
    n_clusters = int(clamp(clusters, 1, 8))

    out_clusters: List[Dict[str, Any]] = []
    for idx in range(n_clusters):
        rng = derive_rng(seed_int, f"geometry:{idx}")
        weights = [
            w * (1.0 + div * 0.35 if name in ("harmonic_wave", "deckled_perimeter", "stepped_ledge") else 1.0)
            for name, w, _ in CONTOUR_FAMILIES
        ]
        family, _, family_desc = soft_weighted_choice(rng, CONTOUR_FAMILIES, weights, temperature=0.75 + div * 0.7)

        mask_choices = [
            [True, True, True, True],
            [True, True, False, False],
            [True, False, True, False],
            [False, True, True, True],
        ]
        corners_mask = soft_weighted_choice(
            rng,
            mask_choices,
            [0.58, 0.16, 0.14, 0.12 + div * 0.12],
            temperature=0.8 + div * 0.4,
        )

        contour_params: Dict[str, Any] = {"corners_mask": corners_mask}
        if family == "superellipse":
            exp_n = round(rng.uniform(2.2, 4.2 + tact * 4.6), 2)
            clip_path = _build_superellipse(exp_n, corners_mask)
            contour_params["lame_exponent_n"] = exp_n
            radius_px = round(8.0 + (1.0 - tact) * 12.0, 1)
        elif family == "harmonic_wave":
            exp_n = round(rng.uniform(2.8, 6.2), 2)
            amp = round(0.004 + tact * 0.011, 4)
            p1 = round(rng.uniform(0.0, math.tau), 3)
            p2 = round(rng.uniform(0.0, math.tau), 3)
            clip_path = _build_harmonic_wave(exp_n, amp, p1, p2, corners_mask)
            contour_params.update({"lame_exponent_n": exp_n, "wave_amp": amp, "phase_rad": [p1, p2]})
            radius_px = round(10.0 + (1.0 - tact) * 8.0, 1)
        elif family == "chamfer_slab":
            amt = round(0.018 + tact * 0.042, 4)
            clip_path = _build_chamfer_slab(amt)
            contour_params["chamfer_pct"] = amt
            radius_px = 0.0
        elif family == "notched_housing":
            amt = round(0.018 + tact * 0.045, 4)
            flip = rng.random() > 0.5
            clip_path = _build_notched_housing(amt, flip)
            contour_params.update({"notch_pct": amt, "flipped": flip})
            radius_px = 2.0
        elif family == "deckled_perimeter":
            amp = round(0.004 + tact * 0.012, 4)
            clip_path = _build_deckled_perimeter(rng, amp)
            contour_params["erosion_amp"] = amp
            radius_px = 1.0
        else:  # stepped_ledge
            amt = round(0.02 + tact * 0.045, 4)
            clip_path = _build_stepped_ledge(amt)
            contour_params["ledge_step_pct"] = amt
            radius_px = 0.0

        # Layout & typographic intervals
        scale_name, base_ratio = soft_weighted_choice(
            rng, TYPE_SCALES, [1.0] * len(TYPE_SCALES), temperature=0.7 + div * 0.6
        )
        tuned_ratio = round(clamp(base_ratio + rng.uniform(-0.04, 0.04) * div, 1.10, 1.75), 3)

        # Asymmetric grid splits avoiding plain 50/50 or 33/33/33 defaults when divergence > 0.35
        split_a = round(rng.uniform(0.24, 0.42 if div > 0.35 else 0.48), 3)
        split_b = round(1.0 - split_a, 3)
        grid_ratios = [split_a, split_b] if rng.random() > 0.4 else [
            round(split_a * 0.72, 3),
            round(split_a * 0.28 + 0.14, 3),
            round(1.0 - (split_a * 0.72 + split_a * 0.28 + 0.14), 3),
        ]

        border_width_px = 0.0 if (family == "superellipse" and tact < 0.25) else round(1.0 + tact * 1.5, 1)
        whitespace_pct = round(clamp(28.0 + (1.0 - tact) * 20.0 + rng.uniform(-6.0, 8.0), 18.0, 56.0), 1)

        out_clusters.append({
            "cluster_id": idx + 1,
            "contour_family": family,
            "summary": family_desc,
            "parameters": contour_params,
            "css": {
                "clip_path": clip_path,
                "border_radius_md": f"{radius_px:.0f}px",
                "border_width": f"{border_width_px:.1f}px",
            },
            "proportions": {
                "type_scale_name": scale_name,
                "type_scale_ratio": tuned_ratio,
                "grid_columns_ratio": grid_ratios,
                "whitespace_target_pct": whitespace_pct,
            },
        })

    return {
        "generator": "geometry_gen",
        "seed_id": seed_label,
        "params": {"divergence": round(div, 2), "tactility": round(tact, 2)},
        "clusters": out_clusters,
    }


def _render_md(payload: Dict[str, Any]) -> str:
    lines = [f"# Geometry Divergence Roll (`{payload['seed_id']}`)", ""]
    for c in payload["clusters"]:
        p = c["proportions"]
        lines.append(f"## Cluster {c['cluster_id']}: `{c['contour_family']}`")
        lines.append(f"- **Summary**: {c['summary']}")
        lines.append(f"- **Parameters**: `{c['parameters']}`")
        lines.append(f"- **CSS Radius / Border**: `{c['css']['border_radius_md']}` / `{c['css']['border_width']}`")
        lines.append(
            f"- **Layout Proportions**: `{p['type_scale_name']}` ({p['type_scale_ratio']}), "
            f"grid `{p['grid_columns_ratio']}`, whitespace `{p['whitespace_target_pct']}%`"
        )
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate parametric contour math, CSS clip-paths, and spatial proportions."
    )
    parser.add_argument("--divergence", type=float, default=0.55, help="Divergence dial [0.0..1.0]")
    parser.add_argument("--tactility", type=float, default=0.45, help="Physical cut/edge crispness [0.0..1.0]")
    parser.add_argument("--clusters", type=int, default=3, help="Number of clusters [1..8]")
    parser.add_argument("--seed", default=None, help="Deterministic seed (hex, int, or string)")
    parser.add_argument("--format", choices=["json", "md"], default="json")
    args = parser.parse_args(argv)

    payload = generate_geometry(
        divergence=args.divergence,
        tactility=args.tactility,
        clusters=args.clusters,
        seed=args.seed,
    )
    emit_output(payload, fmt=args.format, md_renderer=_render_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

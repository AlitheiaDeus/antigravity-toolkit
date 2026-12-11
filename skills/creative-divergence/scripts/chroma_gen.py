#!/usr/bin/env python3
"""
chroma_gen.py - Continuous OKLCH Color Chord & Contrast-Verified Role Generator.

Steers palette direction away from baseline AI color defaults using continuous
OKLCH perceptual sampling, warmth bias, and WCAG contrast enforcement.
Zero external dependencies (Python 3.8+ stdlib).
"""

import argparse
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _divergence_lib import (
    clamp,
    contrast_ratio,
    derive_rng,
    emit_output,
    ensure_contrast,
    hex_to_oklch,
    load_json_resource,
    oklab_distance,
    oklch_to_hex,
    relative_luminance,
    resolve_seed,
    soft_weighted_choice,
)

CHORD_STRATEGIES = [
    ("analogous_drift", [0.0, 26.0, 58.0, -18.0, 14.0], 0.9),
    ("split_complement", [0.0, 152.0, 208.0, 22.0, -30.0], 1.0),
    ("mineral_triad", [0.0, 114.0, 236.0, 32.0, 148.0], 1.0),
    ("asymmetric_quad", [0.0, 74.0, 168.0, 258.0, 18.0], 0.95),
    ("filament_tension", [0.0, 180.0, 88.0, 272.0, 12.0], 0.85),
    ("pigment_bridge", [0.0, 44.0, 136.0, 186.0, -28.0], 0.95),
]


def _pick_anchor_hue(rng, warmth: float, divergence: float) -> float:
    """Sample a continuous base hue steered by warmth (-1 cool, +1 warm) and divergence."""
    w = clamp(warmth, -1.0, 1.0)
    if abs(w) < 0.08:
        base_hue = rng.uniform(0.0, 360.0)
    else:
        # Warm center near ~42 deg (ochre/terracotta/amber); cool center near ~212 deg (slate/teal/cobalt)
        center = 42.0 if w > 0 else 212.0
        spread = (1.0 - abs(w) * 0.65) * (95.0 + divergence * 45.0)
        base_hue = (center + rng.gauss(0.0, spread * 0.55)) % 360.0

    # Gently nudge off the over-indexed SaaS indigo peak (265 deg) proportional to divergence
    if divergence > 0.35:
        dist_indigo = abs(((base_hue - 265.0 + 180.0) % 360.0) - 180.0)
        if dist_indigo < 18.0 * divergence:
            shift = (24.0 + rng.uniform(8.0, 36.0)) * (1.0 if rng.random() > 0.5 else -1.0)
            base_hue = (base_hue + shift) % 360.0
    return base_hue


def _derive_semantic_roles(
    swatches: List[str],
    polarity: str,
    accent_hue: float,
) -> Dict[str, Any]:
    """Derive 15 contrast-verified semantic UI/theme tokens from raw swatches."""
    by_lum = sorted(swatches, key=relative_luminance)
    darkest = by_lum[0]
    lightest = by_lum[-1]

    # Pick most chromatic swatch with separation from canvas anchor
    by_chroma = sorted(swatches, key=lambda h: hex_to_oklch(h)[1], reverse=True)
    canvas_anchor = darkest if polarity in ("dark", "twilight") else lightest
    accent_primary = next(
        (c for c in by_chroma if contrast_ratio(c, canvas_anchor) >= 2.2),
        by_chroma[0],
    )
    accent_secondary = next(
        (c for c in by_chroma if c != accent_primary and oklab_distance(c, accent_primary) > 0.10),
        by_chroma[min(1, len(by_chroma) - 1)],
    )

    _, c_dark, h_dark = hex_to_oklch(darkest)
    _, c_light, h_light = hex_to_oklch(lightest)

    if polarity == "light":
        bg_canvas = oklch_to_hex(0.945, min(c_light, 0.032), h_light)
        bg_surface = oklch_to_hex(0.978, min(c_light, 0.018), h_light)
        bg_elevated = oklch_to_hex(0.918, min(c_light, 0.036), h_light)
        bg_subtle = oklch_to_hex(0.962, min(c_light, 0.024), h_light)
        border_subtle = oklch_to_hex(0.845, min(max(c_dark, 0.01), 0.04), h_dark)
        border_strong = oklch_to_hex(0.690, min(max(c_dark, 0.015), 0.055), h_dark)
        ink_seed = oklch_to_hex(0.215, min(c_dark, 0.045), h_dark)
        ink_primary = ensure_contrast(bg_surface, ink_seed, min_ratio=6.5)
        muted_seed = oklch_to_hex(0.455, min(c_dark, 0.04), h_dark)
        ink_muted = ensure_contrast(bg_surface, muted_seed, min_ratio=3.6)
        status_L = 0.50
    elif polarity == "twilight":
        bg_canvas = oklch_to_hex(0.245, min(c_dark, 0.048), h_dark)
        bg_surface = oklch_to_hex(0.295, min(c_dark, 0.052), h_dark)
        bg_elevated = oklch_to_hex(0.345, min(c_dark, 0.055), h_dark)
        bg_subtle = oklch_to_hex(0.268, min(c_dark, 0.045), h_dark)
        border_subtle = oklch_to_hex(0.415, min(max(c_light, 0.015), 0.05), h_dark)
        border_strong = oklch_to_hex(0.555, min(max(c_light, 0.02), 0.06), h_dark)
        ink_seed = oklch_to_hex(0.915, min(c_light, 0.03), h_light)
        ink_primary = ensure_contrast(bg_surface, ink_seed, min_ratio=6.0)
        muted_seed = oklch_to_hex(0.730, min(c_light, 0.035), h_light)
        ink_muted = ensure_contrast(bg_surface, muted_seed, min_ratio=3.5)
        status_L = 0.72
    else:  # dark
        bg_canvas = oklch_to_hex(0.165, min(c_dark, 0.038), h_dark)
        bg_surface = oklch_to_hex(0.215, min(c_dark, 0.042), h_dark)
        bg_elevated = oklch_to_hex(0.270, min(c_dark, 0.046), h_dark)
        bg_subtle = oklch_to_hex(0.190, min(c_dark, 0.038), h_dark)
        border_subtle = oklch_to_hex(0.335, min(max(c_light, 0.012), 0.045), h_dark)
        border_strong = oklch_to_hex(0.485, min(max(c_light, 0.018), 0.055), h_dark)
        ink_seed = oklch_to_hex(0.935, min(c_light, 0.026), h_light)
        ink_primary = ensure_contrast(bg_surface, ink_seed, min_ratio=6.5)
        muted_seed = oklch_to_hex(0.725, min(c_light, 0.032), h_light)
        ink_muted = ensure_contrast(bg_surface, muted_seed, min_ratio=3.6)
        status_L = 0.74

    accent_ink = ensure_contrast(accent_primary, ink_primary, min_ratio=4.5)

    # Harmonize status hues subtly toward the palette's accent temperature
    def _harmonize(target_hue: float) -> str:
        blended_h = (target_hue * 0.85 + accent_hue * 0.15) % 360.0
        raw = oklch_to_hex(status_L, 0.135, blended_h)
        return ensure_contrast(bg_surface, raw, min_ratio=3.5)

    roles = {
        "bg_canvas": bg_canvas,
        "bg_surface": bg_surface,
        "bg_elevated": bg_elevated,
        "bg_subtle": bg_subtle,
        "border_subtle": border_subtle,
        "border_strong": border_strong,
        "ink_primary": ink_primary,
        "ink_muted": ink_muted,
        "accent_primary": accent_primary,
        "accent_secondary": accent_secondary,
        "accent_ink": accent_ink,
        "status_info": _harmonize(242.0),
        "status_ok": _harmonize(148.0),
        "status_warn": _harmonize(74.0),
        "status_error": _harmonize(26.0),
    }

    checks = {
        "ink_on_surface": round(contrast_ratio(roles["ink_primary"], roles["bg_surface"]), 2),
        "ink_on_canvas": round(contrast_ratio(roles["ink_primary"], roles["bg_canvas"]), 2),
        "muted_on_surface": round(contrast_ratio(roles["ink_muted"], roles["bg_surface"]), 2),
        "accent_ink_on_accent": round(contrast_ratio(roles["accent_ink"], roles["accent_primary"]), 2),
    }
    return {"roles": roles, "contrast_checks": checks}


def _compute_baseline_overlap(swatches: List[str], color_attractors: Dict[str, Any]) -> Dict[str, Any]:
    """Score soft OKLab proximity to high-mass AI color defaults (non-blocking)."""
    slop_hexes = color_attractors.get("slop_attractors", {})
    closest_name = None
    max_overlap = 0.0
    for sw in swatches:
        for hex_code, meta in slop_hexes.items():
            dist = oklab_distance(sw, hex_code)
            # Distance 0 -> 1.0 * weight; distance >= 0.22 -> ~0.0
            proximity = clamp(1.0 - (dist / 0.22), 0.0, 1.0)
            weighted = proximity * float(meta.get("weight", 0.85))
            if weighted > max_overlap:
                max_overlap = weighted
                closest_name = f"{hex_code} ({meta.get('label', 'attractor')})"
    return {
        "score": round(max_overlap, 3),
        "closest_attractor": closest_name if max_overlap > 0.15 else None,
    }


def generate_chroma(
    divergence: float = 0.6,
    polarity: str = "auto",
    warmth: float = 0.0,
    swatch_count: int = 5,
    clusters: int = 3,
    seed: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate coherent perceptual color chord clusters and verified semantic roles."""
    seed_int, seed_label = resolve_seed(seed)
    div = clamp(divergence, 0.0, 1.0)
    w_bias = clamp(warmth, -1.0, 1.0)
    n_swatches = int(clamp(swatch_count, 5, 7))
    n_clusters = int(clamp(clusters, 1, 8))

    weights_data = load_json_resource("attractor_weights.json")
    color_attractors = weights_data.get("colors", {})

    out_clusters: List[Dict[str, Any]] = []
    for idx in range(n_clusters):
        rng = derive_rng(seed_int, f"chroma:{idx}")
        strategy_name, offsets, _ = soft_weighted_choice(
            rng,
            CHORD_STRATEGIES,
            [s[2] for s in CHORD_STRATEGIES],
            temperature=0.6 + div * 0.8,
        )

        pol = polarity
        if pol == "auto":
            pol = soft_weighted_choice(
                rng,
                ["light", "dark", "twilight"],
                [0.44, 0.38, 0.18 + div * 0.24],
                temperature=1.0,
            )

        base_hue = _pick_anchor_hue(rng, w_bias, div)
        hue_jitter = 6.0 + div * 22.0

        # Build lightness & chroma profile per swatch slot
        if pol == "light":
            L_targets = [0.95, 0.84, 0.60, 0.44, 0.22, 0.72, 0.34]
        elif pol == "twilight":
            L_targets = [0.24, 0.36, 0.62, 0.75, 0.91, 0.50, 0.82]
        else:
            L_targets = [0.16, 0.28, 0.64, 0.76, 0.93, 0.48, 0.84]

        swatches: List[str] = []
        oklch_specs: List[Dict[str, float]] = []
        for s_idx in range(n_swatches):
            offset = offsets[s_idx % len(offsets)] + (s_idx // len(offsets)) * 37.0
            h_deg = (base_hue + offset + rng.uniform(-hue_jitter, hue_jitter)) % 360.0

            base_L = L_targets[s_idx % len(L_targets)]
            L = clamp(base_L + rng.uniform(-0.04, 0.04), 0.09, 0.97)

            # Grounds stay restrained; middle accents carry controlled pigment chroma
            if s_idx in (0, n_swatches - 1):
                C = rng.uniform(0.012, 0.032 + div * 0.025)
            elif s_idx == 1:
                C = rng.uniform(0.025, 0.075 + div * 0.04)
            else:
                C = rng.uniform(0.07 + div * 0.03, 0.145 + div * 0.085)

            hex_val = oklch_to_hex(L, C, h_deg)
            L_actual, C_actual, h_actual = hex_to_oklch(hex_val)
            swatches.append(hex_val)
            oklch_specs.append({
                "hex": hex_val,
                "L": round(L_actual, 3),
                "C": round(C_actual, 3),
                "H": round(h_actual, 1),
            })

        derived = _derive_semantic_roles(swatches, pol, base_hue)
        overlap = _compute_baseline_overlap(swatches, color_attractors)

        out_clusters.append({
            "cluster_id": idx + 1,
            "strategy": strategy_name,
            "polarity": pol,
            "anchor_hue_deg": round(base_hue, 1),
            "swatches": oklch_specs,
            "roles": derived["roles"],
            "contrast_checks": derived["contrast_checks"],
            "baseline_overlap": overlap,
        })

    return {
        "generator": "chroma_gen",
        "seed_id": seed_label,
        "params": {
            "divergence": round(div, 2),
            "polarity": polarity,
            "warmth": round(w_bias, 2),
            "swatches": n_swatches,
        },
        "clusters": out_clusters,
    }


def _render_md(payload: Dict[str, Any]) -> str:
    lines = [f"# Chroma Divergence Roll (`{payload['seed_id']}`)", ""]
    for c in payload["clusters"]:
        sw_list = " ".join(f"`{s['hex']}`" for s in c["swatches"])
        lines.append(f"## Cluster {c['cluster_id']}: {c['strategy']} ({c['polarity']}, anchor {c['anchor_hue_deg']}°)")
        lines.append(f"- **Swatches**: {sw_list}")
        lines.append(
            f"- **Contrast**: ink/surface `{c['contrast_checks']['ink_on_surface']}:1`, "
            f"accent_ink `{c['contrast_checks']['accent_ink_on_accent']}:1`"
        )
        lines.append(f"- **Baseline Overlap**: `{c['baseline_overlap']['score']}`")
        roles = c["roles"]
        lines.append(
            f"- **Core Roles**: canvas `{roles['bg_canvas']}`, surface `{roles['bg_surface']}`, "
            f"ink `{roles['ink_primary']}`, accent `{roles['accent_primary']}`, secondary `{roles['accent_secondary']}`"
        )
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate continuous OKLCH color chords and contrast-verified UI/theme roles."
    )
    parser.add_argument("--divergence", type=float, default=0.6, help="Divergence dial [0.0..1.0]")
    parser.add_argument("--polarity", choices=["auto", "light", "dark", "twilight"], default="auto")
    parser.add_argument("--warmth", type=float, default=0.0, help="Hue warmth bias [-1.0 cool .. +1.0 warm]")
    parser.add_argument("--swatches", type=int, default=5, help="Swatches per cluster [5..7]")
    parser.add_argument("--clusters", type=int, default=3, help="Number of clusters [1..8]")
    parser.add_argument("--seed", default=None, help="Deterministic seed (hex, int, or string)")
    parser.add_argument("--format", choices=["json", "md"], default="json")
    args = parser.parse_args(argv)

    payload = generate_chroma(
        divergence=args.divergence,
        polarity=args.polarity,
        warmth=args.warmth,
        swatch_count=args.swatches,
        clusters=args.clusters,
        seed=args.seed,
    )
    emit_output(payload, fmt=args.format, md_renderer=_render_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

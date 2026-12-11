#!/usr/bin/env python3
"""
material_gen.py - 7-Channel Physical & Literature-Derived Pseudo-Physics Material Synthesizer.

Models materials as interacting mechanical, geological, optical, and boundary
systems (microstructure law, optical transport, edge behavior, ground shadow,
and foreground legibility guard) rather than shallow texture adjectives.
"""

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _divergence_lib import clamp, derive_rng, emit_output, resolve_seed, soft_weighted_choice

MICROSTRUCTURES = [
    {
        "id": "twill_2x2_crimp",
        "medium": "textile",
        "law": "Orthogonal warp/weft bundles floating over-2/under-2 and stepping 1 tow per row to produce 45-deg diagonal crimp.",
        "metrics": {"float_ratio": "2:2", "step_offset": 1, "crimp_angle_deg": 45.0},
        "silhouette": "tailored_chamfer_or_hem",
        "edge_rim": "folded_selvedge_stitch",
        "optical": "anisotropic_orthogonal_phase",
        "shadow": "tinted_umbra",
    },
    {
        "id": "sashiko_tension_grid",
        "medium": "textile",
        "law": "Hand-stitched running floats adhering strictly to a 3:2 thread-to-gap ratio with clean voids at line intersections.",
        "metrics": {"stitch_to_gap_ratio": 1.5, "vertex_clearance_mm": 1.2},
        "silhouette": "quilted_superellipse",
        "edge_rim": "bound_indigo_fold",
        "optical": "lambertian_pucker_occlusion",
        "shadow": "soft_padded_umbra",
    },
    {
        "id": "developable_d_cone_facets",
        "medium": "paper",
        "law": "Inextensible sheet collapsing into near-zero Gaussian curvature (K~0) flat facets linked by point d-cones and sharp crease ridges.",
        "metrics": {"gaussian_curvature": 0.0, "ridge_width_px": 1.2},
        "silhouette": "facet_perturbed_polygon",
        "edge_rim": "sharp_creased_rim",
        "optical": "piecewise_planar_dot_product",
        "shadow": "warped_lifted_contact",
    },
    {
        "id": "nagashizuki_bast_web",
        "medium": "paper",
        "law": "Suspended 5-15mm cellulose bast fibers shaken bidirectionally into a cloudy translucent mat with ragged outer deckle.",
        "metrics": {"fiber_length_mm": [5.0, 15.0], "translucency_alpha": 0.22},
        "silhouette": "organic_deckle_tear",
        "edge_rim": "feathered_fiber_fringe",
        "optical": "lambertian_backlit_scatter",
        "shadow": "tight_warm_paper_lift",
    },
    {
        "id": "desiccation_shrinkage_plates",
        "medium": "mineral",
        "law": "Evaporative tensile stress fracturing clay crust into convex polygonal plates separated by deep ambient-occluded shrinkage fissures.",
        "metrics": {"fissure_depth_ratio": 0.38, "plate_curl_deg": 4.5},
        "silhouette": "fractured_polygonal_plate",
        "edge_rim": "beveled_dry_fissure_lip",
        "optical": "matte_dust_crevice_occlusion",
        "shadow": "crumbly_dry_umbra",
    },
    {
        "id": "calcite_stylolite_matrix",
        "medium": "mineral",
        "law": "Metamorphosed CaCO3 matrix crossed by jagged pressure-solution stylolite seams concentrating insoluble graphite and clay.",
        "metrics": {"subsurface_penetration_mm": 1.6, "vein_feather_sigma": 2.4},
        "silhouette": "honed_architectural_slab",
        "edge_rim": "half_bullnose_eased_bevel",
        "optical": "subsurface_calcite_fresnel",
        "shadow": "heavy_stone_slab_umbra",
    },
    {
        "id": "slaty_cleavage_ledges",
        "medium": "mineral",
        "law": "Parallel aligned mica planes fracturing into stepped planar sedimentary ledges coated with dry mineral dust.",
        "metrics": {"step_drop_mm": 0.8, "cleavage_angle_deg": 0.0},
        "silhouette": "stepped_natural_cleft",
        "edge_rim": "layered_split_shale_steps",
        "optical": "stepped_ledge_lambertian",
        "shadow": "sharp_layered_offset",
    },
    {
        "id": "abrasive_hairline_grooves",
        "medium": "metal",
        "law": "Parallel 180-320 grit abrasive micro-scratches stretching conductive specular highlights perpendicular to the brush vector.",
        "metrics": {"grit_grade": 240, "anisotropy_ratio": 6.5},
        "silhouette": "precision_cnc_chamfer",
        "edge_rim": "45deg_machined_catchlight",
        "optical": "anisotropic_conductor_lobe",
        "shadow": "cool_metallic_penumbra",
    },
    {
        "id": "planished_concave_dimples",
        "medium": "metal",
        "law": "Cold-forged overlapping concave spherical hammer dimples bounded by work-hardened rims acting as curved micro-mirrors.",
        "metrics": {"dimple_radius_mm": 4.2, "rim_hardening_delta": 0.18},
        "silhouette": "forged_irregular_contour",
        "edge_rim": "rolled_work_hardened_lip",
        "optical": "concave_crescent_specular",
        "shadow": "grounded_dark_metallic",
    },
    {
        "id": "dual_roughness_oxide_crust",
        "medium": "metal",
        "law": "Porous hydrated iron(III) oxide crusts lifting in matte islands off semi-metallic dark magnetite mill scale.",
        "metrics": {"oxide_coverage": 0.58, "roughness_split": [0.92, 0.34]},
        "silhouette": "pitted_weathered_edge",
        "edge_rim": "flaking_oxide_rim",
        "optical": "dual_roughness_bimetallic",
        "shadow": "heavy_warm_umber",
    },
    {
        "id": "chladni_nodal_relief",
        "medium": "organic",
        "law": "Standing-wave nodal lines cos(n*pi*x)cos(m*pi*y) +/- cos(m*pi*x)cos(n*pi*y) = 0 accumulating fine mineral ridges.",
        "metrics": {"mode_pair": [3, 5], "nodal_ridge_height_mm": 0.9},
        "silhouette": "machined_resonant_plate",
        "edge_rim": "chamfered_acoustic_rim",
        "optical": "smooth_saddle_relief",
        "shadow": "crisp_plate_umbra",
    },
    {
        "id": "viscous_meniscus_wax",
        "medium": "organic",
        "law": "Cooled resin/beeswax pool preserving thermal flow ripples, micro-bubbles, and a surface-tension perimeter meniscus lip.",
        "metrics": {"subsurface_penetration_mm": 2.8, "meniscus_radius_mm": 1.8},
        "silhouette": "poured_organic_lobe",
        "edge_rim": "rounded_meniscus_lip",
        "optical": "warm_subsurface_fresnel",
        "shadow": "tight_glossy_contact",
    },
    {
        "id": "fluted_reeded_ribs",
        "medium": "optical",
        "law": "World-vertical cylindrical ribs compressing horizontal background rays via Snell refraction with total-internal-reflection dark seams.",
        "metrics": {"rib_pitch_px": 14.0, "ior": 1.52},
        "silhouette": "extruded_beveled_pane",
        "edge_rim": "tir_prism_catchlight",
        "optical": "snell_rib_refraction",
        "shadow": "transmissive_caustic",
    },
    {
        "id": "beer_lambert_tinted_pane",
        "medium": "optical",
        "law": "Transmissive dielectric slab absorbing light exponentially with optical thickness (I = I0 * exp(-alpha * d)) and crisp Fresnel rim.",
        "metrics": {"ior": 1.50, "absorption_coeff": 0.42},
        "silhouette": "crisp_beveled_slab",
        "edge_rim": "top_edge_fresnel_glint",
        "optical": "beer_lambert_transmission",
        "shadow": "tinted_translucent_shadow",
    },
]

OPTICAL_MODELS = {
    "anisotropic_orthogonal_phase": {"model": "Ashikhmin anisotropic dual-lobe (90° phase split)", "ior": 1.48, "roughness": 0.36},
    "lambertian_pucker_occlusion": {"model": "Diffuse Lambertian + crevice contact occlusion", "ior": 1.35, "roughness": 0.88},
    "piecewise_planar_dot_product": {"model": "Piecewise-constant facet normal dot light (n·l)", "ior": 1.42, "roughness": 0.78},
    "lambertian_backlit_scatter": {"model": "High-diffuse matte + thin-edge backlit translucency", "ior": 1.38, "roughness": 0.90},
    "matte_dust_crevice_occlusion": {"model": "Ultra-matte mineral scatter + deep fissure AO", "ior": 1.45, "roughness": 0.95},
    "subsurface_calcite_fresnel": {"model": "1-2mm subsurface scatter beneath dielectric polish", "ior": 1.54, "roughness": 0.22},
    "stepped_ledge_lambertian": {"model": "Stepped planar cleavage shading + chalky scatter", "ior": 1.52, "roughness": 0.74},
    "anisotropic_conductor_lobe": {"model": "Tinted conductor specular band perpendicular to grain", "ior": 2.45, "roughness": 0.28},
    "concave_crescent_specular": {"model": "Concave micro-mirror directional crescent reflections", "ior": 2.30, "roughness": 0.32},
    "dual_roughness_bimetallic": {"model": "Spotted matte oxide (R=0.92) vs bare steel islands", "ior": 2.10, "roughness": 0.68},
    "smooth_saddle_relief": {"model": "Harmonic ridge Lambertian + gentle saddle specular", "ior": 1.46, "roughness": 0.58},
    "warm_subsurface_fresnel": {"model": "Deep warm subsurface glow + smooth dielectric Fresnel", "ior": 1.47, "roughness": 0.24},
    "snell_rib_refraction": {"model": "Cylindrical Snell horizontal compression + TIR dark seam", "ior": 1.52, "roughness": 0.08},
    "beer_lambert_transmission": {"model": "Beer-Lambert exponential tint absorption + rim glint", "ior": 1.50, "roughness": 0.06},
}

SHADOW_COUPLINGS = {
    "tinted_umbra": "Ambient-tinted contact umbra + soft outer penumbra (z=0).",
    "soft_padded_umbra": "Wide low-opacity textile contact shadow (z=0).",
    "warped_lifted_contact": "Asymmetric shadow widening beneath lifted curled corners.",
    "tight_warm_paper_lift": "Tight 1-3px warm paper-elevation shadow.",
    "crumbly_dry_umbra": "Broken dry-edge ambient shadow matching fractured perimeter.",
    "heavy_stone_slab_umbra": "Dense low-spread grounded architectural slab shadow.",
    "sharp_layered_offset": "Stepped multi-pass offset shadow echoing strata ledges.",
    "cool_metallic_penumbra": "Crisp cool ambient contact shadow.",
    "grounded_dark_metallic": "High-contrast dark metallic ground coupling.",
    "heavy_warm_umber": "Warm iron-oxide tinted umbra.",
    "crisp_plate_umbra": "Uniform machined plate elevation shadow.",
    "tight_glossy_contact": "Tight contact shadow with subtle specular edge bounce.",
    "transmissive_caustic": "Lightened translucent shadow carrying focused caustic bands.",
    "tinted_translucent_shadow": "Colored Beer-Lambert transmitted shadow without heavy black umbra.",
    "risograph_halftone": "Stochastic FM stippled shadow dots fading cleanly outward.",
    "cross_hatched_etch": "Strict evenodd L-band burin cross-hatching outside crop.",
}


def generate_material(
    divergence: float = 0.55,
    medium: str = "any",
    clusters: int = 3,
    seed: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate 7-channel physical & optical material systems."""
    seed_int, seed_label = resolve_seed(seed)
    div = clamp(divergence, 0.0, 1.0)
    n_clusters = int(clamp(clusters, 1, 8))

    out_clusters: List[Dict[str, Any]] = []
    for idx in range(n_clusters):
        rng = derive_rng(seed_int, f"material:{idx}")

        # Soft preference for requested medium without hard deletion of hybrids at high divergence
        weights = []
        for m in MICROSTRUCTURES:
            if medium == "any":
                w = 1.0
            elif m["medium"] == medium:
                w = 4.5
            else:
                w = 0.18 + div * 0.45
            weights.append(w)

        primary = soft_weighted_choice(rng, MICROSTRUCTURES, weights, temperature=0.75 + div * 0.55)

        # At higher divergence, cross-couple optical/shadow physics from a secondary mechanism
        is_hybrid = div >= 0.55 and rng.random() < (div - 0.30)
        if is_hybrid:
            secondary = soft_weighted_choice(
                rng,
                [m for m in MICROSTRUCTURES if m["id"] != primary["id"]],
                [1.0] * (len(MICROSTRUCTURES) - 1),
                temperature=1.0,
            )
            optical_key = secondary["optical"]
            shadow_key = soft_weighted_choice(
                rng,
                list(SHADOW_COUPLINGS.keys()),
                [1.0] * len(SHADOW_COUPLINGS),
                temperature=1.0,
            )
            edge_rim = secondary["edge_rim"] if rng.random() > 0.5 else primary["edge_rim"]
            synthesis_mode = "recombined_pseudo_physics"
            label = f"{primary['id']} × {secondary['id']}"
        else:
            secondary = None
            optical_key = primary["optical"]
            shadow_key = primary["shadow"]
            edge_rim = primary["edge_rim"]
            synthesis_mode = "grounded_physical_reference"
            label = primary["id"]

        opt = dict(OPTICAL_MODELS[optical_key])
        # Perturb physical constants continuously
        opt["ior"] = round(clamp(opt["ior"] + rng.uniform(-0.08, 0.08) * (0.4 + div), 1.25, 2.85), 2)
        opt["roughness"] = round(clamp(opt["roughness"] + rng.uniform(-0.10, 0.10), 0.04, 0.98), 2)
        max_delta_L = round(clamp(0.14 + (1.0 - opt["roughness"]) * 0.10, 0.08, 0.24), 2)

        overlay_fx = soft_weighted_choice(
            rng,
            ["none", "deegan_capillary_ring", "condensation_caustics", "micro_lint_scratches", "chromatic_rim_dispersion"],
            [0.45, 0.15, 0.14, 0.14, 0.12 + div * 0.18],
            temperature=0.8 + div * 0.5,
        )

        out_clusters.append({
            "cluster_id": idx + 1,
            "material_label": label,
            "synthesis_mode": synthesis_mode,
            "channels": {
                "1_silhouette_cut": primary["silhouette"],
                "2_shadow_ground_coupling": {
                    "type": shadow_key,
                    "behavior": SHADOW_COUPLINGS[shadow_key],
                },
                "3_microstructure_law": {
                    "medium": primary["medium"],
                    "mechanism": primary["law"],
                    "quantitative_params": primary["metrics"],
                    "secondary_influence": secondary["law"] if secondary else None,
                },
                "4_edge_rim_behavior": edge_rim,
                "5_optical_transport": {
                    "regime": optical_key,
                    "physics": opt["model"],
                    "ior": opt["ior"],
                    "roughness": opt["roughness"],
                },
                "6_legibility_guard": {
                    "max_local_delta_L": max_delta_L,
                    "min_text_contrast_ratio": 4.5,
                    "rule": f"Clamp surface luminance swing behind text to <= {int(max_delta_L * 100)}%.",
                },
                "7_overlay_fx": overlay_fx,
            },
        })

    return {
        "generator": "material_gen",
        "seed_id": seed_label,
        "params": {"divergence": round(div, 2), "medium": medium},
        "clusters": out_clusters,
    }


def _render_md(payload: Dict[str, Any]) -> str:
    lines = [f"# Material Physics Roll (`{payload['seed_id']}`)", ""]
    for c in payload["clusters"]:
        ch = c["channels"]
        lines.append(f"## Cluster {c['cluster_id']}: `{c['material_label']}` ({c['synthesis_mode']})")
        lines.append(f"- **1. Silhouette Cut**: `{ch['1_silhouette_cut']}`")
        lines.append(f"- **2. Cast Shadow**: `{ch['2_shadow_ground_coupling']['type']}` — {ch['2_shadow_ground_coupling']['behavior']}")
        lines.append(f"- **3. Microstructure ({ch['3_microstructure_law']['medium']})**: {ch['3_microstructure_law']['mechanism']}")
        lines.append(f"- **4. Edge / Rim**: `{ch['4_edge_rim_behavior']}`")
        opt = ch["5_optical_transport"]
        lines.append(f"- **5. Optics**: {opt['physics']} (`IOR={opt['ior']}`, `roughness={opt['roughness']}`)")
        lines.append(f"- **6. Legibility Guard**: {ch['6_legibility_guard']['rule']}")
        lines.append(f"- **7. Overlay FX**: `{ch['7_overlay_fx']}`")
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Synthesize 7-channel physical and optical material specifications."
    )
    parser.add_argument("--divergence", type=float, default=0.55, help="Divergence dial [0.0..1.0]")
    parser.add_argument(
        "--medium",
        choices=["any", "textile", "mineral", "metal", "paper", "organic", "optical"],
        default="any",
        help="Soft medium preference",
    )
    parser.add_argument("--clusters", type=int, default=3, help="Number of clusters [1..8]")
    parser.add_argument("--seed", default=None, help="Deterministic seed (hex, int, or string)")
    parser.add_argument("--format", choices=["json", "md"], default="json")
    args = parser.parse_args(argv)

    payload = generate_material(
        divergence=args.divergence,
        medium=args.medium,
        clusters=args.clusters,
        seed=args.seed,
    )
    emit_output(payload, fmt=args.format, md_renderer=_render_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

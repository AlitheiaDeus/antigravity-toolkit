"""Shared zero-dependency helpers for the creative-divergence skill suite."""

from .color_math import (
    contrast_ratio,
    ensure_contrast,
    hex_to_oklab,
    hex_to_oklch,
    hex_to_rgb,
    oklab_distance,
    oklch_to_hex,
    relative_luminance,
    rgb_to_hex,
)
from .io_utils import (
    RESOURCES_DIR,
    SKILL_ROOT,
    configure_utf8_stdout,
    emit_output,
    get_user_cache_dir,
    load_json_resource,
    load_jsonl_resource,
)
from .prng import (
    clamp,
    derive_rng,
    fnv1a_32,
    resolve_seed,
    soft_weighted_choice,
    soft_weighted_sample,
)

__all__ = [
    "RESOURCES_DIR",
    "SKILL_ROOT",
    "clamp",
    "configure_utf8_stdout",
    "contrast_ratio",
    "derive_rng",
    "emit_output",
    "ensure_contrast",
    "fnv1a_32",
    "get_user_cache_dir",
    "hex_to_oklab",
    "hex_to_oklch",
    "hex_to_rgb",
    "load_json_resource",
    "load_jsonl_resource",
    "oklab_distance",
    "oklch_to_hex",
    "relative_luminance",
    "resolve_seed",
    "rgb_to_hex",
    "soft_weighted_choice",
    "soft_weighted_sample",
]

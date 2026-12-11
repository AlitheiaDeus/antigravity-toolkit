"""Pure-Python sRGB, OKLab, OKLCH, and WCAG 2.1 contrast mathematics."""

import math
from typing import Tuple

from .prng import clamp


def normalize_hex(hex_str: str) -> str:
    """Normalize #RGB or #RRGGBB into lowercase #rrggbb."""
    raw = str(hex_str or "").strip().lstrip("#")
    if len(raw) == 3 and all(c in "0123456789abcdefABCDEF" for c in raw):
        return "#" + "".join(c + c for c in raw).lower()
    if len(raw) == 6 and all(c in "0123456789abcdefABCDEF" for c in raw):
        return "#" + raw.lower()
    return "#374151"


def hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    """Convert #rrggbb to (r, g, b) integers in [0, 255]."""
    h = normalize_hex(hex_str)[1:]
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(r: float, g: float, b: float) -> str:
    """Convert RGB floats/ints in [0, 255] to #rrggbb."""
    ri = int(clamp(round(r), 0, 255))
    gi = int(clamp(round(g), 0, 255))
    bi = int(clamp(round(b), 0, 255))
    return f"#{ri:02x}{gi:02x}{bi:02x}"


def _srgb_to_linear(c_norm: float) -> float:
    if c_norm <= 0.04045:
        return c_norm / 12.92
    return pow((c_norm + 0.055) / 1.055, 2.4)


def _linear_to_srgb(c_lin: float) -> float:
    if c_lin <= 0.0031308:
        return 12.92 * c_lin
    return 1.055 * pow(c_lin, 1.0 / 2.4) - 0.055


def _cbrt(x: float) -> float:
    if x >= 0.0:
        return pow(x, 1.0 / 3.0)
    return -pow(-x, 1.0 / 3.0)


def hex_to_oklab(hex_str: str) -> Tuple[float, float, float]:
    """Convert sRGB hex to Björn Ottosson OKLab (L, a, b)."""
    r8, g8, b8 = hex_to_rgb(hex_str)
    r = _srgb_to_linear(r8 / 255.0)
    g = _srgb_to_linear(g8 / 255.0)
    b = _srgb_to_linear(b8 / 255.0)

    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

    l_ = _cbrt(l)
    m_ = _cbrt(m)
    s_ = _cbrt(s)

    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    bk = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return L, a, bk


def hex_to_oklch(hex_str: str) -> Tuple[float, float, float]:
    """Convert sRGB hex to OKLCH (L in [0,1], C >= 0, h in [0, 360))."""
    L, a, b = hex_to_oklab(hex_str)
    C = math.hypot(a, b)
    h = (math.degrees(math.atan2(b, a)) + 360.0) % 360.0 if C > 1e-6 else 0.0
    return L, C, h


def _oklab_to_linear_rgb(L: float, a: float, b: float) -> Tuple[float, float, float]:
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b

    l = l_ * l_ * l_
    m = m_ * m_ * m_
    s = s_ * s_ * s_

    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bk = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return r, g, bk


def _in_srgb_gamut(r_lin: float, g_lin: float, b_lin: float, eps: float = 1e-5) -> bool:
    return (
        -eps <= r_lin <= 1.0 + eps
        and -eps <= g_lin <= 1.0 + eps
        and -eps <= b_lin <= 1.0 + eps
    )


def oklch_to_hex(L: float, C: float, h_deg: float) -> str:
    """Convert OKLCH to sRGB hex using binary-search chroma gamut clamping."""
    Lc = clamp(L, 0.0, 1.0)
    Cc = max(0.0, float(C))
    rad = math.radians(float(h_deg) % 360.0)
    cos_h = math.cos(rad)
    sin_h = math.sin(rad)

    r_lin, g_lin, b_lin = _oklab_to_linear_rgb(Lc, Cc * cos_h, Cc * sin_h)
    if not _in_srgb_gamut(r_lin, g_lin, b_lin):
        lo, hi = 0.0, Cc
        for _ in range(18):
            mid = 0.5 * (lo + hi)
            rt, gt, bt = _oklab_to_linear_rgb(Lc, mid * cos_h, mid * sin_h)
            if _in_srgb_gamut(rt, gt, bt):
                lo = mid
                r_lin, g_lin, b_lin = rt, gt, bt
            else:
                hi = mid
        r_lin, g_lin, b_lin = _oklab_to_linear_rgb(Lc, lo * cos_h, lo * sin_h)

    r_s = _linear_to_srgb(clamp(r_lin, 0.0, 1.0)) * 255.0
    g_s = _linear_to_srgb(clamp(g_lin, 0.0, 1.0)) * 255.0
    b_s = _linear_to_srgb(clamp(b_lin, 0.0, 1.0)) * 255.0
    return rgb_to_hex(r_s, g_s, b_s)


def relative_luminance(hex_str: str) -> float:
    """Compute WCAG 2.1 relative luminance in [0.0, 1.0]."""
    r8, g8, b8 = hex_to_rgb(hex_str)
    r = _srgb_to_linear(r8 / 255.0)
    g = _srgb_to_linear(g8 / 255.0)
    b = _srgb_to_linear(b8 / 255.0)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    """Compute WCAG 2.1 contrast ratio in [1.0, 21.0]."""
    l1 = relative_luminance(hex_a)
    l2 = relative_luminance(hex_b)
    hi = max(l1, l2)
    lo = min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def ensure_contrast(
    bg_hex: str,
    candidate_hex: str,
    min_ratio: float = 4.5,
    prefer_dark_fallback: str = "#111315",
    prefer_light_fallback: str = "#faf8f4",
) -> str:
    """Nudge OKLCH lightness of candidate_hex until contrast_ratio >= min_ratio."""
    cand = normalize_hex(candidate_hex)
    if contrast_ratio(bg_hex, cand) >= min_ratio:
        return cand

    bg_lum = relative_luminance(bg_hex)
    L_orig, C_orig, h_orig = hex_to_oklch(cand)

    # Choose direction away from background luminance
    go_darker = bg_lum > 0.30
    best_hex = None
    best_ratio = 0.0

    for direction in (go_darker, not go_darker):
        lo_L = 0.04 if direction else L_orig
        hi_L = L_orig if direction else 0.985
        # Probe extreme first
        extreme_L = 0.04 if direction else 0.985
        extreme_hex = oklch_to_hex(extreme_L, C_orig * 0.65, h_orig)
        extreme_ratio = contrast_ratio(bg_hex, extreme_hex)
        if extreme_ratio < min_ratio:
            if extreme_ratio > best_ratio:
                best_ratio = extreme_ratio
                best_hex = extreme_hex
            continue

        for _ in range(18):
            mid_L = 0.5 * (lo_L + hi_L)
            # Slightly damp chroma near black/white extremes for crisp legibility
            chroma_scale = 0.55 if (mid_L < 0.18 or mid_L > 0.90) else 0.85
            probe = oklch_to_hex(mid_L, C_orig * chroma_scale, h_orig)
            ratio = contrast_ratio(bg_hex, probe)
            if direction:
                # Moving darker: lower L increases contrast
                if ratio >= min_ratio:
                    best_hex = probe
                    lo_L = mid_L
                else:
                    hi_L = mid_L
            else:
                if ratio >= min_ratio:
                    best_hex = probe
                    hi_L = mid_L
                else:
                    lo_L = mid_L
        if best_hex and contrast_ratio(bg_hex, best_hex) >= min_ratio:
            return best_hex

    fallbacks = [prefer_dark_fallback, prefer_light_fallback, "#000000", "#ffffff"]
    if best_hex:
        fallbacks.insert(0, best_hex)
    scored = sorted(
        ((contrast_ratio(bg_hex, h), h) for h in fallbacks),
        key=lambda pair: pair[0],
        reverse=True,
    )
    return scored[0][1]


def oklab_distance(hex_a: str, hex_b: str) -> float:
    """Euclidean perceptual distance in OKLab (L, a, b) space."""
    l1, a1, b1 = hex_to_oklab(hex_a)
    l2, a2, b2 = hex_to_oklab(hex_b)
    return math.sqrt((l1 - l2) ** 2 + (a1 - a2) ** 2 + (b1 - b2) ** 2)

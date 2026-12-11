#!/usr/bin/env python3
"""
attractor_gauge.py - Soft Baseline-Mass & LLM Slop-Gravity Diagnostic Gauge.

Non-blocking diagnostic mirror (exits 0 unless --strict is explicitly requested)
that separates ordinary everyday commons (e.g., Paul, Jacob, linen) from
genre clichés and synthetic AI slop attractors (e.g., Vance, Sterling, Elara,
#6366f1 indigo glow, carnival crystal-ball tropes, or cross-section metaphor bleed).
"""

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _divergence_lib import clamp, emit_output, load_json_resource, oklab_distance

WORD_RE = re.compile(r"\b[a-zA-Z]{3,}\b")
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
HEADING_RE = re.compile(r"^#{1,4}\s+.+$", re.MULTILINE)


def _detect_metaphor_bleed(text: str, stopwords: Set[str]) -> List[Dict[str, Any]]:
    """Detect non-stopword vivid stems echoing across 3+ distinct Markdown sections."""
    sections = HEADING_RE.split(text)
    if len(sections) < 3:
        return []

    stem_sections: Dict[str, Set[int]] = {}
    for sec_idx, sec_body in enumerate(sections):
        words = {w.lower() for w in WORD_RE.findall(sec_body)}
        for w in words:
            if len(w) < 6 or w in stopwords:
                continue
            stem = w[:6]
            stem_sections.setdefault(stem, set()).add(sec_idx)

    bleeds = [
        {"stem": stem, "section_count": len(locs)}
        for stem, locs in sorted(stem_sections.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        if len(locs) >= 3
    ]
    return bleeds[:8]


def evaluate_text(text: str) -> Dict[str, Any]:
    """Score text across baseline commons, genre tropes, slop attractors, and metaphor bleed."""
    weights = load_json_resource("attractor_weights.json")
    df_data = load_json_resource("common_df.json")
    stopwords = set(df_data.get("stopwords", [])) | set(df_data.get("common_idf", {}).keys())

    lower = text.lower()
    tokens = [w.lower() for w in WORD_RE.findall(text)]
    token_set = set(tokens)

    baseline_hits: List[Dict[str, Any]] = []
    trope_hits: List[Dict[str, Any]] = []
    slop_hits: List[Dict[str, Any]] = []

    # 1. Name / single-token tiers
    names_cfg = weights.get("names", {})
    for token, w in names_cfg.get("baseline_commons", {}).get("items", {}).items():
        if token in token_set:
            baseline_hits.append({"token": token, "category": "name_common", "weight": float(w)})
    for token, w in names_cfg.get("genre_tropes", {}).get("items", {}).items():
        if token in token_set:
            trope_hits.append({"token": token, "category": "name_trope", "weight": float(w)})
    for token, w in names_cfg.get("slop_attractors", {}).get("items", {}).items():
        if token in token_set:
            slop_hits.append({"token": token, "category": "name_slop", "weight": float(w)})

    # 2. Multi-word phrase tiers
    phrases_cfg = weights.get("phrases", {})
    for phrase, w in phrases_cfg.get("genre_tropes", {}).get("items", {}).items():
        if phrase in lower:
            trope_hits.append({"token": phrase, "category": "phrase_trope", "weight": float(w)})
    for phrase, w in phrases_cfg.get("slop_attractors", {}).get("items", {}).items():
        if phrase in lower:
            slop_hits.append({"token": phrase, "category": "phrase_slop", "weight": float(w)})

    # 3. Hex color attractors (exact or close perceptual OKLab match)
    colors_cfg = weights.get("colors", {})
    found_hexes = sorted({m.group(0).lower() for m in HEX_RE.finditer(text)})
    for h in found_hexes:
        for ref_hex, meta in colors_cfg.get("slop_attractors", {}).items():
            dist = oklab_distance(h, ref_hex)
            if dist < 0.08:
                prox = clamp(1.0 - dist / 0.08, 0.4, 1.0)
                slop_hits.append({
                    "token": h,
                    "category": f"color_near_{ref_hex}",
                    "weight": round(float(meta["weight"]) * prox, 3),
                })
        for ref_hex, meta in colors_cfg.get("baseline_commons", {}).items():
            if h == ref_hex:
                baseline_hits.append({"token": h, "category": "color_common", "weight": float(meta["weight"])})

    # 4. Cross-section metaphor bleed check
    bleeds = _detect_metaphor_bleed(text, stopwords)

    # Overall gravity emphasizes slop_attractors + genre_tropes; baseline commons only add faint ambient drag
    slop_mass = sum(item["weight"] for item in slop_hits)
    trope_mass = sum(item["weight"] * 0.65 for item in trope_hits)
    common_mass = sum(item["weight"] * 0.12 for item in baseline_hits)
    bleed_mass = len(bleeds) * 0.18

    raw_gravity = (slop_mass + trope_mass + common_mass + bleed_mass) / 2.2
    overall_gravity = round(clamp(raw_gravity, 0.0, 1.0), 3)

    if overall_gravity >= 0.72:
        band = "high_slop_gravity"
    elif overall_gravity >= 0.38:
        band = "moderate_trope_pull"
    else:
        band = "low_baseline_pull"

    return {
        "gauge": "attractor_gauge",
        "overall_gravity": overall_gravity,
        "band": band,
        "summary_counts": {
            "baseline_commons": len(baseline_hits),
            "genre_tropes": len(trope_hits),
            "slop_attractors": len(slop_hits),
            "metaphor_bleed_stems": len(bleeds),
        },
        "slop_attractors": slop_hits,
        "genre_tropes": trope_hits,
        "baseline_commons": baseline_hits,
        "metaphor_bleed": bleeds,
    }


def _render_md(payload: Dict[str, Any]) -> str:
    lines = [
        f"# Attractor Gravity Report (`{payload['overall_gravity']}` — `{payload['band']}`)",
        "",
        f"- **Slop Attractors**: `{payload['summary_counts']['slop_attractors']}`",
        f"- **Genre Tropes**: `{payload['summary_counts']['genre_tropes']}`",
        f"- **Baseline Commons (informational)**: `{payload['summary_counts']['baseline_commons']}`",
        f"- **Metaphor Bleed Stems**: `{payload['summary_counts']['metaphor_bleed_stems']}`",
        "",
    ]
    if payload["slop_attractors"]:
        lines.append("## Synthetic Slop Attractors")
        for hit in payload["slop_attractors"]:
            lines.append(f"- `{hit['token']}` ({hit['category']}, weight `{hit['weight']}`)")
        lines.append("")
    if payload["genre_tropes"]:
        lines.append("## Genre Tropes")
        for hit in payload["genre_tropes"]:
            lines.append(f"- `{hit['token']}` ({hit['category']}, weight `{hit['weight']}`)")
        lines.append("")
    if payload["baseline_commons"]:
        lines.append("## Baseline Commons (No Penalty)")
        for hit in payload["baseline_commons"]:
            lines.append(f"- `{hit['token']}` ({hit['category']}, weight `{hit['weight']}`)")
        lines.append("")
    if payload["metaphor_bleed"]:
        lines.append("## Cross-Section Metaphor Bleed")
        for b in payload["metaphor_bleed"]:
            lines.append(f"- Stem `{b['stem']}*` echoed across `{b['section_count']}` sections")
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Measure soft baseline-mass and LLM slop gravity on drafts without harsh bans."
    )
    parser.add_argument("target", nargs="?", help="Optional path to a text/markdown/json/css file")
    parser.add_argument("--text", default=None, help="Inline text to inspect")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if overall_gravity >= --threshold")
    parser.add_argument("--threshold", type=float, default=0.75, help="Strict gravity threshold [0.0..1.0]")
    parser.add_argument("--format", choices=["json", "md"], default="json")
    args = parser.parse_args(argv)

    if args.text is not None:
        raw_text = args.text
    elif args.target:
        p = Path(args.target)
        if not p.exists():
            print(f"Error: target not found: {args.target}", file=sys.stderr)
            return 2
        raw_text = p.read_text(encoding="utf-8", errors="replace")
    elif not sys.stdin.isatty():
        raw_text = sys.stdin.read()
    else:
        parser.error("Provide a file path, --text, or piped stdin.")
        return 2

    payload = evaluate_text(raw_text)
    emit_output(payload, fmt=args.format, md_renderer=_render_md)
    if args.strict and payload["overall_gravity"] >= args.threshold:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

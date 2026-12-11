#!/usr/bin/env python3
"""
lexico_gen.py - Cross-Script Phonotactic & Morphological Lexicon Tuner.

Generates pronounceable Latin-approximated names, titles, and coinages from
10 phonological profiles (including Semitic triconsonantal patterns and Uralic
vowel harmony), weighted softly against baseline commons and AI slop attractors.
"""

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _divergence_lib import (
    clamp,
    derive_rng,
    emit_output,
    load_json_resource,
    resolve_seed,
    soft_weighted_choice,
)


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _parse_profiles_spec(spec: str, available: Sequence[str], rng) -> List[Tuple[str, float]]:
    raw = (spec or "auto").strip().lower()
    if raw == "auto" or not raw:
        k = 1 if rng.random() < 0.45 else 2
        chosen = rng.sample(list(available), k=min(k, len(available)))
        if len(chosen) == 1:
            return [(chosen[0], 1.0)]
        w1 = round(rng.uniform(0.45, 0.72), 2)
        return [(chosen[0], w1), (chosen[1], round(1.0 - w1, 2))]

    parsed: List[Tuple[str, float]] = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part:
            name, w_str = part.split(":", 1)
            name = name.strip()
            try:
                w = max(0.05, float(w_str))
            except ValueError:
                w = 1.0
        else:
            name, w = part, 1.0
        if name in available:
            parsed.append((name, w))

    if not parsed:
        return [(available[0], 1.0)]
    total = sum(w for _, w in parsed)
    return [(n, round(w / total, 3)) for n, w in parsed]


def _parse_syllable_range(spec: str) -> Tuple[int, int]:
    raw = (spec or "2-3").strip()
    if "-" in raw:
        lo_s, hi_s = raw.split("-", 1)
        try:
            lo = int(clamp(int(lo_s), 1, 5))
            hi = int(clamp(int(hi_s), lo, 5))
            return lo, hi
        except ValueError:
            return 2, 3
    try:
        v = int(clamp(int(raw), 1, 5))
        return v, v
    except ValueError:
        return 2, 3


def _smooth_euphony(word: str, awkward_pairs: Sequence[Sequence[str]]) -> str:
    res = word.lower()
    for bad, good in awkward_pairs:
        while bad in res:
            res = res.replace(bad, good)
    # Collapse accidental triple identical letters
    res = re.sub(r"([a-z])\1\1+", r"\1\1", res)
    # Trim awkward trailing bare consonant doubles except natural ll/nn/ss/tt
    if len(res) > 3 and res[-1] == res[-2] and res[-1] not in ("l", "n", "s", "t"):
        res = res[:-1]
    return res


def _score_word_attractor(word: str, attr_names: Dict[str, Any]) -> Dict[str, Any]:
    """Compute continuous [0..1] attractor gravity without harsh rejection."""
    w = word.lower().strip()
    best_weight = 0.0
    best_tier = "clear"
    closest = None

    tier_map = [
        ("slop_attractors", "slop_attractor"),
        ("genre_tropes", "genre_trope"),
        ("baseline_commons", "baseline_common"),
    ]
    for section_key, tier_label in tier_map:
        items = attr_names.get(section_key, {}).get("items", {})
        for ref_word, ref_weight in items.items():
            if w == ref_word:
                score = float(ref_weight)
            else:
                dist = _levenshtein(w, ref_word)
                max_len = max(len(w), len(ref_word), 1)
                sim = 1.0 - (dist / max_len)
                if sim < 0.72:
                    continue
                score = float(ref_weight) * sim * 0.85
            if score > best_weight:
                best_weight = score
                best_tier = tier_label
                closest = ref_word

    return {
        "attractor_weight": round(best_weight, 3),
        "tier": best_tier if best_weight >= 0.16 else "clear",
        "closest_reference": closest if best_weight >= 0.45 else None,
    }


def _synthesize_semitic_word(
    rng,
    prof: Dict[str, Any],
    familiarity: float,
    sonority: float,
    cadence: str,
) -> str:
    rad_pool = prof["radicals_soft"] if rng.random() < sonority else prof["radicals_crisp"]
    if familiarity >= 0.75:
        rad_pool = [r for r in rad_pool if r not in ("q", "kh", "ts")] or rad_pool
    rad_alt = [r for r in (prof["radicals_soft"] + prof["radicals_crisp"]) if (familiarity < 0.75 or r not in ("q", "kh", "ts"))]
    c1 = rng.choice(rad_pool)
    c2 = rng.choice(rad_alt)
    c3 = rng.choice(rad_pool if cadence == "soft-open" else rad_alt)
    if c2 == c1:
        c2 = rng.choice(rad_alt)

    patterns = prof["patterns_familiar"] if rng.random() < familiarity else prof["patterns_divergent"]
    pat = rng.choice(patterns)
    word = pat.replace("C1", c1).replace("C2", c2).replace("C3", c3)
    if cadence == "soft-open":
        if not word.endswith(("a", "e", "i", "o", "u")):
            word += rng.choice(["a", "ia", "ina", "ora", "ah"])
        else:
            word = word[:-1] + rng.choice(["a", "ia", "na"])
    return word


def _is_simple_onset(onset: str) -> bool:
    return len(onset) == 1 or onset in ("sh", "th", "ch", "ph", "zh")


def _synthesize_syllabic_word(
    rng,
    blend: List[Tuple[str, float]],
    profiles: Dict[str, Any],
    familiarity: float,
    sonority: float,
    syl_range: Tuple[int, int],
    cadence: str,
) -> str:
    n_syl = rng.randint(syl_range[0], syl_range[1])
    profile_names = [b[0] for b in blend]
    profile_weights = [b[1] for b in blend]

    harmony_pole = rng.choice(["front", "back"])
    parts: List[str] = []
    prev_ended_consonant = False

    for s_idx in range(n_syl):
        p_name = soft_weighted_choice(rng, profile_names, profile_weights, temperature=1.0)
        prof = profiles[p_name]

        if prof.get("mode") == "triconsonantal" and n_syl >= 2 and s_idx == 0 and rng.random() < 0.7:
            return _synthesize_semitic_word(rng, prof, familiarity, sonority, cadence)

        onsets = list(prof["onsets_soft"] if rng.random() < sonority else prof["onsets_crisp"])
        if prev_ended_consonant or (familiarity >= 0.75 and s_idx > 0):
            simple = [o for o in onsets if _is_simple_onset(o)]
            if simple:
                onsets = simple
        elif familiarity >= 0.75:
            familiar_onsets = [o for o in onsets if o not in ("hv", "fj", "hl", "mn", "pt", "kt", "tl", "tz", "zh")]
            if familiar_onsets:
                onsets = familiar_onsets

        nuclei_pool = list(prof["nuclei_familiar"] if rng.random() < familiarity else prof["nuclei_divergent"])
        if familiarity >= 0.75:
            nuclei_pool = [v for v in nuclei_pool if len(v) == 1 or v in ("ia", "ea", "ei", "ai")] or nuclei_pool

        if "vowel_harmony" in prof:
            vh = prof["vowel_harmony"]
            pole_vowels = vh.get(harmony_pole, []) + vh.get("neutral", [])
            filtered = [v for v in nuclei_pool if any(v.startswith(pv[0]) for pv in pole_vowels)]
            if filtered:
                nuclei_pool = filtered

        if s_idx == n_syl - 1 and cadence in ("soft-open", "crisp-closed"):
            onset = rng.choice(onsets)
            if cadence == "soft-open":
                ending = rng.choice(prof["endings_soft_open"])
                # Avoid double-cluster if ending already begins with a consonant
                if ending and ending[0] not in "aeiouy" and not _is_simple_onset(onset):
                    onset = rng.choice([o for o in onsets if _is_simple_onset(o)] or onsets)
                if prev_ended_consonant and ending and ending[0] not in "aeiouy":
                    onset = ""
                elif prev_ended_consonant and ending and ending[0] in "aeiouy" and not onset:
                    onset = rng.choice([o for o in onsets if _is_simple_onset(o)] or ["l"])
            else:
                ending = rng.choice(prof["endings_crisp_closed"])
                if prev_ended_consonant and ending and ending[0] not in "aeiouy":
                    onset = ""
            parts.append(onset + ending)
            continue

        tmpl = rng.choice(prof["syllable_templates"])
        if familiarity >= 0.75 and tmpl.startswith("CC"):
            tmpl = "CV"
        codas = prof["codas_open"] if rng.random() < (0.35 + sonority * 0.55) else prof["codas_closed"]
        if familiarity >= 0.75:
            codas = [c for c in codas if len(c) <= 1 and c not in ("q", "x")] or [""]

        onset = rng.choice(onsets) if "C" in tmpl else ""
        vowel = rng.choice(nuclei_pool)
        coda = rng.choice(codas) if tmpl.endswith("C") else ""
        # Prevent consecutive vowel hiatus at high familiarity when previous syllable was open
        if familiarity >= 0.75 and s_idx > 0 and not prev_ended_consonant and not onset:
            onset = rng.choice([o for o in onsets if _is_simple_onset(o)] or ["l"])

        syllable = onset + vowel + coda
        parts.append(syllable)
        prev_ended_consonant = bool(coda)

    return "".join(parts)


def generate_lexico(
    profiles_spec: str = "auto",
    familiarity: float = 0.65,
    sonority: float = 0.55,
    syllables: str = "2-3",
    cadence: str = "any",
    per_cluster: int = 5,
    clusters: int = 3,
    seed: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate cross-script Latin-approximated word/name clusters."""
    seed_int, seed_label = resolve_seed(seed)
    fam = clamp(familiarity, 0.0, 1.0)
    son = clamp(sonority, 0.0, 1.0)
    syl_range = _parse_syllable_range(syllables)
    n_items = int(clamp(per_cluster, 2, 12))
    n_clusters = int(clamp(clusters, 1, 8))

    phon_data = load_json_resource("phonotactics.json")
    profiles = phon_data["profiles"]
    awkward = phon_data.get("awkward_clusters", [])
    attr_names = load_json_resource("attractor_weights.json").get("names", {})
    available = sorted(profiles.keys())

    out_clusters: List[Dict[str, Any]] = []
    for idx in range(n_clusters):
        rng = derive_rng(seed_int, f"lexico:{idx}")
        blend = _parse_profiles_spec(profiles_spec, available, rng)

        candidates: List[Dict[str, Any]] = []
        seen = set()
        attempts = 0
        while len(candidates) < n_items and attempts < n_items * 12:
            attempts += 1
            raw = _synthesize_syllabic_word(rng, blend, profiles, fam, son, syl_range, cadence)
            clean = _smooth_euphony(raw, awkward)
            if len(clean) < 3 or len(clean) > 15 or clean in seen:
                continue
            seen.add(clean)
            form = clean.capitalize()
            gravity = _score_word_attractor(clean, attr_names)
            candidates.append({
                "token": form,
                "attractor_weight": gravity["attractor_weight"],
                "tier": gravity["tier"],
                "closest_reference": gravity["closest_reference"],
            })

        # Also offer 2 morphological root splices from the active blend for naming systems/titles
        root_splices: List[Dict[str, str]] = []
        for r_idx in range(2):
            p_a = profiles[blend[0][0]]
            p_b = profiles[blend[-1][0]]
            ra = rng.choice(p_a["roots"])
            rb = rng.choice(p_b["roots"])
            if ra["stem"] == rb["stem"]:
                rb = rng.choice(p_b["roots"])
            joined = _smooth_euphony(ra["stem"].replace("-", "") + rb["stem"].replace("-", ""), awkward)
            root_splices.append({
                "compound": joined.capitalize(),
                "morphemes": f"{ra['stem']} ({ra['gloss']}) + {rb['stem']} ({rb['gloss']})",
            })

        out_clusters.append({
            "cluster_id": idx + 1,
            "profile_blend": [{"profile": name, "weight": weight} for name, weight in blend],
            "candidates": candidates,
            "root_splices": root_splices,
        })

    return {
        "generator": "lexico_gen",
        "seed_id": seed_label,
        "params": {
            "profiles": profiles_spec,
            "familiarity": round(fam, 2),
            "sonority": round(son, 2),
            "syllables": f"{syl_range[0]}-{syl_range[1]}",
            "cadence": cadence,
        },
        "clusters": out_clusters,
    }


def _render_md(payload: Dict[str, Any]) -> str:
    lines = [f"# Lexico Tuner Roll (`{payload['seed_id']}`)", ""]
    for c in payload["clusters"]:
        blend_str = " + ".join(f"{b['profile']}({b['weight']})" for b in c["profile_blend"])
        lines.append(f"## Cluster {c['cluster_id']}: {blend_str}")
        tok_str = ", ".join(f"**{x['token']}** (`{x['attractor_weight']}`)" for x in c["candidates"])
        lines.append(f"- **Candidates**: {tok_str}")
        splice_str = "; ".join(f"`{s['compound']}` [{s['morphemes']}]" for s in c["root_splices"])
        lines.append(f"- **Root Splices**: {splice_str}")
        lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Cross-script phonotactic and morphological word/name generator."
    )
    parser.add_argument(
        "--profiles",
        default="auto",
        help="Comma-separated profiles with optional weights (e.g. 'hellenic:0.6,uralic:0.4') or 'auto'",
    )
    parser.add_argument("--familiarity", type=float, default=0.65, help="Orthographic familiarity [0.0..1.0]")
    parser.add_argument("--sonority", type=float, default=0.55, help="Liquid/vowel softness vs plosive crispness [0.0..1.0]")
    parser.add_argument("--syllables", default="2-3", help="Syllable count or min-max range (e.g. '2-3')")
    parser.add_argument("--cadence", choices=["any", "soft-open", "balanced", "crisp-closed"], default="any")
    parser.add_argument("--per-cluster", type=int, default=5, help="Candidates per cluster [2..12]")
    parser.add_argument("--clusters", type=int, default=3, help="Number of clusters [1..8]")
    parser.add_argument("--seed", default=None, help="Deterministic seed (hex, int, or string)")
    parser.add_argument("--format", choices=["json", "md"], default="json")
    args = parser.parse_args(argv)

    payload = generate_lexico(
        profiles_spec=args.profiles,
        familiarity=args.familiarity,
        sonority=args.sonority,
        syllables=args.syllables,
        cadence=args.cadence,
        per_cluster=args.per_cluster,
        clusters=args.clusters,
        seed=args.seed,
    )
    emit_output(payload, fmt=args.format, md_renderer=_render_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

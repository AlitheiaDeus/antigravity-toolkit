---
name: creative-divergence
description: >-
  Steer and expand creative direction away from high-mass baseline model defaults without harsh binary bans or forced vectors.
  Use whenever a task calls for creative invention or design—stories, videogame scenario skeletons, lookup/divination tables,
  character or baby names, titles, color palettes, UI/studio themes, shapes, physical materials, or pacing and motion feel.
---

# `creative-divergence` - Creative Direction & Baseline-Escape Suite

This skill uses external deterministic math, cross-script phonotactics, physical material models, and blind random-walk discovery to steer creative work outside default LLM statistical attractors—without rigid constraints or forced mashups.

> [!IMPORTANT]
> **No Harsh Filters. No Forced Vectors.**
> - Ordinary real-world choices (*Paul*, *Jacob*, plain oak, clean sans) are valid when they fit the user's intent; only unintentional drift into synthetic AI tropes (*Vance*, *Sterling*, *Elara*, *Aether*, `#6366f1` indigo glow, carnival crystal-ball mystics) needs gentle correction.
> - Every generator outputs multiple candidate **clusters** (`--clusters 3` by default). Judge clusters as coherent wholes and adjust dials freely rather than forcing an awkward roll to fit.

---

## 1. The 4-Step Creative Workflow

1. **Lay Out a Neutral Slot Skeleton First**
   Before rolling any generator, break the task into plain structural gaps using **only** the constraints the user explicitly asked for:
   - *Tarot / Divination Lookup*: `[READING_MEDIUM]`, `[SUIT_TOPOLOGY]`, `[RANK_PROGRESSION]`, `[REVERSAL_RULE]`, `[NOMENCLATURE]`
   - *Studio / UI Theme*: `[PALETTE_ROLES]`, `[CONTOUR_GEOMETRY]`, `[MATERIAL_PHYSICS]`, `[MOTION_CADENCE]`
   - *Game Scenario Skeleton*: `[SCARCITY_DRIVER]`, `[FACTION_SPLIT]`, `[ESCALATION_LOOP]`, `[PLACE_NAMES]`
   - *Naming (Baby / Character / Studio)*: `[PHONETIC_PROFILES]`, `[FAMILIARITY_DIAL]`, `[SONORITY_CADENCE]`
   Do **not** invent search keywords or flavor motifs while building the skeleton.

2. **Dial Only the Relevant Scripts**
   Run the standalone Python scripts needed for the open slots (all under `$HOME/.gemini/config/skills/creative-divergence/scripts/`):

   | Script | Creative Gap | Key Dials |
   | :--- | :--- | :--- |
   | `chroma_gen.py` | Color palettes & contrast-safe UI tokens | `--divergence`, `--polarity`, `--warmth`, `--swatches` |
   | `geometry_gen.py` | Silhouettes, CSS `clip-path`, proportions | `--divergence`, `--tactility` |
   | `material_gen.py` | 7-channel physical & optical material behavior | `--divergence`, `--medium` |
   | `lexico_gen.py` | Cross-script Latin-mapped names & titles | `--profiles`, `--familiarity`, `--sonority`, `--syllables`, `--cadence` |
   | `concept_walker.py` | External verbatim facts via 2-hop walk + spool | `--mode`, `--hops`, `--items-per-cluster` |
   | `topology_gen.py` | Relational tables, suit graphs & causal loops | `--domain`, `--complexity` |
   | `cadence_gen.py` | UI spring physics & prose/sequence pacing | `--target`, `--energy`, `--divergence` |
   | `attractor_gauge.py` | Soft slop-gravity & metaphor-bleed mirror | `--text` / file path, `--strict` |

3. **Evaluate Clusters Whole (Up to 3 Rolls)**
   - Inspect each emitted cluster as an integrated unit rather than cherry-picking one safe word out of three clusters.
   - If a roll produces non-functional duds for the task, re-dial (`--familiarity`, `--warmth`, `--complexity`, `--medium`) or re-roll up to 3 times rather than forcing contrived connections.

4. **Quarantine Figurative Language & Gauge the Draft**
   - Keep illustrative analogies strictly in introductory prose—never let a decorative metaphor bleed into functional labels, table rules, or mechanics across sections.
   - Optionally run `attractor_gauge.py` on the final draft to inspect soft baseline pull and cross-section stem repetition.

---

## 2. Quick Invocation Recipes

*(On Windows, use the environment's working Python binary such as `C:\msys64\mingw64\bin\python.exe` if bare `python` is a store stub.)*

```bash
# 1. Studio / UI Theme (Palette + Geometry + Material Physics + UI Motion)
python "$HOME/.gemini/config/skills/creative-divergence/scripts/chroma_gen.py" --divergence 0.72 --polarity dark --warmth 0.3
python "$HOME/.gemini/config/skills/creative-divergence/scripts/geometry_gen.py" --tactility 0.65
python "$HOME/.gemini/config/skills/creative-divergence/scripts/material_gen.py" --divergence 0.68
python "$HOME/.gemini/config/skills/creative-divergence/scripts/cadence_gen.py" --target ui --energy 0.45

# 2. Fantasy Lookup Table or Videogame Scenario Skeleton
python "$HOME/.gemini/config/skills/creative-divergence/scripts/topology_gen.py" --domain divination --complexity 0.65
python "$HOME/.gemini/config/skills/creative-divergence/scripts/concept_walker.py" --mode auto --hops 2 --items-per-cluster 3

# 3. Natural Human / Baby Naming vs. Exotic Worldbuilding Nomenclature
python "$HOME/.gemini/config/skills/creative-divergence/scripts/lexico_gen.py" --familiarity 0.90 --sonority 0.80 --cadence soft-open --syllables 2-3
python "$HOME/.gemini/config/skills/creative-divergence/scripts/lexico_gen.py" --profiles hellenic:0.6,uralic:0.4 --familiarity 0.45 --sonority 0.35

# 4. Soft Slop-Gravity Check on Draft Output
python "$HOME/.gemini/config/skills/creative-divergence/scripts/attractor_gauge.py" draft.md --format md
```

> [!NOTE]
> **CSS `clip-path` & Angled Borders**: Never apply CSS `border` or `box-shadow: inset` directly onto an element with `clip-path` (the clip slices off diagonal chamfer/notch borders). Use `geometry_gen.py`'s `clip_path` + `clip_path_inner` on a 2-layer `.frame { padding: border; background: border-color; clip-path: ... } > .surface { clip-path: inner }` wrapper (or an SVG polygon stroke).
>
> **`concept_walker.py` Network Modes**:
> - `--mode auto` (default) attempts a fast 2-hop live API walk and seamlessly falls back to the rolling cache + bundled `resources/bootstrap_spool.jsonl` when offline or inside a network-restricted sandbox.
> - `--mode harvest --count 20` requires outbound network access (`BypassSandbox: true` in Antigravity) to refresh the local cache spool across Wikipedia, Wiktionary, Met Museum, OpenLibrary, and GBIF.

For full flag tables, dial behavior curves, and JSON payload schemas, read [references/generator-guide.md](references/generator-guide.md).

# Generator Reference Guide (`creative-divergence`)

All scripts live under `$HOME/.gemini/config/skills/creative-divergence/scripts/`, require zero third-party packages (Python 3.8+ stdlib), and accept `--seed <hex|int|string>`, `--clusters <N>`, and `--format json|md`.

---

## 1. `chroma_gen.py`
Continuous OKLCH perceptual color chord & WCAG-checked semantic role generator.

| Flag | Default | Range / Values | Effect |
| :--- | :--- | :--- | :--- |
| `--divergence` | `0.6` | `0.0 .. 1.0` | Widens hue-strategy spread, chroma envelope, and nudges away from default `#6366f1` indigo peaks |
| `--polarity` | `auto` | `auto\|light\|dark\|twilight` | Sets ground luminance regime (`twilight` sits in moody mid-dark `L ~ 0.25-0.35`) |
| `--warmth` | `0.0` | `-1.0 .. +1.0` | Negative pulls toward slate/teal/cobalt (`~212°`); positive pulls toward ochre/terracotta (`~42°`); `0` stays unbiased |
| `--swatches` | `5` | `5 .. 7` | Raw OKLCH chord swatches emitted per cluster |

**Output highlights**: `swatches` (each with `hex`, `L`, `C`, `H`), 15 derived semantic `roles` (`bg_canvas`, `bg_surface`, `bg_elevated`, `bg_subtle`, `border_subtle`, `border_strong`, `ink_primary`, `ink_muted`, `accent_primary`, `accent_secondary`, `accent_ink`, `status_*`), `contrast_checks`, and `baseline_overlap` (`0.0 .. 1.0`).

---

## 2. `geometry_gen.py`
Parametric silhouette equations, CSS `clip-path` geometry, and layout intervals.

| Flag | Default | Range / Values | Effect |
| :--- | :--- | :--- | :--- |
| `--divergence` | `0.55` | `0.0 .. 1.0` | Increases probability of non-standard aspect grids, asymmetric corner masks, and wave contours |
| `--tactility` | `0.45` | `0.0 .. 1.0` | Shifts from soft rounded pills toward crisp chamfers, notches, or deckled physical edges |

**Contour families**: `superellipse`, `harmonic_wave`, `chamfer_slab`, `notched_housing`, `deckled_perimeter`, `stepped_ledge`.

> **Aspect-Invariant Cuts & Unclipped Borders**: Architectural cuts (`chamfer_slab`, `notched_housing`, `stepped_ledge`) emit pixel-anchored `calc(100% - Npx)` polygons (`clip_path`, `clip_path_compact`, `clip_path_inner`) so 45° corners stay uniform across wide bars, square cells, and tall panels. Never put CSS `border` or `box-shadow: inset` directly on a `clip-path` element (which slices off the diagonal corner borders); use a 2-layer `.frame { padding: var(--border-w); background: var(--border-color); clip-path: var(--clip); } > .surface { clip-path: var(--clip-inner); }` wrapper or SVG `<polygon vector-effect="non-scaling-stroke">`.

---

## 3. `material_gen.py`
7-channel physical & literature-derived pseudo-physics material synthesizer.

| Flag | Default | Range / Values | Effect |
| :--- | :--- | :--- | :--- |
| `--divergence` | `0.55` | `0.0 .. 1.0` | Above `0.55`, progressively recombines optical transport and rim mechanics across substrates to invent plausible custom materials |
| `--medium` | `any` | `any\|textile\|mineral\|metal\|paper\|organic\|optical` | Applies a soft preference weight to the requested substrate family |

**Channels emitted**: `1_silhouette_cut`, `2_shadow_ground_coupling`, `3_microstructure_law`, `4_edge_rim_behavior`, `5_optical_transport` (with `ior` and `roughness`), `6_legibility_guard` (`max_local_delta_L`), `7_overlay_fx`.

---

## 4. `lexico_gen.py`
Cross-script phonotactic and morphological word/name generator mapped into Latin orthography.

| Flag | Default | Range / Values | Effect |
| :--- | :--- | :--- | :--- |
| `--profiles` | `auto` | `auto` or weighted list e.g. `hellenic:0.6,uralic:0.4` | Available profiles: `austronesian`, `celtic`, `hellenic`, `japonic`, `nahuatl`, `nordic`, `romance`, `semitic`, `slavic`, `uralic` |
| `--familiarity` | `0.65` | `0.0 .. 1.0` | `0.85+` favors familiar vowel nuclei & simpler clusters (human/baby names); `< 0.4` unlocks rarer diphthongs & templates |
| `--sonority` | `0.55` | `0.0 .. 1.0` | `1.0` favors liquid/nasal/open-vowel flow (`l, m, n, r, v`); `0.0` favors crisp stops & fricatives (`k, t, p, br, str`) |
| `--syllables` | `2-3` | `N` or `MIN-MAX` (`1..5`) | Target syllable span |
| `--cadence` | `any` | `any\|soft-open\|balanced\|crisp-closed` | Shapes final-syllable endings (`soft-open` ends gently in open vowels/liquids; `crisp-closed` ends in stops/codas) |
| `--per-cluster` | `5` | `2 .. 12` | Candidate words generated per cluster (plus 2 morphological `root_splices`) |

---

## 5. `concept_walker.py`
Hybrid 2-hop random-walk crawler over open JSON APIs (Wikipedia, Wiktionary, Met Museum, OpenLibrary, GBIF) backed by a rolling cache spool and bundled offline bootstrap spool.

| Flag | Default | Range / Values | Effect |
| :--- | :--- | :--- | :--- |
| `--mode` | `auto` | `auto\|online\|offline\|harvest` | `auto` tries live walk and falls back smoothly to cache + `bootstrap_spool.jsonl`; `harvest` batch-populates cache |
| `--hops` | `2` | `1 .. 3` | Random-walk jump depth from blind coordinate start to rare-term / link bridge |
| `--items-per-cluster` | `3` | `2 .. 4` | Orthogonal domain anchors drawn per cluster |
| `--count` | `12` | `1 .. 40` | Number of live walks attempted in `--mode harvest` |
| `--timeout` | `4.0` | seconds | Per-request HTTP timeout |

Cache path resolves via `CREATIVE_DIVERGENCE_CACHE_DIR` (if set) or `$HOME/.cache/antigravity-creative-divergence/concept_spool.jsonl`.

---

## 6. `topology_gen.py`
Relational partition geometries, causal tension loops, and state modifiers.

| Flag | Default | Range / Values | Effect |
| :--- | :--- | :--- | :--- |
| `--domain` | `any` | `any\|narrative\|divination\|game\|architecture` | Weights partition structures & causal mechanics toward the target domain |
| `--complexity` | `0.55` | `0.0 .. 1.0` | Scales active state modifiers (`1` vs `2`) and cross-domain structural blends |

---

## 7. `cadence_gen.py`
Physical oscillator UI timing (`cubic-bezier` + spring mass/stiffness/damping) and asymmetric prose/sequence pacing.

| Flag | Default | Range / Values | Effect |
| :--- | :--- | :--- | :--- |
| `--target` | `any` | `any\|ui\|prose\|sequence` | Emits `ui_motion`, `prose_sequence_pacing`, or both |
| `--energy` | `0.5` | `0.0 .. 1.0` | High energy shortens duration, stiffens springs, and tightens word contours |
| `--divergence` | `0.55` | `0.0 .. 1.0` | Broadens oscillator variety and polyrhythmic meter draws |

---

## 8. `attractor_gauge.py`
Non-blocking soft gravity gauge measuring baseline commons vs. genre clichés vs. synthetic AI slop attractors, plus cross-section stem repetition.

| Flag | Default | Range / Values | Effect |
| :--- | :--- | :--- | :--- |
| `target` | *(optional)* | file path | File to inspect (or use `--text "..."` or stdin) |
| `--strict` | `false` | flag | Optional opt-in: exit `1` when `overall_gravity >= --threshold` (exits `0` by default) |
| `--threshold` | `0.75` | `0.0 .. 1.0` | Gravity cutoff used only when `--strict` is set |

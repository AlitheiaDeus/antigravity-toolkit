---
name: awooga-test
description: >-
  Run a grounded semantic vibe-check on a feature, skill, or module idea (or existing code) using the 5-Tier Awooga Facility.
  Checks whether the idea belongs in an existing module or stands alone, filters out corpo-compliance slop without killing playful experiments,
  and outputs a read-only chat verdict card.
---

# `awooga-test` — Semantic Vibe-Check & Module-Fit Facility

`awooga-test` is a **pure read-only advisory vibe check** for evaluating raw feature/skill ideas (or existing modules/PRs) against a repository. It exists to stop **corpo-compliance bloat** from sneaking in while protecting **playful, galaxy-brain, or weird ideas** that actually have soul.

---

## 1. When to Use

Reach for `awooga-test` whenever the user:
- Pitches an idea and asks *"is this good?"*, *"awooga-test this"*, or *"vibe check this"*.
- Wants to know if an idea **belongs inside an existing module/skill** or deserves to be a **new standalone feature/skill**.
- Wants a sanity check on an existing module, PR, or draft before investing more effort.

---

## 2. Step 1: Grounded Repo-Scout

Never guess what the repository already has. Always run the deterministic scout first:

**Script Path**:  
`$HOME/.gemini/config/skills/awooga-test/scripts/awooga_ctl.py`  
*(Windows native environment: `C:\msys64\mingw64\bin\python.exe`)*

```bash
python "$HOME/.gemini/config/skills/awooga-test/scripts/awooga_ctl.py" scout . --query "<idea pitch or keywords>"
```

If evaluating an existing file or module, also inspect that file directly with `read_file` after running `scout`.

---

## 3. Step 2: The 5-Tier Awooga Facility

This is **not** a sterile 1–5 corporate scorecard. It is a semantic facility calibrated to separate **real soul & leverage** from **corpo-compliance theater**:

| Tier | Vibe | What It Means |
| :--- | :--- | :--- |
| **`AWOOGA`** | *HOLY SHIT THIS IS AMAZING* | Unmistakable soul, high juice, solves a real itch or unlocks a genuine superpower. Ship it. |
| **`Neuron Activation`** | *Stupid idea is actually good!? Or galaxy brain / iphone brain moment.* | Weird, playful, or slightly unhinged on the surface, but has real leverage or delight with contained blast radius. **Do not let corpo instincts kill this** — protect it and build it lean. |
| **`Double-Take`** | *Wait a minute, Hold on, Run that back, that's not bad ngl.* | Sleeper value or quietly clever. Worth keeping or folding cleanly into an existing module once scoped down. |
| **`It's Background`** | *It's part of the kit, but you'll rarely use it. That one forgotten tool at the bottom of the toolbox.* | Harmless, low-frequency, low-excitement utility. Only build if it is tiny, zero-bloat, or folds into an existing module. |
| **`Eternal Slop`** | *Hard pass. Nope outta there. Abandon that idea COMPLETELY.* | Corpo-compliance theater, buzzword bloat, over-engineered abstraction for its own sake, or a worse duplicate of something already in the repo. |

### Calibration Guardrails
1. **Anti-Corpo-Slop**: Never promote an idea just because it sounds "enterprise", "scalable", "compliant", or adds layers/telemetry/wrappers nobody asked for. That is `Eternal Slop`.
2. **Pro-Fun Tolerance**: A goofy, niche, or opinionated idea with real charm and low maintenance cost is **not** slop — if it sparks joy or has sneaky utility, it belongs in `Neuron Activation` or `Double-Take`, not `Eternal Slop`.
3. **Check Overlap Honestly**: If `scout` shows an existing skill or module already covers 70%+ of the idea, don't rubber-stamp a new standalone module unless the standalone framing is genuinely distinct.

---

## 4. Step 3: Placement Verdict

Pair every tier verdict with an explicit placement call:
- **New Standalone Feature / Skill**: Distinct identity, clear trigger, doesn't clutter existing modules.
- **Fold Into `<existing module/skill>`**: Good idea, wrong to isolate — belongs as a subcommand, flag, or section inside an existing component.
- **Abandon**: `Eternal Slop` — do not build, do not park in backlog.

---

## 5. Output Contract (Read-Only Chat Verdict Card)

- **Pure read-only advisory**: Never modify `.roadmap/`, create files, or edit code when running `awooga-test`.
- Reply concisely in chat with a clean verdict card:
  - **Tier**: One of the 5 exact tiers (`AWOOGA`, `Neuron Activation`, `Double-Take`, `It's Background`, `Eternal Slop`)
  - **Placement**: `New Standalone` / `Fold into <target>` / `Abandon`
  - **The Vibe Check**: 2–4 sharp sentences explaining *why* (calling out soul/leverage, corpo-slop risks, or repo overlaps found by `scout`).
  - **Lean Next Move** *(optional, 1 line)*: If it survived, the smallest, highest-juice way to build it.

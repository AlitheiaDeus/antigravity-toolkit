---
name: build-manifest
description: >-
  Read an entire repository, strip scrappy bits (scratchpads, debug scripts, lockfiles, caches), and synthesize a dense
  AI-context pack manifest at .agents/manifest.md for external LLM review. Upon request, also generates a human-scannable
  companion document (.agents/manifest_human.md) explaining how things work at the right level of detail.
---

# `build-manifest` — External-Review Repo Digest & Manifest Generator

`build-manifest` distills a whole repository into a **high-signal, zero-noise manifest** for external review — without forcing the reviewer to dig through scrappy bits (`scratch/`, `debug_*`, `tmp_*`, caches, lockfiles, or `.roadmap/`).

---

## 1. Outputs & Locations

1. **Default Output — AI-Context Pack (`.agents/manifest.md`)**:
   - Dense, structured single-file repo digest optimized for feeding into another LLM for external review.
2. **Upon Request — Human-Scannable Companion (`.agents/manifest_human.md`)**:
   - Only generated when the user explicitly asks for a human-readable / scannable version.
   - Explains **how things work** at the sweet-spot altitude: *without getting bogged down in code syntax, yet concrete enough not to obscure the critical workings.*

Both files live inside `.agents/` and **must remain gitignored** (`.agents/manifest*.md`).

---

## 2. Step-by-Step Protocol

**Script Path**:  
`$HOME/.gemini/config/skills/build-manifest/scripts/build_manifest_ctl.py`  
*(Windows native environment: `C:\msys64\mingw64\bin\python.exe`)*

### Step 1: Ensure Gitignore & Harvest Repo
Run the deterministic harvester (which respects `.gitignore` and automatically strips scrappy bits):

```bash
python "$HOME/.gemini/config/skills/build-manifest/scripts/build_manifest_ctl.py" ensure-gitignore .
python "$HOME/.gemini/config/skills/build-manifest/scripts/build_manifest_ctl.py" harvest .
```

If any key entrypoint or core module needs deeper inspection to explain *how* data flows, read only the relevant slice with `read_file`.

### Step 2: Synthesize `.agents/manifest.md` (AI-Context Pack)
Write `.agents/manifest.md` directly using `write_file` (do **not** dump raw file trees or boilerplate). Structure it densely for an external LLM reviewer:
1. **Project Identity & Purpose**: What the repo is, runtime/stack, and core invariants.
2. **Architecture & Execution Flow**: How components connect end-to-end (entrypoints -> core logic -> outputs/state).
3. **Module & Capability Map**: Compact table or list of real modules, their responsibilities, and key public symbols/CLI commands.
4. **Configuration, Boundaries & Verification**: Environment assumptions, external dependencies, and exact test/run commands.
5. **Explicit Exclusions**: Briefly note what was omitted as scrappy/internal noise.

### Step 3: Optional Human-Scannable Companion (`.agents/manifest_human.md`)
**Only if requested by the user**, write `.agents/manifest_human.md` using `write_file`:
- Use plain-English mental models, crisp section headers, and a simple dataflow diagram (Mermaid) if helpful.
- Show the **critical workings** (what triggers what, where state lives, what guarantees exist) without drowning the reader in function signatures or implementation trivia.

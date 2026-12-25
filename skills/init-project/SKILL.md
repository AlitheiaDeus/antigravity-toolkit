---
name: init-project
description: >-
  Initialize a minimal, unopinionated Day-1 project shell (baseline .gitignore and git repo,
  blank or self-curating AGENTS.md stub, and empty .agents/ directory shell). Use when starting
  a brand-new project before the architecture or stack has crystallized.
---

# `init-project` — Minimal Day-1 Project Shell

`init-project` drops a **clean, empty outer shell** for a new project without forcing a folder tree, tech stack, or premature `AGENTS.md` dogma.

Because `AGENTS.md` is treated as project bible, populating it too early creates an awkward kink in the project's direction. This skill leaves it blank (or with a single self-curating pointer to `agents-md-curator`) until the project actually takes shape.

---

## 1. What It Creates

| Path | Default Content | Purpose |
| :--- | :--- | :--- |
| `.git/` | `git init` *(skip with `--no-git`)* | Baseline Git repository |
| `.gitignore` | Minimal generic baseline | Ignores `.env`, OS junk, common build/venv caches |
| `AGENTS.md` | 3-line self-curating stub *(or empty with `--blank`)* | Points future agents to `agents-md-curator` once settled |
| `README.md` | Minimal title + stub *(or empty with `--blank`)* | Placeholder project overview |
| `.agents/skills/.gitkeep` | Empty | Home for project-local skills (`skill-curator`) |
| `.agents/rules/.gitkeep` | Empty | Home for project-local rules |
| `.agents/handoff.md` | Empty | Home for mid-flight session handoffs (`session-handoff`) |

Non-destructive by default: existing files are **never** overwritten unless `--force` is passed.

---

## 2. Usage

**Script Path**:
`$HOME/.gemini/config/skills/init-project/scripts/init_project_ctl.py`
*(Windows native environment: `C:\msys64\mingw64\bin\python.exe`)*

```bash
# Initialize the current directory with self-curating AGENTS.md + git + .agents/
python "$HOME/.gemini/config/skills/init-project/scripts/init_project_ctl.py" .

# Truly blank AGENTS.md (0 bytes)
python "$HOME/.gemini/config/skills/init-project/scripts/init_project_ctl.py" . --blank

# Initialize a new folder without running git init
python "$HOME/.gemini/config/skills/init-project/scripts/init_project_ctl.py" ./my-new-project --no-git
```

### Flags
- `target` (positional, default `.`): Directory to initialize (created if missing).
- `--blank`: Write an empty (0-byte) `AGENTS.md` instead of the self-curating stub.
- `--no-git`: Skip running `git init`.
- `--force`: Overwrite existing shell files (`.gitignore`, `AGENTS.md`, `.agents/handoff.md`).

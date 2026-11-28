---
name: agents-md-curator
description: >-
  Create, update, audit, and trim AGENTS.md and GEMINI.md project landmark files.
  Use when creating or updating a project's AGENTS.md with low-volatility dev/debug/run
  guidance, invariants, and working philosophy, or when auditing and trimming a bloated
  or stale AGENTS.md that is hoarding tasks, roadmaps, or ephemeral state.
---

# `agents-md-curator` - Project Landmark Curator

`AGENTS.md` (and `GEMINI.md`) is a **low-volatility architectural and operational landmark** for coding agents. It gives an incoming agent everything it needs to develop, debug, and run the project without burning turns exploring the repo from scratch.

Keep it **short, durable, and high-signal**. It should only change when the project's toolchain, architecture, or core rules change.

See [examples/example_AGENTS.md](examples/example_AGENTS.md) for a reference example of tone and density.

---

## 1. Content Guidelines (No Hardcoded Template)

Organize the file in whatever structure fits the project naturally. Do **not** force rigid numbered sections or pad short projects.

### What Belongs in `AGENTS.md`
- **Motivation & Working Philosophy**: What the project is for, design principles, and any special workflow rules the agent should follow.
- **Dev, Run, Test & Debug Commands**: Exact commands to install, run, test, lint, or debug — using whatever toolchain the project actually uses (`uv`, `venv`, `conda`, `npm`, `cargo`, `go`, native `python`, `make`, etc.). Never assume a specific environment manager.
- **Key Entry Points & Layout**: High-level map of core directories/modules and their responsibilities (not an exhaustive file listing).
- **Architectural Invariants & Gotchas**: Non-negotiable contracts, state/threading rules, platform quirks, or sharp edges the agent must not break.

### What Does NOT Belong in `AGENTS.md`
| Content Type | Designated Home | In `AGENTS.md`? |
| :--- | :--- | :--- |
| **Active Tasks / WIP / Bugs** | `kanban.md` / issue tracker | **No** (link only if needed) |
| **Granular Roadmaps / Plans** | `docs/roadmaps/` or `plans/` | **No** (link only if needed) |
| **Ephemeral Status Tags** | Config / runtime registry | **No** (no `[WIP]`, `[Active]`, `[Done]`, `[Sprint 3]`) |
| **In-Flight Session State** | `.agents/handoff.md` | **No** |
| **Hardcoded Machine Paths** | Local `.env` / shell | **Avoid** (prefer relative paths or env vars) |

---

## 2. Length & Volatility Rules

- **No minimum length**: A 40–80 line `AGENTS.md` is ideal for small or straightforward projects. Never pad to hit a line count.
- **Maximum ceiling**: Keep under **250–300 lines** so it stays comfortable for agent context parsing. If it approaches 300 lines, trim or move detailed specs to linked docs.
- **No volatile directory dumps**: Describe architectural boundaries rather than auto-generating full file trees that rot on every commit.

---

## 3. Modes of Operation

### Mode A: Create / Update (Primary)
Use when initializing a new `AGENTS.md` or updating it after an architectural or toolchain change.

1. **Inspect the repo first**: Detect the actual language, package/env manager (`pyproject.toml`, `uv.lock`, `package.json`, `Cargo.toml`, `Makefile`, etc.), test runner, and entry points.
2. **Capture only durable signal**: Write concise guidance covering how to develop/run/test/debug, key entry points, invariants, and any project-specific rules or philosophy.
3. **Keep it lean**: Stop once the agent has what it needs. Omit sections that don't apply.
4. **Verify commands**: Ensure run/test commands match what the project actually uses.

### Mode B: Audit / Trim (Cleanup)
Use when an existing `AGENTS.md` has grown bloated (>250–300 lines), stale, or cluttered with volatile state.

1. **Scan for violations**:
   - Line count exceeding ~250–300 lines.
   - Task lists (`- [ ]`, `TODO`, `WIP`), bug logs, or multi-step roadmaps.
   - Ephemeral status annotations (`[Active]`, `[WIP]`, `[Deprecated]`).
   - Hardcoded personal paths (`C:\Users\...`, `/home/...`) or outdated commands.
   - Long verbatim code blocks that belong in source files.
2. **Relocate, don't silently delete**: Move active tasks/bugs to `kanban.md` and long plans to `docs/roadmaps/` or `plans/`, leaving a one-line link if helpful.
3. **Tighten & verify**: Compress verbose prose into crisp bullets/commands, verify relative links, and confirm line count is comfortably under the ceiling.

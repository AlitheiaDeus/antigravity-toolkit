---
name: session-handoff
description: Capture and resume hanging important matters, blockers, dead ends, and exact next steps in a single per-project .agents/handoff.md file when transferring to a new session. Use when wrapping up a session, handing off mid-flight work, or picking up a previous session's context.
---

# Session Handoff

Preserve ephemeral, in-flight working memory across session boundaries in a single per-project file: `<workspace>/.agents/handoff.md`.

## Scope & Boundaries

- **One active handoff per project/sandbox:** Always writes to `.agents/handoff.md` (never communal/global directories, no branching slots).
- **Not a backlog:** Long-lived features and tickets belong in `kanban.md` (`kanban-workflow-guard`); permanent architecture belongs in `AGENTS.md` (`agents-md-curator`). `handoff.md` is strictly for *mid-flight session state*.
- **Gitignore guard:** `handoff_ctl.py` warns if `.agents/` is not ignored by `.gitignore`. Recommend adding `.agents/` to `.gitignore` if warned.

## Workflows

### 1. Handing Off (End of Session)
When the user asks to hand off, wrap up, note hanging matters, or prepare for a new session:

1. Run `handoff_ctl.py write` with concise, high-signal flags:
   ```bash
   python scripts/handoff_ctl.py write \
     --goal "Short 1-line summary of current objective" \
     -b "Hanging blocker or unresolved question" \
     -d "Tried X, failed because Y — do not retry" \
     -n "Exact next step with file:line anchor"
   ```
2. Keep the handoff under **60 lines**. Prefer `file:line` anchors and concrete dead ends over prose.
3. If `handoff_ctl.py` emits a `.gitignore` warning, surface it to the user.

### 2. Resuming (Start of New Session)
When the user asks to resume, pick up a handoff, or check hanging matters:

1. Run `handoff_ctl.py read` (or `status` for a quick check).
2. Review any staleness warnings (branch changed, HEAD moved, or age > 3 days) and confirm with the user before acting on stale assumptions.
3. Once context is absorbed and work is underway, run `handoff_ctl.py clear` so the consumed handoff does not rot and confuse future sessions.

# Classification & Triage Rubric (`roadmap-studio`)

Use this guide when creating (`add`) or refining (`update`) cards in `.roadmap/`.
Always supply explicit classification flags rather than relying on heuristic auto-classification.

---

## 1. User-Needed vs. Project-Beneficial (Column + Kano + Priority)

Before choosing `column` and `kano`, distinguish **what the user explicitly needs done** from **what would be beneficial for the project**:

| Intent | Column | Kano | Typical Priority |
| :--- | :--- | :--- | :--- |
| **User-requested core requirement / blocker / bug** | `todo` (or `in_progress` if starting now) | `must-be` (or `performance` for speed/scale) | `High` / `Very High` |
| **User-requested feature improvement** | `todo` or `backlog` | `performance` | `Medium` / `High` |
| **Agent-spotted proactive polish / refactor / UX nice-to-have** | `backlog` (or `reported`) | `delighter` (or `performance`) | `Low` / `Medium` |

> Never put unsolicited `delighter` ideas into `todo` ahead of what the user asked for.

---

## 2. Cynefin Domain (`--cynefin`)

| Value | When to use |
| :--- | :--- |
| `clear` | Known pattern, trivial fix, copy/UI tweak, deterministic config or doc update. |
| `complicated` | Well-defined engineering problem requiring analysis, multi-file wiring, or schema/API design. |
| `complex` | Exploratory, architectural, or uncertain outcome; needs a spike, prototype, or user alignment. |
| `chaotic` | Urgent outage, crash, data-loss bug, or broken build that needs immediate stabilization. |

---

## 3. Kano Value (`--kano`)

| Value | Meaning |
| :--- | :--- |
| `must-be` | Baseline expectation: correctness, security, bug fixes, core requested functionality. |
| `performance` | More is better: speed, latency, ergonomics, automation, test coverage, developer throughput. |
| `delighter` | Unexpected bonus: visual polish, HUD enhancements, convenience shortcuts, nice-to-have refactors. |

---

## 4. Wardley Evolution (`--wardley`) & Visibility (`--visibility`)

### Wardley Stage (`--wardley`)
- `genesis`: Novel, experimental, unvalidated R&D or prototype.
- `custom`: Bespoke to this repository (domain logic, custom workflows, tailored integrations).
- `product`: Reusable component, CLI, API, plugin, or adapter with clear boundaries.
- `commodity`: Standard utility, linting, CI, logging, cleanup, or routine maintenance.

### Value-Chain Visibility (`--visibility 1..5`)
- `5`: User-facing UI, HUD, canvas, chat/command UX.
- `4`: CLI commands, flags, public API endpoints, exports.
- `3`: Core engine, parser, controller, sync/pipeline logic.
- `2`: Schema, storage, cache, data models.
- `1`: Low-level infra, git hooks, CI, env/runtime helpers.

---

## 5. Priority, Assignee, and Dependencies

- **Priority (`--priority`)**: `Very High` | `High` | `Medium` | `Low` | `Very Low`
- **Assignee (`--assignee`)**:
  - `agent`: Agent owns execution.
  - `user`: Requires user action/decision.
  - `review`: Implementation complete; awaiting user review (`move <root> <ID> completed --assignee review`).
  - `unassigned`: Clear ownership strip.
- **Dependencies (`--deps`)**:
  - Run `list <root>` before `add` to check active cards.
  - Pass `--deps <ID1>,<ID2>` whenever the new card builds on, modifies the same subsystem sequentially after, or is blocked by an existing card.

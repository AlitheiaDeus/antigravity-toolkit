# Example: Kitted Task Card & Spec (`tasks/TKT-12.md`)

A well-kitted card gives a **fresh session** enough context to execute without searching the chat history, while avoiding rigid boilerplate headings when they aren't needed.

## 1. CLI Creation (Explicit Fields + Spec)

First inspect active cards (`list .`) to check for existing dependencies, then create the card with explicit classifications:

```bash
python "$HOME/.gemini/config/skills/roadmap-studio/scripts/roadmap_studio_ctl.py" add . \
  --prefix TKT \
  --title "Enforce WIP limit and support --assignee on move" \
  --column todo \
  --priority "High" \
  --assignee agent \
  --cynefin complicated \
  --kano must-be \
  --wardley product \
  --visibility 4 \
  --deps TKT-08 \
  --with-spec
```

## 2. Populated `tasks/TKT-12.md`

```markdown
# TKT-12: Enforce WIP limit and support --assignee on move

## Context & Goal
`SKILL.md` documents that `move <root> <ID> in_progress` enforces `wip_limit: 1` unless `--force` is passed,
and `studio.html` renders left edge strips for `agent`, `user`, and `review`. Currently `cmd_move()` in
`roadmap_studio_ctl.py` hardcodes `enforce_wip=False` and `move` has no `--assignee` flag, leaving stale
ownership strips when cards transition to `in_progress` or `completed`.

## Scope & Target Files
- `skills/roadmap-studio/scripts/roadmap_studio_ctl.py`:
  - `cmd_move()`: pass `enforce_wip=(not force)` to `move_card_in_board()`.
  - `cmd_move()` + `build_parser()` (`p_mov`): add `--assignee` (normalize via `_normalize_assignee`; pop `assignee` if `"unassigned"`).
- `skills/roadmap-studio/tests/test_roadmap_studio_ctl.py`:
  - Update existing multi-WIP `move` tests to pass `--force` where intentional.
  - Add unit test covering WIP blocking, `--force` override, and `--assignee` updates/clearing.

## Edge Cases
- Bulk moves (`move . TKT-01 TKT-02 in_progress`) must still fail atomically if `wip_limit` would be exceeded without `--force`.
- Passing `--assignee unassigned` or `--assignee none` must remove the `assignee` key rather than storing an empty string.

## Verification
Run `C:\msys64\mingw64\bin\python.exe setup_toolkit.py` and confirm all test suites pass.
```

# Project Name — Agent Guide

> Concise, low-volatility reference for developing, testing, and debugging this repo.

## Mission & Working Philosophy
- Local-first CLI tool for transforming structured logs into SQLite reports.
- Prefer pure standard library or minimal dependencies; keep core parsing deterministic and side-effect-free.
- Never silently swallow parse errors—surface line numbers and fail fast.

## Dev, Run & Test
This project uses `uv` (Python 3.11+):
```bash
# Install / sync dependencies
uv sync

# Run the CLI locally
uv run logreport parse sample.log --out report.db

# Run full test suite
uv run pytest

# Type-check & lint
uv run ruff check .
```

## Key Entry Points
- `src/logreport/cli.py` — Argument parsing and command dispatch.
- `src/logreport/parser.py` — Streaming line parser (pure functions, no DB access).
- `src/logreport/store.py` — SQLite schema and batch writer.
- `tests/` — Unit and fixture-based integration tests.

## Architectural Invariants & Gotchas
1. **Streaming only**: `parser.py` must yield records lazily; never load full log files into memory.
2. **Schema migrations**: Any change to `store.py` tables requires bumping `SCHEMA_VERSION` and adding a migration test in `tests/test_store.py`.
3. **Windows paths**: Always use `pathlib.Path` and UTF-8 explicit encoding (`encoding="utf-8"`) when reading/writing files.

## Related Docs
- Active tasks & bugs: `kanban.md`
- Design plans: `docs/plans/`

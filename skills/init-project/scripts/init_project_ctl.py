#!/usr/bin/env python3
"""init_project_ctl.py - Minimal Day-1 project shell initializer.

Creates an unopinionated outer shell (.git, .gitignore, minimal AGENTS.md,
and empty .agents/ structure) without overwriting existing files.
Zero external dependencies (Python 3.8+ standard library).
"""

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

DEFAULT_GITIGNORE = """# Secrets & local environment
.env
.env.local
*.local

# OS metadata
.DS_Store
Thumbs.db
desktop.ini

# Common caches & virtual environments
__pycache__/
*.pyc
.venv/
venv/
node_modules/
"""

DEFAULT_AGENTS_MD = """# AGENTS.md

> Unformed project shell. Do not treat this file as a spec yet.
> Once the stack, entry points, or invariants crystallize, populate and maintain this file using `agents-md-curator`.

## Agent Shell Layout
- `.agents/skills/` — Project-local agent skills (`skill-curator`)
- `.agents/rules/` — Project-local agent rules
- `.agents/handoff.md` — Mid-flight session handoffs (`session-handoff`)
- `README.md` — Human-facing project overview
"""

DEFAULT_README_MD = """# {name}

> Early project shell. Describe what this project is and how to run it once it takes shape.
"""

EMPTY_SHELL_DIRS = (
    Path(".agents") / "skills",
    Path(".agents") / "rules",
)

EMPTY_SHELL_FILES = (
    Path(".agents") / "handoff.md",
)


def _write_file(path: Path, content: str, force: bool, actions: List[str]) -> None:
    if path.exists() and not force:
        actions.append(f"[skip]   {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    label = "[reset] " if (path.exists() and force) else "[create]"
    actions.append(f"{label} {path}")


def _init_git(target: Path, actions: List[str]) -> None:
    git_dir = target / ".git"
    if git_dir.exists():
        actions.append(f"[skip]   {git_dir} (already a git repo)")
        return
    try:
        res = subprocess.run(
            ["git", "init"],
            cwd=str(target),
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        actions.append("[warn]   git not found on PATH; skipped git init")
        return
    if res.returncode == 0:
        actions.append(f"[create] {git_dir}")
    else:
        detail = res.stderr.strip() or res.stdout.strip() or f"exit {res.returncode}"
        actions.append(f"[warn]   git init failed: {detail}")


def init_project(
    target: Path,
    blank: bool = False,
    use_git: bool = True,
    force: bool = False,
) -> Dict[str, object]:
    """Initialize a minimal project shell at *target*."""
    target = target.resolve()
    target.mkdir(parents=True, exist_ok=True)

    actions: List[str] = []

    # 1. Baseline .gitignore
    _write_file(target / ".gitignore", DEFAULT_GITIGNORE, force, actions)

    # 2. AGENTS.md (blank or minimal self-curating stub)
    agents_content = "" if blank else DEFAULT_AGENTS_MD
    _write_file(target / "AGENTS.md", agents_content, force, actions)

    # 3. Minimal README.md stub
    readme_content = "" if blank else DEFAULT_README_MD.format(name=target.name)
    _write_file(target / "README.md", readme_content, force, actions)

    # 4. Empty .agents/ directory shell
    for rel_dir in EMPTY_SHELL_DIRS:
        dir_path = target / rel_dir
        dir_path.mkdir(parents=True, exist_ok=True)
        gitkeep = dir_path / ".gitkeep"
        if not gitkeep.exists():
            gitkeep.write_text("", encoding="utf-8")
            actions.append(f"[create] {gitkeep}")
        else:
            actions.append(f"[skip]   {gitkeep}")

    for rel_file in EMPTY_SHELL_FILES:
        _write_file(target / rel_file, "", force, actions)

    # 4. Baseline git repo
    if use_git:
        _init_git(target, actions)

    return {
        "target": str(target),
        "blank": blank,
        "git": use_git,
        "actions": actions,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="init_project_ctl",
        description="Initialize a minimal Day-1 project shell (git, .gitignore, AGENTS.md, .agents/).",
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=".",
        help="Target directory to initialize (default: current directory).",
    )
    parser.add_argument(
        "--blank",
        action="store_true",
        help="Create a completely empty (0-byte) AGENTS.md instead of the self-curating stub.",
    )
    parser.add_argument(
        "--no-git",
        action="store_true",
        help="Skip running `git init`.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing shell files (.gitignore, AGENTS.md, .agents/handoff.md).",
    )
    return parser


def main(argv: List[str] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    result = init_project(
        Path(args.target),
        blank=args.blank,
        use_git=not args.no_git,
        force=args.force,
    )
    print(f"Initialized project shell at: {result['target']}")
    for line in result["actions"]:
        print(f"  {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

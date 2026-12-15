#!/usr/bin/env python3
"""
handoff_ctl.py - Single-Slot Session Handoff Manager (.agents/handoff.md)

Captures objective repository state (git branch, HEAD, dirty files, kanban WIP)
alongside hanging blockers, dead ends, and concrete next steps into a concise,
per-project handoff document at <root>/.agents/handoff.md.

Zero external dependencies (Python 3.8+ standard library only).
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


HANDOFF_REL = Path(".agents") / "handoff.md"
DEFAULT_MAX_LINES = 60
DEFAULT_STALE_DAYS = 3


def _run_git(args: List[str], cwd: Path) -> Tuple[int, str]:
    """Run a git command in cwd and return (returncode, stripped_stdout)."""
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return proc.returncode, proc.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return 1, ""


def is_git_repo(root: Path) -> bool:
    """Return True if root is inside a git work tree."""
    rc, out = _run_git(["rev-parse", "--is-inside-work-tree"], root)
    return rc == 0 and out.lower() == "true"


def check_gitignore(root: Path) -> Tuple[bool, str]:
    """
    Check whether .agents/handoff.md is ignored by git / .gitignore.
    Returns (is_ignored, reason).
    """
    if is_git_repo(root):
        rc, _ = _run_git(["check-ignore", "-q", ".agents/handoff.md"], root)
        if rc == 0:
            return True, "Ignored by git (git check-ignore)."
        # Also check if .agents/ itself is ignored
        rc_dir, _ = _run_git(["check-ignore", "-q", ".agents/"], root)
        if rc_dir == 0:
            return True, "Ignored by git (.agents/ matched)."
        return False, "'.agents/' is not ignored by .gitignore."

    gitignore = root / ".gitignore"
    if not gitignore.exists():
        return False, "No .gitignore found and not a git repo."

    patterns = {".agents", ".agents/", "/.agents", "/.agents/", ".agents/handoff.md"}
    for raw in gitignore.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line in patterns:
            return True, f"Matched '{line}' in .gitignore."
    return False, "'.agents/' not found in .gitignore."


def extract_kanban_wip(root: Path, limit: int = 3) -> List[str]:
    """Extract active WIP items from kanban.md if present."""
    kanban = root / "kanban.md"
    if not kanban.exists():
        return []
    lines = kanban.read_text(encoding="utf-8", errors="replace").splitlines()
    in_wip = False
    items: List[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            heading = stripped.lstrip("#").strip().lower()
            if in_wip:
                break
            if any(k in heading for k in ("in progress", "wip", "doing")):
                in_wip = True
            continue
        if in_wip and (stripped.startswith("- ") or stripped.startswith("* ")):
            items.append(stripped[2:].strip())
            if len(items) >= limit:
                break
    return items


def collect_snapshot(root: Path) -> Dict[str, Any]:
    """Collect objective workspace/git snapshot."""
    now = datetime.now(timezone.utc).astimezone()
    snap: Dict[str, Any] = {
        "timestamp": now.isoformat(timespec="seconds"),
        "git_repo": False,
        "branch": "(no-git)",
        "head": "(none)",
        "dirty_count": 0,
        "dirty_files": [],
        "wip": extract_kanban_wip(root),
    }
    if is_git_repo(root):
        snap["git_repo"] = True
        rc_b, branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], root)
        if rc_b == 0 and branch:
            snap["branch"] = branch
        rc_h, head = _run_git(["rev-parse", "--short", "HEAD"], root)
        if rc_h == 0 and head:
            snap["head"] = head
        rc_s, status_out = _run_git(["status", "--short"], root)
        if rc_s == 0 and status_out:
            dirty_lines = [ln for ln in status_out.splitlines() if ln.strip()]
            snap["dirty_count"] = len(dirty_lines)
            snap["dirty_files"] = dirty_lines[:10]
    return snap


def _format_bullets(items: List[str], empty_placeholder: str) -> List[str]:
    if not items:
        return [f"- {empty_placeholder}"]
    return [f"- {item.strip()}" for item in items if item.strip()]


def render_handoff(
    snap: Dict[str, Any],
    goal: str,
    blockers: List[str],
    dead_ends: List[str],
    next_steps: List[str],
    notes: str = "",
) -> str:
    """Render concise markdown for .agents/handoff.md."""
    lines: List[str] = [
        "# Session Handoff",
        "",
        "## Snapshot",
        f"- **Timestamp:** `{snap['timestamp']}`",
        f"- **Branch:** `{snap['branch']}` | **HEAD:** `{snap['head']}` | **Dirty:** `{snap['dirty_count']}`",
    ]
    if snap["wip"]:
        lines.append(f"- **Kanban WIP:** {'; '.join(snap['wip'])}")
    if snap["dirty_files"]:
        preview = ", ".join(f"`{d.strip()}`" for d in snap["dirty_files"][:6])
        more = f" (+{snap['dirty_count'] - 6} more)" if snap["dirty_count"] > 6 else ""
        lines.append(f"- **Changed:** {preview}{more}")

    lines.extend(["", "## Goal", goal.strip() or "(Unspecified)"])
    lines.extend(["", "## Hanging / Blockers"])
    lines.extend(_format_bullets(blockers, "(None)"))
    lines.extend(["", "## Decisions & Dead Ends"])
    lines.extend(_format_bullets(dead_ends, "(None)"))
    lines.extend(["", "## Exact Next Step"])
    lines.extend(_format_bullets(next_steps, "(None)"))

    if notes.strip():
        lines.extend(["", "## Notes", notes.strip()])

    lines.append("")
    return "\n".join(lines)


def parse_handoff_meta(text: str) -> Dict[str, str]:
    """Extract Timestamp, Branch, HEAD from rendered handoff markdown."""
    meta: Dict[str, str] = {}
    ts_m = re.search(r"\*\*Timestamp:\*\*\s*`([^`]+)`", text)
    if ts_m:
        meta["timestamp"] = ts_m.group(1)
    br_m = re.search(r"\*\*Branch:\*\*\s*`([^`]+)`", text)
    if br_m:
        meta["branch"] = br_m.group(1)
    hd_m = re.search(r"\*\*HEAD:\*\*\s*`([^`]+)`", text)
    if hd_m:
        meta["head"] = hd_m.group(1)
    return meta


def check_staleness(meta: Dict[str, str], root: Path, stale_days: int) -> List[str]:
    """Return list of human-readable staleness warnings."""
    warnings: List[str] = []
    if "timestamp" in meta:
        try:
            captured = datetime.fromisoformat(meta["timestamp"])
            now = datetime.now(timezone.utc).astimezone()
            if captured.tzinfo is None:
                captured = captured.replace(tzinfo=now.tzinfo)
            age_days = (now - captured).total_seconds() / 86400.0
            if age_days > stale_days:
                warnings.append(f"Handoff is {age_days:.1f} days old (threshold: {stale_days}d).")
        except ValueError:
            warnings.append("Could not parse handoff timestamp.")

    if is_git_repo(root):
        rc_b, cur_branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], root)
        if rc_b == 0 and "branch" in meta and meta["branch"] not in ("(no-git)", cur_branch):
            warnings.append(f"Branch changed: captured '{meta['branch']}', current '{cur_branch}'.")
        rc_h, cur_head = _run_git(["rev-parse", "--short", "HEAD"], root)
        if rc_h == 0 and "head" in meta and meta["head"] not in ("(none)", cur_head):
            warnings.append(f"HEAD moved: captured '{meta['head']}', current '{cur_head}'.")
    return warnings


def cmd_write(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    handoff_path = root / HANDOFF_REL
    handoff_path.parent.mkdir(parents=True, exist_ok=True)

    snap = collect_snapshot(root)
    content = render_handoff(
        snap=snap,
        goal=args.goal or "",
        blockers=args.blocker or [],
        dead_ends=args.dead_end or [],
        next_steps=args.next or [],
        notes=args.notes or "",
    )
    handoff_path.write_text(content, encoding="utf-8")

    line_count = len(content.splitlines())
    ignored, ignore_reason = check_gitignore(root)
    warnings: List[str] = []
    if not ignored:
        warnings.append(f"{ignore_reason} Add '.agents/' to .gitignore to avoid committing handoff state.")
    if line_count > args.max_lines:
        warnings.append(f"Handoff is {line_count} lines (recommended <= {args.max_lines}). Trim low-signal details.")

    if args.json:
        print(json.dumps({
            "status": "written",
            "path": str(handoff_path),
            "lines": line_count,
            "gitignored": ignored,
            "warnings": warnings,
            "snapshot": snap,
        }, indent=2))
        return 0

    print(f"[OK] Wrote handoff to {handoff_path} ({line_count} lines)")
    for w in warnings:
        print(f"[WARNING] {w}")
    return 0


def cmd_read(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    handoff_path = root / HANDOFF_REL
    if not handoff_path.exists():
        if args.json:
            print(json.dumps({"exists": False, "path": str(handoff_path)}))
        else:
            print(f"[INFO] No active handoff found at {handoff_path}")
        return 0

    text = handoff_path.read_text(encoding="utf-8", errors="replace")
    meta = parse_handoff_meta(text)
    warnings = check_staleness(meta, root, args.stale_days)
    ignored, ignore_reason = check_gitignore(root)
    if not ignored:
        warnings.append(f"{ignore_reason} Add '.agents/' to .gitignore.")

    if args.json:
        print(json.dumps({
            "exists": True,
            "path": str(handoff_path),
            "lines": len(text.splitlines()),
            "meta": meta,
            "gitignored": ignored,
            "warnings": warnings,
            "content": text,
        }, indent=2))
        return 0

    for w in warnings:
        print(f"[WARNING] {w}")
    if warnings:
        print()
    print(text, end="" if text.endswith("\n") else "\n")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    handoff_path = root / HANDOFF_REL
    ignored, ignore_reason = check_gitignore(root)
    exists = handoff_path.exists()
    meta: Dict[str, str] = {}
    warnings: List[str] = []
    line_count = 0

    if not ignored:
        warnings.append(f"{ignore_reason} Add '.agents/' to .gitignore.")
    if exists:
        text = handoff_path.read_text(encoding="utf-8", errors="replace")
        line_count = len(text.splitlines())
        meta = parse_handoff_meta(text)
        warnings.extend(check_staleness(meta, root, args.stale_days))

    if args.json:
        print(json.dumps({
            "exists": exists,
            "path": str(handoff_path),
            "lines": line_count,
            "meta": meta,
            "gitignored": ignored,
            "warnings": warnings,
        }, indent=2))
        return 0

    state = f"ACTIVE ({line_count} lines)" if exists else "NONE"
    print(f"Handoff: {state} | Path: {handoff_path}")
    if meta:
        print(f"Captured: {meta.get('timestamp', '?')} | Branch: {meta.get('branch', '?')} | HEAD: {meta.get('head', '?')}")
    for w in warnings:
        print(f"[WARNING] {w}")
    return 0


def cmd_clear(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    handoff_path = root / HANDOFF_REL
    existed = handoff_path.exists()
    if existed:
        handoff_path.unlink()

    if args.json:
        print(json.dumps({"cleared": existed, "path": str(handoff_path)}))
        return 0

    if existed:
        print(f"[OK] Cleared active handoff: {handoff_path}")
    else:
        print(f"[INFO] No active handoff to clear at {handoff_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Manage single-slot session handoffs at <root>/.agents/handoff.md"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_write = sub.add_parser("write", help="Write or overwrite .agents/handoff.md")
    p_write.add_argument("--root", default=".", help="Project root directory (default: cwd)")
    p_write.add_argument("--goal", default="", help="1-line summary of current goal")
    p_write.add_argument("-b", "--blocker", action="append", default=[], help="Hanging matter / blocker (repeatable)")
    p_write.add_argument("-d", "--dead-end", action="append", default=[], help="Decision or failed approach (repeatable)")
    p_write.add_argument("-n", "--next", action="append", default=[], help="Concrete next step (repeatable)")
    p_write.add_argument("--notes", default="", help="Optional extra context")
    p_write.add_argument("--max-lines", type=int, default=DEFAULT_MAX_LINES, help="Warn if handoff exceeds N lines")
    p_write.add_argument("--json", action="store_true", help="Output JSON")
    p_write.set_defaults(func=cmd_write)

    p_read = sub.add_parser("read", help="Read active handoff with staleness & gitignore checks")
    p_read.add_argument("--root", default=".", help="Project root directory (default: cwd)")
    p_read.add_argument("--stale-days", type=int, default=DEFAULT_STALE_DAYS, help="Age threshold in days")
    p_read.add_argument("--json", action="store_true", help="Output JSON")
    p_read.set_defaults(func=cmd_read)

    p_status = sub.add_parser("status", help="Check whether an active handoff exists and is fresh")
    p_status.add_argument("--root", default=".", help="Project root directory (default: cwd)")
    p_status.add_argument("--stale-days", type=int, default=DEFAULT_STALE_DAYS, help="Age threshold in days")
    p_status.add_argument("--json", action="store_true", help="Output JSON")
    p_status.set_defaults(func=cmd_status)

    p_clear = sub.add_parser("clear", help="Remove .agents/handoff.md after resuming")
    p_clear.add_argument("--root", default=".", help="Project root directory (default: cwd)")
    p_clear.add_argument("--json", action="store_true", help="Output JSON")
    p_clear.set_defaults(func=cmd_clear)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

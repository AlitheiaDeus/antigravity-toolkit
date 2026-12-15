#!/usr/bin/env python3
"""
awooga_ctl.py - Deterministic repo-scout for the awooga-test skill.

Grounds feature/skill vibe-checks in actual repository contents:
- Indexes existing skills (skills/*/SKILL.md)
- Indexes code modules and top-level symbols/docstrings
- Indexes .roadmap/board.json cards (if present)
- Scores keyword/token overlap against a candidate idea query

Zero external dependencies (Python 3.8+ standard library only).
"""

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

IGNORE_DIRS: Set[str] = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    "venv",
    ".venv",
    "env",
    "dist",
    "build",
    ".roadmap",
    ".agents",
    "scratch",
    "tmp",
}

CODE_EXTENSIONS: Set[str] = {
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".go",
    ".rs",
    ".ps1",
    ".sh",
}

STOPWORDS: Set[str] = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
    "if", "in", "into", "is", "it", "of", "on", "or", "that", "the", "this",
    "to", "with", "without", "use", "using", "when", "new", "add", "feature",
    "tool", "skill", "module", "repo", "code", "file", "files", "make",
}

TIERS: List[Dict[str, str]] = [
    {
        "tier": "AWOOGA",
        "vibe": "HOLY SHIT THIS IS AMAZING",
        "rule": "High-juice, unmistakable soul, solves a real itch or unlocks a genuine superpower. Ship it.",
    },
    {
        "tier": "Neuron Activation",
        "vibe": "Stupid idea is actually good!? Or galaxy brain / iphone brain moment.",
        "rule": "Weird, playful, or unhinged on the surface, but has real leverage or delight with contained blast radius. Protect it from corpo instincts and build it lean.",
    },
    {
        "tier": "Double-Take",
        "vibe": "Wait a minute, Hold on, Run that back, that's not bad ngl.",
        "rule": "Sleeper value or quietly clever. Worth keeping or folding cleanly into an existing module once scoped down.",
    },
    {
        "tier": "It's Background",
        "vibe": "It's part of the kit, but you'll rarely use it. That one forgotten tool at the bottom of the toolbox.",
        "rule": "Harmless low-frequency utility. Only build if it's tiny, zero-bloat, or folds into an existing module.",
    },
    {
        "tier": "Eternal Slop",
        "vibe": "Hard pass. Nope outta there. Abandon that idea COMPLETELY.",
        "rule": "Corpo-compliance theater, buzzword bloat, over-engineered abstraction for its own sake, or a worse duplicate of something already in the repo.",
    },
]


def tokenize(text: str) -> Set[str]:
    """Extract lowercase alphanumeric tokens, excluding common stopwords."""
    words = re.findall(r"[a-z0-9]{2,}", text.lower())
    return {w for w in words if w not in STOPWORDS}


def parse_frontmatter(skill_md: Path) -> Dict[str, str]:
    """Parse name and description from YAML frontmatter."""
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}

    fm_lines: List[str] = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        fm_lines.append(line)

    result: Dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        m = re.match(r"^([A-Za-z0-9_\-]+)\s*:\s*(.*)$", fm_lines[i])
        if not m:
            i += 1
            continue
        key, val = m.group(1).strip(), m.group(2).strip()
        if val in (">-", ">", "|-", "|"):
            block: List[str] = []
            i += 1
            while i < len(fm_lines) and (
                fm_lines[i].startswith("  ")
                or fm_lines[i].startswith("\t")
                or fm_lines[i].strip() == ""
            ):
                if fm_lines[i].strip():
                    block.append(fm_lines[i].strip())
                i += 1
            result[key] = " ".join(block)
            continue
        result[key] = val.strip("\"'")
        i += 1
    return result


def collect_skills(root: Path) -> List[Dict[str, Any]]:
    """Collect skills from <root>/skills/*/SKILL.md."""
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return []

    found: List[Dict[str, Any]] = []
    for d in sorted(skills_dir.iterdir(), key=lambda p: p.name.lower()):
        skill_md = d / "SKILL.md"
        if not (d.is_dir() and skill_md.is_file()):
            continue
        fm = parse_frontmatter(skill_md)
        scripts_dir = d / "scripts"
        scripts = (
            sorted(p.name for p in scripts_dir.glob("*.py"))
            if scripts_dir.is_dir()
            else []
        )
        found.append({
            "name": fm.get("name") or d.name,
            "dir": d.name,
            "description": fm.get("description") or "",
            "scripts": scripts,
        })
    return found


def summarize_python_file(path: Path) -> Dict[str, Any]:
    """Extract docstring and top-level symbols from a Python file via AST."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = len(text.splitlines())
    doc = ""
    symbols: List[str] = []
    try:
        tree = ast.parse(text)
        raw_doc = ast.get_docstring(tree)
        if raw_doc:
            doc = raw_doc.strip().splitlines()[0][:140]
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                if not node.name.startswith("_"):
                    symbols.append(node.name)
    except SyntaxError:
        pass
    return {"lines": lines, "doc": doc, "symbols": symbols[:12]}


def collect_modules(root: Path, max_files: int = 80) -> List[Dict[str, Any]]:
    """Collect non-test source modules across the repo."""
    modules: List[Dict[str, Any]] = []
    for path in sorted(root.rglob("*")):
        if len(modules) >= max_files:
            break
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if any(part in IGNORE_DIRS or part.startswith(".") for part in rel.parts[:-1]):
            continue
        if rel.parts[0] == "tests" or "tests" in rel.parts[:-1]:
            continue
        if path.name.startswith("test_"):
            continue
        if path.suffix.lower() not in CODE_EXTENSIONS:
            continue

        info: Dict[str, Any] = {
            "path": rel.as_posix(),
            "ext": path.suffix.lower(),
            "lines": 0,
            "doc": "",
            "symbols": [],
        }
        if path.suffix.lower() == ".py":
            info.update(summarize_python_file(path))
        else:
            text = path.read_text(encoding="utf-8", errors="replace")
            info["lines"] = len(text.splitlines())
        modules.append(info)
    return modules


def collect_roadmap_cards(root: Path) -> List[Dict[str, Any]]:
    """Collect active/archived card summaries from .roadmap/board.json if present."""
    board_path = root / ".roadmap" / "board.json"
    if not board_path.is_file():
        return []
    try:
        data = json.loads(board_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    cards: List[Dict[str, Any]] = []
    raw_cards = data.get("cards", {})
    iterable = raw_cards.values() if isinstance(raw_cards, dict) else raw_cards
    if not isinstance(iterable, list):
        iterable = list(iterable)
    for c in iterable:
        if not isinstance(c, dict):
            continue
        cards.append({
            "id": c.get("id", ""),
            "title": c.get("title", ""),
            "column": c.get("column", ""),
            "kano": c.get("kano", ""),
        })
    return cards


def score_overlaps(
    query: str,
    skills: List[Dict[str, Any]],
    modules: List[Dict[str, Any]],
    cards: List[Dict[str, Any]],
    limit: int = 6,
) -> List[Dict[str, Any]]:
    """Rank existing skills, modules, and roadmap cards by token overlap with query."""
    q_tokens = tokenize(query)
    if not q_tokens:
        return []

    matches: List[Tuple[int, Dict[str, Any]]] = []

    for s in skills:
        text = f"{s['name']} {s['description']} {' '.join(s['scripts'])}"
        overlap = sorted(q_tokens & tokenize(text))
        if overlap:
            matches.append((
                len(overlap) * 3,
                {"kind": "skill", "name": s["name"], "overlap": overlap, "detail": s["description"][:140]},
            ))

    for m in modules:
        text = f"{m['path']} {m['doc']} {' '.join(m['symbols'])}"
        overlap = sorted(q_tokens & tokenize(text))
        if overlap:
            matches.append((
                len(overlap) * 2,
                {"kind": "module", "name": m["path"], "overlap": overlap, "detail": m["doc"]},
            ))

    for c in cards:
        text = f"{c['id']} {c['title']}"
        overlap = sorted(q_tokens & tokenize(text))
        if overlap:
            matches.append((
                len(overlap) * 2,
                {"kind": "roadmap_card", "name": f"{c['id']}: {c['title']}", "overlap": overlap, "detail": c["column"]},
            ))

    matches.sort(key=lambda item: (-item[0], item[1]["name"]))
    return [item[1] for item in matches[:limit]]


def scout_repo(root: Path, query: Optional[str] = None) -> Dict[str, Any]:
    """Run a grounded repository scout for awooga-test."""
    resolved = root.resolve()
    skills = collect_skills(resolved)
    modules = collect_modules(resolved)
    cards = collect_roadmap_cards(resolved)
    overlaps = score_overlaps(query, skills, modules, cards) if query else []

    return {
        "repo": resolved.name,
        "skill_count": len(skills),
        "module_count": len(modules),
        "roadmap_card_count": len(cards),
        "skills": skills,
        "modules": modules,
        "roadmap_cards": cards,
        "query": query or "",
        "overlap_candidates": overlaps,
    }


def format_scout_text(report: Dict[str, Any]) -> str:
    """Format scout report as a compact, agent-readable briefing."""
    lines = [
        f"=== Awooga Repo Scout: {report['repo']} ===",
        f"Skills: {report['skill_count']} | Modules: {report['module_count']} | Roadmap Cards: {report['roadmap_card_count']}",
    ]

    if report["query"]:
        lines.append(f"\nOverlap Candidates for \"{report['query']}\":")
        if report["overlap_candidates"]:
            for item in report["overlap_candidates"]:
                kw = ", ".join(item["overlap"])
                detail = f" — {item['detail']}" if item["detail"] else ""
                lines.append(f"  - [{item['kind']}] {item['name']} (matched: {kw}){detail}")
        else:
            lines.append("  (no direct keyword overlaps found)")

    if report["skills"]:
        lines.append("\nExisting Skills:")
        for s in report["skills"]:
            lines.append(f"  - {s['name']}: {s['description'][:110]}")

    if report["modules"]:
        lines.append("\nKey Modules (top 20):")
        for m in report["modules"][:20]:
            doc = f" — {m['doc']}" if m["doc"] else ""
            lines.append(f"  - {m['path']} ({m['lines']}L){doc}")

    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="awooga_ctl.py",
        description="Deterministic repo-scout for awooga-test vibe checks.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_scout = sub.add_parser("scout", help="Scout existing skills, modules, and roadmap cards.")
    p_scout.add_argument("root", nargs="?", default=".", help="Repository root path (default: .)")
    p_scout.add_argument("--query", "-q", default="", help="Idea pitch or keywords to check for overlap")
    p_scout.add_argument("--json", action="store_true", help="Output structured JSON")

    p_tiers = sub.add_parser("tiers", help="Print the 5-Tier Awooga Facility rubric.")
    p_tiers.add_argument("--json", action="store_true", help="Output structured JSON")

    args = parser.parse_args(argv)

    if args.command == "tiers":
        if args.json:
            print(json.dumps(TIERS, indent=2))
        else:
            for idx, t in enumerate(TIERS, 1):
                print(f"{idx}. {t['tier']} — {t['vibe']}\n   {t['rule']}")
        return 0

    if args.command == "scout":
        root = Path(args.root)
        if not root.exists():
            print(f"[ERROR] Path does not exist: {root}", file=sys.stderr)
            return 1
        report = scout_repo(root, query=args.query or None)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(format_scout_text(report))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

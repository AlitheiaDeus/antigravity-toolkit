#!/usr/bin/env python3
"""
build_manifest_ctl.py - Deterministic repository harvester for build-manifest.

Walks a repository, strips scrappy bits (scratchpads, debug/tmp scripts,
lockfiles, caches, build artifacts, .roadmap/, .agents/), respects .gitignore,
and extracts high-signal project metadata, entrypoints, and API/symbol
signatures for synthesis into .agents/manifest.md.

Zero external dependencies (Python 3.8+ standard library only).
"""

import argparse
import ast
import fnmatch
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
    "target",
    "out",
    "coverage",
    "htmlcov",
    ".roadmap",
    ".agents",
    "scratch",
    "tmp",
    "logs",
    ".idea",
    ".vscode",
}

SCRAPPY_FILE_GLOBS: Tuple[str, ...] = (
    "tmp_*",
    "debug_*",
    "probe_*",
    "*.tmp",
    "*.bak",
    "*.log",
    "*.gexf",
    "starmap*.html",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
    "Cargo.lock",
    "uv.lock",
)

BINARY_EXTS: Set[str] = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg",
    ".pdf", ".zip", ".tar", ".gz", ".7z", ".exe", ".dll", ".so",
    ".dylib", ".pyc", ".pyo", ".woff", ".woff2", ".ttf", ".mp4", ".mp3",
}

CODE_EXTS: Set[str] = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".ps1", ".sh", ".rb", ".java", ".cs",
}

IDENTITY_FILES: Tuple[str, ...] = (
    "README.md",
    "AGENTS.md",
    "GEMINI.md",
    "pyproject.toml",
    "package.json",
    "Cargo.toml",
    "go.mod",
)


def load_gitignore_patterns(root: Path) -> List[str]:
    """Load simple non-comment patterns from <root>/.gitignore."""
    gi = root / ".gitignore"
    if not gi.is_file():
        return []
    patterns: List[str] = []
    for raw in gi.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        patterns.append(line.rstrip("/"))
    return patterns


def is_ignored(rel: Path, gi_patterns: List[str]) -> bool:
    """Return True if rel path is scrappy, hidden, binary, or matched by .gitignore."""
    parts = rel.parts
    for part in parts[:-1]:
        if part in IGNORE_DIRS or part.startswith("."):
            return True

    name = rel.name
    if name.startswith(".") and name not in (".gitignore",):
        return True
    if any(fnmatch.fnmatch(name, pat) for pat in SCRAPPY_FILE_GLOBS):
        return True
    if rel.suffix.lower() in BINARY_EXTS:
        return True

    rel_posix = rel.as_posix()
    for pat in gi_patterns:
        if fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(rel_posix, pat):
            return True
        if any(fnmatch.fnmatch(p, pat) for p in parts):
            return True
    return False


def format_arg_list(args: ast.arguments) -> str:
    """Format Python function arguments concisely."""
    names = [a.arg for a in args.posonlyargs] + [a.arg for a in args.args]
    if args.vararg:
        names.append(f"*{args.vararg.arg}")
    names.extend(a.arg for a in args.kwonlyargs)
    if args.kwarg:
        names.append(f"**{args.kwarg.arg}")
    return ", ".join(names)


def extract_python_summary(path: Path) -> Dict[str, Any]:
    """Extract docstring, classes, and top-level function signatures via AST."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = len(text.splitlines())
    doc = ""
    classes: List[str] = []
    functions: List[str] = []

    try:
        tree = ast.parse(text)
        raw_doc = ast.get_docstring(tree)
        if raw_doc:
            doc = raw_doc.strip().splitlines()[0][:160]
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                methods = [
                    n.name
                    for n in node.body
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and not n.name.startswith("_")
                ][:8]
                method_str = f"({', '.join(methods)})" if methods else ""
                classes.append(f"{node.name}{method_str}")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                sig = format_arg_list(node.args)
                functions.append(f"{node.name}({sig})")
    except SyntaxError:
        pass

    return {
        "lines": lines,
        "doc": doc,
        "classes": classes[:10],
        "functions": functions[:15],
    }


def extract_generic_summary(path: Path) -> Dict[str, Any]:
    """Extract top-level declarations for non-Python source files."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    symbols: List[str] = []
    pattern = re.compile(
        r"^(?:export\s+)?(?:async\s+)?(?:function|class|interface|type|const|func|pub\s+fn|struct)\s+([A-Za-z0-9_]+)"
    )
    for line in lines:
        m = pattern.match(line.strip())
        if m:
            symbols.append(m.group(1))
            if len(symbols) >= 12:
                break
    return {"lines": len(lines), "doc": "", "classes": [], "functions": symbols}


def harvest_repo(root: Path, max_modules: int = 120) -> Dict[str, Any]:
    """Harvest high-signal repo metadata, modules, skills, and test counts."""
    resolved = root.resolve()
    gi_patterns = load_gitignore_patterns(resolved)

    identities: Dict[str, str] = {}
    for fname in IDENTITY_FILES:
        fpath = resolved / fname
        if fpath.is_file():
            content = fpath.read_text(encoding="utf-8", errors="replace")
            head_lines = [ln for ln in content.splitlines()[:30]]
            identities[fname] = "\n".join(head_lines)

    modules: List[Dict[str, Any]] = []
    tests: List[str] = []
    skills: List[str] = []

    for path in sorted(resolved.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(resolved)
        if is_ignored(rel, gi_patterns):
            continue

        if rel.name == "SKILL.md" and len(rel.parts) >= 3 and rel.parts[0] == "skills":
            skills.append(rel.parts[1])
            continue

        is_test = (
            rel.parts[0] == "tests"
            or "tests" in rel.parts[:-1]
            or rel.name.startswith("test_")
            or ".test." in rel.name
            or ".spec." in rel.name
        )
        if is_test:
            tests.append(rel.as_posix())
            continue

        if path.suffix.lower() not in CODE_EXTS:
            continue
        if len(modules) >= max_modules:
            continue

        summary = (
            extract_python_summary(path)
            if path.suffix.lower() == ".py"
            else extract_generic_summary(path)
        )
        modules.append({"path": rel.as_posix(), **summary})

    return {
        "repo": resolved.name,
        "identity_files": list(identities.keys()),
        "identities": identities,
        "skills": skills,
        "module_count": len(modules),
        "test_count": len(tests),
        "modules": modules,
        "tests": tests[:40],
    }


def format_harvest_markdown(data: Dict[str, Any]) -> str:
    """Format harvested repo data into a dense AI-context raw digest."""
    lines: List[str] = [
        f"# Harvested Repo Digest: {data['repo']}",
        "",
        f"- **Modules**: {data['module_count']} | **Test Files**: {data['test_count']} | **Skills**: {len(data['skills'])}",
        f"- **Identity Files**: {', '.join(data['identity_files']) or 'none'}",
    ]
    if data["skills"]:
        lines.append(f"- **Skill Roster**: {', '.join(data['skills'])}")

    if data["identities"]:
        lines.append("\n## Identity Excerpts")
        for fname, excerpt in data["identities"].items():
            lines.append(f"\n### {fname}\n```text\n{excerpt}\n```")

    lines.append("\n## Module Surface")
    for m in data["modules"]:
        doc = f" — {m['doc']}" if m["doc"] else ""
        lines.append(f"- `{m['path']}` ({m['lines']}L){doc}")
        if m["classes"]:
            lines.append(f"  - classes: {', '.join(m['classes'])}")
        if m["functions"]:
            lines.append(f"  - functions: {', '.join(m['functions'])}")

    if data["tests"]:
        lines.append("\n## Test Suite Files")
        for t in data["tests"]:
            lines.append(f"- `{t}`")

    return "\n".join(lines)


def ensure_gitignore(root: Path) -> bool:
    """Ensure .agents/manifest*.md is ignored in <root>/.gitignore. Returns True if modified."""
    gi = root / ".gitignore"
    entry = ".agents/manifest*.md"
    if gi.is_file():
        content = gi.read_text(encoding="utf-8", errors="replace")
        existing = {ln.strip() for ln in content.splitlines()}
        if entry in existing or ".agents/" in existing or ".agents" in existing:
            return False
        sep = "" if content.endswith("\n") or not content else "\n"
        gi.write_text(f"{content}{sep}{entry}\n", encoding="utf-8")
        return True

    gi.write_text(f"{entry}\n", encoding="utf-8")
    return True


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="build_manifest_ctl.py",
        description="Deterministic repo harvester for build-manifest.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_harvest = sub.add_parser("harvest", help="Harvest high-signal repo structure, filtering scrappy bits.")
    p_harvest.add_argument("root", nargs="?", default=".", help="Repository root path (default: .)")
    p_harvest.add_argument("--json", action="store_true", help="Output structured JSON")
    p_harvest.add_argument("--out", default="", help="Optional file path to write harvested digest")

    p_gi = sub.add_parser("ensure-gitignore", help="Ensure .agents/manifest*.md is in .gitignore.")
    p_gi.add_argument("root", nargs="?", default=".", help="Repository root path (default: .)")

    args = parser.parse_args(argv)
    root = Path(args.root)
    if not root.exists():
        print(f"[ERROR] Path does not exist: {root}", file=sys.stderr)
        return 1

    if args.command == "ensure-gitignore":
        changed = ensure_gitignore(root.resolve())
        print("[OK] Updated .gitignore" if changed else "[OK] .gitignore already covers manifest files")
        return 0

    if args.command == "harvest":
        data = harvest_repo(root)
        output = json.dumps(data, indent=2) if args.json else format_harvest_markdown(data)
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(output, encoding="utf-8")
            print(f"[OK] Wrote harvested digest to {out_path}")
        else:
            print(output)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

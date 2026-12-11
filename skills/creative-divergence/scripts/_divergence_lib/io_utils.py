"""Portable resource loading, cache paths, and JSON/Markdown output helpers."""

import json
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

SKILL_ROOT = Path(__file__).resolve().parents[2]
RESOURCES_DIR = SKILL_ROOT / "resources"


def configure_utf8_stdout() -> None:
    """Ensure UTF-8 stdout on Windows consoles without failing on restricted streams."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass


def load_json_resource(filename: str) -> Any:
    """Load a JSON resource bundled under skills/creative-divergence/resources/."""
    path = RESOURCES_DIR / filename
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl_resource(filename: str) -> List[Dict[str, Any]]:
    """Load a JSONL resource bundled under skills/creative-divergence/resources/."""
    path = RESOURCES_DIR / filename
    records: List[Dict[str, Any]] = []
    if not path.exists():
        return records
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        records.append(json.loads(stripped))
    return records


def get_user_cache_dir() -> Path:
    """Resolve portable cache directory (honors CREATIVE_DIVERGENCE_CACHE_DIR)."""
    override = os.environ.get("CREATIVE_DIVERGENCE_CACHE_DIR", "").strip()
    if override:
        path = Path(override)
    else:
        path = Path.home() / ".cache" / "antigravity-creative-divergence"
    path.mkdir(parents=True, exist_ok=True)
    return path


def emit_output(
    payload: Dict[str, Any],
    fmt: str = "json",
    md_renderer: Optional[Callable[[Dict[str, Any]], str]] = None,
) -> None:
    """Print payload either as compact readable JSON or Markdown."""
    configure_utf8_stdout()
    if fmt == "md" and md_renderer is not None:
        print(md_renderer(payload))
    else:
        print(json.dumps(payload, indent=2, ensure_ascii=False))

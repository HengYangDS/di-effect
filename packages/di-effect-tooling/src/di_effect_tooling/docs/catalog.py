"""Generate ``catalog.json`` from registry.toml + collections.toml.

Catalog is the unified, machine-readable index of all documentation assets
across all physical zones.  It is consumed by:

- Sphinx portal (navigation)
- Agent manifest (subset)
- CI checks (completeness)
- Search / discoverability tooling
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

__all__ = ["generate_catalog"]

_DEFAULT_REGISTRY = Path("docs/_meta/registry.toml")
_DEFAULT_COLLECTIONS = Path("docs/_meta/collections.toml")
_DEFAULT_OUTPUT = Path("docs/_meta/catalog.json")


def _load_toml(path: Path) -> dict[str, Any]:
    return tomllib.loads(path.read_text("utf-8"))


def generate_catalog(
    root: Path,
    *,
    registry_path: Path | None = None,
    collections_path: Path | None = None,
    output_path: Path | None = None,
) -> Path:
    """Build ``catalog.json`` from registry + collections and write it.

    Returns the path to the generated file.
    """
    reg_file = root / (registry_path or _DEFAULT_REGISTRY)
    col_file = root / (collections_path or _DEFAULT_COLLECTIONS)
    out_file = root / (output_path or _DEFAULT_OUTPUT)

    registry = _load_toml(reg_file)
    collections = _load_toml(col_file) if col_file.is_file() else {}

    entries: list[dict[str, Any]] = []
    for entry in registry.get("entries", []):
        path = entry.get("path", "")
        zone = entry.get("zone", "unknown")
        full = root / path
        exists = full.is_file()
        entries.append({
            "path": path,
            "zone": zone,
            "exists": exists,
            "size_bytes": full.stat().st_size if exists else 0,
        })

    catalog = {
        "generated": True,
        "entry_count": len(entries),
        "collections": collections.get("collection", []),
        "entries": entries,
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return out_file

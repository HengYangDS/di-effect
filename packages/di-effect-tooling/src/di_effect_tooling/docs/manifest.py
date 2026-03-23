"""Generate ``agent_manifest.json`` from stable_paths.toml + registry.toml.

The agent manifest is the machine-readable entry-point contract that tells
AI agents:

- Which paths are guaranteed stable (safe to hardcode)
- Authority reading order
- Machine-doc locations (YAML/TOML/JSON that agents consume directly)
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

__all__ = ["generate_agent_manifest"]

_DEFAULT_STABLE_PATHS = Path("docs/_meta/stable_paths.toml")
_DEFAULT_REGISTRY = Path("docs/_meta/registry.toml")
_DEFAULT_OUTPUT = Path("docs/_meta/agent_manifest.json")

_MACHINE_DOC_SUFFIXES = {".yaml", ".yml", ".toml", ".json"}


def generate_agent_manifest(
    root: Path,
    *,
    stable_paths_file: Path | None = None,
    registry_file: Path | None = None,
    output_path: Path | None = None,
) -> Path:
    """Build ``agent_manifest.json`` and write it.

    Returns the path to the generated file.
    """
    sp_file = root / (stable_paths_file or _DEFAULT_STABLE_PATHS)
    reg_file = root / (registry_file or _DEFAULT_REGISTRY)
    out_file = root / (output_path or _DEFAULT_OUTPUT)

    stable = tomllib.loads(sp_file.read_text("utf-8")) if sp_file.is_file() else {}
    registry = tomllib.loads(reg_file.read_text("utf-8")) if reg_file.is_file() else {}

    stable_entries: list[dict[str, Any]] = []
    for sp in stable.get("stable_path", []):
        p = sp.get("path", "")
        stable_entries.append({
            "path": p,
            "reason": sp.get("reason", ""),
            "consumers": sp.get("consumers", []),
            "exists": (root / p).is_file(),
        })

    machine_docs: list[dict[str, str]] = []
    for entry in registry.get("entries", []):
        p = entry.get("path", "")
        suffix = Path(p).suffix
        if suffix in _MACHINE_DOC_SUFFIXES and (root / p).is_file():
            machine_docs.append({"path": p, "zone": entry.get("zone", "unknown")})

    manifest: dict[str, Any] = {
        "generated": True,
        "stable_paths": stable_entries,
        "stable_path_count": len(stable_entries),
        "machine_docs": machine_docs,
        "machine_doc_count": len(machine_docs),
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return out_file

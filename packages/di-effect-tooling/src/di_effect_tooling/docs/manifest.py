"""Generate ``agent_manifest.json`` from stable_paths.toml + registry.toml.

The agent manifest is the machine-readable entry-point contract that tells
AI agents:

- Which paths are guaranteed stable (safe to hardcode)
- Authority reading order
- Machine-doc locations (YAML/TOML/JSON that agents consume directly)
"""

import json
import tomllib
from pathlib import Path
from typing import Any, Dict, List, Optional

__all__ = ["generate_agent_manifest"]

_DEFAULT_STABLE_PATHS = Path("docs/_meta/stable_paths.toml")
_DEFAULT_REGISTRY = Path("docs/_meta/registry.toml")
_DEFAULT_OUTPUT = Path("docs/_meta/agent_manifest.json")

_MACHINE_DOC_SUFFIXES = {".yaml", ".yml", ".toml", ".json"}


def generate_agent_manifest(
    root: Path,
    *,
    stable_paths_file: Optional[Path] = None,
    registry_file: Optional[Path] = None,
    output_path: Optional[Path] = None,
) -> Path:
    """Build ``agent_manifest.json`` and write it.

    Returns the path to the generated file.
    """
    sp_file = root / (stable_paths_file or _DEFAULT_STABLE_PATHS)
    reg_file = root / (registry_file or _DEFAULT_REGISTRY)
    out_file = root / (output_path or _DEFAULT_OUTPUT)

    stable = tomllib.loads(sp_file.read_text("utf-8")) if sp_file.is_file() else {}
    registry = tomllib.loads(reg_file.read_text("utf-8")) if reg_file.is_file() else {}

    # Registry paths are relative to the directory containing the registry
    # (e.g. docs/_meta/registry.toml → paths relative to docs/).
    docs_root = reg_file.parent.parent

    stable_entries: List[Dict[str, Any]] = []
    for sp in stable.get("stable_path", []):
        p = sp.get("path", "")
        stable_entries.append({
            "path": p,
            "reason": sp.get("reason", ""),
            "consumers": sp.get("consumers", []),
            "exists": (root / p).is_file() or (root / p).is_dir(),
        })

    machine_docs: List[Dict[str, str]] = []
    raw_docs = registry.get("documents")
    if not isinstance(raw_docs, list):
        raw_docs = registry.get("entries", [])
    for entry in raw_docs:
        if not isinstance(entry, dict):
            continue
        p = entry.get("path", "")
        suffix = Path(p).suffix
        # Try docs-relative first, then repo-relative as fallback
        full = docs_root / p
        if not full.is_file():
            full = root / p
        if suffix in _MACHINE_DOC_SUFFIXES and full.is_file():
            machine_docs.append({"path": p, "zone": entry.get("zone", entry.get("domain", "unknown"))})

    manifest: Dict[str, Any] = {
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

"""Generate DocOS agent manifests.

Responsibility: Convert tracked DocOS metadata into ``agent_manifest.json``.
Usage: Import ``generate_agent_manifest`` from DocOS tooling or artifact builders.
Boundary: Reads repo metadata and writes generated JSON; no network or subprocess access.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Exports
# ============================================================================

__all__ = ['generate_agent_manifest']

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_STABLE_PATHS = Path('docs/_meta/stable_paths.toml')
_DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
_DEFAULT_OUTPUT = Path('docs/_meta/agent_manifest.json')

_MACHINE_DOC_SUFFIXES = {'.yaml', '.yml', '.toml', '.json'}
_STABLE_PATHS_V2 = 2

# ============================================================================
# Public API
# ============================================================================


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
    sp_file, reg_file, out_file = _resolve_manifest_paths(
        root,
        stable_paths_file=stable_paths_file,
        registry_file=registry_file,
        output_path=output_path,
    )
    stable = _load_optional_toml(sp_file)
    registry = _load_optional_toml(reg_file)
    stable_version = _stable_version(stable)

    # Registry paths are relative to the directory containing the registry
    # (e.g. docs/_meta/registry.toml -> paths relative to docs/).
    docs_root = reg_file.parent.parent

    stable_entries = _build_stable_entries(root, stable, stable_version=stable_version)
    machine_docs = _build_machine_docs(root, docs_root, registry)

    manifest: Dict[str, Any] = {
        'generated': True,
        'stable_paths': stable_entries,
        'stable_path_count': len(stable_entries),
        'machine_docs': machine_docs,
        'machine_doc_count': len(machine_docs),
    }

    write_text(
        out_file,
        json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )
    return out_file


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_manifest_paths(
    root: Path,
    *,
    stable_paths_file: Optional[Path],
    registry_file: Optional[Path],
    output_path: Optional[Path],
) -> Tuple[Path, Path, Path]:
    """Resolve manifest input and output paths."""
    return (
        root / (stable_paths_file or _DEFAULT_STABLE_PATHS),
        root / (registry_file or _DEFAULT_REGISTRY),
        root / (output_path or _DEFAULT_OUTPUT),
    )


def _load_optional_toml(path: Path) -> Dict[str, Any]:
    """Load a TOML file when present, otherwise return an empty mapping."""
    if not path.is_file():
        return {}
    payload = tomllib.loads(path.read_text('utf-8'))
    return payload if isinstance(payload, dict) else {}


def _stable_version(stable: Dict[str, Any]) -> int:
    """Return the stable-path schema version."""
    stable_meta = stable.get('metadata', {}) if isinstance(stable, dict) else {}
    return int(stable_meta.get('version', 1) or 1)


def _build_stable_entries(
    root: Path,
    stable: Dict[str, Any],
    *,
    stable_version: int,
) -> List[Dict[str, Any]]:
    """Build normalized stable-path manifest entries."""
    stable_entries: List[Dict[str, Any]] = []
    for sp in stable.get('stable_path', []):
        p = sp.get('path', '')
        entry: Dict[str, Any] = {
            'path': p,
            'reason': sp.get('reason', ''),
            'consumers': sp.get('consumers', []),
            'exists': (root / p).is_file() or (root / p).is_dir(),
        }
        if stable_version >= _STABLE_PATHS_V2:
            for key in ('audience', 'freeze_level', 'description'):
                if key in sp:
                    entry[key] = sp[key]
        stable_entries.append(entry)
    return stable_entries


def _registry_entries(registry: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Return normalized registry entries."""
    candidate_docs = registry.get('documents')
    if not isinstance(candidate_docs, list):
        candidate_docs = registry.get('entries', [])
    if not isinstance(candidate_docs, list):
        return []
    return [entry for entry in candidate_docs if isinstance(entry, dict)]


def _resolve_machine_doc_file(root: Path, docs_root: Path, doc_path: str) -> Path:
    """Resolve a registry path to an on-disk file."""
    docs_relative = docs_root / doc_path
    if docs_relative.is_file():
        return docs_relative
    return root / doc_path


def _build_machine_docs(
    root: Path,
    docs_root: Path,
    registry: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Build machine-document manifest entries."""
    machine_docs: List[Dict[str, Any]] = []
    for entry in _registry_entries(registry):
        p = entry.get('path', '')
        full = _resolve_machine_doc_file(root, docs_root, p)
        if Path(p).suffix not in _MACHINE_DOC_SUFFIXES or not full.is_file():
            continue
        md_entry: Dict[str, Any] = {
            'path': p,
            'zone': entry.get('zone', entry.get('domain', 'unknown')),
        }
        for v2_key in ('knowledge_class', 'authority', 'render', 'type'):
            if v2_key in entry:
                md_entry[v2_key] = entry[v2_key]
        machine_docs.append(md_entry)
    return machine_docs

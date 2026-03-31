"""Generate DocOS agent manifests.

Responsibility: Convert tracked DocOS metadata into ``agent_manifest.json``.
Usage: Import ``generate_agent_manifest`` from DocOS tooling or artifact builders.
Boundary: Reads repo metadata and writes generated JSON; no network or subprocess access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.docs.json_render import render_repo_json

# ============================================================================
# Exports
# ============================================================================

__all__ = ['build_agent_manifest_payload', 'generate_agent_manifest', 'render_agent_manifest']

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_STABLE_PATHS = Path('docs/_meta/stable_paths.toml')
_DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
_DEFAULT_OUTPUT = Path('docs/_meta/agent_manifest.json')

_MACHINE_DOC_SUFFIXES = {'.yaml', '.yml', '.toml', '.json'}

# ============================================================================
# Public API
# ============================================================================


def build_agent_manifest_payload(
    root: Path,
    *,
    stable_paths_file: Optional[Path] = None,
    registry_file: Optional[Path] = None,
) -> Dict[str, Any]:
    """Build one in-memory ``agent_manifest.json`` payload.

    Returns:
        Dict[str, Any]: Manifest payload ready for rendering.
    """
    sp_file, reg_file, _out_file = _resolve_manifest_paths(
        root,
        stable_paths_file=stable_paths_file,
        registry_file=registry_file,
        output_path=None,
    )
    stable = _load_optional_toml(sp_file)
    registry = _load_optional_toml(reg_file)

    # Registry paths are relative to the directory containing the registry
    # (e.g. docs/_meta/registry.toml -> paths relative to docs/).
    docs_root = reg_file.parent.parent

    stable_entries = _build_stable_entries(root, stable)
    machine_docs = _build_machine_docs(root, docs_root, registry)

    return {
        'generated': True,
        'stable_paths': stable_entries,
        'stable_path_count': len(stable_entries),
        'machine_docs': machine_docs,
        'machine_doc_count': len(machine_docs),
    }


def render_agent_manifest(
    root: Path,
    *,
    stable_paths_file: Optional[Path] = None,
    registry_file: Optional[Path] = None,
) -> str:
    """Render ``agent_manifest.json`` as normalized JSON text."""
    manifest = build_agent_manifest_payload(
        root,
        stable_paths_file=stable_paths_file,
        registry_file=registry_file,
    )
    return render_repo_json(manifest)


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
    _sp_file, _reg_file, out_file = _resolve_manifest_paths(
        root,
        stable_paths_file=stable_paths_file,
        registry_file=registry_file,
        output_path=output_path,
    )

    write_text(
        out_file,
        render_agent_manifest(
            root,
            stable_paths_file=stable_paths_file,
            registry_file=registry_file,
        ),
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


def _build_stable_entries(
    root: Path,
    stable: Dict[str, Any],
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
        for field in ('knowledge_class', 'authority', 'render', 'type'):
            if field in entry:
                md_entry[field] = entry[field]
        machine_docs.append(md_entry)
    return machine_docs

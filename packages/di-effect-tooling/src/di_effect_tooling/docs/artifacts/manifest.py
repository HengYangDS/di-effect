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

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_tooling.docs.docos.control_plane import iter_registry_documents
from di_effect_tooling.docs.docos.registry.documents import resolve_registry_document_path
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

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
    """Build one in-memory ``agent_manifest.json`` payload."""
    sp_file, reg_file, _out_file = _resolve_manifest_paths(
        root,
        stable_paths_file=stable_paths_file,
        registry_file=registry_file,
        output_path=None,
    )
    stable = load_optional_toml_mapping(sp_file)
    registry = load_optional_toml_mapping(reg_file)

    stable_entries = _build_stable_entries(root, stable)
    machine_docs = _build_machine_docs(root, reg_file, registry)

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
    return dump_json_document(manifest, indent=2, ensure_ascii=True) + '\n'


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

    write_text_path(
        out_file,
        render_agent_manifest(
            root,
            stable_paths_file=stable_paths_file,
            registry_file=registry_file,
        ),
        encoding='utf-8',
        newline='\n',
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
    return (
        root / (stable_paths_file or _DEFAULT_STABLE_PATHS),
        root / (registry_file or _DEFAULT_REGISTRY),
        root / (output_path or _DEFAULT_OUTPUT),
    )


def _build_stable_entries(
    root: Path,
    stable: Dict[str, Any],
) -> List[Dict[str, Any]]:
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


def _build_machine_docs(
    root: Path,
    registry_path: Path,
    registry: Dict[str, Any],
) -> List[Dict[str, Any]]:
    machine_docs: List[Dict[str, Any]] = []
    for entry in iter_registry_documents(registry):
        p = entry.get('path', '')
        full = resolve_registry_document_path(root, registry_path, p)
        if not full.is_file():
            repo_relative = root / str(p).strip()
            if repo_relative.is_file():
                full = repo_relative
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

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

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_tooling.docs.docos.control_plane import iter_registry_documents
from di_effect_tooling.docs.docos.registry.documents import resolve_registry_document_path
from di_effect_tooling.docs.docos.registry.models import REGISTRY_DOCUMENT_ARTIFACT_KEYS
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_STABLE_PATHS = Path('docs/_meta/stable_paths.toml')
_DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
_DEFAULT_OUTPUT = Path('docs/_meta/agent_manifest.json')
_MACHINE_DOC_SUFFIXES = {'.yaml', '.yml', '.toml', '.json'}
_SIDECAR_SUFFIX = '.meta.toml'
_DISCOVERED_MACHINE_DOC_GLOBS = (
    'skills/*/agents/interface.yaml',
    'skills/*/agents/interface.yaml.meta.toml',
    '.config/tooling/repo/**/*.toml',
    '.config/tooling/mcp/*.toml',
    'openspec/specs/*/capability.toml',
    'docs/_meta/*.toml',
)
_SIDECAR_KEYS = (
    'owner',
    'description',
    'doc_type',
    'schema_ref',
    'last_validated',
    'family',
)

# ============================================================================
# Public API
# ============================================================================


def build_agent_manifest_payload(
    root: Path,
    *,
    stable_paths_file: Path | None = None,
    registry_file: Path | None = None,
) -> dict[str, Any]:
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
    stable_paths_file: Path | None = None,
    registry_file: Path | None = None,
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
    stable_paths_file: Path | None = None,
    registry_file: Path | None = None,
    output_path: Path | None = None,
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
    stable_paths_file: Path | None,
    registry_file: Path | None,
    output_path: Path | None,
) -> tuple[Path, Path, Path]:
    return (
        root / (stable_paths_file or _DEFAULT_STABLE_PATHS),
        root / (registry_file or _DEFAULT_REGISTRY),
        root / (output_path or _DEFAULT_OUTPUT),
    )


def _build_stable_entries(
    root: Path,
    stable: dict[str, Any],
) -> list[dict[str, Any]]:
    stable_entries: list[dict[str, Any]] = []
    for sp in stable.get('stable_path', []):
        p = sp.get('path', '')
        entry: dict[str, Any] = {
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
    registry: dict[str, Any],
) -> list[dict[str, Any]]:
    machine_docs_by_path: dict[str, dict[str, Any]] = {}
    for entry in iter_registry_documents(registry):
        p = entry.get('path', '')
        full = resolve_registry_document_path(root, registry_path, p)
        if not full.is_file():
            repo_relative = root / str(p).strip()
            if repo_relative.is_file():
                full = repo_relative
        if Path(p).suffix not in _MACHINE_DOC_SUFFIXES or not full.is_file():
            continue
        md_entry: dict[str, Any] = {
            'path': p,
            'zone': entry.get('zone', entry.get('domain', 'unknown')),
            'exists': True,
            'source': 'registry',
        }
        for field in REGISTRY_DOCUMENT_ARTIFACT_KEYS:
            if field in entry:
                md_entry[field] = entry[field]
        _merge_sidecar_metadata(root, md_entry, _machine_doc_sidecar(full))
        _ensure_machine_doc_contract_fields(md_entry)
        machine_docs_by_path[str(p)] = md_entry

    for full in _iter_discovered_machine_doc_paths(root):
        rel_path = full.relative_to(root).as_posix()
        existing_entry = machine_docs_by_path.get(rel_path)
        if existing_entry is None:
            md_entry = {
                'path': rel_path,
                'zone': _machine_doc_zone(rel_path),
                'exists': full.is_file(),
                'source': 'discovered',
            }
            machine_docs_by_path[rel_path] = md_entry
        else:
            md_entry = existing_entry
            md_entry['exists'] = md_entry.get('exists', False) or full.is_file()
            md_entry['source'] = _merge_source(str(md_entry.get('source', '')), 'discovered')
        sidecar = full if _is_sidecar(full) else _machine_doc_sidecar(full)
        _merge_sidecar_metadata(root, md_entry, sidecar)
        _ensure_machine_doc_contract_fields(md_entry)

    return [machine_docs_by_path[path] for path in sorted(machine_docs_by_path)]


def _iter_discovered_machine_doc_paths(root: Path) -> list[Path]:
    paths: dict[str, Path] = {}
    for pattern in _DISCOVERED_MACHINE_DOC_GLOBS:
        for path in root.glob(pattern):
            if path.is_file():
                paths[path.relative_to(root).as_posix()] = path
    return [paths[key] for key in sorted(paths)]


def _machine_doc_sidecar(path: Path) -> Path:
    return path.with_suffix(path.suffix + _SIDECAR_SUFFIX)


def _is_sidecar(path: Path) -> bool:
    return path.name.endswith(_SIDECAR_SUFFIX)


def _merge_sidecar_metadata(root: Path, row: dict[str, Any], sidecar: Path) -> None:
    if not sidecar.is_file():
        return
    row['meta_path'] = sidecar.relative_to(root).as_posix()
    metadata = load_optional_toml_mapping(sidecar)
    for key in _SIDECAR_KEYS:
        value = metadata.get(key)
        if value not in (None, ''):
            row[key] = value


def _ensure_machine_doc_contract_fields(row: dict[str, Any]) -> None:
    if not row.get('doc_type') and row.get('type'):
        row['doc_type'] = row['type']
    row.setdefault('doc_type', '')
    row.setdefault('schema_ref', '')


def _machine_doc_zone(path: str) -> str:
    if path.startswith('docs/_meta/'):
        return 'DOCOS'
    if path.startswith('openspec/'):
        return 'OPENSPEC'
    if path.startswith('skills/'):
        return 'SKILLS'
    if path.startswith('.config/'):
        return 'CONFIG'
    return Path(path).parts[0] if Path(path).parts else 'unknown'


def _merge_source(left: str, right: str) -> str:
    values = [item for item in left.split('+') if item]
    if right not in values:
        values.append(right)
    return '+'.join(values)

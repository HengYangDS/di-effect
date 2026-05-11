"""Registry validation governance helpers.

Responsibility: parse registry sources, validate entry semantics, and check coverage on disk.
Usage: import from registry validation checks and tests.
Boundary: doc-registry parsing and validation only; no CLI/report emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.docs.docos.control_plane import iter_registry_documents
from di_effect_tooling.docs.runtime.paths import is_translation_backup
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.docs.governance.policy import DOC_REGISTRY_ALLOWED_STATUS
from di_effect_tooling.repo.docs.governance.policy import DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS
from di_effect_tooling.repo.docs.governance.policy import DOC_REGISTRY_DEFAULT_DOMAIN_MAP
from di_effect_tooling.repo.docs.governance.policy import DOC_REGISTRY_DEFAULT_REGISTRY
from di_effect_tooling.repo.docs.governance.policy import DOC_REGISTRY_DEFAULT_ROOT
from di_effect_tooling.repo.docs.governance.policy import DOC_REGISTRY_DOC_ID_RE
from di_effect_tooling.repo.docs.governance.policy import DOC_REGISTRY_DOMAIN_MAP_COLS
from di_effect_tooling.repo.docs.governance.policy import DOC_REGISTRY_REGISTRY_COLS
from di_effect_tooling.repo.paths.docs_scope import resolve_docs_root
from di_effect_tooling.repo.runtime.paths.root import repo_root as repo_root_source
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ROOT = DOC_REGISTRY_DEFAULT_ROOT
DEFAULT_REGISTRY = DOC_REGISTRY_DEFAULT_REGISTRY
_ALLOWED_STATUS = set(DOC_REGISTRY_ALLOWED_STATUS)
_ALLOWED_STATUS_LOWER = {value.lower() for value in _ALLOWED_STATUS}
_COVERAGE_EXCLUDE_DIRS = set(DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS)
_ROOT_DOMAIN = 'ROOT'

# ============================================================================
# Exceptions
# ============================================================================


class RegistryValidationUsageError(ValueError):
    """Raised when registry validation inputs are invalid."""


# ============================================================================
# Public API
# ============================================================================


@frozen
class RegistryEntry:
    """Registry entry record."""

    doc_id: str
    path: str
    role: str
    status: str
    notes: str


def validate_registry(
    root_value: object = DEFAULT_ROOT,
    registry_value: object = DEFAULT_REGISTRY,
    *,
    paths: Optional[Sequence[Path]] = None,
    repo: Optional[Path] = None,
) -> List[str]:
    """Validate registry semantics and filesystem coverage."""
    resolved_repo = repo or repo_root_source()
    root = resolve_docs_root(str(root_value), repo_root=resolved_repo)
    registry = resolve_docs_root(str(registry_value), repo_root=resolved_repo)

    if not root.exists():
        message = f'root not found: {root}'
        raise RegistryValidationUsageError(message)
    if not registry.exists():
        message = f'registry not found: {registry}'
        raise RegistryValidationUsageError(message)

    entries, domain_map = _load_registry_state(registry)
    if not entries:
        return ['Registry contains no entries.']

    scoped_entries = scoped_registry_entries(entries, root, paths=paths, repo=resolved_repo)
    errors = _validate_registry_entries(scoped_entries, domain_map)
    errors.extend(
        _validate_registry_coverage(
            scoped_entries,
            root,
            paths=paths,
            repo=resolved_repo,
        )
    )
    return errors


def scoped_registry_entries(
    entries: Sequence[RegistryEntry],
    root: Path,
    *,
    paths: Optional[Sequence[Path]],
    repo: Path,
) -> List[RegistryEntry]:
    """Return registry entries limited to the requested doc path scope."""
    if not paths:
        return list(entries)
    scoped_docs = resolve_doc_paths(root, paths=paths, repo_root=repo)
    if not scoped_docs:
        return []
    scoped_rel_paths = {path.relative_to(root).as_posix() for path in scoped_docs}
    return [entry for entry in entries if entry.path in scoped_rel_paths]


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_md_files(
    root: Path,
    exclude_dirs: Set[str],
    *,
    paths: Optional[Sequence[Path]],
    repo: Path,
) -> Iterable[Path]:
    candidates = resolve_doc_paths(root, paths=paths, repo_root=repo)
    for path in candidates:
        if exclude_dirs and any(part in exclude_dirs for part in path.parts):
            continue
        if is_translation_backup(path):
            continue
        yield path


def _load_registry_state(path: Path) -> Tuple[List[RegistryEntry], List[Tuple[str, str]]]:
    if path.suffix.lower() == '.toml':
        return _parse_registry_toml(path)
    return _parse_registry_markdown(path), _parse_domain_map_markdown(path)


def _parse_domain_map_markdown(registry_path: Path) -> List[Tuple[str, str]]:
    lines = read_lines(registry_path, encoding='utf-8')
    header_index = _domain_map_header_index(lines)
    if header_index is None:
        return list(DOC_REGISTRY_DEFAULT_DOMAIN_MAP)

    entries: List[Tuple[str, str]] = []
    for line in lines[header_index + 1 :]:
        if not line.startswith('|'):
            break
        parts = [part.strip() for part in line.strip().strip('|').split('|')]
        if len(parts) < DOC_REGISTRY_DOMAIN_MAP_COLS:
            continue
        if parts[0] in {'Code', '---'} or parts[0].startswith('---'):
            continue
        code, prefix = parts[0], parts[1]
        if prefix.lower() in {'(root)', 'root'}:
            prefix = ''
        entries.append((prefix, code))
    return entries


def _domain_map_header_index(lines: Sequence[str]) -> Optional[int]:
    for index, line in enumerate(lines):
        if line.strip() == '| Code | Path Prefix | Example |':
            return index
    return None


def _parse_registry_toml(path: Path) -> Tuple[List[RegistryEntry], List[Tuple[str, str]]]:
    payload = mapping_or_empty(load_optional_toml_mapping(path))
    entries: List[RegistryEntry] = []
    for item in iter_registry_documents(payload):
        item_payload = mapping_or_empty(item)
        rel_path = str(item_payload.get('path', '')).strip().replace('\\', '/')
        if not rel_path:
            continue
        entries.append(
            RegistryEntry(
                doc_id=str(item_payload.get('doc_id', '')).strip(),
                path=rel_path,
                role=str(item_payload.get('type', '')).strip(),
                status=str(item_payload.get('status', '')).strip(),
                notes=str(item_payload.get('notes', '')).strip(),
            )
        )
    return entries, _parse_domain_map_toml(payload)


def _parse_registry_markdown(path: Path) -> List[RegistryEntry]:
    entries: List[RegistryEntry] = []
    for line in read_lines(path, encoding='utf-8'):
        if not line.startswith('|'):
            continue
        parts = [part.strip() for part in line.strip().strip('|').split('|')]
        if len(parts) < DOC_REGISTRY_REGISTRY_COLS:
            continue
        if parts[0] in {'Doc ID', '---'} or parts[0].startswith('---'):
            continue
        doc_id, rel_path, role, status, notes = parts[:5]
        if not doc_id or not rel_path:
            continue
        entries.append(
            RegistryEntry(
                doc_id=doc_id,
                path=rel_path,
                role=role,
                status=status,
                notes=notes,
            )
        )
    return entries


def _parse_domain_map_toml(payload: Dict[str, object]) -> List[Tuple[str, str]]:
    entries: List[Tuple[str, str]] = []
    for item in mapping_sequence(payload.get('domains')):
        code = str(item.get('code', '')).strip()
        if not code:
            continue
        for prefix in string_sequence(item.get('prefixes')):
            entries.append((str(prefix or '').strip().replace('\\', '/'), code))
    return entries or list(DOC_REGISTRY_DEFAULT_DOMAIN_MAP)


def _domain_from_path(rel_path: str, domain_map: Sequence[Tuple[str, str]]) -> str:
    if '/' not in rel_path:
        return _ROOT_DOMAIN
    ordered = sorted(domain_map, key=lambda item: len(item[0]), reverse=True)
    for prefix, code in ordered:
        if prefix and rel_path.startswith(prefix):
            return code
    return _ROOT_DOMAIN


def _validate_registry_entries(
    entries: Sequence[RegistryEntry],
    domain_map: Sequence[Tuple[str, str]],
) -> List[str]:
    errors: List[str] = []
    seen_ids: Dict[str, str] = {}
    seen_paths: Dict[str, str] = {}
    for entry in entries:
        if not DOC_REGISTRY_DOC_ID_RE.match(entry.doc_id):
            errors.append(f'Invalid Doc ID format: {entry.doc_id}')
        domain = entry.doc_id.split('-')[1] if '-' in entry.doc_id else ''
        expected_domain = _domain_from_path(entry.path, domain_map)
        if domain != expected_domain:
            errors.append(
                f'Doc ID domain mismatch: {entry.doc_id} -> {entry.path} (expected {expected_domain})'
            )
        if entry.status.lower() not in _ALLOWED_STATUS_LOWER:
            errors.append(
                'Invalid status for {}: {} (allowed: {})'.format(
                    entry.doc_id,
                    entry.status,
                    ', '.join(sorted(_ALLOWED_STATUS)),
                )
            )
        if entry.doc_id in seen_ids:
            errors.append(
                f'Duplicate Doc ID: {entry.doc_id} ({seen_ids[entry.doc_id]} and {entry.path})'
            )
        if entry.path in seen_paths:
            errors.append(
                f'Duplicate path: {entry.path} ({seen_paths[entry.path]} and {entry.doc_id})'
            )
        seen_ids[entry.doc_id] = entry.path
        seen_paths[entry.path] = entry.doc_id
    return errors


def _validate_registry_coverage(
    entries: Sequence[RegistryEntry],
    root: Path,
    *,
    paths: Optional[Sequence[Path]],
    repo: Path,
) -> List[str]:
    errors: List[str] = []
    registry_paths = {entry.path for entry in entries}
    for path in _iter_md_files(
        root,
        exclude_dirs=_COVERAGE_EXCLUDE_DIRS,
        paths=paths,
        repo=repo,
    ):
        rel_path = path.relative_to(root).as_posix()
        if rel_path not in registry_paths:
            errors.append(f'Missing registry entry for: {rel_path}')
    for entry in entries:
        entry_path = root / entry.path
        if not entry_path.exists():
            errors.append(f'Registry path missing on disk: {entry.path}')
    return errors

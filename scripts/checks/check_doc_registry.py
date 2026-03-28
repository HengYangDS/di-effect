#!/usr/bin/env python
"""Validate REGISTRY coverage and consistency.

Exit codes:
  0: registry is valid
  1: registry errors found
  2: usage error
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import iter_registry_documents
from di_effect_tooling.docs.control_plane import load_toml_payload
from di_effect_tooling.docs.paths import is_translation_backup
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.docs.paths import resolve_docs_root
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.doc_registry_policy import DOC_REGISTRY_ALLOWED_STATUS
from di_effect_tooling.repo.doc_registry_policy import DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS
from di_effect_tooling.repo.doc_registry_policy import DOC_REGISTRY_DEFAULT_DOMAIN_MAP
from di_effect_tooling.repo.doc_registry_policy import DOC_REGISTRY_DEFAULT_REGISTRY
from di_effect_tooling.repo.doc_registry_policy import DOC_REGISTRY_DEFAULT_ROOT
from di_effect_tooling.repo.doc_registry_policy import DOC_REGISTRY_DOC_ID_RE
from di_effect_tooling.repo.doc_registry_policy import DOC_REGISTRY_DOMAIN_MAP_COLS
from di_effect_tooling.repo.doc_registry_policy import DOC_REGISTRY_REGISTRY_COLS
from di_effect_tooling.repo.pythonpath import apply_sys_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


DOC_ID_RE = DOC_REGISTRY_DOC_ID_RE
ALLOWED_STATUS = set(DOC_REGISTRY_ALLOWED_STATUS)
ALLOWED_STATUS_LOWER = {value.lower() for value in ALLOWED_STATUS}
DOMAIN_MAP_COLS = DOC_REGISTRY_DOMAIN_MAP_COLS
REGISTRY_COLS = DOC_REGISTRY_REGISTRY_COLS
COVERAGE_EXCLUDE_DIRS = set(DOC_REGISTRY_COVERAGE_EXCLUDE_DIRS)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate REGISTRY coverage.', add_completion=False)

_PATHS_ARG = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)

# Helpers


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(DOC_REGISTRY_DEFAULT_ROOT, '--root', help='Root directory to scan.'),
    registry: str = typer.Option(
        DOC_REGISTRY_DEFAULT_REGISTRY,
        '--registry',
        help='Registry file path.',
    ),
    paths: List[Path] = _PATHS_ARG,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the registry coverage and consistency check."""
    args = SimpleNamespace(root=root, registry=registry, paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _ensure_repo_pythonpath() -> None:
    """Ensure repo packages are available on sys.path."""
    apply_sys_path(repo_root(), include_root=False)


def _resolve_frozen():
    """Resolve the frozen decorator, loading repo paths if needed."""
    try:
        from di_effect_compat.attrs import frozen
    except ImportError:
        _ensure_repo_pythonpath()
        from di_effect_compat.attrs import frozen
    return frozen


_FROZEN = _resolve_frozen()


@_FROZEN
class _RegistryEntry:
    """Registry entry."""

    doc_id: str
    path: str
    role: str
    status: str
    notes: str


def _iter_md_files(
    root: Path,
    exclude_dirs: Set[str],
    *,
    paths: Optional[List[Path]],
    repo: Path,
) -> Iterable[Path]:
    """Yield markdown files under the root, honoring exclusions."""
    candidates = resolve_doc_paths(root, paths=paths, repo_root=repo)
    for path in candidates:
        if exclude_dirs and any(part in exclude_dirs for part in path.parts):
            continue
        if is_translation_backup(path):
            continue
        yield path


def _parse_domain_map(registry_path: Path) -> List[Tuple[str, str]]:
    """Parse the domain mapping table from the registry."""
    lines = read_text(registry_path, encoding='utf-8-sig').splitlines()
    header_index: Optional[int] = None
    for idx, line in enumerate(lines):
        if line.strip() == '| Code | Path Prefix | Example |':
            header_index = idx
            break
    if header_index is None:
        return list(DOC_REGISTRY_DEFAULT_DOMAIN_MAP)

    entries: List[Tuple[str, str]] = []
    for line in lines[header_index + 1 :]:
        if not line.startswith('|'):
            break
        parts = [part.strip() for part in line.strip().strip('|').split('|')]
        if len(parts) < DOMAIN_MAP_COLS:
            continue
        if parts[0] in {'Code', '---'} or parts[0].startswith('---'):
            continue
        code, prefix = parts[0], parts[1]
        if prefix.lower() in {'(root)', 'root'}:
            prefix = ''
        entries.append((prefix, code))
    return entries


def _parse_domain_map_toml(payload: dict) -> List[Tuple[str, str]]:
    """Parse domain prefixes from a registry TOML payload."""
    entries: List[Tuple[str, str]] = []
    for item in payload.get('domains', []):
        if not isinstance(item, dict):
            continue
        code = str(item.get('code', '')).strip()
        if not code:
            continue
        prefixes = item.get('prefixes', [])
        if not isinstance(prefixes, list):
            prefixes = []
        for prefix in prefixes:
            entries.append((str(prefix or '').strip().replace('\\', '/'), code))
    return entries or list(DOC_REGISTRY_DEFAULT_DOMAIN_MAP)


def _domain_from_path(rel_path: str, domain_map: List[Tuple[str, str]]) -> str:
    """Resolve the expected domain code from a relative path."""
    if '/' not in rel_path:
        return 'ROOT'
    ordered = sorted(domain_map, key=lambda item: len(item[0]), reverse=True)
    for prefix, code in ordered:
        if prefix and rel_path.startswith(prefix):
            return code
    return 'ROOT'


def _parse_registry(path: Path) -> List[_RegistryEntry]:
    """Parse registry entries from the REGISTRY table."""
    entries: List[_RegistryEntry] = []
    for line in read_text(path, encoding='utf-8-sig').splitlines():
        if not line.startswith('|'):
            continue
        parts = [part.strip() for part in line.strip().strip('|').split('|')]
        if len(parts) < REGISTRY_COLS:
            continue
        if parts[0] in {'Doc ID', '---'} or parts[0].startswith('---'):
            continue
        doc_id, rel_path, role, status, notes = parts[:5]
        if not doc_id or not rel_path:
            continue
        entries.append(
            _RegistryEntry(
                doc_id=doc_id,
                path=rel_path,
                role=role,
                status=status,
                notes=notes,
            )
        )
    return entries


def _parse_registry_toml(path: Path) -> Tuple[List[_RegistryEntry], List[Tuple[str, str]]]:
    """Parse registry entries and domain map from a registry TOML payload."""
    payload = load_toml_payload(path)
    entries: List[_RegistryEntry] = []
    for item in iter_registry_documents(payload):
        rel_path = str(item.get('path', '')).strip().replace('\\', '/')
        if not rel_path:
            continue
        entries.append(
            _RegistryEntry(
                doc_id=str(item.get('doc_id', '')).strip(),
                path=rel_path,
                role=str(item.get('type', '')).strip(),
                status=str(item.get('status', '')).strip(),
                notes=str(item.get('notes', '')).strip(),
            )
        )
    return entries, _parse_domain_map_toml(payload)


def _validate_registry(
    entries: List[_RegistryEntry], domain_map: List[Tuple[str, str]]
) -> List[str]:
    """Validate registry entries for ID, domain, and status issues."""
    errors: List[str] = []
    seen_ids: Dict[str, str] = {}
    seen_paths: Dict[str, str] = {}
    for entry in entries:
        if not DOC_ID_RE.match(entry.doc_id):
            errors.append(f'Invalid Doc ID format: {entry.doc_id}')
        domain = entry.doc_id.split('-')[1] if '-' in entry.doc_id else ''
        expected_domain = _domain_from_path(entry.path, domain_map)
        if domain != expected_domain:
            errors.append(
                f'Doc ID domain mismatch: {entry.doc_id} -> {entry.path} '
                f'(expected {expected_domain})'
            )
        if entry.status.lower() not in ALLOWED_STATUS_LOWER:
            errors.append(
                f'Invalid status for {entry.doc_id}: {entry.status} '
                f'(allowed: {", ".join(sorted(ALLOWED_STATUS))})'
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


def _validate_coverage(
    entries: List[_RegistryEntry],
    root: Path,
    *,
    paths: Optional[List[Path]],
    repo: Path,
) -> List[str]:
    """Validate registry coverage against markdown files on disk."""
    errors: List[str] = []
    registry_paths = {entry.path for entry in entries}
    for path in _iter_md_files(
        root,
        exclude_dirs=COVERAGE_EXCLUDE_DIRS,
        paths=paths,
        repo=repo,
    ):
        rel = path.relative_to(root).as_posix()
        if rel not in registry_paths:
            errors.append(f'Missing registry entry for: {rel}')
    for entry in entries:
        entry_path = root / entry.path
        if not entry_path.exists():
            errors.append(f'Registry path missing on disk: {entry.path}')
    return errors


def _scoped_registry_entries(
    entries: List[_RegistryEntry],
    root: Path,
    *,
    paths: Optional[List[Path]],
    repo: Path,
) -> List[_RegistryEntry]:
    """Return registry entries limited to the requested doc path scope.

    When callers pass explicit files or directories, changed-only workflows should validate the
    registry semantics for those targets instead of turning a scoped check into a full-registry
    historical audit.
    """
    if not paths:
        return entries
    scoped_docs = resolve_doc_paths(root, paths=paths, repo_root=repo)
    if not scoped_docs:
        return []
    scoped_rel_paths = {path.relative_to(root).as_posix() for path in scoped_docs}
    return [entry for entry in entries if entry.path in scoped_rel_paths]


def _run(args) -> int:
    """Execute the registry validation workflow."""
    repo = repo_root()
    root = resolve_docs_root(args.root)
    registry = resolve_docs_root(args.registry)
    if not root.exists():
        emit_check_error('REGISTRY validation', reason='root not found: {0}'.format(root))
        return 2
    if not registry.exists():
        emit_check_error(
            'REGISTRY validation',
            reason='registry not found: {0}'.format(registry),
        )
        return 2

    if registry.suffix.lower() == '.toml':
        entries, domain_map = _parse_registry_toml(registry)
    else:
        entries = _parse_registry(registry)
        domain_map = _parse_domain_map(registry)
    if not entries:
        emit_check_failure_report('REGISTRY validation', issues=['Registry contains no entries.'])
        return 1

    scoped_entries = _scoped_registry_entries(entries, root, paths=args.paths, repo=repo)
    errors = []
    errors.extend(_validate_registry(scoped_entries, domain_map))
    errors.extend(_validate_coverage(scoped_entries, root, paths=args.paths, repo=repo))

    if errors:
        emit_check_failure_report('REGISTRY validation', issues=errors)
        return 1

    emit_check_success('REGISTRY validation')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python
"""
Validate REGISTRY coverage and consistency.

Exit codes:
  0: registry is valid
  1: registry errors found
  2: usage error
"""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import package_src_paths
from scripts._shared._script_utils import repo_root
from scripts._shared._text_io import read_text
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


DOC_ID_RE = re.compile(r'^DOC-[A-Z]+-\d{3}$')
ALLOWED_STATUS = {'Accepted', 'Active', 'Complete', 'Draft', 'Superseded'}
DOMAIN_MAP_COLS = 3
REGISTRY_COLS = 5

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate REGISTRY coverage.', add_completion=False)

# Helpers


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option('docs/ssot', '--root', help='Root directory to scan.'),
    registry: str = typer.Option(
        'docs/ssot/REGISTRY.md',
        '--registry',
        help='Registry file path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(root=root, registry=registry)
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
    root = repo_root()
    for src_path in package_src_paths(root):
        path_value = str(src_path)
        if path_value not in sys.path:
            sys.path.insert(0, path_value)


def _resolve_frozen():
    try:
        from di_effect_compat.attrs import frozen
    except ImportError:
        _ensure_repo_pythonpath()
        from di_effect_compat.attrs import frozen
    return frozen


_FROZEN = _resolve_frozen()


@_FROZEN
class RegistryEntry:
    doc_id: str
    path: str
    role: str
    status: str
    notes: str


def _resolve_root(root_value: str) -> Path:
    candidate = Path(root_value)
    if candidate.is_absolute():
        return candidate
    repo_root = Path(__file__).resolve().parents[2]
    return (repo_root / candidate).resolve()


def _iter_md_files(root: Path, exclude_dirs: Set[str]) -> Iterable[Path]:
    for path in root.rglob('*.md'):
        if exclude_dirs and any(part in exclude_dirs for part in path.parts):
            continue
        if _is_translation_backup(path):
            continue
        yield path


def _is_translation_backup(path: Path) -> bool:
    return any(part.startswith('translation-backup') for part in path.parts)


def _parse_domain_map(registry_path: Path) -> List[Tuple[str, str]]:
    lines = read_text(registry_path, encoding='utf-8-sig').splitlines()
    header_index: Optional[int] = None
    for idx, line in enumerate(lines):
        if line.strip() == '| Code | Path Prefix | Example |':
            header_index = idx
            break
    if header_index is None:
        return [
            ('guides/data-platform/', 'DATA'),
            ('guides/', 'GUIDE'),
            ('core/', 'CORE'),
            ('adr/', 'ADR'),
            ('planning/', 'PLAN'),
            ('', 'ROOT'),
        ]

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


def _domain_from_path(rel_path: str, domain_map: List[Tuple[str, str]]) -> str:
    if '/' not in rel_path:
        return 'ROOT'
    ordered = sorted(domain_map, key=lambda item: len(item[0]), reverse=True)
    for prefix, code in ordered:
        if prefix and rel_path.startswith(prefix):
            return code
    return 'ROOT'


def _parse_registry(path: Path) -> List[RegistryEntry]:
    entries: List[RegistryEntry] = []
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
            RegistryEntry(
                doc_id=doc_id,
                path=rel_path,
                role=role,
                status=status,
                notes=notes,
            )
        )
    return entries


def _validate_registry(
    entries: List[RegistryEntry], domain_map: List[Tuple[str, str]]
) -> List[str]:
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
        if entry.status not in ALLOWED_STATUS:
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


def _validate_coverage(entries: List[RegistryEntry], root: Path) -> List[str]:
    errors: List[str] = []
    registry_paths = {entry.path for entry in entries}
    for path in _iter_md_files(root, exclude_dirs={'archives'}):
        rel = path.relative_to(root).as_posix()
        if rel not in registry_paths:
            errors.append(f'Missing registry entry for: {rel}')
    for entry in entries:
        entry_path = root / entry.path
        if not entry_path.exists():
            errors.append(f'Registry path missing on disk: {entry.path}')
    return errors


def _run(args) -> int:
    """Run."""
    root = _resolve_root(args.root)
    registry = _resolve_root(args.registry)
    if not root.exists():
        print(f'Root not found: {root}', file=sys.stderr)
        return 2
    if not registry.exists():
        print(f'Registry not found: {registry}', file=sys.stderr)
        return 2

    entries = _parse_registry(registry)
    domain_map = _parse_domain_map(registry)
    if not entries:
        print('Registry contains no entries.', file=sys.stderr)
        return 1

    errors = []
    errors.extend(_validate_registry(entries, domain_map))
    errors.extend(_validate_coverage(entries, root))

    if errors:
        print('REGISTRY validation errors:')
        for error in errors:
            print(f'- {error}')
        return 1

    print('REGISTRY validation passed.')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

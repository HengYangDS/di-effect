"""Documentation naming governance runtime.

Responsibility: validate governed-document naming conventions and policy inventories.
Usage: imported by ``di_effect_tooling.docs.checks.commands.governance`` and focused package tests.
Boundary: naming validation plus report emission only; CLI parsing stays in the family command surface.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Set

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.docs.runtime.paths import is_translation_backup
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.docs.governance.naming.defaults import DEFAULTS as DOC_NAMING_DEFAULTS
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import path_sequence

# ============================================================================
# Types and Constants
# ============================================================================

GENERAL_RE = re.compile(DOC_NAMING_DEFAULTS.general_pattern)
ORDERED_RE = re.compile(DOC_NAMING_DEFAULTS.ordered_pattern)
ADR_RE = re.compile(DOC_NAMING_DEFAULTS.adr_pattern)
RELEASE_NOTES_RE = re.compile(DOC_NAMING_DEFAULTS.release_notes_pattern)
FORBIDDEN_RE = re.compile(DOC_NAMING_DEFAULTS.forbidden_pattern)
EXEMPT = set(DOC_NAMING_DEFAULTS.exempt_files)
DOCS_CONVENTION_FILES = tuple(DOC_NAMING_DEFAULTS.docs_convention_files)
ORDERED_DIRS = set(DOC_NAMING_DEFAULTS.ordered_dirs)
EXEMPT_DIRS = set(DOC_NAMING_DEFAULTS.exempt_dirs)

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the governed-doc naming validation workflow."""
    repo = repo_root()
    root = Path(args.root)
    if not root.is_absolute():
        root = (repo / root).resolve()
    if not root.exists():
        emit_check_error('Doc naming', reason=f'root not found: {root}')
        return 2

    errors = _validate_convention_inventory(root, repo=repo)
    errors.extend(_validate_ordered_dir_inventory(root, repo=repo))
    errors.extend(_validate_exempt_dir_inventory(root, repo=repo))
    paths = path_sequence(args.paths)
    if paths:
        candidates = resolve_doc_paths(root, paths=paths, repo_root=repo)
    else:
        candidates = resolve_doc_paths(root, repo_root=repo)
    for path in candidates:
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if 'archives' in rel.parts:
            continue
        if EXEMPT_DIRS & set(rel.parts):
            continue
        if is_translation_backup(path):
            continue
        errors.extend(_validate_naming(path, root))

    return emit_issue_check(
        'Doc naming',
        root,
        collect_issues=lambda _root: errors,
        hint='rename markdown files to governed kebab-case, ordered-series, or ADR naming patterns',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _is_in_ordered_dir(path: Path) -> bool:
    return bool(ORDERED_DIRS & set(path.parts))


def _is_in_adr_dir(path: Path, root: Path) -> bool:
    try:
        rel = path.relative_to(root)
    except ValueError:
        return False
    return bool(rel.parts) and rel.parts[0] == 'adr'


def _is_release_notes_path(path: Path, root: Path) -> bool:
    try:
        rel = path.relative_to(root)
    except ValueError:
        return False
    return rel.parts[:-1] == ('operations', 'release')


def _live_convention_files(root: Path, *, repo: Path) -> set:
    names = set()
    for rel in _live_doc_rel_paths(root, repo=repo):
        names.add(rel.name)
    return names


def _live_doc_rel_paths(
    root: Path,
    *,
    repo: Path,
    include_exempt_dirs: bool = False,
) -> List[Path]:
    files = resolve_doc_paths(root, repo_root=repo)
    rel_paths: List[Path] = []
    for path in files:
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if 'archives' in rel.parts:
            continue
        if not include_exempt_dirs and EXEMPT_DIRS & set(rel.parts):
            continue
        if is_translation_backup(path):
            continue
        rel_paths.append(rel)
    return rel_paths


def _validate_convention_inventory(root: Path, *, repo: Path) -> List[str]:
    live = _live_convention_files(root, repo=repo)
    return [
        f'Configured docs convention filename not found under {root.as_posix()}: {name}'
        for name in DOCS_CONVENTION_FILES
        if name not in live
    ]


def _validate_ordered_dir_inventory(root: Path, *, repo: Path) -> List[str]:
    live_dirs: Set[str] = set()
    for rel in _live_doc_rel_paths(root, repo=repo):
        if not ORDERED_RE.match(rel.name):
            continue
        live_dirs.update(rel.parts[:-1])
    return [
        f'Configured ordered dir not found under {root.as_posix()}: {name}'
        for name in ORDERED_DIRS
        if name not in live_dirs
    ]


def _validate_exempt_dir_inventory(root: Path, *, repo: Path) -> List[str]:
    live_dirs: Set[str] = set()
    for rel in _live_doc_rel_paths(root, repo=repo, include_exempt_dirs=True):
        live_dirs.update(rel.parts[:-1])
    return [
        f'Configured exempt dir not found under {root.as_posix()}: {name}'
        for name in EXEMPT_DIRS
        if name not in live_dirs
    ]


def _validate_naming(path: Path, root: Path) -> List[str]:
    name = path.name
    rel = path.relative_to(root).as_posix()
    in_adr_dir = _is_in_adr_dir(path, root)
    is_release_notes = _is_release_notes_path(path, root) and bool(RELEASE_NOTES_RE.match(name))
    is_valid_name = bool(GENERAL_RE.match(name)) or (in_adr_dir and name == name.lower())

    if name in EXEMPT or is_release_notes or (in_adr_dir and ADR_RE.match(name)) or is_valid_name:
        return []
    if FORBIDDEN_RE.match(name):
        return [f'Forbidden old-style name: {rel}']
    if ORDERED_RE.match(name):
        if _is_in_ordered_dir(path):
            return []
        return [f'Ordered prefix (NN-) not allowed here: {rel}']
    return [f'Invalid file name (expected lowercase-kebab): {rel}']

"""Fail when package data directory naming violates policy."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import List
from typing import Optional
from typing import Set

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import git_ls_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.package_data_layout_policy import (
    PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS,
)
from di_effect_tooling.repo.package_data_layout_policy import PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES
from di_effect_tooling.repo.package_data_layout_policy import (
    PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER,
)
from di_effect_tooling.repo.package_data_layout_policy import PACKAGE_DATA_LAYOUT_PACKAGES_ROOT
from di_effect_tooling.repo.package_data_layout_policy import PACKAGE_DATA_LAYOUT_PKGDATA_DIR
from di_effect_tooling.repo.package_data_layout_policy import PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
PACKAGES_ROOT = Path(PACKAGE_DATA_LAYOUT_PACKAGES_ROOT)
PKGDATA_DIR = PACKAGE_DATA_LAYOUT_PKGDATA_DIR
DISALLOWED_STORAGE_DIRS = tuple(PACKAGE_DATA_LAYOUT_DISALLOWED_STORAGE_DIRS)
PY_MODULE_SUFFIXES = tuple(PACKAGE_DATA_LAYOUT_PY_MODULE_SUFFIXES)
PACKAGE_TYPED_MARKER = PACKAGE_DATA_LAYOUT_PACKAGE_TYPED_MARKER
IGNORED_DIR_NAMES = tuple(PACKAGE_DATA_LAYOUT_IGNORED_DIR_NAMES)
CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'

# ============================================================================
# Helpers
# ============================================================================


def _iter_package_module_roots(
    root: Path, *, package_dirs: Optional[Set[Path]] = None
) -> List[Path]:
    """Return package module roots under packages/*/src/di_effect_*."""
    roots: List[Path] = []
    packages_root = root / PACKAGES_ROOT
    if not packages_root.is_dir():
        return roots
    for package_dir in sorted(packages_root.iterdir()):
        if package_dirs is not None and package_dir not in package_dirs:
            continue
        src_dir = package_dir / 'src'
        if not src_dir.is_dir():
            continue
        for module_dir in sorted(src_dir.iterdir()):
            if module_dir.is_dir() and module_dir.name.startswith('di_effect_'):
                roots.append(module_dir)
    return roots


def _manifest_scope_requested() -> bool:
    """Return whether package-data layout should honor manifest-scoped paths."""
    return bool(str(os.environ.get(CHANGED_FILES_MANIFEST_ENV, '') or '').strip())


def _resolve_manifest_package_dirs(root: Path) -> Optional[Set[Path]]:
    """Return package directories touched by the current manifest scope."""
    if not _manifest_scope_requested():
        return None
    changed = git_changed_files(root, base=None, head=None)
    if changed is None:
        return None
    package_dirs: Set[Path] = set()
    for item in changed:
        normalized = str(item or '').strip().replace('\\', '/')
        if not normalized.startswith(PACKAGES_ROOT.as_posix() + '/'):
            continue
        parts = Path(normalized).parts
        if len(parts) < 2:
            continue
        package_dir = root / parts[0] / parts[1]
        if package_dir.is_dir():
            package_dirs.add(package_dir)
    return package_dirs


def _collect_issues(root: Path, *, module_roots: Optional[List[Path]] = None) -> List[str]:
    """Collect package data naming issues."""
    issues: List[str] = []
    selected_roots = module_roots if module_roots is not None else _iter_package_module_roots(root)
    tracked = _tracked_repo_relpaths(
        root,
        pathspecs=_tracked_pathspecs(root, selected_roots),
    )
    for module_root in selected_roots:
        issues.extend(_check_package_typed_marker_contents(module_root, root, tracked))
        issues.extend(_check_disallowed_storage_dirs(module_root, root, tracked))
        issues.extend(_check_non_pkgdata_static_files(module_root, root, tracked))
        issues.extend(_check_pkgdata_logic_files(module_root, root, tracked))
        issues.extend(_check_pkgdata_wheel_includes(module_root, root, tracked))
    return sorted(set(issues))


def _check_non_pkgdata_static_files(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
) -> List[str]:
    """Check non-code files outside pkgdata under a module root."""
    issues: List[str] = []
    for path in module_root.rglob('*'):
        if not path.is_file():
            continue
        if not _is_tracked(path, root, tracked):
            continue
        if any(part in IGNORED_DIR_NAMES for part in path.parts):
            continue
        if PKGDATA_DIR in path.parts:
            continue
        if path.suffix.lower() in PY_MODULE_SUFFIXES:
            continue
        if _is_allowed_noncode_module_file(path, module_root):
            continue
        rel = path.relative_to(root).as_posix()
        issues.append(
            'Static package payload must live under "{0}": {1}'.format(
                PKGDATA_DIR,
                rel,
            )
        )
    return issues


def _is_allowed_noncode_module_file(path: Path, module_root: Path) -> bool:
    """Return whether a non-code file is allowed outside pkgdata."""
    return path.name == PACKAGE_TYPED_MARKER and path.parent == module_root


def _check_package_typed_marker_contents(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
) -> List[str]:
    """Check py.typed marker contents under a module root."""
    path = module_root / PACKAGE_TYPED_MARKER
    if not path.is_file():
        return []
    if not _is_tracked(path, root, tracked):
        return []
    try:
        payload = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        rel = path.relative_to(root).as_posix()
        return ['Package typed marker must be UTF-8 text: {0}'.format(rel)]
    if payload.strip() in ('', 'partial'):
        return []
    rel = path.relative_to(root).as_posix()
    return ['Package typed marker must be empty or contain only "partial": {0}'.format(rel)]


def _check_disallowed_storage_dirs(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
) -> List[str]:
    """Check for non-canonical storage directory names carrying payload files."""
    issues: List[str] = []
    for name in DISALLOWED_STORAGE_DIRS:
        for directory in module_root.rglob(name):
            if not directory.is_dir():
                continue
            if _contains_static_payload(directory, root, tracked):
                rel = directory.relative_to(root).as_posix()
                issues.append(
                    'Static package payload directory must be named "{0}": {1}'.format(
                        PKGDATA_DIR,
                        rel,
                    )
                )
    return issues


def _contains_static_payload(
    directory: Path,
    root: Path,
    tracked: Optional[Set[str]],
) -> bool:
    """Return whether directory contains non-Python payload files."""
    for path in directory.rglob('*'):
        if not path.is_file():
            continue
        if not _is_tracked(path, root, tracked):
            continue
        if any(part in IGNORED_DIR_NAMES for part in path.parts):
            continue
        if path.suffix.lower() in PY_MODULE_SUFFIXES:
            continue
        return True
    return False


def _check_pkgdata_logic_files(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
) -> List[str]:
    """Check pkgdata directories for Python modules."""
    issues: List[str] = []
    for directory in module_root.rglob(PKGDATA_DIR):
        if not directory.is_dir():
            continue
        for path in directory.rglob('*'):
            if not path.is_file():
                continue
            if not _is_tracked(path, root, tracked):
                continue
            if any(part in IGNORED_DIR_NAMES for part in path.parts):
                continue
            if path.suffix.lower() not in PY_MODULE_SUFFIXES:
                continue
            rel = path.relative_to(root).as_posix()
            issues.append('Package data directory must not contain Python modules: {0}'.format(rel))
    return issues


def _check_pkgdata_wheel_includes(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
) -> List[str]:
    """Check wheel include coverage when pkgdata payload exists."""
    pkgdata_dir = module_root / PKGDATA_DIR
    if not _contains_static_payload(pkgdata_dir, root, tracked):
        return []
    package_dir = _resolve_package_dir(module_root)
    if package_dir is None:
        return ['Unable to resolve package root for module: {0}'.format(module_root.as_posix())]
    pyproject_path = package_dir / 'pyproject.toml'
    if not pyproject_path.is_file():
        return ['Missing pyproject.toml for package: {0}'.format(package_dir.relative_to(root))]
    include_entries = _wheel_include_entries(pyproject_path)
    expected = '/src/{0}'.format(module_root.name)
    if any(_include_covers_module(entry, expected) for entry in include_entries):
        return []
    return [
        'Wheel include must cover pkgdata module path: {0} missing "{1}"'.format(
            pyproject_path.relative_to(root).as_posix(),
            expected,
        )
    ]


def _resolve_package_dir(module_root: Path):
    """Resolve package directory for module root."""
    parent = module_root.parent
    if parent.name != 'src':
        return None
    return parent.parent


def _wheel_include_entries(pyproject_path: Path) -> List[str]:
    """Return wheel include entries from a pyproject."""
    try:
        payload = tomllib.loads(read_text(pyproject_path, encoding='utf-8'))
    except Exception:  # noqa: BLE001 - validation path
        return []
    table = payload
    for key in ('tool', 'hatch', 'build', 'targets', 'wheel'):
        if not isinstance(table, dict):
            return []
        table = table.get(key, {})
    if not isinstance(table, dict):
        return []
    include = table.get('include', [])
    if not isinstance(include, list):
        return []
    return [str(item) for item in include]


def _include_covers_module(entry: str, expected: str) -> bool:
    """Return whether a wheel include entry covers expected module path."""
    text = entry.strip()
    if not text:
        return False
    if text == expected:
        return True
    if text.startswith(expected + '/'):
        return True
    return bool(text.startswith(expected + '*'))


def _tracked_pathspecs(root: Path, module_roots: List[Path]) -> List[str]:
    """Return git pathspecs for selected module roots."""
    pathspecs: List[str] = []
    seen = set()
    for module_root in module_roots:
        try:
            parts = module_root.relative_to(root).parts
        except ValueError:
            continue
        if len(parts) < 2:
            continue
        token = Path(*parts[:2]).as_posix()
        if token in seen:
            continue
        seen.add(token)
        pathspecs.append(token)
    return pathspecs or [PACKAGES_ROOT.as_posix()]


def _tracked_repo_relpaths(
    root: Path, *, pathspecs: Optional[List[str]] = None
) -> Optional[Set[str]]:
    """Return tracked repo-relative paths under packages, or None on git failure."""
    if not (root / '.git').exists():
        return None
    tracked_paths = git_ls_files(root, pathspecs or [PACKAGES_ROOT.as_posix()], suffixes=None)
    if tracked_paths is None:
        return None
    return {path.relative_to(root).as_posix() for path in tracked_paths}


def _is_tracked(path: Path, root: Path, tracked: Optional[Set[str]]) -> bool:
    """Return whether path is tracked by git when tracked set is available."""
    if tracked is None:
        return True
    return path.relative_to(root).as_posix() in tracked


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    package_dirs = _resolve_manifest_package_dirs(root)
    module_roots = (
        _iter_package_module_roots(root, package_dirs=package_dirs)
        if package_dirs is not None
        else None
    )
    issues = _collect_issues(root, module_roots=module_roots)
    if issues:
        emit_check_failure_report(
            'Package data layout',
            issues=issues,
            hint=(
                'use packages/*/src/di_effect_*/pkgdata for packaged static files and '
                'keep business logic outside pkgdata'
            ),
        )
        return 1
    emit_check_success('Package data layout')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

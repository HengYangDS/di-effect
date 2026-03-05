"""Fail when package data directory naming violates policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Set

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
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

# ============================================================================
# Helpers
# ============================================================================


def _iter_package_module_roots(root: Path) -> List[Path]:
    """Return package module roots under packages/*/src/di_effect_*."""
    roots: List[Path] = []
    packages_root = root / PACKAGES_ROOT
    if not packages_root.is_dir():
        return roots
    for package_dir in sorted(packages_root.iterdir()):
        src_dir = package_dir / 'src'
        if not src_dir.is_dir():
            continue
        for module_dir in sorted(src_dir.iterdir()):
            if module_dir.is_dir() and module_dir.name.startswith('di_effect_'):
                roots.append(module_dir)
    return roots


def _collect_issues(root: Path) -> List[str]:
    """Collect package data naming issues."""
    issues: List[str] = []
    tracked = _tracked_repo_relpaths(root)
    for module_root in _iter_package_module_roots(root):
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


def _tracked_repo_relpaths(root: Path) -> Optional[Set[str]]:
    """Return tracked repo-relative paths under packages, or None on git failure."""
    if not (root / '.git').exists():
        return None
    tracked_paths = git_ls_files(root, ['packages'], suffixes=None)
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
    issues = _collect_issues(root)
    if issues:
        emit_line('Package data layout violations detected:')
        for issue in issues:
            emit_line('- {0}'.format(issue))
        emit_line(
            'Use packages/*/src/di_effect_*/pkgdata for packaged static files and keep business logic outside'
            ' pkgdata.'
        )
        return 1
    emit_line('Package data layout check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

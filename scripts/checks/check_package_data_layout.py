"""Fail when package data directory naming violates policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
PACKAGES_ROOT = Path('packages')
PKGDATA_DIR = 'pkgdata'
DISALLOWED_STORAGE_DIRS = ('resources', 'assets', 'data', 'templates', 'fixtures')
PY_MODULE_SUFFIXES = ('.py', '.pyi')
IGNORED_DIR_NAMES = ('__pycache__',)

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
    for module_root in _iter_package_module_roots(root):
        issues.extend(_check_disallowed_storage_dirs(module_root, root))
        issues.extend(_check_pkgdata_logic_files(module_root, root))
    return sorted(set(issues))


def _check_disallowed_storage_dirs(module_root: Path, root: Path) -> List[str]:
    """Check for non-canonical storage directory names carrying payload files."""
    issues: List[str] = []
    for name in DISALLOWED_STORAGE_DIRS:
        for directory in module_root.rglob(name):
            if not directory.is_dir():
                continue
            if _contains_static_payload(directory):
                rel = directory.relative_to(root).as_posix()
                issues.append(
                    'Static package payload directory must be named "{0}": {1}'.format(
                        PKGDATA_DIR,
                        rel,
                    )
                )
    return issues


def _contains_static_payload(directory: Path) -> bool:
    """Return whether directory contains non-Python payload files."""
    for path in directory.rglob('*'):
        if not path.is_file():
            continue
        if any(part in IGNORED_DIR_NAMES for part in path.parts):
            continue
        if path.suffix.lower() in PY_MODULE_SUFFIXES:
            continue
        return True
    return False


def _check_pkgdata_logic_files(module_root: Path, root: Path) -> List[str]:
    """Check pkgdata directories for Python logic files."""
    issues: List[str] = []
    for directory in module_root.rglob(PKGDATA_DIR):
        if not directory.is_dir():
            continue
        for path in directory.rglob('*'):
            if not path.is_file():
                continue
            if any(part in IGNORED_DIR_NAMES for part in path.parts):
                continue
            if path.suffix.lower() not in PY_MODULE_SUFFIXES:
                continue
            if path.name == '__init__.py':
                continue
            rel = path.relative_to(root).as_posix()
            issues.append('Package data directory must not contain logic module: {0}'.format(rel))
    return issues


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

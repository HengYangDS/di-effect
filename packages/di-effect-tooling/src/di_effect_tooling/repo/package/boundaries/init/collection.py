"""Package ``__init__`` boundary issue collection.

Responsibility: resolve governed package ``__init__`` targets and collect boundary violations.
Usage: import from package-owned CLI surfaces and focused repo policy tests.
Boundary: repository walking and git-diff target resolution only; no CLI reporting or argument parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.paths import relative_path
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.paths.packages import package_src_paths

from . import inspection as inspection_module
from .policy import load_package_init_boundaries_policy

# ============================================================================
# Public API
# ============================================================================


@frozen
class PackageInitBoundaryTargetResolution:
    """Resolved target set for one package-init boundary collection."""

    targets: Tuple[Path, ...]
    used_diff_fallback: bool


def resolve_package_init_boundary_targets(
    root: Path,
    paths: Optional[Sequence[str]] = None,
    *,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> PackageInitBoundaryTargetResolution:
    """Return resolved package ``__init__`` collection targets for one repository root."""
    scan_roots = _scan_roots(root)
    if paths:
        return PackageInitBoundaryTargetResolution(
            targets=tuple(_iter_explicit_targets(root, scan_roots, paths)),
            used_diff_fallback=False,
        )
    if not changed_only:
        return PackageInitBoundaryTargetResolution(
            targets=tuple(_iter_all_targets(root, scan_roots)),
            used_diff_fallback=False,
        )
    changed_files = git_changed_files(root, base, head)
    if changed_files is None:
        return PackageInitBoundaryTargetResolution(
            targets=tuple(_iter_all_targets(root, scan_roots)),
            used_diff_fallback=True,
        )
    return PackageInitBoundaryTargetResolution(
        targets=tuple(_iter_explicit_targets(root, scan_roots, changed_files)),
        used_diff_fallback=False,
    )


def collect_package_init_boundary_issues(
    root: Path,
    paths: Optional[Sequence[str]] = None,
    *,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> Tuple[List[str], bool]:
    """Return package-init boundary issues and whether diff fallback was used."""
    resolution = resolve_package_init_boundary_targets(
        root,
        paths,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    return (
        collect_package_init_boundary_issues_from_targets(root, resolution.targets),
        resolution.used_diff_fallback,
    )


def collect_package_init_boundary_issues_from_targets(
    root: Path,
    paths: Sequence[Path],
) -> List[str]:
    """Return package-init boundary issues for one explicit target set."""
    issues = []
    for path in paths:
        rel_path = format_path(path, root, resolve=True)
        for line_no, message in inspection_module.scan_package_init_path(path):
            issues.append(f'{rel_path}:{line_no}: {message}')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _scan_roots(root: Path) -> Tuple[Path, ...]:
    policy = load_package_init_boundaries_policy(root)
    package_roots = tuple(path.resolve() for path in package_src_paths(root))
    extra_roots = tuple((root / rel).resolve() for rel in policy.scan_roots)
    return package_roots + extra_roots


def _path_under_root(path: Path, root: Path) -> bool:
    return relative_path(path, root, resolve=True) is not None


def _path_under_any_root(path: Path, roots: Sequence[Path]) -> bool:
    return any(_path_under_root(path, root) for root in roots)


def _iter_all_targets(root: Path, src_roots: Sequence[Path]) -> List[Path]:
    targets = []
    seen = set()
    for src_root in src_roots:
        for path in sorted(src_root.rglob('__init__.py')):
            rel_path = format_path(path, root, resolve=True)
            if rel_path in seen or inspection_module.is_package_init_boundary_exempt(rel_path):
                continue
            seen.add(rel_path)
            targets.append(path.resolve())
    return targets


def _iter_explicit_targets(
    root: Path,
    src_roots: Sequence[Path],
    raw_paths: Sequence[str],
) -> List[Path]:
    targets = []
    seen = set()
    for raw_path in raw_paths:
        candidate = Path(raw_path)
        path = candidate if candidate.is_absolute() else (root / candidate)
        nested_paths = sorted(path.rglob('__init__.py')) if path.is_dir() else [path]
        for nested in nested_paths:
            if not nested.is_file() or nested.name != '__init__.py':
                continue
            if not _path_under_any_root(nested, src_roots):
                continue
            rel_path = format_path(nested, root, resolve=True)
            if rel_path in seen or inspection_module.is_package_init_boundary_exempt(rel_path):
                continue
            seen.add(rel_path)
            targets.append(nested.resolve())
    return targets

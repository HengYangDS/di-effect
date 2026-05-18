"""Package-data module payload checks.

Responsibility: validate canonical static payload placement inside package module roots.
Usage: import from the payload runtime package only.
Boundary: module-root payload scanning only; package selection and wheel include checks live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterator
from typing import List
from typing import Optional
from typing import Set

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.package.layout.policy import PackageDataLayoutPolicy

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_module_payload_issues(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
    *,
    policy: PackageDataLayoutPolicy,
) -> List[str]:
    issues = _check_typed_marker_contents(module_root, root, tracked, policy=policy)
    issues.extend(_check_forbidden_dir_names(module_root, root, tracked, policy=policy))
    issues.extend(_check_disallowed_storage_dirs(module_root, root, tracked, policy=policy))
    issues.extend(
        _check_static_files_outside_package_data_dir(
            module_root,
            root,
            tracked,
            policy=policy,
        )
    )
    issues.extend(_check_package_data_logic_files(module_root, root, tracked, policy=policy))
    return issues


def _check_forbidden_dir_names(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
    *,
    policy: PackageDataLayoutPolicy,
) -> List[str]:
    issues: List[str] = []
    forbidden_names = {token for token in policy.forbidden_dir_names if token.strip()}
    for name in sorted(forbidden_names):
        for directory in module_root.rglob(name):
            if not directory.is_dir():
                continue
            if _is_python_package_dir(directory, root, tracked):
                continue
            if not any(_iter_tracked_files(directory, root, tracked, policy=policy)):
                continue
            rel = directory.relative_to(root).as_posix()
            issues.append(f'Package module directory name is forbidden: {rel}')
    return issues


def _check_typed_marker_contents(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
    *,
    policy: PackageDataLayoutPolicy,
) -> List[str]:
    path = module_root / policy.package_typed_marker
    if not path.is_file():
        return []
    if not _is_tracked(path, root, tracked):
        return []
    try:
        payload = read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        rel = path.relative_to(root).as_posix()
        return [f'Package typed marker must be UTF-8 text: {rel}']
    if payload.strip() in ('', 'partial'):
        return []
    rel = path.relative_to(root).as_posix()
    return [f'Package typed marker must be empty or contain only "partial": {rel}']


def _check_disallowed_storage_dirs(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
    *,
    policy: PackageDataLayoutPolicy,
) -> List[str]:
    issues: List[str] = []
    for name in policy.disallowed_storage_dirs:
        for directory in module_root.rglob(name):
            if not directory.is_dir():
                continue
            if not _contains_payload_files(directory, root, tracked, policy=policy):
                continue
            rel = directory.relative_to(root).as_posix()
            issues.append(
                f'Static package payload directory must be named "{policy.pkgdata_dir}": {rel}'
            )
    return issues


def _check_static_files_outside_package_data_dir(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
    *,
    policy: PackageDataLayoutPolicy,
) -> List[str]:
    issues: List[str] = []
    for path in _iter_tracked_files(module_root, root, tracked, policy=policy):
        if policy.pkgdata_dir in path.parts:
            continue
        if _is_python_module(path, policy=policy):
            continue
        if _is_allowed_noncode_module_file(path, module_root, policy=policy):
            continue
        rel = path.relative_to(root).as_posix()
        issues.append(f'Static package payload must live under "{policy.pkgdata_dir}": {rel}')
    return issues


def _check_package_data_logic_files(
    module_root: Path,
    root: Path,
    tracked: Optional[Set[str]],
    *,
    policy: PackageDataLayoutPolicy,
) -> List[str]:
    issues: List[str] = []
    for directory in module_root.rglob(policy.pkgdata_dir):
        if not directory.is_dir():
            continue
        for path in _iter_tracked_files(directory, root, tracked, policy=policy):
            if not _is_python_module(path, policy=policy):
                continue
            rel = path.relative_to(root).as_posix()
            issues.append(f'Package data directory must not contain Python modules: {rel}')
    return issues


def _contains_payload_files(
    directory: Path,
    root: Path,
    tracked: Optional[Set[str]],
    *,
    policy: PackageDataLayoutPolicy,
) -> bool:
    if not directory.is_dir():
        return False
    return any(
        not _is_python_module(path, policy=policy)
        for path in _iter_tracked_files(directory, root, tracked, policy=policy)
    )


def _iter_tracked_files(
    directory: Path,
    root: Path,
    tracked: Optional[Set[str]],
    *,
    policy: PackageDataLayoutPolicy,
) -> Iterator[Path]:
    if not directory.is_dir():
        return
    for path in directory.rglob('*'):
        if not path.is_file():
            continue
        if not _is_tracked(path, root, tracked):
            continue
        if _path_is_ignored(path, policy=policy):
            continue
        yield path


def _is_allowed_noncode_module_file(
    path: Path,
    module_root: Path,
    *,
    policy: PackageDataLayoutPolicy,
) -> bool:
    return path.name == policy.package_typed_marker and path.parent == module_root


def _path_is_ignored(path: Path, *, policy: PackageDataLayoutPolicy) -> bool:
    return any(part in policy.ignored_dir_names for part in path.parts)


def _is_python_module(path: Path, *, policy: PackageDataLayoutPolicy) -> bool:
    return path.suffix.lower() in policy.python_module_suffixes


def _is_tracked(path: Path, root: Path, tracked: Optional[Set[str]]) -> bool:
    if tracked is None:
        return True
    return path.relative_to(root).as_posix() in tracked


def _is_python_package_dir(directory: Path, root: Path, tracked: Optional[Set[str]]) -> bool:
    init_path = directory / '__init__.py'
    return init_path.is_file() and _is_tracked(init_path, root, tracked)

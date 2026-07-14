"""Pydantic optional lock-family policy helpers.

Responsibility: Validate optional Pydantic generated lockfiles against policy.
Usage: Imported by optional dependency policy checks after TOML policy binding.
Boundary: Pydantic lock files, profile floor exceptions, and Pydantic version comparison only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from attrs import frozen

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

_LOCKED_REQUIREMENT_RE = re.compile(r'^([A-Za-z0-9_.-]+)==([^\s;]+)')
_VERSION_PART_RE = re.compile(r'\d+')
_VERSIONED_OPTIONAL_PYDANTIC_ARTIFACT_RE = re.compile(
    r'^requirements-optional-pydantic\d+\.(?:lock|txt)$'
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class PydanticProfileFloorException:
    """Bounded exception for a vendor profile that caps Pydantic below the base floor."""

    group: str
    dependency: str
    allowed_version_prefix: str
    reason: str
    expires_when: str


@frozen
class PydanticLockPolicy:
    """Optional Pydantic generated lockfile policy."""

    lock_glob: str
    base_group: str
    profile_group_prefix: str
    base_min_version: str
    forbid_versioned_groups: bool
    profile_floor_exceptions: tuple[PydanticProfileFloorException, ...]


def collect_pydantic_lock_policy_issues(
    root: Path,
    *,
    lock_policy: PydanticLockPolicy,
    policy_path: str,
) -> list[str]:
    """Return optional Pydantic lock-family boundary issues."""
    issues: list[str] = []
    root = root.resolve()
    _check_versioned_pydantic_lock_groups(
        root,
        issues,
        enabled=lock_policy.forbid_versioned_groups,
    )

    lock_paths = sorted(root.glob(lock_policy.lock_glob))
    if not lock_paths:
        return [f'{policy_path}: pydantic lock policy matched no lock files']

    locked_by_group: dict[str, dict[str, str]] = {}
    rel_path_by_group: dict[str, str] = {}
    for path in lock_paths:
        rel_path = _rel_path(root, path)
        group = _pydantic_lock_group(path)
        if group is None:
            issues.append(f'{rel_path}: optional pydantic lock filename is not group-shaped')
            continue
        locked = _locked_versions(read_text(path, encoding='utf-8'))
        locked_by_group[group] = locked
        rel_path_by_group[group] = rel_path
        pydantic_version = locked.get('pydantic')
        if group == lock_policy.base_group:
            _check_base_pydantic_lock(
                issues,
                rel_path,
                pydantic_version,
                base_min_version=lock_policy.base_min_version,
            )
            continue
        if group.startswith(lock_policy.profile_group_prefix):
            _check_profile_pydantic_lock(
                issues,
                rel_path,
                group=group,
                pydantic_version=pydantic_version,
                locked=locked,
                base_min_version=lock_policy.base_min_version,
                profile_floor_exceptions=lock_policy.profile_floor_exceptions,
            )

    _check_profile_floor_exception_bounds(
        issues,
        base_min_version=lock_policy.base_min_version,
        locked_by_group=locked_by_group,
        policy_path=policy_path,
        profile_floor_exceptions=lock_policy.profile_floor_exceptions,
        profile_group_prefix=lock_policy.profile_group_prefix,
        rel_path_by_group=rel_path_by_group,
    )
    return issues


def compare_pydantic_versions(left: str, right: str) -> int:
    """Return ordering for simple Pydantic version floors."""
    left_key = _version_key(left)
    right_key = _version_key(right)
    if left_key < right_key:
        return -1
    if left_key > right_key:
        return 1
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _check_versioned_pydantic_lock_groups(
    root: Path,
    issues: list[str],
    *,
    enabled: bool,
) -> None:
    if not enabled:
        return
    requirements_dir = root / '.config' / 'requirements'
    if not requirements_dir.is_dir():
        return
    for path in sorted(requirements_dir.iterdir()):
        if not path.is_file() or not _VERSIONED_OPTIONAL_PYDANTIC_ARTIFACT_RE.match(path.name):
            continue
        rel_path = _rel_path(root, path)
        issues.append(f'{rel_path}: versioned optional pydantic split group exists')


def _check_base_pydantic_lock(
    issues: list[str],
    rel_path: str,
    pydantic_version: str | None,
    *,
    base_min_version: str,
) -> None:
    if pydantic_version is None:
        issues.append(f'{rel_path}: base optional pydantic lock must include pydantic')
        return
    if compare_pydantic_versions(pydantic_version, base_min_version) < 0:
        issues.append(
            f'{rel_path}: base optional pydantic lock pins pydantic=={pydantic_version}; '
            f'expected at least {base_min_version}'
        )


def _check_profile_pydantic_lock(
    issues: list[str],
    rel_path: str,
    *,
    group: str,
    pydantic_version: str | None,
    locked: dict[str, str],
    base_min_version: str,
    profile_floor_exceptions: tuple[PydanticProfileFloorException, ...],
) -> None:
    if pydantic_version is None:
        issues.append(f'{rel_path}: profile optional pydantic lock must include pydantic')
        return
    if not pydantic_version.startswith('2.'):
        issues.append(
            f'{rel_path}: profile optional pydantic lock pins pydantic=={pydantic_version}; '
            'expected supported Pydantic major version 2'
        )
        return
    if compare_pydantic_versions(pydantic_version, base_min_version) >= 0:
        return
    if _profile_floor_exception_applies(
        group,
        pydantic_version,
        locked=locked,
        profile_floor_exceptions=profile_floor_exceptions,
    ):
        return
    issues.append(
        f'{rel_path}: profile optional pydantic lock pins pydantic=={pydantic_version} below '
        f'the base floor {base_min_version}; declare a '
        'bounded profile_floor_exception or update the upstream dependency profile'
    )


def _profile_floor_exception_applies(
    group: str,
    pydantic_version: str,
    *,
    locked: dict[str, str],
    profile_floor_exceptions: tuple[PydanticProfileFloorException, ...],
) -> bool:
    for exception in profile_floor_exceptions:
        if exception.group != group:
            continue
        dependency_name = _normalize_requirement_name(exception.dependency)
        if dependency_name not in locked:
            return False
        return pydantic_version.startswith(exception.allowed_version_prefix)
    return False


def _check_profile_floor_exception_bounds(
    issues: list[str],
    *,
    base_min_version: str,
    locked_by_group: dict[str, dict[str, str]],
    policy_path: str,
    profile_floor_exceptions: tuple[PydanticProfileFloorException, ...],
    profile_group_prefix: str,
    rel_path_by_group: dict[str, str],
) -> None:
    for exception in profile_floor_exceptions:
        rel_path = rel_path_by_group.get(exception.group)
        if rel_path is None:
            issues.append(
                f'{policy_path}: pydantic profile exception {exception.group!r} has no matching lock file'
            )
            continue
        if not exception.group.startswith(profile_group_prefix):
            issues.append(
                f'{policy_path}: pydantic profile exception {exception.group!r} must target a '
                f'profile lock group with prefix {profile_group_prefix!r}'
            )
            continue
        locked = locked_by_group[exception.group]
        pydantic_version = locked.get('pydantic')
        if pydantic_version is None:
            continue
        if compare_pydantic_versions(pydantic_version, base_min_version) >= 0:
            issues.append(
                f'{policy_path}: pydantic profile exception {exception.group!r} is stale; '
                f'{rel_path} pins pydantic=={pydantic_version} at or above the base floor '
                f'{base_min_version}'
            )
            continue
        if not pydantic_version.startswith(exception.allowed_version_prefix):
            issues.append(
                f'{policy_path}: pydantic profile exception {exception.group!r} allows '
                f'{exception.allowed_version_prefix!r}, but {rel_path} pins '
                f'pydantic=={pydantic_version}'
            )
        dependency_name = _normalize_requirement_name(exception.dependency)
        if dependency_name not in locked:
            issues.append(
                f'{policy_path}: pydantic profile exception {exception.group!r} depends on '
                f'{exception.dependency!r}, but {rel_path} does not lock that dependency'
            )


def _locked_versions(text: str) -> dict[str, str]:
    versions: dict[str, str] = {}
    for line in text.splitlines():
        match = _LOCKED_REQUIREMENT_RE.match(line)
        if match is None:
            continue
        versions[_normalize_requirement_name(match.group(1))] = match.group(2)
    return versions


def _normalize_requirement_name(value: str) -> str:
    return value.strip().lower().replace('_', '-')


def _pydantic_lock_group(path: Path) -> str | None:
    name = path.name
    prefix = 'requirements-'
    suffix = '.lock'
    if not name.startswith(prefix) or not name.endswith(suffix):
        return None
    return name[len(prefix) : -len(suffix)]


def _version_key(value: str) -> tuple[int, int, int]:
    parts = [int(match.group(0)) for match in _VERSION_PART_RE.finditer(value)]
    padded = [*parts[:3], 0, 0, 0]
    return (padded[0], padded[1], padded[2])


def _rel_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()

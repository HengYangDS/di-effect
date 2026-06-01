"""Optional dependencies policy helpers.

Responsibility: Load optional dependency governance rules from policy TOML.
Usage: Import constants in optional dependency checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping as MappingABC
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

from .optional_dependency.pydantic_promotion_gates import PydanticPromotionProofGate
from .optional_dependency.pydantic_promotion_gates import (
    collect_pydantic_promotion_proof_gate_issues,
)
from .optional_dependency.pydantic_promotion_gates import parse_pydantic_promotion_proof_gates

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    OPTIONAL_DEPENDENCIES_SOURCE_HINTS: tuple[str, ...]
    OPTIONAL_DEPENDENCIES_IGNORE_UNUSED: dict[str, tuple[str, ...]]
    OPTIONAL_DEPENDENCIES_PYDANTIC_MODE: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_REQUIRED_VALIDATOR: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES: tuple[str, ...]
    OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_PROOF_GATES: tuple['PydanticPromotionProofGate', ...]
    OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_GLOB: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_BASE_GROUP: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_GROUP_PREFIX: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_BASE_MIN_VERSION: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_RUNTIME_FAMILY: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_RETIRED_GROUP_STEMS: tuple[str, ...]
    OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_FLOOR_EXCEPTIONS: tuple[
        'PydanticProfileFloorException', ...
    ]

# ============================================================================
# Types and Constants
# ============================================================================

OPTIONAL_DEPENDENCIES_POLICY_ENV = 'DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH'
OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/optional_dependencies.toml')
OPTIONAL_DEPENDENCIES_POLICY_PATH = OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'OPTIONAL_DEPENDENCIES_SOURCE_HINTS',
    'OPTIONAL_DEPENDENCIES_IGNORE_UNUSED',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_MODE',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_REQUIRED_VALIDATOR',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_PROOF_GATES',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_GLOB',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_BASE_GROUP',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_GROUP_PREFIX',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_BASE_MIN_VERSION',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_RUNTIME_FAMILY',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_RETIRED_GROUP_STEMS',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_FLOOR_EXCEPTIONS',
)
_LOCKED_REQUIREMENT_RE = re.compile(r'^([A-Za-z0-9_.-]+)==([^\s;]+)')
_VERSION_PART_RE = re.compile(r'\d+')

# ============================================================================
# Public API
# ============================================================================


@dataclass(frozen=True)
class PydanticProfileFloorException:
    """Bounded exception for a vendor profile that caps Pydantic below the base floor."""

    group: str
    dependency: str
    allowed_version_prefix: str
    reason: str
    expires_when: str


def collect_pydantic_lock_policy_issues(root: Path) -> list[str]:
    """Return optional Pydantic lock-family boundary issues."""
    issues: list[str] = []
    root = root.resolve()
    lock_policy = _pydantic_lock_policy()
    _check_retired_pydantic_lock_groups(
        root,
        issues,
        retired_group_stems=lock_policy.retired_group_stems,
    )

    lock_paths = sorted(root.glob(lock_policy.lock_glob))
    if not lock_paths:
        return [
            '.config/tooling/repo/optional_dependencies.toml: pydantic lock policy '
            'matched no lock files'
        ]

    seen_groups: set[str] = set()
    for path in lock_paths:
        rel_path = _rel_path(root, path)
        group = _pydantic_lock_group(path)
        if group is None:
            issues.append(f'{rel_path}: optional pydantic lock filename is not group-shaped')
            continue
        seen_groups.add(group)
        locked = _locked_versions(read_text(path, encoding='utf-8'))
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

    for exception in lock_policy.profile_floor_exceptions:
        if exception.group not in seen_groups:
            issues.append(
                '.config/tooling/repo/optional_dependencies.toml: '
                f'pydantic profile exception {exception.group!r} has no matching lock file'
            )
    return issues


def collect_pydantic_optional_boundary_issues(root: Path) -> list[str]:
    """Return optional Pydantic owner, artifact, and lock boundary issues."""
    issues: list[str] = []
    root = root.resolve()
    lock_policy = _pydantic_lock_policy()

    issues.extend(collect_pydantic_promotion_gate_issues())
    _check_pydantic_owner_package(issues, root, lock_policy=lock_policy)
    _check_pydantic_requirement_artifacts(issues, root, lock_policy=lock_policy)
    issues.extend(collect_pydantic_lock_policy_issues(root))
    return issues


def collect_pydantic_promotion_gate_issues() -> list[str]:
    """Return structured optional-to-mandatory Pydantic promotion proof issues."""
    gates = cast(
        tuple[PydanticPromotionProofGate, ...],
        globals()['OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_PROOF_GATES'],
    )
    return collect_pydantic_promotion_proof_gate_issues(
        gates,
        policy_path=OPTIONAL_DEPENDENCIES_POLICY_PATH,
    )


# ============================================================================
# Private Helpers
# ============================================================================


@dataclass(frozen=True)
class _PydanticLockPolicy:
    lock_glob: str
    base_group: str
    profile_group_prefix: str
    base_min_version: str
    retired_group_stems: tuple[str, ...]
    profile_floor_exceptions: tuple[PydanticProfileFloorException, ...]


def _check_pydantic_owner_package(
    issues: list[str],
    root: Path,
    *,
    lock_policy: _PydanticLockPolicy,
) -> None:
    values = _BOUND_POLICY_VALUES()
    owner_package = cast(str, values['OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE'])
    extra = cast(str, values['OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA'])
    runtime_family = cast(str, values['OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY'])
    package_pyproject = root / 'packages' / owner_package / 'pyproject.toml'
    rel_path = _rel_path(root, package_pyproject)

    if not package_pyproject.exists():
        issues.append(f'{rel_path}: pydantic owner package pyproject is missing')
        return

    project = _mapping(load_pyproject(package_pyproject).get('project'))
    required = _string_sequence(project.get('dependencies'))
    if any(parse_requirement_name(requirement) == 'pydantic' for requirement in required):
        issues.append(
            f'{rel_path}: pydantic owner package must not list pydantic in mandatory '
            'dependencies while policy mode is optional-runtime-present-validation'
        )

    optional_dependencies = _mapping(project.get('optional-dependencies'))
    extra_requirements = _string_sequence(optional_dependencies.get(extra))
    if not extra_requirements:
        issues.append(f'{rel_path}: pydantic owner package must expose optional extra {extra!r}')
        return

    pydantic_requirements = [
        requirement
        for requirement in extra_requirements
        if parse_requirement_name(requirement) == 'pydantic'
    ]
    if not pydantic_requirements:
        issues.append(f'{rel_path}: optional extra {extra!r} must include a pydantic requirement')
        return

    if runtime_family == 'pydantic2' and not any(
        _requirement_has_floor(requirement, lock_policy.base_min_version)
        for requirement in pydantic_requirements
    ):
        issues.append(
            f'{rel_path}: optional extra {extra!r} must require pydantic>='
            f'{lock_policy.base_min_version}'
        )


def _check_pydantic_requirement_artifacts(
    issues: list[str],
    root: Path,
    *,
    lock_policy: _PydanticLockPolicy,
) -> None:
    profiles = _pydantic_profile_names(root)
    expected_groups = (
        lock_policy.base_group,
        *(f'{lock_policy.base_group}-{name}' for name in profiles),
    )
    requirements_dir = root / '.config' / 'requirements'

    for group in expected_groups:
        _check_pydantic_requirement_artifact(
            issues,
            root,
            requirements_dir / f'requirements-{group}.txt',
            group=group,
        )
        lock_path = requirements_dir / f'requirements-{group}.lock'
        _check_pydantic_requirement_artifact(issues, root, lock_path, group=group)

    expected_lock_names = {f'requirements-{group}.lock' for group in expected_groups}
    for lock_path in sorted(requirements_dir.glob('requirements-optional-pydantic*.lock')):
        if lock_path.name not in expected_lock_names:
            issues.append(
                f'{_rel_path(root, lock_path)}: optional pydantic lock has no matching '
                'pyproject.toml optional requirements profile'
            )


def _check_pydantic_requirement_artifact(
    issues: list[str],
    root: Path,
    path: Path,
    *,
    group: str,
) -> None:
    rel_path = _rel_path(root, path)
    if not path.exists():
        issues.append(f'{rel_path}: generated optional pydantic artifact is missing')
        return
    if path.suffix != '.txt':
        return
    group_line = f'# Group: {group}'
    lines = read_lines(path, encoding='utf-8')
    if group_line not in lines:
        issues.append(f'{rel_path}: generated optional pydantic artifact must declare {group_line}')
    if group == 'optional-pydantic' and not any(
        parse_requirement_name(line) == 'pydantic' for line in lines
    ):
        issues.append(f'{rel_path}: base optional pydantic requirements must include pydantic')


def _pydantic_profile_names(root: Path) -> tuple[str, ...]:
    pyproject = load_pyproject(root / 'pyproject.toml')
    tool = _mapping(pyproject.get('tool'))
    di_effect = _mapping(tool.get('di_effect'))
    groups = _mapping(di_effect.get('optional_requirements_groups'))
    profiles = _mapping(groups.get('profiles'))
    return tuple(name for name in profiles if isinstance(name, str))


def _parse_ignore_unused(raw: object) -> dict[str, tuple[str, ...]]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    parsed: dict[str, tuple[str, ...]] = {}
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        row = cast(dict[str, object], item)
        raw_package = row.get('package')
        raw_deps = row.get('deps')
        if not isinstance(raw_package, str) or not isinstance(raw_deps, list):
            raise TypeError('ignore_unused row must contain package:str and deps:list[str]')
        package_name = require_string(raw_package, field='ignore_unused.package')
        parsed[package_name] = require_string_tuple(raw_deps, field='ignore_unused.deps')
    return parsed


def _parse_profile_floor_exceptions(raw: object) -> tuple[PydanticProfileFloorException, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise TypeError(
            f'Expected pydantic.lock_policy.profile_floor_exception list, got {type(raw).__name__}'
        )
    parsed: list[PydanticProfileFloorException] = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError('pydantic.lock_policy.profile_floor_exception rows must be TOML tables')
        row = cast(dict[str, object], item)
        parsed.append(
            PydanticProfileFloorException(
                group=require_string(
                    row.get('group'),
                    field='pydantic.lock_policy.profile_floor_exception.group',
                ),
                dependency=require_string(
                    row.get('dependency'),
                    field='pydantic.lock_policy.profile_floor_exception.dependency',
                ),
                allowed_version_prefix=require_string(
                    row.get('allowed_version_prefix'),
                    field='pydantic.lock_policy.profile_floor_exception.allowed_version_prefix',
                ),
                reason=require_string(
                    row.get('reason'),
                    field='pydantic.lock_policy.profile_floor_exception.reason',
                ),
                expires_when=require_string(
                    row.get('expires_when'),
                    field='pydantic.lock_policy.profile_floor_exception.expires_when',
                ),
            )
        )
    return tuple(parsed)


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    module_globals = namespace
    scan = payload['scan']
    module_globals['OPTIONAL_DEPENDENCIES_SOURCE_HINTS'] = require_string_tuple(
        scan['source_hints'],
        field='scan.source_hints',
    )

    module_globals['OPTIONAL_DEPENDENCIES_IGNORE_UNUSED'] = _parse_ignore_unused(
        payload['ignore_unused']
    )
    pydantic = payload['pydantic']
    if not isinstance(pydantic, dict):
        raise TypeError(f'Expected pydantic dict, got {type(pydantic).__name__}')
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_MODE'] = require_string(
        pydantic.get('mode'),
        field='pydantic.mode',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE'] = require_string(
        pydantic.get('owner_package'),
        field='pydantic.owner_package',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA'] = require_string(
        pydantic.get('extra'),
        field='pydantic.extra',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY'] = require_string(
        pydantic.get('runtime_family'),
        field='pydantic.runtime_family',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_REQUIRED_VALIDATOR'] = require_string(
        pydantic.get('required_validator'),
        field='pydantic.required_validator',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES'] = require_string_tuple(
        pydantic.get('promotion_requires'),
        field='pydantic.promotion_requires',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_PROOF_GATES'] = (
        parse_pydantic_promotion_proof_gates(pydantic.get('promotion_proof_gate'))
    )
    lock_policy = pydantic.get('lock_policy')
    if not isinstance(lock_policy, dict):
        raise TypeError('pydantic.lock_policy must be a TOML table')
    lock_policy = cast(dict[str, object], lock_policy)
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_GLOB'] = require_string(
        lock_policy.get('lock_glob'),
        field='pydantic.lock_policy.lock_glob',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_BASE_GROUP'] = require_string(
        lock_policy.get('base_group'),
        field='pydantic.lock_policy.base_group',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_GROUP_PREFIX'] = require_string(
        lock_policy.get('profile_group_prefix'),
        field='pydantic.lock_policy.profile_group_prefix',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_BASE_MIN_VERSION'] = require_string(
        lock_policy.get('base_min_version'),
        field='pydantic.lock_policy.base_min_version',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_RUNTIME_FAMILY'] = require_string(
        lock_policy.get('profile_runtime_family'),
        field='pydantic.lock_policy.profile_runtime_family',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_RETIRED_GROUP_STEMS'] = (
        require_string_tuple(
            lock_policy.get('retired_group_stems'),
            field='pydantic.lock_policy.retired_group_stems',
        )
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_FLOOR_EXCEPTIONS'] = (
        _parse_profile_floor_exceptions(lock_policy.get('profile_floor_exception'))
    )


def _pydantic_lock_policy() -> _PydanticLockPolicy:
    values = _BOUND_POLICY_VALUES()
    return _PydanticLockPolicy(
        lock_glob=cast(str, values['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_GLOB']),
        base_group=cast(str, values['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_BASE_GROUP']),
        profile_group_prefix=cast(
            str,
            values['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_GROUP_PREFIX'],
        ),
        base_min_version=cast(
            str,
            values['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_BASE_MIN_VERSION'],
        ),
        retired_group_stems=cast(
            tuple[str, ...],
            values['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_RETIRED_GROUP_STEMS'],
        ),
        profile_floor_exceptions=cast(
            tuple[PydanticProfileFloorException, ...],
            values['OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_FLOOR_EXCEPTIONS'],
        ),
    )


def _check_retired_pydantic_lock_groups(
    root: Path,
    issues: list[str],
    *,
    retired_group_stems: tuple[str, ...],
) -> None:
    for stem in retired_group_stems:
        for suffix in ('.txt', '.lock'):
            rel_path = Path('.config/requirements') / f'{stem}{suffix}'
            if (root / rel_path).exists():
                issues.append(
                    f'{rel_path.as_posix()}: retired optional pydantic split group exists'
                )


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
    if (
        _compare_versions(
            pydantic_version,
            base_min_version,
        )
        < 0
    ):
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
            'expected Pydantic 2 runtime family'
        )
        return
    if (
        _compare_versions(
            pydantic_version,
            base_min_version,
        )
        >= 0
    ):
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


def _compare_versions(left: str, right: str) -> int:
    left_key = _version_key(left)
    right_key = _version_key(right)
    if left_key < right_key:
        return -1
    if left_key > right_key:
        return 1
    return 0


def _version_key(value: str) -> tuple[int, int, int]:
    parts = [int(match.group(0)) for match in _VERSION_PART_RE.finditer(value)]
    padded = [*parts[:3], 0, 0, 0]
    return (padded[0], padded[1], padded[2])


def _rel_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _mapping(value: object) -> dict[str, object]:
    if isinstance(value, MappingABC):
        return {
            key: item
            for key, item in cast(MappingABC[object, object], value).items()
            if isinstance(key, str)
        }
    return {}


def _string_sequence(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, str))


def _requirement_has_floor(requirement: str, minimum: str) -> bool:
    match = re.search(r'>=\s*([0-9][^,;\s]*)', requirement)
    if match is None:
        return False
    return _compare_versions(match.group(1), minimum) >= 0


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=OPTIONAL_DEPENDENCIES_POLICY_ENV,
    default_rel=OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)

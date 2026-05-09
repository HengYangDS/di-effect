"""Package topology policy loading surface.

Responsibility: load and parse canonical package topology policy state.
Usage: import package topology policy types, constants, and loaders from package-governance code.
Boundary: package topology policy loading and normalization only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.loading import load_parsed_toml_policy

# ============================================================================
# Types and Constants
# ============================================================================

_PACKAGE_METADATA_POLICY_ENV = 'DI_EFFECT_PACKAGE_METADATA_POLICY_PATH'
_PACKAGE_METADATA_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/package_metadata.toml')
_PACKAGE_TOPOLOGY_TRACKS = (
    'shared',
    'system',
    'capability',
)
_PACKAGE_TOPOLOGY_ROLES = (
    'kernel',
    'foundation',
    'contracts',
    'subject',
    'surface',
    'adapter',
    'operations',
    'proof',
)
_PACKAGE_TOPOLOGY_DISPOSITIONS = (
    'keep',
    'fold',
    'dissolve',
)
_PACKAGE_TOPOLOGY_KEYS = frozenset(
    (
        'name',
        'track',
        'role',
        'disposition',
        'reason',
        'target',
    )
)
_DEFAULT_STRING_BINDINGS = (('canonical_package', 'canonical_package'),)
PACKAGE_METADATA_CANONICAL_PACKAGE: str
PACKAGE_TOPOLOGY_ROWS: Tuple['PackageTopologyRecord', ...]
PACKAGE_TOPOLOGY_BY_NAME: Dict[str, 'PackageTopologyRecord']

# ============================================================================
# Public API
# ============================================================================


@frozen
class PackageTopologyRecord:
    """Tracked package topology decision for one package."""

    name: str
    track: str
    role: str
    disposition: str
    reason: str
    target: Optional[str] = None


@frozen
class PackageTopologyPolicy:
    """Loaded package topology policy."""

    canonical_package: str
    rows: Tuple[PackageTopologyRecord, ...]
    by_name: Dict[str, PackageTopologyRecord]


def load_package_topology_policy(root: Optional[Path] = None) -> PackageTopologyPolicy:
    """Return the parsed package topology policy."""
    return load_parsed_toml_policy(
        root=root,
        env_key=_PACKAGE_METADATA_POLICY_ENV,
        default_rel=_PACKAGE_METADATA_POLICY_DEFAULT_PATH,
        parse_policy=_parse_package_topology_policy,
        error_label='package metadata policy',
        open_list_paths=(('package',),),
    )


def load_package_topology_rows(root: Optional[Path] = None) -> Tuple[PackageTopologyRecord, ...]:
    """Return package topology rows from the canonical policy source."""
    return load_package_topology_policy(root).rows


def load_package_topology_order(root: Optional[Path] = None) -> Tuple[str, ...]:
    """Return the canonical package ordering for retained package surfaces."""
    return tuple(row.name for row in load_package_topology_rows(root) if row.disposition == 'keep')


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_package_topology_policy(payload: dict) -> PackageTopologyPolicy:
    defaults: Dict[str, object] = {}
    bind_string_fields(
        defaults,
        payload['defaults'],
        section='defaults',
        bindings=_DEFAULT_STRING_BINDINGS,
    )
    topology_rows = _parse_package_topology_rows(payload.get('package'))
    return PackageTopologyPolicy(
        canonical_package=cast(str, defaults['canonical_package']),
        rows=topology_rows,
        by_name={row.name: row for row in topology_rows},
    )


def _validate_package_row_keys(item: dict) -> None:
    unknown_keys = sorted(key for key in item if key not in _PACKAGE_TOPOLOGY_KEYS)
    if not unknown_keys:
        return
    message = f'package row has unknown keys: {", ".join(unknown_keys)}'
    raise ValueError(message)


def _parse_package_topology_row(item: dict) -> PackageTopologyRecord:
    _validate_package_row_keys(item)
    name = _require_non_empty_string(item.get('name'), field='package.name')
    track = _require_choice(
        item.get('track'),
        field='package.track',
        allowed=_PACKAGE_TOPOLOGY_TRACKS,
    )
    role = _require_choice(
        item.get('role'),
        field='package.role',
        allowed=_PACKAGE_TOPOLOGY_ROLES,
    )
    disposition = _require_choice(
        item.get('disposition'),
        field='package.disposition',
        allowed=_PACKAGE_TOPOLOGY_DISPOSITIONS,
    )
    reason = _require_non_empty_string(item.get('reason'), field='package.reason')
    target = _optional_string(item.get('target'), field='package.target')
    if disposition in {'keep', 'dissolve'} and target is not None:
        raise ValueError('package.target must be empty when package.disposition is not "fold"')
    if disposition == 'fold':
        if target is None:
            raise ValueError('package.target must be set when package.disposition = "fold"')
        if target == name:
            raise ValueError('package.target must differ from package.name when folding')
    return PackageTopologyRecord(
        name=name,
        track=track,
        role=role,
        disposition=disposition,
        reason=reason,
        target=target,
    )


def _parse_package_topology_rows(raw: object) -> Tuple[PackageTopologyRecord, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise TypeError(f'Expected package list, got {type(raw).__name__}')
    rows = []
    seen_names = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected package list[dict], got {type(item).__name__}')
        row = _parse_package_topology_row(item)
        if row.name in seen_names:
            raise ValueError(f'duplicate package topology row for {row.name!r}')
        rows.append(row)
        seen_names.add(row.name)
    return tuple(rows)


def _require_non_empty_string(raw: object, *, field: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        raise ValueError(f'{field} must be non-empty')
    return token


def _optional_string(raw: object, *, field: str) -> Optional[str]:
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    token = raw.strip()
    return token or None


def _require_choice(raw: object, *, field: str, allowed: Tuple[str, ...]) -> str:
    token = _require_non_empty_string(raw, field=field)
    if token not in allowed:
        choices = ', '.join(allowed)
        raise ValueError(f'{field} must be one of: {choices}')
    return token


def _load_import_time_policy() -> PackageTopologyPolicy:
    try:
        return load_package_topology_policy()
    except (OSError, TypeError, ValueError, RuntimeError):
        return load_package_topology_policy(repo_root())


def _resolve_import_time_constants() -> Tuple[
    str,
    Tuple[PackageTopologyRecord, ...],
    Dict[str, PackageTopologyRecord],
]:
    policy = _load_import_time_policy()
    return (
        policy.canonical_package,
        policy.rows,
        policy.by_name,
    )


# ============================================================================
# Module State
# ============================================================================

(
    PACKAGE_METADATA_CANONICAL_PACKAGE,
    PACKAGE_TOPOLOGY_ROWS,
    PACKAGE_TOPOLOGY_BY_NAME,
) = _resolve_import_time_constants()

"""Package metadata policy helpers.

Responsibility: Load canonical package metadata source from policy TOML.
Usage: Import constants in package metadata checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PACKAGE_METADATA_CANONICAL_PACKAGE',
    'PACKAGE_METADATA_POLICY_DEFAULT_PATH',
    'PACKAGE_METADATA_POLICY_ENV',
    'PACKAGE_METADATA_POLICY_PATH',
    'PACKAGE_TOPOLOGY_BY_NAME',
    'PACKAGE_TOPOLOGY_DISPOSITIONS',
    'PACKAGE_TOPOLOGY_ROLES',
    'PACKAGE_TOPOLOGY_TRACKS',
    'PACKAGE_TOPOLOGY_ROWS',
    'PackageTopologyRecord',
]

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_METADATA_POLICY_ENV = 'DI_EFFECT_PACKAGE_METADATA_POLICY_PATH'
PACKAGE_METADATA_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/package_metadata.toml')
PACKAGE_METADATA_POLICY_PATH = PACKAGE_METADATA_POLICY_DEFAULT_PATH.as_posix()

PACKAGE_METADATA_CANONICAL_PACKAGE: object
PACKAGE_TOPOLOGY_ROWS: object
PACKAGE_TOPOLOGY_BY_NAME: object

PACKAGE_TOPOLOGY_TRACKS = (
    'shared',
    'system',
    'capability',
)
PACKAGE_TOPOLOGY_ROLES = (
    'kernel',
    'foundation',
    'contracts',
    'subject',
    'surface',
    'adapter',
    'operations',
    'proof',
)
PACKAGE_TOPOLOGY_DISPOSITIONS = (
    'keep',
    'fold',
    'dissolve',
)


@frozen
class PackageTopologyRecord:
    """Tracked package topology decision for one package."""

    name: str
    track: str
    role: str
    disposition: str
    reason: str
    target: Optional[str] = None
<<<<<<< HEAD
||||||| cdf0a5b61
=======

>>>>>>> dev

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.

    Raises:
        TypeError: Raised when the canonical package value is not a string.
        ValueError: Raised when the canonical package value is empty.
    """
    global PACKAGE_METADATA_CANONICAL_PACKAGE  # noqa: PLW0603
    global PACKAGE_TOPOLOGY_BY_NAME  # noqa: PLW0603
    global PACKAGE_TOPOLOGY_ROWS  # noqa: PLW0603

    defaults = payload['defaults']
    canonical = defaults['canonical_package']
    if not isinstance(canonical, str):
        raise TypeError(f'Expected defaults.canonical_package str, got {type(canonical).__name__}')
    token = canonical.strip()
    if not token:
        raise ValueError('defaults.canonical_package must be non-empty')
    PACKAGE_METADATA_CANONICAL_PACKAGE = token
    topology_rows = _parse_package_topology_rows(payload.get('package'))
    PACKAGE_TOPOLOGY_ROWS = topology_rows
    PACKAGE_TOPOLOGY_BY_NAME = {row.name: row for row in topology_rows}


def _require_non_empty_string(raw: object, *, field: str) -> str:
    """Return one required non-empty string."""
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        raise ValueError(f'{field} must be non-empty')
    return token


def _optional_string(raw: object, *, field: str) -> Optional[str]:
    """Return one optional string token."""
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    token = raw.strip()
    return token or None


<<<<<<< HEAD
def _require_allowed_string(raw: object, *, field: str, allowed: Tuple[str, ...]) -> str:
    """Return one required string constrained to a fixed set."""
    token = _require_non_empty_string(raw, field=field)
    if token in allowed:
        return token
    allowed_values = ', '.join(allowed)
    raise ValueError(f'{field} must be one of: {allowed_values}')


def _validate_package_target(
    *,
    name: str,
    disposition: str,
    target: Optional[str],
) -> None:
    """Validate package target rules for one topology row."""
    if disposition in {'keep', 'dissolve'} and target is not None:
        raise ValueError('package.target must be empty when package.disposition is not "fold"')
    if disposition != 'fold':
        return
    if target is None:
        raise ValueError('package.target must be set when package.disposition = "fold"')
    if target == name:
        raise ValueError('package.target must differ from package.name when folding')


def _parse_package_topology_row(item: object, *, seen_names) -> PackageTopologyRecord:
    """Return one parsed package topology row."""
    if not isinstance(item, dict):
        raise TypeError(f'Expected package list[dict], got {type(item).__name__}')
    name = _require_non_empty_string(item.get('name'), field='package.name')
    if name in seen_names:
        raise ValueError(f'duplicate package topology row for {name!r}')
    track = _require_allowed_string(
        item.get('track'),
        field='package.track',
        allowed=PACKAGE_TOPOLOGY_TRACKS,
    )
    role = _require_allowed_string(
        item.get('role'),
        field='package.role',
        allowed=PACKAGE_TOPOLOGY_ROLES,
    )
    disposition = _require_allowed_string(
        item.get('disposition'),
        field='package.disposition',
        allowed=PACKAGE_TOPOLOGY_DISPOSITIONS,
    )
    reason = _require_non_empty_string(item.get('reason'), field='package.reason')
    target = _optional_string(item.get('target'), field='package.target')
    _validate_package_target(
        name=name,
        disposition=disposition,
        target=target,
    )
    seen_names.add(name)
    return PackageTopologyRecord(
        name=name,
        track=track,
        role=role,
        disposition=disposition,
        reason=reason,
        target=target,
    )


def _parse_package_topology_rows(raw: object) -> Tuple[PackageTopologyRecord, ...]:
    """Return parsed package topology rows from policy TOML."""
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise TypeError(f'Expected package list, got {type(raw).__name__}')
    rows = []
    seen_names = set()
    for item in raw:
        rows.append(_parse_package_topology_row(item, seen_names=seen_names))
||||||| cdf0a5b61
=======
def _parse_package_topology_rows(raw: object) -> Tuple[PackageTopologyRecord, ...]:
    """Return parsed package topology rows from policy TOML."""
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise TypeError(f'Expected package list, got {type(raw).__name__}')
    rows = []
    seen_names = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected package list[dict], got {type(item).__name__}')
        name = _require_non_empty_string(item.get('name'), field='package.name')
        if name in seen_names:
            raise ValueError(f'duplicate package topology row for {name!r}')
        track = _require_non_empty_string(item.get('track'), field='package.track')
        if track not in PACKAGE_TOPOLOGY_TRACKS:
            allowed = ', '.join(PACKAGE_TOPOLOGY_TRACKS)
            raise ValueError(f'package.track must be one of: {allowed}')
        role = _require_non_empty_string(item.get('role'), field='package.role')
        if role not in PACKAGE_TOPOLOGY_ROLES:
            allowed = ', '.join(PACKAGE_TOPOLOGY_ROLES)
            raise ValueError(f'package.role must be one of: {allowed}')
        disposition = _require_non_empty_string(
            item.get('disposition'),
            field='package.disposition',
        )
        if disposition not in PACKAGE_TOPOLOGY_DISPOSITIONS:
            allowed = ', '.join(PACKAGE_TOPOLOGY_DISPOSITIONS)
            raise ValueError(f'package.disposition must be one of: {allowed}')
        reason = _require_non_empty_string(item.get('reason'), field='package.reason')
        target = _optional_string(item.get('target'), field='package.target')
        if disposition in {'keep', 'dissolve'} and target is not None:
            raise ValueError('package.target must be empty when package.disposition is not "fold"')
        if disposition == 'fold':
            if target is None:
                raise ValueError('package.target must be set when package.disposition = "fold"')
            if target == name:
                raise ValueError('package.target must differ from package.name when folding')
        rows.append(
            PackageTopologyRecord(
                name=name,
                track=track,
                role=role,
                disposition=disposition,
                reason=reason,
                target=target,
            )
        )
        seen_names.add(name)
>>>>>>> dev
    return tuple(rows)


_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PACKAGE_METADATA_POLICY_ENV,
    default_rel=PACKAGE_METADATA_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

"""Compat capability authority policy helpers.

Responsibility: Load canonical authority contracts for compatibility capabilities.
Usage: Import constants in compatibility-authority governance checks.
Boundary: Parse tracked policy only; no repository scanning here.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'COMPAT_CAPABILITY_AUTHORITIES',
    'COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS',
    'COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS',
    'COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST',
    'COMPAT_CAPABILITY_AUTHORITY_POLICY_DEFAULT_PATH',
    'COMPAT_CAPABILITY_AUTHORITY_POLICY_ENV',
    'COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH',
    'COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS',
    'COMPAT_CAPABILITY_AUTHORITY_SCAN_SUFFIXES',
    'CompatCapabilityAuthority',
]

# ============================================================================
# Types and Constants
# ============================================================================

COMPAT_CAPABILITY_AUTHORITY_POLICY_ENV = 'DI_EFFECT_COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH'
COMPAT_CAPABILITY_AUTHORITY_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/compat_capability_authority.toml'
)
COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH = COMPAT_CAPABILITY_AUTHORITY_POLICY_DEFAULT_PATH.as_posix()
_AUTHORITY_KINDS = frozenset({'compat', 'local_shim', 'stdlib_same_name'})

COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS: object
COMPAT_CAPABILITY_AUTHORITY_SCAN_SUFFIXES: object
COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS: object
COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST = True
COMPAT_CAPABILITY_AUTHORITIES: object
COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS: object


@frozen
class CompatCapabilityAuthority:
    """Canonical authority contract for one compatibility capability.

    Attributes:
        name (str): Stable policy identifier.
        authority_kind (str): Authority class for governance decisions.
        canonical_module (str): Canonical import module.
        canonical_symbols (Tuple[str, ...]): Redundant-wrapper targets for the authority.
        owner_paths (Tuple[str, ...]): Repo-relative canonical implementation owner files.
        allowed_wrapper_functions (Tuple[str, ...]): Explicit path:function wrapper exceptions.
    """

    name: str
    authority_kind: str
    canonical_module: str
    canonical_symbols: Tuple[str, ...]
    owner_paths: Tuple[str, ...]
    allowed_wrapper_functions: Tuple[str, ...]


# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(raw: object, *, field: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    value = raw.strip()
    if not value:
        raise ValueError(f'{field} must be non-empty')
    return value


def _as_string_tuple(
    raw: object,
    *,
    field: str,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected {field} list, got {type(raw).__name__}')
    values = []
    seen = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {field} list[str], got {type(item).__name__}')
        value = normalize_rel_path(item) if normalize_paths else item.strip()
        if not value or value in seen:
            continue
        values.append(value)
        seen.add(value)
    return tuple(values)


def _as_authority_kind(raw: object) -> str:
    value = _as_string(raw, field='authority.authority_kind')
    if value not in _AUTHORITY_KINDS:
        supported = ', '.join(sorted(_AUTHORITY_KINDS))
        raise ValueError(f'authority.authority_kind must be one of: {supported}')
    return value


def _parse_wrapper_functions(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(
            f'Expected authority.allowed_wrapper_functions list, got {type(raw).__name__}'
        )
    wrappers = []
    seen = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(
                f'Expected authority.allowed_wrapper_functions list[str], got {type(item).__name__}'
            )
        token = item.strip()
        if not token:
            continue
        if ':' not in token:
            raise ValueError(
                'authority.allowed_wrapper_functions entries must use path:function_name format'
            )
        raw_path, raw_name = token.split(':', 1)
        path_token = normalize_rel_path(raw_path)
        name_token = raw_name.strip()
        if not path_token or not name_token:
            raise ValueError(
                'authority.allowed_wrapper_functions entries require non-empty path and '
                'function name'
            )
        entry = '{0}:{1}'.format(path_token, name_token)
        if entry in seen:
            continue
        wrappers.append(entry)
        seen.add(entry)
    return tuple(wrappers)


def _parse_authorities(raw: object) -> Tuple[CompatCapabilityAuthority, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected authority list, got {type(raw).__name__}')
    authorities = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected authority list[dict], got {type(item).__name__}')
        row = cast(Dict[str, object], item)
        authorities.append(
            CompatCapabilityAuthority(
                name=_as_string(row['name'], field='authority.name'),
                authority_kind=_as_authority_kind(row['authority_kind']),
                canonical_module=_as_string(
                    row['canonical_module'],
                    field='authority.canonical_module',
                ),
                canonical_symbols=_as_string_tuple(
                    row['canonical_symbols'],
                    field='authority.canonical_symbols',
                ),
                owner_paths=_as_string_tuple(
                    row['owner_paths'],
                    field='authority.owner_paths',
                    normalize_paths=True,
                ),
                allowed_wrapper_functions=_parse_wrapper_functions(
                    row['allowed_wrapper_functions']
                ),
            )
        )
    authority_tuple = tuple(authorities)
    _validate_unique_authorities(authority_tuple)
    return authority_tuple


def _validate_unique_authorities(authorities: Tuple[CompatCapabilityAuthority, ...]) -> None:
    seen_names: Set[str] = set()
    seen_targets: Set[str] = set()
    seen_wrappers: Set[str] = set()
    for authority in authorities:
        if authority.name in seen_names:
            raise ValueError(f'duplicate authority.name {authority.name!r}')
        seen_names.add(authority.name)
        for symbol in authority.canonical_symbols:
            target = '{0}.{1}'.format(authority.canonical_module, symbol)
            if target in seen_targets:
                raise ValueError(f'duplicate canonical target {target!r}')
            seen_targets.add(target)
        for wrapper in authority.allowed_wrapper_functions:
            if wrapper in seen_wrappers:
                raise ValueError(f'duplicate allowed wrapper {wrapper!r}')
            seen_wrappers.add(wrapper)


def _flatten_allowed_wrapper_functions(
    authorities: Tuple[CompatCapabilityAuthority, ...],
) -> Tuple[str, ...]:
    wrappers = []
    seen = set()
    for authority in authorities:
        for wrapper in authority.allowed_wrapper_functions:
            if wrapper in seen:
                continue
            wrappers.append(wrapper)
            seen.add(wrapper)
    return tuple(wrappers)


def _apply_payload(payload: Dict[str, object]) -> None:
    global COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITY_SCAN_SUFFIXES  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITIES  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS  # noqa: PLW0603

    scan = cast(Dict[str, object], payload['scan'])
    COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS = _as_string_tuple(
        scan['roots'],
        field='scan.roots',
        normalize_paths=True,
    )
    COMPAT_CAPABILITY_AUTHORITY_SCAN_SUFFIXES = _as_string_tuple(
        scan['suffixes'],
        field='scan.suffixes',
    )
    COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS = _as_string_tuple(
        scan['exclude_paths'],
        field='scan.exclude_paths',
        normalize_paths=True,
    )

    rules = cast(Dict[str, object], payload['rules'])
    COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST = bool(rules['fail_on_stale_allowlist'])
    authorities = _parse_authorities(payload['authority'])
    COMPAT_CAPABILITY_AUTHORITIES = authorities
    COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS = _flatten_allowed_wrapper_functions(
        authorities
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=COMPAT_CAPABILITY_AUTHORITY_POLICY_ENV,
    default_rel=COMPAT_CAPABILITY_AUTHORITY_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

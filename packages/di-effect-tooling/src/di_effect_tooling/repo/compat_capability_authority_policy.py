"""Compat capability authority policy helpers.

Responsibility: Load canonical authority contracts for compatibility capabilities.
Usage: Import constants in compatibility-authority governance checks.
Boundary: Parse tracked policy only; no repository scanning here.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_compat.datetime import date_fromisoformat
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'COMPAT_CAPABILITY_AUTHORITIES',
    'COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP',
    'COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_EXCEPTIONS',
    'COMPAT_CAPABILITY_AUTHORITY_EXCEPTION_REVIEW_WINDOW_DAYS',
    'COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS',
    'COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST',
    'COMPAT_CAPABILITY_AUTHORITY_POLICY_DEFAULT_PATH',
    'COMPAT_CAPABILITY_AUTHORITY_POLICY_ENV',
    'COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH',
    'COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS',
    'COMPAT_CAPABILITY_AUTHORITY_SCAN_SUFFIXES',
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
_OWNER_PATH_MIN_PARTS = 3

COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS: Tuple[str, ...]
COMPAT_CAPABILITY_AUTHORITY_SCAN_SUFFIXES: Tuple[str, ...]
COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS: Tuple[str, ...]
COMPAT_CAPABILITY_AUTHORITY_EXCEPTION_REVIEW_WINDOW_DAYS = 30
COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST = True
COMPAT_CAPABILITY_AUTHORITIES: 'Tuple[_CompatCapabilityAuthority, ...]'
COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP: 'Dict[str, Tuple[str, str]]'
COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_EXCEPTIONS: (
    'Tuple[_CompatCapabilityAuthorityWrapperException, ...]'
)
COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS: Tuple[str, ...]


@frozen
class _CompatCapabilityAuthorityWrapperException:
    """One explicit wrapper exception entry.

    Attributes:
        wrapper (str): Allowed wrapper in ``path:function`` format.
        owner (str): Owner accountable for retiring the wrapper.
        reason (str): Human-readable reason for the exception.
        expires_on (date): Review expiry date for the exception.
    """

    wrapper: str
    owner: str
    reason: str
    expires_on: date


@frozen
class _CompatCapabilityAuthorityImportPolicy:
    """Canonical import-governance coverage for one compatibility capability.

    Attributes:
        disallowed_runtime_modules (Tuple[str, ...]): Raw runtime modules that must stay banned.
        disallowed_stdlib_module_symbols (Tuple[Tuple[str, str], ...]): Raw stdlib symbols that
            must stay banned.
        disallowed_backports (Tuple[str, ...]): Raw backport modules that must stay banned.
        disallowed_stdlib (Tuple[str, ...]): Raw stdlib modules that must stay banned.
        script_toml_modules (Tuple[str, ...]): Raw script TOML modules that must stay banned in
            script scope.
    """

    disallowed_runtime_modules: Tuple[str, ...]
    disallowed_stdlib_module_symbols: Tuple[Tuple[str, str], ...]
    disallowed_backports: Tuple[str, ...]
    disallowed_stdlib: Tuple[str, ...]
    script_toml_modules: Tuple[str, ...]


@frozen
class _CompatCapabilityAuthority:
    """Canonical authority contract for one compatibility capability.

    Attributes:
        name (str): Stable policy identifier.
        authority_kind (str): Authority class for governance decisions.
        canonical_module (str): Canonical import module.
        canonical_symbols (Tuple[str, ...]): Redundant-wrapper targets for the authority.
        owner_paths (Tuple[str, ...]): Repo-relative canonical implementation owner files.
        raw_external_dependencies (Tuple[str, ...]): Raw external dependencies owned by the
            authority package for this compatibility capability.
        import_policy (_CompatCapabilityAuthorityImportPolicy): Raw-import governance coverage that
            must stay aligned with compat import policy.
        allowed_wrapper_exceptions
            (Tuple[_CompatCapabilityAuthorityWrapperException, ...]): Explicit structured wrapper
            exceptions.
        allowed_wrapper_functions (Tuple[str, ...]): Flattened wrapper identifiers for checks.
    """

    name: str
    authority_kind: str
    canonical_module: str
    canonical_symbols: Tuple[str, ...]
    owner_paths: Tuple[str, ...]
    raw_external_dependencies: Tuple[str, ...]
    import_policy: _CompatCapabilityAuthorityImportPolicy
    allowed_wrapper_exceptions: Tuple[_CompatCapabilityAuthorityWrapperException, ...]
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


def _as_positive_int(raw: object, *, field: str) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise TypeError(f'Expected {field} int, got {type(raw).__name__}')
    if raw <= 0:
        raise ValueError(f'{field} must be positive')
    return raw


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


def _as_iso_date(raw: object, *, field: str) -> date:
    value = _as_string(raw, field=field)
    try:
        return date_fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f'{field} must use YYYY-MM-DD: {value!r}') from exc


def _as_module_symbol_pairs(raw: object, *, field: str) -> Tuple[Tuple[str, str], ...]:
    values = []
    seen = set()
    for item in _as_string_tuple(raw, field=field):
        module, separator, symbol = item.partition(':')
        if separator != ':' or not module or not symbol:
            raise ValueError(f'{field} must use module:symbol entries: {item!r}')
        pair = (module, symbol)
        if pair in seen:
            continue
        values.append(pair)
        seen.add(pair)
    return tuple(values)


def _as_authority_kind(raw: object) -> str:
    value = _as_string(raw, field='authority.authority_kind')
    if value not in _AUTHORITY_KINDS:
        supported = ', '.join(sorted(_AUTHORITY_KINDS))
        raise ValueError(f'authority.authority_kind must be one of: {supported}')
    return value


def _current_utc_date() -> date:
    return datetime.now(timezone.utc).date()


def _parse_wrapper_token(raw: object, *, field: str) -> str:
    token = _as_string(raw, field=field)
    if ':' not in token:
        raise ValueError(f'{field} entries must use path:function_name format')
    raw_path, raw_name = token.split(':', 1)
    path_token = normalize_rel_path(raw_path)
    name_token = raw_name.strip()
    if not path_token or not name_token:
        raise ValueError(f'{field} entries require non-empty path and function name')
    return '{0}:{1}'.format(path_token, name_token)


def _validate_wrapper_exception_expiry(
    *,
    wrapper: str,
    expires_on: date,
    review_window_days: int,
) -> None:
    today = _current_utc_date()
    if expires_on < today:
        message = 'authority.allowed_wrapper_functions.{0}.expires_on expired on {1}'.format(
            wrapper,
            expires_on.isoformat(),
        )
        raise ValueError(message)
    review_cutoff = today + timedelta(days=review_window_days)
    if expires_on <= review_cutoff:
        days_remaining = (expires_on - today).days
        message = (
            'authority.allowed_wrapper_functions.{0}.expires_on enters the {1}-day review '
            'window on {2} ({3} day(s) remaining)'.format(
                wrapper,
                review_window_days,
                expires_on.isoformat(),
                days_remaining,
            )
        )
        raise ValueError(message)


def _parse_import_policy(raw: object) -> _CompatCapabilityAuthorityImportPolicy:
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        message = 'Expected authority.import_policy table, got {0}'.format(type(raw).__name__)
        raise TypeError(message)
    row = cast(Dict[str, object], raw)
    return cast(
        _CompatCapabilityAuthorityImportPolicy,
        cast(Any, _CompatCapabilityAuthorityImportPolicy)(
            disallowed_runtime_modules=_as_string_tuple(
                row.get('disallowed_runtime_modules', []),
                field='authority.import_policy.disallowed_runtime_modules',
            ),
            disallowed_stdlib_module_symbols=_as_module_symbol_pairs(
                row.get('disallowed_stdlib_module_symbols', []),
                field='authority.import_policy.disallowed_stdlib_module_symbols',
            ),
            disallowed_backports=_as_string_tuple(
                row.get('disallowed_backports', []),
                field='authority.import_policy.disallowed_backports',
            ),
            disallowed_stdlib=_as_string_tuple(
                row.get('disallowed_stdlib', []),
                field='authority.import_policy.disallowed_stdlib',
            ),
            script_toml_modules=_as_string_tuple(
                row.get('script_toml_modules', []),
                field='authority.import_policy.script_toml_modules',
            ),
        ),
    )


def _parse_wrapper_functions(
    raw: object,
    *,
    review_window_days: int,
) -> Tuple[_CompatCapabilityAuthorityWrapperException, ...]:
    if not isinstance(raw, list):
        raise TypeError(
            f'Expected authority.allowed_wrapper_functions list, got {type(raw).__name__}'
        )
    wrappers = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(
                'Expected authority.allowed_wrapper_functions list[table], got '
                f'{type(item).__name__}'
            )
        row = cast(Dict[str, object], item)
        wrapper = _parse_wrapper_token(
            row.get('wrapper'),
            field='authority.allowed_wrapper_functions.wrapper',
        )
        expires_on = _as_iso_date(
            row.get('expires_on'),
            field='authority.allowed_wrapper_functions.expires_on',
        )
        _validate_wrapper_exception_expiry(
            wrapper=wrapper,
            expires_on=expires_on,
            review_window_days=review_window_days,
        )
        wrappers.append(
            cast(Any, _CompatCapabilityAuthorityWrapperException)(
                wrapper=wrapper,
                owner=_as_string(
                    row.get('owner'),
                    field='authority.allowed_wrapper_functions.owner',
                ),
                reason=_as_string(
                    row.get('reason'),
                    field='authority.allowed_wrapper_functions.reason',
                ),
                expires_on=expires_on,
            )
        )
    return tuple(wrappers)


def _parse_authorities(
    raw: object,
    *,
    review_window_days: int,
) -> Tuple[_CompatCapabilityAuthority, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected authority list, got {type(raw).__name__}')
    authorities = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected authority list[dict], got {type(item).__name__}')
        row = cast(Dict[str, object], item)
        allowed_wrapper_exceptions = _parse_wrapper_functions(
            row['allowed_wrapper_functions'],
            review_window_days=review_window_days,
        )
        authorities.append(
            cast(Any, _CompatCapabilityAuthority)(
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
                raw_external_dependencies=_as_string_tuple(
                    row['raw_external_dependencies'],
                    field='authority.raw_external_dependencies',
                ),
                import_policy=_parse_import_policy(row.get('import_policy')),
                allowed_wrapper_exceptions=allowed_wrapper_exceptions,
                allowed_wrapper_functions=tuple(
                    exception.wrapper for exception in allowed_wrapper_exceptions
                ),
            )
        )
    authority_tuple = tuple(authorities)
    _validate_unique_authorities(authority_tuple)
    return authority_tuple


def _validate_unique_authorities(authorities: Tuple[_CompatCapabilityAuthority, ...]) -> None:
    seen_names: Set[str] = set()
    seen_targets: Set[str] = set()
    seen_wrappers: Set[str] = set()
    seen_raw_dependencies: Set[str] = set()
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
        if authority.raw_external_dependencies:
            _authority_owner_package(authority)
        for dependency in authority.raw_external_dependencies:
            if dependency in seen_raw_dependencies:
                raise ValueError(f'duplicate raw external dependency {dependency!r}')
            seen_raw_dependencies.add(dependency)


def _authority_owner_package(authority: _CompatCapabilityAuthority) -> str:
    owner_paths = authority.owner_paths
    if not owner_paths:
        raise ValueError(
            f'authority.raw_external_dependencies requires owner_paths for {authority.name!r}'
        )
    package_names = set()
    for path in owner_paths:
        parts = path.split('/')
        if len(parts) < _OWNER_PATH_MIN_PARTS or parts[0] != 'packages':
            raise ValueError(
                'authority.owner_paths must live under packages/<package>/... for '
                f'{authority.name!r}: {path!r}'
            )
        package_names.add(parts[1])
    if len(package_names) != 1:
        raise ValueError(
            'authority.raw_external_dependencies must resolve to one owning package for '
            f'{authority.name!r}'
        )
    return next(iter(package_names))


def _flatten_allowed_wrapper_functions(
    authorities: Tuple[_CompatCapabilityAuthority, ...],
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


def _flatten_allowed_wrapper_exceptions(
    authorities: Tuple[_CompatCapabilityAuthority, ...],
) -> Tuple[_CompatCapabilityAuthorityWrapperException, ...]:
    wrappers = []
    seen = set()
    for authority in authorities:
        for wrapper in authority.allowed_wrapper_exceptions:
            if wrapper.wrapper in seen:
                continue
            wrappers.append(wrapper)
            seen.add(wrapper.wrapper)
    return tuple(wrappers)


def _flatten_external_dependency_ownership(
    authorities: Tuple[_CompatCapabilityAuthority, ...],
) -> Dict[str, Tuple[str, str]]:
    ownership = {}
    for authority in authorities:
        if not authority.raw_external_dependencies:
            continue
        owner_package = _authority_owner_package(authority)
        for dependency in authority.raw_external_dependencies:
            ownership[dependency] = (owner_package, authority.name)
    return ownership


def _apply_payload(payload: Dict[str, object]) -> None:
    global COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITY_SCAN_SUFFIXES  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITY_EXCEPTION_REVIEW_WINDOW_DAYS  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITIES  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP  # noqa: PLW0603
    global COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_EXCEPTIONS  # noqa: PLW0603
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

    governance = cast(Dict[str, object], payload.get('governance') or {})
    COMPAT_CAPABILITY_AUTHORITY_EXCEPTION_REVIEW_WINDOW_DAYS = _as_positive_int(
        governance.get('review_window_days', 30),
        field='governance.review_window_days',
    )

    rules = cast(Dict[str, object], payload['rules'])
    COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST = bool(rules['fail_on_stale_allowlist'])
    authorities = _parse_authorities(
        payload['authority'],
        review_window_days=COMPAT_CAPABILITY_AUTHORITY_EXCEPTION_REVIEW_WINDOW_DAYS,
    )
    COMPAT_CAPABILITY_AUTHORITIES = authorities
    COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP = (
        _flatten_external_dependency_ownership(authorities)
    )
    COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_EXCEPTIONS = _flatten_allowed_wrapper_exceptions(
        authorities
    )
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

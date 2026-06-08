"""Python portability authority policy helpers.

Responsibility: Load canonical authority contracts for python portability capabilities.
Usage: Import constants in python-portability-authority governance checks.
Boundary: Parse tracked policy only; no repository scanning here.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from attrs import frozen

from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.loading import load_parsed_toml_policy
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS',
    'PYTHON_PORTABILITY_AUTHORITY_SCAN_SUFFIXES',
    'PYTHON_PORTABILITY_AUTHORITY_EXCLUDE_PATHS',
    'PYTHON_PORTABILITY_AUTHORITIES',
    'PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES',
    'PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS',
    'PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP',
    'PYTHON_PORTABILITY_RUNTIME_FLOOR',
    'PYTHON_PORTABILITY_RUNTIME_DEFAULT',
    'PYTHON_PORTABILITY_RUNTIME_PORTABILITY_LANES',
    'PYTHON_PORTABILITY_RUNTIME_TOOL_TARGETS',
)
_PYTHON_PORTABILITY_AUTHORITY_POLICY_ENV = 'DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH'
_PYTHON_PORTABILITY_AUTHORITY_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/python_portability_authority.toml'
)
PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH = (
    _PYTHON_PORTABILITY_AUTHORITY_POLICY_DEFAULT_PATH.as_posix()
)
_PORTABILITY_PACKAGE_MODULE_PREFIX = 'di_effect_core.'
_PORTABILITY_PACKAGE_NAME = 'di-effect-core'
_PORTABILITY_SRC_ROOT = 'packages/di-effect-core/src'
_AUTHORITY_KINDS = frozenset({'python_portability', 'stdlib_same_name'})
_DOTTED_MODULE_NAME_RE = re.compile(r'^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$')
_PYTHON_VERSION_RE = re.compile(r'^[0-9]+\.[0-9]+$')

# ============================================================================
# Public API
# ============================================================================


def load_python_portability_runtime_policy(
    root: Path | None = None,
) -> '_PythonPortabilityRuntimePolicy':
    """Load the Python runtime epoch declared by the portability authority policy."""
    return load_parsed_toml_policy(
        root=root,
        env_key=_PYTHON_PORTABILITY_AUTHORITY_POLICY_ENV,
        default_rel=_PYTHON_PORTABILITY_AUTHORITY_POLICY_DEFAULT_PATH,
        parse_policy=_parse_runtime_policy_payload,
        error_label='python portability authority policy',
    )


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PythonPortabilityAuthorityImportPolicy:
    disallowed_runtime_modules: tuple[str, ...]
    disallowed_stdlib_module_symbols: tuple[tuple[str, str], ...]
    disallowed_backports: tuple[str, ...]
    disallowed_stdlib: tuple[str, ...]
    script_toml_modules: tuple[str, ...]


@frozen
class _PythonPortabilityAuthority:
    name: str
    authority_kind: str
    canonical_module: str
    canonical_symbols: tuple[str, ...]
    raw_external_dependencies: tuple[str, ...]
    import_policy: _PythonPortabilityAuthorityImportPolicy


@frozen
class _PythonPortabilityRuntimePolicy:
    floor: str
    default: str
    portability_lanes: tuple[str, ...]
    tool_targets: tuple[str, ...]


if TYPE_CHECKING:
    PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS: tuple[str, ...]
    PYTHON_PORTABILITY_AUTHORITY_SCAN_SUFFIXES: tuple[str, ...]
    PYTHON_PORTABILITY_AUTHORITY_EXCLUDE_PATHS: tuple[str, ...]
    PYTHON_PORTABILITY_AUTHORITIES: tuple['_PythonPortabilityAuthority', ...]
    PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES: tuple[str, ...]
    PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS: tuple[str, ...]
    PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP: dict[str, tuple[str, str]]
    PYTHON_PORTABILITY_RUNTIME_FLOOR: str
    PYTHON_PORTABILITY_RUNTIME_DEFAULT: str
    PYTHON_PORTABILITY_RUNTIME_PORTABILITY_LANES: tuple[str, ...]
    PYTHON_PORTABILITY_RUNTIME_TOOL_TARGETS: tuple[str, ...]


def _as_python_version(raw: object, *, field: str) -> str:
    value = require_string(raw, field=field)
    if not _PYTHON_VERSION_RE.fullmatch(value):
        raise ValueError(f'{field} must use major.minor Python version text: {value!r}')
    return value


def _python_version_parts(value: str) -> tuple[int, int]:
    major, minor = value.split('.', maxsplit=1)
    return int(major), int(minor)


def _parse_python_version_tuple(raw: object, *, field: str) -> tuple[str, ...]:
    values = tuple(
        _as_python_version(item, field=field) for item in require_string_tuple(raw, field=field)
    )
    if not values:
        raise ValueError(f'{field} must include at least one version')
    if len(set(values)) != len(values):
        raise ValueError(f'{field} must not contain duplicate versions')
    sorted_values = tuple(sorted(values, key=_python_version_parts))
    if values != sorted_values:
        raise ValueError(f'{field} must be sorted from oldest to newest')
    return values


def _parse_runtime_policy(raw: object) -> _PythonPortabilityRuntimePolicy:
    if not isinstance(raw, dict):
        message = f'Expected runtime table, got {type(raw).__name__}'
        raise TypeError(message)
    row = cast('dict[str, object]', raw)
    floor = _as_python_version(row.get('floor'), field='runtime.floor')
    default = _as_python_version(row.get('default'), field='runtime.default')
    portability_lanes = _parse_python_version_tuple(
        row.get('portability_lanes'),
        field='runtime.portability_lanes',
    )
    tool_targets = require_string_tuple(
        row.get('tool_targets'),
        field='runtime.tool_targets',
        dedupe=True,
    )
    if not tool_targets:
        raise ValueError('runtime.tool_targets must include at least one pyproject tool key')
    if default != floor:
        raise ValueError('runtime.default must match runtime.floor for the active epoch')
    if portability_lanes[0] != floor:
        raise ValueError('runtime.portability_lanes must start with runtime.floor')
    if default not in portability_lanes:
        raise ValueError('runtime.portability_lanes must include runtime.default')
    return _PythonPortabilityRuntimePolicy(
        floor=floor,
        default=default,
        portability_lanes=portability_lanes,
        tool_targets=tool_targets,
    )


def _parse_runtime_policy_payload(payload: dict) -> _PythonPortabilityRuntimePolicy:
    _reject_obsolete_payload_fields(cast('dict[str, object]', payload))
    return _parse_runtime_policy(payload.get('runtime'))


def _as_module_symbol_pairs(raw: object, *, field: str) -> tuple[tuple[str, str], ...]:
    values = []
    seen = set()
    for item in require_string_tuple(raw, field=field, dedupe=True):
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
    value = require_string(raw, field='authority.authority_kind')
    if value not in _AUTHORITY_KINDS:
        supported = ', '.join(sorted(_AUTHORITY_KINDS))
        raise ValueError(f'authority.authority_kind must be one of: {supported}')
    return value


def _parse_import_policy(raw: object) -> _PythonPortabilityAuthorityImportPolicy:
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        message = f'Expected authority.import_policy table, got {type(raw).__name__}'
        raise TypeError(message)
    row = cast('dict[str, object]', raw)
    return _PythonPortabilityAuthorityImportPolicy(
        disallowed_runtime_modules=require_string_tuple(
            row.get('disallowed_runtime_modules', []),
            field='authority.import_policy.disallowed_runtime_modules',
            dedupe=True,
        ),
        disallowed_stdlib_module_symbols=_as_module_symbol_pairs(
            row.get('disallowed_stdlib_module_symbols', []),
            field='authority.import_policy.disallowed_stdlib_module_symbols',
        ),
        disallowed_backports=require_string_tuple(
            row.get('disallowed_backports', []),
            field='authority.import_policy.disallowed_backports',
            dedupe=True,
        ),
        disallowed_stdlib=require_string_tuple(
            row.get('disallowed_stdlib', []),
            field='authority.import_policy.disallowed_stdlib',
            dedupe=True,
        ),
        script_toml_modules=require_string_tuple(
            row.get('script_toml_modules', []),
            field='authority.import_policy.script_toml_modules',
            dedupe=True,
        ),
    )


def _reject_obsolete_payload_fields(payload: dict[str, object]) -> None:
    if 'governance' in payload:
        raise ValueError(
            'governance.review_window_days is obsolete; remove governance from python '
            'portability authority policy'
        )
    if 'allowed_module_exceptions' in payload:
        raise ValueError('allowed_module_exceptions is obsolete; remove the field entirely')


def _reject_obsolete_authority_fields(row: dict[str, object]) -> None:
    if 'allowed_wrapper_functions' in row:
        raise ValueError(
            'authority.allowed_wrapper_functions is obsolete; remove the field entirely'
        )
    if 'owner_paths' in row:
        raise ValueError(
            'authority.owner_paths is obsolete; derive source paths from canonical_module'
        )


def _parse_authorities(raw: object) -> tuple[_PythonPortabilityAuthority, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected authority list, got {type(raw).__name__}')
    authorities = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected authority list[dict], got {type(item).__name__}')
        row = cast('dict[str, object]', item)
        _reject_obsolete_authority_fields(row)
        authorities.append(
            _PythonPortabilityAuthority(
                name=require_string(row['name'], field='authority.name'),
                authority_kind=_as_authority_kind(row['authority_kind']),
                canonical_module=require_string(
                    row['canonical_module'],
                    field='authority.canonical_module',
                ),
                canonical_symbols=require_string_tuple(
                    row['canonical_symbols'],
                    field='authority.canonical_symbols',
                    dedupe=True,
                ),
                raw_external_dependencies=require_string_tuple(
                    row['raw_external_dependencies'],
                    field='authority.raw_external_dependencies',
                    dedupe=True,
                ),
                import_policy=_parse_import_policy(row.get('import_policy')),
            )
        )
    authority_tuple = tuple(authorities)
    _validate_unique_authorities(authority_tuple)
    return authority_tuple


def _validate_unique_authorities(authorities: tuple[_PythonPortabilityAuthority, ...]) -> None:
    seen_names: set[str] = set()
    seen_targets: set[str] = set()
    seen_raw_dependencies: set[str] = set()
    for authority in authorities:
        if authority.name in seen_names:
            raise ValueError(f'duplicate authority.name {authority.name!r}')
        seen_names.add(authority.name)
        for symbol in authority.canonical_symbols:
            target = f'{authority.canonical_module}.{symbol}'
            if target in seen_targets:
                raise ValueError(f'duplicate canonical target {target!r}')
            seen_targets.add(target)
        if authority.raw_external_dependencies:
            _authority_owner_package(authority)
        for dependency in authority.raw_external_dependencies:
            if dependency in seen_raw_dependencies:
                raise ValueError(f'duplicate raw external dependency {dependency!r}')
            seen_raw_dependencies.add(dependency)


def _canonical_module_names(
    authorities: tuple[_PythonPortabilityAuthority, ...],
) -> tuple[str, ...]:
    modules = []
    seen = set()
    for authority in authorities:
        if authority.authority_kind != 'python_portability':
            continue
        module = authority.canonical_module
        prefix = 'di_effect_core.'
        if not module.startswith(prefix):
            raise ValueError(
                f'python portability authority canonical_module must start with {prefix!r}: {module!r}'
            )
        module_name = module[len(prefix) :]
        if not _DOTTED_MODULE_NAME_RE.fullmatch(module_name):
            raise ValueError(
                'python portability authority canonical_module must end in a snake_case module path: '
                f'{module!r}'
            )
        if module_name in seen:
            raise ValueError(f'duplicate python portability canonical module {module_name!r}')
        modules.append(module_name)
        seen.add(module_name)
    return tuple(modules)


def _authority_owner_package(authority: _PythonPortabilityAuthority) -> str:
    if authority.authority_kind != 'python_portability':
        message = (
            'authority.raw_external_dependencies is only supported for python portability '
            f'authorities: {authority.name!r}'
        )
        raise ValueError(message)
    if not authority.canonical_module.startswith(_PORTABILITY_PACKAGE_MODULE_PREFIX):
        message = (
            'python portability authority canonical_module must start with '
            f'{_PORTABILITY_PACKAGE_MODULE_PREFIX!r}: {authority.canonical_module!r}'
        )
        raise ValueError(message)
    return _PORTABILITY_PACKAGE_NAME


def _canonical_source_path(authority: _PythonPortabilityAuthority) -> str:
    module = authority.canonical_module
    if not module.startswith(_PORTABILITY_PACKAGE_MODULE_PREFIX):
        raise ValueError(
            'python portability authority canonical_module must start with '
            f'{_PORTABILITY_PACKAGE_MODULE_PREFIX!r}: {module!r}'
        )
    module_name = module[len(_PORTABILITY_PACKAGE_MODULE_PREFIX) :]
    if not _DOTTED_MODULE_NAME_RE.fullmatch(module_name):
        raise ValueError(
            'python portability authority canonical_module must end in a snake_case module path: '
            f'{module!r}'
        )
    return '{}/{}.py'.format(_PORTABILITY_SRC_ROOT, module.replace('.', '/'))


def _flatten_external_dependency_ownership(
    authorities: tuple[_PythonPortabilityAuthority, ...],
) -> dict[str, tuple[str, str]]:
    ownership = {}
    for authority in authorities:
        if not authority.raw_external_dependencies:
            continue
        owner_package = _authority_owner_package(authority)
        for dependency in authority.raw_external_dependencies:
            ownership[dependency] = (owner_package, authority.name)
    return ownership


def _canonical_source_paths(
    authorities: tuple[_PythonPortabilityAuthority, ...],
) -> tuple[str, ...]:
    paths = []
    seen = set()
    for authority in authorities:
        if authority.authority_kind != 'python_portability':
            continue
        path = _canonical_source_path(authority)
        if path in seen:
            raise ValueError(f'duplicate python portability canonical source path {path!r}')
        paths.append(path)
        seen.add(path)
    return tuple(paths)


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    _reject_obsolete_payload_fields(payload)

    module_globals = namespace
    runtime = _parse_runtime_policy(payload.get('runtime'))
    module_globals['PYTHON_PORTABILITY_RUNTIME_FLOOR'] = runtime.floor
    module_globals['PYTHON_PORTABILITY_RUNTIME_DEFAULT'] = runtime.default
    module_globals['PYTHON_PORTABILITY_RUNTIME_PORTABILITY_LANES'] = runtime.portability_lanes
    module_globals['PYTHON_PORTABILITY_RUNTIME_TOOL_TARGETS'] = runtime.tool_targets

    scan = cast('dict[str, object]', payload['scan'])
    module_globals['PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS'] = require_string_tuple(
        scan['roots'],
        field='scan.roots',
        normalize_paths=True,
        dedupe=True,
    )
    module_globals['PYTHON_PORTABILITY_AUTHORITY_SCAN_SUFFIXES'] = require_string_tuple(
        scan['suffixes'],
        field='scan.suffixes',
        dedupe=True,
    )
    module_globals['PYTHON_PORTABILITY_AUTHORITY_EXCLUDE_PATHS'] = require_string_tuple(
        scan['exclude_paths'],
        field='scan.exclude_paths',
        normalize_paths=True,
        dedupe=True,
    )

    authorities = _parse_authorities(payload.get('authority', []))
    module_globals['PYTHON_PORTABILITY_AUTHORITIES'] = authorities
    module_globals['PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES'] = _canonical_module_names(
        authorities
    )
    module_globals['PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS'] = _canonical_source_paths(
        authorities
    )
    module_globals['PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP'] = (
        _flatten_external_dependency_ownership(authorities)
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=_PYTHON_PORTABILITY_AUTHORITY_POLICY_ENV,
    default_rel=_PYTHON_PORTABILITY_AUTHORITY_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)

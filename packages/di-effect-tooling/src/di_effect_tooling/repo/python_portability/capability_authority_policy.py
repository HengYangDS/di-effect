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
from typing import Dict
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PythonPortabilityAuthorityImportPolicy:
    """Canonical import-governance coverage for one python portability capability."""

    disallowed_runtime_modules: Tuple[str, ...]
    disallowed_stdlib_module_symbols: Tuple[Tuple[str, str], ...]
    disallowed_backports: Tuple[str, ...]
    disallowed_stdlib: Tuple[str, ...]
    script_toml_modules: Tuple[str, ...]


@frozen
class _PythonPortabilityAuthority:
    """Canonical authority contract for one python portability capability."""

    name: str
    authority_kind: str
    canonical_module: str
    canonical_symbols: Tuple[str, ...]
    raw_external_dependencies: Tuple[str, ...]
    import_policy: _PythonPortabilityAuthorityImportPolicy


def _as_module_symbol_pairs(raw: object, *, field: str) -> Tuple[Tuple[str, str], ...]:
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
    row = cast(Dict[str, object], raw)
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


def _reject_obsolete_payload_fields(payload: Dict[str, object]) -> None:
    if 'governance' in payload:
        raise ValueError(
            'governance.review_window_days is obsolete; remove governance from python '
            'portability authority policy'
        )
    if 'allowed_module_exceptions' in payload:
        raise ValueError('allowed_module_exceptions is obsolete; remove the field entirely')


def _reject_obsolete_authority_fields(row: Dict[str, object]) -> None:
    if 'allowed_wrapper_functions' in row:
        raise ValueError(
            'authority.allowed_wrapper_functions is obsolete; remove the field entirely'
        )
    if 'owner_paths' in row:
        raise ValueError(
            'authority.owner_paths is obsolete; derive source paths from canonical_module'
        )


def _parse_authorities(raw: object) -> Tuple[_PythonPortabilityAuthority, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected authority list, got {type(raw).__name__}')
    authorities = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected authority list[dict], got {type(item).__name__}')
        row = cast(Dict[str, object], item)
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


def _validate_unique_authorities(authorities: Tuple[_PythonPortabilityAuthority, ...]) -> None:
    seen_names: Set[str] = set()
    seen_targets: Set[str] = set()
    seen_raw_dependencies: Set[str] = set()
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
    authorities: Tuple[_PythonPortabilityAuthority, ...],
) -> Tuple[str, ...]:
    modules = []
    seen = set()
    for authority in authorities:
        if authority.authority_kind != 'python_portability':
            continue
        module = authority.canonical_module
        prefix = 'di_effect_compat.'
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
    authorities: Tuple[_PythonPortabilityAuthority, ...],
) -> Dict[str, Tuple[str, str]]:
    ownership = {}
    for authority in authorities:
        if not authority.raw_external_dependencies:
            continue
        owner_package = _authority_owner_package(authority)
        for dependency in authority.raw_external_dependencies:
            ownership[dependency] = (owner_package, authority.name)
    return ownership


def _canonical_source_paths(
    authorities: Tuple[_PythonPortabilityAuthority, ...],
) -> Tuple[str, ...]:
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


def _apply_payload(namespace: Dict[str, object], payload: dict) -> None:
    _reject_obsolete_payload_fields(payload)

    module_globals = namespace
    scan = cast(Dict[str, object], payload['scan'])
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

    authorities = _parse_authorities(payload['authority'])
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


def _load_default_policy_values() -> Dict[str, object]:
    values: Dict[str, object] = {}
    _apply_payload(
        values,
        load_toml_policy_strict(
            env_key=_PYTHON_PORTABILITY_AUTHORITY_POLICY_ENV,
            default_rel=_PYTHON_PORTABILITY_AUTHORITY_POLICY_DEFAULT_PATH,
        ),
    )
    return values


# ============================================================================
# Module State
# ============================================================================

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS',
    'PYTHON_PORTABILITY_AUTHORITY_SCAN_SUFFIXES',
    'PYTHON_PORTABILITY_AUTHORITY_EXCLUDE_PATHS',
    'PYTHON_PORTABILITY_AUTHORITIES',
    'PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES',
    'PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS',
    'PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP',
)
_PYTHON_PORTABILITY_AUTHORITY_POLICY_ENV = 'DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH'
_PYTHON_PORTABILITY_AUTHORITY_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/python_portability_authority.toml'
)
PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH = (
    _PYTHON_PORTABILITY_AUTHORITY_POLICY_DEFAULT_PATH.as_posix()
)
_PORTABILITY_PACKAGE_MODULE_PREFIX = 'di_effect_compat.'
_PORTABILITY_PACKAGE_NAME = 'di-effect-compat'
_PORTABILITY_SRC_ROOT = 'packages/di-effect-compat/src'
_AUTHORITY_KINDS = frozenset({'python_portability', 'stdlib_same_name'})
_DOTTED_MODULE_NAME_RE = re.compile(r'^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$')
PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS: Tuple[str, ...]
PYTHON_PORTABILITY_AUTHORITY_SCAN_SUFFIXES: Tuple[str, ...]
PYTHON_PORTABILITY_AUTHORITY_EXCLUDE_PATHS: Tuple[str, ...]
PYTHON_PORTABILITY_AUTHORITIES: 'Tuple[_PythonPortabilityAuthority, ...]'
PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES: Tuple[str, ...]
PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS: Tuple[str, ...]
PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP: 'Dict[str, Tuple[str, str]]'
_BOUND_POLICY_VALUES = bind_lazy_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    values_loader=_load_default_policy_values,
)

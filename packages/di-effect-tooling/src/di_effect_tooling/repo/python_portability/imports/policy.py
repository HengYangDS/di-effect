"""Portability-import policy derived state.

Responsibility: Build shared derived constants for portability-import governance.
Usage: import canonical portability-import state from repo policy and runtime modules.
Boundary: Pure policy/state derivation only; no repo scanning, CLI, or cache mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from typing import Protocol
from typing import cast

from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITIES,
)
from di_effect_tooling.repo.python_portability.imports.cache_inputs import CACHE_ENV
from di_effect_tooling.repo.python_portability.imports.cache_inputs import CACHE_PATH_ENV
from di_effect_tooling.repo.python_portability.imports.cache_inputs import CACHE_VERSION
from di_effect_tooling.repo.python_portability.imports.cache_inputs import DEFAULT_CACHE_PATH
from di_effect_tooling.repo.python_portability.imports.cache_inputs import (
    PORTABILITY_IMPORT_CACHE_INPUT_PATHS,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULTS: RuntimeNamespace | None = None
PYTHON_PORTABILITY_IMPORT_EXTRA_ROOTS = ('examples', 'tools')

# ============================================================================
# Private Helpers
# ============================================================================


class _PortabilityImportPolicyLike(Protocol):
    disallowed_runtime_modules: tuple[str, ...]
    disallowed_stdlib_module_symbols: tuple[tuple[str, str], ...]
    disallowed_backports: tuple[str, ...]
    disallowed_stdlib: tuple[str, ...]
    script_toml_modules: tuple[str, ...]


class _PortabilityAuthorityLike(Protocol):
    authority_kind: str
    canonical_module: str
    import_policy: _PortabilityImportPolicyLike


def _unique_strings(values: Iterable[str]) -> tuple[str, ...]:
    items = []
    seen = set()
    for raw in values:
        value = str(raw).strip()
        if not value or value in seen:
            continue
        items.append(value)
        seen.add(value)
    return tuple(items)


def _unique_pairs(values: Iterable[tuple[str, str]]) -> tuple[tuple[str, str], ...]:
    items = []
    seen = set()
    for raw_module, raw_symbol in values:
        module = str(raw_module).strip()
        symbol = str(raw_symbol).strip()
        pair = (module, symbol)
        if not module or not symbol or pair in seen:
            continue
        items.append(pair)
        seen.add(pair)
    return tuple(items)


def _all_authorities() -> tuple[_PortabilityAuthorityLike, ...]:
    return cast(tuple[_PortabilityAuthorityLike, ...], PYTHON_PORTABILITY_AUTHORITIES)


def _portability_authorities() -> tuple[_PortabilityAuthorityLike, ...]:
    return tuple(
        authority
        for authority in _all_authorities()
        if authority.authority_kind == 'python_portability'
    )


def _stdlib_same_name_modules() -> set[str]:
    return set(
        _unique_strings(
            authority.canonical_module
            for authority in _all_authorities()
            if authority.authority_kind == 'stdlib_same_name'
        )
    )


def _flat_compat_module_names() -> set[str]:
    modules = set(_stdlib_same_name_modules())
    prefix = 'di_effect_foundation.stdlib.'
    modules.update(
        _unique_strings(
            authority.canonical_module[len(prefix) :].split('.', 1)[0]
            for authority in _portability_authorities()
            if authority.canonical_module.startswith(prefix)
        )
    )
    return modules


def _portability_runtime_modules() -> tuple[str, ...]:
    return _unique_strings(
        module
        for authority in _portability_authorities()
        for module in authority.import_policy.disallowed_runtime_modules
    )


def _portability_stdlib_modules() -> tuple[str, ...]:
    return _unique_strings(
        module
        for authority in _portability_authorities()
        for module in authority.import_policy.disallowed_stdlib
    )


def _portability_backports() -> tuple[str, ...]:
    return _unique_strings(
        module
        for authority in _portability_authorities()
        for module in authority.import_policy.disallowed_backports
    )


def _portability_stdlib_module_symbols() -> tuple[tuple[str, str], ...]:
    return _unique_pairs(
        pair
        for authority in _portability_authorities()
        for pair in authority.import_policy.disallowed_stdlib_module_symbols
    )


def _script_toml_modules() -> tuple[str, ...]:
    return _unique_strings(
        module
        for authority in _portability_authorities()
        for module in authority.import_policy.script_toml_modules
    )


def _build_stdlib_symbol_map() -> dict[str, tuple[str, ...]]:
    grouped: dict[str, list[str]] = {}
    for module, symbol in _DISALLOWED_STDLIB_MODULE_SYMBOLS:
        grouped.setdefault(module, []).append(symbol)
    return {module: tuple(symbols) for module, symbols in grouped.items()}


def _module_import_hints(module: str) -> tuple[str, ...]:
    hints = [f'import {module}', f'from {module} import']
    if '.' in module:
        parent = module.rsplit('.', 1)[0]
        hints.append(f'from {parent} import')
    return tuple(hints)


def _build_import_text_scan_hints() -> tuple[str, ...]:
    modules: set[str] = {'di_effect_foundation'}
    if _TYPING_BACKPORT_CANONICAL_MODULE:
        modules.add(_TYPING_BACKPORT_CANONICAL_MODULE)
    modules.update(_DISALLOWED_RUNTIME_MODULES)
    modules.update(_DISALLOWED_BACKPORTS)
    modules.update(_DISALLOWED_STDLIB)
    modules.update(_SCRIPT_TOML_MODULES)
    modules.update(module for module, _ in _DISALLOWED_STDLIB_MODULE_SYMBOLS)
    modules.update(f'di_effect_foundation.{module}' for module in _DISALLOWED_MODULES)

    hints: set[str] = set()
    for module in modules:
        hints.update(_module_import_hints(module))
    return tuple(sorted(hints))


# ============================================================================
# Module State
# ============================================================================

_DISALLOWED_MODULES = _flat_compat_module_names()
_DISALLOWED_RUNTIME_MODULES = _portability_runtime_modules()
_DISALLOWED_STDLIB_MODULE_SYMBOLS = _portability_stdlib_module_symbols()
_DISALLOWED_TYPING_SYMBOLS: set[str] = set()
_DISALLOWED_BACKPORTS = _portability_backports()
_DISALLOWED_STDLIB = _portability_stdlib_modules()
_TYPING_BACKPORT_CANONICAL_MODULE = ''
_REQUIRED_TYPING_BACKPORT_DEPENDENCY = ''
_REQUIRED_TYPING_EXTENSIONS_DEPENDENCY = _REQUIRED_TYPING_BACKPORT_DEPENDENCY
_SCRIPT_TOML_MODULES = _script_toml_modules()
_DISALLOWED_STDLIB_SYMBOL_MAP = _build_stdlib_symbol_map()
_IMPORT_TEXT_SCAN_HINTS = _build_import_text_scan_hints()
_TYPING_IMPORT_TEXT_SCAN_HINTS = _module_import_hints('typing')
_TYPING_EXTENSIONS_IMPORT_TEXT_SCAN_HINTS: tuple[str, ...] = ()
_DISALLOWED_TYPING_SYMBOL_TEXT_HINTS = tuple(
    sorted({'from typing import *', *_DISALLOWED_TYPING_SYMBOLS})
)
DEFAULTS = RuntimeNamespace(
    cache_env=CACHE_ENV,
    cache_path_env=CACHE_PATH_ENV,
    cache_version=CACHE_VERSION,
    default_cache_path=DEFAULT_CACHE_PATH,
    disallowed_modules=_DISALLOWED_MODULES,
    disallowed_runtime_modules=_DISALLOWED_RUNTIME_MODULES,
    disallowed_stdlib_module_symbols=_DISALLOWED_STDLIB_MODULE_SYMBOLS,
    disallowed_typing_symbols=_DISALLOWED_TYPING_SYMBOLS,
    disallowed_backports=_DISALLOWED_BACKPORTS,
    disallowed_stdlib=_DISALLOWED_STDLIB,
    typing_backport_canonical_module=_TYPING_BACKPORT_CANONICAL_MODULE,
    required_typing_backport_dependency=_REQUIRED_TYPING_BACKPORT_DEPENDENCY,
    required_typing_extensions_dependency=_REQUIRED_TYPING_EXTENSIONS_DEPENDENCY,
    script_toml_modules=_SCRIPT_TOML_MODULES,
    extra_paths=PYTHON_PORTABILITY_IMPORT_EXTRA_ROOTS,
    disallowed_stdlib_symbol_map=_DISALLOWED_STDLIB_SYMBOL_MAP,
    import_text_scan_hints=_IMPORT_TEXT_SCAN_HINTS,
    typing_import_text_scan_hints=_TYPING_IMPORT_TEXT_SCAN_HINTS,
    typing_extensions_import_text_scan_hints=_TYPING_EXTENSIONS_IMPORT_TEXT_SCAN_HINTS,
    disallowed_typing_symbol_text_hints=_DISALLOWED_TYPING_SYMBOL_TEXT_HINTS,
    portability_import_cache_input_paths=PORTABILITY_IMPORT_CACHE_INPUT_PATHS,
)

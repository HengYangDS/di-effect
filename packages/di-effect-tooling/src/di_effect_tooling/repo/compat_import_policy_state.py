"""Compat-import policy derived state.

Responsibility: Build shared derived constants for compat-import governance.
Usage: Import canonical compat-import state from repo policy and check modules.
Boundary: Pure policy/state derivation only; no repo scanning, CLI, or cache mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Set
from typing import Tuple
from typing import cast

from typing_extensions import Protocol

from di_effect_tooling.repo.compat_capability_authority_policy import COMPAT_CAPABILITY_AUTHORITIES
from di_effect_tooling.repo.compat_capability_authority_policy import (
    COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH,
)
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_EXTRA_ROOTS
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_POLICY_PATH
from di_effect_tooling.repo.py36_compat_policy import PY36_COMPAT_TYPING_BACKPORT_POLICY

# ============================================================================
# Private Helpers
# ============================================================================


class _CompatImportPolicyLike(Protocol):
    """Structural view of authority import-policy data used by this module.

    Attributes:
        disallowed_runtime_modules (Tuple[str, ...]): Raw runtime modules blocked by compat policy.
        disallowed_stdlib_module_symbols (Tuple[Tuple[str, str], ...]): Raw stdlib module-symbol
            bans declared by compat policy.
        disallowed_backports (Tuple[str, ...]): Raw backport modules blocked by compat policy.
        disallowed_stdlib (Tuple[str, ...]): Raw stdlib modules blocked by compat policy.
        script_toml_modules (Tuple[str, ...]): TOML parser modules blocked in governed scripts.
    """

    disallowed_runtime_modules: Tuple[str, ...]
    disallowed_stdlib_module_symbols: Tuple[Tuple[str, str], ...]
    disallowed_backports: Tuple[str, ...]
    disallowed_stdlib: Tuple[str, ...]
    script_toml_modules: Tuple[str, ...]


class _CompatAuthorityLike(Protocol):
    """Structural view of compatibility authorities used by derived state.

    Attributes:
        authority_kind (str): Authority class used for filtering compat-owned surfaces.
        canonical_module (str): Canonical import module for the governed authority.
        import_policy (_CompatImportPolicyLike): Import-policy coverage owned by the authority.
    """

    authority_kind: str
    canonical_module: str
    import_policy: _CompatImportPolicyLike


def _unique_strings(values: Iterable[str]) -> Tuple[str, ...]:
    """Return unique non-empty strings in first-seen order.

    Args:
        values (Iterable[str]): Candidate strings to normalize and deduplicate.

    Returns:
        Tuple[str, ...]: Ordered unique non-empty strings.
    """
    items = []
    seen = set()
    for raw in values:
        value = str(raw).strip()
        if not value or value in seen:
            continue
        items.append(value)
        seen.add(value)
    return tuple(items)


def _unique_pairs(values: Iterable[Tuple[str, str]]) -> Tuple[Tuple[str, str], ...]:
    """Return unique non-empty string pairs in first-seen order.

    Args:
        values (Iterable[Tuple[str, str]]): Candidate module-symbol pairs.

    Returns:
        Tuple[Tuple[str, str], ...]: Ordered unique non-empty pairs.
    """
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


def _all_authorities() -> Tuple[_CompatAuthorityLike, ...]:
    """Return all canonical compatibility authorities.

    Returns:
        Tuple[_CompatAuthorityLike, ...]: Canonical authority rows from the policy payload.
    """
    return cast(Tuple[_CompatAuthorityLike, ...], COMPAT_CAPABILITY_AUTHORITIES)


def _compat_authorities() -> Tuple[_CompatAuthorityLike, ...]:
    """Return authorities that own canonical compatibility wrappers.

    Returns:
        Tuple[_CompatAuthorityLike, ...]: Compat authority rows from the policy payload.
    """
    return tuple(
        authority for authority in _all_authorities() if authority.authority_kind == 'compat'
    )


def _stdlib_same_name_modules() -> Set[str]:
    """Return compat module names that must not exist as same-name shims.

    Returns:
        Set[str]: Compat module names reserved as stdlib same-name wrappers.
    """
    return set(
        _unique_strings(
            authority.canonical_module
            for authority in _all_authorities()
            if authority.authority_kind == 'stdlib_same_name'
        )
    )


def _compat_runtime_modules() -> Tuple[str, ...]:
    """Return raw runtime modules banned by compat authorities.

    Returns:
        Tuple[str, ...]: Runtime module names disallowed by compat policy.
    """
    return _unique_strings(
        module
        for authority in _compat_authorities()
        for module in authority.import_policy.disallowed_runtime_modules
    )


def _compat_stdlib_modules() -> Tuple[str, ...]:
    """Return raw stdlib modules banned by compat authorities.

    Returns:
        Tuple[str, ...]: Stdlib module names disallowed by compat policy.
    """
    return _unique_strings(
        module
        for authority in _compat_authorities()
        for module in authority.import_policy.disallowed_stdlib
    )


def _compat_backports() -> Tuple[str, ...]:
    """Return raw backport modules banned by compat authorities.

    Returns:
        Tuple[str, ...]: Backport module names disallowed by compat policy.
    """
    return _unique_strings(
        module
        for authority in _compat_authorities()
        for module in authority.import_policy.disallowed_backports
    )


def _compat_stdlib_module_symbols() -> Tuple[Tuple[str, str], ...]:
    """Return raw stdlib module-symbol bans from compat authorities.

    Returns:
        Tuple[Tuple[str, str], ...]: Module-symbol bans declared by compat policy.
    """
    return _unique_pairs(
        pair
        for authority in _compat_authorities()
        for pair in authority.import_policy.disallowed_stdlib_module_symbols
    )


def _script_toml_modules() -> Tuple[str, ...]:
    """Return script-scope TOML parser modules banned by compat authorities.

    Returns:
        Tuple[str, ...]: TOML-related modules disallowed in governed scripts.
    """
    return _unique_strings(
        module
        for authority in _compat_authorities()
        for module in authority.import_policy.script_toml_modules
    )


def _build_stdlib_symbol_map() -> Dict[str, Tuple[str, ...]]:
    """Return disallowed stdlib symbols keyed by module name.

    Returns:
        Dict[str, Tuple[str, ...]]: Disallowed symbol names grouped by module.
    """
    grouped: Dict[str, List[str]] = {}
    for module, symbol in DISALLOWED_STDLIB_MODULE_SYMBOLS:
        grouped.setdefault(module, []).append(symbol)
    return {module: tuple(symbols) for module, symbols in grouped.items()}


def _module_import_hints(module: str) -> Tuple[str, ...]:
    """Return text hints that look like one import statement for module.

    Args:
        module (str): Dotted module path to model as import text.

    Returns:
        Tuple[str, ...]: Import-shaped text fragments for quick source scans.
    """
    hints = [f'import {module}', f'from {module} import']
    if '.' in module:
        parent = module.rsplit('.', 1)[0]
        hints.append(f'from {parent} import')
    return tuple(hints)


def _build_import_text_scan_hints() -> Tuple[str, ...]:
    """Return import-shaped source-text tokens that imply compat scanning.

    Returns:
        Tuple[str, ...]: Sorted import-text hints derived from compat policy.
    """
    modules: Set[str] = {'di_effect_compat'}
    if TYPING_BACKPORT_CANONICAL_MODULE:
        modules.add(TYPING_BACKPORT_CANONICAL_MODULE)
    modules.update(DISALLOWED_MODULES)
    modules.update(DISALLOWED_RUNTIME_MODULES)
    modules.update(DISALLOWED_BACKPORTS)
    modules.update(DISALLOWED_STDLIB)
    modules.update(SCRIPT_TOML_MODULES)
    modules.update(module for module, _ in DISALLOWED_STDLIB_MODULE_SYMBOLS)
    modules.update(f'di_effect_compat.{module}' for module in DISALLOWED_MODULES)

    hints: Set[str] = set()
    for module in modules:
        hints.update(_module_import_hints(module))
    return tuple(sorted(hints))


# ============================================================================
# Module State
# ============================================================================

CACHE_ENV = 'DI_EFFECT_COMPAT_IMPORTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_COMPAT_IMPORTS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/compat_imports.json')

DISALLOWED_MODULES = _stdlib_same_name_modules()
DISALLOWED_RUNTIME_MODULES = _compat_runtime_modules()
DISALLOWED_STDLIB_MODULE_SYMBOLS = _compat_stdlib_module_symbols()
DISALLOWED_TYPING_SYMBOLS = set(
    _unique_strings(PY36_COMPAT_TYPING_BACKPORT_POLICY.disallowed_stdlib_symbols)
)
DISALLOWED_BACKPORTS = _compat_backports()
DISALLOWED_STDLIB = _compat_stdlib_modules()
TYPING_BACKPORT_CANONICAL_MODULE = str(PY36_COMPAT_TYPING_BACKPORT_POLICY.canonical_module).strip()
REQUIRED_TYPING_BACKPORT_DEPENDENCY = str(
    PY36_COMPAT_TYPING_BACKPORT_POLICY.required_dependency
).strip()
REQUIRED_TYPING_EXTENSIONS_DEPENDENCY = REQUIRED_TYPING_BACKPORT_DEPENDENCY
SCRIPT_TOML_MODULES = _script_toml_modules()
EXTRA_PATHS = PY36_COMPAT_EXTRA_ROOTS
DISALLOWED_STDLIB_SYMBOL_MAP = _build_stdlib_symbol_map()
IMPORT_TEXT_SCAN_HINTS = _build_import_text_scan_hints()
TYPING_IMPORT_TEXT_SCAN_HINTS = _module_import_hints('typing')
TYPING_EXTENSIONS_IMPORT_TEXT_SCAN_HINTS = _module_import_hints(TYPING_BACKPORT_CANONICAL_MODULE)
DISALLOWED_TYPING_SYMBOL_TEXT_HINTS = tuple(
    sorted({'from typing import *', *DISALLOWED_TYPING_SYMBOLS})
)
COMPAT_IMPORT_CACHE_INPUT_PATHS = (
    Path(COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH),
    Path(PY36_COMPAT_POLICY_PATH),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py'),
    Path('packages/di-effect-stdlib/src/di_effect_stdlib/io/text.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/packaging/project_dependencies.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/packaging/pyproject_io.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/packages.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/py36_compat_policy.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_scan.py'),
)

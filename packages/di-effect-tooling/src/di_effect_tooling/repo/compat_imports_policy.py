"""Compat import policy helpers.

Responsibility: Load compat import governance rules from policy TOML.
Usage: Import constants in compat import checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'COMPAT_IMPORTS_BACKPORT_IMPORT_PATTERN',
    'COMPAT_IMPORTS_DISALLOWED_BACKPORTS',
    'COMPAT_IMPORTS_DISALLOWED_DOT_PATTERN',
    'COMPAT_IMPORTS_DISALLOWED_MODULES',
    'COMPAT_IMPORTS_DISALLOWED_STDLIB',
    'COMPAT_IMPORTS_EXTRA_PATHS',
    'COMPAT_IMPORTS_IMPORT_LINE_PATTERN',
    'COMPAT_IMPORTS_POLICY_DEFAULT_PATH',
    'COMPAT_IMPORTS_POLICY_ENV',
    'COMPAT_IMPORTS_POLICY_PATH',
    'COMPAT_IMPORTS_SCRIPT_TOML_IMPORT_PATTERN',
    'COMPAT_IMPORTS_SCRIPT_TOML_MODULES',
    'COMPAT_IMPORTS_STDLIB_IMPORT_PATTERN',
]

# ============================================================================
# Types and Constants
# ============================================================================

COMPAT_IMPORTS_POLICY_ENV = 'DI_EFFECT_COMPAT_IMPORTS_POLICY_PATH'
COMPAT_IMPORTS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/compat_imports.toml')
COMPAT_IMPORTS_POLICY_PATH = COMPAT_IMPORTS_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_EXTRA_PATHS = ()
_DEFAULT_DISALLOWED_MODULES = ()
_DEFAULT_DISALLOWED_BACKPORTS = ()
_DEFAULT_DISALLOWED_STDLIB = ()
_DEFAULT_SCRIPT_TOML_MODULES = ()

_IMPORT_LINE_PATTERN_SRC = r'^\s*from\s+di_effect_compat\s+import\s+(.+)$'

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        fallback (Sequence[str]): Fallback tuple source.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _compile_import_module_pattern(modules: Sequence[str]) -> Pattern[str]:
    """Compile a generic import-module block pattern.

    Args:
        modules (Sequence[str]): Module names to block.

    Returns:
        Pattern[str]: Compiled regex pattern.
    """
    escaped = '|'.join(re.escape(item) for item in modules if item)
    return re.compile(r'^\s*(from|import)\s+({0})(\s+|\.|$)'.format(escaped))


def _compile_disallowed_dot_pattern(modules: Sequence[str]) -> Pattern[str]:
    """Compile blocked ``di_effect_compat.<name>`` path regex.

    Args:
        modules (Sequence[str]): Blocked compat submodule names.

    Returns:
        Pattern[str]: Compiled regex pattern.
    """
    escaped = '|'.join(re.escape(item) for item in modules if item)
    return re.compile(r'di_effect_compat\.(%s)\b' % escaped)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global COMPAT_IMPORTS_EXTRA_PATHS  # noqa: PLW0603
    global COMPAT_IMPORTS_DISALLOWED_MODULES  # noqa: PLW0603
    global COMPAT_IMPORTS_DISALLOWED_BACKPORTS  # noqa: PLW0603
    global COMPAT_IMPORTS_DISALLOWED_STDLIB  # noqa: PLW0603
    global COMPAT_IMPORTS_SCRIPT_TOML_MODULES  # noqa: PLW0603
    global COMPAT_IMPORTS_DISALLOWED_DOT_PATTERN  # noqa: PLW0603
    global COMPAT_IMPORTS_BACKPORT_IMPORT_PATTERN  # noqa: PLW0603
    global COMPAT_IMPORTS_STDLIB_IMPORT_PATTERN  # noqa: PLW0603
    global COMPAT_IMPORTS_SCRIPT_TOML_IMPORT_PATTERN  # noqa: PLW0603

    scan = payload.get('scan')
    if isinstance(scan, dict):
        COMPAT_IMPORTS_EXTRA_PATHS = _as_string_tuple(
            scan.get('extra_paths'),
            fallback=_DEFAULT_EXTRA_PATHS,
        )

    rules = payload.get('rules')
    if isinstance(rules, dict):
        COMPAT_IMPORTS_DISALLOWED_MODULES = _as_string_tuple(
            rules.get('disallowed_modules'),
            fallback=_DEFAULT_DISALLOWED_MODULES,
        )
        COMPAT_IMPORTS_DISALLOWED_BACKPORTS = _as_string_tuple(
            rules.get('disallowed_backports'),
            fallback=_DEFAULT_DISALLOWED_BACKPORTS,
        )
        COMPAT_IMPORTS_DISALLOWED_STDLIB = _as_string_tuple(
            rules.get('disallowed_stdlib'),
            fallback=_DEFAULT_DISALLOWED_STDLIB,
        )
        COMPAT_IMPORTS_SCRIPT_TOML_MODULES = _as_string_tuple(
            rules.get('script_toml_modules'),
            fallback=_DEFAULT_SCRIPT_TOML_MODULES,
        )

    COMPAT_IMPORTS_DISALLOWED_DOT_PATTERN = _compile_disallowed_dot_pattern(
        COMPAT_IMPORTS_DISALLOWED_MODULES
    )
    COMPAT_IMPORTS_BACKPORT_IMPORT_PATTERN = _compile_import_module_pattern(
        COMPAT_IMPORTS_DISALLOWED_BACKPORTS
    )
    COMPAT_IMPORTS_STDLIB_IMPORT_PATTERN = _compile_import_module_pattern(
        COMPAT_IMPORTS_DISALLOWED_STDLIB
    )
    COMPAT_IMPORTS_SCRIPT_TOML_IMPORT_PATTERN = _compile_import_module_pattern(
        COMPAT_IMPORTS_SCRIPT_TOML_MODULES
    )


# ============================================================================
# Module State
# ============================================================================

COMPAT_IMPORTS_EXTRA_PATHS = tuple(_DEFAULT_EXTRA_PATHS)
COMPAT_IMPORTS_DISALLOWED_MODULES = tuple(_DEFAULT_DISALLOWED_MODULES)
COMPAT_IMPORTS_DISALLOWED_BACKPORTS = tuple(_DEFAULT_DISALLOWED_BACKPORTS)
COMPAT_IMPORTS_DISALLOWED_STDLIB = tuple(_DEFAULT_DISALLOWED_STDLIB)
COMPAT_IMPORTS_SCRIPT_TOML_MODULES = tuple(_DEFAULT_SCRIPT_TOML_MODULES)

COMPAT_IMPORTS_IMPORT_LINE_PATTERN = re.compile(_IMPORT_LINE_PATTERN_SRC)
COMPAT_IMPORTS_DISALLOWED_DOT_PATTERN = _compile_disallowed_dot_pattern(
    COMPAT_IMPORTS_DISALLOWED_MODULES
)
COMPAT_IMPORTS_BACKPORT_IMPORT_PATTERN = _compile_import_module_pattern(
    COMPAT_IMPORTS_DISALLOWED_BACKPORTS
)
COMPAT_IMPORTS_STDLIB_IMPORT_PATTERN = _compile_import_module_pattern(
    COMPAT_IMPORTS_DISALLOWED_STDLIB
)
COMPAT_IMPORTS_SCRIPT_TOML_IMPORT_PATTERN = _compile_import_module_pattern(
    COMPAT_IMPORTS_SCRIPT_TOML_MODULES
)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=COMPAT_IMPORTS_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_EXTRA_PATHS = COMPAT_IMPORTS_EXTRA_PATHS
_DEFAULT_DISALLOWED_MODULES = COMPAT_IMPORTS_DISALLOWED_MODULES
_DEFAULT_DISALLOWED_BACKPORTS = COMPAT_IMPORTS_DISALLOWED_BACKPORTS
_DEFAULT_DISALLOWED_STDLIB = COMPAT_IMPORTS_DISALLOWED_STDLIB
_DEFAULT_SCRIPT_TOML_MODULES = COMPAT_IMPORTS_SCRIPT_TOML_MODULES

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=COMPAT_IMPORTS_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)

"""Compat import policy helpers.

Responsibility: Load compat import governance rules from policy TOML.
Usage: Import constants in compat import checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Pattern
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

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

_IMPORT_LINE_PATTERN_SRC = r'^\s*from\s+di_effect_compat\s+import\s+(.+)$'

COMPAT_IMPORTS_EXTRA_PATHS: object
COMPAT_IMPORTS_DISALLOWED_MODULES: object
COMPAT_IMPORTS_DISALLOWED_BACKPORTS: object
COMPAT_IMPORTS_DISALLOWED_STDLIB: object
COMPAT_IMPORTS_SCRIPT_TOML_MODULES: object
COMPAT_IMPORTS_DISALLOWED_DOT_PATTERN: object
COMPAT_IMPORTS_BACKPORT_IMPORT_PATTERN: object
COMPAT_IMPORTS_STDLIB_IMPORT_PATTERN: object
COMPAT_IMPORTS_SCRIPT_TOML_IMPORT_PATTERN: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _compile_import_module_pattern(modules: Tuple[str, ...]) -> Pattern[str]:
    escaped = '|'.join(re.escape(item) for item in modules if item)
    if not escaped:
        return re.compile(r'$.')
    return re.compile(r'^\s*(from|import)\s+({0})(\s+|\.|$)'.format(escaped))


def _compile_disallowed_dot_pattern(modules: Tuple[str, ...]) -> Pattern[str]:
    escaped = '|'.join(re.escape(item) for item in modules if item)
    if not escaped:
        return re.compile(r'$.')
    return re.compile(r'di_effect_compat\.(%s)\b' % escaped)


def _apply_payload(payload: dict) -> None:
    global COMPAT_IMPORTS_EXTRA_PATHS  # noqa: PLW0603
    global COMPAT_IMPORTS_DISALLOWED_MODULES  # noqa: PLW0603
    global COMPAT_IMPORTS_DISALLOWED_BACKPORTS  # noqa: PLW0603
    global COMPAT_IMPORTS_DISALLOWED_STDLIB  # noqa: PLW0603
    global COMPAT_IMPORTS_SCRIPT_TOML_MODULES  # noqa: PLW0603
    global COMPAT_IMPORTS_DISALLOWED_DOT_PATTERN  # noqa: PLW0603
    global COMPAT_IMPORTS_BACKPORT_IMPORT_PATTERN  # noqa: PLW0603
    global COMPAT_IMPORTS_STDLIB_IMPORT_PATTERN  # noqa: PLW0603
    global COMPAT_IMPORTS_SCRIPT_TOML_IMPORT_PATTERN  # noqa: PLW0603

    scan = payload['scan']
    COMPAT_IMPORTS_EXTRA_PATHS = _as_string_tuple(scan['extra_paths'])

    rules = payload['rules']
    COMPAT_IMPORTS_DISALLOWED_MODULES = _as_string_tuple(rules['disallowed_modules'])
    COMPAT_IMPORTS_DISALLOWED_BACKPORTS = _as_string_tuple(rules['disallowed_backports'])
    COMPAT_IMPORTS_DISALLOWED_STDLIB = _as_string_tuple(rules['disallowed_stdlib'])
    COMPAT_IMPORTS_SCRIPT_TOML_MODULES = _as_string_tuple(rules['script_toml_modules'])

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


COMPAT_IMPORTS_IMPORT_LINE_PATTERN = re.compile(_IMPORT_LINE_PATTERN_SRC)

# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=COMPAT_IMPORTS_POLICY_ENV,
    default_rel=COMPAT_IMPORTS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)

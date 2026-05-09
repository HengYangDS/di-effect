"""TOML loading compatibility helpers.

Responsibility: Provide a stable TOML loader so config parsing stays portable.
Usage: Use when parsing TOML content from files or strings.
Boundary: No file IO or config policy.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_compat.typing.dynamic import as_dynamic

# ============================================================================
# Types and Constants
# ============================================================================

try:
    _stdlib_tomllib = as_dynamic(__import__('tomllib'))

    tomllib = _stdlib_tomllib
except ImportError:
    try:
        _backport_tomllib = as_dynamic(__import__('tomli'))
    except ImportError as exc:
        raise ImportError('tomli is required on Python < 3.11') from exc
    tomllib = _backport_tomllib

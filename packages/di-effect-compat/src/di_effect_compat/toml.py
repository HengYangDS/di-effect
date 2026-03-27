"""TOML loading compatibility helpers.

Responsibility: Provide a stable TOML loader so config parsing stays portable.
Usage: Use when parsing TOML content from files or strings.
Boundary: No file IO or config policy.
"""

from importlib import import_module
from typing import Any
from typing import cast

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    tomllib = cast(Any, import_module('tomllib'))
except ImportError:
    try:
        tomllib = cast(Any, import_module('tomli'))
    except ImportError as exc:
        raise ImportError('tomli is required on Python < 3.11') from exc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'tomllib',
]

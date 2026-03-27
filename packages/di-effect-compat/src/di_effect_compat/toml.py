"""TOML loading compatibility helpers.

Responsibility: Provide a stable TOML loader so config parsing stays portable.
Usage: Use when parsing TOML content from files or strings.
Boundary: No file IO or config policy.
"""

from typing import Any
from typing import cast

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    tomllib = cast(Any, __import__('tomllib'))
except ImportError:
    try:
        tomllib = cast(Any, __import__('tomli'))
    except ImportError as exc:
        raise ImportError('tomli is required on Python < 3.11') from exc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'tomllib',
]

"""Optional bidirectional mappings.

Responsibility: Expose bidict factory behind an optional dependency.
Usage: Use when bidirectional mapping is required.
Boundary: No collection abstractions beyond bidict.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_core.optional.core import optional

# ============================================================================
# Dependency Guard
# ============================================================================

_BIDICT = optional('bidict')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'bidict',
]

# ============================================================================
# Public API
# ============================================================================


def bidict(*args: Any, **kwargs: Any) -> Any:
    """Create a bidict instance (requires bidict).

    Args:
        *args (Any): Positional arguments forwarded to `bidict.bidict`.
        **kwargs (Any): Keyword arguments forwarded to `bidict.bidict`.

    Returns:
        Any: Bidict instance created by the optional dependency.
    """
    module = _BIDICT.require('bidict')
    return module.bidict(*args, **kwargs)

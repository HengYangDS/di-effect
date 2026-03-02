"""Python runtime helpers.

Responsibility: Provide runtime checks for interpreter capabilities.
Usage: Call is_python_at_least for version gates.
Boundary: Pure inspection; no environment mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import sys

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'is_python_at_least',
]

# ============================================================================
# Public API
# ============================================================================


def is_python_at_least(major: int, minor: int) -> bool:
    """Return whether the current interpreter meets a minimum version.

    Args:
        major (int): Minimum major version.
        minor (int): Minimum minor version.

    Returns:
        bool: True when the interpreter is at least major.minor.
    """
    return sys.version_info >= (major, minor)

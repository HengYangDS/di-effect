"""Python version helpers.

Responsibility: Provide version checks for interpreter capabilities.
Usage: Call is_python_at_least for version gates.
Boundary: Pure inspection; no environment mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import sys

# ============================================================================
# Public API
# ============================================================================


def is_python_at_least(major: int, minor: int) -> bool:
    """Return whether the current interpreter meets a minimum version."""
    return sys.version_info >= (major, minor)

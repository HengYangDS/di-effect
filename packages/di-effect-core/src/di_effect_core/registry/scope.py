"""Registry scope definitions.

Responsibility: Define dependency scope enum so behavior stays consistent.
Usage: Use in registrations and scope checks.
Boundary: No registry mutation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from enum import Enum

# ============================================================================
# Exports
# ============================================================================

__all__ = ['Scope']

# ============================================================================
# Public API
# ============================================================================


class Scope(Enum):
    """Dependency scope."""

    SINGLETON = 'singleton'
    TRANSIENT = 'transient'
    REQUEST = 'request'
    SESSION = 'session'
    TENANT = SESSION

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
    """Dependency scope.

    Attributes:
        SINGLETON: Shared instance for the injector lifetime.
        TRANSIENT: New instance produced for each resolution.
        REQUEST: Shared instance scoped to a request boundary.
        SESSION: Shared instance scoped to a session boundary.
        TENANT: Alias for session scope in multi-tenant deployments.
    """

    SINGLETON = 'singleton'
    TRANSIENT = 'transient'
    REQUEST = 'request'
    SESSION = 'session'
    TENANT = SESSION

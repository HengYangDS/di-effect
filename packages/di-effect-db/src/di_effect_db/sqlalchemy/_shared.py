"""Shared SQLAlchemy dependency helpers.

Responsibility: Centralize SQLAlchemy optional dependency access.
Usage: Import `_SQLALCHEMY` from this module in SQLAlchemy adapters.
Boundary: No engine/session/executor logic.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.core import optional

# ============================================================================
# Dependency Guard
# ============================================================================

_SQLALCHEMY = optional('sqlalchemy')

# ============================================================================
# Exports
# ============================================================================

__all__ = []

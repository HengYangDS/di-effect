"""Compatibility wrapper for opportunity engine helpers.

Prefer imports from ``scripts.maintenance.opportunity_engine``.
"""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import opportunity_engine

# ============================================================================
# Helpers
# ============================================================================


def __getattr__(name: str):
    """Delegate unknown attributes to the public module."""
    return getattr(opportunity_engine, name)

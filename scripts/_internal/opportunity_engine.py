"""Compatibility wrapper for opportunity engine helpers.

Prefer imports from ``scripts.maintenance.opportunity_engine``.
"""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import opportunity_engine as _opportunity_engine

# ============================================================================
# Helpers
# ============================================================================


def __getattr__(name: str):
    """Delegate unknown attributes to the public module."""
    return getattr(_opportunity_engine, name)

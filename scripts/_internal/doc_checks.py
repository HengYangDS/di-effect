"""Compatibility wrapper for doc check plan helpers.

Prefer imports from ``scripts.run.doc_checks_plan``.
"""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import doc_checks_plan as _doc_checks_plan

# ============================================================================
# Helpers
# ============================================================================


def __getattr__(name: str):
    """Delegate unknown attributes to the public module."""
    return getattr(_doc_checks_plan, name)

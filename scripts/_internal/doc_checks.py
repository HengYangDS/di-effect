"""Compatibility wrapper for doc check plan helpers.

Prefer imports from ``scripts.run.doc_checks_plan``.
"""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import doc_checks_plan as _doc_checks_plan

# ============================================================================
# Public Re-Exports
# ============================================================================

build_doc_check_steps = _doc_checks_plan.build_doc_check_steps

# Backward-compatible alias for legacy imports.
_build_doc_check_steps = build_doc_check_steps


def __getattr__(name: str):
    """Delegate unknown attributes to the public module."""
    return getattr(_doc_checks_plan, name)

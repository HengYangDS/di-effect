"""Cutover rollout gate field helpers.

Responsibility: provide named context-field accessors for cutover gate rules.
Usage: use context_attr when declaring a rule that depends on a context field.
Boundary: string normalization only; no runtime context mutation.
"""

# ============================================================================
# Public API
# ============================================================================


def context_attr(name: str) -> str:
    """Return one normalized context attribute token."""
    return str(name or '').strip()

"""Injection marker types.

Responsibility: Define Inject and Param markers so behavior stays consistent.
Usage: Use in type hints for injected and runtime params.
Boundary: No parsing or resolution logic.
"""

# ============================================================================
# Public API
# ============================================================================


class Inject[T]:
    """Explicit DI dependency marker."""


class Param[T]:
    """Explicit runtime parameter marker (not injected)."""

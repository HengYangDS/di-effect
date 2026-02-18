"""Singledispatch compatibility helpers.

Responsibility: Provide a stable singledispatch surface across versions.
Usage: Use when dispatching behavior by runtime type.
Boundary: No dispatch registry policy.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'singledispatchmethod',
]

# ============================================================================
# Public API
# ============================================================================

try:
    from functools import singledispatchmethod
except ImportError:  # pragma: no cover - Python < 3.8
    from singledispatchmethod import singledispatchmethod

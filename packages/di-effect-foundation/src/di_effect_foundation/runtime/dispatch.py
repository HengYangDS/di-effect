"""Dispatch helpers.

Responsibility: Provide stdlib singledispatch helpers through the foundation surface.
Usage: Use when dispatching behavior by runtime type.
Boundary: No dispatch registry policy.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import singledispatchmethod  # noqa: F401

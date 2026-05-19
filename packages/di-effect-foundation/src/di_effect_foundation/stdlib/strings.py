"""String helpers.

Responsibility: Provide string helpers for common prefix and suffix operations.
Usage: Import prefix/suffix helpers where explicit helper naming improves readability.
Boundary: Pure string helpers only; no parsing or formatting policy.
"""

# ============================================================================
# Public API
# ============================================================================


def removeprefix(value: str, prefix: str) -> str:
    """Return ``value`` with ``prefix`` removed when present."""
    return value.removeprefix(prefix)


def removesuffix(value: str, suffix: str) -> str:
    """Return ``value`` with ``suffix`` removed when present."""
    return value.removesuffix(suffix)

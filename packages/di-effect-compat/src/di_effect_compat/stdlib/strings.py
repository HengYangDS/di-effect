"""String compatibility helpers.

Responsibility: Provide version-safe string helpers for supported Python versions.
Usage: Import prefix/suffix helpers here instead of calling newer stdlib methods directly.
Boundary: Pure string helpers only; no parsing or formatting policy.
"""

# ============================================================================
# Public API
# ============================================================================


def removeprefix(value: str, prefix: str) -> str:
    """Return ``value`` with ``prefix`` removed when present."""
    if prefix and value.startswith(prefix):
        return value[len(prefix) :]
    return value


def removesuffix(value: str, suffix: str) -> str:
    """Return ``value`` with ``suffix`` removed when present."""
    if suffix and value.endswith(suffix):
        return value[: -len(suffix)]
    return value

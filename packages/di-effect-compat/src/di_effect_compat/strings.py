"""String compatibility helpers.

Responsibility: Provide version-safe string helpers for supported Python versions.
Usage: Import prefix/suffix helpers here instead of calling newer stdlib methods directly.
Boundary: Pure string helpers only; no parsing or formatting policy.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'removesuffix',
]

# ============================================================================
# Public API
# ============================================================================


def removesuffix(value: str, suffix: str) -> str:
    """Return ``value`` with ``suffix`` removed when present.

    Args:
        value (str): Value for `value`.
        suffix (str): Value for `suffix`.

    Returns:
        str: Computed result.
    """
    if suffix and value.endswith(suffix):
        return value[: -len(suffix)]
    return value

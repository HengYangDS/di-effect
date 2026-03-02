"""Path string normalization helpers.

Responsibility: Normalize path string separators for tooling workflows.
Usage: Call normalize_slash_path on PATH-like strings.
Boundary: No filesystem access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'normalize_slash_path',
]

# ============================================================================
# Public API
# ============================================================================


def normalize_slash_path(value: str) -> str:
    """Return a forward-slash normalized path string.

    Args:
        value (str): Path string.

    Returns:
        str: Normalized path string.
    """
    return value.replace('\\', '/')

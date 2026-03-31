"""Path string normalization helpers.

Responsibility: Normalize path string separators for tooling workflows.
Usage: Call normalize_slash_path on PATH-like strings.
Boundary: No filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

import os

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'normalize_pythonpath',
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


def normalize_pythonpath(value: str) -> str:
    """Normalize each entry in a PATH-like string to forward slashes.

    Args:
        value (str): PATH-like string.

    Returns:
        str: Normalized PATH-like string.
    """
    if not value:
        return value
    parts = [part for part in value.split(os.pathsep) if part]
    normalized = [normalize_slash_path(part) for part in parts]
    return os.pathsep.join(normalized)

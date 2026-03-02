"""Shared helpers for repo path modules.

Responsibility: Provide internal utilities for repo path normalization.
Usage: Imported by repo path helper modules.
Boundary: No filesystem access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_subdir(name: str) -> str:
    """Normalize a subdirectory name.

    Args:
        name (str): Raw subdirectory name.

    Returns:
        str: Normalized subdirectory name.

    Raises:
        ValueError: If the name is empty after trimming.
    """
    trimmed = (name or '').strip().strip('/\\')
    if not trimmed:
        raise ValueError('Subdirectory name must not be empty.')
    return trimmed

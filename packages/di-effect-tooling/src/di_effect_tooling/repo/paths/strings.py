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
    'normalize_rel_path',
    'normalize_repo_path',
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


def normalize_rel_path(value: str) -> str:
    """Normalize one repo-relative path token to POSIX form.

    Args:
        value (str): Raw repo-relative path token.

    Returns:
        str: Normalized token with one leading ``./`` removed.
    """
    token = normalize_slash_path(value).strip()
    if token.startswith('./'):
        token = token[2:]
    return token


def normalize_repo_path(value: object) -> str:
    """Normalize one generic repo path candidate to canonical relative form.

    Args:
        value (object): Candidate repo path token.

    Returns:
        str: Canonical repo-relative token, or empty when blank / ``.``.
    """
    text = str(value or '').strip()
    if not text:
        return ''
    normalized = normalize_rel_path(text)
    return '' if normalized == '.' else normalized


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

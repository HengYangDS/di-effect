"""Windows long-path helpers for stdlib IO surfaces.

Responsibility: Normalize Windows long paths without forcing expensive resolution for ordinary absolute short paths.
Usage: import from IO helpers that need safe long-path handling on Windows.
Boundary: path normalization only; no file IO.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

# ============================================================================
# Exports
# ============================================================================

__all__ = ['WINDOWS_LONG_PATH_THRESHOLD', 'normalize_windows_long_path']

# ============================================================================
# Types and Constants
# ============================================================================

WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# Public API
# ============================================================================


def normalize_windows_long_path(path: Path) -> Path:
    """Return a Windows-safe path without over-normalizing ordinary absolute paths.

    Args:
        path (Path): Candidate path.

    Returns:
        Path: Path with a Windows long-path prefix when needed.
    """
    if os.name != 'nt':
        return path
    path_str = str(path)
    if path_str.startswith('\\\\?\\'):
        return path
    if path.is_absolute() and len(path_str) < WINDOWS_LONG_PATH_THRESHOLD:
        return path
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path
    resolved_str = str(resolved)
    if resolved_str.startswith('\\\\?\\'):
        return resolved
    if len(resolved_str) < WINDOWS_LONG_PATH_THRESHOLD:
        return resolved
    if resolved_str.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + resolved_str.lstrip('\\'))
    return Path('\\\\?\\' + resolved_str)

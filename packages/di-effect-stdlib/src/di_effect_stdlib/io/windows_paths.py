"""Windows path normalization helpers for stdlib IO surfaces.

Responsibility: Normalize Windows long paths without forcing expensive resolution on ordinary paths.
Usage: Import from IO helpers that need safe long-path handling on Windows.
Boundary: Path normalization only; no file IO.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# Public API
# ============================================================================


def normalize_windows_long_path(path: Path) -> Path:
    """Return a Windows-safe path without over-normalizing ordinary absolute paths."""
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

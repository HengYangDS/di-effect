"""Filesystem path labels for fingerprinting."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# Public API
# ============================================================================


def resolve_fingerprint_path(path: Path) -> Path:
    """Resolve a path for fingerprinting, including Windows long-path normalization."""
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path
    if os.name != 'nt':
        return resolved
    return _normalize_windows_long_path(resolved)


def fingerprint_path_label(path: Path, *, root: Path | None = None) -> str:
    """Return a stable label for a fingerprint path."""
    resolved = resolve_fingerprint_path(path)
    if root is None:
        return resolved.as_posix()
    try:
        return resolved.relative_to(resolve_fingerprint_path(root)).as_posix()
    except ValueError:
        return resolved.as_posix()


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_windows_long_path(path: Path) -> Path:
    """Return a Windows long-path-safe path where needed."""
    path_str = str(path)
    if path_str.startswith('\\\\?\\'):
        return path
    if len(path_str) < _WINDOWS_LONG_PATH_THRESHOLD:
        return path
    if path_str.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + path_str.lstrip('\\'))
    return Path('\\\\?\\' + path_str)

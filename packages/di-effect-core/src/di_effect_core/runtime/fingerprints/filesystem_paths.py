"""Filesystem path helpers and labels for fingerprinting."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Public API
# ============================================================================


def safe_resolve(path: Path) -> Path:
    """Resolve a path; a path that cannot be resolved is returned as given."""
    try:
        return path.resolve()
    except OSError:
        return path


def fingerprint_path_label(path: Path, *, root: Path | None = None) -> str:
    """Return a stable label for a fingerprint path."""
    resolved = safe_resolve(path)
    if root is None:
        return resolved.as_posix()
    try:
        return resolved.relative_to(safe_resolve(root)).as_posix()
    except ValueError:
        return resolved.as_posix()

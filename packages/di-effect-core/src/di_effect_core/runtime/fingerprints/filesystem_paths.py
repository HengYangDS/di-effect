"""Filesystem path labels for fingerprinting."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Public API
# ============================================================================


def resolve_fingerprint_path(path: Path) -> Path:
    """Resolve a path for fingerprinting; a path that cannot be resolved is returned as given."""
    try:
        return path.resolve()
    except OSError:
        return path


def fingerprint_path_label(path: Path, *, root: Path | None = None) -> str:
    """Return a stable label for a fingerprint path."""
    resolved = resolve_fingerprint_path(path)
    if root is None:
        return resolved.as_posix()
    try:
        return resolved.relative_to(resolve_fingerprint_path(root)).as_posix()
    except ValueError:
        return resolved.as_posix()

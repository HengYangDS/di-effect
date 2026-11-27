"""Resource project root selection.

Responsibility: resolve the project root from an explicit choice or the working directory.
Usage: resolve the root at a resource CLI boundary, then pass it to resource workflows.
Boundary: path resolution only; no repository marker discovery.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Public API
# ============================================================================


def resolve_root(root: str | Path | None = None) -> Path:
    """Return the explicit project root, or the working directory when none is given."""
    return (Path.cwd() if root is None else Path(root).expanduser()).resolve()


def resolve_under_root(root: Path, value: str | Path) -> Path:
    """Return an absolute path as given, or a relative path resolved under the root."""
    path = Path(value)
    return path if path.is_absolute() else (root / path).resolve()

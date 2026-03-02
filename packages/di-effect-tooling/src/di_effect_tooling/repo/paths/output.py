"""Output path helpers for tooling.

Responsibility: Ensure output directories and file parents exist.
Usage: Call ensure_output_dir/ensure_output_file before writing output.
Boundary: Creates filesystem directories only when invoked.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ensure_output_dir',
    'ensure_output_file',
]

# ============================================================================
# Public API
# ============================================================================


def ensure_output_dir(path: Path) -> Path:
    """Ensure an output directory exists and return it.

    Args:
        path (Path): Output directory path.

    Returns:
        Path: The ensured output directory.
    """
    output_path = Path(path).resolve()
    output_path.mkdir(parents=True, exist_ok=True)
    return output_path


def ensure_output_file(path: Path) -> Path:
    """Ensure an output file parent directory exists and return the path.

    Args:
        path (Path): Output file path.

    Returns:
        Path: Resolved output file path.
    """
    output_path = Path(path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return output_path

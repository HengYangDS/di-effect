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
# Public API
# ============================================================================


def ensure_output_dir(path: Path) -> Path:
    """Ensure an output directory exists and return it."""
    output_path = Path(path).resolve()
    output_path.mkdir(parents=True, exist_ok=True)
    return output_path


def ensure_output_file(path: Path) -> Path:
    """Ensure an output file parent directory exists and return the path."""
    output_path = Path(path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return output_path

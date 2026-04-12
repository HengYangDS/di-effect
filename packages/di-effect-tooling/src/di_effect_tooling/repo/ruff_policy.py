"""Ruff policy helpers (SSOT).

Responsibility: Load tracked ``tool.ruff`` policy from root pyproject.
Usage: Call get_ruff_line_length() for repo-owned tooling consumers.
Boundary: Reads root pyproject.toml only; no writes or subprocess execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.root_pyproject import find_repo_pyproject_mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_RUFF_LINE_LENGTH',
    'get_ruff_line_length',
]

# ============================================================================
# Config
# ============================================================================

DEFAULT_RUFF_LINE_LENGTH = 100

# ============================================================================
# Public API
# ============================================================================


def get_ruff_line_length(root: Path) -> int:
    """Return the canonical Ruff line length from root pyproject."""
    ruff = find_repo_pyproject_mapping(root, path=('tool', 'ruff'))
    if ruff is None:
        return DEFAULT_RUFF_LINE_LENGTH

    line_length = ruff.get('line-length')
    if isinstance(line_length, int):
        return line_length
    return DEFAULT_RUFF_LINE_LENGTH

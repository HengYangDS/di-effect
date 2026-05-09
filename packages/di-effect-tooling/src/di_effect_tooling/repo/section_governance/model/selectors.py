"""Path-selector helpers for section-governance models.

Responsibility: keep selector matching semantics shared across section-governance models.
Usage: import from section-governance model types that classify repository-relative paths.
Boundary: pure string matching only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Public API
# ============================================================================


def matches_path_selector(
    rel_path: str,
    files: Tuple[str, ...],
    patterns: Tuple[str, ...],
    *,
    exclude_files: Tuple[str, ...] = (),
    exclude_patterns: Tuple[str, ...] = (),
) -> bool:
    """Return whether one selector applies to a repository-relative path."""
    if rel_path in exclude_files:
        return False
    if exclude_patterns and matches_any_path_glob(rel_path, exclude_patterns):
        return False
    if rel_path in files:
        return True
    return matches_any_path_glob(rel_path, patterns)

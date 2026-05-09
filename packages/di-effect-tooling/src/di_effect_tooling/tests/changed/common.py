"""Changed-scope path normalization helpers.

Responsibility: normalize repo-relative paths and preserve existing path order for changed-scope selection.
Usage: import from changed-scope selection modules that need shared path hygiene helpers.
Boundary: path normalization and existence filtering only; selection policy stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Set

from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Public API
# ============================================================================


def normalize_path(path: str) -> str:
    """Normalize one repo-relative path into canonical slash form."""
    return normalize_slash_path(path)


def unique_existing_paths(paths: Iterable[Path]) -> List[Path]:
    """Return unique existing paths while preserving their first-seen order."""
    selected: List[Path] = []
    seen: Set[Path] = set()
    for path in paths:
        if path in seen or not path.exists():
            continue
        seen.add(path)
        selected.append(path)
    return selected


def prune_covered_paths(paths: Iterable[Path]) -> List[Path]:
    """Return existing paths after removing entries already covered by an ancestor."""
    selected: List[Path] = []
    for path in sorted(unique_existing_paths(paths), key=_path_specificity_key):
        if any(_path_is_relative_to(path, parent) for parent in selected):
            continue
        selected.append(path)
    return selected


# ============================================================================
# Private Helpers
# ============================================================================


def _path_specificity_key(path: Path) -> tuple:
    parts = tuple(path.parts)
    return len(parts), path.as_posix()


def _path_is_relative_to(path: Path, parent: Path) -> bool:
    if path == parent:
        return True
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True

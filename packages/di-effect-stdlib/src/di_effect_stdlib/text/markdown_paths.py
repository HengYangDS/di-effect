"""Markdown path helpers.

Responsibility: Expand Markdown path arguments and skip ignored roots.
Usage: Import to enumerate Markdown files for lint and policy checks.
Boundary: Does not read file contents or enforce lint rules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS as _DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.path_scan import iter_paths_by_suffix

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_SKIP_ROOTS',
    'iter_markdown_paths',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SKIP_ROOTS: Set[str] = set(_DEFAULT_SKIP_ROOTS)

# ============================================================================
# Public API
# ============================================================================


def iter_markdown_paths(
    root: Path,
    paths: Optional[Iterable[Path]] = None,
    *,
    skip_roots: Optional[Set[str]] = None,
) -> List[Path]:
    """Return Markdown file paths under root.

    Args:
        root (Path): Root directory to scan.
        paths (Optional[Iterable[Path]]): Optional root-relative paths to expand.
        skip_roots (Optional[Set[str]]): Root names to skip while walking.

    Returns:
        List[Path]: Markdown file paths under root.
    """
    roots = DEFAULT_SKIP_ROOTS if skip_roots is None else skip_roots
    return iter_paths_by_suffix(root, paths, suffixes=('.md',), skip_roots=roots)

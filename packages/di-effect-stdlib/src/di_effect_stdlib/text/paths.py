"""Text path helpers.

Responsibility: Expand text file path arguments with suffix filtering and shared skip rules.
Usage: Import to enumerate text files for lint and policy checks.
Boundary: Does not read file contents or enforce lint rules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS as _DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS as _DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.path_scan import iter_paths_by_suffix

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_SKIP_PARTS',
    'DEFAULT_SKIP_ROOTS',
    'iter_text_paths',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SKIP_ROOTS: Set[str] = set(_DEFAULT_SKIP_ROOTS)
DEFAULT_SKIP_PARTS: Set[str] = set(_DEFAULT_SKIP_PARTS)

# ============================================================================
# Public API
# ============================================================================


def iter_text_paths(
    root: Path,
    paths: Optional[Iterable[Path]] = None,
    *,
    suffixes: Sequence[str],
    skip_roots: Optional[Set[str]] = None,
    skip_parts: Optional[Set[str]] = None,
) -> List[Path]:
    """Return text file paths under root for the given suffixes.

    Args:
        root (Path): Root directory to scan.
        paths (Optional[Iterable[Path]]): Optional root-relative paths to expand.
        suffixes (Sequence[str]): File suffixes to include (case-insensitive).
        skip_roots (Optional[Set[str]]): Root names to skip while walking.
        skip_parts (Optional[Set[str]]): Directory names to skip anywhere in paths.

    Returns:
        List[Path]: Matching text file paths under root.
    """
    roots = DEFAULT_SKIP_ROOTS if skip_roots is None else skip_roots
    parts = DEFAULT_SKIP_PARTS if skip_parts is None else skip_parts
    return iter_paths_by_suffix(root, paths, suffixes=suffixes, skip_roots=roots, skip_parts=parts)

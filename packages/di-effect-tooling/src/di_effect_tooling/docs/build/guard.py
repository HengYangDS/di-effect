"""Docs build copy-source guard runtime.

Responsibility: decide when HTML source copying must be disabled because of path-length limits.
Usage: import from docs-build control and focused package tests.
Boundary: filesystem-local path analysis only; no command execution or CLI parsing.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Optional
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

_PATH_LEN_MARGIN = 16
_WINDOWS_PATH_MAX = 260

# ============================================================================
# Public API
# ============================================================================


def resolve_copy_source(
    copy_source: bool,
    copy_source_is_default: bool,
    *,
    source_dir: Path,
    output_dir: Path,
) -> Tuple[bool, bool, Optional[int], Optional[int]]:
    """Return the guarded copy-source setting and supporting path-limit evidence."""
    if not copy_source or not copy_source_is_default:
        return copy_source, False, None, None

    path_max = _path_max(output_dir)
    if path_max is None:
        return copy_source, False, None, None

    estimate = _estimate_sources_path_len(source_dir, output_dir, path_max)
    if estimate is None or estimate < path_max:
        return copy_source, False, path_max, estimate

    return False, True, path_max, estimate


# ============================================================================
# Private Helpers
# ============================================================================


def _path_max(path: Path) -> Optional[int]:
    if sys.platform.startswith('win'):
        return _WINDOWS_PATH_MAX

    get_pathconf = getattr(os, 'pathconf', None)
    if get_pathconf is None:
        return None

    target = path
    while not target.exists():
        parent = target.parent
        if parent == target:
            break
        target = parent

    try:
        return get_pathconf(str(target), 'PC_PATH_MAX')
    except (OSError, ValueError):
        return None


def _estimate_sources_path_len(
    source_dir: Path,
    output_dir: Path,
    path_max: Optional[int],
) -> Optional[int]:
    if not source_dir.exists():
        return None

    base_dir = output_dir / '_sources'
    max_len = len(str(base_dir)) + _PATH_LEN_MARGIN
    try:
        for path in source_dir.rglob('*'):
            if not path.is_file():
                continue
            rel_path = path.relative_to(source_dir)
            candidate_len = len(str(base_dir / rel_path)) + _PATH_LEN_MARGIN
            max_len = max(max_len, candidate_len)
            if path_max is not None and max_len >= path_max:
                return max_len
    except OSError:
        return None

    return max_len

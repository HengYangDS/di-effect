"""Script path helpers.

Responsibility: Build standardized script paths for SQL/DolphinDB artifacts.
Usage: Use when constructing script references for registries or metadata.
Boundary: No filesystem IO; pure path formatting.
"""

# ============================================================================
# Imports
# ============================================================================

import posixpath

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DDB_SCRIPT_DIR',
    'SQL_SCRIPT_DIR',
    'build_ddb_script_path',
    'build_script_path',
    'build_sql_script_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

SQL_SCRIPT_DIR = 'sql'
DDB_SCRIPT_DIR = 'ddb'

# ============================================================================
# Public API
# ============================================================================


def build_script_path(root: str, *parts: str) -> str:
    """Build a script path rooted at a directory name.

    Args:
        root (str): Root directory segment (e.g., sql or ddb).
        *parts (str): Script path segments under the root.

    Returns:
        str: Normalized POSIX script path.

    Raises:
        ValueError: If a segment is empty or contains path separators.
    """
    root = _normalize_script_segment(root, field='script_root')
    if not parts:
        raise ValueError('script path requires at least one part')
    normalized_parts = [_normalize_script_segment(part, field='script_part') for part in parts]
    return posixpath.join(root, *normalized_parts)


def build_sql_script_path(*parts: str) -> str:
    """Build a SQL script path relative to the sql root.

    Args:
        *parts (str): Script path segments under the sql root.

    Returns:
        str: Normalized POSIX script path.
    """
    return build_script_path(SQL_SCRIPT_DIR, *parts)


def build_ddb_script_path(*parts: str) -> str:
    """Build a DolphinDB script path relative to the ddb root.

    Args:
        *parts (str): Script path segments under the ddb root.

    Returns:
        str: Normalized POSIX script path.
    """
    return build_script_path(DDB_SCRIPT_DIR, *parts)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_script_segment(value: str, *, field: str) -> str:
    value = normalize_non_empty_str(value, field=field)
    if '/' in value or '\\' in value:
        message = f'{field} must be a single path segment'
        raise ValueError(message)
    return value

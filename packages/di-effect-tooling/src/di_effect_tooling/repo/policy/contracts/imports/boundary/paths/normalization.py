"""Import-boundary path normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List

from di_effect_tooling.repo.paths.strings import normalize_rel_path
from di_effect_tooling.repo.paths.strings import normalize_repo_paths

# ============================================================================
# Public API
# ============================================================================


def normalize_path_prefix(value: str) -> str:
    """Return a canonical path-prefix token for policy rows."""
    token = normalize_rel_path(value)
    if not token:
        return ''
    if not token.endswith('/'):
        token += '/'
    return token


def safe_resolve(path: Path) -> Path:
    """Resolve a path and fall back to the raw value when resolution fails."""
    try:
        return path.resolve()
    except OSError:
        return path


def normalize_rel_paths(items: Iterable[str]) -> List[str]:
    """Return normalized ordered repo-relative paths."""
    return list(normalize_repo_paths(items))

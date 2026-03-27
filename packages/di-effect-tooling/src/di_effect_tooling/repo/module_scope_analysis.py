"""Module-scope ownership analysis helpers.

Responsibility: Resolve governed module scopes from tracked owned-path contracts.
Usage: Import from module dependency checks and related RepoOS tooling.
Boundary: Pure filesystem and owned-path matching only; no policy parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import Iterator
from typing import Optional
from typing import Set

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'best_module_scope_for_relpath',
    'iter_scope_python_files',
    'owned_path_matches',
]

# ============================================================================
# Public API
# ============================================================================


def owned_path_matches(rel_path: str, owned_path: str) -> bool:
    """Return whether one repo-relative path is owned by one module-scope path.

    Args:
        rel_path (str): Input repo-relative path.
        owned_path (str): Owned path contract. Directory paths must end with ``/``.

    Returns:
        bool: Computed result.
    """
    if owned_path.endswith('/'):
        return rel_path.startswith(owned_path)
    return rel_path == owned_path


def best_module_scope_for_relpath(rel_path: str, scope_rows: Iterable[object]) -> Optional[object]:
    """Return the best matching scope row for one repo-relative path.

    Args:
        rel_path (str): Input repo-relative path.
        scope_rows (Iterable[object]): Rows with an ``owned_paths`` attribute.

    Returns:
        Optional[object]: Computed result.
    """
    best = None
    best_match_len = -1
    for row in scope_rows:
        for owned_path in getattr(row, 'owned_paths', ()):
            if not owned_path_matches(rel_path, str(owned_path)):
                continue
            match_len = len(str(owned_path))
            if match_len > best_match_len:
                best = row
                best_match_len = match_len
    return best


def iter_scope_python_files(root: Path, scope_rows: Iterable[object]) -> Iterator[Path]:
    """Yield unique Python files owned by governed module scopes.

    Args:
        root (Path): Repository root.
        scope_rows (Iterable[object]): Rows with an ``owned_paths`` attribute.

    Yields:
        Path: Computed result.
    """
    seen: Set[str] = set()
    for row in scope_rows:
        for owned_path in getattr(row, 'owned_paths', ()):
            rel = str(owned_path)
            candidate = root / rel.rstrip('/')
            if candidate.is_dir():
                for path in iter_repo_paths_by_suffix(candidate, suffixes=['.py']):
                    key = path.resolve().as_posix()
                    if key in seen:
                        continue
                    seen.add(key)
                    yield path
                continue
            if not candidate.is_file():
                continue
            key = candidate.resolve().as_posix()
            if key in seen:
                continue
            seen.add(key)
            yield candidate

"""Path scan helpers for stdlib.

Responsibility: Enumerate file paths by glob or suffix with optional path skipping.
Usage: Prefer iter_repo_paths_by_suffix for repo scans; use iter_paths_by_glob/iter_paths_by_suffix for custom skip sets.
Boundary: Does not read file contents or mutate files.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from fnmatch import fnmatchcase
from pathlib import Path
from pathlib import PurePosixPath
from typing import FrozenSet
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.paths import normalize_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_SKIP_PARTS',
    'DEFAULT_SKIP_ROOTS',
    'iter_paths_by_glob',
    'iter_paths_by_root_glob',
    'iter_paths_by_suffix',
    'iter_repo_paths_by_suffix',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SKIP_ROOTS: FrozenSet[str] = frozenset(
    {
        '.git',
        '.tox',
        '.venv',
        'venv',
        'var',
        'node_modules',
        'dist',
        'build',
    }
)

DEFAULT_SKIP_PARTS: FrozenSet[str] = frozenset(
    {
        '.codex',
        '.git',
        '.hypothesis',
        '.idea',
        '.import_linter_cache',
        '.mypy_cache',
        '.pytest_cache',
        '.ruff_cache',
        '.tox',
        '.venv',
        '__pycache__',
        'build',
        'dist',
        'htmlcov',
        'node_modules',
        'venv',
        'var',
    }
)
_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# Public API
# ============================================================================


def iter_paths_by_glob(
    root: Path,
    patterns: Sequence[str],
    paths: Optional[Iterable[Path]] = None,
    *,
    skip_roots: Optional[Set[str]] = None,
    skip_parts: Optional[Set[str]] = None,
    limit: Optional[int] = None,
) -> List[Path]:
    """Return file paths under root for the given glob patterns.

    Args:
        root (Path): Root directory to scan.
        patterns (Sequence[str]): Glob patterns to include (case-insensitive).
        paths (Optional[Iterable[Path]]): Optional root-relative paths to expand.
        skip_roots (Optional[Set[str]]): Root names to skip while walking.
        skip_parts (Optional[Set[str]]): Directory names to skip anywhere in paths.
        limit (Optional[int]): Maximum number of matches to return.

    Returns:
        List[Path]: Matching file paths.
    """
    normalized = _normalize_patterns(patterns)
    if not normalized or (limit is not None and limit <= 0):
        return []
    roots = _normalize_skip_values(skip_roots)
    parts = _normalize_skip_values(skip_parts)
    specs = _prepare_patterns(normalized)
    results: List[Path] = []
    seen: Set[Path] = set()
    if paths:
        _expand_paths_by_glob(root, paths, specs, roots, parts, seen, results, limit)
        return results
    _walk_by_glob(root, root, specs, roots, parts, seen, results, limit)
    return results


def iter_paths_by_root_glob(
    root: Path,
    patterns: Sequence[str],
    *,
    include_files: bool = True,
    include_dirs: bool = True,
    skip_roots: Optional[Set[str]] = None,
    skip_parts: Optional[Set[str]] = None,
) -> List[Path]:
    """Return root-relative paths for the given glob patterns.

    Args:
        root (Path): Root directory to scan.
        patterns (Sequence[str]): Root-relative glob patterns.
        include_files (bool): Include files in the results.
        include_dirs (bool): Include directories in the results.
        skip_roots (Optional[Set[str]]): Root names to skip while walking.
        skip_parts (Optional[Set[str]]): Directory names to skip anywhere in paths.

    Returns:
        List[Path]: Matching file or directory paths.
    """
    if not include_files and not include_dirs:
        return []
    normalized = _normalize_patterns(patterns)
    if not normalized:
        return []
    roots = _normalize_skip_values(skip_roots)
    parts = _normalize_skip_values(skip_parts)
    return _expand_root_paths_by_glob(
        root,
        normalized,
        roots,
        parts,
        include_files=include_files,
        include_dirs=include_dirs,
    )


def iter_paths_by_suffix(
    root: Path,
    paths: Optional[Iterable[Path]] = None,
    *,
    suffixes: Sequence[str],
    skip_roots: Optional[Set[str]] = None,
    skip_parts: Optional[Set[str]] = None,
    limit: Optional[int] = None,
) -> List[Path]:
    """Return file paths under root for the given suffixes.

    Args:
        root (Path): Root directory to scan.
        paths (Optional[Iterable[Path]]): Optional root-relative paths to expand.
        suffixes (Sequence[str]): File suffixes to include (case-insensitive).
        skip_roots (Optional[Set[str]]): Root names to skip while walking.
        skip_parts (Optional[Set[str]]): Directory names to skip anywhere in paths.
        limit (Optional[int]): Maximum number of matches to return.

    Returns:
        List[Path]: Matching file paths.
    """
    normalized = _normalize_suffixes(suffixes)
    if not normalized:
        return []
    patterns = ['*{0}'.format(suffix) for suffix in normalized]
    return iter_paths_by_glob(
        root,
        patterns,
        paths,
        skip_roots=skip_roots,
        skip_parts=skip_parts,
        limit=limit,
    )


def iter_repo_paths_by_suffix(
    root: Path,
    paths: Optional[Iterable[Path]] = None,
    *,
    suffixes: Sequence[str],
    skip_roots: Optional[Set[str]] = None,
    skip_parts: Optional[Set[str]] = None,
    limit: Optional[int] = None,
) -> List[Path]:
    """Return file paths under root using repo default skip sets.

    Args:
        root (Path): Root directory to scan.
        paths (Optional[Iterable[Path]]): Optional root-relative paths to expand.
        suffixes (Sequence[str]): File suffixes to include (case-insensitive).
        skip_roots (Optional[Set[str]]): Root names to skip while walking.
        skip_parts (Optional[Set[str]]): Directory names to skip anywhere in paths.
        limit (Optional[int]): Maximum number of matches to return.

    Returns:
        List[Path]: Matching file paths.
    """
    roots = set(DEFAULT_SKIP_ROOTS) if skip_roots is None else skip_roots
    parts = set(DEFAULT_SKIP_PARTS) if skip_parts is None else skip_parts
    return iter_paths_by_suffix(
        root,
        paths,
        suffixes=suffixes,
        skip_roots=roots,
        skip_parts=parts,
        limit=limit,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_patterns(patterns: Sequence[str]) -> List[str]:
    normalized: List[str] = []
    seen = set()
    for raw in patterns:
        pattern = raw.strip()
        if not pattern:
            continue
        pattern = pattern.replace('\\', '/')
        key = pattern.lower()
        if key in seen:
            continue
        seen.add(key)
        normalized.append(pattern)
    return normalized


def _prepare_patterns(patterns: Sequence[str]) -> List[Tuple[str, str, bool]]:
    specs: List[Tuple[str, str, bool]] = []
    for pattern in patterns:
        normalized = pattern.replace('\\', '/')
        specs.append((normalized, normalized.lower(), '/' in normalized))
    return specs


def _normalize_suffixes(suffixes: Sequence[str]) -> List[str]:
    normalized: List[str] = []
    seen = set()
    for raw in suffixes:
        suffix = raw.strip().lower()
        if not suffix:
            continue
        if suffix.startswith('*'):
            suffix = suffix.lstrip('*')
        if suffix and not suffix.startswith('.'):
            suffix = '.' + suffix
        if not suffix or suffix == '.':
            continue
        if suffix in seen:
            continue
        seen.add(suffix)
        normalized.append(suffix)
    return normalized


def _normalize_skip_values(values: Optional[Set[str]]) -> Set[str]:
    if not values:
        return set()
    return {value.strip().lower() for value in values if value.strip()}


def _normalize_long_path(path: Path) -> Path:
    if os.name != 'nt':
        return path
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path
    path_str = str(resolved)
    if path_str.startswith('\\\\?\\'):
        return resolved
    if len(path_str) < _WINDOWS_LONG_PATH_THRESHOLD:
        return resolved
    if path_str.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + path_str.lstrip('\\'))
    return Path('\\\\?\\' + path_str)


def _safe_exists(path: Path) -> bool:
    try:
        return path.exists()
    except OSError:
        return False


def _safe_is_dir(path: Path) -> bool:
    try:
        return path.is_dir()
    except OSError:
        return False


def _safe_is_file(path: Path) -> bool:
    try:
        return path.is_file()
    except OSError:
        return False


def _safe_resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def _is_excluded(
    rel_path: Path,
    skip_roots: Set[str],
    skip_parts: Set[str],
    *,
    is_dir: bool,
) -> bool:
    if not rel_path.parts:
        return False
    parts = [part.lower() for part in rel_path.parts]
    if skip_roots and parts[0] in skip_roots:
        return True
    check_parts = parts if is_dir else parts[:-1]
    return bool(skip_parts and any(part in skip_parts for part in check_parts))


def _matches_any(rel_path: Path, specs: Sequence[Tuple[str, str, bool]]) -> bool:
    posix_path = rel_path.as_posix()
    posix_lower = posix_path.lower()
    name_lower = rel_path.name.lower()
    path_match = PurePosixPath(posix_lower)
    for _pattern, pattern_lower, is_path in specs:
        if is_path:
            if path_match.match(pattern_lower):
                return True
            continue
        if fnmatchcase(name_lower, pattern_lower):
            return True
    return False


def _expand_paths_by_glob(
    root: Path,
    paths: Iterable[Path],
    specs: Sequence[Tuple[str, str, bool]],
    skip_roots: Set[str],
    skip_parts: Set[str],
    seen: Set[Path],
    expanded: List[Path],
    limit: Optional[int],
) -> None:
    for raw in paths:
        path = normalize_path(raw, root)
        safe_path = _normalize_long_path(path)
        try:
            rel_path = path.relative_to(root)
        except ValueError:
            continue
        if _safe_is_dir(safe_path):
            if _is_excluded(rel_path, skip_roots, skip_parts, is_dir=True):
                continue
            if _walk_by_glob(
                root,
                path,
                specs,
                skip_roots,
                skip_parts,
                seen,
                expanded,
                limit,
            ):
                return
            continue
        if not _safe_is_file(safe_path):
            continue
        if _is_excluded(rel_path, skip_roots, skip_parts, is_dir=False):
            continue
        if not _matches_any(rel_path, specs):
            continue
        if _append_match(path, seen, expanded, limit):
            return


def _expand_root_paths_by_glob(
    root: Path,
    patterns: Sequence[str],
    skip_roots: Set[str],
    skip_parts: Set[str],
    *,
    include_files: bool,
    include_dirs: bool,
) -> List[Path]:
    expanded: List[Path] = []
    seen: Set[Path] = set()
    for pattern in patterns:
        for path in _iter_root_glob_matches(root, pattern):
            _append_root_glob_match(
                root,
                path,
                skip_roots,
                skip_parts,
                include_files=include_files,
                include_dirs=include_dirs,
                seen=seen,
                expanded=expanded,
            )
    return expanded


def _iter_root_glob_matches(root: Path, pattern: str) -> Iterable[Path]:
    if _is_glob_pattern(pattern):
        yield from sorted(root.glob(pattern))
        return
    candidate = root / pattern
    if _safe_exists(_normalize_long_path(candidate)):
        yield candidate


def _append_root_glob_match(
    root: Path,
    path: Path,
    skip_roots: Set[str],
    skip_parts: Set[str],
    *,
    include_files: bool,
    include_dirs: bool,
    seen: Set[Path],
    expanded: List[Path],
) -> None:
    safe_path = _normalize_long_path(path)
    if path == root or not _safe_exists(safe_path):
        return
    try:
        rel_path = path.relative_to(root)
    except ValueError:
        return
    if _is_excluded(rel_path, skip_roots, skip_parts, is_dir=_safe_is_dir(safe_path)):
        return
    if _safe_is_file(safe_path):
        if not include_files:
            return
    elif _safe_is_dir(safe_path):
        if not include_dirs:
            return
    else:
        return
    resolved = _safe_resolve(path)
    if resolved in seen:
        return
    seen.add(resolved)
    expanded.append(path)


def _filter_dirnames(
    dirnames: List[str],
    rel_dir: Path,
    skip_roots: Set[str],
    skip_parts: Set[str],
) -> List[str]:
    if not dirnames:
        return []
    is_root = not rel_dir.parts
    filtered: List[str] = []
    for name in dirnames:
        key = name.lower()
        if skip_parts and key in skip_parts:
            continue
        if is_root and skip_roots and key in skip_roots:
            continue
        filtered.append(name)
    return filtered


def _append_match(
    path: Path,
    seen: Set[Path],
    expanded: List[Path],
    limit: Optional[int],
) -> bool:
    if path in seen:
        return False
    seen.add(path)
    expanded.append(path)
    return limit is not None and len(expanded) >= limit


def _walk_by_glob(  # noqa: C901 - small, single-responsibility walk with early exits
    root: Path,
    start: Path,
    specs: Sequence[Tuple[str, str, bool]],
    skip_roots: Set[str],
    skip_parts: Set[str],
    seen: Set[Path],
    expanded: List[Path],
    limit: Optional[int],
) -> bool:
    if not _safe_exists(_normalize_long_path(start)):
        return False
    try:
        rel_start = start.relative_to(root)
    except ValueError:
        return False
    if _is_excluded(rel_start, skip_roots, skip_parts, is_dir=True):
        return False

    def _onerror(_exc: OSError) -> None:
        return

    for dirpath, dirnames, filenames in os.walk(start, topdown=True, onerror=_onerror):
        dir_path = Path(dirpath)
        try:
            rel_dir = dir_path.relative_to(root)
        except ValueError:
            continue
        dirnames[:] = _filter_dirnames(dirnames, rel_dir, skip_roots, skip_parts)
        dirnames.sort()
        filenames.sort()
        for filename in filenames:
            rel_path = rel_dir / filename if rel_dir.parts else Path(filename)
            if _is_excluded(rel_path, skip_roots, skip_parts, is_dir=False):
                continue
            if not _matches_any(rel_path, specs):
                continue
            path = dir_path / filename
            if _append_match(path, seen, expanded, limit):
                return True
    return False


def _is_glob_pattern(pattern: str) -> bool:
    return any(char in pattern for char in '*?[')

"""Path scan helpers for stdlib.

Responsibility: Enumerate file paths by glob or suffix with optional path skipping.
Usage: Use iter_paths_by_glob/iter_paths_by_suffix to expand path arguments for tooling.
Boundary: Does not read file contents or mutate files.
"""

# ============================================================================
# Imports
# ============================================================================

from fnmatch import fnmatch
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_stdlib.io.paths import normalize_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'iter_paths_by_glob',
    'iter_paths_by_suffix',
]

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
) -> List[Path]:
    """Return file paths under root for the given glob patterns.

    Args:
        root (Path): Root directory to scan.
        patterns (Sequence[str]): Glob patterns to include.
        paths (Optional[Iterable[Path]]): Optional root-relative paths to expand.
        skip_roots (Optional[Set[str]]): Root names to skip while walking.
        skip_parts (Optional[Set[str]]): Directory names to skip anywhere in paths.

    Returns:
        List[Path]: Matching file paths.
    """
    normalized = _normalize_patterns(patterns)
    if not normalized:
        return []
    roots = skip_roots or set()
    parts = skip_parts or set()
    if paths:
        return _expand_paths_by_glob(root, paths, normalized, roots, parts)
    return _walk_root_by_glob(root, normalized, roots, parts)


def iter_paths_by_suffix(
    root: Path,
    paths: Optional[Iterable[Path]] = None,
    *,
    suffixes: Sequence[str],
    skip_roots: Optional[Set[str]] = None,
    skip_parts: Optional[Set[str]] = None,
) -> List[Path]:
    """Return file paths under root for the given suffixes.

    Args:
        root (Path): Root directory to scan.
        paths (Optional[Iterable[Path]]): Optional root-relative paths to expand.
        suffixes (Sequence[str]): File suffixes to include.
        skip_roots (Optional[Set[str]]): Root names to skip while walking.
        skip_parts (Optional[Set[str]]): Directory names to skip anywhere in paths.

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
        if pattern in seen:
            continue
        seen.add(pattern)
        normalized.append(pattern)
    return normalized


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


def _is_excluded(rel_path: Path, skip_roots: Set[str], skip_parts: Set[str]) -> bool:
    if not rel_path.parts:
        return False
    if skip_roots and rel_path.parts[0] in skip_roots:
        return True
    return bool(skip_parts and any(part in skip_parts for part in rel_path.parts))


def _matches_any(path: Path, patterns: Sequence[str]) -> bool:
    posix_path = path.as_posix()
    lower_path = posix_path.lower()
    for pattern in patterns:
        if fnmatch(posix_path, pattern):
            return True
        if fnmatch(lower_path, pattern.lower()):
            return True
    return False


def _expand_paths_by_glob(
    root: Path,
    paths: Iterable[Path],
    patterns: Sequence[str],
    skip_roots: Set[str],
    skip_parts: Set[str],
) -> List[Path]:
    expanded: List[Path] = []
    seen: Set[Path] = set()
    for raw in paths:
        path = normalize_path(raw, root)
        try:
            rel_path = path.relative_to(root)
        except ValueError:
            continue
        if _is_excluded(rel_path, skip_roots, skip_parts):
            continue
        if path.is_dir():
            _expand_dir_paths_by_glob(root, path, patterns, skip_roots, skip_parts, seen, expanded)
            continue
        _expand_file_path_by_glob(
            path,
            rel_path,
            patterns,
            skip_roots,
            skip_parts,
            seen,
            expanded,
        )
    return expanded


def _expand_dir_paths_by_glob(
    root: Path,
    path: Path,
    patterns: Sequence[str],
    skip_roots: Set[str],
    skip_parts: Set[str],
    seen: Set[Path],
    expanded: List[Path],
) -> None:
    for pattern in patterns:
        for candidate in sorted(path.rglob(pattern)):
            if not candidate.is_file():
                continue
            try:
                rel_path = candidate.relative_to(root)
            except ValueError:
                continue
            if _is_excluded(rel_path, skip_roots, skip_parts):
                continue
            if candidate in seen:
                continue
            seen.add(candidate)
            expanded.append(candidate)


def _expand_file_path_by_glob(
    path: Path,
    rel_path: Path,
    patterns: Sequence[str],
    skip_roots: Set[str],
    skip_parts: Set[str],
    seen: Set[Path],
    expanded: List[Path],
) -> None:
    if not path.is_file():
        return
    if not _matches_any(path, patterns):
        return
    if _is_excluded(rel_path, skip_roots, skip_parts):
        return
    if path in seen:
        return
    seen.add(path)
    expanded.append(path)


def _walk_root_by_glob(
    root: Path,
    patterns: Sequence[str],
    skip_roots: Set[str],
    skip_parts: Set[str],
) -> List[Path]:
    candidates: List[Path] = []
    seen: Set[Path] = set()
    for pattern in patterns:
        for path in sorted(root.rglob(pattern)):
            if not path.is_file():
                continue
            rel_path = path.relative_to(root)
            if _is_excluded(rel_path, skip_roots, skip_parts):
                continue
            if path in seen:
                continue
            seen.add(path)
            candidates.append(path)
    return sorted(candidates)

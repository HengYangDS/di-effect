"""Path scan helpers for stdlib.

Responsibility: Enumerate file paths by suffix with optional root skipping.
Usage: Use iter_paths_by_suffix to expand path arguments for tooling.
Boundary: Does not read file contents or mutate files.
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

from di_effect_stdlib.io.paths import normalize_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'iter_paths_by_suffix',
]

# ============================================================================
# Public API
# ============================================================================


def iter_paths_by_suffix(
    root: Path,
    paths: Optional[Iterable[Path]] = None,
    *,
    suffixes: Sequence[str],
    skip_roots: Optional[Set[str]] = None,
) -> List[Path]:
    """Return file paths under root for the given suffixes.

    Args:
        root (Path): Root directory to scan.
        paths (Optional[Iterable[Path]]): Optional root-relative paths to expand.
        suffixes (Sequence[str]): File suffixes to include.
        skip_roots (Optional[Set[str]]): Root names to skip while walking.

    Returns:
        List[Path]: Matching file paths.
    """
    normalized = _normalize_suffixes(suffixes)
    if not normalized:
        return []
    roots = skip_roots or set()
    if paths:
        return _expand_paths(root, paths, normalized, roots)
    return _walk_root(root, normalized, roots)


# ============================================================================
# Private Helpers
# ============================================================================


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


def _is_excluded(rel_path: Path, skip_roots: Set[str]) -> bool:
    return bool(rel_path.parts) and rel_path.parts[0] in skip_roots


def _expand_paths(
    root: Path,
    paths: Iterable[Path],
    suffixes: Sequence[str],
    skip_roots: Set[str],
) -> List[Path]:
    expanded: List[Path] = []
    seen: Set[Path] = set()
    for raw in paths:
        path = normalize_path(raw, root)
        try:
            rel_path = path.relative_to(root)
        except ValueError:
            continue
        if _is_excluded(rel_path, skip_roots):
            continue
        if path.is_dir():
            _expand_dir_paths(root, path, suffixes, skip_roots, seen, expanded)
            continue
        _expand_file_path(path, rel_path, suffixes, skip_roots, seen, expanded)
    return expanded


def _expand_dir_paths(
    root: Path,
    path: Path,
    suffixes: Sequence[str],
    skip_roots: Set[str],
    seen: Set[Path],
    expanded: List[Path],
) -> None:
    for suffix in suffixes:
        for candidate in sorted(path.rglob(f'*{suffix}')):
            if not candidate.is_file():
                continue
            try:
                rel_path = candidate.relative_to(root)
            except ValueError:
                continue
            if _is_excluded(rel_path, skip_roots):
                continue
            if candidate in seen:
                continue
            seen.add(candidate)
            expanded.append(candidate)


def _expand_file_path(
    path: Path,
    rel_path: Path,
    suffixes: Sequence[str],
    skip_roots: Set[str],
    seen: Set[Path],
    expanded: List[Path],
) -> None:
    if not path.is_file():
        return
    if path.suffix.lower() not in suffixes:
        return
    if _is_excluded(rel_path, skip_roots):
        return
    if path in seen:
        return
    seen.add(path)
    expanded.append(path)


def _walk_root(root: Path, suffixes: Sequence[str], skip_roots: Set[str]) -> List[Path]:
    candidates: List[Path] = []
    seen: Set[Path] = set()
    for suffix in suffixes:
        for path in sorted(root.rglob(f'*{suffix}')):
            if not path.is_file():
                continue
            rel_path = path.relative_to(root)
            if _is_excluded(rel_path, skip_roots):
                continue
            if path in seen:
                continue
            seen.add(path)
            candidates.append(path)
    return sorted(candidates)

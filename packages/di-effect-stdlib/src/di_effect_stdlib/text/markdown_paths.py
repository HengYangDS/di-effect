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

from di_effect_stdlib.io.paths import normalize_path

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

DEFAULT_SKIP_ROOTS: Set[str] = {
    '.git',
    '.venv',
    'venv',
    'var',
    'node_modules',
    'dist',
    'build',
    '.tox',
}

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
    roots = skip_roots or DEFAULT_SKIP_ROOTS
    if paths:
        return _expand_paths(root, paths, roots)
    return _walk_root(root, roots)


# ============================================================================
# Private Helpers
# ============================================================================


def _is_excluded(rel_path: Path, skip_roots: Set[str]) -> bool:
    return bool(rel_path.parts) and rel_path.parts[0] in skip_roots


def _expand_paths(root: Path, paths: Iterable[Path], skip_roots: Set[str]) -> List[Path]:
    expanded: List[Path] = []
    seen = set()
    for raw in paths:
        path = normalize_path(raw, root)
        try:
            rel_path = path.relative_to(root)
        except ValueError:
            continue
        if path.is_dir():
            _expand_dir_paths(root, path, skip_roots, seen, expanded)
            continue
        _expand_file_path(path, rel_path, skip_roots, seen, expanded)
    return expanded


def _expand_dir_paths(
    root: Path,
    path: Path,
    skip_roots: Set[str],
    seen: Set[Path],
    expanded: List[Path],
) -> None:
    for md_path in sorted(path.rglob('*.md')):
        if not md_path.is_file():
            continue
        try:
            rel_md = md_path.relative_to(root)
        except ValueError:
            continue
        if _is_excluded(rel_md, skip_roots):
            continue
        if md_path in seen:
            continue
        seen.add(md_path)
        expanded.append(md_path)


def _expand_file_path(
    path: Path,
    rel_path: Path,
    skip_roots: Set[str],
    seen: Set[Path],
    expanded: List[Path],
) -> None:
    if not path.is_file() or path.suffix.lower() != '.md':
        return
    if _is_excluded(rel_path, skip_roots):
        return
    if path in seen:
        return
    seen.add(path)
    expanded.append(path)


def _walk_root(root: Path, skip_roots: Set[str]) -> List[Path]:
    candidates: List[Path] = []
    for path in sorted(root.rglob('*.md')):
        if not path.is_file():
            continue
        rel_path = path.relative_to(root)
        if _is_excluded(rel_path, skip_roots):
            continue
        candidates.append(path)
    return candidates

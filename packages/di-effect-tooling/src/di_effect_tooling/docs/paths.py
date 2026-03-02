"""Documentation path helpers for repo scripts.

Responsibility: Resolve documentation paths and worker counts for doc tooling.
Usage: Call resolve_doc_paths/resolve_worker_count in doc scripts.
Boundary: No doc build execution; path filtering only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_tooling.repo.layout import DOCS_DIRNAME as _DOCS_DIRNAME
from di_effect_tooling.repo.root import repo_root as _repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOCS_DIRNAME',
    'DOC_EXTENSIONS',
    'SSOT_DIRNAME',
    'is_translation_backup',
    'partition_docs',
    'rel_paths',
    'resolve_docs_root',
    'resolve_doc_paths',
    'resolve_worker_count',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOCS_DIRNAME = _DOCS_DIRNAME
SSOT_DIRNAME = 'ssot'
DOC_EXTENSIONS = ('.md',)

# ============================================================================
# Public API
# ============================================================================


def resolve_doc_paths(
    docs_root: Path,
    *,
    paths: Optional[Sequence[Path]] = None,
    repo_root: Optional[Path] = None,
    extensions: Sequence[str] = DOC_EXTENSIONS,
    skip_roots: Optional[Set[str]] = None,
    skip_parts: Optional[Set[str]] = None,
) -> List[Path]:
    """Resolve documentation paths under a root with optional filtering."""
    base = repo_root or docs_root
    normalized_exts = {ext.lower() for ext in extensions}
    if not normalized_exts:
        return []
    search_paths = list(paths) if paths else [docs_root]
    candidates = iter_repo_paths_by_suffix(
        base,
        search_paths,
        suffixes=sorted(normalized_exts),
        skip_roots=skip_roots,
        skip_parts=skip_parts,
    )
    return _filter_under_root(candidates, docs_root)


def partition_docs(root: Path, paths: Sequence[Path]) -> Tuple[List[Path], List[Path]]:
    """Partition docs paths into docs and ssot subsets."""
    docs_root = root / DOCS_DIRNAME
    docs: List[Path] = []
    ssot: List[Path] = []
    for path in paths:
        try:
            rel = path.relative_to(docs_root)
        except ValueError:
            continue
        docs.append(path)
        if rel.parts and rel.parts[0] == SSOT_DIRNAME:
            ssot.append(path)
    return docs, ssot


def rel_paths(root: Path, paths: Sequence[Path]) -> List[str]:
    """Return posix relative paths for display or CLI arguments."""
    return [path.relative_to(root).as_posix() for path in paths]


def resolve_worker_count(jobs: int, total: int, *, default_max: int) -> int:
    """Resolve worker count for a batch of tasks."""
    if total <= 1:
        return total
    if jobs > 0:
        return min(jobs, total)
    env_jobs = _read_env_jobs()
    if env_jobs is not None and env_jobs > 0:
        return min(env_jobs, total)
    cpu_count = os.cpu_count() or 1
    return max(1, min(default_max, cpu_count, total))


def is_translation_backup(path: Path) -> bool:
    """Return whether a path is inside a translation-backup directory."""
    return any(part.startswith('translation-backup') for part in path.parts)


def resolve_docs_root(root_value: str, *, repo_root: Optional[Path] = None) -> Path:
    """Resolve a docs root relative to the repository."""
    base = repo_root or _repo_root()
    candidate = Path(root_value)
    if candidate.is_absolute():
        return candidate
    return (base / candidate).resolve()


# ============================================================================
# Private Helpers
# ============================================================================


def _filter_under_root(
    candidates: Iterable[Path],
    docs_root: Path,
    *,
    seen: Optional[set] = None,
) -> List[Path]:
    filtered: List[Path] = []
    seen_paths = seen if seen is not None else set()
    for candidate in candidates:
        try:
            candidate.relative_to(docs_root)
        except ValueError:
            continue
        if candidate in seen_paths:
            continue
        seen_paths.add(candidate)
        filtered.append(candidate)
    return filtered


def _read_env_jobs() -> Optional[int]:
    raw = get_env('DI_EFFECT_DOC_JOBS', default=None)
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None

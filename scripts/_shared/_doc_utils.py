"""Documentation path and worker helpers for scripts."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.io.path_scan import iter_paths_by_suffix
from di_effect_stdlib.text.markdown_paths import iter_markdown_paths

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_doc_paths',
    'resolve_worker_count',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_doc_paths(
    docs_root: Path,
    *,
    paths: Optional[Sequence[Path]] = None,
    repo_root: Optional[Path] = None,
    extensions: Sequence[str] = ('.md',),
) -> List[Path]:
    """Resolve documentation paths under a root with optional filtering."""
    base = repo_root or docs_root
    normalized_exts = {ext.lower() for ext in extensions}
    if not normalized_exts:
        return []
    if normalized_exts == {'.md'}:
        candidates = iter_markdown_paths(base, paths or [docs_root])
        return _filter_under_root(candidates, docs_root)
    search_paths = list(paths) if paths else [docs_root]
    candidates = iter_paths_by_suffix(base, search_paths, suffixes=sorted(normalized_exts))
    return _filter_under_root(candidates, docs_root)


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


# ============================================================================
# Helpers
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

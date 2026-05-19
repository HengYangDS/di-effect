"""Private pre-commit staged-path step-runner helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path

# ============================================================================
# Private Helpers
# ============================================================================


def _bind_stage_paths(
    *,
    chunk_size: int,
    run_with_index_lock_retry: Callable[..., int],
) -> Callable[[Path, Sequence[str]], int]:
    """Return the bounded staging helper."""

    def _runner(repo_root: Path, paths: Sequence[str]) -> int:
        return _stage_paths(
            repo_root,
            paths,
            chunk_size=chunk_size,
            run_with_index_lock_retry=run_with_index_lock_retry,
        )

    return _runner


def _stage_paths(
    repo_root: Path,
    paths: Sequence[str],
    *,
    chunk_size: int,
    run_with_index_lock_retry: Callable[..., int],
) -> int:
    """Stage one path list in bounded chunks to avoid oversized argv payloads."""
    normalized = [str(path or '').strip() for path in paths if str(path or '').strip()]
    if not normalized:
        return 0
    chunk_cap = max(chunk_size, 1)
    for start in range(0, len(normalized), chunk_cap):
        chunk = normalized[start : start + chunk_cap]
        code = run_with_index_lock_retry(
            ['git', 'add', '--', *chunk],
            repo_root=repo_root,
        )
        if code != 0:
            return code
    return 0

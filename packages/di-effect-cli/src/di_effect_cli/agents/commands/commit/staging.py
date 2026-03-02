"""Stage files for ACP-2 commits.

Responsibility: Stage commit candidates via git add with chunking.
Usage: Call stage_files(...) to add files to the git index.
Boundary: Does not perform commit or push operations.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Tuple

from di_effect_cli.agents.git.run import git_run

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'stage_files',
]

# ============================================================================
# Public API
# ============================================================================


def stage_files(candidates: List[str]) -> Tuple[bool, str]:
    """Stage candidate files in git.

    Args:
        candidates (List[str]): Candidate paths to stage.

    Returns:
        Tuple[bool, str]: Tuple of success flag and error message.
    """
    result = git_run(['add', '--', *candidates])
    if result and result.returncode == 0:
        return True, ''
    stderr = result.stderr.strip() if result else ''
    if not candidates:
        return False, stderr or 'git add failed'
    for batch in _chunk_git_add(candidates):
        batch_result = git_run(['add', '--', *batch])
        if not batch_result or batch_result.returncode != 0:
            batch_err = batch_result.stderr.strip() if batch_result else ''
            return False, batch_err or stderr or 'git add failed'
    return True, ''


# ============================================================================
# Private Helpers
# ============================================================================


def _chunk_git_add(candidates: List[str]) -> List[List[str]]:
    """Chunk git add arguments to avoid command length limits.

    Args:
        candidates (List[str]): Candidate paths to stage.

    Returns:
        List[List[str]]: Batches of git add arguments.

    Notes:
        Private helper.
    """
    batches: List[List[str]] = []
    batch: List[str] = []
    size = 0
    max_items = 150
    max_chars = 8000
    for path in candidates:
        path_len = len(path) + 1
        if batch and (len(batch) >= max_items or size + path_len > max_chars):
            batches.append(batch)
            batch = []
            size = 0
        batch.append(path)
        size += path_len
    if batch:
        batches.append(batch)
    return batches

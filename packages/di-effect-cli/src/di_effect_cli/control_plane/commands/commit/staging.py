"""Stage files for control-plane commits.

Responsibility: Stage commit candidates via git add with chunking.
Usage: Call stage_files(...) to add files to the git index.
Boundary: Does not perform commit or push operations.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.control_plane.git.run import git_run
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_ok

# ============================================================================
# Public API
# ============================================================================


def stage_files(
    candidates: list[str],
    *,
    cwd: object | None = None,
) -> tuple[bool, str]:
    """Stage candidate files in git."""
    result = git_run(['add', '--', *candidates], cwd=cwd)
    if result and command_ok(result):
        return True, ''
    stderr = command_detail(result)
    if not candidates:
        return False, stderr or 'git add failed'
    for batch in _chunk_git_add(candidates):
        batch_result = git_run(['add', '--', *batch], cwd=cwd)
        if batch_result is None or not command_ok(batch_result):
            batch_err = command_detail(batch_result)
            return False, batch_err or stderr or 'git add failed'
    return True, ''


# ============================================================================
# Private Helpers
# ============================================================================


def _chunk_git_add(candidates: list[str]) -> list[list[str]]:
    """Chunk git add arguments to avoid command length limits."""
    batches: list[list[str]] = []
    batch: list[str] = []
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

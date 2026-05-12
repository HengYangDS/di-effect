"""Dirty-worktree handoff branch naming helpers.

Responsibility: resolve canonical handoff branch names for dirty primary/task preservation flows.
Usage: import from primary/task handoff orchestrators and focused handoff tests.
Boundary: branch naming only; git graph, worktree lookup, scope capture, and file transfer stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from datetime import datetime
from datetime import timezone
from typing import Optional

from di_effect_compat.stdlib.strings import removeprefix
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus

# ============================================================================
# Types and Constants
# ============================================================================

_HANDOFF_SUFFIX_PATTERN = re.compile(r'(?:-handoff-\d{8}-\d{6})+$')

# ============================================================================
# Public API
# ============================================================================


def resolve_handoff_task_branch(
    status: PrimaryWorktreeStatus,
    *,
    requested: Optional[object],
) -> str:
    """Return the task branch used for dirty-primary handoff."""
    token = str(requested or '').strip()
    if token:
        return normalize_task_branch_name(token)
    stamp = _utc_handoff_stamp()
    current_branch = str(status.current_worktree.branch or '').strip()
    if current_branch and current_branch != status.expected_branch:
        suffix = _safe_branch_suffix(current_branch)
        return normalize_task_branch_name(f'primary-preserve-{suffix}-{stamp}')
    return normalize_task_branch_name(f'primary-preserve-{stamp}')


def resolve_task_worktree_handoff_branch(
    *,
    source_branch: str,
    requested: Optional[object],
) -> str:
    """Return the task branch used for dirty-task handoff."""
    token = str(requested or '').strip()
    if token:
        return normalize_task_branch_name(token)
    stamp = _utc_handoff_stamp()
    suffix = _handoff_branch_suffix(source_branch)
    return normalize_task_branch_name(f'{suffix}-handoff-{stamp}')


# ============================================================================
# Private Helpers
# ============================================================================


def _handoff_branch_suffix(source_branch: str) -> str:
    source_suffix = removeprefix(str(source_branch), 'task/')
    collapsed = _HANDOFF_SUFFIX_PATTERN.sub('', source_suffix)
    return _safe_branch_suffix(collapsed)


def _safe_branch_suffix(branch_name: str) -> str:
    pieces = []
    for char in str(branch_name or ''):
        if char.isalnum() or char in ('-', '_'):
            pieces.append(char.lower())
            continue
        pieces.append('-')
    token = ''.join(pieces).strip('-')
    return token or 'dirty-primary'


def _utc_handoff_stamp() -> str:
    return datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')

"""Task handoff-branch naming helpers.

Responsibility: Recognize and collapse task handoff branch suffixes to stable task identity.
Usage: Import from task identity and execution reconciliation helpers.
Boundary: Pure branch-name normalization only; no filesystem or git access.
"""

# ============================================================================
# Imports
# ============================================================================

import re

from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collapse_task_handoff_branch_name',
    'is_task_handoff_branch_name',
]

# ============================================================================
# Public API
# ============================================================================


def is_task_handoff_branch_name(value: object) -> bool:
    """Return whether one task branch carries a handoff-preservation suffix."""
    branch_name = _normalize_task_branch(value)
    if not branch_name:
        return False
    return bool(_HANDOFF_SUFFIX_PATTERN.search(branch_name.partition('/')[2]))


def collapse_task_handoff_branch_name(value: object) -> str:
    """Collapse one task handoff branch back to its stable task branch projection."""
    branch_name = _normalize_task_branch(value)
    if not branch_name:
        return ''
    prefix, _, suffix = branch_name.partition('/')
    collapsed_suffix = _HANDOFF_SUFFIX_PATTERN.sub('', suffix)
    return '{0}/{1}'.format(prefix, collapsed_suffix)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_task_branch(value: object) -> str:
    """Return one normalized task branch token, or an empty string when invalid."""
    token = str(value or '').strip()
    if not token:
        return ''
    try:
        return normalize_task_branch_name(token)
    except ValueError:
        return ''


_HANDOFF_SUFFIX_PATTERN = re.compile(r'(?:-handoff-\d{8}-\d{6})+$')

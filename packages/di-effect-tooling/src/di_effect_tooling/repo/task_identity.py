"""Task-identity helpers shared across control-plane and repo tooling.

Responsibility: Define one stable task-id grammar and map `task/*` branches back to stable identity.
Usage: Import from CLI validation, execution runtime, and task-branch orchestration helpers.
Boundary: Pure normalization and validation only; no filesystem or git access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Optional

from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_TASK_BRANCH_PREFIX
from di_effect_tooling.repo.handoff_branch_naming import collapse_task_handoff_branch_name
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TASK_ID_RE',
    'task_id_from_task_branch',
    'validate_task_id',
]


# ============================================================================
# Public API
# ============================================================================

TASK_ID_RE = re.compile(r'^[a-z0-9][a-z0-9_-]*$')


def validate_task_id(task_id: object) -> Optional[str]:
    """Validate one stable task identifier string.

    Args:
        task_id (object): Candidate task identifier value.

    Returns:
        Optional[str]: Validation error message, or None when the task id is valid.
    """
    token = str(task_id or '').strip()
    if not TASK_ID_RE.match(token):
        return 'Invalid task id. Use lowercase letters, digits, dash, or underscore.'
    return None


def task_id_from_task_branch(value: object, *, strict: bool = True) -> str:
    """Resolve the stable task id projected by one task branch name.

    Handoff-preservation suffixes are projection noise and do not change the stable task identity,
    so they are collapsed before validation.

    Args:
        value (object): Candidate task branch name.
        strict (bool): Raise when the branch does not resolve to a valid task id.

    Returns:
        str: Stable task identifier resolved from the task branch name.

    Raises:
        ValueError: If `strict` is True and the task branch is empty or invalid.
    """
    branch_name = collapse_task_handoff_branch_name(value)
    if not branch_name:
        if strict:
            raise ValueError('Task branch name must be non-empty.')
        return ''
    normalized_branch = normalize_task_branch_name(branch_name)
    token = normalized_branch
    if token.startswith(BRANCH_PROMOTION_TASK_BRANCH_PREFIX):
        token = token[len(BRANCH_PROMOTION_TASK_BRANCH_PREFIX) :]
    error = validate_task_id(token)
    if error is None:
        return token
    if strict:
        message = 'Task branch does not resolve to a valid task id: {0}. {1}'.format(
            normalized_branch,
            error,
        )
        raise ValueError(message)
    return ''

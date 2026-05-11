"""Task-execution binding model.

Responsibility: Define the stable execution binding projected into execution records.
Usage: Import when creating or updating task-execution transitions.
Boundary: Model declaration plus canonical binding constructors only; no store access or transition logic.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskExecutionBinding:
    """Stable execution binding projected into the execution registry."""

    task_branch: str = ''
    agent_id: str = ''
    checkout_root: str = ''
    checkout_branch: str = ''
    checkout_kind: str = ''
    primary_root: str = ''
    primary_expected_branch: str = ''
    expected_checkout_root: str = ''


def normalize_task_execution_binding(
    binding: Optional[TaskExecutionBinding] = None,
) -> TaskExecutionBinding:
    """Return the normalized execution binding stored in the registry."""
    candidate = binding or TaskExecutionBinding()
    return TaskExecutionBinding(
        task_branch=_text_token(candidate.task_branch),
        agent_id=_text_token(candidate.agent_id),
        checkout_root=_path_token(candidate.checkout_root),
        checkout_branch=_text_token(candidate.checkout_branch),
        checkout_kind=_text_token(candidate.checkout_kind),
        primary_root=_path_token(candidate.primary_root),
        primary_expected_branch=_text_token(candidate.primary_expected_branch),
        expected_checkout_root=_path_token(candidate.expected_checkout_root),
    )


def task_execution_binding_from_checkout_metadata(
    *,
    task_branch: object = '',
    agent_id: object = '',
    checkout_metadata: Optional[Mapping[str, object]] = None,
) -> TaskExecutionBinding:
    """Return one execution binding from canonical checkout metadata."""
    metadata = checkout_metadata or {}
    return TaskExecutionBinding(
        task_branch=_text_token(task_branch),
        agent_id=_text_token(agent_id),
        checkout_root=_path_token(metadata.get('checkout_root')),
        checkout_branch=_text_token(metadata.get('checkout_branch')),
        checkout_kind=_text_token(metadata.get('checkout_kind')),
        primary_root=_path_token(metadata.get('primary_root')),
        primary_expected_branch=_text_token(metadata.get('primary_expected_branch')),
        expected_checkout_root=_path_token(metadata.get('expected_checkout_root')),
    )


def task_worktree_execution_binding(
    *,
    task_branch: object,
    primary_root: object,
    primary_expected_branch: object,
    worktree_path: Optional[object] = None,
    agent_id: object = '',
) -> TaskExecutionBinding:
    """Return one execution binding for a task branch and optional linked worktree."""
    branch = _text_token(task_branch)
    resolved_worktree_path = _resolved_path_token(worktree_path)
    return TaskExecutionBinding(
        task_branch=branch,
        agent_id=_text_token(agent_id),
        checkout_root=resolved_worktree_path,
        checkout_branch=branch if resolved_worktree_path else '',
        checkout_kind='linked' if resolved_worktree_path else '',
        primary_root=_path_token(primary_root),
        primary_expected_branch=_text_token(primary_expected_branch),
        expected_checkout_root=resolved_worktree_path,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _text_token(value: object) -> str:
    return str(value or '').strip()


def _path_token(value: object) -> str:
    if value is None:
        return ''
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, os.PathLike):
        return Path(os.fspath(value)).as_posix()
    return str(value).strip()


def _resolved_path_token(value: Optional[object]) -> str:
    if value is None:
        return ''
    if isinstance(value, Path):
        return value.resolve().as_posix()
    if isinstance(value, os.PathLike):
        return Path(os.fspath(value)).resolve().as_posix()
    return str(value).strip()

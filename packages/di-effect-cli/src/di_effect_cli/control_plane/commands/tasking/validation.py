"""Control-plane task validation helpers.

Responsibility: Normalize task fields and validate cross-task coordination metadata.
Usage: Import from task command handlers and task-status serializers.
Boundary: Pure data shaping and validation; no IO or event writes.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.core.identity import validate_task_id
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name

# ============================================================================
# Public API
# ============================================================================


def args_responsible_agent_id(args: object) -> str:
    """Return the canonical task responsibility field from parsed CLI args."""
    return str(getattr(args, 'responsible_agent_id', None) or '').strip()


def responsible_agent_id_option_provided(args: object) -> bool:
    """Return whether the canonical responsible-agent flag was provided."""
    return getattr(args, 'responsible_agent_id', None) is not None


def task_responsible_agent_id(task: Dict[str, object]) -> str:
    """Return the canonical responsible-agent identifier from stored task state."""
    return str(task.get('responsible_agent_id') or '').strip()


def normalize_task_branch_value(task_id: str, value: object) -> str:
    """Resolve one task branch option against the task id default."""
    token = str(value or '').strip()
    if not token:
        token = task_id
    return normalize_task_branch_name(token)


def task_contract_error(
    *,
    goal: str,
    acceptance: List[str],
    risk_budget: object,
    responsible_agent_id: str,
) -> str:
    """Return the first missing required task-contract field, if any."""
    if not goal:
        return 'Missing required field: --goal'
    if not acceptance:
        return 'Missing required field: --acceptance'
    if not risk_budget:
        return 'Missing required field: --risk-budget'
    if not responsible_agent_id:
        return 'Missing required field: --responsible-agent-id'
    return ''


def shared_coordination_error(
    *,
    files: List[str],
    shared_files: List[str],
    shared_file_owner_task_id: str,
) -> str:
    """Validate shared-file ownership metadata for one task contract."""
    if shared_file_owner_task_id:
        error = validate_task_id(shared_file_owner_task_id)
        if error:
            return f'Invalid shared-file owner task id. {error}'
    if shared_files and not shared_file_owner_task_id:
        return 'Shared files require --shared-file-owner-task-id.'
    if shared_file_owner_task_id and not shared_files:
        return 'Shared-file owner task id requires --shared-files.'
    if not shared_files:
        return ''
    file_set = set(files)
    outside = [path for path in shared_files if path and path not in file_set]
    if outside:
        return 'Shared files must be a subset of task.files: {}.'.format(', '.join(outside))
    return ''


def dependency_reference_error(
    *,
    task_id: str,
    depends_on_task_ids: List[str],
    tasks: Dict[str, Dict[str, object]],
) -> str:
    """Validate one task dependency list against known task ids."""
    for dependency_id in depends_on_task_ids:
        if dependency_id == task_id:
            return f'Task cannot depend on itself: {task_id}.'
        if dependency_id not in tasks:
            return f'Dependency task not found: {dependency_id}. Add it first.'
    return ''

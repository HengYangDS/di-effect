"""Control-plane task contract normalization helpers.

Responsibility: Normalize task contract fields and validate cross-task coordination metadata.
Usage: Import from task command handlers and task-status serializers.
Boundary: Pure data shaping and validation; no IO or event writes.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List

from di_effect_cli.agents.core.identity import validate_task_id
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'args_responsible_agent_id',
    'dependency_reference_error',
    'normalize_acceptance',
    'normalize_task_branch_value',
    'responsible_agent_id_option_provided',
    'shared_coordination_error',
    'task_contract_error',
    'task_responsible_agent_id',
]

# ============================================================================
# Public API
# ============================================================================


def args_responsible_agent_id(args: Any) -> str:
    """Return the live task field while tolerating the deprecated CLI alias.

    Args:
        args (Any): Parsed CLI arguments.

    Returns:
        str: Preferred responsible-agent identifier.
    """
    return str(getattr(args, 'responsible_agent_id', getattr(args, 'owner', '')) or '').strip()


def responsible_agent_id_option_provided(args: Any) -> bool:
    """Return whether the live flag or deprecated CLI alias was provided.

    Args:
        args (Any): Parsed CLI arguments.

    Returns:
        bool: True when either responsible-agent option is present.
    """
    return (
        getattr(args, 'responsible_agent_id', None) is not None
        or getattr(args, 'owner', None) is not None
    )


def task_responsible_agent_id(task: Dict[str, Any]) -> str:
    """Return the live task field while tolerating pre-migration snapshots.

    Args:
        task (Dict[str, Any]): Task payload from control-plane state.

    Returns:
        str: Preferred responsible-agent identifier from stored task state.
    """
    return str(task.get('responsible_agent_id') or task.get('owner') or '').strip()


def normalize_acceptance(value: object) -> List[str]:
    """Normalize acceptance criteria input into unique ordered rows.

    Args:
        value (object): Candidate acceptance payload.

    Returns:
        List[str]: Normalized acceptance criteria.
    """
    if value is None:
        return []
    candidates: List[str] = []
    if isinstance(value, str):
        candidates = [value]
    elif isinstance(value, (list, tuple)):
        candidates = [str(item) for item in value]
    else:
        candidates = [str(value)]
    normalized: List[str] = []
    seen = set()
    for item in candidates:
        for line in item.replace('\r', '\n').split('\n'):
            for token in line.split(','):
                criterion = token.strip()
                if not criterion or criterion in seen:
                    continue
                normalized.append(criterion)
                seen.add(criterion)
    return normalized


def normalize_task_branch_value(task_id: str, value: object) -> str:
    """Resolve one task branch option against the task id default.

    Args:
        task_id (str): Task identifier used as the fallback branch suffix.
        value (object): Candidate task-branch option value.

    Returns:
        str: Canonical ``task/*`` branch token.
    """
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
    """Return the first missing required task-contract field, if any.

    Args:
        goal (str): Task goal text.
        acceptance (List[str]): Acceptance criteria rows.
        risk_budget (object): Normalized risk budget token.
        responsible_agent_id (str): Responsible agent identifier.

    Returns:
        str: Validation error message, or an empty string when valid.
    """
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
    """Validate shared-file ownership metadata for one task contract.

    Args:
        files (List[str]): Canonical task file list.
        shared_files (List[str]): Shared-file subset.
        shared_file_owner_task_id (str): Owner task id for shared-file commits.

    Returns:
        str: Validation error message, or an empty string when valid.
    """
    if shared_file_owner_task_id:
        error = validate_task_id(shared_file_owner_task_id)
        if error:
            return 'Invalid shared-file owner task id. {0}'.format(error)
    if shared_files and not shared_file_owner_task_id:
        return 'Shared files require --shared-file-owner-task-id.'
    if shared_file_owner_task_id and not shared_files:
        return 'Shared-file owner task id requires --shared-files.'
    if not shared_files:
        return ''
    file_set = set(files)
    outside = [path for path in shared_files if path and path not in file_set]
    if outside:
        return 'Shared files must be a subset of task.files: {0}.'.format(', '.join(outside))
    return ''


def dependency_reference_error(
    *,
    task_id: str,
    depends_on_task_ids: List[str],
    tasks: Dict[str, Dict[str, Any]],
) -> str:
    """Validate one task dependency list against known task ids.

    Args:
        task_id (str): Task being validated.
        depends_on_task_ids (List[str]): Dependency task ids.
        tasks (Dict[str, Dict[str, Any]]): Known task state by id.

    Returns:
        str: Validation error message, or an empty string when valid.
    """
    for dependency_id in depends_on_task_ids:
        if dependency_id == task_id:
            return 'Task cannot depend on itself: {0}.'.format(task_id)
        if dependency_id not in tasks:
            return 'Dependency task not found: {0}. Add it first.'.format(dependency_id)
    return ''

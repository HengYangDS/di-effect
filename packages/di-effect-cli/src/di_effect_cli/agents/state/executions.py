"""Control-plane execution-instance registry helpers.

Responsibility: Adapt CLI runtime paths to the shared repo-local task execution registry.
Usage: Import from mutable control-plane commands that need execution identity.
Boundary: Resolves CLI runtime layout, then delegates execution-state semantics to shared tooling.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import Optional

import di_effect_tooling.repo.task_execution as runtime
from di_effect_cli.agents.io.paths import ensure_layout
from di_effect_cli.agents.io.paths import get_paths

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'bind_task_execution',
    'active_execution_for_task',
    'current_execution_for_task',
    'execution_id_for_task',
    'load_executions',
    'record_task_handoff',
    'release_task_execution',
]

# ============================================================================
# Public API
# ============================================================================


def load_executions() -> Dict[str, Dict[str, Any]]:
    """Load normalized execution records keyed by execution id.

    Returns:
        Dict[str, Dict[str, Any]]: Normalized execution records keyed by execution id.
    """
    return runtime.load_executions(registry_path=_registry_path())


def active_execution_for_task(
    task_id: str,
    *,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Optional[Dict[str, Any]]:
    """Return the latest non-retired execution for one task, if present.

    Args:
        task_id (str): Task identifier.
        executions (Optional[Dict[str, Dict[str, Any]]]): Preloaded execution records.

    Returns:
        Optional[Dict[str, Any]]: Active execution record, if present.
    """
    return runtime.active_execution_for_task(
        task_id,
        executions=executions,
        registry_path=_registry_path(),
    )


def current_execution_for_task(
    task_id: str,
    *,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Optional[Dict[str, Any]]:
    """Return the active execution for one task via the legacy helper name.

    Args:
        task_id (str): Task identifier.
        executions (Optional[Dict[str, Dict[str, Any]]]): Preloaded execution records.

    Returns:
        Optional[Dict[str, Any]]: Active execution record, if present.
    """
    return active_execution_for_task(task_id, executions=executions)


def execution_id_for_task(
    task_id: str,
    *,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
) -> str:
    """Return the active execution id for one task, if present.

    Args:
        task_id (str): Task identifier.
        executions (Optional[Dict[str, Dict[str, Any]]]): Preloaded execution records.

    Returns:
        str: Active execution id, or an empty string when no execution exists.
    """
    return runtime.execution_id_for_task(
        task_id,
        executions=executions,
        registry_path=_registry_path(),
    )


def bind_task_execution(  # noqa: PLR0913
    task_id: str,
    *,
    agent_id: str,
    disposition: str,
    task_branch: str = '',
    checkout_root: str = '',
    checkout_branch: str = '',
    checkout_kind: str = '',
    primary_root: str = '',
    primary_expected_branch: str = '',
    expected_checkout_root: str = '',
    explicit_execution_id: str = '',
) -> Dict[str, Any]:
    """Create or resume one execution record for mutable task control.

    Args:
        task_id (str): Task identifier.
        agent_id (str): Agent identifier responsible for the claim.
        disposition (str): Target execution disposition.
        task_branch (str): Task branch name associated with the execution.
        checkout_root (str): Checkout root where the claim happened.
        checkout_branch (str): Checkout branch where the claim happened.
        checkout_kind (str): Checkout role or kind.
        primary_root (str): Primary checkout root associated with the task.
        primary_expected_branch (str): Expected branch name for the primary checkout.
        expected_checkout_root (str): Expected linked task-worktree root.
        explicit_execution_id (str): Execution id to update or reuse.

    Returns:
        Dict[str, Any]: Bound execution record.
    """
    ensure_layout()
    return runtime.bind_task_execution(
        task_id,
        agent_id=agent_id,
        disposition=disposition,
        task_branch=task_branch,
        checkout_root=checkout_root,
        checkout_branch=checkout_branch,
        checkout_kind=checkout_kind,
        primary_root=primary_root,
        primary_expected_branch=primary_expected_branch,
        expected_checkout_root=expected_checkout_root,
        explicit_execution_id=explicit_execution_id,
        registry_path=_registry_path(),
        lock_path=_lock_path(),
    )


def record_task_handoff(  # noqa: PLR0913
    task_id: str,
    *,
    agent_id: str,
    handoff_ref: str,
    handoff_json_ref: str,
    handoff_next_action: str,
    handoff_updated: str,
    task_branch: str = '',
    checkout_root: str = '',
    checkout_branch: str = '',
    checkout_kind: str = '',
    primary_root: str = '',
    primary_expected_branch: str = '',
    expected_checkout_root: str = '',
    explicit_execution_id: str = '',
) -> Dict[str, Any]:
    """Persist one execution handoff update.

    Args:
        task_id (str): Task identifier.
        agent_id (str): Agent identifier responsible for the handoff.
        handoff_ref (str): Human-readable handoff reference.
        handoff_json_ref (str): Machine-readable handoff reference.
        handoff_next_action (str): Next action recorded in the handoff.
        handoff_updated (str): Handoff update timestamp.
        task_branch (str): Task branch name associated with the execution.
        checkout_root (str): Checkout root where the handoff happened.
        checkout_branch (str): Checkout branch where the handoff happened.
        checkout_kind (str): Checkout role or kind.
        primary_root (str): Primary checkout root associated with the task.
        primary_expected_branch (str): Expected branch name for the primary checkout.
        expected_checkout_root (str): Expected linked task-worktree root.
        explicit_execution_id (str): Execution id to update or reuse.

    Returns:
        Dict[str, Any]: Updated execution record containing the handoff payload.
    """
    ensure_layout()
    return runtime.record_task_handoff(
        task_id,
        agent_id=agent_id,
        handoff_ref=handoff_ref,
        handoff_json_ref=handoff_json_ref,
        handoff_next_action=handoff_next_action,
        handoff_updated=handoff_updated,
        task_branch=task_branch,
        checkout_root=checkout_root,
        checkout_branch=checkout_branch,
        checkout_kind=checkout_kind,
        primary_root=primary_root,
        primary_expected_branch=primary_expected_branch,
        expected_checkout_root=expected_checkout_root,
        explicit_execution_id=explicit_execution_id,
        registry_path=_registry_path(),
        lock_path=_lock_path(),
    )


def release_task_execution(
    task_id: str,
    *,
    agent_id: str,
    status: str,
    explicit_execution_id: str = '',
) -> Optional[Dict[str, Any]]:
    """Update execution disposition when a claim is released.

    Args:
        task_id (str): Task identifier.
        agent_id (str): Agent identifier releasing the claim.
        status (str): Release status that determines the closing disposition.
        explicit_execution_id (str): Execution id to update or reuse.

    Returns:
        Optional[Dict[str, Any]]: Updated execution record, or ``None`` when no record matches.
    """
    ensure_layout()
    return runtime.release_task_execution(
        task_id,
        agent_id=agent_id,
        status=status,
        explicit_execution_id=explicit_execution_id,
        registry_path=_registry_path(),
        lock_path=_lock_path(),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _registry_path() -> Path:
    paths = get_paths()
    candidate = getattr(paths, 'executions_file', None)
    if isinstance(candidate, Path):
        return candidate
    return Path(paths.base_dir) / 'executions.json'


def _lock_path() -> Path:
    paths = get_paths()
    candidate = getattr(paths, 'lock_file', None)
    if isinstance(candidate, Path):
        return candidate
    return Path(paths.base_dir) / '.lock'

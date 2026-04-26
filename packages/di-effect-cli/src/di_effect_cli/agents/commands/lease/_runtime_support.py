"""Lease acquisition runtime support helpers.

Responsibility: Execute injected lease-support workflows that keep the public lease module thin.
Usage: Called from lease command wrappers with explicit dependency injection.
Boundary: Uses only the injected command dependencies and never reaches outside that surface.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.commands.lease._coordination_support import (
    _blocking_coordination_action_preview,
)
from di_effect_cli.agents.commands.lease._coordination_support import (
    _blocking_coordination_task_ids,
)
from di_effect_cli.agents.commands.lease._coordination_support import _coordination_peer_ids
from di_effect_cli.agents.commands.lease._coordination_support import _coordination_task_ids
from di_effect_cli.agents.commands.lease._coordination_support import (
    _lease_coordination_action_blocks_new_work,
)
from di_effect_cli.agents.commands.lease._coordination_support import (
    _lease_coordination_priority_prefix,
)
from di_effect_cli.agents.state.analysis.closeout_contract import resolve_task_owner_surface_wip
from di_effect_cli.agents.state.analysis.closeout_priority import agent_tail_close_priority_entries

# ============================================================================
# Private Helpers
# ============================================================================


def _converge_task_to_active_directive(
    *,
    task_id: str,
    task: Dict,
    agent_id: str,
    directive: Dict[str, object],
    paths: object,
    deps: Any,
) -> Dict:
    patch = deps.build_task_directive_kernel_patch(task, directive)
    if not patch:
        return task
    deps.append_event(
        {
            'type': 'task.update',
            'agent': agent_id,
            'task_id': task_id,
            **patch,
        },
        paths=paths,
    )
    merged = dict(task)
    merged.update(patch)
    return merged


def _directive_alignment_error(
    *,
    task_id: str,
    task: Dict,
    directive: Dict[str, object],
    deps: Any,
) -> str:
    if not directive:
        return ''
    report = deps.evaluate_task_directive_alignment(task, directive)
    if not bool(report.get('applies')) or bool(report.get('aligned')):
        return ''
    return 'Task {0} does not satisfy active directive {1}@r{2}: {3}.'.format(
        task_id,
        directive.get('directive_id') or 'unknown',
        directive.get('revision') or 0,
        ', '.join([str(item) for item in report.get('missing') or []]) or 'unknown drift',
    )


def _lease_coordination_priority_error(
    *,
    task_id: str,
    agent_id: str,
    snapshot: object,
    force: bool,
    deps: Any,
) -> str:
    if force:
        return ''
    awareness = deps.project_agent_awareness(
        agent_id,
        snapshot,
        coordination_task_ids=(),
        extra_context_refs=(),
    )
    blocking_actions = _blocking_coordination_actions(awareness, agent_id=agent_id, deps=deps)
    if not blocking_actions:
        tail_close_entries = [
            entry
            for entry in agent_tail_close_priority_entries(
                snapshot,
                awareness=awareness,
                agent_id=agent_id,
            )
            if str(entry.get('task_id') or '').strip() != task_id
        ]
        if not tail_close_entries:
            return ''
        preview_limit = int(getattr(deps, '_COORDINATION_ACTION_PREVIEW_LIMIT', 2) or 2)
        tail_close_task_ids = [
            str(entry.get('task_id') or '').strip()
            for entry in tail_close_entries
            if str(entry.get('task_id') or '').strip()
        ]
        preview = ', '.join(tail_close_task_ids[:preview_limit])
        if len(tail_close_task_ids) > preview_limit:
            preview = '{0}, +{1} more'.format(preview, len(tail_close_task_ids) - preview_limit)
        return 'Agent {0} has {1} on {2}; close {3} before acquiring {4}. Use --force to override.'.format(
            agent_id,
            _tail_close_debt_label(tail_close_entries),
            preview,
            'it' if len(tail_close_task_ids) == 1 else 'them',
            task_id,
        )
    blocking_task_ids = _blocking_coordination_task_ids(blocking_actions)
    if task_id in blocking_task_ids:
        return ''
    action_preview = ', '.join(
        [
            _blocking_coordination_action_preview(action, agent_id=agent_id)
            for action in blocking_actions[: deps._COORDINATION_ACTION_PREVIEW_LIMIT]
        ]
    )
    if len(blocking_actions) > deps._COORDINATION_ACTION_PREVIEW_LIMIT:
        action_preview = '{0}, +{1} more'.format(
            action_preview,
            len(blocking_actions) - deps._COORDINATION_ACTION_PREVIEW_LIMIT,
        )
    message_prefix = _lease_coordination_priority_prefix(blocking_actions)
    if blocking_task_ids:
        return (
            '{0} requires attention before leasing {1}: '
            'resolve {2} first ({3}). Use --force to override.'
        ).format(
            message_prefix,
            task_id,
            ', '.join(blocking_task_ids),
            action_preview,
        )
    return ('{0} requires attention before leasing {1} ({2}). Use --force to override.').format(
        message_prefix,
        task_id,
        action_preview or 'coordination convergence pending',
    )


def _lease_force_override_reasons(
    *,
    task_id: str,
    agent_id: str,
    snapshot: object,
    awareness: Optional[Dict[str, object]],
    deps: Any,
) -> List[str]:
    """Return structured reasons for a forced lease-acquire override."""
    projected_awareness = (
        awareness
        if isinstance(awareness, dict)
        else deps.project_agent_awareness(
            agent_id,
            snapshot,
            coordination_task_ids=(),
            extra_context_refs=(),
        )
    )
    reasons: List[str] = []
    blocking_actions = _blocking_coordination_actions(
        projected_awareness,
        agent_id=agent_id,
        deps=deps,
    )
    blocking_task_ids = _blocking_coordination_task_ids(blocking_actions)
    if blocking_actions and task_id not in blocking_task_ids:
        reasons.append('coordination-priority-override')
    tail_close_entries = [
        entry
        for entry in agent_tail_close_priority_entries(
            snapshot,
            awareness=projected_awareness,
            agent_id=agent_id,
        )
        if str(entry.get('task_id') or '').strip() != task_id
    ]
    if any(
        'break-glass' in list(entry.get('priority_kinds') or []) for entry in tail_close_entries
    ):
        reasons.append('break-glass-override')
    if any(
        'closeout-gap' in list(entry.get('priority_kinds') or []) for entry in tail_close_entries
    ):
        reasons.append('closeout-debt-override')
    tasks = getattr(snapshot, 'tasks', {}) if snapshot is not None else {}
    leases = getattr(snapshot, 'leases', {}) if snapshot is not None else {}
    task_executions = getattr(snapshot, 'task_executions', {}) if snapshot is not None else {}
    task = dict(tasks.get(task_id) or {}) if isinstance(tasks, dict) else {}
    owner_surface_wip = resolve_task_owner_surface_wip(
        task_id=task_id,
        task=task,
        tasks=tasks if isinstance(tasks, dict) else {},
        leases=leases if isinstance(leases, dict) else {},
        task_executions=task_executions if isinstance(task_executions, dict) else {},
    )
    if list(owner_surface_wip.get('wip_blocking_task_ids') or []):
        reasons.append('owner-surface-wip-override')
    return reasons


def _claim_coordination_actions_for_task(
    *,
    agent_id: str,
    snapshot: object,
    task_id: str,
    paths: object,
    deps: Any,
) -> List[Dict[str, object]]:
    task_token = str(task_id or '').strip()
    if not task_token:
        return []
    awareness = deps.project_agent_awareness(
        agent_id,
        snapshot,
        coordination_task_ids=(),
        extra_context_refs=(),
    )
    claimable_actions: List[Dict[str, object]] = []
    for raw_action in list(awareness.get('coordination_actions') or []):
        action = dict(raw_action) if isinstance(raw_action, dict) else {}
        if not action:
            continue
        task_ids = [
            str(item).strip() for item in list(action.get('task_ids') or []) if str(item).strip()
        ]
        if task_token not in task_ids:
            continue
        if not deps.coordination_action_is_actionable_for_agent(action, agent_id=agent_id):
            continue
        claimable_actions.append(action)
    if not claimable_actions:
        return []
    claimed_actions = deps.claim_coordination_actions(
        claimable_actions,
        actor_agent_id=agent_id,
        paths=paths,
        enforce_single_writer=False,
    )
    if claimed_actions:
        _append_coordination_claim_event(
            claimed_actions,
            agent_id=agent_id,
            paths=paths,
            deps=deps,
        )
    return claimed_actions


def _append_coordination_claim_event(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
    paths: object,
    deps: Any,
) -> None:
    task_ids = _coordination_task_ids(actions)
    peer_agent_ids = _coordination_peer_ids(actions, agent_id=agent_id)
    event = {
        'type': 'coordination.claim',
        'agent': agent_id,
        'coordination_keys': [
            deps.coordination_action_key(action)
            for action in actions
            if deps.coordination_action_key(action)
        ],
        'coordination_kinds': sorted(
            {
                str(action.get('kind') or '').strip()
                for action in actions
                if str(action.get('kind') or '').strip()
            }
        ),
        'peer_agent_ids': peer_agent_ids,
    }
    if task_ids:
        event['task_id'] = task_ids[0]
        if len(task_ids) > 1:
            event['related_task_ids'] = task_ids[1:]
    reclaimed_from_agent_ids = sorted(
        {
            str(action.get('reclaimed_from_agent_id') or '').strip()
            for action in actions
            if str(action.get('reclaimed_from_agent_id') or '').strip()
        }
    )
    if reclaimed_from_agent_ids:
        event['reclaimed_from_agent_ids'] = reclaimed_from_agent_ids
    deps.append_event(event, paths=paths)


def _tail_close_debt_label(entries: List[Dict[str, object]]) -> str:
    priority_kinds = {
        str(kind).strip()
        for entry in entries
        for kind in list(entry.get('priority_kinds') or [])
        if str(kind).strip()
    }
    if priority_kinds == {'break-glass'}:
        return 'active break-glass debt'
    if priority_kinds == {'closeout-gap'}:
        return 'closeout debt'
    return 'tail-close debt'


def _lease_acquire_precondition_error(
    *,
    task_id: str,
    task: Dict,
    tasks: Dict[str, Dict],
    directive: Dict[str, object],
    deps: Any,
) -> str:
    directive_error = _directive_alignment_error(
        task_id=task_id,
        task=task,
        directive=directive,
        deps=deps,
    )
    if directive_error:
        return directive_error
    dependency_error = deps.lease_dependency_error(task, tasks)
    if dependency_error:
        return dependency_error
    return deps.lease_start_contract_error(task)


def _maybe_bootstrap_lease_acquire(
    *,
    args: Any,
    agent_id: str,
    task: Optional[Dict],
    paths: object,
    deps: Any,
) -> Optional[int]:
    if os.environ.get(deps._LEASE_ACQUIRE_WORKTREE_BOOTSTRAP_ENV) == '1':
        return None
    if not bool(getattr(args, 'bootstrap_worktree', True)):
        return None
    task_id = str(getattr(args, 'task_id', '') or '').strip()
    task_branch_token = str((task or {}).get('task_branch') or task_id).strip() or task_id
    try:
        binding = deps.describe_task_worktree_binding(
            paths.root,
            branch_name=task_branch_token,
            current_root=paths.root,
        )
    except RuntimeError as exc:
        return deps.fail(str(exc))
    if str(getattr(binding, 'current_checkout_kind', '') or '').strip() != 'primary':
        return None
    try:
        bootstrap = deps.ensure_task_worktree(
            paths.root,
            branch_name=binding.task_branch,
            current_root=paths.root,
        )
    except (RuntimeError, ValueError) as exc:
        return deps.fail(str(exc))
    env = deps.apply_pythonpath(root=bootstrap.worktree_path)
    env[deps._LEASE_ACQUIRE_WORKTREE_BOOTSTRAP_ENV] = '1'
    env['AGENT_ID'] = agent_id
    command = [
        sys.executable,
        '-m',
        'di_effect_cli.agents',
        'lease-acquire',
        task_id,
        '--ttl-min',
        str(
            int(
                getattr(args, 'ttl_minutes', deps.DEFAULT_LEASE_TTL_MIN)
                or deps.DEFAULT_LEASE_TTL_MIN
            )
        ),
    ]
    if bool(getattr(args, 'force', False)):
        command.append('--force')
    if bool(getattr(args, 'sync_files', False)):
        command.append('--sync-files')
    result = deps.run_command(
        command,
        cwd=bootstrap.worktree_path,
        env=env,
        capture_output=True,
        encoding='utf-8',
    )
    if deps.command_ok(result):
        return 0
    detail = deps.command_detail(result)
    message = 'Failed to acquire the lease for {0} from task worktree {1}: {2}'.format(
        task_id,
        bootstrap.worktree_path.as_posix(),
        detail or 'unknown error',
    )
    return deps.fail(message)


def _blocking_coordination_actions(
    awareness: Dict[str, object],
    *,
    agent_id: str,
    deps: Any,
) -> List[Dict[str, object]]:
    agent_token = str(agent_id or '').strip()
    actions: List[Dict[str, object]] = []
    for raw_action in list(awareness.get('coordination_actions') or []):
        action = dict(raw_action) if isinstance(raw_action, dict) else {}
        if not action:
            continue
        if not _lease_coordination_action_blocks_new_work(action, agent_id=agent_token):
            continue
        agent_ids = [
            str(item).strip() for item in list(action.get('agent_ids') or []) if str(item).strip()
        ]
        if agent_token and agent_token not in agent_ids:
            continue
        if not deps.coordination_action_is_actionable_for_agent(action, agent_id=agent_token):
            continue
        if deps.coordination_action_blocking_claim_owner(action, agent_id=agent_token):
            continue
        actions.append(action)
    return actions

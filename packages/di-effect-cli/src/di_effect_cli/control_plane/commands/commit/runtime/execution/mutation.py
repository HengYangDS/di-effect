"""Commit plan locking helpers."""

# ============================================================================
# Imports
# ============================================================================

import shlex
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.commands.commit.runtime.models.context import CommitContext
from di_effect_cli.control_plane.commands.commit.runtime.models.plan import LockedCommitPlan
from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Public API
# ============================================================================


def load_locked_commit_plan(
    *,
    deps: Mapping[str, DynamicValue],
    context: CommitContext,
) -> Tuple[Optional[LockedCommitPlan], str, bool]:
    """Resolve a commit plan, pre-commit mutations, target branch, and push gate."""
    if context.config.get('require_index_clean') and deps['git_has_staged_changes'](
        cwd=context.paths.root
    ):
        return None, 'Staged changes present; commit or reset the index first.', False
    plan_data, plan_error = _commit_plan_or_error(deps=deps, context=context)
    if plan_error:
        return None, plan_error, True
    pre_commit_error = _run_pre_commit_commands(deps=deps, context=context)
    if pre_commit_error:
        return None, pre_commit_error, False
    if _has_pre_commit_commands(context):
        plan_data, plan_error = _commit_plan_or_error(deps=deps, context=context)
        if plan_error:
            return None, plan_error, True
    branch_name, branch_error, benign = _resolve_commit_branch(deps=deps, context=context)
    if branch_error:
        return None, branch_error, benign
    if plan_data is None:
        return None, 'Commit plan missing.', True
    return (
        LockedCommitPlan(
            plan_data=plan_data,
            branch_name=branch_name,
            push_deferred_reason=_commit_push_deferred_reason(deps=deps, context=context),
        ),
        '',
        False,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _commit_plan_or_error(
    *, deps: Mapping[str, DynamicValue], context: CommitContext
) -> Tuple[Optional[Dict[str, object]], str]:
    """Build a commit plan or return the canonical error string."""
    plan, error_message = deps['build_commit_plan'](
        context.task_data,
        context.config,
        task_id=context.task_id,
        tasks=context.snapshot.tasks,
        leases=context.snapshot.leases,
        root=context.paths.root,
    )
    if error_message:
        return None, error_message
    if plan is None:
        return None, 'Commit plan missing.'
    return plan, ''


def _run_pre_commit_commands(*, deps: Mapping[str, DynamicValue], context: CommitContext) -> str:
    """Run configured pre-commit commands and return the first failure."""
    if context.args.dry_run:
        return ''
    for command in context.config.get('pre_commit_commands') or []:
        if not command:
            continue
        command_args = _resolve_pre_commit_command(command)
        if not command_args:
            continue
        result = deps['run_command'](command_args, cwd=context.paths.root, check=False)
        if not deps['command_ok'](result):
            return f'Pre-commit command failed: {command}'
    return ''


def _has_pre_commit_commands(context: CommitContext) -> bool:
    """Return whether the context has pre-commit commands configured."""
    return bool(context.config.get('pre_commit_commands'))


def _resolve_pre_commit_command(command: object) -> List[str]:
    """Normalize a configured pre-commit command into argv tokens."""
    if isinstance(command, (list, tuple)):
        return [str(item) for item in command if str(item)]
    if isinstance(command, str):
        return [item for item in shlex.split(command) if item]
    return [str(command)]


def _resolve_commit_branch(
    *, deps: Mapping[str, DynamicValue], context: CommitContext
) -> Tuple[str, str, bool]:
    """Resolve and prepare the target branch for commit execution."""
    branch_name, branch_error = _commit_branch_name(context)
    if branch_error:
        return '', branch_error, False
    branch_ready_error, benign = _ensure_commit_branch_ready(
        deps=deps,
        context=context,
        branch_name=branch_name,
    )
    if branch_ready_error:
        return '', branch_ready_error, benign
    return branch_name, '', False


def _commit_branch_name(context: CommitContext) -> Tuple[str, str]:
    """Return the configured commit branch name and validation error."""
    branch_strategy = context.config.get('branch_strategy') or 'task'
    if branch_strategy == 'task':
        return context.expected_branch, ''
    if branch_strategy == 'none':
        return '', ''
    return '', f'Unsupported branch strategy: {branch_strategy}. Use task or none.'


def _ensure_commit_branch_ready(
    *,
    deps: Mapping[str, DynamicValue],
    context: CommitContext,
    branch_name: str,
) -> Tuple[str, bool]:
    """Ensure worktree coordination allows the commit branch."""
    current_branch = deps['git_current_branch'](cwd=context.paths.root)
    coordination_error = deps['task_worktree_coordination_error'](
        task_id=context.task_id,
        task_data=context.task_data,
        lease=context.lease,
        current_branch=current_branch,
        target_branch=branch_name or None,
        current_root=context.paths.root.resolve(),
    )
    if coordination_error:
        return coordination_error, True
    if not branch_name:
        return '', False
    branch_switch_error = deps['shared_worktree_branch_switch_error'](
        agent_id=context.agent_id,
        task_id=context.task_id,
        current_branch=current_branch,
        target_branch=branch_name,
        leases=context.snapshot.leases,
        enabled=bool(context.config.get('protect_shared_worktree_branch_switch', True)),
        current_root=context.paths.root.resolve(),
    )
    if branch_switch_error:
        return branch_switch_error, True
    if current_branch != branch_name and not deps['git_checkout_branch'](
        branch_name,
        cwd=context.paths.root,
    ):
        return f'Failed to switch to branch {branch_name}.', False
    return '', False


def _commit_push_deferred_reason(
    *, deps: Mapping[str, DynamicValue], context: CommitContext
) -> str:
    """Return the configured push cooldown reason for one commit workflow."""
    if not context.config.get('push'):
        return ''
    return deps['push_cooldown_reason'](
        events=context.snapshot.events,
        task_id=context.task_id,
        agent_id=context.agent_id,
        cooldown_seconds=int(context.config.get('push_cooldown_seconds') or 0),
    )

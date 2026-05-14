"""Commit plan application runtime."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Tuple

from di_effect_cli.control_plane.commands.commit.runtime.models.context import CommitContext
from di_effect_cli.control_plane.commands.commit.runtime.models.plan import LockedCommitPlan
from di_effect_cli.control_plane.commands.commit.runtime.models.state import CommitMutationRuntime

from .coordination import coordination_task_ids
from .results import quiet_commit_result

# ============================================================================
# Public API
# ============================================================================


def apply_commit(
    *,
    deps: Mapping[str, Any],
    context: CommitContext,
    locked_plan: LockedCommitPlan,
) -> int:
    """Apply one locked commit plan and emit the canonical result."""
    mutation = CommitMutationRuntime()
    added, add_error = deps['stage_files'](
        locked_plan.plan_data['candidates'], cwd=context.paths.root
    )
    if not added:
        return quiet_commit_result(
            deps=deps,
            args=context.args,
            json_context=context.json_context,
            message=f'Git add failed: {add_error}',
        )
    commit_error = _git_commit_error(deps=deps, context=context)
    if commit_error:
        return quiet_commit_result(
            deps=deps,
            args=context.args,
            json_context=context.json_context,
            message=commit_error,
        )
    _sync_task_files_on_commit(
        deps=deps,
        context=context,
        locked_plan=locked_plan,
        mutation=mutation,
    )
    commit_sha = _record_commit_sha_note(deps=deps, context=context, mutation=mutation)
    pushed, push_error = _push_commit(
        deps=deps,
        context=context,
        mutation=mutation,
        push_deferred_reason=locked_plan.push_deferred_reason,
    )
    if push_error:
        _sync_control_plane_if_dirty(
            deps=deps,
            context=context,
            mutation=mutation,
            acknowledge=True,
        )
        return quiet_commit_result(
            deps=deps,
            args=context.args,
            json_context=context.json_context,
            message=push_error,
        )
    _finalize_commit_success(deps=deps, context=context, mutation=mutation)
    _emit_commit_success(
        deps=deps,
        context=context,
        locked_plan=locked_plan,
        pushed=pushed,
        commit_sha=commit_sha,
    )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _git_commit_error(*, deps: Mapping[str, Any], context: CommitContext) -> str:
    """Return a git commit error, or an empty string on success."""
    commit_args = ['commit', '-m', context.subject]
    if context.body:
        commit_args.extend(['-m', context.body])
    commit_result = deps['git_run'](commit_args, cwd=context.paths.root)
    if commit_result is not None and deps['command_ok'](commit_result):
        return ''
    stderr = deps['command_detail'](commit_result) or 'git commit failed'
    return f'Git commit failed: {stderr}'


def _sync_task_files_on_commit(
    *,
    deps: Mapping[str, Any],
    context: CommitContext,
    locked_plan: LockedCommitPlan,
    mutation: CommitMutationRuntime,
) -> None:
    """Sync task file metadata after a successful commit when configured."""
    if not context.config.get('sync_files_on_commit'):
        return
    existing_files = context.task_data.get('files') or []
    merged_files = deps['merge_files'](existing_files, locked_plan.plan_data['candidates'])
    if merged_files == existing_files:
        return
    _append_control_plane_event(
        deps=deps,
        context=context,
        mutation=mutation,
        event={
            'type': 'task.update',
            'agent': context.agent_id,
            'task_id': context.task_id,
            'files': merged_files,
        },
    )


def _record_commit_sha_note(
    *,
    deps: Mapping[str, Any],
    context: CommitContext,
    mutation: CommitMutationRuntime,
) -> str:
    """Record the committed SHA in the control-plane event log."""
    sha_result = deps['git_run'](['rev-parse', 'HEAD'], cwd=context.paths.root)
    commit_sha = (
        deps['command_stdout'](sha_result).strip()
        if sha_result and deps['command_ok'](sha_result)
        else ''
    )
    if not commit_sha:
        return ''
    _append_control_plane_event(
        deps=deps,
        context=context,
        mutation=mutation,
        event={
            'type': 'note',
            'agent': context.agent_id,
            'task_id': context.task_id,
            'message': f'commit {commit_sha[:12]}',
        },
    )
    return commit_sha


def _push_commit(
    *,
    deps: Mapping[str, Any],
    context: CommitContext,
    mutation: CommitMutationRuntime,
    push_deferred_reason: str,
) -> Tuple[bool, str]:
    """Push a completed commit when configured and not cooldown-gated."""
    if not context.config.get('push') or push_deferred_reason:
        return False, ''
    remote = context.config.get('remote') or 'origin'
    push_result = deps['git_run'](['push', remote, 'HEAD'], cwd=context.paths.root)
    if push_result is None or not deps['command_ok'](push_result):
        stderr = deps['command_detail'](push_result) or 'git push failed'
        return False, f'Git push failed: {stderr}'
    _append_control_plane_event(
        deps=deps,
        context=context,
        mutation=mutation,
        event={
            'type': 'note',
            'agent': context.agent_id,
            'task_id': context.task_id,
            'message': f'push {remote}',
        },
    )
    return True, ''


def _append_control_plane_event(
    *,
    deps: Mapping[str, Any],
    context: CommitContext,
    mutation: CommitMutationRuntime,
    event: Dict[str, Any],
) -> None:
    """Append one event and mark control-plane views dirty."""
    deps['append_event'](event, paths=context.paths)
    mutation.dirty = True


def _finalize_commit_success(
    *,
    deps: Mapping[str, Any],
    context: CommitContext,
    mutation: CommitMutationRuntime,
) -> None:
    """Refresh or sync control-plane views after successful commit execution."""
    if mutation.dirty:
        _sync_control_plane_if_dirty(
            deps=deps,
            context=context,
            mutation=mutation,
            acknowledge=True,
        )
        return
    _refresh_commit_presence(deps=deps, context=context)


def _sync_control_plane_if_dirty(
    *,
    deps: Mapping[str, Any],
    context: CommitContext,
    mutation: CommitMutationRuntime,
    acknowledge: bool,
) -> None:
    """Sync control-plane views when this commit workflow mutated events."""
    if not mutation.dirty:
        return
    current_snapshot = deps['resolve_control_plane_snapshot'](paths=context.paths)
    if acknowledge:
        deps['ack_agent_observation'](
            context.agent_id,
            current_snapshot,
            coordination_task_ids=coordination_task_ids(context.task_id),
        )
        current_snapshot = deps['resolve_control_plane_snapshot'](paths=context.paths)
    deps['sync_control_plane_views'](snapshot=current_snapshot)
    if acknowledge:
        current_snapshot = deps['resolve_control_plane_snapshot'](paths=context.paths)
        deps['ack_agent_observation'](
            context.agent_id,
            current_snapshot,
            coordination_task_ids=coordination_task_ids(context.task_id),
        )
        deps['sync_control_plane_views'](
            snapshot=deps['resolve_control_plane_snapshot'](paths=context.paths),
            emit_coordination_events=False,
        )
    mutation.dirty = False


def _refresh_commit_presence(*, deps: Mapping[str, Any], context: CommitContext) -> None:
    """Refresh agent presence when commit execution had no control-plane mutations."""
    current_snapshot = deps['resolve_control_plane_snapshot'](paths=context.paths)
    deps['refresh_agent_presence'](
        context.agent_id,
        snapshot=current_snapshot,
        coordination_task_ids=coordination_task_ids(context.task_id),
    )
    deps['sync_control_plane_views'](
        snapshot=deps['resolve_control_plane_snapshot'](paths=context.paths)
    )


def _emit_commit_success(
    *,
    deps: Mapping[str, Any],
    context: CommitContext,
    locked_plan: LockedCommitPlan,
    pushed: bool,
    commit_sha: str,
) -> None:
    """Emit a JSON success payload after a completed non-plan commit."""
    if not context.args.json or context.args.error_only:
        return
    payload = dict(context.json_context)
    payload.update(
        {
            'ok': True,
            'plan': False,
            'files': locked_plan.plan_data['candidates'],
            'total_lines': locked_plan.plan_data['total_lines'],
            'branch': locked_plan.branch_name,
            'message': {
                'subject': context.subject,
                'body': context.body,
            },
            'sha': commit_sha,
            'push': pushed,
            'push_deferred_reason': locked_plan.push_deferred_reason,
            'remote': context.config.get('remote') or 'origin',
        }
    )
    deps['emit_json'](payload, json_lines=context.args.json_lines)

"""Commit-command workflow runtime."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_foundation.typing.dynamic import DynamicValue

from .context import apply_commit_cli_overrides
from .context import apply_default_commit_args
from .context import build_json_context
from .context import load_commit_context
from .context import require_enabled_error
from .execution.apply import apply_commit
from .execution.gate import resolve_commit_mutation_gate
from .execution.mutation import load_locked_commit_plan
from .execution.plan_reporting import emit_commit_plan
from .execution.results import quiet_commit_result

# ============================================================================
# Public API
# ============================================================================


def run_commit_workflow(args: DynamicValue, *, deps: Mapping[str, DynamicValue]) -> int:
    """Execute the dependency-injected control-plane commit workflow."""
    agent_id = deps['get_agent_id'](args)
    if not agent_id:
        return deps['fail'](deps['AGENT_ID_REQUIRED_MESSAGE'])
    apply_default_commit_args(args)
    config = deps['load_git_config'](args.git_config)
    apply_commit_cli_overrides(args=args, config=config)
    json_context = build_json_context(agent_id=agent_id, args=args)
    enabled_error = require_enabled_error(args=args, config=config)
    if enabled_error:
        return quiet_commit_result(
            deps=deps,
            args=args,
            json_context=json_context,
            message=enabled_error,
            benign=True,
        )
    paths = deps['get_paths']()
    snapshot = deps['resolve_control_plane_snapshot'](paths=paths)
    context, context_error, benign = load_commit_context(
        deps=deps,
        args=args,
        config=config,
        paths=paths,
        snapshot=snapshot,
        agent_id=agent_id,
        json_context=json_context,
    )
    if context is None:
        return quiet_commit_result(
            deps=deps,
            args=args,
            json_context=json_context,
            message=context_error,
            benign=benign,
        )
    if not args.dry_run:
        mutation_gate = resolve_commit_mutation_gate(
            deps=deps,
            snapshot=context.snapshot,
            agent_id=context.agent_id,
            task_id=context.task_id,
            task_data=context.task_data,
        )
        if mutation_gate.get('blocked'):
            sync_state = mutation_gate.get('sync_state')
            if not isinstance(sync_state, dict):
                sync_state = deps['sync_state_payload'](
                    context.snapshot,
                    awareness=(
                        mutation_gate.get('awareness')
                        if isinstance(mutation_gate.get('awareness'), dict)
                        else {}
                    ),
                    agent_id=context.agent_id,
                )
            awareness_payload = deps['gated_awareness_payload'](
                mutation_gate.get('awareness')
                if isinstance(mutation_gate.get('awareness'), dict)
                else {},
                agent_id=context.agent_id,
                agent_view=mutation_gate.get('agent_view'),
            )
            return quiet_commit_result(
                deps=deps,
                args=args,
                json_context=context.json_context,
                message=str(mutation_gate.get('message') or mutation_gate.get('error') or ''),
                extra_payload={
                    'task_id': context.task_id,
                    'action': mutation_gate.get('action'),
                    'status': mutation_gate.get('status'),
                    'blocked': bool(mutation_gate.get('blocked')),
                    'message': mutation_gate.get('message') or '',
                    'blocking_reasons': list(mutation_gate.get('blocking_reasons') or []),
                    'remediation': list(mutation_gate.get('remediation') or []),
                    'execution_mode': context.snapshot.execution_mode,
                    'convergence': getattr(context.snapshot, 'convergence', {}),
                    'sync_state': sync_state,
                    'awareness': awareness_payload,
                    'agent_view': mutation_gate.get('agent_view') or {},
                },
            )
    with deps['FileLock'](paths.git_lock_file):
        locked_plan, plan_error, benign = load_locked_commit_plan(deps=deps, context=context)
        if locked_plan is None:
            return quiet_commit_result(
                deps=deps,
                args=args,
                json_context=context.json_context,
                message=plan_error,
                benign=benign,
            )
        if args.dry_run:
            return emit_commit_plan(deps=deps, context=context, locked_plan=locked_plan)
        return apply_commit(deps=deps, context=context, locked_plan=locked_plan)

"""Task CLI subcommand registration.

Responsibility: Register task-subcommand CLI wiring for the agent control plane.
Usage: Call register_task_commands() with the task Typer app.
Boundary: CLI wiring only; delegates execution to command modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Any
from typing import List
from typing import Optional

from di_effect_cli.agents.cli_context import ctx_args
from di_effect_cli.agents.commands.handoffs import run_task_handoff
from di_effect_cli.agents.commands.tasks import run_task_add
from di_effect_cli.agents.commands.tasks import run_task_update
from di_effect_cli.agents.commands.validators import commit_cadence_minutes_option
from di_effect_cli.agents.commands.validators import priority_option
from di_effect_cli.agents.commands.validators import risk_budget_option
from di_effect_cli.agents.commands.validators import status_option
from di_effect_tooling.cli.runtime import typer

if TYPE_CHECKING:
    from typing import Any as TyperContext
else:
    TyperContext = typer.Context

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_task_commands',
]

# ============================================================================
# Public API
# ============================================================================


def register_task_commands(task_app: Any, typer_module: Any) -> None:
    """Register task subcommands on the task Typer app.

    Args:
        task_app (Any): Task Typer application.
        typer_module (Any): Typer module or compatible runtime.
    """

    @task_app.command('add')
    def _task_add(  # noqa: PLR0913
        ctx: TyperContext,
        task_id: str,
        title: str,
        status: str = typer_module.Option('next', '--status', callback=status_option),
        scope: str = typer_module.Option('', '--scope'),
        goal: str = typer_module.Option('', '--goal'),
        reason: str = typer_module.Option('', '--reason'),
        acceptance: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--acceptance',
            help='Acceptance criteria (repeatable).',
        ),
        risk_budget: Optional[str] = typer_module.Option(
            None, '--risk-budget', callback=risk_budget_option
        ),
        responsible_agent_id: str = typer_module.Option(
            '',
            '--responsible-agent-id',
            '--owner',
            help='Responsible agent id. Deprecated compatibility alias: --owner.',
        ),
        task_branch: str = typer_module.Option('', '--task-branch'),
        commit_type: str = typer_module.Option('', '--type'),
        files: str = typer_module.Option('', '--files'),
        depends_on: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--depends-on',
            help='Task ids that must be done before this task can be claimed (repeatable).',
        ),
        context_ref: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--context-ref',
            help='Repo-relative context refs shared with parallel tasks (repeatable).',
        ),
        shared_files: str = typer_module.Option('', '--shared-files'),
        shared_file_owner_task_id: str = typer_module.Option('', '--shared-file-owner-task-id'),
        commit_cadence_minutes: Optional[int] = typer_module.Option(
            None,
            '--commit-cadence-minutes',
            callback=commit_cadence_minutes_option,
        ),
        files_from_git: bool = typer_module.Option(False, '--files-from-git'),
        priority: int = typer_module.Option(0, '--priority', callback=priority_option),
    ) -> int:
        return run_task_add(
            ctx_args(
                ctx,
                task_id=task_id,
                title=title,
                status=status,
                scope=scope,
                goal=goal,
                reason=reason,
                acceptance=acceptance,
                risk_budget=risk_budget,
                responsible_agent_id=responsible_agent_id,
                task_branch=task_branch,
                commit_type=commit_type,
                files=files,
                depends_on=depends_on,
                context_ref=context_ref,
                shared_files=shared_files,
                shared_file_owner_task_id=shared_file_owner_task_id,
                commit_cadence_minutes=commit_cadence_minutes,
                files_from_git=files_from_git,
                priority=priority,
            )
        )

    @task_app.command('update')
    def _task_update(  # noqa: PLR0913
        ctx: TyperContext,
        task_id: str,
        title: str = typer_module.Option('', '--title'),
        scope: Optional[str] = typer_module.Option(None, '--scope'),
        goal: Optional[str] = typer_module.Option(None, '--goal'),
        acceptance: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--acceptance',
            help='Acceptance criteria (repeatable).',
        ),
        risk_budget: Optional[str] = typer_module.Option(
            None, '--risk-budget', callback=risk_budget_option
        ),
        responsible_agent_id: Optional[str] = typer_module.Option(
            None,
            '--responsible-agent-id',
            '--owner',
            help='Responsible agent id. Deprecated compatibility alias: --owner.',
        ),
        task_branch: Optional[str] = typer_module.Option(None, '--task-branch'),
        commit_type: Optional[str] = typer_module.Option(None, '--type'),
        files: str = typer_module.Option('', '--files'),
        depends_on: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--depends-on',
            help='Updated dependency task ids (repeatable).',
        ),
        context_ref: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--context-ref',
            help='Updated shared context refs (repeatable).',
        ),
        shared_files: Optional[str] = typer_module.Option(None, '--shared-files'),
        shared_file_owner_task_id: Optional[str] = typer_module.Option(
            None, '--shared-file-owner-task-id'
        ),
        commit_cadence_minutes: Optional[int] = typer_module.Option(
            None,
            '--commit-cadence-minutes',
            callback=commit_cadence_minutes_option,
        ),
        files_from_git: bool = typer_module.Option(False, '--files-from-git'),
        priority: Optional[int] = typer_module.Option(None, '--priority', callback=priority_option),
    ) -> int:
        return run_task_update(
            ctx_args(
                ctx,
                task_id=task_id,
                title=title,
                scope=scope,
                goal=goal,
                acceptance=acceptance,
                risk_budget=risk_budget,
                responsible_agent_id=responsible_agent_id,
                task_branch=task_branch,
                commit_type=commit_type,
                files=files,
                depends_on=depends_on,
                context_ref=context_ref,
                shared_files=shared_files,
                shared_file_owner_task_id=shared_file_owner_task_id,
                commit_cadence_minutes=commit_cadence_minutes,
                files_from_git=files_from_git,
                priority=priority,
            )
        )

    @task_app.command('handoff')
    def _handoff(
        ctx: TyperContext,
        task_id: str,
        last_step: str = typer_module.Option(..., '--last-step'),
        next_action: str = typer_module.Option(..., '--next-action'),
        blocker: Optional[List[str]] = typer_module.Option(None, '--blocker'),  # noqa: B008
        evidence_ref: Optional[List[str]] = typer_module.Option(None, '--evidence-ref'),  # noqa: B008
        spec_ref: Optional[List[str]] = typer_module.Option(None, '--spec-ref'),  # noqa: B008
        rollback_hint: str = typer_module.Option('', '--rollback-hint'),
        force: bool = typer_module.Option(False, '--force'),
        quiet: bool = typer_module.Option(False, '--quiet'),
    ) -> int:
        return run_task_handoff(
            ctx_args(
                ctx,
                task_id=task_id,
                last_step=last_step,
                next_action=next_action,
                blocker=blocker,
                evidence_ref=evidence_ref,
                spec_ref=spec_ref,
                rollback_hint=rollback_hint,
                force=force,
                quiet=quiet,
            )
        )

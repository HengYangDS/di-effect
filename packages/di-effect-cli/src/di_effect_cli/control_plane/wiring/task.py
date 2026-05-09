"""Task CLI subcommand registration.

Responsibility: Register task-subcommand CLI wiring for the agent control plane.
Usage: Call register_task_commands() with the task Typer app.
Boundary: CLI wiring only; delegates execution to command modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

from di_effect_cli.control_plane.commands.tasking.handoffs import run_task_handoff
from di_effect_cli.control_plane.commands.tasking.tasks import run_task_add
from di_effect_cli.control_plane.commands.tasking.tasks import run_task_update
from di_effect_cli.control_plane.core.validation import commit_cadence_minutes_option
from di_effect_cli.control_plane.core.validation import priority_option
from di_effect_cli.control_plane.core.validation import risk_budget_option
from di_effect_cli.control_plane.core.validation import status_option
from di_effect_cli.control_plane.wiring.context import ctx_args
from di_effect_tooling.cli.runtime_support.contracts.surface import quiet_option
from di_effect_tooling.cli.runtime_support.typing.typer import TyperApp
from di_effect_tooling.cli.runtime_support.typing.typer import TyperContext
from di_effect_tooling.cli.runtime_support.typing.typer import TyperModule

# ============================================================================
# Public API
# ============================================================================


def register_task_commands(task_app: TyperApp, typer_module: TyperModule) -> None:
    """Register task subcommands on the task Typer app."""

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
        responsible_agent_id: Optional[str] = typer_module.Option(
            None,
            '--responsible-agent-id',
            help='Responsible agent id.',
        ),
        task_branch: str = typer_module.Option('', '--task-branch'),
        commit_type: str = typer_module.Option('', '--type'),
        files: str = typer_module.Option('', '--files'),
        depends_on: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--depends-on',
            help='Task ids that must be done before this task can be leased (repeatable).',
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
        recommended_lane: Optional[str] = typer_module.Option(None, '--recommended-lane'),
        kernel_compaction_frontload: Optional[bool] = typer_module.Option(
            None,
            '--kernel-frontload/--no-kernel-frontload',
        ),
        compaction_required: Optional[bool] = typer_module.Option(
            None,
            '--compaction-required/--no-compaction-required',
        ),
        transition_reuse_decisions: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--reuse-decision',
            help='Kernel reuse or extraction decisions (repeatable).',
        ),
        subject_ids: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--subject-id',
            help='Governed subject ids for compaction routing (repeatable).',
        ),
        transition_ids: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--transition-id',
            help='Explicit transition contract ids (repeatable).',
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
                responsible_agent_id=str(responsible_agent_id or '').strip(),
                task_branch=task_branch,
                commit_type=commit_type,
                files=files,
                depends_on=depends_on,
                context_ref=context_ref,
                shared_files=shared_files,
                shared_file_owner_task_id=shared_file_owner_task_id,
                commit_cadence_minutes=commit_cadence_minutes,
                recommended_lane=recommended_lane,
                kernel_compaction_frontload=kernel_compaction_frontload,
                compaction_required=compaction_required,
                transition_reuse_decisions=transition_reuse_decisions,
                subject_ids=subject_ids,
                transition_ids=transition_ids,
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
            help='Responsible agent id.',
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
        recommended_lane: Optional[str] = typer_module.Option(None, '--recommended-lane'),
        kernel_compaction_frontload: Optional[bool] = typer_module.Option(
            None,
            '--kernel-frontload/--no-kernel-frontload',
        ),
        compaction_required: Optional[bool] = typer_module.Option(
            None,
            '--compaction-required/--no-compaction-required',
        ),
        transition_reuse_decisions: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--reuse-decision',
            help='Kernel reuse or extraction decisions (repeatable).',
        ),
        subject_ids: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--subject-id',
            help='Governed subject ids for compaction routing (repeatable).',
        ),
        transition_ids: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--transition-id',
            help='Explicit transition contract ids (repeatable).',
        ),
        files_from_git: bool = typer_module.Option(False, '--files-from-git'),
        priority: Optional[int] = typer_module.Option(None, '--priority', callback=priority_option),
    ) -> int:
        responsible_agent_id_provided = responsible_agent_id is not None
        resolved_responsible_agent_id = (
            str(responsible_agent_id or '').strip() if responsible_agent_id_provided else None
        )
        return run_task_update(
            ctx_args(
                ctx,
                task_id=task_id,
                title=title,
                scope=scope,
                goal=goal,
                acceptance=acceptance,
                risk_budget=risk_budget,
                responsible_agent_id=resolved_responsible_agent_id,
                task_branch=task_branch,
                commit_type=commit_type,
                files=files,
                depends_on=depends_on,
                context_ref=context_ref,
                shared_files=shared_files,
                shared_file_owner_task_id=shared_file_owner_task_id,
                commit_cadence_minutes=commit_cadence_minutes,
                recommended_lane=recommended_lane,
                kernel_compaction_frontload=kernel_compaction_frontload,
                compaction_required=compaction_required,
                transition_reuse_decisions=transition_reuse_decisions,
                subject_ids=subject_ids,
                transition_ids=transition_ids,
                files_from_git=files_from_git,
                priority=priority,
            )
        )

    @task_app.command('handoff')
    def _handoff(  # noqa: PLR0913
        ctx: TyperContext,
        task_id: str,
        last_step: str = typer_module.Option(..., '--last-step'),
        next_action: str = typer_module.Option(..., '--next-action'),
        blocker: Optional[List[str]] = typer_module.Option(None, '--blocker'),  # noqa: B008
        evidence_ref: Optional[List[str]] = typer_module.Option(None, '--evidence-ref'),  # noqa: B008
        spec_ref: Optional[List[str]] = typer_module.Option(None, '--spec-ref'),  # noqa: B008
        owner_surface: str = typer_module.Option(
            '',
            '--owner-surface',
            help='Canonical owner surface for this slice.',
        ),
        proof_closure: str = typer_module.Option(
            '',
            '--proof-closure',
            help='Canonical proof closure for this slice.',
        ),
        integration_destination: str = typer_module.Option(
            '',
            '--integration-destination',
            help='Landing destination; defaults to the primary integration branch.',
        ),
        file_manifest: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--file-manifest',
            help='Slice file-manifest entries (repeatable).',
        ),
        projection_policy: str = typer_module.Option(
            '',
            '--projection-policy',
            help='Projection policy; defaults to source-before-projection.',
        ),
        rollback_boundary: str = typer_module.Option(
            '',
            '--rollback-boundary',
            help='Exact rollback boundary token for this handoff.',
        ),
        recovery_command: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--recovery-command',
            help='Recovery commands to resume the slice (repeatable).',
        ),
        proof_command: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--proof-command',
            help='Proof commands that close the current slice (repeatable).',
        ),
        closeout_command: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--closeout-command',
            help='Closeout commands for final integration/archive (repeatable).',
        ),
        rollback_hint: str = typer_module.Option('', '--rollback-hint'),
        force: bool = typer_module.Option(False, '--force'),
        quiet: bool = quiet_option(typer_module=typer_module, help_text=None),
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
                owner_surface=owner_surface,
                proof_closure=proof_closure,
                integration_destination=integration_destination,
                file_manifest=file_manifest,
                projection_policy=projection_policy,
                rollback_boundary=rollback_boundary,
                recovery_command=recovery_command,
                proof_command=proof_command,
                closeout_command=closeout_command,
                rollback_hint=rollback_hint,
                force=force,
                quiet=quiet,
            )
        )

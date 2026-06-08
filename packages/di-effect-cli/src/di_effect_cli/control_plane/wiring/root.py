"""Root agent CLI command registration.

Responsibility: Register non-task agent CLI commands on the root Typer app.
Usage: Call register_root_commands() from the agent CLI builder.
Boundary: CLI wiring only; delegates execution to command modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.control_plane.commands.lease.leases import run_lease_acquire
from di_effect_cli.control_plane.commands.lease.leases import run_lease_release
from di_effect_cli.control_plane.commands.lease.leases import run_note
from di_effect_cli.control_plane.commands.lease.leases import run_touch
from di_effect_cli.control_plane.commands.operations.compact import run_compact
from di_effect_cli.control_plane.commands.operations.control_loops import run_pulse
from di_effect_cli.control_plane.commands.operations.coordination.command import run_coord_ack
from di_effect_cli.control_plane.commands.operations.coordination.command import run_coord_claim
from di_effect_cli.control_plane.commands.operations.diagnostics.command import run_doctor
from di_effect_cli.control_plane.commands.operations.diagnostics.command import run_focus
from di_effect_cli.control_plane.commands.operations.observation.command import run_observe
from di_effect_cli.control_plane.commands.operations.sync_state import run_sync_state
from di_effect_cli.control_plane.commands.tasking.status import run_status
from di_effect_cli.control_plane.commands.tasking.tasks import run_files
from di_effect_cli.control_plane.commands.tasking.tasks import run_init
from di_effect_cli.control_plane.commands.tasking.tasks import run_move
from di_effect_cli.control_plane.commands.tasking.tasks import run_sync
from di_effect_cli.control_plane.core.constants import DEFAULT_LEASE_TTL_MIN
from di_effect_cli.control_plane.core.validation import force_note_option
from di_effect_cli.control_plane.core.validation import note_kind_option
from di_effect_cli.control_plane.core.validation import status_option
from di_effect_cli.control_plane.wiring.context import ctx_args
from di_effect_tooling.cli.runtime.contracts.options import false_option_from
from di_effect_tooling.cli.runtime.contracts.options import true_option_from
from di_effect_tooling.cli.runtime.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime.contracts.surface import json_lines_option
from di_effect_tooling.cli.runtime.contracts.surface import json_option
from di_effect_tooling.cli.runtime.contracts.surface import quiet_option
from di_effect_tooling.cli.runtime.typing.typer import TyperApp
from di_effect_tooling.cli.runtime.typing.typer import TyperContext
from di_effect_tooling.cli.runtime.typing.typer import TyperModule

# ============================================================================
# Public API
# ============================================================================


def register_root_commands(app: TyperApp, typer_module: TyperModule) -> None:  # noqa: C901
    """Register root-level agent CLI commands."""

    @app.command('init')
    def _init(ctx: TyperContext) -> int:
        return run_init(ctx_args(ctx))

    @app.command('move')
    def _move(
        ctx: TyperContext,
        task_id: str,
        status: str = typer_module.Argument(..., callback=status_option),
        reason: str = typer_module.Option('', '--reason'),
    ) -> int:
        return run_move(ctx_args(ctx, task_id=task_id, status=status, reason=reason))

    @app.command('lease-acquire')
    def _lease_acquire(
        ctx: TyperContext,
        task_id: str,
        ttl_minutes: int = typer_module.Option(DEFAULT_LEASE_TTL_MIN, '--ttl-min'),
        *,
        force: bool = false_option_from(typer_module, '--force'),
        force_note: str = typer_module.Option(
            '',
            '--force-note',
            callback=force_note_option,
            help='Operator note required when --force opens or takes over a lease.',
        ),
        sync_files: bool = false_option_from(typer_module, '--sync-files'),
    ) -> int:
        return run_lease_acquire(
            ctx_args(
                ctx,
                task_id=task_id,
                ttl_minutes=ttl_minutes,
                force=force,
                force_note=force_note,
                sync_files=sync_files,
            )
        )

    @app.command('lease-release')
    def _lease_release(
        ctx: TyperContext,
        task_id: str,
        status: str = typer_module.Option('next', '--status', callback=status_option),
    ) -> int:
        return run_lease_release(ctx_args(ctx, task_id=task_id, status=status))

    @app.command('note')
    def _note(
        ctx: TyperContext,
        message: str,
        task_id: str = typer_module.Option('', '--task'),
        kind: str = typer_module.Option('note', '--kind', callback=note_kind_option),
        related_task: list[str] | None = typer_module.Option(  # noqa: B008
            None,
            '--related-task',
            help='Related task ids for coordination context (repeatable).',
        ),
        ref: list[str] | None = typer_module.Option(  # noqa: B008
            None,
            '--ref',
            help='Repo-relative context refs or evidence paths (repeatable).',
        ),
    ) -> int:
        return run_note(
            ctx_args(
                ctx,
                message=message,
                task_id=task_id,
                kind=kind,
                related_task=related_task,
                ref=ref,
            )
        )

    @app.command('touch')
    def _touch(ctx: TyperContext, task_id: str) -> int:
        return run_touch(ctx_args(ctx, task_id=task_id))

    @app.command('files')
    def _files(
        ctx: TyperContext,
        task_id: str = typer_module.Option('', '--task'),
        *,
        all_tasks: bool = false_option_from(typer_module, '--all'),
        files: str = typer_module.Option('', '--files'),
        from_git: bool = true_option_from(typer_module, '--from-git/--no-from-git'),
        force: bool = false_option_from(typer_module, '--force'),
        quiet: bool = quiet_option(typer_module=typer_module, help_text=None),
    ) -> int:
        return run_files(
            ctx_args(
                ctx,
                task_id=task_id,
                all=all_tasks,
                files=files,
                from_git=from_git,
                force=force,
                quiet=quiet,
            )
        )

    @app.command('doctor')
    def _doctor(
        ctx: TyperContext,
        *,
        json_output: bool = json_option(typer_module=typer_module, help_text=None),
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
    ) -> int:
        return run_doctor(ctx_args(ctx, json=json_output, json_lines=json_lines))

    @app.command('focus')
    def _focus(  # noqa: PLR0913
        ctx: TyperContext,
        *,
        include_stale: bool = false_option_from(typer_module, '--include-stale'),
        allow_overlap: bool = false_option_from(typer_module, '--allow-overlap'),
        json_output: bool = json_option(typer_module=typer_module, help_text=None),
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
        explain: bool = false_option_from(typer_module, '--explain'),
        score_config: str = typer_module.Option('', '--score-config'),
        lease_task: bool = false_option_from(typer_module, '--lease'),
        force: bool = false_option_from(typer_module, '--force'),
        force_note: str = typer_module.Option(
            '',
            '--force-note',
            callback=force_note_option,
            help='Operator note required when --lease and --force acquire a break-glass lease.',
        ),
        ttl_minutes: int = typer_module.Option(DEFAULT_LEASE_TTL_MIN, '--ttl-min'),
    ) -> int:
        return run_focus(
            ctx_args(
                ctx,
                include_stale=include_stale,
                avoid_overlap=not allow_overlap,
                json=json_output,
                json_lines=json_lines,
                explain=explain,
                score_config=score_config,
                lease=lease_task,
                force=force,
                force_note=force_note,
                ttl_minutes=ttl_minutes,
            )
        )

    @app.command('pulse')
    def _pulse(
        ctx: TyperContext,
        *,
        silent: bool = false_option_from(typer_module, '--silent'),
        phase: str = typer_module.Option(
            '',
            '--phase',
            help='Explicit live progress phase to publish on the current heartbeat.',
        ),
        summary: str = typer_module.Option(
            '',
            '--summary',
            help='Explicit live progress summary to publish on the current heartbeat.',
        ),
        next_step: str = typer_module.Option(
            '',
            '--next-step',
            help='Explicit next-step summary to publish on the current heartbeat.',
        ),
        blocker: list[str] | None = typer_module.Option(  # noqa: B008
            None,
            '--blocker',
            help='Explicit progress blocker; repeat to supply multiple values.',
        ),
        owned_path: list[str] | None = typer_module.Option(  # noqa: B008
            None,
            '--owned-path',
            help='Explicit owned path scope; repeat to supply multiple values.',
        ),
        evidence_ref: list[str] | None = typer_module.Option(  # noqa: B008
            None,
            '--evidence-ref',
            help='Explicit evidence ref; repeat to supply multiple values.',
        ),
    ) -> int:
        return run_pulse(
            ctx_args(
                ctx,
                silent=silent,
                progress_phase=phase,
                progress_summary=summary,
                progress_next_step=next_step,
                progress_blockers=blocker,
                progress_owned_paths=owned_path,
                progress_evidence_refs=evidence_ref,
            )
        )

    @app.command('sync')
    def _sync(ctx: TyperContext) -> int:
        return run_sync(ctx_args(ctx))

    @app.command('compact')
    def _compact(
        ctx: TyperContext,
        *,
        dry_run: bool = dry_run_option(typer_module=typer_module, help_text=None),
        json_output: bool = json_option(typer_module=typer_module, help_text=None),
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
    ) -> int:
        return run_compact(
            ctx_args(
                ctx,
                dry_run=dry_run,
                json=json_output,
                json_lines=json_lines,
            )
        )

    @app.command('coord-ack')
    def _coord_ack(
        ctx: TyperContext,
        task_id: str = typer_module.Option('', '--task'),
        peer_agent_id: str = typer_module.Option('', '--peer'),
        kind: str = typer_module.Option('', '--kind'),
        *,
        all_actions: bool = false_option_from(typer_module, '--all'),
        note: str = typer_module.Option('', '--note'),
    ) -> int:
        return run_coord_ack(
            ctx_args(
                ctx,
                task_id=task_id,
                peer_agent_id=peer_agent_id,
                kind=kind,
                all=all_actions,
                note=note,
            )
        )

    @app.command('coord-claim')
    def _coord_claim(
        ctx: TyperContext,
        task_id: str = typer_module.Option('', '--task'),
        peer_agent_id: str = typer_module.Option('', '--peer'),
        kind: str = typer_module.Option('', '--kind'),
        *,
        all_actions: bool = false_option_from(typer_module, '--all'),
        note: str = typer_module.Option('', '--note'),
        force: bool = false_option_from(
            typer_module,
            '--force',
            help='Override an active peer claim for the selected coordination debt.',
        ),
    ) -> int:
        return run_coord_claim(
            ctx_args(
                ctx,
                task_id=task_id,
                peer_agent_id=peer_agent_id,
                kind=kind,
                all=all_actions,
                note=note,
                force=force,
            )
        )

    @app.command('status')
    def _status(
        ctx: TyperContext,
        *,
        json_output: bool = json_option(typer_module=typer_module, help_text=None),
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
    ) -> int:
        return run_status(ctx_args(ctx, json=json_output, json_lines=json_lines))

    @app.command('sync-state')
    def _sync_state(
        ctx: TyperContext,
        since_token: str = typer_module.Option(
            '',
            '--since-token',
            help='Previous sync-state token held by the caller; omit for an initial snapshot.',
        ),
        *,
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
    ) -> int:
        return run_sync_state(ctx_args(ctx, since_token=since_token, json_lines=json_lines))

    @app.command('observe')
    def _observe(
        ctx: TyperContext,
        task_ids: list[str] | None = typer_module.Option(  # noqa: B008
            None,
            '--task',
            help='Additional task ids to acknowledge as observed coordination context.',
        ),
        refs: list[str] | None = typer_module.Option(  # noqa: B008
            None,
            '--ref',
            help='Additional repo-relative refs to acknowledge as observed context.',
        ),
        *,
        json_output: bool = json_option(typer_module=typer_module, help_text=None),
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
    ) -> int:
        return run_observe(
            ctx_args(
                ctx,
                task=task_ids,
                ref=refs,
                json=json_output,
                json_lines=json_lines,
            )
        )

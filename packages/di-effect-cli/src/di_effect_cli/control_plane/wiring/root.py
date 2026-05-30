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
from di_effect_cli.control_plane.commands.operations.authority_sync import run_project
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
from di_effect_tooling.cli.runtime_support.contracts.env_file import env_file_option
from di_effect_tooling.cli.runtime_support.contracts.env_file import no_env_file_option
from di_effect_tooling.cli.runtime_support.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime_support.contracts.surface import json_lines_option
from di_effect_tooling.cli.runtime_support.contracts.surface import json_option
from di_effect_tooling.cli.runtime_support.contracts.surface import quiet_option
from di_effect_tooling.cli.runtime_support.typing.typer import TyperApp
from di_effect_tooling.cli.runtime_support.typing.typer import TyperContext
from di_effect_tooling.cli.runtime_support.typing.typer import TyperModule
from di_effect_tooling.work_tracking.runtime.env import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP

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
        force: bool = typer_module.Option(False, '--force'),
        force_note: str = typer_module.Option(
            '',
            '--force-note',
            callback=force_note_option,
            help='Operator note required when --force opens or takes over a lease.',
        ),
        sync_files: bool = typer_module.Option(False, '--sync-files'),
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
        all_tasks: bool = typer_module.Option(False, '--all'),
        files: str = typer_module.Option('', '--files'),
        from_git: bool = typer_module.Option(True, '--from-git/--no-from-git'),
        force: bool = typer_module.Option(False, '--force'),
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
        json_output: bool = json_option(typer_module=typer_module, help_text=None),
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
    ) -> int:
        return run_doctor(ctx_args(ctx, json=json_output, json_lines=json_lines))

    @app.command('focus')
    def _focus(  # noqa: PLR0913
        ctx: TyperContext,
        include_stale: bool = typer_module.Option(False, '--include-stale'),
        allow_overlap: bool = typer_module.Option(False, '--allow-overlap'),
        json_output: bool = json_option(typer_module=typer_module, help_text=None),
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
        explain: bool = typer_module.Option(False, '--explain'),
        score_config: str = typer_module.Option('', '--score-config'),
        lease_task: bool = typer_module.Option(False, '--lease'),
        force: bool = typer_module.Option(False, '--force'),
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
        silent: bool = typer_module.Option(False, '--silent'),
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
        all_actions: bool = typer_module.Option(False, '--all'),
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
        all_actions: bool = typer_module.Option(False, '--all'),
        note: str = typer_module.Option('', '--note'),
        force: bool = typer_module.Option(
            False,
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

    @app.command('project')
    def _project(
        ctx: TyperContext,
        apply: bool = typer_module.Option(
            False,
            '--apply',
            help='Apply provider mutations. Without this flag, output a dry-run projection plan only.',
        ),
        prune_stale: bool = typer_module.Option(
            False,
            '--prune-stale/--no-prune-stale',
            help='Transition authority-only tasks to done status.',
        ),
        env_file: str = env_file_option(
            default='',
            help_text='Dotenv file path used to overlay authority provider env values.',
            typer_module=typer_module,
        ),
        no_env_file: bool = no_env_file_option(
            help_text='Skip dotenv overlay and use process env only.',
            typer_module=typer_module,
        ),
        report_json: str = typer_module.Option(
            '',
            '--report-json',
            help='Optional repo-relative JSON report path override.',
        ),
        use_mcp_auth_token_fallback: bool = typer_module.Option(
            True,
            '--use-mcp-auth-token-fallback/--no-mcp-auth-token-fallback',
            help=WORK_TRACKING_MCP_FALLBACK_OPTION_HELP,
        ),
        responsible_agent_id: str | None = typer_module.Option(
            None,
            '--responsible-agent-id',
            help='Responsible agent id recorded for provider-created or updated tasks.',
        ),
        json_output: bool = json_option(typer_module=typer_module, help_text=None),
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
    ) -> int:
        return run_project(
            ctx_args(
                ctx,
                apply=apply,
                prune_stale=prune_stale,
                env_file=env_file,
                no_env_file=no_env_file,
                report_json=report_json,
                use_mcp_auth_token_fallback=use_mcp_auth_token_fallback,
                responsible_agent_id=str(responsible_agent_id or '').strip(),
                json=json_output,
                json_lines=json_lines,
            )
        )

    @app.command('status')
    def _status(
        ctx: TyperContext,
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

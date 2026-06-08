"""Commit and runtime CLI command registration.

Responsibility: Register commit and runtime loop CLI commands.
Usage: Call register_commit_commands() from the agent CLI builder.
Boundary: CLI wiring only; delegates execution to command modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_cli.control_plane.commands.commit.command import run_commit
from di_effect_cli.control_plane.commands.operations.control_loops import run_autopilot
from di_effect_cli.control_plane.commands.operations.control_loops import run_watch
from di_effect_cli.control_plane.core.constants import DEFAULT_LEASE_TTL_MIN
from di_effect_cli.control_plane.core.validation import branch_strategy_option
from di_effect_cli.control_plane.core.validation import force_note_option
from di_effect_cli.control_plane.core.validation import release_status_option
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


def register_commit_commands(app: TyperApp, typer_module: TyperModule) -> None:
    """Register commit and runtime-loop commands on the root app."""

    @app.command('commit')
    def _commit(  # noqa: PLR0913
        ctx: TyperContext,
        task_id: str = typer_module.Option('', '--task'),
        message: str = typer_module.Option('', '--message'),
        message_template: str = typer_module.Option('', '--message-template'),
        git_config: str = typer_module.Option('', '--git-config'),
        branch_strategy: str = typer_module.Option(
            '', '--branch-strategy', callback=branch_strategy_option
        ),
        branch_prefix: str = typer_module.Option('', '--branch-prefix'),
        *,
        push: bool | None = typer_module.Option(None, '--push/--no-push'),
        remote: str = typer_module.Option('', '--remote'),
        dry_run: bool = dry_run_option(typer_module=typer_module, help_text=None),
        plan: bool = false_option_from(typer_module, '--plan'),
        json_output: bool = json_option(typer_module=typer_module, help_text=None),
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
        error_only: bool = false_option_from(typer_module, '--error-only'),
        json_tag: str = typer_module.Option('', '--json-tag'),
        quiet: bool = quiet_option(typer_module=typer_module, help_text=None),
        require_enabled: bool = false_option_from(typer_module, '--require-enabled'),
    ) -> int:
        return run_commit(
            ctx_args(
                ctx,
                task_id=task_id,
                message=message,
                message_template=message_template,
                git_config=git_config,
                branch_strategy=branch_strategy,
                branch_prefix=branch_prefix,
                push=push,
                remote=remote,
                dry_run=dry_run,
                plan=plan,
                json=json_output,
                json_lines=json_lines,
                error_only=error_only,
                json_tag=json_tag,
                quiet=quiet,
                require_enabled=require_enabled,
            )
        )

    @app.command('watch')
    def _watch(  # noqa: PLR0913
        ctx: TyperContext,
        interval: int = typer_module.Option(300, '--interval'),
        max_cycles: int = typer_module.Option(0, '--max-cycles'),
        *,
        pulse: bool = false_option_from(typer_module, '--pulse'),
        doctor: bool = false_option_from(typer_module, '--doctor'),
        focus: bool = false_option_from(typer_module, '--focus'),
        focus_lease: bool = false_option_from(typer_module, '--focus-lease'),
        include_stale: bool = false_option_from(typer_module, '--include-stale'),
        allow_overlap: bool = false_option_from(typer_module, '--allow-overlap'),
        score_config: str = typer_module.Option('', '--score-config'),
        force: bool = false_option_from(typer_module, '--force'),
        force_note: str = typer_module.Option(
            '',
            '--force-note',
            callback=force_note_option,
            help='Operator note required when --focus-lease and --force acquire a break-glass lease.',
        ),
        ttl_minutes: int = typer_module.Option(DEFAULT_LEASE_TTL_MIN, '--ttl-min'),
        board: bool = false_option_from(typer_module, '--board'),
        quiet: bool = quiet_option(typer_module=typer_module, help_text=None),
        daemon: bool = false_option_from(typer_module, '--daemon'),
    ) -> int:
        return run_watch(
            ctx_args(
                ctx,
                interval=interval,
                max_cycles=max_cycles,
                pulse=pulse,
                doctor=doctor,
                focus=focus,
                focus_lease=focus_lease,
                include_stale=include_stale,
                avoid_overlap=not allow_overlap,
                score_config=score_config,
                force=force,
                force_note=force_note,
                ttl_minutes=ttl_minutes,
                board=board,
                quiet=quiet,
                daemon=daemon,
            )
        )

    @app.command('autopilot')
    def _autopilot(  # noqa: PLR0913
        ctx: TyperContext,
        interval: int = typer_module.Option(300, '--interval'),
        max_cycles: int = typer_module.Option(0, '--max-cycles'),
        *,
        include_stale: bool = false_option_from(typer_module, '--include-stale'),
        allow_overlap: bool = false_option_from(typer_module, '--allow-overlap'),
        score_config: str = typer_module.Option('', '--score-config'),
        force: bool = false_option_from(typer_module, '--force'),
        force_note: str = typer_module.Option(
            '',
            '--force-note',
            callback=force_note_option,
            help='Operator note required when --force allows break-glass lease acquisition.',
        ),
        ttl_minutes: int = typer_module.Option(DEFAULT_LEASE_TTL_MIN, '--ttl-min'),
        max_leases: int = typer_module.Option(1, '--max-leases'),
        sync_files: bool = true_option_from(typer_module, '--sync-files/--no-sync-files'),
        quiet: bool = quiet_option(
            default=True, flags='--quiet/--verbose', typer_module=typer_module, help_text=None
        ),
        auto_release_idle: bool = false_option_from(typer_module, '--auto-release-idle'),
        release_after_min: int = typer_module.Option(240, '--release-after-min'),
        release_status: str = typer_module.Option(
            'keep', '--release-status', callback=release_status_option
        ),
        auto_commit: bool | None = typer_module.Option(None, '--auto-commit/--no-auto-commit'),
        auto_push: bool | None = typer_module.Option(None, '--auto-push/--no-auto-push'),
        auto_commit_plan: bool | None = typer_module.Option(
            None, '--auto-commit-plan/--no-auto-commit-plan'
        ),
        json_lines: bool = json_lines_option(typer_module=typer_module, help_text=None),
        json_tag: str = typer_module.Option('', '--json-tag'),
        git_config: str = typer_module.Option('', '--git-config'),
    ) -> int:
        return run_autopilot(
            ctx_args(
                ctx,
                interval=interval,
                max_cycles=max_cycles,
                include_stale=include_stale,
                avoid_overlap=not allow_overlap,
                score_config=score_config,
                force=force,
                force_note=force_note,
                ttl_minutes=ttl_minutes,
                max_leases=max_leases,
                sync_files=sync_files,
                quiet=quiet,
                auto_release_idle=auto_release_idle,
                release_after_min=release_after_min,
                release_status=release_status,
                auto_commit=auto_commit,
                auto_push=auto_push,
                auto_commit_plan=auto_commit_plan,
                json_lines=json_lines,
                json_tag=json_tag,
                git_config=git_config,
            )
        )

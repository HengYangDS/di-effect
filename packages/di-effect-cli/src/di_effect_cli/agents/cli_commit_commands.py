"""Commit and runtime CLI command registration.

Responsibility: Register commit and runtime loop CLI commands.
Usage: Call register_commit_commands() from the agent CLI builder.
Boundary: CLI wiring only; delegates execution to command modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Any
from typing import Optional

from di_effect_cli.agents.cli_context import ctx_args
from di_effect_cli.agents.commands.commit.command import run_commit
from di_effect_cli.agents.commands.runtime import run_autopilot
from di_effect_cli.agents.commands.runtime import run_watch
from di_effect_cli.agents.commands.validators import branch_strategy_option
from di_effect_cli.agents.commands.validators import release_status_option
from di_effect_cli.agents.core.constants import DEFAULT_CLAIM_TTL_MIN
from di_effect_tooling.cli.runtime import typer

if TYPE_CHECKING:
    from typing import Any as TyperContext
else:
    TyperContext = typer.Context

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_commit_commands',
]

# ============================================================================
# Public API
# ============================================================================


def register_commit_commands(app: Any, typer_module: Any) -> None:
    """Register commit and runtime-loop commands on the root app.

    Args:
        app (Any): Root Typer application.
        typer_module (Any): Typer module or compatible runtime.
    """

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
        push: Optional[bool] = typer_module.Option(None, '--push/--no-push'),
        remote: str = typer_module.Option('', '--remote'),
        dry_run: bool = typer_module.Option(False, '--dry-run'),
        plan: bool = typer_module.Option(False, '--plan'),
        json_output: bool = typer_module.Option(False, '--json'),
        json_lines: bool = typer_module.Option(False, '--json-lines'),
        error_only: bool = typer_module.Option(False, '--error-only'),
        json_tag: str = typer_module.Option('', '--json-tag'),
        quiet: bool = typer_module.Option(False, '--quiet'),
        require_enabled: bool = typer_module.Option(False, '--require-enabled'),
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
        pulse: bool = typer_module.Option(False, '--pulse'),
        doctor: bool = typer_module.Option(False, '--doctor'),
        focus: bool = typer_module.Option(False, '--focus'),
        focus_claim: bool = typer_module.Option(False, '--focus-claim'),
        include_stale: bool = typer_module.Option(False, '--include-stale'),
        allow_overlap: bool = typer_module.Option(False, '--allow-overlap'),
        score_config: str = typer_module.Option('', '--score-config'),
        force: bool = typer_module.Option(False, '--force'),
        ttl_minutes: int = typer_module.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
        board: bool = typer_module.Option(False, '--board'),
        quiet: bool = typer_module.Option(False, '--quiet'),
        daemon: bool = typer_module.Option(False, '--daemon'),
    ) -> int:
        return run_watch(
            ctx_args(
                ctx,
                interval=interval,
                max_cycles=max_cycles,
                pulse=pulse,
                doctor=doctor,
                focus=focus,
                focus_claim=focus_claim,
                include_stale=include_stale,
                avoid_overlap=not allow_overlap,
                score_config=score_config,
                force=force,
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
        include_stale: bool = typer_module.Option(False, '--include-stale'),
        allow_overlap: bool = typer_module.Option(False, '--allow-overlap'),
        score_config: str = typer_module.Option('', '--score-config'),
        force: bool = typer_module.Option(False, '--force'),
        ttl_minutes: int = typer_module.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
        max_claims: int = typer_module.Option(1, '--max-claims'),
        sync_files: bool = typer_module.Option(True, '--sync-files/--no-sync-files'),
        quiet: bool = typer_module.Option(True, '--quiet/--verbose'),
        auto_release_idle: bool = typer_module.Option(False, '--auto-release-idle'),
        release_after_min: int = typer_module.Option(240, '--release-after-min'),
        release_status: str = typer_module.Option(
            'keep', '--release-status', callback=release_status_option
        ),
        auto_commit: Optional[bool] = typer_module.Option(None, '--auto-commit/--no-auto-commit'),
        auto_push: Optional[bool] = typer_module.Option(None, '--auto-push/--no-auto-push'),
        auto_commit_plan: Optional[bool] = typer_module.Option(
            None, '--auto-commit-plan/--no-auto-commit-plan'
        ),
        json_lines: bool = typer_module.Option(False, '--json-lines'),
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
                ttl_minutes=ttl_minutes,
                max_claims=max_claims,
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

"""Root agent CLI command registration.

Responsibility: Register non-task agent CLI commands on the root Typer app.
Usage: Call register_root_commands() from the agent CLI builder.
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
from di_effect_cli.agents.commands.claims import run_claim
from di_effect_cli.agents.commands.claims import run_note
from di_effect_cli.agents.commands.claims import run_release
from di_effect_cli.agents.commands.claims import run_touch
from di_effect_cli.agents.commands.diagnostics import run_doctor
from di_effect_cli.agents.commands.diagnostics import run_focus
from di_effect_cli.agents.commands.projection import WORK_TRACKING_MCP_FALLBACK_OPTION_HELP
from di_effect_cli.agents.commands.projection import run_project
from di_effect_cli.agents.commands.runtime import run_pulse
from di_effect_cli.agents.commands.task_status import run_status
from di_effect_cli.agents.commands.tasks import run_files
from di_effect_cli.agents.commands.tasks import run_init
from di_effect_cli.agents.commands.tasks import run_move
from di_effect_cli.agents.commands.tasks import run_sync
from di_effect_cli.agents.commands.validators import note_kind_option
from di_effect_cli.agents.commands.validators import status_option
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
    'register_root_commands',
]

# ============================================================================
# Public API
# ============================================================================


def register_root_commands(app: Any, typer_module: Any) -> None:  # noqa: C901
    """Register root-level agent CLI commands.

    Args:
        app (Any): Root Typer application.
        typer_module (Any): Typer module or compatible runtime.
    """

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

    @app.command('claim')
    def _claim(
        ctx: TyperContext,
        task_id: str,
        ttl_minutes: int = typer_module.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
        force: bool = typer_module.Option(False, '--force'),
        sync_files: bool = typer_module.Option(False, '--sync-files'),
    ) -> int:
        return run_claim(
            ctx_args(
                ctx,
                task_id=task_id,
                ttl_minutes=ttl_minutes,
                force=force,
                sync_files=sync_files,
            )
        )

    @app.command('release')
    def _release(
        ctx: TyperContext,
        task_id: str,
        status: str = typer_module.Option('next', '--status', callback=status_option),
    ) -> int:
        return run_release(ctx_args(ctx, task_id=task_id, status=status))

    @app.command('note')
    def _note(
        ctx: TyperContext,
        message: str,
        task_id: str = typer_module.Option('', '--task'),
        kind: str = typer_module.Option('note', '--kind', callback=note_kind_option),
        related_task: Optional[List[str]] = typer_module.Option(  # noqa: B008
            None,
            '--related-task',
            help='Related task ids for coordination context (repeatable).',
        ),
        ref: Optional[List[str]] = typer_module.Option(  # noqa: B008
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
        quiet: bool = typer_module.Option(False, '--quiet'),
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
        json_output: bool = typer_module.Option(False, '--json'),
        json_lines: bool = typer_module.Option(False, '--json-lines'),
    ) -> int:
        return run_doctor(ctx_args(ctx, json=json_output, json_lines=json_lines))

    @app.command('focus')
    def _focus(
        ctx: TyperContext,
        include_stale: bool = typer_module.Option(False, '--include-stale'),
        allow_overlap: bool = typer_module.Option(False, '--allow-overlap'),
        json_output: bool = typer_module.Option(False, '--json'),
        json_lines: bool = typer_module.Option(False, '--json-lines'),
        explain: bool = typer_module.Option(False, '--explain'),
        score_config: str = typer_module.Option('', '--score-config'),
        claim_task: bool = typer_module.Option(False, '--claim'),
        force: bool = typer_module.Option(False, '--force'),
        ttl_minutes: int = typer_module.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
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
                claim=claim_task,
                force=force,
                ttl_minutes=ttl_minutes,
            )
        )

    @app.command('pulse')
    def _pulse(
        ctx: TyperContext,
        silent: bool = typer_module.Option(False, '--silent'),
    ) -> int:
        return run_pulse(ctx_args(ctx, silent=silent))

    @app.command('sync')
    def _sync(ctx: TyperContext) -> int:
        return run_sync(ctx_args(ctx))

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
        env_file: str = typer_module.Option(
            '',
            '--env-file',
            help='Dotenv file path used to overlay authority provider env values.',
        ),
        no_env_file: bool = typer_module.Option(
            False,
            '--no-env-file',
            help='Skip dotenv overlay and use process env only.',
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
        owner: str = typer_module.Option(
            '',
            '--owner',
            help='Owner field recorded for provider-created or updated tasks.',
        ),
        json_output: bool = typer_module.Option(False, '--json'),
        json_lines: bool = typer_module.Option(False, '--json-lines'),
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
                owner=owner,
                json=json_output,
                json_lines=json_lines,
            )
        )

    @app.command('status')
    def _status(
        ctx: TyperContext,
        json_output: bool = typer_module.Option(False, '--json'),
        json_lines: bool = typer_module.Option(False, '--json-lines'),
    ) -> int:
        return run_status(ctx_args(ctx, json=json_output, json_lines=json_lines))

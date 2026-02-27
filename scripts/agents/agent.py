"""Agent coordination CLI (ACP-2)."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

try:
    from di_effect_cli.runtime import run_app
    from di_effect_cli.runtime import typer
    from scripts._shared._config import CONFIG_OPTION
    from scripts._shared._config import CONFIG_SECTION_OPTION
    from scripts._shared._config import LOG_JSON_OPTION
    from scripts._shared._config import apply_cli_options
except ModuleNotFoundError:
    repo_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(repo_root))
    packages_dir = repo_root / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))
    from di_effect_cli.runtime import run_app
    from di_effect_cli.runtime import typer
    from scripts._shared._config import CONFIG_OPTION
    from scripts._shared._config import CONFIG_SECTION_OPTION
    from scripts._shared._config import LOG_JSON_OPTION
    from scripts._shared._config import apply_cli_options

from scripts.agents.agent_commands import _cmd_autopilot
from scripts.agents.agent_commands import _cmd_claim
from scripts.agents.agent_commands import _cmd_commit
from scripts.agents.agent_commands import _cmd_doctor
from scripts.agents.agent_commands import _cmd_files
from scripts.agents.agent_commands import _cmd_focus
from scripts.agents.agent_commands import _cmd_init
from scripts.agents.agent_commands import _cmd_move
from scripts.agents.agent_commands import _cmd_note
from scripts.agents.agent_commands import _cmd_pulse
from scripts.agents.agent_commands import _cmd_release
from scripts.agents.agent_commands import _cmd_status
from scripts.agents.agent_commands import _cmd_sync
from scripts.agents.agent_commands import _cmd_task_add
from scripts.agents.agent_commands import _cmd_task_update
from scripts.agents.agent_commands import _cmd_touch
from scripts.agents.agent_commands import _cmd_watch
from scripts.agents.agent_helpers import DEFAULT_CLAIM_TTL_MIN
from scripts.agents.agent_helpers import PRIORITY_MAX
from scripts.agents.agent_helpers import PRIORITY_MIN
from scripts.agents.agent_helpers import STATUS_ORDER

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Agent coordination CLI (ACP-2).',
    add_completion=False,
    no_args_is_help=True,
)
task_app = typer.Typer(
    help='Create or update tasks.',
    add_completion=False,
    no_args_is_help=True,
)
_ = app.add_typer(task_app, name='task')

AGENT_OPT = typer.Option(None, '--agent', '-a', help='Agent id (or set AGENT_ID).')


def _status_option(value: str) -> str:
    if value not in STATUS_ORDER:
        message = 'Status must be one of: {0}.'.format(', '.join(STATUS_ORDER))
        raise typer.BadParameter(message)
    return value


def _priority_option(value: int) -> int:
    if value < PRIORITY_MIN or value > PRIORITY_MAX:
        message = 'Priority must be between {0} and {1}.'.format(PRIORITY_MIN, PRIORITY_MAX)
        raise typer.BadParameter(message)
    return value


def _release_status_option(value: str) -> str:
    if value == 'keep':
        return value
    return _status_option(value)


def _branch_strategy_option(value: str) -> str:
    if not value:
        return value
    allowed = ('agent', 'task', 'none')
    if value not in allowed:
        message = 'Branch strategy must be one of: {0}.'.format(', '.join(allowed))
        raise typer.BadParameter(message)
    return value


def _ctx_args(ctx: typer.Context, **kwargs) -> SimpleNamespace:
    agent = None
    if ctx.obj and hasattr(ctx.obj, 'agent'):
        agent = ctx.obj.agent
    return SimpleNamespace(agent=agent, **kwargs)


@app.callback()
def _callback(
    ctx: typer.Context,
    agent: Optional[str] = AGENT_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    apply_cli_options(
        ctx,
        SimpleNamespace(),
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    ctx.obj = SimpleNamespace(agent=agent)


@app.command()
def init(ctx: typer.Context) -> int:
    return _cmd_init(_ctx_args(ctx))


@task_app.command('add')
def _task_add(
    ctx: typer.Context,
    task_id: str,
    title: str,
    status: str = typer.Option('next', '--status', callback=_status_option),
    scope: str = typer.Option('', '--scope'),
    files: str = typer.Option('', '--files'),
    files_from_git: bool = typer.Option(False, '--files-from-git'),
    priority: int = typer.Option(0, '--priority', callback=_priority_option),
) -> int:
    return _cmd_task_add(
        _ctx_args(
            ctx,
            task_id=task_id,
            title=title,
            status=status,
            scope=scope,
            files=files,
            files_from_git=files_from_git,
            priority=priority,
        )
    )


@task_app.command('update')
def _task_update(
    ctx: typer.Context,
    task_id: str,
    title: str = typer.Option('', '--title'),
    scope: Optional[str] = typer.Option(None, '--scope'),
    files: str = typer.Option('', '--files'),
    files_from_git: bool = typer.Option(False, '--files-from-git'),
    priority: Optional[int] = typer.Option(None, '--priority', callback=_priority_option),
) -> int:
    return _cmd_task_update(
        _ctx_args(
            ctx,
            task_id=task_id,
            title=title,
            scope=scope,
            files=files,
            files_from_git=files_from_git,
            priority=priority,
        )
    )


@app.command()
def move(
    ctx: typer.Context,
    task_id: str,
    status: str = typer.Argument(..., callback=_status_option),
    reason: str = typer.Option('', '--reason'),
) -> int:
    return _cmd_move(_ctx_args(ctx, task_id=task_id, status=status, reason=reason))


@app.command()
def claim(
    ctx: typer.Context,
    task_id: str,
    ttl_min: int = typer.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
    force: bool = typer.Option(False, '--force'),
    sync_files: bool = typer.Option(False, '--sync-files'),
) -> int:
    return _cmd_claim(
        _ctx_args(
            ctx,
            task_id=task_id,
            ttl_min=ttl_min,
            force=force,
            sync_files=sync_files,
        )
    )


@app.command()
def release(
    ctx: typer.Context,
    task_id: str,
    status: str = typer.Option('next', '--status', callback=_status_option),
) -> int:
    return _cmd_release(_ctx_args(ctx, task_id=task_id, status=status))


@app.command()
def note(
    ctx: typer.Context,
    message: str,
    task_id: str = typer.Option('', '--task'),
) -> int:
    return _cmd_note(_ctx_args(ctx, message=message, task_id=task_id))


@app.command()
def touch(ctx: typer.Context, task_id: str) -> int:
    return _cmd_touch(_ctx_args(ctx, task_id=task_id))


@app.command()
def files(
    ctx: typer.Context,
    task_id: str = typer.Option('', '--task'),
    all_tasks: bool = typer.Option(False, '--all'),
    files: str = typer.Option('', '--files'),
    from_git: bool = typer.Option(True, '--from-git/--no-from-git'),
    force: bool = typer.Option(False, '--force'),
    quiet: bool = typer.Option(False, '--quiet'),
) -> int:
    return _cmd_files(
        _ctx_args(
            ctx,
            task_id=task_id,
            all=all_tasks,
            files=files,
            from_git=from_git,
            force=force,
            quiet=quiet,
        )
    )


@app.command()
def doctor(
    ctx: typer.Context,
    json_output: bool = typer.Option(False, '--json'),
    json_lines: bool = typer.Option(False, '--json-lines'),
) -> int:
    return _cmd_doctor(_ctx_args(ctx, json=json_output, json_lines=json_lines))


@app.command()
def focus(
    ctx: typer.Context,
    include_stale: bool = typer.Option(False, '--include-stale'),
    allow_overlap: bool = typer.Option(False, '--allow-overlap'),
    json_output: bool = typer.Option(False, '--json'),
    json_lines: bool = typer.Option(False, '--json-lines'),
    explain: bool = typer.Option(False, '--explain'),
    score_config: str = typer.Option('', '--score-config'),
    claim_task: bool = typer.Option(False, '--claim'),
    force: bool = typer.Option(False, '--force'),
    ttl_min: int = typer.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
) -> int:
    return _cmd_focus(
        _ctx_args(
            ctx,
            include_stale=include_stale,
            avoid_overlap=not allow_overlap,
            json=json_output,
            json_lines=json_lines,
            explain=explain,
            score_config=score_config,
            claim=claim_task,
            force=force,
            ttl_min=ttl_min,
        )
    )


@app.command()
def pulse(
    ctx: typer.Context,
    silent: bool = typer.Option(False, '--silent'),
) -> int:
    return _cmd_pulse(_ctx_args(ctx, silent=silent))


@app.command()
def sync(ctx: typer.Context) -> int:
    return _cmd_sync(_ctx_args(ctx))


@app.command()
def status(ctx: typer.Context) -> int:
    return _cmd_status(_ctx_args(ctx))


@app.command()
def commit(  # noqa: PLR0913
    ctx: typer.Context,
    task_id: str = typer.Option('', '--task'),
    message: str = typer.Option('', '--message'),
    message_template: str = typer.Option('', '--message-template'),
    git_config: str = typer.Option('', '--git-config'),
    branch_strategy: str = typer.Option('', '--branch-strategy', callback=_branch_strategy_option),
    branch_prefix: str = typer.Option('', '--branch-prefix'),
    push: Optional[bool] = typer.Option(None, '--push/--no-push'),
    remote: str = typer.Option('', '--remote'),
    dry_run: bool = typer.Option(False, '--dry-run'),
    plan: bool = typer.Option(False, '--plan'),
    json_output: bool = typer.Option(False, '--json'),
    json_lines: bool = typer.Option(False, '--json-lines'),
    error_only: bool = typer.Option(False, '--error-only'),
    json_tag: str = typer.Option('', '--json-tag'),
    quiet: bool = typer.Option(False, '--quiet'),
) -> int:
    return _cmd_commit(
        _ctx_args(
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
            require_enabled=False,
        )
    )


@app.command()
def watch(  # noqa: PLR0913
    ctx: typer.Context,
    interval: int = typer.Option(300, '--interval'),
    max_cycles: int = typer.Option(0, '--max-cycles'),
    pulse: bool = typer.Option(False, '--pulse'),
    doctor: bool = typer.Option(False, '--doctor'),
    focus: bool = typer.Option(False, '--focus'),
    focus_claim: bool = typer.Option(False, '--focus-claim'),
    include_stale: bool = typer.Option(False, '--include-stale'),
    allow_overlap: bool = typer.Option(False, '--allow-overlap'),
    score_config: str = typer.Option('', '--score-config'),
    force: bool = typer.Option(False, '--force'),
    ttl_min: int = typer.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
    board: bool = typer.Option(False, '--board'),
    quiet: bool = typer.Option(False, '--quiet'),
    daemon: bool = typer.Option(False, '--daemon'),
) -> int:
    return _cmd_watch(
        _ctx_args(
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
            ttl_min=ttl_min,
            board=board,
            quiet=quiet,
            daemon=daemon,
        )
    )


@app.command()
def autopilot(  # noqa: PLR0913
    ctx: typer.Context,
    interval: int = typer.Option(300, '--interval'),
    max_cycles: int = typer.Option(0, '--max-cycles'),
    include_stale: bool = typer.Option(False, '--include-stale'),
    allow_overlap: bool = typer.Option(False, '--allow-overlap'),
    score_config: str = typer.Option('', '--score-config'),
    force: bool = typer.Option(False, '--force'),
    ttl_min: int = typer.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
    max_claims: int = typer.Option(1, '--max-claims'),
    sync_files: bool = typer.Option(True, '--sync-files/--no-sync-files'),
    quiet: bool = typer.Option(True, '--quiet/--verbose'),
    auto_release_idle: bool = typer.Option(False, '--auto-release-idle'),
    release_after_min: int = typer.Option(240, '--release-after-min'),
    release_status: str = typer.Option('keep', '--release-status', callback=_release_status_option),
    auto_commit: Optional[bool] = typer.Option(None, '--auto-commit/--no-auto-commit'),
    auto_push: Optional[bool] = typer.Option(None, '--auto-push/--no-auto-push'),
    auto_commit_plan: Optional[bool] = typer.Option(
        None, '--auto-commit-plan/--no-auto-commit-plan'
    ),
    json_lines: bool = typer.Option(False, '--json-lines'),
    json_tag: str = typer.Option('', '--json-tag'),
    git_config: str = typer.Option('', '--git-config'),
) -> int:
    return _cmd_autopilot(
        _ctx_args(
            ctx,
            interval=interval,
            max_cycles=max_cycles,
            include_stale=include_stale,
            avoid_overlap=not allow_overlap,
            score_config=score_config,
            force=force,
            ttl_min=ttl_min,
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

"""Agent coordination CLI (control-plane).

Responsibility: Provide the control-plane agent CLI surface for task coordination.
Usage: Invoke via the di-effect agents entrypoints.
Boundary: Delegates to command implementations; no business logic here.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.agents.commands.claims import run_claim
from di_effect_cli.agents.commands.claims import run_note
from di_effect_cli.agents.commands.claims import run_release
from di_effect_cli.agents.commands.claims import run_touch
from di_effect_cli.agents.commands.commit.command import run_commit
from di_effect_cli.agents.commands.diagnostics import run_doctor
from di_effect_cli.agents.commands.diagnostics import run_focus
from di_effect_cli.agents.commands.runtime import run_autopilot
from di_effect_cli.agents.commands.runtime import run_pulse
from di_effect_cli.agents.commands.runtime import run_watch
from di_effect_cli.agents.commands.tasks import run_files
from di_effect_cli.agents.commands.tasks import run_init
from di_effect_cli.agents.commands.tasks import run_move
from di_effect_cli.agents.commands.tasks import run_status
from di_effect_cli.agents.commands.tasks import run_sync
from di_effect_cli.agents.commands.tasks import run_task_add
from di_effect_cli.agents.commands.tasks import run_task_update
from di_effect_cli.agents.commands.validators import branch_strategy_option
from di_effect_cli.agents.commands.validators import commit_cadence_minutes_option
from di_effect_cli.agents.commands.validators import priority_option
from di_effect_cli.agents.commands.validators import release_status_option
from di_effect_cli.agents.commands.validators import risk_budget_option
from di_effect_cli.agents.commands.validators import status_option
from di_effect_cli.agents.core.constants import DEFAULT_CLAIM_TTL_MIN
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'callback',
    'init',
    'move',
    'claim',
    'release',
    'note',
    'touch',
    'files',
    'doctor',
    'focus',
    'pulse',
    'sync',
    'status',
    'commit',
    'watch',
    'autopilot',
    'main',
]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Agent coordination CLI (control-plane).',
    add_completion=False,
    no_args_is_help=True,
)
_task_app = typer.Typer(
    help='Create or update tasks.',
    add_completion=False,
    no_args_is_help=True,
)

_AGENT_OPT = typer.Option(None, '--agent', '-a', help='Agent id (or set AGENT_ID).')


@app.callback()
def callback(
    ctx: typer.Context,
    agent: Optional[str] = _AGENT_OPT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    """Configure the CLI context and shared options.

    Args:
        ctx (typer.Context): Typer context.
        agent (Optional[str]): Agent id override.
        config_path (Optional[str]): Optional config path override.
        config_section (Optional[str]): Optional config section override.
        log_json (bool): Whether to emit JSON logs.
    """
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
    """Initialize task tracking state.

    Args:
        ctx (typer.Context): Typer context.

    Returns:
        int: Exit code.
    """
    return run_init(_ctx_args(ctx))


@app.command()
def move(
    ctx: typer.Context,
    task_id: str,
    status: str = typer.Argument(..., callback=status_option),
    reason: str = typer.Option('', '--reason'),
) -> int:
    """Move a task to a new status.

    Args:
        ctx (typer.Context): Typer context.
        task_id (str): Task identifier.
        status (str): New task status.
        reason (str): Optional move reason.

    Returns:
        int: Exit code.
    """
    return run_move(_ctx_args(ctx, task_id=task_id, status=status, reason=reason))


@app.command()
def claim(
    ctx: typer.Context,
    task_id: str,
    ttl_min: int = typer.Option(DEFAULT_CLAIM_TTL_MIN, '--ttl-min'),
    force: bool = typer.Option(False, '--force'),
    sync_files: bool = typer.Option(False, '--sync-files'),
) -> int:
    """Claim a task for the current agent.

    Args:
        ctx (typer.Context): Typer context.
        task_id (str): Task identifier.
        ttl_min (int): Claim TTL in minutes.
        force (bool): Whether to force claim.
        sync_files (bool): Whether to sync files on claim.

    Returns:
        int: Exit code.
    """
    return run_claim(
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
    status: str = typer.Option('next', '--status', callback=status_option),
) -> int:
    """Release a task claim.

    Args:
        ctx (typer.Context): Typer context.
        task_id (str): Task identifier.
        status (str): Next status to set.

    Returns:
        int: Exit code.
    """
    return run_release(_ctx_args(ctx, task_id=task_id, status=status))


@app.command()
def note(
    ctx: typer.Context,
    message: str,
    task_id: str = typer.Option('', '--task'),
) -> int:
    """Add a note to a task.

    Args:
        ctx (typer.Context): Typer context.
        message (str): Note text.
        task_id (str): Task identifier.

    Returns:
        int: Exit code.
    """
    return run_note(_ctx_args(ctx, message=message, task_id=task_id))


@app.command()
def touch(ctx: typer.Context, task_id: str) -> int:
    """Touch a task to refresh activity.

    Args:
        ctx (typer.Context): Typer context.
        task_id (str): Task identifier.

    Returns:
        int: Exit code.
    """
    return run_touch(_ctx_args(ctx, task_id=task_id))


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
    """Manage task file attachments.

    Args:
        ctx (typer.Context): Typer context.
        task_id (str): Task identifier.
        all_tasks (bool): Whether to operate on all tasks.
        files (str): File list string.
        from_git (bool): Whether to infer files from git.
        force (bool): Whether to force updates.
        quiet (bool): Whether to suppress output.

    Returns:
        int: Exit code.
    """
    return run_files(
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
    """Run agent diagnostics.

    Args:
        ctx (typer.Context): Typer context.
        json_output (bool): Whether to emit JSON output.
        json_lines (bool): Whether to emit JSON lines.

    Returns:
        int: Exit code.
    """
    return run_doctor(_ctx_args(ctx, json=json_output, json_lines=json_lines))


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
    """Compute focus recommendations for the agent.

    Args:
        ctx (typer.Context): Typer context.
        include_stale (bool): Whether to include stale tasks.
        allow_overlap (bool): Whether to allow overlap.
        json_output (bool): Whether to emit JSON output.
        json_lines (bool): Whether to emit JSON lines.
        explain (bool): Whether to include explanations.
        score_config (str): Score config path.
        claim_task (bool): Whether to claim the selected task.
        force (bool): Whether to force operations.
        ttl_min (int): Claim TTL in minutes.

    Returns:
        int: Exit code.
    """
    return run_focus(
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
    """Emit an agent pulse update.

    Args:
        ctx (typer.Context): Typer context.
        silent (bool): Whether to suppress output.

    Returns:
        int: Exit code.
    """
    return run_pulse(_ctx_args(ctx, silent=silent))


@app.command()
def sync(ctx: typer.Context) -> int:
    """Sync agent task state.

    Args:
        ctx (typer.Context): Typer context.

    Returns:
        int: Exit code.
    """
    return run_sync(_ctx_args(ctx))


@app.command()
def status(ctx: typer.Context) -> int:
    """Report agent task status.

    Args:
        ctx (typer.Context): Typer context.

    Returns:
        int: Exit code.
    """
    return run_status(_ctx_args(ctx))


@app.command()
def commit(  # noqa: PLR0913
    ctx: typer.Context,
    task_id: str = typer.Option('', '--task'),
    message: str = typer.Option('', '--message'),
    message_template: str = typer.Option('', '--message-template'),
    git_config: str = typer.Option('', '--git-config'),
    branch_strategy: str = typer.Option('', '--branch-strategy', callback=branch_strategy_option),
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
    require_enabled: bool = typer.Option(False, '--require-enabled'),
) -> int:
    """Run the commit workflow for a task.

    Args:
        ctx (typer.Context): Typer context.
        task_id (str): Task identifier.
        message (str): Commit message override.
        message_template (str): Commit message template path.
        git_config (str): Git config override path.
        branch_strategy (str): Branch strategy value.
        branch_prefix (str): Branch prefix override.
        push (Optional[bool]): Whether to push changes.
        remote (str): Git remote name.
        dry_run (bool): Whether to perform a dry run.
        plan (bool): Whether to emit a plan.
        json_output (bool): Whether to emit JSON output.
        json_lines (bool): Whether to emit JSON lines.
        error_only (bool): Whether to emit only errors.
        json_tag (str): JSON tag to emit.
        quiet (bool): Whether to suppress output.
        require_enabled (bool): Whether to require enabled state.

    Returns:
        int: Exit code.
    """
    return run_commit(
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
            require_enabled=require_enabled,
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
    """Run a watch loop for agent tasks.

    Args:
        ctx (typer.Context): Typer context.
        interval (int): Poll interval in seconds.
        max_cycles (int): Maximum cycles (0 for unlimited).
        pulse (bool): Whether to emit pulse updates.
        doctor (bool): Whether to run diagnostics each cycle.
        focus (bool): Whether to compute focus each cycle.
        focus_claim (bool): Whether to claim focus results.
        include_stale (bool): Whether to include stale tasks.
        allow_overlap (bool): Whether to allow overlap.
        score_config (str): Score config path.
        force (bool): Whether to force operations.
        ttl_min (int): Claim TTL in minutes.
        board (bool): Whether to emit board output.
        quiet (bool): Whether to suppress output.
        daemon (bool): Whether to run in daemon mode.

    Returns:
        int: Exit code.
    """
    return run_watch(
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
    release_status: str = typer.Option('keep', '--release-status', callback=release_status_option),
    auto_commit: Optional[bool] = typer.Option(None, '--auto-commit/--no-auto-commit'),
    auto_push: Optional[bool] = typer.Option(None, '--auto-push/--no-auto-push'),
    auto_commit_plan: Optional[bool] = typer.Option(
        None, '--auto-commit-plan/--no-auto-commit-plan'
    ),
    json_lines: bool = typer.Option(False, '--json-lines'),
    json_tag: str = typer.Option('', '--json-tag'),
    git_config: str = typer.Option('', '--git-config'),
) -> int:
    """Run the autopilot loop for the agent.

    Args:
        ctx (typer.Context): Typer context.
        interval (int): Poll interval in seconds.
        max_cycles (int): Maximum cycles (0 for unlimited).
        include_stale (bool): Whether to include stale tasks.
        allow_overlap (bool): Whether to allow overlap.
        score_config (str): Score config path.
        force (bool): Whether to force operations.
        ttl_min (int): Claim TTL in minutes.
        max_claims (int): Maximum concurrent claims.
        sync_files (bool): Whether to sync files.
        quiet (bool): Whether to suppress output.
        auto_release_idle (bool): Whether to auto-release idle claims.
        release_after_min (int): Idle release threshold in minutes.
        release_status (str): Release status value.
        auto_commit (Optional[bool]): Whether to auto-commit.
        auto_push (Optional[bool]): Whether to auto-push.
        auto_commit_plan (Optional[bool]): Whether to auto-commit plans.
        json_lines (bool): Whether to emit JSON lines.
        json_tag (str): JSON tag to emit.
        git_config (str): Git config override path.

    Returns:
        int: Exit code.
    """
    return run_autopilot(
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
# Helpers
# ============================================================================


def _ensure_task_app_attached() -> None:
    """Attach the task subcommand group once."""
    global _TASK_APP_ATTACHED  # noqa: PLW0603
    if _TASK_APP_ATTACHED:
        return
    app.add_typer(_task_app, name='task')
    _TASK_APP_ATTACHED = True


@_task_app.command('add')
def _task_add(  # noqa: PLR0913
    ctx: typer.Context,
    task_id: str,
    title: str,
    status: str = typer.Option('next', '--status', callback=status_option),
    scope: str = typer.Option('', '--scope'),
    goal: str = typer.Option('', '--goal'),
    acceptance: Optional[List[str]] = typer.Option(  # noqa: B008
        None,
        '--acceptance',
        help='Acceptance criteria (repeatable).',
    ),
    risk_budget: Optional[str] = typer.Option(None, '--risk-budget', callback=risk_budget_option),
    responsible_agent_id: str = typer.Option(
        '',
        '--responsible-agent-id',
        '--owner',
        help='Responsible agent id. Deprecated compatibility alias: --owner.',
    ),
    commit_type: str = typer.Option('', '--type'),
    files: str = typer.Option('', '--files'),
    shared_files: str = typer.Option('', '--shared-files'),
    shared_file_owner_task_id: str = typer.Option('', '--shared-file-owner-task-id'),
    commit_cadence_minutes: Optional[int] = typer.Option(
        None,
        '--commit-cadence-minutes',
        callback=commit_cadence_minutes_option,
    ),
    files_from_git: bool = typer.Option(False, '--files-from-git'),
    priority: int = typer.Option(0, '--priority', callback=priority_option),
) -> int:
    """Add a task entry.

    Args:
        ctx (typer.Context): Typer context.
        task_id (str): Task identifier.
        title (str): Task title.
        status (str): Task status value.
        scope (str): Optional task scope.
        goal (str): Task goal description.
        acceptance (Optional[List[str]]): Acceptance criteria list.
        risk_budget (Optional[str]): Risk budget (low/medium/high).
        responsible_agent_id (str): Responsible agent id for the task contract.
        commit_type (str): Optional commit type (feat/fix/etc).
        files (str): File list string.
        shared_files (str): Shared-file list string.
        shared_file_owner_task_id (str): Task id that owns shared-file commits.
        commit_cadence_minutes (Optional[int]): Target commit cadence in minutes.
        files_from_git (bool): Whether to infer files from git.
        priority (int): Task priority.

    Returns:
        int: Exit code.
    """
    return run_task_add(
        _ctx_args(
            ctx,
            task_id=task_id,
            title=title,
            status=status,
            scope=scope,
            goal=goal,
            acceptance=acceptance,
            risk_budget=risk_budget,
            responsible_agent_id=responsible_agent_id,
            commit_type=commit_type,
            files=files,
            shared_files=shared_files,
            shared_file_owner_task_id=shared_file_owner_task_id,
            commit_cadence_minutes=commit_cadence_minutes,
            files_from_git=files_from_git,
            priority=priority,
        )
    )


@_task_app.command('update')
def _task_update(  # noqa: PLR0913
    ctx: typer.Context,
    task_id: str,
    title: str = typer.Option('', '--title'),
    scope: Optional[str] = typer.Option(None, '--scope'),
    goal: Optional[str] = typer.Option(None, '--goal'),
    acceptance: Optional[List[str]] = typer.Option(  # noqa: B008
        None,
        '--acceptance',
        help='Acceptance criteria (repeatable).',
    ),
    risk_budget: Optional[str] = typer.Option(None, '--risk-budget', callback=risk_budget_option),
    responsible_agent_id: Optional[str] = typer.Option(
        None,
        '--responsible-agent-id',
        '--owner',
        help='Responsible agent id. Deprecated compatibility alias: --owner.',
    ),
    commit_type: Optional[str] = typer.Option(None, '--type'),
    files: str = typer.Option('', '--files'),
    shared_files: Optional[str] = typer.Option(None, '--shared-files'),
    shared_file_owner_task_id: Optional[str] = typer.Option(None, '--shared-file-owner-task-id'),
    commit_cadence_minutes: Optional[int] = typer.Option(
        None,
        '--commit-cadence-minutes',
        callback=commit_cadence_minutes_option,
    ),
    files_from_git: bool = typer.Option(False, '--files-from-git'),
    priority: Optional[int] = typer.Option(None, '--priority', callback=priority_option),
) -> int:
    """Update a task entry.

    Args:
        ctx (typer.Context): Typer context.
        task_id (str): Task identifier.
        title (str): Updated task title.
        scope (Optional[str]): Updated task scope.
        goal (Optional[str]): Updated task goal.
        acceptance (Optional[List[str]]): Updated acceptance criteria list.
        risk_budget (Optional[str]): Updated risk budget.
        responsible_agent_id (Optional[str]): Updated responsible agent id.
        commit_type (Optional[str]): Updated commit type.
        files (str): File list string.
        shared_files (Optional[str]): Updated shared-file list string.
        shared_file_owner_task_id (Optional[str]): Updated shared-file owner task id.
        commit_cadence_minutes (Optional[int]): Updated commit cadence in minutes.
        files_from_git (bool): Whether to infer files from git.
        priority (Optional[int]): Updated task priority.

    Returns:
        int: Exit code.
    """
    return run_task_update(
        _ctx_args(
            ctx,
            task_id=task_id,
            title=title,
            scope=scope,
            goal=goal,
            acceptance=acceptance,
            risk_budget=risk_budget,
            responsible_agent_id=responsible_agent_id,
            commit_type=commit_type,
            files=files,
            shared_files=shared_files,
            shared_file_owner_task_id=shared_file_owner_task_id,
            commit_cadence_minutes=commit_cadence_minutes,
            files_from_git=files_from_git,
            priority=priority,
        )
    )


def _ctx_args(ctx: typer.Context, **kwargs) -> SimpleNamespace:
    """Build the command context args.

    Args:
        ctx (typer.Context): Typer context.
        **kwargs: Additional arguments to include.

    Returns:
        SimpleNamespace: Context arguments.
    """
    agent = None
    if ctx.obj and hasattr(ctx.obj, 'agent'):
        agent = ctx.obj.agent
    return SimpleNamespace(agent=agent, **kwargs)


# ============================================================================
# Module State
# ============================================================================

_TASK_APP_ATTACHED = False

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the agent coordination CLI.

    Returns:
        int: Exit code.
    """
    _ensure_task_app_attached()
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

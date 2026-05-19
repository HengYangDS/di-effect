"""Create one task worktree with optional local bootstrap actions.

Responsibility: expose task-worktree creation as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, summary rendering, and delegation to task-worktree helpers only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import resolve_cli_path
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import BASE_REF_OPTION
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import (
    TARGET_WORKTREE_PATH_OPTION,
)
from di_effect_tooling.cli.runtime_support.contracts.task_lifecycle import TASK_BRANCH_ARGUMENT
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.paths.state.tools import resolve_tools_state_subdir
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_worktree.bootstrap.control import ensure_task_worktree
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.post_create.control import run_post_create_actions
from di_effect_tooling.repo.task_worktree.post_create.control_plane import (
    control_plane_init_command_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

_MUTATION_DISABLED_MARKER = 'MUTATION_DISABLED.json'
_CONTROL_PLANE_INIT_COMMAND = control_plane_init_command_text()

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Create a task/* worktree while keeping the primary checkout pinned to dev.',
    add_completion=False,
)

_IDE_APPLY_OPTION = typer.Option(
    False,
    '--ide-apply',
    help='Apply the tracked PyCharm .idea template inside the created worktree.',
)

_MCP_ENSURE_VENV_OPTION = typer.Option(
    False,
    '--mcp-ensure-venv',
    help='Create and verify the repo-local MCP venv during post-create bootstrap.',
)

_MCP_SYNC_LOCAL_CLIENTS_OPTION = typer.Option(
    False,
    '--mcp-sync-local-clients',
    help='Sync project-local AI client MCP configs during post-create bootstrap.',
)

_OPEN_PYCHARM_OPTION = typer.Option(
    False,
    '--open-pycharm',
    help='Open the created worktree in PyCharm after creation succeeds.',
)

_PYCHARM_LAUNCHER_OPTION = typer.Option(
    None,
    '--pycharm-launcher',
    help='Explicit PyCharm launcher path or command name.',
)


@app.command()
def run(
    ctx: typer.Context,
    branch: str = TASK_BRANCH_ARGUMENT,
    path: str | None = TARGET_WORKTREE_PATH_OPTION,
    base_ref: str | None = BASE_REF_OPTION,
    ide_apply: bool = _IDE_APPLY_OPTION,
    mcp_ensure_venv: bool = _MCP_ENSURE_VENV_OPTION,
    mcp_sync_local_clients: bool = _MCP_SYNC_LOCAL_CLIENTS_OPTION,
    open_pycharm: bool = _OPEN_PYCHARM_OPTION,
    pycharm_launcher: str | None = _PYCHARM_LAUNCHER_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Create one task worktree."""
    return run_local_prepared_command(
        locals(),
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    try:
        result = ensure_task_worktree(
            current_root,
            branch_name=normalize_task_branch_name(getattr(args, 'branch', '')),
            target_path=resolve_cli_path(getattr(args, 'path', None)),
            base_ref=str(getattr(args, 'base_ref', '') or '').strip() or None,
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2

    action = 'Created' if result.created else 'Reused'
    emit_line(f'{action} worktree: {result.worktree_path.as_posix()}')
    emit_line(
        f'Primary checkout remains on {result.primary_status.expected_branch}: {result.primary_status.primary_worktree.path.as_posix()}'
    )
    try:
        post_create_result = run_post_create_actions(
            result.worktree_path,
            ide_apply=bool(getattr(args, 'ide_apply', False)),
            mcp_sync_local_clients=bool(getattr(args, 'mcp_sync_local_clients', False)),
            mcp_ensure_venv=bool(getattr(args, 'mcp_ensure_venv', False)),
            open_pycharm=bool(getattr(args, 'open_pycharm', False)),
            pycharm_launcher=getattr(args, 'pycharm_launcher', None),
        )
    except RuntimeError as exc:
        _write_mutation_disabled_marker(
            result.worktree_path,
            task_branch=result.task_branch,
            reason=str(exc),
        )
        emit_line(str(exc), file=sys.stderr)
        return 1

    if post_create_result.control_plane_initialized:
        emit_line(f'Initialized control-plane runtime for {result.worktree_path.as_posix()}')
    if post_create_result.project_mcp_synced:
        emit_line(f'Synced project-local MCP configs for {result.worktree_path.as_posix()}')
    if post_create_result.ide_template_applied:
        emit_line(
            'Applied PyCharm template in {}'.format((result.worktree_path / '.idea').as_posix())
        )
    if post_create_result.pycharm_launched:
        emit_line(f'Opened PyCharm for {result.worktree_path.as_posix()}')
    return 0


def _write_mutation_disabled_marker(
    worktree_path: Path,
    *,
    task_branch: str,
    reason: str,
) -> None:
    marker_path = (
        resolve_tools_state_subdir(worktree_path, 'control_plane') / _MUTATION_DISABLED_MARKER
    )
    write_json_mapping(
        marker_path,
        {
            'mutation_disabled': True,
            'reason': reason,
            'task_branch': task_branch,
            'worktree_path': worktree_path.as_posix(),
            'recovery_command': _CONTROL_PLANE_INIT_COMMAND,
        },
        ensure_parent=True,
        sort_keys=True,
    )

"""MCP server for control-plane agent automation commands.

Responsibility: Expose control-plane CLI commands via MCP tools.
Usage: Run as an MCP server process for agent orchestration.
Boundary: Executes local CLI subprocesses only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess
import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from typing_extensions import Protocol

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.mcp.servers.shared import bootstrap_repo_paths
from di_effect_tooling.mcp.servers.shared import build_repo_paths
from di_effect_tooling.mcp.servers.shared import ensure_env
from di_effect_tooling.mcp.servers.shared import fastmcp
from di_effect_tooling.mcp.servers.shared import json_loads_lines
from di_effect_tooling.process.commands import run_command

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'run',
    'agents_doctor',
    'agents_focus',
    'agents_status',
    'agents_task_add',
    'agents_task_update',
    'agents_claim',
    'agents_release',
    'agents_note',
    'agents_commit_plan',
    'agents_commit_execute',
    'agents_autopilot',
    'main',
]

# ============================================================================
# Types and Constants
# ============================================================================

APP_NAME = 'di-effect-agents'


class _MCPRuntimeProtocol(Protocol):
    """Minimal protocol surface needed by this module.

    Attributes:
        run (Any): MCP runtime start callable.
        tool (Any): MCP tool-decorator factory.
    """

    run: Any
    tool: Any


# ============================================================================
# CLI
# ============================================================================

mcp = cast(_MCPRuntimeProtocol, fastmcp(APP_NAME))

app = typer.Typer(help='di-effect control-plane MCP server.', add_completion=False)


@app.callback(invoke_without_command=True)
def run(
    ctx: typer.Context,
    root: Optional[str] = typer.Option(
        None,
        '--root',
        help='Repo root (default: auto-detected).',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    """Run the MCP server.

    Args:
        ctx (typer.Context): Typer context.
        root (Optional[str]): Repo root override.
        config_path (Optional[str]): Config path override.
        config_section (Optional[str]): Config section override.
        log_json (bool): Whether to emit JSON logs.
    """
    global REPO_PATHS  # noqa: PLW0603
    resolved_root = root or str(REPO_PATHS.root)
    REPO_PATHS = bootstrap_repo_paths(
        ctx,
        resolved_root,
        config_path,
        config_section,
        log_json,
        Path(__file__),
    )
    mcp.run()


# ============================================================================
# Public API
# ============================================================================


@mcp.tool(name='agents_doctor')
def agents_doctor(json_lines: bool = True) -> Dict[str, object]:
    """Run control-plane doctor diagnostics.

    Args:
        json_lines (bool): Whether to emit JSON lines output.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    args = ['doctor']
    if json_lines:
        args.append('--json-lines')
    else:
        args.append('--json')
    return _run_agents(args, json_lines=json_lines, json_output=not json_lines)


@mcp.tool(name='agents_focus')
def agents_focus(
    json_lines: bool = True,
    claim: bool = False,
    explain: bool = False,
) -> Dict[str, object]:
    """Recommend the next task (optionally claim).

    Args:
        json_lines (bool): Whether to emit JSON lines output.
        claim (bool): Whether to claim the suggested task.
        explain (bool): Whether to include explanations.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    args = ['focus']
    if claim:
        args.append('--claim')
    if explain:
        args.append('--explain')
    if json_lines:
        args.append('--json-lines')
    else:
        args.append('--json')
    return _run_agents(args, json_lines=json_lines, json_output=not json_lines)


@mcp.tool(name='agents_status')
def agents_status() -> Dict[str, object]:
    """Report agent task status.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    return _run_agents(['status'])


@mcp.tool(name='agents_task_add')
def agents_task_add(task_id: str, title: str, priority: int = 2) -> Dict[str, object]:
    """Add a task to the control-plane board.

    Args:
        task_id (str): Task identifier.
        title (str): Task title.
        priority (int): Task priority.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    return _run_agents(['task', 'add', task_id, title, '--priority', str(priority)])


@mcp.tool(name='agents_task_update')
def agents_task_update(
    task_id: str,
    title: Optional[str] = None,
    priority: Optional[int] = None,
) -> Dict[str, object]:
    """Update a task title or priority.

    Args:
        task_id (str): Task identifier.
        title (Optional[str]): New title.
        priority (Optional[int]): New priority.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    args = ['task', 'update', task_id]
    if title:
        args.extend(['--title', title])
    if priority is not None:
        args.extend(['--priority', str(priority)])
    return _run_agents(args)


@mcp.tool(name='agents_claim')
def agents_claim(task_id: str, sync_files: bool = True) -> Dict[str, object]:
    """Claim a task (optionally sync files from git).

    Args:
        task_id (str): Task identifier.
        sync_files (bool): Whether to sync files from git.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    args = ['claim', task_id]
    if sync_files:
        args.append('--sync-files')
    return _run_agents(args)


@mcp.tool(name='agents_release')
def agents_release(task_id: str, status: str = 'done') -> Dict[str, object]:
    """Release a task with status.

    Args:
        task_id (str): Task identifier.
        status (str): Release status.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    return _run_agents(['release', task_id, '--status', status])


@mcp.tool(name='agents_note')
def agents_note(task_id: str, message: str) -> Dict[str, object]:
    """Add a note to a task.

    Args:
        task_id (str): Task identifier.
        message (str): Note content.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    return _run_agents(['note', message, '--task', task_id])


@mcp.tool(name='agents_commit_plan')
def agents_commit_plan(json_lines: bool = False, json_tag: str = '') -> Dict[str, object]:
    """Generate a commit plan (no git changes).

    Args:
        json_lines (bool): Whether to emit JSON lines output.
        json_tag (str): Optional JSON tag.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    args = ['commit', '--plan', '--json']
    if json_lines:
        args = ['commit', '--plan', '--json-lines']
    if json_tag:
        args.extend(['--json-tag', json_tag])
    return _run_agents(args, json_lines=json_lines, json_output=not json_lines)


@mcp.tool(name='agents_commit_execute')
def agents_commit_execute(json_lines: bool = False, json_tag: str = '') -> Dict[str, object]:
    """Execute a commit with control-plane guardrails.

    Args:
        json_lines (bool): Whether to emit JSON lines output.
        json_tag (str): Optional JSON tag.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    args = ['commit', '--json']
    if json_lines:
        args = ['commit', '--json-lines']
    if json_tag:
        args.extend(['--json-tag', json_tag])
    return _run_agents(args, json_lines=json_lines, json_output=not json_lines)


@mcp.tool(name='agents_autopilot')
def agents_autopilot(json_lines: bool = True, auto_commit: bool = False) -> Dict[str, object]:
    """Run autopilot loop (optionally allow auto-commit if configured).

    Args:
        json_lines (bool): Whether to emit JSON lines output.
        auto_commit (bool): Whether to allow auto-commit.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    args = ['autopilot']
    if auto_commit:
        args.append('--auto-commit')
    if json_lines:
        args.append('--json-lines')
    return _run_agents(args, json_lines=json_lines)


# ============================================================================
# Helpers
# ============================================================================


def _run_agents(
    args: List[str],
    json_lines: bool = False,
    json_output: bool = False,
    extra_env: Optional[dict] = None,
) -> Dict[str, object]:
    """Run the control-plane CLI and capture JSON output.

    Args:
        args (List[str]): Control-plane CLI arguments.
        json_lines (bool): Whether output is JSON lines.
        json_output (bool): Whether output is JSON object.
        extra_env (Optional[dict]): Environment overrides.

    Returns:
        Dict[str, object]: Result payload.
    """
    command = [sys.executable, '-m', 'di_effect_cli.agents.cli', *args]
    result = run_command(
        command,
        cwd=REPO_PATHS.root,
        stdin=subprocess.DEVNULL,
        env=ensure_env(extra_env),
        capture_output=True,
    )
    stdout = (result.stdout or '').strip()
    stderr = (result.stderr or '').strip()
    payload: object = stdout
    if json_lines:
        payload = json_loads_lines(stdout)
    elif json_output:
        try:
            payload = json.loads(stdout) if stdout else {}
        except json.JSONDecodeError:
            payload = {'raw': stdout}
    return {
        'ok': result.returncode == 0,
        'exit_code': result.returncode,
        'command': command,
        'stdout': payload,
        'stderr': stderr,
    }


# ============================================================================
# Module State
# ============================================================================

REPO_PATHS = build_repo_paths()

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: Exit code.
    """
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())

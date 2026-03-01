"""MCP server for ACP-2 agent automation commands.

Responsibility: Expose ACP-2 CLI commands via MCP tools.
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
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from _shared import _bootstrap_repo_paths  # noqa: E402
from _shared import _build_repo_paths  # noqa: E402
from _shared import _ensure_env  # noqa: E402
from _shared import _fastmcp  # noqa: E402
from _shared import _find_repo_root  # noqa: E402
from _shared import _json_loads_lines  # noqa: E402

# ============================================================================
# Config
# ============================================================================

APP_NAME = 'di-effect-agents'
REPO_PATHS = _build_repo_paths(_find_repo_root(Path(__file__).resolve()))

mcp = _fastmcp(APP_NAME)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='di-effect ACP-2 MCP server.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(
        str(REPO_PATHS.root),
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
        root (str): Repo root override.
        config_path (Optional[str]): Config path override.
        config_section (Optional[str]): Config section override.
        log_json (bool): Whether to emit JSON logs.
    """
    global REPO_PATHS  # noqa: PLW0603
    args = SimpleNamespace(root=root)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = args.root
    REPO_PATHS = _bootstrap_repo_paths(
        ctx,
        root,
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
def _agents_doctor(json_lines: bool = True) -> Dict[str, object]:
    """Run ACP-2 doctor diagnostics.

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
def _agents_focus(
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
def _agents_status() -> Dict[str, object]:
    """Report agent task status.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    return _run_agents(['status'])


@mcp.tool(name='agents_task_add')
def _agents_task_add(task_id: str, title: str, priority: int = 2) -> Dict[str, object]:
    """Add a task to the ACP-2 board.

    Args:
        task_id (str): Task identifier.
        title (str): Task title.
        priority (int): Task priority.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    return _run_agents(['task', 'add', task_id, title, '--priority', str(priority)])


@mcp.tool(name='agents_task_update')
def _agents_task_update(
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
def _agents_claim(task_id: str, sync_files: bool = True) -> Dict[str, object]:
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
def _agents_release(task_id: str, status: str = 'done') -> Dict[str, object]:
    """Release a task with status.

    Args:
        task_id (str): Task identifier.
        status (str): Release status.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    return _run_agents(['release', task_id, '--status', status])


@mcp.tool(name='agents_note')
def _agents_note(task_id: str, message: str) -> Dict[str, object]:
    """Add a note to a task.

    Args:
        task_id (str): Task identifier.
        message (str): Note content.

    Returns:
        Dict[str, object]: CLI response payload.
    """
    return _run_agents(['note', message, '--task', task_id])


@mcp.tool(name='agents_commit_plan')
def _agents_commit_plan(json_lines: bool = False, json_tag: str = '') -> Dict[str, object]:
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
def _agents_commit_execute(json_lines: bool = False, json_tag: str = '') -> Dict[str, object]:
    """Execute a commit with ACP-2 guardrails.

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
def _agents_autopilot(json_lines: bool = True, auto_commit: bool = False) -> Dict[str, object]:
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
    """Run the ACP-2 CLI and capture JSON output.

    Args:
        args (List[str]): ACP-2 CLI arguments.
        json_lines (bool): Whether output is JSON lines.
        json_output (bool): Whether output is JSON object.
        extra_env (Optional[dict]): Environment overrides.

    Returns:
        Dict[str, object]: Result payload.
    """
    command = [sys.executable, '-m', 'scripts.agents.cli', *args]
    result = subprocess.run(
        command,
        cwd=REPO_PATHS.root,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        env=_ensure_env(extra_env),
        check=False,
    )
    stdout = (result.stdout or '').strip()
    stderr = (result.stderr or '').strip()
    payload: object = stdout
    if json_lines:
        payload = _json_loads_lines(stdout)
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

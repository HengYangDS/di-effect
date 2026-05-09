"""OpenSpec container smoke runtime.

Responsibility: run tracked Docker compose OpenSpec MCP smoke and build canonical report payloads.
Usage: call `run_container_smoke(...)` from package CLI modules or focused runtime tests.
Boundary: local process execution and report assembly only; terminal output belongs in sibling CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_compat.stdlib.pathlib import relative_to_or_none
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.reporting import build_command_payload
from di_effect_tooling.repo.env.resolution import resolve_tools_env_file
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.tool_stack.compose.execution import build_compose_base_args
from di_effect_tooling.repo.tool_stack.defaults import AGENTIC_COMPOSE_REL_PATH

# ============================================================================
# Public API
# ============================================================================


def run_container_smoke(root: Path, *, service: str) -> Dict[str, object]:
    """Run the tracked container setup and MCP smoke commands."""
    env_file = resolve_tools_env_file(root)
    compose_file = (root / AGENTIC_COMPOSE_REL_PATH).resolve()
    if shutil.which('docker') is None:
        return build_failure_report(
            root,
            service=service,
            compose_file=compose_file,
            env_file=env_file,
            reason='docker executable is not available on PATH',
        )
    if env_file is None:
        return build_failure_report(
            root,
            service=service,
            compose_file=compose_file,
            env_file=None,
            reason='tools env file could not be resolved',
        )
    if not compose_file.is_file():
        return build_failure_report(
            root,
            service=service,
            compose_file=compose_file,
            env_file=env_file,
            reason='agentic compose file is missing',
        )

    base_args = build_compose_base_args(compose_file, ())
    base_args[2:2] = ['--env-file', str(env_file)]
    up_command = [*base_args, 'up', '-d', '--build', service]
    mcp_smoke_command = build_required_command_plane_tool_command(
        'repo.check.mcp.render',
        '--profile',
        'openspec',
    )
    exec_command = [
        *base_args,
        'exec',
        '-T',
        service,
        *mcp_smoke_command,
    ]

    up_result = run_command(up_command, cwd=root, capture_output=True, check=False)
    exec_result = run_command(exec_command, cwd=root, capture_output=True, check=False)
    return {
        'ok': command_exit_code(up_result) == 0 and command_exit_code(exec_result) == 0,
        'repo_root': root.as_posix(),
        'compose_file': _display_compose_file(root, compose_file),
        'env_file': _display_env_file(root, env_file),
        'service': service,
        'setup': build_command_payload(
            up_command,
            command_exit_code(up_result),
            command_stdout(up_result),
            command_stderr(up_result),
        ),
        'smoke': build_command_payload(
            exec_command,
            command_exit_code(exec_result),
            command_stdout(exec_result),
            command_stderr(exec_result),
        ),
    }


def build_failure_report(
    root: Path,
    *,
    service: str,
    compose_file: Path,
    env_file: Optional[Path],
    reason: str,
) -> Dict[str, object]:
    """Build a blocked report when the container command cannot be attempted."""
    return {
        'ok': False,
        'repo_root': root.as_posix(),
        'compose_file': _display_compose_file(root, compose_file),
        'env_file': _display_env_file(root, env_file),
        'service': service,
        'reason': reason,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _display_compose_file(root: Path, compose_file: Path) -> str:
    if compose_file.exists():
        return compose_file.relative_to(root).as_posix()
    return compose_file.as_posix()


def _display_env_file(root: Path, env_file: Optional[Path]) -> Optional[str]:
    if env_file is None:
        return None
    relative_env_file = relative_to_or_none(env_file, root)
    if relative_env_file is not None:
        return relative_env_file.as_posix()
    return env_file.as_posix()

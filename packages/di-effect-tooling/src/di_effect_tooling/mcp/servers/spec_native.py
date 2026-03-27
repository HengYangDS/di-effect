"""MCP server exposing native OpenSpec command bridges.

Responsibility: Bridge MCP tool calls to native OpenSpec CLI.
Usage: Run as an MCP server process for spec authoring/validation workflows.
Boundary: Executes local subprocess commands only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import shlex
import subprocess
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Union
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
from di_effect_tooling.process.commands import resolve_local_openspec_command
from di_effect_tooling.process.commands import resolve_npx_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.openspec_artifact_defaults import (
    OPENSPEC_TOOLCHAIN_PROBE_MCP_REPORT_JSON,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'app',
    'run',
    'openspec',
    'spec_bridge_status',
    'spec_toolchain_probe',
    'main',
]

# ============================================================================
# Types and Constants
# ============================================================================

APP_NAME = 'openspec'
DEFAULT_TIMEOUT_SECONDS = 120
DEFAULT_PROBE_REPORT = OPENSPEC_TOOLCHAIN_PROBE_MCP_REPORT_JSON
DEFAULT_EVENT_LOG = 'var/tools/mcp/events.jsonl'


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

app = typer.Typer(help='di-effect native spec toolchain MCP server.', add_completion=False)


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


@mcp.tool(name='openspec')
def openspec(
    args: Optional[Union[Sequence[str], str]] = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> Dict[str, object]:
    """Execute native OpenSpec CLI with local-first fallbacks.

    Args:
        args (Optional[Union[Sequence[str], str]]): OpenSpec CLI arguments.
        timeout_seconds (int): Command timeout in seconds.

    Returns:
        Dict[str, object]: Command execution payload.
    """
    return _run_openspec_command(args=args, timeout_seconds=timeout_seconds)


@mcp.tool(name='spec_bridge_status')
def spec_bridge_status() -> Dict[str, object]:
    """Return native spec toolchain bridge readiness without running commands.

    Returns:
        Dict[str, object]: Local executable and adapter availability snapshot.
    """
    local_openspec = resolve_local_openspec_command()
    result: Dict[str, object] = {
        'repo_root': REPO_PATHS.root.as_posix(),
        'executables': {
            'openspec': local_openspec is not None,
            'npx': _resolve_openspec_npx_command() is not None,
        },
    }
    _append_tool_event(
        event='mcp_tool_invocation',
        payload={
            'tool': 'spec_bridge_status',
            'ok': True,
            'exit_code': 0,
            'command': ['spec_bridge_status'],
            'fallback_used': False,
        },
    )
    return result


@mcp.tool(name='spec_toolchain_probe')
def spec_toolchain_probe(
    report_json: str = DEFAULT_PROBE_REPORT,
    continue_on_failure: bool = True,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> Dict[str, object]:
    """Run repository-native OpenSpec readiness probe.

    Args:
        report_json (str): Probe report output path.
        continue_on_failure (bool): Continue probing after one failure.
        timeout_seconds (int): Command timeout in seconds.

    Returns:
        Dict[str, object]: Command execution payload.
    """
    command = [
        sys.executable,
        '-m',
        'scripts.run.run_spec_toolchain_probe',
        '--report-json',
        str(report_json),
        '--continue-on-failure' if continue_on_failure else '--fail-fast',
    ]
    return _run_command(
        tool='spec_toolchain_probe',
        command=command,
        timeout_seconds=timeout_seconds,
    )


# ============================================================================
# Helpers
# ============================================================================


def _run_openspec_command(
    *,
    args: Optional[Union[Sequence[str], str]],
    timeout_seconds: int,
) -> Dict[str, object]:
    """Execute OpenSpec CLI using local-first fallback candidates.

    Args:
        args (Optional[Union[Sequence[str], str]]): OpenSpec arguments.
        timeout_seconds (int): Command timeout in seconds.

    Returns:
        Dict[str, object]: Command execution payload.
    """
    argv = _normalize_args(args)
    candidates = _build_openspec_candidates(argv)
    return _run_candidates(
        tool='openspec',
        candidates=candidates,
        timeout_seconds=timeout_seconds,
    )


def _build_openspec_candidates(argv: Sequence[str]) -> List[List[str]]:
    """Build ordered OpenSpec command candidates for the current host.

    Args:
        argv (Sequence[str]): Input argv.

    Returns:
        List[List[str]]: Computed result.
    """
    candidates: List[List[str]] = []
    local_openspec = resolve_local_openspec_command()
    if local_openspec is not None:
        candidates.append([*local_openspec, *argv])
    npx_openspec = _resolve_openspec_npx_command()
    if npx_openspec is not None:
        candidates.append([*npx_openspec, *argv])
    return candidates


def _resolve_openspec_npx_command() -> Optional[Sequence[str]]:
    """Resolve the npx fallback command for OpenSpec without emitting.

    Returns:
        Optional[Sequence[str]]: The resolved npx command, if available.
    """
    return resolve_npx_command(
        '@fission-ai/openspec',
        install_hint='Install Node.js/npm so npx is available on PATH.',
        required=False,
    )


def _normalize_args(args: Optional[Union[Sequence[str], str]]) -> List[str]:
    """Normalize incoming argument list.

    Args:
        args (Optional[Union[Sequence[str], str]]): Raw MCP arguments.

    Returns:
        List[str]: Normalized argument list.
    """
    if args is None:
        return ['--help']
    if isinstance(args, str):
        try:
            parts = shlex.split(args)
        except ValueError:
            parts = [args]
        normalized = [str(item).strip() for item in parts if str(item).strip()]
        return normalized or ['--help']
    normalized = [str(item).strip() for item in args if str(item).strip()]
    return normalized or ['--help']


def _run_candidates(
    *,
    tool: str,
    candidates: Sequence[Sequence[str]],
    timeout_seconds: int,
) -> Dict[str, object]:
    """Run candidate commands until one executes.

    Args:
        tool (str): Tool label.
        candidates (Sequence[Sequence[str]]): Candidate argv list.
        timeout_seconds (int): Timeout in seconds.

    Returns:
        Dict[str, object]: Command execution payload.
    """
    errors: List[str] = []
    for index, candidate in enumerate(candidates):
        command = [str(part) for part in candidate if str(part).strip()]
        if not command:
            continue
        try:
            payload = _run_command(
                tool=tool,
                command=command,
                timeout_seconds=timeout_seconds,
                fallback_used=index > 0,
            )
            payload['candidate_count'] = len(candidates)
            return payload
        except OSError as exc:
            errors.append('{0}: {1}'.format(' '.join(command), exc))

    fallback = list(candidates[-1]) if candidates else []
    payload = {
        'tool': tool,
        'ok': False,
        'exit_code': 127,
        'command': fallback,
        'stdout': '',
        'stderr': '\n'.join(errors),
        'fallback_used': True,
        'candidate_count': len(candidates),
        'cwd': REPO_PATHS.root.as_posix(),
    }
    _append_tool_event(event='mcp_tool_invocation', payload=payload)
    return payload


def _run_command(
    *,
    tool: str,
    command: Sequence[str],
    timeout_seconds: int,
    fallback_used: bool = False,
) -> Dict[str, object]:
    """Run one command and return structured payload.

    Args:
        tool (str): Tool label.
        command (Sequence[str]): Command argv.
        timeout_seconds (int): Timeout in seconds.
        fallback_used (bool): Whether a fallback command was used.

    Returns:
        Dict[str, object]: Command execution payload.
    """
    env = ensure_env({'PYTHONPATH': _repo_pythonpath()})
    result = run_command(
        list(command),
        cwd=REPO_PATHS.root,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
        timeout=max(1, int(timeout_seconds)),
    )
    stdout = str(result.stdout or '')
    stderr = str(result.stderr or '')
    payload = {
        'tool': tool,
        'ok': int(result.returncode) == 0,
        'exit_code': int(result.returncode),
        'command': list(command),
        'stdout': stdout,
        'stderr': stderr,
        'fallback_used': bool(fallback_used),
        'cwd': REPO_PATHS.root.as_posix(),
    }
    _append_tool_event(event='mcp_tool_invocation', payload=payload)
    return payload


def _append_tool_event(*, event: str, payload: Dict[str, object]) -> None:
    """Append MCP tool event record (best-effort, never raises).

    Args:
        event (str): Event type.
        payload (Dict[str, object]): Event payload.
    """
    path = (REPO_PATHS.root / DEFAULT_EVENT_LOG).resolve()
    envelope: Dict[str, object] = {
        'event': event,
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'server': APP_NAME,
    }
    envelope.update(payload)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('a', encoding='utf-8') as handle:
            handle.write(json.dumps(envelope, ensure_ascii=True))
            handle.write('\n')
    except OSError:
        return


def _repo_pythonpath() -> str:
    """Build PYTHONPATH that includes repository package sources.

    Returns:
        str: Pathsep-joined PYTHONPATH value.
    """
    root = REPO_PATHS.root
    entries = [
        root / 'packages' / 'di-effect-core' / 'src',
        root / 'packages' / 'di-effect-stdlib' / 'src',
        root / 'packages' / 'di-effect-tooling' / 'src',
        root / 'packages' / 'di-effect-cli' / 'src',
    ]
    existing = [str(path) for path in entries if path.exists()]
    current = os.environ.get('PYTHONPATH', '')
    if current:
        existing.append(current)
    return os.pathsep.join(existing)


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
